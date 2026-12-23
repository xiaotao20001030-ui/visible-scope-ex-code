# Full reproduction guide

## 1. Offline artifact audit

No model or database is needed:

```bash
python3 scripts/verify_artifact.py
python3 scripts/rebuild_key_results.py
python3 scripts/build_manifest.py --verify
```

This verifies archive integrity and reconstructs paper-facing values from saved summaries.

## 2. External assets

Prepare the following assets under their upstream licenses:

- BIRD development SQLite databases matching the frozen 1,534-question metadata;
- Spider 1.0 development databases;
- Qwen3-0.6B;
- Qwen2.5-Coder-1.5B-Instruct;
- Llama-3.2-3B-Instruct for cross-family replication.

Copy `configs/paths.example.env` to `private_paths.env` and edit only the private copy. Never commit credentials, private storage paths, or model access tokens.

## 3. Environment

Use Linux, Python 3.10, CUDA 12.8-compatible PyTorch, and the versions in `environment/requirements-lock.txt`. The original host configuration is in `environment/HARDWARE.md`.

## 4. Frozen generation inputs

The expensive intervention construction has already been frozen:

- BIRD order variants: `experiments/01_BIRD_Core_Dose_GRAST/noise.jsonl`;
- BIRD dose variants: `experiments/01_BIRD_Core_Dose_GRAST/dose.jsonl`;
- BIRD K variants: `experiments/01_BIRD_Core_Dose_GRAST/k_candidates.jsonl`;
- Spider variants: `experiments/01_BIRD_Core_Dose_GRAST/spider_replication_20261106/variants.jsonl`;
- hard distractors: `experiments/02_Hard_Distractor/hard.jsonl`;
- multi-seed order variants: `experiments/05_Multiseed_and_Llama_Replication/order_bird.jsonl` and `order_spider.jsonl`.

These files allow a rerun without reconstructing schema graphs. The upstream GRAST ranking, schema graph, and historical E3 input are also preserved in `data/frozen_inputs/` for intervention-level auditing.

## 5. Materialize a clean runtime

The archival scripts are intentionally preserved byte-for-byte, including their historical directory names and server paths. Do **not** edit those files in place. Build a separate working tree instead:

```bash
python3 scripts/materialize_runtime.py \
  --output /absolute/path/to/schema_runtime \
  --bird-db-root /absolute/path/to/BIRD/dev_databases \
  --spider-root /absolute/path/to/spider \
  --qwen3-model /absolute/path/to/Qwen3-0.6B \
  --qwen-coder-model /absolute/path/to/Qwen2.5-Coder-1.5B-Instruct \
  --llama-model /absolute/path/to/Llama-3.2-3B-Instruct \
  --fresh
```

The output must be absent or empty. The tool restores the original server layout, links external assets read-only by convention, patches paths only in the generated Python/shell copies, records every patch in `RUNTIME_MATERIALIZATION.json`, and removes saved predictions/results only when `--fresh` is explicitly supplied. Omit `--fresh` for an audit runtime that retains the archived outputs.

## 6. Original commands

The original server-layout scripts are preserved byte-for-byte. Their principal entry points are:

```bash
# BIRD core (inside the generated runtime)
cd /absolute/path/to/schema_runtime/BIRD_MINIDEV_VALIDATION_20261025/schema_analysis_20261105
python prepare.py
python generate.py noise qwen3_0_6b
python generate.py noise qwen2_5_coder_1_5b
python evaluate.py noise
python generate.py dose qwen3_0_6b
python generate.py dose qwen2_5_coder_1_5b
python evaluate.py dose
python generate.py k_a qwen3_0_6b
python generate.py k_a qwen2_5_coder_1_5b
python evaluate.py k_a
python generate.py k_b qwen3_0_6b
python generate.py k_b qwen2_5_coder_1_5b
python evaluate.py k_b

# deletion-only pruning: A selects the policy; B is report-only
cd pruning
python run.py prepare
python run.py generate --split A --model qwen3_0_6b
python run.py generate --split A --model qwen2_5_coder_1_5b
python run.py assess --split A
python run.py generate --split B --model qwen3_0_6b
python run.py generate --split B --model qwen2_5_coder_1_5b
python run.py assess --split B

# Spider replication
cd ../spider_replication_20261106
python run.py prepare
python run.py generate --model qwen3_0_6b
python run.py generate --model qwen2_5_coder_1_5b
python run.py score --model qwen3_0_6b
python run.py score --model qwen2_5_coder_1_5b
python run.py analyze

# hard distractors
cd ../../hard_distractor_20261108
python prepare_hard.py
python generate_hard.py qwen3_0_6b
python generate_hard.py qwen2_5_coder_1_5b
python evaluate_hard.py
python exact_dose.py
python analyze_leakage.py

# missing-column constructive audit
cd ../missing_column_audit_20261109
python prepare_audit.py
python generate_audit.py qwen3_0_6b
python generate_audit.py qwen2_5_coder_1_5b
python evaluate_audit.py

# unified E3 negative-result rerun
cd ../e3_rerun_20261107
python gen_e3.py qwen3_0_6b
python gen_e3.py qwen2_5_coder_1_5b
python score_e3_v2.py

# multi-seed order and Llama replication
cd ../reviewer_followup_20261110
python llama_experiment.py freeze
python llama_experiment.py generate k_a
python llama_experiment.py score k_a
python llama_experiment.py generate k_b
python llama_experiment.py score k_b
python llama_experiment.py generate dose_core
python llama_experiment.py score dose_core
python order_multiseed.py prepare
python order_multiseed.py generate --dataset bird --model qwen3_0_6b
python order_multiseed.py generate --dataset bird --model qwen2_5_coder_1_5b
python order_multiseed.py score --dataset bird --model qwen3_0_6b
python order_multiseed.py score --dataset bird --model qwen2_5_coder_1_5b
python order_multiseed.py generate --dataset spider --model qwen3_0_6b
python order_multiseed.py generate --dataset spider --model qwen2_5_coder_1_5b
python order_multiseed.py score --dataset spider --model qwen3_0_6b
python order_multiseed.py score --dataset spider --model qwen2_5_coder_1_5b
python order_multiseed.py analyze
python equivalence_analysis.py
```

The frozen JSON files retain original absolute paths only as provenance; the SHA-256 values, not those path strings, establish input identity. Generation is resumable, but a complete fresh replication should use a newly materialized `--fresh` runtime and follow the protocol order recorded in each experiment's `PROTOCOL.md`.

## 7. Evaluation controls

- Open SQLite databases read-only.
- Run with normal Python semantics; do not use `python -O`, because the archived research scripts use assertions for frozen-protocol invariants.
- Keep the original 30-second execution timeout.
- Count empty SQL, extraction failure, execution error, and timeout as incorrect.
- Use paired question-level bootstrap for matched interventions.
- For database-level dependence, also report database-cluster bootstrap intervals.
- Never select K on the B half.
- Keep BIRD official EX, Spider uniform set-execution, and Spider official execution as separate metrics.

Three BIRD gold queries exceed the official 30-second execution limit, and two Spider queries require byte-valued SQLite text because of legacy encoding. See `docs/EVALUATION_EDGE_CASES.md`; headline scores are intentionally not rewritten.

## 8. Expected coverage

`scripts/verify_artifact.py` records the expected row count for every frozen variant and prediction file. A full rerun is not complete until the generated JSONL has the same set of `variant_id` values as its frozen input.

