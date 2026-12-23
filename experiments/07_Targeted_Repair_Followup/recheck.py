#!/usr/bin/env python3
"""Recheck inconsistent labels for byte-identical evaluator inputs."""
import argparse
import importlib.util
import json
import sys
from collections import defaultdict, Counter
from pathlib import Path

from followup import PACKAGE, OLD, MODELS, ARMS, index, summarize
from common import database_path, read_jsonl, write_json, write_jsonl
from score_and_report import sanitize, prepare_evaluator


def recheck(args):
    result_dir = args.run_dir / "results"
    if args.archived_only:
        archived = index(read_jsonl(OLD / "results/per_question_results.jsonl"),
                         "model_key", "question_id", "arm")
        rows = []
        for model in MODELS:
            first = {r["question_id"]: r["initial_predicted_sql"] for r in
                     read_jsonl(OLD / f"variants/{model}.jsonl")}
            predictions = index(read_jsonl(OLD / f"predictions/{model}.jsonl"), "question_id", "family")
            for question_id, sql in first.items():
                original = archived[model, question_id, "retry"]
                arms = {arm: {"ex": archived[model, question_id, arm]["arm_correct"],
                              "sql": predictions[question_id, arm]["predicted_sql"]}
                        for arm in ARMS[:3]}
                rows.append(dict(original, first_sql=sql, first_ex=original["baseline_correct"], arms=arms))
    else:
        rows = read_jsonl(result_dir / "per_question.jsonl")
    metadata = json.loads((PACKAGE / "data/bird_metadata/dev_1534_20251106.json").read_text())
    evaluator = result_dir / "recheck_evaluator.py"
    prepare_evaluator(PACKAGE / "third_party/bird_evaluator/evaluation.py", evaluator)
    spec = importlib.util.spec_from_file_location("recheck_evaluator", evaluator)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    review = []
    for row in rows:
        by_sql = defaultdict(dict)
        by_sql[sanitize(row["first_sql"])]["first"] = row["first_ex"]
        for arm, value in row["arms"].items():
            by_sql[sanitize(value["sql"])][arm] = value["ex"]
        for sql, scores in by_sql.items():
            if len(set(scores.values())) <= 1:
                continue
            gold = sanitize(metadata[row["question_index"]]["SQL"])
            path = str(database_path(args.db_root, row["db_id"]))
            checks = [module.execute_model(sql, gold, path, 0, 30)["res"] for _ in range(3)]
            review.append({"model": row["model_key"], "question_id": row["question_id"], "db_id": row["db_id"],
                           "split": row["split"], "archived_scores": scores, "read_only_recheck": checks,
                           "sql": sql})
            if args.archived_only or len(set(checks)) != 1:
                continue
            for arm in scores:
                if arm == "first":
                    row["first_ex"] = checks[0]
                    row["first_sf_ex"] = int(bool(checks[0] and not row["first_hidden"]
                                                and row.get("first_compile_ok", True)))
                else:
                    value = row["arms"][arm]
                    value["ex"] = checks[0]
                    value["sf_ex"] = int(bool(checks[0] and value["compile_ok"] and not value["hidden"]))
    if not args.archived_only:
        sensitivity = result_dir / "consistent_sql_sensitivity"
        write_jsonl(sensitivity / "results/per_question.jsonl", rows)
        summarize(sensitivity, rows)
    write_json(result_dir / ("archived_sql_recheck.json" if args.archived_only else "same_sql_recheck.json"), review)
    print(json.dumps(review, ensure_ascii=False), flush=True)


parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
parser.add_argument("--db-root", type=Path, required=True)
parser.add_argument("--archived-only", action="store_true")
if __name__ == "__main__":
    recheck(parser.parse_args())
