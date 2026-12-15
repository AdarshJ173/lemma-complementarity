"""Bounded rewrite graphs on interned terms, built lazily.

One Graph object holds one presentation at one cap.  Nothing is built for
the whole universe up front: a vertex's base neighbours are computed the
first time a search touches it and then memoised, so an exact presentation
only ever materialises the components that rows actually visit, and a
bounded presentation at cap 13 materialises one giant component once per
(theory, cap) group.  Lemma instances are a sparse overlay: one memo per
lemma, filled only for vertices that a search expands.  No dense matrix and
no per-row copy of the graph is ever made.

Semantics (frozen protocol, Section 2):
  * vertices: every ordered term over x, y, z with node count <= cap;
  * a rule l = r is applied in both directions, at every subterm, with any
    consistent substitution (repeated pattern variables bind equal
    subterms); variables on one side only take every term that fits;
  * results over the cap are dropped, self-loops are dropped, edges are
    undirected and unweighted;
  * lemma instance edges are kept only when both endpoints lie in the same
    base component at this cap ('box_certified').  Distances are exact BFS.
"""

from .prefix import VARS, leaf_counts, tree_size


def _vars_of(t, acc=None):
    if acc is None:
        acc = set()
    if isinstance(t, str):
        acc.add(t)
    else:
        _vars_of(t[0], acc)
        _vars_of(t[1], acc)
    return acc


class Rule:
    """One directed rewrite lhs -> rhs."""

    def __init__(self, lhs, rhs):
        self.lhs = lhs
        self.rhs = rhs
        self.fresh = tuple(sorted(_vars_of(rhs) - _vars_of(lhs)))
        counts = leaf_counts(rhs)
        self.fresh_occ = tuple(counts[v] for v in self.fresh)
        self.rhs_size = tree_size(rhs)


def directed(equations):
    out = []
    for l, r in equations:
        out.append(Rule(l, r))
        out.append(Rule(r, l))
    return out


