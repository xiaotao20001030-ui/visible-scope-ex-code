"""Run and score the frozen Llama-3.2-3B BIRD follow-up.

The generator is resumable.  Generation and scoring are separate commands so a
long GPU job can be restarted without changing the frozen selection protocol.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

RUN = Path(__file__).resolve().parent
BASE = RUN.parent
CORE = BASE / "schema_analysis_20261105"
sys.path.insert(0, str(CORE))

import prepare as frozen  # noqa: E402

MODEL_KEY = "llama3_2_3b"
MODEL_PATH = Path(
    "/root/fsas/home/xiaotao/xiaotao/MINIDEV/modules/Llama-3.2-3B-Instruct"
)
SEED = 20261019
KS = (8, 16, 24, 32, 48, 64)
DOSE_FAMILIES = ("oracle", "add5", "drop1")


def jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage_rows(stage: str) -> list[dict]:
    if stage == "k_a":
        return [r for r in jsonl(CORE / "k_candidates.jsonl") if r["split"] == "A"]
    if stage == "k_b":
        selected = json.loads((RUN / "selected_k.json").read_text())[MODEL_KEY]
        family = f"k{selected}"
        return [
            r
            for r in jsonl(CORE / "k_candidates.jsonl")
            if r["split"] == "B" and r["perturbation"]["family"] == family
        ]
    if stage == "dose_core":
        return [
            r
            for r in jsonl(CORE / "dose.jsonl")
            if r["perturbation"]["family"] in DOSE_FAMILIES
        ]
    raise ValueError(stage)


def generate(stage: str) -> None:
    rows = stage_rows(stage)
    expected = {r["variant_id"] for r in rows}
    assert len(expected) == len(rows)
    expected_n = {"k_a": 767 * len(KS), "k_b": 767, "dose_core": 1534 * 3}[stage]
    assert len(rows) == expected_n, (stage, len(rows), expected_n)

    out = RUN / "predictions" / stage / f"{MODEL_KEY}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    saved = jsonl(out) if out.exists() else []
    done = {r["variant_id"] for r in saved}
    assert len(done) == len(saved) and done <= expected
    pending = [r for r in rows if r["variant_id"] not in done]
    print(f"{stage}: saved={len(done)} pending={len(pending)} total={len(rows)}", flush=True)
    if not pending:
        return

    prompt_dir = frozen.BASE / "grast_e38_20261103/scripts"
    sys.path.insert(0, str(prompt_dir))
    from p3_generate_predictions import build_budget_prompt, module as common
    from vllm import LLM, SamplingParams

    assert MODEL_PATH.is_dir(), MODEL_PATH
    llm = LLM(
        model=str(MODEL_PATH),
        tokenizer=str(MODEL_PATH),
        dtype="float16",
        seed=SEED,
        max_model_len=8192,
        gpu_memory_utilization=0.55,
        enforce_eager=True,
        disable_log_stats=True,
        trust_remote_code=True,
        generation_config="vllm",
    )
    tokenizer = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=SEED)
    cached: dict[str, tuple[str, str | None]] = {}
    with out.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 128):
            batch = pending[start : start + 128]
            prompts = [
                tokenizer.apply_chat_template(
                    build_budget_prompt(record), tokenize=False, add_generation_prompt=True
                )
                for record in batch
            ]
            unique = list(dict.fromkeys(prompt for prompt in prompts if prompt not in cached))
            if unique:
                outputs = llm.generate(unique, params, use_tqdm=False)
                assert len(outputs) == len(unique)
                for prompt, result in zip(unique, outputs):
                    assert result.outputs
                    cached[prompt] = (
                        result.outputs[0].text,
                        result.outputs[0].finish_reason,
                    )
            for row, prompt in zip(batch, prompts):
                raw, reason = cached[prompt]
                pred = {k: row[k] for k in ("variant_id", "question_id", "db_id")}
                pred.update(
                    family=row["perturbation"]["family"],
                    predicted_sql=common.extract_sql(raw),
                    raw_response=raw,
                    finish_reason=reason,
                    model_key=MODEL_KEY,
                )
                stream.write(json.dumps(pred, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            print(f"{stage}: {len(done) + start + len(batch)}/{len(rows)}", flush=True)
    final = jsonl(out)
    assert len(final) == len(rows) and {r["variant_id"] for r in final} == expected


def paired_summary(base: list[int], arm: list[int], seed: int = 20261110) -> dict:
    assert len(base) == len(arm) and base
    diff = np.asarray(arm, dtype=float) - np.asarray(base, dtype=float)
    rng = np.random.default_rng(seed)
    boot = rng.choice(diff, size=(10000, len(diff)), replace=True).mean(axis=1)
    wins = int((diff > 0).sum())
    losses = int((diff < 0).sum())
    return {
        "n": len(diff),
        "base_ex_pct": 100 * mean(base),
        "ex_pct": 100 * mean(arm),
        "delta_pp": 100 * float(diff.mean()),
        "delta_ci95_question_pp": (100 * np.quantile(boot, [0.025, 0.975])).tolist(),
        "wins": wins,
        "losses": losses,
        "flips": wins + losses,
    }


def cluster_ci(base: dict[str, int], arm: dict[str, int], qid_to_db: dict[str, str]) -> list[float]:
    qids = sorted(base, key=int)
    assert set(qids) == set(arm) == set(qid_to_db)
    grouped: dict[str, list[float]] = defaultdict(list)
    for qid in qids:
        grouped[qid_to_db[qid]].append(float(arm[qid] - base[qid]))
    dbs = sorted(grouped)
    rng = np.random.default_rng(20261110)
    samples = np.empty(10000)
    for i in range(len(samples)):
        picked = rng.choice(dbs, size=len(dbs), replace=True)
        values = [value for db in picked for value in grouped[db]]
        samples[i] = mean(values)
    return (100 * np.quantile(samples, [0.025, 0.975])).tolist()


def score_family(dev: list[dict], variants: dict[str, dict], predictions: dict[str, dict], stage: str, family: str):
    import evaluate as core_eval

    core_eval.ART = RUN / "results" / "official_bird"
    selected = [variants[str(row["question_id"])] for row in dev]
    pred_by_qid = {
        str(row["question_id"]): predictions[variant["variant_id"]]
        for row, variant in zip(dev, selected)
    }
    answers = core_eval.score(dev, pred_by_qid, MODEL_KEY, stage, family)
    return dict(zip((str(r["question_id"]) for r in dev), answers))


def score(stage: str) -> None:
    dev_all = json.loads(frozen.DEV.read_text())
    rows = stage_rows(stage)
    predictions_list = jsonl(RUN / "predictions" / stage / f"{MODEL_KEY}.jsonl")
    predictions = {r["variant_id"]: r for r in predictions_list}
    assert len(predictions) == len(predictions_list) == len(rows)
    variants_by_family: dict[str, dict[str, dict]] = defaultdict(dict)
    for row in rows:
        variants_by_family[row["perturbation"]["family"]][str(row["question_id"])] = row

    if stage == "k_a":
        families = [f"k{k}" for k in KS]
        dev = [r for r in dev_all if str(r["question_id"]) in variants_by_family["k8"]]
    elif stage == "k_b":
        selected = json.loads((RUN / "selected_k.json").read_text())[MODEL_KEY]
        families = [f"k{selected}"]
        only = families[0]
        dev = [r for r in dev_all if str(r["question_id"]) in variants_by_family[only]]
    else:
        families = list(DOSE_FAMILIES)
        dev = dev_all

    per_question = {}
    for family in families:
        per_question[family] = score_family(
            dev, variants_by_family[family], predictions, stage, family
        )

    if stage.startswith("k_"):
        report = {}
        for family in families:
            selected_rows = [variants_by_family[family][str(r["question_id"])] for r in dev]
            values = list(per_question[family].values())
            report[family] = {
                "n": len(values),
                "correct": sum(values),
                "ex_pct": 100 * mean(values),
                "mean_columns": mean(r["actual"] for r in selected_rows),
                "mean_distractors": mean(r["distractors"] for r in selected_rows),
                "gold_recall_pct": 100
                * sum(r["gold_hits"] for r in selected_rows)
                / sum(r["gold_total"] for r in selected_rows),
            }
        if stage == "k_a":
            best = max(KS, key=lambda k: (report[f"k{k}"]["correct"], -k))
            save(RUN / "selected_k.json", {MODEL_KEY: best, "selection_rule": "max A correct; tie smaller K"})
    else:
        qid_to_db = {str(r["question_id"]): r["db_id"] for r in dev}
        oracle = per_question["oracle"]
        report = {"oracle": {"n": len(oracle), "correct": sum(oracle.values()), "ex_pct": 100 * mean(oracle.values())}}
        for family in ("add5", "drop1"):
            arm = per_question[family]
            item = paired_summary(list(oracle.values()), list(arm.values()))
            item["delta_ci95_database_cluster_pp"] = cluster_ci(oracle, arm, qid_to_db)
            variant_rows = list(variants_by_family[family].values())
            item.update(
                requested=variant_rows[0]["target"],
                mean_actual=mean(r["actual"] for r in variant_rows),
                saturated=sum(r["actual"] < r["target"] for r in variant_rows),
            )
            report[family] = item
        add5, drop1 = per_question["add5"], per_question["drop1"]
        direct = paired_summary(list(add5.values()), list(drop1.values()))
        direct["delta_definition"] = "drop1 EX minus add5 EX"
        direct["delta_ci95_database_cluster_pp"] = cluster_ci(add5, drop1, qid_to_db)
        report["drop1_vs_add5"] = direct
        exact = [
            qid
            for qid, row in variants_by_family["add5"].items()
            if row["actual"] == 5 and variants_by_family["drop1"][qid]["actual"] == 1
        ]
        exact_report = paired_summary([add5[q] for q in exact], [drop1[q] for q in exact])
        exact_report["delta_definition"] = "drop1 EX minus add5 EX"
        report["drop1_vs_add5_exact_dose"] = exact_report

    save(RUN / "results" / f"{stage}_summary.json", {MODEL_KEY: report})
    save(RUN / "results" / f"{stage}_per_question.json", {MODEL_KEY: per_question})
    print(json.dumps({MODEL_KEY: report}, ensure_ascii=False, indent=2), flush=True)


def freeze_manifest() -> None:
    inputs = [CORE / "k_candidates.jsonl", CORE / "dose.jsonl", RUN / "PROTOCOL.md", Path(__file__)]
    save(
        RUN / "frozen.json",
        {
            "model_key": MODEL_KEY,
            "model_path": str(MODEL_PATH),
            "generation_seed": SEED,
            "inputs_sha256": {str(p): sha256(p) for p in inputs},
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("generate", "score"):
        child = sub.add_parser(command)
        child.add_argument("stage", choices=("k_a", "k_b", "dose_core"))
    sub.add_parser("freeze")
    args = parser.parse_args()
    if args.command == "generate":
        generate(args.stage)
    elif args.command == "score":
        score(args.stage)
    else:
        freeze_manifest()


if __name__ == "__main__":
    main()

