# Algorithm Contracts

## 1. Offline face embedding extraction (Python)

1. Read approved gallery image and any verified identity metadata; label-dependent work remains blocked if annotations are absent.
2. Use the D-035 dlib frontal detector; require exactly one face; find five-point landmarks and align its RGB face chip to 150×150 pixels with 0.25 padding.
3. Run the approved pretrained dlib ResNet descriptor model without random jitter.
4. Validate exactly 128 finite values.
5. Export Face ID and embedding under the approved data contract; retain verified Person ID separately for evaluation where available.

The query pipeline uses the identical dlib processing/model version. Reject unreadable, zero-face, multi-face, landmark/model-failure and invalid-output cases with recorded reasons and D-053 typed API errors. The model's actual 128-D output and official source-build environment must be verified in Stage 4 before claiming a working pipeline.

## 2. Random-hyperplane LSH indexing (C++)

Before indexing, D-060's C++ gallery importer validates the versioned D-038 ASCII/LF CSV and transactionally fills the custom gallery record array. The approved `GalleryRecord` carries only an opaque Face ID and 128 binary64 embedding values; duplicate IDs use the existing custom Hash Table as a 256-bit key set. Import failure publishes no partial gallery. The later numeric/index task must reject zero-norm vectors before cosine use under D-051.

The index consumes approved stable Face IDs and 128-D embeddings. Its construction and query logic do not depend on dataset-specific filenames, CelebA CSV fields or Person ID availability; verified labels can be joined outside prediction for later evaluation.

For each of L tables:

1. Use that table's independent set of K hyperplane normal vectors in dimension d=128.
2. For each face embedding x and each normal w, compute `dot = x · w`.
3. Emit bit 0 when `dot < 0`, otherwise emit bit 1 (including exact zero).
4. Concatenate the K bits in a fixed, documented order to obtain the signature key.
5. Insert the Face ID or record index into the bucket for that key in that table's custom hash table.

**Approved by D-041:** draw every normal independently as `w ~ N(0,I_128)` using one caller-seeded `std::mt19937_64` and one `std::normal_distribution<double>` in table → hyperplane → component order. Normal generation fails the index build on a non-finite or all-zero normal. Hyperplane j produces bit j in D-031's packed key: byte `j/8`, bit `j%8`. D-004's sign rule gives 0 for negative dot and 1 for zero or positive dot. The caller records seed, actual K/L, compiler/build and distribution; D-042 fixes benchmark K/L values and seeds. This theory-aligned choice is not an empirical claim of best performance on CelebA.

**Stage 3 Task 3 implementation (D-061):** `cpp/lsh_signature.hpp/.cpp` transactionally generates flattened table-major hyperplanes and computes one table's canonical packed key. The signature path checks a 128-finite-value embedding, finite/nonzero normals and finite dot products before publishing a key. The later index must pass at least K contiguous normals from the selected table and reject zero-norm gallery/query embeddings before use under D-051. Index construction, bucket lookup and L-table ownership remain separate implementation work.

**Stage 3 Task 4 implementation (D-062):** `cpp/lsh_index.hpp/.cpp` owns the complete L-table index transactionally. It validates K/L, frozen gallery record shape and exact all-zero vectors, generates or test-injects checked normals, then inserts each gallery record index once per table into its exact-signature custom bucket. Read-only lookup computes one selected table signature and returns that bucket or null; it does not merge candidates, rank faces or invoke the D-052 application fallback. A later shared D-051 cosine helper must complete direct-norm preflight before score-ready claims.

For two nonzero vectors separated by angle `theta`, one standard random hyperplane gives the same sign with probability `p = 1 - theta/pi`. Under independent hyperplanes, the probability of the same K-bit signature in one table is `p^K`; with L independent tables, the probability of colliding in at least one table is `1 - (1 - p^K)^L`. This is theoretical intuition for why K and L affect recall/candidate volume, not a substitute for the measured dataset experiment. The cited literature describes the one-hyperplane collision probability. Do not make all L tables share the same hyperplanes.

## 3. LSH query and ranking (C++)

1. Validate the query has 128 finite values and satisfies the approved numeric policy.
2. Compute its K-bit signature for every table using that table's hyperplanes.
3. Retrieve the bucket with the exact matching signature from each table.
4. Merge retrieved records and deduplicate Face IDs.

   **Stage 3 Task 5 implementation (D-063):** `CandidateCollector` binds to the frozen gallery count and owns a custom Dynamic Array of per-index epoch stamps. For each query it visits L tables in order and each matching bucket in stored order, counts every entry, validates the gallery index and appends that index only on first encounter. A nonzero epoch advances each query; on wrap all stamps are cleared. Failed collections abandon their epoch and leave the caller's candidate array and counters unchanged. Empty raw bucket results remain empty; this step does not score, rank or invoke application fallback.
