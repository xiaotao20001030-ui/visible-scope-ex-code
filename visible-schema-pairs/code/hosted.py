"""Table 18. Compare the two hosted generators on matched schema interventions."""
import csv
import gzip
import hashlib
from visible_scope import fold
import json
from collections import Counter, defaultdict

from appendix_checks import boot

PANELS = (
    ('BIRD', 'BIRD', 'hardadd5', 'ordinary_ex', 'visible_ex', 761),
    ('Spider orig.', 'Spider', 'add5', 'original_ex', 'original_visible_ex', 958),
    ('Spider set', 'Spider', 'add5', 'unified_ex', 'unified_visible_ex', 958),
)
FLAGS = {
    'empty_sql', 'output_token_limit', 'set_execution_error', 'set_denied', 'set_timeout',
    'original_denied', 'original_timeout', 'original_evaluator_exception',
    'original_parse_failed', 'set_match_with_original_parse_failure',
}


def pair_of_scores(row, ordinary, scoped):
    x, y = int(row[ordinary]), int(row[scoped])
    if not 0 <= y <= x <= 1:
        raise ValueError('Invalid hosted success flags')
    return x, y


def strict_labels(data, linked, panels, output):
    """Apply the released auditor's decision to recorded SQLite compilation events."""
    traces = {}
    with gzip.open(data / 'hosted_reads.jsonl.gz', 'rt', encoding='utf8') as f:
        for r in map(json.loads, f):
            key = r['model'], r['dataset'], r['variant_id']
            if key in traces:
                raise ValueError('Duplicate callback record')
            traces[key] = r
    counts = Counter()
    changes = Counter()
    with (output / 'hosted_scope.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['model', 'dataset', 'variant_id', 'scorer', 'EX', 'archived_VS',
                         'strict_VS', 'status', 'hidden_columns', 'hidden_tables'])
        for model, rows in panels.items():
            for k, row in sorted(rows.items()):
                ds, _, _, arm = k
                if arm not in ('drop1', 'hardadd5' if ds == 'BIRD' else 'add5'):
                    continue
                src = linked[k]
                checks = [(label, ex, vs) for label, dataset, _, ex, vs, _ in PANELS if ds == dataset]
                matched = any(int(row[ex]) for _, ex, _ in checks)
                trace = traces.pop((model, ds, src['variant_id']), None)
                if matched != bool(trace):
                    raise ValueError('Missing or extra callback record')
                status = 'not_audited'
                hidden, extra = [], []
                if trace:
                    cols = {fold(c) for c in src['schema_columns']
                            if fold(c) not in ('sqlite_sequence.name', 'sqlite_sequence.seq')}
                    shown = {c.partition('.')[0] for c in cols} | {fold(t) for t in trace['visible_tables']}
                    hidden = [[t, c] for t, c in trace['reads'] if fold(t+'.'+c) not in cols]
                    extra = [t for t in trace['table_only'] if fold(t) not in shown]
                    status = trace['audit_status']
                    if status == 'ok':
                        if trace['unresolved']:
                            status = 'unresolved'
                        elif hidden:
                            status = 'hidden_column'
                        elif extra:
                            status = 'hidden_table'
                    elif status != 'unsupported':
                        raise ValueError('Unrecognized audit status')
                counts[status] += 1
                changed = False
                for label, ex, vs in checks:
                    ordinary, old = pair_of_scores(row, ex, vs)
                    strict = ordinary * int(status == 'ok')
                    changed |= old != strict
                    writer.writerow([model, ds, src['variant_id'], label, ordinary, old, strict,
                                     status, json.dumps(hidden), json.dumps(extra)])
                    row[vs] = str(strict)
                if changed:
                    changes[status] += 1
    if traces or counts != Counter(not_audited=2748, ok=2533, hidden_column=1568,
                                   unresolved=19, unsupported=8):
        raise ValueError('Hosted audit status mismatch')
    if changes != Counter(unresolved=19, unsupported=3):
        raise ValueError('Hosted comparison changed')
    print('Hosted PASS: 6,876 paired-arm records, 4,128 traces, 22 scope changes')


