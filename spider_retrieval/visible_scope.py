#!/usr/bin/env python3
"""Audit SQL against a recorded schema block on an immutable SQLite snapshot."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys
import time

# Positive allowlist for functions used by this task. No extension loading or UDFs.
FUNCTIONS = set("""
abs acos acosh asin asinh atan atan2 atanh avg ceil ceiling char coalesce concat
concat_ws cos cosh count cume_dist date datetime degrees dense_rank exp first_value
floor format glob group_concat hex if ifnull iif instr julianday lag last_value
lead length like likelihood likely ln log log10 log2 lower ltrim max min mod nth_value
ntile nullif octet_length percent_rank pi pow power printf radians rank replace round
row_number rtrim sign sin sinh soundex sqrt strftime string_agg substr substring sum
tan tanh time timediff total trim typeof unicode unixepoch unlikely upper
""".split())
ALLOW = {sqlite3.SQLITE_SELECT, getattr(sqlite3, "SQLITE_RECURSIVE", 33)}
# SQLite's default identifier comparison folds ASCII letters only.
LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")

# SQLite can omit implicit join-key callbacks for USING and NATURAL.
# Skip comments, quoted identifiers and string literals before checking tokens.
NONCODE = re.compile(r"""--[^\n]*|/\*.*?(?:\*/|\Z)|'(?:''|[^'])*'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]""", re.S)
IMPLICIT_JOIN = re.compile(r"\b(?:NATURAL|USING)\b", re.I)


def fold(s):
    return s.translate(LOWER)


def open_snapshot(path):
    path = Path(path).resolve(strict=True)
    for suffix in ("-wal", "-journal"):
        side = Path(str(path) + suffix)
        if side.exists() and side.stat().st_size:
            raise ValueError("Supply a frozen database without a WAL or journal")
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True,
                           cached_statements=0, timeout=5)
    conn.execute("PRAGMA query_only=ON")
    conn.execute("PRAGMA trusted_schema=OFF")
    if hasattr(conn, "setlimit"):
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 8 * 1024 * 1024)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 128 * 1024)
        conn.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 400)
    return conn


