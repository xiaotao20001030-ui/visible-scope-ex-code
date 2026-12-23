#!/usr/bin/env python3
"""Offline integrity and headline-result checks for the paper artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LLAMA_EXACT = "experiments/05_Multiseed_and_Llama_Replication/results/llama_hard_add5_20261206"
FIXED_SWAP = "experiments/08_Fixed_Budget_Swap/results"

JSONL_COUNTS = {
    "experiments/01_BIRD_Core_Dose_GRAST/noise.jsonl": 3068,
    "experiments/01_BIRD_Core_Dose_GRAST/dose.jsonl": 12272,
    "experiments/01_BIRD_Core_Dose_GRAST/k_candidates.jsonl": 9204,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/dose/qwen3_0_6b.jsonl": 12272,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/dose/qwen2_5_coder_1_5b.jsonl": 12272,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/k_a/qwen3_0_6b.jsonl": 4602,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/k_a/qwen2_5_coder_1_5b.jsonl": 4602,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/k_b/qwen3_0_6b.jsonl": 767,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/k_b/qwen2_5_coder_1_5b.jsonl": 767,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/noise/qwen3_0_6b.jsonl": 3068,
    "experiments/01_BIRD_Core_Dose_GRAST/predictions/noise/qwen2_5_coder_1_5b.jsonl": 3068,
    "experiments/01_BIRD_Core_Dose_GRAST/spider_replication_20261106/variants.jsonl": 8272,
    "experiments/02_Hard_Distractor/hard.jsonl": 7670,
    "experiments/02_Hard_Distractor/predictions/qwen3_0_6b.jsonl": 7670,
    "experiments/02_Hard_Distractor/predictions/qwen2_5_coder_1_5b.jsonl": 7670,
    "experiments/03_Missing_Column_Audit/audit_variants.jsonl": 498,
    "experiments/03_Missing_Column_Audit/predictions/qwen3_0_6b.jsonl": 498,
    "experiments/03_Missing_Column_Audit/predictions/qwen2_5_coder_1_5b.jsonl": 498,
    "experiments/04_E3_Unified_Rerun/predictions/qwen3_0_6b.jsonl": 3068,
    "experiments/04_E3_Unified_Rerun/predictions/qwen2_5_coder_1_5b.jsonl": 3068,
    "experiments/05_Multiseed_and_Llama_Replication/order_bird.jsonl": 7670,
    "experiments/05_Multiseed_and_Llama_Replication/order_spider.jsonl": 9306,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/dose_core/llama3_2_3b.jsonl": 4602,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/k_a/llama3_2_3b.jsonl": 4602,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/k_b/llama3_2_3b.jsonl": 767,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/order_bird/qwen3_0_6b.jsonl": 7670,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/order_bird/qwen2_5_coder_1_5b.jsonl": 7670,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/order_spider/qwen3_0_6b.jsonl": 9306,
    "experiments/05_Multiseed_and_Llama_Replication/predictions/order_spider/qwen2_5_coder_1_5b.jsonl": 9306,
    f"{LLAMA_EXACT}/hardadd5.jsonl": 761,
    f"{FIXED_SWAP}/predictions_qwen3_0_6b.jsonl": 1106,
    f"{FIXED_SWAP}/predictions_qwen2_5_coder_1_5b.jsonl": 1106,
}

REQUIRED_JSON = [
    "experiments/01_BIRD_Core_Dose_GRAST/frozen.json",
    "experiments/01_BIRD_Core_Dose_GRAST/split_and_labels.json",
    "experiments/01_BIRD_Core_Dose_GRAST/results/dose_summary.json",
    "experiments/01_BIRD_Core_Dose_GRAST/results/k_a_summary.json",
    "experiments/01_BIRD_Core_Dose_GRAST/results/k_b_summary.json",
    "experiments/01_BIRD_Core_Dose_GRAST/pruning/results/B_summary.json",
    "experiments/01_BIRD_Core_Dose_GRAST/spider_replication_20261106/summary.json",
    "experiments/01_BIRD_Core_Dose_GRAST/spider_replication_20261106/official_spider/summary.json",
    "experiments/02_Hard_Distractor/results/summary.json",
    "experiments/03_Missing_Column_Audit/results/summary.json",
    "experiments/04_E3_Unified_Rerun/e3_v2_summary.json",
    "experiments/05_Multiseed_and_Llama_Replication/results/order_multiseed_summary.json",
    "experiments/05_Multiseed_and_Llama_Replication/results/dose_core_summary.json",
    "experiments/05_Multiseed_and_Llama_Replication/results/equivalence_summary.json",
    f"{LLAMA_EXACT}/protocol.json",
    f"{LLAMA_EXACT}/per_question.json",
    f"{LLAMA_EXACT}/summary.json",
    "experiments/02_Hard_Distractor/results/paired_sql_cases_20261206/cases.json",
    f"{FIXED_SWAP}/protocol.json",
    f"{FIXED_SWAP}/summary.json",
]


class Audit:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.passes = 0

    def check(self, condition: bool, message: str) -> None:
        if condition:
            self.passes += 1
        else:
            self.failures.append(message)


def load_json(relative: str):
    with (ROOT / relative).open(encoding="utf-8") as stream:
        return json.load(stream)


def audit_jsonl(relative: str, expected: int, audit: Audit, deep: bool) -> None:
    path = ROOT / relative
    audit.check(path.is_file(), f"missing JSONL: {relative}")
    if not path.is_file():
        return
    count = 0
    ids: set[str] = set()
    duplicate_ids = 0
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            count += 1
            if deep:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    audit.failures.append(f"invalid JSONL {relative}:{line_number}: {exc}")
                    continue
                variant_id = row.get("variant_id")
                if variant_id is not None:
                    if variant_id in ids:
                        duplicate_ids += 1
                    ids.add(variant_id)
    audit.check(count == expected, f"row count {relative}: expected {expected}, got {count}")
    if deep:
        audit.check(duplicate_ids == 0, f"duplicate variant_id in {relative}: {duplicate_ids}")


def close(value: float, expected: float, tolerance: float = 1e-10) -> bool:
    return math.isclose(float(value), expected, rel_tol=0.0, abs_tol=tolerance)


def audit_headlines(audit: Audit) -> None:
    dose = load_json("experiments/01_BIRD_Core_Dose_GRAST/results/dose_summary.json")
    audit.check(dose["qwen3_0_6b"]["oracle"]["n"] == 1534, "BIRD dose n is not 1534")
    audit.check(close(dose["qwen3_0_6b"]["add5"]["delta_pp"], -1.694915254237288), "Qwen3 +5 delta changed")
    audit.check(close(dose["qwen3_0_6b"]["drop1"]["delta_pp"], -9.191655801825293), "Qwen3 -1 delta changed")
    audit.check(close(dose["qwen2_5_coder_1_5b"]["oracle"]["ex_pct"], 38.33116036505867), "Coder oracle EX changed")

    k_a = load_json("experiments/01_BIRD_Core_Dose_GRAST/results/k_a_summary.json")
    best_small = max((8, 16, 24, 32, 48, 64), key=lambda k: (k_a["qwen3_0_6b"][f"k{k}"]["correct"], -k))
    best_coder = max((8, 16, 24, 32, 48, 64), key=lambda k: (k_a["qwen2_5_coder_1_5b"][f"k{k}"]["correct"], -k))
    audit.check(best_small == 8, f"Qwen3 selected K changed: {best_small}")
    audit.check(best_coder == 16, f"Coder selected K changed: {best_coder}")

    llama = load_json("experiments/05_Multiseed_and_Llama_Replication/results/dose_core_summary.json")["llama3_2_3b"]
    audit.check(llama["oracle"]["n"] == 1534, "Llama dose n is not 1534")
    audit.check(close(llama["add5"]["delta_pp"], -2.5423728813559325), "Llama +5 delta changed")
    audit.check(close(llama["drop1"]["delta_pp"], -14.276401564537158), "Llama -1 delta changed")

    exact = load_json(f"{LLAMA_EXACT}/summary.json")
    questions = load_json(f"{LLAMA_EXACT}/per_question.json")
    protocol = load_json(f"{LLAMA_EXACT}/protocol.json")
    question_ids = [row["question_id"] for row in questions]
    audit.check(len(set(question_ids)) == exact["n"] == 761, "Llama exact-dose sample size changed")
    audit.check(question_ids == protocol["question_ids"], "Llama exact-dose questions differ from the frozen protocol")
    audit.check(len({row["db_id"] for row in questions}) == exact["databases"] == 11,
                "Llama exact-dose database count changed")
    for condition, expected in (("add5", 254), ("hardadd5", 201), ("drop1", 158)):
        flags = [row[condition] for row in questions]
        scores = load_json(f"{LLAMA_EXACT}/official_results/official/exact_dose_761/llama3_2_3b/{condition}/scores.json")
        audit.check(set(flags) <= {0, 1}, f"Llama {condition} contains invalid flags")
        audit.check([row["sql_idx"] for row in scores] == list(range(len(questions))),
                    f"Llama {condition} official scoring indices differ")
        audit.check(flags == [row["res"] for row in scores], f"Llama {condition} differs from its official scores")
        audit.check(sum(flags) == exact["correct"][condition] == expected, f"Llama {condition} exact-dose EX changed")

    missing = load_json("experiments/03_Missing_Column_Audit/results/summary.json")
    audit.check(missing["qwen3_0_6b"]["n"] == 79, "missing-column Qwen3 audit n changed")
    audit.check(missing["qwen2_5_coder_1_5b"]["n"] == 115, "missing-column Coder audit n changed")

    swaps = load_json(f"{FIXED_SWAP}/summary.json")["models"]
    for model, expected in (
        ("qwen3_0_6b", {"base": 56, "random_swap": 35, "hard_swap": 35}),
        ("qwen2_5_coder_1_5b", {"base": 112, "random_swap": 73, "hard_swap": 72}),
    ):
        result = swaps[model]["primary"]
        audit.check(result["n"] == 548 and result["databases"] == 10, f"{model} fixed-swap sample changed")
        audit.check(result["ex"]["correct"] == expected, f"{model} fixed-swap EX counts changed")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_manifest(audit: Audit) -> None:
    manifest_path = ROOT / "ARTIFACT_MANIFEST.json"
    audit.check(manifest_path.is_file(), "missing ARTIFACT_MANIFEST.json")
    if not manifest_path.is_file():
        return
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for record in manifest["files"]:
        path = ROOT / record["path"]
        audit.check(path.is_file(), f"manifest file missing: {record['path']}")
        if path.is_file():
            audit.check(path.stat().st_size == record["size_bytes"], f"size mismatch: {record['path']}")
            audit.check(sha256(path) == record["sha256"], f"hash mismatch: {record['path']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fast", action="store_true", help="skip per-line JSON parsing")
    parser.add_argument("--checksums", action="store_true", help="verify every package SHA-256")
    args = parser.parse_args()

    audit = Audit()
    for relative in REQUIRED_JSON:
        path = ROOT / relative
        audit.check(path.is_file(), f"missing required JSON: {relative}")
        if path.is_file():
            try:
                json.loads(path.read_text(encoding="utf-8"))
                audit.passes += 1
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                audit.failures.append(f"invalid JSON {relative}: {exc}")
    for relative, expected in JSONL_COUNTS.items():
        audit_jsonl(relative, expected, audit, deep=not args.fast)
    audit_headlines(audit)
    if args.checksums:
        audit_manifest(audit)

    report = {
        "status": "PASS" if not audit.failures else "FAIL",
        "checks_passed": audit.passes,
        "failures": audit.failures,
        "deep_jsonl_parse": not args.fast,
        "checksums_verified": args.checksums,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not audit.failures else 1


if __name__ == "__main__":
    sys.exit(main())

