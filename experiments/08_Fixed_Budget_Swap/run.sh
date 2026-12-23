#!/usr/bin/env bash
set -euo pipefail

# Use the archived BIRD vLLM environment and one visible GPU.
work_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source_base="$1"
output="$2"
python_cmd="${PYTHON_EXECUTABLE:-python3}"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
driver=("$python_cmd" -u "$work_dir/run.py" --source-base "$source_base" --output "$output/predictions")
if [[ -n "${BIRD_ARCHIVED_GENERATION:-}" ]]; then
    driver+=(--generation-sources "$BIRD_ARCHIVED_GENERATION")
fi
"${driver[@]}" prepare
"${driver[@]}" generate qwen3_0_6b
"${driver[@]}" generate qwen2_5_coder_1_5b
CUDA_VISIBLE_DEVICES="" bash "$work_dir/rescore.sh" "$source_base" "$output/predictions" "$output/verified"
