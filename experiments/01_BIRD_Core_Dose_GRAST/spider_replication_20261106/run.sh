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
test -s frozen.json
"$PY" -u - <<'PY' > logs/gold_self.log 2>&1
import json
import multiprocessing as mp
from pathlib import Path
import run
dev=json.loads(run.DEV.read_text())
items=[(i,r["query"],r["query"],r["db_id"]) for i,r in enumerate(dev)]
with mp.Pool(16) as pool:
 rows=pool.map(run.execute_one,items)
run.write_json(run.HERE/"gold_self.json",rows)
print(len(rows),sum(r["correct"] for r in rows),flush=True)
print([r for r in rows if not r["correct"]][:10],flush=True)
PY
echo "$(date -Is) start generation"
CUDA_VISIBLE_DEVICES="$1" "$PY" -u run.py generate --model qwen3_0_6b >logs/generate_small.log 2>&1 & a=$!
CUDA_VISIBLE_DEVICES="$2" "$PY" -u run.py generate --model qwen2_5_coder_1_5b >logs/generate_coder.log 2>&1 & b=$!
rc=0
wait "$a" || rc=1
wait "$b" || rc=1
test "$rc" = 0
echo "$(date -Is) generation complete"
"$PY" -u run.py score --model qwen3_0_6b >logs/score_small.log 2>&1
"$PY" -u run.py score --model qwen2_5_coder_1_5b >logs/score_coder.log 2>&1
"$PY" -u run.py analyze >logs/analyze.log 2>&1
date -Is > COMPLETE
