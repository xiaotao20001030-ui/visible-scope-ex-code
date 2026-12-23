# E13: Visible-schema audit and one-step adaptive schema repair

This directory implements the follow-up requested after the completed column-order and
distractor experiments. It does **not** rerun those experiments and it does **not** add a
7B model.

The experiment has two parallel parts:

1. a read-only SQLite-authorizer audit that reports ordinary BIRD EX and
   visible-schema-faithful EX separately; and
2. a one-step repair pilot on the 243 GRAST@256 retrieval-failure questions, using split A
   (118 questions) for gate selection and frozen split B (125 questions) for final reporting.

The inference-time method receives only the question, evidence, retrieved schema,
first-pass SQL, GRAST ranking, database catalog and read-only database feedback. Gold SQL,
gold columns and execution correctness are never included in a model prompt or gate
feature. Gold columns are used only to define the controlled retrieval-failure population;
gold SQL is used only by the offline evaluator.

## Arms

- `retry`: same schema, same second-pass prompt and one regeneration;
- `expand`: add the next four GRAST-ranked columns under the common 320-token cap;
- `always_patch`: add up to four targeted columns inferred from SQL/database feedback and
  question/column lexical evidence, regardless of gate confidence;
- `judge_gated`: use `always_patch` only when structural evidence fires or the frozen
  lexical score passes the split-A-selected threshold; otherwise use `retry`.

All arms have the same maximum of two SQL generations (the historical first pass plus at
most one regeneration), the same SQL-generation settings, and the same 320-token maximum
second-pass schema budget. Actual prompt-token counts are retained and reported.

See `FROZEN_PROTOCOL.md` for the preregistered choices and leakage barriers.

## Frozen pilot outcome

On the held-out B retrieval-failure subset (125 questions, two models), the gated arm
rescued 3 initially wrong model-question pairs and harmed 0, for `+1.20` EX points pooled.
The database-cluster bootstrap 95% interval is `[0.00, 3.49]` points. The gain came from
Qwen2.5-Coder-1.5B (`+2.40` points); Qwen3-0.6B did not change. The unconditional targeted
patch arm rescued 4 and harmed 0 (`+1.60` pooled points), so the gate did not outperform
the no-judgment control.

This is a positive pilot signal, not a stable method claim: the interval reaches zero, the
effect is model-heterogeneous, and the gate loses one rescue relative to always patching.
Per the frozen rule, this result is **not** used to retune the gate on B and does not yet
trigger expansion to the full dataset.

The separate full-set audit found 3/182 officially correct Qwen3-0.6B predictions and
19/365 officially correct Coder-1.5B predictions that read at least one physical column
outside the visible GRAST@256 schema. On the held-out retrieval-failure subset, pooled
baseline EX was 6.0% but visible-schema-faithful EX was only 1.6%.

## Reproduction order

The paths below are examples; no database is modified.

```bash
python audit_visible_schema.py \
  --variants ../../data/frozen_inputs/e3_dev_variants.jsonl \
  --predictions ../04_E3_Unified_Rerun/predictions/qwen3_0_6b.jsonl \
  --official-scores ../04_E3_Unified_Rerun/results/official/e3_v2/qwen3_0_6b/grast256/scores.json \
  --labels ../01_BIRD_Core_Dose_GRAST/split_and_labels.json \
  --family grast256 --db-root /path/to/dev_databases \
  --model-key qwen3_0_6b --output-dir results/audit/qwen3_0_6b

python prepare_variants.py --package-root ../.. \
  --db-root /path/to/dev_databases \
  --tokenizer /path/to/GRAST-SQL-0.6B-BIRD-Reranker

python generate_second_pass.py qwen3_0_6b --run-dir . \
  --model /path/to/Qwen3-0.6B --gpu-memory-utilization 0.55

python score_and_report.py --package-root ../.. --db-root /path/to/dev_databases
```

`run_frozen.sh` records the server-side command sequence. Generated JSONL files are
append-only and generation resumes by `variant_id`.

Before generation, run `python validate_artifacts.py`; after scoring, add
`--require-predictions --require-report`. The validator fails on row misalignment, schema
budget violations, prompt-level gold fields, or an incomplete final report.

`verify_results.py` independently reconstructs the A-only threshold selection and all 24
non-bootstrap A/B summary cells from raw score files. `capture_provenance.py` hashes the
local model/tokenizer files and records runtime versions. Run `freeze_manifest.py` last to
create `ARTIFACT_MANIFEST.json` for every retained artifact.

