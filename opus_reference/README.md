# opus_reference: independent reference engine for bounded equational rewriting

An independent Python implementation (standard library only, Python 3.10+;
run here on 3.13.18) of the bounded rewrite graphs used in the Lemma
Complementarity project. It was written from the assignment text alone.
Codex's source code, census and results in this repository were not opened.

Nothing here runs the research sweep or looks for synergy in any benchmark.

## Layout

| Path | What it is |
|---|---|
| `opus_ref/terms.py` | Terms as recursive tuples (`'x'` or `(left, right)`), node count, enumeration, parsing, positions, matching, substitution |
| `opus_ref/theories.py` | The seven axiom systems as given in the assignment |
| `opus_ref/rewrite.py` | Bounded rewrite graph by matching, plus a second, matching-free "contexts x substitutions" construction used for cross-checking |
| `opus_ref/graph.py` | BFS, components, joint-renaming canonicaliser, the census |
| `opus_ref/lemmas.py` | Lemma augmentation (`global` and `box_certified`), d0/dA/dB/dAB/Delta, instance and leakage helpers |
| `tests/` | 41 unit tests, plus a Floyd-Warshall oracle that shares no code with the engine |
| `scripts/run_census.py` | Verification Task 1 |
| `scripts/cross_check.py` | Engine edges vs the matching-free construction, every theory, M = 5, 7, 9 |
| `scripts/delta_fixtures.py` | Verification Task 2 deterministic fixtures (synthetic and toy theories) |
| `scripts/pitfalls.py` | Task 3 pitfalls 1-2: box audit and cap-growth audit |
| `scripts/redundancy.py` | Task 3 pitfall 3: hidden redundancy among candidate lemmas |
| `scripts/toy_delta.py` | Task 3 pitfall 4: complementarity on the toy associativity theory only |
| `results/` | Raw outputs (JSON, CSV, logs) from the runs reported in `FINDINGS.md` |
| `FINDINGS.md` | Results, issues, counterexamples; verified vs expected vs untested |
| `check_phase1.py`, `phase1check/` | Blind Phase 1 checker (distances, proofs, direct) and frozen-rule arithmetic; see `PHASE1_CHECKER.md` |
| `tests/test_phase1_*.py` | 55 tests for the Phase 1 checker and synthetic gold cases for the frozen rules |

## Conventions (as implemented)

* Variables `x, y, z`; one binary operator `*`; ordered full binary trees.
* Node count = leaves + internal `*` nodes. Universe = every distinct term with node count <= M (66, 471 and 3873 terms at M = 5, 7, 9).
* Vertex numbering: terms sorted by (node count, fully parenthesised string).
* A rule `l = r` is applied in both directions, at every position, with the substitution found by syntactic matching (repeated pattern variables must bind to identical subterms). If one side has a variable the other lacks, every universe term is tried for it, within the cap. None of the seven theories needs this.
* A rewrite that leaves the term unchanged is a self-loop and is dropped. A result over the cap is dropped. Edges are undirected, unweighted and deduplicated.
* Vertices are never quotiented under renaming. Only for counting distinct identities is a pair `{a, b}` canonicalised: one variable permutation applied jointly to both endpoints, plus endpoint reversal.
* "Reachable non-identical pairs" are unordered pairs `{a, b}`, `a != b`, in the same component.
* Identity distance bins: 1, 2-3, 4-6, 7-12, 13+ (the 1 bin is extra).

## Reproduce

From this directory (`opus_reference/`):

```
python3 -m unittest discover -s tests -t .
python3 scripts/run_census.py --caps 5 7 9 --out results
python3 scripts/cross_check.py --caps 5 7 9 --out results
python3 scripts/delta_fixtures.py results
python3 scripts/pitfalls.py --out results
python3 scripts/redundancy.py results
python3 scripts/toy_delta.py results
```

Measured wall times on this run (4-core cloud container, Python 3.13.18):
tests 41 s; census, all 21 runs, about 13 s total; cross-check about 18 s;
fixtures about 2 s; pitfalls audit about 12 min; redundancy about 4 min;
toy Delta about 13 s. Per-run times are in the JSON files.

## Outputs

* `results/census.csv`, `results/census.json`: one row per theory and cap.
* `results/distance_histograms.csv`: unordered pair counts by distance.
* `results/cross_check_generative.json`: engine vs matching-free edges.
* `results/delta_fixtures.json`, `results/toy_delta_assoc.json`.
* `results/pitfalls_box_audit.json`, `results/redundancy.json`.
