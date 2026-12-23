# Paper claim to artifact map

| Paper-facing claim | Audit file(s) | Notes |
|---|---|---|
| Missing one gold-used column is more costly than adding five random columns under the frozen BIRD protocol | `experiments/01_BIRD_Core_Dose_GRAST/results/dose_summary.json`; `dose_per_question.json` | Report separately by model; preserve confidence intervals and exact-dose subset. |
| The asymmetry also holds for a non-Qwen small model | `experiments/05_Multiseed_and_Llama_Replication/results/dose_core_summary.json` | Llama-3.2-3B: +5 = -2.54 pp, -1 = -14.28 pp relative to oracle. |
| Hard distractors are more damaging than random distractors | `experiments/02_Hard_Distractor/results/summary.json`; `per_question.json` | Do not generalize beyond the implemented hard-negative construction. |
| GRAST K is chosen only on A and reported on B | `experiments/01_BIRD_Core_Dose_GRAST/results/k_a_summary.json`; `selected_k.json`; `k_b_summary.json` | Qwen3-0.6B selects K=8; Qwen2.5-Coder-1.5B selects K=16. |
| Column order has no stable average effect under repeated seeds | `experiments/05_Multiseed_and_Llama_Replication/results/order_multiseed_summary.json` | Report mean, sample SD, question bootstrap, and database-cluster bootstrap. |
| E3 does not yield a stable improvement under a unified engine | `experiments/04_E3_Unified_Rerun/e3_v2_summary.json` | Point estimates are slightly positive; both 95% intervals cover zero. Do not call this a negative effect. |
| Deletion-only pruning has no stable benefit | `experiments/01_BIRD_Core_Dose_GRAST/pruning/results/B_summary.json`; `experiments/05_Multiseed_and_Llama_Replication/results/equivalence_summary.json` | Present as a bounded negative result, not a contribution of a new method. |
| Spider trends and scorer robustness | `experiments/01_BIRD_Core_Dose_GRAST/spider_replication_20261106/summary.json`; `official_spider/summary.json`; `official_scorer_audit.json` | Keep uniform set-execution and official Spider scores distinct. |
| Some officially correct hidden-column cases are not schema-faithful | `experiments/03_Missing_Column_Audit/results/summary.json`; `case_audit.json` | This is a selected, conditioned audit. It does not estimate global prevalence. |
| Automated full-set visible-schema audit | `experiments/06_Adaptive_Schema_Repair/results/visible_schema_audit/*/grast256/summary.json`; `cases.jsonl` | 3/182 Qwen3-0.6B and 19/365 Coder-1.5B officially correct predictions authorize at least one hidden physical-column read. This is automated, not a two-annotator study. |
| One-step repair pilot gives a positive but not stable held-out signal | `experiments/06_Adaptive_Schema_Repair/results/final_report.json`; `per_question_results.jsonl`; `INDEPENDENT_VERIFICATION.json` | On B retrieval failures, gated repair is +1.20 pp pooled (cluster CI [0.00, 3.49]), with 3 rescues and 0 harms. It does not beat always patching and has no 0.6B EX gain. |

Any number copied into the manuscript should point to one of these machine-readable files. Regenerate the compact table with `python3 scripts/rebuild_key_results.py` before revising the paper.

