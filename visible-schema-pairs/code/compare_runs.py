"""Compare repeated predictions against the historical score of the same experimental item."""
from pathlib import Path
import csv, json, collections, hashlib
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/'data'
MODELS = ('qwen3_0_6b','qwen2_5_coder_1_5b','llama3_2_3b','qwen2_5_coder_7b')
LABELS = ('Qwen3-0.6B','Coder-1.5B','Llama-3B','Coder-7B')

def read(data, name):
    with (data/name).open() as f:
        yield from (csv.DictReader(f) if name.endswith('.csv') else map(json.loads,f))

def key(row):
    return row['model'],row.get('dataset','BIRD'),row['panel'],row['variant_id'],str(row['question_id']),row['db_id']

def original(data):
    scores={}
    def add(model,group,q,arm,ex,vs):
        k=(model,group,str(q),arm)
        assert k not in scores,k
        scores[k]=int(ex),int(vs)
    for file,arm in [('a_o_per_question.csv','oracle'),('a_r5_per_question.csv','add5')]:
        for r in read(data,file):
            add(r['model'],'dose_A',r['question_id'],arm,r['ordinary_ex'],r['visible_ex'])
    for r in read(data,'flash_or_local_panels_per_question.csv'):
        explicit=r['panel']=='explicit'
        add(r['model'],'additional' if explicit else 'dose_A',r['question_id'],'explicit' if explicit else r['family'],r['ordinary_ex'],r['visible_ex'])
    for r in read(data,'spider_hard_per_question.csv'):
        add(r['model'],'additional',r['question_id'],'bmhard5',r['original_ex'],r['original_visible'])
    for r in read(data,'extra_panels_per_question.csv'):
        add(r['model'],'retrieval' if r['panel_type']=='K' else 'additional',r['question_id'],r['family'],r['ordinary_ex'],r['visible_ex'])
    for r in read(data,'evidence_per_question.csv'):
        add(MODELS[-1],'additional',r['question_id'],r['variant_id'],r['ordinary'],r['visible'])
    for r in read(data,'by_item.jsonl'):
        add(r['model'],'retrieval',r['question_id'],'k'+str(r['k']),r['ordinary'],r['visible'])
    for r in read(data,'new_missing_per_question.csv'):
        add(r['model'],'repair',r['question_id'],r['arm'],r['ordinary_ex'],r['visible_ex'])
    for r in read(data,'dose_extra_scores.csv'):
        for arm in ('add10','add20','add50'):
            if r[arm+'_ordinary']!='':
                add(r['model'],'dose_extra',r['question_id'],arm,r[arm+'_ordinary'],r[arm+'_visible'])
    records={}
    for p in sorted(data.glob('*_records.jsonl')):
        group=p.name.split('_records')[0]
        for r in read(data,p.name):
            if r['model'] not in MODELS or group=='fixed_cap':continue
            ds=r.get('dataset','BIRD')
            if group=='dose_B' and ds=='BIRD' and r['arm'] in ('drop1','hardadd5'):continue
            k=key(dict(r,panel=group))
            assert k not in records
            arm=r['variant_id'] if r['arm']=='bm25ev' else r['variant_id'].split('__')[-1] if r['arm']=='swap' else r['arm']
            label=tuple(r['scores']['bird' if ds=='BIRD' else 'original']) if group=='dose_B' else scores.pop((r['model'],group,str(r['question_id']),arm))
            assert 0<=label[1]<=label[0]<=1
            records[k]=(r['arm'],r['split'],label)
    assert len(records)==70674 and not scores
    return records

def compare(data, repeats):
    old=original(data)
    grouped=collections.defaultdict(list)
    for r in repeats:
        model,ds,group,vid,q,db=key(r)
        arm,split,base=old.pop(key(r))
        assert (arm,split)==(r['arm'],r['split'])
        now=r['ordinary_ex'],r['visible_scope_ex']
        assert 0<=now[1]<=now[0]<=1
        condition=vid.split('__')[-1] if arm in ('swap','bm25ev') else arm
        grouped[model,ds,group,split,condition].append((base,now))
    assert not old
    def counts(values):
        return [len(values),sum(pair[0][0] for pair in values),sum(pair[0][1] for pair in values),sum(pair[1][0] for pair in values),sum(pair[1][1] for pair in values),sum(a!=b for a,b in values)]
    details=[[*k,*counts(v)] for k,v in sorted(grouped.items())]
    summary=[]
    for m,label in zip(MODELS,LABELS):
        totals=counts([pair for k,v in grouped.items() if k[0]==m for pair in v])
        n,ex,vs,new_ex,new_vs,changed=totals
        summary.append([label,n,f'{ex}/{vs}',f'{new_ex}/{new_vs}',changed])
    return summary,details

def compare_decisions(data, out, rows):
    """Keep cutoff selection on A and evaluate B only for available cutoffs."""
    first = {(r['model'], r['question_id']): r['predicted_sql']
             for r in read(data, 'repair_records.jsonl') if r['arm'] == 'first'}
    changed = collections.Counter()
    cutoffs = collections.defaultdict(dict)
    for r in rows:
        m, q = r['model'], r['question_id']
        if r['panel'] == 'repair' and r['arm'] == 'first':
            changed[m] += int(first.pop((m, q)) != r['predicted_sql'])
        if r['panel'] == 'retrieval':
            group = cutoffs[m, r['split'], int(r['arm'][1:])]
            assert q not in group
            group[q] = r['ordinary_ex'], r['visible_scope_ex']
    assert not first
    with (out/'rerun_decisions.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['model', 'A_EX_K', 'A_VS_EX_K', 'B_available_K',
                         'B_scoped_wins', 'B_scoped_losses', 'changed_first_SQL'])
        for m in MODELS[:3]:
            choices = [8, 16, 24, 32, 48, 64]
            assert all(len(cutoffs[m, 'A', k]) == 767 for k in choices)
            picks = [max(choices, key=lambda k: sum(v[i] for v in cutoffs[m, 'A', k].values()))
                     for i in (0, 1)]
            available = [k for k in choices if (m, 'B', k) in cutoffs]
            wins = losses = 'NA'
            if set(picks) <= set(available):
                a, b = (cutoffs[m, 'B', k] for k in picks)
                assert len(a) == 767 and a.keys() == b.keys()
                wins = sum(b[q][1] > a[q][1] for q in a)
                losses = sum(b[q][1] < a[q][1] for q in a)
            writer.writerow([m, *picks, '/'.join(map(str, available)), wins, losses,
                             changed.get(m, 'NA')])

def run(data,out,tables):
    manifest=json.loads((data/'extended_provenance.json').read_text())
    path=data/'extended_scores.jsonl'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==manifest['scores_sha256']
    pinned=json.loads((data/'pinned_B_provenance.json').read_text())['models']
    assert len(manifest['runs'])==8
    for m in MODELS:
        runs=[r for r in manifest['runs'] if r['model']==m]
        assert {r['shard'] for r in runs}=={0,1}
        for run in runs:
            assert run['weight_files']==pinned[m]['weight_files']
    summary,details=compare(data,read(data,path.name))
    compare_decisions(data, out, read(data, path.name))
    tables['28']=summary
    with (out/'extended_comparison.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['model','dataset','panel','split','arm','n','original_EX','original_VS_EX','rerun_EX','rerun_VS_EX','changed'])
        w.writerows(details)
    print('PASS: 70,674 matched historical and repeated evaluation records.')

if __name__=='__main__':
    import sys
    print(len(original(Path(sys.argv[1]))))
