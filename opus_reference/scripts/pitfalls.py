"""Instrument audits for the pitfalls in Verification Task 3.

None of this computes Delta on the seven theories.  It only asks whether
lemma instance edges are valid inside the finite box (pitfall 1/2) and how
much hidden redundancy candidate lemmas carry (pitfall 3).  The positive-
Delta demonstration (pitfall 4) runs on the toy associativity theory only.

Usage: python3 scripts/pitfalls.py [--out results] [--lemma-cap 7] [--cap 9]
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from opus_ref.graph import Canonicaliser, bfs, components  # noqa: E402
from opus_ref.lemmas import lemma_edges  # noqa: E402
from opus_ref.rewrite import Universe, adjacency, build_edges  # noqa: E402
from opus_ref.terms import show, size  # noqa: E402
from opus_ref.theories import THEORY_ORDER, THEORY_TEXT, theory  # noqa: E402


def proved_identity_classes(uni, edges):
    """One representative (a, b) per canonical class of pairs at finite
    distance, with the distance, from exhaustive BFS."""
    adj = adjacency(len(uni), edges)
    canon = Canonicaliser(uni)
    reps = {}
    for s in range(len(uni)):
        d = bfs(adj, s)
        for t in range(s + 1, len(uni)):
            if d[t] > 0:
                k = canon.key(s, t)
                if k not in reps:
                    reps[k] = (uni.terms[k[0]], uni.terms[k[1]], d[t])
    return [reps[k] for k in sorted(reps)]


def box_audit(name, lemma_cap, cap, proof_cap=None):
    """Pitfalls 1 and 2: lemmas with both sides inside the lemma_cap box,
    proved inside the proof_cap box (default: lemma_cap), used as universal
    rules inside the cap box."""
    eqs = theory(name)
    proof_cap = proof_cap or lemma_cap
    up = Universe(proof_cap)
    lemmas = [(a, b, d) for a, b, d in
              proved_identity_classes(up, build_edges(eqs, up))
              if size(a) <= lemma_cap and size(b) <= lemma_cap]
    u = Universe(cap)
    base = build_edges(eqs, u)
    adj = adjacency(len(u), base)
    comp, _ = components(adj)
    n_cross_lemmas = 0
    n_cross_edges = 0
    n_redundant = 0
    edge_sets = {}
    example = None
    for a, b, d in lemmas:
        le = lemma_edges((a, b), u) - base
        if not le:
            n_redundant += 1
        edge_sets.setdefault(frozenset(le), []).append((a, b, d))
        cross = [e for e in le if comp[e[0]] != comp[e[1]]]
        if cross:
            n_cross_lemmas += 1
            n_cross_edges += len(cross)
            if example is None or (size(a) + size(b), show(a), show(b)) < (
                    size(example['lemma'][0]) + size(example['lemma'][1]),
                    example['lemma'][0], example['lemma'][1]):
                i, j = min(cross, key=lambda e: (u.size[e[0]] + u.size[e[1]], e))
                example = {'lemma': [show(a), show(b)],
                           'lemma_distance_in_proof_box': d,
                           'instance': [show(u.terms[i]), show(u.terms[j])]}
    nonempty_groups = [g for k, g in edge_sets.items() if k]
    dup_groups = [g for g in nonempty_groups if len(g) > 1]
    return {
        'theory': name, 'lemma_side_cap': lemma_cap,
        'lemma_proof_cap': proof_cap, 'cap': cap,
        'candidate_lemma_classes': len(lemmas),
        'lemmas_adding_no_edges': n_redundant,
        'lemmas_with_box_crossing_instances': n_cross_lemmas,
        'box_crossing_instance_edges': n_cross_edges,
        'distinct_nonempty_added_edge_sets': len(nonempty_groups),
        'groups_of_lemmas_with_identical_added_edges': len(dup_groups),
        'lemmas_in_such_groups': sum(len(g) for g in dup_groups),
        'smallest_box_crossing_example': example,
    }


def cap_growth_audit(name, small, big):
    """Boundary effect: pairs of terms inside the small box whose distance
    differs when the same pair is measured in the bigger box."""
    eqs = theory(name)
    us, ub = Universe(small), Universe(big)
    adj_s = adjacency(len(us), build_edges(eqs, us))
    adj_b = adjacency(len(ub), build_edges(eqs, ub))
    newly_connected = shorter = 0
    example = None
    for s in range(len(us)):
        ds = bfs(adj_s, s)
        db = bfs(adj_b, ub.index[us.terms[s]])
        for t in range(s + 1, len(us)):
            a, b = ds[t], db[ub.index[us.terms[t]]]
            if a < 0 and b >= 0:
                newly_connected += 1
                if example is None:
                    example = [show(us.terms[s]), show(us.terms[t]), b]
            elif a >= 0 and b < a:
                shorter += 1
            assert not (a >= 0 and b < 0)
    return {'theory': name, 'small_cap': small, 'big_cap': big,
            'pairs_disconnected_small_connected_big': newly_connected,
            'pairs_strictly_shorter_in_big_box': shorter,
            'example_newly_connected': example}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='results')
    ap.add_argument('--lemma-cap', type=int, default=7)
    ap.add_argument('--cap', type=int, default=9)
    args = ap.parse_args()
    out = {'box_audit': [], 'cap_growth': []}
    settings = [(args.lemma_cap, args.cap, None),   # proved and used: 7 -> 9
                (7, 9, 9),                          # proved in 9, used in 9
                (7, 7, 9)]                          # proved in 9, used in 7
    for name in THEORY_ORDER:
        for lc, cap, pc in settings:
            t0 = time.perf_counter()
            r = box_audit(name, lc, cap, pc)
            r['seconds'] = round(time.perf_counter() - t0, 2)
            out['box_audit'].append(r)
            print(json.dumps(r), flush=True)
        for small, big in ((5, 7), (7, 9)):
            t0 = time.perf_counter()
            g = cap_growth_audit(name, small, big)
            g['seconds'] = round(time.perf_counter() - t0, 2)
            out['cap_growth'].append(g)
            print(json.dumps(g), flush=True)
    with open(os.path.join(args.out, 'pitfalls_box_audit.json'), 'w') as f:
        json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
