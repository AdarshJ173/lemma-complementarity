"""Terms as recursive tuples.

A term is either
  * a variable: one of the strings 'x', 'y', 'z'
  * an application of the single binary operator *: a 2-tuple (left, right)

The operator symbol is implicit: every 2-tuple is a '*' node.  Node count
counts every leaf and every internal '*' node, so a term with k leaves has
2k - 1 nodes.  Nothing here assumes associativity or commutativity.
"""

from functools import lru_cache
from itertools import permutations

VARIABLES = ('x', 'y', 'z')


def is_var(t):
    return isinstance(t, str)


def size(t):
    """Total node count (leaves + internal * nodes)."""
    if is_var(t):
        return 1
    return 1 + size(t[0]) + size(t[1])


def leaves(t):
    """Left-to-right list of leaf symbols."""
    if is_var(t):
        return [t]
    return leaves(t[0]) + leaves(t[1])


def variables_of(t):
    return set(leaves(t))


def show(t):
    """Fully parenthesised infix string, root without outer parentheses."""
    if is_var(t):
        return t
    return _show_inner(t[0]) + '*' + _show_inner(t[1])


def _show_inner(t):
    if is_var(t):
        return t
    return '(' + show(t) + ')'


# --------------------------------------------------------------------------
# Parsing.  Grammar:  term := atom ('*' atom)?   atom := var | '(' term ')'
# A bare chain a*b*c is rejected: no associativity convention is assumed.
# --------------------------------------------------------------------------

def parse(s):
    tokens = [c for c in s if not c.isspace()]
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def eat(c):
        if peek() != c:
            raise ValueError('expected %r at %d in %r' % (c, pos[0], s))
        pos[0] += 1

    def atom():
        c = peek()
        if c == '(':
            eat('(')
            t = term()
            eat(')')
            return t
        if c is not None and c.isalpha():
            pos[0] += 1
            return c
        raise ValueError('unexpected %r at %d in %r' % (c, pos[0], s))

    def term():
        a = atom()
        if peek() == '*':
            eat('*')
            b = atom()
            if peek() == '*':
                raise ValueError('ambiguous chain without parentheses in %r' % s)
            return (a, b)
        return a

    t = term()
    if pos[0] != len(tokens):
        raise ValueError('trailing input in %r' % s)
    return t


def parse_equation(s):
    lhs, rhs = s.split('=')
    return (parse(lhs), parse(rhs))


# --------------------------------------------------------------------------
# Enumeration of the term universe
# --------------------------------------------------------------------------

@lru_cache(maxsize=None)
def terms_with_leaves(k, alphabet=VARIABLES):
    """All ordered full binary trees with exactly k leaves over alphabet."""
    if k == 1:
        return tuple(alphabet)
    out = []
    for i in range(1, k):
        for left in terms_with_leaves(i, alphabet):
            for right in terms_with_leaves(k - i, alphabet):
                out.append((left, right))
    return tuple(out)


def universe(max_nodes, alphabet=VARIABLES):
    """Every syntactically distinct term with node count <= max_nodes,
    sorted by (size, string).  The order is the vertex numbering."""
    out = []
    k = 1
    while 2 * k - 1 <= max_nodes:
        out.extend(terms_with_leaves(k, alphabet))
        k += 1
    out.sort(key=lambda t: (size(t), show(t)))
    return out


def catalan(n):
    c = 1
    for i in range(n):
        c = c * 2 * (2 * i + 1) // (i + 2)
    return c


def expected_universe_size(max_nodes, nvars=3):
    total = 0
    k = 1
    while 2 * k - 1 <= max_nodes:
        total += catalan(k - 1) * nvars ** k
        k += 1
    return total


# --------------------------------------------------------------------------
# Positions, subterms, replacement
# --------------------------------------------------------------------------

def positions(t, prefix=()):
    """All positions (paths of 0/1) in pre-order, root first."""
    yield prefix
    if not is_var(t):
        yield from positions(t[0], prefix + (0,))
        yield from positions(t[1], prefix + (1,))


def subterm(t, p):
    for i in p:
        t = t[i]
    return t


def replace(t, p, new):
    if not p:
        return new
    i = p[0]
    if i == 0:
        return (replace(t[0], p[1:], new), t[1])
    return (t[0], replace(t[1], p[1:], new))


# --------------------------------------------------------------------------
# Matching and substitution.  Pattern variables are the variable strings of
# the rule; the term being matched is concrete (its variables are constants).
# --------------------------------------------------------------------------

def match(pattern, term, subst=None):
    """Return a substitution dict with pattern == subst(term), or None.
    Repeated pattern variables must bind to syntactically equal subterms."""
    if subst is None:
        subst = {}
    if is_var(pattern):
        bound = subst.get(pattern)
        if bound is None:
            new = dict(subst)
            new[pattern] = term
            return new
        return subst if bound == term else None
    if is_var(term):
        return None
    s = match(pattern[0], term[0], subst)
    if s is None:
        return None
    return match(pattern[1], term[1], s)


def substitute(t, subst):
    if is_var(t):
        return subst.get(t, t)
    return (substitute(t[0], subst), substitute(t[1], subst))


# --------------------------------------------------------------------------
# Variable permutations (used only for identity deduplication)
# --------------------------------------------------------------------------

ALL_PERMUTATIONS = tuple(
    dict(zip(VARIABLES, img)) for img in permutations(VARIABLES))


def rename(t, perm):
    if is_var(t):
        return perm[t]
    return (rename(t[0], perm), rename(t[1], perm))
