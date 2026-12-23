"""Build the Chinese CCF-B-style full paper draft requested by the user."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

import build_schema_analysis_paper as base


PACKAGE = Path(__file__).resolve().parents[1]
SOURCE = PACKAGE / "experiments/01_BIRD_Core_Dose_GRAST"
FOLLOWUP = PACKAGE / "experiments"
REVIEWER = PACKAGE / "experiments/05_Multiseed_and_Llama_Replication"
OUT_DIR = PACKAGE / "paper/generated"
OUTPUT = OUT_DIR / "中文CCFB严格正文稿_预算约束下小模型Text_to_SQL模式选择_20261111.docx"
base.ASSET_DIR = OUT_DIR / "_assets"


def add_title_block(doc):
    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    base.remove_title_border(title)
    base.set_run_font(
        title.add_run("预算约束下小型语言模型文本到 SQL 模式选择的非对称错误成本分析"),
        20,
        bold=True,
    )

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.paragraph_format.space_after = Pt(12)
    base.set_run_font(meta.add_run("中文正式正文稿  2026 年 11 月 11 日"), 9.5, color="666666")


def add_abstract(doc):
    head = doc.add_paragraph()
    head.paragraph_format.keep_with_next = True
    head.paragraph_format.space_after = Pt(3)
    base.set_run_font(head.add_run("摘  要"), 11.5, bold=True)
    base.add_body(
        doc,
        "资源受限的数据智能体需要在有限上下文预算内选择交给文本到 SQL 生成器的数据库模式，但漏选查询所用列与保留无关列未必具有相同的执行代价。本文在 BIRD dev 全量 1,534 道题上，以 Qwen3-0.6B、Qwen2.5-Coder-1.5B-Instruct 和 Llama-3.2-3B-Instruct 开展配对受控实验，并在 Spider dev 全量 1,034 道题上复现核心比较。对于两个 Qwen 模型，BIRD 中随机加入 5 列分别使执行准确率下降 1.69 和 6.58 个百分点，删除 1 个 gold SQL 实际访问列则下降 9.19 和 13.49 个百分点；GRAST 高分困难干扰将二者差距缩小至 3.42 和 3.68 个百分点，但未改变方向。Llama-3.2-3B 的随机 +5 相对 -1 优势为 11.73 个百分点，数据库成组 95% 区间为 [6.04, 16.42]。多种子列序、双评分器及统一引擎复核表明，输入顺序会引起题级翻转，而 E3 和删除式剪枝在预先冻结的噪声分辨率下均无可分辨收益。结果说明，在当前 0.6B 至 3B 模型、公开开发集和受控干预下，漏列的平均成本高于多给五列，但效应大小依赖干扰难度、生成模型和评分口径。",
        indent=False,
        space_after=5,
    )
    kw = doc.add_paragraph()
    kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    kw.paragraph_format.space_after = Pt(8)
    base.set_run_font(kw.add_run("关键词  "), 10.5, bold=True, serif=True)
    base.set_run_font(
        kw.add_run("文本到 SQL  模式选择  预算约束  小型语言模型  执行准确率  负结果"),
        10.5,
        serif=True,
    )


def add_introduction(doc):
    base.add_heading(doc, "1 引言", 1)
    base.add_body(
        doc,
        "资源受限的数据智能体通常不能把完整数据库模式无条件交给本地小模型。模式规模会占用上下文窗口，并改变模型对表、列、主外键和连接路径的注意力分配，因此系统需要在固定预算内决定哪些结构可见。文本到 SQL 为这一问题提供了可执行的评测环境：生成结果既依赖自然语言理解，也依赖模式选择是否完整。Spider 建立了复杂 SQL 与跨数据库评测框架[1]，BIRD 进一步引入更大的数据库、真实值分布和外部知识[2]。本文据此把模式预算视为生成系统的组成部分，而不是独立于生成器的检索指标。",
    )
    base.add_body(
        doc,
        "模式连接通常先从完整数据库中检索与问题相关的表和列，再将筛选后的结构交给 SQL 生成器。该步骤能够缩短输入并减少无关字段，却也引入不可恢复的选择错误。若选择器保留无关列，生成器面对的候选空间变大，但正确字段仍然可见；若选择器漏掉查询必需列，下游模型无法直接引用被删除字段，只能猜测不存在的列、改变查询目标或绕过关键连接。两类错误在检索层面分别对应假阳性和假阴性，但其最终执行代价并不必然相等。",
    )
    base.add_body(
        doc,
        "现有工作常用列级 Precision、Recall、F1 或 Top-K 覆盖率选择模式连接配置。这些指标把每个列错误近似为同等代价，而最终 SQL 正确性还取决于模型参数规模、代码能力、字段展示顺序、提示长度和连接推理。一个召回率更高的选择器可能因额外噪声而降低执行准确率；一个精度更高的选择器也可能因删除关键列而使整条查询失败。因此，单独报告检索指标不足以判断系统应采用激进剪枝还是保守保留。",
    )
    base.add_body(
        doc,
        "本文由 E3 v1 未达到预设执行准确率门槛的结果出发，不继续围绕 E3 阈值调参，而是将失败转化为分析问题。统一生成引擎后，E3 在两个 Qwen 模型上都只有小幅正变化且置信区间覆盖零，仍不能被表述为有效改进。该现象提示模式连接与 SQL 生成之间存在指标断层。为定位原因，我们冻结协议并测量多种子列序噪声，再从 gold SQL 确定的 oracle 模式出发分别加入干扰列和移除查询所用列；随后加入 GRAST 高分非 gold 困难干扰、漏列替代写法审计和真实 K 预算曲线，并用 Llama-3.2-3B 做跨模型家族验证。E3 与剪枝始终作为负结果和实践等价分析，而不是方法贡献。",
    )
    base.add_body(doc, "本文围绕四个研究问题展开：", indent=False, keep_next=True)
    base.add_contribution(doc, "RQ1", "输入表示波动", "当列集合和描述完全不变时，列展示顺序会造成多大的执行结果变化。")
    base.add_contribution(doc, "RQ2", "非对称错误成本", "随机、同表和 GRAST 高分非 gold 干扰与移除查询所用列分别造成何种执行代价，漏列后的失败能否由替代 SQL 恢复。")
    base.add_contribution(doc, "RQ3", "模型相关预算", "冻结的 GRAST 排序在不同 Top-K 预算下如何影响召回与执行准确率，最优预算是否依赖生成模型。")
    base.add_contribution(doc, "RQ4", "稳健性与负结果", "核心关系能否跨模型家族、数据集、列序和评分器保持，以及 E3 和删除式剪枝为何没有可分辨收益。")
    base.add_body(doc, "本文的主要贡献如下：", indent=False, keep_next=True)
    base.add_contribution(doc, "1", "固定预算下的错误成本估计", "在完整 BIRD dev 上构造随机、同表和 GRAST 高分非 gold 干扰与 gold 访问列缺失，报告配对剂量曲线、数据库成组区间和真实 K 预算，并在 Qwen 与 Llama 模型家族上验证核心方向。")
    base.add_contribution(doc, "2", "统一统计口径下的稳健性证据", "以 BIRD 五种和 Spider 三种列序、Spider 双评分器、漏列可答性审计及冻结容忍边界，区分稳定效应、输入表示波动和实践不可区分的 E3 与剪枝结果。本文不提出新的模式选择算法。")


def add_related_work(doc):
    base.add_heading(doc, "2 相关工作", 1)
    base.add_heading(doc, "2.1 跨数据库文本到 SQL", 2)
    base.add_body(
        doc,
        "跨数据库文本到 SQL 研究长期关注结构表示、模式对齐和语法约束。IRNet 使用中间表示缓解自然语言和 SQL 结构之间的差异，并在生成前执行模式连接[3]。RAT-SQL 通过关系感知自注意力统一建模问题、表、列和外键关系，强调模式编码与提及对齐对未见数据库泛化的重要性[4]。BRIDGE 将问题、模式和被提及的单元格值组织为带标签序列，使预训练编码器建立文本与关系结构之间的联系[5]。PICARD 在自回归生成过程中增量检查 SQL 可接受性，减少无效输出[6]；DIN-SQL 则以分解和自校正改进提示式生成[8]。这些工作分别改善编码、对齐和解码，但没有直接测量假阳性列与假阴性列对小型生成模型的相对执行代价。",
    )
    base.add_body(
        doc,
        "Spider 和 BIRD 代表两种互补的评测环境。Spider 强调复杂查询和跨模式泛化[1]；BIRD 包含更大数据库和更复杂的值语义，并突出执行正确性[2]。本文使用 BIRD 做主分析，使用 Spider 做结果产生前冻结的独立复现。我们的目标不是比较两个榜单的绝对得分，而是判断相同的受控干预是否产生一致方向。",
    )
    base.add_heading(doc, "2.2 模式连接与预算选择", 2)
    base.add_body(
        doc,
        "模式连接可被视为问题条件下的结构检索。早期分析已经指出模式连接并非语义解析器中的次要组件[16]。RESDSQL 将模式连接与 SQL 骨架解析解耦，利用排序增强编码器向生成模型注入少量相关结构[7]。LinkAlign 面向大规模多数据库环境，将数据库检索与模式元素定位分开处理，并强调冗余和歧义模式带来的困难[11]。SchemaGraphSQL 使用外键图和路径搜索识别连接结构[12]，LitE-SQL 通过向量检索和困难负样本区分语义相近但功能无关的列[13]。这些方法共同说明，模式选择既是相关性排序问题，也是结构完整性问题。",
    )
    base.add_body(
        doc,
        "近期研究开始重新讨论是否始终需要严格过滤模式。Maamari 等人发现，较强模型在上下文允许时能够容忍大量无关结构，因此完全保留模式有时比不完美过滤更安全[9]。Katsogiannis-Meimarakis 等人的系统分析进一步质疑最小 oracle linked schema 是否总是最优表示，并比较多种基于大模型的模式连接方法[10]。本文与这些研究互补：我们不使用前沿闭源模型，而是聚焦本地小模型；不只比较若干选择器，而是从同一 oracle 模式出发构造嵌套剂量，直接估计缺失与干扰的执行成本曲线。",
    )
    base.add_body(
        doc,
        "与本文最接近的工作已经把预算、噪声和小模型纳入模式连接。KaSLA 将表列选择写成背包约束优化，并在 1.6B 级生成器上研究有限上下文预算[17]；DSR-SQL 比较裁剪模式与完整模式并分析小模型的顺序偏置[18]；AutoLink 通过迭代探索缓解一次性选择错误[19]。基于 AST 的排序与模式剪枝[20]、JOLT-SQL 的混淆感知噪声采样[21]以及 DCG-SQL 的深层上下文模式连接图[22]也都说明结构噪声与小模型能力需要联合考虑。本文因此不声称首次讨论召回与噪声权衡，新增点限于：在固定提示和生成器下用配对剂量直接估计 +5 与 -1 的执行差，区分随机与高分困难假阳性，并把多种子波动、跨模型家族和失败方法放入同一统计口径。",
    )
    base.add_heading(doc, "2.3 执行评测与生成稳定性", 2)
    base.add_body(
        doc,
        "执行准确率允许预测 SQL 与 gold SQL 结构不同但结果等价，因此比字符串完全匹配更接近数据库问答目标。然而，不同评测器可能对行序、列映射、重复值和解析失败采用不同处理。SQLStructEval 等工作强调执行正确与结构一致不是同一概念，并观察到模型会受到问题改写和模式展示方式影响[14]。本文在 Spider 上并列报告统一 SQLite 结果集合评分与原版评测器结果，不混用两种口径的绝对分数，只比较各自内部的配对差和方向。",
    )
    base.add_body(
        doc,
        "本文不是新的 SOTA 生成系统，而是面向模式选择的实验分析。与只报告单个检索指标或最终 EX 的工作不同，我们同时记录实际干预剂量、错变对与对变错、数据库级异质性、评分器分歧和失败方法结果，以建立从可见模式到最终执行行为的证据链。",
    )


def add_problem_formulation(doc):
    base.add_heading(doc, "3 问题定义与分析框架", 1)
    base.add_heading(doc, "3.1 文本到 SQL 流水线中的模式选择", 2)
    base.add_body(
        doc,
        "设一个文本到 SQL 系统依次执行模式排序、预算截断和 SQL 生成。模式排序器对数据库中的表列元素给出相关性顺序；预算策略选择前 K 个元素或应用额外过滤；生成器读取问题、证据与可见模式并输出 SQL。本文不把三个环节视为彼此独立。相同的排序在不同 K 下改变必需列召回与干扰列数量，相同的可见列集合在不同生成模型上也可能得到完全不同的 SQL。",
    )
    base.add_body(
        doc,
        "Gold 列定义为原始 gold SQL 在只读 SQLite 编译阶段实际访问的物理列。Oracle 模式包含这些列以及没有显式列读取时的来源表表示。若选择结果额外包含非 gold 物理列，记为干扰列；若缺失任何 gold 列，记为必需列缺失。这里的 oracle 只服务于受控实验，真实部署无法获得。",
    )
    base.add_table(
        doc,
        "表 1  两类模式选择错误的机制差异",
        ["错误类型", "可见结构", "下游可恢复性", "主要风险", "实验操作"],
        [
            ["保留干扰列", "Gold 列仍可见", "有机会恢复", "候选混淆  提示变长  错误连接", "向 Oracle 加入非 Gold 列"],
            ["遗漏必需列", "至少一个 Gold 列不可见", "通常不可恢复", "猜测字段  改写目标  丢失连接", "从 Oracle 删除 Gold 列"],
        ],
        [1.15, 1.18, 1.15, 2.03, 1.35],
        font_size=8.8,
    )
    base.add_heading(doc, "3.2 非对称错误成本", 2)
    base.add_body(
        doc,
        "如果两类错误成本近似对称，那么减少一个假阳性列和避免一个假阴性列可以使用相同权重，列级 F1 便可能作为合理代理。若成本不对称，统一 F1 会掩盖系统真正的风险：删除少量必需列可能抵消大量干扰列减少带来的收益。本文使用同题 oracle 预测作为基线，将加入干扰列和删除必需列产生的执行准确率变化分别画成剂量曲线，并直接比较 +5 与 -1 两个几乎完全可达的条件。",
    )
    base.add_body(
        doc,
        "非对称并不意味着干扰无成本。随着干扰剂量增加，提示长度和候选歧义仍可能持续降低准确率。本文关注的是两类风险的相对斜率和可恢复性，而不是证明完整模式在任何数据库上都优于过滤模式。该限定决定了论文的结论边界，也决定了 E3 负结果的解释方式：E3 可能减少部分干扰，却同时删除少量关键字段，最终净收益接近零或为负。",
    )
    base.add_heading(doc, "3.3 可检验假设", 2)
    base.add_table(
        doc,
        "表 2  研究假设与验证证据",
        ["假设", "预期现象", "主要证据"],
        [
            ["H1 顺序敏感", "列集合不变时仍发生大量双向执行翻转", "列序噪声的错变对与对变错"],
            ["H2 缺失成本更高", "删除一个必需列的下降大于加入少量干扰列", "Oracle 剂量曲线及 +5 对 -1"],
            ["H3 预算依赖模型", "召回单调提高但 EX 峰值随生成模型变化", "GRAST A 选 K 与 B 报告"],
            ["H4 局部指标不保证 EX", "E3 检索变化与剪枝不能稳定提高执行准确率", "E3 负结果与剪枝负结果"],
            ["H5 方向可复现", "核心非对称关系在 Spider 与双评分器下保持", "Spider 全量及数据库成组区间"],
        ],
        [1.22, 3.08, 2.56],
        font_size=8.8,
    )
    base.add_body(
        doc,
        "上述假设按照先测噪声、再做受控剂量、随后验证真实排序、最后复盘失败方法的顺序展开。该顺序避免在观察剂量曲线之后重新定义协议，也避免把 E3 的失败事后包装成正向算法结果。",
    )


def add_experimental_design(doc):
    base.add_heading(doc, "4 实验设计", 1)
    base.add_picture(doc, base.ASSET_DIR / "experiment_flow.png", "图 1  冻结协议下的实验框架", width=6.95)
    base.add_heading(doc, "4.1 数据集与 A B 划分", 2)
    base.add_body(
        doc,
        "主实验使用 BIRD dev 全部 1,534 道题和原始 SQLite 数据库。按照数据库与难度分层，在各层内使用预定种子生成稳定顺序并交替分入 A、B 两半，每半 767 道题。A 集仅用于选择 GRAST 的 K 和剪枝规则，B 集用于冻结后的执行报告。该划分隔离了本研究阶段的预算与规则选择，但 GRAST e38 checkpoint 过去曾依据 BIRD dev 的 ROC AUC 选择，因此 B 集不能被称为完全独立于上游开发过程的测试集。",
    )
    base.add_body(
        doc,
        "独立复现使用 Spider 1.0 dev 全部 1,034 道题和 20 个数据库。Spider 条件在查看模型结果之前冻结，不利用其结果选择 K、提示或解码参数。该部分不调用 GRAST，只重复 oracle 加列和漏列干预，以检验核心非对称关系能否跨数据集保持。BIRD 与 Spider 都是公开开发集，本文不把结果表述为未见测试集盲评。",
    )
    base.add_table(
        doc,
        "表 3  数据集与实验用途",
        ["数据集", "题目数", "数据库数", "主要用途", "评分"],
        [
            ["BIRD dev", "1,534", "11", "噪声  剂量  K  E3  剪枝", "只读 SQLite 结果集合"],
            ["Spider 1.0 dev", "1,034", "20", "独立剂量复现与评分器复核", "统一 SQLite 与原版 Spider"],
        ],
        [1.05, 0.65, 0.72, 2.65, 1.68],
        numeric_cols=(1, 2),
    )
    base.add_heading(doc, "4.2 模型与推理设置", 2)
    base.add_body(
        doc,
        "实验只使用服务器本地权重，不调用商业 API，也不缩小题集。Qwen3-0.6B 与 Qwen2.5-Coder-1.5B-Instruct 覆盖不同参数规模和代码专门化程度；Llama-3.2-3B-Instruct 用于检验核心方向能否跨出 Qwen 模型家族。按照预注册补实验范围，Llama 只在 BIRD 上运行 oracle、随机 +5、-1 和 GRAST K 曲线，不参与困难干扰、E3、剪枝和 Spider。新干预统一采用 vLLM、FP16、贪心生成、固定随机协议并限制最多生成 1,024 个 token。所有条件沿用同一 SQL 提示模板与提取规则，问题文本、evidence 和数据库保持不变。空 SQL、生成失败、执行失败和超时均按错误计。",
    )
    base.add_table(
        doc,
        "表 4  模型与推理配置",
        ["项目", "设置"],
        [
            ["生成模型", "Qwen3-0.6B  Qwen2.5-Coder-1.5B-Instruct  Llama-3.2-3B-Instruct"],
            ["部署与精度", "vLLM  FP16  本地权重"],
            ["解码", "贪心生成  固定 seed  关闭 thinking"],
            ["输出上限", "1,024 token"],
            ["执行安全", "SQLite 只读连接  30 秒超时  异常按错误计"],
            ["Llama 范围", "仅 BIRD oracle/+5/-1 与 GRAST K 曲线"],
            ["外部服务", "不调用 API  不使用远程闭源模型"],
        ],
        [1.45, 5.30],
    )
    base.add_heading(doc, "4.3 Oracle 模式与剂量构造", 2)
    base.add_body(
        doc,
        "本文不使用 SQL 字符串匹配定义 gold 列，而是在只读 SQLite 中编译原始 gold SQL，通过 authorizer 记录实际访问的物理表和列。该方法能够处理别名、子查询和同名字段。对于 COUNT(*) 等没有显式物理列读取的查询，保留来源表的 table-only 表示。Oracle 模式仅用于实验控制，部署时不可获得。",
    )
    base.add_body(
        doc,
        "加列干预从同库非 gold 物理列中按固定 seed 生成嵌套序列，依次请求加入 5、10、20、50 列；漏列干预从固定的 gold 列序列中移除前 1、2、4 列。若可用列不足，则使用全部可用列、保留该题，并报告请求剂量、平均实际剂量和饱和题数。所有 oracle 条件按列名固定排序，避免剂量变化与随机列序变化混合。",
    )
    base.add_body(
        doc,
        "困难干扰实验只使用未参与 K 选择的 B 分片。对每题保留全部 oracle 列，再按冻结的 GRAST 排序从高到低加入前 5、10、20、50 个非 gold 列，记为 hardadd；另设 GRAST 低分非 gold 与 gold 所在表内随机非 gold 两类对照。随机加列主实验使用同题同剂量作为直接配对基线。该设计回答‘真实检索器最容易混淆的列是否比随机列更危险’，而不把 hardadd 当作新选择方法。",
    )
    base.add_heading(doc, "4.4 列序噪声与真实排序", 2)
    base.add_body(
        doc,
        "列序噪声实验保持列集合、逐列描述、问题和 evidence 完全相同，只改变列行顺序。BIRD 以历史 GRAST@256 输入为基准，对两个 Qwen 模型各运行 5 个预先固定的独立种子；Spider 对 oracle、+5 和 -1 三个条件各运行 3 个固定种子，并同时使用统一 SQLite 与原版评测器评分。本文报告种子间 EX 均值、样本标准差、相对原顺序的平均配对差及数据库成组 Bootstrap 区间。种子数仍较少，因此标准差用于描述当前重复范围，不当作总体方差的精确估计。",
    )
    base.add_body(
        doc,
        "GRAST 是项目中已有且冻结的列排序器，本文不把它作为新方法贡献。候选 K 为 8、16、24、32、48、64。每个模型只根据 A 集执行准确率选择 K，并列时选较小 K；随后在 B 集生成和评分。这样可将 oracle 干预得到的成本关系连接到真实排序预算。",
    )
    base.add_heading(doc, "4.5 E3 负结果与删除式剪枝", 2)
    base.add_body(
        doc,
        "E3 v1 是固定预算下的列交换方案。本文不把 E3 写成有效方法，也不把它列为正向贡献，而是将其作为负结果。为消除历史比较中的生成设置不一致，GRAST@256 与 E3@256 已在同一 vLLM 0.10.2、FP16、贪心、固定 seed、关闭 thinking 的引擎中完整重跑。我们复盘增加列、删除列、gold 变化和执行翻转，用来解释检索指标变化为何没有稳定转化为 EX。",
    )
    base.add_body(
        doc,
        "删除式剪枝仅在前述分析完成后实施，每题最多删除一列，并保护主键、外键和表内唯一可见列。剪枝规则在 A 集选择，B 集独立报告。若剪枝无法获得稳定正收益，结果将保持为负，不继续围绕 B 集调参。",
    )
    base.add_heading(doc, "4.6 漏列后的构造性可答性审计", 2)
    base.add_body(
        doc,
        "审计对象是在 B 分片中 oracle 执行正确而 drop1 执行错误的模型—问题对：0.6B 为 79 个，Coder 为 115 个，去重后 166 题。保持 drop1 列集合不变，使用三个固定 seed 重排列描述并重新生成 SQL。只有候选 SQL 通过同一官方执行评测且解析后不引用被删列，才记为已验证替代写法；若执行正确但仍引用或可能引用隐藏列，则单独标记。另以跨表同名列高值重叠和外键关系记录结构替代线索。有限候选搜索不能证明逻辑上的绝对不可回答，因此未成功案例只称‘未发现可验证替代’。",
    )
    base.add_heading(doc, "4.7 评分与统计", 2)
    base.add_body(
        doc,
        "BIRD 主实验采用只读 SQLite 结果集合比较，同题 oracle 预测作为基线。Spider 同时使用两种评分：统一口径忽略结果行序并比较结果集合；原版口径固定 Spider 官方仓库 commit b7b5b8c[15] 的解析与 SELECT 列映射逻辑，只增加只读连接和异常 TEXT 原始字节读取。所有主差值均为同题配对的执行准确率百分点差。每个条件相对 oracle 的区间由题目级 Bootstrap 给出；核心 +5 对 -1 与多种子顺序比较进一步以数据库为重采样单位计算成组区间。E3 与剪枝另使用在查看其结果前由旧单种子列序区间冻结的模型级容忍边界：0.6B 为 ±1.50 个百分点，Coder 为 ±2.22 个百分点。只有完整 95% 区间被该边界包含时，才称在当前噪声分辨率下实践不可区分；该判据不是 TOST，也不证明真实效应严格为零。",
    )


def add_bird_results(doc):
    base.add_heading(doc, "5 BIRD 实验结果", 1)
    base.add_heading(doc, "5.1 列序噪声", 2)
    base.add_body(
        doc,
        "BIRD 中两个 Qwen 模型各完成 5 个独立固定列序种子，每个种子均覆盖 1,534 道题。0.6B 的打乱后平均 EX 为 11.83%，种子间样本标准差 0.60 个百分点，相对原顺序的平均变化为 -0.04 个百分点；Coder 的相应数值为 23.30%、0.50 和 -0.50。两模型平均变化的数据库成组区间均覆盖零。",
    )
    base.add_table(
        doc,
        "表 5  BIRD 五种列序重复结果",
        ["模型", "种子数", "原顺序 EX", "打乱均值", "种子间标准差", "平均变化", "数据库成组 95% 区间"],
        [
            ["Qwen3-0.6B", "5", "11.86%", "11.83%", "0.60", "-0.04", "[-1.11, 0.92]"],
            ["Qwen2.5-Coder-1.5B", "5", "23.79%", "23.30%", "0.50", "-0.50", "[-2.83, 2.33]"],
        ],
        [1.34, 0.55, 0.82, 0.82, 1.00, 0.78, 1.50],
        numeric_cols=(1, 2, 3, 4, 5, 6),
        font_size=8.7,
    )
    base.add_body(
        doc,
        "净变化接近零不代表题级输出稳定。五个种子中，0.6B 每次有 106—115 道题改变执行正确性，Coder 每次有 187—204 道题翻转；相反方向的变化在平均后大幅抵消。该结果说明，对小于约 1—2 个百分点的改进，只报告一次列序与一个平均 EX 容易把输入表示波动误写成方法收益。",
    )
    base.add_heading(doc, "5.2 Oracle 剂量曲线", 2)
    base.add_table(
        doc,
        "表 6  BIRD 全量 Oracle 剂量结果",
        ["条件", "实际剂量", "饱和题", "0.6B EX", "0.6B 相对值", "Coder EX", "Coder 相对值"],
        [
            ["Oracle", "0.00", "0", "19.43%", "0.00", "38.33%", "0.00"],
            ["加入 5 列", "4.97", "13", "17.73%", "-1.69", "31.75%", "-6.58"],
            ["加入 10 列", "9.69", "145", "16.10%", "-3.32", "29.53%", "-8.80"],
            ["加入 20 列", "18.60", "208", "14.28%", "-5.15", "27.84%", "-10.50"],
            ["加入 50 列", "41.27", "575", "12.58%", "-6.84", "25.95%", "-12.39"],
            ["删除 1 列", "1.00", "0", "10.23%", "-9.19", "24.84%", "-13.49"],
            ["删除 2 列", "1.99", "11", "5.41%", "-14.02", "14.15%", "-24.19"],
            ["删除 4 列", "3.64", "337", "2.67%", "-16.75", "4.50%", "-33.83"],
        ],
        [1.05, 0.73, 0.66, 0.78, 0.95, 0.82, 0.95],
        numeric_cols=(1, 2, 3, 4, 5, 6),
        font_size=8.6,
    )
    base.add_picture(doc, SOURCE / "results/dose_curve.png", "图 2  BIRD 中加入随机干扰列与删除查询所用列的剂量曲线", width=6.95)
    base.add_body(
        doc,
        "两类干预均随剂量增加而降低 EX，但下降速度不同。加入 5 个随机干扰列后，0.6B 和 Coder 分别下降 1.69 和 6.58 个百分点；删除 1 个 gold 列后分别下降 9.19 和 13.49 个百分点。在全量 1,534 道题上直接比较 +5 与 -1，前者分别高 7.50 和 6.91 个百分点。数据库成组区间只在排除实际整表不可见并要求 +5 精确完成的稳健性子集上计算，结果见 5.3 节。",
    )
    base.add_body(
        doc,
        "大剂量端存在饱和。+50 有 575 道题无法加入完整 50 列，平均实际加入 41.27 列；-4 有 337 道题可移除的 gold 列不足 4 个。因此横轴表示请求剂量，不是所有题完全相同的实际处理强度。核心结论主要依赖几乎完全可达的 +5 和 -1。",
    )
    base.add_heading(doc, "5.3 排除整表消失后的稳健性", 2)
    base.add_body(
        doc,
        "按实际 schema_text 审计，-1 条件中有 24 道题使一张来源表完全不可见；另有 16 道题虽然该表的最后一个列级条目被删除，但仍保留 table-only 行。排除 24 个实际整表不可见样本并要求 +5 实际加满后，得到 1,497 道共同题。0.6B 的 +5 相对 -1 优势为 7.55 个百分点，题级 95% 区间 [5.74, 9.35]，数据库成组区间 [3.90, 10.65]；Coder 为 6.68 个百分点，题级区间 [4.41, 8.95]，数据库成组区间 [2.77, 10.47]。数据库方向分别为 7 正、0 负、4 持平和 10 正、1 负、0 持平。主趋势不由整表不可见样本驱动。",
    )
    base.add_heading(doc, "5.4 GRAST 高分非 Gold 困难干扰", 2)
    base.add_picture(doc, FOLLOWUP / "02_Hard_Distractor/results/hard_curve.png", "图 3  B 分片中不同难度非 Gold 干扰的剂量曲线", width=6.95)
    base.add_table(
        doc,
        "表 7  B 分片 +5 干扰与 -1 的执行结果",
        ["模型", "Oracle", "随机 +5", "同表 +5", "困难 +5", "删除 1 列"],
        [
            ["Qwen3-0.6B", "19.69%", "18.25%", "16.69%", "14.08%", "10.82%"],
            ["Qwen2.5-Coder-1.5B", "38.98%", "33.12%", "35.46%", "29.99%", "26.34%"],
        ],
        [1.48, 0.86, 0.92, 0.92, 0.92, 0.92],
        numeric_cols=(1, 2, 3, 4, 5),
        font_size=8.8,
    )
    base.add_body(
        doc,
        "困难列不是随机列的同义重复。相对同题随机 +5，困难 +5 在精确加满五列的 761 道题上使 0.6B 和 Coder 分别再下降 4.20 个百分点（95% 区间 [-6.44, -2.10]）和 3.15 个百分点（[-6.04, -0.26]）。相对 oracle，困难 +5 的全量损失为 5.61 和 9.00 个百分点，均显著大于随机 +5；说明随机构造确实低估了真实高分假阳性的成本。",
    )
    base.add_body(
        doc,
        "核心方向仍然保持，但效应明显收窄。在同一 761 题精确剂量共同集上，困难 +5 的 EX 仍分别比 drop1 高 3.42 个百分点（[1.05, 5.78]）和 3.68 个百分点（[0.53, 6.83]）。因此本文只能支持‘在当前两模型和当前困难定义下，漏一个查询所用列的平均代价仍高于多给五个高分非 gold 列’，不能支持‘任何时候都应优先召回’。",
    )
    base.add_heading(doc, "5.5 漏列后的替代写法审计", 2)
    base.add_table(
        doc,
        "表 8  Oracle 正确而 Drop1 错误案例的构造性审计",
        ["模型", "案例数", "已验证替代", "正确但偷用隐藏列", "结构线索未验证", "未发现替代"],
        [
            ["Qwen3-0.6B", "79", "0", "17", "17", "45"],
            ["Qwen2.5-Coder-1.5B", "115", "1", "18", "39", "57"],
        ],
        [1.44, 0.68, 0.92, 1.32, 1.24, 1.05],
        numeric_cols=(1, 2, 3, 4, 5),
        font_size=8.6,
    )
    base.add_body(
        doc,
        "三个固定列序候选只验证出一个不使用被删列的替代 SQL：european_football_2 的第 1137 题删除 Player_Attributes.id 后，Coder 由错误的自连接改写为对同表直接 COUNT(*)，三种顺序均执行正确。该案例说明 authorizer 标记的 gold 读取列并不都具有语义必要性，主文应称‘gold SQL 实际访问列’，而非对每题都称‘逻辑必需列’。",
    )
    base.add_body(
        doc,
        "更重要的是，0.6B 的 17 个和 Coder 的 18 个候选虽然被官方 EX 判对，却仍引用或可能引用隐藏列。由于数据库物理文件没有删除该列，模型可以通过记忆或猜测列名获得正确结果；若只看 EX，会高估删列后的可答性。其余案例分为‘存在跨表同名高重叠或外键线索但尚未构造成功’与‘未发现可验证替代’。后者是有限搜索结论，不是不可回答的数学证明。",
    )
    base.add_heading(doc, "5.6 GRAST 预算曲线", 2)
    base.add_picture(doc, base.ASSET_DIR / "grast_k_curve.png", "图 4  GRAST 在 A 集上的预算曲线", width=6.95)
    base.add_table(
        doc,
        "表 9  GRAST A 集预算结果",
        ["K", "Gold 召回", "0.6B EX", "Coder EX", "平均干扰列"],
        [
            ["8", "72.10%", "12.65%", "22.56%", "4.16"],
            ["16", "85.47%", "11.99%", "23.73%", "10.97"],
            ["24", "90.93%", "12.39%", "23.34%", "17.81"],
            ["32", "94.28%", "12.39%", "22.43%", "24.46"],
            ["48", "97.87%", "11.86%", "21.25%", "36.76"],
            ["64", "99.14%", "12.13%", "22.29%", "46.92"],
        ],
        [0.72, 1.25, 1.20, 1.20, 1.35],
        numeric_cols=(0, 1, 2, 3, 4),
    )
    base.add_body(
        doc,
        "Gold 召回随 K 增加近似单调提高，但 EX 没有同步增加。A 集中，0.6B 的候选网格最佳值在 K=8，Coder 在 K=16。冻结后于 B 集报告，0.6B 的 EX 为 12.39%、gold 召回为 72.45%；Coder 的 EX 为 23.73%、召回为 84.67%。K 是排序器与生成器的联合超参数，不能只凭检索指标确定。",
    )

    base.add_heading(doc, "5.7 Llama-3.2-3B 跨模型家族验证", 2)
    base.add_body(
        doc,
        "为避免结论只来自 Qwen 系列，本文按冻结范围在 BIRD 全量上补充 Llama-3.2-3B-Instruct。其 oracle EX 为 33.90%；随机加入 5 列后为 31.36%，下降 2.54 个百分点；删除 1 个 gold 访问列后为 19.62%，下降 14.28 个百分点。直接比较时，+5 比 -1 高 11.73 个百分点，题级区间 [9.32, 14.08]，数据库成组区间 [6.04, 16.42]。要求实际加满 5 列后保留 1,521 题，差值仍为 11.83 个百分点。",
    )
    base.add_table(
        doc,
        "表 10  Llama-3.2-3B 的 BIRD 受控比较",
        ["比较", "EX 或差值", "相对 Oracle", "题级 95% 区间", "数据库成组 95% 区间"],
        [
            ["Oracle", "33.90%", "0.00", "—", "—"],
            ["随机 +5", "31.36%", "-2.54", "[-4.50, -0.59]", "[-5.49, -0.13]"],
            ["删除 1 列", "19.62%", "-14.28", "[-16.49, -12.06]", "[-18.35, -9.77]"],
            ["+5 相对 -1", "+11.73", "—", "[9.32, 14.08]", "[6.04, 16.42]"],
        ],
        [1.22, 1.05, 1.00, 1.55, 1.62],
        numeric_cols=(1, 2, 3, 4),
        font_size=8.6,
    )
    base.add_body(
        doc,
        "Llama 的 GRAST A 集 EX 从 K=8 的 21.38% 上升到 K=32 的 22.82%，K=64 与 K=32 并列。按并列取较小 K 的冻结规则选择 K=32，在 B 集得到 25.55% EX、93.75% gold 召回和平均 24.53 个干扰列。该结果再次表明最佳预算由排序器与生成模型共同决定：Llama 偏好比 0.6B 和 Coder 更大的 K，但 EX 没有随召回单调增加。",
    )
    base.add_table(
        doc,
        "表 11  Llama-3.2-3B 的 GRAST 预算选择",
        ["分片", "K", "EX", "Gold 召回", "平均干扰列", "用途"],
        [
            ["A", "8", "21.38%", "72.10%", "4.16", "候选"],
            ["A", "16", "22.29%", "85.47%", "10.97", "候选"],
            ["A", "24", "22.56%", "90.93%", "17.81", "候选"],
            ["A", "32", "22.82%", "94.28%", "24.46", "选中"],
            ["A", "48", "22.16%", "97.87%", "36.76", "候选"],
            ["A", "64", "22.82%", "99.14%", "46.92", "并列但更大"],
            ["B", "32", "25.55%", "93.75%", "24.53", "冻结报告"],
        ],
        [0.62, 0.55, 0.82, 1.10, 1.10, 1.55],
        numeric_cols=(1, 2, 3, 4),
        font_size=8.5,
    )


def add_negative_results(doc):
    base.add_heading(doc, "6 E3 与剪枝负结果分析", 1)
    base.add_heading(doc, "6.1 E3 v1 的总体负结果", 2)
    base.add_body(
        doc,
        "E3 v1 相对 GRAST@256 平均每题加入 1.84 列、移除 2.91 列，共有 1,197 道题的列集合发生变化。统一到与新剂量实验相同的生成引擎后，0.6B 净增 0.59 个百分点，包含 27 题错变对和 18 题对变错；Coder 净增 0.72 个百分点，包含 46 题错变对和 35 题对变错。两个净差的配对区间均覆盖零。由此，E3 仍不能被表述为稳定改进，其结果应归类为负结果。",
    )
    base.add_table(
        doc,
        "表 12  统一生成引擎下 E3 v1 相对 GRAST 的执行翻转",
        ["模型", "基准 EX", "E3 EX", "错变对", "对变错", "净变化", "95% 区间"],
        [
            ["Qwen3-0.6B", "11.86%", "12.45%", "27", "18", "+0.59", "[-0.26, 1.43]"],
            ["Qwen2.5-Coder-1.5B", "23.79%", "24.51%", "46", "35", "+0.72", "[-0.52, 1.83]"],
        ],
        [1.42, 0.82, 0.82, 0.67, 0.67, 0.72, 1.25],
        numeric_cols=(1, 2, 3, 4, 5, 6),
        font_size=8.8,
    )
    base.add_body(
        doc,
        "尤其值得注意的是，在 gold 列完全不变、只改变干扰列的 1,071 道题中，0.6B 有 25 题变对、18 题变错，Coder 有 41 题变对、34 题变错。即使 E3 没有漏掉新的查询所用列，干扰列交换仍会改变表连接、别名和条件生成，产生方向相反的翻转。",
    )
    base.add_heading(doc, "6.2 E3 换列类别分析", 2)
    base.add_table(
        doc,
        "表 13  E3 列集合变化类别与执行差",
        ["变化类别", "题数", "0.6B 净变化", "Coder 净变化", "解释"],
        [
            ["Gold 仅新增（可伴随干扰列变化）", "61", "+1.64", "+6.56", "子组较小  不能替代总体检验"],
            ["Gold 仅移除（可伴随干扰列变化）", "50", "+2.00", "0.00", "翻转极少  结果不稳定"],
            ["Gold 同时增删", "15", "0.00", "0.00", "样本不足"],
            ["仅改变干扰列", "1,071", "+0.65", "+0.65", "Gold 不变仍有双向翻转"],
            ["列集合不变", "337", "0.00", "0.00", "统一重跑预测保持不变"],
        ],
        [1.34, 0.64, 1.02, 1.02, 2.80],
        numeric_cols=(1, 2, 3),
        font_size=8.7,
    )
    base.add_body(
        doc,
        "这些分组按 Gold 列的变化命名，不意味干扰列保持不变：“Gold 仅新增”的 61 题中有 60 题同时改变干扰列，“Gold 仅移除”的 50 题全部同时改变干扰列。因此这些分组不能证明某一种 E3 操作有效。前两组样本量较小且置信区间宽；总体最稳定的现象反而是干扰列变化会造成双向翻转。E3 的论文价值不在于提高 EX，而在于揭示列级指标与生成行为之间的非单调关系。",
    )
    base.add_heading(doc, "6.3 统一引擎复核的作用", 2)
    base.add_body(
        doc,
        "历史 E3 表格曾混用不同生成设置，使方法差异与引擎差异无法拆开。统一重跑后，两模型的方向都变为小幅正值，但区间仍覆盖零，说明正确结论不是‘E3 有负影响’，而是‘现有证据不足以证明 E3 有稳定收益’。论文只使用统一重跑数值；历史结果保留在归档中用于追溯，不再作为主证据。",
    )
    base.add_heading(doc, "6.4 删除式剪枝负结果", 2)
    base.add_body(
        doc,
        "删除式剪枝在 A 集选择规则后于 B 集独立评估。0.6B 净增 0.26 个百分点，95% 区间 [-0.65, 1.17]；Coder 净降 0.13 个百分点，区间 [-1.30, 1.04]。两模型分别误删 37 和 27 个 gold 列。剪枝同样未获得稳定正收益，应作为第二个负结果，而不是继续围绕 B 集调整规则。",
    )
    base.add_table(
        doc,
        "表 14  B 集删除式剪枝结果",
        ["模型", "规则", "基准 EX", "剪枝 EX", "净变化及区间", "删除列", "误删 Gold"],
        [
            ["Qwen3-0.6B", "tail25  K=8", "12.39%", "12.65%", "+0.26  [-0.65, 1.17]", "432", "37"],
            ["Qwen2.5-Coder-1.5B", "tail50  K=16", "23.73%", "23.60%", "-0.13  [-1.30, 1.04]", "729", "27"],
        ],
        [1.38, 1.02, 0.78, 0.78, 1.60, 0.63, 0.70],
        numeric_cols=(2, 3, 4, 5, 6),
        font_size=8.7,
    )
    base.add_body(
        doc,
        "E3 与剪枝共同说明，在不可恢复的单次模式选择流水线中，少量误删足以抵消减少干扰的收益。负结果不是论文的缺陷，而是支持非对称风险结论的重要证据。",
    )
    base.add_heading(doc, "6.5 冻结容忍边界下的实践等价", 2)
    base.add_body(
        doc,
        "为避免把‘区间覆盖零’误写成‘没有效应’，本文在查看 E3 与剪枝结论前，使用旧单种子列序实验 95% 区间的最大绝对端点并向上取整，冻结 0.6B 的容忍边界为 ±1.50 个百分点、Coder 为 ±2.22 个百分点。四个完整配对区间均被对应边界包含，因此可称在当前顺序噪声分辨率下实践不可区分。该分析只限定可支持的效应范围，不是形式化 TOST，也不能排除更小真实效应。",
    )
    base.add_table(
        doc,
        "表 15  E3 与剪枝的冻结容忍边界分析",
        ["模型", "实验", "净变化", "完整 95% 区间", "容忍边界", "最大可信收益", "最大可信损失"],
        [
            ["Qwen3-0.6B", "E3", "+0.59", "[-0.26, 1.43]", "±1.50", "1.43", "0.26"],
            ["Qwen3-0.6B", "剪枝", "+0.26", "[-0.65, 1.17]", "±1.50", "1.17", "0.65"],
            ["Coder-1.5B", "E3", "+0.72", "[-0.52, 1.83]", "±2.22", "1.83", "0.52"],
            ["Coder-1.5B", "剪枝", "-0.13", "[-1.30, 1.04]", "±2.22", "1.04", "1.30"],
        ],
        [1.18, 0.72, 0.72, 1.35, 0.88, 1.02, 1.02],
        numeric_cols=(2, 3, 4, 5, 6),
        font_size=8.4,
    )


def add_spider_results(doc):
    base.add_heading(doc, "7 Spider 独立复现", 1)
    base.add_heading(doc, "7.1 复现设置与评分审计", 2)
    base.add_body(
        doc,
        "Spider 复现沿用 BIRD 的模型、提示、解码、oracle 列定义和嵌套剂量，仅将 evidence 设为空并始终保留 table-only 行。两款模型分别完成 8 个条件，每个条件覆盖 1,034 题，即每模型 8,272 条预测。统一 SQLite 评分下，gold SQL 自比较为 1,034/1,034。首次预检发现 wta_1 中两题包含异常 UTF-8 文本；在任何模型评分前将连接改为返回原始 TEXT 字节，从而保留全部题目。",
    )
    base.add_body(
        doc,
        "原版 Spider 评测器固定官方 commit b7b5b8c，只增加只读数据库连接与异常文本读取。Gold 自比较仍为 1,034/1,034。原版解析器在 0.6B 和 Coder 的 oracle 预测中分别报告 346 和 306 条解析失败；这些记录可能来自无效 SQL，也可能来自解析器不支持的合法写法，因此本文不把解析失败直接等同于模型语法错误。",
    )
    base.add_heading(doc, "7.2 全量结果", 2)
    base.add_table(
        doc,
        "表 16  Spider 全量结果",
        ["评分口径", "模型", "Oracle", "+5", "+5 相对值", "-1", "-1 相对值"],
        [
            ["统一 SQLite", "Qwen3-0.6B", "50.39%", "44.00%", "-6.38", "24.18%", "-26.21"],
            ["统一 SQLite", "Qwen2.5-Coder-1.5B", "69.92%", "63.35%", "-6.58", "42.26%", "-27.66"],
            ["Spider 原版", "Qwen3-0.6B", "41.01%", "34.43%", "-6.58", "18.38%", "-22.63"],
            ["Spider 原版", "Qwen2.5-Coder-1.5B", "58.90%", "47.68%", "-11.22", "35.20%", "-23.69"],
        ],
        [1.08, 1.42, 0.72, 0.72, 0.92, 0.72, 0.92],
        numeric_cols=(2, 3, 4, 5, 6),
        font_size=8.6,
    )
    base.add_picture(doc, SOURCE / "spider_replication_20261106/dose_curve_official.png", "图 5  Spider 原版执行评测器下的剂量曲线", width=6.95)
    base.add_body(
        doc,
        "两种评分口径均复现 BIRD 的方向。统一 SQLite 下，+5 相对 -1 的全量优势为 19.83 和 21.08 个百分点；原版 Spider 下为 16.05 和 12.48 个百分点。绝对 EX 因评测器处理行序、列映射和解析失败的方式不同而不能互换，但四组配对比较均显示删除一个必需列比加入五个随机干扰列损失更大。",
    )
    base.add_heading(doc, "7.3 精确剂量与数据库成组稳健性", 2)
    base.add_body(
        doc,
        "Spider 中有 36 道题无法加满 5 个干扰列，40 道题没有可移除的 gold 物理列。要求 +5 与 -1 都实际完成后得到 958 道共同题。统一 SQLite 下，+5 相对 -1 的优势为 21.50 和 23.07 个百分点，数据库成组 95% 区间分别为 [17.17, 26.39] 和 [18.07, 28.44]；原版评分下，优势为 17.12 和 13.67 个百分点，区间分别为 [13.07, 21.67] 和 [7.72, 20.23]。",
    )
    base.add_table(
        doc,
        "表 17  Spider 精确剂量共同题的 +5 相对 -1 比较",
        ["评分口径", "模型", "题数", "差值", "数据库成组 95% 区间", "数据库方向"],
        [
            ["统一 SQLite", "Qwen3-0.6B", "958", "+21.50", "[17.17, 26.39]", "总体为正"],
            ["统一 SQLite", "Qwen2.5-Coder-1.5B", "958", "+23.07", "[18.07, 28.44]", "总体为正"],
            ["Spider 原版", "Qwen3-0.6B", "958", "+17.12", "[13.07, 21.67]", "19 正 1 持平"],
            ["Spider 原版", "Qwen2.5-Coder-1.5B", "958", "+13.67", "[7.72, 20.23]", "16 正 2 负 2 持平"],
        ],
        [1.08, 1.42, 0.55, 0.70, 1.55, 1.28],
        numeric_cols=(2, 3, 4),
        font_size=8.6,
    )
    base.add_heading(doc, "7.4 评分器分歧", 2)
    base.add_body(
        doc,
        "两种评分器在 oracle 条件下对 0.6B 和 Coder 分别有 115 与 180 道题判定不同。统一 SQLite 忽略结果行序并把结果视为行集合；原版评测器依据 SQL 解析得到的 SELECT 列映射比较结果。本文把方向一致视为稳健性证据，不把某一口径的绝对值解释为能力上限。",
    )
    base.add_heading(doc, "7.5 三种列序重复", 2)
    base.add_body(
        doc,
        "Spider 的 oracle、+5 与 -1 条件分别运行 3 个独立固定列序种子。12 个模型—条件—评分组合相对原顺序的数据库成组 95% 区间均覆盖零；种子间标准差为 0.15—0.90 个百分点。该波动足以影响小幅差异，但远小于 +5 与 -1 之间 12—23 个百分点的主效应。完整逐条件均值、标准差和区间保存在实验归档中。",
    )


def add_cross_analysis(doc):
    base.add_heading(doc, "8 跨实验综合分析", 1)
    base.add_heading(doc, "8.1 从受控剂量到真实排序", 2)
    base.add_body(
        doc,
        "Oracle 剂量说明 gold 访问列缺失具有较高平均成本，GRAST 曲线则展示真实排序中的折中。K 增加时召回提高、干扰列同时增加；生成模型必须在两种效应之间取得平衡。0.6B、Coder 与 Llama 在 A 集分别选择 K=8、16 和 32，说明预算不能脱离生成器设定。由此不能从 oracle 结论直接推出完整模式总是最佳，而应推出更保守的错误权重和模型相关预算。",
    )
    base.add_heading(doc, "8.2 E3 负结果如何支持主结论", 2)
    base.add_body(
        doc,
        "E3 的零收益并非与主结论矛盾。E3 同时增加和删除列，平均每题删除数量高于增加数量。即使整体检索指标略有改善，少量关键字段删除也可能产生高成本，而新增或替换干扰列又会引起顺序与连接行为变化。统一引擎后，两模型均为小幅净增，但完整区间被预先冻结的列序容忍边界包含；在当前实验分辨率下，最大可信收益只有 1.43 和 1.83 个百分点。E3 因此构成对错误成本机制的现实检验，而不是一项被包装为成功的方法贡献。",
    )
    base.add_heading(doc, "8.3 模型差异", 2)
    base.add_body(
        doc,
        "Coder 的 oracle EX 明显高于 0.6B，但它对加入 5 个随机干扰列的下降也更大；Llama 的 oracle EX 位于两者之间，而 +5 只下降 2.54 个百分点，-1 却下降 14.28 个百分点。不同模型的噪声斜率和最优 K 并不随参数规模单调变化。低基线模型可能受 SQL 结构能力限制，额外噪声的边际损失较小；代码专门化模型能够利用正确模式获得更高分，也可能给干扰列更大改变空间。该解释仍属于机制推断，不能由三款模型建立普遍规律。",
    )
    base.add_heading(doc, "8.4 检索指标不能替代执行评测", 2)
    base.add_body(
        doc,
        "GRAST 的召回率在 K=64 接近 99%，但三模型 EX 均未随召回单调提高；E3 改变 1,197 道题的列集合，却没有稳定执行收益；剪枝删除数百列，也没有可分辨的提高。三个结果从不同角度表明，模式连接指标只能描述可见结构，不能完整描述生成器如何使用这些结构。面向部署的预算选择必须绑定具体生成模型并以执行结果验证。",
    )


def add_discussion_and_limits(doc):
    base.add_heading(doc, "8 讨论 系统启示与有效性威胁", 1)
    base.add_heading(doc, "8.1 非对称风险的工程含义", 2)
    base.add_body(
        doc,
        "BIRD、Spider 与跨模型家族结果共同支持一个限定性结论：对当前三款本地小模型，删除一个 gold SQL 实际访问列的平均损失大于加入五个随机同库列；GRAST 高分困难列将差距缩小到约 3.4—3.7 个百分点，却未反转方向。加列时正确字段仍可见，删列时模型只能猜测字段、改变目标或遗漏连接，但漏列审计也表明 gold 访问列不必然在逻辑上不可替代。困难干扰会显著放大损失，所以该结果既不等于“干扰无害”，也不能推出完整模式总是最佳。",
    )
    base.add_heading(doc, "8.2 面向系统设计的建议", 2)
    base.add_body(
        doc,
        "系统应在目标生成器上分别测量漏列、随机假阳性和困难假阳性的成本，并据此选择 K；若采用激进剪枝，应提供二次检索或全模式回退。小幅增益需要同时报告题级翻转、置信区间和数据库异质性。E3 与删除式剪枝的负结果说明，即使检索指标改善，也不能跳过生成器绑定的执行验证。",
    )
    base.add_heading(doc, "8.3 有效性威胁与局限性", 2)
    base.add_body(
        doc,
        "构造效度方面，oracle 依赖 gold SQL，且物理数据库仍含提示中隐藏的列；本文用 SQLite authorizer 记录实际访问，并通过漏列审计区分替代写法与猜中隐藏列。随机列可能低估困难假阳性，大剂量还会饱和；因此补充 GRAST 高分、同表和低分对照，并把主结论限定在近乎完全可达的 +5 与 -1。",
    )
    base.add_body(
        doc,
        "内部效度方面，BIRD 五种、Spider 三种列序用于刻画输入波动；GRAST checkpoint 曾使用 BIRD dev，A/B 划分只能隔离本文的 K 与剪枝选择。统计上，核心比较采用数据库成组 Bootstrap，Spider 同时报告统一与原版评分。4 道不稳定 gold 题在所有条件均计 0；长度截断只涉及核心翻转中的 3 题和 0 题，因而不足以解释主要方向。",
    )
    base.add_body(
        doc,
        "外部效度仍受模型和数据范围限制。三款模型仅覆盖 0.6B—3B，Llama 也只运行 BIRD 核心剂量与 K 曲线；BIRD 与 Spider 均为公开 dev，可能存在训练污染。GRAST 高分只是困难性的一个操作化定义，尚未覆盖名称近似、同类型、外键邻接和真实线上检索分布。因此，本文把结论定位为当前协议内的配对效应，不解释为排行榜成绩或所有模式选择系统的普遍规律。",
    )


def add_conclusion_refs_appendix(doc):
    base.add_heading(doc, "9 结论", 1)
    base.add_body(
        doc,
        "本文按照冻结协议，在 BIRD 与 Spider 完整公开开发集上研究小型语言模型面对模式选择错误时的执行行为。两个 Qwen 模型的随机和困难干扰实验、Spider 双评分器复现以及 Llama-3.2-3B 跨家族验证共同表明，在当前协议下，删除一个 gold SQL 实际访问列造成的平均损失大于加入五个列。困难干扰显著缩小了差距，却未在当前共同题集上反转方向。三款模型的 GRAST 最优 K 不同，Recall 与执行准确率也不同步。",
    )
    base.add_body(
        doc,
        "BIRD 五种列序和 Spider 三种列序说明，平均 EX 可以掩盖大量题级翻转，但顺序波动区间仍远小于核心 +5 与 -1 差值。统一引擎后的 E3 v1 与删除式剪枝是实践不可区分的负结果：其完整区间被事先冻结的列序容忍边界包含，剪枝还会误删 gold 列。漏列审计进一步发现，官方 EX 会把猜中隐藏列的 SQL 判对，而真正不使用被删列的替代写法极少。上述证据说明，检索指标改善不能保证 SQL 执行改善。本文不提出新的通用选择算法，也不提出无条件召回优先规则；结论只适用于当前三款小模型、公开 dev、既定提示和受控干预。",
    )
    base.add_heading(doc, "参考文献", 1)
    refs = [
        "T. Yu, R. Zhang, K. Yang, et al. Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task. EMNLP, 2018, pp. 3911-3921. DOI: 10.18653/v1/D18-1425.",
        "J. Li, B. Hui, G. Qu, et al. Can LLM Already Serve as A Database Interface? A BIg Bench for Large-Scale Database Grounded Text-to-SQLs. Advances in Neural Information Processing Systems 36, 2023. DOI: 10.52202/075280-1835.",
        "J. Guo, Z. Zhan, Y. Gao, et al. Towards Complex Text-to-SQL in Cross-Domain Database with Intermediate Representation. ACL, 2019, pp. 4524-4535. DOI: 10.18653/v1/P19-1444.",
        "B. Wang, R. Shin, X. Liu, O. Polozov, and M. Richardson. RAT-SQL: Relation-Aware Schema Encoding and Linking for Text-to-SQL Parsers. ACL, 2020, pp. 7567-7578. DOI: 10.18653/v1/2020.acl-main.677.",
        "X. V. Lin, R. Socher, and C. Xiong. Bridging Textual and Tabular Data for Cross-Domain Text-to-SQL Semantic Parsing. Findings of EMNLP, 2020, pp. 4870-4888. DOI: 10.18653/v1/2020.findings-emnlp.438.",
        "T. Scholak, N. Schucher, and D. Bahdanau. PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models. EMNLP, 2021, pp. 9895-9901. DOI: 10.18653/v1/2021.emnlp-main.779.",
        "H. Li, J. Zhang, C. Li, and H. Chen. RESDSQL: Decoupling Schema Linking and Skeleton Parsing for Text-to-SQL. AAAI, 2023, 37(11): 13067-13075. DOI: 10.1609/aaai.v37i11.26535.",
        "M. Pourreza and D. Rafiei. DIN-SQL: Decomposed In-Context Learning of Text-to-SQL with Self-Correction. Advances in Neural Information Processing Systems 36, 2023. DOI: 10.52202/075280-1577.",
        "K. Maamari, F. Abubaker, D. Jaroslawicz, and A. Mhedhbi. The Death of Schema Linking? Text-to-SQL in the Age of Well-Reasoned Language Models. arXiv:2408.07702, 2024.",
        "G. Katsogiannis-Meimarakis, K. Mirylenka, P. Scotton, F. Fusco, and A. Labbi. In-depth Analysis of LLM-based Schema Linking. EDBT, 2026, pp. 117-130. DOI: 10.48786/edbt.2026.11.",
        "Y. Wang, P. Liu, and X. Yang. LinkAlign: Scalable Schema Linking for Real-World Large-Scale Multi-Database Text-to-SQL. EMNLP, 2025, pp. 977-991. DOI: 10.18653/v1/2025.emnlp-main.51.",
        "A. Safdarian, M. Mohammadi, E. J. Bashirloo, M. S. Naderi, and H. Faili. SchemaGraphSQL: Efficient Schema Linking with Pathfinding Graph Algorithms for Text-to-SQL on Large-Scale Databases. Findings of EACL, 2026, pp. 2585-2599. DOI: 10.18653/v1/2026.findings-eacl.134.",
        "S. Piao, J. Lee, and S. Park. LitE-SQL: A Lightweight and Efficient Text-to-SQL Framework with Vector-based Schema Linking and Execution-Guided Self-Correction. Findings of EACL, 2026, pp. 3593-3608. DOI: 10.18653/v1/2026.findings-eacl.186.",
        "Y. Zhou, F. Zhang, Z. Guo, et al. SQLStructEval: Structural Evaluation of LLM Text-to-SQL Generation. Findings of IJCNLP-AACL, 2026, pp. 2404-2422.",
        "T. Yu et al. Spider Official Evaluation Code, commit b7b5b8c. https://github.com/taoyds/spider, accessed 2026-11-06.",
        "W. Lei, W. Wang, Z. Ma, T. Gan, W. Lu, M.-Y. Kan, and T.-S. Chua. Re-examining the Role of Schema Linking in Text-to-SQL. EMNLP, 2020, pp. 6943-6954. DOI: 10.18653/v1/2020.emnlp-main.564.",
        "Z. Yuan, H. Chen, Z. Hong, Q. Zhang, F. Huang, Q. Li, and X. Huang. Knapsack Optimization-Based Schema Linking for LLM-Based Text-to-SQL Generation. ICDE, 2026, pp. 531-544. DOI: 10.1109/ICDE65706.2026.00046.",
        "H. Lu, F. Li, D. Han, and Y. Zhang. DSR-SQL: Dual-Schema Reasoning for Text-to-SQL and PI-MCE Optimized Schema Linking. EMNLP, 2026, pp. 38396-38410. DOI: 10.18653/2026.emnlp-main.1688.",
        "Z. Wang, Y. Zheng, Z. Cao, X. Zhang, Z. Wei, P. Fu, Z. Luo, W. Chen, and X. Bai. AutoLink: Autonomous Schema Exploration and Expansion for Scalable Schema Linking in Text-to-SQL at Scale. AAAI, 2026, 40(40): 33809-33817. DOI: 10.1609/aaai.v40i40.40672.",
        "Z. Shen, P. Vougiouklis, C. Diao, K. Vyas, Y. Ji, and J. Z. Pan. Improving Retrieval-augmented Text-to-SQL with AST-based Ranking and Schema Pruning. EMNLP, 2024, pp. 7865-7879. DOI: 10.18653/v1/2024.emnlp-main.449.",
        "J. Song, H. Zan, K. Zhang, L. Mu, Y. Han, H. Hua, and M. Peng. JOLT-SQL: Joint Loss Tuning of Text-to-SQL with Confusion-aware Noisy Schema Sampling. EMNLP, 2025, pp. 6040-6053. DOI: 10.18653/v1/2025.emnlp-main.308.",
        "J. Lee, J.-S. Lee, J. Lee, Y. Choi, and J.-H. Lee. DCG-SQL: Enhancing In-Context Learning for Text-to-SQL with Deep Contextual Schema Link Graph. ACL, 2025, pp. 15397-15412. DOI: 10.18653/v1/2025.acl-long.748.",
    ]
    for idx, ref in enumerate(refs, 1):
        base.add_reference(doc, idx, ref)

    # The main manuscript ends with the references. Reproducibility matrices and
    # checklists remain in the project archive and are not counted against the
    # target conference page limit.
    return

    base.add_heading(doc, "附录 A 完整实验矩阵", 1)
    base.add_table(
        doc,
        "表 A1  实验模块与证据类型",
        ["模块", "条件", "选择规则", "报告内容"],
        [
            ["BIRD 列序", "原顺序  固定随机顺序", "无调参", "EX  双向翻转  配对区间"],
            ["BIRD 多种子列序", "GRAST@256 的 5 个固定种子", "无调参", "均值  样本标准差  数据库成组区间"],
            ["BIRD Oracle", "0  +5  +10  +20  +50  -1  -2  -4", "嵌套固定序列", "实际剂量  饱和题  EX  区间"],
            ["Llama 验证", "Oracle  +5  -1  K=8—64", "A 选 K  B 报告", "跨模型家族方向与预算"],
            ["困难干扰", "GRAST 高分  低分  同表随机", "B 分片冻结", "EX  难度对照  精确剂量"],
            ["漏列审计", "Drop1 的三个固定列序探针", "冻结 166 题", "替代 SQL  隐藏列引用  结构线索"],
            ["GRAST", "K=8 16 24 32 48 64", "A 选 K  B 报告", "EX  Recall  干扰列数"],
            ["E3 v1", "GRAST@256 对 E3@256", "统一引擎重跑", "负结果  增删列  执行翻转"],
            ["剪枝", "每题最多删除一列", "A 选规则  B 报告", "负结果  净 EX  误删 Gold"],
            ["Spider", "Oracle  +5  +10  +20  +50  -1  -2  -4", "结果前冻结", "双评分  精确剂量  数据库成组"],
            ["Spider 多种子", "Oracle  +5  -1 各 3 个种子", "结果前冻结", "双评分均值  标准差  成组区间"],
            ["实践等价", "E3 与剪枝完整配对区间", "旧列序边界预先冻结", "最大可信收益与损失"],
        ],
        [1.10, 2.35, 1.35, 1.95],
        font_size=8.7,
    )
    base.add_heading(doc, "附录 B 可复现性清单", 1)
    checklist = [
        "数据范围  BIRD dev 1,534 题  Spider dev 1,034 题  不缩题。",
        "模型范围  Qwen3-0.6B、Qwen2.5-Coder-1.5B-Instruct 与 Llama-3.2-3B-Instruct  本地运行。",
        "生成参数  vLLM FP16  贪心  固定 seed  关闭 thinking  1,024 token 上限。",
        "输入冻结  保存题目映射、变体定义、输入哈希和脚本哈希。",
        "执行安全  SQLite 只读连接  30 秒超时  异常和空 SQL 计错。",
        "剂量审计  同时报告请求剂量、平均实际剂量、饱和题和共同可达题集。",
        "统计口径  同题配对差  题目级 Bootstrap  核心比较增加数据库成组 Bootstrap。",
        "顺序重复  BIRD 每个 Qwen 模型 5 个种子  Spider 每条件每模型 3 个种子。",
        "实践等价  容忍边界由旧列序噪声预先冻结  报告完整区间和最大可信效应。",
        "评分审计  Spider Gold 自比较  双评分器  原版解析失败与逐题分歧记录。",
        "隐藏列审计  对漏列后执行正确 SQL 解析列引用，区分替代写法与猜中隐藏列。",
        "Gold 可评分性审计  记录超时、时间依赖与排除异常 Gold 的敏感性结果。",
        "生成完整性审计  分条件保存 finish_reason、输出 token 数与截断翻转。",
        "发布归档  包含逐题变体、预测、评分、数据库哈希和可直接运行的环境锁定文件。",
        "选择隔离  GRAST 与剪枝仅在 A 集选择  B 集报告  明确上游 checkpoint 限制。",
        "负结果纪律  E3 与剪枝不显著时保持负结果  不在 B 集继续调参。",
    ]
    for i, item in enumerate(checklist, 1):
        base.add_contribution(doc, str(i), "", item)

    base.add_heading(doc, "附录 C 结论边界与后续增强", 1)
    base.add_body(
        doc,
        "本文证据足以支持：在当前三款本地小模型、BIRD 与 Spider 公开开发集和既定提示表示下，删除一个 gold SQL 实际访问列的平均执行代价高于加入五个随机列；在两个 Qwen 模型的 B 分片加入五个 GRAST 高分非 gold 列时，该方向仍保持但差距显著缩小。本文不支持所有模型都应输入完整模式、任何干扰都比漏列无害、Gold 访问列都逻辑不可替代、GRAST 的 K 可直接迁移、E3 永远无效或剪枝在任何恢复机制下都无效。",
    )
    base.add_body(
        doc,
        "若继续增强 CCF-B 投稿，优先增加 7B 级模型、在 Llama 上补困难干扰，并将名称近似、同类型和外键邻接等困难来源分别消融。漏列审计还可加入规则或搜索驱动的 SQL 重写器，以扩大替代写法的搜索覆盖。上述内容属于后续计划，未被写成已完成结果。",
    )


def build():
    base.create_assets()
    doc = Document()
    base.configure_document(doc)
    add_title_block(doc)
    add_abstract(doc)
    add_introduction(doc)
    add_related_work(doc)
    add_problem_formulation(doc)
    add_experimental_design(doc)
    add_bird_results(doc)
    add_negative_results(doc)
    add_spider_results(doc)
    add_discussion_and_limits(doc)
    add_conclusion_refs_appendix(doc)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.core_properties.title = "预算约束下小型语言模型文本到 SQL 模式选择的非对称错误成本分析"
    doc.core_properties.subject = "面向 CCF-B 数据库会议的中文正式正文稿"
    doc.core_properties.keywords = "文本到 SQL; 模式选择; 预算约束; 负结果; 执行准确率; 小型语言模型"
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()

