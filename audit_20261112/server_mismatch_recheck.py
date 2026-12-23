#!/usr/bin/env python3
"""Recheck rescore mismatches with the evaluator's exact Python set equality."""

from __future__ import annotations

import argparse
import importlib.util
import json
import multiprocessing as mp
import sqlite3
import time
from pathlib import Path


TIMEOUT = 30.0


def load_rescore_module(path: Path):
    spec = importlib.util.spec_from_file_location("server_execution_rescore", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def worker(task: dict) -> dict:
    conn = sqlite3.connect(Path(task["db_path"]).resolve().as_uri() + "?mode=ro",
                           uri=True, cached_statements=0)
    conn.execute("PRAGMA query_only=ON")
    started = time.monotonic()
    conn.set_progress_handler(lambda: int(time.monotonic() - started > TIMEOUT), 10000)
    try:
        predicted = set(conn.execute(task["predicted_sql"] or "").fetchall())
        gold = set(conn.execute(task["gold_sql"]).fetchall())
        observed = int(predicted == gold)
        error = None
        result_types = {
            "predicted": sorted({tuple(type(value).__name__ for value in row) for row in predicted}),
            "gold": sorted({tuple(type(value).__name__ for value in row) for row in gold}),
        }
    except Exception as exc:
        observed = 0
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        result_types = None
    finally:
        conn.close()
    expected = int(task["expected"])
    return {
        "group": task["group"],
        "question_id": task["question_id"],
        "expected": expected,
        "observed": observed,
        "match": observed == expected,
        "elapsed_seconds": time.monotonic() - started,
        "result_types": result_types,
        "error": error,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-root", type=Path, required=True)
    parser.add_argument("--bird-db-root", type=Path, required=True)
    parser.add_argument("--rescore-script", type=Path, required=True)
    parser.add_argument("--mismatch-json", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    module = load_rescore_module(args.rescore_script)
    tasks = module.build_tasks(args.experiment_root, args.bird_db_root)
    lookup = {(task["group"], task["question_id"]): task for task in tasks}
    mismatches = json.loads(args.mismatch_json.read_text())["mismatches"]
    selected = []
    for row in mismatches:
        key = (row["group"], str(row["question_id"]))
        if key not in lookup:
            raise KeyError(key)
        selected.append(lookup[key])
    if len(selected) != len(mismatches):
        raise RuntimeError("mismatch selection coverage failure")

    with mp.Pool(args.workers) as pool:
        results = list(pool.imap_unordered(worker, selected, chunksize=1))
    results.sort(key=lambda row: (row["group"], int(row["question_id"])))
    failures = [row for row in results if not row["match"]]
    report = {
        "status": "PASS" if not failures else "FAIL",
        "rechecked": len(results),
        "remaining_mismatches": len(failures),
        "method": "same connection; prediction then gold; Python set(fetchall()) equality; 30 s progress timeout",
        "results": results,
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "rechecked": report["rechecked"],
        "remaining_mismatches": report["remaining_mismatches"],
        "output": str(args.output),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
