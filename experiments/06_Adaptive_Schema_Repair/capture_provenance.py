#!/usr/bin/env python3
"""Capture local model file hashes and runtime versions without network access."""

import argparse
import hashlib
import json
import platform
import sqlite3
import subprocess
import sys
from pathlib import Path

from common import write_json


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def model_files(root: Path) -> list[dict]:
    suffixes = {".json", ".model", ".txt", ".safetensors", ".bin", ".py"}
    rows = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in suffixes or ".cache" in path.parts:
            continue
        rows.append({
            "path": str(path.relative_to(root)),
            "size": path.stat().st_size,
            "sha256": sha256(path),
        })
    return rows


def version(module_name: str):
    try:
        module = __import__(module_name)
        return getattr(module, "__version__", "unknown")
    except Exception as exception:
        return f"unavailable: {type(exception).__name__}: {exception}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--qwen3", type=Path, required=True)
    parser.add_argument("--coder", type=Path, required=True)
    parser.add_argument("--schema-tokenizer", type=Path, required=True)
    args = parser.parse_args()
    try:
        gpu = subprocess.run(
            ["nvidia-smi", "--query-gpu=index,name,memory.total", "--format=csv,noheader"],
            text=True, capture_output=True, check=True,
        ).stdout.strip().splitlines()
    except Exception as exception:
        gpu = [f"unavailable: {type(exception).__name__}: {exception}"]
    roots = {
        "qwen3_0_6b": args.qwen3.resolve(),
        "qwen2_5_coder_1_5b": args.coder.resolve(),
        "schema_budget_tokenizer": args.schema_tokenizer.resolve(),
    }
    output = {
        "offline_capture": True,
        "runtime": {
            "python": sys.version,
            "platform": platform.platform(),
            "sqlite": sqlite3.sqlite_version,
            "torch": version("torch"),
            "transformers": version("transformers"),
            "vllm": version("vllm"),
            "numpy": version("numpy"),
            "gpu_inventory": gpu,
        },
        "models": {
            key: {"root": str(root), "files": model_files(root)} for key, root in roots.items()
        },
    }
    write_json(args.run_dir / "inputs/runtime_provenance.json", output)
    print(json.dumps({
        "runtime": output["runtime"],
        "hashed_files": {key: len(value["files"]) for key, value in output["models"].items()},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

