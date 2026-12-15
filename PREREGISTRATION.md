# Phase 1 • Can individual rankings miss a useful pair in these fixed shortcut pools?

**Frozen v1, 15 December 2026, after conditional review of draft `4ecf5fa`.** No Phase 1 benchmark scores were inspected before this freeze. The pilot at `88947b0` exposed graph statistics, candidate depths and base-only target samples. Opus's separate reference at `28bf319` also exposed edge redundancy, cap effects and a toy associativity example. These informed this design.

A shortcut is an equation already proved from the rules. We ask whether keeping two such equations can save proof steps that strong individual ranking and greedy selection miss. Every retained equation costs one library slot and every use costs one step. The experiment measures shortest proof length. It cannot establish faster search, discovery of new mathematical truths or a learned ability to predict useful pairs.

## 1. Comparisons and votes

Here C → M means proving candidates within C nodes and measuring proof lengths within M nodes. Target endpoints each have exactly M nodes at initial scoring.

| Role | Presentation IDs | C → M | Decision weight |
|---|---|---|---|
| Primary, exact | 0038, 1461 | 9 → 11 | One vote each |
| Smaller exact replication | 0038, 1461 | 7 → 9 | Report both separately |
| Matched change of axioms | 0218, 1109 | 7 → 9 | One family, paired diagnostic |
| Bounded controls | 0600, 1146, 0584 | 7 → 9 | Descriptive only |

Each setting tests one deterministic pool. A pass or failure applies to these specific pools and target samples. It cannot estimate a whole theory’s prevalence of useful pairs or a success probability over other pool draws.

Both exact settings run for both IDs. Their axioms preserve every variable count under substitution, so no path can leave its endpoint size. The larger setting decides continuation because 1461 has only four candidates of depth ≥7 at C=7 after filtering. Never count multiple sizes as independent evidence. The old four-of-six proposal is retired.

## 2. Graphs and candidate eligibility

Use the seven rows of [theories.txt](theories.txt) at `88947b0`. Vertices are all ordered binary terms over x,y,z through the cap, counting leaves and internal nodes. Apply either direction of a rule at any subtree with arbitrary consistent substitutions. Keep only in-cap endpoints. Deduplicate undirected edges, discard loops and keep vertices distinct. Compute unweighted shortest distances exactly.

Represent each identity by the smaller of its two orientations in ASCII prefix syntax `left=right`, renaming variables jointly in first-occurrence order to x,y,z separately for each orientation. Use this key for identities only. Canonical pair keys join two different sorted identity keys with `+`.

1. Enumerate canonical identities with both sides at most C nodes and finite base distance d ≥ 2 at C. Store d and a reproducible shortest proof.
2. Compute each candidate's set E of **new** edges at M across the entire base graph, before reading targets. Remove existing axiom edges. For bounded systems retain only edges whose endpoints are connected in the base graph at M (`box_certified`). Log rejected counts. This certifies connectivity only. In exact systems a rejected edge is an implementation error.
3. Drop empty E. For identical E retain the smallest total node count across both sides, then the smallest canonical key. Remove any strict subset of another surviving E, comparing against the entire eligible pool before sampling. These rules apply at the initial M only.
4. For 0218 and 1109 do steps 1–3 separately, intersect surviving identity keys and use the larger of the two proof depths for stratification. Use a single pool and target list for both. Their changed axioms simulate one another in at most two steps within the larger endpoint size. Assert identical base reachability and at most twofold base distance ratios on matched targets.

## 3. Deterministic sampling

Sort by ascending SHA-256 digest of UTF-8 `LC1|family|C|M|purpose|key`, literal separators, no whitespace or trailing newline. Break digest ties by ASCII key. Use decimal unpadded caps. In this table ID stands for the actual four-digit presentation, including in purpose names. Shared family F is `0218+1109` for the matched pool and ID otherwise. No rerolls.

| Input | family | C | M | purpose | key |
|---|---|---|---|---|---|
| Depth quota | F | candidate cap | initial cap | `pool` | identity |
| Backfill | F | candidate cap | initial cap | `fill` | identity |
| Fresh targets | ID | 9 | 11 | `confirm` | target |
| Extra cap controls | ID | 7 | 9 | `audit-ID` | pair |
| Selection checks | ID | candidate cap | initial cap | `verify-T-ID` | pair/target |
| Confirmation pairs | ID | 9 | 11 | `verify-H-ID` | pair/target |
| Confirmation singles | ID | 9 | 11 | `verify-H-single-ID` | identity/target |
| Cap checks | ID | 7 | 11 or 13 | `verify-cap-ID` | pair/target |

Use canonical identity strings for singles and targets, sorted canonical pair strings for pairs, and a literal slash between keys. Example input is `LC1|0218|7|9|audit-0218|a+b` with a and b replaced by sorted identity strings.

**Candidates.** Depth bands are 2–3, 4–6, 7–12 and 13+. Apply quotas only after Section 2. Size is the larger side's node count.

