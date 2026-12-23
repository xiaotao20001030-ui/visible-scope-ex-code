#!/usr/bin/env python3
"""Independent, read-only audit of the archived experiment code and data.

This script intentionally does not import the experiment analysis modules.  It
reconstructs the invariants and headline summaries from the frozen JSON/JSONL
artifacts so that a shared implementation bug is less likely to pass silently.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import re
import statistics
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments"
CORE = EXP / "01_BIRD_Core_Dose_GRAST"
HARD = EXP / "02_Hard_Distractor"
MISS = EXP / "03_Missing_Column_Audit"
E3 = EXP / "04_E3_Unified_Rerun"
FOLLOW = EXP / "05_Multiseed_and_Llama_Replication"
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
KS = (8, 16, 24, 32, 48, 64)


class Audit:
    def __init__(self) -> None:
        self.checks = 0
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []
        self.metrics: dict[str, Any] = {}

    def check(self, condition: bool, code: str, detail: str) -> None:
        self.checks += 1
        if not condition:
            self.errors.append({"code": code, "detail": detail})

    def warn(self, condition: bool, code: str, detail: str) -> None:
        if not condition:
            self.warnings.append({"code": code, "detail": detail})

    def equal(self, actual: Any, expected: Any, code: str, detail: str) -> None:
        self.check(actual == expected, code, f"{detail}: expected={expected!r}, actual={actual!r}")

    def close(self, actual: float, expected: float, code: str, detail: str, tol: float = 1e-9) -> None:
        self.check(
            math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=tol),
            code,
            f"{detail}: expected={expected!r}, actual={actual!r}",
        )


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise TypeError(f"{path}:{line_number} is not a JSON object")
            rows.append(value)
    return rows


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def finite(value: Any) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(finite(v) for v in value.values())
    if isinstance(value, list):
        return all(finite(v) for v in value)
    return True


def comparison(base: list[int], arm: list[int], seed: int, samples: int = 2000) -> dict:
    base_array = np.asarray(base, dtype=int)
    arm_array = np.asarray(arm, dtype=int)
    diff = arm_array - base_array
    boot = np.random.default_rng(seed).choice(diff, size=(samples, len(diff)), replace=True).mean(axis=1)
    return {
        "n": len(diff),
        "base_ex_pct": 100 * float(base_array.mean()),
        "ex_pct": 100 * float(arm_array.mean()),
        "wins": int((diff > 0).sum()),
        "losses": int((diff < 0).sum()),
        "flips": int((diff != 0).sum()),
        "delta_pp": 100 * float(diff.mean()),
        "delta_ci95_pp": (100 * np.quantile(boot, [0.025, 0.975])).tolist(),
    }


def check_comparison(audit: Audit, actual: dict, expected: dict, code: str, label: str, ci_key: str = "delta_ci95_pp") -> None:
    for key in ("n", "wins", "losses", "flips"):
        if key in actual:
            audit.equal(actual[key], expected[key], code, f"{label}.{key}")
    for key in ("base_ex_pct", "ex_pct", "delta_pp"):
        if key in actual:
            audit.close(actual[key], expected[key], code, f"{label}.{key}")
    for index in range(2):
        audit.close(actual[ci_key][index], expected[ci_key][index], code, f"{label}.{ci_key}[{index}]")


def group_variants(rows: list[dict]) -> dict[str, dict[str, dict]]:
    grouped: dict[str, dict[str, dict]] = defaultdict(dict)
    for row in rows:
        family = row["perturbation"]["family"]
        qid = str(row["question_id"])
        if qid in grouped[family]:
            raise ValueError(f"duplicate family/question: {family}/{qid}")
        grouped[family][qid] = row
    return dict(grouped)


def check_prediction_join(audit: Audit, variants: list[dict], predictions: list[dict], label: str) -> dict[str, int]:
    by_variant = {row["variant_id"]: row for row in variants}
    by_prediction = {row["variant_id"]: row for row in predictions}
    audit.equal(len(by_variant), len(variants), "DUPLICATE_VARIANT", f"{label} variants")
    audit.equal(len(by_prediction), len(predictions), "DUPLICATE_PREDICTION", f"{label} predictions")
    audit.equal(set(by_prediction), set(by_variant), "PREDICTION_COVERAGE", label)
    empty = 0
    for variant_id in set(by_prediction) & set(by_variant):
        variant = by_variant[variant_id]
        pred = by_prediction[variant_id]
        audit.equal(str(pred["question_id"]), str(variant["question_id"]), "PREDICTION_METADATA", f"{label}/{variant_id}/qid")
        audit.equal(pred["db_id"], variant["db_id"], "PREDICTION_METADATA", f"{label}/{variant_id}/db")
        if "family" in pred:
            audit.equal(pred["family"], variant["perturbation"]["family"], "PREDICTION_METADATA", f"{label}/{variant_id}/family")
        sql = pred.get("predicted_sql")
        empty += int(not sql or not str(sql).strip())
        audit.check("----- bird -----" not in (sql or ""), "SQL_SEPARATOR_LEAK", f"{label}/{variant_id}")
    return {"predictions": len(predictions), "empty_sql": empty}


def audit_code(audit: Audit) -> None:
    first_party = []
    hardcoded = []
    syntax_errors = []
    code_roots = (EXP, ROOT / "scripts", ROOT / "audit_20261112", ROOT / "paper")
    paths = sorted({path for code_root in code_roots for path in code_root.rglob("*.py")})
    for path in paths:
        if "vendor" in path.parts or path.name in {"evaluation.py", "evaluation_readonly.py", "process_sql.py", "evaluation_dump.py"}:
            continue
        first_party.append(path)
        text = path.read_text(encoding="utf-8")
        try:
            ast.parse(text, filename=str(path))
        except SyntaxError as exc:
            syntax_errors.append(f"{path.relative_to(ROOT)}:{exc.lineno}: {exc.msg}")
        for line_number, line in enumerate(text.splitlines(), 1):
            if "/root/fsas/home/xiaotao" in line or "/Users/xiaotao" in line or "/dev/shm/minidev" in line:
                hardcoded.append(f"{path.relative_to(ROOT)}:{line_number}")
    audit.equal(syntax_errors, [], "PYTHON_SYNTAX", "first-party source")
    audit.metrics["first_party_python_files"] = len(first_party)
    audit.metrics["hardcoded_path_locations"] = hardcoded

    requirements = (ROOT / "environment/requirements-lock.txt").read_text(encoding="utf-8").lower()
    audit.warn("sqlglot==" in requirements, "MISSING_LOCKED_DEPENDENCY", "sqlglot is imported by audit scripts but absent from requirements-lock.txt")

    # Absolute paths are preserved as experimental evidence.  Portability is
    # supplied by a separately tested runtime materializer, not by mutating the
    # hash-frozen source files.
    materializer = ROOT / "scripts/materialize_runtime.py"
    audit.check(materializer.is_file(), "RUNTIME_MATERIALIZER_MISSING", str(materializer))
    materializer_text = materializer.read_text(encoding="utf-8") if materializer.is_file() else ""
    for historical_name in (
        "schema_analysis_20261105",
        "hard_distractor_20261108",
        "missing_column_audit_20261109",
        "e3_rerun_20261107",
        "reviewer_followup_20261110",
    ):
        audit.check(historical_name in materializer_text, "RUNTIME_LAYOUT_INCOMPLETE", historical_name)
    audit.check("OLD_STORAGE_ROOT" in materializer_text and "OLD_BIRD_DB_ROOT" in materializer_text,
                "RUNTIME_PATH_PATCH_INCOMPLETE", "historical absolute paths")

    server_snapshots = {
        ROOT / "configs/model_matrix_server_snapshot.json":
            "c6f30377769588009002c7712b7d61644dcdcd5a32e4a0f060c0863df6ea63d0",
        ROOT / "third_party/generation/generate_predictions.py":
            "3d15b8a7cd96aea6fbe4a239b06ffdc69b06f1b03b2b1b2f5733d7f933ea21b1",
        ROOT / "third_party/generation/p3_generate_predictions.py":
            "6dd16a33037bc772245d7f3e9c43050e397ad8e0c2c736950b8e9dfd22ec3ab2",
        ROOT / "third_party/bird_evaluator/evaluation.py":
            "2f591e559dc2d97e5b35d5b656e80b0c2edf968f0bb5a78ddfd1d88b4bbbc472",
    }
    for snapshot, expected_hash in server_snapshots.items():
        audit.check(snapshot.is_file(), "SERVER_SNAPSHOT_MISSING", str(snapshot))
        if snapshot.is_file():
            audit.equal(
                sha256(snapshot), expected_hash, "SERVER_SNAPSHOT_HASH_MISMATCH",
                str(snapshot.relative_to(ROOT)),
            )

    paper_requirements = ROOT / "paper/requirements.txt"
    audit.check(paper_requirements.is_file(), "PAPER_REQUIREMENTS_MISSING", str(paper_requirements))
    if paper_requirements.is_file():
        paper_lock = paper_requirements.read_text(encoding="utf-8").lower()
        audit.check("python-docx==" in paper_lock, "PAPER_DEPENDENCY_MISSING", "python-docx")
    for paper_asset in (
        ROOT / "paper/build_schema_analysis_paper.py",
        CORE / "results/dose_curve.png",
        HARD / "results/hard_curve.png",
        CORE / "spider_replication_20261106/dose_curve_official.png",
    ):
        audit.check(paper_asset.is_file(), "PAPER_BUILD_ASSET_MISSING", str(paper_asset.relative_to(ROOT)))

    manuscript = ROOT / "paper/中文CCFB严格正文稿_预算约束下小模型Text_to_SQL模式选择_20261111.docx"
    audit.check(manuscript.is_file(), "MANUSCRIPT_MISSING", str(manuscript.relative_to(ROOT)))
    if manuscript.is_file():
        with zipfile.ZipFile(manuscript) as archive:
            document_xml = archive.read("word/document.xml")
        citation_targets = set(re.findall(rb"HYPERLINK[^<]{0,160}ref_([0-9]+)", document_xml))
        reference_bookmarks = set(re.findall(rb'w:name="ref_([0-9]+)"', document_xml))
        audit.check(bool(citation_targets), "CITATION_LINKS_MISSING", "DOCX internal hyperlinks")
        audit.equal(citation_targets, reference_bookmarks, "CITATION_TARGET_MISMATCH", "DOCX citations/bookmarks")


def audit_frozen_hashes(audit: Audit) -> None:
    frozen = load(CORE / "frozen.json")["inputs_and_variants_sha256"]
    mapping = {
        "dev_1534_20251106.json": ROOT / "data/bird_metadata/dev_1534_20251106.json",
        "bird_dev_samples_graph.pkl": ROOT / "data/frozen_inputs/bird_dev_samples_graph.pkl",
        "runA.jsonl": ROOT / "data/frozen_inputs/grast_rankings_runA.jsonl",
        "dev_variants.jsonl": ROOT / "data/frozen_inputs/e3_dev_variants.jsonl",
        "PROTOCOL.md": CORE / "PROTOCOL.md",
        "prepare.py": CORE / "prepare.py",
        "noise.jsonl": CORE / "noise.jsonl",
        "dose.jsonl": CORE / "dose.jsonl",
        "k_candidates.jsonl": CORE / "k_candidates.jsonl",
        "split_and_labels.json": CORE / "split_and_labels.json",
    }
    for original, expected_hash in frozen.items():
        name = Path(original).name
        current = mapping[name]
        audit.check(current.is_file(), "FROZEN_INPUT_MISSING", str(current.relative_to(ROOT)))
        if current.is_file():
            audit.equal(sha256(current), expected_hash, "FROZEN_HASH_MISMATCH", name)

    spider_frozen = load(CORE / "spider_replication_20261106/frozen.json")["sha256"]
    spider_map = {
        "dev.json": ROOT / "data/spider_metadata/dev.json",
        "tables.json": ROOT / "data/spider_metadata/tables.json",
        "PROTOCOL.md": CORE / "spider_replication_20261106/PROTOCOL.md",
        "run.py": CORE / "spider_replication_20261106/run.py",
        "variants.jsonl": CORE / "spider_replication_20261106/variants.jsonl",
        "labels.json": CORE / "spider_replication_20261106/labels.json",
    }
    for original, expected_hash in spider_frozen.items():
        name = Path(original).name
        current = spider_map[name]
        audit.equal(sha256(current), expected_hash, "FROZEN_HASH_MISMATCH", f"Spider/{name}")


def audit_bird_core(audit: Audit) -> tuple[list[dict], dict[str, dict], dict[str, dict[str, dict]]]:
    dev = load(ROOT / "data/bird_metadata/dev_1534_20251106.json")
    labels_list = load(CORE / "split_and_labels.json")
    labels = {str(row["question_id"]): row for row in labels_list}
    audit.equal(len(dev), 1534, "BIRD_COUNT", "BIRD dev")
    audit.equal(len(labels), 1534, "BIRD_LABEL_COUNT", "split_and_labels")
    qids = [str(row["question_id"]) for row in dev]
    audit.equal(len(set(qids)), 1534, "BIRD_QID_UNIQUENESS", "BIRD dev")
    audit.equal(set(qids), set(labels), "BIRD_LABEL_COVERAGE", "BIRD dev vs labels")
    audit.equal(Counter(row["split"] for row in labels_list), Counter({"A": 767, "B": 767}), "SPLIT_COUNT", "BIRD A/B")

    strata: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for row in dev:
        strata[(row["db_id"], row["difficulty"])][labels[str(row["question_id"])]["split"]] += 1
    for key, counts in strata.items():
        audit.check(abs(counts["A"] - counts["B"]) <= 1, "STRATIFIED_SPLIT", f"{key}: {dict(counts)}")

    dose_rows = jsonl(CORE / "dose.jsonl")
    dose = group_variants(dose_rows)
    families = ("oracle", "add5", "add10", "add20", "add50", "drop1", "drop2", "drop4")
    audit.equal(set(dose), set(families), "DOSE_FAMILIES", "BIRD dose")
    for family in families:
        audit.equal(set(dose[family]), set(qids), "DOSE_COVERAGE", family)

    dev_by_qid = {str(row["question_id"]): row for row in dev}
    for qid in qids:
        gold = set(labels[qid]["gold_columns"])
        oracle = set(dose["oracle"][qid]["schema_columns"])
        audit.equal(oracle, gold, "ORACLE_COLUMNS", f"q{qid}")
        add_sets = [set(dose[f"add{n}"][qid]["schema_columns"]) for n in (5, 10, 20, 50)]
        drop_sets = [set(dose[f"drop{n}"][qid]["schema_columns"]) for n in (1, 2, 4)]
        audit.check(oracle <= add_sets[0] <= add_sets[1] <= add_sets[2] <= add_sets[3], "ADD_NESTING", f"q{qid}")
        audit.check(drop_sets[2] <= drop_sets[1] <= drop_sets[0] <= oracle, "DROP_NESTING", f"q{qid}")
        for family in families:
            row = dose[family][qid]
            columns = row["schema_columns"]
            selected = set(columns)
            audit.equal(len(columns), len(selected), "DUPLICATE_SCHEMA_COLUMN", f"{family}/q{qid}")
            audit.equal(row["db_id"], dev_by_qid[qid]["db_id"], "VARIANT_METADATA", f"{family}/q{qid}/db")
            audit.equal(row["question"], dev_by_qid[qid]["question"], "VARIANT_METADATA", f"{family}/q{qid}/question")
            audit.equal(row["split"], labels[qid]["split"], "VARIANT_METADATA", f"{family}/q{qid}/split")
            audit.equal(row["gold_hits"], len(selected & gold), "GOLD_HITS", f"{family}/q{qid}")
            audit.equal(row["distractors"], len(selected - gold), "DISTRACTOR_COUNT", f"{family}/q{qid}")
            audit.equal(row["gold_total"], len(gold), "GOLD_TOTAL", f"{family}/q{qid}")
            lines = row["schema_text"].splitlines()
            audit.equal(len(lines), len(set(lines)), "DUPLICATE_SCHEMA_LINE", f"{family}/q{qid}")
            for column in columns:
                table, name = column.split(".", 1)
                audit.check(any(line.startswith(f"table {table}; column {name};") for line in lines), "SCHEMA_TEXT_COLUMN", f"{family}/q{qid}/{column}")
        for n, selected in zip((5, 10, 20, 50), add_sets):
            row = dose[f"add{n}"][qid]
            audit.equal(row["actual"], len(selected - oracle), "ACTUAL_DOSE", f"add{n}/q{qid}")
            audit.equal(row["target"], n, "TARGET_DOSE", f"add{n}/q{qid}")
        for n, selected in zip((1, 2, 4), drop_sets):
            row = dose[f"drop{n}"][qid]
            audit.equal(row["actual"], len(oracle - selected), "ACTUAL_DOSE", f"drop{n}/q{qid}")
            audit.equal(row["target"], n, "TARGET_DOSE", f"drop{n}/q{qid}")

    prediction_metrics = {}
    for model in MODELS:
        prediction_metrics[f"dose/{model}"] = check_prediction_join(
            audit, dose_rows, jsonl(CORE / f"predictions/dose/{model}.jsonl"), f"dose/{model}"
        )
    audit.metrics["prediction_files"] = prediction_metrics

    per = load(CORE / "results/dose_per_question.json")
    summary = load(CORE / "results/dose_summary.json")
    exact = {
        "add": {qid for qid in qids if all(dose[f"add{n}"][qid]["actual"] == n for n in (5, 10, 20, 50))},
        "drop": {qid for qid in qids if all(dose[f"drop{n}"][qid]["actual"] == n for n in (1, 2, 4))},
    }
    for model in MODELS:
        audit.equal(set(per[model]), set(families), "DOSE_SCORE_FAMILIES", model)
        for family in families:
            audit.equal(set(per[model][family]), set(qids), "DOSE_SCORE_COVERAGE", f"{model}/{family}")
            values = list(per[model][family].values())
            audit.check(all(value in (0, 1) for value in values), "NONBINARY_SCORE", f"{model}/{family}")
            base = [per[model]["oracle"][qid] for qid in qids]
            arm = [per[model][family][qid] for qid in qids]
            expected = comparison(base, arm, 20261105)
            check_comparison(audit, summary[model][family], expected, "DOSE_SUMMARY", f"{model}/{family}")
            rows = [dose[family][qid] for qid in qids]
            audit.close(summary[model][family]["mean_actual"], statistics.mean(row["actual"] for row in rows), "DOSE_SUMMARY", f"{model}/{family}/mean_actual")
            audit.equal(summary[model][family]["saturated"], sum(row["actual"] < row["target"] for row in rows), "DOSE_SUMMARY", f"{model}/{family}/saturated")
            if family != "oracle":
                prefix = "add" if family.startswith("add") else "drop"
                selected = sorted(exact[prefix], key=int)
                expected_common = comparison(
                    [per[model]["oracle"][qid] for qid in selected],
                    [per[model][family][qid] for qid in selected],
                    20261105,
                )
                check_comparison(audit, summary[model][family]["common_exact"], expected_common, "DOSE_COMMON_EXACT", f"{model}/{family}")

    # The official score dumps must agree question-for-question with the saved map.
    for model in MODELS:
        for family in families:
            rows = load(CORE / f"results/official/dose/{model}/{family}/scores.json")
            observed = [int(row["res"]) for row in rows]
            expected = [per[model][family][qid] for qid in qids]
            audit.equal(observed, expected, "OFFICIAL_SCORE_JOIN", f"dose/{model}/{family}")

    # K selection and B reporting.
    k_rows = jsonl(CORE / "k_candidates.jsonl")
    k_group = group_variants(k_rows)
    for family in [f"k{k}" for k in KS]:
        audit.equal(set(k_group[family]), set(qids), "K_COVERAGE", family)
        for qid, row in k_group[family].items():
            selected = set(row["schema_columns"])
            gold = set(labels[qid]["gold_columns"])
            audit.equal(row["actual"], len(selected), "K_ACTUAL", f"{family}/q{qid}")
            audit.equal(row["gold_hits"], len(selected & gold), "K_GOLD_HITS", f"{family}/q{qid}")
            audit.equal(row["distractors"], len(selected - gold), "K_DISTRACTORS", f"{family}/q{qid}")
    k_a = load(CORE / "results/k_a_summary.json")
    selected_k = load(CORE / "selected_k.json")
    for model in MODELS:
        best = max(KS, key=lambda k: (k_a[model][f"k{k}"]["correct"], -k))
        audit.equal(selected_k[model], best, "K_SELECTION", model)
        stage_variants = [row for row in k_rows if row["split"] == "A"]
        check_prediction_join(audit, stage_variants, jsonl(CORE / f"predictions/k_a/{model}.jsonl"), f"k_a/{model}")
        b_variants = [row for row in k_rows if row["split"] == "B" and row["perturbation"]["family"] == f"k{best}"]
        check_prediction_join(audit, b_variants, jsonl(CORE / f"predictions/k_b/{model}.jsonl"), f"k_b/{model}")

    # Single-seed order perturbation.
    noise_rows = jsonl(CORE / "noise.jsonl")
    noise_group = group_variants(noise_rows)
    for qid in qids:
        base_lines = noise_group["order_base"][qid]["schema_text"].splitlines()
        arm_lines = noise_group["order_shuffle"][qid]["schema_text"].splitlines()
        audit.equal(Counter(base_lines), Counter(arm_lines), "ORDER_CONTENT_CHANGED", f"BIRD/q{qid}")
        audit.check(base_lines != arm_lines, "ORDER_NOT_CHANGED", f"BIRD/q{qid}")
    noise_per = load(CORE / "results/noise_per_question.json")
    noise_summary = load(CORE / "results/noise_summary.json")
    for model in MODELS:
        check_prediction_join(audit, noise_rows, jsonl(CORE / f"predictions/noise/{model}.jsonl"), f"noise/{model}")
        base = [noise_per[model]["order_base"][qid] for qid in qids]
        arm = [noise_per[model]["order_shuffle"][qid] for qid in qids]
        check_comparison(audit, noise_summary[model], comparison(base, arm, 20261105), "NOISE_SUMMARY", model)

    return dev, labels, dose


def audit_spider(audit: Audit) -> None:
    run = CORE / "spider_replication_20261106"
    dev = load(ROOT / "data/spider_metadata/dev.json")
    variants_rows = jsonl(run / "variants.jsonl")
    variants = group_variants(variants_rows)
    families = ("oracle", "add5", "add10", "add20", "add50", "drop1", "drop2", "drop4")
    qids = [str(i) for i in range(1034)]
    audit.equal(len(dev), 1034, "SPIDER_COUNT", "Spider dev")
    audit.equal(len({row["db_id"] for row in dev}), 20, "SPIDER_DB_COUNT", "Spider dev")
    audit.equal(set(variants), set(families), "SPIDER_FAMILIES", "Spider variants")
    for family in families:
        audit.equal(set(variants[family]), set(qids), "SPIDER_COVERAGE", family)
    for qid in qids:
        oracle = set(variants["oracle"][qid]["schema_columns"])
        adds = [set(variants[f"add{n}"][qid]["schema_columns"]) for n in (5, 10, 20, 50)]
        drops = [set(variants[f"drop{n}"][qid]["schema_columns"]) for n in (1, 2, 4)]
        audit.check(oracle <= adds[0] <= adds[1] <= adds[2] <= adds[3], "SPIDER_ADD_NESTING", qid)
        audit.check(drops[2] <= drops[1] <= drops[0] <= oracle, "SPIDER_DROP_NESTING", qid)
        for family in families:
            row = variants[family][qid]
            selected = set(row["schema_columns"])
            audit.equal(row["gold_hits"] + row["distractors"], len(selected), "SPIDER_COLUMN_ACCOUNTING", f"{family}/{qid}")
            audit.equal(row["db_id"], dev[int(qid)]["db_id"], "SPIDER_METADATA", f"{family}/{qid}")

    summary = load(run / "summary.json")
    for model in MODELS:
        check_prediction_join(audit, variants_rows, jsonl(run / f"predictions/{model}.jsonl"), f"Spider/{model}")
        scores = load(run / f"scores/{model}.json")
        base = [int(row["correct"]) for row in scores["oracle"]]
        for family in families:
            arm = [int(row["correct"]) for row in scores[family]]
            expected = comparison(base, arm, 20261106)
            check_comparison(audit, summary[model][family], expected, "SPIDER_SUMMARY", f"{model}/{family}")
        for family in families:
            official = load(run / f"official_spider/scores/{model}_{family}.json")
            audit.equal(len(official), 1034, "SPIDER_OFFICIAL_COUNT", f"{model}/{family}")
            audit.check(all(value in (0, 1) for value in official), "NONBINARY_SCORE", f"Spider official/{model}/{family}")


def audit_hard(audit: Audit, dev: list[dict], labels: dict[str, dict], dose: dict[str, dict[str, dict]]) -> None:
    rows = jsonl(HARD / "hard.jsonl")
    variants = group_variants(rows)
    families = ("hardadd5", "hardadd10", "hardadd20", "hardadd50", "lowadd5", "lowadd10", "sameadd5", "sameadd10", "sameadd20", "sameadd50")
    b_qids = [str(row["question_id"]) for row in dev if labels[str(row["question_id"])]["split"] == "B"]
    audit.equal(set(variants), set(families), "HARD_FAMILIES", "hard variants")
    for family in families:
        audit.equal(set(variants[family]), set(b_qids), "HARD_COVERAGE", family)
        for qid, row in variants[family].items():
            selected = set(row["schema_columns"])
            gold = set(labels[qid]["gold_columns"])
            audit.equal(row["actual"], len(selected - gold), "HARD_ACTUAL", f"{family}/q{qid}")
            audit.equal(row["gold_hits"], len(gold), "HARD_GOLD_PRESERVED", f"{family}/q{qid}")
    per_rows = load(HARD / "results/per_question.json")
    per: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(dict))
    for row in per_rows:
        per[row["model"]][row["family"]][str(row["question_id"])] = int(row["correct"])
    summary = load(HARD / "results/summary.json")
    core_per = load(CORE / "results/dose_per_question.json")
    for model in MODELS:
        check_prediction_join(audit, rows, jsonl(HARD / f"predictions/{model}.jsonl"), f"hard/{model}")
        base = [core_per[model]["oracle"][qid] for qid in b_qids]
        for family in families:
            audit.equal(set(per[model][family]), set(b_qids), "HARD_SCORE_COVERAGE", f"{model}/{family}")
            arm = [per[model][family][qid] for qid in b_qids]
            check_comparison(audit, summary[model][family], comparison(base, arm, 20261105), "HARD_SUMMARY", f"{model}/{family}")
            scores = load(HARD / f"results/official/hard/{model}/{family}/scores.json")
            audit.equal([int(row["res"]) for row in scores], arm, "OFFICIAL_SCORE_JOIN", f"hard/{model}/{family}")


def audit_missing(audit: Audit, dose: dict[str, dict[str, dict]]) -> None:
    selection = load(MISS / "selection.json")
    cases = load(MISS / "audit_cases.json")
    variants_rows = jsonl(MISS / "audit_variants.jsonl")
    variants = group_variants(variants_rows)
    union = [str(qid) for qid in selection["union_questions"]]
    audit.equal(len(union), 166, "MISSING_UNION_COUNT", "missing-column union")
    audit.equal(len(cases), 166, "MISSING_CASE_COUNT", "missing-column cases")
    audit.equal(set(variants), {"drop1_order1", "drop1_order2", "drop1_order3"}, "MISSING_FAMILIES", "missing-column variants")
    for family in variants:
        audit.equal(set(variants[family]), set(union), "MISSING_COVERAGE", family)
        for qid, row in variants[family].items():
            audit.equal(Counter(row["schema_text"].splitlines()), Counter(dose["drop1"][qid]["schema_text"].splitlines()), "MISSING_ORDER_CONTENT", f"{family}/q{qid}")
    summary = load(MISS / "results/summary.json")
    case_audit = load(MISS / "results/case_audit.json")
    for model in MODELS:
        check_prediction_join(audit, variants_rows, jsonl(MISS / f"predictions/{model}.jsonl"), f"missing/{model}")
        model_rows = [row for row in case_audit if row["model"] == model]
        counts = Counter(row["category"] for row in model_rows)
        audit.equal(summary[model]["n"], len(model_rows), "MISSING_SUMMARY", f"{model}/n")
        for category, count in counts.items():
            audit.equal(summary[model].get(category, 0), count, "MISSING_SUMMARY", f"{model}/{category}")
        # A parser-only "verified alternative" must at least have a correct SQL
        # explicitly recorded as not referencing the removed column.
        for row in model_rows:
            if row["category"] == "verified_alternative":
                audit.check(any(c["correct"] and c["references_removed"] is False for c in row["candidates"]), "MISSING_VERIFIED_LOGIC", f"{model}/q{row['question_id']}")


def audit_e3(audit: Audit, labels: dict[str, dict]) -> None:
    historical = [row for row in jsonl(ROOT / "data/frozen_inputs/e3_dev_variants.jsonl") if row["perturbation"]["family"] in {"grast256", "e3_256"}]
    grouped = group_variants(historical)
    qids = sorted(grouped["grast256"], key=int)
    summary = load(E3 / "e3_v2_summary.json")
    for model in MODELS:
        predictions = jsonl(E3 / f"predictions/{model}.jsonl")
        check_prediction_join(audit, historical, predictions, f"E3/{model}")
        scores = {}
        for family in ("grast256", "e3_256"):
            rows = load(E3 / f"results/official/e3_v2/{model}/{family}/scores.json")
            scores[family] = [int(row["res"]) for row in rows]
            audit.equal(len(rows), 1534, "E3_SCORE_COUNT", f"{model}/{family}")
        expected = comparison(scores["grast256"], scores["e3_256"], 20261105)
        check_comparison(audit, summary[model]["all"], expected, "E3_SUMMARY", model)


def cluster_ci(base: dict[str, int], arm: dict[str, int], qid_to_db: dict[str, str], seed: int = 20261110) -> list[float]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for qid in sorted(base, key=int):
        grouped[qid_to_db[qid]].append(float(arm[qid] - base[qid]))
    names = sorted(grouped)
    rng = np.random.default_rng(seed)
    samples = np.empty(10000)
    for index in range(10000):
        chosen = rng.choice(names, size=len(names), replace=True)
        samples[index] = statistics.mean(value for name in chosen for value in grouped[name])
    return (100 * np.quantile(samples, [0.025, 0.975])).tolist()


def audit_llama(audit: Audit, dev: list[dict], dose: dict[str, dict[str, dict]]) -> None:
    qids = [str(row["question_id"]) for row in dev]
    dose_rows = [row for family in ("oracle", "add5", "drop1") for row in dose[family].values()]
    check_prediction_join(audit, dose_rows, jsonl(FOLLOW / "predictions/dose_core/llama3_2_3b.jsonl"), "Llama/dose_core")
    per = load(FOLLOW / "results/dose_core_per_question.json")["llama3_2_3b"]
    summary = load(FOLLOW / "results/dose_core_summary.json")["llama3_2_3b"]
    qid_to_db = {str(row["question_id"]): row["db_id"] for row in dev}
    audit.equal(summary["oracle"]["correct"], sum(per["oracle"].values()), "LLAMA_SUMMARY", "oracle correct")
    for family in ("add5", "drop1"):
        expected = comparison(
            [per["oracle"][qid] for qid in qids],
            [per[family][qid] for qid in qids],
            20261110,
            samples=10000,
        )
        converted = dict(summary[family])
        converted["delta_ci95_pp"] = converted["delta_ci95_question_pp"]
        check_comparison(audit, converted, expected, "LLAMA_SUMMARY", family)
        expected_cluster = cluster_ci(per["oracle"], per[family], qid_to_db)
        for index in range(2):
            audit.close(summary[family]["delta_ci95_database_cluster_pp"][index], expected_cluster[index], "LLAMA_CLUSTER_CI", f"{family}[{index}]")

    k_a = load(FOLLOW / "results/k_a_summary.json")["llama3_2_3b"]
    best = max(KS, key=lambda k: (k_a[f"k{k}"]["correct"], -k))
    audit.equal(load(FOLLOW / "selected_k.json")["llama3_2_3b"], best, "LLAMA_K_SELECTION", "Llama K")


def bootstrap_seed_effect(base: list[int], arms: dict[str, list[int]], db_ids: list[str], seed: int) -> dict:
    base_array = np.asarray(base, dtype=float)
    names = sorted(arms)
    arrays = [np.asarray(arms[name], dtype=float) for name in names]
    accuracy = [100 * float(array.mean()) for array in arrays]
    deltas = [100 * float((array - base_array).mean()) for array in arrays]
    effect = np.stack([array - base_array for array in arrays]).mean(axis=0)
    rng = np.random.default_rng(seed)
    question = rng.choice(effect, size=(10000, len(effect)), replace=True).mean(axis=1)
    groups: dict[str, list[float]] = defaultdict(list)
    for value, db_id in zip(effect, db_ids):
        groups[db_id].append(float(value))
    cluster = np.empty(10000)
    group_names = sorted(groups)
    for index in range(10000):
        chosen = rng.choice(group_names, size=len(group_names), replace=True)
        cluster[index] = statistics.mean(value for name in chosen for value in groups[name])
    return {
        "per_seed": {
            name: {
                "ex_pct": accuracy[i],
                "delta_pp": deltas[i],
                "wins": int(((arrays[i] - base_array) > 0).sum()),
                "losses": int(((arrays[i] - base_array) < 0).sum()),
                "flips": int(((arrays[i] - base_array) != 0).sum()),
            }
            for i, name in enumerate(names)
        },
        "ex_mean_pct": statistics.mean(accuracy),
        "ex_sample_std_pp": statistics.stdev(accuracy),
        "delta_mean_pp": statistics.mean(deltas),
        "delta_sample_std_pp": statistics.stdev(deltas),
        "delta_ci95_question_pp": (100 * np.quantile(question, [0.025, 0.975])).tolist(),
        "delta_ci95_database_cluster_pp": (100 * np.quantile(cluster, [0.025, 0.975])).tolist(),
    }


def audit_multiseed(audit: Audit, dev: list[dict]) -> None:
    summary = load(FOLLOW / "results/order_multiseed_summary.json")
    base_variants = group_variants(jsonl(CORE / "noise.jsonl"))["order_base"]
    order_rows = jsonl(FOLLOW / "order_bird.jsonl")
    order = group_variants(order_rows)
    expected_families = {f"order_s{i}" for i in range(1, 6)}
    audit.equal(set(order), expected_families, "MULTISEED_FAMILIES", "BIRD")
    qids = [str(row["question_id"]) for row in dev]
    for family in expected_families:
        audit.equal(set(order[family]), set(qids), "MULTISEED_COVERAGE", family)
        for qid in qids:
            audit.equal(Counter(order[family][qid]["schema_text"].splitlines()), Counter(base_variants[qid]["schema_text"].splitlines()), "MULTISEED_CONTENT", f"{family}/q{qid}")

    db_ids = [row["db_id"] for row in dev]
    for model_index, model in enumerate(MODELS):
        check_prediction_join(audit, order_rows, jsonl(FOLLOW / f"predictions/order_bird/{model}.jsonl"), f"order_bird/{model}")
        base_rows = load(CORE / f"results/official/noise/{model}/order_base/scores.json")
        base = [int(row["res"]) for row in base_rows]
        arms = load(FOLLOW / f"results/bird_order_scores/{model}.json")
        expected = bootstrap_seed_effect(base, arms, db_ids, 20261130 + model_index)
        actual = summary["bird"][model]
        for family in sorted(arms):
            for key in ("wins", "losses", "flips"):
                audit.equal(actual["per_seed"][family][key], expected["per_seed"][family][key], "MULTISEED_SUMMARY", f"{model}/{family}/{key}")
            for key in ("ex_pct", "delta_pp"):
                audit.close(actual["per_seed"][family][key], expected["per_seed"][family][key], "MULTISEED_SUMMARY", f"{model}/{family}/{key}")
        for key in ("ex_mean_pct", "ex_sample_std_pp", "delta_mean_pp", "delta_sample_std_pp"):
            audit.close(actual[key], expected[key], "MULTISEED_SUMMARY", f"{model}/{key}")
        for key in ("delta_ci95_question_pp", "delta_ci95_database_cluster_pp"):
            for index in range(2):
                audit.close(actual[key][index], expected[key][index], "MULTISEED_SUMMARY", f"{model}/{key}[{index}]")

    spider_rows = jsonl(FOLLOW / "order_spider.jsonl")
    for model in MODELS:
        check_prediction_join(audit, spider_rows, jsonl(FOLLOW / f"predictions/order_spider/{model}.jsonl"), f"order_spider/{model}")


def audit_equivalence(audit: Audit) -> None:
    report = load(FOLLOW / "results/equivalence_summary.json")
    paths = {
        "noise": CORE / "results/noise_summary.json",
        "pruning": CORE / "pruning/results/B_summary.json",
        "e3": E3 / "e3_v2_summary.json",
    }
    for name, path in paths.items():
        audit.equal(sha256(path), report["source_sha256"][name], "EQUIVALENCE_SOURCE_HASH", name)
    noise = load(paths["noise"])
    for model in MODELS:
        margin = math.ceil((max(abs(value) for value in noise[model]["delta_ci95_pp"]) - 1e-12) * 100) / 100
        audit.close(report["model_margins_pp"][model], margin, "EQUIVALENCE_MARGIN", model)
    audit.equal(report["all_results_inside_margin"], all(row["ci95_lower_pp"] >= -row["noise_margin_pp"] and row["ci95_upper_pp"] <= row["noise_margin_pp"] for row in report["results"]), "EQUIVALENCE_DECISION", "all results")


def audit_prediction_inventory(audit: Audit) -> None:
    paths = sorted(
        path for path in EXP.rglob("*.jsonl")
        if "predictions" in path.parts or path.name.startswith("predictions_")
    )
    total = 0
    empty_sql: dict[str, int] = {}
    generation_errors: dict[str, int] = {}
    for path in paths:
        rows = jsonl(path)
        relative = str(path.relative_to(ROOT))
        total += len(rows)
        audit.check(all("variant_id" in row and "predicted_sql" in row for row in rows),
                    "PREDICTION_FIELDS", relative)
        ids = [row.get("variant_id") for row in rows]
        audit.equal(len(set(ids)), len(ids), "DUPLICATE_PREDICTION", relative)
        empty = sum(not str(row.get("predicted_sql") or "").strip() for row in rows)
        errors = sum(bool(row.get("error")) for row in rows)
        if empty:
            empty_sql[relative] = empty
        if errors:
            generation_errors[relative] = errors
    audit.metrics["prediction_inventory"] = {
        "files": len(paths),
        "records": total,
        "empty_sql_by_file": empty_sql,
        "generation_errors_by_file": generation_errors,
    }


def audit_server_evidence(audit: Audit) -> None:
    evidence = ROOT / "audit_20261112"
    database = load(evidence / "server_database_audit_results.json")
    databases = database["bird"]["databases"] + database["spider"]["databases"]
    audit.equal(len(databases), 31, "DATABASE_AUDIT_COVERAGE", "BIRD + Spider databases")
    audit.check(all(row.get("quick_check") == ["ok"] for row in databases),
                "DATABASE_QUICK_CHECK", "all databases")
    audit.check(all(len(row.get("sha256", "")) == 64 for row in databases),
                "DATABASE_HASH_MISSING", "all databases")

    diagnosis = load(evidence / "server_failure_diagnosis_results.json")
    audit.equal(diagnosis["interpretation"]["bird_extended_timeout_successes"], 1,
                "BIRD_TIMEOUT_DIAGNOSIS", "extended timeout successes")
    audit.equal(diagnosis["interpretation"]["spider_bytes_successes"], 2,
                "SPIDER_ENCODING_DIAGNOSIS", "bytes-mode successes")

    broad = load(evidence / "server_execution_rescore_results.json")
    serial = load(evidence / "server_mismatch_recheck_serial_results.json")
    consolidated = load(evidence / "server_execution_rescore_consolidated.json")
    audit.equal(broad["mismatch_count"], 33, "RESCORE_BROAD_FLAGS", "type-sensitive broad pass")
    audit.equal(serial["remaining_mismatches"], 0, "RESCORE_EXACT_RECHECK", "serial exact recheck")
    audit.equal(consolidated["status"], "PASS", "RESCORE_CONSOLIDATED", "status")
    audit.equal(consolidated["comparison_count"], 40811, "RESCORE_COVERAGE", "comparisons")
    audit.equal(consolidated["remaining_mismatches"], 0, "RESCORE_REMAINING", "mismatches")


def main() -> int:
    audit = Audit()
    audit_code(audit)
    audit_frozen_hashes(audit)
    dev, labels, dose = audit_bird_core(audit)
    audit_spider(audit)
    audit_hard(audit, dev, labels, dose)
    audit_missing(audit, dose)
    audit_e3(audit, labels)
    audit_llama(audit, dev, dose)
    audit_multiseed(audit, dev)
    audit_equivalence(audit)
    audit_prediction_inventory(audit)
    audit_server_evidence(audit)

    for path in sorted(EXP.rglob("*.json")):
        try:
            audit.check(finite(load(path)), "NONFINITE_JSON", str(path.relative_to(ROOT)))
        except Exception as exc:
            audit.errors.append({"code": "JSON_READ_FAILURE", "detail": f"{path.relative_to(ROOT)}: {exc}"})

    result = {
        "status": "PASS" if not audit.errors else "FAIL",
        "checks": audit.checks,
        "error_count": len(audit.errors),
        "warning_count": len(audit.warnings),
        "errors": audit.errors,
        "warnings": audit.warnings,
        "metrics": audit.metrics,
    }
    output = Path(__file__).with_name("independent_data_audit_results.json")
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not audit.errors else 1


if __name__ == "__main__":
    sys.exit(main())

