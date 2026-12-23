#!/usr/bin/env python3
"""Audit archived BIRD SQL and second-pass prompt activations. Runs without inference."""

import argparse
from collections import defaultdict
from contextlib import ExitStack
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import sys

PACKAGE = Path(__file__).resolve().parents[2]
EXPERIMENTS = PACKAGE / "experiments"
CORE = EXPERIMENTS / "01_BIRD_Core_Dose_GRAST"
HARD = EXPERIMENTS / "02_Hard_Distractor"
LLAMA = EXPERIMENTS / "05_Multiseed_and_Llama_Replication"
REPAIR = EXPERIMENTS / "06_Adaptive_Schema_Repair"
FOLLOWUP = EXPERIMENTS / "07_Targeted_Repair_Followup"
HOLDOUT = FOLLOWUP / "fresh_holdout_20261124"
SWAP = EXPERIMENTS / "08_Fixed_Budget_Swap"
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b", "llama3_2_3b")
FAMILIES = {"oracle": "oracle", "random": "add5", "hard": "hardadd5", "drop": "drop1"}
FOLLOWUP_ARMS = ("retry", "expand", "always_patch")
TABLE_ONLY = re.compile(r"^table (.+);$", re.I)

sys.path[:0] = [str(REPAIR), str(PACKAGE / "scripts")]
from common import database_path, load_catalog, read_jsonl, safe_explain  # noqa: E402
from generate_second_pass import build_messages  # noqa: E402
from rebuild_exact_dose import bootstrap, COMPARISONS, write_csv  # noqa: E402


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def index(rows, keys):
    result = {tuple(str(row[k]) for k in keys): row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate rows for keys {keys}")
    return result


def visible_scope(db_root):
    llama_replay = LLAMA / "results/llama_hard_add5_20261206"
    protocol = load(llama_replay / "protocol.json")
    qids = list(map(str, protocol["question_ids"]))
    qid_set = set(qids)
    columns = index(
        [dict(row, family=row["perturbation"]["family"])
         for path in (CORE / "dose.jsonl", HARD / "hard.jsonl")
         for row in read_jsonl(path)
         if row["question_id"] in qid_set and row["perturbation"]["family"] in FAMILIES.values()],
        ("question_id", "family"),
    )
    assert len(qids) == len(qid_set) == 761 and len(columns) == 4 * len(qids)
    with (PACKAGE / "derived/exact_dose_20261206/paired_scores.csv").open(encoding="utf-8") as stream:
        ordinary = index(list(csv.DictReader(stream)), ("model", "question_id"))
    assert set(ordinary) == {(model, qid) for model in MODELS for qid in qids}
    archived_core = load(CORE / "results/dose_per_question.json")
    archived_core.update(load(LLAMA / "results/dose_core_per_question.json"))
    predictions = {}
    for m in MODELS:
        files = ((CORE / "predictions/dose" / f"{m}.jsonl", HARD / "predictions" / f"{m}.jsonl")
                 if m != MODELS[-1] else
                 (LLAMA / "predictions/dose_core" / f"{m}.jsonl", llama_replay / "hardadd5.jsonl"))
        predictions[m] = index(
            [row for path in files for row in read_jsonl(path)
             if row["question_id"] in qid_set and row["family"] in FAMILIES.values()],
            ("question_id", "family"),
        )
        assert len(predictions[m]) == len(columns)
    details = []
    all_scores = []
    summary = {"database_hash_source": "05_Multiseed_and_Llama_Replication/results/llama_hard_add5_20261206/protocol.json",
               "n": len(qids), "models": {}}
    with ExitStack() as stack:
        dbs = {}
        for db, expected in sorted(protocol["databases_sha256"].items()):
            path = database_path(db_root, db).resolve()
            digest = sha256()
            with path.open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    digest.update(chunk)
            assert digest.hexdigest() == expected, db
            conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True, cached_statements=0)
            stack.callback(conn.close)
            conn.execute("PRAGMA query_only=ON")
            dbs[db] = conn, load_catalog(conn)
        for model in MODELS:
            paired = []
            for qid in qids:
                score = ordinary[model, qid]
                db = score["db_id"]
                pair = {"model": model, "question_id": qid, "db_id": db}
                for arm, family in FAMILIES.items():
                    variant = columns[qid, family]
                    pred = predictions[model][qid, family]
                    assert variant["db_id"] == pred["db_id"] == db
                    assert variant["variant_id"] == pred["variant_id"]
                    ex = int(score[f"{arm}_ex"]) if arm != "oracle" else archived_core[model]["oracle"][qid]
                    assert ex in (0, 1)
                    visible_ex = 0
                    if ex:
                        conn, catalog = dbs[db]
                        sql = pred["predicted_sql"].translate(str.maketrans("\n\t\r", "   "))
                        audit = safe_explain(conn, catalog, sql)
                        shown = {c.casefold() for c in variant["schema_columns"]}
                        tables = {c.split(".", 1)[0] for c in shown}
                        tables.update(match.group(1).casefold()
                                      for line in variant["schema_text"].splitlines()
                                      if (match := TABLE_ONLY.fullmatch(line.strip())))
                        hidden = [c for c in audit["physical_reads"] if c.casefold() not in shown]
                        hidden_tables = [t for t in audit["table_only_reads"] if t.casefold() not in tables]
                        visible_ex = int(audit["compile_ok"] and not hidden and not hidden_tables)
                        if not visible_ex:
                            details.append({"model": model, "question_id": qid, "db_id": db, "arm": arm,
                                            "visible_ex": visible_ex, "official_ex": ex, "hidden_columns": hidden,
                                            "hidden_tables": hidden_tables, "compile_error": audit["error"]})
                    pair[f"{arm}_ex"] = visible_ex
                    pair[f"{arm}_official"] = ex
                paired.append(pair)
            result = bootstrap(paired, COMPARISONS)
            result["correct"]["oracle"] = sum(x["oracle_ex"] for x in paired)
            result["ordinary_correct"] = {a: sum(x[f"{a}_official"] for x in paired) for a in FAMILIES}
            summary["models"][model] = result
            all_scores.extend(paired)
    return summary, details, all_scores


