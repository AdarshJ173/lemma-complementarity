"""Run the exhaustive census for the seven theories at the given caps.

Usage:  python3 -m scripts.run_census [--caps 5 7 9] [--theories ...] [--out results]
Writes results/census.json (full detail) and results/census.csv (one row per
theory and cap) and results/distance_histograms.csv.
"""

import argparse
import csv
import json
import os
import platform
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from opus_ref.graph import census, BINS  # noqa: E402
from opus_ref.rewrite import Universe, adjacency, build_edges  # noqa: E402
from opus_ref.theories import THEORY_ORDER, THEORY_TEXT, theory  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--caps', type=int, nargs='+', default=[5, 7, 9])
    ap.add_argument('--theories', nargs='+', default=THEORY_ORDER)
    ap.add_argument('--out', default='results')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    rows = []
    for cap in args.caps:
        uni = Universe(cap)
        for name in args.theories:
            t0 = time.perf_counter()
            edges = build_edges(theory(name), uni)
            t1 = time.perf_counter()
            adj = adjacency(len(uni), edges)
            res = census(uni, adj, edges)
            t2 = time.perf_counter()
            res['theory'] = name
            res['axioms'] = THEORY_TEXT[name]
            res['seconds_build_edges'] = round(t1 - t0, 3)
            res['seconds_census'] = round(t2 - t1, 3)
            rows.append(res)
            print('%s M=%d V=%d E=%d comps=%d largest=%d maxd=%d pairs=%d '
                  'classes=%d bins=%s  [%.2fs + %.2fs]' % (
                      name, cap, res['vertices'], res['edges'],
                      res['components'], res['largest_component'],
                      res['max_finite_distance'], res['reachable_pairs'],
                      res['canonical_identities_total'],
                      res['canonical_identities_by_bin'], t1 - t0, t2 - t1),
                  flush=True)

    meta = {
        'engine': 'opus_reference (independent, stdlib only)',
        'python': sys.version.split()[0],
        'platform': platform.platform(),
        'results': rows,
    }
    with open(os.path.join(args.out, 'census.json'), 'w') as f:
        json.dump(meta, f, indent=1)

    cols = ['theory', 'cap', 'vertices', 'edges', 'components',
            'largest_component', 'isolated_vertices', 'cycle_rank',
            'max_finite_distance', 'reachable_pairs',
            'canonical_identities_total'] + [b[0] for b in BINS] + [
            'canonical_distance_inconsistencies', 'seconds_build_edges',
            'seconds_census']
    with open(os.path.join(args.out, 'census.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] if c in r else r['canonical_identities_by_bin'][c]
                        for c in cols])
    with open(os.path.join(args.out, 'distance_histograms.csv'), 'w',
              newline='') as f:
        w = csv.writer(f)
        w.writerow(['theory', 'cap', 'distance', 'unordered_pairs'])
        for r in rows:
            for d, c in r['distance_histogram'].items():
                w.writerow([r['theory'], r['cap'], int(d), c])


if __name__ == '__main__':
    main()
