#!/usr/bin/env python3
"""Rebuild the paper's exact-dose figure and tables from per-question BIRD scores."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

MODELS = {
    "qwen3_0_6b": "Qwen3-0.6B",
    "qwen2_5_coder_1_5b": "Qwen2.5-Coder-1.5B",
    "llama3_2_3b": "Llama-3.2-3B",
}
ARMS = ("random", "hard", "drop")
COMPARISONS = (("random", "hard"), ("hard", "drop"), ("random", "drop"))
SEED = 20261206


def bootstrap(rows, comparisons):
    db_ids = np.asarray([r["db_id"] for r in rows])
    groups = np.asarray([db_ids == db for db in sorted(set(db_ids))], dtype=int)
    resample = np.random.default_rng(SEED).integers(0, len(groups), size=(10_000, len(groups)))
    denominators = groups.sum(axis=1)[resample].sum(axis=1)
    scores = {arm: np.asarray([int(row[f"{arm}_ex"]) for row in rows]) for arm in ARMS}
    assert all(set(arm) <= {0, 1} for arm in scores.values())
    contrasts = {}
    for lhs, rhs in comparisons:
        difference = scores[lhs] - scores[rhs]
        draws = 100 * (groups @ difference)[resample].sum(axis=1) / denominators
        contrasts[f"{lhs}_{rhs}"] = {
            "delta": float(100 * difference.mean()),
            "ci": np.quantile(draws, (0.025, 0.975)).tolist(),
            "wins": int((difference > 0).sum()),
            "losses": int((difference < 0).sum()),
        }
    return {"n": len(rows), "dbs": len(groups),
            "correct": {arm: int(scores[arm].sum()) for arm in ARMS}, "comparisons": contrasts}


def main_figure(summary, output, include_llama=False):
    models = list(MODELS.items()) if include_llama else list(MODELS.items())[:2]
    comparisons = COMPARISONS
    arm_keys = ARMS
    arm_names = ["Random +5", "Hard +5", "Drop 1"]
    plt.rcParams.update({
        'font.family':'DejaVu Sans','font.size':8.4,'axes.labelsize':8.8,
        'axes.titlesize':10.2,'axes.labelcolor':'#222a35','xtick.color':'#222a35','ytick.color':'#222a35',
        'savefig.facecolor':'white','axes.facecolor':'white',
    })
    fig = plt.figure(figsize=(8.6, 3.75 if include_llama else 3.37))
    fig.subplots_adjust(left=.105,right=.985,top=.86,bottom=.19,wspace=.84)
    ax0,ax1 = fig.subplots(1,2,gridspec_kw={'width_ratios':[.9,1.12]})
    colors=['#13698c','#983420','#236748']
    markers=['o','s','^']
    offsets = (-.18, 0, .18) if include_llama else (-.10, .10)
    contrast_limit = 29 if include_llama else 24
    contrast_label = 18.4 if include_llama else 14.9
    ticks = [0, 3, 6, 9, 12, 15] if include_llama else [0, 3, 6, 9, 12]
    legend=[]
    for axis in (ax0,ax1):
        axis.spines[['top','right','left']].set_visible(False)
        axis.spines['bottom'].set_color('#aeb8c4')
        axis.set_axisbelow(True)
        axis.tick_params(axis='y',length=0)
    y=np.arange(3)
    for index,(name,label) in enumerate(models):
        color=colors[index]
        position=y + offsets[index]
        result=summary[name]
        values=[100*result['correct'][key]/result['n'] for key in arm_keys]
        ax0.scatter(values,position,color=color,marker=markers[index],s=31,zorder=3)
        for value, ordinate in zip(values,position):
            ax0.annotate(f'{value:.2f}',(value,ordinate),xytext=(5,0),textcoords='offset points',
                         va='center',fontsize=7.8,color=color)
        for slot,(lhs,rhs) in enumerate(comparisons):
            contrast=result['comparisons'][f'{lhs}_{rhs}']
            value=contrast['delta']
            lo,hi=contrast['ci']
            ordinate=position[slot]
            ax1.errorbar(value,ordinate,xerr=[[value-lo],[hi-value]],fmt=markers[index],color=color,
                         linewidth=1.25,markersize=4.8,capsize=2.8,zorder=3)
            ax1.text(contrast_label,ordinate,f'{value:.2f} [{lo:.2f}, {hi:.2f}]',va='center',color=color,fontsize=7.4)
        legend.append(Line2D([0],[0],marker=markers[index],color=color,linestyle='none',label=label,markersize=5.2))
    ax0.set(title='A   Execution accuracy', xlabel='Execution accuracy (%)',yticks=y,yticklabels=arm_names,xlim=(7,36),ylim=(2.55,-.55))
    ax0.grid(axis='x',color='#e0e5eb',linewidth=.65)
    ax1.set(title='B   Paired differences',xlabel='Execution accuracy difference (pp)',yticks=y,ylim=(2.55,-.55),xlim=(-.8,contrast_limit))
    ax1.set_yticklabels(['Random − Hard','Hard − Drop','Random − Drop'])
    ax1.set_xticks(ticks)
    for x in ticks[1:]:
        ax1.axvline(x,color='#e0e5eb',linewidth=.65,zorder=0)
    ax1.axvline(0,color='#636e7a',linewidth=.8,linestyle='--',zorder=0)
    ax1.hlines([.5,1.5],-.8,contrast_limit,color='#edf0f4',linewidth=.75)
    fig.legend(handles=legend,loc='upper center',bbox_to_anchor=(.51,.99),ncol=len(models),frameon=False,fontsize=8.35)
    fig.text(.5,.035,'BIRD dev split B · 761 paired questions per model · 11 database clusters · 95% cluster bootstrap intervals',
             ha='center',fontsize=7.35,color='#485360')
    fig.savefig(output, dpi=325)
    plt.close(fig)


def write_csv(path, values):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--include-llama", action="store_true", help="plot all three generators")
    args = parser.parse_args()
    with args.scores.open(encoding="utf-8") as stream:
        by_model = {m: [] for m in MODELS}
        for row in csv.DictReader(stream):
            by_model[row["model"]].append(row)
    first_model = next(iter(MODELS))
    keys = sorted((int(r["question_id"]), r["db_id"]) for r in by_model[first_model])
    assert len(keys) == len(set(keys)) == 761 and len({db for _, db in keys}) == 11
    summaries = {}
    main_rows = []
    lengths = []
    for model, rows in by_model.items():
        rows.sort(key=lambda r: int(r["question_id"]))
        assert [(int(row["question_id"]), row["db_id"]) for row in rows] == keys
        result = summaries[model] = bootstrap(rows, COMPARISONS)
        for contrast, value in result["comparisons"].items():
            main_rows.append(dict(model=model, n=result["n"], databases=result["dbs"], contrast=contrast,
                                  random_correct=result["correct"]["random"], hard_correct=result["correct"]["hard"],
                                  drop_correct=result["correct"]["drop"], delta_pp=value["delta"],
                                  ci95_low_pp=value["ci"][0], ci95_high_pp=value["ci"][1],
                                  wins=value["wins"], losses=value["losses"]))
        if model != "llama3_2_3b":
            for threshold in (0, 2, 5, 10, 20):
                subset = [r for r in rows if abs(int(r["hard_input_tokens"]) - int(r["random_input_tokens"])) <= threshold]
                analysis = bootstrap(subset, (("random", "hard"),))
                effect = analysis["comparisons"]["random_hard"]
                lengths.append(dict(model=model, max_length_gap=threshold, n=analysis["n"], databases=analysis["dbs"],
                                    random_minus_hard_pp=effect["delta"], low_pp=effect["ci"][0], high_pp=effect["ci"][1],
                                    random_only_correct=effect["wins"], hard_only_correct=effect["losses"]))
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "exact_dose_table.csv", main_rows)
    write_csv(out / "prompt_length_table.csv", lengths)
    (out / "exact_dose_summary.json").write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8")
    main_figure(summaries, out / "exact_dose_main_figure.png", args.include_llama)


if __name__ == "__main__":
    main()
