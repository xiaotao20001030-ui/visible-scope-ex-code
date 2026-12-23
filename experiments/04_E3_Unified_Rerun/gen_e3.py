#!/usr/bin/env python3
"""Regenerate the E3 vs GRAST@256 conditions with the new vLLM/1024 setup."""

import argparse
import json
import sys
from pathlib import Path

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
MINI = BASE.parent / "MINIDEV"
OLD = BASE / "e3_selector_20261103"
RUN = BASE / "e3_rerun_20261107"
sys.path.insert(0, str(BASE / "grast_e38_20261103/scripts"))
from p3_generate_predictions import build_budget_prompt, module as common  # noqa: E402

SEED = 20261019
FAMILIES = ("grast256", "e3_256")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=("qwen3_0_6b", "qwen2_5_coder_1_5b"))
    args = parser.parse_args()
    config = next(x for x in json.loads((MINI / "model_eval/model_matrix_20261030.json").read_text())
                  if x["key"] == args.model)
    rows = [json.loads(line) for line in (OLD / "dev_eval/dev_variants.jsonl").read_text().splitlines()
            if line.strip()]
    rows = [r for r in rows if r["perturbation"]["family"] in FAMILIES]
    out = RUN / "predictions" / f"{args.model}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(line)["variant_id"] for line in out.read_text().splitlines() if line.strip()}
    pending = [r for r in rows if r["variant_id"] not in done]
    if not pending:
        print("nothing pending")
        return
    from vllm import LLM, SamplingParams
    llm = LLM(model=config["model"], tokenizer=config["model"], dtype="float16", seed=SEED,
              max_model_len=8192, gpu_memory_utilization=float(__import__("os").environ.get("GPU_UTIL","0.55")), enforce_eager=True,
              disable_log_stats=True, trust_remote_code=True, generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    with out.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 256):
            batch = pending[start:start + 256]
            prompts = [tokenizer.apply_chat_template(build_budget_prompt(r), tokenize=False,
                                                     add_generation_prompt=True, enable_thinking=False)
                       for r in batch]
            results = llm.generate(prompts, params, use_tqdm=False)
            assert len(results) == len(prompts)
            for row, prompt, result in zip(batch, prompts, results):
                raw = result.outputs[0].text if result.outputs else ""
                pred = {"variant_id": row["variant_id"], "question_id": row["question_id"],
                        "db_id": row["db_id"], "family": row["perturbation"]["family"],
                        "predicted_sql": common.extract_sql(raw), "raw_response": raw,
                        "finish_reason": result.outputs[0].finish_reason if result.outputs else None,
                        "model_key": args.model}
                stream.write(json.dumps(pred, ensure_ascii=False) + "\n")
            stream.flush()
            print(f"{args.model}: {start + len(batch)}/{len(pending)}", flush=True)
    saved = [json.loads(line) for line in out.read_text().splitlines() if line.strip()]
    assert {r["variant_id"] for r in saved} == {r["variant_id"] for r in rows}


if __name__ == "__main__":
    main()
