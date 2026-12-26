# Predefined Test Plan

Tests are written before/alongside implementation. Use small deterministic fixtures for unit tests. Never present toy fixture results as dataset measurements. Any behavior marked OPEN must be specified before a test can assert it.

## Native-128 FaceNet follow-on (D-126)

- **FACE-01:** Native graph/output dimension 128; reject 512, zero, NaN/infinity, unreadable/no-face/multiple-face images. Never truncate/project.
- **FACE-02:** Same deterministic dlib5/chip160/prewhitening for gallery and query; one CPU session reused and closed, including startup/server failures.
- **FACE-03:** Version-1 configs default to dlib; version-2 selects dlib/facenet128. Unknown values/schema fail.
- **FACE-04:** Weight/backend/preprocessing/profile mismatch fails before worker startup or saved-bundle reuse. Duplicate profile keys fail.
- **FACE-05:** FaceNet checkpoints resume/publish as version 2; cross-backend reuse fails. Legacy dlib version-1 formats/tests stay intact.
- **FACE-06:** Synthetic FaceNet inference → saved vectors → actual C++ worker → API LSH/exact/photo passes with a reused worker and unchanged saved bytes. This is not real-model validation.
- **FACE-07:** Opt-in `FACENET_LOCAL_CONFIG` real-image upload/search/photo test after approved runtime/model and complete source preparation. Without them this remains BLOCKED/skipped.
- **FACE-08:** Full Python regression, representative C++ checks, pip check and real dlib image/worker/API/photo regressions pass. No identity/model-quality result is invented.
- **FACE-09:** Acquired original graph matches the recorded pin even if a modified sidecar matches another file. Accommodate absent legacy input/phase rank, reject incompatible declared input sizes, and keep native output dimension strict.
- **FACE-10:** Isolated environment leaves the existing package snapshot unchanged; full source view matches all 10,000 original checkpoint hashes. FaceNet shortcut preserves CWD and returns readiness/argument/missing-environment exit codes. Models, environments and personal config stay ignored.

## Portable Windows startup follow-on

- **START-01:** `start.cmd --check` delegates to `python.project doctor`, returning success only when configured assets are ready; no download/install occurs.
- **START-02:** Invoke the absolute launcher path from another working directory; repo-relative Python/config are found and pushd/popd preserve the caller's directory.
- **START-03:** Invalid launcher arguments return 2 with usage; a copied launcher without local Python returns 1 with setup guidance.
- **START-04:** Check README relative links and benchmark rows against tracked artifacts. Run existing `tests.test_project_setup` for config, launch arguments and bundle reuse. Do not count the full suite as rerun for this documentation/wrapper change.

## Stage 0 — actual CelebA archive and identity-label audit

| ID | Test | Expected |
|---|---|---|
| DSDATA-01 | Inspect archive/extracted file tree | Exact observed paths/names recorded; no assumptions from web metadata |
| DSDATA-02 | Recompute D-037 selected image paths from partition CSV using the documented salt/digest rule | Exactly 8,000/1,000/1,000 unique paths exist; split and combined canonical checksums match `DATASET_VALIDATION.md`. Image contents/decoding are tested in Stage 4. |
| DSDATA-03 | Locate identity annotation/mapping | Explicitly found and source documented, or marked blocking-missing |
| DSDATA-04 | Join every selected image to Person ID | Run only with verified annotation; full coverage checked, missing/duplicate mappings reported, never guessed; otherwise blocked |
| DSDATA-05 | Count distinct Person IDs and per-person image counts | Derived from verified annotation only; otherwise blocked |
| DSDATA-06 | Check multiple photos per identity | Verified identities with >=2 distinct images reported for closed-set queries; otherwise blocked |
| DSDATA-07 | Verify D-037 gallery/validation/final-test split | Source and selected filename sets are pairwise image-disjoint; identity overlap is checked only when verified Person IDs permit it. |
| DSDATA-08 | Check data-use rules and local derived-data handling | Terms source recorded; no unapproved redistribution/commit |
| DSDATA-09 | Compare user-reported metadata names with extracted directory | Record whether `list_attr_celeba`, `list_bbox_celeba`, `list_eval_partition`, `list_landmarks_align_celeba` and any identity mapping actually exist; do not infer absence from the report |
| DSDATA-10 | Validate known/unknown truth support | Approved Person IDs permit distinct in-gallery and out-of-gallery query identities and false-identification scoring, or limitation is recorded |
| DSDATA-11 | Modify a copy of the source partition CSV or selection salt in a synthetic fixture and recompute | Selected-list checksum changes, so manifest drift is detected before embedding/benchmarking. No project dataset file is modified. |
| DSDATA-12 | Remove one selected path in a synthetic fixture | Manifest validation fails with the missing filename; it does not substitute a different image or silently reduce the requested count. |

## Stage 1 — toolchain and language boundary

| ID | Test/review | Expected |
|---|---|---|
| TOOL-01 | `mingw32-make smoke` from repository root | Installed `g++` compiles the smoke source with `-std=c++14 -Wall -Wextra -pedantic`; executable exits 0 and prints `C++14 toolchain smoke passed`. |
| TOOL-02 | Review C++ smoke includes/usages against D-029 and inspect Git status | All smoke facilities are allowed; no DSA implementation or unapproved library appears; generated executable is ignored by Git. |

## A. Dataset/data contract

| ID | Test | Expected |
|---|---|---|
| DATA-01 | D-038 CSV with exact `SFRGALLERY,1,128,<count>` header and valid 64-lowercase-hex Face ID plus 128 finite decimal values per row | Python export and C++ import preserve record count/order, IDs and binary64 values; optional verified Person ID stays only in separate evaluation metadata. |
| DATA-02 | 127-dimensional vector | Rejected/handled by explicit policy; never padded silently |
| DATA-03 | 129-dimensional vector | Rejected/handled; never truncated silently |
| DATA-04 | Duplicate source key or opaque Face ID in the Python manifest; duplicate Face ID in C++ CSV | Detected; export/import fails without publishing a partial gallery. |
| DATA-05 | Missing Face ID or missing Person ID metadata | Missing Face ID fails; missing Person ID blocks label-dependent evaluation and is reported, not invented |
| DATA-06 | Invalid numeric token, empty field, extra field, non-64-hex ID, unsupported version or wrong header count | Whole import fails with a clear error; no partial gallery/index or ready handshake. |
| DATA-07 | NaN/infinity | Rejected as invalid embedding |
| DATA-08 | Small D-038 Python export → C++ importer fixture round-trip, including finite binary64 boundary values | Count, stable row order, opaque IDs, 128 dimensions and exact binary64 values preserved using 17 significant digits. |
| DATA-09 | Same image path in gallery and query split | Leakage detector rejects split |
| DATA-10 | Query truth label passed to engine request | Contract test ensures label is absent |
| DATA-11 | Same approved 128-D gallery/query search records paired with and without separate evaluation-only Person ID metadata | C++ search and predicted components are identical; no CelebA-specific filename/CSV field is required by the search contract. This is a future implementation test, not a completed test. |
| DATA-12 | Valid identity mapping becomes available after label-free records exist | Evaluator can join verified Person IDs by approved stable Face ID mapping; invalid, missing or duplicate mappings are rejected/blocked without changing prediction inputs. This is a future implementation test. |
| DATA-13 | Hash the same namespace/source key twice; change either one; use Unicode, commas or quotes in a source key | Same input yields the same lowercase 64-hex Face ID; changed input changes fixture ID; CSV remains parseable because only opaque hex enters it. Collision/duplicate checks reject conflicting manifest entries. |
| DATA-14 | D-038 fixed CelebA example `000001.jpg` under `celeba-kaggle-29561-37705-v1` | Face ID equals `0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d`; no Person ID is derived. |
| DATA-15 | One selected gallery image is rejected by D-035 before export | Local report records its source key/reason; header equals actual accepted rows; no replacement image is selected; every K/L and exact run uses the same frozen accepted gallery. |

### Stage 3 gallery-record fixture (approved Task 1)

| ID | Test | Expected |
|---|---|---|
| REC-01 | Default C++ record and fixed embedding storage | Empty Face ID, exactly 128 initialized doubles; invalid until a Face ID is supplied. |
| REC-02 | D-038 opaque Face ID with finite values, including finite binary64 limits | Record-level validation succeeds without dataset filename or Person ID. |
| REC-03 | Short/long, uppercase, non-hex, embedded-zero and non-ASCII Face IDs | Record-level validation fails. |
| REC-04 | NaN and positive/negative infinity at a coordinate | Record-level validation fails; no non-finite embedding is accepted. |
| REC-05 | Two records stored/copied with the custom Dynamic Array | Face IDs, all coordinates and insertion order are retained; a copy owns independent values. |