* C=9. Allocate 16 slots to size ≤7 and 16 to size 9. Within each size group take up to four per band in pool hash order. Fill that group's remaining slots from its unused members in fill hash order. Only after both groups finish, fill any remaining vacancies from all unused candidates in fill hash order.
* C=7. Take up to eight per band in pool hash order. Fill vacancies from all unused candidates in fill hash order.

Stop at 32 or exhaustion. Store selected keys in ASCII order. Record counts before and after filtering, quotas and backfills. Use all 22 if 0584 reproduces the reference count. Score every unordered pair, giving 496 at 32 or 231 at 22. A pool of six or fewer cannot test exclusion from the top six. Mark it unevaluable for that comparison.

**Selection targets T.** Start from the committed `results/<ID>/targets.csv` at `88947b0`, initial cap M, distance ≥2, one row per canonical key. Use 0218's rows for both matched presentations and require finite distance ≥2 in both. Verify endpoints, canonicalization and recorded source distances. Disconnected rows never earn savings.

**Global exclusion.** Remove a target if any selected candidate solves it in one step (`one_step_closes`) in either applicable presentation. Apply this once per pool, including on confirmation targets. Keep all other eligible targets, even if no candidate helps. No per-pair exclusions or refilling of T. Report removals and final counts. Use exactly the same rows for every baseline, single and pair within a comparison.

**Confirmation targets H.** For each primary 9 → 11 pool only, enumerate all canonical reachable identities with both endpoints exactly 11 nodes and base distance ≥2. Exclude every pilot target key for that setting, apply the global exclusion, then take the first 2,000 by hash with purpose `confirm`. This is a fresh identity sample within the same theory. Subterms and graph components may overlap with T.

Before measuring savings, commit the ordered pools and target manifests, their SHA-256 checksums and exclusion counts. Require at least 400 selection and 2,000 confirmation targets per primary setting. Shortfalls make the decision inconclusive. Report smaller controls with their actual sizes. Empty controls are unevaluable.

## 4. Scores and comparisons

For each target t, measure distances d0, dA, dB and dAB with no shortcuts, A only, B only and both. Require finite values and dAB ≤ min(dA,dB) ≤ max(dA,dB) ≤ d0. For any one fixed target list, sum over its rows with unit weight.

| Statistic | Definition |
|---|---|
| Total steps saved S(X) | Σ(d0 − dX), for a single or a pair |
| Interaction Δ per target | dA + dB − d0 − dAB |
| Positive mass P and net mass N | Σ max(0,Δ) and Σ Δ = S(AB) − S(A) − S(B) |
| Positive and net shares | P / S(AB) and N / S(AB) |
| Individual-blindness gap | [S(W) − S(R)] / S(W), also report the raw difference |
| Greedy gap | [S(W) − S(G)] / S(W), also report the raw difference |

Undefined fractions are reported as missing and cannot pass. Compare integer products before rounding. For each pair record the full Δ histogram, the number of targets with dA = dB = d0 > dAB, each member's single rank, S(AB)/Σd0 and total targets. A positive Δ on one target does not establish low individual utility across the library.

**Selection on T.** Rank singles by descending S. Resolve equal scores by ascending canonical key for all displayed rankings and pair choices. The selection rules below apply to pools of at least seven. For smaller pools report the available pair scores only. Select solely by total savings, never by interaction.

* W is the highest-saving pair in the full selected pool.
* R is the highest-saving pair among singles scoring at least as much as the sixth-ranked single. Include all cutoff ties. Log the top-four analogue as a sensitivity check only.
* G is the highest-saving pair containing any single tied for first place. This gives sequential greedy its best possible first-step tie resolution.
* Record the actual pair of the first two ranked singles and U, the **sum of their separate savings**. Report all ties for the maximum pair score. If an alternative winner is available to R or G, the corresponding gap is zero.

**Test 1 • Hidden complementarity.** W must have S(W) > 0, positive share strictly above 15%, N > 0, and both normalized gaps ≥ 0.05. This requires a strict win against both baselines. Report whether either member ranks in the bottom half using best tied rank > floor(pool size / 2). Be precise about the claim. Failing to find W within the top six does not imply both members are weak.

**Breadth and deletion are also required for Test 1.** For n distinct evaluated targets, require Δ > 0 for W on at least max(5, ceil(n/100)) rows of T and max(20, ceil(n/100)) rows of H, applied separately. Use the T rule for each cap audit. Then remove one row from every compared score, choosing the largest Δ for W, then largest d0 − dAB for W, then smallest target key. Require S(W) > 0, P/S(W) > 0.15, N > 0 and both normalized gaps ≥ 0.05 again on the reduced set. Apply breadth only on the full list. Keep W and the eligible comparator lists frozen. Recompute each comparator maximum over its frozen list on the reduced set. At raised caps use only the two fixed comparators in Section 5. Repeat the deletion choice locally on each evaluation list and cap. No recursive deletion. Report the removed key, reduced scores, positive count, and fractions of P and S(W) from the largest one and five contributions to each quantity separately (ties by target key, missing for zero totals). This checks sensitivity to one extreme interaction.

