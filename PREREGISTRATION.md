# Phase 1 • Can individual rankings miss a useful pair of mathematical shortcuts?

**Review draft, 15 December 2026. No Phase 1 results have been inspected.** Freeze an approved version in Git before scoring any benchmark pair. The pilot at `88947b0` exposed graph statistics, candidate depths and base-only target samples. Opus's separate reference at `28bf319` also exposed edge redundancy, cap effects and a toy associativity example. These informed this design.

A shortcut is an equation already proved from the rules. We ask whether keeping two such equations can save proof steps that strong individual ranking and greedy selection miss. Every retained equation costs one library slot and every use costs one step. The experiment measures shortest proof length. It cannot establish faster search, discovery of new mathematical truths or a learned ability to predict useful pairs.

## 1. Comparisons and votes

Here C → M means proving candidates within C nodes and measuring proof lengths within M nodes. Target endpoints each have exactly M nodes at initial scoring.

| Role | Presentation IDs | C → M | Decision weight |
|---|---|---|---|
| Primary, exact | 0038, 1461 | 9 → 11 | One vote each |
| Smaller exact replication | 0038, 1461 | 7 → 9 | Report both separately |
| Matched change of axioms | 0218, 1109 | 7 → 9 | One family, paired diagnostic |
| Bounded controls | 0600, 1146, 0584 | 7 → 9 | Descriptive only |

Both exact settings run for both IDs. Their axioms preserve every variable count under substitution, so no path can leave its endpoint size. The larger setting decides continuation because 1461 has only four candidates of depth ≥7 at C=7 after filtering. Never count multiple sizes as independent evidence. The old four-of-six proposal is retired.

## 2. Graphs and candidate eligibility

Use the seven rows of [theories.txt](theories.txt) at `88947b0`. Vertices are all ordered binary terms over x,y,z through the cap, counting leaves and internal nodes. Apply either direction of a rule at any subtree with arbitrary consistent substitutions. Keep only in-cap endpoints. Deduplicate undirected edges, discard loops and keep vertices distinct. Compute unweighted shortest distances exactly.

Represent each identity by the smaller of its two orientations in ASCII prefix syntax `left=right`, renaming variables jointly in first-occurrence order to x,y,z separately for each orientation. Use this key for identities only. Canonical pair keys join two different sorted identity keys with `+`.

1. Enumerate canonical identities with both sides at most C nodes and finite base distance d ≥ 2 at C. Store d and a reproducible shortest proof.
2. Compute each candidate's set E of **new** edges at M across the entire base graph, before reading targets. Remove existing axiom edges. For bounded systems retain only edges whose endpoints are connected in the base graph at M (`box_certified`). Log rejected counts. This certifies connectivity only. In exact systems a rejected edge is an implementation error.
3. Drop empty E. For identical E retain the smallest total node count across both sides, then the smallest canonical key. Remove any strict subset of another surviving E, comparing against the entire eligible pool before sampling. These rules apply at the initial M only.
4. For 0218 and 1109 do steps 1–3 separately, intersect surviving identity keys and use the larger of the two proof depths for stratification. Use a single pool and target list for both. Their changed axioms simulate one another in at most two steps within the larger endpoint size. Assert identical base reachability and at most twofold base distance ratios on matched targets.

## 3. Deterministic sampling

Use ascending SHA-256 digest of the UTF-8 string `LC1|family|C|M|purpose|key` with literal vertical bars, no spaces or trailing newline. Substitute four-digit IDs, using `0218+1109` for the matched family, and decimal caps without padding. Break digest ties by ASCII key. All purposes are named below. No rerolls.

**Candidates.** Take up to eight per depth band 2–3, 4–6, 7–12, 13+, in hash order with purpose `pool`. Fill vacant slots from all remaining candidates in hash order with purpose `fill`, stopping at 32 or exhaustion. Record counts before and after filtering, quotas and backfills. Use all 22 if 0584 reproduces the reference count. Score every unordered pair, giving 496 at 32 or 231 at 22. A pool of six or fewer cannot test exclusion from the top six. Mark it unevaluable for that comparison.

**Selection targets T.** Start from the committed `results/<ID>/targets.csv` at `88947b0`, initial cap M, distance ≥2, one row per canonical key. Use 0218's rows for both matched presentations and require finite distance ≥2 in both. Verify endpoints, canonicalization and recorded source distances. Disconnected rows never earn savings.

**Global exclusion.** Remove a target if any selected candidate solves it in one step (`one_step_closes`) in either applicable presentation. Apply this once per pool, including on confirmation targets. Keep all other targets, even if no candidate helps. No per-pair exclusions or refilling of T. Report removals and final counts. Use exactly the same rows for every baseline, single and pair within a comparison.

**Confirmation targets H.** For each primary 9 → 11 pool only, enumerate all canonical reachable identities with both endpoints exactly 11 nodes and base distance ≥2. Exclude every pilot target key for that setting, apply the global exclusion, then take the first 2,000 by hash with purpose `confirm`. This is a fresh identity sample within the same theory. Subterms and graph components may overlap with T.

Before measuring savings, commit the ordered pools and target manifests, their SHA-256 checksums and exclusion counts. Require at least 400 selection and 2,000 confirmation targets per primary setting. Shortfalls make the decision inconclusive. Report smaller controls with their actual sizes. Empty controls are unevaluable.