### Stage 3 gallery import (D-038/D-060)

| ID | Test | Expected |
|---|---|---|
| IMP-01 | Empty and two-row valid D-038 streams | Import succeeds, replaces prior gallery, preserves count/order/IDs and all 128 values per row. |
| IMP-02 | Unsupported version/dimension, negative or overflowing count, missing or extra rows | Import fails with a header/row error and publishes no partial gallery. |
| IMP-03 | 127/129 embedding fields and an empty field | Import rejects every malformed row without padding or truncation. |
| IMP-04 | Malformed or duplicate opaque Face IDs | Import rejects bad IDs and duplicate full 256-bit keys using the custom Hash Table. |
| IMP-05 | NaN/infinity, overflowing/underflowing, whitespace or trailing-junk numeric tokens | Import rejects malformed or non-finite binary64 tokens after full consumption. |
| IMP-06 | Maximum finite binary64, minimum positive subnormal and negative zero encoded as decimal | Values round-trip to the expected binary64 values. |
| IMP-07 | CRLF, missing final LF and non-ASCII header bytes | D-038 ASCII/LF format is enforced. |
| IMP-08 | Duplicate after a valid row and stream read failure with preexisting gallery | Failure leaves the prior gallery unchanged and reports an error. |
| IMP-09 | Inject custom Hash Table and Dynamic Array allocation failures | Import reports resource failure and leaves the prior gallery unchanged. |

## B. Dynamic Array

| ID | Test | Expected |
|---|---|---|
| DA-01 | Construct empty, including a copy-constructible type without a default constructor | `size() == 0`, `capacity() == 0`; no `T` object is constructed. |
| DA-02 | Append one value | `push_back` returns true; size becomes 1, capacity becomes 1, `get(0)` has the value. |
| DA-03 | Append across growth boundaries and append an existing element by reference while full; reserve explicitly | Automatic capacities follow 1, 2, 4, 8; all values, including self-appended value, survive. `reserve(n)` grows to exactly `n` when needed, never shrinks. |
| DA-04 | Access first/last valid index through mutable and const arrays | `get` returns pointers to the correct elements; no copy is made. |
| DA-05 | Access index equal to size and a larger index | Mutable and const `get` return `nullptr`; size and values are unchanged. |
| DA-06 | Copy/move construct, copy/move assign, self-copy assign, then destroy sources/destinations | Copies own independent storage and values; moves transfer ownership and leave source empty; no alias, leak or double destruction. |
| DA-07 | Clear and reuse with a tracked non-default-constructible type | `clear` destroys exactly the active elements, sets size to 0, retains capacity; a later append succeeds; final destruction releases each active element once. |
| DA-08 | Large deterministic append, 64-byte-aligned element type and injected allocation/copy failures, including capacity arithmetic overflow | Successful appends preserve ordered values with amortized growth and element alignment through growth/reserve/copy. `reserve`/`push_back` return false on failure without changing size, capacity or existing values and without leaks. Failed copy construction/assignment propagates the failure and preserves source/assignment target. |

## C. Custom Hash Table / LSH buckets

| ID | Test | Expected |
|---|---|---|
| HASH-01 | Insert one canonical packed signature with one gallery record index; find by an equal separately owned key | `insert` returns true; one distinct key and one index are found. Hash uses bit count and bytes; full key equality controls matching. |
| HASH-02 | Insert multiple record indices under the same signature | One key owns a bucket retaining all indices in insertion order; `key_count` remains one. |
| HASH-03 | Choose two distinct canonical keys whose 32-bit FNV-1a hashes map to the same slot | Separate chaining keeps both keys and their own buckets accessible; matching is by bit count and packed bytes, not hash alone. |
| HASH-04 | Insert seven distinct keys into the initial eight-slot table | Seventh new key crosses the 75% threshold, doubles slots to 16 and rehashes; all earlier buckets and indices remain accessible. Existing-key append alone does not rehash. |
| HASH-05 | Find a missing key and an invalid packed key; failed D-054 assignment; clear and find again | `find` returns `nullptr`; invalid key insertion and assignment fail without mutation; clear removes all keys while retaining slot count. |
| HASH-06 | Insert the same record index twice into one bucket; inject append/rehash allocation failures | Both index entries remain in the bucket and are deduplicated later by candidate retrieval; failed insert returns false without losing or changing prior bucket contents and without leaks. Copy is unavailable; move transfers ownership safely. |
| LSH-01 | Negative dot product | Bit 0 |
| LSH-02 | Exact zero dot product | Bit 1 |
| LSH-03 | Positive dot product | Bit 1 |
| LSH-04 | K fixed hyperplanes with hand-computed negative, zero and positive dots | Exact expected K-bit signature; hyperplane j sets byte `j/8`, bit `j%8` and unused final-byte padding stays zero. |
| LSH-05 | Two tables with different fixed hyperplanes | Correct independent signatures; a table never reuses another table's normals. |
| LSH-06 | Build tiny index | Every face occurs in correct bucket of every table |
| LSH-07 | Change K/L configuration across D-042 grid | Index dimensions/table count match requested K and L; reported configuration and seed match actual index. |
| LSH-08 | Packed key with more than 64 bits, unequal bit counts, and nonzero unused high padding | Hash-table key representation retains all valid bits and distinguishes unequal lengths; bit `i` occupies byte `i/8` at bit `i%8`; inconsistent byte count or high padding is rejected. D-041's hyperplane-to-bit-position rule is verified in LSH-04; the concrete K grid is approved separately. |
| LSH-09 | D-041 generator with same seed/K/L under the pinned compiler, then changed seed and multiple tables | Same inputs produce identical normal sequence and signatures; different seed fixture changes generated sequence; each normal has 128 finite components and nonzero norm. Record compiler and seed. |
| LSH-10 | Inject an all-zero or non-finite normal into index construction | Index build fails before publishing any partial index; no invalid signature is used. |
| LSH-11 | Inject custom Dynamic Array allocation failure during normal generation and signature creation | Both operations report resource failure and preserve their previously published output. |

### Stage 3 transactional LSH index and raw bucket lookup (D-062)

| ID | Test | Expected |
|---|---|---|
| INDEX-01 | Invalid K/L, K×L overflow, zero or non-finite gallery record during rebuild | Invalid build fails and leaves prior ready index/configuration unchanged. |
| INDEX-02 | Unready/empty index, invalid table and invalid/zero/non-finite query | Empty gallery may build ready; an empty exact bucket is a successful null lookup, while invalid inputs return typed errors. |
| INDEX-03 | Move construct and move assign a ready index | Table ownership and lookup transfer once; moved-from index is empty and safe to destroy. |
| INDEX-04 | Inject custom Hash Table allocation failure during rebuild | Old ready index and its bucket lookup remain valid; no partial new index is published. |

## D. Candidate retrieval/dedup

| ID | Test | Expected |
|---|---|---|
| CAND-01 | Query hits a populated bucket | Bucket records retrieved |
| CAND-02 | Face appears in buckets across multiple tables | Appears once in unique candidate collection |
| CAND-03 | Distinct faces appear across tables | All unique candidates preserved |
| CAND-04 | No bucket match | Raw LSH returns zero candidates; D-052 service fallback, if used in normal application search, is separate from this raw result. |
| CAND-05 | Bucket references invalid record | Controlled validation failure, no invalid access |
| CAND-06 | Count bucket entries vs unique candidates | Counters match fixture |

Stage 3 Task 5 collector cases:

| ID | Test | Expected |
|---|---|---|
| COL-01 | Unready collector and empty ready gallery | Typed not-ready failure, then successful empty raw result. |
| COL-02 | Epoch wrap and repeated query | Old marks are cleared at wrap; both passes return the same unique indices. |
| COL-03 | Gallery-count mismatch and impossible reinitialization | Typed errors leave prior output, counters and collector gallery size intact. |
| COL-04 | Inject custom Dynamic Array allocation failure | Failed collection and reinitialization preserve prior public state; later collection succeeds. |

## E. Cosine similarity

