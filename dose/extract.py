#!/usr/bin/env python3
"""Build the compact panel from the BIRD archive and verified, read-only SQLite files."""
import argparse
from contextlib import ExitStack
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys

MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b", "llama3_2_3b")
RANDOM = ("add5", "add10", "add20", "add50")
PRIMARY = {"oracle": "oracle", "add5": "random", "hardadd5": "hard", "drop1": "drop"}
ALL = tuple(PRIMARY) + RANDOM[1:]
META = ("question_id", "db_id", "split", "difficulty", "available_distractors")


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for x in iter(lambda: f.read(1 << 20), b""):
            h.update(x)
        return h.hexdigest()


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--package-root", type=Path, required=True)
    ap.add_argument("--db-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = ap.parse_args()
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    package = args.package_root.resolve()
    exp = package / "experiments"
    core = exp / "01_BIRD_Core_Dose_GRAST"
    hard = exp / "02_Hard_Distractor"
    llama = exp / "05_Multiseed_and_Llama_Replication"
    replay = llama / "results/llama_hard_add5_20261206"
    sys.path[:0] = [str(exp / "06_Adaptive_Schema_Repair"), str(package / "scripts")]
    from common import database_path, load_catalog, safe_explain, read_jsonl
    sources = {}
    def src(path):
        sources[str(path.relative_to(package))] = digest(path)
        return path
    src(exp / "06_Adaptive_Schema_Repair/common.py")
    protocol = load(src(replay / "protocol.json"))
    labels = {r["question_id"]: r for r in load(src(core / "split_and_labels.json"))}
    b = {q for q in labels if labels[q]["split"] == "B"}
    paired = {q for q in b if labels[q]["available_distractors"] >= 5}
    assert (len(labels), len(b), len(paired)) == (1534, 767, 761)
    assert set(map(str, protocol["question_ids"])) == paired
    versions = {}
    for path in (core / "dose.jsonl", hard / "hard.jsonl"):
        for row in read_jsonl(src(path)):
            q, a = row["question_id"], row["perturbation"]["family"]
            if a in ALL:
                assert (q, a) not in versions
                versions[q, a] = row
    for q, label in labels.items():
        pool = label["available_distractors"]
        base = previous = set(versions[q, "oracle"]["schema_columns"])
        assert base and base == set(label["gold_columns"])
        for a in RANDOM:
            shown = set(versions[q, a]["schema_columns"])
            assert previous <= shown and len(shown - base) == min(int(a[3:]), pool), (q, a)
            previous = shown
        dropped = set(versions[q, "drop1"]["schema_columns"])
        assert dropped < base and len(base - dropped) == 1
        if q in paired:
            h = set(versions[q, "hardadd5"]["schema_columns"])
            assert base < h and len(h - base) == 5
    scores = load(src(core / "results/dose_per_question.json"))
    scores.update(load(src(llama / "results/dose_core_per_question.json")))
    def lookup(path):
        with src(path).open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        result = {(r["model"], r["question_id"]): r for r in rows}
        assert len(rows) == len(result) == len(MODELS) * len(paired)
        return result
    hard_scores = lookup(package / "derived/exact_dose_20261206/paired_scores.csv")
    check = lookup(exp / "09_Visible_Scope_Appendix/results/oracle_visible_scores.csv")
    panel, errors = {}, []
    for m in MODELS:
        for q in sorted(labels, key=int):
            row = {"model": m, **{k: labels[q][k] for k in META}}
            row["reference_columns"] = len(labels[q]["gold_columns"])
            row["paired"] = int(q in paired)
            for key in ("random_input_tokens", "hard_input_tokens"):
                row[key] = hard_scores[m, q][key] if q in paired else ""
            for a in ALL:
                row[a + "_ordinary"] = row[a + "_visible"] = ""
            panel[m, q] = row
    with ExitStack() as stack:
        dbs = {}
        for db, expected in sorted(protocol["databases_sha256"].items()):
            path = database_path(args.db_root, db).resolve()
            assert digest(path) == expected, db
            conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True, cached_statements=0)
            stack.callback(conn.close)
            conn.execute("PRAGMA query_only=ON")
            dbs[db] = conn, load_catalog(conn)
        assert len(dbs) == 11
        for m in MODELS:
            paths = ((core / "predictions/dose" / f"{m}.jsonl", hard / "predictions" / f"{m}.jsonl")
                     if m != MODELS[-1] else (llama / "predictions/dose_core" / f"{m}.jsonl", replay / "hardadd5.jsonl"))
            count = 0
            for path in paths:
                for pred in read_jsonl(src(path)):
                    q, a = pred["question_id"], pred["family"]
                    if a not in ALL or (a == "hardadd5" and q not in paired):
                        continue
                    row = panel[m, q]
                    assert row[a + "_ordinary"] == ""
                    v = versions[q, a]
                    assert pred["db_id"] == v["db_id"] == row["db_id"]
                    assert pred["variant_id"] == v["variant_id"]
                    assert pred.get("model_key", m) == m
                    ex = int(hard_scores[m, q]["hard_ex"]) if a == "hardadd5" else scores[m][a][q]
                    assert ex in (0, 1)
                    visible = 0
                    if ex:
                        conn, catalog = dbs[pred["db_id"]]
                        sql = pred["predicted_sql"].translate(str.maketrans("\n\t\r", "   "))
                        audit = safe_explain(conn, catalog, sql)
                        shown = {c.casefold() for c in v["schema_columns"]}
                        tables = {c.split(".", 1)[0] for c in shown}
                        tables.update(match.group(1).casefold() for line in v["schema_text"].splitlines()
                                      if (match := re.fullmatch(r"table (.+);", line.strip(), re.I)))
                        hidden = [c for c in audit["physical_reads"] if c.casefold() not in shown]
                        hidden_tables = [t for t in audit["table_only_reads"] if t.casefold() not in tables]
                        visible = int(audit["compile_ok"] and not hidden and not hidden_tables)
                        if not visible:
                            errors.append({"model": m, "question_id": q, "db_id": row["db_id"], "arm": a,
                                           "compile_ok": int(audit["compile_ok"]), "hidden_columns": json.dumps(hidden),
                                           "hidden_tables": json.dumps(hidden_tables)})
                    if q in paired and a in PRIMARY:
                        old, alias = check[m, q], PRIMARY[a]
                        assert old["db_id"] == row["db_id"]
                        assert (ex, visible) == (int(old[alias + "_official"]), int(old[alias + "_ex"])), (m,q,a,ex,visible)
                    row[a + "_ordinary"], row[a + "_visible"] = int(ex), visible
                    count += 1
            assert count == len(paired) + len(labels) * (3 if m == MODELS[-1] else 6), count
            print(m, count, "matched predictions", flush=True)
    assert all(e["compile_ok"] for e in errors)
    write_csv(out / "items.csv", list(panel.values()))
    write_csv(out / "hidden_reads.csv", errors)
    write_csv(out / "excluded.csv", [{**{k: labels[q][k] for k in META}, "reason": "fewer than 5 distinct non-reference columns"} for q in sorted(b - paired, key=int)])
    manifest = {"archive_sha256": sources, "database_sha256": protocol["databases_sha256"],
                "items_sha256": digest(out / "items.csv"), "python_version": sys.version.split()[0],
                "sqlite_version": sqlite3.sqlite_version}
    (out / "sources.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf8")
    print(len(panel), "rows,", len(errors), "ordinary hits with hidden reads")


if __name__ == "__main__":
    main()
