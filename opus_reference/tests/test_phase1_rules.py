"""Synthetic gold tests for the frozen Phase 1 rules (phase1check.rules).

No benchmark data is read.  Every expected number below is worked out by
hand in the comments.  Digests were computed with coreutils sha256sum.
"""

import hashlib
import unittest
from fractions import Fraction
from itertools import combinations

from phase1check.prefix import InputError
from phase1check.rules import (Evaluation, best_of, best_tied_rank,
                               breadth_needed, canonical_identity,
                               certificate_U, deletion_row,
                               distances_dominated, filter_edge_sets,
                               greedy_pairs, hash_digest, hash_input,
                               hash_order, pair_key, rank_singles, select,
                               slash, test1, test2, top_with_ties,
                               _threshold_checks)


def make(targets, d0, save, pair_save=None):
    """save: single -> {target: steps saved}; a pair saves the larger of
    its members' savings per target unless pair_save overrides it."""
    single = {k: {t: d0[t] - save[k].get(t, 0) for t in targets}
              for k in save}
    pairs = {}
    for a, b in combinations(sorted(save), 2):
        pk = pair_key(a, b)
        ps = (pair_save or {}).get(pk, {})
        pairs[pk] = {t: d0[t] - ps.get(t, max(save[a].get(t, 0),
                                              save[b].get(t, 0)))
                     for t in targets}
    return Evaluation(targets, d0, single, pairs)


TARGETS = ['t%02d' % i for i in range(1, 11)]
D0 = {t: 10 for t in TARGETS}
SAVE = {
    'A': {'t07': 2, 't08': 2, 't09': 2, 't10': 2},   # 8
    'B': {'t07': 2, 't08': 2, 't09': 2},             # 6
    'C': {'t08': 2, 't09': 2, 't10': 1},             # 5
    'D': {'t09': 2, 't10': 2},                       # 4
    'E': {'t10': 3},                                 # 3
    'F': {'t07': 1, 't08': 1},                       # 2  (sixth)
    'G': {'t02': 1},                                 # 1
    'H': {'t03': 1},                                 # 1
}
PAIR_SAVE = {
    'A+B': {'t01': 4},                               # 8 + 4 = 12
    'C+D': {'t04': 3, 't05': 2},                     # 6 + 5 = 11
    'G+H': {'t01': 8, 't02': 3, 't03': 3, 't04': 3, 't05': 3,
            't06': 3},                               # 23
}


def gold():
    return make(TARGETS, D0, SAVE, PAIR_SAVE)


class TestHashFormats(unittest.TestCase):
    def test_identity_key(self):
        self.assertEqual(canonical_identity('*yx', '*xy'), '*xy=*yx')
        self.assertEqual(canonical_identity('*x*zy', '**xyz'), '**xyz=*x*zy')
        self.assertEqual(canonical_identity('**zzy', '*z*zy'), '**xxy=*x*xy')
        # joint renaming, not per side: y*x = x*y is not x*y = x*y
        self.assertNotEqual(canonical_identity('*yx', '*xy'), '*xy=*xy')
        # each orientation is renamed separately before taking the minimum
        self.assertEqual(canonical_identity('*zx', '*x*yz'), '*x*yz=*zx')
        with self.assertRaises(InputError):
            canonical_identity('*x', 'x')

    def test_pair_and_slash(self):
        a, b = '*xy=*yx', '**xyz=*x*zy'
        self.assertEqual(pair_key(a, b), '**xyz=*x*zy+*xy=*yx')
        self.assertEqual(pair_key(b, a), pair_key(a, b))
        with self.assertRaises(InputError):
            pair_key(a, a)
        self.assertEqual(slash(pair_key(a, b), '*x*xy=**xxy'),
                         '**xyz=*x*zy+*xy=*yx/*x*xy=**xxy')

    def test_hash_strings_and_digests(self):
        pk = pair_key('*xy=*yx', '**xyz=*x*zy')
        s = hash_input('0218', 7, 9, 'audit-0218', pk)
        self.assertEqual(s, 'LC1|0218|7|9|audit-0218|**xyz=*x*zy+*xy=*yx')
        self.assertEqual(hash_digest('0218', 7, 9, 'audit-0218', pk),
                         hashlib.sha256(s.encode('utf-8')).hexdigest())
        # values computed independently with coreutils sha256sum
        self.assertEqual(
            hash_digest('0038', 9, 11, 'verify-T-0038',
                        slash('**xyz=*x*zy+*x*xy=**xxy', '*y*x*xz=*y**xxz')),
            '6416aea8129229cca53c149296237e2214e174b240f5f31f986973dc9c906bf5')
        self.assertEqual(
            hash_digest('0218+1109', 7, 9, 'pool', '*x*xy=**xxy'),
            '0f8494d8b676e8970b23c74b3a469e4a59d0c54622d79278ca9f8519a8ee3265')
        self.assertEqual(hash_digest('0218', 7, 9, 'audit-0218', pk),
                         GOLD_AUDIT)

    def test_hash_input_rejects(self):
        for args in [('0218 ', 7, 9, 'pool', 'k'), ('0218', 7, 9, 'po ol', 'k'),
                     ('0218', 7, 9, 'pool', 'a|b'), ('0218', '07', 9, 'pool',
                                                     'k'),
                     ('0218', 7, 9, 'pool', ''), ('0218', True, 9, 'pool',
                                                  'k')]:
            with self.assertRaises(InputError, msg=args):
                hash_input(*args)

    def test_order_and_digest_ties(self):
        keys = ['b', 'a', 'c']
        self.assertEqual(hash_order(keys, 'F', 1, 1, 'p', digest=lambda k: 0),
                         ['a', 'b', 'c'])
        dig = {'a': '2', 'b': '1', 'c': '1'}
        self.assertEqual(hash_order(keys, 'F', 1, 1, 'p',
                                    digest=dig.__getitem__),
                         ['b', 'c', 'a'])
        real = hash_order(['x=y', 'y=x', '*xy=*yx'], '0038', 9, 11, 'confirm')
        self.assertEqual(real, sorted(['x=y', 'y=x', '*xy=*yx'], key=lambda k:
                                      hash_digest('0038', 9, 11, 'confirm',
                                                  k)))