| ID | Test | Expected |
|---|---|---|
| COS-01 | Same-direction nonzero vectors | Similarity 1 within tolerance |
| COS-02 | Orthogonal vectors | Similarity 0 |
| COS-03 | Opposite vectors | Similarity -1 |
| COS-04 | Zero-norm input or non-finite intermediate/result | Reject with a controlled numeric error; never publish NaN as a score. |
| COS-05 | 128-D fixture used in LSH, exact and grouping pair scoring | All paths use the same direct binary64 dot-product cosine and match an independent reference. |
| COS-06 | Small/large finite coordinates that underflow or overflow a direct dot or norm | A representable finite result matches the direct-formula reference; zero norm or non-finite intermediate is a controlled error, not a fabricated score. |
| COS-07 | Computed cosine just beyond ±1 and beyond the allowed overshoot | Clamp only overshoot within `1e-12` of an endpoint; larger out-of-range result is an error. |
| INDEX-05 | Finite gallery/query vectors whose direct squared norm underflows or overflows | Typed numeric failure; failed rebuild preserves the old index and old query lookup. |

## F. Custom Max Heap

| ID | Test | Expected |
|---|---|---|
| HEAP-01 | Push distinct finite score/index entries | Every push succeeds and repeated pop returns descending scores; parent-priority invariant holds after each mutation. |
| HEAP-02 | Bottom-up build of all scored candidates | `build` succeeds, size equals candidate count, `peek` is the highest-priority entry and parent-priority invariant holds. |
| HEAP-03 | Pop all entries, then push again | Comparator order is preserved; subsequent `peek` is null and `pop` returns false without mutation. A later push may reuse an inactive tail slot without allocation. |
| HEAP-04 | Empty/singleton, null output, NaN/infinity score and injected allocation failure | Empty `peek` is null; empty or null-output `pop` returns false; singleton pops once. Invalid score or failed `build`/`push` returns false and leaves previous heap unchanged. |
| HEAP-05 | Equal scores, including positive and negative zero | Smaller stable gallery record index pops first on exact score ties; repeated runs produce the same order. |
| HEAP-06 | Request top-r with `0 < r < c` and `r = 0` | Caller pops exactly r highest-priority entries when r < c; zero requests yield no result. D-053 separately fixes API r default 5/max 50. |
| HEAP-07 | Candidate count `c < r`; compare LSH and exact tie fixtures | Caller pops exactly c entries; both paths use the same comparator and frozen-gallery index tie rule. |

## G. Exact baseline and query

| ID | Test | Expected |
|---|---|---|
| QUERY-01 | Tiny fixed LSH query | Expected candidate set |
| QUERY-02 | Candidate scores known, including an exact tie | Ranked output uses descending score then ascending frozen-gallery record index under D-032. |
| QUERY-03 | Exact baseline on n fixture records | Exactly n cosine comparisons |
| QUERY-04 | Exact best face absent from raw LSH candidates | Raw benchmark recall loss is exposed; D-052 application fallback is a separately marked EXACT request and never alters LSH metrics. |
| QUERY-05 | LSH/exact comparison on tiny fixture | Recall metrics match manual calculation |
| QUERY-06 | Repeated fixed inputs/hyperplanes | Same signatures/candidates/ranking, including D-032 tie order. |
| QUERY-07 | Query dimension not 128 | Explicit validation failure |
| QUERY-08 | Invalid/NaN query | Rejected |
| EXACT-01 | Empty gallery and invalid query/gallery record | Valid empty gallery succeeds empty; invalid inputs fail without changing prior output. |
| EXACT-02 | Inject custom Dynamic Array allocation failure during exact scoring | Prior result survives; later retry succeeds. |
| RANK-01 | Corrupt bucket index during ranked LSH search | Typed error and prior result preserved. |
| RANK-02 | No exact-signature bucket match | Successful empty raw result with zero candidate/comparison counts; no fallback. |
| RANK-03 | Inject custom Dynamic Array allocation failure while scoring | Prior result preserved; later retry succeeds. |

## H. Python image pipeline

| ID | Test | Expected |
|---|---|---|
| PY-01 | Valid single-face image through official dlib 20.0.1, frontal detector, five-point landmarks and ResNet weights | RGB decode, 150×150 chip with 0.25 padding and no jitter produce one actual 128-finite-value descriptor and one Face ID; record model/weight hashes after approved download. |
| PY-02 | No detectable face | Reject with `NO_FACE`; gallery rejection counted/logged, runtime returns typed pipeline error when API schema is approved; no fake vector. |
| PY-03 | Multiple detected faces | Reject with `MULTIPLE_FACES`; no arbitrary face selection or record. |
| PY-04 | Unreadable/corrupt image or landmark/model failure | Reject with recorded `IMAGE_READ_ERROR` or `MODEL_ERROR` reason; no partial record. |
| PY-05 | Model output with 127/129 values, NaN or infinity | Reject as `INVALID_EMBEDDING`; never pad, truncate or export it. |
| PY-06 | Same approved image processed twice through the fixed no-jitter pipeline | Repeatable 128-D output under the same model/runtime; gallery and query use identical processing. |
| PY-07 | Gallery and query use different images of same identity | Identity-aware assertion runs only with verified Person IDs; otherwise blocked, while image-disjointness is tested by DATA-09 |
| PY-08 | Ground-truth label omitted from engine message | No leakage |
| PY-09 | Inspect approved package/model provenance before Stage 4 inference | Official dlib 20.0.1 source and official five-point/ResNet weight files are version/hash recorded; no third-party wheel silently substituted; Windows x64 build prerequisites are checked. |
| PY-09A | Read-only D-074 preflight before dependency installation | Record installed Python architecture, package/toolchain/weight availability, authoritative official source hash and build requirements, and explicit blocked items; make no install/download claim. PY-09 remains blocked until actual installed package and weight hashes are verified. |
| PY-10 | D-080 bounded real-dlib probe of at most the first 10 frozen entries per gallery/validation/final-test split, plus corrupt local image | Record each attempt and typed rejection; at least one accepted image per split must produce exactly 128 finite values and repeat identically through the same embedder. Corrupt image yields `IMAGE_READ_ERROR`; no benchmark or identity claim. |
| PY-11 | D-081 in-memory batch of selected manifest entries with a fake embedder | One ordered accepted or approved typed rejection per Face ID, complete selected count, no replacement; duplicate/unsafe/mixed-split references fail before inference, unknown rejection codes/unexpected exceptions abort without a partial result, and gallery/query use the same path. |
| PY-12 | D-082 synthetic local artifact bundle write/read | D-038 gallery bytes remain unchanged; validation/test query CSV count/order/128 finite `.17g` values round-trip; audit covers every selected image without labels/absolute paths; strict reader rejects digest, count, row order, duplicate or numeric tampering; failed write and existing output cannot publish or overwrite a partial run. |
| PY-13 | D-083 synthetic resumable 100-image chunk runner | Manifest-order checkpoints include image/model/slice hashes and complete typed outcomes; bounded interruption leaves final unpublished; validated resume avoids repeat inference; changed image/model/torn or extra checkpoint aborts before new work; complete run publishes one D-082 bundle with no missing selected images. |
| PY-14 | D-084 complete frozen CelebA embedding run and actual C++ gallery import | Process exactly 8,000 gallery, 1,000 validation and 1,000 final-test selected images without replacement; publish one audited local bundle with one accepted or typed rejected outcome per image, at least one accepted vector per split, preserved manifest order, recorded model/file hashes and rejection counts. Strict readback validates every accepted 128-finite vector and image-disjoint Face ID; the production C++14 importer accepts the actual gallery CSV and reports the audit's accepted count and first/last Face IDs. Keep Person ID and benchmark claims blocked. |

## I. Custom Union-Find clustering (approved label-independent pair and edge semantics)

