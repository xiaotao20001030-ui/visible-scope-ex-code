# 定向 schema 修补复盘与小规模验证

## 2026 年 11 月 24 日评分复核与新留出验证

[更新后的结果表和论文结果段](results/unified_recheck/REPORT_CN.md)记录了第 464 题的更正和按首轮信号的配对统计。[评分审计](results/unified_recheck/audit.json)同时保存两版 EX、可见列、执行结果和各数据库哈希。历史输入和评分汇总见下文。

在本目录中用 `python rescore_saved.py --db-root <与服务器归档匹配的 dev_databases> --output-dir results/unified_recheck` 重评已保存的预测，再用 `python analyze_triggers.py --scored results/unified_recheck` 生成按信号的统计和错例。第 464 题在 A 组，影响该组排序扩列汇总。普通 EX 使用 BIRD 的无序结果集合比较，可见列 EX 按各策略的实际提示词 schema 核查。

[新留出清单和冻结协议](fresh_holdout_20261124/manifest.json)记录从剩余 B 组齐全题抽取 120 题的固定规则及源码哈希。`bash run_fresh_holdout.sh fresh_holdout_20261124` 在原模型环境运行三个二轮策略和固定门控对照。[新留出统一评分](fresh_holdout_20261124/unified_recheck/results/summary.json)保留逐模型结果。

## 2026 年 11 月 21 日实验归档

当时的运行入口留存在 [followup_20261121.py](followup_20261121.py)，与 11 月 21 日复现包的哈希相符。

本轮围绕两项问题展开：定向补列比按检索顺序扩列多救回了哪些答案，以及在参考列已经齐全时，二次修补会把多少首轮正确答案改错。实验使用 Qwen3-0.6B 和 Qwen2.5-Coder-1.5B。首轮 GRAST@256 和二轮 320 schema-token 上限沿用上一轮设置。每个策略复用首轮生成，再生成一次，二轮输出上限为 1,024 tokens。

## 原定向补列和替换规则

1. 先选首轮 SQL 实际引用、但提示词未提供的物理列，再选 SQLite “no such column” 报错能唯一匹配的库内列。歧义字段不能靠报错直接确定。首轮执行成功只表示探测没有返回数据库错误。
2. 用问题与证据、首轮 SQL 的词面匹配和 GRAST 排名给其余不可见列打分，权重依次为 0.70、0.20、0.10。排名项为 `1/(1+零基名次/10)`。词面分包括列名分词覆盖、紧凑列名匹配和很小的表名加分。同分时按原排名排序。原方法按此顺序最多提出 4 列。
3. 能放进预算就补列。若超出预算，从当前可删列里移除 GRAST 排名最靠后的列，直到能放入候选。首轮 SQL 已解析出的物理列、原 schema 的主键及已加入的列受到保护，每张现有表至少保留一列。如果受保护条件限制而仍超预算，则撤回该次尝试。两种补列策略共用替换规则。
4. 按排序扩列直接取原排序里靠前的 4 个不可见列。原 schema 重试保留首轮列清单，给模型同样的数据库反馈。原门控只是固定对照，按 0.85 阈值或结构触发在原定向补列和原 schema 重试之间选择。

## 本轮只调整同名候选

在 A 组首轮漏列题的归档输出中，定向版答错且补入跨表同名列的现象，在两个模型上分别出现 48 和 43 次。其中各有 20 次在前 16 个词面候选中还能找到未补入、名字不同的缺失参考列。这是离线诊断，不能据此认定替换列一定会救回。复盘使用去除标点和下划线并折叠大小写后的裸列名识别同名，例如 `account_id` 和 `accountId`。

修订版先保留所有已有结构证据指向的候选，再按原词面排序优先选择不同裸列名。同名候选延后，未填满 4 列时按原顺序回填。同一列名如果在不同表各有明确结构证据，两列都可保留。选列规则在新增队列生成前固定。

## 逐题复盘

