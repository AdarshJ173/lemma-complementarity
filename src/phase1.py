"""Execute one preregistered stage. Stop on any discrepancy with the blind checker."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import time

from checker import blinded, compare_files, verify_rows
from jobs import audit_union, jobs_for, measure
from manifests import PLAN, ROOT, write
from preflight import read
from scoring import evaluate, pair_report, savings, select

REF = Path('opus_reference')
sys.path.insert(0, str(REF.resolve()))
from phase1check import rules as independent

OUT = Path('phase1/run')
SETTINGS = [(tid, c) for f, c in PLAN for tid in f.split('+')]


def save(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=2, allow_nan=False)+'\n')


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *map(str, args)]).decode().strip()


def check_scores(keys, base, distances, scores, f, result, reports, stage):
    """Use Opus's implementation to audit arithmetic on the full C++ output."""
    d = {k: dict(zip(keys, v, strict=True)) for k,v in distances.items()}
    ev = independent.Evaluation(keys,dict(zip(keys,base)),
                                {k:v for k,v in d.items() if '+' not in k},
                                {k:v for k,v in d.items() if '+' in k})
    assert scores == ev.singles_scores() | ev.pair_scores()
    if stage == 'T':
        ref = independent.select(ev)
        for k in ['W','R','G','R_list','G_list']:
            assert f[k] == ref[k], k
        assert (f['top2'], f['top4'], f['ties']) == (ref['U_pair'], ref['R4'], ref['W_ties'])
    for p,row in reports.items():
        assert row['histogram'] == ev.histogram(p)
        assert row['hidden'] == ev.hidden_only_count(p)
    w = f['W']
    r, g = ([f[k]] if stage=='cap' else f[k+'_list'] for k in ['R','G'])
    check = independent.test1(ev,w,r,g,20 if stage=='H' else 5)
    assert check['pass'] == result['test1']
    assert check['reduced']['removed'] == result['removed']
    assert check['full']['positive_count'] == result['n_positive']
    for part in ('full','reduced'):
        for our, their in [('S','S_W'),('P','P'),('N','N'),('R_score','S_R'),('G_score','S_G'),
                           ('R','R_best'),('G','G_best'),('margins_pass','thresholds_pass')]:
            assert result[part][our] == check[part][their], (part,our)
    if stage!='cap':
        cert=independent.test2(ev,w)
        assert (result['test2'],result['U']) == (cert['pass'],cert['U'])


def write_matrix(path, keys, base, ds):
    buf = io.StringIO()
    writer = csv.writer(buf,lineterminator='\n')
    writer.writerow(['job',*keys])
    writer.writerow(['base',*base])
    for job, row in ds.items():
        writer.writerow([job,*row])
    path.write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))


def matrix(path):
    with gzip.open(path,'rt') as f:
        rows=csv.reader(f)
        return next(rows)[1:], {r[0]:list(map(int,r[1:])) for r in rows}


