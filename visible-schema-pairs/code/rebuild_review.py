"""Rebuild the new matched-budget and matched-cohort counts from frozen records."""
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]/"data"

def groups(name, fields):
    grouped = defaultdict(list)
    with (ROOT / name).open() as stream:
        for row in map(json.loads, stream):
            grouped[tuple(row[k] for k in fields)].append(row)
    return grouped

def main():
    token_groups = defaultdict(list)
    with (ROOT / "cutoff_token_cost.csv").open() as stream:
        for row in csv.DictReader(stream):
            token_groups[row["model"], int(row["k"])].append(int(row["incremental_schema_tokens"]))
    expected = json.loads((ROOT / "review_numbers.json").read_text())
    cutoffs = {"qwen3_0_6b": (8, 32), "qwen2_5_coder_1_5b": (16, 24), "llama3_2_3b": (32, 64)}
    for model, (k1, k2) in cutoffs.items():
        for i, cutoff in enumerate((k1, k2)):
            values = token_groups[model, cutoff]
            assert len(values) == 767
            assert round(mean(values), 2) == expected["k_means"][model][i][1]
    budget_counts = []
    for (cap, ranker), rows in sorted(groups("scored_B.jsonl", ["budget", "linker"]).items()):
        assert len({row["question_id"] for row in rows}) == len(rows) == 767
        ex = sum(r["ordinary_ex"] for r in rows)
        vs = sum(r["visible_scope_ex"] for r in rows)
        cover = sum(r["ordinary_ex"] and r["reference_complete"] for r in rows)
        added = sum(r["visible_scope_ex"] and not r["reference_complete"] for r in rows)
        excluded = sum(r["ordinary_ex"] and r["reference_complete"] and not r["visible_scope_ex"] for r in rows)
        assert cover + added - excluded == vs
        budget_counts.append([cap, ranker, mean(r["schema_tokens_added"] for r in rows), ex, vs, cover, added, excluded])
    assert budget_counts == expected["cap"]
    with (ROOT / "matched_gaps.csv").open() as stream:
        expected_gaps = {(r["model"], r["condition"]): int(r["exclusions"]) for r in csv.DictReader(stream)}
    observed = {}
    for (model,), rows in groups("matched_scope_pairs.jsonl", ["model"]).items():
        assert len({row["question_id"] for row in rows}) == len(rows) == 761
        retr = sum(r["retrieval_ex"]-r["retrieval_vs"] for r in rows)
        stress = sum(r["deleted_ex"]-r["deleted_vs"] for r in rows)
        observed.update({(model, "retr"): retr, (model, "stress"): stress, (model, "difference"): stress-retr})
    assert observed == expected_gaps
    print("PASS: six fixed-cap rows, six cutoff means, and three matched-cohort comparisons.")

if __name__ == "__main__":
    main()
