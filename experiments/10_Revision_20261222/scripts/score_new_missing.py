#!/usr/bin/env python3
import csv,json,os,re,sqlite3,subprocess,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path('/root/fsas/home/xiaotao/xiaotao'); JOB=ROOT/'KDD_annot_1222'; PKG=ROOT/'KDD_7B_20261217/package'; DB=ROOT/'MINIDEV/dev_databases'
RUN=JOB/'new_missing_bm25/run1'; OUT=JOB/'scoring_20261222'/'new_missing'; OUT.mkdir(parents=True,exist_ok=True)
BIRD_EVAL=ROOT/'BIRD_MINIDEV_VALIDATION_20261025/official_eval_20261103/src/evaluation_dump.py'
sys.path.insert(0,str(PKG/'experiments/06_Adaptive_Schema_Repair'))
from common import database_path,load_catalog,safe_explain
TABLE_ONLY=re.compile(r'^table (.+);$',re.I)
def read_jsonl(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s): return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')
base=read_jsonl(JOB/'new_missing_bm25/bm25_128_base.jsonl'); bby={str(r['question_id']):r for r in base}
dev_all=json.loads((PKG/'data/bird_metadata/dev_1534_20251106.json').read_text()); dev_by={str(r['question_id']):r for r in dev_all}
img=OUT/'evaluation_dump_ro.py'; src=Path(BIRD_EVAL).read_text(); needle='    conn = sqlite3.connect(db_path)'
assert src.count(needle)==1
src=src.replace(needle,"    from pathlib import Path\n    conn = sqlite3.connect(Path(db_path).as_uri() + '?mode=ro', uri=True)\n    conn.execute('PRAGMA query_only=ON')",1)
img.write_text(src)
models={'qwen3_0_6b':('iq.out','qwen3_0_6b'),'qwen2_5_coder_1_5b':('ic.out','qwen2_5_coder_1_5b')}
allrows=[]; summary={}
for model,(init_name,key) in models.items():
    initial={str(r['question_id']):r for r in read_jsonl(JOB/init_name)}
    rv=read_jsonl(RUN/f'variants/{key}.jsonl'); rp={r['variant_id']:r for r in read_jsonl(RUN/f'predictions/{key}.jsonl')}
    assert len(rv)==480 and set(rp)=={r['variant_id'] for r in rv}
    # build records: first (base) + 4 arms
    recs=[]
    for q,v in bby.items():
        recs.append({'variant_id':f'q{int(q):04d}__first','question_id':q,'db_id':v['db_id'],'arm':'first','schema_columns':v['schema_columns'],'schema_text':v['schema_text'],'pred':initial[q]})
    for v in rv:
        recs.append({'variant_id':v['variant_id'],'question_id':str(v['question_id']),'db_id':v['db_id'],'arm':v['family'],'schema_columns':v['schema_columns'],'schema_text':v['schema_text'],'pred':rp[v['variant_id']]})
    assert len(recs)==600
    wd=OUT/model; wd.mkdir(parents=True,exist_ok=True)
    pred_obj={}; gold=[]; devrows=[]
    for i,r in enumerate(recs):
        q=r['question_id']; row=dev_by[q]; pred=r['pred']
        pred_obj[str(i)]=f"{tidy(pred.get('predicted_sql'))}\t----- bird -----\t{row['db_id']}"
        gold.append(f"{tidy(row['SQL']).strip()}\t{row['db_id']}\n"); devrows.append(row)
    (wd/'predict_dev.json').write_text(json.dumps(pred_obj,ensure_ascii=False))
    (wd/'dev_gold.sql').write_text(''.join(gold)); (wd/'dev.json').write_text(json.dumps(devrows,ensure_ascii=False))
    out=wd/'scores.json'; env=dict(os.environ,EXEC_OUT=str(out))
    cmd=[sys.executable,str(img),'--predicted_sql_path',str(wd)+'/','--ground_truth_path',str(wd)+'/','--data_mode','dev','--db_root_path',str(DB)+'/','--num_cpus','16','--meta_time_out','30','--mode_gt','gt','--mode_predict','gpt','--diff_json_path',str(wd/'dev.json')]
    print('score new_missing',model,flush=True)
    with (wd/'score.log').open('w') as stream: subprocess.run(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
    scores=json.loads(out.read_text()); assert len(scores)==600
    ex={recs[s['sql_idx']]['variant_id']:int(s['res']) for s in scores}
    conns={}; cats={}; byarm=defaultdict(lambda:{'n':0,'ordinary':0,'visible':0})
    for r in recs:
        e=ex[r['variant_id']]; vis=0
        if e:
            db=r['db_id']
            if db not in conns:
                path=database_path(DB,db).resolve(); conn=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True,cached_statements=0)
                conn.execute('PRAGMA query_only=ON'); conns[db]=conn; cats[db]=load_catalog(conn)
            audit=safe_explain(conns[db],cats[db],r['pred'].get('predicted_sql') or '')
            shown={c.casefold() for c in r['schema_columns']}; tables={c.split('.',1)[0] for c in shown}
            tables.update(m.group(1).casefold() for line in r['schema_text'].splitlines() if (m:=TABLE_ONLY.fullmatch(line.strip())))
            hidden=[c for c in audit['physical_reads'] if c.casefold() not in shown]
            ht=[t for t in audit['table_only_reads'] if t.casefold() not in tables]
            vis=int(audit['compile_ok'] and not hidden and not ht)
        byarm[r['arm']]['n']+=1; byarm[r['arm']]['ordinary']+=e; byarm[r['arm']]['visible']+=vis
        allrows.append({'model':model,'question_id':r['question_id'],'arm':r['arm'],'ordinary_ex':e,'visible_ex':vis})
    summary[model]=dict(byarm)
    for c in conns.values(): c.close()
    print(model,{k:(v['n'],v['ordinary'],v['visible']) for k,v in byarm.items()},flush=True)
with (OUT/'new_missing_per_question.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(allrows[0])); w.writeheader(); w.writerows(allrows)
(OUT/'new_missing_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
