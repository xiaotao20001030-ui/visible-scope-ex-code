#!/usr/bin/env python3
"""Verify the paired records and export question IDs for the main comparisons."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from followup import ARMS, MODELS, OLD, cohort, frozen_inputs, index
from common import read_jsonl, write_json


def main(run):
    frozen = cohort(*frozen_inputs())
    saved = read_jsonl(run / "inputs/cohort.jsonl")
    assert saved == frozen
    known = index(saved, "question_id")
    rows = read_jsonl(run / "results/per_question.jsonl")
    assert set(index(rows, "model_key", "question_id")) == {(m, q) for m in MODELS for q in known}
    prior = index(read_jsonl(OLD / "results/per_question_results.jsonl"), "model_key", "question_id", "arm")
    for row in rows:
        q, m = row["question_id"], row["model_key"]
        assert row["cohort"] == known[q]["cohort"] and row["split"] == known[q]["split"]
        assert set(row["arms"]) == {*ARMS, "judge_gated_085"}
        for arm, record in row["arms"].items():
            assert record["sf_ex"] <= record["ex"]
            assert record["sf_ex"] == int(bool(record["ex"] and record["compile_ok"] and not record["hidden"]))
            assert 0 < record["schema_tokens"] <= 320 and record["input_tokens"] > 0
            assert len(record["added"]) <= 4 and not set(record["added"]) & set(record["removed"])
            if row["cohort"] == "new_complete":
                assert record["output_tokens"] is not None and record["batch_seconds"] > 0
            elif arm in (*ARMS[:3], "judge_gated_085"):
                old = prior[m, q, "judge_gated" if arm == "judge_gated_085" else arm]
                assert record["ex"] == old["arm_correct"] and record["sf_ex"] == old["arm_schema_faithful_correct"]

    comparison = defaultdict(lambda: defaultdict(list))
    for r in rows:
        scope = f'{r["cohort"]}:{r["split"]}'
        key = [r["model_key"], r["question_id"]]
        p, e, v = (r["arms"][a] for a in ("always_patch", "expand", "distinct_patch"))
        for label, condition in {
            "original_only": p["ex"] > e["ex"],
            "expand_only": e["ex"] > p["ex"],
            "both_wrong": p["ex"] == e["ex"] == 0,
            "revision_ex_gain_over_original": v["ex"] > p["ex"],
            "revision_ex_loss_over_original": v["ex"] < p["ex"],
            "revision_sf_gain_over_original": v["sf_ex"] > p["sf_ex"],
            "revision_sf_loss_over_original": v["sf_ex"] < p["sf_ex"],
            "revision_harms_first_ex": r["first_ex"] > v["ex"],
            "revision_harms_first_sf_ex": r["first_sf_ex"] > v["sf_ex"],
        }.items():
            if condition:
                comparison[scope][label].append(key)

    diagnostics = defaultdict(list)
    for r in rows:
        if r["cohort"] != "archived_missing":
            continue
        before = set(r["arms"]["always_patch"]["added"])
        after = set(r["arms"]["distinct_patch"]["added"])
        gold = set(r["missing_gold_columns"])
        diagnostics[r["split"]].append(len(after & gold) - len(before & gold))
    output = {
        "verified_model_question_pairs": len(rows),
        "verified_arm_records": sum(len(r["arms"]) for r in rows),
        "archived_coverage_changes": {
            s: {"more_gold": sum(x > 0 for x in v), "fewer_gold": sum(x < 0 for x in v),
                "same_gold": sum(x == 0 for x in v), "net_gold_columns": sum(v)}
            for s, v in diagnostics.items()
        },
        "cases": comparison,
    }
    write_json(run / "results/checked_cases.json", output)
    print(json.dumps({k: v for k, v in output.items() if k != "cases"}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    main(parser.parse_args().run_dir)
