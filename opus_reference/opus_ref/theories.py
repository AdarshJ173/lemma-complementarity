"""The seven axiom systems, as transcribed in the assignment.

Source cited in the assignment: Mathematica Incognita (arXiv:2612.19017),
Appendix A.7, Table 9.  Whether this transcription matches the paper is
recorded separately in FINDINGS.md; this file is the assignment's text.
"""

from .terms import parse_equation

THEORY_TEXT = {
    '0038': ['(x*x)*y = (x*y)*x', '(x*y)*z = x*(z*y)'],
    '1461': ['(x*y)*y = y*(y*x)', '(x*y)*z = (y*z)*x'],
    '0218': ['(x*x)*y = (y*x)*y', '(x*y)*z = x*(z*y)'],
    '0600': ['(x*x)*y = y*(x*y)', '(x*y)*z = (y*z)*x'],
    '1109': ['(x*y)*x = y*(x*y)', '(x*y)*z = x*(z*y)'],
    '1146': ['(x*y)*x = y*(y*x)', '(x*y)*z = (y*z)*x'],
    '0584': ['(x*x)*y = y*(x*y)', '(x*y)*x = x*y'],
}

THEORY_ORDER = ['0038', '1461', '0218', '0600', '1109', '1146', '0584']


def theory(name):
    return [parse_equation(s) for s in THEORY_TEXT[name]]