def run(tables, records, output, data):
    # A variant ID alone can occur in both datasets. Check the split, arm,
    # database, question and ordered column list before comparing scores.
    linked = {}
    for r in records('additional_records.jsonl'):
        if r['model'] != 'deepseek-flash':
            continue
        k = (r['dataset'], r['db_id'], str(r['question_id']), r['arm'])
        if k in linked or r['split'] != 'B':
            raise ValueError('Duplicate or out-of-split schema')
        linked[k] = r

    flash, other = {}, {}
    for name in ['flash_bird_per_question.csv', 'flash_spider_per_question.csv']:
        for r in records(name):
            k = (r['dataset'], r['db_id'], r['question_id'], r['family'])
            if k in flash or k not in linked:
                raise ValueError('Unmatched Flash record')
            flash[k] = r
    if flash.keys() != linked.keys():
        raise ValueError('Incomplete Flash score file')

    predictions = {}
    for row in records('api_b_predictions.jsonl'):
        key = row['dataset'], row['variant_id']
        if key in predictions or row.get('ai_generated') is not True:
            raise ValueError('Invalid API-B prediction key or provenance')
        predictions[key] = hashlib.sha256(row['predicted_sql'].encode('utf-8')).hexdigest()
    diag = defaultdict(Counter)
    for r in records('api_b_scores.csv'):
        k = (r['dataset'], r['db_id'], r['question_id'], r['family'])
        src = linked.get(k)
        if k in other or not src or src['variant_id'] != r['variant_id']:
            raise ValueError('Repeated or unmatched API-B variant')
        columns = json.dumps(src['schema_columns'], ensure_ascii=False, separators=(',', ':'))
        if hashlib.sha256(columns.encode()).hexdigest() != r['columns_sha256']:
            raise ValueError('Displayed column list mismatch')
        if predictions.pop((r['dataset'], r['variant_id']), None) != r['prediction_sha256']:
            raise ValueError('Missing or altered API-B prediction')
        events = r['events'].split('|') if r['events'] else []
        if set(events) - FLAGS or len(set(events)) != len(events):
            raise ValueError('Invalid event flags')
        diag[k[0], k[3]].update(events)
        other[k] = r
    expected = {k for k in flash if k[3] in ('drop1', 'hardadd5' if k[0] == 'BIRD' else 'add5')}
    if predictions or other.keys() != expected or len(other) != 3438:
        raise ValueError('Missing or extra API-B prediction')
    print('API-B PASS: 3,438 unique prediction strings match the prior SHA-256 values')

    with (output / 'hosted_events.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['dataset', 'arm', 'event', 'predictions'])
        for (ds, arm), counts in sorted(diag.items()):
            for event, n in sorted(counts.items()):
                w.writerow([ds, arm, event, n])

    strict_labels(data, linked, {'Flash': flash, 'API-B': other}, output)
    with (output / 'hosted_gaps.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['model', 'panel', 'questions', 'addition', 'EX_gap_pp', 'VS_EX_gap_pp',
                    'exclusions_add', 'exclusions_drop', 'widening_pp', 'database_CI95_pp'])
        for label, ds, arm, ex, vs, n in PANELS:
            for model, scores in [('Flash', flash), ('API-B', other)]:
                def group(a):
                    return {(db, q): pair_of_scores(r, ex, vs)
                            for (d, db, q, cond), r in scores.items() if d == ds and cond == a}
                plus, drop = group(arm), group('drop1')
                if plus.keys() != drop.keys() or len(plus) != n:
                    raise ValueError('Unpaired hosted conditions')
                diffs = defaultdict(list)
                for db, q in sorted(plus):
                    x, y = plus[db, q]
                    u, v = drop[db, q]
                    diffs[db].append((u-v) - (x-y))
                a, b = map(sum, zip(*plus.values()))
                c, d = map(sum, zip(*drop.values()))
                # Compute from integer counts. Subtracting rounded gaps can shift 0.01 pp.
                widening = f'{100*((c-d)-(a-b))/n:.2f}'
                ci = boot(ds, diffs)
                tables['18'].append([model, label, f'{a}/{b}', f'{c}/{d}', widening, ci])
                w.writerow([model, label, n, arm, f'{100*(a-c)/n:.2f}', f'{100*(b-d)/n:.2f}',
                            a-b, c-d, widening, ci])
