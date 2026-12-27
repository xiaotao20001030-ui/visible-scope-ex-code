# VisibleSchema Pairs 复现实验

在仓库根目录执行

    python3 -I visible-schema-pairs/reproduce.py

使用 Python 3.10 及以上版本和标准库 sqlite3。脚本在 CPU 上校验文件哈希，运行审计器测试，按照逐题评分复算 23 张数值表，核对表 3 和表 12 的案例。结果写入 visible-schema-pairs/results/。原始数据库仅在重放 SQL 时需要。

[复算说明](visible-schema-pairs/README.md) · [数据说明](visible-schema-pairs/DATA.md) · [许可与署名](visible-schema-pairs/RIGHTS.md)

表 18 新增 API-B 的 3,438 条逐题评分，与 Flash 在相同题目和展示列上配对。BIRD 的 761 题比较高排名干扰列与删列，Spider 的 958 题比较随机干扰列与删列。两种 Spider 评分共用一批预测。代码从 4,128 条编译记录复算严格可见域评分，保留旧标签和 22 条改判的原因。19 条行标识符无法解析，3 条涉及不支持的函数，均未改变普通执行评分。

[API-B 的 3,438 条 AI 生成预测](visible-schema-pairs/data/api_b_predictions.jsonl)保留评分时提取的原文，含失败及截断输出。复算脚本通过数据集和变体编号关联[原始哈希与评分](visible-schema-pairs/data/api_b_scores.csv)，逐条验证 SHA-256，再用已有评分和读列记录复算表 18。独立执行预测需另备数据库和相应评测器。详见[使用范围](visible-schema-pairs/RIGHTS.md)。

表 27 并排报告 BIRD B 的原始和复跑结果。四模型各有 1,522 条评分，权重哈希见[运行清单](visible-schema-pairs/data/pinned_B_provenance.json)。

其他逐题记录包含 Qwen、Llama 和 DeepSeek 生成的 SQL，包括错误答案。提供 BIRD 原始数据库目录后，可验证 88 条分歧的集合、重复行和排序结果。

    python3 -I visible-schema-pairs/reproduce.py --db-root /path/to/dev_databases

表 28 汇总另外 70,674 条复跑记录，按条件拆分的对照表见复算输出 extended_comparison.csv。

复算输出 rerun_decisions.csv 列出开发集选出的 K、留出集已有配置、可配对的胜负数和首轮 SQL 变化数。Qwen3 和 Llama 的留出集缺少 K=24。补列第二轮沿用归档的首轮 SQL 和反馈。

## 早期实验归档


本目录是论文《小型语言模型 Text-to-SQL 任务中模式选择的非对称错误成本分析》的早期实验归档。它把之前分散在服务器和本地的冻结协议、干预输入、模型预测、官方执行评分、统计脚本和论文快照放到了一起。

三模型精确剂量补实验、近等长逐题案例和主图复现命令见 [本轮复现说明](docs/EXACT_DOSE_FOLLOWUP.md)。

[真实 GRAST 固定预算换列实验](experiments/08_Fixed_Budget_Swap/REPORT_CN.md)包含本轮结果、逐题预测与复现命令。

## 先做三件事

```bash
python3 scripts/verify_artifact.py
python3 scripts/rebuild_key_results.py
python3 scripts/build_manifest.py --verify
```

- 第一条会检查必需文件、JSON/JSONL 可读性、逐题记录数、变体 ID 唯一性和论文主要数字，不需要 GPU。
- 第二条从归档结果重建 `derived/key_results.csv` 和 `derived/key_results.md`。
- 第三条核对全包 SHA-256 清单。

## 目录标注

1. `01_BIRD_Core_Dose_GRAST`：BIRD A/B 划分、oracle 加列/漏列剂量曲线、GRAST K 曲线、单种子列序扰动、只删不加剪枝，以及子目录中的 Spider 复现。
2. `02_Hard_Distractor`：困难干扰列剂量实验。
3. `03_Missing_Column_Audit`：现有的有限构造性漏列审计。
4. `04_E3_Unified_Rerun`：E3 在统一生成和评分引擎下的重跑。
5. `05_Multiseed_and_Llama_Replication`：BIRD/Spider 多随机种子列序实验、Llama-3.2-3B 跨模型家族复现、等价界分析。
6. `06_Adaptive_Schema_Repair`：1,534 题自动可见-schema 物理列审计，以及 243 道真实 GRAST 漏列题上的一次再生成修补预实验。

## 能复现到什么程度

- **立即可复核**：所有已保存的逐题预测、官方评分、汇总表、置信区间和图表。
- **准备数据库后可重评**：BIRD/Spider 执行准确率。
- **准备数据库和模型后可从头生成**：Qwen3-0.6B、Qwen2.5-Coder-1.5B-Instruct 和 Llama-3.2-3B-Instruct 预测。

模型权重和 SQLite 数据库未复制进包，原因是体积和上游授权；路径、版本、哈希和准备方法已写入 `docs/FULL_REPRODUCTION.md`。

## 状态边界

`06_Adaptive_Schema_Repair` 已完成 SQLite authorizer 自动审计，但它仍不等于后续拟议的“schema-faithful EX + 双人标注 + 禁用隐藏列解码”完整研究。双人标注等环节尚未完成，状态仍按 `docs/PLANNED_SCHEMA_FAITHFUL_EX.md` 记录，不冒充为现有证据。

