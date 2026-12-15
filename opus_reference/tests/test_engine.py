import unittest
from itertools import combinations

from opus_ref.graph import (Canonicaliser, bfs, census, components)
from opus_ref.rewrite import (Universe, adjacency, build_edges,
                              generative_edges, rewrite_neighbours)
from opus_ref.terms import (catalan, expected_universe_size, leaves, match,
                            parse, parse_equation, show, size, substitute,
                            universe)
from opus_ref.theories import THEORY_ORDER, theory
from tests.oracle import all_pairs

P = parse
E = parse_equation
COMM = [E('x*y = y*x')]
ASSOC = [E('(x*y)*z = x*(y*z)')]
AC = COMM + ASSOC


class TestTerms(unittest.TestCase):
    def test_universe_counts_match_closed_form(self):
        for m in (1, 3, 5, 7, 9):
            u = universe(m)
            self.assertEqual(len(u), expected_universe_size(m))
            self.assertEqual(len(set(u)), len(u))
            self.assertTrue(all(size(t) <= m for t in u))
        self.assertEqual(len(universe(9)), 3873)

    def test_node_count_includes_leaves_and_operators(self):
        self.assertEqual(size(P('x')), 1)
        self.assertEqual(size(P('x*y')), 3)
        self.assertEqual(size(P('(x*y)*(z*x)')), 7)

    def test_parse_show_roundtrip(self):
        for t in universe(7):
            self.assertEqual(P(show(t)), t)

    def test_ambiguous_chain_rejected(self):
        with self.assertRaises(ValueError):
            P('x*y*z')

    def test_order_matters(self):
        self.assertNotEqual(P('x*y'), P('y*x'))
        self.assertNotEqual(P('(x*y)*z'), P('x*(y*z)'))


class TestMatching(unittest.TestCase):
    def test_repeated_variable_with_composite_substitution(self):
        s = match(P('(x*x)*y'), P('((y*z)*(y*z))*x'))
        self.assertEqual(s, {'x': P('y*z'), 'y': 'x'})

    def test_invalid_repeated_variable_match(self):
        self.assertIsNone(match(P('(x*x)*y'), P('(x*y)*z')))
        self.assertIsNone(match(P('(x*x)*y'), P('((y*z)*(z*y))*x')))
        self.assertIsNone(match(P('(x*y)*x'), P('(x*y)*y')))

    def test_variable_cannot_match_operator_pattern(self):
        self.assertIsNone(match(P('x*y'), P('x')))

    def test_substitution(self):
        self.assertEqual(substitute(P('x*(z*y)'), {'x': P('y*y'), 'y': 'x',
                                                    'z': 'z'}),
                         P('(y*y)*(z*x)'))


class TestRewriting(unittest.TestCase):
    def test_non_root_rewrite(self):
        u = Universe(9)
        nb = rewrite_neighbours(P('x*((x*y)*z)'), [E('(x*y)*z = x*(z*y)')], u)
        self.assertIn(P('x*(x*(z*y))'), nb)

    def test_reverse_rewrite(self):
        u = Universe(7)
        nb = rewrite_neighbours(P('x*(z*y)'), [E('(x*y)*z = x*(z*y)')], u)
        self.assertIn(P('(x*y)*z'), nb)

    def test_composite_substitution_at_root(self):
        u = Universe(9)
        t = P('((y*z)*(y*z))*x')
        nb = rewrite_neighbours(t, [E('(x*x)*y = (x*y)*x')], u)
        self.assertIn(P('((y*z)*x)*(y*z)'), nb)

    def test_self_loops_discarded(self):
        u = Universe(5)
        self.assertEqual(rewrite_neighbours(P('x*x'), COMM, u), set())
        for i, j in build_edges(COMM, u):
            self.assertNotEqual(i, j)

    def test_cap_respected(self):
        # x*y = x used right-to-left introduces a fresh y: x -> x*t
        u = Universe(3)
        self.assertEqual(rewrite_neighbours('x', [E('x*y = x')], u),
                         {P('x*x'), P('x*y'), P('x*z')})
        u5 = Universe(5)
        nb = rewrite_neighbours('x', [E('x*y = x')], u5)
        self.assertEqual(len(nb), 3 + 9)          # x*v and x*(v*w)
        self.assertTrue(all(size(t) <= 5 for t in nb))

    def test_size_changing_rule_cap(self):
        # (x*y)*x = x*y right-to-left grows by 2 nodes; blocked at the cap
        u = Universe(5)
        nb = rewrite_neighbours(P('(x*y)*z'), [E('(x*y)*x = x*y')], u)
        self.assertEqual(nb, set())
        nb7 = rewrite_neighbours(P('(x*y)*z'), [E('(x*y)*x = x*y')],
                                 Universe(7))
        # only the inner x*y can grow at cap 7; growing the root needs 9 nodes
        self.assertEqual(nb7, {P('((x*y)*x)*z')})
        nb9 = rewrite_neighbours(P('(x*y)*z'), [E('(x*y)*x = x*y')],
                                 Universe(9))
        self.assertIn(P('((x*y)*z)*(x*y)'), nb9)

    def test_neighbour_relation_is_symmetric(self):
        for name in THEORY_ORDER:
            u = Universe(7)
            eqs = theory(name)
            for t in u.terms:
                for s in rewrite_neighbours(t, eqs, u):
                    self.assertIn(t, rewrite_neighbours(s, eqs, u),
                                  (name, show(t), show(s)))

    def test_matching_equals_generative_construction(self):
        for m in (5, 7):
            u = Universe(m)
            for name in THEORY_ORDER:
                self.assertEqual(build_edges(theory(name), u),
                                 generative_edges(theory(name), u),
                                 (name, m))
            for eqs in (COMM, ASSOC, [E('x*y = x')], [E('(x*x)*y = y')]):
                self.assertEqual(build_edges(eqs, u),
                                 generative_edges(eqs, u))

    def test_edges_deduplicated(self):
        u = Universe(7)
        eqs = theory('0038') + theory('0038')      # duplicated axioms
        self.assertEqual(build_edges(eqs, u), build_edges(theory('0038'), u))


