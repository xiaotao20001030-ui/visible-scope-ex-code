"""Freeze the split, exact prompt interventions and input provenance."""
import hashlib
import json
import pickle
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

RUN = Path(__file__).resolve().parent
BASE = RUN.parent
MINI = BASE.parent / "MINIDEV"
OLD = BASE / "e3_selector_20261103"
DB = Path("/dev/shm/minidev/dev_databases")
DEV = MINI / "dev_1534_20251106.json"
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
KS = (8, 16, 24, 32, 48, 64)
DOSES = (5, 10, 20, 50)
DROPS = (1, 2, 4)


def jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def digest(domain, *parts):
    return hashlib.sha256(json.dumps([20261105, domain, *parts], ensure_ascii=False).encode()).digest()


def split_rows(dev):
    strata = defaultdict(list)
    for row in dev:
        strata[row["db_id"], row["difficulty"]].append(str(row["question_id"]))
    ordered = [qid for key in sorted(strata)
               for qid in sorted(strata[key], key=lambda q: digest("split", q))]
    return {qid: "AB"[i % 2] for i, qid in enumerate(ordered)}


def oracle_reads(conn, sql):
    reads = set()

    def authorizer(action, table, column, _database, _trigger):
        if action == sqlite3.SQLITE_READ:
            reads.add((table, column))
        return sqlite3.SQLITE_OK

    conn.set_authorizer(authorizer)
    try:
        conn.execute("EXPLAIN " + sql).close()
    finally:
        conn.set_authorizer(None)
    return reads


def make_variant(base, family, columns, schema_text, gold, split, **counts):
    qid = str(base["question_id"])
    variant_id = f"q{int(qid):04d}__{family}"
    return {
        **{k: base[k] for k in ("db_id", "question", "evidence", "database_path")},
        "question_id": qid, "variant_id": variant_id,
        "perturbation": {"family": family, "level": None},
        "split": split, "schema_columns": columns, "schema_text": schema_text,
        "gold_hits": len(gold.intersection(columns)), "gold_total": len(gold),
        "distractors": len(set(columns) - gold), **counts,
    }


