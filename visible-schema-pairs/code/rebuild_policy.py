"""Select a ranker at each fixed token cap on A, then evaluate it on B."""
import argparse
import collections
import csv
import json
import random
import statistics
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]/"data"
RANKERS=("grast","bge","bm25")
BUDGETS=(128,256)

def load(path):
    by={}
    with path.open() as file:
        for row in map(json.loads,file):
            key=(str(row["question_id"]),row["budget"],row["linker"])
            assert key not in by
            assert 0<=row["visible_scope_ex"]<=row["ordinary_ex"]<=1
            assert row["schema_tokens_added"]<=row["budget"]
            by[key]=row
    ids=sorted({k[0] for k in by},key=int)
    assert len(ids)==767 and set(by)=={(q,b,l) for q in ids for b in BUDGETS for l in RANKERS}
    for q in ids:
        for b in BUDGETS:
            r=[by[q,b,l] for l in RANKERS]
            assert len({x["token_cap"] for x in r})==len({x["db_id"] for x in r})==1
    return ids,by

def interval(items, seed=20261222):
    groups=collections.defaultdict(list)
    for db,d in items:groups[db].append(d)
    v=[(sum(x),len(x)) for k,x in sorted(groups.items())]
    rng=random.Random(seed)
    contrasts=[]
    for _ in range(10000):
        draw=rng.choices(v,k=len(v))
        contrasts.append(100*sum(a for a,b in draw)/sum(b for a,b in draw))
    contrasts.sort()
    return [round(contrasts[249],2),round(contrasts[9749],2)]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--a",type=Path,default=HERE/"scored_A.jsonl")
    ap.add_argument("--b",type=Path,default=HERE/"scored_B.jsonl")
    ap.add_argument("--output",type=Path,default=HERE/"policy_result.json")
    ap.add_argument("--selection-output",type=Path,default=HERE/"selection_locked_A.json")
    args=ap.parse_args()
    A,a=load(args.a)
    frozen=[]
    for cap in BUDGETS:
        dev={ranker:{m:sum(a[q,cap,ranker][m] for q in A)
             for m in ("ordinary_ex","visible_scope_ex")} for ranker in RANKERS}
        ex=max(RANKERS,key=lambda ranker:dev[ranker]["ordinary_ex"])
        vs=max(RANKERS,key=lambda ranker:dev[ranker]["visible_scope_ex"])
        frozen.append(dict(cap=cap,selection_A=dev,selected_EX=ex,selected_VS_EX=vs))
    # Materialize the A-only selection before opening the B scoring file.
    args.selection_output.write_text(json.dumps(dict(split="A",questions=len(A),
                                      fixed_order=RANKERS,selections=frozen),indent=2))
    B,b=load(args.b)
    assert not set(A)&set(B)
    comparisons=[]
    for choice in frozen:
        cap=choice["cap"];ex=choice["selected_EX"];vs=choice["selected_VS_EX"]
        hold={}
        for ranker in RANKERS:
            hold[ranker]={m:sum(b[q,cap,ranker][m] for q in B) for m in ("ordinary_ex","visible_scope_ex")}
            hold[ranker]["mean_schema_tokens"]=round(statistics.mean(b[q,cap,ranker]["schema_tokens_added"] for q in B),3)
        diffs={}
        for m in ("ordinary_ex","visible_scope_ex"):
            ds=[(b[q,cap,ex]["db_id"],b[q,cap,vs][m]-b[q,cap,ex][m]) for q in B]
            diffs[m]=dict(wins=sum(x>0 for _,x in ds),losses=sum(x<0 for _,x in ds),
                          pp=round(100*sum(map(lambda x:x[1],ds))/len(ds),3),ci95_pp=interval(ds))
        token_gap=statistics.mean(b[q,cap,vs]["schema_tokens_added"]-b[q,cap,ex]["schema_tokens_added"] for q in B)
        comparisons.append(dict(choice,outcomes_B=hold,B_paired_change=diffs,
                           mean_schema_token_change_B=round(token_gap,3)))
    result=dict(questions_A=len(A),questions_B=len(B),fixed_order=RANKERS,
                description="Rankers selected by score on A at each cap, outcomes evaluated on the distinct existing B questions. Domains overlap; retrospective validation.",comparisons=comparisons)
    args.output.write_text(json.dumps(result,indent=2))
    print("PASS: A-only ranker selection and B holdout.")
if __name__=="__main__":main()
