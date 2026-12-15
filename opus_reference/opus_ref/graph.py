"""Graph algorithms: plain breadth-first search, components, census."""

from collections import deque

from .terms import ALL_PERMUTATIONS, rename


def bfs(adj, src):
    """Distances from src; -1 for unreachable."""
    dist = [-1] * len(adj)
    dist[src] = 0
    q = deque([src])
    while q:
        u = q.popleft()
        du = dist[u] + 1
        for v in adj[u]:
            if dist[v] < 0:
                dist[v] = du
                q.append(v)
    return dist


def distance(adj, a, b):
    """Shortest path length between a and b; None if disconnected."""
    if a == b:
        return 0
    d = bfs(adj, a)[b]
    return None if d < 0 else d


def components(adj):
    comp = [-1] * len(adj)
    sizes = []
    for s in range(len(adj)):
        if comp[s] >= 0:
            continue
        c = len(sizes)
        comp[s] = c
        q = deque([s])
        n = 0
        while q:
            u = q.popleft()
            n += 1
            for v in adj[u]:
                if comp[v] < 0:
                    comp[v] = c
                    q.append(v)
        sizes.append(n)
    return comp, sizes


class Canonicaliser:
    """Canonical form of an identity {a, b} (a != b) under one variable
    permutation applied jointly to both endpoints, plus endpoint reversal.
    Endpoints are never canonicalised independently, so x*y = y*x stays
    distinct from x*y = x*y (the latter is not even a non-identical pair)."""

    def __init__(self, uni):
        self.perm_index = []
        for perm in ALL_PERMUTATIONS:
            self.perm_index.append(
                [uni.index[rename(t, perm)] for t in uni.terms])

    def key(self, a, b):
        best = None
        for pi in self.perm_index:
            x, y = pi[a], pi[b]
            k = (x, y) if x < y else (y, x)
            if best is None or k < best:
                best = k
        return best


BINS = (('d1', 1, 1), ('d2_3', 2, 3), ('d4_6', 4, 6), ('d7_12', 7, 12),
        ('d13plus', 13, None))


def bin_name(d):
    for name, lo, hi in BINS:
        if d >= lo and (hi is None or d <= hi):
            return name
    raise ValueError(d)


def census(uni, adj, edges):
    """Exhaustive all-pairs BFS census.  Returns a plain dict."""
    n = len(uni)
    comp, sizes = components(adj)
    canon = Canonicaliser(uni)
    hist = {}
    class_dist = {}
    inconsistent = 0
    max_d = 0
    reachable_pairs = 0
    for s in range(n):
        dist = bfs(adj, s)
        for t in range(s + 1, n):
            d = dist[t]
            if d < 0:
                continue
            reachable_pairs += 1
            hist[d] = hist.get(d, 0) + 1
            if d > max_d:
                max_d = d
            k = canon.key(s, t)
            old = class_dist.get(k)
            if old is None:
                class_dist[k] = d
            elif old != d:
                inconsistent += 1
    bins = {name: 0 for name, _, _ in BINS}
    for d in class_dist.values():
        bins[bin_name(d)] += 1
    cycle_rank = len(edges) - n + len(sizes)
    return {
        'cap': uni.cap,
        'vertices': n,
        'edges': len(edges),
        'components': len(sizes),
        'largest_component': max(sizes),
        'isolated_vertices': sum(1 for x in sizes if x == 1),
        'cycle_rank': cycle_rank,
        'max_finite_distance': max_d,
        'reachable_pairs': reachable_pairs,
        'reachable_pairs_check': sum(x * (x - 1) // 2 for x in sizes),
        'distance_histogram': {str(d): hist[d] for d in sorted(hist)},
        'canonical_identities_total': len(class_dist),
        'canonical_identities_by_bin': bins,
        'canonical_distance_inconsistencies': inconsistent,
    }