5. Calculate cosine similarity between the query and every unique candidate.
6. Build the custom Max Heap from all deduplicated finite-score face candidates. Under D-032, greater scores rank first and an exact tie favors the smaller frozen-gallery record index.
7. Pop `min(r,c)` ranked faces for requested r and c candidates; D-053 sets API r default 5 and maximum 50 (also bounded by accepted gallery count). D-050 selects the top-ranked gallery Face ID's complete raw component when a built component set exists; D-052 controls service display/rejection.

No neighboring-bucket probing is approved. D-052 permits a separate, explicitly flagged exact-search fallback in the application service when a normal LSH search returns no candidates and the gallery is nonempty. The D-042 raw LSH benchmark remains unchanged; fallback must never be counted as LSH retrieval.

**Stage 3 Task 7 implementation (D-065):** `search_lsh` uses the frozen gallery and built index, collects exact-bucket candidates once, scores each unique candidate with D-064 cosine, bottom-up builds the custom Max Heap and pops up to r entries. The raw result owns ranked gallery indices/scores plus visited-bucket, unique-candidate, cosine-comparison and actual K/L/seed counters. A failed step leaves the caller's result untouched. The engine permits r=0 and scores candidates anyway. Empty raw candidates return empty; service fallback, grouping and IPC remain separate.

For normal image queries, Python freshly generates the 128-D vector. D-052 makes the Python application service the confidence-decision owner. Without verified identity labels and a validation-established rule, return `UNVERIFIED` with the approved no-confident-identification wording and unconfirmed ranked candidates; a D-048 component may appear only as `candidate_group_unverified`, never an identified person's group. A future `CONFIDENT` result may expose `identified_group` only under an identity-aware validation-selected criterion; `REJECTED` exposes no identified group. No numeric confidence threshold is approved from the current unlabeled data. Cosine score is not a calibrated probability.

## 4. Exact/brute-force baseline (C++)

For each query, calculate cosine similarity against every gallery embedding, then produce the same result type and ranking semantics as the LSH path. The exact baseline must use the same embedding records, score definition, tie policy and timing environment as LSH.

**Stage 3 Task 8 implementation (D-066):** `search_exact` validates the query even for an empty gallery, scores all n gallery records once with D-064 cosine, heapifies all n with the same custom Max Heap used by raw LSH, then pops at most r. It publishes n candidates/comparisons, zero bucket visits, K=L=0 and unused internal seed=0 only after full success. A fixed fixture shows the best exact neighbour absent from raw LSH candidates; no fallback is added to the raw result.

**Stage 8 Task 6 timing boundary (D-043):** The search functions publish `algorithm_ns` only after successful C++ work. LSH starts its steady-clock interval after ready/configuration checks and immediately before candidate collection; it stops after signature/bucket/deduplication, cosine scoring and Max Heap selection. Exact starts after the initial query-norm prevalidation and immediately before gallery cosine scoring; it stops after Max Heap selection. Internal validation that is part of lookup/scoring remains in that algorithm work. The executor performs photo-group resolution and response serialization after the interval and copies the search time into the protocol result. Image/model, IPC and formatting time are outside it.

**Stage 8 Task 7 index timing (D-043):** `LshIndex::build_internal` starts a C++ steady-clock interval immediately before generating hyperplanes and ends it after all tables and gallery signatures are inserted into a ready replacement index. Gallery import and pre-build validation are excluded. A successful build publishes `build_nanoseconds` with the ready index; a failed rebuild leaves the previous index and measurement unchanged.

**Stage 8 Task 10 query scratch (D-044):** Successful searches publish `scratch_capacity_bytes` after their algorithm timer stops. LSH sums reusable collector stamps and simultaneous candidate, score and heap buffer capacities; exact sums score and heap buffer capacities. Each term uses checked capacity × element size arithmetic. Ranked output and opaque/transient allocations are excluded, and no persistent worker protocol field was added.

## 5. K/L experiment

For every D-042 pair K={4,8,12,16} × L={1,2,4,8,16} and each seed in {1,2,3} (60 indexed runs):

1. Build the LSH index against one fixed gallery.
2. Time index build from hyperplane generation through a ready index, excluding gallery import; report D-044 accounted C++ index storage by component, with gallery and peak query scratch reported separately.
3. Run the same held-out query embedding set through LSH.
4. Run exact search against the same gallery/query vectors.
5. Calculate Face ID Candidate Recall@5, final Top-5 exact-neighbour overlap and Top-1 neighbour overlap. Compute person-level identification metrics only if verified Person IDs later permit them.
6. Apply D-043's 20-query warm-up and three manifest-order timed passes per split/mode/configuration. Record each C++ `algorithm_ns` value, each query's three-repeat median, and split/seed median and D-044 nearest-rank p95 across queries, plus unique candidate counts and cosine comparisons. Reuse one exact baseline per split across settings; D-044 fixes ascending K, L, seed index order and validation/test passes before release.
7. Save raw records and produce comparison tables/charts.

