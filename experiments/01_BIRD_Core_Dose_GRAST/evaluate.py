"""Reuse the BIRD execution metric and report matched question-level effects."""
import csv
import json
import os
import subprocess
import sys
from statistics import mean

import numpy as np

from prepare import BASE, DB, DEV, DOSES, DROPS, KS, MODELS, OLD, RUN, jsonl, save

ART = RUN / "results"
ART.mkdir(exist_ok=True)


def read_scores(path, n):
    data = json.loads(path.read_text())
    assert [r["sql_idx"] for r in data] == list(range(n)), path
    assert all(r["res"] in (0, 1) for r in data)
    return [r["res"] for r in data]


def score(dev, by_qid, model, stage, family):
    case = ART / "official" / stage / model / family
    case.mkdir(parents=True, exist_ok=True)
    result = case / "scores.json"
    if not result.exists():
        gold = []
        preds = {}
        for i, row in enumerate(dev):
            pred = by_qid[str(row["question_id"])]
            assert row["db_id"] == pred["db_id"]
            sql = (pred["predicted_sql"] or "").replace("\n", " ").replace("\t", " ").replace("\r", " ")
            assert "----- bird -----" not in sql
            preds[str(i)] = f"{sql}\t----- bird -----\t{row['db_id']}"
            gt = row["SQL"].replace("\n", " ").replace("\t", " ").replace("\r", " ")
            gold.append(f"{gt}\t{row['db_id']}\n")
        save(case / "predict_dev.json", preds)
        save(case / "dev.json", dev)
        (case / "dev_gold.sql").write_text("".join(gold), encoding="utf-8")
        adapter = ART / "evaluation_dump.py"
        source = (BASE / "official_eval_20261103/src/evaluation.py").read_text()
        connect = "    conn = sqlite3.connect(db_path)"
        marker = "    exec_result = sort_results(exec_result)"
        assert source.count(connect) == source.count(marker) == 1
        source = source.replace(connect, "    from pathlib import Path\n"
                                "    conn = sqlite3.connect(Path(db_path).as_uri() + '?mode=ro', uri=True)\n"
                                "    conn.execute('PRAGMA query_only=ON')", 1)
        source = source.replace(marker, marker + "\n    with open(__import__('os').environ['EXEC_OUT'], 'w') as stream:"
                                "\n        json.dump(exec_result, stream)", 1)
        adapter.write_text(source, encoding="utf-8")
        cmd = [sys.executable, str(adapter), "--predicted_sql_path", str(case) + "/",
               "--ground_truth_path", str(case) + "/", "--data_mode", "dev",
               "--db_root_path", str(DB) + "/", "--num_cpus", "16", "--meta_time_out", "30",
               "--mode_gt", "gt", "--mode_predict", "gpt", "--diff_json_path", str(case / "dev.json")]
        tmp = case / "scores.tmp"
        with (case / "score.log").open("w") as log:
            subprocess.run(cmd, env={**os.environ, "EXEC_OUT": str(tmp)}, stdout=log,
                           stderr=subprocess.STDOUT, check=True)
        read_scores(tmp, len(dev))
        tmp.replace(result)
        print(f"scored {stage}/{model}/{family}: {len(dev)}", flush=True)
    return read_scores(result, len(dev))


def comparison(base, arm):
    diff = np.asarray(arm) - np.asarray(base)
    boot = np.random.default_rng(20261105).choice(diff, size=(2000, len(diff))).mean(axis=1)
    wins, losses = int(sum(diff > 0)), int(sum(diff < 0))
    return {"n": len(diff), "base_ex_pct": 100 * mean(base), "ex_pct": 100 * mean(arm),
            "wins": wins, "losses": losses, "flips": wins + losses,
            "delta_pp": 100 * float(diff.mean()),
            "delta_ci95_pp": (100 * np.quantile(boot, [.025, .975])).tolist()}


