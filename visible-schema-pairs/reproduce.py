"""Recompute reported values from frozen item scores. No model or database access."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
CODE = ROOT / 'code'
sys.path.insert(0, str(CODE))
import appendix_checks
import compare_runs
from rebuild_policy import load, interval, RANKERS, BUDGETS

MODELS = ['qwen3_0_6b', 'qwen2_5_coder_1_5b', 'llama3_2_3b', 'qwen2_5_coder_7b']
NAMES = ['Qwen3-0.6B', 'Coder-1.5B', 'Llama-3B', 'Coder-7B']
ARMS = ['oracle', 'add5', 'hardadd5', 'drop1']

def records(name):
    with (DATA / name).open() as stream:
        if name.endswith('.csv'):
            yield from csv.DictReader(stream)
        else:
            yield from map(json.loads, stream)

def verify():
    entries = (ROOT / 'SHA256SUMS.txt').read_text().splitlines()
    for entry in entries:
        digest, path = entry.split('  ', 1)
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != digest:
            raise ValueError('Checksum mismatch: ' + path)
    print('SHA256 PASS', len(entries), 'files')
    subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(CODE),'-p','test_*.py'],check=True)

def pp(n, total):
    return f'{100*n/total:.2f}'

def pair(values):
    return f'{sum(x[0] for x in values)}/{sum(x[1] for x in values)}'

def fixed(tables):
    ids, a = load(DATA / 'scored_A.jsonl')
    held, b = load(DATA / 'scored_B.jsonl')
    assert not set(ids) & set(held)
    keys = {v['variant_id'] for v in [*a.values(), *b.values()]}
    assert len(keys) == 9204
    for row in records('fixed_cap_records.jsonl'):
        keys.remove(row['variant_id'])
    assert not keys
    for cap in BUDGETS:
        scores = {}
        for ranker in RANKERS:
            dev = [a[q,cap,ranker] for q in ids]
            test = [b[q,cap,ranker] for q in held]
            def totals(items):
                return [sum(r[k] for r in items) for k in ('ordinary_ex','visible_scope_ex')]
            ex, vs = totals(test)
            cost = f"{mean(r['schema_tokens_added'] for r in test):.2f}"
            cover = sum(r['ordinary_ex'] * r['reference_complete'] for r in test)
            added = sum(r['visible_scope_ex'] and not r['reference_complete'] for r in test)
            removed = sum(r['ordinary_ex'] and r['reference_complete'] and not r['visible_scope_ex'] for r in test)
            tables['2'].append([cap,ranker.upper(),cost,ex,cover,vs,added,removed])
            recall = pp(sum(r['visible_reference_columns'] for r in test),sum(r['reference_columns'] for r in test))
            tables['25'].append([cap,ranker.upper(),cost,recall,pp(ex,767),pp(vs,767)])
            tables['7'].append([cap,ranker.upper(),*totals(dev),ex,vs,cost])
            scores[ranker] = (ex,vs)
            if ranker == 'grast':
                continue
            gap = [x-y for x,y in zip(scores['grast'],scores[ranker])]
            changes = []
            for q,r in zip(held,test):
                g = b[q,cap,'grast']
                delta = (r['ordinary_ex']-r['visible_scope_ex'])-(g['ordinary_ex']-g['visible_scope_ex'])
                changes.append((r['db_id'],delta))
            low,high = interval(changes)
            shift = pp(gap[1]-gap[0],len(held))
            tables['5'].append([cap,ranker.upper(),pp(gap[0],767),pp(gap[1],767),f'{shift} [{low:.2f}, {high:.2f}]'])

def cases(tables):
    grouped = defaultdict(list)
    replay = {r['case']:r for r in records('multiset_results.jsonl')}
    assert len(replay)==88
    for r in records('case_taxonomy.csv'):
        group = grouped[r['category']]
        for key in r['variants'].split():
            run = replay.pop(key)
            assert str(run['question_id'])==str(r['question_id'])
            group.append(run)
    assert not replay
    examples = {r['case']:r for r in records('cases_replayed.jsonl')}
    replay = {r['case']:r for r in records('multiset_results.jsonl')}
    for q,rows,hidden in [(535,1,False),(840,6,True)]:
        key = f'q{q:04d}__bge__t128'
        r = examples[key]
        assert replay[key]['multiset_match'] and replay[key]['predicted_rows']==rows
        assert bool(r['hidden_reads'])==hidden
        if q==535:
            assert 'COUNT(*)' in r['predicted_sql'].upper()
        else:
            assert 'attribute.id' in r['hidden_reads']
        tables['3'].append([q,r['kind'],rows,r['predicted_sql'],r['reference_sql']])
    rank = defaultdict(list)
    for r in replay.values():
        if r['rank_sensitive']:
            rank[str(r['question_id'])].append(r)
    assert {q:len(v) for q,v in rank.items()}=={'666':1,'1002':1,'1029':4,'1173':3,'1527':1}
    for q,items in sorted(rank.items(),key=lambda x:int(x[0])):
        assert all(r['sequence_match'] for r in items)
        tables['12'].append([q,4 if q=='1029' else 1,len(items),sum(r['sequence_match'] for r in items)])
    names = {
        'verified_count_rewrite':'Checked count rewrite with nonnull inputs',
        'additional_schema_or_data_assumption':'Additional schema or data assumption',
        'material_predicate_or_target_change':'Material predicate, ordering or target change',
        'complete_but_extra_hidden_join':'Extra join reading a hidden key'}
    for category,name in names.items():
        group = grouped[category]
        tables['4'].append([name,len({g['question_id'] for g in group}),sum(g['set_match'] for g in group),sum(g['multiset_match'] for g in group)])

def dose(tables):
    results = defaultdict(dict)
    for r in records('dose_B_records.jsonl'):
        dataset = r['dataset']
        key = dataset,r['model'],r['arm']
        q = str(r['question_id'])
        assert q not in results[key]
        results[key][q] = r['scores']['bird' if dataset=='BIRD' else 'original']
    extra = defaultdict(dict)
    for file,arm in [('a_o_per_question.csv','oracle'),('a_r5_per_question.csv','add5'),('flash_or_local_panels_per_question.csv',None)]:
        for r in records(file):
            if arm is None and r['panel'] not in ('A_H5','A_D1'):
                continue
            key = r['model'],arm or r['family']
            q = r['question_id']
            assert q not in extra[key]
            extra[key][q] = [int(r['ordinary_ex']),int(r['visible_ex'])]
    expected = {(model,arm,q) for (model,arm),values in extra.items() for q in values}
    for r in records('dose_A_records.jsonl'):
        expected.remove((r['model'],r['arm'],r['question_id']))
    assert not expected
    for dataset in ('BIRD','Spider'):
        for m,name in zip(MODELS,NAMES):
            if dataset=='Spider' and m==MODELS[-1]:
                continue
            cells = [pair(results[dataset,m,a].values()) if results[dataset,m,a] else r'\textemdash' for a in ARMS]
            tables['15'].append([name,*cells])
    for m,name in zip(MODELS,NAMES):
        for i,first in enumerate(ARMS):
            for second in ARMS[i+1:]:
                a = results['BIRD',m,first]
                b = results['BIRD',m,second]
                assert a.keys()==b.keys()
                row = [name, ['O','R+5','H+5','D-1'][i], ['O','R+5','H+5','D-1'][ARMS.index(second)]]
                for score in (0,1):
                    ds = [a[q][score]-b[q][score] for q in a]
                    row.append(f'{ds.count(1)}/{ds.count(-1)}')
                tables['14'].append(row)
    for model,name in zip(MODELS,NAMES):
        row = [name]
        for dataset,n in [('BIRD',761),('Spider',958)]:
            values = results[dataset,model,'drop1'].values()
            if not values:
                row.append(r'\textemdash')
                continue
            assert len(values)==n
            ex,vs = (sum(x[i] for x in values) for i in range(2))
            row.append(f'{pp(ex,n)}/{pp(vs,n)} ({pp(ex-vs,n)})')
        tables['6'].append(row)
        cells = []
        gaps = []
        for arm in ARMS:
            b = results['BIRD',model,arm]
            a = extra[model,arm]
            assert len(a)==760 and len(b)==761 and not a.keys() & b.keys()
            both = [*a.values(),*b.values()]
            cells.append(pair(both))
            gaps.append(sum(x-y for x,y in both))
        tables['26'].append([name,*cells,pp(gaps[-1]-gaps[-2],1521)])

def cutoff(tables):
    grouped = defaultdict(dict)
    for r in records('by_item.jsonl'):
        k = r['model'],r['split'],r['k']
        grouped[k][str(r['question_id'])] = (r['ordinary'],r['visible'],r['db_id'])
    for r in records('extra_panels_per_question.csv'):
        if r['panel_type']=='K':
            k = r['model'],'B',int(r['family'][1:])
            grouped[k][r['question_id']] = (int(r['ordinary_ex']),int(r['visible_ex']),r['db_id'])
    expected = {(m,s,k,q) for (m,s,k),items in grouped.items() for q in items}
    for r in records('retrieval_records.jsonl'):
        expected.remove((r['model'],r['split'],int(r['arm'][1:]),r['question_id']))
    assert not expected
    cost = {(r['model'],int(r['k']),r['question_id']):int(r['incremental_schema_tokens']) for r in records('cutoff_token_cost.csv')}
    for m,name in zip(MODELS[:3],NAMES):
        choices = [8,16,24,32,48,64]
        old,new = [max(choices,key=lambda k:sum(x[i] for x in grouped[m,'A',k].values())) for i in (0,1)]
        a,b = grouped[m,'B',old],grouped[m,'B',new]
        assert a.keys()==b.keys() and len(a)==767
        tokens = mean(cost[m,new,q]-cost[m,old,q] for q in a)
        changes = [(a[q][2],b[q][1]-a[q][1]) for q in a]
        wins = sum(d>0 for db,d in changes)
        losses = sum(d<0 for db,d in changes)
        low,high = interval(changes, seed=20261206)
        tables['23'].append([name,old,pair(a.values()),new,pair(b.values())])
        for i,metric in enumerate(('EX','VS-EX')):
            diff = [(a[q][2],b[q][i]-a[q][i]) for q in a]
            lo,hi = interval(diff,seed=20261206)
            w = sum(d>0 for db,d in diff)
            l = sum(d<0 for db,d in diff)
            tables['24'].append([name,metric,w,l,pp(w-l,767),f'[{lo:.2f}, {hi:.2f}]'])
        tables['8'].append([name,f'{old} to {new}',f'{tokens:.2f}',f'{wins} / {losses}',f'{pp(wins-losses,767)} [{low:.2f}, {high:.2f}]'])

def repairs(tables):
    items = defaultdict(dict)
    for r in records('new_missing_per_question.csv'):
        items[r['model'],r['arm']][r['question_id']] = [int(r['ordinary_ex']),int(r['visible_ex'])]
    keys = {(m,a,q) for (m,a),group in items.items() for q in group}
    for r in records('repair_records.jsonl'):
        keys.remove((r['model'],r['arm'],r['question_id']))
    assert not keys
    for arm,label in [('first','First'),('retry','Unchanged retry'),('expand','Ranked expansion'),('always_patch','Targeted expansion')]:
        groups = [items[m,arm] for m in MODELS[:2]]
        assert len(groups[0])==120 and groups[0].keys()==groups[1].keys()
        tables['9'].append([label,*[pair(g.values()) for g in groups]])

def additional(tables):
    bird = list(records('flash_bird_per_question.csv'))
    spider = list(records('flash_spider_per_question.csv'))
    hard = list(records('spider_hard_per_question.csv'))
    for arm,label in zip(ARMS,['O','R+5','H+5','D-1']):
        row = [label]
        for items,x,y in [(bird,'ordinary_ex','visible_ex'),(spider,'original_ex','original_visible_ex'),(spider,'unified_ex','unified_visible_ex')]:
            values = [(int(r[x]),int(r[y])) for r in items if r['family']==arm]
            row.append(pair(values) if values else r'\textemdash')
        tables['18'].append(row)
    original = list(records('dose_B_records.jsonl'))
    for m,name in zip(MODELS[:3],NAMES):
        h = {r['question_id']:(int(r['original_ex']),int(r['original_visible'])) for r in hard if r['model']==m}
        d = {r['question_id']:r['scores']['original'] for r in original if r['model']==m and r['dataset']=='Spider' and r['arm']=='drop1'}
        assert h.keys()==d.keys() and len(h)==958
        shift = sum(d[q][0]-d[q][1]-h[q][0]+h[q][1] for q in h)
        tables['19'].append([name,pair(h.values()),pair(d.values()),pp(shift,958)])

def pinned_comparison(tables):
    """Compare the two frozen BIRD B runs on exactly the same model, arm and item."""
    manifest = json.loads((DATA / 'pinned_B_provenance.json').read_text())
    scores = DATA / 'pinned_B_per_question.csv'
    assert hashlib.sha256(scores.read_bytes()).hexdigest() == manifest['score_sha256']
    assert set(manifest['models']) == set(MODELS)
    inputs = set()
    for model, count in zip(MODELS, (1, 1, 2, 4)):
        entry = manifest['models'][model]
        inputs.add(entry['settings']['input_sha256'])
        assert len(entry['weight_files']) == count
        for digest in entry['weight_files'].values():
            assert len(digest) == 64 and bytes.fromhex(digest).hex() == digest
    assert len(inputs) == 1
    arms = {'hardadd5': 'B_H5', 'drop1': 'B_D1'}
    original = {}
    for row in records('dose_B_records.jsonl'):
        if row['dataset'] != 'BIRD' or row['arm'] not in arms:
            continue
        key = row['model'], row['arm'], row['question_id'], row['db_id']
        assert key not in original
        original[key] = row['scores']['bird']
    groups = defaultdict(dict)
    for row in records(scores.name):
        model, arm = row['model'], row['family']
        assert row['panel'] == arms[arm]
        item = row['question_id'], row['db_id']
        old = original.pop((model, arm, *item))
        new = [int(row['ordinary_ex']), int(row['visible_ex'])]
        assert 0 <= new[1] <= new[0] <= 1
        assert item not in groups[model, arm]
        groups[model, arm][item] = old, new
    assert not original and len(groups) == 8
    cohort = groups[MODELS[0], 'hardadd5'].keys()
    assert len(cohort) == 761
    for model, name in zip(MODELS, NAMES):
        pairs = [groups[model, arm] for arm in arms]
        assert all(g.keys() == cohort for g in pairs)
        cells = [name]
        gaps = [0, 0]
        changed = 0
        for sign, group in zip((-1, 1), pairs):
            for run in (0, 1):
                values = [v[run] for v in group.values()]
                cells.append(pair(values))
                gaps[run] += sign * sum(ex-vs for ex, vs in values)
            changed += sum(old != new for old, new in group.values())
        tables['27'].append([*cells, pp(gaps[0], 761), pp(gaps[1], 761), changed])
    changed = sum(row[-1] for row in tables['27'])
    print(f'PASS: {len(cohort)*len(groups):,} paired scores; {changed} changed labels.')


def check_predictions():
    total = 0
    for path in sorted(DATA.glob('*_records.jsonl')):
        keys = set()
        for row in records(path.name):
            key = row.get('dataset','BIRD'), row['model'], row['variant_id']
            assert key not in keys
            keys.add(key)
            assert isinstance(row['schema_columns'], list)
            assert 'predicted_sql' in row and (row['predicted_sql'] is None or isinstance(row['predicted_sql'], str))
        total += len(keys)
    rerun = {(r['model'], r['family'], r['question_id'], r['db_id'])
             for r in records('pinned_B_per_question.csv')}
    assert len(rerun) == 6088
    for r in records('pinned_B_predictions.jsonl'):
        rerun.remove((r['model'], r['arm'], r['question_id'], r['db_id']))
        assert 'predicted_sql' in r and isinstance(r['schema_columns'], list)
        total += 1
    assert not rerun
    print(f'PASS: {total:,} prediction and displayed-column records, including 6,088 rerun records.')


def replay_cases(root, out):
    result = out / 'replayed.jsonl'
    subprocess.run([sys.executable, '-I', str(CODE/'replay_multiset.py'),
                    '--db-root', str(root), '--cases', str(DATA/'cases_replayed.jsonl'),
                    '--db-manifest', str(DATA/'database_manifest.json'),
                    '--out', str(result), '--summary', str(out/'replay_summary.json')], check=True)
    expected = {r['case']: r for r in records('multiset_results.jsonl')}
    assert len(expected) == 88
    with result.open() as stream:
        for row in map(json.loads, stream):
            assert expected.pop(row['case']) == row
    assert not expected
    print('PASS: 88 SQLite replays match the archived set, bag and sequence records.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results')
    parser.add_argument('--db-root', type=Path, help='Optional BIRD dev_databases directory for the 88-case replay')
    args = parser.parse_args()
    out = args.output.resolve()
    if not __debug__:
        raise SystemExit('Run Python without -O or -OO to retain integrity checks.')
    verify()
    check_predictions()
    out.mkdir(parents=True,exist_ok=True)
    for file in ('rebuild_review.py','thawed_cases_check.py','rebuild_policy.py'):
        command = [sys.executable,'-I',str(CODE/file)]
        if file=='rebuild_policy.py':
            command.extend(['--output',str(out/'policy_result.json'),'--selection-output',str(out/'selection_locked_A.json')])
        subprocess.run(command,check=True)
    for file in ('policy_result.json','selection_locked_A.json'):
        assert json.loads((out/file).read_text())==json.loads((DATA/file).read_text())
    tables = defaultdict(list)
    for task in (fixed,cases,dose,cutoff,repairs,additional):
        task(tables)
    pinned_comparison(tables)
    compare_runs.run(DATA,out,tables)
    appendix_checks.run(tables, records, MODELS, NAMES, pair, pp)
    expected = json.loads((DATA/'reference_values.json').read_text())
    for number in ('3','12'):
        with (out/f'table_{number}_evidence.csv').open('w',newline='') as f:
            csv.writer(f).writerows(tables[number])
        print(f'Table {number} evidence PASS {len(tables[number])} rows')
    for number,ref in expected.items():
        values = [[str(x) for x in row] for row in tables[number]]
        with (out/f'table_{number}.csv').open('w',newline='') as f:
            csv.writer(f).writerows(values)
        if values!=ref:
            raise ValueError(f'Table {number} mismatch: {values} vs {ref}')
        print(f'Table {number} PASS {len(values)} rows')
    print(f'PASS: {len(expected)} tables from frozen outcomes.')
    if args.db_root is not None:
        replay_cases(args.db_root, out)

if __name__=='__main__':
    main()