def main():
    dev = json.loads(DEV.read_text())
    split = split_rows(dev)
    assert len(split) == len(dev) == 1534 and Counter(split.values()) == {"A": 767, "B": 767}
    graph_path = BASE.parent / "grast-sql-main/data/bird_dev_samples_graph.pkl"
    rank_path = BASE / "grast_e38_20261103/rankings/runA.jsonl"
    historical = OLD / "dev_eval/dev_variants.jsonl"
    graphs = pickle.loads(graph_path.read_bytes())
    ranks = {str(r["question_id"]): r for r in jsonl(rank_path)}
    baseline = {str(r["question_id"]): r for r in jsonl(historical)
                if r["perturbation"]["family"] == "grast256"}
    assert set(split) == set(ranks) == set(baseline) and len(graphs) == len(split)
    connections = {}
    manifest = []
    for stage in ("noise", "dose", "k_candidates"):
        (RUN / f"{stage}.jsonl.tmp").unlink(missing_ok=True)
    for index, row in enumerate(dev):
        qid = str(row["question_id"])
        db_id = row["db_id"]
        base = baseline[qid]
        _, graph, _, sample_id = graphs[index]
        ranking = ranks[qid]["ranked_columns"]
        assert str(sample_id) == qid and int(base["question_index"]) == index
        assert base["question"] == row["question"] and db_id == base["db_id"] == ranks[qid]["db_id"]
        catalog = {c.lower(): c for c in graph.nodes()}
        assert len(catalog) == len(graph) == len(ranking) == len(set(ranking)) and set(ranking) == set(graph)
        lines = {}
        for name, attr in graph.nodes(data=True):
            table, column = name.split(".", 1)
            primary = " primary key" if attr.get("is_primary_key") else ""
            lines[name] = f"table {table}; column {column}; type {attr.get('type') or 'TEXT'};{primary}"
        if db_id not in connections:
            path = DB / db_id / (db_id + ".sqlite")
            connections[db_id] = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, cached_statements=0)
        reads = oracle_reads(connections[db_id], row["SQL"])
        gold = set()
        markers = set()
        virtual_columns = set()
        for table, column in reads:
            if not table:
                continue
            if not column:
                markers.add(table)
                continue
            key = f"{table}.{column}".lower()
            if key in catalog:
                gold.add(catalog[key])
            elif column.lower() in {"rowid", "_rowid_", "oid"}:
                virtual_columns.add(f"{table}.{column}")
                markers.add(table)
            else:
                raise ValueError(f"q{qid}: gold column absent from graph: {table}.{column}")
        distractors = sorted(set(graph) - gold, key=lambda c: (digest("add", qid, c), c))
        omissions = sorted(gold, key=lambda c: (digest("drop", qid, c), c))
        base_cols = base["schema_columns"]
        source_lines = base["schema_text"].splitlines()
        assert [lines[c] for c in base_cols] == source_lines, qid
        indices = sorted(range(len(source_lines)), key=lambda i: (digest("order", qid, i), i))
        shuffled = [source_lines[i] for i in indices]
        noise = [
            make_variant(base, "order_base", base_cols, base["schema_text"], gold, split[qid]),
            make_variant(base, "order_shuffle", [base_cols[i] for i in indices],
                         "\n".join(shuffled), gold, split[qid], order_changed=shuffled != source_lines),
        ]
        dose = []
        k_candidates = []
        for family, selected, target, actual in [
            ("oracle", gold, 0, 0),
            *((f"add{n}", gold | set(distractors[:n]), n, min(n, len(distractors))) for n in DOSES),
            *((f"drop{n}", gold - set(omissions[:n]), n, min(n, len(gold))) for n in DROPS),
            *((f"k{k}", set(ranking[:k]), k, min(k, len(ranking))) for k in KS),
        ]:
            ordered = sorted(selected, key=lambda c: (c.lower(), c))
            items = [lines[c] for c in ordered]
            is_k = family.startswith("k")
            if not is_k:
                shown_tables = {c.split(".", 1)[0].lower() for c in ordered}
                items.extend(f"table {t};" for t in sorted(markers) if t.lower() not in shown_tables)
                items.extend(f"table {t}; column {c}; type INTEGER;" for t, c in
                             (name.split(".", 1) for name in sorted(virtual_columns)))
                items.sort(key=str.lower)
            variant = make_variant(base, family, ordered, "\n".join(items), gold, split[qid],
                                   target=target, actual=actual)
            (k_candidates if is_k else dose).append(variant)
        for stage, records in (("noise", noise), ("dose", dose), ("k_candidates", k_candidates)):
            with (RUN / f"{stage}.jsonl.tmp").open("a", encoding="utf-8") as out:
                for record in records:
                    out.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
        manifest.append({"question_id": qid, "db_id": db_id, "difficulty": row["difficulty"],
                         "split": split[qid], "gold_columns": sorted(gold),
                         "table_only_reads": sorted(markers), "sqlite_virtual_columns": sorted(virtual_columns),
                         "available_distractors": len(distractors),
                         "order_changed": shuffled != source_lines})
    for stage in ("noise", "dose", "k_candidates"):
        (RUN / f"{stage}.jsonl.tmp").replace(RUN / f"{stage}.jsonl")
    save(RUN / "split_and_labels.json", manifest)
    files = [DEV, graph_path, rank_path, historical, RUN / "PROTOCOL.md", Path(__file__).resolve(),
             RUN / "noise.jsonl", RUN / "dose.jsonl", RUN / "k_candidates.jsonl",
             RUN / "split_and_labels.json"]
    save(RUN / "frozen.json", {
        "inputs_and_variants_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "split_counts": dict(Counter(split.values())),
        "db_split_counts": {db: dict(Counter(x["split"] for x in manifest if x["db_id"] == db))
                            for db in sorted(connections)},
        "oracle_empty_column_labels": [x["question_id"] for x in manifest if not x["gold_columns"]],
        "oracle_virtual_columns": [x["question_id"] for x in manifest if x["sqlite_virtual_columns"]],
        "changed_order": sum(x["order_changed"] for x in manifest),
        "old_oracle_missing_labels": {x["question_id"]: x["gold_columns"]
                                      for x in manifest if x["question_id"] in {"222", "227", "324"}},
    })
    print((RUN / "frozen.json").read_text(), flush=True)


if __name__ == "__main__":
    main()
