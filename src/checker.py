"""Blind verification helpers. Compare in order and never give expected rows to the checker."""
import csv
import heapq
from pathlib import Path

from manifests import digest
from scoring import interaction


def verify_rows(tid, c, m, stage, targets, distances, saved, frozen):
    """Sample the exact scored domains in protocol section 6. Keys are canonical."""
    if stage not in ('T', 'H', 'cap'):
        raise ValueError(stage)
    w = frozen['W']
    domain = {p for p in distances if '+' in p}
    if stage == 'H' and domain != {w}.union(frozen['R_list'], frozen['G_list']):
        raise ValueError('unexpected H pair domain')
    if w not in domain:
        raise ValueError('missing winner')

    def sample(pool, kind):
        def key(item):
            schema, i = item
            text = schema + '/' + targets[i]
            return digest(tid, c, m, f'verify-{kind}-{tid}', text), text
        return heapq.nsmallest(20, ((p,i) for p in pool for i in range(len(targets))), key=key)

    rows = sample(domain, stage)
    delta = interaction(saved, w)
    if max(delta) > 0:
        i = min(range(len(delta)),key=lambda i:(-delta[i],-saved[w][i],targets[i]))
        if (w,i) not in rows:
            rows.append((w,i))
    if stage == 'H':
        rows.extend(sample((k for k in distances if '+' not in k), 'H-single'))
    return rows


def blinded(tid, c, m, stage, targets, base, distances, rows):
    for n, (job,i) in enumerate(rows):
        a, _, b = job.partition('+')
        token = f'{stage}-{tid}-{c}-{m}-{n}'
        request = (token,tid,m,targets[i],a,b)
        answer = (token,base[i],distances[a][i],
                  distances[b][i] if b else '', distances[job][i] if b else '')
        yield request,answer


def compare_files(expected, received):
    def read(path):
        with Path(path).open(newline='') as f:
            return list(csv.reader(f))
    gold, actual = read(expected), read(received)
    if len(gold) < 2 or len(gold) != len(actual):
        raise ValueError(f'row count error {len(gold)} vs {len(actual)}')
    for n,(a,b) in enumerate(zip(gold,actual)):
        if a != b:
            raise ValueError(f'first mismatch at line {n+1}, expected {a}, received {b}')
    return len(gold)-1


if __name__ == '__main__':
    import sys
    if len(sys.argv)!=3:
        raise SystemExit('usage: python3 src/checker.py EXPECTED.csv RETURNED.csv')
    print(compare_files(*sys.argv[1:]),'rows match')