The query embeddings are precomputed for the algorithm benchmark so image decoding/model inference/HTTP overhead does not distort LSH-vs-exact comparison. D-042 uses every successfully embedded image from the frozen 1,000-path validation and 1,000-path final-test selections, recording failures and actual counts; any preferred setting is selected using validation only. Candidate/final neighbour Recall@5 compares Face IDs against exact search without Person IDs. Person accuracy and rejection/cluster truth require verified Person IDs and remain blocked without them. End-to-end timing may be reported separately.

## 6. Similarity

D-051 fixes the shared ranking/grouping cosine over exactly 128 finite values in `double`: `dot(a,b)/(sqrt(dot(a,a))*sqrt(dot(b,b)))`. Reject zero norm, non-finite intermediate/result and scores farther than `1e-12` outside `[-1,1]`; clamp only overshoot within that tolerance. Use the same score for LSH ranking, exact ranking and D-047 gallery-pair checks. This is a similarity score, not a probability. COS-01..07 cover the numeric cases; finite inputs whose direct dot products overflow or underflow to an unusable norm are rejected explicitly.

**Stage 3 Task 6 implementation (D-064):** `validate_cosine_vector` computes the direct binary64 squared norm and rejects invalid or unusable input before the LSH index is published or queried. `cosine_similarity` validates both vectors, checks each direct dot intermediate and the norm product, then publishes only a finite score in `[-1,1]` under the approved clamp rule. LSH ranking, exact search and grouping must call this same function when built.

## 7. Union-Find clustering

The user selected custom Union-Find and confirmed that a confident identification must include the identified person's gallery photo group. C++ implements grouping; Person ID labels remain evaluation-only. D-046 fixes candidate-pair generation from one built LSH index: enumerate distinct gallery-index pairs within each bucket, canonicalize `(min(i,j),max(i,j))`, and deduplicate across buckets/tables with a custom structure. D-047 scores each unique pair once with the same D-051 cosine as search and unions only finite scores `>= tau`; equality joins, while a bucket collision alone never joins. D-048 requires explicit finite tau in `[-1,1]` for unlabeled predicted/unverified groups, with no default; missing tau leaves search available and grouping unavailable with a reason. D-049 builds a complete component set once after the static gallery's LSH index, keyed by accepted gallery manifest/K/L/seed/tau; any input change rebuilds from fresh singleton state, and partial components are never published. D-051 fails startup without `READY` if explicitly requested grouping cannot complete. D-050 maps the top-ranked gallery Face ID to its component for both LSH and exact raw results, returning all member Face IDs once in frozen gallery order; the query is never inserted into Union-Find. Record candidate/scored/accepted counts and surface transitive chain merges. Never-sharing photos cannot be joined by this source. D-052 controls service display; identity-aware tau calibration remains blocked until valid labels and a separately approved split/objective exist. See `CLUSTERING_PLAN.md`.

**Stage 3 Task 9 implementation (D-067):** `CoBucketPairs` visits each frozen gallery record's exact bucket in each table and considers only larger gallery indices. Checked triangular row offsets address one packed bit per possible pair. A set bit marks a canonical pair once across tables and duplicate bucket entries. The completed pair set exposes raw occurrence/unique counters and a rewindable ascending pair stream. Invalid bucket references, allocation or arithmetic failure leave the prior complete set intact. No pair is an identity label or an accepted Union-Find edge until D-047 scoring and explicit tau are applied.

**Stage 3 Task 10 implementation (D-068):** `PredictedComponents` builds a fresh custom Union-Find after a complete D-067 pair set, scores each unique pair once with D-064 cosine and unions only when the score is at least explicit finite tau. It records accepted, effective, redundant and nonsingleton-contact merges, plus component count, singleton count, largest size and a custom size histogram. A complete set is keyed by caller-supplied manifest identifier, gallery count, K/L/seed and tau. Missing tau clears grouping; a failed requested rebuild preserves the prior set internally, but later resolution must reject a stale key and a worker must withhold `READY`. No Person IDs are generated.

**Stage 3 Task 11 implementation (D-069):** `resolve_raw_group` takes an LSH or exact ranked result and the active gallery/index/component session. With a ranked hit and supplied tau, it checks the saved manifest/index/tau key, finds the top gallery record's root and scans the frozen gallery in order to return each matching Face ID once. It returns explicit NO_HIT or MISSING_TAU with zero members when appropriate. Invalid top indices, stale keys and corrupt components are errors; output is published only after complete success. This raw prediction does not make a confidence or same-person claim.

**Stage 3 Task 12 integration (D-070):** ENGINE-01 links the entire C++ path from a synthetic D-038 CSV to production Gaussian LSH, exact baseline and predicted photo-group Face IDs. Two identical vectors and one opposite vector yield hand-calculated cosine scores 1 and -1, deterministic tie order, two LSH candidates versus three exact comparisons, and a two-photo predicted group at explicit tau=1. No Person ID or dataset-backed performance is inferred.
