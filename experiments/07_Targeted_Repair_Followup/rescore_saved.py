#!/usr/bin/env python3
"""Re-evaluate saved repair outputs once per identical BIRD scoring input."""

import argparse
import json
import sqlite3
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack, closing
from functools import partial
from pathlib import Path
from time import monotonic

from followup import ARMS, MODELS, OLD, PACKAGE, index, summarize
from common import (
    WRITE_ACTIONS, database_path, load_catalog, read_jsonl,
    safe_explain, write_json, write_jsonl,
)
from prepare_variants import sha256
from score_and_report import sanitize


def read_only(action, *_):
    return sqlite3.SQLITE_DENY if action in WRITE_ACTIONS else sqlite3.SQLITE_OK


def open_frozen_database(path):
    # A hash-verified snapshot with no pending journal can be opened without SQLite sidecars.
    conn = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro&immutable=1",
                           uri=True, cached_statements=0, timeout=5)
    conn.execute("PRAGMA query_only=ON")
    return conn


def score_pair(job, timeout):
    db_path, predicted, gold = job
    started = monotonic()
    phase = "open"
    try:
        with closing(open_frozen_database(db_path)) as conn:
            conn.set_authorizer(read_only)
            conn.set_progress_handler(lambda: int(monotonic() - started > timeout), 10000)
            phase = "prediction"
            predicted_rows = set(conn.execute(predicted).fetchall())
            phase = "gold"
            gold_rows = set(conn.execute(gold).fetchall())
            correct = int(predicted_rows == gold_rows)
        return {"ex": correct, "status": "match" if correct else "different_rows",
                "prediction_distinct_rows": len(predicted_rows),
                "gold_distinct_rows": len(gold_rows), "seconds": monotonic() - started}
    except sqlite3.Error as exc:
        code = getattr(exc, "sqlite_errorcode", None)
        if code is None:
            # Python 3.10 exposes the message but not the SQLite result code.
            timeout_hit = str(exc).casefold() == "interrupted"
        else:
            timeout_hit = code == getattr(sqlite3, "SQLITE_INTERRUPT", 9)
        return {"ex": 0, "status": f"{phase}_{'timeout' if timeout_hit else 'error'}",
                "error": str(exc), "seconds": monotonic() - started}


def visible_columns(run, rows):
    baseline_file = PACKAGE / "data/frozen_inputs/e3_dev_variants.jsonl"
    questions = {str(r["question_id"]) for r in rows}
    baseline = index(
        (r for r in read_jsonl(baseline_file)
         if r["perturbation"]["family"] == "grast256" and str(r["question_id"]) in questions),
        "question_id",
    )
    variants = {}
    for model in MODELS:
        old = index(read_jsonl(OLD / f"variants/{model}.jsonl"), "question_id", "family")
        new = index(read_jsonl(run / f"variants/{model}.jsonl"), "question_id", "family")
        variants[model] = {**old, **new}
    return baseline, variants


