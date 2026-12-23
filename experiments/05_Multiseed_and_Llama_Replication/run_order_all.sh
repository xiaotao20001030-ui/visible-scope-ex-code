#!/usr/bin/env bash
set -euo pipefail

RUN_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN="/root/fsas/home/xiaotao/.conda/envs/grast-sql/bin/python"
GPU_SMALL="${1:-0}"
GPU_CODER="${2:-2}"

cd "$RUN_DIR"
"$PYTHON_BIN" order_multiseed.py prepare

run_model() {
    local gpu="$1"
    local model="$2"
    CUDA_VISIBLE_DEVICES="$gpu" "$PYTHON_BIN" order_multiseed.py generate --dataset bird --model "$model"
    "$PYTHON_BIN" order_multiseed.py score --dataset bird --model "$model"
    CUDA_VISIBLE_DEVICES="$gpu" "$PYTHON_BIN" order_multiseed.py generate --dataset spider --model "$model"
    "$PYTHON_BIN" order_multiseed.py score --dataset spider --model "$model"
    touch "ORDER_COMPLETE_${model}"
}

if [[ "$GPU_SMALL" == "$GPU_CODER" ]]; then
    run_model "$GPU_SMALL" qwen3_0_6b > order_qwen3_0_6b.log 2>&1
    run_model "$GPU_CODER" qwen2_5_coder_1_5b > order_qwen2_5_coder_1_5b.log 2>&1
else
    run_model "$GPU_SMALL" qwen3_0_6b > order_qwen3_0_6b.log 2>&1 &
    PID_SMALL=$!
    run_model "$GPU_CODER" qwen2_5_coder_1_5b > order_qwen2_5_coder_1_5b.log 2>&1 &
    PID_CODER=$!
    wait "$PID_SMALL"
    wait "$PID_CODER"
fi
"$PYTHON_BIN" order_multiseed.py analyze > order_analysis.log 2>&1
touch ORDER_COMPLETE

