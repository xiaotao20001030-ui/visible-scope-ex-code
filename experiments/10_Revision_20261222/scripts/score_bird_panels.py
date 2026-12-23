#!/usr/bin/env python3
import csv, json, os, re, sqlite3, subprocess, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path('/root/fsas/home/xiaotao/xiaotao')
JOB = ROOT / 'KDD_annot_1222'
PKG = ROOT / 'KDD_7B_20261217/package'
BIRD_DB = ROOT / 'MINIDEV/dev_databases'
BIRD_EVAL = ROOT / 'BIRD_MINIDEV_VALIDATION_20261025/official_eval_20261103/src/evaluation_dump.py'
OUT = JOB / 'scoring_20261222' / 'bird_panels'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(PKG / 'experiments/06_Adaptive_Schema_Repair'))
from common import database_path, load_catalog, safe_explain
TABLE_ONLY = re.compile(r'^table (.+);$', re.I)

def read_jsonl(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s):
    return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')
def load_out(name):
    rows=read_jsonl(JOB/(name+'.out'))
    return {str(r['question_id']): r for r in rows}
def load_reuse(model, family):
    rows=[r for r in reuse if r['model']==model and r['variant_id'].endswith('__'+family)]
    return {str(r['question_id']): r for r in rows}

reuse = read_jsonl(JOB/'reuse.jsonl')
dev_all = json.loads((PKG/'data/bird_metadata/dev_1534_20251106.json').read_text())
dev_by = {str(r['question_id']): r for r in dev_all}

# panel: (variant file, qid source file, family, model -> output file, reuse model)
panels = {
  'A_H5': {
    'variants':'A_H5_full.jsonl', 'qids':'A_H5_full.jsonl', 'family':'hardadd5',
    'models': {
      'qwen3_0_6b': ('aq','qwen3_0_6b'),
      'qwen2_5_coder_1_5b': ('ac','qwen2_5_coder_1_5b'),
      'llama3_2_3b': ('al','llama3_2_3b'),
      'qwen2_5_coder_7b': ('ab',None),
    },
  },
  'A_D1': {
    'variants':'A_D1_full.jsonl', 'qids':'A_D1_full.jsonl', 'family':'drop1',
    'models': {
      'qwen3_0_6b': (None,'qwen3_0_6b'),
      'qwen2_5_coder_1_5b': (None,'qwen2_5_coder_1_5b'),
      'llama3_2_3b': (None,'llama3_2_3b'),
      'qwen2_5_coder_7b': ('db',None),
    },
  },
  'explicit': {
    'variants':'explicit.jsonl', 'qids':'explicit.jsonl', 'family':'drop1',
    'models': {
      'qwen3_0_6b': ('eq',None),
      'qwen2_5_coder_1_5b': ('ec',None),
      'llama3_2_3b': ('el',None),
      'qwen2_5_coder_7b': ('eb',None),
    },
  },
}
img = OUT/'evaluation_dump_ro.py'
src=Path(BIRD_EVAL).read_text()
needle='    conn = sqlite3.connect(db_path)'
assert src.count(needle)==1
src=src.replace(needle,"    from pathlib import Path\n    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=ro', uri=True)\n    conn.execute('PRAGMA query_only=ON')",1)
img.write_text(src)

# variant maps
variant_by={}
for panel,cfg in panels.items():
    rows=read_jsonl(JOB/cfg['variants'])
    variant_by[panel]={str(r['question_id']): r for r in rows}

for panel,cfg in panels.items():
    variants=variant_by[panel]
    qids=sorted(variants, key=int)
    for model,(outname,reuse_model) in cfg['models'].items():
        preds={}
        if outname:
            preds.update({q:r for q,r in load_out(outname).items() if q in variants})
        if reuse_model:
            preds.update({q:r for q,r in load_reuse(reuse_model,cfg['family']).items() if q in variants})
        missing=set(variants)-set(preds)
        if missing:
            raise RuntimeError(f'{panel}/{model} missing {len(missing)}')
        # official BIRD
        wd=OUT/f'{panel}_{model}'; wd.mkdir(parents=True,exist_ok=True)
        pred_obj={}; gold=[]
        dev_rows=[]
        for i,q in enumerate(qids):
            row=dev_by[q]; pred=preds[q]
            pred_obj[str(i)]=f"{tidy(pred.get('predicted_sql'))}\t----- bird -----\t{row['db_id']}"
            gold.append(f"{tidy(row['SQL']).strip()}\t{row['db_id']}\n")
            dev_rows.append(row)
        (wd/'predict_dev.json').write_text(json.dumps(pred_obj,ensure_ascii=False))
        (wd/'dev_gold.sql').write_text(''.join(gold))
        (wd/'dev.json').write_text(json.dumps(dev_rows,ensure_ascii=False))
        out=wd/'scores.json'; env=dict(os.environ,EXEC_OUT=str(out))
        cmd=[sys.executable,str(img),'--predicted_sql_path',str(wd)+'/','--ground_truth_path',str(wd)+'/',
             '--data_mode','dev','--db_root_path',str(BIRD_DB)+'/','--num_cpus','16',
             '--meta_time_out','30','--mode_gt','gt','--mode_predict','gpt','--diff_json_path',str(wd/'dev.json')]
        print('score',panel,model,'...',flush=True)
        with (wd/'score.log').open('w') as stream:
            subprocess.run(cmd,env=env,stdout=stream,stderr=subprocess.STDOUT,check=True)
        scores=json.loads(out.read_text())
        if len(scores)!=len(qids):
            raise RuntimeError(f'{panel}/{model} scores {len(scores)} != {len(qids)}')
        ex={qids[s['sql_idx']]:int(s['res']) for s in scores}
        # visible
        conns={}; cats={}
        rows_out=[]
        for q in qids:
            if ex[q]:
                pred=preds[q]; db=pred['db_id']; variant=variants[q]
                if db not in conns:
                    path=database_path(BIRD_DB,db).resolve()
                    conn=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True,cached_statements=0)
                    conn.execute('PRAGMA query_only=ON')
                    conns[db]=conn; cats[db]=load_catalog(conn)
                audit=safe_explain(conns[db],cats[db],pred.get('predicted_sql') or '')
                shown={c.casefold() for c in variant['schema_columns']}
                tables={c.split('.',1)[0] for c in shown}
                tables.update(m.group(1).casefold() for line in variant['schema_text'].splitlines() if (m:=TABLE_ONLY.fullmatch(line.strip())))
                hidden=[c for c in audit['physical_reads'] if c.casefold() not in shown]
                ht=[t for t in audit['table_only_reads'] if t.casefold() not in tables]
                vis=int(audit['compile_ok'] and not hidden and not ht)
            else:
                vis=0
            rows_out.append({'panel':panel,'model':model,'question_id':q,'db_id':variants[q]['db_id'],'family':cfg['family'],'ordinary_ex':ex[q],'visible_ex':vis})
        for c in conns.values(): c.close()
        with (OUT/'flash_or_local_panels_per_question.csv').open('a',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=['panel','model','question_id','db_id','family','ordinary_ex','visible_ex'])
            if f.tell()==0: w.writeheader()
            w.writerows(rows_out)
        print(panel,model,'ordinary',sum(ex.values()),'visible',sum(r['visible_ex'] for r in rows_out),'n',len(qids),flush=True)
print('done',flush=True)
