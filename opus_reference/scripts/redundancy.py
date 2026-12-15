"""Pitfall 3: hidden redundancy among candidate lemmas.

Candidates: every canonical identity class proved inside the 7-node box.
For each theory, at cap 9, count candidates that add no edges, candidates
whose added edges are a strict subset of another candidate's (subsumed),
and candidates that are a syntactic substitution instance of another.

Usage: python3 scripts/redundancy.py [out_dir]
"""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from opus_ref.lemmas import is_instance, lemma_edges  # noqa: E402
from opus_ref.rewrite import Universe, build_edges  # noqa: E402
from opus_ref.terms import show  # noqa: E402
from opus_ref.theories import THEORY_ORDER, theory  # noqa: E402
from scripts.pitfalls import proved_identity_classes  # noqa: E402


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'results'
    rows = []
    for name in THEORY_ORDER:
        t0 = time.perf_counter()
        u7, u = Universe(7), Universe(9)
        lem = proved_identity_classes(u7, build_edges(theory(name), u7))
        base = build_edges(theory(name), u)
        added = [frozenset(lemma_edges((a, b), u) - base) for a, b, _ in lem]
        n = len(lem)
        zero = sum(1 for s in added if not s)
        subsumed = 0
        inst = 0
        inst_but_not_subsumed = 0
        example = None
        for i in range(n):
            if not added[i]:
                continue
            sub = any(j != i and added[i] < added[j] for j in range(n))
            ins = any(j != i and is_instance(lem[j][:2], lem[i][:2])
                      for j in range(n))
            subsumed += sub
            inst += ins
            if ins and not sub:
                inst_but_not_subsumed += 1
            if sub and example is None:
                j = next(j for j in range(n) if j != i and added[i] < added[j])
                example = {'subsumed': ' = '.join(map(show, lem[i][:2])),
                           'by': ' = '.join(map(show, lem[j][:2]))}
        row = {'theory': name, 'candidates': n,
               'add_no_edges': zero,
               'strictly_subsumed_by_another_candidate': subsumed,
               'syntactic_instance_of_another_candidate': inst,
               'instance_but_not_strictly_subsumed': inst_but_not_subsumed,
               'example': example,
               'seconds': round(time.perf_counter() - t0, 2)}
        rows.append(row)
        print(json.dumps(row), flush=True)
    with open(os.path.join(out, 'redundancy.json'), 'w') as f:
        json.dump(rows, f, indent=1)


if __name__ == '__main__':
    main()
