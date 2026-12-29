# VisibleSchema Pairs

This repository contains the evaluation artifact for **VisibleSchema Pairs**. It pairs displayed database fields with question-level outcomes to compare ordinary execution accuracy (EX) with visible-scope execution accuracy (VS-EX). The [current evaluation](visible-schema-pairs/) includes frozen scores, column lists, model-generated SQL predictions and records for the 88 disagreements.

The [BIRD B rerun](visible-schema-pairs/DATA.md) compares original and repeated scores in Table 27. The [checkpoint manifest](visible-schema-pairs/data/pinned_B_provenance.json) records the eight weight-file hashes.

The [additional checkpoint comparison](visible-schema-pairs/DATA.md) pairs 70,674 records against the original scores. See Table 28 and the per-condition output extended_comparison.csv.

## Hosted comparisons in Table 18

The [paired audit](visible-schema-pairs/DATA.md#hosted-comparisons-table-18) adds 3,438 API-B evaluations alongside the corresponding Flash variants. The CPU command checks 4,128 SQLite compilation records for the 6,876 predictions and reconstructs the strict scope scores. It also retains the earlier labels. Nineteen unresolved row identifiers and three unsupported function calls account for the 22 changes. None changes ordinary execution success.

The BIRD comparison uses five high-ranked additions versus one deletion. Spider uses random additions and the same predictions under two scorers. The [3,438 AI-generated API-B predictions](visible-schema-pairs/data/api_b_predictions.jsonl) include failed and length-limited responses. The CPU check verifies each extracted string against its [previously published SHA-256](visible-schema-pairs/data/api_b_scores.csv) and recomputes scope from saved reads and ordinary scores. See the [evaluation terms](visible-schema-pairs/RIGHTS.md) before reuse.

## Reproduce the paper tables on CPU

[Manuscript table map and Spider supplement](spider_retrieval/README.md#cpu-reproduction). The v1.2 output numbers 2, 3, 4, 5 and 6 correspond to current Tables 6, 2, 3, 4 and 5. For both datasets together, use the supplement's `fixed_cap_counts.csv` (Table 6) and `ranker_contrasts.csv` (Table 4).

From the repository root, with Python 3.10+ and its standard sqlite3 module, run

    python3 -I visible-schema-pairs/reproduce.py

The command checks file hashes, runs the auditor's synthetic tests, recomputes 23 numerical tables and verifies the examples in current Tables 2 and 12. Results appear in visible-schema-pairs/results/. No external packages, GPU, model downloads or database downloads are required for this check.

- [Reproduction guide and optional SQLite replay](visible-schema-pairs/README.md)
- [Record layout, splits and bootstrap settings](visible-schema-pairs/DATA.md)
- [Licenses, attribution and model notices](visible-schema-pairs/RIGHTS.md)
- [中文说明](README_CN.md)

The CPU command uses recorded scores. Re-executing SQL requires corresponding upstream databases. Original code is licensed under Apache-2.0. The question-aligned data are released under CC BY-SA 4.0 to the extent of the authors' rights. See the scoped notice for the distinction.

## Recover displayed table names for Spider D−1

The three small models share the same displayed schema for each Spider deletion input. To reconstruct it from v1.2, select the Spider `drop1` records in [dose_B_records.jsonl](visible-schema-pairs/data/dose_B_records.jsonl). Keep the ordered `schema_columns`. Left-join [read_events.jsonl](visible-schema-pairs/qwen14/read_events.jsonl) on `(dataset, split, question_id, arm)`, treating the question ID as a string. Add the event's `table_declarations` to the set of table names obtained from the qualified column names. Use an empty list when the event or field is absent. This lookup supplies the shared input schema. Each model's SQL and scores come from its own prediction record.

For Spider question **43** (`B`, `drop1`, database `concert_singer`), the displayed columns are `stadium.Capacity` and `stadium.Stadium_ID`. The matching event declares `concert` separately, so the visible tables are `stadium` and `concert`. Qwen3-0.6B generated `SELECT COUNT(*) FROM concert`. It reads the table without naming a column. Pass both table names as `visible_tables` when replaying the scope check. The archived ordinary and visible-scope scores for this prediction are both 1. Across this Spider cohort, 274 of 958 deletion inputs have a standalone table declaration.

## Verify the 88 SQL disagreements

With the original BIRD development databases in DB_ID/DB_ID.sqlite layout, run

    python3 -I visible-schema-pairs/reproduce.py --db-root /path/to/dev_databases

This additionally checks snapshot hashes, replays the 88 prediction/reference pairs on read-only databases and compares every result with the archived records. Model-generated SQL includes incorrect answers and is provided for evaluation.

## Earlier experimental archive

The original experiments, protocols, scripts and historical validation records remain in the repository for provenance. Their earlier commands and directory structure are documented below.

## Historical quick start

```bash
python3 scripts/verify_artifact.py
python3 scripts/rebuild_key_results.py
python3 scripts/build_manifest.py --verify
```

The first command performs an offline audit of required files, JSON/JSONL integrity, expected record counts, and headline values. It does not require a GPU or the BIRD/Spider databases. The second command reconstructs the compact paper-facing result table under `derived/`.

For generation or execution scoring, read `docs/FULL_REPRODUCTION.md` and copy `configs/paths.example.env` to a private machine-local configuration. Model weights and SQLite databases are intentionally not bundled because of size and upstream licensing.

The archived experiment scripts are immutable evidence. `scripts/materialize_runtime.py` creates a separate historical-layout working tree and patches machine-specific paths there, so reruns do not invalidate the recorded source hashes.

## Artifact map

- `experiments/01_BIRD_Core_Dose_GRAST/`: BIRD split, oracle dose curves, GRAST budget curve, single-seed order perturbation, deletion-only pruning, and nested Spider replication.
- `experiments/02_Hard_Distractor/`: semantic/hard distractor dose experiments.
- `experiments/03_Missing_Column_Audit/`: limited constructive missing-column audit. This is **not** the proposed full schema-faithful EX study.
- `experiments/04_E3_Unified_Rerun/`: E3 rerun under the unified generation/scoring engine.
- `experiments/05_Multiseed_and_Llama_Replication/`: BIRD/Spider multi-seed order tests, Llama-3.2-3B cross-family replication, and equivalence-bound analysis.
- `experiments/06_Adaptive_Schema_Repair/`: full-set automated visible-schema audit and a frozen one-regeneration repair pilot on 243 genuine GRAST retrieval failures.
- `experiments/07_Targeted_Repair_Followup/`: targeted repair ablation, unified re-evaluation of saved SQL, paired analysis by first-pass signal, and a frozen 120-question repair holdout.
- `data/`: frozen public metadata and upstream inputs needed to reconstruct interventions. Database files are not included.
- `third_party/`: snapshots of the scorer/generation helpers actually used. Their upstream licenses remain applicable.
- `docs/EXPERIMENT_INDEX.md`: status and evidence path for every experiment.
- `docs/PAPER_TO_ARTIFACT_MAP.md`: mapping from paper claims to auditable files.
- `docs/EVALUATION_EDGE_CASES.md`: BIRD timeout and Spider encoding cases discovered during server re-execution.

## Important scope statement

All reported conclusions are limited to the included datasets, prompts, models, seeds, and evaluation protocol. The BIRD development set is a public evaluation set, not a hidden test set. `experiments/06_Adaptive_Schema_Repair/` completes an automated SQLite-authorizer audit, but the broader two-annotator/denial study specified in `docs/PLANNED_SCHEMA_FAITHFUL_EX.md` remains planned and is not mislabeled as completed evidence.

## Release hygiene

This master archive preserves original server paths inside frozen provenance files. Before double-blind submission, use `docs/ANONYMIZATION.md`; do not upload the manuscript files, logs, or absolute-path provenance unchanged. Code is released under Apache-2.0 (`LICENSE`); author-generated per-question predictions and derived tables are released under CC BY-SA 4.0 (`DATA_LICENSE.md`). Upstream data/model terms are listed in `UPSTREAM_NOTICES.md`.

