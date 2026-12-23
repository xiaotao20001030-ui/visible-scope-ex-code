#!/usr/bin/env python3
"""Evaluate matched single-column swaps on the frozen BIRD B GRAST prompts."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import pickle
import sys

MODELS = {"qwen3_0_6b": "Qwen3-0.6B", "qwen2_5_coder_1_5b": "Qwen2.5-Coder-1.5B-Instruct"}
EXPECTED_K = {"qwen3_0_6b": 8, "qwen2_5_coder_1_5b": 16}
ARMS = ("base", "random_swap", "hard_swap")
GEN_SEED = 20261019
SEED = 20261207
DRAWS = 10000
MAX_GAP = 10


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(path):
    with path.open(encoding="utf-8") as stream:
        yield from (json.loads(line) for line in stream if line.strip())


def digest(path):
    value = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def freeze(path, value):
    data = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.exists():
        assert path.read_text(encoding="utf-8") == data, f"Frozen file differs: {path}"
    else:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(data, encoding="utf-8")
        tmp.replace(path)


def expected_hash(hashes, suffix):
    matching = [v for k, v in hashes.items() if k.endswith("/" + suffix)]
    assert len(matching) == 1, suffix
    return matching[0]


def column_line(name, attrs):
    table, column = name.split(".", 1)
    key = " primary key" if attrs.get("is_primary_key") else ""
    return f"table {table}; column {column}; type {attrs.get('type') or 'TEXT'};{key}"


def specs(anchors, labels, ranks, graphs):
    variants = {}
    for qid, anchor in sorted(anchors.items(), key=lambda pair: int(pair[0])):
        if anchor["target"] != anchor["actual"]:
            continue
        label, rank = labels[qid], ranks[qid]
        gold, visible, ranking = set(label["gold_columns"]), set(anchor["schema_columns"]), rank["ranked_columns"]
        assert anchor["db_id"] == label["db_id"] == rank["db_id"]
        assert visible == set(ranking[:anchor["target"]])
        table_pools = {}
        for c in ranking[anchor["target"]:]:
            if c not in gold:
                table_pools.setdefault(c.split(".", 1)[0], []).append(c)
        candidates = [c for c in reversed(ranking[:anchor["target"]])
                      if c in gold and len(table_pools.get(c.split(".", 1)[0], [])) >= 2]
        if not candidates:
            continue
        removed = candidates[0]
        pool = table_pools[removed.split(".", 1)[0]]
        hard = pool[0]
        random = min(pool[1:], key=lambda c: sha256(json.dumps([SEED, qid, removed, c],
                                                               ensure_ascii=False).encode()).digest())
        slot = anchor["schema_columns"].index(removed)
        _, graph, _, sample = graphs[int(rank["question_index"])]
        assert str(sample) == qid and set(ranking) == set(graph.nodes())
        lines = [column_line(c, graph.nodes[c]) for c in anchor["schema_columns"]]
        assert "\n".join(lines) == anchor["schema_text"]
        pair = {"base": anchor}
        for arm, added in (("random_swap", random), ("hard_swap", hard)):
            new_columns = anchor["schema_columns"].copy()
            new_lines = lines.copy()
            new_columns[slot] = added
            new_lines[slot] = column_line(added, graph.nodes[added])
            assert len(new_columns) == len(set(new_columns)) == anchor["target"]
            assert len(gold & set(new_columns)) == anchor["gold_hits"] - 1
            pair[arm] = dict(anchor, variant_id=f"q{int(qid):04d}__k{anchor['target']}_{arm}",
                             perturbation={"family": arm, "level": 1}, schema_columns=new_columns,
                             schema_text="\n".join(new_lines), gold_hits=anchor["gold_hits"]-1,
                             distractors=anchor["distractors"]+1)
        variants[qid] = dict(arms=pair, removed=removed, slot=slot,
                             added={"random_swap": random, "hard_swap": hard},
                             ranks={c: ranking.index(c)+1 for c in (removed, random, hard)})
    return variants


def render_prompt(tokenizer, builder, row):
    return tokenizer.apply_chat_template(builder(row), tokenize=False, add_generation_prompt=True,
                                         enable_thinking=False)


def prepare(args, paths):
    from transformers import AutoTokenizer
    from p3_generate_predictions import build_budget_prompt

    core = paths["core"]
    frozen = read(core / "frozen.json")["inputs_and_variants_sha256"]
    runtime = read(core / "runtime.json")["sha256"]
    paths_to_freeze = {
        "variants": core / "k_candidates.jsonl", "labels": core / "split_and_labels.json",
        "ranking": paths["ranking"], "graph": paths["graph"], "dev": paths["dev"],
    }
    hashes = {key: digest(path) for key, path in paths_to_freeze.items()}
    for key, path in paths_to_freeze.items():
        assert hashes[key] == expected_hash(frozen, path.name), key
    for key in ("prompt", "original_prompt", "scorer"):
        file = paths[key]
        hashes[key] = digest(file)
        assert hashes[key] == expected_hash(runtime, file.name), key
    labels = {r["question_id"]: r for r in read(paths_to_freeze["labels"]) if r["split"] == "B"}
    ranks = {str(r["question_id"]): r for r in records(paths["ranking"])}
    # The graph is the trusted, hash-checked catalog used in the original baseline.
    graphs = pickle.loads(paths["graph"].read_bytes())
    assert read(core / "selected_k.json") == EXPECTED_K
    anchors = {k: {} for k in EXPECTED_K.values()}
    for row in records(paths_to_freeze["variants"]):
        if row["split"] == "B" and row["target"] in anchors:
            anchors[row["target"]][row["question_id"]] = row
    assert all(set(group) == set(labels) for group in anchors.values())
    choices = {m: specs(anchors[k], labels, ranks, graphs) for m, k in EXPECTED_K.items()}
    common = sorted(set.intersection(*(set(values) for values in choices.values())), key=int)
    assert len(common) == 553 and len({labels[q]["db_id"] for q in common}) == 10
    tokens = {}
    for model, choice in choices.items():
        model_dir = paths["modules"] / MODELS[model]
        for filename in ("config.json", "tokenizer_config.json", "tokenizer.json"):
            key = f"{model}/{filename}"
            hashes[key] = digest(model_dir / filename)
            if filename != "tokenizer.json":
                assert hashes[key] == expected_hash(runtime, f"{MODELS[model]}/{filename}"), key
        hashes[f"{model}/archive_predictions"] = digest(core / "predictions/k_b" / f"{model}.jsonl")
        hashes[f"{model}/archive_scores"] = digest(core / "results/k_b_per_question.json")
        tok = AutoTokenizer.from_pretrained(model_dir, use_fast=True, local_files_only=True)
        rows = [choice[q]["arms"][arm] for q in common for arm in ARMS]
        prompts = [render_prompt(tok, build_budget_prompt, r) for r in rows]
        opts = {"return_attention_mask": False, "return_token_type_ids": False, "truncation": False}
        encoded = tok(prompts, add_special_tokens=True, **opts)["input_ids"]
        assert encoded == tok(prompts, add_special_tokens=False, **opts)["input_ids"]
        model_tokens = dict(zip(range(len(encoded)), map(len, encoded)))
        tokens[model] = {
            qid: {arm: model_tokens[i*len(ARMS)+j] for j, arm in enumerate(ARMS)}
            for i, qid in enumerate(common)
        }
        assert max(map(len, encoded)) + 1024 <= 8192
        for qid in common:
            for arm in ARMS:
                choice[qid]["arms"][arm]["input_tokens"] = tokens[model][qid][arm]
        freeze(args.output / f"variants_{model}.json", {qid: choice[qid] for qid in common})

    primary = [q for q in common if all(max(t[q].values())-min(t[q].values()) <= MAX_GAP
                                         for t in tokens.values())]
    dbs = sorted({labels[q]["db_id"] for q in common})
    db_hashes = {}
    for db in dbs:
        path = paths["databases"] / db / f"{db}.sqlite"
        with path.open("rb") as stream:
            assert stream.read(16) == b"SQLite format 3\0", path
        db_hashes[db] = digest(path)
    freeze(args.output / "protocol.json", {
        "dataset": "BIRD dev split B", "frozen_K": EXPECTED_K, "random_seed": SEED,
        "eligibility_counts": {m: len(c) for m, c in choices.items()},
        "all_ids": common, "primary_ids": primary, "databases": dbs,
        "maximum_pairwise_token_gap_primary": MAX_GAP,
        "primary_scope": "Max minus min prompt tokens across all three arms <=10 in both models",
        "selection": "Remove lowest-ranked eligible visible reference column. Replace in the same slot "
                     "with the highest GRAST-ranked absent non-reference column in that table or a "
                     "hash-selected different same-table absent non-reference column.",
        "generation": {"vllm": "0.10.2", "seed": GEN_SEED, "temperature": 0.0, "dtype": "float16",
                       "max_context": 8192, "max_output": 1024, "enable_thinking": False},
        "scoring": "Historical read-only BIRD EX with 30 s timeout, and EX plus visible-scope compliance",
        "source_sha256": hashes, "databases_sha256": db_hashes,
    })
    print(f"Frozen common cohort: {len(common)}, primary length-matched cohort: {len(primary)}", flush=True)


def generate(args, paths, model):
    from p3_generate_predictions import build_budget_prompt, module as common
    import vllm
    from vllm import LLM, SamplingParams

    assert vllm.__version__ == "0.10.2"
    protocol = read(args.output / "protocol.json")
    choices = read(args.output / f"variants_{model}.json")
    rows = [choices[q]["arms"][arm] for q in protocol["all_ids"] for arm in ARMS[1:]]
    outfile = args.output / f"predictions_{model}.jsonl"
    saved = list(records(outfile)) if outfile.exists() else []
    by_id = {r["variant_id"]: r for r in rows}
    done = {r["variant_id"] for r in saved}
    assert len(done) == len(saved) and done <= set(by_id)
    for row in saved:
        assert row["input_tokens"] == by_id[row["variant_id"]]["input_tokens"]
    pending = [r for r in rows if r["variant_id"] not in done]
    if not pending:
        return
    model_dir = str(paths["modules"] / MODELS[model])
    llm = LLM(model=model_dir, tokenizer=model_dir, dtype="float16", seed=GEN_SEED,
              max_model_len=8192, gpu_memory_utilization=0.55, enforce_eager=True,
              disable_log_stats=True, trust_remote_code=True, generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    sampling = SamplingParams(temperature=0.0, max_tokens=1024, seed=GEN_SEED)
    with outfile.open("a", encoding="utf-8") as stream:
        for offset in range(0, len(pending), 256):
            batch = pending[offset:offset+256]
            prompts = [render_prompt(tokenizer, build_budget_prompt, row) for row in batch]
            outputs = llm.generate(prompts, sampling, use_tqdm=False)
            for row, result in zip(batch, outputs, strict=True):
                assert row["input_tokens"] == len(result.prompt_token_ids), row["variant_id"]
                response = result.outputs[0]
                record = {key: row[key] for key in ("variant_id", "question_id", "db_id", "input_tokens")}
                record.update(model_key=model, family=row["perturbation"]["family"],
                              predicted_sql=common.extract_sql(response.text),
                              raw_response=response.text, finish_reason=response.finish_reason)
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            stream.flush()
            print(f"{model}: {len(done)+offset+len(batch)}/{len(rows)} SQL generated", flush=True)
    saved = list(records(outfile))
    assert len(saved) == len(rows) and {r["variant_id"] for r in saved} == set(by_id)


def score(args, paths, model):
    import evaluate

    here = Path(__file__).resolve().parent
    audit_path = here / "bird_visible.py"
    if not audit_path.exists():
        audit_path = here.parent / "06_Adaptive_Schema_Repair/common.py"
    audit_spec = importlib.util.spec_from_file_location("bird_visible", audit_path)
    visibility = importlib.util.module_from_spec(audit_spec)
    audit_spec.loader.exec_module(visibility)

    protocol = read(args.output / "protocol.json")
    choices = read(args.output / f"variants_{model}.json")
    archive_path = paths["core"] / "predictions/k_b" / f"{model}.jsonl"
    assert digest(archive_path) == protocol["source_sha256"][f"{model}/archive_predictions"]
    archive = {r["variant_id"]: r for r in records(archive_path)}
    generated = {r["variant_id"]: r for r in records(args.output / f"predictions_{model}.jsonl")}
    archive_by_q = read(paths["core"] / "results/k_b_per_question.json")[model][f"k{EXPECTED_K[model]}"]
    dev = {str(r["question_id"]): r for r in read(paths["dev"])}
    qids = protocol["all_ids"]
    assert set(qids) == set(choices) and len(generated) == 2*len(qids)
    predictions = {
        arm: {qid: (archive if arm == "base" else generated)[choices[qid]["arms"][arm]["variant_id"]]
              for qid in qids}
        for arm in ARMS
    }
    evaluate.ART = args.output / f"official_{model}"
    evaluate.DB = paths["databases"]
    subset = [dev[q] for q in qids]
    official = {arm: evaluate.score(subset, predictions[arm], model, "fixed_budget_swap", arm) for arm in ARMS}
    differing_controls = [q for q, old, new in zip(qids, (archive_by_q[q] for q in qids), official["base"], strict=True)
                          if old != new]
    assert not differing_controls, f"Baseline rescore differs for {differing_controls}"
    fits = set(protocol["primary_ids"])
    table = []
    with ExitStack() as stack:
        connections = {}
        for db in protocol["databases"]:
            conn = visibility.open_read_only(paths["databases"] / db / f"{db}.sqlite")
            stack.callback(conn.close)
            connections[db] = conn, visibility.load_catalog(conn)
        for index, qid in enumerate(qids):
            choice = choices[qid]
            db = dev[qid]["db_id"]
            conn, catalog = connections[db]
            row = dict(question_id=qid, db_id=db, primary=qid in fits, removed=choice["removed"],
                       added=choice["added"], ranks=choice["ranks"], arms={})
            for arm in ARMS:
                variant = choice["arms"][arm]
                sql = (predictions[arm][qid]["predicted_sql"] or "").translate(str.maketrans("\n\r\t", "   "))
                audit = visibility.safe_explain(conn, catalog, sql)
                visible = {name.casefold() for name in variant["schema_columns"]}
                tables = {name.split(".", 1)[0] for name in visible}
                hidden = [name for name in audit["physical_reads"] if name.casefold() not in visible]
                hidden_tables = [name for name in audit["table_only_reads"] if name.casefold() not in tables]
                ex = official[arm][index]
                row["arms"][arm] = dict(ex=ex, visible_ex=int(bool(ex and audit["compile_ok"] and not hidden and not hidden_tables)),
                                        input_tokens=variant["input_tokens"], compile_ok=audit["compile_ok"],
                                        hidden_columns=hidden, hidden_tables=hidden_tables)
            table.append(row)
    freeze(args.output / f"per_question_{model}.json", table)
    print(f"{model}: {len(table)} scored per arm, all archived baselines matched", flush=True)


def summarize(args):
    import numpy as np

    report = {"bootstrap": {"seed": SEED, "draws": DRAWS, "unit": "database"}, "models": {}}
    for model, k in EXPECTED_K.items():
        rows = read(args.output / f"per_question_{model}.json")
        arm_report = {"K": k}
        for subset, selected in (("primary", [r for r in rows if r["primary"]]), ("all", rows)):
            db_ids = np.array([r["db_id"] for r in selected])
            groups = np.array([db_ids == db for db in sorted(set(db_ids))], dtype=int)
            picks = np.random.default_rng(SEED).integers(0, len(groups), size=(DRAWS, len(groups)))
            denominators = groups.sum(axis=1)[picks].sum(axis=1)
            subset_report = {"n": len(selected), "databases": len(groups),
                             "counts_by_database": dict(sorted(Counter(db_ids.tolist()).items()))}
            for metric in ("ex", "visible_ex"):
                values = {arm: np.array([r["arms"][arm][metric] for r in selected]) for arm in ARMS}
                contrasts = {}
                for lhs, rhs in (("random_swap", "hard_swap"), ("random_swap", "base"), ("hard_swap", "base")):
                    difference = values[lhs] - values[rhs]
                    draws = 100 * (groups @ difference)[picks].sum(axis=1) / denominators
                    contrasts[f"{lhs}_minus_{rhs}"] = {
                        "delta_pp": float(100*difference.mean()), "ci95_pp": np.quantile(draws, [0.025, 0.975]).tolist(),
                        "wins": int(sum(difference > 0)), "losses": int(sum(difference < 0)),
                    }
                subset_report[metric] = {"correct": {a: int(v.sum()) for a, v in values.items()},
                                         "pct": {a: float(100*v.mean()) for a, v in values.items()},
                                         "contrasts": contrasts}
            arm_report[subset] = subset_report
        report["models"][model] = arm_report
    freeze(args.output / "summary.json", report)
    print("Written summary.json", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-base", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--database-root", type=Path)
    parser.add_argument("--generation-sources", type=Path,
                        help="Directory containing the unmodified archived prompt and generation scripts")
    parser.add_argument("stage", choices=("prepare", "generate", "score", "summarize"))
    parser.add_argument("model", choices=MODELS, nargs="?")
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.stage == "summarize":
        summarize(args)
        return
    if args.source_base is None or (args.stage in ("generate", "score") and args.model is None):
        parser.error("prepare, generate and score require --source-base; generate and score also require model")
    base = args.source_base.resolve()
    mini = base.parent / "MINIDEV"
    prompt_dir = base / "grast_e38_20261103/scripts"
    generator_dir = mini / "model_eval"
    if args.generation_sources:
        prompt_dir = generator_dir = args.generation_sources.resolve()
    os.environ["BIRD_MODEL_EVAL_ROOT"] = str(generator_dir)
    paths = dict(core=base/"schema_analysis_20261105", modules=mini/"modules",
                 databases=(args.database_root or mini/"dev_databases").resolve(),
                 dev=mini/"dev_1534_20251106.json", graph=base.parent/"grast-sql-main/data/bird_dev_samples_graph.pkl",
                 ranking=base/"grast_e38_20261103/rankings/runA.jsonl",
                 prompt=prompt_dir/"p3_generate_predictions.py",
                 original_prompt=generator_dir/"generate_predictions.py",
                 scorer=base/"official_eval_20261103/src/evaluation.py")
    sys.path[:0] = [str(paths["core"]), str(paths["prompt"].parent)]
    if args.stage == "prepare":
        prepare(args, paths)
    elif args.stage == "generate":
        generate(args, paths, args.model)
    else:
        score(args, paths, args.model)


if __name__ == "__main__":
    main()
