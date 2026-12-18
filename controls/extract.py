"""Extract aligned binary labels from the archive. This does not run any model or SQL."""
import csv
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
out = Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent
out.mkdir(exist_ok=True)
exp = root/'experiments'
core = exp/'01_BIRD_Core_Dose_GRAST'
e3 = exp/'04_E3_Unified_Rerun'
order = exp/'05_Multiseed_and_Llama_Replication/results'
fresh = exp/'07_Targeted_Repair_Followup/fresh_holdout_20261124/unified_recheck'
spider = core/'spider_replication_20261106'
models = ('qwen3_0_6b','qwen2_5_coder_1_5b')


def load(f):
    return json.loads(f.read_text(encoding='utf8'))


def lines(f):
    with f.open(encoding='utf8') as src:
        yield from map(json.loads,src)


def write(name,fields,rows):
    with (out/name).open('w',newline='',encoding='utf8') as dst:
        w=csv.writer(dst,lineterminator='\n')
        w.writerow(fields.split())
        w.writerows(rows)


def score(folder):
    records=load(folder/'scores.json')
    assert [s['sql_idx'] for s in records]==list(range(1534))
    return [s['res'] for s in records]


bird=load(core/'split_and_labels.json')
dev=load(root/'data/bird_metadata/dev_1534_20251106.json')
assert [(r['db_id'],str(r['question_id'])) for r in bird]==[(r['db_id'],str(r['question_id'])) for r in dev]
db={str(r['question_id']):r['db_id'] for r in bird}
variants={}
for r in lines(root/'data/frozen_inputs/e3_dev_variants.jsonl'):
    f=r['perturbation']['family']
    if f not in ('e3_256','grast256'):
        continue
    if f=='e3_256':
        assert r['selector_threshold']==.02 and r['retriever']=='E3 learned selector over GRAST@512 -> <=256'
    assert r['schema_token_count']<=r['schema_token_budget']==256
    variants[str(r['question_id']),f]=(set(r['schema_columns']),r['schema_token_count'])

panels=[]
cis={}
order_ref=load(order/'order_multiseed_summary.json')
order_panels=[]
for m in models:
    path=e3/'results/official/e3_v2'/m
    a,b=score(path/'grast256'),score(path/'e3_256')
    cis['e3/'+m]=load(e3/'e3_v2_summary.json')[m]['all']['delta_ci95_pp']
    baseline=score(core/'results/official/noise'/m/'order_base')
    orders=load(order/'bird_order_scores'/(m+'.json'))
    for i,r in enumerate(bird):
        q=str(r['question_id'])
        gold=set(r['gold_columns'])
        left,t0=variants[q,'grast256']
        right,t1=variants[q,'e3_256']
        panels.append([m,q,db[q],a[i],b[i],t0,t1,len(left-right),len(right-left),
                       len((left-right)&gold),len((right-left)&gold)])
        order_panels.append([m,q,db[q],baseline[i]]+[orders[k][i] for k in sorted(orders)])
    cis['bird_order/'+m]=order_ref['bird'][m]['delta_ci95_database_cluster_pp']
    policy,=load(core/'pruning/results/B_summary.json')[m].values()
    cis['pruning/'+m]=policy['delta_ci95_pp']
write('exchange.csv','model q db baseline e3 base_tokens e3_tokens removed added removed_gold added_gold',panels)
write('bird_order.csv','model q db baseline s1 s2 s3 s4 s5',order_panels)
write('pruning.csv','model q db policy baseline pruned removed removed_gold',
      ([r['model'],r['question_id'],db[str(r['question_id'])],r['policy'],r['before'],r['after'],
        int(bool(r['removed'])),int(r['removed_gold'])] for r in lines(core/'pruning/results/B_cases.jsonl')))
write('retry.csv','model q db first retry ranked targeted first_vs retry_vs ranked_vs targeted_vs',
      ([r['model_key'],r['question_id'],r['db_id']]+[x for metric in ('ex','sf_ex')
       for x in [r['first_'+metric]]+[r['arms'][a][metric] for a in ('retry','expand','always_patch')]]
       for r in lines(fresh/'results/per_question.jsonl')))
cis['targeted_minus_retry/pooled']=load(fresh/'trigger_summary.json')['new_complete:B']['pooled']['overall']['ci95_pp_vs_retry_ex']

sp=load(spider/'labels.json')
rows=[]
for m in models:
    for scoring in ('official','uniform'):
        source=load(order/'spider_order_scores'/f'{m}_{scoring}.json')
        for arm in ('oracle','add5','drop1'):
            base=(load(spider/'official_spider/scores'/f'{m}_{arm}.json') if scoring=='official'
                  else [r['correct'] for r in load(spider/'scores'/(m+'.json'))[arm]])
            cis[f'spider_order/{m}/{scoring}/{arm}']=order_ref['spider'][m][scoring][arm]['delta_ci95_database_cluster_pp']
            for i,r in enumerate(sp):
                rows.append([m,r['question_id'],r['db_id'],scoring,arm,int(base[i])]+
                            [int(source[f'{arm}_order_s{j}'][i]) for j in (1,2,3)])
write('spider_order.csv','model q db scoring arm baseline s1 s2 s3',rows)
(out/'archived_intervals.json').write_text(json.dumps(cis,indent=2,sort_keys=True)+'\n')