| ID | Test | Expected |
|---|---|---|
| CLUST-01 | Each face initially alone | Correct singleton components |
| CLUST-02 | Union/connect one pair | Same component |
| CLUST-03 | Repeated union/duplicate edge | Idempotent/safe behavior |
| CLUST-04 | A-B and B-C connected | Transitive component behavior matches spec |
| CLUST-05 | Separate pair groups | Components remain separate |
| CLUST-06 | Known similarity false positive | Merge behavior reported per rule |
| CLUST-07 | Known similarity false negative | Non-merge behavior reported per rule |
| CLUST-08 | Same fixture with Person ID labels hidden from algorithm | Output unchanged; labels used only for evaluation |
| CLUST-09 | D-046 two LSH buckets/tables share a gallery pair | Canonical unordered pair is emitted once through a custom deduplication structure; self-pairs and reversed duplicates are absent. |
| CLUST-10 | D-046 two gallery photos never share any bucket | No candidate pair is emitted for them; pair-source coverage limitation is reported rather than an inferred same-person edge. |
| CLUST-11 | D-046 same gallery with changed K/L/seed | Candidate pairs and predicted components are rebuilt for the new fixed index; stale components cannot survive a configuration change. |
| PAIR-01 | Empty and singleton ready gallery indexes | Pair build succeeds with zero raw/unique counts and an empty stream. |
| PAIR-02 | Duplicate/self and corrupt bucket entries | Self is skipped, duplicate canonical pairs are emitted once, and corrupt indices fail without replacing prior pairs. |
| PAIR-03 | Inject custom Dynamic Array allocation failure during pair rebuild | Old complete pair set and stream survive. |
| CLUST-12 | D-047 unique co-bucket pairs with cosine below, equal to and above configurable tau | Each unique pair is cosine-scored once; below-tau pair remains separate, equality and above-tau pairs call custom `union`; candidate/scored/accepted counts match. |
| CLUST-13 | D-047 shared bucket with low cosine and transitive A-B/B-C chain | Bucket collision alone does not union; accepted A-B and B-C edges create the expected transitive component and chain-merge risk is surfaced. |
| CLUST-14 | D-048 unlabeled gallery with explicit finite tau in `[-1,1]` | Components build under D-046/D-047, tau and gallery/K/L/seed are recorded, groups are marked predicted/unverified and no Person ID is generated. |
| CLUST-15 | D-048 missing, non-finite or out-of-range tau | Missing tau permits search but marks grouping unavailable with an explicit reason; invalid supplied tau is rejected, never silently defaulted or clamped. |
| CLUST-16 | D-048 valid identity labels supplied later | Tau calibration uses only a separately approved identity-aware validation split and objective; held-out test does not tune it, or label-dependent quality evaluation stays blocked. |
| CLUST-17 | D-049 static accepted gallery/index/tau initialization | Components are built once after the LSH index, published only when all pair generation, scores and unions complete, and keyed to gallery manifest/K/L/seed/tau. |
| CLUST-18 | D-049 change gallery manifest, K, L, seed or tau | Each changed input triggers a fresh singleton rebuild; no old union survives solely by carryover, and no partial new component set becomes queryable. |
| CLUST-19 | D-049 no tau | Component construction is skipped; gallery search remains available and grouping unavailability has an explicit reason. |
| CLUST-20 | D-051 explicit tau and failure during requested component build | No partial components or `READY` are published; startup fails with a diagnostic and Python reports the approved typed worker error. |
| CLUST-21 | D-051 component fixture with and without verified identity metadata | Without labels, report component count, singleton count, largest size and size distribution only. With labels joined after prediction, report manual TP/FP/FN, pairwise precision/recall/F1 and mixed-component count; undefined denominators retain raw counts. |
| COMP-01 | Three accepted pair edges close a cycle | Count three accepted edges, two effective unions, one redundant edge and one nonsingleton merge. |

## J. Parameter sweep and evaluation

| ID | Test | Expected |
|---|---|---|
| EVAL-01 | Exact and LSH same gallery/query vectors | Input sets identical |
| EVAL-02 | D-042 Candidate Recall@5, final Top-5 overlap and Top-1 neighbour overlap on a tiny Face ID fixture | Numerators/denominator `min(5,n)` and Top-1 indicator match manual calculation; no Person ID needed. |
| EVAL-03 | Person Top-1 accuracy | Requires verified query and gallery Person IDs; joins truth only after prediction or remains blocked |
| EVAL-04 | D-042 K/L grid loader | Builds exactly 4 K values × 5 L values × 3 seeds = 60 indexes; each index serves both frozen query splits without changing its gallery or configuration; no missing/duplicate combination. |
| EVAL-05 | K/L change | Correct number of hyperplanes/tables used |
| EVAL-06 | Hyperplane seed repeat under D-041/D-042 | Same seed/config/toolchain regenerates the same sequence; all three seeds {1,2,3} are present and seed variation is reported without cherry-picking. |
| EVAL-07 | D-043 C++ query time boundary | `algorithm_ns` measures LSH signature/bucket/dedup/cosine/heap or exact cosine/heap at the same search-function boundary; excludes image/model work, IPC, serialization and photo-group expansion. |
| EVAL-08 | Exact comparison counter | n comparisons per query (or approved defined count) |
| EVAL-09 | LSH comparison counter | Equals number of unique candidates actually cosine-scored |
| EVAL-10 | D-044 speedup calculation | Exact split median / LSH split/seed median matches the raw-time aggregate; zero LSH median yields unavailable speedup with raw observations retained. |
| EVAL-11 | Candidate count aggregation | Matches raw observation records |
| EVAL-12 | Index build time/storage | D-043 build time starts at hyperplane generation and ends at ready index, excluding gallery import; the measured time survives a failed rebuild and moves with its ready index. D-044 accounted C++ storage components/units and exclusions trace to each ready index. |
| EVAL-13 | Raw result schema | Required config/provenance/metric fields present |
| EVAL-14 | Summary table | Values recompute from raw records |
| EVAL-15 | Charts | Axes, units, K/L labels and metric definitions present |
| EVAL-16 | LSH slower than exact fixture | Report shows speedup < 1; no false performance claim |
| EVAL-17 | Missing/failing configuration | Clearly reported; no fabricated substitute values |
| EVAL-18 | In-gallery and out-of-gallery validation fixture | Rejection criterion is selected only from approved validation data; final test labels do not tune it |
| EVAL-19 | Known/unknown decision with verified truth | False identifications and rejection outcomes are calculated separately from neighbour Recall@r and person Top-1 accuracy |
| EVAL-20 | Missing identity mapping | Unknown-person validation and false-identification metrics are blocked and clearly reported, never inferred from embeddings |
| EVAL-21 | Label-independent D-042 K/L fixture | Candidate/final Recall@5, Top-1 neighbour overlap and work metrics recompute from Face IDs and exact results without a Person ID field. |
| EVAL-22 | D-037 selected query image fails D-035 preprocessing | Actual accepted validation/test counts and rejection reason are recorded; query is not silently replaced, and all K/L/exact runs use the same accepted vectors. |
| EVAL-23 | D-043 warm-ups and timed passes on a small fixed query fixture | First `min(20,q)` accepted queries run untimed once per split/mode/configuration, followed by exactly three full manifest-order timed passes; every query/repeat `algorithm_ns` and execution order is retained. |
| EVAL-24 | D-043 exact baseline reuse | One exact three-pass baseline per split supplies truth and timing for all 60 indexes; no K/L-specific exact remeasurement or duplicated exact raw records. |
| EVAL-25 | D-043/D-044 timing aggregation fixture | Each query's median of three values, split/seed median and one-based nearest-rank `ceil(0.95*n)` p95 across query medians recompute from raw records. |
| EVAL-26 | D-044 accounted C++ storage fixture | Hyperplane, table-object, hash-slot, node, packed-key and bucket-index owned capacities × element-size components sum to the reported total on small fixtures with checked arithmetic; gallery record-slot/inline embedding capacity and logical Face ID characters are separate. LSH collector/candidate/score/heap and exact score/heap query scratch capacities are checked separately. Allocator/alignment/opaque STL/process overhead and transient reallocation overlap are excluded. |
| EVAL-27 | D-044 execution order fixture | Exact validation and final-test baselines run once each before 60 sequential ascending K/L/seed builds; each index serves both splits before release; failures and actual order are retained and final-test values do not select a setting. |
| EVAL-28 | D-045 validation Pareto fixture | Three-seed validation Final Recall@5 means and median latency across seed medians produce the expected nondominated K/L settings, including tied settings; all 20 settings and seed variation remain visible. Missing/duplicate/invalid seed rows and final-test rows are rejected, so test values cannot change the frontier; no universal best or invented numeric pass target is reported. |
| EVAL-29 | D-045 optimized-build preflight | The approved target loads the full accepted gallery and K=16/L=16 index before final benchmark timing; tested C++14 `-O2 -DNDEBUG` binary and compiler/target/flags/commit/CPU/RAM/OS/counts are recorded, or toolchain change remains blocked pending approval. |
| EVAL-30 | D-120 opt-in benchmark sidecar | A ready synthetic index serializes exact version-1 INDEX capacity/build fields; successful LSH/EXACT requests serialize request ID/mode/scratch; unready/mismatched/invalid data fails transactionally. The live worker keeps stdout unchanged, refuses an existing sidecar before READY, and writes complete rows for one query only when explicitly enabled. |
| EVAL-31 | D-120 sidecar readback and join | Python accepts only complete ASCII/LF version-1 INDEX/QUERY rows with canonical uint64 fields, matching startup K/L/seed/gallery count, reconciled capacity components and exactly the successful worker response request IDs/modes in order. Missing, extra, duplicate, corrupted and overflowing rows fail; an optimized full-gallery LSH/EXACT sidecar joins. |
| EVAL-32 | Python opt-in worker measurement path | With an explicit new local file path, `WorkerClient` passes D-120's CLI argument, runs a live synthetic SEARCH and its response joins the sidecar by ID/mode. Invalid/existing paths fail before spawn; without the option ordinary client arguments, READY/SEARCH and response behavior are unchanged. |
| EVAL-33 | D-122 raw records and manifest writer | Canonical ASCII/LF observation/census CSVs and manifest round-trip with exact field sets, reconciled capacity columns, duplicate-key rejection, unavailable person-label fields and new-file-only manifest writes. |
| EVAL-34 | Synthetic 62-step runner orchestration | A fake client executes exact validation/test once each, then 60 ascending K/L/seed indexes; each index serves validation then test with one fresh sidecar, `min(20,q)` warm-ups, three timed passes and one untimed census per accepted query; sidecar joins and all raw rows/manifest entries are complete. |
| EVAL-35 | Runner failure/tamper abort and no overwrite | Injected worker/search failure, tampered sidecar and existing manifest/raw target abort without retry, retain completed rows/sidecars, record failed step/failure, and refuse output conflicts. |
| EVAL-36 | Raw-record deterministic recomputation | Saved synthetic observations/census recompute neighbour metrics, three-repeat medians/p95, speedup and all 60 validation seed rows feeding the 20-setting Pareto frontier without Person IDs. |
| EVAL-37 | Strict real-run raw artifact audit | Read-only streaming audit verifies manifest status/order/counts/hashes, 62 sidecars, request/scratch joins, census uniqueness/counts, repeated-result consistency and neighbour recomputation; corrupt/missing/extra/order/tamper cases fail. |
| EVAL-38 | Streaming summary tables | Synthetic D-122 run summary uses streaming `iter_census` without loading census; recomputes 120 seed rows, 40 setting rows, 2 exact rows, 20 validation frontier rows and blocked fields; malformed census variants fail. |
| EVAL-39 | SVG dataset charts | Six deterministic stdlib SVG charts contain axes/units, all K/L labels, exact baseline reference, seed variation, run/split/environment captions, validation frontier versus assessment-only wording and blocked zero-data panel. |
| EVAL-40 | Interpretation and blocked grouping report | Generated interpretation matches measured bundle values, reports speedup<1 cases and no universal-best claim; D-119 blocked grouping report contains null component/truth metrics and no inferred labels. |

