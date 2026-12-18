"""Matched estimates and uncertainty from binary paired swap scores. Requires NumPy."""
import argparse
import csv
from collections import Counter
import json
from math import comb
from pathlib import Path
import numpy as np

ARMS = ('base','random_swap','hard_swap')
METRICS = ('ex','visible_ex')
SEED = 20261207
DRAWS = 10000
HERE = Path(__file__).resolve().parent


def estimate(panel):
    dbs = np.array([r['db_id'] for r in panel])
    groups = np.array([dbs == db for db in sorted(set(dbs))], dtype=int)
    n = len(groups)
    sampled = np.random.default_rng(SEED).integers(0, n, size=(DRAWS,n))
    den = groups.sum(axis=1)[sampled].sum(axis=1)

    def compare(a,b):
        d = a-b
        wins,losses = int(sum(d>0)),int(sum(d<0))
        m = wins + losses
        p = min(1.,2 * sum(comb(m,i) for i in range(min(wins,losses)+1)) / (2**m))
        bootstrap = 100*(groups @ d)[sampled].sum(axis=1)/den
        return dict(delta_pp=float(100*d.mean()), ci95_pp=np.quantile(bootstrap,[.025,.975]).tolist(),
                    wins=wins,losses=losses,exact_mcnemar_p=p)

    report = dict(n=len(panel),databases=n,counts_by_database=dict(Counter(dbs)))
    scores = {}
    for metric in METRICS:
        cols = scores[metric] = {arm:np.array([int(r[arm+'_'+metric]) for r in panel]) for arm in ARMS}
        if any(not np.isin(c,[0,1]).all() for c in cols.values()):
            raise ValueError('Nonbinary scores')
        report[metric] = dict(correct={a:int(c.sum()) for a,c in cols.items()},
                              pct={a:float(100*c.mean()) for a,c in cols.items()},
                              contrasts={a+'_minus_'+b:compare(cols[a],cols[b])
                                         for a,b in [('random_swap','hard_swap'),('random_swap','base'),('hard_swap','base')]})
    if any((scores['visible_ex'][a]>scores['ex'][a]).any() for a in ARMS):
        raise ValueError('Impossible scope label')
    report['ordinary_minus_visible']={a:compare(scores['ex'][a],scores['visible_ex'][a]) for a in ARMS}
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scores',type=Path,default=HERE/'scores.csv')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    with args.scores.open(encoding='utf8',newline='') as stream:
        rows=list(csv.DictReader(stream))
    models={}
    ids=None
    for m in sorted({r['model'] for r in rows}):
        panel=[r for r in rows if r['model']==m]
        pairs={(r['question_id'],r['db_id']) for r in panel}
        if len(pairs)!=len(panel) or (ids is not None and ids!=pairs):
            raise ValueError('Non-matching or duplicate pairs')
        ids=pairs
        models[m]=estimate(panel)
    text=json.dumps(dict(seed=SEED,draws=DRAWS,models=models),indent=2,sort_keys=True)+'\n'
    if args.out:
        args.out.write_text(text,encoding='utf8')
    else:
        print(text,end='')


if __name__=='__main__':
    main()
