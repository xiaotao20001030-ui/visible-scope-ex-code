#!/usr/bin/env python3
"""Generate exactly one schema-aware reconsideration for each frozen E13 arm."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from common import read_jsonl


SYSTEM_PROMPT = """You are an expert SQLite SQL generator.
Use only tables and columns present in the provided schema.
The previous SQL may be semantically wrong even when it executed without an error.
Return exactly one executable SQLite query and no explanation."""


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("model_key", choices=("qwen3_0_6b", "qwen2_5_coder_1_5b"))
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.55)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=20261019)
    return parser.parse_args()


def extract_sql(text: str) -> str:
    import re
    if not text:
        return ""
    fenced = re.search(r"```(?:sql|sqlite)?\s*(.*?)```", text,
                       flags=re.IGNORECASE | re.DOTALL)
    candidate = (fenced.group(1) if fenced else text).strip()
    start = re.search(r"\b(SELECT|WITH)\b", candidate, flags=re.IGNORECASE)
    if start:
        candidate = candidate[start.start():]
    semicolon = candidate.find(";")
    if semicolon >= 0:
        candidate = candidate[:semicolon + 1]
    return candidate.strip()


def build_messages(row: dict) -> list[dict]:
    feedback = row["database_feedback"]
    if feedback["execution_ok"]:
        feedback_text = (
            "The previous SQL completed a read-only probe without a SQLite error. "
            "This does not establish that its answer is correct."
        )
    else:
        feedback_text = "The read-only probe returned this SQLite error: " + (feedback["error"] or "unknown")
    user = (
        "SQLite schema for the one allowed reconsideration:\n" + row["schema_text"]
        + "\n\nQuestion:\n" + row["question"]
    )
    if row.get("evidence"):
        user += "\n\nEvidence:\n" + row["evidence"]
    user += (
        "\n\nPrevious SQL (do not assume it is correct):\n" + row["initial_predicted_sql"]
        + "\n\nDatabase feedback:\n" + feedback_text
        + "\n\nReconsider the query once. Use only the supplied schema and return one SQLite query."
    )
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def main():
    args = parse_args()
    from vllm import LLM, SamplingParams

    variants_path = args.run_dir / f"variants/{args.model_key}.jsonl"
    output_path = args.run_dir / f"predictions/{args.model_key}.jsonl"
    rows = read_jsonl(variants_path)
    if any(row["model_key"] != args.model_key for row in rows):
        raise SystemExit("model-key mismatch in variants")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    existing = read_jsonl(output_path) if output_path.exists() else []
    done = {row["variant_id"] for row in existing}
    pending = [row for row in rows if row["variant_id"] not in done]
    if not pending:
        print(f"nothing pending: {len(done)} rows")
        return

    llm = LLM(model=str(args.model), tokenizer=str(args.model), dtype="float16",
              seed=args.seed, max_model_len=8192,
              gpu_memory_utilization=args.gpu_memory_utilization,
              enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
              generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    parameters = SamplingParams(temperature=0.0, max_tokens=args.max_new_tokens, seed=args.seed)
    with output_path.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), args.batch_size):
            batch = pending[start:start + args.batch_size]
            messages = [build_messages(row) for row in batch]
            prompts = []
            for item in messages:
                try:
                    prompt = tokenizer.apply_chat_template(item, tokenize=False,
                                                           add_generation_prompt=True,
                                                           enable_thinking=False)
                except TypeError:
                    prompt = tokenizer.apply_chat_template(item, tokenize=False,
                                                           add_generation_prompt=True)
                prompts.append(prompt)
            results = llm.generate(prompts, parameters, use_tqdm=False)
            if len(results) != len(batch):
                raise RuntimeError("vLLM returned an incomplete batch")
            for row, prompt, result in zip(batch, prompts, results):
                raw = result.outputs[0].text if result.outputs else ""
                record = {
                    "variant_id": row["variant_id"],
                    "question_id": row["question_id"],
                    "question_index": row["question_index"],
                    "db_id": row["db_id"],
                    "split": row["split"],
                    "family": row["family"],
                    "model_key": args.model_key,
                    "predicted_sql": extract_sql(raw),
                    "raw_response": raw,
                    "finish_reason": result.outputs[0].finish_reason if result.outputs else None,
                    "prompt_token_count": len(tokenizer.encode(prompt, add_special_tokens=False)),
                    "schema_token_count": row["schema_token_count"],
                    "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                    "seed": args.seed,
                    "temperature": 0.0,
                }
                stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            print(f"{args.model_key}: {start + len(batch)}/{len(pending)}", flush=True)
    saved = read_jsonl(output_path)
    if {row["variant_id"] for row in saved} != {row["variant_id"] for row in rows}:
        raise SystemExit("prediction file is incomplete or contains unexpected variant ids")


if __name__ == "__main__":
    main()

