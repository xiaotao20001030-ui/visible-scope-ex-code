#!/usr/bin/env python3
"""Score DeepSeek-V4-Flash predictions on BIRD B exact-dose and Spider 958.

BIRD ordinary EX uses the official BIRD evaluator (read-only patched);
Spider ordinary EX uses both the original Spider scorer and the unified SQLite comparator.
Visible-scope EX is the paper's read-authorizer audit on the same predictions.
"""
import csv, json, math, os, re, sqlite3, subprocess, sys, tempfile, time
from collections import defaultdict
from pathlib import Path

ROOT = Path('/root/fsas/home/xiaotao/xiaotao')
JOB = ROOT / 'KDD_annot_1222'
PKG = ROOT / 'KDD_7B_20261217/package'
BIRD_DB = ROOT / 'MINIDEV/dev_databases'
SPIDER = ROOT / 'spider'
BIRD_VAR = ROOT / 'KDD_DB_1217/bird.jsonl'
SPIDER_VAR = ROOT / 'KDD_DB_1217/spider.jsonl'
FLASH = JOB / 'deepseek_flash_full.jsonl'
BIRD_EVAL = ROOT / 'BIRD_MINIDEV_VALIDATION_20261025/official_eval_20261103/src/evaluation_dump.py'
SPIDER_EVAL_DIR = JOB / 'scoring_20261222/official_spider'
OUT = JOB / 'scoring_20261222'
WORK = OUT / 'work'
WORK.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(PKG / 'experiments/06_Adaptive_Schema_Repair'))
from common import database_path, load_catalog, safe_explain, read_jsonl

TABLE_ONLY = re.compile(r'^table (.+);$', re.I)

def read_jsonl_path(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]

def tidy(s):
    return (s or '').replace('\n', ' ').replace('\t', ' ').replace('\r', ' ')

flash = read_jsonl_path(FLASH)
flash_bird = defaultdict(dict)
flash_spider = {}
for r in flash:
    if r['dataset'] == 'BIRD':
        flash_bird[r['family']][str(r['question_id'])] = r
    else:
        flash_spider[r['variant_id']] = r
assert len(flash) == 5918
bird_rows = read_jsonl_path(BIRD_VAR)
spider_rows = read_jsonl_path(SPIDER_VAR)
assert len(bird_rows) == 3044 and len(spider_rows) == 2874
bird_families = ['oracle', 'add5', 'hardadd5', 'drop1']
spider_families = ['oracle', 'add5', 'drop1']
bird_qids = sorted({str(r['question_id']) for r in bird_rows}, key=int)
assert len(bird_qids) == 761

# ---------- BIRD official ordinary EX ----------
dev_all = json.loads((PKG / 'data/bird_metadata/dev_1534_20251106.json').read_text())
dev_by_qid = {str(r['question_id']): r for r in dev_all}
dev_b = [dev_by_qid[q] for q in bird_qids]
assert len(dev_b) == 761

src = Path(BIRD_EVAL).read_text()
needle = '    conn = sqlite3.connect(db_path)'
assert src.count(needle) == 1
src = src.replace(needle, "    from pathlib import Path\n    conn = sqlite3.connect(Path(db_path).resolve().as_uri() + '?mode=ro', uri=True)\n    conn.execute('PRAGMA query_only=ON')", 1)
patched = WORK / 'evaluation_dump_ro.py'
patched.write_text(src)

