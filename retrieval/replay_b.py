#!/usr/bin/env python3
"""Independent read-only execution check of the B-side 473 archived successes."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sqlite3
import sys
from time import monotonic

from audit_grast import MODELS, SAFE, connect, index, jsonl, load, sha, single_line, verify

TIMEOUT = 30.0

def execute(conn, sql, shown):
    blocked = []
    started = monotonic()
    def permit(action, table, col, _database, _source):
        if action not in SAFE:
            raise RuntimeError('Unexpected SQLite action')
        if shown is not None and action == sqlite3.SQLITE_READ:
            name = table + '.' + col if col else table
            if name.casefold() not in shown:
                blocked.append(name)
                return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    conn.set_authorizer(permit)
    conn.set_progress_handler(lambda: int(monotonic()-started > TIMEOUT),10_000)
    try:
        return set(conn.execute(sql)), None
    except sqlite3.Error:
        if not blocked:
            raise
        return None, blocked[0]
    finally:
        conn.set_authorizer(None)
        conn.set_progress_handler(None,0)

def run(args):
    src = args.package_root.resolve()
    root = src / 'experiments'
    core = root / '01_BIRD_Core_Dose_GRAST'
    llama = root / '05_Multiseed_and_Llama_Replication'
    sys.path.insert(0,str(root / '06_Adaptive_Schema_Repair'))
    import common
    summary = load(args.audit / 'summary.json')
    verify(sha(args.audit / 'by_item.jsonl')==summary['items_sha256'], 'Items changed')
    for key,h in summary['package_files_sha256'].items():
        verify(sha(src / key)==h,f'Archive changed: {key}')
    audited = [r for r in jsonl(args.audit / 'by_item.jsonl') if r['split']=='B' and r['ordinary']]
    verify(len(audited)==473,'Expected 473 ordinary successes')
    dev = index(load(src / 'data/bird_metadata/dev_1534_20251106.json'), lambda r:str(r['question_id']))
    variants = index((r for r in jsonl(core / 'k_candidates.jsonl') if r['split']=='B'),
                     lambda r:(r['question_id'],r['target']))
    preds = {model:index(jsonl((llama if model.startswith('llama') else core) / f'predictions/k_b/{model}.jsonl'),
                         lambda r:r['question_id']) for model in MODELS}
    outcomes=[]
    with ExitStack() as stack:
        dbs = {}
        for db,digest in sorted(summary['database_sha256'].items()):
            conn = connect(args.db_root,db,digest)[0]
            stack.callback(conn.close)
            dbs[db] = conn, common.load_catalog(conn)
        for i,r in enumerate(audited,1):
            model, k, q = r['model'], r['k'], r['question_id']
            c, catalog = dbs[r['db_id']]
            gold = single_line(dev[q]['SQL']).strip()
            pred = single_line(preds[model][q]['predicted_sql'])
            shown = {x.casefold() for x in variants[q,k]['schema_columns']}
            scope = shown | {x.split('.',1)[0] for x in shown}
            a = common.safe_explain(c,catalog,pred)
            actual = sorted(x for x in a['physical_reads'] if x.casefold() not in shown)
            actual_tables = sorted(t for t in a['table_only_reads'] if t.casefold() not in scope)
            verify(a['compile_ok'] and actual==r['hidden_columns'] and actual_tables==r['hidden_table_reads'],
                   f'Archive harness mismatch at {model} q{q}')
            expected = execute(c,gold,None)[0]
            unrestricted = execute(c,pred,None)[0]
            restricted, blocked = execute(c,pred,scope)
            verify(expected==unrestricted,f'Ordinary mismatch at {model} q{q}')
            verify(int(restricted==expected)==r['visible'] and bool(blocked)==bool(1-r['visible']),
                   f'Scoped execution mismatch at {model} q{q}')
            outcomes.append(dict(model=model,question_id=q,k=k,blocked=blocked,results_equal_to_reference=int(restricted==expected)))
            if i%100==0: print(f'Checked {i}/{len(audited)}',flush=True)
    result = dict(script_sha256=sha(Path(__file__)),harness_sha256=sha(Path(common.__file__)),
                  items_sha256=summary['items_sha256'],sqlite_version=sqlite3.sqlite_version,
                  checked=len(outcomes),blocked=sum(bool(r['blocked']) for r in outcomes),
                  matched=sum(r['results_equal_to_reference'] for r in outcomes),results=outcomes)
    args.out.mkdir(parents=True,exist_ok=True)
    (args.out/'b_replay.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print({k:v for k,v in result.items() if k!='results'})

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root',type=Path,required=True)
    parser.add_argument('--db-root',type=Path,required=True)
    parser.add_argument('--audit',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    run(parser.parse_args())
