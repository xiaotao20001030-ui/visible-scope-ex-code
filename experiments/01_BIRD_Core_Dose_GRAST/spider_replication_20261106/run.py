"""Full Spider dev replication of controlled schema-column interventions."""
import argparse
import hashlib
import json
import multiprocessing as mp
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPIDER = ROOT.parent / "spider"
DEV = SPIDER / "dev.json"
META = SPIDER / "tables.json"
MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b")
ADDS = (5, 10, 20, 50)
DROPS = (1, 2, 4)
SEED = 20261106
MODEL_SEED = 20261019


def read_jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(x) for x in stream if x.strip()]


def write_jsonl(path, rows):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    tmp.replace(path)


def write_json(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def hash_key(kind, *parts):
    return hashlib.sha256(json.dumps([SEED, kind, *parts], ensure_ascii=False).encode()).digest()


def qname(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def make_catalog(conn, db_meta):
    columns, by_lower, tables = {}, {}, {}
    for table in db_meta["table_names_original"]:
        details = conn.execute(f"PRAGMA table_info({qname(table)})").fetchall()
        if not details:
            raise ValueError(f"missing table {table}")
        tables[table.lower()] = table
        for _, column, coltype, _, _, primary in details:
            name = f"{table}.{column}"
            key = name.lower()
            if key in by_lower:
                raise ValueError(f"case-insensitive collision {name}")
            by_lower[key] = name
            typ = coltype or "TEXT"
            line = f"table {table}; column {column}; type {typ};"
            if primary:
                line += " primary key"
            columns[name] = line
    return columns, by_lower, tables


def reads_for(conn, sql):
    reads = []

    def authorizer(action, table, column, _db, _trigger):
        if action == sqlite3.SQLITE_READ:
            reads.append((table, column))
        return sqlite3.SQLITE_OK

    conn.set_authorizer(authorizer)
    try:
        conn.execute("EXPLAIN " + sql).close()
    finally:
        conn.set_authorizer(None)
    return reads


def variant(row, family, selected, catalog, gold, source_tables, actual, target):
    ordered = sorted(selected, key=str.casefold)
    lines = [catalog[c] for c in ordered]
    shown = {c.split(".", 1)[0].lower() for c in ordered}
    lines.extend(f"table {table};" for name, table in source_tables.items() if name not in shown)
    lines.sort(key=str.casefold)
    qid = str(row["question_id"])
    return {
        "variant_id": f"q{int(qid):04d}__{family}", "question_id": qid,
        "db_id": row["db_id"], "question": row["question"], "evidence": "",
        "gold_sql": row["query"], "schema_columns": ordered, "schema_text": "\n".join(lines),
        "perturbation": {"family": family, "level": None},
        "gold_total": len(gold), "gold_hits": len(gold & selected),
        "distractors": len(selected - gold), "actual": actual, "target": target,
    }


def prepare():
    dev = json.loads(DEV.read_text(encoding="utf-8"))
    metadata = {r["db_id"]: r for r in json.loads(META.read_text(encoding="utf-8"))}
    assert len(dev) == 1034 and len({r["db_id"] for r in dev}) == 20
    connections, catalogs, all_rows, labels = {}, {}, [], []
    for index, source in enumerate(dev):
        db_id = source["db_id"]
        if db_id not in connections:
            db_path = (SPIDER / "database" / db_id / f"{db_id}.sqlite").resolve()
            assert db_path.is_file()
            connection = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)
            connections[db_id] = connection
            catalogs[db_id] = make_catalog(connection, metadata[db_id])
        conn = connections[db_id]
        catalog, by_lower, all_tables = catalogs[db_id]
        reads = reads_for(conn, source["query"])
        gold, referenced_tables = set(), {}
        for table, column in reads:
            if not table:
                continue
            referenced_tables[table.lower()] = all_tables[table.lower()]
            if not column:
                continue
            key = f"{table}.{column}".lower()
            if key not in by_lower:
                raise ValueError(f"q{index}: unresolved physical read {table}.{column}")
            gold.add(by_lower[key])
        if not gold and not referenced_tables:
            raise ValueError(f"q{index}: empty oracle")
        distractors = sorted(set(catalog) - gold, key=lambda c: (hash_key("add", index, c), c))
        removed_order = sorted(gold, key=lambda c: (hash_key("drop", index, c), c))
        base = {"question_id": str(index), "db_id": db_id, "question": source["question"],
                "query": source["query"]}
        conditions = [("oracle", gold, 0, 0)]
        conditions.extend((f"add{n}", gold | set(distractors[:n]), min(n, len(distractors)), n)
                          for n in ADDS)
        conditions.extend((f"drop{n}", gold - set(removed_order[:n]), min(n, len(gold)), n)
                          for n in DROPS)
        for family, selected, actual, target in conditions:
            all_rows.append(variant(base, family, selected, catalog, gold, referenced_tables, actual, target))
        labels.append({"question_id": str(index), "db_id": db_id,
                       "gold_columns": sorted(gold), "referenced_tables": sorted(referenced_tables.values()),
                       "available_distractors": len(distractors),
                       "total_physical_columns": len(catalog)})
    assert len(all_rows) == 1034 * 8
    assert len({r["variant_id"] for r in all_rows}) == len(all_rows)
    write_jsonl(HERE / "variants.jsonl", all_rows)
    write_json(HERE / "labels.json", labels)
    paths = [DEV, META, HERE / "PROTOCOL.md", Path(__file__).resolve(), HERE / "variants.jsonl", HERE / "labels.json"]
    write_json(HERE / "frozen.json", {
        "sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        "question_count": len(dev), "database_count": len(connections),
        "families": dict(Counter(r["perturbation"]["family"] for r in all_rows)),
        "saturated": {f: sum(r["actual"] < r["target"] for r in all_rows
                             if r["perturbation"]["family"] == f)
                      for f in [*(f"add{n}" for n in ADDS), *(f"drop{n}" for n in DROPS)]},
    })
    print((HERE / "frozen.json").read_text(), flush=True)


def generate(model):
    sys.path.insert(0, str(HERE.parent))
    from generate import SEED as old_seed, build_budget_prompt, common
    assert old_seed == MODEL_SEED
    config_path = ROOT.parent / "MINIDEV/model_eval/model_matrix_20261030.json"
    config = next(x for x in json.loads(config_path.read_text()) if x["key"] == model)
    assert config["provider"] == "transformers" and Path(config["model"]).is_dir()
    records = read_jsonl(HERE / "variants.jsonl")
    path = HERE / "predictions" / f"{model}.jsonl"
    path.parent.mkdir(exist_ok=True)
    existing = read_jsonl(path) if path.exists() else []
    done = {r["variant_id"] for r in existing}
    expected = {r["variant_id"] for r in records}
    assert len(done) == len(existing) and done <= expected
    pending = [r for r in records if r["variant_id"] not in done]
    if not pending:
        return
    from vllm import LLM, SamplingParams
    llm = LLM(model=config["model"], tokenizer=config["model"], dtype="float16",
              seed=MODEL_SEED, max_model_len=8192, gpu_memory_utilization=0.40,
              enforce_eager=True, disable_log_stats=True, trust_remote_code=True,
              generation_config="vllm")
    tok = llm.get_tokenizer()
    params = SamplingParams(temperature=0.0, max_tokens=1024, seed=MODEL_SEED)
    cache = {}
    with path.open("a", encoding="utf-8") as stream:
        for start in range(0, len(pending), 256):
            batch = pending[start:start + 256]
            prompts = [tok.apply_chat_template(build_budget_prompt(r), tokenize=False,
                       add_generation_prompt=True, enable_thinking=False) for r in batch]
            unique = list(dict.fromkeys(p for p in prompts if p not in cache))
            if unique:
                outputs = llm.generate(unique, params, use_tqdm=False)
                assert len(outputs) == len(unique) and all(out.outputs for out in outputs)
                cache.update((prompt, out.outputs[0].text) for prompt, out in zip(unique, outputs))
            for record, prompt in zip(batch, prompts):
                prediction = {k: record[k] for k in ("variant_id", "question_id", "db_id")}
                prediction["predicted_sql"] = common.extract_sql(cache[prompt])
                prediction["raw_response"] = cache[prompt]
                stream.write(json.dumps(prediction, ensure_ascii=False) + "\n")
            stream.flush()
            print(f"{model}: {len(done) + start + len(batch)}/{len(records)}", flush=True)
    assert {r["variant_id"] for r in read_jsonl(path)} == expected


def execute_one(payload):
    index, sql, gold, db_id = payload
    path = (SPIDER / "database" / db_id / f"{db_id}.sqlite").resolve()
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    conn.text_factory = bytes
    conn.execute("PRAGMA query_only=ON")
    deadline = 30.0
    started = __import__("time").monotonic()
    def progress():
        return 1 if __import__("time").monotonic() - started > deadline else 0
    conn.set_progress_handler(progress, 10000)
    try:
        guess = set(conn.execute(sql).fetchall())
        truth = set(conn.execute(gold).fetchall())
        return {"question_id": str(index), "correct": int(guess == truth), "error": None}
    except Exception as exc:
        return {"question_id": str(index), "correct": 0,
                "error": f"{type(exc).__name__}: {str(exc)[:160]}"}
    finally:
        conn.close()


def score(model):
    dev = json.loads(DEV.read_text(encoding="utf-8"))
    predictions = {r["variant_id"]: r for r in read_jsonl(HERE / "predictions" / f"{model}.jsonl")}
    variants = read_jsonl(HERE / "variants.jsonl")
    families = ["oracle", *(f"add{n}" for n in ADDS), *(f"drop{n}" for n in DROPS)]
    output = HERE / "scores" / f"{model}.json"
    output.parent.mkdir(exist_ok=True)
    if output.exists():
        scores = json.loads(output.read_text())
        assert set(scores) == set(families)
        return
    assert len(predictions) == len(variants)
    grouped = defaultdict(dict)
    for row in variants:
        grouped[row["perturbation"]["family"]][row["question_id"]] = row
    scores = {}
    with mp.Pool(16) as pool:
        for family in families:
            data = []
            for index, source in enumerate(dev):
                r = grouped[family][str(index)]
                pred = predictions[r["variant_id"]]
                assert r["db_id"] == source["db_id"] == pred["db_id"]
                data.append((index, pred["predicted_sql"], source["query"], source["db_id"]))
            rows = pool.map(execute_one, data)
            assert [r["question_id"] for r in rows] == [str(i) for i in range(1034)]
            scores[family] = rows
            print(f"scored {model}/{family}: {sum(r['correct'] for r in rows)}/1034", flush=True)
    write_json(output, scores)


def analyze():
    import numpy as np
    from math import sqrt
    labels = {r["question_id"]: r for r in json.loads((HERE / "labels.json").read_text())}
    variants = defaultdict(dict)
    for r in read_jsonl(HERE / "variants.jsonl"):
        variants[r["perturbation"]["family"]][r["question_id"]] = r
    report = {}
    for model in MODELS:
        scores = json.loads((HERE / "scores" / f"{model}.json").read_text())
        base = np.asarray([r["correct"] for r in scores["oracle"]])
        report[model] = {}
        for family, rows in scores.items():
            arm = np.asarray([r["correct"] for r in rows])
            delta = arm - base
            boot = np.random.default_rng(SEED).choice(delta, size=(2000, len(delta))).mean(axis=1)
            selected = [variants[family][str(i)] for i in range(1034)]
            report[model][family] = {
                "n": 1034, "oracle_ex_pct": 100 * float(base.mean()),
                "ex_pct": 100 * float(arm.mean()), "delta_pp": 100 * float(delta.mean()),
                "delta_ci95_pp": (100 * np.quantile(boot, [.025, .975])).tolist(),
                "wins": int(sum(delta > 0)), "losses": int(sum(delta < 0)),
                "requested": selected[0]["target"],
                "mean_actual": mean(r["actual"] for r in selected),
                "saturated": sum(r["actual"] < r["target"] for r in selected),
                "errors": dict(Counter(r["error"].split(":")[0] for r in rows if r["error"])),
            }
        for prefix, levels in (("add", ADDS), ("drop", DROPS)):
            exact = [i for i in range(1034) if all(
                variants[f"{prefix}{n}"][str(i)]["actual"] == n for n in levels)]
            for n in levels:
                family = f"{prefix}{n}"
                arm = np.asarray([r["correct"] for r in scores[family]])
                diff = arm[exact] - base[exact]
                if exact:
                    ci = np.quantile(np.random.default_rng(SEED).choice(
                        diff, size=(2000, len(diff))).mean(axis=1), [.025, .975]) * 100
                    report[model][family]["common_exact"] = {
                        "n": len(exact), "delta_pp": float(diff.mean() * 100),
                        "delta_ci95_pp": ci.tolist()}
        by_db = defaultdict(list)
        for i in range(1034):
            by_db[labels[str(i)]["db_id"]].append(i)
        report[model]["database_effects"] = {
            db: {"n": len(indices),
                 "add5_minus_drop1_pp": 100 * mean(
                     scores["add5"][i]["correct"] - scores["drop1"][i]["correct"] for i in indices)}
            for db, indices in by_db.items()}
    write_json(HERE / "summary.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "generate", "score", "analyze"))
    parser.add_argument("--model", choices=MODELS)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "generate":
        generate(args.model)
    elif args.action == "score":
        score(args.model)
    else:
        analyze()