def one(stage, tid, c, m, folder):
    setting=f'{tid}-{c}-{c+2}'
    home=ROOT/setting
    src=OUT/'T'/setting
    dst=folder/setting
    dst.mkdir()
    pool=list(read(home/'pool.csv'))
    tasks=read(home/('H.csv' if stage=='H' else 'T.csv'))
    keys=list(tasks)
    f=None if stage=='T' else load(src/'selection.json')
    audit=load(src/'audit.json') if stage=='cap' else None
    jobs=jobs_for(stage,pool,f,audit)
    start=time.monotonic()
    base,ds=measure(tid,m,pool,keys,jobs)
    elapsed=time.monotonic()-start
    if stage!='cap':
        assert base==[int(v['d0']) for v in tasks.values()]
        assert all(min(row)>1 for row in ds.values())
    else:
        for earlier in (['T'] if m==11 else ['T','cap11']):
            oldkeys,old=matrix(OUT/earlier/setting/'distances.csv.gz')
            assert oldkeys==keys
            for k,v in {'base':base,**ds}.items():
                assert all(a<=b for a,b in zip(v,old[k],strict=True)), (k,m)
    saved=savings(base,ds)
    scores={k:sum(v) for k,v in saved.items()}
    if stage=='T':
        f=select(pool,scores)
        save(dst/'selection.json',f)
    res=evaluate(keys,saved,f,stage)
    reports={k:pair_report(base,saved,k,scores) for k in ds if '+' in k}
    check_scores(keys,base,ds,scores,f,res,reports,stage)
    res.update(base_total=sum(base), scored_pairs=len(reports), scores=scores,
               winner=reports[f['W']], cap=m, rows_shorter=sum(
                   b<int(row['d0']) for b,row in zip(base,tasks.values())))
    save(dst/'result.json',res)
    save(dst/'pairs.json',reports)
    write_matrix(dst/'distances.csv.gz',keys,base,ds)
    sample=verify_rows(tid,c,m,stage,keys,ds,saved,f)
    return list(blinded(tid,c,m,stage,keys,base,ds,sample)),round(elapsed,4)


def audit_sets(folder):
    for tid,c in SETTINGS:
        if tid in ('0038','1461'): continue
        dst=folder/f'{tid}-7-9'
        partner={'1109':'0218','0218':'1109'}.get(tid)
        other=load(folder/f'{partner}-7-9/selection.json')['W'] if partner else None
        pos={k:v['P'] for k,v in load(dst/'pairs.json').items()}
        chosen=audit_union(tid,load(dst/'selection.json'),load(dst/'result.json')['scores'],pos,other)
        save(dst/'audit.json',chosen)


def main(label):
    if not __debug__: raise RuntimeError('enable assertions')
    git('diff','--exit-code','7e78ec3','--','PREREGISTRATION.md')
    git('diff','--exit-code','cce8d02','--',ROOT)
    git('diff','--exit-code','4a952bb','--',REF)
    subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=ROOT,check=True)
    for prev in {'T':[], 'H':['T'], 'cap11':['T'], 'cap13':['T','cap11']}[label]:
        prior=OUT/prev
        assert load(prior/'verified.json')['status']=='matched'
        assert not git('status','--porcelain','--',prior)
        git('ls-files','--error-unmatch',prior/'verified.json')
    for mode in ['proofs','direct']:
        compare_files(Path(f'build/expected/{mode}.csv'),Path(f'build/received/{mode}.csv'))
    folder=OUT/label
    folder.mkdir(parents=True,exist_ok=False)
    stage='cap' if label.startswith('cap') else label
    checks=[]
    timings={}
    start=time.monotonic()
    for tid,c in SETTINGS:
        if (stage=='H' and c!=9) or (stage=='cap' and tid in ('0038','1461')): continue
        m=int(label[3:]) if stage=='cap' else c+2
        rows,t=one(stage,tid,c,m,folder)
        checks.extend(rows)
        timings[f'{tid}-{c}-{m}']=t
        print(label,tid,c,m,len(rows),'check rows',t,'s measurement',flush=True)
    if label=='T': audit_sets(folder)
    req=folder/'queries.csv'
    expected=Path('build/expected')/(label+'.csv')
    actual=folder/'reference.csv'
    write(req,'row_id,theory,cap,target,a,b',(q for q,a in checks))
    write(expected,'row_id,d0,dA,dB,dAB',(a for q,a in checks))
    subprocess.run([sys.executable,REF/'check_phase1.py','distances',req,actual],check=True)
    count=compare_files(expected,actual)
    save(folder/'verified.json',dict(status='matched',rows=count,
         implementation=git('rev-parse','HEAD'),executable_sha256=sha(Path('build/measure')),
         total_seconds=round(time.monotonic()-start,3),measure_seconds=timings,
         queries_sha256=sha(req),reference_sha256=sha(actual)))
    print('Matched',count,'blind rows for',label)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=['T','H','cap11','cap13'])
    main(parser.parse_args().stage)
