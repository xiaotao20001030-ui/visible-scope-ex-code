#!/usr/bin/env python3
"""Cross-check frozen variants, archived baselines, predictions, and score indices."""

import argparse
from pathlib import Path

from run import ARMS, EXPECTED_K, MAX_GAP, digest, read, records


def verify(output, package):
    core = package / "experiments/01_BIRD_Core_Dose_GRAST"
    labels = {row["question_id"]: row for row in read(core / "split_and_labels.json")}
    ranks = {str(row["question_id"]): row["ranked_columns"]
             for row in records(package / "data/frozen_inputs/grast_rankings_runA.jsonl")}
    baseline = read(core / "results/k_b_per_question.json")
    protocol = read(output / "protocol.json")
    ids = protocol["all_ids"]
    length_matched = set(ids)
    assert len(ids) == len(set(ids)) == 553
    assert all(labels[q]["split"] == "B" for q in ids)
    assert sorted({labels[q]["db_id"] for q in ids}) == protocol["databases"]
    inputs = protocol["source_sha256"]
    assert inputs["variants"] == digest(core / "k_candidates.jsonl")
    assert inputs["labels"] == digest(core / "split_and_labels.json")
    assert inputs["ranking"] == digest(package / "data/frozen_inputs/grast_rankings_runA.jsonl")
    anchors = {(r["question_id"], r["target"]): r for r in records(core / "k_candidates.jsonl")
               if r["question_id"] in ids and r["target"] in EXPECTED_K.values()}
    for model, k in EXPECTED_K.items():
        archive = core / "predictions/k_b" / f"{model}.jsonl"
        assert inputs[f"{model}/archive_predictions"] == digest(archive)
        assert inputs[f"{model}/archive_scores"] == digest(core / "results/k_b_per_question.json")
        variants = read(output / f"variants_{model}.json")
        assert list(variants) == ids
        predictions = list(records(output / f"predictions_{model}.jsonl"))
        by_variant = {r["variant_id"]: r for r in predictions}
        assert len(predictions) == len(by_variant) == 2*len(ids)
        per_question = read(output / f"per_question_{model}.json")
        assert [r["question_id"] for r in per_question] == ids
        for score in per_question:
            q = score["question_id"]
            choice = variants[q]
            arms = choice["arms"]
            anchor = arms["base"]
            rank = ranks[q]
            label = labels[q]
            assert score["db_id"] == anchor["db_id"] == label["db_id"]
            assert {key: value for key, value in anchor.items() if key != "input_tokens"} == anchors[q, k]
            assert score["removed"] == choice["removed"] and score["added"] == choice["added"]
            removed = choice["removed"]
            slot = choice["slot"]
            gold = set(label["gold_columns"])
            original = anchor["schema_columns"]
            assert removed in gold and original[slot] == removed
            for arm in ARMS:
                row = arms[arm]
                assessment = score["arms"][arm]
                assert assessment["input_tokens"] == row["input_tokens"]
                assert assessment["visible_ex"] <= assessment["ex"]
                if arm == "base":
                    assert assessment["ex"] == baseline[model][f"k{k}"][q]
                    continue
                added = choice["added"][arm]
                assert added not in set(original) | gold
                assert added.split(".",1)[0] == removed.split(".",1)[0]
                assert row["schema_columns"] == original[:slot] + [added] + original[slot+1:]
                assert row["gold_hits"] == anchor["gold_hits"] - 1
                assert choice["ranks"][added] == rank.index(added)+1 > k
                prediction = by_variant[row["variant_id"]]
                assert (prediction["question_id"], prediction["family"], prediction["model_key"]) == (q, arm, model)
                assert prediction["db_id"] == row["db_id"] and prediction["input_tokens"] == row["input_tokens"]
            assert choice["ranks"][choice["added"]["hard_swap"]] < choice["ranks"][choice["added"]["random_swap"]]
            lengths = [arms[a]["input_tokens"] for a in ARMS]
            if max(lengths)-min(lengths) > MAX_GAP:
                length_matched.discard(q)
        for arm in ARMS:
            folder = output / f"official_{model}/official/fixed_budget_swap/{model}/{arm}"
            raw = read(folder / "scores.json")
            assert [r["sql_idx"] for r in raw] == list(range(len(ids)))
            assert [r["res"] for r in raw] == [r["arms"][arm]["ex"] for r in per_question]
        assert {r["question_id"] for r in per_question if r["primary"]} == set(protocol["primary_ids"])
    assert length_matched == set(protocol["primary_ids"])
    return {"total_questions": len(ids), "primary_questions": len(length_matched),
            "new_predictions": 2*len(ids)*len(EXPECTED_K),
            "verified_score_flags": len(ids)*len(ARMS)*len(EXPECTED_K),
            "archived_baseline_label_differences": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--package", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    for key, result in verify(args.results, args.package).items():
        print(f"{key}={result}")


if __name__ == "__main__":
    main()
