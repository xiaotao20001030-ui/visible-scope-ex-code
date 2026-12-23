#!/usr/bin/env python3
"""Diagnose gold-query failures found by the server database audit."""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from pathlib import Path


BIRD_QIDS = {"518", "701", "1131"}
SPIDER_INDICES = {455, 456}


def run(path: Path, sql: str, timeout: float, bytes_text: bool = False) -> dict:
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, cached_statements=0)
    conn.execute("PRAGMA query_only=ON")
    if bytes_text:
        conn.text_factory = bytes
    started = time.monotonic()
    conn.set_progress_handler(lambda: int(time.monotonic() - started > timeout), 10000)
    try:
        rows = conn.execute(sql).fetchall()
        return {
            "ok": True,
            "elapsed_seconds": time.monotonic() - started,
            "row_count": len(rows),
            "error": None,
        }
    except Exception as exc:
        return {
            "ok": False,
            "elapsed_seconds": time.monotonic() - started,
            "row_count": None,
            "error": f"{type(exc).__name__}: {str(exc)[:300]}",
        }
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bird-dev", type=Path, required=True)
    parser.add_argument("--bird-db-root", type=Path, required=True)
    parser.add_argument("--spider-dev", type=Path, required=True)
    parser.add_argument("--spider-db-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bird-timeout", type=float, default=180.0)
    args = parser.parse_args()

    bird = json.loads(args.bird_dev.read_text())
    spider = json.loads(args.spider_dev.read_text())
    result = {
        "bird_timeout_seconds": args.bird_timeout,
        "bird": [],
        "spider": [],
    }
    for row in bird:
        qid = str(row["question_id"])
        if qid not in BIRD_QIDS:
            continue
        db = args.bird_db_root / row["db_id"] / f"{row['db_id']}.sqlite"
        item = {
            "question_id": qid,
            "db_id": row["db_id"],
            "sql": row["SQL"],
            "at_extended_timeout": run(db, row["SQL"], args.bird_timeout),
        }
        result["bird"].append(item)
        print(f"BIRD q{qid}: {item['at_extended_timeout']}", flush=True)

    for index, row in enumerate(spider):
        if index not in SPIDER_INDICES:
            continue
        db = args.spider_db_root / row["db_id"] / f"{row['db_id']}.sqlite"
        item = {
            "question_id": str(index),
            "db_id": row["db_id"],
            "sql": row["query"],
            "default_text_factory": run(db, row["query"], 30.0),
            "bytes_text_factory": run(db, row["query"], 30.0, bytes_text=True),
        }
        result["spider"].append(item)
        print(f"Spider q{index}: bytes={item['bytes_text_factory']}", flush=True)

    result["interpretation"] = {
        "bird_extended_timeout_successes": sum(
            row["at_extended_timeout"]["ok"] for row in result["bird"]
        ),
        "spider_bytes_successes": sum(
            row["bytes_text_factory"]["ok"] for row in result["spider"]
        ),
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["interpretation"], indent=2), flush=True)


if __name__ == "__main__":
    main()
