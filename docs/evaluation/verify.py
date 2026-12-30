"""Run from the integrated checkout. Charts require matplotlib."""
import csv,json
from pathlib import Path
from collections import Counter
import matplotlib.pyplot as plt
p=Path(__file__).resolve().parent
def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))
w=read(p/'workflows.csv')
s=json.loads((p/'summary.json').read_text())
g=read(p.parent/'gemini/validator_comparison.csv')
r=read(p.parent/'retrieval/per_query.csv')
assert len(w)==len(g)==15 and len(r)==216
assert len(set(x['id'] for x in w))==15
assert {x['id'] for x in w}=={x['id'] for x in g}
for stage,counts in s['stage_results'].items():
    assert Counter(x[stage] for x in w)==Counter(counts)
for x in w:
    assert sum(x[k]=='PASS' for k in s['stage_results'])==int(x['passed_checks'])
    y,=[y for y in r if y['id']==x['id'] and y['mode']=='hybrid']
    assert x['first_relevant_rank']==y['first_rank']
assert sum(int(x['passed_checks']) for x in w)==147
assert Counter(x['first_relevant_rank'] for x in w)==Counter({'1':7,'2':1,'3':1,'4':1,'5':2,'':3})
for prefix,t,f in [('original',185,27),('improved',209,0)]:
    assert sum(int(x[prefix+'_total']) for x in g)==t
    assert sum(int(x[prefix+'_unsupported']) for x in g)==f
    assert all(int(x[prefix+'_total'])==sum(int(x[prefix+'_'+k]) for k in ['exact','supported','unsupported']) for x in g)
print('Workflow, retrieval rank and citation totals verified')
def chart(name,title,labels,values,series):
    fig,ax=plt.subplots(figsize=(9,3.8),layout='constrained')
    left=[0]*len(labels)
    for nums,label,color in zip(values,series,['#006d68','#446697','#b74e29']):
        bars=ax.barh(labels,nums,left=left,label=label,color=color,height=.57)
        ax.bar_label(bars,labels=[str(v) if v else '' for v in nums],label_type='center',color='white',weight='bold')
        left=[a+b for a,b in zip(left,nums)]
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(title,loc='left',pad=16,size=15,weight='bold')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.05),ncol=3,frameon=False)
    fig.savefig(p/(name+'.png'),dpi=180)
    plt.close(fig)
chart('workflows','Where the first labeled result appeared',['Click','HTTPX','Jinja'],
      [[sum(x['first_relevant_rank'] in ranks and x['repository']==repo for x in w) for repo in ['click','httpx','jinja']] for ranks in [{'1'},{'2','3','4','5'},{''}]],
      ['Rank 1','Ranks 2–5','No hit in top 10'])
chart('citations','Citation entries before and after splitting grouped references',['Original · 185','Updated · 209'],
      [[sum(int(x[a+'_'+k]) for x in g) for a in ['original','improved']] for k in ['exact','supported','unsupported']],
      ['Exact match','Supported range','Unsupported'])
