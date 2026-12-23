# Reconstructed key results

| Experiment | Dataset | Model | Condition | n | EX (%) | Delta (pp) | 95% CI (pp) |
|---|---|---|---:|---:|---:|---:|---:|
| random_dose | BIRD-dev | Qwen3-0.6B | oracle | 1534 | 19.43 | 0.00 | [0.00, 0.00] |
| random_dose | BIRD-dev | Qwen3-0.6B | add5 | 1534 | 17.73 | -1.69 | [-3.19, -0.26] |
| random_dose | BIRD-dev | Qwen3-0.6B | drop1 | 1534 | 10.23 | -9.19 | [-10.76, -7.56] |
| random_dose | BIRD-dev | Qwen2.5-Coder-1.5B | oracle | 1534 | 38.33 | 0.00 | [0.00, 0.00] |
| random_dose | BIRD-dev | Qwen2.5-Coder-1.5B | add5 | 1534 | 31.75 | -6.58 | [-8.48, -4.56] |
| random_dose | BIRD-dev | Qwen2.5-Coder-1.5B | drop1 | 1534 | 24.84 | -13.49 | [-15.45, -11.54] |
| hard_distractor | BIRD-dev-B | Qwen3-0.6B | hardadd5 | 767 | 14.08 | -5.61 | [-7.82, -3.52] |
| hard_distractor | BIRD-dev-B | Qwen2.5-Coder-1.5B | hardadd5 | 767 | 29.99 | -9.00 | [-11.86, -6.13] |
| cross_family | BIRD-dev | Llama-3.2-3B | oracle | 1534 | 33.90 | 0.00 | [0.00, 0.00] |
| cross_family | BIRD-dev | Llama-3.2-3B | add5 | 1534 | 31.36 | -2.54 | [-4.50, -0.59] |
| cross_family | BIRD-dev | Llama-3.2-3B | drop1 | 1534 | 19.62 | -14.28 | [-16.49, -12.06] |
| exact_dose_followup | BIRD-dev-B | Llama-3.2-3B | add5-vs-hardadd5 | 761 | 33.38 | 6.96 | [4.12, 9.36] |
| exact_dose_followup | BIRD-dev-B | Llama-3.2-3B | hardadd5-vs-drop1 | 761 | 26.41 | 5.65 | [1.15, 9.80] |
| exact_dose_followup | BIRD-dev-B | Llama-3.2-3B | add5-vs-drop1 | 761 | 33.38 | 12.61 | [7.01, 17.06] |
| e3_unified | BIRD-dev | Qwen3-0.6B | E3@256-vs-GRAST@256 | 1534 | 12.45 | 0.59 | [-0.26, 1.43] |
| e3_unified | BIRD-dev | Qwen2.5-Coder-1.5B | E3@256-vs-GRAST@256 | 1534 | 24.51 | 0.72 | [-0.52, 1.83] |

Machine-readable source paths are recorded in `key_results.csv`.