class TestKnownGraphs(unittest.TestCase):
    def test_ac_components_closed_form(self):
        # Under AC every term is connected exactly to the terms with the same
        # leaf multiset: Cat(k-1) * multinomial(k; counts) vertices.
        from math import factorial
        from collections import Counter
        u = Universe(9)
        adj = adjacency(len(u), build_edges(AC, u))
        comp, sizes = components(adj)
        groups = {}
        for i, t in enumerate(u.terms):
            key = tuple(sorted(Counter(leaves(t)).items()))
            groups.setdefault(key, set()).add(comp[i])
        self.assertTrue(all(len(c) == 1 for c in groups.values()))
        self.assertEqual(len(sizes), len(groups))     # 3+6+10+15+21 = 55
        self.assertEqual(len(sizes), 55)
        for key in groups:
            k = sum(c for _, c in key)
            expected = catalan(k - 1) * factorial(k)
            for _, c in key:
                expected //= factorial(c)
            (cid,) = groups[key]
            self.assertEqual(sizes[cid], expected, key)

    def test_associahedron(self):
        # Associativity alone: components = fixed leaf word; 5 leaves gives
        # the 14-vertex rotation graph with diameter 4 and 21 edges.
        u = Universe(9)
        edges = build_edges(ASSOC, u)
        adj = adjacency(len(u), edges)
        comp, sizes = components(adj)
        i = u.index[P('(((x*y)*z)*x)*y')]
        members = [v for v in range(len(u)) if comp[v] == comp[i]]
        self.assertEqual(len(members), 14)
        self.assertEqual(max(max(bfs(adj, v)[w] for w in members)
                             for v in members), 4)
        self.assertEqual(sum(1 for a, b in edges if comp[a] == comp[i]), 21)

    def test_pentagon(self):
        u = Universe(7)
        adj = adjacency(len(u), build_edges(ASSOC, u))
        d = bfs(adj, u.index[P('((x*y)*z)*x')])
        self.assertEqual(d[u.index[P('x*(y*(z*x))')]], 2)
        self.assertEqual(d[u.index[P('(x*(y*z))*x')]], 1)

    def test_bfs_agrees_with_floyd_warshall(self):
        for name in THEORY_ORDER:
            u = Universe(7)
            edges = build_edges(theory(name), u)
            adj = adjacency(len(u), edges)
            fw = all_pairs(len(u), edges)
            for s in range(0, len(u), 7):
                d = bfs(adj, s)
                for t in range(len(u)):
                    exp = fw[s][t]
                    self.assertEqual(d[t], -1 if exp == float('inf') else exp)


class TestCanonicalisation(unittest.TestCase):
    def setUp(self):
        self.u = Universe(7)
        self.c = Canonicaliser(self.u)
        self.i = self.u.index

    def k(self, a, b):
        return self.c.key(self.i[P(a)], self.i[P(b)])

    def test_commutativity_not_collapsed_to_trivial(self):
        # canonicalising endpoints separately would send y*x to x*y
        self.assertNotEqual(self.k('x*y', 'y*x'), self.k('x*y', 'x*y'))
        self.assertNotEqual(self.k('x*y', 'y*x'), self.k('x*y', 'x*x'))

    def test_joint_renaming_and_reversal(self):
        self.assertEqual(self.k('x*y', 'y*x'), self.k('z*y', 'y*z'))
        self.assertEqual(self.k('(x*y)*z', 'x*(z*y)'),
                         self.k('y*(x*z)', '(y*z)*x'))

    def test_independent_renaming_is_not_allowed(self):
        # rename only the right side: x*(y*z) -> y*(x*z) is a different law
        self.assertNotEqual(self.k('(x*y)*z', 'x*(y*z)'),
                            self.k('(x*y)*z', 'y*(x*z)'))

    def test_class_count_by_brute_force(self):
        from opus_ref.terms import ALL_PERMUTATIONS, rename
        pairs = list(combinations(range(len(self.u)), 2))[:20000]
        seen = {}
        for a, b in pairs:
            ta, tb = self.u.terms[a], self.u.terms[b]
            orbit = set()
            for p in ALL_PERMUTATIONS:
                x, y = rename(ta, p), rename(tb, p)
                orbit.add(frozenset((x, y)))
            rep = min(tuple(sorted(show(t) for t in o)) for o in orbit)
            seen.setdefault(rep, set()).add(self.c.key(a, b))
        self.assertTrue(all(len(v) == 1 for v in seen.values()))

    def test_distances_invariant_under_renaming(self):
        for name in THEORY_ORDER:
            u = Universe(7)
            edges = build_edges(theory(name), u)
            res = census(u, adjacency(len(u), edges), edges)
            self.assertEqual(res['canonical_distance_inconsistencies'], 0)
            self.assertEqual(res['reachable_pairs'],
                             res['reachable_pairs_check'])


if __name__ == '__main__':
    unittest.main()
