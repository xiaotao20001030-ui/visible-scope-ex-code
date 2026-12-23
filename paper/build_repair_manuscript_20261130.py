"""Rebuild the 2026-11-30 Chinese manuscript from the frozen template and repair results."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import re

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches
from docx.text.paragraph import Paragraph

import build_schema_analysis_paper as style


PAPER_DIR = Path(__file__).resolve().parent
TEMPLATE = PAPER_DIR / "中文CCFB严格正文稿_预算约束下小模型Text_to_SQL模式选择_20261111.docx"
REPAIR_DIR = PAPER_DIR.parent / "experiments/07_Targeted_Repair_Followup"
ARCHIVED_RESULTS = REPAIR_DIR / "results/unified_recheck"
HOLDOUT_RESULTS = REPAIR_DIR / "fresh_holdout_20261124/unified_recheck"


def build_manuscript(output):
    if output.resolve() == TEMPLATE.resolve():
        raise ValueError("Output must be distinct from the frozen manuscript template")
    doc = Document(TEMPLATE)
    original = list(doc.paragraphs)
    tree = doc._body._body
    bookmark_id = max(int(x.get(qn("w:id"))) for x in tree.xpath(".//w:bookmarkStart")) + 1

    # Verify the exact source sections used as insertion points.
    anchors = {
        2: "摘  要",
        5: "1 引言",
        18: "2 相关工作",
        68: "5 BIRD 实验结果",
        147: "8 讨论 系统启示与有效性威胁",
        152: "8.3 有效性威胁与局限性",
        156: "9 结论",
        159: "参考文献",
    }
    if any(original[index].text != title for index, title in anchors.items()):
        raise ValueError("The frozen manuscript template has unexpected section boundaries")

    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))


    def place(anchor, formatter, *args, **kwargs):
        start = len(tree) - 1
        result = formatter(doc, *args, **kwargs)
        for element in list(tree)[start:-1]:
            anchor._p.addprevious(element)
        return result


    def replace_single_run(paragraph, value):
        assert len(paragraph.runs) == 1, paragraph.text
        paragraph.runs[0].text = value


    def append_text(paragraph, value, size=10.0):
        style.set_run_font(paragraph.add_run(value), size, serif=True)


    def bookmark(paragraph, name):
        nonlocal bookmark_id
        for tag, where in (("bookmarkStart", 1 if paragraph._p.pPr is not None else 0),
                           ("bookmarkEnd", len(paragraph._p))):
            element = OxmlElement("w:" + tag)
            element.set(qn("w:id"), str(bookmark_id))
            if tag == "bookmarkStart":
                element.set(qn("w:name"), name)
            paragraph._p.insert(where, element)
        bookmark_id += 1


    def link(paragraph, text, target):
        h = OxmlElement("w:hyperlink")
        h.set(qn("w:anchor"), target)
        r = paragraph.add_run(text)
        style.set_run_font(r, 10.0, color="17365D", serif=True)
        r.underline = True
        h.append(r._r)
        paragraph._p.append(h)


    def body(anchor, value):
        return place(anchor, style.add_body, value)


    def heading(anchor, value, level, target=None):
        paragraph = place(anchor, style.add_heading, value, level)
        if target:
            bookmark(paragraph, target)
        return paragraph


    def table(anchor, title, fields, data, widths, target):
        t = place(anchor, style.add_table, title, fields, data, widths,
                  numeric_cols=tuple(range(2, len(fields))))
        for c, width in zip(t.columns, widths):
            c.width = Inches(width)
        for row in list(t.rows)[:-1]:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next = True
        caption = Paragraph(t._tbl.getprevious(), doc._body)
        bookmark(caption, target)


    old = read(ARCHIVED_RESULTS / "results/summary.json")
    new = read(HOLDOUT_RESULTS / "results/summary.json")["new_B_complete"]["pooled"]
    trigger = read(ARCHIVED_RESULTS / "trigger_summary.json")
    fresh_compare = read(HOLDOUT_RESULTS / "trigger_summary.json")["new_complete:B"]["pooled"]["overall"]
    audit = read(ARCHIVED_RESULTS / "audit.json")
    assert [(c["question_id"], c["arm"], c["old_ex"], c["new_ex"], c["new_sf_ex"])
            for c in audit["changes"]] == [("464", "expand", 0, 1, 0)]
    b = old["archived_B_missing"]["pooled"]
    assert old["archived_A_missing"]["pooled"]["arms"]["expand"]["ex"] == 12
    assert (b["arms"]["always_patch"]["wrong_to_right"], b["arms"]["always_patch"]["first_correct_hidden_to_faithful"]) == (4, 11)
    assert new["arms"]["retry"]["ex"] == new["arms"]["always_patch"]["ex"] == 43

    replace_single_run(original[1], "中文正式正文稿  2026 年 11 月 30 日")
    append_text(original[3], "两款 Qwen 模型的定向补列对照进一步显示，补列能恢复部分已答对查询的可见列合规，但在新留出的参考列齐全题上与普通重试的执行准确率相同。")
    old_intro = original[7].text
    replace_single_run(original[7], old_intro.replace("却也引入不可恢复的选择错误", "也可能使单轮生成器缺少所需字段"))
    intro = body(original[18], "为检验这些代价对二次生成的含义，本文在两个 Qwen 模型上补充了定向补列对照。对应证据见")
    link(intro, "第 8 节", "repair_results")
    append_text(intro, "。")

    heading(original[68], "4.8 定向补列与重试对照", 2, "repair_protocol")
    body(original[68], "补充实验使用 Qwen3-0.6B 和 Qwen2.5-Coder-1.5B-Instruct，复用首轮 GRAST@256 的模式与 SQL。普通反馈重试使用原模式，排序扩列按原检索分数补列，定向补列优先处理首轮读取的隐藏物理列及 SQLite 报错可唯一定位的不可见列，再按问题、公开 evidence、首轮 SQL 的词面匹配和检索排名排序。扩列和定向补列均最多增加四列，超过 320 个 schema token 时，从可移除的原列中优先移除低排名列。每个策略至多再生成一次，输出上限为 1,024 tokens。")
    body(original[68], "参考 SQL 用于离线评分和实验队列分组。可见列 EX 要求普通 EX 判对、SQL 能编译且 SQLite 解析的物理列均在该轮提供的模式中。与首轮相比，普通 EX 由 0 变 1 记为救回，由 1 变 0 记为改错。首轮普通 EX 已判对但读取隐藏列、二轮通过可见列 EX 的样本单独计数。策略之间以同模型、同题配对比较，按数据库成组重采样 5,000 次估计 95% 区间。")

    for i, chapter in ((147, "9"), (148, "9.1"), (150, "9.2"), (152, "9.3"), (156, "10")):
        paragraph = original[i]
        replace_single_run(paragraph, re.sub(r"^\d+(?:\.\d+)?", chapter, paragraph.text))

    anchor = original[147]
    heading(anchor, "8 定向补列的收益与风险", 1, "repair_results")
    heading(anchor, "8.1 评分复核与评估队列", 2)
    body(anchor, "首先用一致的评分口径复核 4,356 条历史记录。第 464 题位于 A 组。排序扩列与普通重试提交了相同 SQL，同一数据库上的预测与参考结果集合均为 368 条。重评将排序扩列的普通 EX 从 0 更正为 1。这两种策略均未向模型提供该 SQL 读取的 set_translations.translation，所以对应可见列 EX 为 0。A 组排序扩列从 11/236 更新为 12/236，B 组与上轮参考列齐全组的评分一致。旧评分记录只有 0/1，无法确定该次误判的具体原因。")
    body(anchor, "归档漏列 B 组包含 125 道首轮遗漏至少一个参考物理列的题，上轮参考列齐全组另有 120 题。排除前序修补分析使用的 363 题后，从 BIRD 公共 dev 的 B 组其余 522 道参考列齐全题中按固定哈希选取 120 题，覆盖 11 个数据库。新题在规则冻结后运行，用来评估参考列齐全时的再生成风险。")

    heading(anchor, "8.2 定向补列与普通重试的配对差值", 2)
    p = body(anchor, "普通 EX、可见列 EX 和首轮翻转的逐组汇总见")
    link(p, "表 18", "repair_outcomes")
    append_text(p, "。")
    methods = {"retry": "普通反馈重试", "expand": "排序扩列", "always_patch": "定向补列"}
    rows = []
    for label, group in (("漏列 B 组", b), ("上轮齐全组", old["new_B_complete"]["pooled"]), ("新留出齐全组", new)):
        n = group["arms"]["retry"]["n"]
        rows.append([f"{label}（{n}）", "首轮", group["baseline_ex"], group["baseline_sf_ex"], "—", "—", "—"])
        for key, title in methods.items():
            values = group["arms"][key]
            rows.append(["", title, values["ex"], values["sf_ex"], values["wrong_to_right"],
                         values["right_to_wrong"], values["first_correct_hidden_to_faithful"]])
    table(anchor, "表 18  补列与重试的执行结果及首轮翻转计数",
          ["队列（配对数）", "策略", "普通 EX", "可见列 EX", "救回", "改错", "恢复可见"],
          rows, [1.61, 1.35, .82, .9, .63, .63, .96], "repair_outcomes")
    body(anchor, "漏列 B 组中，定向补列相对首轮救回 4 个样本，另有 11 个已答对样本在二轮通过可见列核查。定向补列相对普通重试的普通 EX 差为 +1.20 个百分点（95% 区间 [−0.56, +3.68]）。")
    body(anchor, "新留出组的各策略普通 EX 均为 43/240（17.92%）。定向补列相对首轮救回 3 个、改错 3 个，相对普通重试的普通 EX 差为 0.00 个百分点（95% 区间 [−1.28, +1.05]），平均多用约 35 个二轮输入 tokens。").paragraph_format.keep_together = True
    assert [round(x, 2) for x in fresh_compare["ci95_pp_vs_retry_ex"]] == [-1.28, 1.05]

    heading(anchor, "8.3 按首轮信号分析收益与改错", 2)
    p = body(anchor, "分组依次检查首轮隐藏物理列读取、报错可唯一定位的不可见列和词面匹配。只有表名重合或排名先验的候选归入无列信号组。各组对照见")
    link(p, "表 19", "repair_signals")
    append_text(p, "。")
    signal_names = {"hidden_read": "首轮读取隐藏列", "resolved_error": "报错唯一定位列",
                    "lexical_only": "仅有词面提示", "no_column_signal": "无上述列信号"}
    rows = []
    for label, signal_group in (("漏列 B 组", "archived_missing:B"), ("上轮齐全组", "new_complete:B")):
        for key, title in signal_names.items():
            cell = trigger[signal_group]["pooled"]["triggers"][key]
            if cell["n"]:
                rows.append([label, title, cell["n"],
                             len(cell["vs_retry_ex"]["only_patch"]), len(cell["vs_retry_ex"]["only_control"]),
                             f"{cell['rescued_from_first']} / {cell['harmed_from_first']}",
                             cell["resolved_hidden_from_first"]])
    table(anchor, "表 19  首轮信号分层下的收益与改错",
          ["队列", "首轮信号", "样本数", "补列独对", "重试独对", "救回 / 改错", "恢复可见"],
          rows, [1.0, 1.5, .72, .88, .88, 1.04, .88], "repair_signals")
    body(anchor, "漏列 B 组中，首轮读取隐藏列的 43 个样本中，有 11 个在定向补列后恢复可见。普通重试对照下，定向补列独对第 367、496、564、1050 题，普通重试独对第 938 题。第 564 题首轮已答对，其收益是恢复可见。其余三题由仅有词面提示组救回。另有第 826 题报错唯一定位到 publisher_name，普通重试与定向补列均答对，定向补列通过了可见列核查。")
    body(anchor, "上轮齐全组定向补列的四个改错样本是第 668、1104、1276、1311 题。它们首轮执行探测成功，只有词面提示，二轮改错 SQL 均未读取新增列。第 668、1311 题在普通重试下仍答对，其余两题在普通重试下也改错。由于同类词面提示也出现在漏列组的三个真正救回中，现有错例不足以支持一处可稳定减少改错的选列调整。同名列延后作为消融，其在上轮齐全组逐题 EX 与原版相同，并在漏列 B 组丢失第 367 题的救回。新留出验证采用原定向规则。")

    p = body(original[152], "结合定向补列对照，可见列合规是需要单独监测的收益。首轮明确引用隐藏物理列时，补入该列能让部分已答对的查询符合当轮模式约束。仅有词面匹配的候选在当前数据中同时伴随救回和改错，策略价值应结合真实漏列分布及误改代价评估。")
    body(original[156], "二次生成的结论限于两款 Qwen 模型和固定 320-token 二轮模式预算。新留出题仍来自 BIRD 公共 dev，且参考列齐全由参考 SQL 离线确定，因此该验证反映的是该子集上的再生成风险。面向实际推理时，仍需依据当时可见的 SQL、数据库反馈和候选列线索判断。")
    p = body(original[159], "补列对照进一步表明，在固定预算下应分别报告执行正确率变化与可见列约束变化。两个 Qwen 模型在新留出的参考列齐全组上，定向补列与普通重试的普通 EX 相同。逐题救回、改错及评分复核见")
    link(p, "第 8 节", "repair_results")
    append_text(p, "。")

    doc.core_properties.modified = datetime(2026, 11, 30)
    doc.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="Output .docx path")
    args = parser.parse_args()
    build_manuscript(args.output)
    print(args.output.resolve())
