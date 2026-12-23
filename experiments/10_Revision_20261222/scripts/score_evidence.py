#!/usr/bin/env python3
import csv,json,os,re,sqlite3,subprocess,sys
from collections import defaultdict
from pathlib import Path
ROOT=Path('/root/fsas/home/xiaotao/xiaotao'); JOB=ROOT/'KDD_annot_1222'; PKG=ROOT/'KDD_7B_20261217/package'; DB=ROOT/'MINIDEV/dev_databases'
EV=JOB/'bm25ev.jsonl'; OUT=JOB/'scoring_20261222'/'evidence'; OUT.mkdir(parents=True,exist_ok=True)
BIRD_EVAL=ROOT/'BIRD_MINIDEV_VALIDATION_20261025/official_eval_20261103/src/evaluation_dump.py'
sys.path.insert(0,str(PKG/'experiments/06_Adaptive_Schema_Repair'))
from common import database_path,load_catalog,safe_explain
TABLE_ONLY=re.compile(r'^table (.+);$',re.I)
def read_jsonl(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s): return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')
variants=read_jsonl(EV); vby={r['variant_id']:r for r in variants}
preds={r['variant_id']:r for r in read_jsonl(JOB/'ev.out')}
assert len(variants)==1534 and set(vby)==set(preds),(len(variants),len(preds))
dev_all=json.loads((PKG/'data/bird_metadata/dev_1534_20251106.json').read_text()); dev_by={str(r['question_id']):r for r in dev_all}
vids=list(vby)
wd=OUT/'official'; wd.mkdir(exist_ok=True)
pred_obj={}; gold=[]; dev_rows=[]
for i,vid in enumerate(vids):
    v=vby[vid]; q=str(v['question_id']); row=dev_by[q]; pred=preds[vid]
    pred_obj[str(i)]=f"{tidy(pred.get('predicted_sql'))}\t----- bird -----\t{row['db_id']}"
    gold.append(f"{tidy(row['SQL']).strip()}\t{row['db_id']}\n"); dev_rows.append(row)
(wd/'predict_dev.json').write_text(json.dumps(pred_obj,ensure_ascii=False))
(wd/'dev_gold.sql').write_text(''.join(gold)); (wd/'dev.json').write_text(json.dumps(dev_rows,ensure_ascii=False))
img=OUT/'evaluation_dump_ro.py'; src=Path(BIRD_EVAL).read_text(); needle='    conn = sqlite3.connect(db_path)'
assert src.count(needle)==1
src=src.replace(needle,"    from pathlib import Path\n    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=ro', uri=True)\n    conn.execute('PRAGMA query_only=ON')",1)
img.write_text(src)
out=wd/'scores.json'; env=dict(os.environ,EXEC_OUT=str(out))
cmd=[sys.executable,str(img),'--predicted_sql_path',str(wd)+'/','--ground_truth_path',str(wd)+'/','--data_mode','dev','--db_root_path',str(DB)+'/','--num_cpus','16','--meta_time_out','30','--mode_gt','gt','--mode_predict','gpt','--diff_json_path',str(wd/'dev.json')]
print('scoring evidence',len(vids),flush=True)
with (wd/'score.log').open('w') as stream: subprocess.run(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
scores=json.loads(out.read_text()); assert len(scores)==len(vids)
ex={vids[s['sql_idx']]:int(s['res']) for s in scores}
# visible + reference completeness
conns={}; cats={}; rows=[]
for vid in vids:
    v=vby[vid]; q=str(v['question_id']); pred=preds[vid]; db=v['db_id']; e=ex[vid]; vis=0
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
    gold=set(v.get('gold_columns',[])); complete=int(gold.issubset(set(v['schema_columns'])))
    rows.append({'variant_id':vid,'question_id':q,'budget':int(v['budget']),'ordinary':e,'visible':vis,'reference_complete':complete,'gold_missing':len(gold-set(v['schema_columns']))})
for c in conns.values(): c.close()
# base bm25 scores
base={r['variant_id']:r for r in read_jsonl(ROOT/'KDD_7B_20261217/scores/per_question.jsonl') if r['linker']=='bm25'}
summary={}
for budget in (128,256):
    rr=[r for r in rows if r['budget']==budget]; br=[base[f"q{int(r['question_id']):04d}__bm25__t{budget}"] for r in rr]
    summary[str(budget)]={'n':len(rr),'bm25_ordinary':sum(int(b['ordinary_ex']) for b in br),'bm25_visible':sum(int(b['visible_scope_ex']) for b in br),
                          'bm25ev_ordinary':sum(r['ordinary'] for r in rr),'bm25ev_visible':sum(r['visible'] for r in rr),
                          'bm25ev_reference_complete':sum(r['reference_complete'] for r in rr),
                          'bm25_reference_complete':sum(int(b['reference_complete']) for b in br)}
(OUT/'evidence_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
with (OUT/'evidence_per_question.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(json.dumps(summary,ensure_ascii=False,indent=2))
