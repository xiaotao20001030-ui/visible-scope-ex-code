# KDD 2027 DB 修订实验补充（最终版，2026-12-22）

本文件记录 2026-12-22 新增实验的评分结果。19 个 4090 输出已全部评分，P10-3 的 7B 端到端生成与评分也已完成。按用户要求，未运行闭源前沿模型。

## 1. DeepSeek-V4-Flash（大号开放权重模型，P5-3）

BIRD B，n=761，ordinary / visible 正确数：

| 臂 | Ordinary | VS-EX |
|---|---:|---:|
| O | 510 | 509 |
| R+5 | 482 | 480 |
| H+5 | 458 | 457 |
| D-1 | 367 | 43 |

- R+5 − D-1：ordinary 15.11pp，visible 57.42pp
- H+5 − D-1：ordinary 11.96pp，visible 54.40pp

Spider，n=958，ordinary / visible：

| Scorer | O | R+5 | D-1 | R+5−D-1 ordinary | R+5−D-1 visible |
|---|---:|---:|---:|---:|---:|
| Original | 486/486 | 479/478 | 305/14 | 18.16pp | 48.43pp |
| Unified | 752/752 | 743/741 | 492/40 | 26.20pp | 73.17pp |

Flash 模型版本：DeepSeek-V4.1-Flash-1214；`deepseek-v4-flash` API，thinking disabled，temperature 0，max_tokens 1024，seed 20261019。

## 2. BIRD full 面板（P3-3）

A 半 H+5 已评分完成，与 B 半 H+5 合并：

| 模型 | A H+5 | B H+5 | Full BIRD H+5 |
|---|---:|---:|---:|
| Qwen3-0.6B | 107/107 | 108/108 | 215/215 |
| Coder-1.5B | 203/203 | 230/230 | 433/433 |
| Llama-3B | 212/212 | 201/201 | 413/413 |
| Coder-7B | 415/415 | 381/381 | 796/796 |

A 半 D-1 已全部完成：Qwen3-0.6B 75/12、Coder-1.5B 180/20、Llama-3B 143/28、Coder-7B 302/25（n=760）。

Full BIRD（A+B，n=1521）H+5 与 D-1：

| 模型 | H+5 ordinary/visible | D-1 ordinary/visible | H+5−D-1 ordinary | H+5−D-1 visible |
|---|---:|---:|---:|---:|
| Qwen3-0.6B | 215/215 | 157/34 | 3.81pp | 11.90pp |
| Coder-1.5B | 433/433 | 382/45 | 3.35pp | 25.51pp |
| Llama-3B | 413/413 | 301/57 | 7.36pp | 23.41pp |
| Coder-7B | 796/796 | 610/61 | 12.23pp | 48.32pp |

## 2a. full BIRD R+5 与 R+5−D-1

A 半 R+5 已与 B 半合并（n=1,521）：

| 模型 | A R+5 | B R+5 | Full R+5 | Full D-1 | R+5−D-1 ordinary | R+5−D-1 visible |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 123/122 | 140/139 | 263/261 | 157/34 | 6.97pp | 14.92pp |
| Coder-1.5B | 234/227 | 254/245 | 488/472 | 382/45 | 6.97pp | 28.07pp |
| Llama-3B | 226/224 | 254/251 | 480/475 | 301/57 | 11.77pp | 27.48pp |
| Coder-7B | 457/447 | 417/413 | 874/860 | 610/61 | 17.36pp | 52.53pp |

Full BIRD（n=1,521）四臂 O / R+5 / H+5 / D-1：

| 模型 | O | R+5 | H+5 | D-1 |
|---|---:|---:|---:|---:|
| Qwen3-0.6B | 291/291 | 263/261 | 215/215 | 157/34 |
| Coder-1.5B | 586/583 | 488/472 | 433/433 | 382/45 |
| Llama-3B | 519/519 | 480/475 | 413/413 | 301/57 |
| Coder-7B | 903/898 | 874/860 | 796/796 | 610/61 |

