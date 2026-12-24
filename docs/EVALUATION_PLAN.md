# Required K/L Trade-off Evaluation Plan

**Current final coverage (D-123, 2026-12-24):** The user replaced final 60-index execution with paired configurations `(4,1),(8,4),(16,16)`, seed 1, first 100 accepted queries per frozen validation/test split, full accepted gallery, r=5, 20 warm-ups and three timed passes: six rows. Retain exact reuse, separate untimed census, raw records, storage and C++ timing boundaries. Older full-grid specifications below remain historical tests, not a remaining execution requirement. Compare only the three measured settings; no seed variation or independent K-versus-L effect can be established. D-124 authorizes Stage 8 closeout followed by Stage 9 with identity blockers reported.

**Status: CORE REQUIREMENT.** The supplied problem statement explicitly requires analysis of speed against recall as the number of tables and bits changes, compared with exact search. Do not omit this stage.

## 1. Research questions

1. How does increasing K (bits/hyperplanes per table) affect candidate selectivity, recall, query time and index memory?
2. How does increasing L (independent tables) affect candidate coverage/recall, query time, build time and memory?
3. Which tested K/L configurations provide the most useful speed/recall trade-off on the approved CelebA subset?
4. How does each LSH configuration compare with exact/brute-force search on the same gallery and query embeddings?
5. At this dataset size, is LSH actually faster than exact search? If not, report that rather than hiding it.

## 2. Fair experimental controls

- Freeze the D-037 approved 8,000 selected gallery paths, 1,000 selected validation paths and 1,000 selected held-out final-test paths before benchmarking; use their documented selection rule and checksums. Under D-042, run every successfully embedded query in each split and record any exclusions/actual counts. Do not use the final-test set to tune K/L or rejection criteria.
- Use the same gallery embeddings and same query embeddings for every K/L configuration and exact baseline.
- Ensure no image file occurs in both gallery and query splits.
- For closed-set identity evaluation, verified query Person IDs must be represented by other images with the same verified Person ID in the gallery; the exact split policy must be approved. Image-disjoint vectors alone support neighbour recall, not person accuracy.
- Rejection validation additionally needs out-of-gallery identities and in-gallery identities with verified truth. Select the confidence/rejection criterion on validation data only; preserve a separate final test set and measure false identifications there. If identity annotations are unavailable, document the limitation and ask for a decision before these label-dependent claims.
- Keep ground-truth Person IDs outside the C++ search request. Join labels to returned predictions only in the evaluation harness.
- Use identical cosine definition, numeric precision, tie-breaking and result-r semantics across LSH and exact paths.
- Use D-041's caller-seeded Gaussian hyperplane generator and table/hyperplane/component draw order. D-042 fixes independent benchmark seeds {1,2,3}; record actual seed and toolchain for every run.
- Run the algorithm benchmark on precomputed query vectors. Measure image-to-embedding latency separately so model inference does not contaminate the search comparison.
- Document CPU, RAM, OS, compiler/build mode, model/runtime version, data size, K/L and all timing boundaries.

## Approved hyperplane distribution (D-041)

For this cosine-similarity project, independently draw each 128-dimensional hyperplane normal as `w ~ N(0, I_128)` (each coordinate i.i.d. standard normal), with the D-041 C++ generator/bit order. The resulting direction is isotropic; this is the canonical random-hyperplane family for angular/cosine similarity. It gives the theoretical one-bit collision probability `1 - theta/pi`. Normalizing each normal to unit length is unnecessary for sign hashing because positive scaling does not change the sign.

This is the approved theory-aligned choice, not a claim that it has been empirically optimized for this particular CelebA slice. The project should not add a distribution bake-off unless the user separately approves expanding scope. Record each caller-supplied RNG seed and actual generated configuration.

## 3. Validation versus final test (D-037/D-042/D-045 approved for label-independent evaluation)

D-037/D-042 provide separate frozen image-disjoint validation and final-test query selections for label-independent neighbour comparison. D-045 selects no setting on final-test observations: report a validation-only Pareto frontier, then assess any later user-approved single runtime default on final test without retuning. Identity-level configuration or rejection claims still require verified Person IDs and an identity-aware split.

## 4. Parameter sweep

