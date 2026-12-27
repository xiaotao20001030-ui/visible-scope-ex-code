"""Rebuild the appendix contrasts and slices without requiring a numerical library."""
import csv
import gzip
import math
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'

def boot(dataset, diffs):
    with gzip.open(DATA/(dataset+'_draws.csv.gz'),'rt') as stream:
        reader = csv.reader(stream)
        dbs = next(reader)
        assert set(dbs)==set(diffs)
        sizes = [len(diffs[db]) for db in dbs]
        sums = [sum(diffs[db]) for db in dbs]
        draws = []
        for row in reader:
            indices = list(map(int,row))
            draws.append(100*sum(sums[i] for i in indices)/sum(sizes[i] for i in indices))
    assert len(draws)==10000
    draws.sort()
    low = .025*draws[249]+.975*draws[250]
    high = .975*draws[9749]+.025*draws[9750]
    return f'[{low:.2f}, {high:.2f}]'

def paired_p(ds):
    pos,neg = ds.count(1),ds.count(-1)
    n = pos+neg
    p = min(1,2*sum(math.comb(n,i) for i in range(min(pos,neg)+1))/2**n)
    return '<.001' if p<.001 else f'{p:.3f}'

def run(tables, records, models, names, pair, pp):
    groups = defaultdict(dict)
    db = {}
    for r in records('dose_B_records.jsonl'):
        ds,m,a,q = (r[k] for k in ('dataset','model','arm','question_id'))
        db[ds,q] = r['db_id']
        for scorer,value in r['scores'].items():
            groups[ds,m,a,scorer][q] = value
    for ds,x,y,label in [('BIRD','add5','drop1','R+5 - D-1'),('BIRD','hardadd5','drop1','H+5 - D-1'),('BIRD','add5','hardadd5','R+5 - H+5'),('Spider','add5','drop1','R+5 - D-1')]:
        for m,name in zip(models,names):
            if ds=='Spider' and m==models[-1]:
                continue
            scorer = 'bird' if ds=='BIRD' else 'original'
            a,b = groups[ds,m,x,scorer],groups[ds,m,y,scorer]
            assert a.keys()==b.keys()
            row = [ds+' '+label,name]
            for i in (0,1):
                ds_by_db = defaultdict(list)
                changes = []
                for q in a:
                    delta = a[q][i]-b[q][i]
                    changes.append(delta)
                    ds_by_db[db[ds,q]].append(delta)
                row.extend([f'{100*sum(changes)/len(a):+.2f} '+boot(ds,ds_by_db),paired_p(changes)])
            tables['16'].append(row)
            if x=='hardadd5':
                net = defaultdict(list)
                for q in a:
                    net[db[ds,q]].append(b[q][0]-b[q][1]-a[q][0]+a[q][1])
                total = sum(map(sum,net.values()))
                loo = [(total-sum(v))*100/(len(a)-len(v)) for v in net.values()]
                tables['13'].append([name,pp(total,len(a)),boot(ds,net),f'{min(loo):.2f}--{max(loo):.2f}'])
    for m,name in zip(models[:3],names):
        for scorer in ('original','unified'):
            cells = [groups['Spider',m,a,scorer] for a in ('oracle','add5','drop1')]
            gaps = [pp(sum(cells[1][q][i]-cells[2][q][i] for q in cells[1]),958) for i in (0,1)]
            tables['20'].append([name,scorer,*[pair(c.values()) for c in cells],*gaps])
    extra = list(records('dose_extra_scores.csv'))
    for m,name in zip(models[:2],names):
        items = [r for r in extra if r['model']==m and int(r['available_distractors'])>50]
        assert len(items)==941
        def totals(arm):
            return [sum(int(r[arm+'_'+k]) for r in items) for k in ('ordinary','visible')]
        baseline = totals('drop1')
        for arm,label in zip(('oracle','add5','add10','add20','add50','drop1'),('O','R+5','R+10','R+20','R+50','D-1')):
            count = totals(arm)
            tables['17'].append([name,label,*count,*[f'{100*(a-b)/941:+.2f}' for a,b in zip(count,baseline)]])
    old = list(records('earlier_repair.jsonl'))
    for arm,label in [('first','First'),('retry','Unchanged retry'),('expand','Ranked expansion'),('always_patch','Targeted expansion')]:
        row = [label]
        for cohort,n in [('archived_missing',250),('new_complete',240)]:
            values = [(r['arms'][arm]['ex'],r['arms'][arm]['sf_ex']) for r in old if r['cohort']==cohort]
            assert len(values)==n
            row.append(pair(values))
        tables['21'].append(row)
    meta = list(records('slice_metadata.csv'))
    for name,field,value in [('Join','role','join'),('Filter','role','filter'),('Output','role','output'),('Other','role','other'),('Literal','cue','1'),('No literal','cue','0'),('Witness','witness',None)]:
        ids = [r['qid'] for r in meta if (bool(r[field]) if value is None else r[field]==value)]
        row = [name,len(ids)]
        for m in models:
            h,d = [groups['BIRD',m,a,'bird'] for a in ('hardadd5','drop1')]
            row.append(f'{sum(h[q][0] for q in ids)}/'+pair([d[q] for q in ids]))
        tables['22'].append(row)
