#!/usr/bin/env python3
import csv, json, os, re, sqlite3, sys, time, contextlib
from collections import defaultdict
from pathlib import Path

os.environ.setdefault('NLTK_DATA', '/root/fsas/home/xiaotao/xiaotao/KDD_annot_1222/scoring_20261222/nltk_data')
ROOT = Path('/root/fsas/home/xiaotao/xiaotao')
JOB = ROOT / 'KDD_annot_1222'
PKG = ROOT / 'KDD_7B_20261217/package'
SPIDER = ROOT / 'spider'
SPIDER_VAR = ROOT / 'KDD_DB_1217/spider.jsonl'
FLASH = JOB / 'deepseek_flash_full.jsonl'
SPIDER_EVAL_DIR = JOB / 'scoring_20261222/official_spider'
OUT = JOB / 'scoring_20261222'
sys.path.insert(0, str(PKG / 'experiments/06_Adaptive_Schema_Repair'))
from common import load_catalog, safe_explain
TABLE_ONLY = re.compile(r'^table (.+);$', re.I)

def read_jsonl_path(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
def tidy(s):
    return (s or '').replace('\n',' ').replace('\t',' ').replace('\r',' ')

flash = read_jsonl_path(FLASH)
flash_spider = {r['variant_id']: r for r in flash if r['dataset']=='Spider'}
spider_rows = read_jsonl_path(SPIDER_VAR)
vby = {r['variant_id']: r for r in spider_rows}
spider_qids = sorted({str(r['question_id']) for r in spider_rows}, key=int)
assert len(spider_qids)==958 and len(spider_rows)==2874
dev_spider = json.loads((SPIDER/'dev.json').read_text())
dev_by = {str(i): r for i, r in enumerate(dev_spider)}

sys.path.insert(0, str(SPIDER_EVAL_DIR))
import evaluation_readonly as ev
kmaps = ev.build_foreign_key_map_from_json(str(SPIDER/'tables.json'))
orig = {}
families = ['oracle','add5','drop1']
for family in families:
    wd = OUT / 'work' / f'spider_{family}'
    wd.mkdir(parents=True, exist_ok=True)
    gold_lines, pred_lines = [], []
    for qid in spider_qids:
        row = dev_by[qid]
        pred = flash_spider[f'q{int(qid):04d}__{family}']
        gold_lines.append(f"{tidy(row['query'])}\t{row['db_id']}\n")
        pred_lines.append(f"{tidy(pred.get('predicted_sql'))}\t{row['db_id']}\n")
    gold = wd/'dev_gold_958.sql'; predf = wd/'predict_958.txt'
    gold.write_text(''.join(gold_lines)); predf.write_text(''.join(pred_lines))
    captured=[]; original=ev.eval_exec_match
    def capture(*args, **kwargs):
        try: v=bool(original(*args, **kwargs))
        except Exception: v=False
        captured.append(int(v)); return v
    ev.eval_exec_match=capture
    try:
        with (wd/'score.log').open('w') as stream, contextlib.redirect_stdout(stream):
            ev.evaluate(str(gold), str(predf), str(SPIDER/'database'), 'exec', kmaps)
    finally:
        ev.eval_exec_match=original
    assert len(captured)==958, (family,len(captured))
    orig[family]=dict(zip(spider_qids,captured))
    print('Spider original',family,sum(captured),'/958',flush=True)

unified={}
for family in families:
    vals={}
    for qid in spider_qids:
        row=dev_by[qid]; pred=flash_spider[f'q{int(qid):04d}__{family}']; db=pred['db_id']
        path=SPIDER/'database'/db/f'{db}.sqlite'
        conn=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        conn.text_factory=bytes; conn.execute('PRAGMA query_only=ON')
        started=time.monotonic(); conn.set_progress_handler(lambda: int(time.monotonic()-started>30),10000)
        try:
            guess=set(conn.execute(pred.get('predicted_sql') or '').fetchall())
            truth=set(conn.execute(row['query']).fetchall())
            vals[qid]=int(guess==truth)
        except Exception: vals[qid]=0
        finally: conn.close()
    unified[family]=vals
    print('Spider unified',family,sum(vals.values()),'/958',flush=True)

vis_orig={}; vis_uni={}; conns={}; catalogs={}
for qid in spider_qids:
    pred=flash_spider[f'q{int(qid):04d}__oracle']; db=pred['db_id']
    if db not in conns:
        path=SPIDER/'database'/db/f'{db}.sqlite'
        conn=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True,cached_statements=0)
        conn.execute('PRAGMA query_only=ON')
        conns[db]=conn; catalogs[db]=load_catalog(conn)
