"""Verify fixed-cap prediction coverage and read events, optionally on local Spider snapshots."""
from pathlib import Path
import argparse,csv,json,hashlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from visible_scope import fold,Audit,open_snapshot
root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--db-root',type=Path)
args=parser.parse_args()
if not __debug__:raise SystemExit('Run without -O')
def index(rows):
    data={}
    for r in rows:
        assert r['variant_id'] not in data
        data[r['variant_id']]=r
    return data
def read(name):
    return index(map(json.loads,(root/name).read_text().splitlines()))
pred=read('predictions.jsonl')
events=read('read_events.jsonl')
with (root/'spider_audit.csv').open() as f: scores=index(csv.DictReader(f))
assert len(pred)==3832 and pred.keys()==scores.keys() and len(events)==2264
dbs=json.loads((root/'database_sha256.json').read_text())
audits={}
for vid,row in pred.items():
    s=scores[vid]
    assert row['question_id']==s['question_id'] and row['db_id']==s['db_id']
    assert s['combo']==row['linker']+'_t'+str(row['budget'])
    shown=set(map(fold,row['schema_columns']))
    tables={c.split('.')[0] for c in shown}
    assert int(s['reference_complete'])==int(set(map(fold,row['gold_columns']))<=shown)
    assert int(s['tokens'])==row['schema_tokens_added']<=row['budget']
    assert (vid in events)==bool(int(s['ordinary_ex']))
    if vid not in events:continue
    event=events[vid]
    assert not event['unresolved']
    cols={fold(t+'.'+c) for t,c in event['reads']}
    hidden=sorted(cols-shown)
    ht=sorted(set(map(fold,event['table_only']))-tables)
    assert hidden==event['hidden'] and ht==event['hidden_tables']
    assert int(s['visible_ex'])==int(not hidden and not ht)
    if args.db_root:
        db=row['db_id']
        if db not in audits:
            path=args.db_root/db/(db+'.sqlite')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==dbs[db]
            audits[db]=Audit(open_snapshot(path))
        trace=audits[db].run(row['predicted_sql'],explain=True)[1]
        assert trace['status']=='ok'
        assert all(json.loads(json.dumps(trace[k]))==event[k] for k in ('reads','table_only','unresolved'))
print('PASS',len(pred),'predictions and',len(events),'read records. Databases recompiled:',len(audits))

