"""Recompute the Qwen3-14B retrieval check and controlled contrasts on CPU."""
import csv
import json
from collections import Counter, defaultdict
from appendix_checks import boot
from rebuild_policy import interval


def run(tables, records, out, data):
    keys = defaultdict(dict)
    panels = defaultdict(dict)
    for r in records('retrieval_records.jsonl'):
        if r['model'] == 'qwen3_0_6b' or (r['split'], r['arm']) == ('B', 'k24'):
            keys['BIRD', r['split'], r['arm']][r['db_id'], str(r['question_id'])] = r['schema_columns']
    for filename in ('dose_B_records.jsonl', 'additional_records.jsonl'):
        for r in records(filename):
            if r['model'] == 'qwen3_0_6b' and r['arm'] in ('hardadd5', 'bmhard5', 'drop1'):
                keys[r['dataset'], 'B', r['arm']][r['db_id'], str(r['question_id'])] = r['schema_columns']
    changes = Counter()
    databases = {}
    for (ds, split, arm), group in keys.items():
        for db, q in group:
            assert databases.setdefault((ds, q), db) == db
    for r in records('qwen14_scores.csv'):
        ds, split, arm, q = r['dataset'], r['split'], r['arm'], r['question_id']
        key = ds, split, arm
        item = databases[ds, q], q
        r["db_id"] = item[0]
        assert item not in panels[key] and item in keys[key]
        assert r['status'] in ('not_audited', 'ok', 'hidden_column', 'unresolved', 'unsupported')
        r['variant_id'] = f'q{int(q):04d}__{arm}'
        r['ex'] = int(r['ex'])
        if split == 'B':
            for prefix in (['', 'set_'] if ds == 'Spider' else ['']):
                ex = int(r[prefix+'ex'])
                archived = int(r[prefix+'archived_vs'])
                assert 0 <= archived <= ex <= 1
                strict = int(ex and r['status'] == 'ok')
                if strict != archived:
                    changes[ds, arm, prefix, r['status']] += 1
                r[prefix+'vs'] = strict
                r[prefix+'ex'] = ex
            assert (r['status'] != 'not_audited') == bool(r['ex'] or r.get('set_ex'))
        panels[key][item] = r
    assert changes == Counter({('Spider', 'drop1', 'set_', 'unresolved'): 2})
    grid = (8, 16, 24, 32, 48, 64)
    a = {k: panels['BIRD', 'A', 'k'+str(k)] for k in grid}
    assert all(len(g) == 767 and g.keys() == a[8].keys() for g in a.values())
    totals = {k: sum(r['ex'] for r in a[k].values()) for k in grid}
    selected = max(grid, key=lambda k: (totals[k], -k))
    b = panels['BIRD', 'B', 'k'+str(selected)]
    assert len(b) == 767 and not {i[1] for i in a[8]}.intersection(i[1] for i in b)
    assert len(panels) == 11 and sum(map(len, panels.values())) == 8807
    ex = sum(r['ex'] for r in b.values())
    vs = sum(r['vs'] for r in b.values())
    excluded = [r for r in b.values() if r['ex'] and not r['vs']]
    assert all(r['status'] == 'hidden_column' for r in excluded)
    gap_ci = interval([(db, r['ex']-r['vs']) for (db, _), r in b.items()], seed=20261206)
    summary = dict(selected_k=selected, ordinary=ex, scoped=vs, exclusions=len(excluded),
                   databases_with_exclusions=len({r['db_id'] for r in excluded}),
                   gap_pp=round(100*(ex-vs)/len(b), 2), gap_95ci_pp=gap_ci,
                   excluded_share_of_success_pct=round(100*(ex-vs)/ex, 2))
    (out/'qwen14_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    tables['23'].append(['Qwen3-14B', selected, f'{ex}/{vs}', '-', '-'])
    with (out/'qwen14_grast.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['split', 'K', 'n', 'EX', 'VS_EX', 'EX_pct', 'VS_EX_pct', 'selected_by_EX'])
        for k in grid:
            w.writerow(['A', k, 767, totals[k], '', f'{100*totals[k]/767:.2f}', '', int(k == selected)])
        w.writerow(['B', selected, 767, ex, vs, f'{100*ex/767:.2f}', f'{100*vs/767:.2f}', 1])
    with (out/'qwen14_scope.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['dataset','variant_id','status','EX','archived_VS','strict_VS','set_EX','set_archived_VS','set_strict_VS'])
        for (_, split, _), group in panels.items():
            if split == 'B':
                for r in group.values():
                    w.writerow([r['dataset'], r['variant_id'], r['status'], r['ex'], r['archived_vs'],
                                r['vs'], r.get('set_ex'), r.get('set_archived_vs'), r.get('set_vs')])
    for ds, arm, label, prefix, n in [('BIRD', 'hardadd5', 'BIRD', '', 761),
                                       ('Spider', 'bmhard5', 'Spider orig.', '', 958),
                                       ('Spider', 'bmhard5', 'Spider set', 'set_', 958)]:
        plus, drop = panels[ds, 'B', arm], panels[ds, 'B', 'drop1']
        assert plus.keys() == drop.keys() and len(plus) == n
        if ds == 'BIRD':
            assert plus.keys() <= b.keys()
        def counts(group):
            return '/'.join(str(sum(r[prefix+metric] for r in group.values())) for metric in ('ex', 'vs'))
        def loss(r):
            return r[prefix+'ex'] - r[prefix+'vs']
        diffs = defaultdict(list)
        for key in sorted(plus):
            diffs[key[0]].append(loss(drop[key]) - loss(plus[key]))
        widen = 100 * sum(map(sum, diffs.values())) / n
        tables['18'].append(['14B', label, counts(plus), counts(drop), f'{widen:.2f}', boot(ds, diffs)])
    print(f'14B PASS: A={totals}, B at K={selected}: {ex}/{vs} of 767, {len(excluded)} hidden reads')
