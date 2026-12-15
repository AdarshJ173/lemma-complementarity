"""Prefix term syntax, the seven presentations, and term interning.

A term is written in prefix (Polish) notation over the variables x, y, z and
the binary operator *, e.g. '**xyz' is (x*y)*z.  Parsing is a hand-written
stack machine over a fixed alphabet; nothing is evaluated.

Pattern trees (for axioms and lemmas) are nested tuples: a variable is the
string 'x', 'y' or 'z' and an application is a 2-tuple (left, right).
Concrete terms (graph vertices) are integer ids in a TermTable.
"""

VARS = ('x', 'y', 'z')
MAX_TEXT = 255          # longest accepted term text (a 13-node term has 13)
MAX_CAP = 13            # largest supported node cap


class InputError(ValueError):
    """Malformed input.  The CLI turns this into a nonzero exit."""


# ---------------------------------------------------------------- parsing

def parse_prefix(text):
    """Parse one prefix term into a pattern tree.  Raises InputError."""
    if not isinstance(text, str) or text == '':
        raise InputError('empty term')
    if len(text) > MAX_TEXT:
        raise InputError('term longer than %d characters' % MAX_TEXT)
    stack = []
    result = None
    for i, ch in enumerate(text):
        if result is not None:
            raise InputError('trailing input at position %d in %r' % (i, text))
        if ch == '*':
            stack.append([])
            continue
        if ch not in VARS:
            raise InputError('illegal character %r at position %d in %r'
                             % (ch, i, text))
        node = ch
        while True:
            if not stack:
                result = node
                break
            top = stack[-1]
            top.append(node)
            if len(top) < 2:
                break
            stack.pop()
            node = (top[0], top[1])
    if result is None:
        raise InputError('incomplete term %r (missing operands)' % text)
    return result


def parse_equation(text):
    """'L=R' with both sides prefix terms.  Exactly one '='."""
    if not isinstance(text, str) or text.count('=') != 1:
        raise InputError('equation must contain exactly one "=": %r' % (text,))
    left, right = text.split('=')
    return parse_prefix(left), parse_prefix(right)


def parse_list(text, what):
    """A '|' separated list without spaces; no empty items."""
    if not isinstance(text, str) or text == '':
        raise InputError('empty %s list' % what)
    items = text.split('|')
    for it in items:
        if it == '':
            raise InputError('empty item in %s list %r' % (what, text))
    return items


def to_prefix(t):
    if isinstance(t, str):
        return t
    out = []
    stack = [t]
    while stack:
        u = stack.pop()
        if isinstance(u, str):
            out.append(u)
        else:
            out.append('*')
            stack.append(u[1])
            stack.append(u[0])
    return ''.join(out)


def tree_size(t):
    if isinstance(t, str):
        return 1
    return 1 + tree_size(t[0]) + tree_size(t[1])


def leaf_counts(t):
    """Occurrences of each variable, as a dict."""
    out = {}
    stack = [t]
    while stack:
        u = stack.pop()
        if isinstance(u, str):
            out[u] = out.get(u, 0) + 1
        else:
            stack.append(u[0])
            stack.append(u[1])
    return out


# ------------------------------------------------------ the seven theories
# Copied verbatim from the original theories.txt (four prefix terms per row:
# lhs1 rhs1 lhs2 rhs2).

THEORIES_TXT = """\
0038 **xxy **xyx **xyz *x*zy
1461 **xyy *y*yx **xyz **yzx
0218 **xxy **yxy **xyz *x*zy
0600 **xxy *y*xy **xyz **yzx
1109 **xyx *y*xy **xyz *x*zy
1146 **xyx *y*yx **xyz **yzx
0584 **xxy *y*xy **xyx *xy
"""


def parse_theories(text):
    out = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 5 or len(parts[0]) != 4 or not parts[0].isdigit():
            raise InputError('bad theories line %r' % line)
        rules = []
        for k in (1, 3):
            rules.append((parse_prefix(parts[k]), parse_prefix(parts[k + 1])))
        out[parts[0]] = tuple(rules)
    return out


THEORIES = parse_theories(THEORIES_TXT)


def is_balanced(rules):
    """Every variable occurs equally often on both sides of every rule, so
    rewriting preserves node count and variable counts ('exact' system)."""
    return all(leaf_counts(l) == leaf_counts(r) for l, r in rules)


EXACT = {tid: is_balanced(r) for tid, r in THEORIES.items()}


def check_theory(tid):
    if not isinstance(tid, str) or len(tid) != 4 or not tid.isdigit():
        raise InputError('theory id must be four digits: %r' % (tid,))
    if tid not in THEORIES:
        raise InputError('unknown theory id %r' % tid)
    return THEORIES[tid]


def check_cap(text):
    if not isinstance(text, str) or not text.isdigit() or \
            (len(text) > 1 and text[0] == '0'):
        raise InputError('cap must be an unpadded decimal integer: %r'
                         % (text,))
    cap = int(text)
    if cap < 1 or cap > MAX_CAP:
        raise InputError('cap %d outside supported range 1..%d'
                         % (cap, MAX_CAP))
    return cap


# ---------------------------------------------------------------- interning

class TermTable:
    """Every ordered binary term over x, y, z with at most `cap` nodes,
    as integer ids.  ids 0, 1, 2 are x, y, z; ids grow with size."""

    def __init__(self, cap):
        self.cap = cap
        self.left = []
        self.right = []
        self.size = []
        self.pair = {}          # (left_id, right_id) -> id
        by_leaves = {1: []}
        for v in VARS:
            by_leaves[1].append(self._new(-1, -1, 1))
        k = 2
        while 2 * k - 1 <= cap:
            cur = []
            for i in range(1, k):
                for a in by_leaves[i]:
                    for b in by_leaves[k - i]:
                        u = self._new(a, b, 2 * k - 1)
                        self.pair[(a, b)] = u
                        cur.append(u)
            by_leaves[k] = cur
            k += 1
        self.n = len(self.size)

    def _new(self, a, b, s):
        self.left.append(a)
        self.right.append(b)
        self.size.append(s)
        return len(self.size) - 1

    def intern(self, t):
        """Pattern tree -> id, or None if any part exceeds the cap."""
        if isinstance(t, str):
            return VARS.index(t)
        a = self.intern(t[0])
        if a is None:
            return None
        b = self.intern(t[1])
        if b is None:
            return None
        return self.pair.get((a, b))

    def tree(self, u):
        if u < 3:
            return VARS[u]
        return (self.tree(self.left[u]), self.tree(self.right[u]))

    def text(self, u):
        return to_prefix(self.tree(u))
