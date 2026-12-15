"""Frozen Phase 1 rules (PREREGISTRATION.md at 7e78ec32), as pure functions.

Nothing here reads benchmark data.  It exists so the frozen arithmetic,
tie rules and hash formats can be tested on synthetic gold cases and reused
to audit Codex's outputs.  All ratios are exact Fractions and every
threshold is decided by comparing integer products, never rounded floats.
"""

import hashlib
from fractions import Fraction

from .prefix import InputError, parse_prefix

SHARE_MIN = Fraction(15, 100)     # positive share must be strictly above
GAP_MIN = Fraction(5, 100)        # normalized gaps must be at least


# ------------------------------------------------------------ identity keys

def _rename_first_occurrence(text):
    m = {}
    out = []
    for ch in text:
        if ch in 'xyz':
            if ch not in m:
                m[ch] = 'xyz'[len(m)]
            out.append(m[ch])
        else:
            out.append(ch)
    return ''.join(out)


def canonical_identity(left, right):
    """Smaller (ASCII) of the two orientations 'l=r' and 'r=l', each with
    variables renamed jointly across both sides in first-occurrence order."""
    parse_prefix(left)
    parse_prefix(right)
    a = _rename_first_occurrence(left + '=' + right)
    b = _rename_first_occurrence(right + '=' + left)
    return min(a, b)


def pair_key(a, b):
    """Two different identity keys, sorted, joined by '+'."""
    if a == b:
        raise InputError('a pair needs two different identities')
    return '+'.join(sorted((a, b)))


def pair_members(pk):
    a, b = pk.split('+')
    return a, b


def slash(*keys):
    """Compound hash key: e.g. pair/target or identity/target."""
    return '/'.join(keys)


# ------------------------------------------------------------- hash order

def hash_input(family, C, M, purpose, key):
    for name, v in (('family', family), ('purpose', purpose), ('key', key)):
        if not isinstance(v, str) or v == '' or '|' in v or \
                any(c.isspace() for c in v):
            raise InputError('bad %s for hash input: %r' % (name, v))
    for name, v in (('C', C), ('M', M)):
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            raise InputError('%s must be a positive int' % name)
    return 'LC1|%s|%d|%d|%s|%s' % (family, C, M, purpose, key)


def hash_digest(family, C, M, purpose, key):
    s = hash_input(family, C, M, purpose, key)
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def hash_order(keys, family, C, M, purpose, digest=None):
    """Ascending digest, ties broken by ASCII key.  `digest` may be
    injected by tests to force ties."""
    dig = digest or (lambda k: hash_digest(family, C, M, purpose, k))
    return sorted(keys, key=lambda k: (dig(k), k))


# ------------------------------------------------------------- dominance

def distances_dominated(d0, dA, dB=None, dAB=None):
    """Finite values with dAB <= min(dA,dB) <= max(dA,dB) <= d0."""
    vals = [d0, dA] + ([dB, dAB] if dB is not None else [])
    if any(v is None or v < 0 for v in vals):
        return False
    if dB is None:
        return dA <= d0
    return dAB <= min(dA, dB) <= max(dA, dB) <= d0


def filter_edge_sets(cands):
    """Section 2 step 3.  cands: key -> (frozenset E, total_nodes).
    Drop empty E; among identical E keep the smallest node total, then the
    smallest key; drop any survivor whose E is a strict subset of another
    survivor's.  Returns (kept keys sorted, log dict)."""
    log = {'input': len(cands), 'empty': 0, 'duplicate': 0, 'subsumed': 0}
    by_set = {}
    for k, (E, nodes) in cands.items():
        if not E:
            log['empty'] += 1
            continue
        best = by_set.get(E)
        if best is None or (nodes, k) < best:
            if best is not None:
                log['duplicate'] += 1
            by_set[E] = (nodes, k)
        else:
            log['duplicate'] += 1
    survivors = {k: E for E, (_, k) in by_set.items()}
    kept = []
    for k, E in survivors.items():
        if any(E < F for j, F in survivors.items() if j != k):
            log['subsumed'] += 1
        else:
            kept.append(k)
    kept.sort()
    log['kept'] = len(kept)
    return kept, log


# ------------------------------------------------------------- scoring