## K. Python/C++ IPC and API (D-039/D-040 framing and lifecycle approved)

| ID | Test | Expected |
|---|---|---|
| IPC-01 | Start C++ engine with valid/invalid D-038 gallery | Exactly one `READY,1,<count>` appears only after successful import/index build; invalid gallery exits nonzero without READY. |
| IPC-02 | Send one valid `SEARCH` line with request ID, mode, r and 128 finite values | One correlated `RESULT` header, declared `MATCH`/`PHOTO` rows and matching `END`; no Person ID or image path in request. |
| IPC-03 | Send multiple sequential queries, including LSH then EXACT | Same process/index remains live; request IDs are unique and responses match; Python never has two outstanding requests. |
| IPC-04 | Send wrong field count, non-finite vector, bad mode, overlong line, truncated request and invalid r | Typed `ERROR` or controlled process failure; no partial/corrupt result; valid next request is handled only when state is sound. |
| IPC-05 | C++ exits, closes pipe or truncates a counted response | Python detects missing rows/END or EOF, fails the current query without retry, marks/terminates the worker and starts a fresh worker with the same gallery/config before a later request. |
| IPC-06 | Emit diagnostic text while processing | Diagnostics are on stderr; stdout contains only valid D-039 protocol lines and stderr pipe does not deadlock worker. |
| IPC-07 | Forge wrong request ID, wrong declared row count, duplicate/unknown Face ID or extra row | Python rejects malformed response and marks worker unhealthy; no result is returned as success. |
| IPC-08 | Send `QUIT` to a healthy worker | One `BYE,1` appears and process exits cleanly. |
| IPC-09 | Fake worker delays READY beyond configurable 300s startup deadline or a SEARCH response beyond configurable 60s search deadline (use short injected deadlines in tests) | Python fails that operation promptly, terminates the worker and does not silently retry the query; a later request starts a fresh worker and waits for READY. |
| IPC-10 | Fake worker crashes at startup or during a query, then a healthy replacement is available | No READY on failed startup; current operation reports failure; next request launches replacement with identical frozen gallery/config and succeeds only after valid READY. |
| IPC-11 | D-086 startup worker receives explicit gallery/K/L/seed CLI arguments | Exactly one instance of each flag, checked unsigned decimal parsing, binary D-038 import and successful index build are required before READY; missing/duplicate/unknown flags, zero K/L, overflow, bad file or invalid index emit no READY and exit nonzero. |
| IPC-19 | D-120 optional benchmark output | Without `--evaluation-output`, ordinary READY/RESULT/BYE stdout is unchanged and no sidecar is made. With a new local output path, the worker flushes a complete INDEX row before READY and one matching QUERY row before each successful RESULT; a previously existing output path prevents READY without truncation. A full-gallery optimized worker preserves these properties. |
| IPC-12 | D-086 startup-only worker remains live after READY | READY is flushed while the same process is alive; `QUIT` returns `BYE,1`; unsupported, overlong, embedded-NUL or non-ASCII lines receive a controlled `ERROR,0,BAD_REQUEST`, and a later QUIT still succeeds. SEARCH and optional tau are tested in later bounded tasks. |
| IPC-13 | D-087/D-088 optional tau startup with gallery-key | Tau requires a 64-lowercase-hex opaque gallery CSV digest key; exact finite thresholds in [-1,1] build predicted components before READY, while missing tau keeps READY with no components. Reject missing/duplicate/malformed key, invalid grammar/range, decimals just outside ±1 that round inward, and nonzero decimal underflow without READY. A test-linked component-build failure returns nonzero/no READY after valid import/index; existing CLUST-20 checks actual builder allocation-failure preservation. |
| REQ-01 | D-089 valid raw LSH/EXACT requests | Exactly 132 fields produce the requested mode, checked positive uint64 ID, r (including zero) and 128 values; no Person ID or path field. |
| REQ-02 | Wrong command/field count/ID or extra field | `BAD_REQUEST` with parsed ID where possible; prior request output remains unchanged. |
| REQ-03 | Invalid mode or r | `BAD_MODE` or `BAD_RESULT_COUNT` by approved precedence, including overflow and r above gallery count. |
| REQ-04 | Invalid vector decimal, nonfinite, underflow, zero norm or finite squared-norm overflow | `BAD_VECTOR`; no malformed value enters search. |
| REQ-05 | Valid signed/exponent decimal and optional terminal CR | Accepted as D-039 raw content with full-token parsing. |
| REQ-06 | Valid 4,095-byte content versus 4,096-byte content before LF | First is accepted if fields are valid; second is `BAD_REQUEST`. This tests raw parser input only, not Windows pipe physical bytes. |
| REQ-07 | Embedded NUL/CR, non-ASCII or null input | `BAD_REQUEST`, preserving prior output and reporting a recoverable ID when possible. |
| RESP-01 | D-090 synthetic LSH ranked matches and ordered group | Exact counted RESULT/MATCH/PHOTO/END ASCII/LF frame with request ID, actual K/L, candidate/comparison counts, caller algorithm nanoseconds and every member. |
| RESP-02 | Exact result with no tau | K=L=0, finite score, ranked match and zero group members in a complete frame. |
| RESP-03 | Empty raw LSH result | Zero ranked/group rows and a matching END; no invented fallback inside C++. |
| RESP-04 | Synthetic 1,000-member component | All PHOTO rows are emitted once in gallery order after the ranked rows; `r` limits matches only. |
| RESP-05 | Corrupt ranked index/duplicate/nonfinite/out-of-range score or missing/duplicate/unknown/out-of-order PHOTO ID | Transactional encoder rejects input and leaves previous output unchanged. |
| RESP-06 | Wrong mode-specific K/L, exact counts or request ID | No malformed success frame is published. |
| RESP-07 | Typed error codes and request ID zero | Approved ERROR line is emitted; ID 0 is allowed only with BAD_REQUEST; unknown code leaves prior output unchanged. |
| EXEC-01 | Valid exact request without tau | One complete counted exact response has three ranked matches, zero PHOTO rows and matching END. |
| EXEC-02 | Sequential LSH, second LSH, then exact with a built component set | Same initialized index/collector serves all three; different LSH queries verify epoch reuse, and each frame has its own ID, correct counters and complete top-hit group in gallery order. |
| EXEC-03 | Valid LSH request with r=0 | Search counters remain accurate but no ranked match or PHOTO member is emitted. |
| EXEC-04 | Invalid vector then stale component key | Typed `BAD_VECTOR` and `SEARCH_FAILED` frames replace prior output without publishing partial result rows. |
| EXEC-05 | Invalid prevalidated request ID or mode | Zero ID is fatal and preserves output; unsupported mode gives a typed `BAD_MODE` error/status without running search. |
| EXEC-06 | Empty raw LSH bucket and same-vector exact search | LSH response stays empty with no C++ fallback; exact response independently returns ranked gallery matches. |
| IPC-14 | Live worker receives sequential LSH, LSH and EXACT requests in one process | Same ready index and collector serve correlated complete counted frames with actual K/L, counts, decimal algorithm nanoseconds and no Person ID. |
| IPC-15 | Live worker receives malformed mode/r/vector, duplicate or older request IDs, then valid SEARCH | One typed correlated ERROR per invalid line, no partial RESULT and valid later request succeeds; IDs consumed by correlated errors cannot be reused. |
| IPC-16 | Live worker receives 4,095 content bytes plus LF, then same content plus CRLF | First valid SEARCH succeeds; physically 4,097-byte CRLF line is BAD_REQUEST and drained, then a later valid request succeeds. |
| IPC-17 | Live worker receives EOF before SEARCH LF, or QUIT with optional CR | Incomplete request yields nonzero exit with no partial result; exact QUIT/QUIT-CR returns BYE and exits cleanly. |
| IPC-18 | Live worker starts with explicit tau and grouping key | A ranked raw top-hit frame includes every predicted PHOTO member in gallery order; no Person ID, calibrated confidence or confirmed identity is claimed. |
| PYRESP-01 | Complete valid LSH response and optional CRLF | Decoder returns immutable raw counts, timing, ranked Face IDs/scores and ordered group members. |
| PYRESP-02 | Exact no-tau, empty raw LSH and r=0 exact responses | Exact K/L zero and no group are accepted; empty LSH stays raw empty, while r=0 may retain positive candidate counters with zero ranked rows. |
| PYRESP-03 | Synthetic 1,000-member predicted group | Every PHOTO member survives in gallery order without r-based truncation. |
| PYRESP-04 | Typed worker ERROR | Only a single known code with the outstanding positive request ID is a correlated completion; ID zero/mismatch/extra row fails. |
| PYRESP-05 | Truncated, extra, overlong, non-ASCII, bad-count/mode/K/L/END frames, including short ranked results with positive candidates | Decoder rejects before publishing a partial result or triggering a false empty-LSH fallback. |
| PYRESP-06 | Unknown/duplicate/out-of-order MATCH or PHOTO, invalid cosine or wrong tau state | Decoder rejects malformed ranked/group data and never invents an identified person. |
| PYREQ-01 | Encode valid LSH/EXACT 128-D request | Exactly 132 ASCII comma fields and one LF, with no Person ID or path. |
| PYREQ-02 | Request ID, mode and r boundaries | Positive uint64 ID, exact LSH/EXACT and engine r in 0..gallery count; booleans, overflow and wrong modes/counts fail. |
| PYREQ-03 | Wrong dimension/type/nonfinite/zero or unrepresentable norm vector | No invalid query bytes are published. |
| PYREQ-04 | Representative binary64 values and long valid decimal fields | `.17g` round-trips all values; encoded physical line remains within 4,096 bytes. |
| PYREQ-05 | One-shot Python-encoded request to live C++ worker | Worker accepts SEARCH; D-094 decoder validates the complete correlated exact response without a persistent Python client. |
| PYSTART-01 | Strict synthetic artifact bundle with real worker | Python receives READY only after verified gallery/index startup, retains accepted Face IDs/digest, then sends QUIT and receives BYE; close is idempotent. |
| PYSTART-02 | Tau startup and argument-list launch | Verified gallery CSV SHA-256 is passed as the optional opaque key with explicit tau; real worker also reaches READY and clean exit. |
| PYSTART-03 | Tampered artifact or invalid K/L/seed/tau/deadline | No worker process is spawned or marked ready. |
| PYSTART-04 | Fake worker bad version/count/line/EOF, stderr flood or exit just after READY | Invalid readiness is rejected and reaped; heavy stderr cannot block valid READY/QUIT. |
| PYSTART-05 | Fake worker delays READY or output-monitor thread cannot start | Configurable short deadline/failure closes and reaps the child without exposing stale metadata. |
| PYSTART-06 | Fake worker sends bad/missing BYE or stalls after BYE | Close reports controlled failure and terminates/reaps the process within the configured shutdown deadline. |
| LAYOUT-01 | Build and run tests after moving generated executables | Root retains only `sfr_worker.exe`; 37 ignored test/smoke/importer EXEs live under `tests/bin/`; a fresh directory rule builds; Python and C++ target regressions pass without stale root binary paths. |
| PYSEARCH-01 | Two sequential real-worker LSH/EXACT requests | One PID/index serves IDs 1 and 2 with complete correlated raw results, actual K/L and correct candidate counts. |
| PYSEARCH-02 | Explicit-tau real worker and locally invalid r | A local invalid request sends no bytes or consumes no ID; valid next request returns full predicted group in gallery order. |
| PYSEARCH-03 | Two concurrent Python callers use the same ready client | Process lock serializes requests; IDs are unique and one PID remains live. |
| PYSEARCH-04 | Fake worker emits a correlated typed ERROR | The request completes as typed error without a partial result or unnecessary worker discard. |
| PYSEARCH-05 | Fake worker sends overdeclared rows, EOF, truncated counted body, mismatched request ID or stalls after SEARCH | Current query fails without retry; process and metadata are discarded. Later-request restart is a separate Stage 5 task. |
| PYSEARCH-06 | Fake worker emits a complete 1,000-member group | One bounded stdout reader delivers all PHOTO rows without r-based truncation or a thread per row. |
| PYSEARCH-07 | Worker exits after READY but before SEARCH | The later search starts one replacement, receives READY and succeeds with session request ID 1; the dead worker is reaped. |
| PYSEARCH-08 | Read readiness/PID concurrently with clean shutdown | State readers observe a consistent lifecycle and do not raise an attribute race. |
| PYSEARCH-09 | Fake worker emits a valid frame then an unsolicited row | The next transaction rejects the stale row, discards the worker and returns no second result. |
| PYRESTART-01 | A counted query truncates, then the next query uses a healthy replacement | First query fails without retry; replacement uses identical gallery/config arguments and a fresh request ID 1. |
| PYRESTART-02 | Query times out, then a later query succeeds and client closes | Timed-out query is not resent; replacement succeeds; explicit close disables later automatic startup. |
| PYRESTART-03 | Replacement sends invalid READY, then a third process is healthy | Bad replacement fails before any SEARCH; a later invocation may start a fresh worker and succeed. |
| PYRESTART-04 | Original frozen gallery is corrupted or replaced by a different valid bundle | Restart fails ARTIFACT_INVALID before spawning any replacement; changed IDs/digest are never silently adopted. |
| PYRESTART-05 | Two later callers race after one failed query | One replacement serves both serialized searches with request IDs 1 and 2. |
| PYRESTART-06 | Never-started client, then failed startup and later recovery | Never-started SEARCH is NOT_READY with no spawn; failed startup is reported; a later SEARCH may start a healthy worker. |
| API-01 | `GET /health` with ready/unready worker | Reports Python/worker readiness and accepted gallery count without local paths. |
| API-02 | Valid JPEG/PNG multipart upload with mode/r defaults and explicit values | Thin route returns the service result; fresh embedding runs once, `LSH`/r=5 defaults apply, and r must be in 1..50 and at most accepted gallery count. |
| API-03 | Oversize, unsupported media, corrupt/no-face/multi-face image, bad parameter and worker failure fixtures | Stable `{code,message}` body uses approved 400/413/415/422/503/504/500 mapping; no traceback or path disclosure. |
| API-04 | API request and local worker startup | FastAPI contains no duplicate C++ search logic; explicit gallery path/K/L/seed, optional tau and argument-list launch are enforced. |

