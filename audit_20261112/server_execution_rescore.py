#!/usr/bin/env python3
"""Independent read-only re-execution of the paper's key BIRD predictions."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import pickle
import sqlite3
import struct
import time
from collections import Counter, defaultdict
from pathlib import Path


CONNECTIONS: dict[str, sqlite3.Connection] = {}
TIMEOUT = 30.0


def jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def connection(path: str) -> sqlite3.Connection:
    if path not in CONNECTIONS:
        conn = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, cached_statements=0)
        conn.execute("PRAGMA query_only=ON")
        CONNECTIONS[path] = conn
    return CONNECTIONS[path]


def normalize_sqlite_value(value):
    """Canonicalize values using the equality semantics of Python row tuples.

    The official BIRD evaluator compares ``set(fetchall())``.  In Python,
    integer 1 and floating-point 1.0 compare equal, so type-sensitive pickle
    bytes cannot be hashed directly.
    """
    if value is None:
        return ("none",)
    if isinstance(value, bool):
        return ("number", int(value), 1)
    if isinstance(value, int):
        return ("number", value, 1)
    if isinstance(value, float):
        if math.isnan(value):
            return ("nan", struct.pack(">d", value))
        numerator, denominator = value.as_integer_ratio()
        return ("number", numerator, denominator)
    if isinstance(value, str):
        return ("text", value)
    if isinstance(value, bytes):
        return ("blob", value)
    return (type(value).__name__, pickle.dumps(value, protocol=4))


def execute_digest(conn: sqlite3.Connection, sql: str) -> tuple[str, int]:
    started = time.monotonic()
    conn.set_progress_handler(lambda: int(time.monotonic() - started > TIMEOUT), 10000)
    try:
        rows = set(conn.execute(sql).fetchall())
        encoded = sorted(
            pickle.dumps(tuple(normalize_sqlite_value(value) for value in row), protocol=4)
            for row in rows
        )
        digest = hashlib.sha256()
        for row in encoded:
            digest.update(len(row).to_bytes(8, "big"))
            digest.update(row)
        return digest.hexdigest(), len(rows)
    finally:
        conn.set_progress_handler(None, 0)


def sql_worker(job: tuple[int, str, str]) -> dict:
    job_id, db_path, sql = job
    conn = connection(db_path)
    started = time.monotonic()
    try:
        digest, row_count = execute_digest(conn, sql or "")
        error = None
    except Exception as exc:
        digest = None
        row_count = None
        error = f"{type(exc).__name__}: {str(exc)[:200]}"
    return {
        "job_id": job_id,
        "digest": digest,
        "row_count": row_count,
        "elapsed_seconds": time.monotonic() - started,
        "error": error,
    }


def grouped_variants(rows: list[dict]) -> dict[str, dict[str, dict]]:
    output: dict[str, dict[str, dict]] = defaultdict(dict)
    for row in rows:
        output[row["perturbation"]["family"]][str(row["question_id"])] = row
    return output


def add_tasks(
    tasks: list[dict],
    name: str,
    model: str,
    families: list[str],
    variants: dict[str, dict[str, dict]],
    predictions: dict[str, dict],
    expected: dict[str, dict[str, int]],
    dev: dict[str, dict],
    db_root: Path,
) -> None:
    for family in families:
        for qid in sorted(variants[family], key=int):
            variant = variants[family][qid]
            prediction = predictions[variant["variant_id"]]
            source = dev[qid]
            tasks.append({
                "group": f"{name}/{model}/{family}",
                "question_id": qid,
                "db_path": str(db_root / source["db_id"] / f"{source['db_id']}.sqlite"),
                "predicted_sql": prediction.get("predicted_sql") or "",
                "gold_sql": source["SQL"],
                "expected": int(expected[family][qid]),
            })


def build_tasks(root: Path, bird_db_root: Path) -> list[dict]:
    bird_root = root.parent / "MINIDEV"
    dev_rows = json.loads((bird_root / "dev_1534_20251106.json").read_text())
    dev = {str(row["question_id"]): row for row in dev_rows}
    core = root / "schema_analysis_20261105"
    hard = root / "hard_distractor_20261108"
    missing = root / "missing_column_audit_20261109"
    e3 = root / "e3_rerun_20261107"
    reviewer = root / "reviewer_followup_20261110"
    tasks: list[dict] = []

    dose_variants = grouped_variants(jsonl(core / "dose.jsonl"))
    dose_expected = json.loads((core / "results/dose_per_question.json").read_text())
    dose_families = ["oracle", "add5", "add10", "add20", "add50", "drop1", "drop2", "drop4"]
    for model in ("qwen3_0_6b", "qwen2_5_coder_1_5b"):
        predictions = {row["variant_id"]: row for row in jsonl(core / f"predictions/dose/{model}.jsonl")}
        add_tasks(tasks, "core_dose", model, dose_families, dose_variants, predictions, dose_expected[model], dev, bird_db_root)

    llama_expected = json.loads((reviewer / "results/dose_core_per_question.json").read_text())["llama3_2_3b"]
    llama_predictions = {row["variant_id"]: row for row in jsonl(reviewer / "predictions/dose_core/llama3_2_3b.jsonl")}
    add_tasks(tasks, "llama_dose", "llama3_2_3b", ["oracle", "add5", "drop1"], dose_variants, llama_predictions, llama_expected, dev, bird_db_root)

    hard_variants = grouped_variants(jsonl(hard / "hard.jsonl"))
    hard_rows = json.loads((hard / "results/per_question.json").read_text())
    hard_expected: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(dict))
    for row in hard_rows:
        hard_expected[row["model"]][row["family"]][str(row["question_id"])] = int(row["correct"])
    hard_families = ["hardadd5", "lowadd5", "sameadd5"]
    for model in ("qwen3_0_6b", "qwen2_5_coder_1_5b"):
        predictions = {row["variant_id"]: row for row in jsonl(hard / f"predictions/{model}.jsonl")}
        add_tasks(tasks, "hard_distractor", model, hard_families, hard_variants, predictions, hard_expected[model], dev, bird_db_root)

    historical = grouped_variants([
        row for row in jsonl(root / "e3_selector_20261103/dev_eval/dev_variants.jsonl")
        if row["perturbation"]["family"] in {"grast256", "e3_256"}
    ])
    for model in ("qwen3_0_6b", "qwen2_5_coder_1_5b"):
        predictions = {row["variant_id"]: row for row in jsonl(e3 / f"predictions/{model}.jsonl")}
        expected = {}
        for family in ("grast256", "e3_256"):
            rows = json.loads((e3 / f"results/official/e3_v2/{model}/{family}/scores.json").read_text())
            expected[family] = {str(dev_rows[index]["question_id"]): int(row["res"]) for index, row in enumerate(rows)}
        add_tasks(tasks, "e3_unified", model, ["grast256", "e3_256"], historical, predictions, expected, dev, bird_db_root)

    missing_variants = grouped_variants(jsonl(missing / "audit_variants.jsonl"))
    union = [str(qid) for qid in json.loads((missing / "selection.json").read_text())["union_questions"]]
    for model in ("qwen3_0_6b", "qwen2_5_coder_1_5b"):
        predictions = {row["variant_id"]: row for row in jsonl(missing / f"predictions/{model}.jsonl")}
        expected = {}
        for family in ("drop1_order1", "drop1_order2", "drop1_order3"):
            rows = json.loads((missing / f"results/official/missing_audit/{model}/{family}/scores.json").read_text())
            expected[family] = {qid: int(row["res"]) for qid, row in zip(union, rows)}
        add_tasks(tasks, "missing_audit", model, list(expected), missing_variants, predictions, expected, dev, bird_db_root)

    return tasks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-root", type=Path, required=True)
    parser.add_argument("--bird-db-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=24)
    parser.add_argument(
        "--exclude-qids",
        default="518,701,1131",
        help="comma-separated BIRD question IDs whose gold SQL exceeds the official 30 s limit",
    )
    args = parser.parse_args()

    all_tasks = build_tasks(args.experiment_root, args.bird_db_root)
    excluded_qids = {item.strip() for item in args.exclude_qids.split(",") if item.strip()}
    excluded = [task for task in all_tasks if task["question_id"] in excluded_qids]
    tasks = [task for task in all_tasks if task["question_id"] not in excluded_qids]
    excluded_nonzero = [
        {key: task[key] for key in ("group", "question_id", "expected")}
        for task in excluded
        if int(task["expected"]) != 0
    ]
    key_to_id: dict[tuple[str, str], int] = {}
    sql_jobs: list[tuple[int, str, str]] = []

    def register(db_path: str, sql: str) -> int:
        key = (db_path, sql)
        if key not in key_to_id:
            key_to_id[key] = len(key_to_id)
            sql_jobs.append((key_to_id[key], db_path, sql))
        return key_to_id[key]

    for task in tasks:
        task["predicted_job_id"] = register(task["db_path"], task["predicted_sql"] or "")
        task["gold_job_id"] = register(task["db_path"], task["gold_sql"])
    print(
        f"independent comparisons: {len(tasks)}; unique SQL executions: {len(sql_jobs)} "
        f"(excluded gold-timeout comparisons: {len(excluded)})",
        flush=True,
    )
    executions: dict[int, dict] = {}
    with mp.Pool(args.workers) as pool:
        for index, result in enumerate(pool.imap_unordered(sql_worker, sql_jobs, chunksize=8), 1):
            executions[result["job_id"]] = result
            if index % 1000 == 0 or index == len(sql_jobs):
                print(f"SQL {index}/{len(sql_jobs)}", flush=True)

    results = []
    for task in tasks:
        predicted = executions[task["predicted_job_id"]]
        gold = executions[task["gold_job_id"]]
        observed = int(
            predicted["digest"] is not None
            and gold["digest"] is not None
            and predicted["digest"] == gold["digest"]
        )
        errors = []
        if predicted["error"]:
            errors.append(f"prediction={predicted['error']}")
        if gold["error"]:
            errors.append(f"gold={gold['error']}")
        expected = int(task["expected"])
        results.append({
            "group": task["group"],
            "question_id": task["question_id"],
            "expected": expected,
            "observed": observed,
            "match": observed == expected,
            "error": "; ".join(errors) or None,
        })

    by_group: dict[str, dict] = {}
    for group in sorted({row["group"] for row in results}):
        rows = [row for row in results if row["group"] == group]
        by_group[group] = {
            "n": len(rows),
            "expected_correct": sum(row["expected"] for row in rows),
            "observed_correct": sum(row["observed"] for row in rows),
            "mismatches": sum(not row["match"] for row in rows),
            "execution_errors": dict(Counter(row["error"].split(":", 1)[0] for row in rows if row["error"])),
        }
    mismatches = [row for row in results if not row["match"]]
    report = {
        "status": "PASS" if not mismatches and not excluded_nonzero else "FAIL",
        "task_count_before_gold_timeout_exclusion": len(all_tasks),
        "task_count": len(tasks),
        "excluded_gold_timeout_qids": sorted(excluded_qids, key=int),
        "excluded_gold_timeout_task_count": len(excluded),
        "excluded_tasks_with_nonzero_archived_score": excluded_nonzero,
        "unique_sql_execution_count": len(sql_jobs),
        "sql_execution_error_count": sum(row["error"] is not None for row in executions.values()),
        "group_count": len(by_group),
        "mismatch_count": len(mismatches),
        "groups": by_group,
        "mismatches": sorted(mismatches, key=lambda row: (row["group"], int(row["question_id"]))),
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "task_count": report["task_count"],
        "group_count": report["group_count"],
        "mismatch_count": report["mismatch_count"],
        "output": str(args.output),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()

