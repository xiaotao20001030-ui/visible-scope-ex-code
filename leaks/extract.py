"""Reconstruct the excluded drop-1 predictions and objective metadata cues."""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
from contextlib import ExitStack
from pathlib import Path

from aggregate import classify

MODELS = ("qwen3_0_6b", "qwen2_5_coder_1_5b", "llama3_2_3b")
TABLE_ONLY = re.compile(r"^table (.+);$", re.I)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def rows(path):
    with path.open(encoding="utf8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def snapshot(root, db, expected_hash, ctx):
    paths = [root / db / f"{db}.sqlite", root / db / "sqlite" / f"{db}.sqlite"]
    path = next(p for p in paths if p.is_file()).resolve()
    for suffix in ("-wal", "-journal"):
        side = path.with_name(path.name + suffix)
        if side.is_file() and side.stat().st_size:
            raise ValueError(f"Nonempty SQLite sidecar for {db}")
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(block)
    if h.hexdigest() != expected_hash:
        raise ValueError(f"Wrong SQLite snapshot for {db}")
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True, cached_statements=0)
    ctx.callback(conn.close)
    conn.execute("PRAGMA query_only=ON")
    tables = [t for t, in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    names, keys, primary = {}, set(), {}
    for table in tables:
        t = table.casefold()
        for col, pk in conn.execute('SELECT name, pk FROM pragma_table_info(?)', (table,)):
            names[t, col.casefold()] = f"{table}.{col}"
            if pk:
                primary[t, int(pk)-1] = col.casefold()
    for table in tables:
        for seq, dest, src, tgt in conn.execute('SELECT seq,"table","from","to" FROM pragma_foreign_key_list(?)', (table,)):
            child, parent = table.casefold(), dest.casefold()
            target = tgt.casefold() if tgt else primary.get((parent, seq))
            for pair in [(child, src.casefold()), (parent, target)]:
                if pair in names:
                    keys.add(names[pair])
    return conn, names, keys


def audit(env, query, variant):
    conn, names, keys = env
    shown = {s.casefold() for s in variant["schema_columns"]}
    shown_tables = {s.split(".",1)[0] for s in shown}
    shown_tables.update(m.group(1).casefold() for line in variant["schema_text"].splitlines()
                        if (m := TABLE_ONLY.fullmatch(line.strip())))
    hidden, hidden_tables, unresolved = set(), set(), set()
    def authorize(action, table, col, _db, _source):
        if action == sqlite3.SQLITE_READ:
            if table and col:
                key = table.casefold(), col.casefold()
                if key not in names:
                    unresolved.add(key)
                elif names[key].casefold() not in shown:
                    hidden.add(names[key])
            elif table and table.casefold() not in shown_tables:
                hidden_tables.add(table)
        return sqlite3.SQLITE_OK if action in (
            sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE) else sqlite3.SQLITE_DENY
    conn.set_authorizer(authorize)
    try:
        conn.execute("EXPLAIN " + query.translate(str.maketrans("\n\t\r","   "))).fetchall()
    finally:
        conn.set_authorizer(None)
    if unresolved:
        raise ValueError(f"Unresolved reads {unresolved}")
    return sorted(hidden, key=str.casefold), sorted(hidden_tables), keys


def literal(name, text):
    return re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', (text or "").casefold()) is not None


def tokens(text):
    s = re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', text or '')
    return ' '.join(re.findall(r'[^\W_]+', s.casefold()))


def clues(benchmark, model, variant, label, hidden, hidden_tables, keys):
    q, evidence = variant["question"], variant.get("evidence","")
    names = [s.split(".",1)[1] for s in hidden]
    shown = {s.casefold() for s in variant["schema_columns"]}
    omitted = {s.casefold() for s in label["gold_columns"]} - shown
    assert len(omitted) == 1
    r = dict(dataset=benchmark, model=model, question_id=variant["question_id"], db_id=variant["db_id"],
             hidden_columns="|".join(hidden), hidden_table_only="|".join(hidden_tables),
             omitted_read=int(bool(omitted.intersection(s.casefold() for s in hidden))),
             question_literal=int(any(literal(n,q) for n in names)),
             generic=int(any(n.casefold() in {"id","name"} for n in names)),
             fk_endpoint=int(any(s in keys for s in hidden)),
             evidence_literal=int(any(literal(n,evidence) for n in names)),
             question_normalized=int(any(tokens(n) and literal(tokens(n),tokens(q)) for n in names)))
    r["category"] = classify(r)
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--bird", type=Path, required=True)
    parser.add_argument("--spider", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("exclusions.csv"))
    a = parser.parse_args()
    ex = a.package/"experiments"
    core = ex/"01_BIRD_Core_Dose_GRAST"
    spider = core/"spider_replication_20261106"
    llama = ex/"05_Multiseed_and_Llama_Replication"
    hashes = read(a.package/"audit_20261112/server_database_audit_results.json")
    with (a.package/"derived/exact_dose_20261206/paired_scores.csv").open() as stream:
        base = list(csv.DictReader(stream))
    bird_ids = {r["question_id"] for r in base}
    assert len(base)==len(bird_ids)*3==2283
    bird_ref = read(ex/"09_Visible_Scope_Appendix/results/ordinary_correct_exclusions.json")
    bird_ref = {(r["model"], r["question_id"]):r["hidden_columns"] for r in bird_ref if r["arm"]=="drop"}
    output=[]
    for label, db_root, root, variants_file, labels_file, models in (
        ("BIRD", a.bird, core, "dose.jsonl", "split_and_labels.json", MODELS),
        ("Spider", a.spider, spider, "variants.jsonl", "labels.json", MODELS[:2])):
        labs = {r["question_id"]: r for r in read(root/labels_file)}
        drop, eligible = {}, set()
        for r in rows(root/variants_file):
            arm = r["perturbation"]["family"]
            if arm == "drop1" and r["actual"] == 1:
                drop[r["question_id"]] = r
            if arm == "add5" and r["actual"] == 5:
                eligible.add(r["question_id"])
        ids = eligible.intersection(drop)
        if label == "BIRD":
            assert bird_ids <= ids
            ids = bird_ids
        assert len(ids) == (761 if label == "BIRD" else 958)
        expected = {r["db_id"]:r["sha256"] for r in hashes[label.lower()]["databases"]}
        with ExitStack() as ctx:
            env = {db:snapshot(db_root,db,expected[db],ctx) for db in sorted({drop[q]["db_id"] for q in ids})}
            for model in models:
                if label == "BIRD":
                    scores = {r["question_id"]:int(r["drop_ex"]) for r in base if r["model"]==model}
                    pred_dir = llama/"predictions/dose_core" if model==MODELS[-1] else core/"predictions/dose"
                else:
                    scores = {str(i):v for i,v in enumerate(read(spider/f"official_spider/scores/{model}_drop1.json"))}
                    pred_dir = spider/"predictions"
                preds = {r["variant_id"]: r for r in rows(pred_dir/f"{model}.jsonl")}
                passed = excluded = 0
                for q in sorted(ids,key=int):
                    if not scores[q]:
                        continue
                    passed+=1
                    v = drop[q]
                    pred = preds[v["variant_id"]]
                    assert v["question_id"]==pred["question_id"] and v["db_id"]==pred["db_id"]==labs[q]["db_id"]
                    hidden,tables,keys = audit(env[v["db_id"]],pred["predicted_sql"],v)
                    if label=="BIRD":
                        assert hidden==bird_ref.get((model,q),[])
                    if not (hidden or tables): continue
                    excluded+=1
                    output.append(clues(label,model,v,labs[q],hidden,tables,keys))
                print(label,model,"ordinary",passed,"excluded",excluded)
    assert len(output)==803
    with a.out.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(output[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)


if __name__=="__main__":
    main()
