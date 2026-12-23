#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=/root/fsas/home/xiaotao/.conda/envs/grast-sql/bin/python
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
mkdir -p logs
test -s frozen.json
exec 9>pipeline.lock
flock -n 9
trap 'echo "$(date -Is) failed at line $LINENO" | tee FAILED' ERR
rm -f FAILED
gen() {
  local stage="$1" model="$2" gpu="$3"
  CUDA_VISIBLE_DEVICES="$gpu" "$PY" -u generate.py "$stage" "$model" >"logs/${stage}_${model}.log" 2>&1
}
run_stage() {
  local stage="$1" rc=0
  echo "$(date -Is) start $stage"
  gen "$stage" qwen3_0_6b "${GPU_SMALL:-0}" & a=$!
  gen "$stage" qwen2_5_coder_1_5b "${GPU_CODER:-3}" & b=$!
  wait "$a" || rc=1
  wait "$b" || rc=1
  test "$rc" = 0
  "$PY" -u evaluate.py "$stage"
  echo "$(date -Is) done $stage"
}
if [[ $# -eq 1 ]]; then
  run_stage "$1"
  exit
fi
run_stage noise
run_stage dose
run_stage k_a
run_stage k_b
"$PY" -u evaluate.py e3
date -Is > COMPLETE