| 题号与模型 | 对照结果 | 列和 SQL 的变化 |
|---|---|---|
| 367 · Coder-1.5B | 定向版真正救回，扩列与重试答错 | 问题问 Phyrexian 卡牌插画师。定向补入 `foreign_data.language` 后，WHERE 从 `T2.name = 'Phyrexian'` 改为 `T2.language = 'Phyrexian'`。 |
| 496 · Coder-1.5B | 定向版真正救回，扩列与重试答错 | 定向补入 `set_translations.translation` 后，子查询用译名过滤。扩列给了 `sets.baseSetSize`，但生成的 SQL 继续用 `set_translations.name`。 |
| 464 · Coder-1.5B | 原先答对但用了隐藏列 | 原 schema 与定向版输出相同的 SQL。定向版把 WHERE 引用的 `set_translations.translation` 放回提示词，因此通过可见列审计。按排序扩列组也输出了同一条 SQL，归档却判错。三次只读复评均判对。 |
| 938 · Coder-1.5B | 按排序扩列和重试获得官方 EX，未通过可见列审计 | 两组均读取隐藏的 `driverStandings.position`，并省略网址。定向版一次补入四张表的 `url`，生成结果仍把网址引用到错误的表别名 `T2.url`。 |
| 681 · Qwen3-0.6B | 三种旧策略均答错 | 定向版补入 4 张不同表的 `CreationDate`。扩列给了参考列 `posts.CreaionDate`，但模型仍输出未限定的 `UserDisplayName` 和 SQLite 不支持的 `YEAR(CreationDate)`。 |
| 12 · Qwen3-0.6B | 预算触发替换 | 定向版尝试补入入学人数、SAT 统计等 4 列。预算不足时移除 `frpm.FRPM Count (K-12)`，最终 schema 为 305 tokens。 |
| 367 · Coder-1.5B | 同名列延后版失去原版一次救回 | 修订版仍补入 `foreign_data.language`，但把两个同名 `id` 换成 `cards.asciiName` 和 `cards.isFullArt` 后，生成 SQL 又改用 `T2.name` 过滤。 |
| 668 · Coder-1.5B | 参考列齐全，定向二轮改错 | 首轮、反馈重试和排序扩列均用 `COUNT(*)` 统计徽章数量。两种定向版补入与数量词面相关的列后，都把排序改成 `SUM(T2.Id)`，导致评分由对转错。 |

## 数据用途和复现

- 归档漏列队列共 243 题。A 组用于发现选列问题，B 组保留作为历史对照，并补算修订版。两组均来自原实验，追加结果按回顾性分析解释。
- 新留出队列从 B 组参考列齐全的 642 题中，用固定哈希选出 120 题。抽样不参考首轮 EX 或任一方法的输出，覆盖 11 个数据库。新增队列用于检验修订法会不会把正确答案改错，尤其是首轮已经在可见 schema 内答对的题。
- `results/per_question.jsonl` 含首轮及各策略的 SQL、补列和换出列、普通 EX、可见列 EX、隐藏访问、输入及输出 token 和终止原因。历史输出 token 是保存文本重分词的估算，生成时延在历史归档中缺失。新增推理另记原生输出 token 和批次耗时，批次耗时不能解释为逐题延迟。
- 用 `run_server.sh` 执行准备、生成和评分。旧重试、扩列、定向三组的漏列题结果直接读取归档。修订版如果与旧定向版提示词一致，也直接复用预测和评分。用 `recheck.py --db-root <DB_ROOT>` 对同一道题的完全相同评分输入做一致性复核。普通 EX 救回和隐藏列合规转变分别统计。
- `results/REPORT_CN.md` 汇总对照。 `results/summary.json` 保存原始分数，`results/same_sql_recheck.json` 保存异分复核，`results/consistent_sql_sensitivity/` 保存一致性分析。
- 修订版逐题记录的 `reasons` 字段保留原规则给候选列分配的原因。修订后的实际候选顺序看 `candidates`，其中结构候选和同名延后规则按上文解释。
