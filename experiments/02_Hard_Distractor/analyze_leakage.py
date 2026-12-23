#!/usr/bin/env python3
"""Classify remove-gold failures on B: truly unanswerable vs alternative available.

drop1 isolates one missing gold column. Every observed failure references that
column in the gold SQL. We then ask whether another table carries a same-name
column with high value overlap or a foreign-key relation, i.e. whether a join
rewrite is plausible. These are candidates for manual audit, not proof.
"""
import json
import sqlite3
from collections import Counter
from pathlib import Path

import sqlglot
from sqlglot import exp

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
RUN = BASE / "schema_analysis_20261105"
OUT = Path(__file__).resolve().parent
DB = Path("/dev/shm/minidev/dev_databases")
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def column_refs(sql):
    try:
        tree = sqlglot.parse_one(sql, read="sqlite")
    except Exception:
        return None
    aliases = {}
    for table in tree.find_all(exp.Table):
        aliases[table.alias_or_name.lower()] = table.name.lower()
    refs = set()
    for col in tree.find_all(exp.Column):
        table = aliases.get(col.table.lower(), col.table.lower())
        refs.add((table, col.name.lower()))
    return refs


def distinct(conn, table, column):
    return {r[0] for r in conn.execute(f"SELECT DISTINCT {quote(column)} FROM {quote(table)} "
                                       f"WHERE {quote(column)} IS NOT NULL")}


def main():
    labels = {str(r["question_id"]): r for r in json.loads((RUN / "split_and_labels.json").read_text())}
    scores = json.loads((RUN / "results/dose_per_question.json").read_text())
    variants = {}
    for row in jsonl(RUN / "dose.jsonl"):
        variants.setdefault(row["perturbation"]["family"], {})[row["question_id"]] = row
    dev = {str(r["question_id"]): r for r in
           json.loads((BASE.parent / "MINIDEV/dev_1534_20251106.json").read_text())}
    cases, summary = [], {}
    for model in MODELS:
        qids = [q for q in scores[model]["oracle"]
                if labels[q]["split"] == "B" and scores[model]["oracle"][q] == 1
                and scores[model]["drop1"][q] == 0]
        counts = Counter()
        for index, qid in enumerate(qids):
            row = dev[qid]
            removed = sorted(set(labels[qid]["gold_columns"]) -
                             set(variants["drop1"][qid]["schema_columns"]))
            assert len(removed) == 1, (qid, removed)
            table, column = removed[0].split(".", 1)
            refs = column_refs(row["SQL"]) or set()
            referenced = ((table.lower(), column.lower()) in refs or
                          column.lower() in {c for _, c in refs})
            db = row["db_id"]
            conn = sqlite3.connect((DB / db / (db + ".sqlite")).as_uri() + "?mode=ro", uri=True)
            try:
                info = conn.execute(f"PRAGMA table_info({quote(table)})").fetchall()
                meta = next((r for r in info if r[1].lower() == column.lower()), None)
                kind = (meta[2] or "").upper() if meta else ""
                is_pk = bool(meta[5]) if meta else False
                rows = conn.execute(f"SELECT COUNT(*) FROM {quote(table)}").fetchone()[0]
                same_name = []
                for (other,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    if other.lower() == table.lower():
                        continue
                    other_cols = {r[1].lower(): (r[2] or "").upper()
                                  for r in conn.execute(f"PRAGMA table_info({quote(other)})")}
                    if column.lower() not in other_cols:
                        continue
                    left = distinct(conn, table, column)
                    right = distinct(conn, other, column.lower())
                    overlap = len(left & right) / max(len(left | right), 1)
                    same_name.append({"column": f"{other}.{column}", "overlap": round(overlap, 3),
                                      "types": [kind, other_cols[column.lower()]]})
                fks = []
                for fk in conn.execute(f"PRAGMA foreign_key_list({quote(table)})"):
                    if fk[3] and fk[2] and fk[4] and fk[3].lower() == column.lower():
                        fks.append(f"{table}.{column}->{fk[2]}.{fk[4]}")
                for (other,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    for fk in conn.execute(f"PRAGMA foreign_key_list({quote(other)})"):
                        if fk[2] and fk[4] and fk[2].lower() == table.lower() \
                                and fk[4].lower() == column.lower():
                            fks.append(f"{other}.{fk[3]}->{table}.{column}")
            finally:
                conn.close()
            strong = [x for x in same_name if x["overlap"] >= 0.8]
            if strong or fks:
                cls = "alt_cross_table"
            else:
                cls = "no_alt"
            counts[cls] += 1
            counts["referenced" if referenced else "unreferenced"] += 1
            cases.append({
                "model": model, "question_id": qid, "db_id": db, "split": "B",
                "removed": removed[0], "removed_type": kind, "removed_is_pk": is_pk,
                "table_rows": rows, "referenced": referenced, "classification": cls,
                "cross_table_same_name": sorted(same_name, key=lambda x: -x["overlap"])[:5],
                "foreign_keys": fks, "question": row["question"], "gold_sql": row["SQL"],
            })
            print(f"{model} {index + 1}/{len(qids)} q{qid} {cls}", flush=True)
        summary[model] = dict(counts)
        summary[model]["n"] = len(qids)
    (OUT / "leakage_cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1) + "\n",
                                            encoding="utf-8")
    (OUT / "leakage_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
    with (OUT / "cases.md").open("w", encoding="utf-8") as stream:
        for c in cases:
            stream.write(f"## {c['model']} q{c['question_id']} {c['db_id']} "
                         f"[{c['classification']}] removed={c['removed']} ({c['removed_type']})\n")
            stream.write(f"- rows={c['table_rows']} pk={c['removed_is_pk']} "
                         f"cross={c['cross_table_same_name'][:3]} fk={c['foreign_keys']}\n")
            stream.write(f"- Q: {c['question']}\n- SQL: {c['gold_sql']}\n\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
