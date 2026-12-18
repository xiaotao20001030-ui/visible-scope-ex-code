"""Recompute paired contrasts, attach historical intervals and add common cluster intervals."""
from collections import defaultdict
import csv
import hashlib
import random
import json
import math
from pathlib import Path
import statistics
import sys
import numpy as np

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
archive=json.loads((root/'archived_intervals.json').read_text())
output={}


def groups(name,keys=('model',)):
    panels=defaultdict(list)
    with (root/(name+'.csv')).open(newline='') as src:
        for row in csv.DictReader(src):
            panels['/'.join(row[k] for k in keys)].append(row)
    for key,panel in panels.items():
        assert len(panel)==len({(r['model'],r['q']) for r in panel})
        yield key,panel


def cluster(rows,delta):
    db=np.array([r['db'] for r in rows])
    g=np.array([db==s for s in sorted(set(db))],dtype=int)
    picks=np.random.default_rng(20261207).integers(0,len(g),size=(10000,len(g)))
    draws=100*(g@delta)[picks].sum(axis=1)/g.sum(axis=1)[picks].sum(axis=1)
    return np.quantile(draws,[.025,.975]).tolist()


def question_bootstrap(rows, left, right):
    delta = np.array([int(r[left]) - int(r[right]) for r in rows])
    picks = np.random.default_rng(20261105).choice(delta, (2000, len(delta)))
    return np.quantile(picks.mean(axis=1) * 100, [.025, .975]).tolist()


def frozen_holdout_bootstrap(rows):
    by_database = defaultdict(list)
    for row in rows:
        by_database[row["db"]].append(int(row["targeted"]) - int(row["retry"]))
    names = sorted(by_database)
    salt = "20261118:trigger_analysis:new_complete:B:retry:ex"
    seed = int.from_bytes(hashlib.sha256(salt.encode()).digest()[:8], "big")
    rng = random.Random(seed)
    draws = []
    for _ in range(5000):
        changes = [change for _ in names for change in by_database[rng.choice(names)]]
        draws.append(100 * sum(changes) / len(changes))
    return np.quantile(draws, [.025, .975]).tolist()


def paired(rows,left,right):
    a=np.array([int(r[left]) for r in rows])
    b=np.array([int(r[right]) for r in rows])
    d=a-b
    w,l=int(sum(d>0)),int(sum(d<0))
    p=min(1.,2*sum(math.comb(w+l,i) for i in range(min(w,l)+1))/2**(w+l))
    return dict(n=len(rows),left_correct=int(sum(a)),right_correct=int(sum(b)),
                wins=w,losses=l,delta_pp=float(100*d.mean()),exact_mcnemar_p=p,
                db_ci95_pp=cluster(rows,d))


for m,rows in groups('exchange'):
    changed=[r for r in rows if int(r['removed'])+int(r['added'])]
    distractor=[r for r in changed if not (int(r['removed_gold'])+int(r['added_gold']))]
    assert (len(rows),len(changed),len(distractor))==(1534,1197,1071)
    output['e3/'+m]=dict(**paired(rows,'e3','baseline'),changed=len(changed),
                        distractor_only=paired(distractor,'e3','baseline'),
                        paper_ci95_pp=question_bootstrap(rows,'e3','baseline'),
                        additions_only=sum(int(r['removed'])==0 for r in changed),
                        deletions_only=sum(int(r['added'])==0 for r in changed),
                        both=sum(int(r['added'])>0 and int(r['removed'])>0 for r in changed))

for m,rows in groups('pruning'):
    assert len(rows)==767
    output['pruning/'+m]=dict(**paired(rows,'pruned','baseline'),policy=rows[0]['policy'],
        paper_ci95_pp=question_bootstrap(rows,'pruned','baseline'),
        removed=sum(int(r['removed']) for r in rows),removed_gold=sum(int(r['removed_gold']) for r in rows))

pooled=[]
for m,rows in list(groups('retry'))+[('pooled',pooled)]:
    if m!='pooled':
        assert len(rows)==120
        pooled.extend(rows)
    for a,b in [('targeted','retry'),('ranked','retry'),('targeted','ranked'),
                ('retry','first'),('ranked','first'),('targeted','first')]:
        output[a+'_minus_'+b+'/'+m]=dict(**paired(rows,a,b),visible=paired(rows,a+'_vs',b+'_vs'))

output['targeted_minus_retry/pooled']['paper_ci95_pp'] = frozen_holdout_bootstrap(pooled)

for dataset,keys,seeds in [('bird_order',('model',),5),('spider_order',('model','scoring','arm'),3)]:
    for key,rows in groups(dataset,keys):
        effects={s:paired(rows,s,'baseline') for s in [f's{i}' for i in range(1,seeds+1)]}
        d=[v['delta_pp'] for v in effects.values()]
        means=[statistics.mean(int(r[s])-int(r['baseline']) for s in effects) for r in rows]
        output[dataset+'/'+key]=dict(by_seed=effects,mean_delta_pp=statistics.mean(d),
                                     sd_pp=statistics.stdev(d),db_ci95_pp=cluster(rows,np.array(means)))

for key,ci in archive.items():
    output[key]['archived_ci95_pp']=ci
    if 'paper_ci95_pp' in output[key]:
        assert np.allclose(output[key]['paper_ci95_pp'], ci, rtol=0, atol=1e-12), key
print(json.dumps(output,indent=2,sort_keys=True))
