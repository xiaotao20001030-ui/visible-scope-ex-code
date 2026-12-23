#!/usr/bin/env python3
"""Shared, label-free inference utilities for E13."""

from __future__ import annotations

import json
import re
import sqlite3
import time
from collections import defaultdict
from pathlib import Path
from typing import Iterable


WRITE_ACTIONS = {
    getattr(sqlite3, name)
    for name in (
        "SQLITE_CREATE_INDEX", "SQLITE_CREATE_TABLE", "SQLITE_CREATE_TEMP_INDEX",
        "SQLITE_CREATE_TEMP_TABLE", "SQLITE_CREATE_TEMP_TRIGGER", "SQLITE_CREATE_TEMP_VIEW",
        "SQLITE_CREATE_TRIGGER", "SQLITE_CREATE_VIEW", "SQLITE_DELETE", "SQLITE_DROP_INDEX",
        "SQLITE_DROP_TABLE", "SQLITE_DROP_TEMP_INDEX", "SQLITE_DROP_TEMP_TABLE",
        "SQLITE_DROP_TEMP_TRIGGER", "SQLITE_DROP_TEMP_VIEW", "SQLITE_DROP_TRIGGER",
        "SQLITE_DROP_VIEW", "SQLITE_INSERT", "SQLITE_ALTER_TABLE", "SQLITE_REINDEX",
        "SQLITE_ANALYZE", "SQLITE_ATTACH", "SQLITE_DETACH", "SQLITE_UPDATE",
    )
    if hasattr(sqlite3, name)
}


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)


def database_path(db_root: Path, db_id: str) -> Path:
    candidates = (
        db_root / db_id / f"{db_id}.sqlite",
        db_root / db_id / "sqlite" / f"{db_id}.sqlite",
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"No SQLite database for {db_id} below {db_root}")


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def open_read_only(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True,
                                 cached_statements=0, timeout=5)
    connection.execute("PRAGMA query_only=ON")
    return connection


def load_catalog(connection: sqlite3.Connection) -> dict:
    objects = connection.execute(
        "SELECT name, type FROM sqlite_master WHERE type IN ('table','view') "
        "AND name NOT LIKE 'sqlite_%' ORDER BY lower(name), name"
    ).fetchall()
    physical_tables = {name for name, kind in objects if kind == "table"}
    columns = {}
    by_unqualified = defaultdict(list)
    table_columns = defaultdict(list)
    for table in sorted(physical_tables, key=str.lower):
        rows = connection.execute(f"PRAGMA table_info({quote_identifier(table)})").fetchall()
        for _cid, column, typ, _notnull, _default, primary_key in rows:
            canonical = f"{table}.{column}"
            record = {
                "canonical": canonical,
                "table": table,
                "column": column,
                "type": typ or "TEXT",
                "primary_key": bool(primary_key),
            }
            columns[(table.casefold(), column.casefold())] = record
            by_unqualified[column.casefold()].append(record)
            table_columns[table.casefold()].append(record)
    return {
        "columns": columns,
        "by_unqualified": dict(by_unqualified),
        "physical_tables": {x.casefold() for x in physical_tables},
        "table_columns": dict(table_columns),
    }


def canonical_column(catalog: dict, table: str | None, column: str | None) -> str | None:
    if not table or not column:
        return None
    record = catalog["columns"].get((table.casefold(), column.casefold()))
    return record["canonical"] if record else None


