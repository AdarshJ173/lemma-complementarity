"""The three checker modes: distances, proofs, direct.

Every input file is validated completely before any graph work starts, so a
malformed row anywhere fails the whole run with a nonzero exit and no output
file.  Rows are then processed grouped by (theory, cap), one graph cached at
a time, and written back in input order.
"""

import csv
import os
import sys
import tempfile
import time

from .engine import Graph
from .prefix import (EXACT, InputError, TermTable, check_cap, check_theory,
                     parse_equation, parse_list, parse_prefix, to_prefix,
                     tree_size)

HEADERS = {
    'distances': (['row_id', 'theory', 'cap', 'target', 'a', 'b'],
                  ['row_id', 'd0', 'dA', 'dB', 'dAB']),
    'proofs': (['row_id', 'theory', 'cap', 'lemma', 'path'],
               ['row_id', 'valid', 'distance']),
    'direct': (['row_id', 'theory', 'cap', 'target', 'pool'],
               ['row_id', 'closed']),
}

MODES = tuple(HEADERS)


# ------------------------------------------------------------------ reading

def read_rows(path, mode):
    want = HEADERS[mode][0]
    try:
        with open(path, 'r', encoding='utf-8', newline='') as fh:
            data = fh.read()
    except UnicodeDecodeError as e:
        raise InputError('input is not valid UTF-8: %s' % e)
    if data.startswith('﻿'):
        raise InputError('input starts with a byte-order mark; '
                         'write plain UTF-8')
    reader = csv.reader(data.splitlines(keepends=True), strict=True)
    try:
        rows = list(reader)
    except csv.Error as e:
        raise InputError('CSV syntax error: %s' % e)
    if not rows:
        raise InputError('empty input (no header)')
    if rows[0] != want:
        raise InputError('header must be exactly %s, got %s'
                         % (','.join(want), ','.join(rows[0])))
    out = []
    seen = set()
    for n, row in enumerate(rows[1:], start=2):
        if len(row) != len(want):
            raise InputError('line %d: expected %d fields, got %d'
                             % (n, len(want), len(row)))
        rec = dict(zip(want, row))
        rid = rec['row_id']
        if rid == '':
            raise InputError('line %d: empty row_id' % n)
        if rid in seen:
            raise InputError('line %d: duplicate row_id %r' % (n, rid))
        seen.add(rid)
        rec['_line'] = n
        out.append(rec)
    return out


def _side_sizes_ok(eq, cap):
    return tree_size(eq[0]) <= cap and tree_size(eq[1]) <= cap


def _lemma_key(eq):
    a, b = to_prefix(eq[0]), to_prefix(eq[1])
    return (a, b) if a <= b else (b, a)


def validate(rows, mode):
    """Parse every field.  Returns a list of parsed jobs, same order."""
    jobs = []
    for rec in rows:
        n = rec['_line']
        try:
            tid = rec['theory']
            check_theory(tid)
            cap = check_cap(rec['cap'])
            job = {'row_id': rec['row_id'], 'theory': tid, 'cap': cap}
            if mode == 'distances':
                tgt = parse_equation(rec['target'])
                if not _side_sizes_ok(tgt, cap):
                    raise InputError('target endpoint exceeds cap %d' % cap)
                a = parse_equation(rec['a'])
                if not _side_sizes_ok(a, cap):
                    raise InputError('lemma a has a side larger than cap')
                b = None
                if rec['b'] != '':
                    if rec['b'] == rec['a']:
                        raise InputError('lemmas a and b are identical')
                    b = parse_equation(rec['b'])
                    if not _side_sizes_ok(b, cap):
                        raise InputError('lemma b has a side larger than cap')
                job.update(target=tgt, a=a, b=b)
            elif mode == 'proofs':
                lem = parse_equation(rec['lemma'])
                path = [parse_prefix(x) for x in parse_list(rec['path'], 'path')]
                job.update(lemma=lem, path=path)
            elif mode == 'direct':
                tgt = parse_equation(rec['target'])
                if not _side_sizes_ok(tgt, cap):
                    raise InputError('target endpoint exceeds cap %d' % cap)
                pool = [parse_equation(x)
                        for x in parse_list(rec['pool'], 'pool')]
                for eq in pool:
                    if not _side_sizes_ok(eq, cap):
                        raise InputError('pool identity has a side larger '
                                         'than cap')
                job.update(target=tgt, pool=pool)
            else:
                raise InputError('unknown mode %r' % mode)
        except InputError as e:
            raise InputError('line %d (row_id %r): %s'
                             % (n, rec['row_id'], e))
        jobs.append(job)
    return jobs


# --------------------------------------------------------------- computing

def _fmt(d):
    return str(d)


