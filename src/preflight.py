"""Read-only manifest checks plus checker inputs. Does not score shortcut paths."""
import csv
import hashlib
import json
from functools import lru_cache
from pathlib import Path
from manifests import PLAN, ROOT, size, write


@lru_cache(None)
def parse(text):
    it = iter(text)
    def read():
        token = next(it)
        if token == '*':
            return (read(), read())
        if token not in 'xyz':
            raise ValueError(text)
        return token
    term = read()
    if next(it, None) is not None:
        raise ValueError(text)
    return term


def binds(pattern, concrete, names):
    if isinstance(pattern, str):
        return names.setdefault(pattern, concrete) == concrete
    return (isinstance(concrete, tuple) and binds(pattern[0], concrete[0], names)
            and binds(pattern[1], concrete[1], names))


def direct(a, b, rules):
    if a == b:
        return False
    for left, right in rules:
        for p, q in [(left, right), (right, left)]:
            names = {}
            if binds(p, a, names) and binds(q, b, names):
                return True
    if isinstance(a, tuple) and isinstance(b, tuple):
        return ((a[0] == b[0] and direct(a[1], b[1], rules))
                or (a[1] == b[1] and direct(a[0], b[0], rules)))
    return False


def keycheck(key):
    def rename(text):
        names = {}
        return ''.join(names.setdefault(ch, chr(ord('x')+len(names)))
                       if ch in 'xyz' else ch for ch in text)
    a, b = key.split('=')
    assert a != b and key == min(rename(key), rename(b+'='+a))
    return parse(a), parse(b)


def read(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    result = {r['key']: r for r in rows}
    assert len(rows) == len(result)
    return result


def run():
    if not __debug__:
        raise ValueError('Assertions must be enabled')
    for row in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest, file = row.split()
        assert hashlib.sha256((ROOT/file).read_bytes()).hexdigest() == digest
    rules = {}
    for line in Path('theories.txt').read_text().splitlines():
        tid, a, b, c, d = line.split()
        rules[tid] = [(parse(a),parse(b)),(parse(c),parse(d))]
    proofs, cases, exp_proofs, exp_direct = [], [], [], []
    for family, c in PLAN:
        m = c + 2
        twin = None
        for tid in family.split('+'):
            home = ROOT / f'{tid}-{c}-{m}'
            counts = json.loads((home/'counts.json').read_text())
            pool, pilot = read(home/'pool.csv'), read(home/'T.csv')
            hold = read(home/'H.csv') if c == 9 else {}
            excluded = read(home/'direct.csv')
            assert len(pilot) == counts['T'] and len(hold) == counts['H']
            assert len(pool) == min(32, counts['common']) and list(pool) == sorted(pool)
            assert pilot.keys().isdisjoint(hold)
            assert excluded.keys().isdisjoint(pilot.keys() | hold.keys())
            if twin:
                other, keys = twin
                assert keys == list(pool) and other.keys() == pilot.keys()
                for k in pilot:
                    a, b = int(other[k]['d0']), int(pilot[k]['d0'])
                    assert max(a,b) <= 2*min(a,b)
            twin = (pilot, list(pool))
            if c == 9:
                assert len(hold) == 2000 and len(pilot) >= 400
                assert sum(size(k) <= 7 for k in pool) == 16
            for k, r in pool.items():
                a, b = keycheck(k)
                path = r['path'].split('|')
                assert all(len(t) <= c for t in path)
                assert (parse(path[0]), parse(path[-1])) == (a, b)
                assert len(path) == int(r['depth'])+1
                for u, v in zip(path, path[1:]):
                    assert direct(parse(u), parse(v), rules[tid])
                i = f'p{len(proofs)}'
                proofs.append((i, tid, c, k, r['path']))
                exp_proofs.append((i, 1, int(r['depth'])))
            schemas = list(map(keycheck, pool))
            joined = '|'.join(pool)
            for k, r in sorted((excluded | pilot | hold).items()):
                a, b = keycheck(k)
                assert all(len(t) == m for t in k.split('='))
                assert int(r['d0']) >= 2
                closed = direct(a, b, schemas)
                assert closed == (k in excluded), (tid, k)
                i = f'd{len(cases)}'
                cases.append((i, tid, m, k, joined))
                exp_direct.append((i, int(closed)))
    out = Path('build/blind')
    expect = Path('build/expected')
    for folder in [out, expect]:
        folder.mkdir(parents=True, exist_ok=True)
    write(out/'proofs.csv', 'row_id,theory,cap,lemma,path', proofs)
    write(out/'direct.csv', 'row_id,theory,cap,target,pool', cases)
    write(expect/'proofs.csv', 'row_id,valid,distance', exp_proofs)
    write(expect/'direct.csv', 'row_id,closed', exp_direct)
    print(f'Preflight passed for {len(proofs)} proofs and {len(cases)} direct-edge labels')


if __name__ == '__main__':
    run()
