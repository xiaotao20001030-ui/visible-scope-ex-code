#!/usr/bin/env bash
set -euo pipefail

RUN_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN="/root/fsas/home/xiaotao/.conda/envs/grast-sql/bin/python"
GPU_ID="${1:-0}"

cd "$RUN_DIR"
"$PYTHON_BIN" llama_experiment.py freeze

CUDA_VISIBLE_DEVICES="$GPU_ID" "$PYTHON_BIN" llama_experiment.py generate k_a
"$PYTHON_BIN" llama_experiment.py score k_a

CUDA_VISIBLE_DEVICES="$GPU_ID" "$PYTHON_BIN" llama_experiment.py generate k_b
"$PYTHON_BIN" llama_experiment.py score k_b

CUDA_VISIBLE_DEVICES="$GPU_ID" "$PYTHON_BIN" llama_experiment.py generate dose_core
"$PYTHON_BIN" llama_experiment.py score dose_core

touch COMPLETE

