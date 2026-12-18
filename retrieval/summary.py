import csv,json,math
import numpy as np
from collections import defaultdict
def read(f):return list(map(json.loads,open(f)))
size={r['id']:int(r['cols']) for r in csv.DictReader(open('size.csv'))}
def ci(data):
 dbs=sorted(set(d for d,x in data))
 sums=np.array([[sum(x for d,x in data if d==db),sum(1 for d,x in data if d==db)] for db in dbs],float)
 a=np.random.default_rng(20261217).integers(len(dbs),size=(10000,len(dbs)))
 s=sums[a].sum(1)
 return (100*sums[:,0].sum()/len(data),*np.quantile(100*s[:,0]/s[:,1],[.025,.975]))
def p(v):
 u=sum(x>0 for d,x in v);w=sum(x<0 for d,x in v)
 return min(1,2*sum(math.comb(u+w,i) for i in range(min(u,w)+1))/2**(u+w))
groups=defaultdict(list)
for r in read('by_item.jsonl'):groups[r['split'],r['model'],r['k']].append(r)
with open('curves.csv','w') as f:
 w=csv.writer(f);w.writerow(['split','model','k','metric','mean','low','high','p'])
 for key,g in groups.items():
  assert len(g)==767
  a=[(r["db_id"],size[r["question_id"]]-len(r["missing"]),size[r["question_id"]]) for r in g]
  dbs=sorted(set(d for d,x,y in a))
  t=np.array([[sum(x for d,x,y in a if d==db),sum(y for d,x,y in a if d==db)] for db in dbs])
  b=t[np.random.default_rng(20261217).integers(len(dbs),size=(10000,len(dbs)))].sum(1)
  w.writerow([*key,"micro",100*t[:,0].sum()/t[:,1].sum(),*np.quantile(100*b[:,0]/b[:,1],[.025,.975]),""])
  for m in ('ordinary','visible','recall','gap'):
   a=[(r['db_id'],1-len(r['missing'])/max(1,size[r['question_id']]) if m=='recall' else r['ordinary']-r['visible'] if m=='gap' else r[m]) for r in g]
   w.writerow([*key,m,*ci(a),p(a) if m=='gap' else ''])
z=defaultdict(dict)
for r in read('per_question.jsonl'):
 assert r['visible_scope_ex']==r['scoped_execution_ex']
 z[r['budget'],r['question_id']][r['linker']]=r
with open('budget.csv','w') as f:
 w=csv.writer(f);w.writerow(['cap','metric','mean','low','high','p'])
 for cap in (128,256):
  def gap(t,m):return t['grast'][m]-t['bm25'][m]
  for m in ['ordinary_ex','visible_scope_ex','widening']:
   a=[(t['grast']['db_id'],gap(t,m) if m!='widening' else gap(t,'visible_scope_ex')-gap(t,'ordinary_ex')) for (c,q),t in z.items() if c==cap]
   assert len(a)==767
   w.writerow([cap,m,*ci(a),p(a)])
