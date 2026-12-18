#!/usr/bin/env python3
"""Summarize exact-dose paired Spider outcomes. Only pairs.csv and NumPy are required."""
import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

SEED, DRAWS = 20261217, 10_000
ARMS = ("oracle", "add5", "drop1")
OUTCOMES = ("ordinary", "visible")
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b", "llama3_2_3b")
SCORERS = ("original", "unified")


def exact_mcnemar(wins, losses):
    n = wins + losses
    tail = sum(math.comb(n, k) for k in range(min(wins, losses) + 1))
    return min(1.0, (2 * tail) / (1 << n))


def read_pairs(path):
    grouped = defaultdict(dict)
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["model"], row["scorer"])
            q = int(row["question_id"])
            if q in grouped[key]:
                raise ValueError("Repeated question in a model/scorer cell")
            for arm in ARMS:
                for outcome in OUTCOMES:
                    field = f"{arm}_{outcome}"
                    row[field] = int(row[field])
                scores = (row[f"{arm}_ordinary"], row[f"{arm}_visible"])
                if scores != {"allowed": (1, 1), "hidden_access": (1, 0),
                              "compile_failure": (1, 0), "not_ordinary_correct": (0, 0)}[row[f"{arm}_status"]]:
                    raise ValueError("Score and audit status disagree")
            grouped[key][q] = row
    if set(grouped) != {(model, scorer) for model in MODELS for scorer in SCORERS}:
        raise ValueError("Unexpected model/scorer cells")
    first = next(iter(grouped.values()))
    cohort = {q: row["db_id"] for q, row in first.items()}
    if len(cohort) != 958 or len(set(cohort.values())) != 20:
        raise ValueError("Unexpected cohort")
    if any({q: row["db_id"] for q, row in rows.items()} != cohort for rows in grouped.values()):
        raise ValueError("Cohorts differ across model/scorer cells")
    return grouped


def summarize(grouped):
    first = next(iter(grouped.values()))
    ids = sorted(first)
    db = np.array([first[q]["db_id"] for q in ids])
    groups = np.array([db == d for d in sorted(set(db))], dtype=int)
    sample = np.random.default_rng(SEED).integers(0, len(groups), (DRAWS, len(groups)))
    sizes = groups.sum(axis=1)[sample].sum(axis=1)

    def stats(diff):
        estimates = 100 * (groups @ diff)[sample].sum(axis=1) / sizes
        return {"delta_pp": float(diff.mean() * 100),
                "ci95_pp": np.quantile(estimates, [0.025, 0.975]).tolist()}

    summaries, flat = [], []
    for scorer in SCORERS:
        for model in MODELS:
            rows = grouped[model, scorer]
            summary = {"model": model, "scorer": scorer, "n": len(ids), "databases": len(groups)}
            labels = {(arm, outcome): np.array([rows[q][f"{arm}_{outcome}"] for q in ids], dtype=int)
                      for arm in ARMS for outcome in OUTCOMES}
            for arm in ARMS:
                summary[arm] = {outcome: int(labels[arm, outcome].sum()) for outcome in OUTCOMES}
                summary[arm]["statuses"] = dict(Counter(rows[q][f"{arm}_status"] for q in ids))
            for outcome in OUTCOMES:
                diff = labels["add5", outcome] - labels["drop1", outcome]
                wins, losses = int((diff > 0).sum()), int((diff < 0).sum())
                summary[outcome] = result = {**stats(diff), "r_only": wins, "d_only": losses,
                                             "exact_mcnemar_p": exact_mcnemar(wins, losses)}
                record = {"model": model, "scorer": scorer, "outcome": outcome,
                          "n": len(ids), "databases": len(groups)}
                for arm in ARMS:
                    record[arm] = summary[arm][outcome]
                    record[f"{arm}_pct"] = 100 * summary[arm][outcome] / len(ids)
                record.update(delta_pp=result["delta_pp"], ci95_lo=result["ci95_pp"][0],
                              ci95_hi=result["ci95_pp"][1], r_only=wins, d_only=losses,
                              exact_mcnemar_p=result["exact_mcnemar_p"])
                flat.append(record)
            excluded = {arm: labels[arm, "ordinary"] - labels[arm, "visible"] for arm in ARMS}
            summary["increase_in_delta_after_audit"] = stats(excluded["drop1"] - excluded["add5"])
            summaries.append(summary)
    return {"results": summaries, "bootstrap": {"seed": SEED, "draws": DRAWS, "unit": "database"}}, flat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parent
    parser.add_argument("--input", type=Path, default=base / "pairs.csv")
    parser.add_argument("--output-dir", type=Path, default=base)
    args = parser.parse_args()
    summary, flat = summarize(read_pairs(args.input))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    with (args.output_dir / "summary.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flat)


if __name__ == "__main__":
    main()