## Test completion rule

A relevant failed test blocks the stage. A skipped test is not a pass. Every manual test must have a repeatable procedure and recorded evidence.


## L. Union-Find-specific tests (selected structure)

| ID | Test | Expected |
|---|---|---|
| UF-01 | Default-empty construction; `reset(0)` and `reset(n)` | Empty has zero elements/components; reset n creates n singleton roots of size one; no Person ID is required. |
| UF-02 | Find each element before unions, including root output | Each valid index resolves to itself; `find` reports success and writes its root. |
| UF-03 | Union two distinct components of unequal size | Smaller component attaches under larger root; both find to the same root, size sums and component count falls once. |
| UF-04 | Union already-connected elements | Returns success; root, root size and component count remain unchanged. |
| UF-05 | A-B then B-C | A, B, C resolve to the same component; the primitive exposes transitivity, not same-person truth. |
| UF-06 | Multiple independent pairs | Separate components retain distinct roots; component sizes/count match manual expectations. |
| UF-07 | Construct a multi-level parent chain through valid unions, then find a deep element | Full path compression points each visited node directly to the root; subsequent finds preserve the root and size. |
| UF-08 | Union two equal-size components with different root indices | The smaller root index wins the tie; root size and component count update exactly once. |
| UF-09 | Run identical valid unions with Person ID metadata present only outside the structure | Predicted components do not depend on ground-truth labels. |
| UF-10 | Large synthetic component fixture | No invalid parent/index; scanning all indices and comparing roots enumerates the expected components. |
| UF-11 | Invalid index and null output for `find`, `component_size`, and `unite` | Returns false without changing parent, root sizes or component count; valid `component_size` reports current size. |
| UF-12 | Reset a populated structure, clear and reuse, move it, and inject allocation failure during reset | Successful reset replaces all old components; clear yields empty; moved-from object is empty; failed reset preserves the prior state without leaks. Copy is unavailable. |

