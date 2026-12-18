#!/usr/bin/env python3
"""Rebuild all estimates from items.csv. No databases, model inference, or network required."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import numpy as np

SEED, B = 20261206, 10_000
MAIN_ARMS = ("oracle", "add5", "hardadd5", "drop1")
DOSES = (5, 10, 20, 50)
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
    path = root / "items.csv"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == json.loads((root / "sources.json").read_text())["items_sha256"]
    with path.open(encoding="utf8") as f:
        data = list(csv.DictReader(f))
    models = list(dict.fromkeys(i["model"] for i in data))
    assert len(models) == 3
    means, contrasts, saturation, cross, scope = [], [], [], [], []
    for m in models:
        dev = [i for i in data if i["model"] == m]
        assert len(dev) == len(set(i["question_id"] for i in dev)) == 1534
        split = [r for r in dev if r["split"] == "B"]
        paired = [r for r in dev if int(r["paired"])]
        assert len(split) == 767 and len(paired) == 761
        if m == models[0]:
            for scope_label, rows in (("dev", dev), ("B", split), ("main", paired)):
                pool = np.array([int(r["available_distractors"]) for r in rows])
                for d in DOSES:
                    saturation.append(dict(slice=scope_label, dose=d, n=len(pool), underdose=int((pool < d).sum()),
                                           exact_exhausted=int((pool == d).sum()), unsaturated=int((pool > d).sum()),
                                           realized_mean=float(np.minimum(pool,d).mean())))
        slices = {"main": (paired, MAIN_ARMS)}
        for diff in DIFFICULTIES:
            slices[diff] = ([r for r in paired if r["difficulty"] == diff], MAIN_ARMS)
        if paired[0]["random_input_tokens"]:
            for limit in (0, 2, 5, 10, 20):
                rows = [r for r in paired if abs(int(r["random_input_tokens"]) - int(r["hard_input_tokens"])) <= limit]
                slices[f"length{limit}"] = (rows, ("add5", "hardadd5"))
        if not dev[0]["add50_ordinary"]:
            slices["dev"] = (dev, ("oracle", "add5", "drop1"))
            slices["B"] = (split, ("oracle", "add5", "drop1"))
        if dev[0]["add50_ordinary"]:
            all_arms = ("oracle",) + tuple(f"add{d}" for d in DOSES) + ("drop1",)
            slices["dev"] = (dev, all_arms)
            slices["B"] = (split, all_arms)
            for d in (20, 50):
                dose_arms = tuple(a for a in all_arms if a != "add50" or d == 50)
                for suffix, group in (("", dev), ("_B", split)):
                    slices[f"unsat{d}{suffix}"] = ([r for r in group if int(r["available_distractors"]) > d], dose_arms)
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
                if label.startswith("unsat"):
                    # Find the first tested positive dose with EX <= drop1. Do not fit between points.
                    levels = [d for d in DOSES if f"add{d}" in arms]
                    diffs = [int((scores[a] - scores["drop1"]).sum()) for a in arms if a != "drop1"]
                    assert diffs[0] > 0
                    j = next((k for k,x in enumerate(diffs) if x <= 0), None)
                    x = [0] + levels
                    cross.append(dict(slice=label, model=m, metric=metric, n=len(ids), dbs=len(groups),
                                      lower_tested=x[j-1] if j is not None else x[-1], upper_tested=x[j] if j is not None else "",
                                      status="observed_sign_change" if j is not None else "no_crossing_on_grid",
                                      nonincreasing=int(all(a>=b for a,b in zip(diffs,diffs[1:]))),
                                      signed_correct_counts_vs_drop1=" ".join(map(str, diffs))))
            hidden = {a: metric_scores["ordinary"][a]-metric_scores["visible"][a] for a in arms}
            for a, x in hidden.items():
                assert set(x) <= {0,1}
                scope.append(contrast(a, a, "ordinary_minus_visible", metric_scores["ordinary"][a], metric_scores["visible"][a]))
            for a,b in comps:
                # Change in (A - B) on switching to visible EX equals hidden hits B minus A.
                scope.append(contrast(a, b, "change_in_gap", hidden[b], hidden[a]))
    leakage = []
    for m in models + ["pooled"]:
        rows = [r for r in data if int(r["paired"]) and (m == "pooled" or r["model"] == m)]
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
    for key, rows in (("leakage", leakage), ("means", means), ("contrasts", contrasts), ("saturation", saturation),
                      ("crossings", cross), ("scope", scope)):
        write_csv(out / (key+".csv"), rows)
    print("Generated", len(means), "means and", len(contrasts), "paired contrasts.")


if __name__ == "__main__":
    main()