- K and L must be runtime/configuration parameters, not hardcoded constants.
- Test more than one K and more than one L, and test combinations across the approved grid.
- **D-042 approved:** K={4,8,12,16} × L={1,2,4,8,16} × seeds {1,2,3}: all 20 pairs for each seed, 60 indexed runs. Do not omit slow, low-recall or failed configurations; report failures explicitly.
- Store the approved parameter grid in a configuration file or explicit command arguments, not scattered code constants. Freeze the actual accepted gallery/query manifest and record any D-035 image/embedding exclusions before the sweep.
- Stage 8 Task 2 stores the approved values in `evaluation/benchmark_grid.json`; `evaluation/benchmark_plan.py` validates them against D-042/D-044 and emits the exact-first, then K/L/seed order. This plan is not evidence that the 60 runs have executed.
- Each configuration must build an index with L independent tables and K hyperplanes per table.
- Rebuild the LSH index for each distinct configuration and record build time. Do not reuse an index in a way that changes the intended experiment without documenting/approving it.
- Exact search does not depend on K/L; use it as the common reference for the same query set.

## 5. Metrics to capture

### Retrieval quality

For the label-independent D-042 benchmark, r=5 and the Face ID neighbour metrics below are approved. Identity-truth metrics remain blocked without verified Person IDs:

- **Candidate Recall@5:** `|ExactTop5 ∩ LSHCandidateSet| / min(5,n)`, where `n` is the accepted gallery size. This measures whether LSH retrieved exact-search neighbours before re-ranking.
- D-118's implemented census obtains `LSHCandidateSet` from one extra raw C++ LSH request per accepted query at `r=reported_candidate_count`, using the same vector/index after the timed `r=5` search. The evaluator verifies count, uniqueness and Top-5 consistency. Retain its `algorithm_ns` separately as census work and exclude it from D-043 timed search samples.
- **Final Neighbour Recall@5:** `|LSHTop5 ∩ ExactTop5| / min(5,n)`, using the same query, gallery and score/tie policy.
- **Top-1 neighbour overlap:** 1 if LSH Top-1 Face ID equals exact Top-1 Face ID for that query, otherwise 0. Report the mean over valid queries separately from Person ID accuracy.
- **Top-1 Person Identification Accuracy:** fraction of held-out queries for which the Person ID of the LSH top-ranked face equals the query's ground-truth Person ID. Compute the same metric for exact search.
- **Unknown-person outcomes:** separately report rejection and false-identification behavior on verified in-gallery and out-of-gallery queries under the approved criterion. Do not treat cosine similarity as calibrated probability or fold these outcomes into neighbour Recall@r.

Candidate Recall@r explains whether true nearest neighbours were retrieved at all; Final Neighbour Recall@r also reflects the final ranking. Person-level accuracy measures the task outcome. These metrics are not interchangeable.

### Speed and work

- D-043: three C++ search-time observations per accepted query after 20 warm-up queries per mode/configuration/split; retain the three values, take each query's median, then report the median and p95 across queries for each split and LSH seed.
- The exact baseline runs once per split under the same warm-up/repeat rule and supplies one shared timing/Face ID reference for every K/L setting; do not multiply exact runs by 60.
- D-044 speedup = exact split median divided by LSH split/seed median over the same accepted query set. A zero LSH median yields `unavailable` speedup with its raw times retained; do not fabricate a ratio.
- Unique candidate count per query and aggregate distribution.
- Cosine similarity comparison count per query.

### Index cost

- LSH index build time per `(K,L)` configuration.
- Stage 8 Task 7 records C++ `LshIndex::build_nanoseconds()` on each successful ready index. Its clock starts immediately before hyperplane generation and stops after the replacement index becomes ready; gallery import and pre-build validation are excluded. A failed rebuild leaves the previous ready index and its time intact. The benchmark runner must capture this per K/L/seed index; no dataset times have been measured yet.
- D-044 **accounted C++ storage** for each ready index: checked sum of owned capacity bytes for hyperplanes, custom hash-table slots, packed signature keys, bucket index arrays and other index-owned buffers. Record each component and total. Report gallery embedding/ID storage and peak per-query scratch capacity separately. Exclude allocator overhead, opaque standard-library allocations and OS/process memory; never label this measure RSS or peak RAM.
- Stage 8 Task 8 implements `LshIndex::accounted_storage()` over the ready index and `HashTable::accounted_storage()` over each table. Components are hyperplane array capacity, table-object array, slot-pointer arrays, node objects, packed-key byte capacities and bucket-index capacities. Checked multiplication and addition return failure without publishing a partial total. The capacity measure excludes allocator overhead and `DynamicArray` alignment padding. Gallery storage and peak query scratch still need separate measurement; no dataset storage value has been captured.
- Stage 8 Task 9 implements separate `accounted_gallery_storage()` for the custom gallery array: record-slot capacity bytes, its inline 128-D embedding portion, remaining in-record metadata and logical Face ID character count. The logical count is **not** an allocation measure. Opaque `std::string` heap allocations remain excluded; gallery slot capacity must not be added to the index total. Peak query scratch remains to be measured, and no dataset gallery-storage value has been captured.
- Stage 8 Task 10 records `SearchResult.scratch_capacity_bytes` separately for each successful raw search. LSH counts the reusable collector stamp capacity and live candidate, scored-entry and heap-entry capacities; exact counts scored-entry and heap-entry capacities. These grow during a query and remain live through ranking, so the end-of-ranking sum is the maximum simultaneous stable owned capacity for those buffers. Exclude transient reallocation overlap, stack locals, allocator overhead and returned ranked output. This is **accounted query scratch**, not OS peak memory. D-120's opt-in measurement sidecar now exposes this field to the Python runner; dataset capture remains pending.
- Optional table/bucket statistics: number of occupied buckets, average/max bucket size, empty bucket/lookups.

