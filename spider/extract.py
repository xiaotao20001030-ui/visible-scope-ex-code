#!/usr/bin/env python3
"""Replay the visible-scope audit on archived exact-dose Spider predictions."""

import argparse
import csv
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys



MODELS = ("llama3_2_3b", "qwen3_0_6b", "qwen2_5_coder_1_5b")
ARMS = {"add5": 5, "drop1": 1, "oracle": 0}
SCORERS = ("unified", "original")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def index(rows, key):
    by_key = {key(row): row for row in rows}
    if len(by_key) != len(rows):
        raise ValueError("Duplicate archive identifiers")
    return by_key


def complete_keys(labels, ids):
    if not ids <= set(labels) or not set(labels.values()) <= {0, 1}:
        raise ValueError("Missing or nonbinary archived scores")
    return labels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--db-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--llama-root", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, help="optional prior paired JSONL for the two Qwen models")
    args = parser.parse_args()
    package = args.package_root.resolve()
    sys.path.insert(0, str(package / "experiments/06_Adaptive_Schema_Repair"))
    from common import load_catalog, safe_explain

    archive = package / "experiments/01_BIRD_Core_Dose_GRAST/spider_replication_20261106"
    frozen = read_json(archive / "frozen.json")
    inputs = {"variants.jsonl": digest(archive / "variants.jsonl"),
              "common.py": digest(package / "experiments/06_Adaptive_Schema_Repair/common.py")}
    if inputs["variants.jsonl"] != next(v for k, v in frozen["sha256"].items() if k.endswith("/variants.jsonl")):
        raise ValueError("Variant snapshot mismatch")
    db_provenance = read_json(package / "audit_20261112/server_database_audit_results.json")
    archived_hashes = {row["db_id"]: row["sha256"] for row in db_provenance["spider"]["databases"]}
    variants = index([row for row in records(archive / "variants.jsonl")
                      if row["perturbation"]["family"] in ARMS],
                     lambda row: (row["question_id"], row["perturbation"]["family"]))
    ids = sorted({q for q, _ in variants if all(variants[q, a]["actual"] == dose for a, dose in ARMS.items())}, key=int)
    if len(ids) != 958:
        raise ValueError(f"Unexpected exact-dose cohort of {len(ids)} questions")
    wanted = {variants[q, a]["variant_id"]: variants[q, a] for q in ids for a in ARMS}
    dbs = sorted({row["db_id"] for row in wanted.values()})
    table_only = re.compile(r"^table (.+);$", re.I)
    results, hashes = [], {}
    raw_recheck = {"audited": 0, "sql_changed": 0, "read_set_differences": 0}
    with ExitStack() as stack:
        handles = {}
        for db in dbs:
            path = (args.db_root / db / f"{db}.sqlite").resolve()
            hashes[db] = digest(path)
            if archived_hashes[db] != hashes[db]:
                raise ValueError(f"Database hash mismatch for {db}")
            for suffix in ("-journal", "-wal"):
                sidecar = path.with_name(path.name + suffix)
                if sidecar.exists() and sidecar.stat().st_size:
                    raise ValueError(f"Database {db} has an active transaction sidecar")
            conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True, cached_statements=0)
            stack.callback(conn.close)
            conn.execute("PRAGMA query_only=ON")
            handles[db] = conn, load_catalog(conn)
        for model in MODELS:
            source = args.llama_root if model == "llama3_2_3b" else archive
            for name in [f"predictions/{model}.jsonl", f"scores/{model}.json",
                         *(f"official_spider/scores/{model}_{arm}.json" for arm in ARMS)]:
                inputs[name] = digest(source / name)
            predictions = index([row for row in records(source / f"predictions/{model}.jsonl")
                                 if row["variant_id"] in wanted], lambda row: row["variant_id"])
            if set(predictions) != set(wanted):
                raise ValueError(f"Missing predictions for {model}")
            unified = read_json(source / f"scores/{model}.json")
            cases = {}
            for arm in ARMS:
                original = read_json(source / f"official_spider/scores/{model}_{arm}.json")
                if len(original) != frozen["question_count"]:
                    raise ValueError(f"Unexpected original scorer count for {model}, {arm}")
                if [row["question_id"] for row in unified[arm]] != [str(i) for i in range(len(original))]:
                    raise ValueError(f"Unexpected unified score order for {model}, {arm}")
                cases["original", arm] = complete_keys({str(q): ex for q, ex in enumerate(original)}, set(ids))
                cases["unified", arm] = complete_keys({row["question_id"]: row["correct"] for row in unified[arm]}, set(ids))
            paired = {scorer: [] for scorer in SCORERS}
            for q in ids:
                rows = {scorer: {"question_id": q, "db_id": variants[q, "add5"]["db_id"],
                                 "model": model, "scorer": scorer} for scorer in SCORERS}
                for arm in ARMS:
                    variant = variants[q, arm]
                    prediction = predictions[variant["variant_id"]]
                    if prediction["question_id"] != q or prediction["db_id"] != variant["db_id"] or variant["db_id"] != rows["original"]["db_id"]:
                        raise ValueError(f"Unpaired SQL or schema at {q}, {arm}, {model}")
                    status = "not_ordinary_correct"
                    if any(cases[scorer, arm][q] for scorer in SCORERS):
                        conn, catalog = handles[variant["db_id"]]
                        sql = prediction["predicted_sql"].translate(str.maketrans("\n\t\r", "   "))
                        audit = safe_explain(conn, catalog, sql)
                        raw_recheck["audited"] += 1
                        if sql != prediction["predicted_sql"]:
                            raw_recheck["sql_changed"] += 1
                            raw = safe_explain(conn, catalog, prediction["predicted_sql"])
                            if any(raw[k] != audit[k] for k in ("compile_ok", "physical_reads", "table_only_reads")):
                                raw_recheck["read_set_differences"] += 1
                        columns = {col.casefold() for col in variant["schema_columns"]}
                        tables = {col.split(".", 1)[0] for col in columns}
                        tables.update(match.group(1).casefold() for line in variant["schema_text"].splitlines()
                                      if (match := table_only.fullmatch(line.strip())))
                        hidden = ({col.casefold() for col in audit["physical_reads"]} - columns or
                                  {table.casefold() for table in audit["table_only_reads"]} - tables)
                        status = "compile_failure" if not audit["compile_ok"] else "hidden_access" if hidden else "allowed"
                    for scorer, row in rows.items():
                        ordinary = cases[scorer, arm][q]
                        row.update({f"{arm}_ordinary": ordinary, f"{arm}_visible": ordinary * int(status == "allowed"),
                                    f"{arm}_status": status if ordinary else "not_ordinary_correct"})
                for scorer in SCORERS:
                    paired[scorer].append(rows[scorer])
            for rows in paired.values():
                results.extend(rows)

    if args.baseline:
        key = lambda r: (r["model"], r["scorer"], r["question_id"])
        old, now = index(records(args.baseline), key), index(results, key)
        if set(old) != {k for k in now if k[0] != "llama3_2_3b"}:
            raise ValueError("Baseline and reevaluation cover different Qwen items")
        for k, r in old.items():
            if any(now[k][field] != value for field, value in r.items()):
                raise ValueError(f"Baseline mismatch at {k}")
        print(f"Matched all {len(old)} archived Qwen item scores and statuses")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "pairs.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    provenance = {"input_sha256": inputs, "database_sha256": hashes, "sqlite": sqlite3.sqlite_version,
                  "csv_sha256": digest(args.output_dir / "pairs.csv"), "raw_sql_recheck": raw_recheck}
    (args.output_dir / "provenance.json").write_text(json.dumps(provenance, indent=2)+"\n", encoding="utf8")
    print(raw_recheck)


if __name__ == "__main__":
    main()
