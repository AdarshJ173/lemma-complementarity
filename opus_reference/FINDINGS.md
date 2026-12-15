# Findings: independent reference engine (opus_reference)

Date: 15 December 2026. Every number below was produced by the code in this
directory during this run, unless a line says otherwise.

## 0. Independence statement, and two things I must disclose

* I did not open Codex's source code, census or result files. The repository
  was cloned with a sparse checkout containing only `opus_reference/`. I read
  only the list of top-level names (`.gitignore, Makefile, README.md, archive,
  docs, results, src, tests, theories.txt`) to choose a free directory name.
* **Disclosure 1.** Before writing any code I skimmed the user's exported
  session notes (background material) to understand the project. That skim
  showed me three Codex progress lines: "0038 already has 13 candidate
  identities requiring at least 13 steps" at seven nodes, "1,689 appear at
  nine nodes" for 1461, and "the collapsing control has only 330 eligible
  nine-node targets". My census below reproduces 13 and 1,689 as counts of
  canonical identity classes at distance 13+. Because I had seen those two
  numbers first, they are **not blind confirmations**. The engine has no
  tuning knob that could be fitted to them, but please weigh them that way.
  I cannot compare the "330": I do not know how "eligible" was defined. My
  0584 census at M = 9 has 910 canonical identity classes and none at 13+.
* **Disclosure 2.** The same notes show Gemini's table of per-class vertex
  bounds (6, 60, 420 vertices at N = 5, 7, 9 for 0038 and 1461). See 2.3: that
  bound holds for 0038 and 1461 and does not hold for the other five theories.

## 1. Axiom transcription against the primary paper: NOT verified

I confirmed that arXiv:2612.19017 exists: "Mathematica Incognita:
Characterizing Open-Ended Mathematical Exploration in Language Models",
Sabrina Reguyal and Noah D. Goodman, v1 11 Dec 2026, v2 14 Dec 2026. I could
not read Appendix A.7 Table 9. Two fetches of the HTML version were refused by
the fetch service's rate limit (the site itself did not refuse), and this
container's network policy blocks arxiv.org. **The seven axiom systems used
here are exactly the assignment's transcription, unchecked against the
paper.** Someone with browser access should compare `opus_ref/theories.py`
with Table 9.

## 2. Verification Task 1: census (VERIFIED by computation)

Exhaustive BFS from every vertex. "Pairs" = unordered reachable pairs of
distinct terms. Identity counts are canonical classes under one variable
permutation applied jointly to both endpoints, plus reversal. Bins:
d1 = 1, then 2-3, 4-6, 7-12, 13+. Cycle rank = E - V + components.

| theory | cap | vertices | edges | components | largest_component | max_finite_distance | reachable_pairs | canonical_identities_total | d1 | d2_3 | d4_6 | d7_12 | d13plus | cycle_rank |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0038 | 5 | 66 | 33 | 33 | 4 | 3 | 51 | 9 | 6 | 3 | 0 | 0 | 0 | 0 |
| 1461 | 5 | 66 | 33 | 41 | 4 | 2 | 45 | 8 | 6 | 2 | 0 | 0 | 0 | 8 |
| 0218 | 5 | 66 | 33 | 33 | 4 | 3 | 51 | 9 | 6 | 3 | 0 | 0 | 0 | 0 |
| 0600 | 5 | 66 | 33 | 41 | 4 | 2 | 45 | 8 | 6 | 2 | 0 | 0 | 0 | 8 |
| 1109 | 5 | 66 | 33 | 33 | 4 | 3 | 51 | 9 | 6 | 3 | 0 | 0 | 0 | 0 |
| 1146 | 5 | 66 | 33 | 41 | 4 | 2 | 45 | 8 | 6 | 2 | 0 | 0 | 0 | 8 |
| 0584 | 5 | 66 | 18 | 48 | 3 | 2 | 21 | 5 | 4 | 1 | 0 | 0 | 0 | 0 |
| 0038 | 7 | 471 | 501 | 69 | 30 | 15 | 3036 | 519 | 87 | 190 | 152 | 77 | 13 | 99 |
| 1461 | 7 | 471 | 498 | 119 | 20 | 7 | 2583 | 441 | 86 | 194 | 157 | 4 | 0 | 146 |
| 0218 | 7 | 471 | 474 | 72 | 40 | 8 | 3936 | 684 | 82 | 190 | 368 | 44 | 0 | 75 |
| 0600 | 7 | 471 | 471 | 140 | 42 | 12 | 3690 | 628 | 81 | 175 | 264 | 108 | 0 | 140 |
| 1109 | 7 | 471 | 474 | 72 | 40 | 9 | 3936 | 684 | 82 | 191 | 342 | 69 | 0 | 75 |
| 1146 | 7 | 471 | 471 | 140 | 42 | 13 | 3690 | 628 | 81 | 175 | 262 | 107 | 3 | 140 |
| 0584 | 7 | 471 | 153 | 321 | 7 | 5 | 321 | 64 | 29 | 29 | 6 | 0 | 0 | 3 |
| 0038 | 9 | 3873 | 6279 | 123 | 168 | 17 | 180381 | 30164 | 1063 | 5346 | 11874 | 9986 | 1895 | 2529 |
| 1461 | 9 | 3873 | 6255 | 293 | 282 | 23 | 256293 | 42904 | 1057 | 4857 | 15251 | 20050 | 1689 | 2675 |
| 0218 | 9 | 3873 | 5955 | 88 | 756 | 18 | 606699 | 101603 | 1007 | 4971 | 21666 | 63191 | 10768 | 2170 |
| 0600 | 9 | 3873 | 5931 | 411 | 1476 | 30 | 1260729 | 210631 | 1001 | 4243 | 17518 | 104997 | 82872 | 2469 |
| 1109 | 9 | 3873 | 5955 | 88 | 756 | 18 | 606699 | 101603 | 1007 | 4975 | 21250 | 63339 | 11032 | 2170 |
| 1146 | 9 | 3873 | 5931 | 405 | 1464 | 31 | 1239243 | 207046 | 1001 | 4241 | 18066 | 110729 | 73009 | 2463 |
| 0584 | 9 | 3873 | 1530 | 2421 | 21 | 9 | 4830 | 910 | 268 | 395 | 220 | 27 | 0 | 78 |


