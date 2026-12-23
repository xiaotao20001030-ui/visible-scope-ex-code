"""Run only the two frozen local generators with the historical prompt."""
import argparse
import json
import sys

from prepare import BASE, MINI, MODELS, RUN, jsonl

sys.path.insert(0, str(BASE / "grast_e38_20261103/scripts"))
from p3_generate_predictions import build_budget_prompt, module as common

SEED = 20261019


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("noise", "dose", "k_a", "k_b"))
    parser.add_argument("model", choices=MODELS)
    args = parser.parse_args()
    config = next(x for x in json.loads((MINI / "model_eval/model_matrix_20261030.json").read_text())
                  if x["key"] == args.model)
    model = config["model"]
    assert config["provider"] == "transformers" and model.startswith(str(MINI / "modules") + "/")
    assert (MINI / model).is_dir()
    path = RUN / (("k_candidates" if args.stage.startswith("k_") else args.stage) + ".jsonl")
    rows = jsonl(path)
    if args.stage == "k_a":
        rows = [r for r in rows if r["split"] == "A"]
    if args.stage == "k_b":
        selection = json.loads((RUN / "selected_k.json").read_text())
        family = f"k{selection[args.model]}"
        rows = [r for r in rows if r["split"] == "B" and r["perturbation"]["family"] == family]
    out = RUN / "predictions" / args.stage / f"{args.model}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    expected = {row["variant_id"] for row in rows}
    done = {r["variant_id"] for r in jsonl(out)} if out.exists() else set()
    assert done <= expected and len(expected) == len(rows)
    pending = [r for r in rows if r["variant_id"] not in done]
    if not pending:
        return

    from vllm import LLM, SamplingParams
    llm = LLM(model=model, tokenizer=model, dtype="float16", seed=SEED,
              max_model_len=8192, gpu_memory_utilization=0.55,
              enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
              generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    cached = {}
    with out.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 256):
            batch = pending[start:start + 256]
            prompts = [tokenizer.apply_chat_template(build_budget_prompt(record),
                        tokenize=False, add_generation_prompt=True, enable_thinking=False)
                       for record in batch]
            unique = list(dict.fromkeys(prompt for prompt in prompts if prompt not in cached))
            if unique:
                results = llm.generate(unique, params, use_tqdm=False)
                assert len(results) == len(unique)
                for prompt, result in zip(unique, results):
                    assert result.outputs
                    cached[prompt] = (result.outputs[0].text, result.outputs[0].finish_reason)
            for row, prompt in zip(batch, prompts):
                raw, reason = cached[prompt]
                pred = {k: row[k] for k in ("variant_id", "question_id", "db_id")}
                pred.update(family=row["perturbation"]["family"], predicted_sql=common.extract_sql(raw),
                            raw_response=raw, finish_reason=reason, model_key=args.model)
                stream.write(json.dumps(pred, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            print(f"{args.stage}/{args.model}: {len(done) + start + len(batch)}/{len(rows)}", flush=True)
    saved = jsonl(out)
    assert len(saved) == len(rows) and {r["variant_id"] for r in saved} == expected


if __name__ == "__main__":
    main()
