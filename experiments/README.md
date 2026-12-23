# Experiment directory guide

The numbered directories preserve execution dependencies while giving each experimental block a stable paper-facing name.

- `01_BIRD_Core_Dose_GRAST/`
  - main BIRD dose and GRAST experiments;
  - `pruning/` is the deletion-only negative result;
  - `spider_replication_20261106/` is the full Spider replication and scorer audit.
- `02_Hard_Distractor/`: hard-negative dose construction, predictions, scores, and leakage case analysis.
- `03_Missing_Column_Audit/`: selected-pair constructive audit after hiding a gold-used column.
- `04_E3_Unified_Rerun/`: GRAST@256 versus E3@256 under a common generation/scoring engine.
- `05_Multiseed_and_Llama_Replication/`: repeated order seeds, Llama cross-family replication, and equivalence analysis.
- `06_Adaptive_Schema_Repair/`: read-only physical-column audit plus a one-step schema-repair pilot with A-only gate selection and held-out B reporting.
- `07_Targeted_Repair_Followup/`: paired review of targeted versus rank-based expansion, one frozen change to same-name candidate ordering, and a new held-out safety check on 120 questions with complete reference-column coverage.

- `08_Fixed_Budget_Swap/`: matched same-table random and ranked single-column substitutions on real GRAST schemas at frozen model-specific budgets.

- `09_Visible_Scope_Appendix/`: ordinary-to-visible-scope score reanalysis from archived BIRD SQL, the fixed-budget contrast and verification of the holdout prompts and caching logs.

Each experiment keeps its own frozen protocol and original logs where available. Do not pool metrics from BIRD official EX, Spider uniform set execution, and Spider official execution without labeling the scorer.