Raw files: `results/census.csv`, `results/census.json`,
`results/distance_histograms.csv`. Wall time for all 21 runs: about 13 s
(the largest single run, 0600 at M = 9, took 0.15 s to build edges and 2.2 s
for all-pairs BFS).

### 2.1 Internal checks that passed

* Universe sizes 66, 471, 3873 equal the closed form sum of Catalan(k-1) * 3^k.
* **Two independent edge constructions agree exactly** for all 7 theories at
  M = 5, 7, 9 (21 graphs): the matching engine, and a matching-free generator
  that plugs every substitution instance into every one-hole context
  (`results/cross_check_generative.json`).
* The one-step relation is symmetric for every theory at M = 7 (each edge is
  found from both endpoints).
* BFS distances equal an independent Floyd-Warshall oracle (M = 7, every 7th
  source, all seven theories).
* Distance is constant on every canonical identity class (0 inconsistencies
  in all 21 runs), as it must be, since renaming variables is a graph
  automorphism.
* Reachable-pair counts equal the sum of C(component size, 2).
* Known graphs come out right: under associativity + commutativity there are
  exactly 55 components at M = 9 with sizes Catalan(k-1) * multinomial; under
  associativity alone, a 5-leaf word gives the 14-vertex, 21-edge rotation
  graph with diameter 4.

### 2.2 Observations from the census

* 0218 and 1109 have identical component structure at every cap (same E, same
  components, same largest component, same pair counts) but different
  distance histograms. 0600 and 1146 have identical edge counts. I have not
  checked whether these coincidences have a structural reason.
* At M = 5, the base graphs of 0038, 0218, 1109 and 0584 are forests (cycle
  rank 0). At M = 9 every theory has cycle rank in the thousands, except 0584
  (78).

### 2.3 Classification that matters for every later step (VERIFIED, with proof)

Call an axiom **balanced** when both sides contain each variable the same
number of times.

* **0038 and 1461**: both axioms balanced. Every instance of a balanced axiom
  keeps the term's size and its multiset of leaves, so each component lies
  inside one (leaf count, leaf multiset) class. The finite box never cuts a
  proof. Box distances are true equational proof distances. Gemini's bound
  (420 at M = 9) applies; the measured largest components are 168 and 282.
* **0218, 0600, 1109, 1146**: each has one axiom with equal side sizes but
  unequal variable counts, e.g. 0600's (x*x)*y = y*(x*y) has x twice on the
  left and once on the right. Substituting a composite term for such a
  variable changes the term's size, so proofs can leave the box. Measured
  largest components at M = 9 are 756, 1476, 756 and 1464, above the 420
  per-class bound, so components merge across leaf classes.
* **0584**: (x*y)*x = x*y changes size even with plain variables.

## 3. Verification Task 2: lemma augmentation (VERIFIED on fixtures)

* A lemma is an identity used exactly like an axiom: both directions, every
  position, every substitution, within the cap. Two modes: `global` (add
  every instance edge) and `box_certified` (add an instance edge only if its
  endpoints are already connected in the base graph at the same cap).
* Instance generation is complete: matching-based lemma edges equal the
  matching-free generator at M = 9 for lemmas with repeated variables and for
  a size-changing lemma.
