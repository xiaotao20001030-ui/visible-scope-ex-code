#!/usr/bin/env python3
"""Run the frozen one-change follow-up using the archived E13 implementation."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from time import perf_counter

PACKAGE = Path(__file__).resolve().parents[2]
OLD = PACKAGE / "experiments/06_Adaptive_Schema_Repair"
sys.path.insert(0, str(OLD))
from common import (database_path, lexical_score, load_catalog, open_read_only, read_jsonl,
                    safe_execution_feedback, safe_explain, write_json, write_jsonl)
from generate_second_pass import build_messages, extract_sql
from prepare_variants import MODELS, apply_candidates, candidate_plan
from score_and_report import audit_second_pass, cluster_ci, official_score, prepare_evaluator

ARMS = ("retry", "expand", "always_patch", "distinct_patch")
LIMIT = 120
SALT = "20261121-complete-B-v1"


def index(rows, *keys):
    out = {}
    for row in rows:
        key = tuple(str(row[field]) for field in keys)
        key = key[0] if len(key) == 1 else key
        if key in out:
            raise ValueError(f"duplicate key {key}")
        out[key] = row
    return out


def frozen_inputs():
    variants = PACKAGE / "data/frozen_inputs/e3_dev_variants.jsonl"
    base = index((r for r in read_jsonl(variants) if r["perturbation"]["family"] == "grast256"),
                 "question_id")
    labels = index(json.loads((PACKAGE / "experiments/01_BIRD_Core_Dose_GRAST/split_and_labels.json")
                              .read_text()), "question_id")
    if set(base) != set(labels):
        raise ValueError("baseline and reference-column labels have different IDs")
    return base, labels


def missing(base, label):
    shown = {c.casefold() for c in base["schema_columns"]}
    return sorted(c for c in label["gold_columns"] if c.casefold() not in shown)


def cohort(base, labels):
    old = read_jsonl(OLD / "inputs/pilot_population.jsonl")
    eligible = [q for q, r in base.items() if labels[q]["split"] == "B" and not missing(r, labels[q])]
    selected = sorted(eligible, key=lambda q: hashlib.sha256(f"{SALT}:{q}".encode()).digest())[:LIMIT]
    assert len(selected) == LIMIT and not set(selected) & {r["question_id"] for r in old}
    records = [dict(r, cohort="archived_missing") for r in old]
    records.extend({"question_id": q, "question_index": base[q]["question_index"], "db_id": base[q]["db_id"],
                    "split": "B", "missing_gold_columns": [], "cohort": "new_complete"} for q in selected)
    return sorted(records, key=lambda r: r["question_index"])


def name_key(column):
    return re.sub(r"[\W_]+", "", column.split(".", 1)[1].casefold(), flags=re.UNICODE)


def distinct_candidates(structural, lexical, width=4):
    """Keep structural hits, then prefer different bare names among remaining slots."""
    candidates = list(dict.fromkeys(structural))[:width]
    seen = {name_key(c) for c in candidates}
    deferred = []
    for c in lexical:
        if len(candidates) == width:
            break
        if c in candidates:
            continue
        key = name_key(c)
        if key in seen:
            deferred.append(c)
        else:
            seen.add(key)
            candidates.append(c)
    return (candidates + deferred)[:width]


def prepare(args):
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(args.tokenizer, local_files_only=True)
    base, labels = frozen_inputs()
    if args.frozen_cohort:
        population = read_jsonl(args.frozen_cohort)
        prior = {r["question_id"] for r in cohort(base, labels)}
        for row in population:
            q = row["question_id"]
            if (q in prior or row["cohort"] != "new_complete" or labels[q]["split"] != "B"
                    or row["split"] != "B" or missing(base[q], labels[q])
                    or any(row[key] != base[q][key] for key in ("db_id", "question_index"))):
                raise ValueError(f"Invalid fresh holdout question {q}")
        index(population, "question_id")
    else:
        population = cohort(base, labels)
    run_arms = ARMS[:3] if args.frozen_cohort else ARMS
    write_jsonl(args.run_dir / "inputs/cohort.jsonl", population)
    ranking = index(read_jsonl(PACKAGE / "data/frozen_inputs/grast_rankings_runA.jsonl"), "question_id")
    catalog, connections = {}, {}
    try:
        for model in MODELS:
            original = index(read_jsonl(OLD / f"variants/{model}.jsonl"), "question_id", "family")
            first_path = PACKAGE / f"experiments/04_E3_Unified_Rerun/predictions/{model}.jsonl"
            first = index((r for r in read_jsonl(first_path) if r["family"] == "grast256"), "question_id")
            output = []
            for item in population:
                q, db = item["question_id"], item["db_id"]
                source = dict(base[q], initial_predicted_sql=first[q]["predicted_sql"])
                if db not in connections:
                    connections[db] = open_read_only(database_path(args.db_root, db))
                    catalog[db] = load_catalog(connections[db])
                conn, cat = connections[db], catalog[db]
                archived = original.get((q, "always_patch"))
                feedback_seconds = None
                if archived:
                    audit, feedback = archived["first_sql_audit"], archived["database_feedback"]
                else:
                    feedback_start = perf_counter()
                    audit = safe_explain(conn, cat, source["initial_predicted_sql"])
                    feedback = safe_execution_feedback(conn, source["initial_predicted_sql"])
                    feedback_seconds = perf_counter() - feedback_start
                start = perf_counter()
                plan = candidate_plan(source, ranking[q]["ranked_columns"], audit, feedback, cat)
                candidates_by_arm = {"expand": plan["expand_candidates"],
                                     "always_patch": plan["targeted_candidates"]}
                if not args.frozen_cohort:
                    shown = {c.casefold() for c in source["schema_columns"]}
                    lex = {c["column"]: c["score"] for c in plan["lexical_candidates"]}
                    # Reproduce the full frozen lexical ordering without the logging cap of 16.
                    question = source["question"] + "\n" + (source.get("evidence") or "")
                    nonvisible = [(i, c) for i, c in enumerate(plan["ranked"]) if c.casefold() not in shown]
                    def order(entry):
                        i, column = entry
                        score = lex.get(column)
                        if score is None:
                            score = (0.70 * lexical_score(question, column)
                                     + 0.20 * lexical_score(source["initial_predicted_sql"], column)
                                     + 0.10 / (1 + i / 10))
                        return -score, i, column.casefold()
                    lexical = [c for _, c in sorted(nonvisible, key=order)]
                    original_order = list(dict.fromkeys(plan["judge_structural_columns"] + lexical))[:4]
                    assert original_order == plan["targeted_candidates"], q
                    candidates_by_arm["distinct_patch"] = distinct_candidates(plan["judge_structural_columns"], lexical)
                gate = archived["controller"] if archived else plan
                planning_seconds = perf_counter() - start
                for arm in (("distinct_patch",) if archived else run_arms):
                    begin = perf_counter()
                    if arm == "retry":
                        schema = {"columns": source["schema_columns"], "schema_text": source["schema_text"],
                                  "schema_token_count": source["schema_token_count"],
                                  "added": [], "removed": [], "attempted": []}
                        candidates = []
                    else:
                        candidates = candidates_by_arm[arm]
                        schema = apply_candidates(source["schema_columns"], candidates, plan["ranked"],
                                                  cat, tokenizer, set(audit["physical_reads"]))
                    assert schema["schema_token_count"] <= 320
                    variant = {"variant_id": f"q{int(q):04d}__{model}__{arm}", "question_id": q,
                               "question_index": item["question_index"], "db_id": db, "split": item["split"],
                               "cohort": item["cohort"], "model_key": model, "family": arm,
                               "question": source["question"], "evidence": source.get("evidence") or "",
                               "initial_predicted_sql": source["initial_predicted_sql"],
                               "database_feedback": feedback, "first_sql_audit": audit,
                               "schema_columns": schema["columns"], "schema_text": schema["schema_text"],
                               "schema_token_count": schema["schema_token_count"],
                               "added_columns": schema["added"], "removed_columns": schema["removed"],
                               "candidates": candidates, "candidate_reasons": plan["candidate_reasons"],
                               "structural_candidates": plan["judge_structural_columns"],
                               "judge_open_085": gate["judge_structural"] or gate["judge_lexical_score"] >= .85,
                               "feedback_seconds": feedback_seconds,
                               "preparation_seconds": perf_counter() - begin,
                               "shared_planning_seconds": planning_seconds}
                    if archived and build_messages(variant) == build_messages(archived):
                        variant["reuse_prediction"] = archived["variant_id"]
                    output.append(variant)
            write_jsonl(args.run_dir / f"variants/{model}.jsonl", output)
            print(model, len(output), "reuse", sum("reuse_prediction" in x for x in output), flush=True)
    finally:
        for conn in connections.values():
            conn.close()


def generate(args):
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams
    model = args.model_key
    tokenizer = AutoTokenizer.from_pretrained(args.model, local_files_only=True, trust_remote_code=True)
    historical = index(read_jsonl(OLD / f"predictions/{model}.jsonl"), "variant_id")
    token_rows = [{"variant_id": key, "retokenized_output_tokens":
                   len(tokenizer.encode(value["raw_response"], add_special_tokens=False))}
                  for key, value in historical.items()]
    write_jsonl(args.run_dir / f"cost/{model}_archived.jsonl", token_rows)
    rows = read_jsonl(args.run_dir / f"variants/{model}.jsonl")
    target = args.run_dir / f"predictions/{model}.jsonl"
    target.parent.mkdir(exist_ok=True, parents=True)
    done = index(read_jsonl(target), "variant_id") if target.exists() else {}
    pending = [r for r in rows if r["variant_id"] not in done]
    needs_model = [r for r in pending if "reuse_prediction" not in r]
    with target.open("a") as stream:
        for r in pending:
            if "reuse_prediction" in r:
                old = historical[r["reuse_prediction"]]
                print(json.dumps(dict(old, variant_id=r["variant_id"], family=r["family"],
                                      reused_from=old["variant_id"]), ensure_ascii=False), file=stream)
        stream.flush()
        if needs_model:
            llm = LLM(model=args.model, tokenizer=args.model, dtype="float16", seed=20261019,
                      max_model_len=8192, gpu_memory_utilization=args.gpu_memory_utilization,
                      enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
                      generation_config="vllm")
            params = SamplingParams(temperature=0.0, max_tokens=1024, seed=20261019)
            for start in range(0, len(needs_model), 128):
                batch = needs_model[start:start + 128]
                prompts = [tokenizer.apply_chat_template(build_messages(r), tokenize=False,
                           add_generation_prompt=True, enable_thinking=False) for r in batch]
                tick = perf_counter()
                results = llm.generate(prompts, params, use_tqdm=False)
                elapsed = perf_counter() - tick
                assert len(results) == len(batch)
                for row, result in zip(batch, results):
                    out = result.outputs[0]
                    record = {k: row[k] for k in ("variant_id", "model_key", "family", "question_id",
                                                  "db_id", "schema_token_count")}
                    record.update(predicted_sql=extract_sql(out.text), raw_response=out.text,
                                  finish_reason=out.finish_reason, prompt_token_count=len(result.prompt_token_ids),
                                  output_token_count=len(out.token_ids), batch_seconds=elapsed,
                                  batch_size=len(batch), batch_id=f"{model}:{batch[0]['variant_id']}")
                    print(json.dumps(record, ensure_ascii=False), file=stream)
                stream.flush()
                print(model, start + len(batch), "/", len(needs_model), flush=True)
    assert set(index(read_jsonl(target), "variant_id")) == {r["variant_id"] for r in rows}


def score(args):
    package = PACKAGE.resolve()
    population = read_jsonl(args.run_dir / "inputs/cohort.jsonl")
    if args.frozen_cohort and population != read_jsonl(args.frozen_cohort):
        raise ValueError("Scoring cohort differs from the frozen holdout")
    run_arms = ARMS[:3] if args.frozen_cohort else ARMS
    complete = [r for r in population if r["cohort"] == "new_complete"]
    dev = dict(enumerate(json.loads((package / "data/bird_metadata/dev_1534_20251106.json").read_text())))
    evaluator = args.run_dir / "results/evaluation_dump.py"
    prepare_evaluator(package / "third_party/bird_evaluator/evaluation.py", evaluator)
    all_rows = []
    for model in MODELS:
        v = index(read_jsonl(args.run_dir / f"variants/{model}.jsonl"), "question_id", "family")
        p = index(read_jsonl(args.run_dir / f"predictions/{model}.jsonl"), "question_id", "family")
        old_v = index(read_jsonl(OLD / f"variants/{model}.jsonl"), "question_id", "family")
        old_p = index(read_jsonl(OLD / f"predictions/{model}.jsonl"), "question_id", "family")
        old_token = index(read_jsonl(args.run_dir / f"cost/{model}_archived.jsonl"), "variant_id")
        audit_root = OLD / f"results/visible_schema_audit/{model}"
        first = index(read_jsonl(audit_root / "grast256/cases.jsonl"), "question_id")
        old_audits = {arm: index(read_jsonl(audit_root / arm / "cases.jsonl"), "question_id")
                      for arm in ARMS[:3]}
        checked = {}
        for arm in run_arms:
            scoring_cohort = complete if arm != "distinct_patch" else [
                r for r in population if "reuse_prediction" not in v[r["question_id"], arm]]
            batch = {r["question_id"]: p[r["question_id"], arm] for r in scoring_cohort}
            arm_v = {q: v[q, arm] for q in batch}
            acc = official_score(args, evaluator, dev, scoring_cohort, model, arm, batch)
            checked[arm] = audit_second_pass(args, model, arm, arm_v, batch, acc)
            if set(checked[arm]) != set(batch):
                raise ValueError(f"audit coverage mismatch: {model}/{arm}")
            print("scored", model, arm, len(batch), flush=True)
        for item in population:
            q = item["question_id"]
            base = first[q]
            strategies = {}
            for arm in run_arms:
                pair = q, arm
                variant, prediction = (v[pair], p[pair]) if pair in v else (old_v[pair], old_p[pair])
                reused = prediction.get("reused_from")
                if q in checked[arm]:
                    audit = checked[arm][q]
                else:
                    audit = old_audits["always_patch" if reused else arm][q]
                tokens = old_token.get(reused or prediction["variant_id"], {})
                strategies[arm] = {
                    "ex": audit["official_correct"], "sf_ex": audit["schema_faithful_correct"],
                    "hidden": audit["hidden_physical_columns"], "compile_ok": audit["compile_ok"],
                    "sql": prediction["predicted_sql"], "finish_reason": prediction["finish_reason"],
                    "added": variant["added_columns"], "removed": variant["removed_columns"],
                    "candidates": variant.get("candidates", variant.get("attempted_additions")),
                    "reasons": variant.get("candidate_reasons", variant.get("controller", {}).get("candidate_reasons")),
                    "schema_tokens": variant["schema_token_count"], "input_tokens": prediction["prompt_token_count"],
                    "output_tokens": prediction.get("output_token_count"),
                    "output_tokens_retokenized": tokens.get("retokenized_output_tokens"),
                    "batch_seconds": prediction.get("batch_seconds"), "batch_size": prediction.get("batch_size"),
                    "batch_id": prediction.get("batch_id"), "reused_from": reused,
                    "preparation_seconds": variant.get("preparation_seconds"),
                    "shared_planning_seconds": variant.get("shared_planning_seconds"),
                }
            source_arm = "always_patch" if args.frozen_cohort else "distinct_patch"
            info = v[q, source_arm]
            gate_arm = "always_patch" if info["judge_open_085"] else "retry"
            strategies["judge_gated_085"] = dict(strategies[gate_arm], source_arm=gate_arm)
            all_rows.append(dict(item, model_key=model, question=info["question"], evidence=info["evidence"],
                                 first_sql=info["initial_predicted_sql"], first_ex=base["official_correct"],
                                 first_sf_ex=base["schema_faithful_correct"], first_hidden=base["hidden_physical_columns"],
                                 feedback=info["database_feedback"], feedback_seconds=info["feedback_seconds"],
                                 arms=strategies))
    write_jsonl(args.run_dir / "results/per_question.jsonl", all_rows)
    summarize(args.run_dir, all_rows)


def summarize(run_dir, rows):
    def only(rows, arm):
        paired = [(r, r["arms"][arm]) for r in rows]
        intervals = {}
        cuts = {"vs_first_ex": ("ex", None), "vs_first_sf_ex": ("sf_ex", None)}
        if arm == "distinct_patch":
            cuts.update(vs_original_ex=("ex", "always_patch"), vs_original_sf_ex=("sf_ex", "always_patch"))
        for name, (metric, contrast) in cuts.items():
            data = [{"db_id": r["db_id"], "arm_correct": a[metric],
                     "baseline_correct": r["first_" + metric] if contrast is None else r["arms"][contrast][metric]}
                    for r, a in paired]
            intervals[name] = cluster_ci(data, 5000, "followup:" + name + arm)
        out = {"n": len(paired), "ex": sum(a["ex"] for _, a in paired), "sf_ex": sum(a["sf_ex"] for _, a in paired),
               "wrong_to_right": sum(not r["first_ex"] and a["ex"] for r, a in paired),
               "right_to_wrong": sum(r["first_ex"] and not a["ex"] for r, a in paired),
               "first_correct_hidden_to_faithful": sum(r["first_ex"] and r["first_hidden"] != [] and a["sf_ex"]
                                                       for r, a in paired),
               "genuine_rescue_and_faithful": sum(not r["first_ex"] and a["sf_ex"] for r, a in paired),
               "first_correct_n": sum(r["first_ex"] for r, _ in paired),
               "first_sf_correct_to_not_sf": sum(r["first_sf_ex"] and not a["sf_ex"] for r, a in paired),
               "mean_input_tokens": mean(a["input_tokens"] for _, a in paired), "ci95_pp": intervals,
               "reused_identical_prompt_n": sum(a["reused_from"] is not None for _, a in paired)}
        for key in ("output_tokens", "output_tokens_retokenized", "preparation_seconds", "shared_planning_seconds"):
            measured = [a[key] for _, a in paired if a[key] is not None]
            out[f"mean_{key}"] = mean(measured) if measured else None
            out[f"n_{key}"] = len(measured)
        return out

    scopes = {"archived_A_missing": [r for r in rows if r["cohort"] == "archived_missing" and r["split"] == "A"],
              "archived_B_missing": [r for r in rows if r["cohort"] == "archived_missing" and r["split"] == "B"],
              "new_B_complete": [r for r in rows if r["cohort"] == "new_complete"]}
    result = {}
    arms = tuple(rows[0]["arms"])
    for name, subset in scopes.items():
        if not subset:
            continue
        result[name] = {}
        for model in (*MODELS, "pooled"):
            data = [r for r in subset if model == "pooled" or r["model_key"] == model]
            counts = Counter(f'{r["arms"]["always_patch"]["ex"]}{r["arms"]["expand"]["ex"]}' for r in data)
            result[name][model] = {"questions": len({r["question_id"] for r in data}),
                                   "databases": len({r["db_id"] for r in data}),
                                   "baseline_ex": sum(r["first_ex"] for r in data),
                                   "baseline_sf_ex": sum(r["first_sf_ex"] for r in data),
                                   "original_patch_vs_expand": counts,
                                   "arms": {arm: only(data, arm) for arm in arms}}
    write_json(run_dir / "results/summary.json", result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("prepare", "generate", "score"))
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--frozen-cohort", type=Path,
                        help="Separate fresh holdout of reference-column-complete B questions")
    parser.add_argument("--db-root", type=Path)
    parser.add_argument("--tokenizer")
    parser.add_argument("--model-key", choices=MODELS)
    parser.add_argument("--model")
    parser.add_argument("--gpu-memory-utilization", type=float, default=.45)
    parser.add_argument("--num-cpus", type=int, default=16)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    globals()[args.stage](args)


if __name__ == "__main__":
    main()
