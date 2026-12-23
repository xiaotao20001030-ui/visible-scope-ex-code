"""Rebuild the offline demo for selected BIRD traces and a local read-only database."""

import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from tokenizers import Tokenizer

from planner import LEGACY, propose
from common import database_path, load_catalog, read_jsonl, schema_text


HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
DATA = PACKAGE / "data/frozen_inputs"
FOLLOWUP = PACKAGE / "experiments/07_Targeted_Repair_Followup/results/unified_recheck"
CASES = {
    "464": ("Hidden-column read", "The archived expansion score changed from 0 to 1 on recheck. Its visible-column score stayed at 0."),
    "826": ("Unique missing column", "SQLite named a missing identifier. The archive shows why ordinary EX can reward a retry that still reads a hidden column."),
    "668": ("Unnecessary rewrite", "The first query answered correctly with visible columns. Archived targeted regeneration changed the aggregate and lost the answer."),
    "367": ("Lexical-only opportunity", "Archived targeted regeneration recovered this answer. The planner retains the original query because it finds no structural reason to edit the schema."),
}
MODEL = "qwen2_5_coder_1_5b"
BUDGETS = (224, 256, 288, 320)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def collect(db_root, tokenizer_path):
    provenance = json.loads((LEGACY / "inputs/runtime_provenance.json").read_text())
    tokenizer_hash = next(
        file["sha256"] for model in provenance["models"].values()
        if Path(model["root"]).name.startswith("GRAST-")
        for file in model["files"] if file["path"] == "tokenizer.json"
    )
    if digest(tokenizer_path) != tokenizer_hash:
        raise ValueError("Tokenizer differs from the archived GRAST tokenizer")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))

    def count(text):
        return len(tokenizer.encode(text, add_special_tokens=False).ids)

    baselines = {row["question_id"]: row for row in read_jsonl(DATA / "e3_dev_variants.jsonl")
                 if row["perturbation"]["family"] == "grast256" and row["question_id"] in CASES}
    ranking = {row["question_id"]: row["ranked_columns"]
               for row in read_jsonl(DATA / "grast_rankings_runA.jsonl") if row["question_id"] in CASES}
    archived = {row["question_id"]: row for row in read_jsonl(FOLLOWUP / "results/per_question.jsonl")
                if row["model_key"] == MODEL and row["question_id"] in CASES}
    db_hashes = json.loads((FOLLOWUP / "audit.json").read_text())["database_sha256"]

    cases = []
    verified = set()
    for key, (title, note) in CASES.items():
        row = archived[key]
        base = baselines[key]
        assert row["question"] == base["question"] and row["db_id"] == base["db_id"]
        db = row["db_id"]
        sqlite_path = database_path(db_root, db).resolve()
        if db not in verified:
            if digest(sqlite_path) != db_hashes[db]:
                raise ValueError(f"SQLite snapshot changed for {db}")
            verified.add(db)
        with closing(sqlite3.connect(sqlite_path.as_uri() + "?mode=ro&immutable=1",
                                     uri=True, cached_statements=0)) as conn:
            conn.execute("PRAGMA query_only=ON")
            catalog = load_catalog(conn)
            schemas = base["schema_columns"]
            assert schema_text(schemas, catalog) == base["schema_text"]
            assert count(base["schema_text"]) == base["schema_token_count"]
            plans = {str(budget): propose(conn, catalog, schemas, ranking[key], row["first_sql"], count, budget)
                     for budget in BUDGETS}
        arms = [{"label": "Initial query", "ordinary_ex": row["first_ex"],
                 "visible_ex": row["first_sf_ex"], "sql": row["first_sql"],
                 "hidden": row["first_hidden"], "added": [], "removed": []}]
        for name, label in (("retry", "Feedback retry"), ("expand", "Ranked expansion"),
                            ("always_patch", "Targeted patch")):
            saved = row["arms"][name]
            arms.append({"label": label, "ordinary_ex": saved["ex"], "visible_ex": saved["sf_ex"],
                         "sql": saved["sql"], "hidden": saved["hidden"], "added": saved["added"],
                         "removed": saved["removed"]})
        cases.append(dict(id=key, title=title, note=note, database=db, question=row["question"],
                          first_sql=row["first_sql"], plans=plans, initial_columns=schemas,
                          archive=arms, archived_feedback_error=row["feedback"]["error"]))
    return {"budgets": BUDGETS, "default_budget": 320, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-root", type=Path, required=True)
    parser.add_argument("--tokenizer", type=Path, required=True, help="Archived GRAST tokenizer.json")
    parser.add_argument("--output", type=Path, default=HERE / "demo.html")
    args = parser.parse_args()
    data = collect(args.database_root, args.tokenizer)
    template = (HERE / "demo_template.html").read_text(encoding="utf-8")
    serialized = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    assert template.count("<!-- ARCHIVE_DATA -->") == 1
    args.output.write_text(template.replace("<!-- ARCHIVE_DATA -->", serialized), encoding="utf-8")
    for case in data["cases"]:
        print(case["id"], [(budget, info["action"], info["proposed_tokens"]) for budget, info in case["plans"].items()])


if __name__ == "__main__":
    main()
