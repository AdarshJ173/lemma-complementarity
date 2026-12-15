#!/usr/bin/env python3
"""Blind Phase 1 checker.

    python3 opus_reference/check_phase1.py MODE INPUT.csv OUTPUT.csv

MODE is one of distances, proofs, direct.  See PHASE1_CHECKER.md.
Exit status: 0 success, 2 malformed input or usage, 1 internal error.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from phase1check.modes import MODES, check  # noqa: E402
from phase1check.prefix import InputError  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3 or argv[0] not in MODES:
        print('usage: check_phase1.py {%s} INPUT.csv OUTPUT.csv'
              % '|'.join(MODES), file=sys.stderr)
        return 2
    try:
        n = check(argv[0], argv[1], argv[2])
    except InputError as e:
        print('check_phase1: input error: %s' % e, file=sys.stderr)
        return 2
    except OSError as e:
        print('check_phase1: %s' % e, file=sys.stderr)
        return 2
    print('[check_phase1] wrote %d rows to %s' % (n, argv[2]),
          file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