## M. Group resolution and photo output

| ID | Test | Expected |
|---|---|---|
| GROUP-01 | D-050 LSH and exact top match belongs to known synthetic component | Each mode selects that top-ranked gallery Face ID's component; query embedding is not inserted/unioned. |
| GROUP-02 | D-050 component has multiple Face IDs | Every member Face ID is returned exactly once in frozen gallery-index order, including the top hit. |
| GROUP-03 | Cluster member Face ID maps to image reference | Python service returns correct local photo reference |
| GROUP-04 | Missing/corrupt image path | Controlled missing-photo behavior; no invalid path exposure |
| GROUP-05 | Ground-truth Person ID supplied only to evaluator | Returned group unchanged if labels hidden from prediction code |
| GROUP-06 | Rejected query | No component is presented as an identified person's photo group; ranked candidates remain available and unconfirmed |
| GROUP-07 | D-050 no ranked hit or no component set because tau is missing | Raw group count is zero and the application gives the appropriate availability reason; gallery search remains available when tau is absent. |
| GROUP-08 | D-050 valid top-ranked Face ID has missing/corrupt component | Search reports an error instead of a successful empty group. |
| RESOLVE-01 | Saved manifest/tau key differs or top gallery index is invalid | Typed stale-key or invalid-top error; prior group result remains unchanged. |
| RESOLVE-02 | Inject custom Dynamic Array failure while collecting member Face IDs | Prior group result survives; a later retry returns the complete ordered component. |

### Stage 3 standalone C++ integration

| ID | Test | Expected |
|---|---|---|
| ENGINE-01 | Import synthetic D-038 CSV, build production K=4/L=2 index, run raw LSH and exact, build explicit-tau predicted components and resolve both raw top-hit groups | One C++ binary links/runs without Python/FastAPI/IPC. Hand-check gallery order, K/L/seed, candidate/comparison counts, cosine scores 1/-1, exact tie order and complete ordered Face IDs. No dataset or identity claim. |

## N. Python application service

| ID | Test | Expected |
|---|---|---|
| CAT-01 | Construct catalog from a strict synthetic artifact bundle | Only accepted gallery Face IDs resolve in frozen order to the correct relative references and contained existing files. |
| CAT-02 | Rejected gallery, query or unknown Face ID | No photo resolves; typed UNKNOWN_FACE_ID is returned. |
| CAT-03 | Gallery photo deleted after catalog construction | Per-request resolution reports PHOTO_UNAVAILABLE. |
| CAT-04 | Photo symlink or resolved path escapes configured root | Per-request resolution reports PHOTO_OUTSIDE_ROOT; use a deterministic resolve fixture if Windows symlink creation is unavailable. |
| CAT-05 | Missing image root or tampered artifact bundle | Catalog construction fails with typed INVALID_CATALOG before lookup. |
| CAT-06 | Unsafe audit image reference | Strict artifact validation blocks catalog construction. |
| CAT-07 | Path resolution raises an OS error | Catalog returns PHOTO_RESOLVE_FAILED, distinct from an absent file's PHOTO_UNAVAILABLE. |
| MAP-01 | Valid ranked raw result with tied scores and a predicted group | Preserve request/mode/config/counters/timing, ranked order/scores and group order; return relative references and opaque-ID photo URLs without internal paths. |
| MAP-02 | Group has more members than ranked result count | Include every returned group member; r limits ranked candidates only. |
| MAP-03 | Exact result without group and empty raw LSH result | Preserve mode-specific metadata and valid empty photo tuples without inventing fallback. |
| MAP-04 | Typed worker ERROR or unknown ranked Face ID | Publish no mapped success; worker error is not treated as a result and unknown IDs fail catalog lookup. |
| MAP-05 | Missing or escaping group photo | Whole mapping fails with the catalog's typed error; no partial group is returned. |
| SVCPATH-01 | Trusted image path with synthetic embedder/worker/catalog | Freshly embed once, send only mode/r/128-D vector to one worker search, then map ranked and complete group photos. |
| SVCPATH-02 | Invalid mode, r or internal path type | Fail before embedding or IPC; service r is 1..50 and at most accepted gallery count. |
| SVCPATH-03 | Two trusted paths on the same service | Infer freshly for each path and reuse one worker object with distinct query vectors. |
| SVCPATH-04 | Typed image-pipeline failure or correlated worker ERROR | Propagate controlled typed failure and publish no mapped success. |
| SVCPATH-05 | Worker gallery Face ID order differs before or after a search | Fail GALLERY_MISMATCH rather than mapping against another gallery. |
| SVCPATH-06 | Synthetic artifact catalog plus live C++ worker | One prepared vector traverses the actual persistent worker and returns ranked/group photo references. |
| SVCPATH-07 | Inject invalid 128-D vector or worker timeout | Reject invalid descriptor before IPC; preserve typed timeout without a partial result. |
| UPLOAD-01 | JPEG and PNG bytes through service adapter | Exact bytes reach path embedder under unique `.jpg`/`.png` names; temp files are gone afterward and only vector/mode/r reach worker. |
| UPLOAD-02 | Exactly 10 MiB versus 10 MiB plus one byte | First is accepted; second fails UPLOAD_TOO_LARGE before temp creation or inference. |
| UPLOAD-03 | Nonbytes, unsupported media, empty image or invalid search options | Typed failures occur before staging/inference/worker request. |
| UPLOAD-04 | Missing temp directory or staging I/O failure | TEMP_UNAVAILABLE is raised; no temp artifact survives. |
| UPLOAD-05 | Embedder or worker fails after staging | Original typed failure propagates and the unique temp file is removed. |
| UPLOAD-06 | Two concurrent byte searches | Distinct temp paths are used, contents never cross, and both files are removed. |
| SVCRESP-01 | Mapped ranked result without identity labels | Exact D-052 message, UNVERIFIED, all candidates confirmed=false, preserved scores/diagnostics, no Person ID/path/probability fields. |
| SVCRESP-02 | Predicted group larger than ranked list | Every member is under candidate_group_unverified; grouping reason is PREDICTED_UNVERIFIED and identified_group is absent. |
| SVCRESP-03 | Ranked result without tau versus no hit | MISSING_TAU and NO_HIT reasons are distinct; no identified or invented group appears. |
| SVCRESP-04 | Direct EXACT and explicitly marked EXACT_FALLBACK projection | Requested/actual/retrieval modes and fallback flag agree with validated raw mode and diagnostics. |
| SVCRESP-05 | Mismatched requested/retrieval/raw modes | Pure projection rejects inconsistent combinations before a public result exists. |
| NORMAL-01 | Normal LSH hit on a nonempty gallery | One fresh embedding and one LSH worker request; unconfirmed ranked candidates and no fallback. |
| NORMAL-02 | Normal LSH has zero raw candidates | Reuse the same vector and worker for one separate EXACT request; mark EXACT_FALLBACK and leave the raw LSH observation unchanged. |
| NORMAL-03 | Direct EXACT or positive-candidate low-score LSH | One requested search only; score alone does not trigger fallback. |
| NORMAL-04 | Exact fallback returns a typed error or times out | Fail the whole operation; publish no partial LSH or fallback success. |
| NORMAL-05 | Truly empty accepted gallery with valid upload/options | Return UNVERIFIED/EMPTY_GALLERY with no inference, IPC or invented timing. |
| NORMAL-06 | Invalid upload/options on empty gallery | Validate input before no-search response; no staging, inference or IPC. |
| NORMAL-07 | Raw byte-search path for benchmark use | Preserve a zero-candidate raw LSH result without service fallback. |
| SERVICE-01 | Service receives valid query image | Calls approved embedding pipeline exactly once then C++ client |
| SERVICE-02 | Query embedding passed to C++ | Exactly 128 finite values; no Person ID field |
| SERVICE-03 | C++ returns ranked/group Face IDs | Service resolves IDs to gallery photo references accurately |
| SERVICE-04 | C++ error/timeout | Service returns controlled typed error; no hang |
| SERVICE-05 | Service called sequentially | Persistent process reused; no index rebuild per call |
| SERVICE-06 | Normal image queries | Each query runs fresh Python embedding inference; benchmark precomputed vectors use a separate path |
| SERVICE-07 | Unlabeled and future validated confidence fixtures | Without validated identity truth, return `UNVERIFIED`, the approved message and unconfirmed candidates; any predicted group is `candidate_group_unverified`. Only a validation-established `CONFIDENT` result can expose `identified_group`; `REJECTED` has no identified group. Cosine is never a probability. |
| SERVICE-08 | Normal LSH finds no candidates with nonempty gallery; benchmark LSH has same fixture | Service sends a separate EXACT request on the same worker, returns closest candidates as `EXACT_FALLBACK`, and retains the raw empty LSH result for benchmark metrics. Truly empty gallery returns no candidates with an explicit reason. |

