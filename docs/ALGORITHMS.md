# Algorithm Contracts

## 1. Offline face embedding extraction (Python)

1. Read approved gallery image and any verified identity metadata; label-dependent work remains blocked if annotations are absent.
2. Use the D-035 dlib frontal detector; require exactly one face; find five-point landmarks and align its RGB face chip to 150×150 pixels with 0.25 padding.
3. Run the approved pretrained dlib ResNet descriptor model without random jitter.
4. Validate exactly 128 finite values.
5. Export Face ID and embedding under the approved data contract; retain verified Person ID separately for evaluation where available.

The query pipeline uses the identical dlib processing/model version. Reject unreadable, zero-face, multi-face, landmark/model-failure and invalid-output cases with recorded reasons; the API serialization of those errors remains open. The model's actual 128-D output and official source-build environment must be verified in Stage 4 before claiming a working pipeline.

## 2. Random-hyperplane LSH indexing (C++)

The index consumes approved stable Face IDs and 128-D embeddings. Its construction and query logic do not depend on dataset-specific filenames, CelebA CSV fields or Person ID availability; verified labels can be joined outside prediction for later evaluation.

For each of L tables:

1. Use that table's independent set of K hyperplane normal vectors in dimension d=128.
2. For each face embedding x and each normal w, compute `dot = x · w`.
3. Emit bit 0 when `dot < 0`, otherwise emit bit 1 (including exact zero).
4. Concatenate the K bits in a fixed, documented order to obtain the signature key.
5. Insert the Face ID or record index into the bucket for that key in that table's custom hash table.

**Approved by D-041:** draw every normal independently as `w ~ N(0,I_128)` using one caller-seeded `std::mt19937_64` and one `std::normal_distribution<double>` in table → hyperplane → component order. Normal generation fails the index build on a non-finite or all-zero normal. Hyperplane j produces bit j in D-031's packed key: byte `j/8`, bit `j%8`. D-004's sign rule gives 0 for negative dot and 1 for zero or positive dot. The caller records seed, actual K/L, compiler/build and distribution; D-042 fixes benchmark K/L values and seeds. This theory-aligned choice is not an empirical claim of best performance on CelebA.

For two nonzero vectors separated by angle `theta`, one standard random hyperplane gives the same sign with probability `p = 1 - theta/pi`. Under independent hyperplanes, the probability of the same K-bit signature in one table is `p^K`; with L independent tables, the probability of colliding in at least one table is `1 - (1 - p^K)^L`. This is theoretical intuition for why K and L affect recall/candidate volume, not a substitute for the measured dataset experiment. The cited literature describes the one-hyperplane collision probability. Do not make all L tables share the same hyperplanes.

## 3. LSH query and ranking (C++)

1. Validate the query has 128 finite values and satisfies the approved numeric policy.
2. Compute its K-bit signature for every table using that table's hyperplanes.
3. Retrieve the bucket with the exact matching signature from each table.
4. Merge retrieved records and deduplicate Face IDs.
5. Calculate cosine similarity between the query and every unique candidate.
6. Build the custom Max Heap from all deduplicated finite-score face candidates. Under D-032, greater scores rank first and an exact tie favors the smaller frozen-gallery record index.
7. Pop `min(r,c)` ranked faces for requested r and c candidates; the numeric default/maximum r remains open. D-050 selects the top-ranked gallery Face ID's complete raw component when a built component set exists; service display/rejection remains open.

No neighboring-bucket probing or exact fallback is allowed unless separately approved. The confirmed response contract still requires ranked closest available gallery candidates when identification is rejected; therefore an empty LSH candidate set needs an approved retrieval mechanism before implementation.

For normal image queries, Python freshly generates the 128-D vector. After ranking, apply the validation-established confidence/rejection criterion at the approved layer. Only an accepted identification selects a Union-Find photo group. A rejected result uses the exact no-confident-match wording in `DATA_CONTRACT.md` and marks the ranked closest candidates unconfirmed. The numeric threshold and decision owner remain open; cosine score is not a calibrated probability.

## 4. Exact/brute-force baseline (C++)

For each query, calculate cosine similarity against every gallery embedding, then produce the same result type and ranking semantics as the LSH path. The exact baseline must use the same embedding records, score definition, tie policy and timing environment as LSH.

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

Cosine similarity is the agreed ranking metric. Formula, zero-norm handling, numeric tolerance, optional score clamping and precision policy must be specified and tested before implementation.

## 7. Union-Find clustering

The user selected custom Union-Find and confirmed that a confident identification must include the identified person's gallery photo group. C++ implements grouping; Person ID labels remain evaluation-only. D-046 fixes candidate-pair generation from one built LSH index: enumerate distinct gallery-index pairs within each bucket, canonicalize `(min(i,j),max(i,j))`, and deduplicate across buckets/tables with a custom structure. D-047 scores each unique pair once with the same 128-D cosine as search and unions only finite scores `>= tau`; equality joins, while a bucket collision alone never joins. D-048 requires explicit finite tau in `[-1,1]` for unlabeled predicted/unverified groups, with no default; missing tau leaves search available and grouping unavailable with a reason. D-049 builds a complete component set once after the static gallery's LSH index, keyed by accepted gallery manifest/K/L/seed/tau; any input change rebuilds from fresh singleton state, and partial components are never published. D-050 maps the top-ranked gallery Face ID to its component for both LSH and exact raw results, returning all member Face IDs once in frozen gallery order; the query is never inserted into Union-Find. Record candidate/scored/accepted counts and surface transitive chain merges. Never-sharing photos cannot be joined by this source. Identity-aware tau calibration, actual build-failure handling and service display/rejection policy still require approval. See `CLUSTERING_PLAN.md`.