### End-to-end timing (separate)

If the interface is implemented, optionally measure image upload/decode + detection/preprocessing + embedding inference + IPC + C++ search + response. Keep this separate from the algorithm-only LSH-vs-exact comparison.

## 6. Measurement procedure (D-043/D-044 timing, storage and ordering approved)

For each approved configuration:

1. Load the same fixed embedding gallery.
2. Build the LSH index; record D-043 elapsed build time and D-044 accounted C++ storage components using checked capacity × element-size arithmetic.
3. For each split and mode/configuration, run the first 20 accepted queries in manifest order as untimed warm-ups; if fewer than 20 are accepted, warm all available queries and record that fact.
4. Time three complete passes through every accepted query in frozen manifest order. LSH timing starts before signature generation and ends after bucket lookup, deduplication, cosine ranking and Max Heap selection. Exact timing starts before the first cosine comparison and ends after its Max Heap selection. Use C++ `std::chrono::steady_clock`, with the approved `algorithm_ns` response field. Exclude image/model work, IPC, response formatting and photo-group expansion.

Stage 8 Task 6 places those clock boundaries in `search_lsh` and `search_exact` and has the worker executor serialize the returned `algorithm_ns` only after any raw group lookup. The optimized C++ suite and one full-gallery raw worker smoke verify the path. Final dataset timing still requires D-043 warm-ups/repeats and raw record preservation.
5. Run the exact baseline once per split using the same warm-up and three-pass policy; reuse its Face ID truth and timing reference for all 60 LSH indexes. Retain every query/repeat time. For each split and seed, compute each query's median over three repeats, then the median and nearest-rank p95 across queries: ascending position `ceil(0.95*n)`, one-based. A split with zero accepted queries cannot produce these statistics and is reported as blocked.
6. Verify counters against deterministic test fixtures.
7. Calculate neighbour quality from exact-search Face IDs. Calculate person/rejection/cluster quality only from verified held-out Person IDs; otherwise mark those label-dependent metrics blocked.
8. Save raw observations and summary outputs.

The query source is all successfully embedded images from each frozen 1,000-path validation/test selection; the actual usable counts are recorded. D-042 fixes seeds {1,2,3} and r=5. D-043 fixes warm-ups, repeats, search/build timing boundaries and median/p95 summaries. D-044 fixes nearest-rank p95, median-ratio speedup, accounted storage and run order. Run exact validation and exact final-test baselines first. Then process all 60 settings sequentially in ascending K, L, seed order; use each ready index for validation and final-test passes before releasing it. Record the actual order and failures. D-045 fixes validation-only Pareto selection and optimized-build preflight; final-test results never select a setting.

## 7. Required result displays

At minimum, generate:

- A summary table with one row per K/L configuration and columns for K, L, neighbour recall metric(s), median query time, exact median query time, speedup, mean/median candidate count, cosine comparison count, build time and memory where measured. Include Top-1 person accuracy only when verified Person IDs exist; otherwise mark it blocked.
- A plot of recall versus query time (or speedup), with each K/L setting identifiable.
- A plot or heatmap showing recall across K and L.
- A plot or heatmap showing query time/speedup across K and L.
- A written interpretation explaining observed trends, best measured trade-offs, cases where recall drops, and whether/when LSH beats exact search.

For D-045's validation frontier, aggregate each K/L setting's Final Neighbour Recall@5 as the mean across its three seed-level validation means; aggregate C++ time as the median of its three seed-level validation medians. Maximize recall and minimize time. A setting is dominated if another is at least as good on both axes and strictly better on one. Show all 20 settings, all three seed values, Candidate Recall@5, Top-1 neighbour overlap and accounted storage alongside the frontier. Do not declare a universal best or invent numeric pass targets. Any single runtime default needs a later user-approved quality/speed preference and must be assessed without final-test retuning.