bird_scores = {}
for family in bird_families:
    wd = WORK / f'bird_{family}'
    wd.mkdir(exist_ok=True)
    pred_obj = {}
    gold_lines = []
    for i, row in enumerate(dev_b):
        qid = str(row['question_id'])
        pred = flash_bird[family][qid]
        assert pred['db_id'] == row['db_id']
        sql = tidy(pred.get('predicted_sql'))
        pred_obj[str(i)] = f"{sql}\t----- bird -----\t{row['db_id']}"
        gold_lines.append(f"{tidy(row['SQL']).strip()}\t{row['db_id']}\n")
    (wd / 'predict_dev.json').write_text(json.dumps(pred_obj, ensure_ascii=False))
    (wd / 'dev_gold.sql').write_text(''.join(gold_lines))
    (wd / 'dev.json').write_text(json.dumps(dev_b, ensure_ascii=False))
    out = wd / 'scores.json'
    log = wd / 'score.log'
    env = dict(os.environ, EXEC_OUT=str(out))
    cmd = [sys.executable, str(patched), '--predicted_sql_path', str(wd) + '/',
           '--ground_truth_path', str(wd) + '/', '--data_mode', 'dev',
           '--db_root_path', str(BIRD_DB) + '/', '--num_cpus', '16',
           '--meta_time_out', '30', '--mode_gt', 'gt', '--mode_predict', 'gpt',
           '--diff_json_path', str(wd / 'dev.json')]
    print('BIRD official', family, '...', flush=True)
    with log.open('w') as stream:
        subprocess.run(cmd, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
    rows = json.loads(out.read_text())
    if not (len(rows) == 761 and [r['sql_idx'] for r in rows] == list(range(761))):
        raise RuntimeError(f'bad BIRD scores for {family}: {len(rows)}')
    bird_scores[family] = {bird_qids[i]: int(rows[i]['res']) for i in range(761)}
    print('BIRD official', family, sum(bird_scores[family].values()), '/761', flush=True)

# ---------- BIRD visible scope ----------
bird_vis = {}
conns, catalogs = {}, {}
for qid in bird_qids:
    row = flash_bird['oracle'][qid]
    if row['db_id'] not in conns:
        path = database_path(BIRD_DB, row['db_id']).resolve()
        conn = sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True, cached_statements=0)
        conn.execute('PRAGMA query_only=ON')
        conns[row['db_id']] = conn
        catalogs[row['db_id']] = load_catalog(conn)

variant_by = {(str(r['question_id']), r['perturbation']['family']): r for r in bird_rows}
for family in bird_families:
    counts = []
    for qid in bird_qids:
        ex = bird_scores[family][qid]
        visible = 0
        if ex:
            variant = variant_by[(qid, family)]
            pred = flash_bird[family][qid]
            db = pred['db_id']
            audit = safe_explain(conns[db], catalogs[db], pred.get('predicted_sql') or '')
            shown = {c.casefold() for c in variant['schema_columns']}
            tables = {c.split('.', 1)[0] for c in shown}
            tables.update(m.group(1).casefold() for line in variant['schema_text'].splitlines()
                          if (m := TABLE_ONLY.fullmatch(line.strip())))
            hidden = [c for c in audit['physical_reads'] if c.casefold() not in shown]
            hidden_tables = [t for t in audit['table_only_reads'] if t.casefold() not in tables]
            visible = int(audit['compile_ok'] and not hidden and not hidden_tables)
        counts.append(visible)
        bird_vis.setdefault(family, {})[qid] = visible
    print('BIRD visible', family, sum(counts), '/761', flush=True)

# write BIRD per-question
bird_out = OUT / 'flash_bird_per_question.csv'
with bird_out.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['model','dataset','question_id','db_id','family','ordinary_ex','visible_ex','hidden_sql'])
    for family in bird_families:
        for qid in bird_qids:
            p = flash_bird[family][qid]
            w.writerow(['deepseek-v4-flash','BIRD',qid,p['db_id'],family,bird_scores[family][qid],bird_vis[family][qid],''])

