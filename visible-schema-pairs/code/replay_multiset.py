"""Audit the frozen 88 disagreements without changing the original benchmark labels."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import sqlite3
import time

# Review the prompt and both ORDER BY/LIMIT clauses jointly. The first two flags
# distinguish top-k membership and multi-row output ordering.
RANKING = {
    "666": {
        "kind": "top1", "output_order_requested": False,
        "reference_key": "posts.FavoriteCount DESC",
        "prediction_key": "posts.Score DESC",
        "finding": "Different ordering field. Top-1 ID happens to match in the snapshot."},
    "1002": {
        "kind": "top1", "output_order_requested": False,
        "reference_key": "JULIANDAY(drivers.dob) DESC over driverStandings",
        "prediction_key": "drivers.dob DESC over results",
        "finding": "Different join population and date expression; neither query specifies a tie-break for the selected race."},
    "1029": {
        "kind": "top4", "output_order_requested": True,
        "reference_key": "buildUpPlaySpeed DESC, team_api_id ASC after the Team join",
        "prediction_key": "buildUpPlaySpeed DESC without that join or secondary key",
        "finding": "The four projected speeds agree in order. The prediction changes the candidate relation and omits the reference tie-break."},
    "1173": {
        "kind": "top1", "output_order_requested": False,
        "reference_key": "COUNT(Patient.Diagnosis) DESC, Patient.Diagnosis DESC",
        "prediction_key": "Count of Diagnosis in Examination-derived inputs, with no secondary key",
        "finding": "Both prediction forms change source or date handling and omit the secondary sort key."},
    "1527": {
        "kind": "top1", "output_order_requested": False,
        "reference_key": "SUM(Price) DESC",
        "prediction_key": "SUM(Amount) DESC after a gasstations join",
        "finding": "Changes aggregation input and adds a join; the selected station happens to match."},
}

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1<<20), b""):
            h.update(block)
    return h.hexdigest()

def query(conn, sql):
    deadline = time.monotonic() + 30
    conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.set_progress_handler(None, 0)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db-root", type=Path, required=True)
    p.add_argument("--cases", type=Path, default=Path("cases_replayed.jsonl"))
    p.add_argument("--db-manifest", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path("multiset_results.jsonl"))
    p.add_argument("--summary", type=Path, default=Path("multiset_summary.json"))
    args = p.parse_args()
    hashes = json.loads(args.db_manifest.read_text())["database_sha256"]
    source = [json.loads(x) for x in args.cases.read_text().splitlines()]
    ids = {r["case"] for r in source}
    assert len(source) == len(ids) == 88
    dbs = {}
    results = []
    try:
        for r in source:
            db, q = r["db_id"], r["question_id"]
            if db not in dbs:
                path = (args.db_root/db/(db+".sqlite")).resolve()
                assert sha(path) == hashes[db], db
                conn = sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)
                conn.text_factory = bytes
                conn.execute("PRAGMA query_only=ON")
                dbs[db] = conn
            x = query(dbs[db], r["predicted_sql"])
            y = query(dbs[db], r["reference_sql"])
            bag_x, bag_y = Counter(x), Counter(y)
            assert set(bag_x) == set(bag_y)
            assert (len(x), len(y), len(bag_x)) == (
                r["result_rows"], r["reference_rows"], r["distinct_rows"]), r["case"]
            if RANKING.get(q, {}).get("output_order_requested", False):
                assert (x == y) == r["ordered_rows_match"], r["case"]
            results.append(dict(case=r["case"],question_id=q,db_id=db,kind=r["kind"],ranker=r["ranker"],
                cap=r["cap"],set_match=True,multiset_match=bag_x==bag_y,
                sequence_match=x==y,rank_sensitive=q in RANKING,
                output_order_requested=RANKING.get(q,{}).get("output_order_requested",False),
                predicted_rows=len(x),reference_rows=len(y),distinct_rows=len(bag_x),
                extra_instances=sum((bag_x-bag_y).values()),missing_instances=sum((bag_y-bag_x).values())))
    finally:
        for con in dbs.values():
            con.close()
    groups = defaultdict(list)
    for row in results:
        groups[row["kind"]].append(row)
    summary = {}
    for key, rows in groups.items():
        failed=[row for row in rows if not row["multiset_match"]]
        summary[key]=dict(runs=len(rows),questions=len({row["question_id"] for row in rows}),
                          multiset_matches=len(rows)-len(failed),
                          surviving_questions=len({row["question_id"] for row in rows if row["multiset_match"]}),
                          multiset_failed_questions=len({row["question_id"] for row in failed}),
                          failed_variants=[row["case"] for row in failed])
    orders = []
    for q, note in RANKING.items():
        rows=[x for x in results if x["question_id"]==q]
        assert rows
        orders.append(dict(question_id=q,runs=len(rows),
                            sequence_matches=sum(x["sequence_match"] for x in rows), **note))
    unions={row["question_id"] for row in results}
    doc=dict(runs=len(results),questions=len(unions),directions=summary,
             multiset_matches=sum(row["multiset_match"] for row in results),
             surviving_questions=len({row["question_id"] for row in results if row["multiset_match"]}),
             ranked=orders,ranked_runs=sum(row["rank_sensitive"] for row in results),
             order_required_runs=sum(row["output_order_requested"] for row in results),
             database_hashes={k:hashes[k] for k in sorted(dbs)},sqlite_version=sqlite3.sqlite_version)
    args.out.write_text("".join(json.dumps(row)+"\n" for row in results))
    args.summary.write_text(json.dumps(doc,indent=2)+"\n")
    print(json.dumps(doc,indent=2))

if __name__ == "__main__":
    main()
