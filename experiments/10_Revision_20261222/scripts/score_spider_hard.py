#!/usr/bin/env python3
import csv,json,os,re,sqlite3,sys,time,contextlib
from pathlib import Path
os.environ.setdefault('NLTK_DATA','/root/fsas/home/xiaotao/xiaotao/KDD_annot_1222/scoring_20261222/nltk_data')
ROOT=Path('/root/fsas/home/xiaotao/xiaotao'); JOB=ROOT/'KDD_annot_1222'; PKG=ROOT/'KDD_7B_20261217/package'; SPIDER=ROOT/'spider'
OUT=JOB/'scoring_20261222'/'spider_hard'; OUT.mkdir(parents=True,exist_ok=True)
SPIDER_EVAL_DIR=JOB/'scoring_20261222/official_spider'
sys.path.insert(0,str(PKG/'experiments/06_Adaptive_Schema_Repair'))
from common import load_catalog,safe_explain
TABLE_ONLY=re.compile(r'^table (.+);$',re.I)
def read_jsonl(p): return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s): return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')
variants=read_jsonl(JOB/'spfull.jsonl'); vby={r['variant_id']:r for r in variants}
assert len(variants)==958
reuse=json.loads((JOB/'reuse.json').read_text())
old_dir=ROOT/'BIRD_MINIDEV_VALIDATION_20261025/schema_analysis_20261105/spider_replication_20261106/predictions'
old_files={'qwen3_0_6b':'qwen3_0_6b.jsonl','qwen2_5_coder_1_5b':'qwen2_5_coder_1_5b.jsonl','llama3_2_3b':'llama3_2_3b.jsonl'}
new_names={'qwen3_0_6b':'hq','qwen2_5_coder_1_5b':'hc','llama3_2_3b':'hl'}
dev=json.loads((SPIDER/'dev.json').read_text())
dev_by={str(i):r for i,r in enumerate(dev)}
qids=sorted({str(r['question_id']) for r in variants},key=int)
assert len(qids)==958
sys.path.insert(0,str(SPIDER_EVAL_DIR))
import evaluation_readonly as ev
kmaps=ev.build_foreign_key_map_from_json(str(SPIDER/'tables.json'))
for model in ['qwen3_0_6b','qwen2_5_coder_1_5b','llama3_2_3b']:
    new={r['variant_id']:r for r in read_jsonl(JOB/(new_names[model]+'.out'))}
    old={r['variant_id']:r for r in read_jsonl(old_dir/old_files[model])}
    preds={}
    for vid,row in new.items():
        if vid in vby: preds[vid]=row
    for newid,oldid in reuse:
        if newid in vby:
            preds[newid]=old[oldid]
    assert set(preds)==set(vby),(model,len(preds),len(vby))
    # original
    orig={}
    wd=OUT/model; wd.mkdir(parents=True,exist_ok=True)
    gold=[]; predf=[]
    for q in qids:
        row=dev_by[q]; pred=preds[f'q{int(q):04d}__bmhard5']
        gold.append(f"{tidy(row['query'])}\t{row['db_id']}\n")
        predf.append(f"{tidy(pred.get('predicted_sql'))}\t{row['db_id']}\n")
    g=wd/'dev_gold_958.sql'; p=wd/'predict_958.txt'; g.write_text(''.join(gold)); p.write_text(''.join(predf))
    captured=[]; original=ev.eval_exec_match
    def capture(*a,**k):
        try: v=bool(original(*a,**k))
        except Exception: v=False
        captured.append(int(v)); return v
    ev.eval_exec_match=capture
    try:
        with (wd/'score.log').open('w') as stream, contextlib.redirect_stdout(stream):
            ev.evaluate(str(g),str(p),str(SPIDER/'database'),'exec',kmaps)
    finally: ev.eval_exec_match=original
    assert len(captured)==958,(model,len(captured))
    orig=dict(zip(qids,captured))
    # unified
    uni={}
    for q in qids:
        row=dev_by[q]; pred=preds[f'q{int(q):04d}__bmhard5']; db=pred['db_id']; path=SPIDER/'database'/db/f'{db}.sqlite'
        conn=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True); conn.text_factory=bytes; conn.execute('PRAGMA query_only=ON')
        started=time.monotonic(); conn.set_progress_handler(lambda:int(time.monotonic()-started>30),10000)
        try:
            guess=set(conn.execute(pred.get('predicted_sql') or '').fetchall()); truth=set(conn.execute(row['query']).fetchall())
            uni[q]=int(guess==truth)
        except Exception: uni[q]=0
        finally: conn.close()
    # visible
    conns={}; cats={}
    for q in qids:
        pred=preds[f'q{int(q):04d}__bmhard5']; db=pred['db_id']
        if db not in conns:
            path=SPIDER/'database'/db/f'{db}.sqlite'; conn=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True,cached_statements=0)
            conn.execute('PRAGMA query_only=ON'); conns[db]=conn; cats[db]=load_catalog(conn)
    rows=[]
    for q in qids:
        pred=preds[f'q{int(q):04d}__bmhard5']; v=vby[f'q{int(q):04d}__bmhard5']; db=pred['db_id']
        shown={c.casefold() for c in v['schema_columns']}; tables={c.split('.',1)[0] for c in shown}
        tables.update(m.group(1).casefold() for line in v['schema_text'].splitlines() if (m:=TABLE_ONLY.fullmatch(line.strip())))
        audit=None
        if orig[q] or uni[q]:
            audit=safe_explain(conns[db],cats[db],pred.get('predicted_sql') or '')
            hidden=[c for c in audit['physical_reads'] if c.casefold() not in shown]
            ht=[t for t in audit['table_only_reads'] if t.casefold() not in tables]
        else: hidden=[]; ht=[]
        rows.append({'model':model,'question_id':q,'db_id':db,'original_ex':orig[q],'original_visible':int(bool(orig[q] and audit and audit['compile_ok'] and not hidden and not ht)),
                     'unified_ex':uni[q],'unified_visible':int(bool(uni[q] and audit and audit['compile_ok'] and not hidden and not ht))})
    with (OUT/'spider_hard_per_question.csv').open('a',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['model','question_id','db_id','original_ex','original_visible','unified_ex','unified_visible'])
        if f.tell()==0: w.writeheader()
        w.writerows(rows)
    print(model,'orig',sum(orig.values()),'uni',sum(uni.values()),'vis',sum(r['original_visible'] for r in rows),sum(r['unified_visible'] for r in rows),flush=True)
print('done',flush=True)
