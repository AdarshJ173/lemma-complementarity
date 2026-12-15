"""Tests for the Phase 1 checker engine and CLI (opus_reference/check_phase1.py).

Run from the repository root:
    python3 -m unittest discover -s opus_reference/tests -t opus_reference
"""

import csv
import os
import random
import subprocess
import sys
import tempfile
import unittest

from phase1check.engine import Graph, Rewriter, bidirectional, plain_bfs
from phase1check.prefix import (EXACT, THEORIES, InputError, TermTable,
                                parse_equation, parse_prefix, to_prefix)
from phase1check import modes

from opus_ref.lemmas import augmented_edges
from opus_ref.rewrite import Universe, adjacency, build_edges, rewrite_neighbours
from opus_ref.terms import parse as infix
from opus_ref.terms import parse_equation as infix_eq
from opus_ref.theories import THEORY_TEXT
from tests.oracle import all_pairs

HERE = os.path.dirname(os.path.abspath(__file__))
CLI = os.path.join(os.path.dirname(HERE), 'check_phase1.py')
T11 = TermTable(11)


def pid(text, table=T11):
    return table.intern(parse_prefix(text))


def graph(tid, cap, table=T11):
    return Graph(table, THEORIES[tid], cap, exact=EXACT[tid])


def dist(tid, cap, s, t, lemmas=()):
    g = graph(tid, cap)
    rws = tuple(g.lemma_rewriter(i, parse_equation(l))
                for i, l in enumerate(lemmas))
    return g.distance(pid(s), pid(t), rws)


# ===================================================================== syntax

class TestSyntax(unittest.TestCase):
    def test_parse_examples(self):
        self.assertEqual(parse_prefix('x'), 'x')
        self.assertEqual(parse_prefix('*xy'), ('x', 'y'))
        self.assertEqual(parse_prefix('**xyz'), (('x', 'y'), 'z'))
        self.assertEqual(parse_prefix('*x*zy'), ('x', ('z', 'y')))

    def test_roundtrip_every_term_to_cap_9(self):
        T = TermTable(9)
        self.assertEqual(T.n, 3873)
        for u in range(T.n):
            self.assertEqual(pid(T.text(u), T), u)
            self.assertEqual(to_prefix(parse_prefix(T.text(u))), T.text(u))

    def test_rejections(self):
        bad = ['', '*', '*x', 'xy', '*xyz', 'a', '*xa', ' x', 'x ', '* xy',
               '(x)', 'X', '*x\ny', '1', '*' * 300 + 'x']
        for b in bad:
            with self.assertRaises(InputError, msg=b):
                parse_prefix(b)

    def test_equation_rejections(self):
        for b in ['', '=', 'x=', '=x', 'x==y', 'x=y=z', 'xy', '*xy=*xz=x']:
            with self.assertRaises(InputError, msg=b):
                parse_equation(b)
        self.assertEqual(parse_equation('*xy=*yx'), (('x', 'y'), ('y', 'x')))

    def test_theories_match_reference_transcription(self):
        for tid, eqs in THEORY_TEXT.items():
            self.assertEqual(list(THEORIES[tid]),
                             [infix_eq(e) for e in eqs], tid)

    def test_theories_file_matches_repository(self):
        root = os.path.dirname(os.path.dirname(HERE))
        path = os.path.join(root, 'theories.txt')
        if not os.path.exists(path):
            self.skipTest('theories.txt not present')
        from phase1check.prefix import THEORIES_TXT
        with open(path) as fh:
            self.assertEqual(fh.read().split(), THEORIES_TXT.split())

    def test_exact_presentations(self):
        self.assertEqual(sorted(t for t, e in EXACT.items() if e),
                         ['0038', '1461'])

    def test_table_sizes(self):
        self.assertEqual(TermTable(7).n, 471)
        self.assertEqual(T11.n, 34491)


# ============================================================= edges / paths

