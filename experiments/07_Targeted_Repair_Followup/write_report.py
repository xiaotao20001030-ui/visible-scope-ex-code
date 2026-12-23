#!/usr/bin/env python3
"""Build the short Chinese handoff from verified follow-up results."""
import json
from pathlib import Path

from followup import ARMS, MODELS
from common import read_jsonl


RUN = Path(__file__).resolve().parent
RESULTS = RUN / "results"
ARM_NAMES = dict(zip((*ARMS, "judge_gated_085"),
                     ("原 schema 反馈重试", "按检索顺序扩列", "原定向修补", "同名列延后版", "原门控 0.85")))
MODEL_NAMES = dict(zip(MODELS, ("Qwen3-0.6B", "Qwen2.5-Coder-1.5B")))


def pct(value, n):
    return f"{100 * value / n:.2f}%"


def span(band):
    return f"[{band[0]:+.2f}, {band[1]:+.2f}]"


def write_report():
    raw = json.loads((RESULTS / "summary.json").read_text())
    checked = json.loads((RESULTS / "checked_cases.json").read_text())
    exact = json.loads((RESULTS / "same_sql_recheck.json").read_text())
    sensitivity = RESULTS / "consistent_sql_sensitivity/results"
    report = json.loads((sensitivity / "summary.json").read_text())
    rows = read_jsonl(sensitivity / "per_question.jsonl")
    archive = report["archived_B_missing"]["pooled"]
    complete = report["new_B_complete"]["pooled"]
    version = complete["arms"]["distinct_patch"]
    original = complete["arms"]["always_patch"]
    difference = 100 * (version["ex"] - original["ex"]) / version["n"]
    changed = sum(r["arms"]["distinct_patch"]["added"] != r["arms"]["always_patch"]["added"]
                  for r in rows if r["cohort"] == "new_complete")
    flipped = sum(r["arms"]["distinct_patch"]["ex"] != r["arms"]["always_patch"]["ex"]
                  for r in rows if r["cohort"] == "new_complete")
    lines = [
        "# 定向补列复盘与小规模验证",
        "",
        f"在新增的 120 道参考列齐全题上，同名列延后版改变了 {changed} 个样本的补列集合，"
        f"与原定向版相比有 {flipped} 个样本的普通 EX 判定发生改变，普通 EX 差值为 {difference:+.2f} 个百分点。"
        f"相对首轮，它救回 {version['wrong_to_right']} 个样本，改错 {version['right_to_wrong']} 个，"
        f"净变化的数据库分组 Bootstrap 95% 区间为 {span(version['ci95_pp']['vs_first_ex'])} 个百分点。",
        "",
        "同名列延后版在新留出组没有改善答对数，在归档 B 组漏列题上少救回 1 个。"
        "本轮以原定向规则为当前版本，保留修订结果作为消融。",
        "",
        "## 真实漏列题的复盘",
        "",
        "原规则先采纳首轮 SQL 的隐藏物理列引用和可唯一解析的缺列报错。其余列按问题、首轮 SQL"
        " 与检索排序打分。二轮 schema 超预算时，移除排名最靠后的可替换列。修订只把跨表同名的词面"
        "候选延后，保留明确结构信号的优先级。规则和具体 SQL 例子见 [规则及逐题复盘](../README.md)。",
        "",
        "B 组归档漏列题覆盖 125 道题和两模型。定向修补和排序扩列的普通 EX 配对结果如下。",
        "",
        "| 定向对扩列 | 定向独对 | 扩列独对 | 两者都错 | 两者都对 |",
        "|---|---:|---:|---:|---:|",
        "| B 组漏列 | " + " | ".join(str(archive["original_patch_vs_expand"].get(x, 0))
                                       for x in ("10", "01", "00", "11")) + " |",
        "",
        "## 各组准确率和实际输入长度",
        "",
        "「救回」指首轮普通 EX 错、二轮普通 EX 对。「改错」是相反方向。"
        "「转合规」指首轮普通 EX 对但访问隐藏列，二轮通过可见列核查。两类收益分开计算。",
        "",
        "| 队列 | 策略 | 普通 EX | 可见列 EX | 救回 | 改错 | 转合规 | 平均二轮输入 tokens |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for title, group in (("B 组漏列", archive), ("新留出参考列齐全", complete)):
        n = 2 * group["questions"]
        lines.append(f"| {title} | 首轮 | {pct(group['baseline_ex'], n)} | "
                     f"{pct(group['baseline_sf_ex'], n)} | — | — | — | — |")
        for arm, label in ARM_NAMES.items():
            r = group["arms"][arm]
            lines.append(f"| {title} | {label} | {pct(r['ex'], n)} | {pct(r['sf_ex'], n)} | "
                         f"{r['wrong_to_right']} | {r['right_to_wrong']} | "
                         f"{r['first_correct_hidden_to_faithful']} | {r['mean_input_tokens']:.0f} |")

    lines.extend(["", "新增队列分别按模型看，结果如下。", "",
                  "| 模型 | 首轮已答对 | 原定向救回／改错 | 同名列延后救回／改错 | 首轮可见列正确但修订后未通过 |",
                  "|---|---:|---:|---:|---:|"])
    for model in MODELS:
        data = report["new_B_complete"][model]["arms"]
        a, b = data["always_patch"], data["distinct_patch"]
        lines.append(f"| {MODEL_NAMES[model]} | {b['first_correct_n']} | "
                     f"{a['wrong_to_right']}／{a['right_to_wrong']} | {b['wrong_to_right']}／{b['right_to_wrong']} | "
                     f"{b['first_sf_correct_to_not_sf']} |")

    lines.extend(["", "新增队列只用于评估参考列齐全时的收益和风险。旧 B 组漏列题的修订结果属于回顾性分析。"
                  f"在新增队列上，原定向版平均输入／输出为 {original['mean_input_tokens']:.0f}／"
                  f"{original['mean_output_tokens']:.0f} tokens。同名列延后版为 "
                  f"{version['mean_input_tokens']:.0f}／{version['mean_output_tokens']:.0f} tokens。"
                  "逐题补换列、SQL 和新生成批次耗时见 [逐题结果](per_question.jsonl)。"
                  "归档二轮响应保留了可重分词的文本，历史生成时延缺失。",
                  "", "## 评分复核", ""])
    stable = sum(len(set(x["read_only_recheck"])) == 1 for x in exact)
    lines.append(f"逐题对齐核查覆盖 {checked['verified_model_question_pairs']} 个模型–题目样本与 "
                 f"{checked['verified_arm_records']} 条对照记录。同一题完全相同的评分输入出现 "
                 f"{len(exact)} 处异分，其中 {stable} 处三次只读复评一致。表格使用一致性复核后的汇总，"
                 "归档记录与原评分汇总均保留。")
    altered = [(s, arm) for s, group in report.items() for arm, a in group["pooled"]["arms"].items()
               if a["ex"] != raw[s]["pooled"]["arms"][arm]["ex"]]
    if altered:
        lines.append("普通 EX 计数发生变化的队列与策略见 [评分复核记录](same_sql_recheck.json)。")
    failures = [r for r in rows if r["cohort"] == "new_complete" and r["first_sf_ex"]
                and not r["arms"]["distinct_patch"]["sf_ex"]]
    if failures:
        cases = "、".join(f"{r['question_id']}（{MODEL_NAMES[r['model_key']]}）" for r in failures[:3])
        lines.extend(["", f"例如 {cases} 的首轮 SQL 通过可见列审计，修订后没有通过。"
                      "具体 SQL 和补入列可按题号在逐题结果中查找。"])
    (RESULTS / "REPORT_CN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_report()
