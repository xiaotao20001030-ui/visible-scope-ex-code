#!/usr/bin/env python3
"""Exact-dose paired contrasts for the hard-distractor arms."""
import json
from pathlib import Path

import numpy as np

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
ARUN = BASE / "schema_analysis_20261105"
OUT = Path(__file__).resolve().parent
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
DOSES = (5, 10, 20, 50)


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def comparison(base, arm):
    diff = np.asarray(arm) - np.asarray(base)
    boot = np.random.default_rng(20261105).choice(diff, size=(2000, len(diff))).mean(axis=1)
    return {"n": len(diff), "delta_pp": 100 * float(diff.mean()),
            "delta_ci95_pp": (100 * np.quantile(boot, [.025, .975])).tolist(),
            "wins": int(sum(diff > 0)), "losses": int(sum(diff < 0))}


def main():
    rows = json.loads((OUT / "results" / "per_question.json").read_text())
    per = {}
    for row in rows:
        per.setdefault(row["model"], {}).setdefault(row["family"], {})[row["question_id"]] = row
    random_actual = {}
    for row in jsonl(ARUN / "dose.jsonl"):
        family = row["perturbation"]["family"]
        if family.startswith("add"):
            random_actual.setdefault(family, {})[row["question_id"]] = row["actual"]
    dose = json.loads((ARUN / "results" / "dose_per_question.json").read_text())
    report = {}
    for model in MODELS:
        report[model] = {}
        for n in DOSES:
            hard, same = per[model][f"hardadd{n}"], per[model][f"sameadd{n}"]
            q_same = [q for q in hard if hard[q]["actual"] == n and same[q]["actual"] == n]
            q_rand = [q for q in hard if hard[q]["actual"] == n
                      and random_actual[f"add{n}"].get(q) == n]
            report[model][str(n)] = {
                "hard_vs_same": comparison([same[q]["correct"] for q in q_same],
                                           [hard[q]["correct"] for q in q_same]),
                "hard_vs_random": comparison([dose[model][f"add{n}"][q] for q in q_rand],
                                             [hard[q]["correct"] for q in q_rand]),
            }
    (OUT / "results" / "exact_dose.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({m: {n: {k: round(v["delta_pp"], 2) for k, v in x.items()}
                          for n, x in d.items()} for m, d in report.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
