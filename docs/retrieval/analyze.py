from pathlib import Path
import os,json,hashlib
import pandas as pd,numpy as np,matplotlib.pyplot as plt
os.chdir(Path(__file__).resolve().parent)
a=pd.read_csv('per_query.csv').set_index(['id','mode'])
r=json.load(open('rankings.json'))
assert len(r)==len(a)==len(set((x['id'],x['mode']) for x in r))==216
for x in r:
 v=a.loc[(x['id'],x['mode'])]
 g=set(map(tuple,x['gold']))
 assert v.repository==x['repository'] and len(g)==v.targets
 keys=[(y['path'],y['qualname'],y['start_line']) for y in x['results']]
 assert len(keys)==v.returned<=10
 for k in (1,5,10):
  n=len(g.intersection(keys[:k]))
  assert int(bool(n))==v[f'Hit@{k}'] and np.isclose(n/len(g),v[f'Recall@{k}'])
 assert np.isclose(next((1/i for i,y in enumerate(keys,1) if y in g),0),v['RR@10'])
a=a.reset_index()
m=['lexical','semantic','hybrid']
for group in ['overall','repository','category']:
 for _,v in pd.read_csv(group+'.csv').iterrows():
  b=a[a['mode']==v['mode']]
  if group!='overall':b=b[b[group]==v[group]]
  assert len(b)==v.n
  for c in v.index[3:]:
   val=b.latency_ms.median() if c=='median_ms' else b[{'mean_ms':'latency_ms','MRR@10':'RR@10'}.get(c,c)].mean()
   assert np.isclose(val,v[c])
b=a.pivot(index='id',columns='mode',values='Hit@10')
lost=b[b.sum(axis=1)==0].index
assert len(lost)==11
a[a.id.isin(lost)].sort_values(['id','mode']).to_csv('shared_misses.csv',index=False)
o=pd.read_csv('overall.csv').set_index('mode').loc[m]
colors=['#47659b','#00796b','#b54f25']
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'text.color':'#19304a'})
def start(title):
 f,ax=plt.subplots(figsize=(9,4.7),layout='constrained')
 ax.set_title(title,loc='left',size=16,weight='bold',pad=19)
 ax.set_axisbelow(True);ax.grid(axis='y',color='#e7edf3')
 return ax
def save(name):
 plt.savefig('charts/'+name+'.png',dpi=180);plt.close()
def bars(d,title,name,pct=True):
 ax=start(title)
 for i,t in enumerate(m):
  y=d.loc[t].values*(100 if pct else 1)
  rect=ax.bar(np.arange(len(y))+(i-1)*.26,y,.24,color=colors[i],label=t.title())
  ax.bar_label(rect,fmt='%.1f%%' if pct else ('%.3f' if name=='03_mrr' else '%.2f'),padding=3,fontsize=10)
 ax.set_xticks(range(len(d.columns)),d.columns)
 ax.set_ylim(0,110 if pct else max(d.max())*1.17)
 ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.1),frameon=False)
 save(name)
for i,t in enumerate(['Hit','Recall'],1):
 bars(o[[t+'@'+str(k) for k in (1,5,10)]],['','Questions with a labeled result (%)','Mean share of labeled symbols retrieved (%)'][i],f'0{i}_'+t.lower())
bars(o[['MRR@10']],'Mean reciprocal rank across 72 questions','03_mrr',False)
bars(o[['mean_ms','median_ms']].set_axis(['Mean','Median'],axis=1),'Search latency after warm-up (ms)','04_latency',False)
bars(a.groupby(['mode','repository'])['Hit@10'].mean().unstack().set_axis(['Click','HTTPX','Jinja'],axis=1),'Hit@10 by repository · 24 questions each','05_repositories')
ax=start('Hit@10 by question category')
d=a.groupby(['category','mode'])['Hit@10'].mean().unstack()[m].values
ax.grid(False);ax.imshow(d,cmap='GnBu',vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(3),[x.title() for x in m]);ax.set_yticks(range(5),['Architecture (15)','Error handling (15)','Exact identifier (12)','Functionality (15)','Implementation (15)'])
for (i,j),v in np.ndenumerate(d):ax.text(j,i,f'{v:.1%}',ha='center',va='center',color='white' if v>.66 else '#123040')
save('06_categories')
bars((72-o[['Hit@10']]*72).round().set_axis(['Questions without a labeled hit'],axis=1),'Top-10 misses out of 72 questions','07_misses',False)
ax=start('Search speed and top-10 coverage')
for i,t in enumerate(m):
 x=o.loc[t,'mean_ms'];y=100*o.loc[t,'Hit@10'];ax.scatter(x,y,s=125,color=colors[i]);ax.annotate(f'{t.title()}   {x:.1f} ms  /  {y:.1f}%',(x,y),xytext=(10 if i==0 else -10,0),textcoords='offset points',ha='left' if i==0 else 'right',va='center')
ax.set(xlim=(0,95),ylim=(40,85),xlabel='Mean latency (ms)',ylabel='Hit@10 (%)')
save('08_tradeoff')
print('Verified all scores and summaries')
