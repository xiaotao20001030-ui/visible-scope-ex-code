# 难干扰对照协议 · 2026-11-08

## 目的

检验“GRAST 打分高但不在 gold 里的列”是否比随机同库非 gold 列更难。若高分组造成的 EX 损失显著大于随机组，说明 GRAST 分数与“查询必需列”之间存在系统性错位；若两者相近，则说明小模型对干扰列的敏感度不取决于检索分数，主结论仍成立。

## 数据与选择

- 只用 BIRD dev 的 B 分片（767 题），与主实验的模型选择隔离。
- gold 列沿用 `schema_analysis_20261105/split_and_labels.json` 的 SQLite authorizer oracle 标签。
- 排序沿用冻结的 GRAST e38 `grast_e38_20261103/rankings/runA.jsonl` 的 `ranked_columns`。
- `hardadd{n}`：按排序从高到低取前 n 个非 gold 列，加入 oracle schema；n = 5, 10, 20, 50。
- `lowadd{n}`：按排序从低到高取前 n 个非 gold 列，作为分数梯度对照；n = 5, 10。
- `sameadd{n}`：只从含 gold 列的表里随机取 n 个非 gold 列（固定 seed），作为“同表随机”对照，用来分离“GRAST 高分”与“同表语义接近”；n = 5, 10, 20, 50。
- 若可用非 gold 列不足 n，取全部并记录 `actual`；保留全部题，报告实际剂量与饱和数。
- 列渲染与 `schema_analysis_20261105/prepare.py` 完全一致（按列名排序、保留 table-only 标记和 SQLite 虚拟列），因此同一道题的随机加列臂（`dose.jsonl` 的 `add{n}`）可直接作为配对对照。

## 生成与评分

- 两个冻结模型：Qwen3-0.6B、Qwen2.5-Coder-1.5B-Instruct。
- vLLM 0.10.2、FP16、贪心、seed 20261019、最多 1024 token、关闭 thinking。
- BIRD 官方执行评测，30 秒超时，数据库只读；空 SQL、执行错误均按错误计。
- 主比较：`hardadd{n}` vs 同题 `oracle`；`hardadd{n}` vs 同题 `add{n}`（随机干扰）；`lowadd{n}` vs `hardadd{n}`。
- 配对 bootstrap 2,000 次，seed 20261105，报告 95% 区间、胜/负题数、翻转题数。

## 解释边界

- 高分组仍可能混入与 gold 同表的列，需报告同表比例，不能把差异全部归因于“语义相似”。
- 本实验只改列集合，不改问题、证据、列文本和顺序规则。
- 结果用于解释检索分数与执行收益的错位，不作为新的 schema 选择方法。

## 提示长度敏感性分析 · 2026-12-06

复用主图的 761 道 BIRD B 组共同题和归档执行评分。根据原始提示构建器重建随机加 5 列与困难加 5 列的完整输入，包括聊天模板和生成前缀。使用原实验的 Transformers 4.55.4，核对模型及 tokenizer 配置的归档哈希，校验官方 tokenizer 文件的固定版本。长度为未补齐的输入 token 数。

补充分析在查看结果前固定绝对长度差阈值 0、5、10、20 token，以 10 token 为主要限制。各子集保留同题配对。区间按数据库成组 Bootstrap 重采样 10,000 次，seed 为 20261206。长度阈值只用于随机与困难两个加列条件。限制后的比较描述保留子集，且不分解列内容与长度的因果效应。

用同版本的 Transformers 及兼容的 tokenizers（本次为 0.21.4），在本目录运行：

```bash
python analyze_prompt_length.py --qwen3-tokenizer /path/to/Qwen3-0.6B \
  --coder-tokenizer /path/to/Qwen2.5-Coder-1.5B-Instruct \
  --output-dir results/prompt_length_audit_20261206
```

分词器可取自 Hugging Face 的 `Qwen/Qwen3-0.6B`（`c1899de289a04d12100db370d81485cdf75e47ca`）和 `Qwen/Qwen2.5-Coder-1.5B-Instruct`（`2e1fd397ee46e1388853d2af2c993145b0f1098a`）。只需 `config.json`、`tokenizer_config.json` 和 `tokenizer.json`。逐题记录与区间见 [per_question.csv](results/prompt_length_audit_20261206/per_question.csv) 和 [summary.json](results/prompt_length_audit_20261206/summary.json)。