class Audit:
    """One reusable auditor for one trusted, immutable ordinary-table database."""
    def __init__(self, conn, timeout=30, max_rows=1_000_000, max_bytes=128*1024*1024):
        self.conn = conn
        self.timeout, self.max_rows, self.max_bytes = timeout, max_rows, max_bytes
        self.tables, self.columns, self.names = {}, {}, {}
        rows = conn.execute("SELECT name,sql FROM sqlite_schema WHERE type='table'").fetchall()
        for t, ddl in rows:
            if fold(t).startswith("sqlite_"):
                continue
            if re.match(r"(?i)^CREATE\s+VIRTUAL\s+TABLE\b", ddl or ""):
                raise ValueError("Virtual tables are outside this tool's scope")
            self.tables[fold(t)] = t
            q = '"' + t.replace('"', '""') + '"'
            for info in conn.execute("PRAGMA table_xinfo(" + q + ")"):
                c = info[1]
                if info[6] != 0 or not c:
                    raise ValueError("Use plain tables with nonempty column names")
                pair = (fold(t), fold(c))
                self.columns[pair] = (t, c)
                self.names.setdefault(fold(t + "." + c), []).append(pair)

    def scope(self, columns, tables):
        if not isinstance(columns, list) or not isinstance(tables, list):
            raise ValueError("Scope fields must be arrays")
        shown, shown_tables = set(), set()
        for t in tables:
            if not isinstance(t, str) or fold(t) not in self.tables:
                raise ValueError(f"Unknown table marker {t!r}")
            shown_tables.add(fold(t))
        for c in columns:
            if isinstance(c, str):
                candidates = self.names.get(fold(c), [])
                if len(candidates) != 1:
                    raise ValueError(f"Unknown or ambiguous column {c!r}. Use a [table, column] pair")
                pair = candidates[0]
            elif isinstance(c, (list, tuple)) and len(c) == 2 and all(isinstance(k, str) for k in c):
                pair = tuple(map(fold, c))
                if pair not in self.columns:
                    raise ValueError(f"Unknown column {c!r}")
            else:
                raise ValueError("Use qualified names or [table, column] pairs")
            shown.add(pair)
            shown_tables.add(pair[0])
        return shown, shown_tables

    def run(self, sql, *, scope=None, explain=False):
        reads, table_reads, unknown = set(), set(), set()
        blocked, unsupported = [], []
        deadline = time.monotonic() + self.timeout

        def authorize(action, a, b, database, source):
            if action in ALLOW:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and fold(b or "") in FUNCTIONS:
                return sqlite3.SQLITE_OK
            if action != sqlite3.SQLITE_READ or database not in (None, "main"):
                unsupported.append((action, a, b))
                return sqlite3.SQLITE_DENY
            t, c = fold(a or ""), fold(b or "")
            if t not in self.tables:
                unsupported.append(("unknown_table_or_view", a))
                return sqlite3.SQLITE_DENY
            if not c:
                table_reads.add(t)
                within = scope is None or t in scope[1]
            elif c != "rowid" and (t, c) in self.columns:
                reads.add((t, c))
                within = scope is None or (t, c) in scope[0]
            else:
                # SQLite can emit ROWID for both hidden and declared rowids.
                # Accept an INTEGER PRIMARY KEY alias only by its resolved name.
                unknown.add((a, b))
                within = scope is None
            if not within:
                blocked.append((a, b))
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        rows = set()
        status, error = "ok", None
        self.conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 10_000)
        self.conn.set_authorizer(authorize)
        try:
            if not isinstance(sql, str) or not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I):
                raise ValueError("Expected a SELECT or WITH query")
            if (explain or scope is not None) and IMPLICIT_JOIN.search(NONCODE.sub(" ", sql)):
                unsupported.append(("implicit_join",))
                raise ValueError("Implicit join keys require an explicit ON clause for auditing")
            with closing(self.conn.execute(("EXPLAIN " if explain else "") + sql)) as cursor:
                if not explain:
                    size = 0
                    for n, row in enumerate(cursor, 1):
                        size += sys.getsizeof(row) + sum(map(sys.getsizeof, row))
                        if n > self.max_rows or size > self.max_bytes:
                            raise OverflowError("result budget exceeded")
                        if time.monotonic() > deadline:
                            raise TimeoutError("deadline exceeded")
                        rows.add(row)
        except (sqlite3.Error, OverflowError, TimeoutError, ValueError) as exc:
            rows = None
            error = str(exc)
            status = ("denied" if blocked else "unsupported" if unsupported else
                      "timeout" if isinstance(exc, TimeoutError) or error == "interrupted" else
                      "resource_limit" if isinstance(exc, OverflowError) else "error")
        finally:
            self.conn.set_authorizer(None)
            self.conn.set_progress_handler(None, 0)
        return rows, {"status": status, "error": error,
                      "reads": sorted(self.columns[p] for p in reads),
                      "table_only": sorted(self.tables[t] for t in table_reads),
                      "unresolved": sorted(unknown), "blocked": blocked}

    def score(self, item):
        columns, tables = self.scope(item["visible_columns"], item.get("visible_tables", []))
        reference, gold = self.run(item["reference_sql"])
        if reference is None or gold["unresolved"]:
            raise ValueError(f"Unscorable reference query ({gold})")
        sql = item["predicted_sql"]
        _, audit = self.run(sql, explain=True)
        predicted, ordinary = self.run(sql)
        ex = int(predicted is not None and predicted == reference)
        hidden = [(t,c) for t,c in audit["reads"] if (fold(t),fold(c)) not in columns]
        hidden_t = [t for t in audit["table_only"] if fold(t) not in tables]
        vs = int(ex and audit["status"] == "ok" and not audit["unresolved"]
                 and not hidden and not hidden_t)
        replay, replay_ex = {"status": "skipped"}, None
        if ex:
            enforced, replay = self.run(sql, scope=(columns, tables))
            replay_ex = int(enforced is not None and enforced == reference)
        return {"id":item.get("id"), "ordinary_ex":ex, "visible_scope_ex":vs,
                "replay_ex":replay_ex, "agreement":replay_ex == vs if ex else None,
                "hidden_columns":hidden, "hidden_tables":hidden_t, "reference":gold,
                "ordinary":ordinary, "audit":audit, "replay":replay}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database", type=Path)
    p.add_argument("cases", type=Path, help="One JSON object per line")
    p.add_argument("--timeout", type=float, default=30)
    p.add_argument("--max-rows", type=int, default=1_000_000)
    args = p.parse_args()
    failures = 0
    with closing(open_snapshot(args.database)) as conn, args.cases.open(encoding="utf8") as src:
        auditor = Audit(conn, args.timeout, args.max_rows)
        for number, line in enumerate(src, 1):
            if not line.strip():
                continue
            try:
                record = auditor.score(json.loads(line))
                failures += int(record["agreement"] is False)
            except (KeyError, ValueError, TypeError) as exc:
                failures += 1
                record = {"line":number, "input_error":str(exc)}
            print(json.dumps(record, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
