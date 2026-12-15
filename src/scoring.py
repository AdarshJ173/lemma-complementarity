"""Phase 1 v1. Pure functions on integer vectors, with no data-loading side effects."""
from collections import Counter
from itertools import combinations


def ratio(n, d):
    return n / d if d else None


def pairs(keys):
    return ['+'.join(p) for p in combinations(sorted(keys), 2)]


def best(keys, scores):
    return min(keys, key=lambda k: (-scores[k], k))


def select(singles, scores):
    """Choose W and comparator domains once, on T only."""
    order = sorted(singles, key=lambda k: (-scores[k], k))
    if len(order) < 7:
        raise ValueError('too few singles for the top-six comparison')
    full = pairs(order)
    def top(k):
        return pairs(x for x in order if scores[x] >= scores[order[k-1]])
    r = top(6)
    leaders = {k for k in order if scores[k] == scores[order[0]]}
    g = [p for p in full if leaders.intersection(p.split('+'))]
    w = best(full, scores)
    return dict(W=w, R=best(r, scores), G=best(g, scores), R_list=r, G_list=g,
                top4=best(top(4), scores), top2=pairs(order[:2])[0],
                ties=[p for p in full if scores[p] == scores[w]])


def savings(base, distances):
    if not base or any(x < 1 for x in base):
        raise ValueError('invalid base')
    for k, row in distances.items():
        if len(row) != len(base) or any(d < 1 or d > b for b, d in zip(base, row)):
            raise ValueError(f'invalid distance for {k}')
        if '+' in k:
            a, b = k.split('+')
            if any(z > min(x, y) or (z == 1 and min(x,y) > 1)
                   for x, y, z in zip(distances[a], distances[b], row)):
                raise ValueError(f'invalid pair distance for {k}')
    return {k: [b-d for b, d in zip(base, row)] for k, row in distances.items()}


def interaction(saved, pair):
    a, b = pair.split('+')
    return [z-x-y for z,x,y in zip(saved[pair], saved[a], saved[b], strict=True)]


def compare(s, p, n, r, g):
    # Strict 15% share, inclusive 5% gaps. No ratio rounding.
    return (s > 0 and 20*p > 3*s and n > 0 and
            20*(s-r) >= s and 20*(s-g) >= s)


def evaluate(keys, saved, frozen, stage):
    if stage not in ('T', 'H', 'cap') or not keys or len(set(keys)) != len(keys):
        raise ValueError('invalid stage or target list')
    w = frozen['W']
    delta = interaction(saved, w)
    if any(len(v) != len(keys) for v in saved.values()):
        raise ValueError('distance row count mismatch')
    positive = [max(x,0) for x in delta]
    drop = min(range(len(keys)), key=lambda i: (-delta[i], -saved[w][i], keys[i]))
    count = sum(x > 0 for x in delta)
    minimum = max(20 if stage == 'H' else 5, (len(keys)+99)//100)
    lists = {b: ([frozen[b]] if stage=='cap' else frozen[b+'_list']) for b in ('R','G')}
    totals = {k:sum(v) for k,v in saved.items()}

    def summary(remove):
        scores = totals if not remove else {k:v-saved[k][drop] for k,v in totals.items()}
        p = sum(positive) - (positive[drop] if remove else 0)
        n = sum(delta) - (delta[drop] if remove else 0)
        r, g = (best(lists[b], scores) for b in ('R','G'))
        s = scores[w]
        return dict(S=s, P=p, N=n, positive_share=ratio(p,s), net_share=ratio(n,s),
                    R=r, G=g, R_score=scores[r], G_score=scores[g],
                    raw_R=s-scores[r], raw_G=s-scores[g],
                    gap_R=ratio(s-scores[r],s), gap_G=ratio(s-scores[g],s),
                    margins_pass=compare(s,p,n,scores[r],scores[g]))

    full, reduced = summary(False), summary(True)
    result = dict(W=w, full=full, reduced=reduced, removed=keys[drop],
                  n_positive=count, minimum=minimum, n_targets=len(keys),
                  test1=(count >= minimum and full['margins_pass'] and reduced['margins_pass']))
    for b in ('R','G'):
        result['fixed_'+b] = totals[frozen[b]]
        result['size_'+b] = len(lists[b])
    for name, values in [('P',positive),('S',saved[w])]:
        for k in (1,5):
            result[f'top{k}_{name}'] = ratio(sum(sorted(values,reverse=True)[:k]),sum(values))
    if stage != 'cap':
        singles = sorted((k for k in totals if '+' not in k), key=lambda k:(-totals[k],k))
        u = sum(totals[k] for k in singles[:2])
        result.update(U=u, excess=totals[w]-u, test2=totals[w]>u)
    return result


def pair_report(base, saved, pair, totals):
    a,b = pair.split('+')
    delta = interaction(saved,pair)
    singles = [k for k in totals if '+' not in k]
    ranks = [1+sum(totals[k]>totals[x] for k in singles) for x in (a,b)]
    s = totals[pair]
    p = sum(max(v,0) for v in delta)
    n = sum(delta)
    assert n == s-totals[a]-totals[b]
    return dict(pair=pair, S=s, P=p, N=n, positive_share=ratio(p,s), net_share=ratio(n,s),
                histogram=dict(Counter(delta)), targets=len(base), ranks=ranks,
                bottom_half=max(ranks)>len(singles)//2, compression=ratio(s,sum(base)),
                hidden=sum(x==y==0 and z>0 for x,y,z in zip(saved[a],saved[b],saved[pair])))


def stable(initial, checks):
    if not initial['test1'] or set(checks) != {11,13}:
        return None
    return all(r['test1'] and all(5*r['full'][q]>=4*initial['full'][q] for q in ('S','P','N'))
               for r in checks.values())
