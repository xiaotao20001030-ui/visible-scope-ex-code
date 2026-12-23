#!/usr/bin/env python3
"""Build the advisor report from the unified re-evaluations and frozen holdout."""

import argparse
import json
from pathlib import Path

from write_report import ARM_NAMES, MODEL_NAMES

HERE = Path(__file__).resolve().parent
AUDITED = HERE / "results/unified_recheck"
FRESH = HERE / "fresh_holdout_20261124"
SIGNALS = {
    "hidden_read": "首轮读到隐藏列",
    "resolved_error": "报错唯一定位列",
    "lexical_only": "仅有词面提示",
    "no_column_signal": "无上述列信号",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def percent(correct, total):
    return f"{100 * correct / total:.2f}%"


def interval(bounds):
    return f"[{bounds[0]:+.2f}, {bounds[1]:+.2f}]"


def table(lines, headers, rows):
    lines.extend(["", "| " + " | ".join(headers) + " |",
                  "| " + " | ".join("---" for _ in headers) + " |"])
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    lines.append("")


def comparisons(lines, groups, arms):
    rows = []
    for title, group in groups:
        total = group["arms"]["retry"]["n"]
        first = f"{percent(group['baseline_ex'], total)} / {percent(group['baseline_sf_ex'], total)}"
        rows.append((title, "首轮", first, "—", "—", "—"))
        for arm in arms:
            result = group["arms"][arm]
            ex = f"{percent(result['ex'], total)} / {percent(result['sf_ex'], total)}"
            rows.append((title, ARM_NAMES[arm], ex,
                         f"{result['wrong_to_right']} / {result['right_to_wrong']}",
                         result["first_correct_hidden_to_faithful"], f"{result['mean_input_tokens']:.0f}"))
    table(lines, ("队列", "策略", "普通 EX / 可见列 EX", "救回 / 改错", "恢复可见", "二轮输入"), rows)


def case_ids(pairs):
    return "、".join(q for _, q in pairs) or "无"


def markdown():
    raw = read(HERE / "results/summary.json")
    audit = read(AUDITED / "audit.json")
    summary = read(AUDITED / "results/summary.json")
    signals = read(AUDITED / "trigger_summary.json")
    cases = read(AUDITED / "trigger_cases.json")
    fresh = read(FRESH / "unified_recheck/results/summary.json")["new_B_complete"]
    fresh_signals = read(FRESH / "unified_recheck/trigger_summary.json")["new_complete:B"]
    fresh_audit = read(FRESH / "unified_recheck/audit.json")
    manifest = read(FRESH / "manifest.json")
    before = raw["archived_A_missing"]["pooled"]
    a = summary["archived_A_missing"]["pooled"]
    b = summary["archived_B_missing"]["pooled"]
    complete = summary["new_B_complete"]["pooled"]
    fresh_pooled = fresh["pooled"]
    a_total = a["arms"]["expand"]["n"]
    b_total = b["arms"]["retry"]["n"]
    ablation = complete["arms"]["distinct_patch"]
    b_patch = b["arms"]["always_patch"]
    b_retry = signals["archived_missing:B"]["pooled"]["overall"]
    complete_retry = signals["new_complete:B"]["pooled"]["overall"]
    fresh_retry = fresh_signals["pooled"]["overall"]
    fresh_patch = fresh_pooled["arms"]["always_patch"]
    fresh_pair = fresh_retry["vs_retry_ex"]
    fresh_difference = 100 * fresh_retry["vs_retry_ex"]["net"] / fresh_patch["n"]
    q464 = {r["arm"]: r for r in audit["question_464"]}
    harm_rows = cases["new_complete:B:harmed"]
    harm_lookup = {
        "668": "徽章计数从 COUNT(*) 变为 SUM(T2.Id)。",
        "1104": "日期字面量去掉了时间部分。",
        "1276": "增写 DNA-II 条件，SQLite 将它解析为减法并报错。",
        "1311": "增写题目未要求的 TAT2 < 10 条件。",
    }
    lines = [
        "# 定向补列评分复核与留出验证",
        "",
        "肖涛　｜　2026 年 11 月 24 日",
        "",
        f"老师您好。本轮复核了第 464 题并更新 A 组排序扩列得分。归档 B 组中，原定向补列"
        f"救回 {b_patch['wrong_to_right']} 个样本，另有 {b_patch['first_correct_hidden_to_faithful']} 个首轮答对的样本"
        "在补列后通过可见列检查。按推理时能看到的信号复盘后，我采用原定向规则完成了另一批留出验证。",
        "",
        "## 第 464 题评分核对",
        "",
        "第 464 题属于 A 组，模型为 Qwen2.5-Coder-1.5B，数据库为 card_games。旧重试、排序扩列和原定向"
        "的评分输入均在第 116 行索引，提交 SQL、参考 SQL 和数据库标识逐项相同。数据库文件 SHA-256"
        " 与服务器归档匹配，保存的旧评分器与上轮复评评分器也逐字节相同。",
        "",
        f"模型 SQL 用 set_translations.translation 过滤卡包译名。BIRD 的普通 EX 比较去重后的结果集合，"
        f"预测与参考各返回 {q464['expand']['rescore']['prediction_distinct_rows']} 条去重记录，"
        "结果集合一致。旧评分记录仅有 0/1，无法还原当时的异常类型。首轮反馈记录的 2 秒中断"
        f"来自推理探测。统一重评采用 {audit['timeout_seconds']:.0f} 秒评分上限。",
    ]
    table(lines, ("输出", "translation 可见", "旧普通 EX", "复评普通 EX", "复评可见列 EX"), [
        (label, "是" if not q464[arm]["new_hidden"] else "否",
         q464[arm]["old_ex"], q464[arm]["new_ex"], q464[arm]["new_sf_ex"])
        for arm, label in (("first", "首轮"), ("retry", "原 schema 重试"),
                           ("expand", "排序扩列"), ("always_patch", "原定向补列"))
    ])
    lines.extend([
        f"对 {audit['model_question_pairs']} 个模型与题目配对的 {audit['scoring_records']:,} 条记录统一重评，"
        f"共执行 {audit['unique_scoring_inputs']:,} 种不同评分输入。只改第 464 题排序扩列的普通 EX。"
        f"A 组排序扩列从 {before['arms']['expand']['ex']}/{a_total} 改为 {a['arms']['expand']['ex']}/{a_total}"
        f"（{percent(before['arms']['expand']['ex'], a_total)} → {percent(a['arms']['expand']['ex'], a_total)}），"
        f"相对首轮的改错数从 {before['arms']['expand']['right_to_wrong']} 改为 {a['arms']['expand']['right_to_wrong']}。"
        "上轮给老师的表只列 B 组漏列题和齐全题，两组的表内计数一致。"
        f"串行复核中仍超时的 {len(audit['remaining_timeouts'])} 个评分输入按 30 秒口径计 0。",
        "",
        "## 归档漏列 B 组复评结果",
        "",
        f"125 题 × 两个模型，共 {b_total} 个配对。救回与改错均相对首轮。"
        "“恢复可见”指首轮普通 EX 已答对但读取隐藏列，二轮普通 EX 仍答对且只读可见列。二轮输入为平均 token 数。",
    ])
    comparisons(lines, [("漏列 B", b)], ("retry", "expand", "always_patch", "distinct_patch", "judge_gated_085"))
    lines.extend([
        "## 按推理时可见信号比较",
        "",
        "按首轮 SQL 解析出的隐藏物理列、报错可唯一对应库内不可见列、候选列存在词面重合的顺序归组。"
        "归组使用已有 SQL、SQLite 反馈、库目录以及词面得分。参考 SQL 只用于离线评分，"
        "参考列覆盖只用于定义实验队列。只凭表名重合或排名提出的列归入无上述列信号组。",
    ])
    trigger_rows = []
    for title, group in (("漏列 B", "archived_missing:B"), ("上轮齐全", "new_complete:B")):
        for key, item in signals[group]["pooled"]["triggers"].items():
            if item["n"]:
                pair = item["vs_retry_ex"]
                trigger_rows.append((title, SIGNALS[key], item["n"],
                                     f"{len(pair['only_patch'])} / {len(pair['only_control'])}",
                                     f"{item['rescued_from_first']} / {item['harmed_from_first']}",
                                     item["resolved_hidden_from_first"]))
    table(lines, ("队列", "首轮信号", "样本数", "补列独对 / 重试独对", "救回 / 改错", "恢复可见"), trigger_rows)
    bp = b_retry["vs_retry_ex"]
    cp = complete_retry["vs_retry_ex"]
    lines.extend([
        f"漏列 B 组补列独对题号为 {case_ids(bp['only_patch'])}，重试独对为 {case_ids(bp['only_control'])}。"
        "367、496、1050 首轮答错，二轮分别用到新提供的 language、translation、birthday。"
        "564 首轮已答对，补入 CommentCount 后通过可见列检查。826 的缺列报错能唯一定位 publisher_name，"
        "两种策略都答对，只有定向补列通过了可见列检查。938 的重试普通 EX 答对，仍读取隐藏列。",
        "",
        f"上轮齐全题中，补列独对为 {case_ids(cp['only_patch'])}，重试独对为 {case_ids(cp['only_control'])}。"
        f"原定向补列相对重试净少 {abs(cp['net'])} 个普通 EX 正确样本。",
        "",
        "## 参考列齐全时的改错",
        "",
        f"以下 {len(harm_rows)} 个样本的首轮只读探测均成功，也没有结构信号。二轮改错 SQL 均未读取新增列。"
        "表中重试结果显示，668 和 1311 在普通重试下仍答对，1104 和 1276 在重试下也答错。",
    ])
    table(lines, ("题号", "普通重试 EX", "定向补列后 SQL 的变化"), [
        (row["question_id"], row["arms"]["retry"]["ex"], harm_lookup[row["question_id"]])
        for row in harm_rows
    ])
    lines.extend([
        "这些改错都落在词面提示组，涉及聚合、日期格式和多余条件。"
        "漏列 B 组 4 次真正救回中有 3 次也只靠词面提示找到候选，单凭首轮信号强弱不足以定位一条"
        "可稳定减少改错的选列规则。上轮同名列延后版在齐全组的逐题 EX 与原版完全相同，"
        f"净差 95% 区间为 {interval(ablation['ci95_pp']['vs_original_ex'])} 个百分点，"
        "同时在漏列 B 组丢失第 367 题的救回。将同名列延后记为消融。",
        "",
        "## 新留出组验证冻结规则",
        "",
        f"排除前序修补分析涉及的 {manifest['excluded_prior_repair_questions']} 道题后，"
        f"BIRD 公共 dev 的 B 组还有 {manifest['eligible_count']} 道参考列齐全题。从中按固定哈希选取 {manifest['questions']} 题，"
        f"覆盖 {manifest['databases']} 个数据库。用 Qwen3-0.6B 和 Qwen2.5-Coder-1.5B 复用首轮 GRAST@256，"
        "每个策略再生成一次，二轮 schema 上限 320 tokens，输出上限 1,024 tokens。"
        "0.85 门控复用已生成的两个候选作为对照。",
    ])
    comparisons(lines, [("新留出", fresh_pooled)], ("retry", "expand", "always_patch", "judge_gated_085"))
    lines.extend([
        f"新留出组原定向补列相对普通重试的普通 EX 差为 {fresh_difference:+.2f} 个百分点，"
        f"按数据库分组的配对 Bootstrap 95% 区间为 {interval(fresh_retry['ci95_pp_vs_retry_ex'])}。"
        f"补列独对为 {case_ids(fresh_pair['only_patch'])}，重试独对为 {case_ids(fresh_pair['only_control'])}。"
        f"定向比重试平均多用 {fresh_retry['mean_patch_input'] - fresh_retry['mean_retry_input']:.0f} 个二轮输入 tokens。"
        f"该组 {fresh_audit['scoring_records']:,} 条评分记录的初评与复评结果一致。",
    ])
    by_model = []
    for model, label in MODEL_NAMES.items():
        group = fresh[model]
        patch = group["arms"]["always_patch"]
        retry = group["arms"]["retry"]
        by_model.append((label, group["baseline_ex"], retry["ex"], patch["ex"],
                         f"{patch['wrong_to_right']} / {patch['right_to_wrong']}"))
    table(lines, ("模型", "首轮正确题数", "重试正确题数", "补列正确题数", "定向救回 / 改错"), by_model)
    lines.extend([
        "## 可写入论文的结果段",
        "",
        f"在 BIRD dev 的归档检索漏列子集上，两模型共 {b_total} 个配对。原定向补列获得"
        f" {b_patch['wrong_to_right']} 个普通执行准确率上的错转对，另有"
        f" {b_patch['first_correct_hidden_to_faithful']} 个首轮已答对的样本在二轮仅访问可见列。"
        f"相对普通反馈重试，普通 EX 的配对差为 {100 * bp['net'] / b_total:+.2f} 个百分点"
        f"（95% CI {interval(b_retry['ci95_pp_vs_retry_ex'])}）。"
        "可见列检查揭示了补列的一部分收益来自让已正确的查询获得其所需字段。",
        "",
        f"在独立于修补分析的 {manifest['questions']} 道参考列齐全题上，原定向补列相对首轮"
        f"救回 {fresh_patch['wrong_to_right']} 个、改错 {fresh_patch['right_to_wrong']} 个样本，"
        f"相对普通反馈重试的 EX 差为 {fresh_difference:+.2f} 个百分点。"
        "这些对照将首轮漏列与参考列齐全时的再生成风险同时纳入估计。"
        "参考列齐全是依据参考 SQL 得出的离线分组，验证范围为 BIRD 公共 dev 内此前未参与修补分析的题。",
        "",
    ])
    return "\n".join(lines)


def word(markdown_text, output):
    from docx import Document
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    doc = Document()
    doc.core_properties.title = "定向补列评分复核与留出验证"
    doc.core_properties.author = "肖涛"
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin, section.bottom_margin = Cm(1.9), Cm(1.8)
    section.left_margin = section.right_margin = Cm(2)
    for name, size in (("Normal", 10.5), ("Title", 20), ("Heading 1", 14)):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        properties = style._element.get_or_add_rPr()
        properties.rFonts.set(qn("w:eastAsia"), "Songti SC")
        language = OxmlElement("w:lang")
        language.set(qn("w:eastAsia"), "zh-CN")
        properties.append(language)
        style.paragraph_format.space_after = Pt(5 if name == "Normal" else 7)
        style.paragraph_format.space_before = Pt(0 if name == "Normal" else 9)
        style.paragraph_format.line_spacing = Pt({"Normal": 16, "Title": 29, "Heading 1": 21}[name])
        for border in style._element.xpath("./w:pPr/w:pBdr"):
            border.getparent().remove(border)
    doc.styles["Title"].font.bold = True
    doc.styles["Heading 1"].font.bold = True

    widths = {
        "输出": [3.8, 3.4, 3, 3.2, 3.6],
        "队列|策略": [2.1, 4.1, 4.1, 2.4, 2, 2.3],
        "队列|首轮信号": [2.1, 3.8, 1.65, 3.75, 2.8, 2.9],
        "题号": [1.9, 3.6, 11.5],
        "模型": [4.9, 3, 3, 3, 3.1],
    }
    lines = markdown_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("# "):
            doc.add_paragraph(line[2:], style="Title")
        elif line.startswith("## "):
            heading = line[3:]
            if heading in ("按推理时可见信号比较", "新留出组验证冻结规则"):
                paragraph = doc.add_heading(heading, level=1)
                paragraph.paragraph_format.page_break_before = True
            else:
                doc.add_heading(heading, level=1)
        elif line.startswith("| "):
            records = []
            while i < len(lines) and lines[i].startswith("| "):
                records.append([field.strip() for field in lines[i].strip("|").split("|")])
                i += 1
            heading, *body = [records[0], *records[2:]]
            key = "|".join(heading[:2]) if heading[0] == "队列" else heading[0]
            grid = doc.add_table(rows=0, cols=len(heading))
            grid.autofit = False
            grid.style = "Table Grid"
            borders = OxmlElement("w:tblBorders")
            for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
                border = OxmlElement(f"w:{edge}")
                for field, value in (("val", "single"), ("sz", "4"), ("color", "D9D9D9")):
                    border.set(qn(f"w:{field}"), value)
                borders.append(border)
            grid._tbl.tblPr.append(borders)
            for col, width in zip(grid.columns, widths[key]):
                col.width = Cm(width)
            for j, record in enumerate([heading, *body]):
                row = grid.add_row()
                row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
                if j == 0:
                    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
                for k, value in enumerate(record):
                    cell = row.cells[k]
                    cell.width = Cm(widths[key][k])
                    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    paragraph = cell.paragraphs[0]
                    paragraph.paragraph_format.space_before = Pt(3)
                    paragraph.paragraph_format.space_after = Pt(3)
                    paragraph.paragraph_format.line_spacing = Pt(14)
                    if k > 0 and heading[k] != "定向补列后 SQL 的变化" and key != "队列|策略":
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    if key == "队列|策略" and k >= 2:
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = paragraph.add_run(value)
                    run.font.size = Pt(9.2)
                    if j == 0:
                        run.bold = True
                        shading = OxmlElement("w:shd")
                        shading.set(qn("w:fill"), "E5EEF8")
                        cell._tc.get_or_add_tcPr().append(shading)
            continue
        elif line:
            doc.add_paragraph(line)
        i += 1
    doc.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docx", type=Path)
    args = parser.parse_args()
    content = markdown()
    sources = ("\n逐题材料见 [评分记录](audit.json)、[修补信号和配对计数](trigger_summary.json)、"
               "[错例 SQL 与候选列](trigger_cases.json) 和 "
               "[新留出题单及协议](../../fresh_holdout_20261124/manifest.json)。\n")
    (AUDITED / "REPORT_CN.md").write_text(content + sources, encoding="utf-8")
    if args.docx:
        word(content, args.docx)
