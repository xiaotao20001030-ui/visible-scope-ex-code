#!/usr/bin/env python3
"""Rebuild BIRD visible-scope paired statistics from the review artifact."""

import argparse
import csv
import json
from pathlib import Path

from rebuild_exact_dose import ARMS, COMPARISONS, MODELS, bootstrap


def summarize(path):
    buckets = {model: [] for model in MODELS}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            buckets[row["model"]].append(row)
    summary = {}
    common = None
    for model, rows in buckets.items():
        rows.sort(key=lambda row: int(row["question_id"]))
        keys = [(row["question_id"], row["db_id"]) for row in rows]
        assert len(keys) == len(set(keys)) == 761
        assert common is None or keys == common
        common = keys
        result = bootstrap(rows, COMPARISONS)
        result["correct"]["oracle"] = sum(int(row["oracle_ex"]) for row in rows)
        result["ordinary_correct"] = {}
        for arm in ("oracle", *ARMS):
            scores = [(int(row[f"{arm}_ex"]), int(row[f"{arm}_official"])) for row in rows]
            assert all(0 <= visible <= ordinary <= 1 for visible, ordinary in scores)
            result["ordinary_correct"][arm] = sum(ordinary for _, ordinary in scores)
        summary[model] = result
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summarize(args.scores), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
