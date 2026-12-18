#!/usr/bin/env python3
"""Rebuild 7B estimates and same-family comparisons on the 761 paired questions. No databases, model inference, or network required."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import numpy as np

SEED, B = 20261206, 10_000
MAIN_ARMS = ("oracle", "add5", "hardadd5", "drop1")
METRICS = ("ordinary", "visible")
DIFFICULTIES = ("simple", "moderate", "challenging")


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def mcnemar(wins, losses):
    n = int(wins + losses)
    return min(1., 2 * sum(math.comb(n, k) for k in range(int(min(wins, losses)) + 1)) / (1 << n))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = ap.parse_args()
    root = Path(__file__).resolve().parent
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    for f,h in json.loads((root / "sources.json").read_text())["output_sha256"].items():
        assert hashlib.sha256((root / f).read_bytes()).hexdigest() == h
    with (root / "items.csv").open(encoding="utf8") as f:
        data = list(csv.DictReader(f))
    with (root / "reference_1_5b.csv").open(encoding="utf8") as f:
        ref = list(csv.DictReader(f))
    assert len(ref) == len(data) == 761
    assert all(x["question_id"] == y["question_id"] and x["db_id"] == y["db_id"] for x,y in zip(ref,data))
    models = ["qwen2_5_coder_7b"]
    means, contrasts, scope, between = [], [], [], []
    for m in models:
        slices = {"main": (data, MAIN_ARMS)}
        for diff in DIFFICULTIES:
            slices[diff] = ([r for r in data if r["difficulty"] == diff], MAIN_ARMS)
        for label, (rows, arms) in slices.items():
            ids = np.array([r["db_id"] for r in rows])
            groups = np.array([ids == db for db in sorted(set(ids))], dtype=int)
            sample = np.random.default_rng(SEED).integers(0, len(groups), size=(B, len(groups)))
            den = groups.sum(axis=1)[sample].sum(axis=1)
            def stat(x):
                draws = 100 * (groups @ x)[sample].sum(axis=1) / den
                lo, hi = np.quantile(draws, [0.025, 0.975])
                return dict(low=float(lo), high=float(hi))
            def contrast(lhs, rhs, metric, a, b):
                delta = a-b
                wins, losses = int((delta > 0).sum()), int((delta < 0).sum())
                return dict(slice=label, model=m, lhs=lhs, rhs=rhs, metric=metric, n=len(ids), dbs=len(groups),
                            wins=wins, losses=losses, delta=100*float(delta.mean()), **stat(delta), p=mcnemar(wins,losses))
            metric_scores = {}
            for metric in METRICS:
                scores = {a: np.array([int(r[f"{a}_{metric}"]) for r in rows]) for a in arms}
                metric_scores[metric] = scores
                for arm, x in scores.items():
                    assert set(x) <= {0,1}
                    means.append(dict(slice=label, model=m, arm=arm, metric=metric, n=len(ids), dbs=len(groups),
                                      correct=int(x.sum()), mean=100*float(x.mean()), **stat(x)))
                comps = []
                if "drop1" in arms:
                    comps += [(a,"drop1") for a in arms if a != "drop1"]
                    comps += [("oracle",a) for a in arms if a not in ("drop1","oracle")]
                if "hardadd5" in arms:
                    comps += [("add5","hardadd5")]
                for a,b in comps:
                    contrasts.append(contrast(a, b, metric, scores[a], scores[b]))
            hidden = {a: metric_scores["ordinary"][a]-metric_scores["visible"][a] for a in arms}
            for a, x in hidden.items():
                assert set(x) <= {0,1}
                scope.append(contrast(a, a, "ordinary_minus_visible", metric_scores["ordinary"][a], metric_scores["visible"][a]))
            for a,b in comps:
                # Change in (A - B) on switching to visible EX equals hidden hits B minus A.
                scope.append(contrast(a, b, "change_in_gap", hidden[b], hidden[a]))
            if label == "main":
                for metric in (*METRICS, "hidden"):
                    def score(arm, series):
                        if metric == "hidden":
                            return np.array([int(r[arm + "_ordinary"])-int(r[arm + "_visible"]) for r in series])
                        return np.array([int(r[arm + "_" + metric]) for r in series])
                    for arm in MAIN_ARMS:
                        result = contrast("7B","1.5B",metric,score(arm,rows),score(arm,ref))
                        result.pop("model")
                        between.append(dict(arm=arm, **result))
    leakage = []
    leakage = []
    for m in models:
        rows = data
        ids = np.array([r["db_id"] for r in rows])
        groups = np.array([ids == db for db in sorted(set(ids))], dtype=int)
        sample = np.random.default_rng(SEED).integers(0, len(groups), size=(B, len(groups)))
        for arm in MAIN_ARMS:
            ordinary = np.array([int(r[arm + "_ordinary"]) for r in rows])
            visible = np.array([int(r[arm + "_visible"]) for r in rows])
            hidden = ordinary - visible
            den = (groups @ ordinary)[sample].sum(axis=1)
            numer = (groups @ hidden)[sample].sum(axis=1)
            assert np.all(den > 0)
            lo, hi = np.quantile(100 * numer / den, [0.025, 0.975])
            leakage.append(dict(model=m, arm=arm, n_model_questions=len(rows), dbs=len(groups),
                                ordinary=int(ordinary.sum()), visible=int(visible.sum()), hidden=int(hidden.sum()),
                                conditional_percent=float(100 * hidden.sum() / ordinary.sum()), low=float(lo), high=float(hi)))
    for key, rows in (("leakage", leakage), ("means", means), ("contrasts", contrasts), ("between_models", between), ("scope", scope)):
        write_csv(out / (key+".csv"), rows)
    print("Generated", len(means), "means and", len(contrasts), "paired contrasts.")


if __name__ == "__main__":
    main()