A 半 O 已补齐，P3-3 的四臂 full BIRD 已完整。

## 2b. explicit prompt 对照（P3-5）

BIRD B drop1，n=761；与未加额外指令的 B drop1 对照：

| 模型 | B drop1 ordinary/visible | explicit ordinary/visible |
|---|---:|---:|
| Qwen3-0.6B | 82/22 | 82/19 |
| Coder-1.5B | 202/25 | 198/22 |
| Llama-3B | 158/29 | 145/30 |
| Coder-7B | 308/36 | 299/37 |

显式加入“只用出示列”的强指令没有提高整体合规；普通 EX 反而略低。

## 3. K 选择（P7-1）

K 三个模型已全部完成，见下表。


BIRD B，n=767：

| 模型 | K | Ordinary | VS-EX |
|---|---:|---:|---:|
| Qwen3-0.6B | 32 | 97 | 95 |
| Coder-1.5B | 24 | 185 | 175 |
| Llama-3B | 64 | 199 | 198 |

## 3b. swap 与 order（P6-5、P3-8）

swap 为 BIRD B 的非必需列单槽替换（351 题 × 2 臂）；order 为 A+B 1,534 题的列序对照：

| 面板 | 模型 | 臂 | Ordinary | Visible |
|---|---|---|---:|---:|
| swap | Qwen3-0.6B | random | 19.94 | 19.66 |
| swap | Qwen3-0.6B | hard | 19.94 | 19.66 |
| swap | Coder-1.5B | random | 32.76 | 32.76 |
| swap | Coder-1.5B | hard | 33.62 | 33.62 |
| order | Llama-3B | base | 23.79 | 22.88 |
| order | Llama-3B | shuffle | 23.79 | 23.01 |
| order | Coder-7B | base | 47.39 | 44.92 |
| order | Coder-7B | shuffle | 47.07 | 44.26 |

order 的 Llama 差异 0.00 ordinary / +0.13 visible，7B 差异 −0.32 / −0.66，均在论文 ±1.50/±2.22 的判定范围内。swap 的 hard − random 在 Qwen 上为 0.00，在 Coder 上仅 +0.86 ordinary，未显示困难干扰列的稳定优势。

## 3c. P7-2/P7-3 缺列队列（486 对 A+B）

现有 07_Targeted_Repair_Followup 的 486 对 A+B（A 236 + B 250）正式随访结果：

| 臂 | Ordinary | Visible |
|---|---:|---:|
| first | 27 | 6 |
| retry | 28 | 5 |
| expand | 30 | 10 |
| always_patch（targeted） | 32 | 31 |

该队列已大于论文附录的 125 题 B 队列，并按固定规则重放了 retry/expand/targeted；但它是已有随访队列，不是本轮新生成。若要求全新前瞻队列，才需要再跑。

## 4. Spider BM25 hard+5（P5-5）

n=958；original / unified：

| 模型 | Original ordinary | Original visible | Unified ordinary | Unified visible |
|---|---:|---:|---:|---:|
| Qwen3-0.6B | 298 | 298 | 397 | 395 |
| Coder-1.5B | 437 | 437 | 578 | 572 |
| Llama-3B | 407 | 401 | 567 | 559 |

## 5. P10-3 evidence 检索（检索层面）

现有 `retrieval/evidence.csv`（BIRD B，BM25；比较 question-only 与 question+evidence）：

| 预算 | n | complete_Q | complete_QE | omitted_Q | omitted_QE | wins | losses |
|---|---:|---:|---:|---:|---:|---:|---:|
| 128 | 767 | 180 | 269 | 1985 | 1566 | 101 | 12 |
| 256 | 767 | 279 | 378 | 1444 | 1032 | 104 | 5 |

BM25+evidence 变体已按 token cap 构建 1,534 条（767 题 × 128/256），7B 端到端生成与评分均已完成：

