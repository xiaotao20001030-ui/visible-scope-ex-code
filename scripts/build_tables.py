import csv,json,sys
from pathlib import Path
ROOT=Path(sys.argv[1])
def read(path): return list(csv.DictReader((ROOT/path).open()))
names=['Qwen3-0.6B','Coder-1.5B','Llama-3B','Coder-7B']
models=['qwen3_0_6b','qwen2_5_coder_1_5b','llama3_2_3b','qwen2_5_coder_7b']
short={'oracle':'O','add5':'R+5','hardadd5':'H+5','drop1':'D-1','add10':'R+10','add20':'R+20','add50':'R+50'}
means={(r['slice'],r['model'],r['arm'],r['metric']):r for r in read('dose/means.csv')+read('scale/means.csv')}
cons=read('dose/contrasts.csv')+read('scale/contrasts.csv')
sp=read('spider/summary.csv')
def tbl(file,cap,label,alignment,rows,wide=False,small=True):
 env='table*' if wide else 'table'
 s=[r'\begin{'+env+r'}[t]',r'\caption{'+cap+'}',r'\label{'+label+'}',r'\centering', r'\small' if small else '',r'\setlength{\tabcolsep}{3.0pt}',r'\begin{tabular}{'+alignment+'}',r'\toprule']
 for i,r in enumerate(rows):
  if r is None:s.append(r'\midrule')
  else:s.append(' & '.join(map(str,r))+r' \\')
  if i==0:s.append(r'\midrule')
 s.extend([r'\bottomrule',r'\end{tabular}',r'\end{'+env+'}'])
 Path(file+'.tex').write_text('\n'.join(s)+'\n')
tbl('setup','Evaluation panels. Counts are questions per model.','tab:setup','lrl',[
 ['Panel','Items','Models'],['BIRD exact dose',761,'Qwen3, Coder, Llama, 7B'],['Spider exact dose',958,'Qwen3, Coder, Llama'],
 ['BIRD dose grid','1,534','Qwen3, Coder'],['BIRD top-K (A/B)','767 each','Qwen3, Coder, Llama'],['BIRD fixed slot',548,'Qwen3, Coder'],['BIRD token cap',767,'7B Coder'],['Frozen retry',120,'Qwen3, Coder']])
def rates(a,b,n):
 return [str(a),str(b),f'{100*a/n:.2f}',f'{100*b/n:.2f}',f'{100*(a-b)/n:.2f}',f'{100*(a-b)/a:.1f}']
rows=[['Dataset','Model','Arm','Ord. n','Vis. n','EX','VS-EX','Gap','Leak']]
for j,m in enumerate(models):
 rr=[]
 for arm in short:
  key=('main',m,arm)
  if (*key,'ordinary') not in means:continue
  a,b=[int(means[*key,s]['correct']) for s in ['ordinary','visible']]
  rr.append(['BIRD' if j==0 and arm=='oracle' else '',names[j] if arm=='oracle' else '',short[arm],*rates(a,b,761)])
 rows.extend(rr)
rows.append(None)
for j,m in enumerate(models[:3]):
 a,b=[r for r in sp if r['model']==m and r['scorer']=='original']
 for arm in ['oracle','add5','drop1']:
  rows.append(['Spider' if j==0 and arm=='oracle' else '',names[j] if arm=='oracle' else '',short[arm],*rates(int(a[arm]),int(b[arm]),958)])
tbl('counts','Scope reduces credit most in D-1. BIRD uses 761 items per arm and Spider (original scorer) uses 958. EX and VS-EX are percentages, gap is in percentage points and Leak is the percentage of ordinary successes excluded. The compliant share among ordinary successes is 100 minus Leak.','tab:counts','lllrrrrrr',rows,True)
def ci_number(value):
 number=f'{float(value):.2f}'
 left,right=number.split('.')
 return r'\makebox[1.8em][r]{'+left.replace('-', '−')+'}.'+right
def ci_value(value):
 d,l,h=value
 direction='+' if float(d)>0 else ''
 point=ci_number(d)
 if direction:
  point=point.replace(']{',']{+',1)
 return point+' ['+ci_number(l)+', '+ci_number(h)+']'
def fmt(d,l,h):return f'{float(d):+.2f} [{float(l):.2f}, {float(h):.2f}]'
def pv(p):
 p=float(p)
 return r'<.001' if p<.001 else f'{p:.3f}'
rows=[['Comparison','Model','Ordinary EX [95\\% CI]','p','VS-EX [95\\% CI]','p']]
for lhs,rhs in [('add5','drop1'),('hardadd5','drop1'),('add5','hardadd5')]:
 for j,m in enumerate(models):
  x,y=[next(r for r in cons if r['slice']=='main' and r['model']==m and r['lhs']==lhs and r['rhs']==rhs and r['metric']==s) for s in ('ordinary','visible')]
  rows.append([f'BIRD {short[lhs]} − {short[rhs]}' if j==0 else '',names[j],ci_value((x['delta'],x['low'],x['high'])),pv(x['p']),ci_value((y['delta'],y['low'],y['high'])),pv(y['p'])])
