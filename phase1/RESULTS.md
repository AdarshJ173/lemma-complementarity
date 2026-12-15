# Phase 1 • Greedy selection found every winning pair in the fixed pools

**Decision on 15 December 2026 — stop before training a predictor.** Neither primary setting met the frozen continuation rule. In all nine selection settings, the unique best pair included the unique strongest individual shortcut. Trying each partner for that one shortcut recovered the full-search winner. This required 31 pair evaluations instead of 496 for each 32-candidate pool, after scoring the singles. For the 22-candidate control the counts were 21 and 231. These are counts of comparisons. We did not benchmark a speedup.

## What we tested

Each problem asks how many legal steps it takes to turn one expression into another. An already-proved equation can become a reusable one-step shortcut. We evaluated a library with two slots. Its value is the total number of proof steps it saves across a fixed list of problems. We asked whether the best pair would be missed by checking the top six individual shortcuts together and by pairing the single strongest shortcut with every possible partner.

The two exact families each had 32 candidates, split equally between shorter and larger equations. We searched all 496 pairs on the selection problems. Before evaluating confirmation problems, we committed each winner and both comparison lists. For each family, confirmation evaluated all 32 singles and the 41 distinct pairs in the frozen union on 2,000 fresh identities. No confirmation winner was selected. Identities are disjoint across stages within each primary family. They can share mathematical structure.

## Primary findings

| Family | Stage | Problems | Steps before | Steps saved by selected pair | Best in top-six list | Best in greedy list | Positive share | Net interaction |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 0038 | Selection | 500 | 4,282 | 1,187 | 1,187 | 1,187 | 1.94% | −492 |
| 0038 | Confirmation | 2,000 | 17,126 | 4,951 | 4,951 | 4,951 | 1.76% | −2,125 |
| 1461 | Selection | 498 | 4,504 | 931 | 931 | 931 | 3.22% | −221 |
| 1461 | Confirmation | 2,000 | 17,878 | 3,386 | 3,386 | 3,386 | 3.87% | −686 |

The pairs shortened confirmation proofs by 28.91% and 18.94%. The selection method gained **zero** additional steps over either comparison. The two individual shortcuts often saved the same steps. For 0038 on confirmation, separately counting their savings gives 7,076, but using them together saves 4,951. The overlap outweighed the gains from cooperation by 2,125 steps.

We required a positive interaction share above 15%, positive net interaction and at least a 5% advantage over each comparison. All four rows failed each of those conditions, including after removing the strongest interaction case. The breadth requirement alone passed in each row. Positive interaction occurred on 19 and 25 selection targets and 67 and 113 confirmation targets, respectively. Both shortcuts individually saved zero steps yet helped together on 27 of 2,000 and 41 of 2,000 confirmation problems. This is a property of individual problems. It does not make the shortcuts weak over the whole collection.

The separate stronger test also failed. The sums of the best two individual confirmation scores were 7,244 and 4,072. Neither preselected pair exceeded its corresponding sum.

## A concrete case and a limitation of ranking

On a 1461 selection problem, the original shortest proof took six steps. Either winning shortcut alone still required six steps. Together they reduced it to three. This maximum-interaction case was independently verified. Across the full selection list those same shortcuts ranked first and second individually.

The smaller exact settings also failed. For 0038 the winning pair saved 969 steps versus 933 for the best top-six pair. For 1461 both saved 682. Greedy matched the winner in both settings. Taking the two highest-ranked singles directly missed the best pair in seven of the nine settings. That distinction matters when choosing a practical baseline.

## Controls

| Presentation | Problems | Winner savings | Best top-six pair | Greedy | Winning members' individual ranks | Net interaction |
|---|---:|---:|---:|---:|---|---:|
| 0218 | 497 | 822 | 779 | 822 | 1 and 14 | +94 |
| 1109 | 497 | 848 | 802 | 848 | 1 and 11 | +23 |
| 0600 | 499 | 982 | 982 | 982 | 1 and 3 | −228 |
| 1146 | 498 | 1,244 | 1,244 | 1,244 | 1 and 2 | −347 |
| 0584 | 213 | 180 | 180 | 180 | 1 and 3 | −19 |

**0218 is the clearest caution against shortlists.** Its first-ranked shortcut saved 529 steps alone and its fourteenth-ranked partner saved 199. Together they saved 822, an extra 94. Restricting the pool to the top six lost 43 steps. Greedy found the partner because it considered all remaining candidates.

Under the equivalent 1109 presentation, 322 of 497 original proof lengths changed (64.79%). The same pair won with zero transfer loss in either direction. The rank correlation of the 496 pair scores was 0.9275. Net interaction fell from +94 to +23, demonstrating sensitivity of the interaction measure to the choice of rules in this example. These presentations count as one family.

We rechecked 143 prespecified pair entries across the five presentations at both larger caps. The original winner for 0218 still had +93 net steps of interaction at caps 11 and 13. For 1109 the corresponding values were +15 and +11. At cap 13, base distances shortened on 21, 23, 54, 31 and 12 problems in the table's order relative to cap 9. No original control passed Test 1, so none qualified for a formal stability verdict. We did not rerank the full pools at raised caps. In 0584 the direct-match screen removed 117 of the 330 original problems.

## What the decision covers

The frozen decision concerns one sampled pool per setting and the budget of two shortcuts. It gives no reason to train the proposed pair predictor on these results. It cannot establish that greedy always wins or that other pools, larger libraries or other domains behave the same way. The nine settings share theories and data structures. They are not nine independent statistical replications. The inference is about proof steps, with no inference about solver time, neural networks or cross-domain discovery.

## Checks and traceability

* The original census reproduced byte for byte. All 96 reference tests passed locally. Our three C++ suites and eleven Python tests passed. Opus's checker matched 278 proof paths and distances and 29,373 direct-match labels.
* The independent reference recomputed 188 sampled rows before confirmation, 82 during confirmation and 104 at each raised cap. All 478 rows matched, covering 1,832 distance values. This was a sample of shortest paths. Separately, the reference scoring code recomputed the decision arithmetic and interaction histograms from the full recorded distance data.
* The run used a local CPU. No external model, new dataset or accelerator was used to score the experiment. There were no protocol changes after the freeze. We also logged all single scores at higher caps for consistent rank reporting. Only the prespecified pairs were tested at those caps.
* [Frozen protocol](../PREREGISTRATION.md) at `7e78ec3`, manifests at `cce8d02`, independent checker at `4a952bb`, stage runner at `6706c60`, preflight at `0eddc31`, selection at `47048cb`, confirmation at `6f99388`, cap audits at `658fa45` and `2bd6e6c`, summary at `d818c6a`.
* [Numerical summary](run/summary.csv) · [Extreme cases](run/examples.csv) · [Matched transfer](run/matched.json) · [Cap retention](run/retention.csv) · [Reproduction notes](REPRODUCE.md)
