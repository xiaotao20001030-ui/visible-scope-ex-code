# Revision experiments (2026-12-22)

This directory is the 2026-12-22 revision overlay: DeepSeek-V4-Flash large-open model, the 19 4090 output panels, full-BIRD A/O/R+5/H+5/D-1, P10-3 evidence end-to-end, and the new BM25-128 missing-column holdout.

## Key files

- `report/REPORT_2026-12-22_FINAL.md`: final experiment report.
- `results/scoring_output/panel_summary.csv`: machine-readable summary of the 19 outputs.
- `results/scoring_output/flash_summary.json`, `flash_bird_per_question.csv`, `flash_spider_per_question.csv`.
- `results/scoring_output/evidence_summary.json`, `evidence_per_question.csv`: P10-3.
- `results/scoring_output/new_missing_summary.json`, `new_missing_per_question.csv`: independent BM25-128 missing cohort.
- `new_missing_bm25/`: frozen cohort, base, initial predictions, repaired predictions.
- `predictions/panels_19_4090/*.out`: raw predictions for the 19 panels.
- `predictions/deepseek_flash_full.jsonl`: raw Flash predictions.
- `inputs/`: new variants used by the posterior panels.
- `scripts/`: scoring scripts; they contain archived server paths and are provenance copies, not path-independent entry points.

## New missing validation

BIRD B GRAST256 has 125 missing questions, all used by the existing 486-pair cohort; there is no unused same-retrieval missing question. The new independent cohort uses BM25-128, excludes the 243 pilot and 120 fresh_complete questions, and freezes 120 of the remaining 381 by salt `20261222-bm25-128-missing-B-v1`.

Results: targeted/expand improve visible compliance over retry (Coder significant, Qwen marginal), but targeted is not superior to expand; see report section 8. This qualifies the earlier "targeted is best" claim.

## Reproduction

The full archived execution/scoring environment is the master package. Paths in `scripts/followup_bm25.py` point to the archived server layout; use the master's `scripts/materialize_runtime.py` conventions when re-running. The overlay is for audit and table rebuilding; no new model inference is required for the per-question scores.

Code: Apache-2.0. Per-question predictions and derived tables: CC BY 4.0. Upstream terms: `UPSTREAM_NOTICES.md`.
