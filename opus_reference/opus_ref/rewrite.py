"""Bounded rewrite graphs.

An equation l = r is used in both directions (l -> r and r -> l) at every
position of a term, with any substitution found by syntactic matching.  If
the target side has a variable that the matched side lacks (a "fresh"
variable), every universe term is tried for it, subject to the cap.  None of
the seven theories needs that, but lemmas or synthetic rules might.

Vertices: every term with node count <= cap (no quotient by renaming).
Edges: undirected, unweighted, deduplicated; self-loops discarded.
"""

from itertools import product

from .terms import (match, positions, replace, size, substitute, subterm,
                    universe, variables_of)


class Universe:
    def __init__(self, cap):
        self.cap = cap
        self.terms = universe(cap)
        self.index = {t: i for i, t in enumerate(self.terms)}
        self.size = [size(t) for t in self.terms]

    def __len__(self):
        return len(self.terms)


def directed_rules(equations):
    out = []
    for l, r in equations:
        out.append((l, r))
        out.append((r, l))
    return out


def rewrite_neighbours(t, equations, uni):
    """All distinct terms within the cap reachable from t in one step.
    Returns a set of terms (not indices)."""
    cap = uni.cap
    st = size(t)
    out = set()
    for lhs, rhs in directed_rules(equations):
        fresh = sorted(variables_of(rhs) - variables_of(lhs))
        for p in positions(t):
            sub = subterm(t, p)
            sigma = match(lhs, sub)
            if sigma is None:
                continue
            if not fresh:
                new_sub = substitute(rhs, sigma)
                new = replace(t, p, new_sub)
                if new != t and size(new) <= cap:
                    out.add(new)
                continue
            # fresh variables: try every universe term small enough
            base = st - size(sub)
            for choice in product(uni.terms, repeat=len(fresh)):
                s2 = dict(sigma)
                s2.update(zip(fresh, choice))
                new_sub = substitute(rhs, s2)
                if base + size(new_sub) > cap:
                    continue
                new = replace(t, p, new_sub)
                if new != t:
                    out.add(new)
    return out


def build_edges(equations, uni):
    """Set of undirected edges (i, j) with i < j."""
    edges = set()
    idx = uni.index
    for i, t in enumerate(uni.terms):
        for new in rewrite_neighbours(t, equations, uni):
            j = idx[new]
            edges.add((i, j) if i < j else (j, i))
    return edges


def adjacency(n, edges):
    adj = [[] for _ in range(n)]
    for i, j in edges:
        adj[i].append(j)
        adj[j].append(i)
    for a in adj:
        a.sort()
    return adj


def generative_edges(equations, uni):
    """Independent second construction of the same edge set, used only in
    tests: build every context C (a universe term with one position marked
    as a hole) and every substitution sigma, and emit {C[sigma l], C[sigma r]}
    when both sides fit under the cap.  No matching is used."""
    cap = uni.cap
    contexts = set()
    for t in uni.terms:
        for p in positions(t):
            contexts.add((replace(t, p, '#'), size(t) - size(subterm(t, p))))
    by_size = {}
    for t in uni.terms:
        by_size.setdefault(size(t), []).append(t)
    edges = set()
    idx = uni.index
    for l, r in equations:
        for sigma in _bounded_substitutions(l, r, uni):
            a = substitute(l, sigma)
            b = substitute(r, sigma)
            if a == b:
                continue
            m = max(size(a), size(b))
            for ctx, csize in contexts:
                if csize + m > cap:
                    continue
                ta = _plug(ctx, a)
                tb = _plug(ctx, b)
                i, j = idx[ta], idx[tb]
                edges.add((i, j) if i < j else (j, i))
    return edges


def _bounded_substitutions(l, r, uni):
    """All sigma: vars(l)|vars(r) -> universe terms with both sigma(l) and
    sigma(r) within the cap.  Enumerated by brute force with a size budget."""
    from .terms import leaves
    vs = sorted(variables_of(l) | variables_of(r))
    occ_l = {v: leaves(l).count(v) for v in vs}
    occ_r = {v: leaves(r).count(v) for v in vs}
    cap = uni.cap

    def rec(k, sigma, sl, sr):
        if k == len(vs):
            yield dict(sigma)
            return
        v = vs[k]
        for t in uni.terms:
            extra = size(t) - 1
            nl = sl + occ_l[v] * extra
            nr = sr + occ_r[v] * extra
            if nl > cap or nr > cap:
                continue
            sigma[v] = t
            yield from rec(k + 1, sigma, nl, nr)
            del sigma[v]

    yield from rec(0, {}, size(l), size(r))


def _plug(ctx, t):
    if ctx == '#':
        return t
    if isinstance(ctx, str):
        return ctx
    return (_plug(ctx[0], t), _plug(ctx[1], t))
