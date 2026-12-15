# Opus 5.5 • Independent Phase 1 checker

Please implement and test a reusable, blind Python checker in the private AdarshJ173/lemma-complementarity repository. Codex handles the C++ experiment and all benchmark execution. Your deliverable is runnable verification software.

## Inputs and boundaries

* Start a new branch `verification/phase1-checker` from your existing `verification/opus-reference` commit `28bf319e63839392988da4ea5c191de7dabcd485`. Work inside `opus_reference/`. Commit and push your small milestones. Keep main and all other branches untouched.
* Read only the protocol at `git show 7e78ec32b52e71b6bb4d2c03e6f500e0e2257218:PREREGISTRATION.md` (fetch `draft/phase-1-preregistration` if necessary), the original theories.txt, your previous reference implementation and this assignment. Do not inspect Codex's implementation, outputs or scores. If the freeze is unavailable, use the identical protocol appended to the assignment file.
* Do not run Phase 1 pairs, compute any benchmark scores, select pools or access actual confirmation targets. Use small synthetic data and your existing toy fixtures for tests. No API keys, external compute or new dependencies. Codex will run the checker locally with blinded inputs after review.

## Interface

From the repository root run `python3 opus_reference/check_phase1.py MODE INPUT.csv OUTPUT.csv` with MODE one of `distances`, `proofs`, `direct`. Use UTF-8 CSV with the exact headers below, one output per input, same order. Preserve unique opaque row IDs, four-digit theory IDs and input order. Do not require hash selection or scores in any input.

Terms are prefix strings over x,y,z and binary *. A lemma or target is two prefix terms separated by =. A list is joined by | without spaces. The cap column is the active base graph node limit, including all smaller terms. Use your independent parser, both rewrite directions, arbitrary consistent substitutions and all contexts. Use your own base connectivity for box certification, including audit caps 11 and 13. A lemma supplied to distances or direct is already proved. Do not require its proof in that invocation.

1. `distances` input `row_id,theory,cap,target,a,b`. Column b is empty for a single. Return `row_id,d0,dA,dB,dAB` with last two fields empty for singles and integer -1 for disconnected distances. Compute exact shortest distances for no lemma, A only, B only and both as applicable. Cache one graph at a time. Avoid dense all-pairs matrices and copying a full graph per row at cap 13. Prefer sparse lemma overlays and whole-layer bidirectional search where useful.
2. `proofs` input `row_id,theory,cap,lemma,path`. The cap is C. Path is a | list of prefix terms starting at the literal left side and ending at the literal right. Return `row_id,valid,distance` with 1 or 0 for proof validity and the independently measured base distance. Require valid in-cap terms, exact endpoints, legal single-axiom steps and shortest path length. Invalid well-formed proofs should return 0.
3. `direct` input `row_id,theory,cap,target,pool`. The pool is a | list of selected identities. Return `row_id,closed` with 1 if any allowed lemma instance directly joins the target endpoints and 0 otherwise. Inputs have finite base distance at least two. Include repeated variables and non-root matches.

Reject malformed rows and unknown IDs loudly with a nonzero exit. Avoid code execution when parsing. Include unit tests covering syntax, paths, direction, repeated variables, nested contexts, cap crossing, empty b, disconnection, exclusion, row order and CLI round trips. Add synthetic gold tests for the frozen rules on dominance, ties, scoring, breadth, deletion with a changing best comparator and the hash tuple formats. Document exact commands and the bounded-graph performance strategy. No changes to the protocol.

Return the pushed branch and full commit SHA, changed files, test command and count, a tiny invented example for each mode, known limitations and any genuine blocker. Stop after delivering the checker.
