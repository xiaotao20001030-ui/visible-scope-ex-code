#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=/root/fsas/home/xiaotao/.conda/envs/grast-sql/bin/python
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
mkdir -p logs
exec 9>pipeline.lock
flock -n 9
trap 'date -Is > FAILED' ERR
rm -f FAILED
test -s ../COMPLETE
[[ -s frozen.json ]] || "$PY" -u run.py prepare
for part in A B; do
  echo "$(date -Is) start $part"
  CUDA_VISIBLE_DEVICES="$1" "$PY" -u run.py generate --split "$part" --model qwen3_0_6b >"logs/${part}_small.log" 2>&1 & a=$!
  CUDA_VISIBLE_DEVICES="$2" "$PY" -u run.py generate --split "$part" --model qwen2_5_coder_1_5b >"logs/${part}_coder.log" 2>&1 & b=$!
  rc=0
  wait "$a" || rc=1
  wait "$b" || rc=1
  test "$rc" = 0
  "$PY" -u run.py assess --split "$part"
  echo "$(date -Is) done $part"
done
date -Is > COMPLETE
