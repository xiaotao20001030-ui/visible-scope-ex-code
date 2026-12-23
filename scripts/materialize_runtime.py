#!/usr/bin/env python3
"""Build a runnable copy of the archived server layout without editing the archive.

The paper artifact deliberately preserves the original scripts byte-for-byte.
Those scripts used historical directory names and a few absolute server paths.
This utility copies them into a new, empty runtime directory, restores the old
layout, links separately licensed databases/model weights, and patches only the
runtime copies.  It never changes the master artifact or the external assets.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path


PACKAGE = Path(__file__).resolve().parents[1]
OLD_STORAGE_ROOT = "/root/fsas/home/xiaotao/xiaotao"
OLD_BIRD_DB_ROOT = "/dev/shm/minidev/dev_databases"

EXPERIMENT_LAYOUT = {
    "01_BIRD_Core_Dose_GRAST": "schema_analysis_20261105",
    "02_Hard_Distractor": "hard_distractor_20261108",
    "03_Missing_Column_Audit": "missing_column_audit_20261109",
    "04_E3_Unified_Rerun": "e3_rerun_20261107",
    "05_Multiseed_and_Llama_Replication": "reviewer_followup_20261110",
}


def existing_dir(value: str) -> Path:
    path = Path(value).expanduser().resolve()
    if not path.is_dir():
        raise argparse.ArgumentTypeError(f"directory does not exist: {path}")
    return path


def copy_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def link_directory(source: Path, destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.symlink_to(source.resolve(), target_is_directory=True)


def require_empty_output(path: Path) -> Path:
    path = path.expanduser().resolve()
    if path.exists():
        if path.is_symlink() or not path.is_dir() or any(path.iterdir()):
            raise SystemExit(f"--output must be absent or an empty directory: {path}")
    else:
        path.mkdir(parents=True)
    return path


def patch_runtime_text(runtime_root: Path, replacements: dict[str, str]) -> list[dict]:
    report = []
    paths = sorted({
        path
        for pattern in ("*.py", "*.sh")
        for path in runtime_root.rglob(pattern)
    })
    for path in paths:
        if any(part in {"vendor", "python_deps"} for part in path.parts):
            continue
        original = path.read_text(encoding="utf-8")
        updated = original
        counts = {}
        for before, after in replacements.items():
            count = updated.count(before)
            if count:
                updated = updated.replace(before, after)
                counts[before] = count
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            report.append({"path": str(path.relative_to(runtime_root)), "replacements": counts})
    return report


def remove_saved_outputs(bird_run: Path) -> list[str]:
    candidates = [
        bird_run / "schema_analysis_20261105/predictions",
        bird_run / "schema_analysis_20261105/results",
        bird_run / "schema_analysis_20261105/selected_k.json",
        bird_run / "schema_analysis_20261105/pruning/results",
        bird_run / "schema_analysis_20261105/pruning/selected_policy.json",
        bird_run / "schema_analysis_20261105/spider_replication_20261106/predictions",
        bird_run / "schema_analysis_20261105/spider_replication_20261106/results",
        bird_run / "schema_analysis_20261105/spider_replication_20261106/gold_self.json",
        bird_run / "schema_analysis_20261105/spider_replication_20261106/summary.json",
        bird_run / "schema_analysis_20261105/spider_replication_20261106/dose_curve_official.png",
        bird_run / "schema_analysis_20261105/spider_replication_20261106/dose_curve_official.pdf",
        bird_run / "hard_distractor_20261108/predictions",
        bird_run / "hard_distractor_20261108/results",
        bird_run / "hard_distractor_20261108/leakage_cases.json",
        bird_run / "hard_distractor_20261108/leakage_summary.json",
        bird_run / "hard_distractor_20261108/cases.md",
        bird_run / "missing_column_audit_20261109/predictions",
        bird_run / "missing_column_audit_20261109/results",
        bird_run / "e3_rerun_20261107/predictions",
        bird_run / "e3_rerun_20261107/results",
        bird_run / "e3_rerun_20261107/e3_v2_summary.json",
        bird_run / "reviewer_followup_20261110/predictions",
        bird_run / "reviewer_followup_20261110/results",
        bird_run / "reviewer_followup_20261110/selected_k.json",
    ]
    candidates.extend(
        sorted((bird_run / "schema_analysis_20261105/pruning").glob("predictions_*.jsonl"))
    )
    for pattern in ("*.log", "*.exit", "COMPLETE", "ORDER_COMPLETE*"):
        candidates.extend(sorted(bird_run.rglob(pattern)))
    removed = []
    for path in candidates:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
            removed.append(str(path.relative_to(bird_run)))
        elif path.is_file() or path.is_symlink():
            path.unlink()
            removed.append(str(path.relative_to(bird_run)))
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="new or empty directory that will contain the historical runtime layout")
    parser.add_argument("--bird-db-root", type=existing_dir, required=True)
    parser.add_argument("--spider-root", type=existing_dir, required=True,
                        help="Spider root containing a database/ directory")
    parser.add_argument("--qwen3-model", type=existing_dir, required=True)
    parser.add_argument("--qwen-coder-model", type=existing_dir, required=True)
    parser.add_argument("--llama-model", type=existing_dir, required=True)
    parser.add_argument("--fresh", action="store_true",
                        help="remove saved predictions/results from the newly created copy")
    args = parser.parse_args()

    if not (args.spider_root / "database").is_dir():
        raise SystemExit(f"Spider database directory is missing: {args.spider_root / 'database'}")
    output_candidate = args.output.expanduser().resolve()
    if output_candidate == PACKAGE or PACKAGE in output_candidate.parents:
        raise SystemExit("--output must be outside the archival package")
    for external in (
        args.bird_db_root,
        args.spider_root,
        args.qwen3_model,
        args.qwen_coder_model,
        args.llama_model,
    ):
        if output_candidate == external or external in output_candidate.parents:
            raise SystemExit(f"--output must not be inside an external asset: {external}")
    output = require_empty_output(args.output)
    bird_run = output / "BIRD_MINIDEV_VALIDATION_20261025"
    mini = output / "MINIDEV"
    bird_run.mkdir(parents=True)
    mini.mkdir(parents=True)

    for current_name, historical_name in EXPERIMENT_LAYOUT.items():
        shutil.copytree(
            PACKAGE / "experiments" / current_name,
            bird_run / historical_name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )

    copy_file(PACKAGE / "data/bird_metadata/dev_1534_20251106.json",
              mini / "dev_1534_20251106.json")
    copy_file(PACKAGE / "data/bird_metadata/dev_tables.json", mini / "dev_tables.json")
    copy_file(PACKAGE / "third_party/generation/generate_predictions.py",
              mini / "model_eval/generate_predictions.py")

    modules = mini / "modules"
    modules.mkdir()
    model_links = {
        "Qwen3-0.6B": args.qwen3_model,
        "Qwen2.5-Coder-1.5B-Instruct": args.qwen_coder_model,
        "Llama-3.2-3B-Instruct": args.llama_model,
    }
    for name, source in model_links.items():
        link_directory(source, modules / name)
    link_directory(args.bird_db_root, mini / "dev_databases")

    model_matrix = [
        {"key": "qwen3_0_6b", "provider": "transformers",
         "model": str(modules / "Qwen3-0.6B"), "role": "small"},
        {"key": "qwen2_5_coder_1_5b", "provider": "transformers",
         "model": str(modules / "Qwen2.5-Coder-1.5B-Instruct"), "role": "small"},
    ]
    matrix_text = json.dumps(model_matrix, ensure_ascii=False, indent=2) + "\n"
    for name in ("model_matrix.json", "model_matrix_20261030.json"):
        (mini / "model_eval" / name).write_text(matrix_text, encoding="utf-8")

    copy_file(PACKAGE / "third_party/generation/p3_generate_predictions.py",
              bird_run / "grast_e38_20261103/scripts/p3_generate_predictions.py")
    copy_file(PACKAGE / "data/frozen_inputs/grast_rankings_runA.jsonl",
              bird_run / "grast_e38_20261103/rankings/runA.jsonl")
    copy_file(PACKAGE / "data/frozen_inputs/e3_dev_variants.jsonl",
              bird_run / "e3_selector_20261103/dev_eval/dev_variants.jsonl")
    copy_file(PACKAGE / "data/frozen_inputs/bird_dev_samples_graph.pkl",
              output / "grast-sql-main/data/bird_dev_samples_graph.pkl")
    copy_file(PACKAGE / "third_party/bird_evaluator/evaluation.py",
              bird_run / "official_eval_20261103/src/evaluation.py")

    spider = output / "spider"
    spider.mkdir()
    for name in ("dev.json", "tables.json", "dev_gold.sql"):
        copy_file(PACKAGE / "data/spider_metadata" / name, spider / name)
    link_directory(args.spider_root / "database", spider / "database")

    compatibility = (
        bird_run / "teacher_followup_20261109/server_results/e3_rerun_20261107"
    )
    compatibility.mkdir(parents=True)
    (compatibility / "e3_v2_summary.json").symlink_to(
        bird_run / "e3_rerun_20261107/e3_v2_summary.json"
    )

    replacements = {
        OLD_STORAGE_ROOT: str(output),
        OLD_BIRD_DB_ROOT: str(mini / "dev_databases"),
    }
    patch_report = patch_runtime_text(output, replacements)
    removed = remove_saved_outputs(bird_run) if args.fresh else []

    report = {
        "package": str(PACKAGE),
        "runtime_root": str(output),
        "fresh": args.fresh,
        "historical_experiment_root": str(bird_run),
        "linked_assets": {
            "bird_databases": str(args.bird_db_root),
            "spider_databases": str(args.spider_root / "database"),
            "qwen3_0_6b": str(args.qwen3_model),
            "qwen2_5_coder_1_5b": str(args.qwen_coder_model),
            "llama3_2_3b": str(args.llama_model),
        },
        "patched_text_files": patch_report,
        "removed_saved_outputs": removed,
    }
    (output / "RUNTIME_MATERIALIZATION.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "README_RUNTIME.txt").write_text(
        "This directory is a generated working copy. The archival package was not modified.\n"
        f"Experiment root: {bird_run}\n"
        "See the package docs/FULL_REPRODUCTION.md for the command order.\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": "OK",
        "runtime_root": str(output),
        "patched_text_files": len(patch_report),
        "fresh_outputs_removed": len(removed),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
