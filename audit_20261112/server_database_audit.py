#!/usr/bin/env python3
"""Read-only server audit for database hashes, SQLite integrity, and gold SQL."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import time
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_readonly(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, cached_statements=0)
    conn.execute("PRAGMA query_only=ON")
    return conn


def execute_gold(
    path: Path,
    sql: str,
    timeout: float = 30.0,
    bytes_text: bool = False,
) -> tuple[bool, str | None, int | None]:
    conn = open_readonly(path)
    if bytes_text:
        # Spider's official evaluator uses byte-valued text to tolerate the
        # legacy non-UTF-8 rows present in databases such as wta_1.
        conn.text_factory = bytes
    started = time.monotonic()
    conn.set_progress_handler(lambda: int(time.monotonic() - started > timeout), 10000)
    try:
        rows = conn.execute(sql).fetchall()
        return True, None, len(rows)
    except Exception as exc:
        return False, f"{type(exc).__name__}: {str(exc)[:300]}", None
    finally:
        conn.close()


def audit_databases(paths: dict[str, Path]) -> list[dict]:
    records = []
    for db_id, path in sorted(paths.items()):
        record = {"db_id": db_id, "path": str(path), "exists": path.is_file()}
        if path.is_file():
            record["size_bytes"] = path.stat().st_size
            record["sha256"] = sha256(path)
            conn = open_readonly(path)
            try:
                record["quick_check"] = [row[0] for row in conn.execute("PRAGMA quick_check").fetchall()]
                record["user_version"] = conn.execute("PRAGMA user_version").fetchone()[0]
                record["table_count"] = conn.execute(
                    "SELECT COUNT(*) FROM sqlite_master WHERE type IN ('table','view')"
                ).fetchone()[0]
            finally:
                conn.close()
        records.append(record)
    return records


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bird-dev", type=Path, required=True)
    parser.add_argument("--bird-db-root", type=Path, required=True)
    parser.add_argument("--spider-dev", type=Path, required=True)
    parser.add_argument("--spider-db-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    bird_dev = json.loads(args.bird_dev.read_text())
    spider_dev = json.loads(args.spider_dev.read_text())
    bird_ids = sorted({row["db_id"] for row in bird_dev})
    spider_ids = sorted({row["db_id"] for row in spider_dev})
    bird_paths = {db_id: args.bird_db_root / db_id / f"{db_id}.sqlite" for db_id in bird_ids}
    spider_paths = {db_id: args.spider_db_root / db_id / f"{db_id}.sqlite" for db_id in spider_ids}

    result = {
        "bird": {"question_count": len(bird_dev), "database_count": len(bird_ids)},
        "spider": {"question_count": len(spider_dev), "database_count": len(spider_ids)},
    }
    result["bird"]["databases"] = audit_databases(bird_paths)
    result["spider"]["databases"] = audit_databases(spider_paths)

    bird_failures = []
    for row in bird_dev:
        ok, error, count = execute_gold(bird_paths[row["db_id"]], row["SQL"])
        if not ok:
            bird_failures.append({"question_id": str(row["question_id"]), "db_id": row["db_id"], "error": error})
    result["bird"]["gold_execution"] = {
        "attempted": len(bird_dev),
        "success": len(bird_dev) - len(bird_failures),
        "failures": bird_failures,
    }

    spider_failures = []
    for index, row in enumerate(spider_dev):
        ok, error, count = execute_gold(
            spider_paths[row["db_id"]], row["query"], bytes_text=True
        )
        if not ok:
            spider_failures.append({"question_id": str(index), "db_id": row["db_id"], "error": error})
    result["spider"]["gold_execution"] = {
        "attempted": len(spider_dev),
        "success": len(spider_dev) - len(spider_failures),
        "failures": spider_failures,
    }

    result["status"] = "PASS" if (
        not bird_failures
        and not spider_failures
        and all(row.get("quick_check") == ["ok"] for row in result["bird"]["databases"] + result["spider"]["databases"])
    ) else "FAIL"
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "bird_databases": len(result["bird"]["databases"]),
        "bird_gold_failures": len(bird_failures),
        "spider_databases": len(result["spider"]["databases"]),
        "spider_gold_failures": len(spider_failures),
        "output": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()