class Evaluation:
    """Per-target distances for one fixed target list.

    d0:      target -> base distance
    single:  identity key -> {target -> dX}
    pair:    pair key -> {target -> dAB}
    """

    def __init__(self, targets, d0, single, pair):
        self.targets = list(targets)
        if len(set(self.targets)) != len(self.targets):
            raise InputError('duplicate target in list')
        self.d0 = d0
        self.single = single
        self.pair = pair
        for t in self.targets:
            for k in single:
                if not distances_dominated(d0[t], single[k][t]):
                    raise InputError('single %s violates dominance on %s'
                                     % (k, t))
            for pk in pair:
                a, b = pair_members(pk)
                if not distances_dominated(d0[t], single[a][t],
                                           single[b][t], pair[pk][t]):
                    raise InputError('pair %s violates dominance on %s'
                                     % (pk, t))

    def restrict(self, targets):
        return Evaluation(targets, self.d0, self.single, self.pair)

    def S_single(self, k):
        return sum(self.d0[t] - self.single[k][t] for t in self.targets)

    def S_pair(self, pk):
        return sum(self.d0[t] - self.pair[pk][t] for t in self.targets)

    def delta(self, pk, t):
        a, b = pair_members(pk)
        return (self.single[a][t] + self.single[b][t]
                - self.d0[t] - self.pair[pk][t])

    def P(self, pk):
        return sum(max(0, self.delta(pk, t)) for t in self.targets)

    def N(self, pk):
        return sum(self.delta(pk, t) for t in self.targets)

    def positive_count(self, pk):
        return sum(1 for t in self.targets if self.delta(pk, t) > 0)

    def histogram(self, pk):
        h = {}
        for t in self.targets:
            d = self.delta(pk, t)
            h[d] = h.get(d, 0) + 1
        return dict(sorted(h.items()))

    def hidden_only_count(self, pk):
        """Targets with dA = dB = d0 > dAB."""
        a, b = pair_members(pk)
        return sum(1 for t in self.targets
                   if self.single[a][t] == self.single[b][t] == self.d0[t]
                   > self.pair[pk][t])

    def singles_scores(self):
        return {k: self.S_single(k) for k in self.single}

    def pair_scores(self, pairs=None):
        return {pk: self.S_pair(pk) for pk in (self.pair if pairs is None
                                              else pairs)}


def ratio(num, den):
    """Exact fraction, or None (missing) when the denominator is zero."""
    return None if den == 0 else Fraction(num, den)


def rank_singles(S):
    """Descending S, ties by ascending key."""
    return sorted(S, key=lambda k: (-S[k], k))


def best_tied_rank(S, k):
    return 1 + sum(1 for j in S if S[j] > S[k])


def top_with_ties(S, n):
    """Singles scoring at least as much as the n-th ranked single."""
    order = rank_singles(S)
    if len(order) < n:
        return set(order)
    cut = S[order[n - 1]]
    return {k for k in S if S[k] >= cut}


def pairs_among(members, all_pairs):
    m = set(members)
    return sorted(pk for pk in all_pairs if set(pair_members(pk)) <= m)


def greedy_pairs(S, all_pairs):
    top = max(S.values())
    firsts = {k for k in S if S[k] == top}
    return sorted(pk for pk in all_pairs
                  if firsts & set(pair_members(pk)))


def best_of(scores, eligible):
    """(best score, chosen pair, all tied pairs).  Ties -> smallest key."""
    if not eligible:
        return None, None, []
    top = max(scores[pk] for pk in eligible)
    tied = sorted(pk for pk in eligible if scores[pk] == top)
    return top, tied[0], tied


def certificate_U(S):
    order = rank_singles(S)
    a, b = order[0], order[1]
    return S[a] + S[b], pair_key(a, b)


def select(ev, pool_size_min=7):
    """Selection on T.  Returns the frozen W, comparator lists and U."""
    S = ev.singles_scores()
    pairs = sorted(ev.pair)
    PS = ev.pair_scores()
    out = {'pool_size': len(S), 'singles': S,
           'ranking': rank_singles(S)}
    if len(S) < pool_size_min:
        out['evaluable'] = False
        out['pair_scores'] = PS
        return out
    out['evaluable'] = True
    sw, w, wt = best_of(PS, pairs)
    r_list = pairs_among(top_with_ties(S, 6), pairs)
    r4_list = pairs_among(top_with_ties(S, 4), pairs)
    g_list = greedy_pairs(S, pairs)
    sr, r, rt = best_of(PS, r_list)
    sg, g, gt = best_of(PS, g_list)
    u, upair = certificate_U(S)
    half = len(S) // 2
    out.update(W=w, W_ties=wt, S_W=sw, R=r, R_ties=rt, S_R=sr,
               R_list=r_list, R4_list=r4_list,
               R4=best_of(PS, r4_list)[1], G=g, G_ties=gt, S_G=sg,
               G_list=g_list, U=u, U_pair=upair,
               W_member_bottom_half=any(best_tied_rank(S, m) > half
                                        for m in pair_members(w)))
    return out


