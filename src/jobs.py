"""Translate frozen experiment jobs to distance requests. No automatic sweep."""
from pathlib import Path
import subprocess
from manifests import digest
from scoring import pairs


def jobs_for(stage, pool, selected=None, audit=None):
    if stage=='T':
        return sorted(pool) + pairs(pool)
    if stage=='H':
        eligible = set(selected['R_list']) | set(selected['G_list']) | {selected['W']}
        return sorted(pool) + sorted(eligible)
    if stage=='cap':
        return sorted(pool) + sorted(audit)  # Full single ranks, fixed pair union.
    raise ValueError(stage)


def audit_union(tid, frozen, scores, positive, matched_w=None):
    domain = set(positive)
    picked = {frozen[k] for k in ('W','R','G','top2')}
    if matched_w is not None:
        picked.add(matched_w)
    for metric in (scores,positive):
        picked.update(sorted(domain, key=lambda p:(-metric[p],p))[:10])
    order = lambda p:(digest(tid,7,9,'audit-'+tid,p),p)
    picked.update(sorted(domain-picked,key=order)[:10])
    if not picked.issubset(domain):
        raise ValueError('inconsistent audit pool')
    return sorted(picked)


def request(pool, targets, jobs):
    if len(set(pool))!=len(pool) or len(set(jobs))!=len(jobs):
        raise ValueError('duplicate keys')
    index = {k:i for i,k in enumerate(pool)}
    lines = [f'{len(pool)} {len(targets)} {len(jobs)+1}',*pool,*targets,'0']
    for job in jobs:
        ids = [index[k] for k in job.split('+')]
        if ids!=sorted(set(ids)) or len(ids)>2:
            raise ValueError('invalid job')
        lines.append(' '.join(map(str,[len(ids),*ids])))
    return '\n'.join(lines)+'\n'


def measure(tid, m, pool, targets, jobs, binary=Path('build/measure')):
    response = subprocess.run([str(binary),tid,str(m)],input=request(pool,targets,jobs),
                              check=True, text=True, stdout=subprocess.PIPE)
    data = [list(map(int,line.split(','))) for line in response.stdout.splitlines()]
    if len(data)!=len(jobs)+1 or any(len(row)!=len(targets) for row in data):
        raise ValueError('missing distance results')
    return data[0], dict(zip(jobs,data[1:],strict=True))
