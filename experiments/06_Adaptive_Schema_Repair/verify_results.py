#!/usr/bin/env python3
"""Independently recompute threshold selection and non-bootstrap headline counts."""

import argparse
import json
from pathlib import Path

from common import read_jsonl, write_json
from prepare_variants import FAMILIES, MODELS, THRESHOLD_GRID


def close(left, right, tolerance=1e-9):
    return abs(float(left) - float(right)) <= tolerance


def main():
    run_default = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, default=run_default)
    parser.add_argument("--package-root", type=Path, default=run_default.parents[1])
    args = parser.parse_args()
    run, package = args.run_dir.resolve(), args.package_root.resolve()
    problems = []
    population = sorted(read_jsonl(run / "inputs/pilot_population.jsonl"),
                        key=lambda row: row["question_index"])
    qids = [row["question_id"] for row in population]
    pop = {row["question_id"]: row for row in population}

    official, baseline, controllers = {}, {}, {}
    for model in MODELS:
        official[model] = {}
        for family in FAMILIES:
            scores = json.loads((run / f"results/official/{model}/{family}/scores.json").read_text())
            if [row["sql_idx"] for row in scores] != list(range(243)):
                problems.append(f"{model}/{family}: official score indices are not 0..242")
            official[model][family] = {qid: int(row["res"]) for qid, row in zip(qids, scores)}
        old = json.loads((
            package / f"experiments/04_E3_Unified_Rerun/results/official/e3_v2/{model}/grast256/scores.json"
        ).read_text())
        baseline[model] = {qid: int(old[pop[qid]["question_index"]]["res"]) for qid in qids}
        retry = [row for row in read_jsonl(run / f"variants/{model}.jsonl") if row["family"] == "retry"]
        controllers[model] = {row["question_id"]: row["controller"] for row in retry}

    grid = []
    for threshold in THRESHOLD_GRID:
        correct = harms = patches = n = 0
        for model in MODELS:
            for qid in qids:
                if pop[qid]["split"] != "A":
                    continue
                controller = controllers[model][qid]
                patch = controller["judge_structural"] or controller["judge_lexical_score"] >= threshold
                value = official[model]["always_patch" if patch else "retry"][qid]
                correct += value
                harms += int(bool(baseline[model][qid] and not value))
                patches += int(patch)
                n += 1
        grid.append((threshold, correct, harms, patches, n))
    winner = max(grid, key=lambda row: (row[1], -row[2], -row[3], row[0]))
    selected = json.loads((run / "results/selected_threshold.json").read_text())
    if not close(winner[0], selected["selected_threshold"]):
        problems.append(f"threshold mismatch: independent {winner[0]} vs report {selected['selected_threshold']}")

    rows = read_jsonl(run / "results/per_question_results.jsonl")
    expected_rows = 243 * len(MODELS) * 4
    keys = {(row["model_key"], row["question_id"], row["arm"]) for row in rows}
    if len(rows) != expected_rows or len(keys) != expected_rows:
        problems.append(f"per-question rows are not {expected_rows} unique model/question/arm triples")
    for row in rows:
        model, qid, source = row["model_key"], row["question_id"], row["selected_source_family"]
        if row["baseline_correct"] != baseline[model][qid]:
            problems.append(f"baseline mismatch {model}/{qid}/{row['arm']}")
        if row["arm_correct"] != official[model][source][qid]:
            problems.append(f"arm mismatch {model}/{qid}/{row['arm']}")
        if row["arm_schema_faithful_correct"] > row["arm_correct"]:
            problems.append(f"SF-EX exceeds EX {model}/{qid}/{row['arm']}")

    report = json.loads((run / "results/final_report.json").read_text())
    checked = 0
    for split_key, split in (("split_A", "A"), ("split_B", "B")):
        for scope in (*MODELS, "pooled"):
            for arm in ("retry", "expand", "always_patch", "judge_gated"):
                subset = [row for row in rows if row["split"] == split and row["arm"] == arm
                          and (scope == "pooled" or row["model_key"] == scope)]
                n = len(subset)
                base = sum(row["baseline_correct"] for row in subset)
                score = sum(row["arm_correct"] for row in subset)
                rescue = sum(not row["baseline_correct"] and row["arm_correct"] for row in subset)
                harm = sum(row["baseline_correct"] and not row["arm_correct"] for row in subset)
                expected = report[split_key][scope][arm]
                checks = {
                    "n": (n, expected["n"]),
                    "baseline_ex_pct": (100 * base / n, expected["baseline_ex_pct"]),
                    "arm_ex_pct": (100 * score / n, expected["arm_ex_pct"]),
                    "delta_ex_pp": (100 * (score - base) / n, expected["delta_ex_pp"]),
                    "wrong_to_right": (rescue, expected["wrong_to_right"]),
                    "right_to_wrong": (harm, expected["right_to_wrong"]),
                    "net_flips": (rescue - harm, expected["net_flips"]),
                }
                for field, (actual, claimed) in checks.items():
                    if not close(actual, claimed):
                        problems.append(f"{split_key}/{scope}/{arm}/{field}: {actual} != {claimed}")
                low, high = expected["delta_ex_cluster_bootstrap_ci95_pp"]
                if not low <= expected["delta_ex_pp"] <= high:
                    problems.append(f"{split_key}/{scope}/{arm}: point estimate outside CI")
                checked += 1

    verification = {
        "ok": not problems,
        "problems": problems,
        "independent_selected_threshold": winner[0],
        "threshold_grid_recomputed": [
            {"threshold": row[0], "correct": row[1], "right_to_wrong": row[2],
             "patches": row[3], "n": row[4]} for row in grid
        ],
        "per_question_rows": len(rows),
        "summary_cells_checked": checked,
        "bootstrap_sanity": "point estimate checked to lie inside every reported interval",
    }
    write_json(run / "results/INDEPENDENT_VERIFICATION.json", verification)
    print(json.dumps(verification, ensure_ascii=False, indent=2))
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

