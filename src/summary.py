"""Summarize the fixed study, reading only completed and verified stages."""
from statistics import correlation
from itertools import groupby
from phase1 import OUT, SETTINGS, load, matrix, save, sha, write
from scoring import stable, ratio


def average_ranks(table):
    ranks={}
    start=1
    for _, group in groupby(sorted(table,key=table.get),key=table.get):
        group=list(group)
        for k in group:
            ranks[k]=start+(len(group)-1)/2
        start+=len(group)
    return ranks


def matched():
    dirs=[OUT/'T'/f'{id}-7-9' for id in ['0218','1109']]
    a,b=[matrix(d/'distances.csv.gz') for d in dirs]
    assert a[0]==b[0] and a[1].keys()==b[1].keys()
    assert all(max(x,y)<=2*min(x,y) for x,y in zip(a[1]['base'],b[1]['base']))
    diff=sum(x!=y for x,y in zip(a[1]['base'],b[1]['base']))
    tables=[load(d/'pairs.json') for d in dirs]
    ranks=[average_ranks({k:r['S'] for k,r in table.items()}) for table in tables]
    seq=[[t[k] for k in sorted(t)] for t in ranks]
    rho=correlation(*seq) if all(len(set(x))>1 for x in seq) else None
    results=[load(d/'result.json') for d in dirs]
    out=dict(total=len(a[0]),base_changed=diff,proportion=diff/len(a[0]),spearman=rho)
    for i,d in enumerate(dirs):
        w=results[i]['W']
        recv=tables[1-i][w]
        opt=results[1-i]['full']['S']
        out[d.name[:4]]=dict(W=w,home_savings=tables[i][w]['S'],home_net=tables[i][w]['N'],
            transferred=recv['S'],transferred_net=recv['N'],receiver_optimum=opt,
            loss=ratio(opt-recv['S'],opt))
    save(OUT/'matched.json',out)


def summarize():
    for phase in ['T','H','cap11','cap13']:
        meta=load(OUT/phase/'verified.json')
        assert meta['status']=='matched' and sha(OUT/phase/'reference.csv')==meta['reference_sha256']
    rows=[]
    retention=[]
    examples=[]
    decision={}
    for tid,c in SETTINGS:
        name=f'{tid}-{c}-{c+2}'
        root=OUT/'T'/name
        labels=['T']
        if c==9: labels+=['H']
        if (root/'audit.json').exists(): labels+=['cap11','cap13']
        f=load(root/'selection.json')
        win=f['W']
        results={}
        for stage in labels:
            folder=OUT/stage/name
            r=load(folder/'result.json')
            results[stage]=r
            full=r['full']
            assert r['W']==win
            w=r['winner']
            rows.append([tid,c,r['cap'],stage,r['n_targets'],r['scored_pairs'],r['base_total'],
                full['S'],full['P'],full['N'],full['positive_share'],full['net_share'],r['n_positive'],
                w['hidden'],full['R_score'],full['G_score'],full['gap_R'],full['gap_G'],
                r['scores'][f['top2']],r.get('U'),r['test1'],r.get('test2'),r['rows_shorter'],
                r['reduced']['S'],r['reduced']['N'],r['reduced']['margins_pass'],win])
            keys,d=matrix(folder/'distances.csv.gz')
            a,b=win.split('+')
            def delta(i):
                return d[a][i]+d[b][i]-d['base'][i]-d[win][i]
            most=keys.index(r['removed'])
            least=min(range(len(keys)),key=lambda i:(delta(i),keys[i]))
            for kind,i in [('deletion',most),('minimum',least)]:
                examples.append([tid,c,r['cap'],stage,kind,keys[i],a,b,d['base'][i],d[a][i],
                                 d[b][i],d[win][i],delta(i)])
        if c==9:
            decision[tid]=all(results[s]['test1'] for s in ['T','H'])
        if 'cap13' in labels:
            status=stable(results['T'],{m:results[f'cap{m}'] for m in (11,13)})
            for stage in ['cap11','cap13']:
                nine=load(root/'pairs.json')
                table=load(OUT/stage/name/'pairs.json')
                for k in sorted(table):
                    row=[tid,results[stage]['cap'],k,k==win,status if k==win else None]
                    for stat in ('S','P','N'):
                        v=nine[k][stat]
                        x=table[k][stat]
                        row.extend([v,x,x/v if v>0 else None])
                    retention.append(row)
    assert set(decision)=={'0038','1461'}
    save(OUT/'decision.json',dict(primary=decision,proceed=all(decision.values())))
    write(OUT/'summary.csv','id,C,M,stage,n,pairs,base_steps,S,P,N,positive_share,net_share,positive_count,hidden_count,R,G,gap_R,gap_G,top_two_T,U,test1,test2,shorter,deleted_S,deleted_N,deleted_margins_pass,W',rows)
    write(OUT/'retention.csv','id,M,pair,is_W,stable_W,S9,S,S_fraction,P9,P,P_fraction,N9,N,N_fraction',retention)
    write(OUT/'examples.csv','id,C,M,stage,kind,target,A,B,d0,dA,dB,dAB,Delta',examples)
    matched()


if __name__=='__main__':
    summarize()
