#!/usr/bin/env python3
"""Freeze the B-split missing-column audit and three deterministic order probes."""
import hashlib
import json
from pathlib import Path

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
RUN = BASE / "schema_analysis_20261105"
OUT = Path(__file__).resolve().parent
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
ORDER_SEEDS = (20261109, 20261110, 20261111)


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def order_key(seed, qid, index, line):
    return hashlib.sha256(
        json.dumps([seed, qid, index, line], ensure_ascii=False).encode()
    ).digest()


def main():
    labels = {str(r["question_id"]): r for r in
              json.loads((RUN / "split_and_labels.json").read_text())}
    scores = json.loads((RUN / "results/dose_per_question.json").read_text())
    variants = {}
    for row in jsonl(RUN / "dose.jsonl"):
        variants.setdefault(row["perturbation"]["family"], {})[row["question_id"]] = row

    model_cases = {}
    for model in MODELS:
        model_cases[model] = sorted(
            [qid for qid in scores[model]["oracle"]
             if labels[qid]["split"] == "B"
             and scores[model]["oracle"][qid] == 1
             and scores[model]["drop1"][qid] == 0],
            key=int,
        )
    union = sorted(set().union(*map(set, model_cases.values())), key=int)

    cases = []
    records = []
    for qid in union:
        base = variants["drop1"][qid]
        removed = sorted(set(labels[qid]["gold_columns"]) - set(base["schema_columns"]))
        assert len(removed) == 1, (qid, removed)
        cases.append({
            "question_id": qid,
            "db_id": base["db_id"],
            "removed_column": removed[0],
            "models": [m for m in MODELS if qid in model_cases[m]],
            "question": base["question"],
        })
        source = base["schema_text"].splitlines()
        assert len(source) == len(set(source)), qid
        for order_index, seed in enumerate(ORDER_SEEDS, 1):
            indices = sorted(range(len(source)),
                             key=lambda i: (order_key(seed, qid, i, source[i]), i))
            shuffled = [source[i] for i in indices]
            if len(source) > 1 and shuffled == source:
                shuffled = source[1:] + source[:1]
            family = f"drop1_order{order_index}"
            records.append({
                **{k: base[k] for k in ("db_id", "question", "evidence", "database_path",
                                        "question_id", "split", "schema_columns",
                                        "gold_hits", "gold_total", "distractors")},
                "variant_id": f"q{int(qid):04d}__{family}",
                "perturbation": {"family": family, "level": order_index,
                                 "seed": seed, "source": "drop1"},
                "schema_text": "\n".join(shuffled),
                "removed_column": removed[0],
                "order_changed": shuffled != source,
            })

    OUT.mkdir(parents=True, exist_ok=True)
    variants_path = OUT / "audit_variants.jsonl"
    tmp = variants_path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(variants_path)
    save(OUT / "audit_cases.json", cases)
    save(OUT / "selection.json", {
        "model_cases": model_cases,
        "union_questions": union,
        "counts": {**{m: len(qids) for m, qids in model_cases.items()}, "union": len(union)},
        "definition": "B split and oracle correct and drop1 wrong",
        "order_seeds": ORDER_SEEDS,
    })
    inputs = [RUN / "split_and_labels.json", RUN / "results/dose_per_question.json",
              RUN / "dose.jsonl", variants_path, OUT / "audit_cases.json",
              OUT / "selection.json", Path(__file__).resolve(), OUT / "generate_audit.py",
              OUT / "evaluate_audit.py", OUT / "PROTOCOL.md"]
    save(OUT / "frozen.json", {
        "sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
        "rows": len(records), "questions": len(union),
        "families": sorted({r["perturbation"]["family"] for r in records}),
    })
    print(json.dumps({"cases": {m: len(qids) for m, qids in model_cases.items()},
                      "union": len(union), "variants": len(records)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
