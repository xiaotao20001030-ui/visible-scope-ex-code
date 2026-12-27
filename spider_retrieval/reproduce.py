"""Paired contrasts on frozen records. Python 3.10+, no external dependencies."""
from pathlib import Path
from collections import defaultdict
import csv, json, random, statistics, sys
here=Path(__file__).resolve().parent
bird=Path(sys.argv[1]) if len(sys.argv)>1 else here/'scored_B.jsonl'
spider=here/'spider_audit.csv'
panels=defaultdict(dict)
for rec in map(json.loads,bird.read_text().splitlines()):
    key=('BIRD',rec['budget'],rec['linker'])
    q=rec['question_id']
    assert q not in panels[key]
    ex=rec['ordinary_ex']
    panels[key][q]=(rec['db_id'],ex,ex*rec['reference_complete'],rec['visible_scope_ex'],rec['schema_tokens_added'])
with spider.open() as f:
    for rec in csv.DictReader(f):
        linker,cap=rec['combo'].split('_t')
        key=('Spider',int(cap),linker)
        q=rec['question_id']
        assert q not in panels[key]
        ex,coverage,vs=[int(rec[n]) for n in ('ordinary_ex','coverage_ex','visible_ex')]
        assert ex==int(rec['replayed_ex']) and vs==int(rec['archived_vs'])
        assert coverage==int(rec['reference_complete'])*ex
        panels[key][q]=(rec['db_id'],ex,coverage,vs,int(rec['tokens']))
def interval(pairs):
    groups=defaultdict(list)
    for db,value in pairs:
        groups[db].append(value)
    totals=[(sum(x),len(x)) for _,x in sorted(groups.items())]
    rng=random.Random(20261222)
    estimates=[]
    for _ in range(10000):
        draw=rng.choices(totals,k=len(totals))
        estimates.append(100*sum(v for v,_ in draw)/sum(n for _,n in draw))
    estimates.sort()
    return f'[{estimates[249]:.2f}, {estimates[9749]:.2f}]'
def pp(num,n):return f'{100*num/n:.2f}'
summary=[]
contrasts=[]
for ds,n,lead,others in [('BIRD',767,'grast',['bge','bm25']),('Spider',958,'bge',['bm25'])]:
    observed=set()
    for cap in [128,256]:
        a=panels[ds,cap,lead]
        assert len(a)==n
        for ranker in [lead]+others:
            rows=panels[ds,cap,ranker]
            assert rows.keys()==a.keys()
            assert all(a[q][0]==r[0] and r[4]<=cap and r[3]<=r[1] for q,r in rows.items())
            observed.update(q for q,r in rows.items() if r[1]>r[3])
            summary.append([ds,cap,ranker,n,f'{statistics.mean(r[4] for r in rows.values()):.2f}',*[sum(r[i] for r in rows.values()) for i in [1,2,3]],sum(r[3]>r[2] for r in rows.values()),sum(r[3]<r[2] for r in rows.values())])
        for other in others:
            b=panels[ds,cap,other]
            diffs=[(r[0],*[r[i]-b[q][i] for i in [1,2,3]]) for q,r in a.items()]
            gaps=[pp(sum(r[i] for r in diffs),n) for i in [1,2,3]]
            changes=[]
            for i in [1,2]:
                pairs=[(r[0],r[3]-r[i]) for r in diffs]
                changes.extend([pp(sum(v for _,v in pairs),n),interval(pairs)])
            contrasts.append([ds,cap,lead,other,*gaps,*changes])
    print(ds,'unique questions with hidden reads',len(observed))
for name,header,rows in [('fixed_cap_counts','dataset,cap,ranker,n,mean_tokens,EX,coverage_EX,VS_EX,added,excluded',summary),('ranker_contrasts','dataset,cap,leader,other,EX_lead,coverage_lead,VS_lead,VS_minus_EX,CI,VS_minus_coverage,CI',contrasts)]:
    with (here/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(header.split(','))
        w.writerows(rows)
    for row in rows:print(*row)

