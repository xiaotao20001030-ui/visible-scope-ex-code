"""Plan a schema edit from the visible schema and SQLite evidence."""

from __future__ import annotations

import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

LEGACY = Path(__file__).resolve().parents[1] / "experiments/06_Adaptive_Schema_Repair"
sys.path.insert(0, str(LEGACY))
from common import canonical_column, resolve_missing_identifier, schema_text


MAX_ADDED_COLUMNS = 4
READ_ACTIONS = {
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
}
FILE_FUNCTIONS = {"load_extension", "readfile", "writefile", "fts3_tokenizer"}


def inspect_sql(connection, catalog, sql):
    """Compile a single read-only query and retain unresolved catalog accesses."""
    reads, table_reads, unresolved = set(), set(), set()
    denied = False

    def authorize(action, first, second, database, _source):
        nonlocal denied
        if action not in READ_ACTIONS or (
            action == sqlite3.SQLITE_FUNCTION and (second or "").casefold() in FILE_FUNCTIONS
        ):
            denied = True
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_READ:
            resolved = canonical_column(catalog, first, second)
            if database == "main" and resolved:
                reads.add(resolved)
            elif database == "main" and first and not second and first.casefold() in catalog["physical_tables"]:
                table_reads.add(first.casefold())
            else:
                unresolved.add(f"{database or '?'}.{first or '?'}.{second or '*'}")
        return sqlite3.SQLITE_OK

    connection.set_authorizer(authorize)
    error = None
    try:
        if not re.match(r"\s*(?:SELECT|WITH)\b", sql, flags=re.IGNORECASE):
            denied = True
            raise sqlite3.OperationalError("expected one SELECT or WITH query")
        connection.execute("EXPLAIN " + sql).close()
    except sqlite3.Error as issue:
        error = str(issue)
    finally:
        connection.set_authorizer(None)
    return {"compiled": error is None, "error": error, "denied": denied,
            "reads": sorted(reads), "table_reads": sorted(table_reads),
            "unresolved": sorted(unresolved)}


def edited_schema(original, required, reads, ranking, catalog, count, budget):
    """Find a complete, budget-feasible edit or return the original schema."""
    candidates = set(required) - original
    if len(candidates) > MAX_ADDED_COLUMNS:
        return None
    selected = original | candidates
    primary_keys = {r["canonical"] for r in catalog["columns"].values() if r["primary_key"]}
    protected = set(reads) | candidates | (original & primary_keys)
    positions = {name.casefold(): index for index, name in enumerate(ranking)}

    def table(name):
        return name.split(".", 1)[0].casefold()

    while count(schema_text(selected, catalog)) > budget:
        table_sizes = Counter(map(table, selected))
        removable = {name for name in original & selected
                     if name not in protected and table_sizes[table(name)] > 1}
        if not removable:
            return None
        selected.remove(max(removable, key=lambda name: (positions.get(name.casefold(), len(positions)),
                                                         name.casefold(), name)))
    return selected


def propose(connection, catalog, visible, ranking, sql, count, budget=320):
    """Return an edit, an unchanged query, or one reserved generation request."""
    if budget <= 0:
        raise ValueError("the schema token budget must be positive")
    original = set(visible)
    original_tokens = count(schema_text(original, catalog))
    probe = inspect_sql(connection, catalog, sql)
    hidden = sorted(set(probe["reads"]) - original)
    visible_tables = {name.split(".", 1)[0].casefold() for name in original}
    uncovered_tables = sorted(set(probe["table_reads"]) - visible_tables)
    context = dict(original_tokens=original_tokens, budget=budget, probe=probe,
                   hidden=hidden, uncovered_tables=uncovered_tables)

    def result(action, reason, target=None):
        selected = original if target is None else target
        return dict(context, action=action, reason=reason,
                    columns=sorted(selected, key=str.casefold),
                    added=sorted(selected - original, key=str.casefold),
                    removed=sorted(original - selected, key=str.casefold),
                    proposed_tokens=count(schema_text(selected, catalog)),
                    sql=sql if action in {"retain", "reconcile"} else None,
                    new_generation_calls=int(action == "retry"))

    if probe["denied"] or probe["unresolved"] or uncovered_tables:
        return result("defer", "unresolved or unsupported access")
    if probe["compiled"]:
        if not hidden:
            decision = "retain" if original_tokens <= budget else "defer"
            reason = "visible physical reads" if decision == "retain" else "original schema exceeds budget"
            return result(decision, reason)
        needed, decision = hidden, "reconcile"
        reason = "compiled SQL already resolves the hidden physical reads"
    else:
        needed = [name for name in resolve_missing_identifier(probe["error"], catalog)
                  if name not in original]
        if len(needed) != 1:
            return result("defer", "no unique missing column in SQLite feedback")
        decision, reason = "retry", "SQLite identifies one absent catalog column"
    selected = edited_schema(original, needed, probe["reads"], ranking, catalog, count, budget)
    if selected is None:
        return result("defer", "the complete edit does not fit the token budget")
    return result(decision, reason, selected)
