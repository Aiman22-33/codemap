"""Run from the CodeMap checkout with python eval/run_heldout.py."""
import csv, hashlib, json, random, sqlite3, sys, time, statistics, shutil
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter

sys.path.insert(0,str(Path.cwd()))
from codemap.search import search
from codemap.embeddings import MODEL_NAME

base=Path('/content')
sha='da00028118877e5dcaffa589b817fd31edbcd2353934a36d74ff31b4e6a0afd5'
modes=['lexical','semantic','hybrid']
def key(x):
    return x['path'],x['qualname'],int(x['start_line'])

def score(gold, ranked):
    rank=next((i for i,x in enumerate(ranked[:10],1) if x in gold),None)
    scores={}
    for k in (1,5,10):
        n=len(gold.intersection(ranked[:k]))
        scores[f'Hit@{k}']=int(n>0)
        scores[f'Recall@{k}']=n/len(gold)
    scores['RR@10']=1/rank if rank else 0
    return rank,scores

def write(path,rows,fields=None):
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert score({1,2},[0,1,1])[1]['Recall@5']==0.5
    assert score({1},[])[1]['RR@10']==0
    assert score({1},[0]*9+[1])[1]['RR@10']==0.1
    assert score({1},[0]*10+[1])[0] is None
    frozen=base/'evaluation_dataset/queries_heldout_frozen.json'
    assert digest(frozen)==sha,'Frozen dataset changed'
    qs=json.loads(frozen.read_bytes())
    assert len({q['id'] for q in qs})==len(qs)==72
    assert Counter(q['repository'] for q in qs)==dict(click=24,httpx=24,jinja=24)
    assert sum(len(q['relevant_symbols']) for q in qs)==132
    rows=[]
    rankings=[]
    rng=random.Random(631)
    hashes={}
    for repo in ['click','httpx','jinja']:
        db=base/'evaluation_databases'/f'{repo}.db'
        hashes[repo]=digest(db)
        subset=[q for q in qs if q['repository']==repo]
        rng.shuffle(subset)
        with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as conn:
            conn.row_factory=sqlite3.Row
            for q in subset:
                refs=q['relevant_symbols']
                assert refs and len(set(map(key,refs)))==len(refs)
                for x in refs:
                    hits=conn.execute("""SELECT s.end_line FROM symbols s
                    JOIN files f ON f.id=s.file_id WHERE f.path=? AND
                    s.qualname=? AND s.start_line=?""",key(x)).fetchall()
                    assert len(hits)==1 and hits[0][0]==x['end_line'],(q['id'],x)
            for mode in modes:
                search(conn,'warmup query',mode=mode,limit=10)
            for i,q in enumerate(subset):
                gold=set(map(key,q['relevant_symbols']))
                j=i%3
                for mode in modes[j:]+modes[:j]:
                    t=time.perf_counter()
                    results=search(conn,q['query'],mode=mode,limit=10)
                    ms=(time.perf_counter()-t)*1000
                    ranked=list(map(key,results))
                    rank,scores=score(gold,ranked)
                    record={k:q[k] for k in ['id','repository','category','query']}
                    record.update(mode=mode,targets=len(gold),returned=len(results),
                                  first_rank=rank,latency_ms=ms,**scores)
                    rows.append(record)
                    rankings.append(dict(id=q['id'],repository=repo,mode=mode,
                        gold=sorted(gold),results=[dict(rank=n,path=x['path'],
                        qualname=x['qualname'],start_line=x['start_line'],
                        score=x['score'],label_match=key(x) in gold)
                        for n,x in enumerate(results,1)]))
        assert digest(db)==hashes[repo]
        print(repo,'complete | measured searches so far',len(rows),flush=True)
    assert len(rows)==len({(r['id'],r['mode']) for r in rows})==216
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    out=base/('CodeMap_Retrieval_'+stamp)
    out.mkdir()
    write(out/'per_query.csv',rows)
    write(out/'no_labeled_hit_at_10.csv',[r for r in rows if not r['Hit@10']],list(rows[0]))
    (out/'rankings.json').write_text(json.dumps(rankings,indent=2))
    for group in ['overall','repository','category']:
        summary=[]
        for value in sorted({r.get(group,'all') for r in rows}):
            for mode in modes:
                part=[r for r in rows if r.get(group,'all')==value and r['mode']==mode]
                line={group:value,'mode':mode,'n':len(part)}
                for field in [*scores,'latency_ms']:
                    label={'RR@10':'MRR@10','latency_ms':'mean_ms'}.get(field,field)
                    line[label]=statistics.mean(r[field] for r in part)
                line['median_ms']=statistics.median(r['latency_ms'] for r in part)
                summary.append(line)
                if group=='overall':
                    print(mode,' | '.join(f'{k}={v:.4f}' for k,v in list(line.items())[3:]))
        write(out/(group+'.csv'),summary)
    meta=dict(dataset_sha256=sha,databases_sha256=hashes,model=MODEL_NAME,
              search_sha256=digest(Path('codemap/search.py')),seed=631,
              measured=len(rows),limit=10,hybrid_weights=[1,1],warmups=9,
              labels='AI-assisted, incomplete judgments, no independent human review',
              averaging='Equal weight per query. Misses at 10 score zero.',
              matching='Repository, relative path, qualified name and start line')
    (out/'run.json').write_text(json.dumps(meta,indent=2))
    shutil.copyfile(__file__,out/'run_heldout.py')
    archive=Path(shutil.make_archive(str(out),'zip',out))
    print('Local results:',archive)
    drive=base/'drive/MyDrive/CodeMap_Backups'
    if drive.is_dir():
        copy=Path(shutil.copyfile(archive,drive/archive.name))
        assert digest(copy)==digest(archive)
        print('Verified Drive copy:',copy)
    else:
        print('Drive unavailable. Download the local ZIP before ending the session.')
if __name__=='__main__':
    main()
