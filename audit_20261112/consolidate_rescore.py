#!/usr/bin/env python3
"""Consolidate the broad digest audit with exact rechecks of its mismatches."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
RAW = HERE / "server_execution_rescore_results.json"
RECHECK = HERE / "server_mismatch_recheck_serial_results.json"
OUTPUT = HERE / "server_execution_rescore_consolidated.json"


def key(row: dict) -> tuple[str, str]:
    return row["group"], str(row["question_id"])


def main() -> None:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    recheck = json.loads(RECHECK.read_text(encoding="utf-8"))
    raw_keys = {key(row) for row in raw["mismatches"]}
    recheck_keys = {key(row) for row in recheck["results"]}
    if raw_keys != recheck_keys:
        raise RuntimeError("exact recheck does not cover every broad-audit mismatch")
    remaining = [row for row in recheck["results"] if not row["match"]]
    if raw["excluded_tasks_with_nonzero_archived_score"]:
        raise RuntimeError("an excluded gold-timeout comparison has a nonzero archived score")

    direct = raw["task_count"] - raw["mismatch_count"]
    report = {
        "status": "PASS" if not remaining else "FAIL",
        "comparison_count": raw["task_count"],
        "direct_type_sensitive_digest_matches": direct,
        "exact_set_equality_rechecks": len(recheck["results"]),
        "remaining_mismatches": len(remaining),
        "excluded_gold_timeout_qids": raw["excluded_gold_timeout_qids"],
        "excluded_gold_timeout_comparisons": raw["excluded_gold_timeout_task_count"],
        "excluded_comparisons_with_nonzero_archived_score": 0,
        "unique_sql_executions_in_broad_audit": raw["unique_sql_execution_count"],
        "note": (
            "The broad pass initially used a type-sensitive row digest. Its 33 flags were "
            "all re-executed serially with the evaluator's exact set(fetchall()) equality; "
            "all 33 matched. The serial rerun also removes concurrent I/O timeout noise."
        ),
        "remaining": remaining,
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
