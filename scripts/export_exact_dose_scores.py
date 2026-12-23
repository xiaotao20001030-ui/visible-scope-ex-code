#!/usr/bin/env python3
"""Export the exact-dose BIRD per-question scores without SQL, prompts, or paths."""

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
CORE = EXPERIMENTS / "01_BIRD_Core_Dose_GRAST"
HARD = EXPERIMENTS / "02_Hard_Distractor"
LLAMA = EXPERIMENTS / "05_Multiseed_and_Llama_Replication/results/llama_hard_add5_20261206"
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b", "llama3_2_3b")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def collect():
    labels = {row["question_id"]: row for row in read(CORE / "split_and_labels.json")}
    dose = {
        (row["perturbation"]["family"], row["question_id"]): row["actual"]
        for row in read_jsonl(CORE / "dose.jsonl")
        if row["perturbation"]["family"] in ("add5", "drop1")
    }
    exact = {
        row["question_id"] for row in read_jsonl(HARD / "hard.jsonl")
        if row["perturbation"]["family"] == "hardadd5" and row["actual"] == 5
        and dose["add5", row["question_id"]] == 5 and dose["drop1", row["question_id"]] == 1
    }
    assert len(exact) == 761 and {labels[q]["split"] for q in exact} == {"B"}
    assert len({labels[q]["db_id"] for q in exact}) == 11
    qwen_dose = read(CORE / "results/dose_per_question.json")
    qwen_hard = {
        (row["model"], row["question_id"]): row["correct"] for row in read(HARD / "results/per_question.json")
        if row["family"] == "hardadd5"
    }
    with (HARD / "results/prompt_length_audit_20261206/per_question.csv").open(encoding="utf-8") as stream:
        prompts = {(r["model"], r["question_id"]): r for r in csv.DictReader(stream)}
    assert set(prompts) == {(model, qid) for model in MODELS[:2] for qid in exact}
    llama = {row["question_id"]: row for row in read(LLAMA / "per_question.json")}
    assert set(llama) == exact
    for model in MODELS:
        for qid in sorted(exact, key=int):
            row = {"model": model, "question_id": qid, "db_id": labels[qid]["db_id"]}
            if model == MODELS[2]:
                assert llama[qid]["db_id"] == row["db_id"]
                values = [llama[qid][arm] for arm in ("add5", "hardadd5", "drop1")]
                lengths = ["", ""]
            else:
                values = [qwen_dose[model]["add5"][qid], qwen_hard[model, qid], qwen_dose[model]["drop1"][qid]]
                prompt = prompts[model, qid]
                assert values == [int(prompt[f"{arm}_ex"]) for arm in ("random", "hard", "drop")]
                assert prompt["db_id"] == row["db_id"]
                lengths = [int(prompt["random_input_tokens"]), int(prompt["hard_input_tokens"])]
            assert set(values) <= {0, 1}
            yield dict(row, random_ex=values[0], hard_ex=values[1], drop_ex=values[2],
                       random_input_tokens=lengths[0], hard_input_tokens=lengths[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = list(collect())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