class TestEdges(unittest.TestCase):
    def _edges(self, tid, cap, table):
        rw = Rewriter(table, cap, THEORIES[tid])
        U = Universe(cap)
        out = set()
        for u in range(table.n):
            if table.size[u] > cap:
                continue
            for w in rw.step(u):
                self.assertNotEqual(u, w)
                self.assertLessEqual(table.size[w], cap)
                a, b = U.index[table.tree(u)], U.index[table.tree(w)]
                out.add((min(a, b), max(a, b)))
        return out, U

    def test_base_edges_equal_reference_engine(self):
        for cap in (5, 7):
            for tid in THEORIES:
                mine, U = self._edges(tid, cap, T11)
                self.assertEqual(mine, build_edges(
                    [infix_eq(e) for e in THEORY_TEXT[tid]], U), (tid, cap))

    def test_base_edges_equal_reference_engine_caps_9_and_11(self):
        for tid in THEORIES:
            mine, U = self._edges(tid, 9, T11)
            self.assertEqual(mine, build_edges(
                [infix_eq(e) for e in THEORY_TEXT[tid]], U), tid)
        for tid in ('0038', '0600', '0584'):
            mine, U = self._edges(tid, 11, T11)
            self.assertEqual(mine, build_edges(
                [infix_eq(e) for e in THEORY_TEXT[tid]], U), tid)

    def test_symmetry(self):
        rw = Rewriter(T11, 9, THEORIES['0584'])
        for u in range(T11.n):
            if T11.size[u] <= 7:
                for w in rw.step(u):
                    self.assertIn(u, rw.step(w))

    def test_direction_both_ways(self):
        # (x*y)*z -> x*(z*y) forwards and x*(z*y) -> (x*y)*z backwards
        rw = Rewriter(T11, 5, [parse_equation('**xyz=*x*zy')])
        self.assertIn(pid('*x*zy'), rw.step(pid('**xyz')))
        self.assertIn(pid('**xyz'), rw.step(pid('*x*zy')))

    def test_repeated_variables(self):
        rw = Rewriter(T11, 9, [parse_equation('**xxy=**xyx')])
        # x := y*z, y := x  (repeated x binds the same compound subterm)
        self.assertIn(pid('***yzx*yz'), rw.step(pid('***yz*yzx')))
        # unequal subterms for the repeated variable do not match
        self.assertEqual(rw.step(pid('***yz*zyx')), ())
        self.assertEqual(rw.root(pid('**xyz')), [])

    def test_nested_contexts(self):
        rw = Rewriter(T11, 11, [parse_equation('*xy=*yx')])
        s = pid('*x*y*zx')        # x*(y*(z*x))
        got = {T11.text(w) for w in rw.step(s)}
        self.assertEqual(got, {'**y*zxx', '*x**zxy', '*x*y*xz'})

    def test_fresh_variables_match_reference(self):
        eq = ('*x*yy', '*x*zz')   # z occurs on one side only
        rw = Rewriter(T11, 7, [(parse_prefix(eq[0]), parse_prefix(eq[1]))])
        U = Universe(7)
        ref_eq = (infix('x*(y*y)'), infix('x*(z*z)'))
        for t in [infix('x*(y*y)'), infix('(x*x)*(y*(z*z))'),
                  infix('x*((y*z)*(y*z))')]:
            ref = rewrite_neighbours(t, [ref_eq], U)
            mine = {T11.tree(w) for w in rw.step(T11.intern(t))}
            self.assertEqual(mine, ref)

    def test_cap_crossing_in_bounded_presentations(self):
        # needs 9-node intermediates in 0600; 9- and 11-node ones in 0584
        self.assertEqual(dist('0600', 7, '*x*x*xx', '**xx*xx'), -1)
        self.assertEqual(dist('0600', 9, '*x*x*xx', '**xx*xx'), 5)
        self.assertEqual([dist('0584', c, '*x*x*yx', '*x**yxy')
                          for c in (7, 9, 11)], [-1, -1, 7])
        self.assertEqual([dist('0218', c, '**xx*xy', '**y*xyy')
                          for c in (7, 9, 11)], [7, 6, 6])

    def test_exact_distance_independent_of_cap(self):
        for s, t in [('*y*x*xz', '*y**xxz'), ('**xyz', '*x*zy')]:
            vals = {dist('0038', c, s, t) for c in (7, 9, 11)}
            self.assertEqual(len(vals), 1)

    def test_bidirectional_equals_plain_bfs(self):
        rnd = random.Random(7)
        for tid in ('0038', '0600', '0584'):
            g = graph(tid, 9)
            verts = [u for u in range(T11.n) if T11.size[u] in (7, 9)]
            for _ in range(40):
                s = rnd.choice(verts)
                ref = plain_bfs(s, g.base.step)
                for t in rnd.sample(verts, 10) + rnd.sample(list(ref), min(3, len(ref))):
                    self.assertEqual(bidirectional(s, t, g.base.step),
                                     ref.get(t, -1))


