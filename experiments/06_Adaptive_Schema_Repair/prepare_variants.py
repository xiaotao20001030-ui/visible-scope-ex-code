#!/usr/bin/env python3
"""Prepare label-free second-pass schemas for the frozen retrieval-failure pilot."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from common import (
    database_path, lexical_score, load_catalog, open_read_only, read_jsonl,
    resolve_missing_identifier, safe_execution_feedback, safe_explain, schema_text,
    write_json, write_jsonl,
)


MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
FAMILIES = ("retry", "expand", "always_patch")
OUTPUT_BUDGET = 320
PATCH_WIDTH = 4
THRESHOLD_GRID = (0.25, 0.40, 0.55, 0.70, 0.85, 1.01)


def parse_args():
    run = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, default=run.parents[1])
    parser.add_argument("--db-root", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=run)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def token_count(tokenizer, columns: set[str], catalog: dict) -> int:
    text = schema_text(columns, catalog)
    return len(tokenizer.encode(text, add_special_tokens=False))


def apply_candidates(base_columns: list[str], candidates: list[str], ranking: list[str],
                     catalog: dict, tokenizer, protected_reads: set[str]) -> dict:
    selected = set(base_columns)
    original = set(base_columns)
    rank_index = {name.casefold(): index for index, name in enumerate(ranking)}
    primary_keys = {
        record["canonical"]
        for record in catalog["columns"].values()
        if record["primary_key"] and record["canonical"] in selected
    }
    protected = set(protected_reads) | primary_keys
    attempted = []
    for candidate in candidates:
        if candidate in selected:
            continue
        attempted.append(candidate)
        trial = set(selected)
        trial.add(candidate)
        removed_for_candidate = []
        while token_count(tokenizer, trial, catalog) > OUTPUT_BUDGET:
            table_counts = Counter(value.split(".", 1)[0].casefold() for value in trial)
            removable = [
                value for value in trial
                if value not in protected and value != candidate
                and table_counts[value.split(".", 1)[0].casefold()] > 1
            ]
            if not removable:
                break
            victim = max(removable, key=lambda value: (rank_index.get(value.casefold(), 10**9),
                                                        value.casefold()))
            trial.remove(victim)
            removed_for_candidate.append(victim)
        if token_count(tokenizer, trial, catalog) <= OUTPUT_BUDGET:
            selected = trial
            protected.add(candidate)
        if len(selected - original) >= PATCH_WIDTH:
            break
    return {
        "columns": sorted(selected, key=str.casefold),
        "added": sorted(selected - original, key=str.casefold),
        "removed": sorted(original - selected, key=str.casefold),
        "attempted": attempted,
        "schema_text": schema_text(selected, catalog),
        "schema_token_count": token_count(tokenizer, selected, catalog),
    }


def candidate_plan(base: dict, ranking: list[str], audit: dict, feedback: dict,
                   catalog: dict) -> dict:
    visible = {value.casefold() for value in base["schema_columns"]}
    canonical_by_lower = {
        record["canonical"].casefold(): record["canonical"]
        for record in catalog["columns"].values()
    }
    ranked = [canonical_by_lower[value.casefold()] for value in ranking
              if value.casefold() in canonical_by_lower]
    nonvisible = [value for value in ranked if value.casefold() not in visible]
    hidden_reads = [value for value in audit["physical_reads"] if value.casefold() not in visible]
    resolved_error = [value for value in resolve_missing_identifier(feedback["error"], catalog)
                      if value.casefold() not in visible]
    structural = []
    reasons = {}
    for value in hidden_reads:
        if value not in structural:
            structural.append(value)
            reasons[value] = "first_sql_hidden_physical_read"
    for value in resolved_error:
        if value not in structural:
            structural.append(value)
            reasons[value] = "sqlite_missing_column_error"

    question_context = "\n".join((base["question"], base.get("evidence") or ""))
    sql_context = base.get("initial_predicted_sql") or ""
    lexical = []
    for value in nonvisible:
        rank = ranked.index(value)
        question_score = lexical_score(question_context, value)
        sql_score = lexical_score(sql_context, value)
        rank_score = 1.0 / (1.0 + rank / 10.0)
        combined = 0.70 * question_score + 0.20 * sql_score + 0.10 * rank_score
        lexical.append({
            "column": value,
            "score": combined,
            "question_score": question_score,
            "sql_score": sql_score,
            "rank_score": rank_score,
            "grast_rank": rank + 1,
        })
    lexical.sort(key=lambda item: (-item["score"], item["grast_rank"],
                                   item["column"].casefold()))
    lexical_positive = [item["column"] for item in lexical if item["score"] > 0]
    targeted = []
    for value in structural + lexical_positive + nonvisible:
        if value not in targeted:
            targeted.append(value)
        if len(targeted) == PATCH_WIDTH:
            break
    score_by_column = {item["column"]: item["score"] for item in lexical}
    for value in targeted:
        reasons.setdefault(value, "lexical_evidence" if score_by_column.get(value, 0) > 0
                           else "grast_rank_fallback")
    return {
        "ranked": ranked,
        "expand_candidates": nonvisible[:PATCH_WIDTH],
        "targeted_candidates": targeted,
        "candidate_reasons": reasons,
        "lexical_candidates": lexical[:16],
        "judge_structural": bool(structural),
        "judge_structural_columns": structural,
        "judge_lexical_score": lexical[0]["score"] if lexical else 0.0,
    }


def main():
    args = parse_args()
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(str(args.tokenizer), local_files_only=True,
                                               trust_remote_code=True)
    package = args.package_root.resolve()
    frozen = package / "data/frozen_inputs"
    labels_path = package / "experiments/01_BIRD_Core_Dose_GRAST/split_and_labels.json"
    variants_path = frozen / "e3_dev_variants.jsonl"
    rankings_path = frozen / "grast_rankings_runA.jsonl"
    labels_list = json.loads(labels_path.read_text(encoding="utf-8"))
    labels = {str(row["question_id"]): row for row in labels_list}
    base = {
        str(row["question_id"]): row for row in read_jsonl(variants_path)
        if row["perturbation"]["family"] == "grast256"
    }
    rankings = {str(row["question_id"]): row["ranked_columns"] for row in read_jsonl(rankings_path)}
    population = []
    for qid, row in base.items():
        missing = sorted(set(labels[qid]["gold_columns"]) - set(row["schema_columns"]), key=str.casefold)
        if missing:
            population.append({
                "question_id": qid,
                "question_index": int(row["question_index"]),
                "db_id": row["db_id"],
                "split": labels[qid]["split"],
                "missing_gold_columns": missing,
                "missing_gold_count": len(missing),
            })
    population.sort(key=lambda row: row["question_index"])
    if Counter(row["split"] for row in population) != {"A": 118, "B": 125}:
        raise SystemExit("Frozen pilot population no longer matches 118 A / 125 B")
    write_jsonl(args.output_dir / "inputs/pilot_population.jsonl", population)
    population_qids = {row["question_id"] for row in population}

    connections = {}
    catalogs = {}
    all_summary = {}
    for model in MODELS:
        prediction_path = package / f"experiments/04_E3_Unified_Rerun/predictions/{model}.jsonl"
        predictions = {
            str(row["question_id"]): row for row in read_jsonl(prediction_path)
            if row["family"] == "grast256"
        }
        records = []
        for qid in sorted(population_qids, key=int):
            source = dict(base[qid])
            source["initial_predicted_sql"] = predictions[qid]["predicted_sql"]
            db_id = source["db_id"]
            if db_id not in connections:
                connections[db_id] = open_read_only(database_path(args.db_root, db_id))
                catalogs[db_id] = load_catalog(connections[db_id])
            connection, catalog = connections[db_id], catalogs[db_id]
            audit = safe_explain(connection, catalog, source["initial_predicted_sql"])
            feedback = safe_execution_feedback(connection, source["initial_predicted_sql"])
            plan = candidate_plan(source, rankings[qid], audit, feedback, catalog)
            protected_reads = set(audit["physical_reads"])
            unchanged = {
                "columns": list(source["schema_columns"]),
                "added": [], "removed": [], "attempted": [],
                "schema_text": source["schema_text"],
                "schema_token_count": int(source["schema_token_count"]),
            }
            schemas = {
                "retry": unchanged,
                "expand": apply_candidates(source["schema_columns"], plan["expand_candidates"],
                                           plan["ranked"], catalog, tokenizer, protected_reads),
                "always_patch": apply_candidates(source["schema_columns"], plan["targeted_candidates"],
                                                  plan["ranked"], catalog, tokenizer, protected_reads),
            }
            for family in FAMILIES:
                chosen = schemas[family]
                if chosen["schema_token_count"] > OUTPUT_BUDGET:
                    raise AssertionError((qid, family, chosen["schema_token_count"]))
                variant_id = f"q{int(qid):04d}__{model}__{family}"
                records.append({
                    "variant_id": variant_id,
                    "question_id": qid,
                    "question_index": int(source["question_index"]),
                    "db_id": db_id,
                    "split": labels[qid]["split"],
                    "model_key": model,
                    "family": family,
                    "question": source["question"],
                    "evidence": source.get("evidence") or "",
                    "initial_variant_id": source["variant_id"],
                    "initial_predicted_sql": source["initial_predicted_sql"],
                    "database_feedback": feedback,
                    "first_sql_audit": audit,
                    "schema_columns": chosen["columns"],
                    "schema_text": chosen["schema_text"],
                    "schema_token_count": chosen["schema_token_count"],
                    "schema_token_budget": OUTPUT_BUDGET,
                    "added_columns": chosen["added"],
                    "removed_columns": chosen["removed"],
                    "attempted_additions": chosen["attempted"],
                    "controller": {
                        "judge_structural": plan["judge_structural"],
                        "judge_structural_columns": plan["judge_structural_columns"],
                        "judge_lexical_score": plan["judge_lexical_score"],
                        "lexical_candidates": plan["lexical_candidates"],
                        "candidate_reasons": plan["candidate_reasons"],
                    },
                    "offline_population_metadata": {
                        "selection": "gold-column retrieval failure",
                        "missing_gold_count": labels[qid] and next(
                            row["missing_gold_count"] for row in population if row["question_id"] == qid
                        ),
                        "not_used_by_prompt_or_controller": True,
                    },
                })
        expected = len(population) * len(FAMILIES)
        if len(records) != expected or len({row["variant_id"] for row in records}) != expected:
            raise AssertionError(f"{model}: expected {expected} unique variants")
        output = args.output_dir / f"variants/{model}.jsonl"
        write_jsonl(output, records)
        all_summary[model] = {
            "rows": len(records),
            "questions": len(population),
            "families": dict(Counter(row["family"] for row in records)),
            "structural_gate_questions": sum(
                row["controller"]["judge_structural"] for row in records if row["family"] == "retry"
            ),
            "mean_schema_tokens": {
                family: sum(row["schema_token_count"] for row in records if row["family"] == family)
                / len(population) for family in FAMILIES
            },
            "sha256": sha256(output),
        }
    for connection in connections.values():
        connection.close()

    manifest = {
        "status": "prepared_before_second_pass_generation",
        "models": list(MODELS),
        "families_generated": list(FAMILIES),
        "derived_family_after_scoring": "judge_gated",
        "population": {"n": len(population), "A": 118, "B": 125},
        "threshold_grid": list(THRESHOLD_GRID),
        "schema_token_budget": OUTPUT_BUDGET,
        "patch_width": PATCH_WIDTH,
        "inputs": {
            "labels_sha256": sha256(labels_path),
            "variants_sha256": sha256(variants_path),
            "rankings_sha256": sha256(rankings_path),
            "tokenizer": str(args.tokenizer),
        },
        "outputs": all_summary,
    }
    write_json(args.output_dir / "inputs/preparation_manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

