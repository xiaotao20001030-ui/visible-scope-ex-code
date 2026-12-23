#!/usr/bin/env python3
import csv, json
from collections import defaultdict
from pathlib import Path
OUT=Path('scoring_output')
rows=[]
def read(name):
    p=OUT/name
    if not p.exists(): return []
    return list(csv.DictReader(p.open(encoding='utf-8')))
for r in read('flash_or_local_panels_per_question.csv'):
    rows.append({'dataset':'BIRD','panel':r['panel'],'model':r['model'],'arm':r['family'],
                 'n':1,'ordinary':int(r['ordinary_ex']),'visible':int(r['visible_ex']),'scorer':'official'})
for r in read('extra_panels_per_question.csv'):
    m=r.get('model') or ''
    rows.append({'dataset':'BIRD','panel':r['panel'],'model':m,'arm':r['family'],
                 'n':1,'ordinary':int(r['ordinary_ex']),'visible':int(r['visible_ex']),'scorer':'official'})
for r in read('spider_hard_per_question.csv'):
    rows.append({'dataset':'Spider','panel':'Spider BM25 hard','model':r['model'],'arm':'H+5',
                 'n':1,'ordinary':int(r['original_ex']),'visible':int(r['original_visible']),'scorer':'original',
                 'ordinary_unified':int(r['unified_ex']),'visible_unified':int(r['unified_visible'])})
group=defaultdict(lambda: {'n':0,'ordinary':0,'visible':0,'ordinary_unified':0,'visible_unified':0})
for r in rows:
    key=(r['dataset'],r['panel'],r['model'],r['arm'],r['scorer'])
    g=group[key]; g['n']+=1; g['ordinary']+=r['ordinary']; g['visible']+=r['visible']
    g['ordinary_unified']+=r.get('ordinary_unified',0); g['visible_unified']+=r.get('visible_unified',0)
out=[]
for (dataset,panel,model,arm,scorer),g in sorted(group.items()):
    out.append({'dataset':dataset,'panel':panel,'model':model,'arm':arm,'scorer':scorer,
                'n':g['n'],'ordinary_pct':100*g['ordinary']/g['n'],'visible_pct':100*g['visible']/g['n'],
                'ordinary_unified_pct':100*g['ordinary_unified']/g['n'] if g['ordinary_unified'] else None,
                'visible_unified_pct':100*g['visible_unified']/g['n'] if g['visible_unified'] else None})
OUT.mkdir(exist_ok=True)
(OUT/'panel_summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
with (OUT/'panel_summary.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out),'groups')
for r in out: print(r)
