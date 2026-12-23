#!/usr/bin/env python3
"""Generate hard-distractor predictions with the frozen local generators."""
import json
import os
import sys
from pathlib import Path

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
MINI = BASE.parent / "MINIDEV"
OUT = Path(__file__).resolve().parent
SEED = 20261019
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
sys.path.insert(0, str(BASE / "grast_e38_20261103/scripts"))
from p3_generate_predictions import build_budget_prompt, module as common  # noqa: E402


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    model_key = sys.argv[1]
    assert model_key in MODELS
    config = next(x for x in json.loads((MINI / "model_eval/model_matrix_20261030.json").read_text())
                  if x["key"] == model_key)
    rows = jsonl(OUT / "hard.jsonl")
    out = OUT / "predictions" / f"{model_key}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {r["variant_id"] for r in jsonl(out)} if out.exists() else set()
    expected = {r["variant_id"] for r in rows}
    assert done <= expected
    pending = [r for r in rows if r["variant_id"] not in done]
    if not pending:
        print("nothing pending")
        return

    from vllm import LLM, SamplingParams
    llm = LLM(model=config["model"], tokenizer=config["model"], dtype="float16", seed=SEED,
              max_model_len=8192, gpu_memory_utilization=float(os.environ.get("GPU_UTIL", "0.55")),
              enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
              generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    with out.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 256):
            batch = pending[start:start + 256]
            prompts = [tokenizer.apply_chat_template(build_budget_prompt(r), tokenize=False,
                                                     add_generation_prompt=True,
                                                     enable_thinking=False) for r in batch]
            results = llm.generate(prompts, params, use_tqdm=False)
            assert len(results) == len(prompts)
            for row, prompt, result in zip(batch, prompts, results):
                raw = result.outputs[0].text if result.outputs else ""
                stream.write(json.dumps({
                    "variant_id": row["variant_id"], "question_id": row["question_id"],
                    "db_id": row["db_id"], "family": row["perturbation"]["family"],
                    "predicted_sql": common.extract_sql(raw), "raw_response": raw,
                    "finish_reason": result.outputs[0].finish_reason if result.outputs else None,
                    "model_key": model_key,
                }, ensure_ascii=False) + "\n")
            stream.flush()
            print(f"{model_key}: {len(done) + start + len(batch)}/{len(rows)}", flush=True)
    saved = jsonl(out)
    assert len(saved) == len(rows) and {r["variant_id"] for r in saved} == expected


if __name__ == "__main__":
    main()
