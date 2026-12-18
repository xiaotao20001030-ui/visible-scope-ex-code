"""Summarize overlapping metadata flags and mutually exclusive coding orders."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

ORDER = ("question_literal","generic","fk_endpoint")


def classify(r, order=ORDER):
    return next((k for k in order if int(r[k])), "other")


def summarize(rows):
    def categories(order):
        counts = Counter(classify(r,order) for r in rows)
        return {k:counts[k] for k in (*order,"other")}
    return dict(n=len(rows), distinct_questions=len({r["question_id"] for r in rows}),
                categories=categories(ORDER),
                evidence_separate=sum(int(r["evidence_literal"]) for r in rows),
                evidence_without_question=sum(int(r["evidence_literal"]) and not int(r["question_literal"]) for r in rows),
                no_omitted_read=sum(not int(r["omitted_read"]) for r in rows),
                multiple_columns=sum('|' in r["hidden_columns"] for r in rows),
                table_only=sum(bool(r["hidden_table_only"]) for r in rows),
                overlapping_flags={k:sum(int(r[k]) for r in rows) for k in ORDER},
                fk_before_generic=categories(("question_literal","fk_endpoint","generic")),
                normalized=categories(("question_normalized","generic","fk_endpoint")),
                evidence_before_generic=categories(("question_literal","evidence_literal","generic","fk_endpoint")))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=Path(__file__).with_name("exclusions.csv"))
    p.add_argument("--other", type=Path, help="Initial two-model exclusions.csv, optionally including BIRD rows")
    p.add_argument("--output", type=Path, default=Path(__file__).with_name("summary.json"))
    args=p.parse_args()
    with args.input.open(encoding="utf8") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==199 and all(r["dataset"]=="Spider" and r["model"]=="llama3_2_3b" for r in rows)
    output={"llama3_2_3b":summarize(rows)}
    if args.other:
        with args.other.open(encoding="utf8") as f:
            rows.extend(r for r in csv.DictReader(f) if r["dataset"]=="Spider")
        assert len(rows)==636 and len({r["model"] for r in rows})==3
        output["all_spider"]=summarize(rows)
    assert len(set((r["model"],r["question_id"]) for r in rows))==len(rows)
    assert all(r["category"]==classify(r) for r in rows)
    args.output.write_text(json.dumps(output,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