# ---------- Spider original scorer ----------
sys.path.insert(0, str(SPIDER_EVAL_DIR))
sys.path.insert(0, str(SPIDER_EVAL_DIR / 'vendor'))
import evaluation_readonly as ev
dev_spider = json.loads((SPIDER / 'dev.json').read_text())
dev_by = {str(r['question_id']): r for r in dev_spider}
vby = {r['variant_id']: r for r in spider_rows}
spider_qids = sorted({str(r['question_id']) for r in spider_rows}, key=int)
assert len(spider_qids) == 958
kmaps = ev.build_foreign_key_map_from_json(str(SPIDER / 'tables.json'))
spider_orig = {}
for family in spider_families:
    wd = WORK / f'spider_{family}'
    wd.mkdir(exist_ok=True)
    gold_lines, pred_lines = [], []
    for qid in spider_qids:
        row = dev_by[qid]
        vid = f'q{int(qid):04d}__{family}'
        pred = flash_spider[vid]
        gold_lines.append(f"{tidy(row['query'])}\t{row['db_id']}\n")
        pred_lines.append(f"{tidy(pred.get('predicted_sql'))}\t{row['db_id']}\n")
    gold = wd / 'dev_gold_958.sql'; predf = wd / 'predict_958.txt'
    gold.write_text(''.join(gold_lines)); predf.write_text(''.join(pred_lines))
    captured = []
    original = ev.eval_exec_match
    def capture(*args, **kwargs):
        try:
            v = bool(original(*args, **kwargs))
        except Exception:
            v = False
        captured.append(int(v))
        return v
    ev.eval_exec_match = capture
    log = wd / 'score.log'
    try:
        with log.open('w') as stream, __import__('contextlib').redirect_stdout(stream):
            ev.evaluate(str(gold), str(predf), str(SPIDER / 'database'), 'exec', kmaps)
    finally:
        ev.eval_exec_match = original
    if len(captured) != 958:
        raise RuntimeError(f'Spider original captured {len(captured)} for {family}')
    spider_orig[family] = dict(zip(spider_qids, captured))
    print('Spider original', family, sum(captured), '/958', flush=True)

# ---------- Spider unified SQLite comparator ----------
spider_unified = {}
for family in spider_families:
    vals = {}
    for qid in spider_qids:
        row = dev_by[qid]
        pred = flash_spider[f'q{int(qid):04d}__{family}']
        db = pred['db_id']
        path = SPIDER / 'database' / db / f'{db}.sqlite'
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
        conn.text_factory = bytes
        conn.execute('PRAGMA query_only=ON')
        started = time.monotonic()
        conn.set_progress_handler(lambda: int(time.monotonic() - started > 30), 10000)
        try:
            guess = set(conn.execute(pred.get('predicted_sql') or '').fetchall())
            truth = set(conn.execute(row['query']).fetchall())
            vals[qid] = int(guess == truth)
        except Exception:
            vals[qid] = 0
        finally:
            conn.close()
    spider_unified[family] = vals
    print('Spider unified', family, sum(vals.values()), '/958', flush=True)

# ---------- Spider visible scope ----------
spider_vis_orig, spider_vis_unified = {}, {}
spider_conns, spider_catalogs = {}, {}
for qid in spider_qids:
    # one DB connection per question; catalogs from common
    pred = flash_spider[f'q{int(qid):04d}__oracle']
    db = pred['db_id']
    path = SPIDER / 'database' / db / f'{db}.sqlite'
    if db not in spider_conns or db not in spider_catalogs:
        conn = sqlite3.connect(path.resolve().as_uri() + '?mode=ro&immutable=1', uri=True, cached_statements=0)
        conn.execute('PRAGMA query_only=ON')
        spider_conns[db] = conn
        spider_catalogs[db] = load_catalog(conn)
