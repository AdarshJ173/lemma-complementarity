"""Pitfall 4 on a toy theory, never on the seven theories.

Theory: associativity alone, (x*y)*z = x*(y*z).  Lemmas: every canonical
identity class proved inside the 7-node box with base distance >= 2.
Targets: every pair inside each 5-leaf component (one leaf word per orbit
under renaming).  Lemma edges are used at cap 9 (global mode; associativity
is balanced, so global = box-certified here, which is also asserted).

Reports the Delta distribution, checks the necessary condition for Delta > 0
(the shortest A+B path must use an A-only and a B-only edge) on every
positive case, and prints one positive example with its geodesic.
"""

import json
import os
import sys
import time
from collections import Counter, deque
from itertools import combinations, product

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from opus_ref.graph import Canonicaliser, bfs, components  # noqa: E402
from opus_ref.lemmas import lemma_edges  # noqa: E402
from opus_ref.rewrite import Universe, adjacency, build_edges  # noqa: E402
from opus_ref.terms import (ALL_PERMUTATIONS, leaves, parse_equation,  # noqa
                            show)

ASSOC = [parse_equation('(x*y)*z = x*(y*z)')]


def local_bfs(nodes, edges, s):
    adj = {v: [] for v in nodes}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    d = {s: 0}
    par = {s: None}
    q = deque([s])
    while q:
        v = q.popleft()
        for w in adj[v]:
            if w not in d:
                d[w] = d[v] + 1
                par[w] = v
                q.append(w)
    return d, par


def main():
    t0 = time.perf_counter()
    u7, u = Universe(7), Universe(9)
    base7 = build_edges(ASSOC, u7)
    adj7 = adjacency(len(u7), base7)
    canon7 = Canonicaliser(u7)
    lemmas = {}
    for s in range(len(u7)):
        d = bfs(adj7, s)
        for t in range(s + 1, len(u7)):
            if d[t] >= 2:
                k = canon7.key(s, t)
                lemmas.setdefault(k, (u7.terms[k[0]], u7.terms[k[1]], d[t]))
    lemmas = [lemmas[k] for k in sorted(lemmas)]

    base = build_edges(ASSOC, u)
    comp, _ = components(adjacency(len(u), base))
    # one 5-leaf word per renaming orbit
    words = set()
    for w in product('xyz', repeat=5):
        orbit = [tuple(p[c] for c in w) for p in ALL_PERMUTATIONS]
        words.add(min(orbit))
    words = sorted(words)
    comp_nodes = {}
    for i, t in enumerate(u.terms):
        if len(leaves(t)) == 5 and tuple(leaves(t)) in words:
            comp_nodes.setdefault(comp[i], []).append(i)
    node_set = {c: set(v) for c, v in comp_nodes.items()}

    added = []
    for a, b, d in lemmas:
        le = lemma_edges((a, b), u) - base
        assert all(comp[x] == comp[y] for x, y in le)   # balanced theory
        added.append(le)

    hist = Counter()
    positive = 0
    cond_ok = 0
    example = None
    n_cases = 0
    for c, nodes in comp_nodes.items():
        be = [(x, y) for x, y in base if x in node_set[c]]
        loc = [[e for e in added[k] if e[0] in node_set[c]]
               for k in range(len(lemmas))]
        d0 = {s: local_bfs(nodes, be, s)[0] for s in nodes}
        dl = [{s: local_bfs(nodes, be + loc[k], s)[0] for s in nodes}
              for k in range(len(lemmas))]
        for ka, kb in combinations(range(len(lemmas)), 2):
            if not loc[ka] and not loc[kb]:
                continue
            eab = be + loc[ka] + loc[kb]
            setA, setB = set(loc[ka]), set(loc[kb])
            for s in nodes:
                dab, par = local_bfs(nodes, eab, s)
                for t in nodes:
                    if t <= s:
                        continue
                    n_cases += 1
                    delta = dl[ka][s][t] + dl[kb][s][t] - d0[s][t] - dab[t]
                    hist[delta] += 1
                    if delta > 0:
                        positive += 1
                        # is there SOME geodesic using A-only and B-only
                        # edges?  The condition says every one must.
                        path = [t]
                        while par[path[-1]] is not None:
                            path.append(par[path[-1]])
                        es = {(min(p, q), max(p, q))
                              for p, q in zip(path, path[1:])}
                        if es & (setA - setB) and es & (setB - setA):
                            cond_ok += 1
                        if example is None or (d0[s][t], -delta) > (
                                example['d0'], -example['Delta']):
                            example = {
                                'lemma_A': [show(lemmas[ka][0]),
                                            show(lemmas[ka][1])],
                                'lemma_A_base_distance': lemmas[ka][2],
                                'lemma_B': [show(lemmas[kb][0]),
                                            show(lemmas[kb][1])],
                                'lemma_B_base_distance': lemmas[kb][2],
                                'target': [show(u.terms[s]),
                                           show(u.terms[t])],
                                'd0': d0[s][t], 'dA': dl[ka][s][t],
                                'dB': dl[kb][s][t], 'dAB': dab[t],
                                'Delta': delta,
                                'AB_geodesic': [
                                    (show(u.terms[p]),
                                     'A' if (min(p, q), max(p, q)) in setA
                                     else 'B' if (min(p, q), max(p, q)) in setB
                                     else 'axiom')
                                    for p, q in zip(path[::-1], path[::-1][1:])
                                ] + [(show(u.terms[path[0]]), None)],
                            }
    res = {
        'theory': 'toy: (x*y)*z = x*(y*z)',
        'lemma_classes': len(lemmas),
        'lemma_classes_adding_no_edges_at_cap9': sum(1 for a in added if not a),
        'components_examined': len(comp_nodes),
        'cases_(lemma_pair,target_pair)': n_cases,
        'delta_histogram': {str(k): hist[k] for k in sorted(hist)},
        'positive_delta_cases': positive,
        'positive_cases_where_found_geodesic_uses_A_only_and_B_only_edges':
            cond_ok,
        'example_max_d0_then_max_delta': example,
        'seconds': round(time.perf_counter() - t0, 2),
    }
    print(json.dumps(res, indent=1))
    out = sys.argv[1] if len(sys.argv) > 1 else 'results'
    with open(os.path.join(out, 'toy_delta_assoc.json'), 'w') as f:
        json.dump(res, f, indent=1)


if __name__ == '__main__':
    main()
