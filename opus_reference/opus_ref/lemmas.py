"""Lemma augmentation and the complementarity quantity Delta.

A lemma is a proved identity (l, r) between two terms of the universe.  Its
variables are read as universally quantified, exactly like an axiom, so the
lemma contributes every context and substitution instance that fits under
the cap, in both directions.

Two augmentation modes:
  'global'        every instance edge is added.  Sound as mathematics
                  (the lemma is a theorem), but an instance can join two
                  vertices that the base box graph does not connect.
  'box_certified' an instance edge is added only when its endpoints are
                  already connected in the base graph at the same cap,
                  so every shortcut has an expansion inside the box.
"""

from .graph import bfs, components
from .rewrite import adjacency, build_edges
from .terms import match


def lemma_edges(lemma, uni):
    return build_edges([lemma], uni)


def augmented_edges(base_edges, lemma_list, uni, mode='global', base_comp=None):
    """Return (edges, added, rejected) where added are lemma edges that were
    not already base edges and rejected are lemma edges dropped by the
    box_certified filter."""
    if mode not in ('global', 'box_certified'):
        raise ValueError(mode)
    if mode == 'box_certified' and base_comp is None:
        base_comp, _ = components(adjacency(len(uni), base_edges))
    edges = set(base_edges)
    added, rejected = set(), set()
    for lem in lemma_list:
        for e in lemma_edges(lem, uni):
            if e in base_edges:
                continue
            if mode == 'box_certified' and base_comp[e[0]] != base_comp[e[1]]:
                rejected.add(e)
                continue
            if e not in edges:
                added.add(e)
                edges.add(e)
    return edges, added, rejected


def dist(edges, uni, a, b):
    """Shortest distance between terms a and b; None if disconnected."""
    i, j = uni.index[a], uni.index[b]
    if i == j:
        return 0
    d = bfs(adjacency(len(uni), edges), i)[j]
    return None if d < 0 else d


def complementarity(base_equations, lemma_a, lemma_b, target, uni,
                    mode='global'):
    """d0, dA, dB, dAB and Delta = dA + dB - d0 - dAB for target (s, t).
    Delta is None when any distance is None (disconnected)."""
    s, t = target
    base = build_edges(base_equations, uni)
    comp = None
    if mode == 'box_certified':
        comp, _ = components(adjacency(len(uni), base))
    ea, _, _ = augmented_edges(base, [lemma_a], uni, mode, comp)
    eb, _, _ = augmented_edges(base, [lemma_b], uni, mode, comp)
    eab, _, _ = augmented_edges(base, [lemma_a, lemma_b], uni, mode, comp)
    d0 = dist(base, uni, s, t)
    da = dist(ea, uni, s, t)
    db = dist(eb, uni, s, t)
    dab = dist(eab, uni, s, t)
    if None in (d0, da, db, dab):
        delta = None
    else:
        delta = da + db - d0 - dab
    return {'d0': d0, 'dA': da, 'dB': db, 'dAB': dab, 'Delta': delta}


def is_instance(general, specific):
    """True if specific = (a, b) is sigma(general) for one sigma applied to
    both sides, in either orientation of general."""
    l, r = general
    a, b = specific
    for x, y in ((l, r), (r, l)):
        s = match(x, a)
        if s is not None and match(y, b, s) is not None:
            return True
    return False


def same_edge_set(lemma_1, lemma_2, uni):
    return lemma_edges(lemma_1, uni) == lemma_edges(lemma_2, uni)


def one_step_closes(lemma, target, uni):
    """True if the target identity is a single lemma step (context and
    substitution instance), i.e. dA would be 1.  A leakage check."""
    s, t = target
    i, j = uni.index[s], uni.index[t]
    e = (i, j) if i < j else (j, i)
    return e in lemma_edges(lemma, uni)
