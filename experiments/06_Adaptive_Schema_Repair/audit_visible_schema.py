#!/usr/bin/env python3
"""Audit whether officially correct SQL reads physical columns hidden from the prompt."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from common import database_path, load_catalog, open_read_only, read_jsonl, safe_explain, write_json, write_jsonl


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--variants", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--official-scores", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--family", default="grast256")
    parser.add_argument("--db-root", type=Path, required=True)
    parser.add_argument("--model-key", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser.parse_args()


def aggregate(rows: list[dict]) -> dict:
    n = len(rows)
    correct = sum(row["official_correct"] for row in rows)
    faithful = sum(row["schema_faithful_correct"] for row in rows)
    leaked_correct = sum(
        bool(row["official_correct"] and row["hidden_physical_columns"]) for row in rows
    )
    return {
        "n": n,
        "compile_errors": sum(not row["compile_ok"] for row in rows),
        "official_correct": correct,
        "official_ex_pct": 100 * correct / n if n else None,
        "schema_faithful_correct": faithful,
        "schema_faithful_ex_pct": 100 * faithful / n if n else None,
        "gap_pp": 100 * (correct - faithful) / n if n else None,
        "official_correct_with_hidden_reads": leaked_correct,
        "hidden_read_prevalence_among_official_correct_pct":
            100 * leaked_correct / correct if correct else None,
    }


def main():
    args = parse_args()
    variants = {
        str(row["question_id"]): row
        for row in read_jsonl(args.variants)
        if row.get("perturbation", {}).get("family") == args.family
    }
    predictions = {
        str(row["question_id"]): row
        for row in read_jsonl(args.predictions)
        if row.get("family") == args.family
    }
    labels_list = json.loads(args.labels.read_text(encoding="utf-8"))
    labels = {str(row["question_id"]): row for row in labels_list}
    scores = json.loads(args.official_scores.read_text(encoding="utf-8"))
    score_by_index = {int(row["sql_idx"]): int(row["res"]) for row in scores}
    if len(variants) != len(predictions) or set(variants) != set(predictions):
        raise SystemExit(f"variant/prediction mismatch: {len(variants)} vs {len(predictions)}")

    connections = {}
    catalogs = {}
    cases = []
    for qid, variant in sorted(variants.items(), key=lambda item: int(item[0])):
        db_id = variant["db_id"]
        if db_id not in connections:
            connections[db_id] = open_read_only(database_path(args.db_root, db_id))
            catalogs[db_id] = load_catalog(connections[db_id])
        audit = safe_explain(connections[db_id], catalogs[db_id], predictions[qid]["predicted_sql"])
        visible = {value.casefold(): value for value in variant["schema_columns"]}
        hidden = [value for value in audit["physical_reads"] if value.casefold() not in visible]
        gold = {value.casefold() for value in labels[qid]["gold_columns"]}
        gold_hidden = [value for value in hidden if value.casefold() in gold]
        index = int(variant["question_index"])
        official = score_by_index[index]
        cases.append({
            "model_key": args.model_key,
            "question_index": index,
            "question_id": qid,
            "db_id": db_id,
            "split": labels[qid]["split"],
            "variant_id": variant["variant_id"],
            "official_correct": official,
            "schema_faithful_correct": int(bool(official and audit["compile_ok"] and not hidden)),
            **audit,
            "hidden_physical_columns": hidden,
            "hidden_gold_columns": gold_hidden,
            "hidden_non_gold_columns": [value for value in hidden if value not in gold_hidden],
        })
    for connection in connections.values():
        connection.close()

    groups = {"all": cases}
    groups.update({split: [row for row in cases if row["split"] == split] for split in ("A", "B")})
    hidden_frequency = Counter(
        column for row in cases if row["official_correct"] for column in row["hidden_physical_columns"]
    )
    summary = {
        "model_key": args.model_key,
        "family": args.family,
        "definition": "official EX AND no SQLite-authorizer physical read outside visible schema",
        "read_only": True,
        "groups": {name: aggregate(rows) for name, rows in groups.items()},
        "hidden_role_counts_among_official_correct": {
            "gold": sum(len(row["hidden_gold_columns"]) for row in cases if row["official_correct"]),
            "non_gold": sum(len(row["hidden_non_gold_columns"]) for row in cases if row["official_correct"]),
        },
        "most_frequent_hidden_columns": hidden_frequency.most_common(25),
    }
    write_jsonl(args.output_dir / "cases.jsonl", cases)
    write_json(args.output_dir / "summary.json", summary)
    print(json.dumps(summary["groups"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