class Rewriter:
    """All one-step rewrites of a term (any position, both directions)
    under a fixed list of equations, memoised, bounded by `cap`."""

    def __init__(self, table, cap, equations):
        self.T = table
        self.cap = cap
        self.rules = directed(equations)
        self.memo = {}
        self._by_size = None

    # -- matching on ids
    def _match(self, pat, u, sigma):
        T = self.T
        stack = [(pat, u)]
        while stack:
            p, v = stack.pop()
            if isinstance(p, str):
                b = sigma.get(p)
                if b is None:
                    sigma[p] = v
                elif b != v:
                    return False
            else:
                if v < 3:
                    return False
                stack.append((p[1], T.right[v]))
                stack.append((p[0], T.left[v]))
        return True

    def _build(self, pat, sigma):
        if isinstance(pat, str):
            return sigma[pat]
        a = self._build(pat[0], sigma)
        if a is None:
            return None
        b = self._build(pat[1], sigma)
        if b is None:
            return None
        w = self.T.pair.get((a, b))
        if w is None or self.T.size[w] > self.cap:
            return None
        return w

    def _terms_up_to(self, s):
        if self._by_size is None:
            self._by_size = [u for u in range(self.T.n)
                             if self.T.size[u] <= self.cap]
        return [u for u in self._by_size if self.T.size[u] <= s]

    def _fresh_assignments(self, rule, sigma):
        """Extend sigma over the rule's fresh variables (those on the output
        side only) with every combination of terms for which the
        instantiated output side still fits under the cap."""
        size = self.T.size
        counts = leaf_counts(rule.rhs)
        used = rule.rhs_size + sum(counts[v] * (size[sigma[v]] - 1)
                                   for v in counts if v in sigma)
        out = []

        def rec(k, s, used):
            if k == len(rule.fresh):
                out.append(dict(s))
                return
            v, occ = rule.fresh[k], rule.fresh_occ[k]
            room = self.cap - used
            for t in self._terms_up_to(1 + room // occ):
                s[v] = t
                rec(k + 1, s, used + occ * (size[t] - 1))
            s.pop(v, None)

        if used <= self.cap:
            rec(0, dict(sigma), used)
        return out

    def root(self, u):
        T = self.T
        out = []
        for rule in self.rules:
            sigma = {}
            if not self._match(rule.lhs, u, sigma):
                continue
            if not rule.fresh:
                w = self._build(rule.rhs, sigma)
                if w is not None:
                    out.append(w)
                continue
            for s2 in self._fresh_assignments(rule, sigma):
                w = self._build(rule.rhs, s2)
                if w is not None:
                    out.append(w)
        return out

    def step(self, u):
        """Tuple of distinct terms != u reachable in one step, within cap."""
        got = self.memo.get(u)
        if got is not None:
            return got
        T = self.T
        res = set(self.root(u))
        if u >= 3:
            a, b = T.left[u], T.right[u]
            pair = T.pair
            size = T.size
            cap = self.cap
            for a2 in self.step(a):
                w = pair.get((a2, b))
                if w is not None and size[w] <= cap:
                    res.add(w)
            for b2 in self.step(b):
                w = pair.get((a, b2))
                if w is not None and size[w] <= cap:
                    res.add(w)
        res.discard(u)
        got = tuple(sorted(res))
        self.memo[u] = got
        return got


class Graph:
    """Base graph of one presentation at one cap, plus lemma overlays."""

    MAX_LEMMA_MEMO = 4_000_000   # total memo entries kept across lemmas

    def __init__(self, table, theory_rules, cap, exact=False):
        if cap > table.cap:
            raise ValueError('table smaller than cap')
        self.T = table
        self.cap = cap
        self.exact = exact
        self.base = Rewriter(table, cap, theory_rules)
        self.comp = {}           # vertex -> component id (lazily labelled)
        self.comp_size = []
        self.d0_cache = {}
        self.lemmas = {}         # lemma key -> Rewriter
        self.rejected = 0        # lemma edges dropped by box filter

    # -- base connectivity
    def component(self, u):
        c = self.comp.get(u)
        if c is not None:
            return c
        c = len(self.comp_size)
        self.comp[u] = c
        frontier = [u]
        n = 1
        step = self.base.step
        comp = self.comp
        while frontier:
            nxt = []
            for v in frontier:
                for w in step(v):
                    if w not in comp:
                        comp[w] = c
                        nxt.append(w)
            n += len(nxt)
            frontier = nxt
        self.comp_size.append(n)
        return c

    # -- lemma overlays
    def lemma_rewriter(self, eq_key, equation):
        rw = self.lemmas.get(eq_key)
        if rw is None:
            total = sum(len(r.memo) for r in self.lemmas.values())
            if total > self.MAX_LEMMA_MEMO:
                self.lemmas.clear()
            rw = Rewriter(self.T, self.cap, [equation])
            self.lemmas[eq_key] = rw
        return rw

    def neighbours_fn(self, lemma_rws, comp_id):
        base = self.base.step
        comp = self.comp
        if not lemma_rws:
            return base

        def nb(u):
            out = list(base(u))
            for rw in lemma_rws:
                for w in rw.step(u):
                    if comp.get(w) == comp_id:
                        out.append(w)
                    else:
                        self.rejected += 1
            return out
        return nb

    # -- distances
    def distance(self, s, t, lemma_rws=()):
        """Exact shortest distance from s to t; -1 if disconnected.  Lemma
        edges are box-certified against the base component of s."""
        if s == t:
            return 0
        cs = self.component(s)
        if self.comp.get(t) != cs:
            return -1
        if not lemma_rws:
            key = (s, t) if s < t else (t, s)
            d = self.d0_cache.get(key)
            if d is None:
                d = bidirectional(s, t, self.base.step)
                self.d0_cache[key] = d
            return d
        return bidirectional(s, t, self.neighbours_fn(lemma_rws, cs))


def bidirectional(s, t, nb):
    """Whole-layer bidirectional BFS on an undirected graph.  Expands the
    smaller frontier one full layer at a time and returns, at the first
    layer where the two searches meet, the minimum of ds + dt over the
    meeting vertices (exact).  Returns -1 if either side exhausts."""
    if s == t:
        return 0
    ds = {s: 0}
    dt = {t: 0}
    fs = [s]
    ft = [t]
    ks = kt = 0
    while fs and ft:
        if len(fs) <= len(ft):
            frontier, mine, other, k = fs, ds, dt, ks + 1
        else:
            frontier, mine, other, k = ft, dt, ds, kt + 1
        nxt = []
        best = -1
        for u in frontier:
            for w in nb(u):
                if w in mine:
                    continue
                mine[w] = k
                nxt.append(w)
                o = other.get(w)
                if o is not None:
                    c = k + o
                    if best < 0 or c < best:
                        best = c
        if best >= 0:
            return best
        if mine is ds:
            fs, ks = nxt, k
        else:
            ft, kt = nxt, k
    return -1


def plain_bfs(s, nb):
    """Distances from s to everything reachable (used only in tests)."""
    dist = {s: 0}
    frontier = [s]
    k = 0
    while frontier:
        k += 1
        nxt = []
        for u in frontier:
            for w in nb(u):
                if w not in dist:
                    dist[w] = k
                    nxt.append(w)
        frontier = nxt
    return dist
