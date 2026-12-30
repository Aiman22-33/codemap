"""From the CodeMap root, run without flags for local checks. --send authorizes Gemini."""
import argparse, csv, hashlib, json, os, re, sqlite3, statistics, sys, time
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

sys.path.insert(0,str(Path.cwd()))
from codemap.explanation import explain_symbol
from codemap.prompt_builder import build_explanation_prompt
from codemap.llm_explanation import DEFAULT_MODEL, generate_ai_explanation
from codemap.security import ensure_safe_for_external_api

IDS='C01 C06 C11 C15 C24 H01 H06 H11 H17 H21 J01 J06 J11 J15 J21'.split()
BASE=Path('/content')
SHA='da00028118877e5dcaffa589b817fd31edbcd2353934a36d74ff31b4e6a0afd5'
HEADINGS=['Purpose','How It Works','Dependencies','Callers','Limitations']

def write(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    tmp.replace(path)

def screen(x):
    if isinstance(x,str): ensure_safe_for_external_api(x)
    elif isinstance(x,dict):
        for k,v in x.items():
            screen(k)
            screen(v)
    elif isinstance(x,(tuple,list)):
        for v in x: screen(v)

def sections(text):
    blocks=re.split(r'(?m)^##[ \t]+([^\n]+)\n?',text)
    return [h for h in HEADINGS if any(title.strip().casefold()==h.casefold() and body.strip()
        for title,body in zip(blocks[1::2],blocks[2::2]))]

def export(out,plan):
    rows=[]
    for item in plan:
        f=out/(item['id']+'.json')
        state=json.loads(f.read_text()) if f.exists() else dict(status='pending')
        assert state.get('fingerprint',item['fingerprint'])==item['fingerprint']
        row=dict(item,status=state['status'],error=state.get('error',''))
        if state['status']=='success':
            result=state['result']
            val=result['citation_validation']
            for k in ['attempts','latency_seconds','input_tokens','output_tokens','total_tokens','prompt_characters']:
                row[k]=result[k]
            for k in ['total_citations','exact_matches','supported_ranges','unsupported_citations','citation_validity','passed']:
                row[k]=val[k]
            row['sections']=len(sections(result['explanation']))
        rows.append(row)
    ok=[x for x in rows if x['status']=='success']
    n=len(ok)
    def total(k): return sum(x[k] for x in ok)
    citations=total('total_citations')
    summary=dict(planned=len(rows),successful=n,screened=len(plan),
        status_counts={s:sum(x['status']==s for x in rows) for s in sorted(set(x['status'] for x in rows))},
        success_pct_of_plan=100*n/len(rows),citation_checks_passed=total('passed'),
        unique_citations_summed_per_response=citations,unsupported=total('unsupported_citations'),
        exact_pct=100*total('exact_matches')/citations if citations else None,
        validity_pct=100*(total('exact_matches')+total('supported_ranges'))/citations if citations else None,
        five_nonempty_headings=sum(x['sections']==5 for x in ok),
        mean_success_seconds=statistics.mean(x['latency_seconds'] for x in ok) if n else None,
        successes_with_retries=sum(x['attempts']>1 for x in ok),
        factual_accuracy='unassessed',model=DEFAULT_MODEL)
    for k in ['input_tokens','output_tokens','total_tokens']:
        summary[k]=sum(x[k] for x in ok if x[k] is not None)
    summary['responses_missing_usage']=sum(x['total_tokens'] is None for x in ok)
    write(out/'summary.json',summary)
    with (out/'metrics.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        w.writeheader()
        w.writerows(rows)
    with ZipFile(out/'metrics.zip','w',ZIP_DEFLATED) as z:
        for name in ['metrics.csv','summary.json']: z.write(out/name,name)
    print(json.dumps(summary,indent=2),out/'metrics.zip')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--send',action='store_true',help='Authorize external transmission to Gemini')
    parser.add_argument('--retry-failed',action='store_true')
    args=parser.parse_args()
    raw=(BASE/'evaluation_dataset/queries_heldout_frozen.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SHA
    questions={q['id']:q for q in json.loads(raw)}
    plan=[]
    evidence={}
    for i in IDS:
        q=questions[i]
        t=q['relevant_symbols'][0]
        repo=q['repository']
        db=BASE/'evaluation_databases'/(repo+'.db')
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
            conn.row_factory=sqlite3.Row
            e=explain_symbol(conn,t['qualname'])
        assert e and (e['symbol'],e['file'],e['start_line'],e['end_line'])==tuple(t[k] for k in ['qualname','path','start_line','end_line']),i
        prompt,_=build_explanation_prompt(e)
        screen(e)
        screen(prompt)
        fp=hashlib.sha256((DEFAULT_MODEL+'\n'+prompt).encode()).hexdigest()
        plan.append(dict(id=i,repository=repo,category=q['category'],symbol=e['symbol'],fingerprint=fp,
            source_truncated=len(e['source'] or '')>12000,screening_passed=True))
        evidence[i]=e
        print(i,repo,e['symbol'],len(prompt),'characters',flush=True)
    print('Local checks passed for all 15 symbols.')
    if not args.send: return
    if not os.getenv('GEMINI_API_KEY'):raise RuntimeError('Missing GEMINI_API_KEY')
    drive=BASE/'drive/MyDrive'
    if not drive.is_dir():raise RuntimeError('Mount Google Drive first')
    out=drive/'CodeMap_Backups'/'gemini_v1'
    out.mkdir(parents=True,exist_ok=True)
    manifest=out/'plan.json'
    if manifest.exists():assert json.loads(manifest.read_text())==plan,'Changed prompts or model'
    else:write(manifest,plan)
    try:
        for item in plan:
            i=item['id']
            f=out/(i+'.json')
            if f.exists():
                prev=json.loads(f.read_text())
                if prev['status']=='success':continue
                if prev['status']=='in_progress':raise RuntimeError('Inspect interrupted checkpoint before repeating '+i)
                if not args.retry_failed:continue
            state=dict(item,status='in_progress')
            write(f,state)
            try:
                result=generate_ai_explanation(evidence[i],allow_external=True,max_attempts=4)
            except Exception as exc:
                code=getattr(exc,'code',None)
                state.update(status='failed',error=type(exc).__name__+' '+str(code))
                write(f,state)
                print(i,state['error'],flush=True)
                break
            state.update(status='success',result=result)
            write(f,state)
            print(i,'saved',result['attempts'],'attempts',flush=True)
            time.sleep(2)
    finally:
        export(out,plan)

if __name__=='__main__':main()
