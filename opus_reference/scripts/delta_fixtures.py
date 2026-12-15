"""Deterministic Delta fixtures.  Synthetic and toy-theory cases only, plus
one instrument case on theory 0600 that shows global vs box-certified
lemmas disagreeing.  Not a search of any benchmark.

Usage: python3 scripts/delta_fixtures.py [out_dir]
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from opus_ref.lemmas import complementarity  # noqa: E402
from opus_ref.rewrite import Universe  # noqa: E402
from opus_ref.terms import parse, parse_equation, show  # noqa: E402
from opus_ref.theories import theory  # noqa: E402

E, P = parse_equation, parse
COMM = [E('x*y = y*x')]
ASSOC = [E('(x*y)*z = x*(y*z)')]

FIXTURES = [
    ('comm: target itself as lemma A, axiom as lemma B', COMM, 5,
     E('(x*y)*z = z*(y*x)'), COMM[0], (P('(x*y)*z'), P('z*(y*x)')),
     'global'),
    ('assoc: redundant distance-1 identity as both lemmas', ASSOC, 9,
     E('((x*y)*z)*x = (x*(y*z))*x'), E('(x*(y*z))*x = x*((y*z)*x)'),
     (P('(((x*y)*z)*x)*y'), P('x*(y*(z*(x*y)))')), 'global'),
    ('assoc: positive complementarity (toy theory)', ASSOC, 9,
     E('((x*x)*x)*x = x*((x*x)*x)'), E('((x*x)*y)*x = x*(x*(y*x))'),
     (P('((x*x)*(x*x))*x'), P('x*(((x*x)*x)*x)')), 'global'),
    ('assoc: same lemma twice (Delta <= 0 forced)', ASSOC, 9,
     E('((x*x)*x)*x = x*((x*x)*x)'), E('((x*x)*x)*x = x*((x*x)*x)'),
     (P('((x*x)*(x*x))*x'), P('x*(((x*x)*x)*x)')), 'global'),
    ('0600 instrument: lemma proved only in the 9-node box, used at cap 7',
     theory('0600'), 7,
     E('((x*x)*x)*x = x*((x*x)*x)'), theory('0600')[1],
     (P('((x*x)*x)*x'), P('x*((x*x)*x)')), 'global'),
    ('0600 instrument: same, box-certified mode', theory('0600'), 7,
     E('((x*x)*x)*x = x*((x*x)*x)'), theory('0600')[1],
     (P('((x*x)*x)*x'), P('x*((x*x)*x)')), 'box_certified'),
]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'results'
    rows = []
    for label, eqs, cap, la, lb, target, mode in FIXTURES:
        r = complementarity(eqs, la, lb, target, Universe(cap), mode)
        row = {'fixture': label, 'cap': cap, 'mode': mode,
               'lemma_A': ' = '.join(map(show, la)),
               'lemma_B': ' = '.join(map(show, lb)),
               'target': ' = '.join(map(show, target))}
        row.update(r)
        rows.append(row)
        print(json.dumps(row))
    with open(os.path.join(out, 'delta_fixtures.json'), 'w') as f:
        json.dump(rows, f, indent=1)


if __name__ == '__main__':
    main()