rows.append(None)
for j,m in enumerate(models[:3]):
 x,y=[r for r in sp if r['model']==m and r['scorer']=='original']
 rows.append(['Spider R+5 − D-1' if j==0 else '',names[j],ci_value((x['delta_pp'],x['ci95_lo'],x['ci95_hi'])),pv(x['exact_mcnemar_p']),ci_value((y['delta_pp'],y['ci95_lo'],y['ci95_hi'])),pv(y['exact_mcnemar_p'])])
tbl('effects','Paired differences in percentage points. Positive favors the first arm. Intervals resample databases. Exact McNemar tests use paired question outcomes. BIRD uses 761 items and Spider uses 958.','tab:effects','llrrrr',rows,True)
control_scores=json.loads((ROOT/'controls/summary.json').read_text())
control_rows=[['Comparison','Effect [95\\% CI]','p']]
for key,label in [
 ('e3/qwen3_0_6b','E3, Qwen3'),
 ('e3/qwen2_5_coder_1_5b','E3, Coder'),
 ('pruning/qwen3_0_6b','Pruning, Qwen3'),
 ('pruning/qwen2_5_coder_1_5b','Pruning, Coder'),
 ('targeted_minus_retry/pooled','Targeted vs. retry'),
]:
 score=control_scores[key]
 control_rows.append([label,ci_value((score['delta_pp'],*score['paper_ci95_pp'])),pv(score['exact_mcnemar_p']).lstrip('0')])
control_rows.extend([None,['Order margins','±1.50 / ±2.22','']])
tbl('controls','Ordinary EX changes in pp. E3 and pruning intervals use the archived paired question bootstrap. Frozen retry uses paired database resampling.','tab:controls','lrr',control_rows)
tbl('threats','Threats to validity and scope of mitigation.','tab:threats','p{.16\\columnwidth}p{.37\\columnwidth}p{.37\\columnwidth}',[
 ['Threat','Mitigation','Residual'],['Model size','Three compact generators and same-family 7B Coder.','One matched family with fixed decoding.'],['Linker','One frozen neural ranker, BM25 at matched budgets.','Other neural rankers may respond differently.'],['Databases','Paired database bootstrap and question-level tests.','BIRD has 11 databases and dose slices have fewer.'],['Selection','Select column budgets on A, evaluate frozen choices on B.','GRAST checkpoint selected on BIRD dev.'],['Reference noise','Same reference in each pair and two Spider scorers.','One snapshot can credit accidental agreement.']])
rows=[['Model','First','Second','EX gains/losses','VS gains/losses']]
for j,m in enumerate(models):
 for i,(a,b) in enumerate([('oracle','add5'),('oracle','hardadd5'),('oracle','drop1'),('add5','hardadd5'),('add5','drop1'),('hardadd5','drop1')]):
  q=sorted([r for r in cons if r['slice']=='main' and r['model']==m and r['lhs']==a and r['rhs']==b],key=lambda r:r['metric'])
  rows.append([names[j] if i==0 else '',short[a],short[b],*[r['wins']+'/'+r['losses'] for r in q]])
tbl('app-pairs','Full BIRD main-panel discordances (761 questions). Gains favor the first displayed arm.','tab:app-pairs','lllrr',rows)
rows=[['Model','Dose','Ordinary','Visible','Ord. vs D-1','Vis. vs D-1']]
for j,m in enumerate(models[:2]):
 for i,a in enumerate(['oracle','add5','add10','add20','add50','drop1']):
  counts=[int(means['unsat50',m,a,s]['correct']) for s in ('ordinary','visible')]
  d=[int(means['unsat50',m,'drop1',s]['correct']) for s in ('ordinary','visible')]
  rows.append([names[j] if i==0 else '',short[a],*counts,*[f'{100*(x-y)/941:+.2f}' for x,y in zip(counts,d)]])
tbl('app-dose','Nested additions on 941 nonsaturated BIRD items. Counts and differences from drop-1 in pp.','tab:app-dose','llrrrr',rows)
rows=[['Model','Scorer','O','R+5','D-1','Ord. gap','Vis. gap']]
for j,m in enumerate(models[:3]):
 for scorer in ['original','unified']:
  x,y=[r for r in sp if r['model']==m and r['scorer']==scorer]
  rows.append([names[j] if scorer=='original' else '',scorer,*[x[a]+'/'+y[a] for a in ['oracle','add5','drop1']],f"{float(x['delta_pp']):.2f}",f"{float(y['delta_pp']):.2f}"])
tbl('app-spider','Spider paired scorer comparison. Counts are ordinary/visible. Gaps are R+5 minus D-1 in pp.','tab:app-spider','llrrrrr',rows,True)