def safe_explain(connection: sqlite3.Connection, catalog: dict, sql: str) -> dict:
    """Compile a candidate read-only and record SQLite-resolved physical column reads."""
    physical_reads = set()
    table_only_reads = set()
    denied_action = None

    def authorizer(action, arg1, arg2, _database, _source):
        nonlocal denied_action
        if action in WRITE_ACTIONS:
            denied_action = int(action)
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_READ:
            resolved = canonical_column(catalog, arg1, arg2)
            if resolved:
                physical_reads.add(resolved)
            elif arg1 and arg1.casefold() in catalog["physical_tables"] and not arg2:
                table_only_reads.add(arg1)
        return sqlite3.SQLITE_OK

    connection.set_authorizer(authorizer)
    try:
        if not (sql or "").strip():
            raise sqlite3.OperationalError("empty SQL")
        connection.execute("EXPLAIN " + sql).fetchall()
        ok, error = True, None
    except Exception as exception:  # the exact SQLite message is an allowed controller input
        ok, error = False, f"{type(exception).__name__}: {exception}"
    finally:
        connection.set_authorizer(None)
    return {
        "compile_ok": ok,
        "error": error,
        "denied_write_action": denied_action,
        "physical_reads": sorted(physical_reads, key=str.casefold),
        "table_only_reads": sorted(table_only_reads, key=str.casefold),
    }


def safe_execution_feedback(connection: sqlite3.Connection, sql: str,
                            timeout_seconds: float = 2.0) -> dict:
    """Run one read-only attempt, expose no rows, and never equate success with correctness."""
    denied_action = None
    deadline = time.monotonic() + timeout_seconds

    def authorizer(action, _arg1, _arg2, _database, _source):
        nonlocal denied_action
        if action in WRITE_ACTIONS:
            denied_action = int(action)
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    def progress():
        return 1 if time.monotonic() > deadline else 0

    connection.set_authorizer(authorizer)
    connection.set_progress_handler(progress, 10_000)
    try:
        if not (sql or "").strip():
            raise sqlite3.OperationalError("empty SQL")
        cursor = connection.execute(sql)
        cursor.fetchone()
        ok, error = True, None
    except Exception as exception:
        ok, error = False, f"{type(exception).__name__}: {exception}"
    finally:
        connection.set_progress_handler(None, 0)
        connection.set_authorizer(None)
    return {
        "execution_ok": ok,
        "error": error,
        "denied_write_action": denied_action,
        "timeout_seconds": timeout_seconds,
    }


def words(text: str) -> set[str]:
    expanded = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text or "")
    return {part for part in re.split(r"[^a-z0-9]+", expanded.casefold()) if len(part) > 1}


def lexical_score(context: str, canonical: str) -> float:
    table, column = canonical.split(".", 1)
    context_words = words(context)
    column_words = words(column)
    if not column_words:
        return 0.0
    coverage = len(context_words & column_words) / len(column_words)
    compact_context = re.sub(r"[^a-z0-9]+", "", context.casefold())
    compact_column = re.sub(r"[^a-z0-9]+", "", column.casefold())
    exact = 1.0 if compact_column and compact_column in compact_context else 0.0
    table_bonus = 0.05 if words(table) & context_words else 0.0
    return min(1.0, max(coverage, exact) + table_bonus)


def render_line(record: dict) -> str:
    text = f"table {record['table']}; column {record['column']}; type {record['type']};"
    if record["primary_key"]:
        text += " primary key"
    return text


def schema_text(columns: Iterable[str], catalog: dict) -> str:
    records = catalog["columns"]
    lines = []
    for canonical in sorted(set(columns), key=str.casefold):
        table, column = canonical.split(".", 1)
        record = records.get((table.casefold(), column.casefold()))
        if record is None:
            raise KeyError(f"Catalog does not contain {canonical}")
        lines.append(render_line(record))
    return "\n".join(lines)


def resolve_missing_identifier(error: str | None, catalog: dict) -> list[str]:
    if not error:
        return []
    matches = re.findall(r"no such column:\s*([^\n]+)", error, flags=re.IGNORECASE)
    resolved = []
    for raw in matches:
        value = raw.strip().strip("`\"[]'")
        if "." in value:
            table, column = value.rsplit(".", 1)
            exact = canonical_column(catalog, table.strip("`\"[]"), column.strip("`\"[]"))
            if exact:
                resolved.append(exact)
                continue
        candidates = catalog["by_unqualified"].get(value.casefold(), [])
        if len(candidates) == 1:
            resolved.append(candidates[0]["canonical"])
    return sorted(set(resolved), key=str.casefold)

