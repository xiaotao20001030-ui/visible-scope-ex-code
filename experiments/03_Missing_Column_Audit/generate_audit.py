#!/usr/bin/env python3
"""Generate SQL for the frozen missing-column order probes."""
import argparse
import json
import sys
from pathlib import Path

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
MINI = BASE.parent / "MINIDEV"
ARUN = BASE / "schema_analysis_20261105"
OUT = Path(__file__).resolve().parent
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
SEED = 20261019

sys.path.insert(0, str(BASE / "grast_e38_20261103/scripts"))
from p3_generate_predictions import build_budget_prompt, module as common  # noqa: E402


def jsonl(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=MODELS)
    args = parser.parse_args()
    config = next(x for x in json.loads((MINI / "model_eval/model_matrix_20261030.json").read_text())
                  if x["key"] == args.model)
    model = config["model"]
    assert config["provider"] == "transformers"
    assert Path(model).is_dir(), model

    rows = jsonl(OUT / "audit_variants.jsonl")
    output = OUT / "predictions" / f"{args.model}.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    expected = {row["variant_id"] for row in rows}
    saved = jsonl(output)
    done = {row["variant_id"] for row in saved}
    assert done <= expected and len(done) == len(saved)
    pending = [row for row in rows if row["variant_id"] not in done]
    if not pending:
        print(f"{args.model}: already complete {len(rows)}/{len(rows)}", flush=True)
        return

    from vllm import LLM, SamplingParams
    llm = LLM(model=model, tokenizer=model, dtype="float16", seed=SEED,
              max_model_len=8192, gpu_memory_utilization=0.55,
              enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
              generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    cache = {}
    with output.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 192):
            batch = pending[start:start + 192]
            prompts = [tokenizer.apply_chat_template(
                build_budget_prompt(row), tokenize=False, add_generation_prompt=True,
                enable_thinking=False) for row in batch]
            unique = list(dict.fromkeys(prompt for prompt in prompts if prompt not in cache))
            if unique:
                generated = llm.generate(unique, params, use_tqdm=False)
                assert len(generated) == len(unique)
                for prompt, result in zip(unique, generated):
                    assert result.outputs
                    cache[prompt] = (result.outputs[0].text, result.outputs[0].finish_reason)
            for row, prompt in zip(batch, prompts):
                raw, reason = cache[prompt]
                record = {k: row[k] for k in ("variant_id", "question_id", "db_id")}
                record.update(family=row["perturbation"]["family"],
                              predicted_sql=common.extract_sql(raw), raw_response=raw,
                              finish_reason=reason, model_key=args.model)
                stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            print(f"{args.model}: {len(done) + start + len(batch)}/{len(rows)}", flush=True)
    saved = jsonl(output)
    assert len(saved) == len(rows) and {r["variant_id"] for r in saved} == expected


if __name__ == "__main__":
    main()