class TestDistancesAgainstOracle(unittest.TestCase):
    """d0, dA, dB, dAB at cap 7 against Floyd-Warshall on box-certified
    edge sets built by the separate opus_ref engine."""

    def test_random_rows(self):
        rnd = random.Random(1461)
        cap = 7
        U = Universe(cap)
        T = TermTable(cap)
        for tid in ('0038', '1461', '0218', '0600', '0584'):
            eqs = [infix_eq(e) for e in THEORY_TEXT[tid]]
            base = build_edges(eqs, U)
            D = all_pairs(len(U), base)
            g = Graph(T, THEORIES[tid], cap, exact=EXACT[tid])
            # candidate lemmas: random connected pairs of <= 5 nodes
            small = [i for i, t in enumerate(U.terms) if U.size[i] <= 5]
            lem = []
            while len(lem) < 4:
                i, j = rnd.sample(small, 2)
                if D[i][j] not in (float('inf'), 0, 1):
                    lem.append((U.terms[i], U.terms[j]))
            sets = {}
            for k in range(4):
                for m in range(k, 4):
                    ls = [lem[k]] if k == m else [lem[k], lem[m]]
                    e, _, _ = augmented_edges(base, ls, U, 'box_certified')
                    sets[(k, m)] = all_pairs(len(U), e)
            rws = [g.lemma_rewriter(k, (lem[k][0], lem[k][1]))
                   for k in range(4)]
            for _ in range(60):
                i, j = rnd.sample(range(len(U)), 2)
                s, t = T.intern(U.terms[i]), T.intern(U.terms[j])
                d0 = D[i][j]
                exp0 = -1 if d0 == float('inf') else d0
                self.assertEqual(g.distance(s, t), exp0)
                for (k, m), DD in sets.items():
                    rw = (rws[k],) if k == m else (rws[k], rws[m])
                    v = DD[i][j]
                    self.assertEqual(g.distance(s, t, rw),
                                     -1 if v == float('inf') else v,
                                     (tid, k, m))


class TestDistancesAgainstReferenceAtCap9(unittest.TestCase):
    """Lemma overlays at cap 9 against BFS on box-certified edge sets from
    the separate opus_ref engine."""

    def test_rows(self):
        from opus_ref.graph import bfs
        rnd = random.Random(38)
        cap = 9
        U = Universe(cap)
        for tid in ('0038', '0600', '0584'):
            eqs = [infix_eq(e) for e in THEORY_TEXT[tid]]
            base = build_edges(eqs, U)
            g = graph(tid, cap)
            lem = [(infix('x*(x*y)'), infix('(x*x)*y')),
                   (infix('(x*x)*y'), infix('y*(x*y)')),
                   (infix('x*(x*(x*x))'), infix('(x*x)*(x*x)'))]
            rws = [g.lemma_rewriter(k, lem[k]) for k in range(3)]
            adjs = {}
            for combo in [(0,), (1,), (2,), (0, 1), (1, 2), (0, 2)]:
                e, _, _ = augmented_edges(base, [lem[k] for k in combo], U,
                                          'box_certified')
                adjs[combo] = adjacency(len(U), e)
            badj = adjacency(len(U), base)
            nine = [i for i in range(len(U)) if U.size[i] >= 7]
            for _ in range(8):
                i = rnd.choice(nine)
                ref0 = bfs(badj, i)
                refs = {c: bfs(a, i) for c, a in adjs.items()}
                s = T11.intern(U.terms[i])
                for j in rnd.sample(nine, 6):
                    t = T11.intern(U.terms[j])
                    self.assertEqual(g.distance(s, t), ref0[j])
                    for c, r in refs.items():
                        self.assertEqual(
                            g.distance(s, t, tuple(rws[k] for k in c)),
                            r[j], (tid, c))


# ====================================================================== CLI

def write_csv(path, header, rows):
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def read_csv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.reader(fh))


class CliCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.inp = os.path.join(self.tmp.name, 'in.csv')
        self.out = os.path.join(self.tmp.name, 'out.csv')

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, mode, header, rows, raw=None):
        if raw is not None:
            with open(self.inp, 'wb') as fh:
                fh.write(raw)
        else:
            write_csv(self.inp, header, rows)
        p = subprocess.run([sys.executable, CLI, mode, self.inp, self.out],
                           capture_output=True, text=True)
        return p

    def ok(self, mode, rows):
        p = self.run_cli(mode, modes.HEADERS[mode][0], rows)
        self.assertEqual(p.returncode, 0, p.stderr)
        got = read_csv(self.out)
        self.assertEqual(got[0], modes.HEADERS[mode][1])
        return got[1:]

    def fails(self, mode, rows=None, header=None, raw=None):
        if os.path.exists(self.out):
            os.unlink(self.out)
        p = self.run_cli(mode, header or modes.HEADERS[mode][0], rows or [],
                         raw=raw)
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn('input error', p.stderr)
        self.assertFalse(os.path.exists(self.out))
        return p.stderr


