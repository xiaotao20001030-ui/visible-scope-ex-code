#!/usr/bin/env python3
"""Summarize the paired repair results by signals available before regeneration."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

from followup import MODELS, index
from rescore_saved import visible_columns
from common import lexical_score, read_jsonl, words, write_json
from score_and_report import cluster_ci


def trigger(question, variant, columns):
    plan = variant.get("controller", variant)
    reasons = plan["candidate_reasons"]
    visible = {column.casefold() for column in columns}
    hidden = [c for c in variant["first_sql_audit"]["physical_reads"] if c.casefold() not in visible]
    resolved = [c for c, reason in reasons.items() if reason == "sqlite_missing_column_error"]
    question_context = question["question"] + "\n" + question["evidence"]
    question_words = words(question_context)
    lexical = []
    for column, reason in reasons.items():
        if reason != "lexical_evidence":
            continue
        bare = column.split(".", 1)[1]
        # Remove the table-name bonus to distinguish column overlap from rank alone.
        lexical.append({
            "column": column,
            "question_column_score": lexical_score(question_context, "." + bare),
            "sql_column_score": lexical_score(question["first_sql"], "." + bare),
            "question_matching_words": sorted(question_words & words(bare)),
        })
    if hidden:
        category = "hidden_read"
    elif resolved:
        category = "resolved_error"
    elif any(c["question_column_score"] or c["sql_column_score"] for c in lexical):
        category = "lexical_only"
    else:
        category = "no_column_signal"
    return {
        "category": category, "hidden_reads": hidden, "uniquely_resolved_columns": resolved,
        "lexical_candidates": lexical, "first_compile_ok": variant["first_sql_audit"]["compile_ok"],
        "first_probe_ok": variant["database_feedback"]["execution_ok"],
        "first_probe_error": variant["database_feedback"]["error"],
    }


def paired(rows, baseline, metric):
    more, fewer = [], []
    for row in rows:
        original = row["arms"]["always_patch"][metric]
        control = row["arms"][baseline][metric]
        if original != control:
            (more if original else fewer).append([row["model_key"], row["question_id"]])
    return {"only_patch": more, "only_control": fewer, "net": len(more) - len(fewer)}


def metrics(rows):
    patch = [r["arms"]["always_patch"] for r in rows]
    retry = [r["arms"]["retry"] for r in rows]
    return {
        "n": len(rows),
        "patch_ex": sum(a["ex"] for a in patch), "retry_ex": sum(a["ex"] for a in retry),
        "patch_sf_ex": sum(a["sf_ex"] for a in patch), "retry_sf_ex": sum(a["sf_ex"] for a in retry),
        "vs_retry_ex": paired(rows, "retry", "ex"), "vs_retry_sf_ex": paired(rows, "retry", "sf_ex"),
        "vs_expand_ex": paired(rows, "expand", "ex"),
        "rescued_from_first": sum(not r["first_ex"] and a["ex"] for r, a in zip(rows, patch)),
        "harmed_from_first": sum(r["first_ex"] and not a["ex"] for r, a in zip(rows, patch)),
        "resolved_hidden_from_first": sum(
            r["first_ex"] and bool(r["first_hidden"]) and a["sf_ex"] for r, a in zip(rows, patch)
        ),
        "mean_patch_input": mean(a["input_tokens"] for a in patch) if rows else None,
        "mean_retry_input": mean(a["input_tokens"] for a in retry) if rows else None,
    }


def scope(row):
    return f"{row['cohort']}:{row['split']}"


def analyze(args):
    rows = read_jsonl(args.scored / "results/per_question.jsonl")
    baseline, variants = visible_columns(args.run_dir, rows)
    groups = defaultdict(list)
    selected_cases = defaultdict(list)
    by_question = []
    for row in rows:
        qid, model = row["question_id"], row["model_key"]
        patch = row["arms"]["always_patch"]
        signal = trigger(row, variants[model][qid, "always_patch"], baseline[qid]["schema_columns"])
        read = {c.casefold() for c in patch["physical_reads"]}
        used_added = [c for c in patch["added"] if c.casefold() in read]
        row.update(trigger=signal, patch_used_added_columns=used_added)
        groups[scope(row)].append(row)
        by_question.append(dict(model_key=model, question_id=qid, cohort=row["cohort"],
                                split=row["split"], trigger=signal, patch_used_added_columns=used_added))
        if row["first_ex"] and not patch["ex"]:
            selected_cases[f"{scope(row)}:harmed"].append(row)
        if not row["first_ex"] and patch["ex"]:
            selected_cases[f"{scope(row)}:rescued"].append(row)
        if row["first_ex"] and row["first_hidden"] and patch["sf_ex"]:
            selected_cases[f"{scope(row)}:now_visible"].append(row)
        if any(patch[metric] != row["arms"][a][metric]
               for metric in ("ex", "sf_ex") for a in ("retry", "expand")):
            selected_cases[f"{scope(row)}:paired_disagreement"].append(row)

    results = {}
    for label, group in groups.items():
        for model in ("pooled", *MODELS):
            subset = [r for r in group if model == "pooled" or r["model_key"] == model]
            if not subset:
                continue
            cells = {
                category: metrics([r for r in subset if r["trigger"]["category"] == category])
                for category in ("hidden_read", "resolved_error", "lexical_only", "no_column_signal")
            }
            overall = metrics(subset)
            for control in ("retry", "expand"):
                for metric in ("ex", "sf_ex"):
                    comparisons = [{
                        "db_id": r["db_id"], "arm_correct": r["arms"]["always_patch"][metric],
                        "baseline_correct": r["arms"][control][metric],
                    } for r in subset]
                    overall[f"ci95_pp_vs_{control}_{metric}"] = cluster_ci(
                        comparisons, 5000, f"trigger_analysis:{label}:{control}:{metric}"
                    )
            results.setdefault(label, {})[model] = {"overall": overall, "triggers": cells}
    write_json(args.scored / "trigger_summary.json", results)
    write_json(args.scored / "trigger_cases.json", dict(selected_cases))
    write_json(args.scored / "trigger_signals.json", by_question)
    for label, group in results.items():
        overall = group["pooled"]["overall"]
        print(label, {name: v["n"] for name, v in group["pooled"]["triggers"].items()},
              "EX versus retry", overall["vs_retry_ex"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--scored", type=Path, required=True)
    analyze(parser.parse_args())
