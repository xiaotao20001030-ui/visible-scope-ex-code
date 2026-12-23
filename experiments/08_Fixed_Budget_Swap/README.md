# Fixed-budget column swap on the retrieved GRAST schema

The original BIRD B GRAST selections use the A-selected budgets of 8 columns
for Qwen3-0.6B and 16 for Qwen2.5-Coder-1.5B. The same 553 eligible questions
are used for both models. The primary 548 questions have a maximum input-length
gap of 10 tokens across the baseline and two swaps for both tokenizers.

For each question and model, select the lowest-ranked displayed reference
column with at least two undisplayed non-reference alternatives in its table.
Two interventions replace this same reference column in its original prompt
position. The hard alternative is the highest-ranked eligible non-reference
column. The random alternative is selected deterministically from the remaining
same-table candidates with seed 20261207. Both interventions preserve the
question, evidence, column budget, table set, and all other column positions.
Reference SQL is used offline to construct conditions and evaluate predictions.

The main outcome is the paired difference in ordinary BIRD execution accuracy
between random and hard replacements. In a secondary check, visible-scope EX
requires ordinary execution correctness and a successful read-only SQLite
physical-access audit, including table-only access where applicable. Intervals
resample whole databases 10,000 times with seed 20261207. All 553 eligible
questions are reported as a sensitivity analysis.

## Reproduce

Use the archived runtime with the existing BIRD scorer, saved BIRD B predictions
and both Qwen models. See [the full reproduction guide](../../docs/FULL_REPRODUCTION.md).
Within the materialized runtime, supply the unmodified prompt files from this
package's `third_party/generation` directory so their hashes match the original
provenance record. The execution stages then accept the same defaults as the
earlier GRAST budget experiment.

```sh
python3 run.py --source-base "$BIRD_RUNTIME" --generation-sources "$ARCHIVED_GENERATION" --output "$RUN" prepare
CUDA_VISIBLE_DEVICES=0 python3 run.py --source-base "$BIRD_RUNTIME" --generation-sources "$ARCHIVED_GENERATION" --output "$RUN" generate qwen3_0_6b
CUDA_VISIBLE_DEVICES=0 python3 run.py --source-base "$BIRD_RUNTIME" --generation-sources "$ARCHIVED_GENERATION" --output "$RUN" generate qwen2_5_coder_1_5b
bash rescore.sh "$BIRD_RUNTIME" "$RUN" "$VERIFIED"
```

The wrapper also runs these stages via `BIRD_ARCHIVED_GENERATION="$ARCHIVED_GENERATION" bash run.sh "$BIRD_RUNTIME" "$RUN_ROOT"`. It writes verified results under `$RUN_ROOT/verified`.

Use the original vLLM environment. The scoring script copies each database to
a local staging directory (default `/dev/shm`) and verifies SHA-256 before replay.
In the first scoring attempt on network storage, two archived Qwen3 correct
predictions (BIRD IDs 110 and 422) were labeled incorrect. Direct read-only
execution produced matching candidate and reference result sets for both.
The final run rescored all three arms for both models using identical local
copies and recovered all 1,106 archived baseline labels. Both new predictions
files were reused byte-for-byte.

Verify the bundled data and rebuild the summary in a fresh directory:

```sh
python3 verify_results.py --results results
mkdir -p "$REBUILT"
cp results/per_question_*.json "$REBUILT/"
python3 run.py --output "$REBUILT" summarize
cmp results/summary.json "$REBUILT/summary.json"
```

The JSON and JSONL files in `results/` retain the frozen manipulations, prompt
lengths, 2,212 newly generated predictions, and 3,318 official scores.
