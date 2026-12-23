#!/usr/bin/env python3
import csv,json,os,re,sqlite3,subprocess,sys
from pathlib import Path
ROOT=Path('/root/fsas/home/xiaotao/xiaotao'); JOB=ROOT/'KDD_annot_1222'; PKG=ROOT/'KDD_7B_20261217/package'; DB=ROOT/'MINIDEV/dev_databases'
OUT=JOB/'scoring_20261222'/'A_O'; OUT.mkdir(parents=True,exist_ok=True)
BIRD_EVAL=ROOT/'BIRD_MINIDEV_VALIDATION_20261025/official_eval_20261103/src/evaluation_dump.py'
sys.path.insert(0,str(PKG/'experiments/06_Adaptive_Schema_Repair'))
from common import database_path,load_catalog,safe_explain
TABLE_ONLY=re.compile(r'^table (.+);$',re.I)
def read_jsonl(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s): return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')
variants=read_jsonl(JOB/'A_O_760.jsonl'); vby={r['variant_id']:r for r in variants}
qids=sorted({str(r['question_id']) for r in variants},key=int)
assert len(qids)==760
dev_all=json.loads((PKG/'data/bird_metadata/dev_1534_20251106.json').read_text()); dev_by={str(r['question_id']):r for r in dev_all}
img=OUT/'evaluation_dump_ro.py'; src=Path(BIRD_EVAL).read_text(); needle='    conn = sqlite3.connect(db_path)'
assert src.count(needle)==1
src=src.replace(needle,"    from pathlib import Path\n    conn = sqlite3.connect(Path(db_path).as_uri() + '?mode=ro', uri=True)\n    conn.execute('PRAGMA query_only=ON')",1)
img.write_text(src)
models={
 'qwen3_0_6b': (JOB/'compact_dose/qwen3_0_6b.jsonl', None),
 'qwen2_5_coder_1_5b': (JOB/'compact_dose/qwen2_5_coder_1_5b.jsonl', None),
 'llama3_2_3b': (JOB/'compact_dose/llama3_2_3b.jsonl', None),
 'qwen2_5_coder_7b': (None, JOB/'ao.out'),
}
for model,(compact,new) in models.items():
    if compact:
        rows=[r for r in read_jsonl(compact) if r.get('family')=='oracle' and str(r['question_id']) in set(qids)]
        preds={str(r['question_id']):r for r in rows}
    else:
        preds={str(r['question_id']):r for r in read_jsonl(new)}
    assert set(preds)==set(qids),(model,len(preds))
    wd=OUT/model; wd.mkdir(parents=True,exist_ok=True)
    pred_obj={}; gold=[]; devrows=[]
    for i,q in enumerate(qids):
        row=dev_by[q]; pred=preds[q]; v=vby[f'q{int(q):04d}__oracle']
        pred_obj[str(i)]=f"{tidy(pred.get('predicted_sql'))}\t----- bird -----\t{v['db_id']}"
        gold.append(f"{tidy(row['SQL']).strip()}\t{v['db_id']}\n"); devrows.append(row)
    (wd/'predict_dev.json').write_text(json.dumps(pred_obj,ensure_ascii=False))
    (wd/'dev_gold.sql').write_text(''.join(gold)); (wd/'dev.json').write_text(json.dumps(devrows,ensure_ascii=False))
    out=wd/'scores.json'; env=dict(os.environ,EXEC_OUT=str(out))
    cmd=[sys.executable,str(img),'--predicted_sql_path',str(wd)+'/','--ground_truth_path',str(wd)+'/','--data_mode','dev','--db_root_path',str(DB)+'/','--num_cpus','16','--meta_time_out','30','--mode_gt','gt','--mode_predict','gpt','--diff_json_path',str(wd/'dev.json')]
    print('score A_O',model,flush=True)
    with (wd/'score.log').open('w') as stream: subprocess.run(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
    scores=json.loads(out.read_text()); assert len(scores)==760
    ex={qids[s['sql_idx']]:int(s['res']) for s in scores}
    conns={}; cats={}; rows=[]
    for q in qids:
        v=vby[f'q{int(q):04d}__oracle']; pred=preds[q]; db=v['db_id']; e=ex[q]; vis=0
        if e:
            if db not in conns:
                path=database_path(DB,db).resolve(); conn=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True,cached_statements=0)
                conn.execute('PRAGMA query_only=ON'); conns[db]=conn; cats[db]=load_catalog(conn)
            audit=safe_explain(conns[db],cats[db],pred.get('predicted_sql') or '')
            shown={c.casefold() for c in v['schema_columns']}; tables={c.split('.',1)[0] for c in shown}
            tables.update(m.group(1).casefold() for line in v['schema_text'].splitlines() if (m:=TABLE_ONLY.fullmatch(line.strip())))
            hidden=[c for c in audit['physical_reads'] if c.casefold() not in shown]
            ht=[t for t in audit['table_only_reads'] if t.casefold() not in tables]
            vis=int(audit['compile_ok'] and not hidden and not ht)
        rows.append({'model':model,'question_id':q,'db_id':db,'ordinary_ex':e,'visible_ex':vis})
    for c in conns.values(): c.close()
    with (OUT/'a_r5_per_question.csv').open('a',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['model','question_id','db_id','ordinary_ex','visible_ex'])
        if f.tell()==0: w.writeheader()
        w.writerows(rows)
    print(model,'ordinary',sum(ex.values()),'visible',sum(r['visible_ex'] for r in rows),'n',len(qids),flush=True)
print('done',flush=True)
