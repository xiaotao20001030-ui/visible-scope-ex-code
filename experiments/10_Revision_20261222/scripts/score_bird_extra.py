#!/usr/bin/env python3
import csv, json, os, re, sqlite3, subprocess, sys
from collections import defaultdict
from pathlib import Path

ROOT=Path('/root/fsas/home/xiaotao/xiaotao')
JOB=ROOT/'KDD_annot_1222'
PKG=ROOT/'KDD_7B_20261217/package'
BIRD_DB=ROOT/'MINIDEV/dev_databases'
BIRD_EVAL=ROOT/'BIRD_MINIDEV_VALIDATION_20261025/official_eval_20261103/src/evaluation_dump.py'
OUT=JOB/'scoring_20261222'/'bird_extra'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(PKG/'experiments/06_Adaptive_Schema_Repair'))
from common import database_path,load_catalog,safe_explain
TABLE_ONLY=re.compile(r'^table (.+);$',re.I)

def read_jsonl(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s): return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')
def load_out(name): return {r['variant_id']:r for r in read_jsonl(JOB/(name+'.out'))}
def load_reuse(name,model=None):
    rows=read_jsonl(JOB/name)
    if model is not None: rows=[r for r in rows if r.get('model')==model]
    return {r['variant_id']:r for r in rows}

dev_all=json.loads((PKG/'data/bird_metadata/dev_1534_20251106.json').read_text())
dev_by={str(r['question_id']):r for r in dev_all}
reuse=read_jsonl(JOB/'k_reuse.jsonl')
reuse_order=read_jsonl(JOB/'reuse_order.jsonl')
kvariants=read_jsonl(JOB/'k_candidates.jsonl')

# build K variants by model/family
k_by={}
for model,fam in [('qwen3_0_6b','k32'),('qwen2_5_coder_1_5b','k24'),('llama3_2_3b','k64')]:
    rows=[r for r in kvariants if r['perturbation']['family']==fam and str(r.get('split'))=='B']
    # k_candidates may include A/B; check
    k_by[model]={r['variant_id']:r for r in rows}

# Panel definitions: name, variants, preds, qid order
panels=[]
for model,outname,family in [('qwen3_0_6b','kq','k32'),('qwen2_5_coder_1_5b','kc','k24'),('llama3_2_3b','kl','k64')]:
    vars_=k_by[model]
    preds=load_out(outname)
    preds.update(load_reuse('k_reuse.jsonl',model))
    assert set(vars_)==set(preds), (model,len(vars_),len(preds))
    panels.append((f'K_{model}',vars_,preds,'K'))
for model,vf,outname in [('qwen3_0_6b','sq.jsonl','sq'),('qwen2_5_coder_1_5b','sc.jsonl','sc')]:
    vars_={r['variant_id']:r for r in read_jsonl(JOB/vf)}
    preds=load_out(outname)
    assert set(vars_)==set(preds), (model,len(vars_),len(preds))
    panels.append((f'swap_{model}',vars_,preds,'swap'))
varsL={r['variant_id']:r for r in read_jsonl(JOB/'order_7.jsonl')}
predsL=load_out('ol'); predsL.update({r['variant_id']:r for r in reuse_order if r['model']=='llama3_2_3b'})
assert set(varsL)==set(predsL), (len(varsL),len(predsL))
panels.append(('order_llama3_2_3b',varsL,predsL,'order'))
vars7={r['variant_id']:r for r in read_jsonl(JOB/'order_7.jsonl')}
preds7=load_out('o7')
assert set(vars7)==set(preds7)
panels.append(('order_qwen2_5_coder_7b',vars7,preds7,'order'))

img=OUT/'evaluation_dump_ro.py'
src=Path(BIRD_EVAL).read_text(); needle='    conn = sqlite3.connect(db_path)'
assert src.count(needle)==1
src=src.replace(needle,"    from pathlib import Path\n    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=ro', uri=True)\n    conn.execute('PRAGMA query_only=ON')",1)
img.write_text(src)

for name,vars_,preds,panel_type in panels:
    vids=list(vars_)
    # official eval can handle repeated qids (order/swap). Use vids order.
    wd=OUT/name; wd.mkdir(parents=True,exist_ok=True)
    pred_obj={}; gold=[]; dev_rows=[]
    for i,vid in enumerate(vids):
        v=vars_[vid]; q=str(v['question_id']); devrow=dev_by[q]; pred=preds[vid]
        pred_obj[str(i)]=f"{tidy(pred.get('predicted_sql'))}\t----- bird -----\t{devrow['db_id']}"
        gold.append(f"{tidy(devrow['SQL']).strip()}\t{devrow['db_id']}\n")
        dev_rows.append(devrow)
    (wd/'predict_dev.json').write_text(json.dumps(pred_obj,ensure_ascii=False))
    (wd/'dev_gold.sql').write_text(''.join(gold))
    (wd/'dev.json').write_text(json.dumps(dev_rows,ensure_ascii=False))
    out=wd/'scores.json'; env=dict(os.environ,EXEC_OUT=str(out))
    cmd=[sys.executable,str(img),'--predicted_sql_path',str(wd)+'/','--ground_truth_path',str(wd)+'/',
         '--data_mode','dev','--db_root_path',str(BIRD_DB)+'/','--num_cpus','16',
         '--meta_time_out','30','--mode_gt','gt','--mode_predict','gpt','--diff_json_path',str(wd/'dev.json')]
    print('score',name,'...',flush=True)
    with (wd/'score.log').open('w') as stream:
        subprocess.run(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
    scores=json.loads(out.read_text())
    if len(scores)!=len(vids): raise RuntimeError((name,len(scores),len(vids)))
    ex={vids[s['sql_idx']]:int(s['res']) for s in scores}
    conns={}; cats={}; rows_out=[]
    for vid in vids:
        v=vars_[vid]; q=str(v['question_id']); pred=preds[vid]; db=v['db_id']; e=ex[vid]; vis=0
        if e:
            if db not in conns:
                path=database_path(BIRD_DB,db).resolve(); conn=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True,cached_statements=0)
                conn.execute('PRAGMA query_only=ON'); conns[db]=conn; cats[db]=load_catalog(conn)
            audit=safe_explain(conns[db],cats[db],pred.get('predicted_sql') or '')
            shown={c.casefold() for c in v['schema_columns']}; tables={c.split('.',1)[0] for c in shown}
            tables.update(m.group(1).casefold() for line in v['schema_text'].splitlines() if (m:=TABLE_ONLY.fullmatch(line.strip())))
            hidden=[c for c in audit['physical_reads'] if c.casefold() not in shown]
            ht=[t for t in audit['table_only_reads'] if t.casefold() not in tables]
            vis=int(audit['compile_ok'] and not hidden and not ht)
        rows_out.append({'panel':name,'panel_type':panel_type,'model':None if not name.startswith(('K_','swap_','order_')) else name.split('_',1)[1],
                         'question_id':q,'db_id':v['db_id'],'family':v['variant_id'].split('__')[-1],'ordinary_ex':e,'visible_ex':vis})
    for c in conns.values(): c.close()
    with (OUT/'extra_panels_per_question.csv').open('a',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['panel','panel_type','model','question_id','db_id','family','ordinary_ex','visible_ex'])
        if f.tell()==0: w.writeheader()
        w.writerows(rows_out)
    print(name,'ordinary',sum(ex.values()),'visible',sum(r['visible_ex'] for r in rows_out),'n',len(vids),flush=True)
print('done',flush=True)
