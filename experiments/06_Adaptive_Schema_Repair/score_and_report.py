#!/usr/bin/env python3
"""Official scoring, A-only gate selection, B-only report, and schema-faithful audit."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from common import (
    database_path, load_catalog, open_read_only, read_jsonl, safe_explain,
    write_json, write_jsonl,
)
from prepare_variants import FAMILIES, MODELS, THRESHOLD_GRID


def parse_args():
    run = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, default=run.parents[1])
    parser.add_argument("--run-dir", type=Path, default=run)
    parser.add_argument("--db-root", type=Path, required=True)
    parser.add_argument("--num-cpus", type=int, default=16)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--bootstrap", type=int, default=5000)
    return parser.parse_args()


def sanitize(sql: str) -> str:
    return (sql or "").replace("\n", " ").replace("\t", " ").replace("\r", " ")


def prepare_evaluator(source: Path, output: Path) -> None:
    text = source.read_text(encoding="utf-8")
    connect = "    conn = sqlite3.connect(db_path)"
    marker = "    exec_result = sort_results(exec_result)"
    if text.count(connect) != 1 or text.count(marker) != 1:
        raise RuntimeError("Vendored evaluator no longer matches the audited adapter")
    text = text.replace(
        connect,
        "    from pathlib import Path\n"
        "    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=ro', uri=True)\n"
        "    conn.execute('PRAGMA query_only=ON')",
        1,
    )
    text = text.replace(
        marker,
        marker + "\n    with open(__import__('os').environ['EXEC_OUT'], 'w') as stream:"
        "\n        json.dump(exec_result, stream)",
        1,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")


def official_score(args, evaluator: Path, dev_by_index: dict[int, dict], population: list[dict],
                   model: str, family: str, predictions: dict[str, dict]) -> dict[str, int]:
    case = args.run_dir / f"results/official/{model}/{family}"
    result_path = case / "scores.json"
    ordered = sorted(population, key=lambda row: row["question_index"])
    if not result_path.exists():
        case.mkdir(parents=True, exist_ok=True)
        subset = [dev_by_index[row["question_index"]] for row in ordered]
        predicted = {}
        gold_lines = []
        for local_index, row in enumerate(ordered):
            qid = row["question_id"]
            pred = predictions[qid]
            predicted[str(local_index)] = (
                sanitize(pred["predicted_sql"]) + "\t----- bird -----\t" + row["db_id"]
            )
            gold_lines.append(sanitize(subset[local_index]["SQL"]) + "\t" + row["db_id"] + "\n")
        write_json(case / "predict_dev.json", predicted)
        write_json(case / "dev.json", subset)
        (case / "dev_gold.sql").write_text("".join(gold_lines), encoding="utf-8")
        temporary = case / "scores.tmp"
        command = [
            sys.executable, str(evaluator),
            "--predicted_sql_path", str(case) + "/",
            "--ground_truth_path", str(case) + "/",
            "--data_mode", "dev",
            "--db_root_path", str(args.db_root.resolve()) + "/",
            "--num_cpus", str(args.num_cpus),
            "--meta_time_out", str(args.timeout),
            "--mode_gt", "gt", "--mode_predict", "gpt",
            "--diff_json_path", str(case / "dev.json"),
        ]
        with (case / "score.log").open("w", encoding="utf-8") as log:
            subprocess.run(command, env={**os.environ, "EXEC_OUT": str(temporary)},
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        scores = json.loads(temporary.read_text(encoding="utf-8"))
        if [row["sql_idx"] for row in scores] != list(range(len(ordered))):
            raise RuntimeError(f"Incomplete official scores for {model}/{family}")
        temporary.replace(result_path)
    scores = json.loads(result_path.read_text(encoding="utf-8"))
    return {row["question_id"]: int(score["res"]) for row, score in zip(ordered, scores)}


def audit_second_pass(args, model: str, family: str, variants: dict[str, dict],
                      predictions: dict[str, dict], official: dict[str, int]) -> dict[str, dict]:
    output = args.run_dir / f"results/visible_schema_audit/{model}/{family}/cases.jsonl"
    if output.exists():
        return {str(row["question_id"]): row for row in read_jsonl(output)}
    connections, catalogs, cases = {}, {}, []
    for qid in sorted(variants, key=int):
        variant = variants[qid]
        db_id = variant["db_id"]
        if db_id not in connections:
            connections[db_id] = open_read_only(database_path(args.db_root, db_id))
            catalogs[db_id] = load_catalog(connections[db_id])
        audit = safe_explain(connections[db_id], catalogs[db_id], predictions[qid]["predicted_sql"])
        visible = {column.casefold() for column in variant["schema_columns"]}
        hidden = [column for column in audit["physical_reads"] if column.casefold() not in visible]
        cases.append({
            "model_key": model, "family": family,
            "question_id": qid, "question_index": variant["question_index"],
            "db_id": db_id, "split": variant["split"],
            "official_correct": official[qid],
            "schema_faithful_correct": int(bool(official[qid] and audit["compile_ok"] and not hidden)),
            **audit, "hidden_physical_columns": hidden,
        })
    for connection in connections.values():
        connection.close()
    write_jsonl(output, cases)
    return {str(row["question_id"]): row for row in cases}


def quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def cluster_ci(rows: list[dict], repetitions: int, salt: str) -> list[float]:
    clusters = defaultdict(list)
    for row in rows:
        clusters[row["db_id"]].append(row["arm_correct"] - row["baseline_correct"])
    names = sorted(clusters)
    seed = int.from_bytes(hashlib.sha256(("20261118:" + salt).encode()).digest()[:8], "big")
    rng = random.Random(seed)
    draws = []
    for _ in range(repetitions):
        sampled = [rng.choice(names) for _ in names]
        values = [value for name in sampled for value in clusters[name]]
        draws.append(100 * sum(values) / len(values))
    return [quantile(draws, 0.025), quantile(draws, 0.975)]


def metrics(rows: list[dict], repetitions: int, salt: str) -> dict:
    n = len(rows)
    base = sum(row["baseline_correct"] for row in rows)
    arm = sum(row["arm_correct"] for row in rows)
    rescues = sum(not row["baseline_correct"] and row["arm_correct"] for row in rows)
    harms = sum(row["baseline_correct"] and not row["arm_correct"] for row in rows)
    base_sf = sum(row["baseline_schema_faithful_correct"] for row in rows)
    arm_sf = sum(row["arm_schema_faithful_correct"] for row in rows)
    return {
        "n": n,
        "baseline_ex_pct": 100 * base / n,
        "arm_ex_pct": 100 * arm / n,
        "delta_ex_pp": 100 * (arm - base) / n,
        "delta_ex_cluster_bootstrap_ci95_pp": cluster_ci(rows, repetitions, salt),
        "wrong_to_right": rescues,
        "right_to_wrong": harms,
        "net_flips": rescues - harms,
        "baseline_schema_faithful_ex_pct": 100 * base_sf / n,
        "arm_schema_faithful_ex_pct": 100 * arm_sf / n,
        "delta_schema_faithful_ex_pp": 100 * (arm_sf - base_sf) / n,
        "mean_second_prompt_tokens": statistics.mean(
            row["second_prompt_tokens"] for row in rows if row["second_prompt_tokens"] is not None
        ) if any(row["second_prompt_tokens"] is not None for row in rows) else None,
        "mean_second_schema_tokens": statistics.mean(
            row["second_schema_tokens"] for row in rows if row["second_schema_tokens"] is not None
        ) if any(row["second_schema_tokens"] is not None for row in rows) else None,
        "schema_changed_pct": 100 * sum(row["schema_changed"] for row in rows) / n,
    }


def teacher_markdown(report: dict, selected: dict) -> str:
    pooled_gate = report["split_B"]["pooled"]["judge_gated"]
    pooled_always = report["split_B"]["pooled"]["always_patch"]
    lower, upper = pooled_gate["delta_ex_cluster_bootstrap_ci95_pp"]
    lines = [
        "# 老师这轮实验报告",
        "",
        f"- A 组选出的共享门控阈值：`{selected['selected_threshold']}`。",
        "- B 组全程未用于提示词、规则或阈值调整。",
        "- 普通 EX 与可见 schema 约束下的 schema-faithful EX 分开报告。",
        "- 以下所有数据仅针对 125 道 B 组真实检索漏列题。",
        "",
        "| 模型 | 方法 | EX | ΔEX (pp) | 救回 | 伤害 | 净翻转 | SF-EX |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for scope in (*MODELS, "pooled"):
        for arm in ("retry", "expand", "always_patch", "judge_gated"):
            row = report["split_B"][scope][arm]
            lines.append(
                f"| {scope} | {arm} | {row['arm_ex_pct']:.2f} | {row['delta_ex_pp']:+.2f} | "
                f"{row['wrong_to_right']} | {row['right_to_wrong']} | {row['net_flips']:+d} | "
                f"{row['arm_schema_faithful_ex_pct']:.2f} |"
            )
    lines.extend([
        "",
        "## 冻结结论",
        "",
        f"门控修补在 B 组合并模型上的 ΔEX 为 {pooled_gate['delta_ex_pp']:+.2f} pp，"
        f"数据库分组 Bootstrap 95% CI 为 "
        f"[{lower:+.2f}, {upper:+.2f}] pp；"
        f"救回 {pooled_gate['wrong_to_right']} 个，伤害 {pooled_gate['right_to_wrong']} 个，"
        f"净翻转 {pooled_gate['net_flips']:+d}。",
        f"不加门控的始终修补对照为 {pooled_always['delta_ex_pp']:+.2f} pp，"
        f"救回 {pooled_always['wrong_to_right']} 个、伤害 {pooled_always['right_to_wrong']} 个。"
        "因此当前门控没有超过“统一修补”对照，不能把判断器写成已证明的方法优势。",
        "",
        ("置信区间下界仍到 0，且 0.6B 模型没有 EX 收益，所以本轮还没达到预注册的“稳定净收益后再扩大”标准。"
         if lower <= 0 else
         "置信区间下界大于 0，可按预注册协议扩大到全量题。"),
        "不应再根据 B 组调门控阈值；后续若改判断器，必须重新划分开发集和新的未见验证集。",
        "",
    ])
    return "\n".join(lines)


def main():
    args = parse_args()
    package = args.package_root.resolve()
    dev = json.loads((package / "data/bird_metadata/dev_1534_20251106.json").read_text(encoding="utf-8"))
    dev_by_index = {index: row for index, row in enumerate(dev)}
    population = read_jsonl(args.run_dir / "inputs/pilot_population.jsonl")
    population_by_qid = {row["question_id"]: row for row in population}

    evaluator = args.run_dir / "results/evaluation_dump.py"
    prepare_evaluator(package / "third_party/bird_evaluator/evaluation.py", evaluator)
    variants, predictions, official, audits, baseline, baseline_audit = {}, {}, {}, {}, {}, {}
    for model in MODELS:
        model_variants = read_jsonl(args.run_dir / f"variants/{model}.jsonl")
        variants[model] = {
            family: {row["question_id"]: row for row in model_variants if row["family"] == family}
            for family in FAMILIES
        }
        model_predictions = read_jsonl(args.run_dir / f"predictions/{model}.jsonl")
        predictions[model] = {
            family: {row["question_id"]: row for row in model_predictions if row["family"] == family}
            for family in FAMILIES
        }
        official[model], audits[model] = {}, {}
        for family in FAMILIES:
            official[model][family] = official_score(
                args, evaluator, dev_by_index, population, model, family, predictions[model][family]
            )
            audits[model][family] = audit_second_pass(
                args, model, family, variants[model][family], predictions[model][family],
                official[model][family]
            )
        baseline_scores = json.loads((
            package / f"experiments/04_E3_Unified_Rerun/results/official/e3_v2/{model}/grast256/scores.json"
        ).read_text(encoding="utf-8"))
        baseline[model] = {
            qid: int(baseline_scores[row["question_index"]]["res"])
            for qid, row in population_by_qid.items()
        }
        baseline_path = args.run_dir / f"results/visible_schema_audit/{model}/grast256/cases.jsonl"
        if not baseline_path.exists():
            raise SystemExit(
                f"Missing full baseline visible-schema audit: run audit_visible_schema.py for {model}"
            )
        baseline_audit[model] = {row["question_id"]: row for row in read_jsonl(baseline_path)}

    threshold_rows = []
    for threshold in THRESHOLD_GRID:
        correct = harms = patches = total = 0
        for model in MODELS:
            controller = variants[model]["retry"]
            for qid, row in population_by_qid.items():
                if row["split"] != "A":
                    continue
                meta = controller[qid]["controller"]
                patch = meta["judge_structural"] or meta["judge_lexical_score"] >= threshold
                score = official[model]["always_patch" if patch else "retry"][qid]
                correct += score
                harms += int(bool(baseline[model][qid] and not score))
                patches += int(patch)
                total += 1
        threshold_rows.append({
            "threshold": threshold, "n": total, "correct": correct,
            "ex_pct": 100 * correct / total, "right_to_wrong": harms,
            "patches": patches, "patch_rate_pct": 100 * patches / total,
        })
    best = max(threshold_rows, key=lambda row: (
        row["correct"], -row["right_to_wrong"], -row["patches"], row["threshold"]
    ))
    selected = {
        "selected_threshold": best["threshold"],
        "selection_split": "A only",
        "selection_population": "pooled model-question pairs",
        "tie_break": ["correct desc", "right_to_wrong asc", "patches asc", "threshold desc"],
        "grid": threshold_rows,
        "split_B_inspected_for_selection": False,
    }
    write_json(args.run_dir / "results/selected_threshold.json", selected)

    per_question = []
    threshold = best["threshold"]
    for model in MODELS:
        controller = variants[model]["retry"]
        for qid, population_row in population_by_qid.items():
            meta = controller[qid]["controller"]
            gate = bool(meta["judge_structural"] or meta["judge_lexical_score"] >= threshold)
            for arm in ("retry", "expand", "always_patch", "judge_gated"):
                source_family = "always_patch" if arm == "judge_gated" and gate else (
                    "retry" if arm == "judge_gated" else arm
                )
                variant = variants[model][source_family][qid]
                prediction = predictions[model][source_family][qid]
                audit = audits[model][source_family][qid]
                per_question.append({
                    "model_key": model, "question_id": qid,
                    "question_index": population_row["question_index"],
                    "db_id": population_row["db_id"], "split": population_row["split"],
                    "arm": arm, "selected_source_family": source_family,
                    "gate_open": gate if arm == "judge_gated" else None,
                    "judge_structural": meta["judge_structural"],
                    "judge_lexical_score": meta["judge_lexical_score"],
                    "baseline_correct": baseline[model][qid],
                    "arm_correct": official[model][source_family][qid],
                    "baseline_schema_faithful_correct":
                        baseline_audit[model][qid]["schema_faithful_correct"],
                    "arm_schema_faithful_correct": audit["schema_faithful_correct"],
                    "hidden_physical_columns": audit["hidden_physical_columns"],
                    "schema_changed": bool(variant["added_columns"] or variant["removed_columns"]),
                    "added_columns": variant["added_columns"],
                    "removed_columns": variant["removed_columns"],
                    "second_schema_tokens": variant["schema_token_count"],
                    "second_prompt_tokens": prediction["prompt_token_count"],
                })
    write_jsonl(args.run_dir / "results/per_question_results.jsonl", per_question)

    report = {"selected_threshold": selected, "split_A": {}, "split_B": {}}
    for split_name, split_label in (("split_A", "A"), ("split_B", "B")):
        for scope in (*MODELS, "pooled"):
            report[split_name][scope] = {}
            for arm in ("retry", "expand", "always_patch", "judge_gated"):
                rows = [row for row in per_question if row["split"] == split_label and row["arm"] == arm
                        and (scope == "pooled" or row["model_key"] == scope)]
                report[split_name][scope][arm] = metrics(
                    rows, args.bootstrap, f"{split_name}:{scope}:{arm}"
                )
    write_json(args.run_dir / "results/final_report.json", report)
    markdown = teacher_markdown(report, selected)
    (args.run_dir / "results/TEACHER_REPORT_CN.md").write_text(markdown, encoding="utf-8")
    print(markdown)


if __name__ == "__main__":
    main()

