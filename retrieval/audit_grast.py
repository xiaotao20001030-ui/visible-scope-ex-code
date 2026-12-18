#!/usr/bin/env python3
"""Reaudit archived first-pass BIRD GRAST column-cap runs. No model calls."""
import argparse
from collections import Counter
from contextlib import ExitStack, closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

import numpy as np

MODELS = {"qwen3_0_6b":8, "qwen2_5_coder_1_5b":16, "llama3_2_3b":32}
GRID = (8, 16, 24, 32, 48, 64)
DRAWS = 10_000
SEED = 20261217
SAFE = {sqlite3.SQLITE_READ, sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION,
        getattr(sqlite3, "SQLITE_RECURSIVE", 33)}

def verify(b, message):
    if not b:
        raise ValueError(message)

def sha(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for x in iter(lambda: f.read(2**20), b''):
            h.update(x)
    return h.hexdigest()

def single_line(sql):
    return sql.translate(str.maketrans('\n\t\r', '   '))

def load(p):
    return json.loads(p.read_text(encoding="utf-8"))

def jsonl(p):
    with p.open(encoding='utf-8') as f:
        for x in f:
            yield json.loads(x)

def index(rows, key):
    out = {}
    for x in rows:
        k = key(x)
        verify(k not in out, f'Duplicate {k}')
        out[k] = x
    return out

def connect(root, db, digest):
    options = [root / db / sub / f'{db}.sqlite' for sub in ('', 'sqlite')]
    p = next(x.resolve() for x in options if x.is_file())
    for ext in ('-wal', '-journal'):
        side = p.with_name(p.name + ext)
        verify(not side.exists() or not side.stat().st_size, f'Sidecar {side}')
    verify(sha(p) == digest, f'Database hash changed: {db}')
    c = sqlite3.connect(p.as_uri() + '?mode=ro&immutable=1', uri=True, cached_statements=0)
    c.execute('PRAGMA query_only=ON')
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    cols = {}
    for t in tables:
        for row in c.execute('PRAGMA table_info("' + t.replace('"','""') + '")'):
            cols[t.casefold(),row[1].casefold()] = t + '.' + row[1]
    return c, cols, {t.casefold():t for t in tables}

def reads(db_info, sql, allowed=None):
    c, cols, tables = db_info
    physical, marker, unresolved, denied = set(), set(), set(), []
    def authorizer(action, t, name, _db, _source):
        if action not in SAFE:
            denied.append('unsupported:' + str(action))
        if action == sqlite3.SQLITE_READ:
            table = tables.get((t or '').casefold())
            col = cols.get(((t or '').casefold(), (name or '').casefold()))
            if col:
                physical.add(col)
                if allowed is not None and col not in allowed[0]:
                    denied.append(col)
            elif table and not name:
                marker.add(table)
                if allowed is not None and table not in allowed[1]:
                    denied.append(table)
            else:
                unresolved.add(str(t) + '.' + str(name))
                denied.append('unresolved')
        return sqlite3.SQLITE_DENY if denied else sqlite3.SQLITE_OK
    c.set_authorizer(authorizer)
    try:
        c.execute('EXPLAIN ' + sql).close()
    except sqlite3.Error as err:
        if not denied or allowed is None:
            raise ValueError((err, sql, denied)) from err
    else:
        verify(not denied, 'Unexpected denial during EXPLAIN')
    finally:
        c.set_authorizer(None)
    verify(not unresolved, f'Unresolved read: {unresolved}')
    return physical, marker, denied

def bootstrap_inputs(rows):
    dbs = sorted({r['db_id'] for r in rows})
    n = len(dbs)
    groups = np.array([[int(r['db_id']==d) for r in rows] for d in dbs])
    indices = np.random.default_rng(SEED).integers(0, n, size=(DRAWS,n))
    counts = groups.sum(axis=1)[indices].sum(axis=1)
    def sample(a):
        return (groups @ np.asarray(a))[indices].sum(axis=1)
    return sample, counts

def ci(rows, diff):
    sample, counts = bootstrap_inputs(rows)
    return np.quantile(100*sample(diff)/counts, [0.025,0.975]).tolist()

def stats(rows):
    n = len(rows)
    ex = sum(r['ordinary'] for r in rows)
    vu = sum(r['visible'] for r in rows)
    def nwith(k): return sum(bool(r.get(k)) for r in rows)
    return dict(n=n, ordinary=ex, visible=vu, excluded=ex-vu,
                n_hidden_column=nwith('hidden_columns'), n_hidden_table_only=nwith('hidden_table_reads'),
                n_hidden_reference=nwith('hidden_reference_columns'),
                n_hidden_nonreference=nwith('hidden_nonreference_columns'),
                ordinary_pct=100*ex/n if n else None, visible_pct=100*vu/n if n else None,
                gap_pp=100*(ex-vu)/n if n else None, excluded_pct_of_ordinary=100*(ex-vu)/ex if ex else None)

def aggregate(rows):
    all_stats = stats(rows)
    all_stats['gap_ci95_pp'] = ci(rows, [r['ordinary']-r['visible'] for r in rows])
    return {'overall':all_stats, 'reference_complete':stats([r for r in rows if not r['missing']]),
            'reference_incomplete':stats([r for r in rows if r['missing']])}

def sweep(groups, selected_k):
    base = groups[GRID[0]]
    sample, counts = bootstrap_inputs(base)
    verify(all([(r['question_id'],r['db_id']) for r in g] == [(r['question_id'],r['db_id']) for r in base]
               for g in groups.values()), 'Split A pairing mismatch')
    result = {}
    winners = {}
    adj = {}
    for metric in ('ordinary','visible'):
        values = np.array([[r[metric] for k in GRID for r in [groups[k][i]]] for i in range(len(base))])
        best = int(values.sum(axis=0).argmax())
        boot = sample(values)
        boot_best = boot.argmax(axis=1)
        winners[metric] = boot_best
        adj[metric] = best
        result[metric] = dict(best_k=GRID[best], maximizing_ks=[k for k,v in zip(GRID,values.sum(axis=0)) if v==values.sum(axis=0)[best]],
                              bootstrap_k_counts={k:int(sum(boot_best==j)) for j,k in enumerate(GRID)})
        if metric == 'ordinary':
            verify(GRID[best] == selected_k, 'Archive selection rule mismatch')
    result['bootstrap_changed_fraction'] = float(np.mean(winners['ordinary']!=winners['visible']))
    for metric in ('ordinary','visible'):
        diff = [groups[GRID[adj['visible']]][i][metric]-groups[selected_k][i][metric] for i in range(len(base))]
        result[metric].update(visible_choice_minus_ordinary_choice_pp=100*sum(diff)/len(diff),
                              descriptive_ci95_pp=ci(base,diff))
    return result

def run(args):
    package = args.package_root.resolve()
    inputs = {}
    def source(p):
        key = str(p.relative_to(package))
        if key not in inputs: inputs[key] = sha(p)
        return p
    root = package / 'experiments'
    core = root / '01_BIRD_Core_Dose_GRAST'
    llama = root / '05_Multiseed_and_Llama_Replication'
    byid = lambda r: str(r['question_id'])
    dev = index(load(source(package / 'data/bird_metadata/dev_1534_20251106.json')), byid)
    labels = index(load(source(core / 'split_and_labels.json')), byid)
    ranks = index(jsonl(source(package / 'data/frozen_inputs/grast_rankings_runA.jsonl')), byid)
    verify(set(dev)==set(labels)==set(ranks) and len(labels)==1534, 'BIRD coverage mismatch')
    split = {s: sorted([q for q in labels if labels[q]['split']==s], key=int) for s in ('A','B')}
    verify(all(len(x)==767 for x in split.values()),'Unexpected split size')
    db_hash_file = source(package / 'audit_20261112/server_database_audit_results.json')
    db_hash = {row['db_id']:row['sha256'] for row in load(db_hash_file)['bird']['databases']}
    verify(set(db_hash)=={x['db_id'] for x in dev.values()} and len(db_hash)==11,'Unexpected databases')
    k_variants = index(jsonl(source(core / 'k_candidates.jsonl')), lambda r:(byid(r),r['target']))
    verify(len(k_variants)==1534*len(GRID),'Incomplete K variants')
    summary = dict(sqlite_version=sqlite3.sqlite_version, database_sha256=db_hash, package_files_sha256=inputs,
                   bootstrap=dict(draws=DRAWS,seed=SEED,unit='database',scope='gap = ordinary minus visible, percentage points'),
                   script_sha256=sha(Path(__file__)),models={})
    rows_out = []
    with ExitStack() as stack:
        dbs = {}
        for db,digest in sorted(db_hash.items()):
            dbs[db] = connect(args.db_root, db, digest)
            stack.callback(dbs[db][0].close)
        for q, label in labels.items():
            db = label['db_id']
            verify(dev[q]['db_id']==ranks[q]['db_id']==db,f'DB mismatch {q}')
            gold, marker, _ = reads(dbs[db], dev[q]['SQL'])
            verify(gold==set(label['gold_columns']) and marker==set(label['table_only_reads']),
                   f'Reference mismatch {q}: {gold}, {marker}')
            for k in GRID:
                v = k_variants[q,k]
                shown = v['schema_columns']
                verify(v['split']==label['split'] and v['db_id']==db and v['question']==dev[q]['question']
                       and (v['evidence'] or '')==(dev[q]['evidence'] or ''),f'Input mismatch {q}')
                verify(shown==sorted(set(ranks[q]['ranked_columns'][:k]),key=lambda x:(x.lower(),x)) and
                       len(shown)==v['actual'] and len(gold&set(shown))==v['gold_hits'], f'Ranking mismatch {q}')
                lines = v['schema_text'].splitlines()
                verify(len(shown)==len(lines),f'Extra lines in {q}')
                for x,line in zip(shown,lines):
                    t,c = x.split('.',1)
                    verify(line.startswith(f'table {t}; column {c};') and dbs[db][1][t.casefold(),c.casefold()]==x,
                           f'Schema mismatch {q}')
        for model,selected in MODELS.items():
            location = llama if model.startswith('llama') else core
            verify(load(source(location / 'selected_k.json'))[model]==selected,'K changed')
            out = summary['models'][model] = {'archived_selected_k':selected}
            for s in ('B','A'):
                stage = 'k_' + s.lower()
                scores = load(source(location / f'results/{stage}_per_question.json'))[model]
                pred = index(jsonl(source(location / f'predictions/{stage}/{model}.jsonl')),
                             lambda r: (byid(r),r['family']))
                ks = GRID if s=='A' else (selected,)
                verify(set(pred)=={(q, f'k{k}') for q in split[s] for k in ks},'Predictions mismatch')
                groups = {}
                for k in ks:
                    fam = f'k{k}'
                    verify(set(scores[fam])==set(split[s]),'Scores mismatch')
                    rows = groups[k] = []
                    for q in split[s]:
                        db = labels[q]['db_id']
                        v = k_variants[q,k]
                        p = pred[q,fam]
                        ex = scores[fam][q]
                        verify(ex in (0,1) and p['model_key']==model and p['db_id']==db and p['variant_id']==v['variant_id']
                               and v['perturbation']['family']==fam, f'Prediction mismatch {model}/{k}/{q}')
                        shown = set(v['schema_columns'])
                        tables = {x.split('.',1)[0] for x in shown}
                        gold = set(labels[q]['gold_columns'])
                        missing = gold - shown
                        r = dict(model=model,split=s,question_id=q,db_id=db,k=k,shown=len(shown),
                                 missing=sorted(missing),ordinary=ex,visible=0)
                        if ex:
                            sql = single_line(p['predicted_sql'])
                            cols,markers,_ = reads(dbs[db],sql)
                            hidden = cols-shown
                            hidden_tbl = markers-tables
                            _,_,denied = reads(dbs[db],sql,(shown,tables))
                            verify(bool(denied)==bool(hidden or hidden_tbl),f'Denial mismatch {model}/{k}/{q}')
                            r.update(visible=int(not denied),hidden_columns=sorted(hidden),hidden_table_reads=sorted(hidden_tbl),
                                     hidden_reference_columns=sorted(hidden&gold),hidden_nonreference_columns=sorted(hidden-gold),
                                     access_denied=bool(denied))
                        rows.append(r)
                        rows_out.append(r)
                    print(s,model,k,stats(rows),flush=True)
                if s=='B':
                    out['B'] = aggregate(groups[selected])
                else:
                    out['A'] = {k:aggregate(v) for k,v in groups.items()}
                    out['A_selection'] = sweep(groups,selected)
    summary['records'] = len(rows_out)
    summary['checked_ordinary_correct'] = sum(x['ordinary'] for x in rows_out)
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out / 'by_item.jsonl').open('w',encoding='utf-8') as f:
        for r in rows_out:
            f.write(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
    summary['items_sha256'] = sha(args.out / 'by_item.jsonl')
    (args.out / 'summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n',encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-root',type=Path,required=True)
    parser.add_argument('--db-root',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    run(parser.parse_args())