## O. FastAPI / Swagger / end-to-end

**PORTABLE-01..12 (D-125):** Config-relative paths independent of CWD, no local-config overwrite, invalid/credential-key rejection, original launcher argument delegation and saved-bundle no-inference reuse; selected Kaggle command without a shell, explicit download consent, no existing-dataset overwrite, provider failure without secret output, frozen-source rejection without publication, missing CLI before filesystem mutation, and archive traversal/drive/symlink/device-path rejection. Tests use local synthetic ZIPs and a mocked provider. Real `doctor`/launcher smoke uses existing assets; authenticated Kaggle/network acquisition is a separate unexecuted external check.

**FINAL-01 accepted-photo integrity:** `tests/test_final_assets.py`, enabled by `RUN_FINAL_ASSET_TESTS=1` and `CELEBA_DATASET_ROOT`, strictly reads saved artifacts and checks all 9,688 accepted image references exist inside the configured root with disjoint Face IDs and exact accepted split counts. It does not require quarantined rejected images or replace the historical original-layout inventory check. Final browser checks are preserved in `tests/browser/`; commands/results/skips and the historical quarantine-path failure are recorded in `STAGE9_GATE.md`.

**EVAL-37 reduced final evidence (D-123):** Verify three paired configurations and exactly 100 accepted queries per split, full gallery, seed 1, 20 warm-ups, three passes, two reused exact baselines and separate census. Recompute six rows from raw JSONL and matched sidecars, reject corruption/schedule drift/overwrites, regenerate summary CSV/JSON and labeled SVGs. Synthetic cases are in `tests/test_reduced_benchmark.py`; real evidence belongs in `docs/STAGE8_GATE.md`.

| ID | Test | Expected |
|---|---|---|
| API-05 | `/docs` HTML, local JS/CSS and real browser upload with external page requests blocked | Swagger UI exposes approved endpoints and schemas, uses only pinned loopback assets with a `data:` favicon, and can upload/inspect a response without remote asset requests. ReDoc's CDN route is disabled. |
| API-06 | Server bind address | Listening only on `127.0.0.1`, not `0.0.0.0` |
| API-07 | `/photos/{face_id}` with known ID, unknown ID, missing image, path-resolution failure and path escaping gallery root | Only a manifest-backed Face ID resolving inside the configured gallery root serves a photo; D-112 maps unknown/absent to path-free 404 and unsafe/escaping/resolution failure to path-free 500. OpenAPI documents both errors. |
| API-08 | Search response with ranked candidates, a large predicted component and worker diagnostics | Status/message, requested/actual mode, fallback flag, Face ID/score/photo URLs, grouping availability and diagnostics are typed; all component members are returned without truncation, while `r` limits ranked candidates only. |
| API-09 | Local `/` visual page, HTML/CSS/JS assets and real browser search | The page offers file upload and mode/r, calls only the existing `/search`, renders actual returned photo images and any group with the correct unverified/identified label, keeps `/docs` available and makes no external page requests. |
| E2E-01 | Upload known test image via Swagger | Full FastAPI -> service -> Python embedding -> C++ -> service response path succeeds |
| E2E-02 | API response includes target group | Photo IDs/references correspond to selected Union-Find component |
| E2E-03 | Repeat query in same API session | C++ process/index reused and results remain deterministic per seed |
| E2E-04 | Upload verified out-of-gallery identity via Swagger | Response gives the exact no-confident-match message and ranked closest available candidates, explicitly unconfirmed; no identified group |
| E2E-05 | Upload verified in-gallery identity via Swagger | When validation-established criterion is met, identified person's gallery photo group is returned |
| E2E-06 | Upload a real accepted query through the local visual page | Browser shows ranked image cards with a successfully decoded gallery photo; a synthetic predicted group is visibly marked unverified. This tests presentation only, not person identity. |

## P. Phase 2 documentation/slide checks

See `docs/TRACEABILITY_MATRIX.md`. Mandatory review tests:

| ID | Test | Expected |
|---|---|---|
| DOC-01..DOC-12 | Project metadata, scope, requirements coverage, architecture, data model, DSA/algorithm justification, complexity, worked examples, Markdown records, evidence, timeline/ownership, AI/reference declaration | Each review item passes with documented evidence before final hand-in |


## S. Custom DSA conformance and STL boundary

| ID | Test/review | Expected |
|---|---|---|
| DS-01 | Scan custom DSA source for banned STL containers/algorithms | No unapproved containers/algorithms in required structures |
| DS-02 | Review Dynamic Array implementation | Own allocation/growth/index logic; not an STL wrapper or alias |
| DS-03 | Review Hash Table implementation | Own hash table/bucket/collision logic; not a third-party or STL wrapper |
| DS-04 | Review Max Heap implementation | Own heapify/insert/extract logic; not `std::priority_queue`/`std::sort` |
| DS-05 | Review Union-Find implementation | Own parent/find/union/component logic; no external disjoint-set package |
| DS-06 | Compile each custom structure in an isolated test target | Structures are independently testable and do not depend on FastAPI/Python |
| DS-07 | Review comments, contracts and complexity | Public API, invariants, ownership and complexity match implementation |
| DS-08 | Audit standard-library includes/usages | Every facility outside the agreed allowlist is absent or explicitly approved |