def summarize_dose(results, variants):
    families = [f"add{i}" for i in DOSES] + [f"drop{i}" for i in DROPS]
    common = {prefix: {qid for qid, r in variants["oracle"].items()
                       if all(variants[fam][qid]["actual"] == variants[fam][qid]["target"]
                              for fam in families if fam.startswith(prefix))}
              for prefix in ("add", "drop")}
    output = {}
    for model, by_family in results.items():
        output[model] = {}
        for family in ("oracle", *families):
            arm = by_family[family]
            base = by_family["oracle"]
            keys = list(base)
            rows = [variants[family][qid] for qid in keys]
            exact = common["add" if family.startswith("add") else "drop"]
            output[model][family] = {
                **comparison(list(base.values()), [arm[qid] for qid in keys]),
                "requested": rows[0]["target"], "mean_actual": mean(r["actual"] for r in rows),
                "saturated": sum(r["actual"] < r["target"] for r in rows),
                "common_exact": comparison([base[qid] for qid in keys if qid in exact],
                                           [arm[qid] for qid in keys if qid in exact])
                if exact and family != "oracle" else None,
            }
    return output


def plot_dose(report):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.5), layout="constrained", sharey=True)
    for ax, prefix, doses, title in zip(axes, ("add", "drop"), (DOSES, DROPS),
                                       ("Add distractor columns", "Remove gold columns")):
        for model, label in zip(MODELS, ("Qwen3-0.6B", "Qwen2.5-Coder-1.5B")):
            points = [report[model]["oracle"], *(report[model][f"{prefix}{n}"] for n in doses)]
            centers = [r["delta_pp"] for r in points]
            intervals = [r["delta_ci95_pp"] for r in points]
            x = (0, *doses)
            line, = ax.plot(x, centers, marker="o", label=label)
            ax.fill_between(x, [r[0] for r in intervals], [r[1] for r in intervals],
                            color=line.get_color(), alpha=.14)
        ax.axhline(0, linewidth=.7, color="0.5")
        ax.set(title=title, xlabel="Requested columns", xticks=(0, *doses))
        ax.grid(axis="y", alpha=.2)
    axes[0].set_ylabel("Change from oracle EX (pp)")
    axes[0].legend(frameon=False, fontsize=8)
    fig.savefig(ART / "dose_curve.png", dpi=240)
    fig.savefig(ART / "dose_curve.pdf")


def summarize_e3(dev):
    labels = {r["question_id"]: r for r in json.loads((RUN / "split_and_labels.json").read_text())}
    schema = {(str(r["question_id"]), r["perturbation"]["family"]): r
              for r in jsonl(OLD / "dev_eval/dev_variants.jsonl")}
    report = {}
    records = []
    for model in MODELS:
        anchor, e3 = (read_scores(OLD / "official/results" / f"{model}_{fam}.exec.json", len(dev))
                      for fam in ("grast256", "e3_256"))
        group = []
        for row, before, after in zip(dev, anchor, e3):
            qid = str(row["question_id"])
            base, new = (schema[qid, fam] for fam in ("grast256", "e3_256"))
            left, right = set(base["schema_columns"]), set(new["schema_columns"])
            gold = set(labels[qid]["gold_columns"])
            group.append({"model": model, "question_id": qid, "db_id": row["db_id"],
                          "split": labels[qid]["split"], "grast_correct": before, "e3_correct": after,
                          "added": sorted(right - left), "removed": sorted(left - right),
                          "gold_added": sorted((right - left) & gold),
                          "gold_removed": sorted((left - right) & gold),
                          "distractors_added": len((right - left) - gold),
                          "distractors_removed": len((left - right) - gold),
                          "token_change": new["schema_token_count"] - base["schema_token_count"]})
        records.extend(group)
        bins = {}
        for category, rows in {
            "all": group,
            "added_gold_only": [r for r in group if r["gold_added"] and not r["gold_removed"]],
            "removed_gold_only": [r for r in group if r["gold_removed"] and not r["gold_added"]],
            "both_gold_changes": [r for r in group if r["gold_removed"] and r["gold_added"]],
            "distractor_change_only": [r for r in group if not (r["gold_added"] or r["gold_removed"])
                                       and (r["added"] or r["removed"])],
            "same_columns": [r for r in group if not (r["added"] or r["removed"])],
        }.items():
            if rows:
                bins[category] = {**comparison([r["grast_correct"] for r in rows],
                                               [r["e3_correct"] for r in rows]),
                                  "mean_token_change": mean(r["token_change"] for r in rows),
                                  "mean_added": mean(len(r["added"]) for r in rows),
                                  "mean_removed": mean(len(r["removed"]) for r in rows)}
        report[model] = bins
    save(ART / "e3_switches.json", records)
    save(ART / "e3_summary.json", report)


