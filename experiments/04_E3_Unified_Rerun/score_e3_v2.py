#!/usr/bin/env python3
"""Score the regenerated E3/GRAST predictions with the official BIRD evaluator."""

import json
import sys
from pathlib import Path

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
ARUN = BASE / "schema_analysis_20261105"
E3 = BASE / "e3_rerun_20261107"
sys.path.insert(0, str(ARUN))
import evaluate  # noqa: E402
import prepare  # noqa: E402

FAMILIES = ("grast256", "e3_256")
import sys as _sys
MODELS = tuple(_sys.argv[1:]) or ("qwen3_0_6b", "qwen2_5_coder_1_5b")


def main():
    evaluate.ART = E3 / "results"
    evaluate.ART.mkdir(parents=True, exist_ok=True)
    dev = json.loads((BASE.parent / "MINIDEV/dev_1534_20251106.json").read_text())
    labels = {str(r["question_id"]): r for r in json.loads((ARUN / "split_and_labels.json").read_text())}
    variants = {}
    for line in (BASE / "e3_selector_20261103/dev_eval/dev_variants.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r["perturbation"]["family"] in FAMILIES:
            variants[(r["question_id"], r["perturbation"]["family"])] = r
    summary = {}
    for model in MODELS:
        preds = [json.loads(line) for line in (E3 / "predictions" / f"{model}.jsonl").read_text().splitlines() if line.strip()]
        by_family = {f: {p["question_id"]: p for p in preds if p["family"] == f} for f in FAMILIES}
        scores = {}
        for family in FAMILIES:
            scores[family] = evaluate.score(dev, by_family[family], model, "e3_v2", family)
        group = []
        for i, row in enumerate(dev):
            qid = str(row["question_id"])
            base = variants[(qid, "grast256")]
            new = variants[(qid, "e3_256")]
            left, right = set(base["schema_columns"]), set(new["schema_columns"])
            gold = set(labels[qid]["gold_columns"])
            group.append({"model": model, "question_id": qid, "db_id": row["db_id"],
                          "grast_correct": scores["grast256"][i], "e3_correct": scores["e3_256"][i],
                          "added": sorted(right - left), "removed": sorted(left - right),
                          "gold_added": sorted((right - left) & gold),
                          "gold_removed": sorted((left - right) & gold),
                          "distractors_added": len((right - left) - gold),
                          "distractors_removed": len((left - right) - gold),
                          "token_change": new["schema_token_count"] - base["schema_token_count"]})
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
                bins[category] = {**evaluate.comparison([r["grast_correct"] for r in rows],
                                                        [r["e3_correct"] for r in rows])}
        summary[model] = bins
    (E3 / "e3_v2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({m: {k: round(v["delta_pp"], 2) for k, v in d.items()} for m, d in summary.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