def _threshold_checks(sw, p, n, s_r, s_g):
    share = ratio(p, sw)
    net_share = ratio(n, sw)
    gap_r = ratio(sw - s_r, sw)
    gap_g = ratio(sw - s_g, sw)
    ok = (sw > 0 and 20 * p > 3 * sw and n > 0
          and 20 * (sw - s_r) >= sw and 20 * (sw - s_g) >= sw)
    return {'S_W': sw, 'P': p, 'N': n, 'positive_share': share,
            'net_share': net_share, 'gap_R': gap_r, 'gap_G': gap_g,
            'raw_gap_R': sw - s_r, 'raw_gap_G': sw - s_g,
            'S_R': s_r, 'S_G': s_g, 'thresholds_pass': ok}


def breadth_needed(n, floor_min):
    return max(floor_min, -(-n // 100))


def deletion_row(ev, w):
    """Row with the largest Delta for W, then largest d0 - dAB, then the
    smallest target key."""
    return min(ev.targets, key=lambda t: (-ev.delta(w, t),
                                          -(ev.d0[t] - ev.pair[w][t]), t))


def concentration(values, top):
    """Fraction of the sum carried by the `top` largest values (ties by key
    order of the input list).  values: list of (key, value)."""
    total = sum(v for _, v in values)
    if total == 0:
        return None
    vs = sorted(values, key=lambda kv: (-kv[1], kv[0]))
    return Fraction(sum(v for _, v in vs[:top]), total)


def test1(ev, w, r_list, g_list, breadth_floor):
    """Test 1 on one list with W and both comparator lists frozen.

    breadth_floor is 5 on T (and cap audits) and 20 on H.  Comparators are
    the maxima over the frozen lists on this list's targets."""
    PS = ev.pair_scores(set(r_list) | set(g_list) | {w})
    s_r = best_of(PS, r_list)
    s_g = best_of(PS, g_list)
    full = _threshold_checks(PS[w], ev.P(w), ev.N(w), s_r[0], s_g[0])
    full['R_best'] = s_r[1]
    full['G_best'] = s_g[1]
    n = len(ev.targets)
    pos = ev.positive_count(w)
    need = breadth_needed(n, breadth_floor)
    full.update(n=n, positive_count=pos, breadth_needed=need,
                breadth_pass=pos >= need)
    gone = deletion_row(ev, w)
    red = ev.restrict([t for t in ev.targets if t != gone])
    RPS = red.pair_scores(set(r_list) | set(g_list) | {w})
    rr = best_of(RPS, r_list)
    rg = best_of(RPS, g_list)
    reduced = _threshold_checks(RPS[w], red.P(w), red.N(w), rr[0], rg[0])
    reduced.update(removed=gone, positive_count=red.positive_count(w),
                   R_best=rr[1], G_best=rg[1])
    pos_c = [(t, max(0, ev.delta(w, t))) for t in ev.targets]
    sav_c = [(t, ev.d0[t] - ev.pair[w][t]) for t in ev.targets]
    full['concentration'] = {
        'P_top1': concentration(pos_c, 1), 'P_top5': concentration(pos_c, 5),
        'S_top1': concentration(sav_c, 1), 'S_top5': concentration(sav_c, 5)}
    return {'full': full, 'reduced': reduced,
            'pass': (full['thresholds_pass'] and full['breadth_pass']
                     and reduced['thresholds_pass'])}


def test2(ev, w):
    """Stronger certificate on a full list: S(W) > U, with U recomputed
    from this list's own single scores."""
    u, upair = certificate_U(ev.singles_scores())
    sw = ev.S_pair(w)
    return {'S_W': sw, 'U': u, 'U_pair': upair, 'margin': sw - u,
            'pass': sw > u}