def run_distances(g, job):
    T = g.T
    s, t = T.intern(job['target'][0]), T.intern(job['target'][1])
    ra = g.lemma_rewriter(_lemma_key(job['a']), job['a'])
    d0 = g.distance(s, t)
    da = g.distance(s, t, (ra,))
    if job['b'] is None:
        _check_order(job, d0, da)
        return [_fmt(d0), _fmt(da), '', '']
    rb = g.lemma_rewriter(_lemma_key(job['b']), job['b'])
    db = g.distance(s, t, (rb,))
    dab = g.distance(s, t, (ra, rb))
    _check_order(job, d0, da, db, dab)
    return [_fmt(d0), _fmt(da), _fmt(db), _fmt(dab)]


def _check_order(job, d0, *rest):
    """Adding edges can never lengthen a path or connect what the box filter
    keeps apart; a violation is an internal error, never data."""
    vals = (d0,) + rest
    if d0 < 0:
        if any(v != -1 for v in vals):
            raise AssertionError('row %r: connectivity changed by lemmas'
                                 % job['row_id'])
        return
    if any(v < 0 or v > d0 for v in rest):
        raise AssertionError('row %r: lemma distance exceeds d0'
                             % job['row_id'])
    if len(rest) == 3 and rest[2] > min(rest[0], rest[1]):
        raise AssertionError('row %r: dAB exceeds min(dA, dB)'
                             % job['row_id'])


def run_proofs(g, job):
    T = g.T
    l, r = job['lemma']
    s, t = T.intern(l), T.intern(r)
    if s is None or t is None or T.size[s] > g.cap or T.size[t] > g.cap:
        return ['0', '-1']
    d = g.distance(s, t)
    path = job['path']
    ok = d >= 0 and len(path) - 1 == d
    ok = ok and path[0] == l and path[-1] == r
    ids = []
    if ok:
        for p in path:
            u = T.intern(p)
            if u is None or T.size[u] > g.cap:
                ok = False
                break
            ids.append(u)
    if ok:
        for u, v in zip(ids, ids[1:]):
            if v not in g.base.step(u):
                ok = False
                break
    return ['1' if ok else '0', _fmt(d)]


def run_direct(g, job):
    T = g.T
    s, t = T.intern(job['target'][0]), T.intern(job['target'][1])
    d0 = g.distance(s, t)
    if d0 < 2:
        raise InputError('row %r: target base distance is %d at cap %d; '
                         'direct mode requires a finite distance >= 2'
                         % (job['row_id'], d0, g.cap))
    cs = g.component(s)
    closed = False
    for eq in job['pool']:
        rw = g.lemma_rewriter(_lemma_key(eq), eq)
        if t in rw.step(s) and g.comp.get(t) == cs:
            closed = True
            break
    return ['1' if closed else '0']


RUNNERS = {'distances': run_distances, 'proofs': run_proofs,
           'direct': run_direct}


def check(mode, in_path, out_path, log=sys.stderr):
    if mode not in HEADERS:
        raise InputError('MODE must be one of %s' % ', '.join(MODES))
    if os.path.abspath(in_path) == os.path.abspath(out_path):
        raise InputError('OUTPUT must differ from INPUT')
    rows = read_rows(in_path, mode)
    jobs = validate(rows, mode)
    results = [None] * len(jobs)
    groups = {}
    for i, job in enumerate(jobs):
        groups.setdefault((job['theory'], job['cap']), []).append(i)
    table = TermTable(max((j['cap'] for j in jobs), default=1))
    runner = RUNNERS[mode]
    for (tid, cap), idx in groups.items():
        t0 = time.time()
        g = Graph(table, check_theory(tid), cap, exact=EXACT[tid])
        for i in idx:
            results[i] = runner(g, jobs[i])
        msg = ('[check_phase1] %s theory=%s cap=%d rows=%d base_vertices=%d '
               'components=%d box_rejected_lemma_edges=%d seconds=%.1f'
               % (mode, tid, cap, len(idx), len(g.base.memo),
                  len(g.comp_size), g.rejected, time.time() - t0))
        print(msg, file=log)
        if g.exact and g.rejected:
            print('[check_phase1] WARNING: exact theory %s rejected %d lemma '
                  'instance edges; a proved lemma should never be rejected '
                  'here' % (tid, g.rejected), file=log)
        del g
    _write(out_path, HEADERS[mode][1],
           [[jobs[i]['row_id']] + results[i] for i in range(len(jobs))])
    return len(jobs)


def _write(path, header, rows):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix='.check_phase1.', suffix='.csv', dir=d)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh, lineterminator='\n')
            w.writerow(header)
            w.writerows(rows)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
