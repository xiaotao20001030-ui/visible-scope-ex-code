#!/usr/bin/env python3
"""Replay four illustrative exact-dose SQL flips against read-only BIRD databases."""

import argparse
import csv
import json
import sqlite3
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT = Path(__file__).resolve().parent
CORE = EXPERIMENT.parent / "01_BIRD_Core_Dose_GRAST"
ARMS = {"random": "add5", "hard": "hardadd5"}
CASES = {"qwen2_5_coder_1_5b": ("342", "1001"), "qwen3_0_6b": ("966", "724")}


def rows(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)

def replay(db_root, db, sql, visible=None):
    reads = set()
    def audit(action, table, column, schema, view):
        if action == sqlite3.SQLITE_READ and column and schema == 'main':
            reads.add(f'{table}.{column}')
        allowed = (sqlite3.SQLITE_READ, sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
        if action == sqlite3.SQLITE_FUNCTION and column.lower() in {'load_extension', 'readfile', 'writefile'}:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY
    path = db_root / db / f'{db}.sqlite'
    with sqlite3.connect(f'{path.as_uri()}?mode=ro&immutable=1', uri=True, cached_statements=0) as con:
        con.execute('PRAGMA query_only=ON')
        deadline = monotonic() + 2
        con.set_progress_handler(lambda: int(monotonic()>deadline), 10000)
        con.set_authorizer(audit)
        try:
            result = con.execute(sql.translate(str.maketrans("\n\t\r", "   "))).fetchall()
            details = {'rows':len(result), 'first3':result[:3]}
        except sqlite3.Error as error:
            result = None
            details = {'error':str(error)}
    details['reads'] = sorted(reads)
    if visible is not None:
        details['hidden_reads'] = sorted(reads-visible)
    return result, details



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    metadata = ROOT / "data/bird_metadata/dev_1534_20251106.json"
    questions = {str(row["question_id"]): row for row in json.loads(metadata.read_text(encoding="utf-8"))}
    cases = {(model, qid) for model, qids in CASES.items() for qid in qids}
    question_ids = {qid for _, qid in cases}
    variants = {}
    for path in (CORE / "dose.jsonl", EXPERIMENT / "hard.jsonl"):
        for row in rows(path):
            family = row["perturbation"]["family"]
            qid = row["question_id"]
            if qid in question_ids and family in ("oracle", *ARMS.values()):
                variants[family, qid] = set(row["schema_columns"])
    length = EXPERIMENT / "results/prompt_length_audit_20261206/per_question.csv"
    with length.open(encoding="utf-8") as stream:
        inputs = [row for row in csv.DictReader(stream) if (row["model"], row["question_id"]) in cases]
    assert len(inputs) == len(cases)
    output = []
    for model, qids in CASES.items():
        predictions = {}
        for path in (CORE / f"predictions/dose/{model}.jsonl", EXPERIMENT / f"predictions/{model}.jsonl"):
            for row in rows(path):
                if row["question_id"] in qids and row["family"] in ARMS.values():
                    predictions[row["family"], row["question_id"]] = row["predicted_sql"]
        selected = [row for row in inputs if row["model"] == model]
        selected.sort(key=lambda row: (-int(row["random_ex"]), int(row["question_id"])))
        for row in selected:
            qid, db = row["question_id"], row["db_id"]
            source = questions[qid]
            assert source["db_id"] == db
            assert row["random_ex"] != row["hard_ex"] and abs(int(row["hard_minus_random_tokens"])) <= 1
            target, ref = replay(args.database_root.resolve(), db, source["SQL"])
            assert target is not None
            rec = dict(row, question=source["question"], evidence=source["evidence"],
                       reference=dict(sql=source["SQL"], **ref))
            for arm, family in ARMS.items():
                sql = predictions[family, qid]
                visible = variants[family, qid]
                result, details = replay(args.database_root.resolve(), db, sql, visible)
                correct = int(result is not None and set(result) == set(target))
                assert correct == int(row[f"{arm}_ex"]), (model, qid, arm, details)
                rec[arm] = dict(details, sql=sql, replay_ex=correct,
                                added=sorted(visible - variants["oracle", qid]))
            output.append(rec)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
