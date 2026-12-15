"""Second, matching-free construction of every rewrite graph at the given
caps (contexts x substitutions), compared edge-for-edge with the engine.

Usage: python3 scripts/cross_check.py [--caps 5 7 9]
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from opus_ref.rewrite import Universe, build_edges, generative_edges  # noqa
from opus_ref.theories import THEORY_ORDER, theory  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--caps', type=int, nargs='+', default=[5, 7, 9])
ap.add_argument('--out', default='results')
args = ap.parse_args()
rows = []
for cap in args.caps:
    u = Universe(cap)
    for name in THEORY_ORDER:
        t0 = time.perf_counter()
        a = build_edges(theory(name), u)
        t1 = time.perf_counter()
        b = generative_edges(theory(name), u)
        t2 = time.perf_counter()
        row = {'theory': name, 'cap': cap, 'matching_edges': len(a),
               'generative_edges': len(b), 'identical': a == b,
               'only_matching': len(a - b), 'only_generative': len(b - a),
               'seconds_matching': round(t1 - t0, 2),
               'seconds_generative': round(t2 - t1, 2)}
        rows.append(row)
        print(json.dumps(row), flush=True)
with open(os.path.join(args.out, 'cross_check_generative.json'), 'w') as f:
    json.dump(rows, f, indent=1)
