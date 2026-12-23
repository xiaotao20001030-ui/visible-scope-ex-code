#!/usr/bin/env python3
"""Score hard-distractor arms and compare with matched random-add arms."""
import json
import sys
from pathlib import Path
from statistics import mean

import numpy as np

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
ARUN = BASE / "schema_analysis_20261105"
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ARUN))
import evaluate  # noqa: E402

MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
HARD = (5, 10, 20, 50)
LOW = (5, 10)
SAME = HARD


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def comparison(base, arm):
    diff = np.asarray(arm) - np.asarray(base)
    boot = np.random.default_rng(20261105).choice(diff, size=(2000, len(diff))).mean(axis=1)
    wins, losses = int(sum(diff > 0)), int(sum(diff < 0))
    return {"n": len(diff), "base_ex_pct": 100 * mean(base), "ex_pct": 100 * mean(arm),
            "wins": wins, "losses": losses, "flips": wins + losses,
            "delta_pp": 100 * float(diff.mean()),
            "delta_ci95_pp": (100 * np.quantile(boot, [.025, .975])).tolist()}


def plot(summary):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5), layout="constrained", sharey=True)
    for ax, model, title in zip(axes, MODELS, ("Qwen3-0.6B", "Qwen2.5-Coder-1.5B")):
        rows = summary[model]
        hard_x = [0, *HARD]
        hard_y = [0, *(rows[f"hardadd{n}"]["delta_pp"] for n in HARD)]
        rand_y = [0, *(rows[f"hardadd{n}"]["random_vs_oracle"]["delta_pp"] for n in HARD)]
        low_x = [0, *LOW]
        low_y = [0, *(rows[f"lowadd{n}"]["delta_pp"] for n in LOW)]
        same_y = [0, *(rows[f"sameadd{n}"]["delta_pp"] for n in SAME)]
        ax.plot(hard_x, hard_y, marker="o", label="GRAST top non-gold (hard)")
        ax.plot(hard_x, rand_y, marker="s", linestyle="--", label="random non-gold")
        ax.plot(hard_x, same_y, marker="D", linestyle="-.", label="random same-table non-gold")
        ax.plot(low_x, low_y, marker="^", linestyle=":", label="GRAST bottom non-gold")
        ax.axhline(0, linewidth=.7, color="0.5")
        ax.set(title=title, xlabel="Added non-gold columns", xticks=hard_x)
        ax.grid(axis="y", alpha=.2)
    axes[0].set_ylabel("Change from oracle EX (pp)")
    axes[0].legend(frameon=False, fontsize=8)
    fig.savefig(OUT / "results" / "hard_curve.png", dpi=240)
    fig.savefig(OUT / "results" / "hard_curve.pdf")


def main():
    evaluate.ART = OUT / "results"
    evaluate.ART.mkdir(parents=True, exist_ok=True)
    dev = json.loads((BASE.parent / "MINIDEV/dev_1534_20251106.json").read_text())
    labels = {str(r["question_id"]): r for r in
              json.loads((ARUN / "split_and_labels.json").read_text())}
    b_dev = [r for r in dev if labels[str(r["question_id"])]["split"] == "B"]
    variants = {}
    for row in jsonl(OUT / "hard.jsonl"):
        variants.setdefault(row["perturbation"]["family"], {})[row["question_id"]] = row
    dose = json.loads((ARUN / "results/dose_per_question.json").read_text())
    qids = [str(r["question_id"]) for r in b_dev]
    assert len(qids) == 767
    summary, per_question = {}, []
    for model in MODELS:
        preds = jsonl(OUT / "predictions" / f"{model}.jsonl")
        by_id = {r["variant_id"]: r for r in preds}
        assert len(by_id) == len(preds)
        base = [dose[model]["oracle"][q] for q in qids]
        out = {}
        scores_by_family = {}
        for family, rows in variants.items():
            selections = [rows[q] for q in qids]
            ids = [r["variant_id"] for r in selections]
            scores = evaluate.score(b_dev, {q: by_id[v] for q, v in zip(qids, ids)},
                                    model, "hard", family)
            scores_by_family[family] = scores
            n = int("".join(ch for ch in family if ch.isdigit()))
            entry = {
                **comparison(base, scores),
                "requested": n,
                "mean_actual": mean(r["actual"] for r in selections),
                "saturated": sum(r["actual"] < r["target"] for r in selections),
                "same_table_share": mean(r["hard_same_table"] / max(r["actual"], 1)
                                         for r in selections),
                "mean_rank_frac": mean(r["mean_rank_frac"] for r in selections if r["mean_rank_frac"] is not None),
            }
            if family.startswith("hardadd"):
                rand = [dose[model][f"add{n}"][q] for q in qids]
                entry["random_same_n"] = comparison(rand, scores)
                entry["random_vs_oracle"] = comparison(base, rand)
            out[family] = entry
            for q, hit in zip(qids, scores):
                per_question.append({"model": model, "question_id": q, "family": family,
                                     "correct": int(hit), "actual": rows[q]["actual"],
                                     "same_table": rows[q]["hard_same_table"],
                                     "mean_rank_frac": rows[q]["mean_rank_frac"]})
        for n in HARD:
            if f"sameadd{n}" in out and f"hardadd{n}" in out:
                out[f"hardadd{n}"]["hard_vs_same"] = comparison(
                    scores_by_family[f"sameadd{n}"], scores_by_family[f"hardadd{n}"])
        for n in LOW:
            if f"hardadd{n}" in out:
                low = [r["correct"] for r in per_question
                       if r["model"] == model and r["family"] == f"lowadd{n}"]
                hard = [r["correct"] for r in per_question
                        if r["model"] == model and r["family"] == f"hardadd{n}"]
                out[f"hardadd{n}"]["hard_vs_low"] = comparison(low, hard)
        summary[model] = out
    (OUT / "results" / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "results" / "per_question.json").write_text(
        json.dumps(per_question, ensure_ascii=False) + "\n", encoding="utf-8")
    plot(summary)
    print(json.dumps({m: {f: round(v["delta_pp"], 2) for f, v in d.items()}
                      for m, d in summary.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
