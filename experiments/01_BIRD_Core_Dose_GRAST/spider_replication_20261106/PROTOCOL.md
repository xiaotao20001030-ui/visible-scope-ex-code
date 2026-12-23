# Spider dev 独立复现，2026-11-06

此实验在查看 Spider 结果之前冻结。使用服务器现有完整 Spider 1.0 dev，1034 题、20 数据库，以及原始 gold SQL 和 SQLite 文件。只用现有本地 Qwen3-0.6B 和 Qwen2.5-Coder-1.5B-Instruct，沿用 BIRD 实验的 SQL 提示、vLLM FP16、关闭 thinking、贪心、seed 20261019、最多 1024 输出 token。没有用 Spider 结果选择参数，也不调用 API。

用只读 SQLite 对原 gold SQL 做 EXPLAIN，authorizer 记录实际访问的物理表列。从 oracle 列开始，同题固定种子生成嵌套的随机干扰列顺序，要求加 5、10、20、50 列，或按固定顺序漏 1、2、4 个 gold 列。表仍展示为 table-only 行，即使该表最后一列被漏掉。所有题保留；列不足时取可用数量，公开实际剂量和饱和数。额外统计每条曲线所有剂量都能精确实现的共同题集。按列名固定排序，所有条件使用相同问题和空 evidence。

主比较按同题 oracle 对照，采用与 BIRD 主实验相同的只读 SQLite 结果集合相等、30 秒执行超时及配对 bootstrap 95% 区间。这里称为“统一 SQLite 执行口径”，不冒称官方 Spider EX。报告 gold SQL 自比较失败数、每条件分母、数据库级分层和实际剂量。此实验不使用 GRAST checkpoint，仅复现模型对加列与漏列的敏感性。

## 2026-11-06 生成中、评分前的预检修正

首次 gold 自比较发现 wta_1 的第 455、456 题因库内文本含无效 UTF-8 字节，在 sqlite3 默认解码下连 gold SQL 都无法读取。评分连接改为返回原始 TEXT 字节，查询结果仍逐值集合比较，避免丢弃这两题。此修正发生在任何模型预测评分之前。重新运行全部 1034 条 gold 自比较，并更新评分代码哈希。