GOLD_AUDIT = ('9ad7a5d78ca69a80190d13064d874b0c32df213aab8ca94884219b50addb9411')


class TestDominance(unittest.TestCase):
    def test_distance_order(self):
        self.assertTrue(distances_dominated(5, 4, 3, 2))
        self.assertTrue(distances_dominated(5, 5, 5, 5))
        self.assertTrue(distances_dominated(5, 5))
        self.assertFalse(distances_dominated(5, 6))
        self.assertFalse(distances_dominated(5, 4, 3, 4))     # dAB > min
        self.assertFalse(distances_dominated(5, -1))
        self.assertFalse(distances_dominated(-1, -1, -1, -1))  # not finite
        with self.assertRaises(InputError):
            make(['t'], {'t': 3}, {'A': {'t': 1}, 'B': {}},
                 {'A+B': {'t': 0}})                             # dAB > dA

    def test_edge_set_filter(self):
        cands = {
            'k1': (frozenset(), 3),           # empty E: dropped
            'k2': (frozenset({1, 2}), 7),     # same E as k3, more nodes
            'k3': (frozenset({1, 2}), 5),     # kept for E = {1, 2}
            'k4': (frozenset({1, 2}), 5),     # same nodes, larger key
            'k5': (frozenset({1}), 3),        # strict subset: dropped
            'k6': (frozenset({3}), 9),        # strict subset of k7
            'k7': (frozenset({1, 3}), 9),
        }
        kept, log = filter_edge_sets(cands)
        self.assertEqual(kept, ['k3', 'k7'])
        self.assertEqual(log, {'input': 7, 'empty': 1, 'duplicate': 2,
                               'subsumed': 2, 'kept': 2})
        # subsumption is judged against duplicates' survivors only
        kept, _ = filter_edge_sets({'a': (frozenset({1}), 3),
                                    'b': (frozenset({1}), 3)})
        self.assertEqual(kept, ['a'])