**Test 2 • Stronger certificate.** Independently flag S(W) > U and report S(W) − U. Every pair with N ≤ 0 saves at most U on this same list. Clearing U is sufficient evidence of exceeding that bound. Missing it does not veto Test 1. A pair can clear U and still be easy to select.

**Confirmation on H.** Commit W, the entire top-six-with-ties pair list and all greedy-eligible pairs from T before computing any H shortcut outcomes. Evaluate that same W against the best H score within each of those two frozen comparison lists. Recompute Test 1 on H using those scores for R and G. This gives each baseline the benefit of its best eligible pair on H. Recompute U from all single scores on H for Test 2. Never choose a replacement W from H. Report confirmation separately from selection. Log both list sizes, H scores of the single fixed R and G chosen on T, and both H list maxima. Compute Test 2 only on full lists.

**Decision.** Proceed to a separate study of pair prediction only if **both exact families pass Test 1 on both T and H at 9 → 11**. With complete valid data, any other result stops that next stage under this protocol. Report isolated successes. Missing primary data, unresolved verification failures or premature inspection of H shortcut outcomes yield an inconclusive result. Neither controls nor the certificate can rescue a failed primary decision. The 15% share, 5% gap and two-family rule are proposed practical thresholds, without a statistical significance interpretation. A failed gate cannot establish absence of complementarity in general.

## 5. Controls and cap sensitivity

For the matched family, report the proportion of common targets whose base distance changes, Spearman correlation of pair savings with average ranks for ties (missing for a constant vector), and each presentation's W scored in the other. Report transfer loss as one minus transferred savings divided by the receiving presentation's maximum, missing if that maximum is zero. Give the signed net interaction in both presentations for each winner.

For each bounded presentation including both matched IDs, choose the following **union** at M=9 after scoring T.

1. First ten pairs by descending S and first ten by descending P, with the standard tie rule.
2. W, R, G and the actual pair of top two singles. Include both presentations' winners for the matched family.
3. Ten additional pairs from the remainder by hash, purpose `audit-<ID>` with the actual four-digit presentation ID replacing the entire `<ID>` placeholder. Take all if fewer remain.

Re-evaluate that same union at both 11 and 13. Keep the original nine-node endpoints, target list, candidate identities and selection labels. Rebuild the base graph and all permitted instances at each cap under the same connectivity rule. Never refilter or resample. Recompute all four distances per row. Record baseline shrinkage and check that no distance increases. Keep targets even when their base cost falls. Compare against the **fixed** R and G from M=9. These checks cannot identify the global winner at larger caps.

A bounded W passing Test 1 at 9 is called stable only if it still passes against the fixed comparators at **both** higher caps and retains at least 80% of each of S, P and N at 9 at each higher cap. Flag larger losses or failure of any condition as cap-sensitive. For other audited pairs tabulate the same three retention ratios where the initial value is positive. If either rerun is incomplete, mark stability unverified. Do not claim uncapped validity or change primary votes. Pause and report resource limits before requesting more compute.

## 6. Verification and reporting

* Before benchmark scoring, test both engines on synthetic fixtures covering substitution, nested contexts, joint renaming, reversal, subsumption, ties, global exclusions, boundary crossings and score arithmetic. Require the committed base census to reproduce at overlapping caps. Validate candidate proof replay and direct-edge filtering independently. Correct implementation defects with logged commits.
* Use Section 3 hashes to select the first 20 distinct rows in **each** domain below per presentation and setting, taking all if fewer exist. Include zero-effect rows in every domain. For each pair domain also verify W on its largest positive Δ row, if any, using the deletion tie rule. Deduplicate after adding this row. Verify d0, dA, dB, dAB for pairs and d0, dA for singles. Keep expected distances out of checker inputs. Resolve all mismatches before interpretation.
  * Before computing H shortcut outcomes, verify all unordered selected pairs × T by the selection sampling rule (20 plus the extra W row).
  * After H scoring, sample from the union of {W}, the entire T top-six-with-ties pair list and the entire T greedy-eligible pair list, crossed with H. Separately sample from all selected singles × H to spot-check the inputs to U.
  * For each raised cap independently, sample from the Section 5 audit union × unchanged T. Use the original W.
* Publish in the private repository the frozen protocol and implementation commits, environment, commands, manifests, per-target distances, aggregate rankings, checks, cap audits, timing and exceptions. Record all settings including zero effects. Report primary T and H outcomes separately, then smaller exact runs, matched transfer and bounded controls. No pooling across presentations.
* This dated commit fixes the protocol. Record any later change with reason, timing and which results were visible. Changed analyses after inspecting outcomes are exploratory. Run benchmark scoring only after the preflight checks and manifest commitments above.
