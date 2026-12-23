"""One deletion-only follow-up on frozen GRAST schemas and predictions."""
import argparse
import hashlib
import json
import os
import pickle
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import evaluate
from generate import SEED, build_budget_prompt, common
from prepare import BASE, DEV, MINI, MODELS, RUN, jsonl, save

POLICIES = {"tail25": 4, "tail50": 2}
evaluate.ART = HERE / "results"
evaluate.ART.mkdir(exist_ok=True)


def load(path):
    return json.loads(path.read_text())


def write_jsonl(path, rows):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)


def normalize(text):
    parts = re.findall(r"[^\W_]+", re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text).casefold())
    return " " + " ".join(parts) + " "


def selection():
    return load(RUN / "selected_k.json")


def prepare():
    paths = [RUN / "k_candidates.jsonl", RUN / "selected_k.json",
             BASE / "grast_e38_20261103/rankings/runA.jsonl",
             BASE.parent / "grast-sql-main/data/bird_dev_samples_graph.pkl",
             HERE / "PROTOCOL.md", Path(__file__)]
    ranks = {str(r["question_id"]): r["ranked_columns"] for r in jsonl(paths[2])}
    graphs = {str(sid): graph for _, graph, _, sid in pickle.loads(paths[3].read_bytes())}
    baseline = jsonl(paths[0])
    plans = {}
    for model, k in selection().items():
        plans[model] = []
        for row in baseline:
            if row["perturbation"]["family"] != f"k{k}":
                continue
            qid = row["question_id"]
            cols = row["schema_columns"]
            lines = row["schema_text"].splitlines()
            assert len(cols) == len(lines) and set(cols) == set(ranks[qid][:k])
            graph = graphs[qid]
            tables = Counter(c.split(".", 1)[0] for c in cols)
            mentions = [normalize(row[key] or "") for key in ("question", "evidence")]
            for policy, divisor in POLICIES.items():
                tail = (len(cols) + divisor - 1) // divisor
                removed = None
                for candidate in reversed(ranks[qid][:len(cols)][-tail:]):
                    table, column = candidate.split(".", 1)
                    attrs = graph.nodes[candidate]
                    if (tables[table] > 1 and not attrs.get("is_primary_key")
                            and not attrs.get("is_in_foreign_key")
                            and all(normalize(column) not in text for text in mentions)):
                        removed = candidate
                        break
                kept = [c for c in cols if c != removed]
                text = "\n".join(line for c, line in zip(cols, lines) if c != removed)
                plans[model].append({**{x: row[x] for x in ("question_id", "db_id", "question", "evidence", "split")},
                                     "variant_id": f"{row['variant_id']}__{policy}",
                                     "baseline_id": row["variant_id"],
                                     "policy": policy, "removed": removed,
                                     "schema_columns": kept, "schema_text": text})
        assert Counter((r["split"], r["policy"]) for r in plans[model]) == {
            (split, policy): 767 for split in ("A", "B") for policy in POLICIES}
        write_jsonl(HERE / f"plan_{model}.jsonl", plans[model])
    save(HERE / "frozen.json", {
        "sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in [*paths, *HERE.glob("plan_*.jsonl")]},
        "changed": {m: {f"{s}/{p}": sum(r["removed"] is not None and r["split"] == s and r["policy"] == p
                                      for r in rows)
                        for s in ("A", "B") for p in POLICIES} for m, rows in plans.items()},
    })
    print((HERE / "frozen.json").read_text(), flush=True)


def arms(split, model):
    policies = POLICIES if split == "A" else [load(HERE / "selected_policy.json")[model]]
    return [r for r in jsonl(HERE / f"plan_{model}.jsonl")
            if r["split"] == split and r["policy"] in policies]


