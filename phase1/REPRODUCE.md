# Reproducing the frozen run

The run used Linux, Python 3.14.10, GCC 16.2.1, C++17 with -O3, and standard libraries. Keep the original results intact. Start from a separate checkout of the private repository at `0eddc31`, before scoring. The independent checker is already integrated there. No remote push is necessary for a replay. The stage runner checks Git history and requires committing selection before confirmation. Do not redirect output into an existing stage directory.

```sh
make -B -j4 build/measure build/census preflight
python3 -m unittest discover -s opus_reference/tests -t opus_reference
mkdir -p build/received
for mode in proofs direct; do
  python3 opus_reference/check_phase1.py "$mode" "build/blind/$mode.csv" "build/received/$mode.csv" || exit 1
  python3 src/checker.py "build/expected/$mode.csv" "build/received/$mode.csv" || exit 1
done
for stage in T H cap11 cap13; do
  python3 src/phase1.py "$stage" || exit 1
  git add "phase1/run/$stage" && git commit -m "Replay verified stage $stage" || exit 1
done
git show d818c6a:src/summary.py > src/summary.py
python3 src/summary.py
git show d818c6a:phase1/run/summary.csv | cmp - phase1/run/summary.csv
```

For the original preflight the same checker revision ran from an isolated Git archive in build/independent. The preflight logs are in phase1/run/preflight. For base-only regeneration see phase1/README.md. Each scored stage stores its measurement times in seconds, verification count, input and reference checksums and implementation revision in verified.json. Durations include checking and serialization in total_seconds. Hardware-dependent timings and local replay commit IDs may differ.

Each results folder names the presentation, candidate cap and original endpoint size. Within it, distances.csv.gz has one column per canonical target, followed down the rows by the base, each single and each evaluated pair. Pairs use a plus between identity keys. The summary files use T for selection and H for confirmation. R and G on H are the best scores from the respective lists frozen at T. On raised caps they are scores for the individual comparator pairs fixed at cap 9. The top_two_T column always refers to the two highest-ranked individual shortcuts on the original selection list. Missing ratios and inapplicable tests are blank. Direct files under manifests include all baseline-eligible direct matches, including those outside T.

A portable archive containing these files can be inspected without Git. The original stage runner itself requires Git. The scoring summaries can be regenerated from an unpacked final snapshot with python3 src/summary.py from the repository root. Raw matrices, comparator lists and reference outputs are preserved.
