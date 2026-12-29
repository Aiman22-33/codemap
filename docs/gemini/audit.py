"""python audit.py evaluation.zip evaluation_source_code.zip"""
import sys,zipfile,json,re,csv,statistics
from pathlib import Path
import matplotlib.pyplot as plt
out=Path(__file__).resolve().parent
(out/'charts').mkdir(exist_ok=True)
z,s=map(zipfile.ZipFile,sys.argv[1:])
def save(name,rows):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
audit=[];rows=[]
for item in json.loads(z.read('plan.json')):
 i=item['id'];repo=item['repository'];r=json.loads(z.read(i+'.json'))['result']
 allowed=set(r['allowed_citations'])
 def parts(t):
  p,l=t.rsplit(':',1);v=list(map(int,l.split('-')));return p,v[0],v[-1]
 src=parts(re.search(r'\[([^\]]+\.py:\d+-\d+)\]',r['explanation'])[1])
 def check(t):
  p,a,b=parts(t)
  assert 1<=a<=b<=len(s.read(repo+'/'+p).decode().splitlines())
  return 'exact' if t in allowed else 'range' if p==src[0] and src[1]<=a<=b<=src[2] else 'unsupported'
 v=r['citation_validation'];refs=set()
 for d in v['details']:
  c=d['citation'];ls=c.split(', ');states=[check(x) for x in ls];refs.update(ls)
  if d['status']=='Unsupported':
   assert len(ls)>1
   audit.append(dict(id=i,original=c,components=len(ls),checks=' | '.join(states)))
  else:assert states[0]=={'Exact match':'exact','Supported range':'range'}[d['status']]
 rows.append(dict(id=i,repository=repo,symbol=item['symbol'],original=v['total_citations'],flagged=v['unsupported_citations'],passed=int(v['passed']),normalized=len(refs),remaining=sum(check(t)=='unsupported' for t in refs),seconds=r['latency_seconds'],input=r['input_tokens'],output=r['output_tokens'],tokens=r['total_tokens']))
assert len(rows)==15 and len(audit)==27
save('citation_groups.csv',audit);save('responses.csv',rows)
stats=[]
for repo in ['click','httpx','jinja','all']:
 b=[x for x in rows if repo=='all' or x['repository']==repo]
 def total(k):return sum(x[k] for x in b)
 stats.append(dict(repository=repo,passed=total('passed'),original=total('original'),flagged=total('flagged'),valid_pct=round(100*(1-total('flagged')/total('original')),2),normalized=total('normalized'),remaining=total('remaining'),seconds=round(total('seconds')/len(b),3),input=total('input'),output=total('output'),tokens=total('tokens')))
print(stats,sum(x['components'] for x in audit))
save('repositories.csv',stats)
for field,title,unit in [('flagged','Citation groups flagged by the original validator','Groups per explanation'),('seconds','Generation time per explanation','Seconds'),('tokens','Token use per explanation','Input and output tokens combined')]:
 fig,ax=plt.subplots(figsize=(10,4),layout='constrained')
 bars=ax.bar([x['id'] for x in rows],[x[field] for x in rows],color=['#345B92']*5+['#008575']*5+['#AB572B']*5)
 ax.bar_label(bars,fmt='%.2f' if field=='seconds' else '%d',padding=3,fontsize=9)
 ax.set_ylim(0,ax.get_ylim()[1]*1.17);ax.set_ylabel(unit);ax.set_title(title,loc='left',weight='bold',pad=14)
 ax.set_xlabel('C = Click                   H = HTTPX                   J = Jinja');ax.spines[['top','right']].set_visible(False)
 fig.savefig(out/'charts'/(field+'.png'),dpi=170);plt.close(fig)