def main(stage):
    dev = json.loads(DEV.read_text())
    if stage == "e3":
        summarize_e3(dev)
        return
    file = "k_candidates" if stage.startswith("k_") else stage
    variants = {}
    for row in jsonl(RUN / f"{file}.jsonl"):
        variants.setdefault(row["perturbation"]["family"], {})[row["question_id"]] = row
    results, k_report = {}, {}
    selections = json.loads((RUN / "selected_k.json").read_text()) if stage == "k_b" else {}
    for model in MODELS:
        results[model], k_report[model] = {}, {}
        families = [f"k{selections[model]}"] if stage == "k_b" else list(variants)
        preds = jsonl(RUN / "predictions" / stage / f"{model}.jsonl")
        by_id = {r["variant_id"]: r for r in preds}
        assert len(by_id) == len(preds)
        expected = set()
        for family in families:
            by_qid = variants[family]
            subset = [r for r in dev if not stage.startswith("k_") or
                      by_qid[str(r["question_id"])]["split"].lower() == stage[-1]]
            qids = [str(r["question_id"]) for r in subset]
            selected = [by_qid[qid] for qid in qids]
            ids = [r["variant_id"] for r in selected]
            expected.update(ids)
            assert len(ids) == (767 if stage.startswith("k_") else 1534)
            answers = score(subset, {qid: by_id[vid] for qid, vid in zip(qids, ids)}, model, stage, family)
            results[model][family] = dict(zip(qids, answers))
            if stage.startswith("k_"):
                k_report[model][family] = {
                    "n": len(answers), "correct": sum(answers), "ex_pct": 100 * mean(answers),
                    "mean_columns": mean(r["actual"] for r in selected),
                    "mean_distractors": mean(r["distractors"] for r in selected),
                    "gold_recall_pct": 100 * sum(r["gold_hits"] for r in selected) /
                    sum(r["gold_total"] for r in selected),
                }
        assert set(by_id) == expected
    if stage == "noise":
        report = {m: {**comparison(list(r["order_base"].values()), list(r["order_shuffle"].values())),
                      "changed_order": sum(row["order_changed"] for row in variants["order_shuffle"].values())}
                  for m, r in results.items()}
    elif stage == "dose":
        report = summarize_dose(results, variants)
        plot_dose(report)
    else:
        report = k_report
        if stage == "k_a":
            best = {m: max(KS, key=lambda k: (report[m][f"k{k}"]["correct"], -k)) for m in MODELS}
            save(RUN / "selected_k.json", best)
    save(ART / f"{stage}_summary.json", report)
    save(ART / f"{stage}_per_question.json", results)
    if stage == "dose":
        with (ART / "dose_curve.csv").open("w", newline="") as stream:
            fields = ["model", "family", "n", "requested", "mean_actual", "saturated",
                      "base_ex_pct", "ex_pct", "delta_pp", "delta_ci95_pp", "wins", "losses", "flips"]
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for model, rows in report.items():
                for family, row in rows.items():
                    writer.writerow(dict(row, model=model, family=family))


if __name__ == "__main__":
    main(sys.argv[1])
