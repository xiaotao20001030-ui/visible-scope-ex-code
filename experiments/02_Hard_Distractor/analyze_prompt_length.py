#!/usr/bin/env python3
"""Audit serialized prompt lengths on the frozen 761-question BIRD comparison."""

import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy

import numpy as np
from tokenizers import __version__ as tokenizers_version
from transformers import AutoTokenizer, __version__ as transformers_version


PACKAGE = Path(__file__).resolve().parents[2]
CORE = PACKAGE / "experiments/01_BIRD_Core_Dose_GRAST"
HARD = PACKAGE / "experiments/02_Hard_Distractor"
GENERATION = PACKAGE / "third_party/generation"
ARMS = ("random", "hard", "drop")
CONTRASTS = (("random", "hard"), ("hard", "drop"), ("random", "drop"))
THRESHOLDS = (0, 5, 10, 20)
SEED = 20261206
BOOTSTRAP_DRAWS = 10_000
MODELS = {
    "qwen3_0_6b": ("Qwen3-0.6B", "c1899de289a04d12100db370d81485cdf75e47ca",
                   "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"),
    "qwen2_5_coder_1_5b": ("Qwen2.5-Coder-1.5B-Instruct", "2e1fd397ee46e1388853d2af2c993145b0f1098a",
                           "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def archived_variants():
    rows = {}
    for path, families in (
        (CORE / "dose.jsonl", {"add5": "random", "drop1": "drop"}),
        (HARD / "hard.jsonl", {"hardadd5": "hard"}),
    ):
        for row in read_jsonl(path):
            family = row["perturbation"]["family"]
            if row["split"] == "B" and family in families:
                rows.setdefault(row["question_id"], {})[families[family]] = row

    selected = {
        qid: arms for qid, arms in sorted(rows.items(), key=lambda item: int(item[0]))
        if set(arms) == set(ARMS)
        and [arms[arm]["actual"] for arm in ARMS] == [5, 5, 1]
    }
    assert len(rows) == 767 and len(selected) == 761
    for arms in selected.values():
        random, hard = arms["random"], arms["hard"]
        for key in ("db_id", "question", "evidence", "gold_hits", "gold_total"):
            assert random[key] == hard[key], key
        assert random["gold_hits"] == random["gold_total"]
        assert len(random["schema_columns"]) == len(hard["schema_columns"])
    return selected


def load_tokenizer(model, directory, archive_hashes):
    label, revision, expected_tokenizer_hash = MODELS[model]
    actual = {filename: digest(directory / filename) for filename in
              ("config.json", "tokenizer_config.json", "tokenizer.json")}
    for filename in ("config.json", "tokenizer_config.json"):
        expected = next(value for key, value in archive_hashes.items()
                        if key.endswith(f"/modules/{label}/{filename}"))
        assert actual[filename] == expected, (model, filename)
    assert actual["tokenizer.json"] == expected_tokenizer_hash, model
    tokenizer = AutoTokenizer.from_pretrained(directory, use_fast=True, local_files_only=True)
    assert tokenizer.is_fast
    return tokenizer, {"revision": revision, "file_sha256": actual}


def length_counts(tokenizer, messages):
    strings = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                             enable_thinking=False)
    opts = {"return_attention_mask": False, "return_token_type_ids": False, "truncation": False}
    encoded = tokenizer(strings, add_special_tokens=True, **opts)["input_ids"]
    without_special = tokenizer(strings, add_special_tokens=False, **opts)["input_ids"]
    assert encoded == without_special, "Check vLLM special-token handling for this tokenizer"
    return np.fromiter((len(ids) for ids in encoded), dtype=int, count=len(messages))


def distribution(values):
    q = np.quantile(values, [.05, .25, .50, .75, .95])
    return {
        "mean": float(values.mean()), "min": int(values.min()), "max": int(values.max()),
        "p05": float(q[0]), "p25": float(q[1]), "median": float(q[2]), "p75": float(q[3]), "p95": float(q[4]),
    }


def compare_subset(database, scores, keep):
    represented = sorted(set(database[keep]))
    groups = np.asarray([(database[keep] == db) for db in represented], dtype=int)
    picks = np.random.default_rng(SEED).integers(0, len(groups), (BOOTSTRAP_DRAWS, len(groups)))
    denominators = groups.sum(axis=1)[picks].sum(axis=1)
    result = {"n": int(keep.sum()), "databases": len(groups),
              "correct": {arm: int(scores[arm][keep].sum()) for arm in ARMS},
              "paired_ex": {}}
    for left, right in CONTRASTS:
        difference = scores[left][keep] - scores[right][keep]
        draws = 100 * (groups @ difference)[picks].sum(axis=1) / denominators
        result["paired_ex"][f"{left}_minus_{right}"] = {
            "delta_pp": float(100 * difference.mean()),
            "ci95_pp": np.quantile(draws, [.025, .975]).tolist(),
            "wins": int((difference > 0).sum()), "losses": int((difference < 0).sum()),
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qwen3-tokenizer", required=True, type=Path)
    parser.add_argument("--coder-tokenizer", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    archive_hashes = read_json(CORE / "runtime.json")["sha256"]
    for filename in ("generate_predictions.py", "p3_generate_predictions.py"):
        expected = next(value for key, value in archive_hashes.items() if key.endswith("/" + filename))
        assert digest(GENERATION / filename) == expected
    os.environ["BIRD_MODEL_EVAL_ROOT"] = str(GENERATION)
    prompt_builder = runpy.run_path(str(GENERATION / "p3_generate_predictions.py"))["build_budget_prompt"]
    variants = archived_variants()
    qids = list(variants)
    databases = np.asarray([variants[qid]["hard"]["db_id"] for qid in qids])
    assert len(set(databases)) == 11
    prompts = {arm: [prompt_builder(variants[qid][arm]) for qid in qids] for arm in ("random", "hard")}

    core_scores = read_json(CORE / "results/dose_per_question.json")
    hard_scores = read_json(HARD / "results/per_question.json")
    archived_exact = read_json(HARD / "results/exact_dose.json")
    metadata = {
        "tokenizer_software": {"transformers": transformers_version, "tokenizers": tokenizers_version},
        "cohort": "BIRD B, 761 shared questions with realized random +5, hard +5, and drop 1",
        "count_method": "Archived prompt reconstruction, including the original chat template and generation prefix",
        "length_difference": "hard minus random, unpadded input token count",
        "thresholds_tokens": list(THRESHOLDS), "primary_length_matched_threshold_tokens": 10,
        "bootstrap": {"sampling_unit": "database", "draws": BOOTSTRAP_DRAWS, "seed": SEED},
        "models": {},
    }
    records = []
    for model, path in zip(MODELS, (args.qwen3_tokenizer, args.coder_tokenizer), strict=True):
        tokenizer, model_meta = load_tokenizer(model, path, archive_hashes)
        lengths = {arm: length_counts(tokenizer, messages) for arm, messages in prompts.items()}
        delta = lengths["hard"] - lengths["random"]
        assert all(arm.max() + 1024 < 8192 for arm in lengths.values())
        hard = {r["question_id"]: r for r in hard_scores if r["model"] == model and r["family"] == "hardadd5"}
        assert all(hard[q]["actual"] == 5 for q in qids)
        scores = {
            "random": np.asarray([core_scores[model]["add5"][q] for q in qids]),
            "hard": np.asarray([hard[q]["correct"] for q in qids]),
            "drop": np.asarray([core_scores[model]["drop1"][q] for q in qids]),
        }
        assert all(set(values).issubset({0, 1}) for values in scores.values())
        full = compare_subset(databases, scores, np.ones(len(qids), dtype=bool))
        assert np.isclose(full["paired_ex"]["random_minus_hard"]["delta_pp"],
                          -archived_exact[model]["5"]["hard_vs_random"]["delta_pp"])
        model_meta.update(
            lengths={arm: distribution(values) for arm, values in lengths.items()},
            hard_minus_random_tokens=distribution(delta),
            absolute_difference_tokens=distribution(np.abs(delta)),
            hard_longer=int((delta > 0).sum()), same_length=int((delta == 0).sum()),
            hard_shorter=int((delta < 0).sum()), full=full,
            restricted={str(threshold): compare_subset(databases, scores, np.abs(delta) <= threshold)
                        for threshold in THRESHOLDS},
        )
        metadata["models"][model] = model_meta
        for i, qid in enumerate(qids):
            records.append({
                "model": model, "question_id": qid, "db_id": databases[i],
                "random_input_tokens": int(lengths["random"][i]), "hard_input_tokens": int(lengths["hard"][i]),
                "hard_minus_random_tokens": int(delta[i]),
                **{f"{arm}_ex": int(scores[arm][i]) for arm in ARMS},
            })

    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "per_question.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    (args.output_dir / "summary.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
