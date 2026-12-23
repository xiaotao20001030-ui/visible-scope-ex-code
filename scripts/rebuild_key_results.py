#!/usr/bin/env python3
"""Rebuild a compact paper-facing result table from archived JSON summaries."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "derived"


def read(relative: str):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def row(experiment, dataset, model, condition, n, ex, delta, low, high, source):
    return {
        "experiment": experiment,
        "dataset": dataset,
        "model": model,
        "condition": condition,
        "n": n,
        "ex_pct": ex,
        "delta_pp": delta,
        "ci95_low_pp": low,
        "ci95_high_pp": high,
        "source": source,
    }


def main() -> None:
    dose_path = "experiments/01_BIRD_Core_Dose_GRAST/results/dose_summary.json"
    dose = read(dose_path)
    rows = []
    labels = {"qwen3_0_6b": "Qwen3-0.6B", "qwen2_5_coder_1_5b": "Qwen2.5-Coder-1.5B"}
    for key, label in labels.items():
        for family in ("oracle", "add5", "drop1"):
            item = dose[key][family]
            low, high = item["delta_ci95_pp"]
            rows.append(row("random_dose", "BIRD-dev", label, family, item["n"], item["ex_pct"], item["delta_pp"], low, high, dose_path))

    hard_path = "experiments/02_Hard_Distractor/results/summary.json"
    hard = read(hard_path)
    for key, label in labels.items():
        item = hard[key]["hardadd5"]
        low, high = item["delta_ci95_pp"]
        rows.append(row("hard_distractor", "BIRD-dev-B", label, "hardadd5", item["n"], item["ex_pct"], item["delta_pp"], low, high, hard_path))

    llama_path = "experiments/05_Multiseed_and_Llama_Replication/results/dose_core_summary.json"
    llama = read(llama_path)["llama3_2_3b"]
    rows.append(row("cross_family", "BIRD-dev", "Llama-3.2-3B", "oracle", llama["oracle"]["n"], llama["oracle"]["ex_pct"], 0.0, 0.0, 0.0, llama_path))
    for family in ("add5", "drop1"):
        item = llama[family]
        low, high = item["delta_ci95_question_pp"]
        rows.append(row("cross_family", "BIRD-dev", "Llama-3.2-3B", family, item["n"], item["ex_pct"], item["delta_pp"], low, high, llama_path))

    exact_path = "experiments/05_Multiseed_and_Llama_Replication/results/llama_hard_add5_20261206/summary.json"
    exact = read(exact_path)
    for left, right in (("add5", "hardadd5"), ("hardadd5", "drop1"), ("add5", "drop1")):
        item = exact["contrasts"][f"{left}_minus_{right}"]
        low, high = item["ci95_database_pp"]
        rows.append(row("exact_dose_followup", "BIRD-dev-B", "Llama-3.2-3B", f"{left}-vs-{right}",
                        exact["n"], exact["execution_pct"][left], item["delta_pp"], low, high, exact_path))

    e3_path = "experiments/04_E3_Unified_Rerun/e3_v2_summary.json"
    e3 = read(e3_path)
    for key, label in labels.items():
        item = e3[key]["all"]
        low, high = item["delta_ci95_pp"]
        rows.append(row("e3_unified", "BIRD-dev", label, "E3@256-vs-GRAST@256", item["n"], item["ex_pct"], item["delta_pp"], low, high, e3_path))

    OUT.mkdir(exist_ok=True)
    fields = list(rows[0])
    with (OUT / "key_results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Reconstructed key results",
        "",
        "| Experiment | Dataset | Model | Condition | n | EX (%) | Delta (pp) | 95% CI (pp) |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for item in rows:
        lines.append(
            f"| {item['experiment']} | {item['dataset']} | {item['model']} | {item['condition']} | "
            f"{item['n']} | {item['ex_pct']:.2f} | {item['delta_pp']:.2f} | "
            f"[{item['ci95_low_pp']:.2f}, {item['ci95_high_pp']:.2f}] |"
        )
    lines.extend(["", "Machine-readable source paths are recorded in `key_results.csv`.", ""])
    (OUT / "key_results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()

