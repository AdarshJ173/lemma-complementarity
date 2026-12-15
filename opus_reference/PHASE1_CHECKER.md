# Phase 1 blind checker

An independent Python checker for the frozen Phase 1 protocol
(`PREREGISTRATION.md` at `7e78ec32b52e71b6bb4d2c03e6f500e0e2257218`). It was
written from that protocol, the original `theories.txt`, the earlier
`opus_ref` reference engine on this branch's parent (`28bf319`) and the
assignment only. Codex's implementation, outputs, pools, targets and scores
were not opened. No Phase 1 pair, pool or target was run. Standard library
only (tested on Python 3.13.18).

## Commands

From the repository root:

```
python3 opus_reference/check_phase1.py distances INPUT.csv OUTPUT.csv
python3 opus_reference/check_phase1.py proofs    INPUT.csv OUTPUT.csv
python3 opus_reference/check_phase1.py direct    INPUT.csv OUTPUT.csv

python3 -m unittest discover -s opus_reference/tests -t opus_reference
```

The full suite is 96 tests (55 new for this checker, 41 from the earlier
reference engine) and takes about 50 s on a 4-core container.
`-p 'test_phase1*.py'` runs only the 55 new ones (about 15 s).

Exit status: 0 success; 2 malformed input or usage (no output file is
written); 1 internal error (for example a self-check failure). Per-group
progress goes to stderr.

## Input and output

UTF-8 CSV, exact headers, one output row per input row, same order, opaque
`row_id` copied through unchanged (any CSV-quoted text, must be unique and
non-empty).

| Mode | Input header | Output header |
|---|---|---|
| distances | `row_id,theory,cap,target,a,b` | `row_id,d0,dA,dB,dAB` |
| proofs | `row_id,theory,cap,lemma,path` | `row_id,valid,distance` |
| direct | `row_id,theory,cap,target,pool` | `row_id,closed` |

* `theory` is one of the seven four-digit IDs; anything else is rejected.
* `cap` is an unpadded decimal integer from 1 to 13: the base graph's node
  limit, including all smaller terms.
* Terms are prefix strings over `x`, `y`, `z` and binary `*`. An identity is
  two terms joined by one `=`. Lists (`path`, `pool`) are joined by `|` with
  no spaces and no empty items.
* `distances`: `b` empty means a single, and then `dB` and `dAB` are empty.
  Disconnected distances are `-1`. Lemmas are taken as already proved.
* `proofs`: `valid` is 1 only if every path term parses and fits the cap,
  the first term is the lemma's literal left side, the last is its literal
  right side, every consecutive pair is one legal base step (one axiom, one
  direction, one position, one substitution) and the number of steps equals
  the base shortest distance at this cap. `distance` is that independently
  measured distance (`-1` if the sides are disconnected or above the cap).
  A well-formed but wrong proof gives `0`; an unparseable term is malformed.
* `direct`: `closed` is 1 if one instance of a pool identity (either
  direction, any position, any consistent substitution, box-certified)
  joins the target's two endpoints. The precondition "finite base distance
  at least two" is checked, and a violating row fails the run.

Rejected loudly (exit 2, nothing written): wrong or missing header, wrong
field count, byte-order mark, invalid UTF-8, CSV syntax errors, empty or
duplicate `row_id`, unknown or non-four-digit theory, padded or out-of-range
cap, any character other than `* x y z` in a term, incomplete or trailing
terms, not exactly one `=`, empty list items, `a` identical to `b`, target
or lemma sides above the cap in `distances` and `direct`, and a `direct`
row whose base distance is not finite and at least 2. Parsing is a stack
machine over that fixed alphabet plus the `csv` module; nothing is evaluated.

## Semantics

Exactly Section 2 of the frozen protocol, implemented independently of
Codex:

* Vertices are all ordered binary terms over x, y, z with at most `cap`
  nodes (leaves plus `*` nodes).
* Every axiom and lemma is used in both directions, at every subterm, with
  any consistent substitution (a repeated pattern variable must bind
  identical subterms). A variable on one side only would take every term
  that fits; no theory or expected lemma needs this, but it is supported
  and tested.
* Results over the cap and self-loops are dropped; edges are undirected and
  unweighted; distances are exact.
* Lemma instance edges are box-certified: kept only when both endpoints lie
  in the same base component at the active cap. Connectivity is computed by
  this checker at every cap, including 11 and 13. Because every certified
  edge stays inside the source's base component, the filter is "the other
  endpoint is in the source's component". For 0038 and 1461 (the only
  presentations whose axioms preserve every variable count) a rejected
  lemma edge should be impossible; the checker prints a warning if one
  occurs.
* As a self-check every `distances` row must satisfy
  `dAB <= min(dA, dB) <= max(dA, dB) <= d0`, and lemmas never change
  connectivity; a violation aborts with exit 1.

## Bounded-graph performance strategy

* Terms are interned once as integer ids (one table up to the largest cap
  in the file: 34,491 terms at 11, 323,175 at 13).
* Nothing is built for the whole universe up front. A vertex's one-step
  neighbours are computed the first time a search touches it: root matches
  of each directed rule, plus the memoised neighbours of its two children
  lifted through the context with a table lookup that also enforces the cap.
  So only components that rows actually visit are materialised.
* Lemmas are sparse overlays: one memo per distinct lemma, filled only for
  vertices that a search expands. No graph is copied per row and no dense
  all-pairs matrix exists anywhere.
* Distances use whole-layer bidirectional BFS (expand the smaller frontier
  one full layer at a time; at the first layer where the searches meet,
  return the minimum of ds + dt over meeting vertices, which is exact).
  `d0` is cached per target within a group.
* Rows are grouped by (theory, cap). One graph is cached at a time and
  dropped before the next group. Output is written in input order through a
  temporary file and an atomic rename.
* Measured on synthetic targets and lemmas (not Phase 1 data): 120
  distance rows over 0600, 0584 and 1109 at caps 11 and 13 took 5.6 s and
  115 MB peak; the giant cap-13 component of 0600 (about 257,000 vertices)
  materialises in about 2.5 s.

## Frozen-rule arithmetic

`phase1check/rules.py` implements, as pure functions on synthetic data,
the identity key (joint first-occurrence renaming, smaller orientation),
pair keys (`+`), compound keys (`/`), the `LC1|family|C|M|purpose|key`
SHA-256 order with ASCII tie-break, the distance dominance check, the
empty / duplicate / strict-subset edge-set filter, S, Delta, P, N, shares
and gaps as exact fractions decided by integer products, W / R (top six
with ties) / top-four / G (tied for first) selection with smallest-key
tie-breaks, U and Test 2, Test 1 with breadth (5 on T and audits, 20 on H)
and the one-row deletion recomputing comparator maxima over the frozen
lists, and the concentration fractions. It is not wired to any data and
does not need scores as input to the three CLI modes.

## Known limitations

* Caps above 13 are rejected (the term table at 15 would be about 3.2
  million terms, which is impractical in pure Python).
* A lemma side above the cap is rejected in `distances` and `direct`, even
  though it would only contribute no edges; Phase 1 lemmas never exceed C.
* `direct` checks its precondition and therefore builds the base
  component of each target; that is cheap at the Phase 1 caps.
* The box-rejection counter in the stderr log counts rejected lemma edges
  as encountered during searches (with repeats), not the full set E.
* `rules.py` does not implement depth-band quotas, target manifest
  construction or Section 5's audit-union selection; they are covered only
  where the tests exercise the hash formats they rely on.
* Pure Python: suited to the protocol's verification samples (tens to a
  few thousand rows per presentation and cap), not to scoring whole pools.
