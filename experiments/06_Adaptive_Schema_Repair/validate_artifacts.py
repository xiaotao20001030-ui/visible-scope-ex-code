#!/usr/bin/env python3
"""Fail closed on row alignment, budget violations, prompt leakage and incomplete outputs."""

import argparse
import json
from collections import Counter
from pathlib import Path

from common import read_jsonl
from prepare_variants import FAMILIES, MODELS, OUTPUT_BUDGET


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--require-predictions", action="store_true")
    parser.add_argument("--require-report", action="store_true")
    args = parser.parse_args()
    problems = []
    for model in MODELS:
        variants = read_jsonl(args.run_dir / f"variants/{model}.jsonl")
        ids = [row["variant_id"] for row in variants]
        if len(variants) != 729 or len(set(ids)) != 729:
            problems.append(f"{model}: variants are not 729 unique rows")
        counts = Counter(row["family"] for row in variants)
        if counts != {family: 243 for family in FAMILIES}:
            problems.append(f"{model}: family counts {dict(counts)}")
        if any(row["schema_token_count"] > OUTPUT_BUDGET for row in variants):
            problems.append(f"{model}: schema token budget violation")
        forbidden = {key for row in variants for key in row if key in {"gold_sql", "gold_columns", "SQL"}}
        if forbidden:
            problems.append(f"{model}: prompt-level forbidden fields {sorted(forbidden)}")
        if any(row["added_columns"] or row["removed_columns"]
               for row in variants if row["family"] == "retry"):
            problems.append(f"{model}: retry arm changes schema")
        if any(not (row["added_columns"] or row["removed_columns"])
               for row in variants if row["family"] in {"expand", "always_patch"}):
            problems.append(f"{model}: a schema-changing arm did not change schema")
        prediction_path = args.run_dir / f"predictions/{model}.jsonl"
        if args.require_predictions or prediction_path.exists():
            predictions = read_jsonl(prediction_path)
            pred_ids = [row["variant_id"] for row in predictions]
            if len(predictions) != 729 or set(pred_ids) != set(ids):
                problems.append(f"{model}: predictions are incomplete or misaligned")
    if args.require_report:
        for name in ("selected_threshold.json", "final_report.json", "per_question_results.jsonl"):
            if not (args.run_dir / "results" / name).is_file():
                problems.append(f"missing results/{name}")
    report = {"ok": not problems, "problems": problems}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

