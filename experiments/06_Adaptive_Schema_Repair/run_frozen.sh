#!/usr/bin/env bash
set -euo pipefail

RUN="$(cd "$(dirname "$0")" && pwd)"
PACKAGE_ROOT="${PACKAGE_ROOT:-$(cd "$RUN/../.." && pwd)}"
PYTHON="${PYTHON:-python3}"
DB_ROOT="${DB_ROOT:?Set DB_ROOT to the BIRD dev_databases directory}"
TOKENIZER="${TOKENIZER:?Set TOKENIZER to the frozen GRAST reranker/tokenizer directory}"
QWEN06_MODEL="${QWEN06_MODEL:?Set QWEN06_MODEL to the local Qwen3-0.6B directory}"
CODER15_MODEL="${CODER15_MODEL:?Set CODER15_MODEL to the local Qwen2.5-Coder-1.5B directory}"
QWEN06_GPU="${QWEN06_GPU:-0}"
CODER15_GPU="${CODER15_GPU:-1}"

"$PYTHON" -m unittest discover -s "$RUN/tests" -v

audit() {
  local model="$1"
  "$PYTHON" "$RUN/audit_visible_schema.py" \
    --variants "$PACKAGE_ROOT/data/frozen_inputs/e3_dev_variants.jsonl" \
    --predictions "$PACKAGE_ROOT/experiments/04_E3_Unified_Rerun/predictions/$model.jsonl" \
    --official-scores "$PACKAGE_ROOT/experiments/04_E3_Unified_Rerun/results/official/e3_v2/$model/grast256/scores.json" \
    --labels "$PACKAGE_ROOT/experiments/01_BIRD_Core_Dose_GRAST/split_and_labels.json" \
    --family grast256 --db-root "$DB_ROOT" --model-key "$model" \
    --output-dir "$RUN/results/visible_schema_audit/$model/grast256"
}

audit qwen3_0_6b & audit06=$!
audit qwen2_5_coder_1_5b & audit15=$!
wait "$audit06"
wait "$audit15"

"$PYTHON" "$RUN/prepare_variants.py" --package-root "$PACKAGE_ROOT" \
  --db-root "$DB_ROOT" --tokenizer "$TOKENIZER" --output-dir "$RUN"

CUDA_VISIBLE_DEVICES="$QWEN06_GPU" "$PYTHON" "$RUN/generate_second_pass.py" qwen3_0_6b \
  --run-dir "$RUN" --model "$QWEN06_MODEL" --gpu-memory-utilization 0.45 & gen06=$!
CUDA_VISIBLE_DEVICES="$CODER15_GPU" "$PYTHON" "$RUN/generate_second_pass.py" qwen2_5_coder_1_5b \
  --run-dir "$RUN" --model "$CODER15_MODEL" --gpu-memory-utilization 0.50 & gen15=$!
wait "$gen06"
wait "$gen15"

"$PYTHON" "$RUN/score_and_report.py" --package-root "$PACKAGE_ROOT" \
  --run-dir "$RUN" --db-root "$DB_ROOT"

