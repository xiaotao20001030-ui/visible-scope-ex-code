# Reviewer follow-up protocol · 2026-11-10

This directory contains only the experiments explicitly requested in the latest
advisor feedback. It does not redefine the frozen 2026-11-05 evaluation protocol.

## Non-Qwen replication

- Model: local `meta-llama/Llama-3.2-3B-Instruct` mirror, FP16, greedy decoding,
  generation seed 20261019, maximum context 8192, maximum output 1024 tokens.
- Data and interventions are reused byte-for-byte from
  `schema_analysis_20261105/k_candidates.jsonl` and `dose.jsonl`.
- On the frozen BIRD dev A half, evaluate K in {8, 16, 24, 32, 48, 64}. Select
  the K with the highest official execution-accuracy count; ties choose smaller K.
  Freeze that K, then evaluate it once on the B half.
- On all 1,534 BIRD dev examples, evaluate only oracle, random +5 distractor
  columns, and random -1 gold column. Report paired question bootstrap intervals,
  database-cluster bootstrap intervals, flips, realized dose, and saturation.
- The public BIRD dev set is an evaluation set, not an unseen test set. Results
  are scoped to these models, this prompt, and this frozen protocol.

## Reproducibility

- Generation files are append-only JSONL and resume by `variant_id`.
- Official BIRD execution scoring opens SQLite databases read-only and uses a
  30-second timeout, matching the frozen parent experiment.
- Every summary records the model path and SHA-256 hashes of the reused variant
  inputs.

## Column-order random seeds

- BIRD uses five fixed order seeds on the unchanged GRAST@256 schema content.
  Spider uses three fixed order seeds for each of oracle, random +5, and -1.
- Qwen3-0.6B and Qwen2.5-Coder-1.5B reuse the frozen prompt, greedy decoding,
  and model seed. Only the line order of the schema text changes.
- Report per-seed EX, the mean and sample standard deviation across order seeds,
  paired flips, and a 95% database-cluster bootstrap interval computed after
  averaging each question's paired effect over seeds.
- Spider is reported under both the uniform SQLite set-execution scorer and the
  frozen original Spider execution scorer used in the parent replication.

