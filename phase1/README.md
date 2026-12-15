# Phase 1 preparation record • 15 December 2026

[The frozen protocol](../PREREGISTRATION.md) is commit `7e78ec3`. [The input lists](manifests) were committed at `cce8d02` before any Phase 1 scoring. These are problem counts. No row below measures pair performance.

| Presentation | Caps | Eligible after filtering and matching | Selected | Removed from pilot by direct match | Selection | Confirmation |
|---|---|---:|---:|---:|---:|---:|
| 0038 | 9 → 11 | 18,415 | 32 | 0 | 500 | 2,000 |
| 1461 | 9 → 11 | 30,397 | 32 | 2 | 498 | 2,000 |
| 0038 | 7 → 9 | 241 | 32 | 23 | 477 | — |
| 1461 | 7 → 9 | 187 | 32 | 13 | 487 | — |
| 0218 | 7 → 9 | 309 | 32 | 3 | 497 | — |
| 1109 | 7 → 9 | 309 | 32 | 3 | 497 | — |
| 0600 | 7 → 9 | 305 | 32 | 1 | 499 | — |
| 1146 | 7 → 9 | 305 | 32 | 2 | 498 | — |
| 0584 | 7 → 9 | 22 | 22 | 117 | 213 | — |

At application cap eleven, 0038 has 241 eligible shorter identities and 1461 has 187. Both selected 16 shorter and 16 larger. Four shorter slots in 1461 used the within-size backfill. The matched presentations share 309 eligible identities out of 310 each. They share exactly the same 32 selected identities and 497 targets. The 0584 findings will apply to the 213 retained targets, given heavy direct-match exclusion.

## Reproduction

Run from the repository root with a C++17 compiler, Make and Python 3.10 or newer, with assertions enabled. Use a clean checkout for regeneration. The build directory holds disposable intermediate tables.

```sh
make -j3 build/measure build/census test
make manifests
git diff --exit-code cce8d02 -- phase1/manifests
(cd phase1/manifests && sha256sum -c SHA256SUMS)
make preflight
```

The nine counts files include checksums of the full candidate tables regenerated into build/inputs. Band labels combine maximum side size with a zero-based depth band. Direct files include every baseline-eligible identity matched by the pool at the endpoint size, even outside the pilot. This explains why their row counts exceed the removals shown here.

The original seven pilot CSV directories were regenerated in an isolated directory with the census executable and matched the committed results byte-for-byte. The structural preflight checked 278 selected proof paths and 29,373 direct-match labels across the nine settings. This local validation still requires independent cross-checks. The numerical scorer, job construction, verification sampler and reversible overlays were exercised on artificial fixtures only.

## Next checkpoint

Review the [independent checker delivery](../docs/opus-assignment.md) and run its tests before using it. The preflight creates proof and direct-match inputs in `build/blind`. Keep `build/expected` private to the comparison step. For each mode invoke the checker on the corresponding input and compare the returned CSV with `python3 src/checker.py build/expected/MODE.csv RETURNED.csv`. Do not proceed on discrepancies. The next step is integration of the selection run and verification of its sampled rows before computing any confirmation outcomes. The confirmation targets are fixed and their base distances are known.