| 预算 | 检索 | Ordinary | Visible | Reference complete |
|---|---:|---:|---:|---:|
| 128 | BM25 (question) | 204 | 122 | 180 |
| 128 | BM25+evidence | 232 | 182 | 267 |
| 256 | BM25 (question) | 248 | 164 | 279 |
| 256 | BM25+evidence | 280 | 223 | 378 |

加入 evidence 后，ordinary 提升 +28/+32，visible 提升 +60/+59，reference complete 提升 +87/+99（128/256）。端到端结果与检索层面的 `evidence.csv`（180→269、279→378）一致。

## 6. 最终状态

- 19 个 4090 输出已全部评分
- P10-3 evidence 端到端完成
- Flash 大号开放权重模型完成
- 闭源前沿模型按用户要求未运行


## 7. 部分机器可读汇总

已完成面板的按模型/臂汇总见 `scoring_output/panel_summary.csv`（当前包含 A_H5、A_D1、explicit、K、swap、order、Spider BM25 hard 全部已完成面板）。


## 8. 新漏列题独立验证（同数据集、新题、跨检索器：BIRD B，BM25-128，120 题）

BIRD B 在 GRAST256 下的 125 个漏列题已经全部在现有 486 对里；本轮在**同一数据集**上抽取**新题**并换成 BM25-128 检索，构成**跨检索器**独立验证，排除 243 个 pilot 漏列题和 120 个 fresh_complete 后，从 381 个未用漏列题中按哈希抽 120 题，队列冻结为 `new_missing_bm25_128`（salt `20261222-bm25-128-missing-B-v1`）。模型为 Qwen3-0.6B / Coder-1.5B，沿用 retry / expand / targeted 规则。

n=120，ordinary / visible：

| 模型 | first | retry | expand | targeted (always_patch) | distinct |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 5 / 2 | 5 / 2 | 8 / 8 | 9 / 8 | 9 / 9 |
| Coder-1.5B | 16 / 2 | 15 / 2 | 25 / 20 | 20 / 20 | 21 / 21 |

配对检验（targeted vs retry，visible）：Qwen3 7 wins / 1 loss，exact p≈0.070；Coder 18 wins / 0 losses，p≈1e-5。targeted vs expand 的 visible 在两者均为 0 wins / 0 losses（Qwen 8 vs 8；Coder 20 vs 20），ordinary 上 Coder 的 targeted 反而 2 wins / 7 losses（p≈0.18）。

因此独立验证只部分复现：**targeted/expand 比 retry 提高可见合规**（Coder 显著，Qwen 边缘），但**没有复现“targeted 优于 expand”**；在 ordinary 上 Coder 的 expand 甚至更好。原“targeted 最好”的结论应改写为依赖检索/队列的条件性结论。

三类迁移（ordinary 的错→对、对→错；以及首轮答对但隐藏、补列后才合规）：

| 模型 | 臂 | 错→对 | 对→错 | 首轮答对但隐藏 | 补列后合规 |
|---|---|---:|---:|---:|---:|
| Qwen3-0.6B | retry | 0 | 0 | 3 | 0 |
| Qwen3-0.6B | expand | 5 | 2 | 3 | 2 |
| Qwen3-0.6B | targeted | 6 | 2 | 3 | 2 |
| Coder-1.5B | retry | 0 | 1 | 14 | 0 |
| Coder-1.5B | expand | 9 | 0 | 14 | 11 |
| Coder-1.5B | targeted | 5 | 1 | 14 | 13 |

首轮配置为 BM25-128、Qwen/Coder、同一 `build_budget_prompt`；归档中没有配置一致的 Qwen/Coder BM25-128 首轮预测，因此没有可复用的首轮预测，按同配置生成了 120 条/模型。冻结题单、salt、种子、臂、token cap、模型和白名单哈希见 `new_missing_bm25/frozen_manifest.json`。
