# Reproducibility Package: Asymmetric Schema-Selection Error Costs

This is the public-release candidate for the paper tentatively titled **“Asymmetric Error Costs of Schema Selection for Small Language Models in Text-to-SQL.”** It consolidates frozen protocols, intervention inputs, model predictions, official execution scores, analysis code, and the current manuscript snapshot.

The artifact follows common CCF/DB/NLP reproducibility practice: frozen inputs and seeds, question-level outputs, paired uncertainty estimates, official scorer snapshots, exact environment notes, checksums, and an explicit separation between completed evidence and planned work. CCF does not prescribe one universal repository layout; this package is therefore organized for reviewer audit and independent reruns.

For the exact-dose follow-up, matched-length SQL examples, and a rebuild of the main paper figure from per-question scores, see [the follow-up reproduction guide](docs/EXACT_DOSE_FOLLOWUP.md).

[Fixed-budget swap follow-up](experiments/08_Fixed_Budget_Swap/README.md) extends the analyses to one-slot replacements on retrieved GRAST schemas.

[English KDD review sources](paper/kdd_review_20261208/README.md) include the held-out prompt activation and caching audit and visible-scope estimates. The [graduation thesis prototype](thesis_method_20261208/README.md) includes an editable chapter, source, and an offline demonstration.

## Quick start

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
- `paper/`: current Chinese manuscript snapshot and its builder.
- `docs/EXPERIMENT_INDEX.md`: status and evidence path for every experiment.
- `docs/PAPER_TO_ARTIFACT_MAP.md`: mapping from paper claims to auditable files.
- `audit_20261112/AUDIT_REPORT_CN.md`: independent code/data/database audit, fixes, edge cases, and public-release blockers.
- `docs/EVALUATION_EDGE_CASES.md`: BIRD timeout and Spider encoding cases discovered during server re-execution.

## Important scope statement

All reported conclusions are limited to the included datasets, prompts, models, seeds, and evaluation protocol. The BIRD development set is a public evaluation set, not a hidden test set. `experiments/06_Adaptive_Schema_Repair/` completes an automated SQLite-authorizer audit, but the broader two-annotator/denial study specified in `docs/PLANNED_SCHEMA_FAITHFUL_EX.md` remains planned and is not mislabeled as completed evidence.

## Release hygiene

This master archive preserves original server paths inside frozen provenance files. Before double-blind submission, use `docs/ANONYMIZATION.md`; do not upload the manuscript files, logs, or absolute-path provenance unchanged. Code is released under Apache-2.0 (`LICENSE`); author-generated per-question predictions and derived tables are released under CC BY-SA 4.0 (`DATA_LICENSE.md`). Upstream data/model terms are listed in `UPSTREAM_NOTICES.md`.

