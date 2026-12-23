"""Prepare, generate, score, and analyze multi-seed schema-order experiments."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib
import json
import multiprocessing as mp
import os
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

import numpy as np

RUN = Path(__file__).resolve().parent
BASE = RUN.parent
CORE = BASE / "schema_analysis_20261105"
SPIDER_RUN = CORE / "spider_replication_20261106"
SPIDER_ROOT = BASE.parent / "spider"
LOCAL_DEPS = RUN / "python_deps"
NLTK_DATA = RUN / "nltk_data"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
os.environ.setdefault("NLTK_DATA", str(NLTK_DATA))
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
BIRD_SEEDS = (20261110, 20261111, 20261112, 20261113, 20261114)
SPIDER_SEEDS = (20261120, 20261121, 20261122)
SPIDER_SOURCE_FAMILIES = ("oracle", "add5", "drop1")
MODEL_SEED = 20261019

sys.path.insert(0, str(CORE))
import prepare as bird_frozen  # noqa: E402


def jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)


def digest(seed: int, dataset: str, source_family: str, qid: str, index: int, line: str) -> bytes:
    payload = [seed, dataset, source_family, qid, index, line]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).digest()


def shuffled_text(row: dict, seed: int, dataset: str, source_family: str) -> tuple[str, bool]:
    lines = row["schema_text"].splitlines()
    order = sorted(
        range(len(lines)),
        key=lambda i: (digest(seed, dataset, source_family, str(row["question_id"]), i, lines[i]), i),
    )
    if len(lines) > 1 and order == list(range(len(lines))):
        shift = 1 + seed % (len(lines) - 1)
        order = order[shift:] + order[:shift]
    shuffled = [lines[i] for i in order]
    return "\n".join(shuffled), shuffled != lines


def prepare() -> None:
    bird_base = [
        row
        for row in jsonl(CORE / "noise.jsonl")
        if row["perturbation"]["family"] == "order_base"
    ]
    assert len(bird_base) == 1534
    bird_rows = []
    for seed_index, seed in enumerate(BIRD_SEEDS, 1):
        family = f"order_s{seed_index}"
        for source in bird_base:
            text, changed = shuffled_text(source, seed, "bird", "grast256")
            row = dict(source)
            row.update(
                variant_id=f"q{int(source['question_id']):04d}__{family}",
                schema_text=text,
                perturbation={"family": family, "level": None},
                order_seed=seed,
                source_family="grast256",
                order_changed=changed,
            )
            bird_rows.append(row)
    assert len(bird_rows) == 1534 * len(BIRD_SEEDS)
    assert len({r["variant_id"] for r in bird_rows}) == len(bird_rows)
    write_jsonl(RUN / "order_bird.jsonl", bird_rows)

    spider_base = [
        row
        for row in jsonl(SPIDER_RUN / "variants.jsonl")
        if row["perturbation"]["family"] in SPIDER_SOURCE_FAMILIES
    ]
    assert len(spider_base) == 1034 * len(SPIDER_SOURCE_FAMILIES)
    spider_rows = []
    for source in spider_base:
        source_family = source["perturbation"]["family"]
        for seed_index, seed in enumerate(SPIDER_SEEDS, 1):
            family = f"{source_family}_order_s{seed_index}"
            text, changed = shuffled_text(source, seed, "spider", source_family)
            row = dict(source)
            row.update(
                variant_id=f"q{int(source['question_id']):04d}__{family}",
                schema_text=text,
                perturbation={"family": family, "level": None},
                order_seed=seed,
                source_family=source_family,
                order_changed=changed,
            )
            spider_rows.append(row)
    assert len(spider_rows) == 1034 * len(SPIDER_SOURCE_FAMILIES) * len(SPIDER_SEEDS)
    assert len({r["variant_id"] for r in spider_rows}) == len(spider_rows)
    write_jsonl(RUN / "order_spider.jsonl", spider_rows)

    paths = [
        CORE / "noise.jsonl",
        SPIDER_RUN / "variants.jsonl",
        RUN / "PROTOCOL.md",
        Path(__file__),
        RUN / "order_bird.jsonl",
        RUN / "order_spider.jsonl",
    ]
    save(
        RUN / "order_frozen.json",
        {
            "bird_seeds": BIRD_SEEDS,
            "spider_seeds": SPIDER_SEEDS,
            "models": MODELS,
            "model_seed": MODEL_SEED,
            "counts": {"bird": len(bird_rows), "spider": len(spider_rows)},
            "changed": {
                "bird": sum(r["order_changed"] for r in bird_rows),
                "spider": sum(r["order_changed"] for r in spider_rows),
            },
            "sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
        },
    )
    print((RUN / "order_frozen.json").read_text(), flush=True)


def generate(dataset: str, model_key: str) -> None:
    source = RUN / f"order_{dataset}.jsonl"
    rows = jsonl(source)
    expected_n = 1534 * 5 if dataset == "bird" else 1034 * 3 * 3
    assert len(rows) == expected_n
    expected = {r["variant_id"] for r in rows}
    out = RUN / "predictions" / f"order_{dataset}" / f"{model_key}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    existing = jsonl(out) if out.exists() else []
    done = {r["variant_id"] for r in existing}
    assert len(done) == len(existing) and done <= expected
    pending = [r for r in rows if r["variant_id"] not in done]
    print(f"{dataset}/{model_key}: saved={len(done)} pending={len(pending)}", flush=True)
    if not pending:
        return

    sys.path.insert(0, str(CORE))
    from generate import build_budget_prompt, common
    from vllm import LLM, SamplingParams

    matrix = json.loads((bird_frozen.MINI / "model_eval/model_matrix_20261030.json").read_text())
    config = next(x for x in matrix if x["key"] == model_key)
    model_path = Path(config["model"])
    assert config["provider"] == "transformers" and model_path.is_dir()
    llm = LLM(
        model=str(model_path),
        tokenizer=str(model_path),
        dtype="float16",
        seed=MODEL_SEED,
        max_model_len=8192,
        gpu_memory_utilization=0.45,
        enforce_eager=True,
        disable_log_stats=True,
        trust_remote_code=True,
        generation_config="vllm",
    )
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=MODEL_SEED)
    cache: dict[str, tuple[str, str | None]] = {}
    with out.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 256):
            batch = pending[start : start + 256]
            prompts = [
                tokenizer.apply_chat_template(
                    build_budget_prompt(row),
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=False,
                )
                for row in batch
            ]
            unique = list(dict.fromkeys(p for p in prompts if p not in cache))
            if unique:
                outputs = llm.generate(unique, params, use_tqdm=False)
                assert len(outputs) == len(unique) and all(out.outputs for out in outputs)
                for prompt, output in zip(unique, outputs):
                    cache[prompt] = (output.outputs[0].text, output.outputs[0].finish_reason)
            for row, prompt in zip(batch, prompts):
                raw, reason = cache[prompt]
                pred = {k: row[k] for k in ("variant_id", "question_id", "db_id")}
                pred.update(
                    family=row["perturbation"]["family"],
                    source_family=row["source_family"],
                    order_seed=row["order_seed"],
                    predicted_sql=common.extract_sql(raw),
                    raw_response=raw,
                    finish_reason=reason,
                    model_key=model_key,
                )
                stream.write(json.dumps(pred, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            print(f"{dataset}/{model_key}: {len(done) + start + len(batch)}/{len(rows)}", flush=True)
    final = jsonl(out)
    assert len(final) == len(rows) and {r["variant_id"] for r in final} == expected


def score_bird(model_key: str) -> None:
    import evaluate as bird_eval

    dev = json.loads(bird_frozen.DEV.read_text())
    variants = defaultdict(dict)
    for row in jsonl(RUN / "order_bird.jsonl"):
        variants[row["perturbation"]["family"]][str(row["question_id"])] = row
    predictions_list = jsonl(RUN / "predictions/order_bird" / f"{model_key}.jsonl")
    predictions = {r["variant_id"]: r for r in predictions_list}
    assert len(predictions) == len(predictions_list) == 1534 * len(BIRD_SEEDS)
    bird_eval.ART = RUN / "results" / "official_bird_order"
    output = {}
    for index, _seed in enumerate(BIRD_SEEDS, 1):
        family = f"order_s{index}"
        by_qid = {
            qid: predictions[row["variant_id"]] for qid, row in variants[family].items()
        }
        output[family] = bird_eval.score(dev, by_qid, model_key, "order_multiseed", family)
    save(RUN / "results" / "bird_order_scores" / f"{model_key}.json", output)


def spider_execute(payload) -> dict:
    index, sql, gold, db_id = payload
    path = (SPIDER_ROOT / "database" / db_id / f"{db_id}.sqlite").resolve()
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    conn.text_factory = bytes
    conn.execute("PRAGMA query_only=ON")
    started = time.monotonic()
    conn.set_progress_handler(lambda: int(time.monotonic() - started > 30.0), 10000)
    try:
        guess = set(conn.execute(sql).fetchall())
        truth = set(conn.execute(gold).fetchall())
        return {"question_id": str(index), "correct": int(guess == truth), "error": None}
    except Exception as exc:
        return {
            "question_id": str(index),
            "correct": 0,
            "error": f"{type(exc).__name__}: {str(exc)[:160]}",
        }
    finally:
        conn.close()


def official_spider_score(
    evaluator, dev: list[dict], predictions: dict[str, dict], variants: dict[str, dict], model_key: str, family: str
) -> list[int]:
    score_path = RUN / "results" / "official_spider_order" / model_key / f"{family}.json"
    if score_path.exists():
        values = json.loads(score_path.read_text())
        assert len(values) == len(dev)
        return values
    input_path = RUN / "results" / "official_spider_order" / model_key / f"{family}.txt"
    input_path.parent.mkdir(parents=True, exist_ok=True)
    with input_path.open("w", encoding="utf-8") as stream:
        for index, source in enumerate(dev):
            row = variants[str(index)]
            pred = predictions[row["variant_id"]]
            assert source["db_id"] == row["db_id"] == pred["db_id"]
            sql = (pred["predicted_sql"] or "BAD_SQL").replace("\n", " ").replace("\r", " ").replace("\t", " ")
            stream.write(f"{sql}\t{source['db_id']}\n")
    captured = []
    original = evaluator.eval_exec_match

    def capture(*args):
        try:
            result = bool(original(*args))
        except Exception:
            result = False
        captured.append(int(result))
        return result

    evaluator.eval_exec_match = capture
    log_path = score_path.with_suffix(".log")
    try:
        with log_path.open("w") as stream, contextlib.redirect_stdout(stream):
            evaluator.evaluate(
                str(SPIDER_ROOT / "dev_gold.sql"),
                str(input_path),
                str(SPIDER_ROOT / "database"),
                "exec",
                evaluator.build_foreign_key_map_from_json(str(SPIDER_ROOT / "tables.json")),
            )
    finally:
        evaluator.eval_exec_match = original
    assert len(captured) == len(dev), (family, len(captured), len(dev))
    save(score_path, captured)
    print(f"official Spider {model_key}/{family}: {sum(captured)}/{len(captured)}", flush=True)
    return captured


def score_spider(model_key: str) -> None:
    dev = json.loads((SPIDER_ROOT / "dev.json").read_text())
    predictions_list = jsonl(RUN / "predictions/order_spider" / f"{model_key}.jsonl")
    predictions = {r["variant_id"]: r for r in predictions_list}
    assert len(predictions) == len(predictions_list) == 1034 * 3 * 3
    grouped = defaultdict(dict)
    for row in jsonl(RUN / "order_spider.jsonl"):
        grouped[row["perturbation"]["family"]][str(row["question_id"])] = row

    uniform_dir = RUN / "results" / "uniform_spider_order" / model_key
    uniform_dir.mkdir(parents=True, exist_ok=True)
    uniform = {}
    with mp.Pool(8) as pool:
        for source_family in SPIDER_SOURCE_FAMILIES:
            for index, _seed in enumerate(SPIDER_SEEDS, 1):
                family = f"{source_family}_order_s{index}"
                path = uniform_dir / f"{family}.json"
                if path.exists():
                    rows = json.loads(path.read_text())
                    assert len(rows) == len(dev)
                else:
                    payload = []
                    for qid, source in enumerate(dev):
                        variant = grouped[family][str(qid)]
                        pred = predictions[variant["variant_id"]]
                        payload.append((qid, pred["predicted_sql"], source["query"], source["db_id"]))
                    rows = pool.map(spider_execute, payload)
                    assert [r["question_id"] for r in rows] == [str(i) for i in range(1034)]
                    save(path, rows)
                    print(f"uniform Spider {model_key}/{family}: {sum(r['correct'] for r in rows)}/1034", flush=True)
                uniform[family] = [int(r["correct"]) for r in rows]
    save(RUN / "results" / "spider_order_scores" / f"{model_key}_uniform.json", uniform)

    official_dir = SPIDER_RUN / "official_spider"
    sys.path.insert(0, str(official_dir))
    evaluator = importlib.import_module("evaluation_readonly")
    official = {}
    for source_family in SPIDER_SOURCE_FAMILIES:
        for index, _seed in enumerate(SPIDER_SEEDS, 1):
            family = f"{source_family}_order_s{index}"
            official[family] = official_spider_score(
                evaluator, dev, predictions, grouped[family], model_key, family
            )
    save(RUN / "results" / "spider_order_scores" / f"{model_key}_official.json", official)


def bootstrap_ci(values: np.ndarray, db_ids: list[str], seed: int) -> tuple[list[float], list[float]]:
    rng = np.random.default_rng(seed)
    question = rng.choice(values, size=(10000, len(values)), replace=True).mean(axis=1)
    groups: dict[str, list[float]] = defaultdict(list)
    for value, db_id in zip(values, db_ids):
        groups[db_id].append(float(value))
    names = sorted(groups)
    cluster = np.empty(10000)
    for i in range(len(cluster)):
        chosen = rng.choice(names, size=len(names), replace=True)
        sample = [value for name in chosen for value in groups[name]]
        cluster[i] = mean(sample)
    return (
        (100 * np.quantile(question, [0.025, 0.975])).tolist(),
        (100 * np.quantile(cluster, [0.025, 0.975])).tolist(),
    )


def summarize_seed_effect(base: list[int], arms: dict[str, list[int]], db_ids: list[str], seed: int) -> dict:
    base_array = np.asarray(base, dtype=float)
    ordered = sorted(arms)
    arrays = [np.asarray(arms[name], dtype=float) for name in ordered]
    assert all(len(arm) == len(base_array) for arm in arrays) and len(db_ids) == len(base_array)
    accuracy = [100 * float(arm.mean()) for arm in arrays]
    deltas = [100 * float((arm - base_array).mean()) for arm in arrays]
    mean_question_effect = np.stack([arm - base_array for arm in arrays]).mean(axis=0)
    question_ci, cluster_ci = bootstrap_ci(mean_question_effect, db_ids, seed)
    return {
        "n": len(base),
        "seed_count": len(ordered),
        "baseline_ex_pct": 100 * float(base_array.mean()),
        "per_seed": {
            name: {
                "ex_pct": accuracy[i],
                "delta_pp": deltas[i],
                "wins": int(((arrays[i] - base_array) > 0).sum()),
                "losses": int(((arrays[i] - base_array) < 0).sum()),
                "flips": int(((arrays[i] - base_array) != 0).sum()),
            }
            for i, name in enumerate(ordered)
        },
        "ex_mean_pct": mean(accuracy),
        "ex_sample_std_pp": stdev(accuracy),
        "delta_mean_pp": mean(deltas),
        "delta_sample_std_pp": stdev(deltas),
        "delta_ci95_question_pp": question_ci,
        "delta_ci95_database_cluster_pp": cluster_ci,
    }


def analyze() -> None:
    report = {"bird": {}, "spider": {}}
    bird_dev = json.loads(bird_frozen.DEV.read_text())
    bird_dbs = [row["db_id"] for row in bird_dev]
    for model_index, model_key in enumerate(MODELS):
        baseline_path = CORE / "results" / "official" / "noise" / model_key / "order_base" / "scores.json"
        baseline_rows = json.loads(baseline_path.read_text())
        base = [int(row["res"]) for row in baseline_rows]
        arms = json.loads((RUN / "results/bird_order_scores" / f"{model_key}.json").read_text())
        report["bird"][model_key] = summarize_seed_effect(
            base, arms, bird_dbs, 20261130 + model_index
        )

    spider_labels = json.loads((SPIDER_RUN / "labels.json").read_text())
    spider_dbs = [row["db_id"] for row in spider_labels]
    for model_index, model_key in enumerate(MODELS):
        report["spider"][model_key] = {}
        uniform_baseline_all = json.loads((SPIDER_RUN / "scores" / f"{model_key}.json").read_text())
        for scorer_index, scorer in enumerate(("uniform", "official")):
            arms_all = json.loads(
                (RUN / "results/spider_order_scores" / f"{model_key}_{scorer}.json").read_text()
            )
            report["spider"][model_key][scorer] = {}
            for family_index, source_family in enumerate(SPIDER_SOURCE_FAMILIES):
                if scorer == "uniform":
                    base = [int(row["correct"]) for row in uniform_baseline_all[source_family]]
                else:
                    base = json.loads(
                        (SPIDER_RUN / "official_spider/scores" / f"{model_key}_{source_family}.json").read_text()
                    )
                arms = {
                    name: values
                    for name, values in arms_all.items()
                    if name.startswith(source_family + "_order_")
                }
                report["spider"][model_key][scorer][source_family] = summarize_seed_effect(
                    base,
                    arms,
                    spider_dbs,
                    20261200 + model_index * 100 + scorer_index * 10 + family_index,
                )
    save(RUN / "results/order_multiseed_summary.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "generate", "score", "analyze"))
    parser.add_argument("--dataset", choices=("bird", "spider"))
    parser.add_argument("--model", choices=MODELS)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "generate":
        generate(args.dataset, args.model)
    elif args.action == "score":
        (score_bird if args.dataset == "bird" else score_spider)(args.model)
    else:
        analyze()


if __name__ == "__main__":
    main()

