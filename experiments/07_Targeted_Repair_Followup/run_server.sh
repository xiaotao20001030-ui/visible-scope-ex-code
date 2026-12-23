#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
PY=/root/fsas/home/xiaotao/.conda/envs/grast-sql/bin/python
DATA=/root/fsas/home/xiaotao/xiaotao/MINIDEV
TOKENIZER=/root/fsas/home/xiaotao/xiaotao/models/GRAST-SQL-0.6B-BIRD-Reranker
mkdir -p logs
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -s inputs/cohort.jsonl || ! -s variants/qwen3_0_6b.jsonl || ! -s variants/qwen2_5_coder_1_5b.jsonl ]]; then
  if [[ -e predictions/qwen3_0_6b.jsonl || -e predictions/qwen2_5_coder_1_5b.jsonl ]]; then
    printf '%s\n' 'Frozen inputs are incomplete. Use a clean run directory to reproduce this run.' >&2
    exit 1
  fi
  "$PY" -u followup.py prepare --db-root "$DATA/dev_databases" --tokenizer "$TOKENIZER" > logs/prepare.log 2>&1
fi
CUDA_VISIBLE_DEVICES="${QWEN_GPU:-5}" "$PY" -u followup.py generate --model-key qwen3_0_6b \
  --model "$DATA/modules/Qwen3-0.6B" > logs/qwen3_0_6b.log 2>&1 &
small=$!
CUDA_VISIBLE_DEVICES="${CODER_GPU:-1}" "$PY" -u followup.py generate --model-key qwen2_5_coder_1_5b \
  --model "$DATA/modules/Qwen2.5-Coder-1.5B-Instruct" > logs/coder.log 2>&1 &
coder=$!
status=0
wait "$small" || status=1
wait "$coder" || status=1
test "$status" -eq 0
"$PY" -u followup.py score --db-root "$DATA/dev_databases" > logs/score.log 2>&1
"$PY" -u recheck.py --db-root "$DATA/dev_databases" > logs/recheck.log 2>&1
"$PY" -u inspect_results.py > logs/verification.log 2>&1
"$PY" -u write_report.py
touch COMPLETE
