"""Reconstruct the matched swap panel, verifying ordinary successes on frozen databases."""
import argparse
from contextlib import ExitStack, closing
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from visible_scope import Audit, open_snapshot

ARMS = ('base', 'random_swap', 'hard_swap')
HERE = Path(__file__).resolve().parent


def require(test, message):
    if not test:
        raise ValueError(message)


def load(path):
    with path.open(encoding="utf8") as stream:
        return json.load(stream)


def digest(path):
    h = sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def singleline(query):
    return query.translate(str.maketrans("\n\r\t", "   "))


def extract(package, dbs, stack):
    experiments = package / 'experiments'
    archive = experiments / '08_Fixed_Budget_Swap' / 'results'
    appendix = load(experiments / '09_Visible_Scope_Appendix/results/summary.json')['fixed_grast_swap']
    protocol = load(archive / 'protocol.json')
    ids = set(map(str, protocol['primary_ids']))
    require(len(ids) == 548, 'Unexpected matched panel')
    dev = {str(d['question_id']): d for d in load(package/'data/bird_metadata/dev_1534_20251106.json')}
    audits = {}
    for name, checksum in protocol['databases_sha256'].items():
        db = dbs / name / (name + '.sqlite')
        require(digest(db) == checksum, 'Database hash mismatch for ' + name)
        audits[name] = Audit(stack.enter_context(closing(open_snapshot(db))))
    print('Verified database hashes', len(audits), 'SQLite',sqlite3.sqlite_version, flush=True)
    data = []
    for model, k in protocol['frozen_K'].items():
        variants = load(archive / f'variants_{model}.json')
        predictions = {}
        for path in (experiments/'01_BIRD_Core_Dose_GRAST/predictions/k_b'/f'{model}.jsonl',
                     archive / f'predictions_{model}.jsonl'):
            with path.open(encoding='utf8') as stream:
                for rec in map(json.loads, stream):
                    predictions[rec['variant_id']] = rec['predicted_sql']
        official = archive / f'official_{model}/official/fixed_budget_swap' / model
        labels = {arm: {s['sql_idx']:s['res'] for s in load(official/arm/'scores.json')} for arm in ARMS}
        checked = []
        for i, row in enumerate(load(archive / f'per_question_{model}.json')):
            q = str(row['question_id'])
            require(q == str(protocol['all_ids'][i]) and row['primary'] == (q in ids), 'Order mismatch')
            if q not in ids:
                continue
            name = row['db_id']
            require(dev[q]['db_id'] == name, 'Source DB mismatch')
            entry = dict(model=model,question_id=q,db_id=name,k=k)
            variant = variants[q]
            base = variant['arms']['base']['schema_columns']
            tokens = []
            for arm in ARMS:
                scored = row['arms'][arm]
                v = variant['arms'][arm]
                tag = f'{model}-{q}-{arm}'
                cols = v['schema_columns']
                require(v['db_id']==name and len(set(cols))==len(cols)==k, 'Wrong K or DB ' + tag)
                if arm != 'base':
                    expected = base.copy()
                    expected[variant['slot']] = variant['added'][arm]
                    require(expected == cols and base[variant['slot']]==variant['removed'], 'Slot mismatch ' + tag)
                tokens.append(v['input_tokens'])
                ex, vs = labels[arm][i],scored['visible_ex']
                require(ex==scored['ex'] and vs <= ex, 'Label mismatch ' + tag)
                if ex:
                    audit = audits[name].score(dict(id=tag, visible_columns=cols,
                                     predicted_sql=singleline(predictions[v['variant_id']]),
                                     reference_sql=singleline(dev[q]['SQL'])))
                    require(audit['ordinary_ex'] == ex and audit['visible_scope_ex'] == vs
                            and audit['agreement'] and audit['replay']['status'] == ('ok' if vs else 'denied'),
                            f'Label or replay mismatch {tag} {audit}')
                entry[arm+'_tokens'] = v['input_tokens']
                entry[arm+'_ex'] = ex
                entry[arm+'_visible_ex'] = vs
            require(max(tokens)-min(tokens) <= protocol['maximum_pairwise_token_gap_primary'], 'Budget mismatch ' + q)
            checked.append(entry)
        require(len(checked)==len(ids) and {r['question_id'] for r in checked}==ids, 'Panel mismatch')
        for metric in ['ex','visible_ex']:
            totals = {a:sum(r[a+'_'+metric] for r in checked) for a in ARMS}
            require(totals==appendix[model][metric]['correct'], 'Appendix mismatch')
            print(model, metric, totals, flush=True)
        data.extend(checked)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package-root', type=Path, required=True)
    p.add_argument('--db-root', type=Path, required=True)
    p.add_argument('--out', type=Path, default=HERE/'scores.csv')
    args = p.parse_args()
    with ExitStack() as stack:
        rows = extract(args.package_root, args.db_root, stack)
    with args.out.open('w',encoding='utf8',newline='') as stream:
        dst = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        dst.writeheader()
        dst.writerows(rows)


if __name__ == '__main__':
    main()
