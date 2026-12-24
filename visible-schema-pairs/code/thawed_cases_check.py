"""Validate distributed disagreement rows and question-level grouping without SQLite snapshots."""
import collections,csv,json
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"data"
rows=[json.loads(l) for l in (P/'cases_replayed.jsonl').open()]
taxonomy=list(csv.DictReader((P/'case_taxonomy.csv').open()))
B={x["variant_id"]:x for x in map(json.loads,(P/'scored_B.jsonl').open())}
ind=collections.defaultdict(list)
for row in rows:
    orig=B[row["case"]]
    assert orig["ordinary_ex"]==1
    assert bool(row["hidden_reads"])==(row["kind"]=="exclude_complete")
    assert (orig["reference_complete"],orig["visible_scope_ex"])==((1,0) if row["hidden_reads"] else (0,1))
    ind[row["question_id"],row["kind"]].append(row["case"])
assert len(rows)==88 and len({r["case"] for r in rows})==88
assert len(ind)==45 and len({q for q,k in ind})==44
assert len(taxonomy)==len(ind)
for r in taxonomy:
    assert sorted(ind[r["question_id"],r["direction"]])==sorted(r["variants"].split())
print("PASS: 88 cases, 45 direction-specific question labels, 44 questions.")
