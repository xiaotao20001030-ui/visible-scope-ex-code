"""Reconstruct Qwen3-14B predictions and validate their scope evidence offline."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'code'))
from visible_scope import Audit, NONCODE, fold, open_snapshot

SOURCES = ('retrieval_records', 'dose_B_records', 'additional_records',
           'fixed_cap_records', 'api_b_predictions')
KEY = ('dataset', 'split', 'question_id', 'arm')
EXPECTED = '7ef57940c55f4156ce433bdb4472bcf3dbfb2255fbe05dc45ad91a48c66a9290'


def read_jsonl(path):
    with path.open(encoding='utf-8') as f:
        yield from map(json.loads, f)


def key(r):
    return tuple(r[k] for k in KEY)


def index(records):
    result = {}
    for r in records:
        k = key(r)
        assert k not in result
        result[k] = r
    return result


def sources():
    public = {}
    panels = {}
    inventory = defaultdict(set)
    for name in SOURCES:
        for line, r in enumerate(read_jsonl(ROOT / 'data' / (name + '.jsonl')), 1):
            ds = r.get('dataset', 'BIRD')
            q = str(int(r['variant_id'].split('__')[0][1:]))
            if 'question_id' in r:
                assert str(r['question_id']) == q
            public[name, line] = (ds, q, r['predicted_sql'])
            if name == 'api_b_predictions':
                continue
            db = r['db_id']
            inventory[db].update(map(fold, r['schema_columns']))
            arm = r['arm']
            split = r['split']
            if name == 'retrieval_records':
                take = r['model'] == 'qwen3_0_6b' or (split, arm) == ('B', 'k24')
            else:
                take = (name in ('dose_B_records', 'additional_records')
                        and r['model'] == 'qwen3_0_6b'
                        and arm in ('hardadd5', 'bmhard5', 'drop1'))
            if take:
                k = ds, split, q, arm
                item = db, r['schema_columns']
                assert panels.setdefault(k, item) == item
    return public, panels, inventory


def literals(sql):
    return [m.group()[1:-1] for m in NONCODE.finditer(sql) if m.group()[0] in "'\""]


def recover(row, public):
    def source(name, line):
        assert name in SOURCES and type(line) is int and line >= 1
        ds, q, sql = public[name, line]
        assert (ds, q) == (row['dataset'], row['question_id'])
        return sql

    fields = row.keys() - set(KEY)
    if fields == {'prediction_ref'}:
        return source(*row['prediction_ref'])
    if fields == {'predicted_sql'}:
        return row['predicted_sql']
    assert fields == {'sql_template', 'literal_refs'}
    query = row['sql_template']
    assert 0 < len(row['literal_refs']) == query.count('{{literal}}')
    for name, line, i, trim in row['literal_refs']:
        assert type(i) is int and i >= 0 and type(trim) is bool
        value = literals(source(name, line))[i]
        if trim:
            value = value.strip('%')
        assert '{{literal}}' not in value
        query = query.replace('{{literal}}', value, 1)
    return query


def status(trace, columns, tables, inventory):
    if not trace:
        return 'not_audited'
    assert set(trace) == {'reads', 'table_only', 'unresolved', 'status'}
    assert trace['status'] in ('ok', 'unsupported')
    reads = [fold(t + '.' + c) for t, c in trace['reads']]
    assert set(reads) <= inventory
    known = {c.partition('.')[0] for c in inventory}
    assert set(map(fold, trace['table_only'])) <= known
    for t, c in trace['unresolved']:
        assert fold(t) in known and c == 'ROWID'
    if trace['status'] != 'ok':
        return trace['status']
    if trace['unresolved']:
        return 'unresolved'
    if set(reads) - set(map(fold, columns)):
        return 'hidden_column'
    if set(map(fold, trace['table_only'])) - set(map(fold, tables)):
        return 'hidden_table'
    return 'ok'


def audit_again(root, connections, ds, db, sql, trace):
    assert re.fullmatch(r'[a-zA-Z0-9_]+', db)
    if (ds, db) not in connections:
        connections[ds, db] = Audit(open_snapshot(root / ds / db / (db + '.sqlite')))
    _, observed = connections[ds, db].run(sql, explain=True)
    for field, expected in trace.items():
        actual = json.loads(json.dumps(observed[field]))
        if isinstance(expected, list):
            assert sorted(expected) == sorted(actual), (db, field)
        else:
            assert actual == expected, (db, field)


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Write expanded JSONL to a new local file.')
    parser.add_argument('--db-root', type=Path, help='Optionally recompile audited queries on trusted snapshots.')
    args = parser.parse_args()
    public, panels, inventory = sources()
    predictions = index(read_jsonl(HERE / 'predictions.jsonl'))
    events = index(read_jsonl(HERE / 'read_events.jsonl'))
    with (HERE / 'qwen14_scores.csv').open(encoding='utf-8', newline='') as f:
        scores = index(csv.DictReader(f))
    assert scores.keys() == predictions.keys() and len(scores) == 8807
    assert events.keys() <= scores.keys()
    connections = {}
    counts, totals = Counter(), Counter()
    digest = sha256()
    records = []
    for k, row in sorted(predictions.items()):
        ds, split, q, arm = k
        db, columns = panels[k]
        score = scores[k]
        sql = recover(row, public)
        assert isinstance(sql, str) and re.match(r'^(SELECT|WITH)\b', sql, re.I)
        info = events.get(k, {})
        assert not (info.keys() - set(KEY) - {'table_declarations', 'trace'})
        extra = info.get('table_declarations', [])
        assert set(map(fold, extra)) <= {c.partition('.')[0] for c in inventory[db]}
        tables = sorted(set(extra) | {col.partition('.')[0] for col in columns})
        trace = info.get('trace')
        audit = status(trace, columns, tables, inventory[db])
        assert audit == score['status'], k
        assert bool(trace) == (split == 'B' and '1' in (score['ex'], score['set_ex']))
        counts[audit] += 1
        if trace and args.db_root:
            audit_again(args.db_root, connections, ds, db, sql, trace)
        entry = dict(zip(KEY, k))
        entry.update(db_id=db, schema_columns=columns, visible_tables=tables,
                     predicted_sql=sql, ai_generated=True, status=audit, trace=trace,
                     length_limit=int(score['length_limit']))
        for prefix in (['', 'set_'] if ds == 'Spider' else ['']):
            ex = int(score[prefix + 'ex'])
            entry[prefix + 'ex'] = ex
            totals[k[:2] + (arm, prefix, 'ex')] += ex
            if split == 'B':
                vs = int(ex and audit == 'ok')
                entry[prefix + 'vs'] = vs
                archived = int(score[prefix + 'archived_vs'])
                entry[prefix + 'archived_vs'] = archived
                assert archived == vs or (prefix and audit == 'unresolved' and archived == 1)
                totals[k[:2] + (arm, prefix, 'vs')] += vs
        digest.update((json.dumps(entry, sort_keys=True, ensure_ascii=False,
                                  separators=(',', ':')) + '\n').encode())
        records.append(entry)
    assert digest.hexdigest() == EXPECTED, digest.hexdigest()
    assert len(records) - counts['not_audited'] == 2122
    assert [totals['BIRD', 'A', 'k' + str(i), '', 'ex']
            for i in (8, 16, 24, 32, 48, 64)] == [301, 328, 344, 336, 338, 341]
    for ds, arm, prefix, ex, vs in [
        ('BIRD', 'k24', '', 344, 327), ('BIRD', 'hardadd5', '', 388, 388),
        ('BIRD', 'drop1', '', 288, 43), ('Spider', 'bmhard5', '', 429, 429),
        ('Spider', 'drop1', '', 248, 17), ('Spider', 'bmhard5', 'set_', 685, 682),
        ('Spider', 'drop1', 'set_', 394, 42)
    ]:
        assert [totals[ds, 'B', arm, prefix, field] for field in ('ex', 'vs')] == [ex, vs]
    if args.output:
        with args.output.open('x', encoding='utf-8', newline='\n') as f:
            for entry in records:
                print(json.dumps(entry, ensure_ascii=False, separators=(',', ':')), file=f)
    print('PASS: 8,807 reconstructed predictions and ordered displays, 2,122 traces, Tables 18/23 counts')
    print('Canonical records SHA-256:', digest.hexdigest())
    if args.db_root:
        print('SQLite EXPLAIN replay passed on', len(connections), 'databases.')


if __name__ == '__main__':
    main()