Stage 8 Task 11 implements this frontier calculation in `evaluation/validation_frontier.py`. It requires exactly the approved 60 validation K/L/seed rows, rejects final-test rows and missing/duplicate/invalid values, and returns all 20 settings with retained seed evidence and a frontier flag. This is synthetic formula verification only; no dataset frontier exists yet.

Under D-120, Stage 8 Task 12 adds an opt-in local C++ worker measurement file without changing SEARCH/RESULT stdout. Its ASCII/LF first line is `SFRMEASURE,1`. The next line is `INDEX,k,l,seed,gallery_count,build_ns,hyperplane_bytes,table_object_bytes,slot_bytes,node_bytes,key_bytes,bucket_bytes,index_total_bytes,gallery_record_slot_bytes,gallery_embedding_slot_bytes,gallery_metadata_slot_bytes,gallery_logical_face_id_chars`. Each successful search adds `QUERY,request_id,LSH|EXACT,scratch_capacity_bytes`. The file is created only for an explicitly supplied new path, flushed before READY and each successful result, and an existing path is rejected. Python must join rows by request ID/mode, verify component sums and record sidecar/worker failures; no unverified row may become a benchmark result. D-121 uses K=4/L=1/seed=1 only to initialize the exact-baseline worker and excludes that startup index from the 60 LSH index runs.

Stage 8 Task 13 implements that strict join in `evaluation/measurement_file.py`. It rejects an incomplete/modified/noncanonical file, incorrect startup configuration or gallery size, nonreconciling index/gallery components, and any query row whose ID/mode differs from the supplied successful response sequence. Synthetic corruption cases and one optimized 7,750-gallery LSH/EXACT run pass. No 60-grid dataset summary has been produced.

Stage 8 Task 14 lets the existing Python `WorkerClient` opt into that sidecar through a new `evaluation_output` constructor argument. It validates a new path before spawning and sends `--evaluation-output` only for benchmark sessions; without the argument application behavior and stdout framing are unchanged. A live two-record synthetic bundle verifies the returned raw result joins its sidecar row.

Stage 8 Task 15 adds `evaluation/benchmark_records.py` and `evaluation/benchmark_runner.py`. The runner follows the approved 62-step plan, uses a fresh worker and unique sidecar per step, warms `min(20,q)` queries once, runs three timed passes per split, collects one untimed D-118 census per accepted LSH query, reuses the exact validation/test baselines, strictly joins each sidecar and aborts rather than retries on failure. It writes D-122 raw observations/census CSVs and a manifest with status, ordered steps, failures and hashes. Synthetic tests cover the full 62-step orchestration, fail-fast no-retry, tamper rejection and raw-record recomputation; the dataset sweep itself remains pending.

For final timing claims, preflight the approved MinGW target with the full accepted gallery and largest approved K/L index. If it cannot load them, stop and seek approval before changing toolchains. Use the tested C++14 engine built with `-O2 -DNDEBUG`; run correctness tests against that build, and record compiler/version, target architecture, build flags, commit, CPU/RAM/OS and actual accepted counts. Do not report an untested/debug build as final timing evidence.

## 8. Reproducibility and outputs

The results directory should include, using the D-122 raw layout and existing manifest/summary contracts:

- raw per-query/per-configuration observations and separate census records;
- aggregate summary table;
- parameter and seed manifest;
- dataset split manifest (IDs, not necessarily copies of source images);
- environment/provenance record;
- generated chart images;
- a Markdown report describing setup, formulas, measured values, limitations and conclusions.

The raw filenames/formats are fixed by D-122; summary/chart/report names remain later task details. See `RESULTS_FORMAT.md`.

## 9. Valid conclusions

- LSH can have lower query work but may lose exact neighbours (lower recall).
- Larger L may improve candidate coverage but can increase query work and index memory.
- Larger K may reduce bucket sizes/candidate volume but can reduce recall.
- These are hypotheses/expected tendencies, not guaranteed results on this dataset. Under independent random hyperplanes, a pair with angular separation `theta` has one-bit collision probability `p = 1 - theta/pi`, a same K-bit table signature probability `p^K`, and a probability `1 - (1-p^K)^L` of colliding in at least one of L independent tables. This explains the parameter trade-off theoretically; measured Recall@r and latency on the selected data remain the actual evidence.
- LSH may be slower than exact search on a small gallery; that is a valid experimental finding.
