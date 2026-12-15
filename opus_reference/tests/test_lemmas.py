import unittest
from collections import deque

from opus_ref.graph import bfs
from opus_ref.lemmas import (augmented_edges, complementarity, dist,
                             is_instance, lemma_edges, one_step_closes)
from opus_ref.rewrite import (Universe, adjacency, build_edges,
                              generative_edges)
from opus_ref.terms import parse, parse_equation, rename
from opus_ref.theories import THEORY_ORDER, theory
from tests.oracle import restricted_all_pairs

P = parse
E = parse_equation
COMM = [E('x*y = y*x')]
ASSOC = [E('(x*y)*z = x*(y*z)')]


def distance_one_identities(eqs, u):
    edges = build_edges(eqs, u)
    return [(u.terms[i], u.terms[j]) for i, j in sorted(edges)]


class TestLemmaInstances(unittest.TestCase):
    def test_axiom_as_lemma_adds_nothing(self):
        u = Universe(9)
        for name in THEORY_ORDER:
            base = build_edges(theory(name), u)
            for ax in theory(name):
                _, added, _ = augmented_edges(base, [ax], u)
                self.assertEqual(added, set(), (name, ax))

    def test_every_distance_one_identity_is_redundant(self):
        # C[s l] = C[s r] as a universal lemma only yields axiom instances.
        u = Universe(7)
        for name in THEORY_ORDER:
            base = build_edges(theory(name), u)
            for ident in distance_one_identities(theory(name), u)[:60]:
                self.assertTrue(lemma_edges(ident, u) <= base,
                                (name, ident))

    def test_lemma_instances_match_generative_construction(self):
        u = Universe(9)
        for lem in (E('(x*x)*y = y*(x*y)'),       # repeated variable
                    E('x*((y*z)*x) = (x*y)*(z*x)'),
                    E('(x*y)*x = x*y')):           # size changing
            self.assertEqual(lemma_edges(lem, u), generative_edges([lem], u))

    def test_renaming_and_reversal_give_identical_edges(self):
        u = Universe(9)
        lem = E('(x*y)*z = x*(z*y)')
        ren = (rename(lem[0], {'x': 'z', 'y': 'x', 'z': 'y'}),
               rename(lem[1], {'x': 'z', 'y': 'x', 'z': 'y'}))
        self.assertEqual(lemma_edges(lem, u), lemma_edges(ren, u))
        self.assertEqual(lemma_edges(lem, u),
                         lemma_edges((lem[1], lem[0]), u))

    def test_instance_lemma_is_subsumed(self):
        u = Universe(9)
        general = E('(x*y)*z = x*(z*y)')
        special = E('(x*x)*(y*z) = x*((y*z)*x)')
        self.assertTrue(is_instance(general, special))
        self.assertFalse(is_instance(special, general))
        self.assertTrue(lemma_edges(special, u) <= lemma_edges(general, u))
        self.assertTrue(lemma_edges(special, u) < lemma_edges(general, u))

    def test_is_instance_respects_repeated_variables(self):
        self.assertFalse(is_instance(E('(x*x)*y = y'), E('(x*y)*z = z')))
        self.assertTrue(is_instance(E('(x*x)*y = y'),
                                    E('((y*z)*(y*z))*x = x')))
        self.assertFalse(is_instance(E('(x*x)*y = y'),
                                     E('((y*z)*(y*z))*x = y*z')))