* Proven and tested: renaming a lemma or reversing it gives an identical edge
  set; a substitution instance of a lemma gives a subset; adding an axiom as a
  lemma adds nothing. **Every distance-1 identity adds no edges as a lemma**
  (C[s l] = C[s r] used universally only yields axiom instances). The audit
  confirms this exactly: the zero-edge lemma counts at M = 7 (87, 86, 82, 81,
  82, 81, 29) equal the census d1 counts.
* Monotonicity holds on all fixtures: dAB <= min(dA, dB) <= d0, and
  Delta <= min(dA, dB) - dAB.

Deterministic fixtures (`results/delta_fixtures.json`; synthetic and toy
theories, plus one instrument case on 0600; nothing searched in any
benchmark):

| Fixture | d0 | dA | dB | dAB | Delta |
|---|---|---|---|---|---|
| Commutativity, lemma A = the target itself, lemma B = the axiom (M=5) | 2 | 1 | 2 | 1 | 0 |
| Associativity, two distance-1 lemmas (redundant) (M=9) | 3 | 3 | 3 | 3 | 0 |
| Associativity, A = ((x*x)*x)*x = x*((x*x)*x), B = ((x*x)*y)*x = x*(x*(y*x)), target ((x*x)*(x*x))*x = x*(((x*x)*x)*x) (M=9) | 3 | 3 | 3 | 2 | **+1** |
| Same lemma used as A and B | 3 | 3 | 3 | 3 | 0 |
| 0600, lemma proved only in the 9-node box, used at M=7, global | none | 1 | none | 1 | undefined |
| Same, box_certified | none | none | none | none | undefined |

Hand check of the +1 case: start at ((x*x)*(x*x))*x. Apply B at the root
with y := x*x to get x*(x*((x*x)*x)). Apply A right-to-left to the right
argument x*((x*x)*x) to get x*(((x*x)*x)*x), the target. Each lemma alone
leaves the distance at 3.

## 4. Verification Task 3: pitfalls

### 4.1 Can lemma shortcuts have expansions that leave the box? YES (VERIFIED)

* **0038 and 1461: no, provably.** A proof of l = r with balanced axioms,
  instantiated and put in context, has every intermediate term at the same
  size as its endpoints. So `global` = `box_certified`, and each lemma edge
  stands for at most c_A base steps, where c_A is the lemma's own base
  distance. Audit: 0 crossing edges in every setting.
* **0600, 1146, 0584: yes, and it is large.** Lemmas proved inside the 9-node
  box (both sides at most 7 nodes), used as universal rules inside the same
  9-node box:

| Theory | Lemma classes | Lemmas with a crossing instance | Crossing instance edges |
|---|---|---|---|
| 0600 | 2210 | 1582 | 89,478 |
| 1146 | 1865 | 1237 | 43,365 |
| 0584 | 74 | 10 | 258 |
| 0218, 1109, 0038, 1461 | 684, 684, 519, 441 | 0 | 0 |

  A crossing edge joins two terms that are equal in the theory but are in
  different components of the base box graph. Smallest example (0600): the
  lemma ((x*x)*x)*x = x*((x*x)*x) needs 9-node terms in its proof (distance
  5 at M = 9, disconnected at M = 7). Its context instance
  x*(((x*x)*x)*x) = x*(x*((x*x)*x)) has both sides at 9 nodes, but the two
  terms are **disconnected in the M = 9 base graph** and at distance 5 in the
  M = 11 graph (1146: distance 7 at M = 11). In global mode this makes
  d0 = infinity and dA finite.
* With lemmas proved only inside the 7-node box and used at M = 9, I found no
  crossing edges in any theory. The problem appears when lemmas are proved in
  the same box they are used in.
* Cap growth changes base distances themselves. Going from M = 7 to M = 9, the
  number of pairs of at most 7-node terms that become connected: 0600 9,261;
  1146 7,215; 0584 39. Pairs that get strictly shorter: 0218 12; 1109 18. Zero
  for 0038 and 1461 at both cap steps. **So for five of the seven theories,
  d0 measured in a box is an upper bound on the true proof distance, or
  infinity for identities that are true.**

### 4.2 Globally proved lemmas vs box-certified instances: yes, distinguish them

Recommendation: store for each lemma the box it was proved in, and use
`box_certified` instance edges (or restrict to 0038 and 1461, where the two
coincide). Treat targets with d0 = infinity as excluded, never as infinite
savings. Note that box_certified still lets an edge stand in for a proof that
itself leaves the box when the endpoints are also joined by another in-box
route. That only affects how a lemma step is "priced", not connectivity.

### 4.3 Hidden redundancy among candidate lemmas: substantial (VERIFIED)

Candidates = all canonical identity classes proved in the 7-node box. Added
edges measured at M = 9 (`results/redundancy.json`):