for family in spider_families:
    for qid in spider_qids:
        variant = vby[f'q{int(qid):04d}__{family}']
        pred = flash_spider[f'q{int(qid):04d}__{family}']
        db = pred['db_id']
        shown = {c.casefold() for c in variant['schema_columns']}
        tables = {c.split('.', 1)[0] for c in shown}
        tables.update(m.group(1).casefold() for line in variant['schema_text'].splitlines()
                      if (m := TABLE_ONLY.fullmatch(line.strip())))
        hidden = []
        audit = None
        if spider_orig[family][qid] or spider_unified[family][qid]:
            audit = safe_explain(spider_conns[db], spider_catalogs[db], pred.get('predicted_sql') or '')
            hidden = [c for c in audit['physical_reads'] if c.casefold() not in shown]
            hidden_tables = [t for t in audit['table_only_reads'] if t.casefold() not in tables]
        else:
            hidden_tables = []
        v_orig = int(bool(spider_orig[family][qid] and audit and audit['compile_ok'] and not hidden and not hidden_tables))
        v_uni = int(bool(spider_unified[family][qid] and audit and audit['compile_ok'] and not hidden and not hidden_tables))
        spider_vis_orig.setdefault(family, {})[qid] = v_orig
        spider_vis_unified.setdefault(family, {})[qid] = v_uni
    print('Spider visible', family, sum(spider_vis_orig[family].values()), sum(spider_vis_unified[family].values()), flush=True)

# write Spider per-question
spider_out = OUT / 'flash_spider_per_question.csv'
with spider_out.open('w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['model','dataset','question_id','db_id','family','original_ex','original_visible_ex','unified_ex','unified_visible_ex'])
    for family in spider_families:
        for qid in spider_qids:
            p = flash_spider[f'q{int(qid):04d}__{family}']
            w.writerow(['deepseek-v4-flash','Spider',qid,p['db_id'],family,spider_orig[family][qid],
                        spider_vis_orig[family][qid],spider_unified[family][qid],spider_vis_unified[family][qid]])

# summary
summary = {'model':'deepseek-v4-flash','model_version':'DeepSeek-V4.1-Flash-1214','BIRD':{},'Spider':{}}
for family in bird_families:
    summary['BIRD'][family] = {
        'n':761,'ordinary':sum(bird_scores[family].values()),'ordinary_pct':100*sum(bird_scores[family].values())/761,
        'visible':sum(bird_vis[family].values()),'visible_pct':100*sum(bird_vis[family].values())/761}
for family in spider_families:
    summary['Spider'][family] = {
        'n':958,
        'original_ordinary':sum(spider_orig[family].values()),'original_ordinary_pct':100*sum(spider_orig[family].values())/958,
        'original_visible':sum(spider_vis_orig[family].values()),'original_visible_pct':100*sum(spider_vis_orig[family].values())/958,
        'unified_ordinary':sum(spider_unified[family].values()),'unified_ordinary_pct':100*sum(spider_unified[family].values())/958,
        'unified_visible':sum(spider_vis_unified[family].values()),'unified_visible_pct':100*sum(spider_vis_unified[family].values())/958}
summary['BIRD']['R5_minus_D1'] = {
    'ordinary_pp':sum(bird_scores['add5'].values())/761*100 - sum(bird_scores['drop1'].values())/761*100,
    'visible_pp':sum(bird_vis['add5'].values())/761*100 - sum(bird_vis['drop1'].values())/761*100}
summary['BIRD']['H5_minus_D1'] = {
    'ordinary_pp':sum(bird_scores['hardadd5'].values())/761*100 - sum(bird_scores['drop1'].values())/761*100,
    'visible_pp':sum(bird_vis['hardadd5'].values())/761*100 - sum(bird_vis['drop1'].values())/761*100}
for mode in ['original','unified']:
    summary['Spider'][f'R5_minus_D1_{mode}'] = {
        'ordinary_pp': (sum((spider_orig if mode=='original' else spider_unified)['add5'].values()) - sum((spider_orig if mode=='original' else spider_unified)['drop1'].values())) / 958 * 100,
        'visible_pp': (sum((spider_vis_orig if mode=='original' else spider_vis_unified)['add5'].values()) - sum((spider_vis_orig if mode=='original' else spider_vis_unified)['drop1'].values())) / 958 * 100}
(OUT / 'flash_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(summary, ensure_ascii=False, indent=2))