class TestTies(unittest.TestCase):
    S = {'A': 9, 'B': 8, 'C': 7, 'D': 6, 'E': 5, 'F': 4, 'G': 4, 'H': 1}

    def test_ranking_and_cutoff_ties(self):
        S = dict(self.S)
        self.assertEqual(rank_singles(S), list('ABCDEFGH'))
        S2 = dict(S, A=8)
        self.assertEqual(rank_singles(S2)[:2], ['A', 'B'])
        self.assertEqual(best_tied_rank(S, 'G'), 6)
        self.assertEqual(best_tied_rank(S, 'F'), 6)
        self.assertEqual(top_with_ties(S, 6), set('ABCDEFG'))
        self.assertEqual(top_with_ties(S, 4), set('ABCD'))

    def test_greedy_first_place_ties(self):
        S = dict(self.S, B=9)
        pairs = [pair_key(a, b) for a, b in combinations(sorted(S), 2)]
        g = greedy_pairs(S, pairs)
        self.assertEqual(len(g), 7 + 6)
        self.assertTrue(all('A' in p or 'B' in p for p in g))

    def test_pair_ties_smallest_key(self):
        scores = {'A+C': 5, 'A+B': 5, 'B+C': 4}
        self.assertEqual(best_of(scores, list(scores)),
                         (5, 'A+B', ['A+B', 'A+C']))
        self.assertEqual(best_of(scores, []), (None, None, []))

    def test_certificate_uses_first_two_ranked(self):
        S = {'B': 5, 'A': 5, 'C': 5}
        self.assertEqual(certificate_U(S), (10, 'A+B'))