def holdout_prompts():
    report = {"models": {}, "scoring_audit": {}}
    covered = defaultdict(list)
    for model in MODELS[:2]:
        variant = index(read_jsonl(HOLDOUT / f"variants/{model}.jsonl"), ("question_id", "family"))
        pred = index(read_jsonl(HOLDOUT / f"predictions/{model}.jsonl"), ("question_id", "family"))
        score = index([r for r in read_jsonl(HOLDOUT / "results/per_question.jsonl") if r["model_key"] == model],
                      ("question_id",))
        assert set(variant) == set(pred)
        assert len(variant) == 360 and len(score) == 120
        records_by_message = defaultdict(set)
        for key, row in variant.items():
            assert row["variant_id"] == pred[key]["variant_id"]
            assert pred[key]["prompt_token_count"] > 0
            records_by_message[json.dumps(build_messages(row), sort_keys=True)].add(pred[key]["raw_response"])
        log_name = model if model == MODELS[0] else "coder"
        log = (HOLDOUT / f"logs/{log_name}.log").read_text(encoding="utf-8")
        assert f"{model} 360 / 360" in log and "enable_prefix_caching=True" in log
        assert f"{model} 360 reuse 0" in (HOLDOUT / "logs/prepare.log").read_text(encoding="utf-8")
        info = {"requests": len(pred), "unique_exact_messages": len(records_by_message),
                "duplicate_message_groups_with_different_output": sum(len(v) > 1 for v in records_by_message.values()),
                "archived_variant_reuse": sum("reuse_prediction" in row for row in variant.values()),
                "archived_response_reuse": sum(bool(row.get("reused_from")) for row in pred.values()),
                "prefix_cache_enabled": True, "prefix_cache_hit_rate_in_logs": None,
                "first": {k: sum(row[f"first_{k}"] for row in score.values()) for k in ("ex", "sf_ex")},
                "gate_open_pairs": sum(r["judge_open_085"] for (q, a), r in variant.items() if a == "always_patch"),
                "arms": {}}
        for arm in FOLLOWUP_ARMS:
            selected = [r for (q, a), r in variant.items() if a == arm]
            audits = index(read_jsonl(HOLDOUT / f"results/visible_schema_audit/{model}/{arm}/cases.jsonl"),
                           ("question_id",))
            assert len(selected) == 120 and set(audits) == set(score)
            added_ids = {r["question_id"] for r in selected if r["added_columns"]}
            uses = {}
            for r in selected:
                q = r["question_id"]
                audit = audits[q,]
                assert score[q,]["arms"][arm]["ex"] == audit["official_correct"]
                assert score[q,]["arms"][arm]["sf_ex"] == audit["schema_faithful_correct"]
                added = {c.casefold() for c in r["added_columns"]}
                current = {c.casefold() for c in r["schema_columns"]}
                baseline = {c.casefold() for c in variant[q, "retry"]["schema_columns"]}
                assert added == current - baseline
                for column in r["added_columns"]:
                    table, name = column.split(".", 1)
                    assert f"table {table}; column {name};" in r["schema_text"]
                uses[q] = bool(audit["compile_ok"] and added & {c.casefold() for c in audit["physical_reads"]})
            covered[arm].append(added_ids)
            info["arms"][arm] = {"planned_pairs": sum(bool(r["candidates"]) for r in selected),
                                 "added_pairs": len(added_ids),
                                 "removed_pairs": sum(bool(r["removed_columns"]) for r in selected),
                                 "added_column_instances": sum(len(r["added_columns"]) for r in selected),
                                 "read_new_column_pairs": sum(uses.values()),
                                 "correct_with_new_column_reads": sum(uses[q] and row["official_correct"]
                                                                      for (q,), row in audits.items()),
                                 "ordinary_correct": sum(r["official_correct"] for r in audits.values()),
                                 "visible_correct": sum(r["schema_faithful_correct"] for r in audits.values())}
        report["models"][model] = info
    report["unique_questions_with_additions"] = {arm: len(set.union(*ids)) for arm, ids in covered.items()}
    audit = load(HOLDOUT / "unified_recheck/audit.json")
    report["scoring_audit"] = {k: audit[k] for k in ("scoring_records", "unique_scoring_inputs", "changes", "remaining_timeouts")}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    oracle, exclusions, scopes = visible_scope(args.db_root)
    existing = load(SWAP / "results/summary.json")
    report = {"oracle_exact_dose": oracle,
              "fixed_grast_swap": {model: row["primary"] for model, row in existing["models"].items()},
              "fresh_holdout_prompt_audit": holdout_prompts()}
    for fn, data in (("summary.json", report), ("ordinary_correct_exclusions.json", exclusions)):
        (args.output / fn).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_csv(args.output / "oracle_visible_scores.csv", scopes)


if __name__ == "__main__":
    main()
