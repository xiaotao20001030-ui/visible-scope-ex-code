"""Quantify E3 and pruning null results under a frozen noise-floor margin."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

RUN = Path(__file__).resolve().parent
BASE = RUN.parent
SOURCES = {
    "noise": BASE / "schema_analysis_20261105/results/noise_summary.json",
    "pruning": BASE / "schema_analysis_20261105/pruning/results/B_summary.json",
    "e3": BASE / "teacher_followup_20261109/server_results/e3_rerun_20261107/e3_v2_summary.json",
}
EXPECTED_SHA256 = {
    "noise": "b1465c0f44d36324d38715e5d951c3ba582f11902ab29d678ee1cb2014d8498c",
    "pruning": "a1c7c129beaa8eb8faacf49aa326bdd55150686014f2e118427113be247eb058",
    "e3": "a0c501dd93ab575350e4194549d1f7b098cb4c17e466f6f53dbe7cf649b25be4",
}
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")


def load(name: str):
    path = SOURCES[name]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == EXPECTED_SHA256[name], (name, digest)
    return json.loads(path.read_text())


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def ceil_hundredth(value: float) -> float:
    return math.ceil((value - 1e-12) * 100) / 100


def assess(model: str, experiment: str, row: dict, margin: float) -> dict:
    lower, upper = row["delta_ci95_pp"]
    return {
        "model": model,
        "experiment": experiment,
        "n": row["n"],
        "delta_pp": row["delta_pp"],
        "ci95_lower_pp": lower,
        "ci95_upper_pp": upper,
        "noise_margin_pp": margin,
        "ci95_inside_noise_margin": lower >= -margin and upper <= margin,
        "max_plausible_benefit_pp": max(0.0, upper),
        "max_plausible_harm_pp": max(0.0, -lower),
        "max_plausible_absolute_effect_pp": max(abs(lower), abs(upper)),
    }


def main() -> None:
    noise, pruning, e3 = load("noise"), load("pruning"), load("e3")
    margins = {
        model: ceil_hundredth(max(abs(x) for x in noise[model]["delta_ci95_pp"]))
        for model in MODELS
    }
    rows = []
    for model in MODELS:
        rows.append(assess(model, "E3 unified", e3[model]["all"], margins[model]))
        pruning_key = next(iter(pruning[model]))
        rows.append(
            assess(model, f"pruning {pruning_key}", pruning[model][pruning_key], margins[model])
        )
    report = {
        "decision_rule": "complete paired-bootstrap 95% CI contained in the model-specific prior order-noise margin",
        "margin_derivation": "ceil(max(abs(prior order-noise 95% CI endpoints)), 0.01 pp)",
        "source_sha256": EXPECTED_SHA256,
        "model_margins_pp": margins,
        "all_results_inside_margin": all(row["ci95_inside_noise_margin"] for row in rows),
        "results": rows,
    }
    save(RUN / "results/equivalence_summary.json", report)
    csv_path = RUN / "results/equivalence_summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

