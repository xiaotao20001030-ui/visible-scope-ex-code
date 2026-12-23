# Experiment index and completion status

| ID | Experiment | Dataset / model | Status | Primary evidence |
|---|---|---|---|---|
| E0 | Frozen protocol, database-stratified A/B split, oracle column labels | BIRD dev, 1,534 | Complete | `experiments/01_BIRD_Core_Dose_GRAST/PROTOCOL.md`, `split_and_labels.json`, `frozen.json` |
| E1 | Single-seed schema-line order perturbation | BIRD; two Qwen models | Complete | `results/noise_summary.json`, `results/noise_per_question.json` |
| E2 | Random distractor dose (+5/+10/+20/+50) and gold-column removal (-1/-2/-4) | BIRD; two Qwen models | Complete | `dose.jsonl`, `predictions/dose/`, `results/dose_summary.json`, `results/dose_per_question.json` |
| E3 | GRAST K budget curve; choose K on A, report once on B | BIRD; two Qwen models | Complete | `k_candidates.jsonl`, `results/k_a_summary.json`, `selected_k.json`, `results/k_b_summary.json` |
| E4 | Deletion-only pruning | BIRD A/B; two Qwen models | Complete negative result | `pruning/PROTOCOL.md`, `pruning/results/A_summary.json`, `pruning/results/B_summary.json` |
| E5 | Spider full dose replication and original-scorer audit | Spider dev, 1,034; two Qwen models | Complete | `spider_replication_20261106/summary.json`, `official_spider/summary.json`, `official_scorer_audit.json` |
| E6 | Hard/semantic distractor dose | BIRD A half; two Qwen models | Complete | `experiments/02_Hard_Distractor/results/summary.json`, `per_question.json` |
| E7 | Constructive audit after hiding a gold column | BIRD selected pairs; two Qwen models | Complete, limited audit | `experiments/03_Missing_Column_Audit/results/summary.json`, `case_audit.json` |
| E8 | E3 under the same generation/scoring engine | BIRD dev; two Qwen models | Complete, no stable gain | `experiments/04_E3_Unified_Rerun/e3_v2_summary.json` |
| E9 | Multi-seed column-order sensitivity | BIRD 5 seeds, Spider 3 seeds; two Qwen models | Complete | `experiments/05_Multiseed_and_Llama_Replication/results/order_multiseed_summary.json` |
| E10 | Cross-family replication | BIRD; Llama-3.2-3B-Instruct | Complete | `results/dose_core_summary.json`, `k_a_summary.json`, `k_b_summary.json` |
| E11 | Equivalence-bound analysis | BIRD; archived E3/pruning outcomes | Complete | `EQUIVALENCE_PROTOCOL.md`, `results/equivalence_summary.json` |
| E12 | Full schema-faithful EX / hidden-column denial study | BIRD selected or full set | **Planned, not complete** | `docs/PLANNED_SCHEMA_FAITHFUL_EX.md` |
| E13 | Automated visible-schema/physical-column audit | BIRD dev, 1,534; two Qwen models | Complete automated audit | `experiments/06_Adaptive_Schema_Repair/results/visible_schema_audit/` |
| E14 | One-regeneration adaptive schema-repair pilot | 243 GRAST retrieval failures; two Qwen models | Complete, positive but not stable | `experiments/06_Adaptive_Schema_Repair/results/final_report.json`, `TEACHER_REPORT_CN.md`, `INDEPENDENT_VERIFICATION.json` |
| E15 | Targeted repair follow-up and complete-schema safety check | 243 archived omissions and 120 newly evaluated BIRD dev questions with complete reference-column coverage; two Qwen models | See report for results and scope | `experiments/07_Targeted_Repair_Followup/README.md`, `results/REPORT_CN.md`, `results/per_question.jsonl` |
| E16 | Unified repair re-evaluation, first-pass signal analysis, and frozen holdout | E15 saved predictions and 120 previously unreviewed BIRD dev B questions with complete reference-column coverage; two Qwen models | See the updated report for scope and paired outcomes | `experiments/07_Targeted_Repair_Followup/results/unified_recheck/REPORT_CN.md`, `fresh_holdout_20261124/manifest.json`, `fresh_holdout_20261124/unified_recheck/results/summary.json` |

## Completion criteria used here

“Complete” means that the package contains the frozen protocol, generated predictions, per-question or per-seed scores, and a summary file with the expected coverage. It does not mean the evidence is sufficient for every possible paper claim. Negative results are kept as negative results and are not presented as method improvements.

