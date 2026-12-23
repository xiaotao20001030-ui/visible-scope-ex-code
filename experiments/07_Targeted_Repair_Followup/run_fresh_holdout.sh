#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

run="${1:?Provide the frozen holdout directory}"
py=/root/fsas/home/xiaotao/.conda/envs/grast-sql/bin/python
data=/root/fsas/home/xiaotao/xiaotao/MINIDEV
tokenizer=/root/fsas/home/xiaotao/xiaotao/models/GRAST-SQL-0.6B-BIRD-Reranker
export PYTHONDONTWRITEBYTECODE=1
export HF_HUB_OFFLINE=1

"$py" -u freeze_holdout.py verify "$run"
mkdir -p "$run/logs"
frozen="$run/frozen_cohort.jsonl"
if [[ ! -s "$run/variants/qwen3_0_6b.jsonl" || ! -s "$run/variants/qwen2_5_coder_1_5b.jsonl" ]]; then
  if [[ -e "$run/predictions/qwen3_0_6b.jsonl" || -e "$run/predictions/qwen2_5_coder_1_5b.jsonl" ]]; then
    printf '%s\n' 'Cannot resume with incomplete frozen variants.' >&2
    exit 1
  fi
  "$py" -u followup.py prepare --run-dir "$run" --frozen-cohort "$frozen" \
    --db-root "$data/dev_databases" --tokenizer "$tokenizer" > "$run/logs/prepare.log" 2>&1
fi

CUDA_VISIBLE_DEVICES="${QWEN_GPU:-5}" "$py" -u followup.py generate --run-dir "$run" \
  --model-key qwen3_0_6b --model "$data/modules/Qwen3-0.6B" > "$run/logs/qwen3_0_6b.log" 2>&1 &
small=$!
CUDA_VISIBLE_DEVICES="${CODER_GPU:-1}" "$py" -u followup.py generate --run-dir "$run" \
  --model-key qwen2_5_coder_1_5b --model "$data/modules/Qwen2.5-Coder-1.5B-Instruct" > "$run/logs/coder.log" 2>&1 &
coder=$!
status=0
wait "$small" || status=1
wait "$coder" || status=1
test "$status" -eq 0

"$py" -u followup.py score --run-dir "$run" --frozen-cohort "$frozen" \
  --num-cpus 4 --db-root "$data/dev_databases" > "$run/logs/score.log" 2>&1
"$py" -u rescore_saved.py --run-dir "$run" --output-dir "$run/unified_recheck" \
  --db-root "$data/dev_databases" > "$run/logs/recheck.log" 2>&1
"$py" -u analyze_triggers.py --run-dir "$run" --scored "$run/unified_recheck" \
  > "$run/logs/triggers.log" 2>&1
touch "$run/COMPLETE"
