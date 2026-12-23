#!/usr/bin/env python3
"""Freeze a small BIRD repair holdout and verify inputs before running it."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from followup import ARMS, MODELS, OLD, PACKAGE, cohort, frozen_inputs, missing
from common import read_jsonl, write_json, write_jsonl
from prepare_variants import OUTPUT_BUDGET, PATCH_WIDTH, sha256

LIMIT = 120
SALT = "20261124-original-patch-complete-B-v1"
HERE = Path(__file__).resolve().parent


def source_hashes():
    paths = [
        PACKAGE / "data/frozen_inputs/e3_dev_variants.jsonl",
        PACKAGE / "data/frozen_inputs/grast_rankings_runA.jsonl",
        PACKAGE / "data/bird_metadata/dev_1534_20251106.json",
        PACKAGE / "experiments/01_BIRD_Core_Dose_GRAST/split_and_labels.json",
        OLD / "inputs/pilot_population.jsonl",
        HERE / "inputs/cohort.jsonl",
        HERE / "followup.py", HERE / "freeze_holdout.py", HERE / "run_fresh_holdout.sh",
        HERE / "rescore_saved.py", HERE / "analyze_triggers.py",
        *(OLD / name for name in ("common.py", "generate_second_pass.py", "prepare_variants.py",
                                  "score_and_report.py")),
        *(PACKAGE / f"experiments/04_E3_Unified_Rerun/predictions/{model}.jsonl" for model in MODELS),
    ]
    return {str(path.relative_to(PACKAGE)): sha256(path) for path in paths}


def freeze(output):
    previous = read_jsonl(HERE / "inputs/cohort.jsonl")
    base, labels = frozen_inputs()
    if previous != cohort(base, labels):
        raise ValueError("Previous repair cohort does not match its original selection")
    excluded = {r["question_id"] for r in previous}
    eligible = [qid for qid, row in base.items()
                if qid not in excluded and labels[qid]["split"] == "B" and not missing(row, labels[qid])]
    ordered = sorted(eligible, key=lambda q: hashlib.sha256(f"{SALT}:{q}".encode()).digest())
    if len(ordered) < LIMIT:
        raise ValueError("Too few previously unreviewed repair questions")
    selected = sorted(ordered[:LIMIT], key=int)
    rows = [{**{field: base[q][field] for field in ("question_id", "question_index", "db_id")},
             "split": "B", "cohort": "new_complete", "missing_gold_columns": []} for q in selected]
    path = output / "frozen_cohort.jsonl"
    write_jsonl(path, rows)
    assert len(rows) == LIMIT and not set(selected) & excluded
    write_json(output / "manifest.json", {
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question_set": "BIRD public dev B, reference columns complete, no participation in prior repair cohorts",
        "selection": "smallest SHA-256 of salt:question_id, with no selection by accuracy or trigger",
        "salt": SALT, "eligible_count": len(eligible), "excluded_prior_repair_questions": len(excluded),
        "questions": len(rows), "databases": len({r["db_id"] for r in rows}),
        "cohort_sha256": sha256(path), "sources_sha256": source_hashes(),
        "models": MODELS, "arms": ARMS[:3], "frozen_gate_reference": 0.85,
        "schema_tokens_cap": OUTPUT_BUDGET, "maximum_added_columns": PATCH_WIDTH,
        "max_second_pass_calls": 1, "max_new_tokens": 1024, "temperature": 0.0, "seed": 20261019,
    })


def verify(output):
    manifest = json.loads((output / "manifest.json").read_text())
    if manifest["cohort_sha256"] != sha256(output / "frozen_cohort.jsonl"):
        raise ValueError("The holdout cohort has changed")
    if manifest["sources_sha256"] != source_hashes():
        raise ValueError("The frozen holdout code or source data have changed")
    print(f"Frozen holdout verified: {manifest['questions']} questions", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "verify"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.stage == "freeze":
        if (args.output / "manifest.json").exists():
            raise FileExistsError("A holdout has already been frozen in this directory")
        freeze(args.output)
    verify(args.output)