class TestDistancesCli(CliCase):
    L = '*x*xy=**xxy'           # x*(x*y) = (x*x)*y, base distance 2 in 0038

    def test_single_and_pair_and_empty_b(self):
        rows = [
            ['s1', '0038', '9', '*y*x*xz=*y**xxz', self.L, ''],
            ['p1', '0038', '9', '*y*x*xz=*y**xxz', self.L, '**xyz=*x*zy'],
        ]
        got = self.ok('distances', rows)
        self.assertEqual(got, [['s1', '2', '1', '', ''],
                               ['p1', '2', '1', '2', '1']])

    def test_disconnected_is_minus_one_even_with_joining_lemma(self):
        # endpoints disconnected at cap 7 in 0600; the lemma is a true
        # theorem (distance 5 at cap 9) but its instance is not certified
        lem = '*x*x*xx=**xx*xx'
        rows = [['d', '0600', '7', '*x*x*xx=**xx*xx', lem, '**xyz=**yzx'],
                ['c', '0600', '9', '*x*x*xx=**xx*xx', lem, '']]
        got = self.ok('distances', rows)
        self.assertEqual(got, [['d', '-1', '-1', '-1', '-1'],
                               ['c', '5', '1', '', '']])

    def test_row_order_and_ids_preserved_across_groups(self):
        rows = []
        for k, (tid, cap) in enumerate([('0038', '9'), ('0600', '9'),
                                        ('0038', '7'), ('0600', '9'),
                                        ('0038', '9')]):
            rows.append(['id-%d-%s' % (9 - k, tid), tid, cap,
                         '*y*x*xz=*y**xxz', self.L, ''])
        got = self.ok('distances', rows)
        self.assertEqual([r[0] for r in got], [r[0] for r in rows])

    def test_matches_library(self):
        tgt = ('**xx*xy', '**y*xyy')
        got = self.ok('distances', [['r', '0218', '9', '='.join(tgt),
                                     '*x*xy=**xxy', '']])
        self.assertEqual(got[0][1], str(dist('0218', 9, *tgt)))

    def test_malformed(self):
        good = ['r', '0038', '9', '*y*x*xz=*y**xxz', self.L, '']
        self.fails('distances', [good], header=['row_id', 'theory', 'cap',
                                                'target', 'a'])
        self.fails('distances', [good + ['extra']])
        self.fails('distances', [good, good])                   # dup id
        for col, val in [(0, ''), (1, '9999'), (1, '38'), (1, '0038 '),
                         (2, '09'), (2, '15'), (2, 'nine'), (2, '-9'),
                         (3, '*y*x*xz'), (3, '*y*x*xz=*y**xxa'),
                         (3, '**x*xy*xy=**x*xy*xy'),            # > cap 7?
                         (4, ''), (4, 'x=y=z'), (5, self.L),
                         (5, '*x*xy=**xxy|*xy=*yx')]:
            row = list(good)
            row[col] = val
            if col == 3 and val.startswith('**x*xy'):
                row[2] = '7'
            self.fails('distances', [row])
        self.fails('distances', raw=b'\xef\xbb\xbf' +
                   b'row_id,theory,cap,target,a,b\n')
        self.fails('distances', raw=b'row_id,theory,cap,target,a,b\n'
                   b'r,0038,9,\xff,x,\n')
        self.fails('distances', raw=b'')

    def test_no_eval_of_input(self):
        msg = self.fails('distances', [['r', '0038', '9',
                                        '__import__("os")=x', self.L, '']])
        self.assertIn('illegal character', msg)