def generate(split, model):
    out = HERE / f"predictions_{split}_{model}.jsonl"
    rows = [r for r in arms(split, model) if r["removed"] is not None]
    existing = jsonl(out) if out.exists() else []
    done = {r["variant_id"] for r in existing}
    expected = {r["variant_id"] for r in rows}
    assert len(done) == len(existing) and done <= expected
    pending = [r for r in rows if r["variant_id"] not in done]
    if not pending:
        return
    from vllm import LLM, SamplingParams

    config = next(x for x in load(MINI / "model_eval/model_matrix_20261030.json") if x["key"] == model)
    path = Path(config["model"])
    assert config["provider"] == "transformers" and path.is_relative_to(MINI / "modules") and path.is_dir()
    llm = LLM(model=str(path), tokenizer=str(path), dtype="float16", seed=SEED, max_model_len=8192,
              gpu_memory_utilization=float(os.environ.get("PRUNE_GPU_FRACTION", "0.25")),
              enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
              generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    cache = {}
    with out.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 256):
            batch = pending[start:start + 256]
            prompts = [tokenizer.apply_chat_template(build_budget_prompt(r), tokenize=False,
                       add_generation_prompt=True, enable_thinking=False) for r in batch]
            unique = list(dict.fromkeys(p for p in prompts if p not in cache))
            if unique:
                results = llm.generate(unique, params, use_tqdm=False)
                assert len(unique) == len(results) and all(r.outputs for r in results)
                cache.update((p, r.outputs[0].text) for p, r in zip(unique, results))
            for row, prompt in zip(batch, prompts):
                pred = {x: row[x] for x in ("variant_id", "db_id", "question_id")}
                pred.update(predicted_sql=common.extract_sql(cache[prompt]), raw_response=cache[prompt])
                stream.write(json.dumps(pred, ensure_ascii=False) + "\n")
            stream.flush()
            print(f"{split}/{model}: {len(done) + start + len(batch)}/{len(rows)}", flush=True)
    assert {r["variant_id"] for r in jsonl(out)} == expected


def assess(split):
    stage = f"k_{split.lower()}"
    answers = load(RUN / "results" / f"{stage}_per_question.json")
    labels = {r["question_id"]: r for r in load(RUN / "split_and_labels.json")}
    dev = [r for r in load(DEV) if labels[str(r["question_id"])]["split"] == split]
    assert len(dev) == 767
    report, cases = {}, []
    for model, k in selection().items():
        report[model] = {}
        k_name = f"k{k}"
        base_file = RUN / "predictions" / stage / f"{model}.jsonl"
        base_preds = {r["variant_id"]: r for r in jsonl(base_file) if r["family"] == k_name}
        fresh_file = HERE / f"predictions_{split}_{model}.jsonl"
        fresh = {r["variant_id"]: r for r in jsonl(fresh_file)} if fresh_file.exists() else {}
        plan = arms(split, model)
        assert len(base_preds) == 767 and set(fresh) == {r["variant_id"] for r in plan if r["removed"]}
        for policy in sorted({r["policy"] for r in plan}):
            rows = {r["question_id"]: r for r in plan if r["policy"] == policy}
            qids = [str(r["question_id"]) for r in dev]
            assert set(rows) == set(qids)
            preds = {q: fresh[rows[q]["variant_id"]] if rows[q]["removed"]
                     else base_preds[rows[q]["baseline_id"]] for q in qids}
            before = [answers[model][k_name][q] for q in qids]
            after = evaluate.score(dev, preds, model, split, policy)
            stats = evaluate.comparison(before, after)
            gold_total = sum(len(labels[q]["gold_columns"]) for q in qids)
            gold_removed = 0
            for q, old, new in zip(qids, before, after):
                removed = rows[q]["removed"]
                is_gold = removed in labels[q]["gold_columns"]
                gold_removed += is_gold
                cases.append({"model": model, "policy": policy, "question_id": q,
                              "removed": removed, "removed_gold": is_gold, "before": old, "after": new})
            report[model][policy] = {**stats, "k": k, "removed_columns": sum(bool(r["removed"]) for r in rows.values()),
                                     "removed_gold_columns": gold_removed,
                                     "gold_recall_delta_pp": -100 * gold_removed / gold_total}
    save(evaluate.ART / f"{split}_summary.json", report)
    write_jsonl(evaluate.ART / f"{split}_cases.jsonl", cases)
    if split == "A":
        best = {m: max(POLICIES, key=lambda p: (report[m][p]["delta_pp"], p == "tail25")) for m in MODELS}
        save(HERE / "selected_policy.json", best)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "generate", "assess"))
    parser.add_argument("--split", choices=("A", "B"))
    parser.add_argument("--model", choices=MODELS)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "generate":
        generate(args.split, args.model)
    else:
        assess(args.split)
