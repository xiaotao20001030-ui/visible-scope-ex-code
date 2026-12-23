#!/usr/bin/env python3
"""Generate the frozen Llama hard +5 replication and score the archived controls."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys

MODEL = "llama3_2_3b"
SEED = 20261019
BOOTSTRAP_SEED = 20261206
N = 761
FAMILIES = ("add5", "hardadd5", "drop1")


def json_records(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def write_frozen(path, value):
    serialized = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    if path.exists():
        assert path.read_text(encoding="utf-8") == serialized, f"Frozen file differs: {path.name}"
        return
    temporary = path.with_suffix(".tmp")
    temporary.write_text(serialized, encoding="utf-8")
    temporary.replace(path)


def file_hash(path):
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_frozen_rows(paths):
    index = defaultdict(dict)
    for path in (paths["dose"], paths["hard"]):
        for row in json_records(path):
            family = row["perturbation"]["family"]
            if row["split"] == "B" and family in FAMILIES:
                qid = str(row["question_id"])
                assert family not in index[qid]
                index[qid][family] = row
    selected = {
        qid: variants for qid, variants in sorted(index.items(), key=lambda item: int(item[0]))
        if set(variants) == set(FAMILIES) and [variants[f]["actual"] for f in FAMILIES] == [5, 5, 1]
    }
    assert len(selected) == N
    for arms in selected.values():
        anchor = arms["hardadd5"]
        assert all(arms[f][key] == anchor[key] for f in FAMILIES for key in ("db_id", "question", "evidence"))
    return selected


def generate(rows, output, model):
    import vllm
    from vllm import LLM, SamplingParams
    from p3_generate_predictions import build_budget_prompt, module as common

    assert vllm.__version__ == "0.10.2"
    by_variant = {r["variant_id"]: r for r in rows}
    previous = list(json_records(output)) if output.exists() else []
    saved = {r["variant_id"]: r for r in previous}
    assert len(saved) == len(previous) and set(saved) <= set(by_variant)
    for key, prediction in saved.items():
        assert prediction["question_id"] == by_variant[key]["question_id"]
        assert prediction["db_id"] == by_variant[key]["db_id"] and prediction["model_key"] == MODEL
    pending = [r for r in rows if r["variant_id"] not in saved]
    if not pending:
        return saved
    llm = LLM(model=str(model), tokenizer=str(model), dtype="float16", seed=SEED,
              max_model_len=8192, gpu_memory_utilization=0.55, enforce_eager=True,
              disable_log_stats=True, trust_remote_code=True, generation_config="vllm")
    tokenizer = llm.get_tokenizer()
    sampling = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    with output.open("a", encoding="utf-8") as stream:
        for offset in range(0, len(pending), 128):
            batch = pending[offset:offset + 128]
            prompts = [tokenizer.apply_chat_template(build_budget_prompt(row), tokenize=False,
                                                     add_generation_prompt=True) for row in batch]
            results = llm.generate(prompts, sampling, use_tqdm=False)
            assert len(results) == len(batch)
            for row, result in zip(batch, results, strict=True):
                response = result.outputs[0]
                record = {key: row[key] for key in ("variant_id", "question_id", "db_id")}
                record.update(model_key=MODEL, family="hardadd5", input_tokens=len(result.prompt_token_ids),
                              raw_response=response.text, predicted_sql=common.extract_sql(response.text),
                              finish_reason=response.finish_reason)
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
                saved[record["variant_id"]] = record
            stream.flush()
            print(f"hardadd5 generation: {len(saved)}/{N}", flush=True)
    assert set(saved) == set(by_variant)
    return saved


def report(scores, variants, output):
    import numpy as np

    qids = list(variants)
    db_ids = np.asarray([variants[q]["hardadd5"]["db_id"] for q in qids])
    groups = np.asarray([db_ids == db for db in sorted(set(db_ids))], dtype=int)
    assert groups.shape == (11, N)
    arms = {family: np.asarray([scores[family][q] for q in qids], dtype=int) for family in FAMILIES}
    assert all(set(arm).issubset({0, 1}) for arm in arms.values())
    samples = np.random.default_rng(BOOTSTRAP_SEED).integers(0, len(groups), size=(10_000, len(groups)))
    counts = groups.sum(axis=1)[samples].sum(axis=1)
    contrasts = {}
    for left, right in (("add5", "hardadd5"), ("hardadd5", "drop1"), ("add5", "drop1")):
        difference = arms[left] - arms[right]
        draws = 100 * (groups @ difference)[samples].sum(axis=1) / counts
        contrasts[f"{left}_minus_{right}"] = dict(delta_pp=float(100 * difference.mean()),
            ci95_database_pp=np.quantile(draws, (0.025, 0.975)).tolist(),
            wins=int((difference > 0).sum()), losses=int((difference < 0).sum()))
    write_frozen(output / "per_question.json", [
        {"question_id": qid, "db_id": str(db), **{family: scores[family][qid] for family in FAMILIES}}
        for qid, db in zip(qids, db_ids, strict=True)
    ])
    summary = dict(n=N, databases=len(groups), confidence_interval="database cluster bootstrap", draws=10_000,
                   bootstrap_seed=BOOTSTRAP_SEED, correct={k: int(v.sum()) for k, v in arms.items()},
                   execution_pct={k: float(100 * v.mean()) for k, v in arms.items()}, contrasts=contrasts)
    write_frozen(output / "summary.json", summary)
    print(json.dumps(summary, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-base", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--database-root", type=Path)
    parser.add_argument("--reuse-hard-predictions", type=Path)
    args = parser.parse_args()
    base = args.source_base.resolve()
    output = args.output.resolve()
    database_root = (args.database_root or base.parent / "MINIDEV/dev_databases").resolve()
    output.mkdir(parents=True, exist_ok=True)
    core = base / "schema_analysis_20261105"
    followup = base / "reviewer_followup_20261110"
    model = base.parent / "MINIDEV/modules/Llama-3.2-3B-Instruct"
    paths = dict(dose=core / "dose.jsonl", hard=base / "hard_distractor_20261108/hard.jsonl",
                 previous=followup / "predictions/dose_core" / (MODEL + ".jsonl"),
                 scores=followup / "results/dose_core_per_question.json",
                 scorer=base / "official_eval_20261103/src/evaluation.py",
                 prompt=base / "grast_e38_20261103/scripts/p3_generate_predictions.py",
                 tokenizer=model / "tokenizer.json", tokenizer_config=model / "tokenizer_config.json",
                 model_config=model / "config.json")
    variants = load_frozen_rows(paths)
    databases = sorted({arms["hardadd5"]["db_id"] for arms in variants.values()})
    databases_sha256 = {}
    for db in databases:
        database = database_root / db / f"{db}.sqlite"
        with database.open("rb") as stream:
            assert stream.read(16) == b"SQLite format 3\0", f"Invalid SQLite file: {database}"
        databases_sha256[db] = file_hash(database)
    indexed_controls = {row["variant_id"]: row for row in json_records(paths["previous"])}
    assert len(indexed_controls) == 1534 * 3
    original_manifest = json.loads((followup / "frozen.json").read_text())
    hashes = {key: file_hash(path) for key, path in paths.items()}
    assert hashes["dose"] == next(value for key, value in original_manifest["inputs_sha256"].items()
                                 if key.endswith("/schema_analysis_20261105/dose.jsonl"))
    for arms in variants.values():
        for family in ("add5", "drop1"):
            row = arms[family]
            prediction = indexed_controls[row["variant_id"]]
            assert prediction["model_key"] == MODEL and prediction["family"] == family
            assert all(prediction[key] == row[key] for key in ("question_id", "db_id"))
    write_frozen(output / "protocol.json", {
        "model": "Llama-3.2-3B-Instruct", "n": N, "question_ids": list(variants),
        "realized_doses": {"add5": 5, "hardadd5": 5, "drop1": 1},
        "settings": {"vllm": "0.10.2", "dtype": "float16", "temperature": 0.0, "seed": SEED,
                     "max_model_len": 8192, "max_output_tokens": 1024, "chat_generation_prefix": True},
        "input_sha256": hashes,
        "databases_sha256": databases_sha256,
        "control_scoring": "Re-execute archived SQL with the same scorer used for hardadd5",
    })
    print(f"Protocol frozen for {N} matched questions", flush=True)

    sys.path[:0] = [str(core), str(paths["prompt"].parent)]
    import evaluate

    predictions_path = output / "hardadd5.jsonl"
    if args.reuse_hard_predictions and not predictions_path.exists():
        shutil.copyfile(args.reuse_hard_predictions, predictions_path)
    hard = generate([row["hardadd5"] for row in variants.values()], predictions_path, model)
    scores = {}
    dev = [row for row in json.loads(evaluate.DEV.read_text()) if str(row["question_id"]) in variants]
    assert len(dev) == N
    evaluate.ART = output / "official_results"
    evaluate.DB = database_root
    old = json.loads(paths["scores"].read_text())[MODEL]
    for family in FAMILIES:
        preds = hard if family == "hardadd5" else indexed_controls
        by_qid = {qid: preds[arms[family]["variant_id"]] for qid, arms in variants.items()}
        values = evaluate.score(dev, by_qid, MODEL, "exact_dose_761", family)
        scores[family] = {str(row["question_id"]): value for row, value in zip(dev, values, strict=True)}
        if family != "hardadd5":
            changed = [q for q, res in scores[family].items() if old[family][q] != res]
            print(f"{family} archived scoring differences: {changed}", flush=True)
            assert not changed, "Archived control disagrees with the new execution environment"
    report(scores, variants, output)


if __name__ == "__main__":
    main()