| Theory | Candidates | Add no edges | Edges strictly inside another candidate's | Syntactic instance of another candidate |
|---|---|---|---|---|
| 0038 | 519 | 87 | 191 | 185 |
| 1461 | 441 | 86 | 168 | 164 |
| 0218 | 684 | 82 | 292 | 286 |
| 0600 | 628 | 81 | 242 | 238 |
| 1109 | 684 | 82 | 292 | 286 |
| 1146 | 628 | 81 | 242 | 238 |
| 0584 | 64 | 29 | 13 | 11 |

So between 51% and 66% of candidates (those adding nothing plus those
strictly subsumed) are redundant before any target is looked at. Every syntactic instance turned
out to be subsumed, and a handful of extra subsumptions come from context
(a lemma that is another one wrapped in a fixed context). Example:
((x*x)*x)*x = x*((x*x)*x) is strictly subsumed by
((x*x)*x)*y = x*((x*x)*y). Joint-renaming canonicalisation removes duplicates
already (0 groups with identical edge sets remain), but it does not remove
subsumption. A pair (A, B) where B is subsumed by A gives Delta = dA - d0 <= 0
whenever B's edges are inside A's.

### 4.4 Are cycles needed for positive complementarity?

* **Theorem (proved here, checked empirically).** If Delta > 0 then every
  shortest path in G+A+B between the target's endpoints uses at least one edge
  in A but not in G or B, and at least one edge in B but not in G or A.
  Proof: if some geodesic used no such A edge, it would lie in G+B, so
  dB <= dAB, and with dA <= d0 this gives Delta <= 0. Symmetrically for B.
* Consequence in `box_certified` mode: every added edge joins vertices already
  connected in G, so it closes a cycle. **The augmented graph always has
  cycles; the base graph need not.** I agree with Codex's tree counterexample
  (reproduced as a unit test: d0 = 4, dA = dB = 4, dAB = 2, Delta = 2). In
  `global` mode a lemma edge can join two G-components, Delta is then
  undefined, and no cycle is needed at all.
* The equational setting does not overturn this, but it makes the tree case
  rare: two non-overlapping redexes give a commuting square, so base graphs
  have cycle rank in the thousands at M = 9. Forest base graphs appear only at
  M = 5 here.
* Toy evidence (associativity only, never the seven theories): 70 lemma
  classes, 41 five-leaf components, 5,262,530 (lemma pair, target) cases.
  Delta histogram: -2: 71, -1: 35,963, 0: 5,223,546, +1: 2,950. All 2,950
  positive cases satisfy the theorem's condition on the geodesic found
  (`results/toy_delta_assoc.json`). Positive complementarity exists in an
  equational setting, and is rare there (0.06%).
* **Untested:** whether an equational theory with a forest base component can
  give Delta > 0. I did not construct one.

### 4.5 Ways target information can leak into candidate selection

1. A target that is a renaming, reversal, substitution instance or context
   instance of a candidate gives dA = 1 trivially. `one_step_closes` tests
   this; apply it as a pre-registered exclusion rule.
2. Selecting candidates by anything computed on target proofs (lemmas on
   target geodesics, savings on targets, midpoints) is leakage. Candidate
   criteria must be computable from the candidate alone.
3. Splitting candidates and targets by representative rather than by
   canonical class lets the same law appear in both pools under a renaming.
   Split on the canonical key.
4. Proving candidates at the same cap as targets in 0600, 1146 or 0584
   creates edges between base components (4.1), which makes the result depend
   on which targets happen to straddle them.
5. Choosing the cap, the theories or the candidate depth after seeing
   pilot Delta values on Phase 1 targets.
6. Choosing lemma pairs after the fact from many pairs with heavily
   overlapping edge sets (4.3) inflates apparent synergy; fix the pair set
   before evaluation.

## 5. Status of each claim

**Verified by computation here:** universe sizes; all census numbers; both
edge constructions agree; BFS agrees with Floyd-Warshall; renaming
invariance; AC and associativity closed forms; lemma instance completeness;
redundancy of distance-1 lemmas; the box-crossing counts and examples; the
cap-growth counts; the redundancy table; the toy Delta histogram; the fixture
values.

**Proved on paper (and consistent with the data):** balanced theories never
leave the box; renaming/reversal invariance of lemma edges; instance
subsumption; distance-1 redundancy; the necessary condition for Delta > 0.

**Theoretical expectation, not tested:** that box_certified mode removes all
box artefacts relevant to Delta; that results at M = 9 carry over to M = 11
and beyond; that the 0218/1109 and 0600/1146 coincidences are structural.

**Untested or unverifiable here:** the axiom transcription against Table 9;
a forest-base equational example with Delta > 0; agreement with Codex's
census beyond the two numbers disclosed in section 0 (I have not read it).