class TestDistancesUnderAugmentation(unittest.TestCase):
    def test_hand_computed_commutativity_fixture(self):
        u = Universe(5)
        target = (P('(x*y)*z'), P('z*(y*x)'))
        r = complementarity(COMM, target, COMM[0], target, u)
        # dA: the target itself as a lemma closes it in one step (leakage)
        # dB: the axiom as a lemma is redundant
        self.assertEqual(r, {'d0': 2, 'dA': 1, 'dB': 2, 'dAB': 1,
                             'Delta': 0})

    def test_lemma_equal_to_renamed_target_leaks(self):
        u = Universe(5)
        target = (P('(x*y)*z'), P('z*(y*x)'))
        renamed = (P('(y*z)*x'), P('x*(z*y)'))
        self.assertTrue(one_step_closes(renamed, target, u))

    def test_monotone_and_delta_bounds_on_toy_theory(self):
        u = Universe(9)
        base = build_edges(ASSOC, u)
        lemmas = [E('((x*y)*z)*x = x*((y*z)*x)'),
                  E('(x*(y*z))*x = x*(y*(z*x))'),
                  E('((x*y)*z)*y = x*(y*(z*y))'),
                  E('(x*y)*(z*x) = (x*(y*z))*x')]
        targets = [(P('(((x*y)*z)*x)*y'), P('x*(y*(z*(x*y)))')),
                   (P('(((x*y)*z)*x)*y'), P('(x*(y*z))*(x*y)')),
                   (P('((x*(y*z))*x)*y'), P('x*((y*(z*x))*y)'))]
        for a in lemmas:
            for b in lemmas:
                ea, _, _ = augmented_edges(base, [a], u)
                eb, _, _ = augmented_edges(base, [b], u)
                eab, _, _ = augmented_edges(base, [a, b], u)
                for s, t in targets:
                    d0, da = dist(base, u, s, t), dist(ea, u, s, t)
                    db, dab = dist(eb, u, s, t), dist(eab, u, s, t)
                    self.assertLessEqual(da, d0)
                    self.assertLessEqual(db, d0)
                    self.assertLessEqual(dab, min(da, db))
                    delta = da + db - d0 - dab
                    self.assertLessEqual(delta, min(da, db) - dab)
                    if a == b:
                        self.assertLessEqual(delta, 0)

    def test_bfs_agrees_with_oracle_after_augmentation(self):
        u = Universe(9)
        base = build_edges(ASSOC, u)
        lem = E('((x*y)*z)*x = x*((y*z)*x)')
        edges, _, _ = augmented_edges(base, [lem], u)
        adj = adjacency(len(u), edges)
        src = u.index[P('(((x*y)*z)*x)*y')]
        dist0 = bfs(adj, src)
        comp = [v for v in range(len(u)) if dist0[v] >= 0]
        pos, fw = restricted_all_pairs(comp, edges)
        for v in comp:
            self.assertEqual(dist0[v], fw[pos[src]][pos[v]])


class TestPinnedFixtures(unittest.TestCase):
    """Values pinned from scripts/delta_fixtures.py; the positive case was
    also checked by hand from the printed geodesic in FINDINGS.md."""

    def test_positive_delta_toy(self):
        r = complementarity(ASSOC, E('((x*x)*x)*x = x*((x*x)*x)'),
                            E('((x*x)*y)*x = x*(x*(y*x))'),
                            (P('((x*x)*(x*x))*x'), P('x*(((x*x)*x)*x)')),
                            Universe(9))
        self.assertEqual(r, {'d0': 3, 'dA': 3, 'dB': 3, 'dAB': 2,
                             'Delta': 1})

    def test_global_lemma_crosses_box_components(self):
        lem = E('((x*x)*x)*x = x*((x*x)*x)')   # true in 0600, needs 9 nodes
        target = (P('((x*x)*x)*x'), P('x*((x*x)*x)'))
        g = complementarity(theory('0600'), lem, theory('0600')[1], target,
                            Universe(7), 'global')
        c = complementarity(theory('0600'), lem, theory('0600')[1], target,
                            Universe(7), 'box_certified')
        self.assertEqual((g['d0'], g['dA'], g['Delta']), (None, 1, None))
        self.assertEqual((c['d0'], c['dA'], c['Delta']), (None, None, None))
        self.assertEqual(dist(build_edges(theory('0600'), Universe(9)),
                              Universe(9), *target), 5)


class TestAbstractTreeCounterexample(unittest.TestCase):
    """Codex's point: a tree base graph can still give Delta > 0."""

    def _d(self, n, edges, s, t):
        adj = [[] for _ in range(n)]
        for a, b in edges:
            adj[a].append(b)
            adj[b].append(a)
        dist = [-1] * n
        dist[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    q.append(w)
        return dist[t]

    def test_tree(self):
        # path s=0-1-2-3-4=t, branch 2-5-6-7=u
        tree = [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (5, 6), (6, 7)]
        A, B = [(0, 7)], [(7, 4)]
        d0 = self._d(8, tree, 0, 4)
        da = self._d(8, tree + A, 0, 4)
        db = self._d(8, tree + B, 0, 4)
        dab = self._d(8, tree + A + B, 0, 4)
        self.assertEqual((d0, da, db, dab), (4, 4, 4, 2))
        self.assertEqual(da + db - d0 - dab, 2)


class TestBoxCertifiedMode(unittest.TestCase):
    def test_certified_never_changes_components(self):
        from opus_ref.graph import components
        u = Universe(7)
        for name in THEORY_ORDER:
            base = build_edges(theory(name), u)
            comp, sizes = components(adjacency(len(u), base))
            lem = theory(name)[0]
            lem2 = (lem[1], P('x'))       # unproved junk is filtered out too
            edges, _, rej = augmented_edges(base, [lem, lem2], u,
                                            'box_certified', comp)
            comp2, sizes2 = components(adjacency(len(u), edges))
            self.assertEqual(sorted(sizes), sorted(sizes2))


if __name__ == '__main__':
    unittest.main()