class TestScoringGold(unittest.TestCase):
    def test_single_and_pair_scores(self):
        ev = gold()
        self.assertEqual(ev.singles_scores(), {'A': 8, 'B': 6, 'C': 5,
                                               'D': 4, 'E': 3, 'F': 2,
                                               'G': 1, 'H': 1})
        ps = ev.pair_scores()
        self.assertEqual((ps['G+H'], ps['A+B'], ps['C+D'], ps['A+E']),
                         (23, 12, 11, 9))
        # Delta per target for W = G+H: dA + dB - d0 - dAB
        self.assertEqual([ev.delta('G+H', t) for t in TARGETS],
                         [8, 2, 2, 3, 3, 3, 0, 0, 0, 0])
        self.assertEqual(ev.P('G+H'), 21)
        self.assertEqual(ev.N('G+H'), 21)
        self.assertEqual(ev.N('G+H'), ps['G+H'] - 1 - 1)       # S(AB)-S(A)-S(B)
        self.assertEqual(ev.histogram('G+H'), {0: 4, 2: 2, 3: 3, 8: 1})
        self.assertEqual(ev.hidden_only_count('G+H'), 4)       # t01,t04-t06
        # a default pair has N = -sum(min savings) <= 0
        self.assertEqual(ev.N('A+B'), 12 - 8 - 6)

    def test_selection(self):
        sel = select(gold())
        self.assertTrue(sel['evaluable'])
        self.assertEqual((sel['W'], sel['S_W']), ('G+H', 23))
        self.assertEqual((sel['R'], sel['S_R']), ('A+B', 12))
        self.assertEqual((sel['G'], sel['S_G']), ('A+B', 12))
        self.assertEqual(len(sel['R_list']), 15)               # C(6, 2)
        self.assertEqual(len(sel['G_list']), 7)                # pairs with A
        self.assertEqual(sel['R4'], 'A+B')
        self.assertEqual((sel['U'], sel['U_pair']), (14, 'A+B'))
        self.assertTrue(sel['W_member_bottom_half'])           # rank 7 > 4

    def test_small_pool_unevaluable(self):
        save = {k: SAVE[k] for k in 'ABCDEF'}
        sel = select(make(TARGETS, D0, save))
        self.assertFalse(sel['evaluable'])
        self.assertNotIn('W', sel)

    def test_test1_and_deletion_with_changing_comparator(self):
        ev = gold()
        sel = select(ev)
        res = test1(ev, sel['W'], sel['R_list'], sel['G_list'], 5)
        f, r = res['full'], res['reduced']
        self.assertEqual((f['S_W'], f['P'], f['N'], f['S_R'], f['S_G']),
                         (23, 21, 21, 12, 12))
        self.assertEqual(f['positive_share'], Fraction(21, 23))
        self.assertEqual(f['gap_R'], Fraction(11, 23))
        self.assertEqual((f['positive_count'], f['breadth_needed']), (6, 5))
        self.assertEqual(f['concentration'],
                         {'P_top1': Fraction(8, 21), 'P_top5': Fraction(19, 21),
                          'S_top1': Fraction(8, 23),
                          'S_top5': Fraction(20, 23)})
        # deletion removes t01 (Delta 8).  A+B loses its t01 saving, so the
        # best top-six pair switches to C+D (11) and the best greedy pair to
        # A+E (9, tied with A+G and A+H, smallest key wins).
        self.assertEqual(r['removed'], 't01')
        self.assertEqual((r['S_W'], r['P'], r['N']), (15, 13, 13))
        self.assertEqual((r['R_best'], r['S_R']), ('C+D', 11))
        self.assertEqual((r['G_best'], r['S_G']), ('A+E', 9))
        self.assertEqual(r['gap_R'], Fraction(4, 15))
        self.assertEqual(r['positive_count'], 5)
        self.assertTrue(res['pass'])
        t2 = test2(ev, sel['W'])
        self.assertEqual((t2['U'], t2['margin'], t2['pass']), (14, 9, True))

    def test_deletion_can_fail_test1(self):
        # W's savings almost all on one row: after deletion R wins
        save = dict(SAVE)
        ps = dict(PAIR_SAVE)
        ps['G+H'] = {'t01': 9, 't02': 2, 't03': 2, 't04': 1, 't05': 1,
                     't06': 1}                       # S(W) 16, Delta>0 on 6
        ev = make(TARGETS, D0, save, ps)
        sel = select(ev)
        res = test1(ev, sel['W'], sel['R_list'], sel['G_list'], 5)
        self.assertTrue(res['full']['thresholds_pass'])
        self.assertTrue(res['full']['breadth_pass'])
        self.assertEqual(res['reduced']['S_W'], 7)       # C+D keeps 11
        self.assertEqual(res['reduced']['S_R'], 11)
        self.assertFalse(res['reduced']['thresholds_pass'])
        self.assertFalse(res['pass'])

    def test_breadth(self):
        self.assertEqual(breadth_needed(10, 5), 5)
        self.assertEqual(breadth_needed(500, 5), 5)
        self.assertEqual(breadth_needed(501, 5), 6)
        self.assertEqual(breadth_needed(2000, 20), 20)
        self.assertEqual(breadth_needed(2001, 20), 21)
        ps = dict(PAIR_SAVE)
        ps['G+H'] = {'t01': 9, 't02': 3, 't03': 3, 't04': 3}
        ev = make(TARGETS, D0, SAVE, ps)
        sel = select(ev)
        res = test1(ev, sel['W'], sel['R_list'], sel['G_list'], 5)
        self.assertEqual(res['full']['positive_count'], 4)
        self.assertFalse(res['full']['breadth_pass'])
        self.assertFalse(res['pass'])

    def test_threshold_boundaries_use_integer_products(self):
        # gap exactly 5% passes, positive share exactly 15% fails
        self.assertTrue(_threshold_checks(20, 4, 1, 19, 19)['thresholds_pass'])
        self.assertFalse(_threshold_checks(20, 3, 1, 19, 19)
                         ['thresholds_pass'])
        self.assertFalse(_threshold_checks(20, 4, 1, 20, 0)['thresholds_pass'])
        self.assertFalse(_threshold_checks(20, 4, 0, 0, 0)['thresholds_pass'])
        z = _threshold_checks(0, 0, 0, 0, 0)
        self.assertIsNone(z['positive_share'])
        self.assertIsNone(z['gap_R'])
        self.assertFalse(z['thresholds_pass'])

    def test_deletion_tie_rules(self):
        t = ['a', 'b', 'c']
        d0 = {'a': 6, 'b': 6, 'c': 6}
        save = {'X': {}, 'Y': {}}
        # Delta: a 2, b 2, c 2; d0 - dAB: a 2, b 3, c 3 -> b (smaller key)
        ev = make(t, d0, save, {'X+Y': {'a': 2, 'b': 3, 'c': 3}})
        self.assertEqual(deletion_row(ev, 'X+Y'), 'b')
        ev = make(t, d0, {'X': {'a': 1}, 'Y': {}},
                  {'X+Y': {'a': 3, 'b': 2, 'c': 1}})
        # Delta: a 2, b 2, c 1; d0-dAB: a 3, b 2 -> a
        self.assertEqual(deletion_row(ev, 'X+Y'), 'a')

    def test_frozen_lists_on_confirmation(self):
        # H: same frozen W and lists, maxima recomputed on H's rows only
        ev = gold()
        sel = select(ev)
        h = ev.restrict(['t02', 't03', 't04', 't05', 't06', 't07', 't08',
                         't09', 't10'])
        res = test1(h, sel['W'], sel['R_list'], sel['G_list'], 20)
        self.assertEqual(res['full']['R_best'], 'C+D')
        self.assertEqual(res['full']['breadth_needed'], 20)
        self.assertFalse(res['full']['breadth_pass'])


if __name__ == '__main__':
    unittest.main()
