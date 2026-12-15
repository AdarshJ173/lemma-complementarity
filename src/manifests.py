"""Generate Phase 1 inputs only. This module never computes shortcut distances."""
import csv
import hashlib
import heapq
import json
import subprocess
from collections import Counter
from pathlib import Path

PLAN = [('0038', 9), ('1461', 9), ('0038', 7), ('1461', 7), ('0218+1109', 7),
        ('0600', 7), ('1146', 7), ('0584', 7)]
ROOT = Path('phase1/manifests')
TEMP = Path('build/inputs')


def digest(family, c, m, purpose, key):
    return hashlib.sha256(f'LC1|{family}|{c}|{m}|{purpose}|{key}'.encode()).digest()


def size(key):
    return max(map(len, key.split('=')))


def band(d):
    return sum(d > cutoff for cutoff in (3, 6, 12))


def choose(family, c, depths):
    def order(purpose):
        return lambda k: (digest(family, c, c + 2, purpose, k), k)

    chosen = {}
    quota = 8 if c == 7 else 4
    groups = [list(depths)] if c == 7 else [
        [k for k in depths if size(k) <= 7], [k for k in depths if size(k) == 9]]
    for group in groups:
        count = 0
        for b in range(4):
            rows = sorted((k for k in group if band(depths[k]) == b), key=order('pool'))
            for k in rows[:quota]:
                chosen[k] = 'quota'
                count += 1
        remaining = sorted(set(group) - chosen.keys(), key=order('fill'))
        for k in remaining[:4 * quota - count]:
            chosen[k] = 'fill'
    for k in sorted(depths.keys() - chosen.keys(), key=order('fill'))[:32 - len(chosen)]:
        chosen[k] = 'cross-size'
    assert len(chosen) == min(len(depths), 32)
    return dict(sorted(chosen.items()))


def write(path, fields, rows):
    with path.open('w', newline='') as out:
        w = csv.writer(out, lineterminator='\n')
        w.writerow(fields.split(','))
        w.writerows(rows)


def prepare(tid, c):
    file = TEMP / f'{tid}-{c}.csv'
    with file.open('w') as out:
        subprocess.run(['build/prepare', tid, 'pool', str(c)], stdout=out, check=True)
    with file.open() as f:
        rows = list(csv.DictReader(f))
    base = Path('results') / tid
    with (base / 'census.csv').open() as f:
        expected = next(r for r in csv.DictReader(f) if int(r['cap']) == c)
    assert [sum(band(int(r['depth'])) == b for r in rows) for b in range(4)] == [
        int(expected[k]) for k in ['depth2_3', 'depth4_6', 'depth7_12', 'depth13plus']]
    if c == 7:
        with (base / 'candidates.csv').open() as f:
            assert {r['key']: r['depth'] for r in rows} == {
                r['left'] + '=' + r['right']: r['distance'] for r in csv.DictReader(f)}
    counts = Counter(r['status'] for r in rows)
    stats = dict(raw=len(rows), filtered=dict(counts), rejected=sum(int(r['rejected']) for r in rows),
                 census_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    return {r['key']: r for r in rows if r['status'] == 'keep'}, stats


def targets(tid, m, pool, pilot, stats):
    """Stream base census. Keep the smallest 2000 eligible confirmation hashes."""
    source = Path('results') / tid / 'reachability.csv'
    with source.open() as f:
        expected = next(int(r['eligible']) for r in csv.DictReader(f) if int(r['cap']) == m)
    baseline, exclusions = {}, {}
    with subprocess.Popen(['build/prepare', tid, 'fresh', str(m)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as proc:
        proc.stdin.write('\n'.join(pool) + '\n')
        proc.stdin.close()

        def eligible():
            total = 0
            for key, d, closed in csv.reader(proc.stdout):
                total += 1
                if closed == '1':
                    exclusions[key] = int(d)
                if key in pilot:
                    baseline[key] = int(d)
                elif m == 11 and closed == '0':
                    yield digest(tid, 9, 11, 'confirm', key), key, int(d)
            if total != expected:
                raise ValueError((tid, m, total, expected))
        held = [(k, d) for _, k, d in heapq.nsmallest(2000, eligible())]
        if proc.wait():
            raise RuntimeError(tid)
    stats.update(base_eligible=expected, direct_all=len(exclusions),
                 direct_pilot=len(pilot.keys() & exclusions.keys()))
    return baseline, exclusions, held


def setting(family, c):
    m = c + 2
    ids = family.split('+')
    survivors, stats = {}, {}
    for tid in ids:
        survivors[tid], stats[tid] = prepare(tid, c)
    common = set.intersection(*(set(v) for v in survivors.values()))
    depths = {k: max(int(v[k]['depth']) for v in survivors.values()) for k in common}
    pool = choose(family, c, depths)
    with (Path('results') / ids[0] / 'targets.csv').open() as src:
        pilot = {r['left']+'='+r['right']: int(r['distance']) for r in csv.DictReader(src)
                 if int(r['cap']) == m and int(r['distance']) >= 2}
    vals = {t: targets(t, m, pool, pilot, stats[t]) for t in ids}
    assert vals[ids[0]][0] == pilot
    valid = set.intersection(*(set(v[0]) for v in vals.values()))
    closed = set.union(*(set(v[1]) for v in vals.values()))
    selection = sorted(valid - closed)
    if len(ids) == 2:
        for k in valid:
            costs = [v[0][k] for v in vals.values()]
            assert max(costs) <= 2 * min(costs)
    for tid in ids:
        baseline, exclusions, held = vals[tid]
        if c == 9:
            assert len(selection) >= 400 and len(held) == 2000
            assert len({k for k, d in held} - pilot.keys()) == 2000
        out = ROOT / f'{tid}-{c}-{m}'
        out.mkdir(exist_ok=True, parents=True)
        local = survivors[tid]
        write(out/'pool.csv', 'key,depth,stratum_depth,size,reason,edges,path',
              ((k, local[k]['depth'], depths[k], size(k), pool[k], local[k]['edges'],
                local[k]['path']) for k in pool))
        write(out/'T.csv', 'key,d0', ((k, baseline[k]) for k in selection))
        if c == 9:
            write(out/'H.csv', 'key,d0', held)
        write(out/'direct.csv', 'key,d0', sorted(exclusions.items()))
        stats[tid].update(family=family, C=c, M=m, common=len(common), pilot=len(pilot),
                          eligible_both=len(valid), global_T_removed=len(valid & closed),
                          T=len(selection), H=len(held), pool=len(pool),
                          selection_methods=dict(Counter(pool.values())),
                          bands=dict(Counter(f'{size(k)}-{band(depths[k])}' for k in pool)),
                          eligible_sizes=dict(Counter(size(k) for k in common)))
        (out/'counts.json').write_text(json.dumps(stats[tid], indent=2, sort_keys=True)+'\n')
        print(tid, c, len(common), len(pool), len(selection), len(held), flush=True)


if __name__ == '__main__':
    TEMP.mkdir(exist_ok=True, parents=True)
    for plan in PLAN:
        setting(*plan)
    files = sorted(p for p in ROOT.glob('*/*') if p.is_file())
    (ROOT/'SHA256SUMS').write_text(''.join(
        f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n' for p in files))