def main(args):
    source = args.run_dir / "results/per_question.jsonl"
    if args.output_dir.resolve() == source.parent.parent.resolve():
        raise ValueError("Use a separate output directory for the re-evaluation")
    rows = read_jsonl(source)
    baseline, variants = visible_columns(args.run_dir, rows)
    dev_path = PACKAGE / "data/bird_metadata/dev_1534_20251106.json"
    dev = json.loads(dev_path.read_text())
    paths = {db: database_path(args.db_root, db) for db in sorted({r["db_id"] for r in rows})}
    historical_path = PACKAGE / "audit_20261112/server_database_audit_results.json"
    database_hashes = {db: sha256(path) for db, path in paths.items()}
    historical_audit = json.loads(historical_path.read_text())
    historical_hashes = {r["db_id"]: r["sha256"] for r in historical_audit["bird"]["databases"]}
    different = {db for db, digest in database_hashes.items() if digest != historical_hashes[db]}
    if different:
        raise ValueError(f"BIRD database hash mismatch for {sorted(different)}")
    for path in paths.values():
        for extension in ("-wal", "-journal"):
            sidecar = path.with_name(path.name + extension)
            if sidecar.exists() and sidecar.stat().st_size:
                raise ValueError(f"Frozen database has a nonempty journal: {sidecar}")

    jobs = {}
    assignments = []
    for row in rows:
        qid, db = str(row["question_id"]), row["db_id"]
        gold = dev[row["question_index"]]
        if str(gold["question_id"]) != qid or gold["db_id"] != db:
            raise ValueError(f"Reference mismatch at question {qid}")
        first = {"sql": row["first_sql"], "ex": row["first_ex"], "sf_ex": row["first_sf_ex"],
                 "hidden": row["first_hidden"]}
        for arm, value in {"first": first, **row["arms"]}.items():
            if arm == "first":
                columns = baseline[qid]["schema_columns"]
            else:
                family = value.get("source_arm", arm)
                columns = variants[row["model_key"]][qid, family]["schema_columns"]
            # BIRD packages one sanitized SQL line per prediction and reference.
            job = str(paths[db]), sanitize(value["sql"]), sanitize(gold["SQL"]).strip()
            key = qid, *job
            jobs[key] = job
            assignments.append((row, arm, value, columns, key))

    print(f"{len(rows)} model-question pairs, {len(jobs)} distinct scoring inputs", flush=True)
    results = {}
    scorer = partial(score_pair, timeout=args.timeout)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for number, (key, result) in enumerate(zip(jobs, pool.map(scorer, jobs.values())), 1):
            results[key] = result
            if number % 200 == 0 or number == len(jobs):
                print(f"Re-evaluated {number}/{len(jobs)}", flush=True)

    # Recheck changed scores and timeouts serially at the same budget.
    recheck_keys = {key for _, _, value, _, key in assignments if value["ex"] != results[key]["ex"]}
    recheck_keys.update(key for key, result in results.items() if result["status"].endswith("_timeout"))
    repeats = {}
    print(f"Serially rechecking {len(recheck_keys)} changed or timed-out inputs", flush=True)
    for key in sorted(recheck_keys):
        serial = [scorer(jobs[key]) for _ in range(2)]
        repeats[key] = [results[key], *serial]
        # Use the serial consensus for load-sensitive results. Surface disagreement explicitly.
        if serial[0]["ex"] == serial[1]["ex"]:
            results[key] = serial[0]
        else:
            raise RuntimeError(f"Serial EX rechecks disagree for question {key[0]}")

    audits = {}
    changes, question_464 = [], []
    with ExitStack() as stack:
        connections = {db: stack.enter_context(closing(open_frozen_database(path))) for db, path in paths.items()}
        catalogs = {db: load_catalog(conn) for db, conn in connections.items()}
        for row, arm, value, columns, key in assignments:
            qid, db, model = str(row["question_id"]), row["db_id"], row["model_key"]
            # Reuse compile results while keeping visible-column checks variant-specific.
            lookup = db, value["sql"]
            if lookup not in audits:
                audits[lookup] = safe_explain(connections[db], catalogs[db], value["sql"])
            audit = audits[lookup]
            visible = {c.casefold() for c in columns}
            hidden = [c for c in audit["physical_reads"] if c.casefold() not in visible]
            result = results[key]
            ex = result["ex"]
            sf = int(bool(ex and audit["compile_ok"] and not hidden))
            record = {
                "model_key": model, "question_id": qid, "db_id": db,
                "cohort": row["cohort"], "split": row["split"], "arm": arm,
                "old_ex": value["ex"], "new_ex": ex, "old_sf_ex": value["sf_ex"], "new_sf_ex": sf,
                "old_hidden": value["hidden"], "new_hidden": hidden, "rescore": result,
            }
            if key in repeats:
                record["runs"] = repeats[key]
            if (value["ex"], value["sf_ex"], value["hidden"]) != (ex, sf, hidden):
                changes.append(record)
            if qid == "464" and model == "qwen2_5_coder_1_5b":
                question_464.append(dict(record, sql=value["sql"], gold_sql=key[-1],
                                         visible_columns=columns, physical_reads=audit["physical_reads"]))
            if arm == "first":
                row.update(first_ex=ex, first_sf_ex=sf, first_hidden=hidden,
                           first_compile_ok=audit["compile_ok"], first_rescore_status=result["status"])
            else:
                value.update(ex=ex, sf_ex=sf, hidden=hidden, compile_ok=audit["compile_ok"],
                             physical_reads=audit["physical_reads"], rescore_status=result["status"])

    output = args.output_dir
    write_jsonl(output / "results/per_question.jsonl", rows)
    summarize(output, rows)
    stats = {
        "source_rows_sha256": sha256(source), "metadata_sha256": sha256(dev_path),
        "database_sha256": database_hashes, "database_hashes_match_archived_server": True,
        "sqlite_version": sqlite3.sqlite_version, "timeout_seconds": args.timeout,
        "model_question_pairs": len(rows), "scoring_records": len(assignments),
        "unique_scoring_inputs": len(jobs), "independent_serial_rechecks": len(repeats),
        "unique_score_statuses": Counter(r["status"] for r in results.values()),
        "changes": changes, "question_464": question_464,
        "remaining_timeouts": [
            {"question_id": key[0], "db_id": Path(key[1]).stem, "sql": key[2], **result}
            for key, result in results.items() if result["status"].endswith("_timeout")
        ],
    }
    write_json(output / "audit.json", stats)
    print(f"Finished. {len(changes)} modified records. See {output / 'audit.json'}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--db-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=30.0)
    main(parser.parse_args())
