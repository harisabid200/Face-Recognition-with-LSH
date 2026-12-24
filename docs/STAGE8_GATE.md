# Stage 8 final reduced evaluation — 2026-12-24

**PASS for the D-123 approved label-independent reduced experiment. Identity and dataset-grouping outcomes remain BLOCKED.** D-124 authorizes proceeding to Stage 9 after this review. The original 60-index coverage was explicitly superseded by the user.

## Reproducible evidence

Run: `results/stage8_reduced_verified_v1`. Source: `4d8c30e` (committed before execution). Full accepted gallery: 7,750; query pool: 967 validation and 971 test; evaluation: first 100 accepted queries per split in frozen manifest order. Three paired K/L settings, seed 1, r=5, 20 warm-ups and three timed passes. Two exact baselines are reused. Five workers/index sessions generate 2,400 timed observations, 160 warm-up observations and 600 separate untimed candidate-census observations: 3,160 raw records. No fallback, image inference or identity labels enter this algorithm benchmark.

- [Manifest](../results/stage8_reduced_verified_v1/manifest.json): original artifact/model/slice hashes, exact query/gallery Face IDs, source revision, compiler/OS, worker hash and five sidecar hashes.
- [Summary CSV](../results/stage8_reduced_verified_v1/summary.csv), [JSON](../results/stage8_reduced_verified_v1/summary.json), [interpretation](../results/stage8_reduced_verified_v1/report.md).
- [Validation chart](../results/stage8_reduced_verified_v1/validation.svg), [test chart](../results/stage8_reduced_verified_v1/test.svg): numeric axes, units, configuration labels, exact reference and validation-frontier markers.
- Complete local `raw.jsonl`: 145,997,754 bytes; SHA-256 `abe666e7812bc36aaabc0a15f775fc57c1b03c3232a1a6d1d54ce14e98b6ff3c`. Raw candidate records are preserved locally and excluded from Git because of their size. Small sidecars and manifest are versioned. A fresh checkout requires a rerun to reproduce raw evidence; the original machine can replay its saved raw file.

```powershell
# Run once into a new output directory; do not overwrite preserved measurements.
.venv\Scripts\python.exe -m evaluation.reduced_benchmark run results/stage8_reduced_verified_v1
# Replay saved raw evidence and regenerate all small artifacts.
.venv\Scripts\python.exe -m evaluation.reduced_benchmark audit results/stage8_reduced_verified_v1
```

Both commands completed with exit 0 and six recomputed rows. Replay verifies original artifact hashes and first-100 selection, raw and sidecar hashes, request sequence, exact/LSH counts, rank order/ties, repeat stability, candidate membership, timing arithmetic and index/gallery component sums. Synthetic EVAL-37 tests passed 3/3. Optimized C++ regression passed 148 named checks plus smoke and four allocation-path checks, with no failures/skips.

The benchmark binary was freshly built using `mingw32-make -B 'CXXFLAGS=-std=c++14 -Wall -Wextra -pedantic -O2 -DNDEBUG' 'WORKER_EXE=tests/bin/sfr_worker_eval_preflight.exe' build-worker`. SHA-256: `8911611765db1e4ac1de3d13f211fda0f9bb257be692f432688f2827277576a1`. Compiler: GCC 6.3.0, mingw32 target. OS/CPU strings are in the manifest; the recorded host inventory is Intel i5-9400H, 8,361,512,960 physical RAM bytes, Windows 11 (see STAGE8_PREFLIGHT.md). Host inventory was not remeasured during timing. No other project tests were run during dataset measurements.

## Measured results

| K | L | Split | Candidate/Final Recall@5 | Top-1 overlap | LSH ms | Exact ms | Speedup |
|---|---|---|---:|---:|---:|---:|---:|
|4|1|validation|0.594|0.640|11.000|16.001|1.455|
|4|1|test|0.558|0.650|8.9985|17.0275|1.892|
|8|4|validation|0.854|0.870|9.428|16.001|1.697|
|8|4|test|0.838|0.900|9.9995|17.0275|1.703|
|16|16|validation|0.848|0.890|5.999|16.001|2.667|
|16|16|test|0.850|0.910|6.004|17.0275|2.836|

Use unrounded CSV values for arithmetic. These are fresh timings, not edits to the old sample. Candidate and final recall agree here because the shared cosine reranker recovers the exact neighbours present in each candidate set. The validation frontier among these three settings contains (8,4) and (16,16); no runtime default is selected. K=4/L=1 loses more exact neighbours; increasing to the other paired settings improves recall. The experiment changes both parameters together and cannot isolate their individual effects or estimate seed variation. No measured case was slower than exact in this run; that is not a general speed guarantee. Single-machine timing and 100-query selection limit generalization.

## Acceptance review

| Criterion | Status | Evidence/limit |
|---|---|---|
| AC-8-01 approved coverage | PASS | All D-123 pairs/splits, seed 1 and three passes on identical vectors. |
| AC-8-02 fair C++ timing | PASS | Same tested search functions and algorithm boundaries; IPC/census/model excluded from timed samples. |
| AC-8-03 neighbour metrics | PASS / identity BLOCKED | Complete census and exact Face ID ranking; no person accuracy claim. |
| AC-8-04 time/work/build/storage | PASS | CSV retains p95, candidate/comparison counts, build time, index components, gallery slots and separate timed/census scratch capacity. Accounted capacity excludes allocator/alignment/opaque string/process overhead. |
| AC-8-05 preserved/recomputable | PASS locally | Complete raw file and hashes retained locally; small artifacts versioned; fresh checkout must rerun. |
| AC-8-06 displays | PASS | Two labeled recall/time charts and six-row K/L tables; no unmeasured grid cells are invented. |
| AC-8-07 interpretation | PASS | Losses, frontier, measured speedups and coverage limits reported without universal-best claim. |
| AC-8-08 true cluster quality | BLOCKED | No verified Person IDs; explicit tau deferred under D-119. |
| AC-8-09 chain merges | PASS structurally / identity BLOCKED | Optimized Union-Find/component tests pass; no dataset false-positive/negative claims. |
| AC-8-10 known/unknown validation | BLOCKED | Image-disjoint queries exist; identity-aware in/out truth and calibrated rejection require verified labels. |

Stage 8's authorized reduced retrieval work is complete. Its blocked criteria remain visible in the final report and Stage 9 acceptance record.
