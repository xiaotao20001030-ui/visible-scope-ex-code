#!/usr/bin/env python3
"""Build hard-distractor variants on B.

Hard distractor = GRAST e38 top-ranked column that is NOT in the oracle gold set.
Control = GRAST bottom-ranked non-gold column (lowadd).
Schema rendering follows schema_analysis_20261105/prepare.py exactly, so the
existing random-add dose arm is a matched control on the same questions.
"""
import hashlib
import json
import pickle
from pathlib import Path

BASE = Path("/root/fsas/home/xiaotao/xiaotao/BIRD_MINIDEV_VALIDATION_20261025")
MINI = BASE.parent / "MINIDEV"
RUN = BASE / "schema_analysis_20261105"
OUT = Path(__file__).resolve().parent
DEV = MINI / "dev_1534_20251106.json"
GRAPH = BASE.parent / "grast-sql-main/data/bird_dev_samples_graph.pkl"
RANKS = BASE / "grast_e38_20261103/rankings/runA.jsonl"
FAMILIES = (("hardadd", (5, 10, 20, 50)), ("lowadd", (5, 10)),
            ("sameadd", (5, 10, 20, 50)))


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def digest(domain, qid, column):
    return hashlib.sha256(json.dumps([20261105, domain, qid, column]).encode()).digest()


def render(selected, lines, markers, virtual):
    ordered = sorted(selected, key=lambda c: (c.lower(), c))
    items = [lines[c] for c in ordered]
    shown_tables = {c.split(".", 1)[0].lower() for c in ordered}
    items.extend(f"table {t};" for t in sorted(markers) if t.lower() not in shown_tables)
    items.extend(f"table {t}; column {c}; type INTEGER;" for t, c in
                 (name.split(".", 1) for name in sorted(virtual)))
    items.sort(key=str.lower)
    return ordered, "\n".join(items)


def main():
    dev = json.loads(DEV.read_text())
    labels = {str(x["question_id"]): x for x in
              json.loads((RUN / "split_and_labels.json").read_text())}
    ranks = {str(r["question_id"]): r for r in jsonl(RANKS)}
    graphs = pickle.loads(GRAPH.read_bytes())
    records = []
    for index, row in enumerate(dev):
        qid = str(row["question_id"])
        label = labels[qid]
        if label["split"] != "B":
            continue
        _, graph, _, sample_id = graphs[index]
        assert str(sample_id) == qid
        lines = {}
        for name, attr in graph.nodes(data=True):
            table, column = name.split(".", 1)
            primary = " primary key" if attr.get("is_primary_key") else ""
            lines[name] = f"table {table}; column {column}; type {attr.get('type') or 'TEXT'};{primary}"
        ranking = ranks[qid]["ranked_columns"]
        assert str(sample_id) == qid and len(ranking) == len(set(ranking)) == len(graph)
        assert set(ranking) == set(graph) == set(lines)
        gold = set(label["gold_columns"])
        assert gold <= set(lines)
        gold_tables = {c.split(".", 1)[0] for c in gold}
        hard = [c for c in ranking if c not in gold]
        low = list(reversed(hard))
        markers = set(label["table_only_reads"])
        virtual = set(label["sqlite_virtual_columns"])
        same = sorted([c for c in hard if c.split(".", 1)[0] in gold_tables],
                      key=lambda c: (digest("sameadd", qid, c), c))
        for prefix, doses in FAMILIES:
            pool = hard if prefix == "hardadd" else low if prefix == "lowadd" else same
            for n in doses:
                chosen = pool[:n]
                ordered, text = render(gold | set(chosen), lines, markers, virtual)
                family = f"{prefix}{n}"
                records.append({
                    "db_id": row["db_id"], "question": row["question"],
                    "evidence": row.get("evidence") or "",
                    "question_id": qid, "variant_id": f"q{int(qid):04d}__{family}",
                    "perturbation": {"family": family, "level": n, "prefix": prefix},
                    "split": "B", "schema_columns": ordered, "schema_text": text,
                    "gold_hits": len(gold & set(ordered)), "gold_total": len(gold),
                    "distractors": len(set(ordered) - gold),
                    "target": n, "actual": len(chosen),
                    "hard_same_table": sum(1 for c in chosen if c.split(".", 1)[0] in gold_tables),
                    "mean_rank_frac": (sum(ranking.index(c) + 1 for c in chosen) /
                                       len(chosen) / len(ranking)) if chosen else None,
                })
    path = OUT / "hard.jsonl"
    tmp = path.with_suffix(".jsonl.tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)
    files = [DEV, RUN / "split_and_labels.json", RANKS, GRAPH, path,
             Path(__file__).resolve(), OUT / "generate_hard.py", OUT / "PROTOCOL.md"]
    save(OUT / "frozen.json", {
        "sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "rows": len(records), "questions": len({r["question_id"] for r in records}),
        "families": sorted({r["perturbation"]["family"] for r in records}),
    })
    print(f"wrote {len(records)} variants / {len({r['question_id'] for r in records})} B questions")


if __name__ == "__main__":
    main()
