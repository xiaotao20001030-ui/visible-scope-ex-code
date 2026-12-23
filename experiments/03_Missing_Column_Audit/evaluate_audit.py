#!/usr/bin/env python3
"""Official-score the probes and conservatively classify verified alternatives."""
import json
import sys
from collections import Counter
from pathlib import Path

import sqlglot
from sqlglot import exp

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
MINI = BASE.parent / "MINIDEV"
ARUN = BASE / "schema_analysis_20261105"
HARD = BASE / "hard_distractor_20261108"
OUT = Path(__file__).resolve().parent
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
FAMILIES = ("drop1_order1", "drop1_order2", "drop1_order3")

sys.path.insert(0, str(ARUN))
import evaluate  # noqa: E402


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def references_removed(sql, removed):
    """Return True/False, or None when SQL cannot be parsed reliably."""
    if not sql:
        return False
    try:
        tree = sqlglot.parse_one(sql, read="sqlite")
    except Exception:
        return None
    removed_table, removed_column = (part.lower() for part in removed.split(".", 1))
    aliases = {}
    tables = set()
    for table in tree.find_all(exp.Table):
        actual = table.name.lower()
        tables.add(actual)
        aliases[table.alias_or_name.lower()] = actual
    for column in tree.find_all(exp.Column):
        name = column.name.lower()
        qualifier = column.table.lower()
        if qualifier:
            actual = aliases.get(qualifier, qualifier)
            if actual == removed_table and name == removed_column:
                return True
        elif name == removed_column and removed_table in tables:
            # Conservative: an unqualified same-name reference while the source table is
            # present may still consume the hidden column.
            return True
    return False


def main():
    evaluate.ART = OUT / "results"
    evaluate.ART.mkdir(parents=True, exist_ok=True)
    dev = json.loads((MINI / "dev_1534_20251106.json").read_text())
    dev_by_qid = {str(row["question_id"]): row for row in dev}
    selection = json.loads((OUT / "selection.json").read_text())
    cases = {row["question_id"]: row for row in json.loads((OUT / "audit_cases.json").read_text())}
    variants = {}
    for row in jsonl(OUT / "audit_variants.jsonl"):
        variants.setdefault(row["perturbation"]["family"], {})[row["question_id"]] = row
    union = selection["union_questions"]
    subset = [dev_by_qid[qid] for qid in union]
    leakage_rows = json.loads((HARD / "leakage_cases.json").read_text())
    leakage = {(row["model"], row["question_id"]): row for row in leakage_rows}
    dose_predictions = {
        model: {(row["question_id"], row["family"]): row
                for row in jsonl(ARUN / "predictions" / "dose" / f"{model}.jsonl")}
        for model in MODELS
    }

    all_cases = []
    summaries = {}
    score_maps = {}
    for model in MODELS:
        predictions = jsonl(OUT / "predictions" / f"{model}.jsonl")
        by_id = {row["variant_id"]: row for row in predictions}
        assert len(by_id) == len(predictions)
        score_maps[model] = {}
        for family in FAMILIES:
            family_rows = variants[family]
            selected = [family_rows[qid] for qid in union]
            scores = evaluate.score(
                subset,
                {qid: by_id[row["variant_id"]] for qid, row in zip(union, selected)},
                model, "missing_audit", family,
            )
            score_maps[model][family] = dict(zip(union, scores))

        counts = Counter()
        for qid in selection["model_cases"][model]:
            removed = cases[qid]["removed_column"]
            candidates = []
            original = dose_predictions[model][qid, "drop1"]
            candidates.append({"family": "drop1_original", "correct": 0,
                               "predicted_sql": original["predicted_sql"],
                               "references_removed": references_removed(original["predicted_sql"], removed)})
            for family in FAMILIES:
                pred = by_id[variants[family][qid]["variant_id"]]
                correct = int(score_maps[model][family][qid])
                candidates.append({"family": family, "correct": correct,
                                   "predicted_sql": pred["predicted_sql"],
                                   "references_removed": references_removed(pred["predicted_sql"], removed)})

            correct = [row for row in candidates if row["correct"]]
            verified = [row for row in correct if row["references_removed"] is False]
            hidden = [row for row in correct if row["references_removed"] is not False]
            structural = leakage[model, qid]
            if verified:
                category = "verified_alternative"
            elif hidden:
                category = "correct_but_uses_or_may_use_hidden_column"
            elif structural["classification"] == "alt_cross_table":
                category = "structural_alternative_unverified"
            else:
                category = "no_verified_alternative"
            counts[category] += 1
            all_cases.append({
                "model": model, "question_id": qid, "db_id": cases[qid]["db_id"],
                "removed_column": removed, "question": cases[qid]["question"],
                "category": category, "structural_class": structural["classification"],
                "cross_table_same_name": structural["cross_table_same_name"],
                "foreign_keys": structural["foreign_keys"], "candidates": candidates,
            })
        summaries[model] = {"n": len(selection["model_cases"][model]), **dict(counts)}

    save(OUT / "results" / "case_audit.json", all_cases)
    save(OUT / "results" / "summary.json", summaries)
    with (OUT / "results" / "cases.md").open("w", encoding="utf-8") as stream:
        stream.write("# Missing-column constructive audit\n\n")
        for row in all_cases:
            stream.write(f"## {row['model']} q{row['question_id']} [{row['category']}]\n")
            stream.write(f"- removed: `{row['removed_column']}`; db: `{row['db_id']}`\n")
            stream.write(f"- question: {row['question']}\n")
            stream.write(f"- structural: {row['structural_class']}; fk: {row['foreign_keys']}\n")
            for candidate in row["candidates"]:
                stream.write(f"- {candidate['family']}: correct={candidate['correct']}; "
                             f"hidden={candidate['references_removed']}; "
                             f"SQL=`{candidate['predicted_sql']}`\n")
            stream.write("\n")
    print(json.dumps(summaries, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