class TestProofsCli(CliCase):
    def test_valid_and_invalid_paths(self):
        lem = '*x*xy=**xxy'
        rows = [
            # shortest: x*(x*y) <-> (x*y)*x <-> (x*x)*y
            ['ok', '0038', '7', lem, '*x*xy|**xyx|**xxy'],
            # wrong start
            ['start', '0038', '7', lem, '**xyx|**xxy'],
            # illegal step (skips the middle)
            ['jump', '0038', '7', lem, '*x*xy|*x*xy|**xxy'],
            # legal but not shortest
            ['long', '0038', '7', lem,
             '*x*xy|**xyx|**xxy|**xyx|**xxy'],
            # endpoints reversed
            ['rev', '0038', '7', lem, '**xxy|**xyx|*x*xy'],
            # proof of the reversed lemma is fine
            ['rev2', '0038', '7', '**xxy=*x*xy', '**xxy|**xyx|*x*xy'],
            # intermediate above the cap
            ['over', '0600', '7', '*x*x*xx=**xx*xx',
             '*x*x*xx|**xx*xx'],
            # disconnected lemma at this cap
            ['disc', '0600', '7', '*x*x*xx=**xx*xx',
             '*x*x*xx|*x*x*xx|**xx*xx'],
        ]
        got = self.ok('proofs', rows)
        self.assertEqual(got, [['ok', '1', '2'], ['start', '0', '2'],
                               ['jump', '0', '2'], ['long', '0', '2'],
                               ['rev', '0', '2'], ['rev2', '1', '2'],
                               ['over', '0', '-1'], ['disc', '0', '-1']])

    def test_cap_crossing_proof(self):
        g = graph('0600', 9)
        s, t = pid('*x*x*xx'), pid('**xx*xx')
        # reconstruct one shortest path by BFS parents
        prev = {s: None}
        frontier = [s]
        while t not in prev:
            nxt = []
            for u in frontier:
                for w in g.base.step(u):
                    if w not in prev:
                        prev[w] = u
                        nxt.append(w)
            frontier = nxt
        path = [t]
        while prev[path[-1]] is not None:
            path.append(prev[path[-1]])
        path.reverse()
        text = '|'.join(T11.text(u) for u in path)
        self.assertTrue(any(T11.size[u] == 9 for u in path))
        got = self.ok('proofs', [['a', '0600', '9', '*x*x*xx=**xx*xx', text],
                                 ['b', '0600', '7', '*x*x*xx=**xx*xx', text]])
        self.assertEqual(got, [['a', '1', '5'], ['b', '0', '-1']])

    def test_malformed(self):
        self.fails('proofs', [['r', '0038', '7', '*x*xy=**xxy',
                               '*x*xy||**xxy']])
        self.fails('proofs', [['r', '0038', '7', '*x*xy=**xxy',
                               '*x*xy|**xyq']])
        self.fails('proofs', [['r', '0038', '7', '*x*xy', '*x*xy']])
        self.fails('proofs', [['r', '0038', '7', '*x*xy=**xxy', '']])


class TestDirectCli(CliCase):
    def test_closed_open_repeated_and_nonroot(self):
        lem = '*x*xy=**xxy'
        rows = [
            # instance at a non-root position with x := y, y := z
            ['nonroot', '0038', '9', '*y*x*xz=*y**xxz', lem],
            # instance with a compound repeated variable x := z*x
            ['repeat', '0038', '11', '*y**zx**zxy=*y***zx*zxy',
             '**xyz=*x*zy|' + lem],
            # same shape but the repeated variable would need z*x = x*z
            ['norepeat', '0038', '11', '*y**zx**xzy=*y***zx*xzy', lem],
            # two lemma steps apart: not closed
            ['two', '0038', '9', '*y*x*xz=**yx*xz', lem],
        ]
        for r in rows:
            self.assertGreaterEqual(dist(r[1], int(r[2]),
                                         *r[3].split('=')), 2, r[0])
        got = self.ok('direct', rows)
        self.assertEqual(got, [['nonroot', '1'], ['repeat', '1'],
                               ['norepeat', '0'], ['two', '0']])

    def test_reverse_direction_closes(self):
        got = self.ok('direct', [['r', '0038', '9', '*y**xxz=*y*x*xz',
                                  '*x*xy=**xxy']])
        self.assertEqual(got, [['r', '1']])

    def test_precondition_and_malformed(self):
        # base distance 1 (an axiom step) violates the precondition
        self.fails('direct', [['r', '0038', '7', '**xyz=*x*zy',
                               '*x*xy=**xxy']])
        # disconnected target
        self.fails('direct', [['r', '0600', '7', '*x*x*xx=**xx*xx',
                               '*x*x*xx=**xx*xx']])
        self.fails('direct', [['r', '0038', '7', '*x*xy=**xxy', '']])
        self.fails('direct', [['r', '0038', '7', '*x*xy=**xxy',
                               '*x*xy=**xxy|']])


class TestUsage(CliCase):
    def test_bad_mode_and_same_path(self):
        p = subprocess.run([sys.executable, CLI, 'scores', 'a', 'b'],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        write_csv(self.inp, modes.HEADERS['direct'][0], [])
        p = subprocess.run([sys.executable, CLI, 'direct', self.inp,
                            self.inp], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)

    def test_header_only_round_trip(self):
        for m in modes.MODES:
            self.assertEqual(self.ok(m, []), [])

    def test_quoted_opaque_row_ids(self):
        rid = 'a,b "c" é/1'
        got = self.ok('direct', [[rid, '0038', '9', '*y*x*xz=*y**xxz',
                                  '*x*xy=**xxy']])
        self.assertEqual(got, [[rid, '1']])


if __name__ == '__main__':
    unittest.main()