for family in families:
    for qid in spider_qids:
        variant=vby[f'q{int(qid):04d}__{family}']; pred=flash_spider[f'q{int(qid):04d}__{family}']; db=pred['db_id']
        shown={c.casefold() for c in variant['schema_columns']}
        tables={c.split('.',1)[0] for c in shown}
        tables.update(m.group(1).casefold() for line in variant['schema_text'].splitlines() if (m:=TABLE_ONLY.fullmatch(line.strip())))
        audit=None
        if orig[family][qid] or unified[family][qid]:
            audit=safe_explain(conns[db],catalogs[db],pred.get('predicted_sql') or '')
            hidden=[c for c in audit['physical_reads'] if c.casefold() not in shown]
            hidden_tables=[t for t in audit['table_only_reads'] if t.casefold() not in tables]
        else:
            hidden=[]; hidden_tables=[]
        vis_orig.setdefault(family,{})[qid]=int(bool(orig[family][qid] and audit and audit['compile_ok'] and not hidden and not hidden_tables))
        vis_uni.setdefault(family,{})[qid]=int(bool(unified[family][qid] and audit and audit['compile_ok'] and not hidden and not hidden_tables))
    print('Spider visible',family,sum(vis_orig[family].values()),sum(vis_uni[family].values()),flush=True)

with (OUT/'flash_spider_per_question.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['model','dataset','question_id','db_id','family','original_ex','original_visible_ex','unified_ex','unified_visible_ex'])
    for family in families:
        for qid in spider_qids:
            p=flash_spider[f'q{int(qid):04d}__{family}']
            w.writerow(['deepseek-v4-flash','Spider',qid,p['db_id'],family,orig[family][qid],vis_orig[family][qid],unified[family][qid],vis_uni[family][qid]])

# BIRD summary from existing per-question file
bird_rows=list(csv.DictReader((OUT/'flash_bird_per_question.csv').open(encoding='utf-8')))
bird_summary={}
for family in ['oracle','add5','hardadd5','drop1']:
    rr=[r for r in bird_rows if r['family']==family]
    assert len(rr)==761,(family,len(rr))
    bird_summary[family]={'n':761,'ordinary':sum(int(r['ordinary_ex']) for r in rr),'visible':sum(int(r['visible_ex']) for r in rr)}
summary={'model':'deepseek-v4-flash','model_version':'DeepSeek-V4.1-Flash-1214','BIRD':bird_summary,'Spider':{}}
for family in families:
    summary['Spider'][family]={'n':958,'original_ordinary':sum(orig[family].values()),'original_visible':sum(vis_orig[family].values()),
        'unified_ordinary':sum(unified[family].values()),'unified_visible':sum(vis_uni[family].values())}
summary['BIRD']['R5_minus_D1']={'ordinary_pp':(bird_summary['add5']['ordinary']-bird_summary['drop1']['ordinary'])/761*100,'visible_pp':(bird_summary['add5']['visible']-bird_summary['drop1']['visible'])/761*100}
summary['BIRD']['H5_minus_D1']={'ordinary_pp':(bird_summary['hardadd5']['ordinary']-bird_summary['drop1']['ordinary'])/761*100,'visible_pp':(bird_summary['hardadd5']['visible']-bird_summary['drop1']['visible'])/761*100}
for mode,od,vd in [('original',orig,vis_orig),('unified',unified,vis_uni)]:
    summary['Spider'][f'R5_minus_D1_{mode}']={'ordinary_pp':(sum(od['add5'].values())-sum(od['drop1'].values()))/958*100,'visible_pp':(sum(vd['add5'].values())-sum(vd['drop1'].values()))/958*100}
(OUT/'flash_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,ensure_ascii=False,indent=2))
