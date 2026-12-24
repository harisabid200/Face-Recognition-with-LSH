# Staged Development Plan

**Execution rule:** One bounded task and one stage at a time. Stage approval normally permits task planning only. Before each task, present its deliverable, reason, expected files, acceptance criteria, tests and blockers; wait for explicit task-specific approval before implementation except in the user-authorized Stage 1, Stage 2, Stage 3, Stage 4 and Stage 5 sequences (D-033/D-055/D-059/D-071/D-085). D-059, D-071 and D-085 require a subagent's project-grounded answer for an unsettled technical decision in their respective stages. Then implement only that task, run its tests, fix failures, update Markdown and commit/push it before the next task. Do not build later stages as a bonus.

**Stage 1 authorization (D-033):** The user subsequently authorized completing the remaining Stage 1 tasks sequentially without another routine task approval at each boundary. Each bounded task still requires its own verification, documentation, commit and push. Genuinely unsettled choices still need a focused answer; Stage 2 still requires its separate gate.

## Stage 0 — repository and dataset audit

**Goal:** Establish actual starting state without modifying it.

- Inspect repository, current code, instructions, compiler/build/test setup and Python environment.
- Inspect already-downloaded Kaggle ZIP/extracted CelebA files. Determine whether identity annotations exist and cover all selected images.
- Record file names, counts, slice and terms evidence. No model/dependency downloads.

**Exit:** Audit report and identity-label blocker status recorded; user approves Stage 1.

## Stage 1 — freeze technical decisions and foundation

**Goal:** Resolve environment and contracts before implementation.

- Confirm compiler/C++ standard, Python version, allowed standard-library facilities and directory layout.
- Resolve embedding model/detector/preprocessing and dataset split/identity labels. Record which approved tasks can proceed without labels; keep identity-dependent criteria blocked until annotations are valid.
- Approve DSA APIs and invariants; file export and pipe protocol; LSH hyperplane distribution/seed; API request/response contract including confident/rejected outcomes; face/error policies; K/L/metric protocol; Union-Find cluster semantics; and a validation protocol for in-gallery/out-of-gallery queries and rejection threshold.
- Create only approved project skeleton and smoke tests.

**Proposed bounded task breakdown (Stage 0 output; not approved yet):** undertake one task at a time, record its decision and verification before the next.

1. **Identity pathway:** apply D-021: approve annotation source and coverage rule, or explicitly approve bounded label-independent tasks. Verify any supplied mapping against selected image names; outcome is a documented label-dependent blocker/pass status, not a waiver of required identity metrics.
   **Task 1 outcome:** D-026/D-027 record no labels currently available and a generic 128-D label-independent search contract. A future valid identity mapping and its coverage of D-037's frozen slice remain open. D-055 later authorized Stage 2 completion; Stage 3 and later retain their normal gates.
2. **Toolchain and language boundary:** approve C++ standard/compiler/build/test approach and exact standard-library/C API allowlist. Verify compiler availability and a minimal approved smoke test; outcome is a reproducible command and reviewed boundary.
   **Task 2 outcome:** D-028/D-029 select the installed MinGW.org C++14/`mingw32-make` setup and an explicit facility allowlist. `mingw32-make smoke` verifies the initial build; final dataset-scale suitability of its `mingw32` target remains to be assessed before that workload.
3. **Custom structure contracts:** approve one structure's API, invariants, ownership and test cases at a time (Dynamic Array, Hash Table, Max Heap, Union-Find); outcome is a testable specification for Stage 2.
4. **Image pipeline contract:** approve exact pretrained 128-D model/weights, detector, preprocessing, dependency versions and image-error policies; verify model output and availability only after approval.
   **Task 4 outcome:** D-035/D-036 select official dlib 20.0.1 source, frontal detector, five-point landmarks and 128-D ResNet weights, with fixed RGB/alignment/no-jitter processing and rejection reasons. Availability and actual output verification await Stage 4's approved environment/model setup; no install or download occurred in Stage 1.
5. **Dataset and communication contracts:** approve slice/split, offline record schema, pipe framing, readiness/failure behavior and result IDs; verify contracts with small fixtures.
   **Task 5a outcome:** D-037 freezes an image-disjoint, label-independent 8,000/1,000/1,000 CelebA gallery/validation/final-test selection with a recorded SHA-256 rule and checksums. No identity-aware known/unknown split is claimed; offline and pipe formats remain for later bounded Stage 1 tasks.
   **Task 5b outcome:** D-038 specifies a versioned offline gallery CSV, stable opaque Face IDs derived in Python, a separate ID-to-image manifest and all-or-nothing C++ import. Pipe framing/readiness remains for the next bounded task; no importer was implemented in Stage 1.
   **Task 5c outcome:** D-039 specifies versioned counted ASCII pipe lines, request correlation, raw result/group counts, typed errors, 4,096-byte line cap and serialized processing. User-requested timeout values and restart policy remain for Task 5d; no IPC source was implemented in Stage 1.
   **Task 5d outcome:** D-040 fixes configurable 300s/60s startup/search deadlines, no silent retry and fresh worker before a later request after failure. The offline/pipe specification is complete; implementation remains in its predefined later stages.
6. **LSH and evaluation contract:** approve hyperplane distribution/seed, K/L grid, Recall@r definitions, timing/memory procedure and reproducibility manifest; verify formulas on toy examples.
   **Task 6a outcome:** D-041 approves independent Gaussian hyperplanes, limited `<random>` facilities, caller-supplied 64-bit seed and packed-bit mapping. Concrete K/L/seed grid, metrics and timing remain for later bounded Stage 1 tasks.
   **Task 6b outcome:** D-042 approves the full 4×5 K/L grid and seeds {1,2,3}, all accepted frozen validation/final-test queries, benchmark r=5 and Face ID neighbour metrics. Timing/warm-up/memory and trade-off selection remain for later bounded Stage 1 tasks.
   **Task 6c outcome:** D-043 approves C++ `steady_clock` timing, 20 warm-ups, three manifest-order passes, per-query medians and split/seed median and p95, one exact baseline per split and the index-build boundary. Memory, precise p95/speedup aggregation, run scheduling and trade-off selection remain for later bounded Stage 1 tasks.
   **Task 6d outcome:** D-044 approves accounted C++ storage with explicit exclusions, nearest-rank p95, median-ratio speedup and sequential ascending K/L/seed index order, with validation/test passes before index release. Final machine/build, numeric acceptance targets and trade-off selection remain for later bounded Stage 1 tasks.
   **Task 6e outcome:** D-045 approves validation-only Pareto reporting without invented numeric performance targets and a tested `-O2 -DNDEBUG` build after full-gallery/largest-index preflight. One runtime default requires a later quality/speed preference; grouping, rejection and API contracts are the next Stage 1 tasks.
7. **Grouping, rejection and API contract:** approve Union-Find pair/union/threshold semantics, known/unknown validation and empty-candidate policy, confidence decision, Swagger response fields and local image references; verify accepted/rejected examples against the response contract.
   **Task 7a outcome:** D-046 approves co-bucket gallery pair generation with canonical custom deduplication and rebuild on K/L/seed change. Similarity/union threshold, remaining grouping semantics, rejection and API details remain separate bounded tasks.
   **Task 7b outcome:** D-047 approves once-per-unique-pair cosine scoring and inclusive configurable-tau Union-Find edges; bucket collisions alone never union. Numeric tau/calibration, group selection/output, rejection and API remain separate bounded tasks.
   **Task 7c outcome:** D-048 requires explicit finite tau for unlabeled predicted groups with no default, records it with gallery/K/L/seed, and leaves search available when grouping is unavailable for missing tau. Identity-aware calibration and group display/rejection remain separate bounded tasks.
   **Task 7d outcome:** D-049 approves one complete static component build after the gallery LSH index, keyed by gallery manifest/K/L/seed/tau, with singleton rebuild on change and no partial publication. Actual build-failure handling and query-to-group/output remain separate bounded tasks.
   **Task 7e outcome:** D-050 approves raw LSH/exact group selection from the top-ranked gallery Face ID's component and returns every member once in frozen gallery order. No hit/missing tau yields zero members with an application reason; corrupt components are errors.
   **Task 7f outcome:** The user approved the full closing contract as D-051..D-053: shared cosine and requested component-build failure, label-independent cluster statistics, service-owned `UNVERIFIED`/future confidence states, explicit exact fallback, and the local FastAPI/photo/error contract. Identity-aware calibration remains blocked until valid labels and a separate objective/split approval.
8. **Gate review:** reconcile requirements, test IDs, acceptance criteria and open questions; record results and request explicit approval before Stage 2. The user requested starting Stage 2 after Stage 1 completion; the Stage 2 task-specific approval loop still applies.

**Exit:** All Stage 2/3 specification blockers for the approved label-independent path decided; acceptance criteria and tests approved; user approves Stage 2. Identity-aware evaluation remains separately blocked until valid labels exist.

## Stage 2 — custom C++ DSA structures

**Goal:** Implement and test the required structures independently.

- Custom Dynamic Array.
- Custom Hash Table and bucket storage.
- Custom Max Heap.
- Custom Union-Find (path compression and approved union policy).
- Tests for invariants, ownership, boundaries, collisions, growth, duplicates and transitive components.

No STL container/algorithm may substitute for these structures. Wider standard-library rules follow the allowlist from Stage 1.

**Task 1 outcome:** The user approved the D-030 Dynamic Array implementation. The custom header and DA-01..08 deterministic C++14 tests are complete; AC-2-01 passes. Hash Table, Max Heap and Union-Find are separate later tasks and are not started by this approval.

**Task 2 outcome:** D-031/D-054's custom Hash Table, owned packed SignatureKey and bucket storage pass HASH-01..06 and LSH-08 with C++14 synthetic fixtures. AC-2-02 passes. D-055 authorizes proceeding to Max Heap as a separate bounded task after this task is committed and pushed.

**Task 3 outcome:** D-032's custom Max Heap passes HEAP-01..07 with C++14 synthetic fixtures and an optimized run. AC-2-03 passes. The remaining Stage 2 structure is the D-034 Union-Find primitive.

**Task 4 outcome:** D-034's custom Union-Find primitive passes UF-01..12 with C++14 synthetic fixtures and an optimized run. AC-2-04 passes. A separate Stage 2 gate review must confirm all structure tests, no-STL compliance, documentation and clean ownership before Stage 3 can be proposed.

**Gate outcome:** All four structures passed their predefined C++14 cases in a forced rebuild; production allocation fixtures, shared-header compilation, allowed-facility/no-STL review and documentation checks passed. AC-2-01..06 are PASS. D-055 supplies the user's Stage 2 completion authorization. Stage 3 retains a separate gate and task-specific approval requirement.

**Exit:** All structure contracts/tests pass; user approves Stage 3.

## Stage 3 — standalone C++ search engine

**Goal:** Complete all core C++ identification/search algorithms without Python/FastAPI.

- Gallery record structure/import fixture.
- Random hyperplane generation/loading, K-bit signatures and L independent tables.
- Configurable LSH index construction and exact matching-bucket lookup.
- Candidate merge/deduplication.
- Cosine similarity, custom Max Heap ranking and output counters.
- Exact all-gallery baseline with same scoring/tie semantics.
- Implement the approved Union-Find grouping rule if Stage 1 finalized it; otherwise build/test only the Union-Find structure and keep group logic blocked.
- Synthetic deterministic 128-D fixtures and hand-checkable tests; no dataset results claimed.

**Task 1 outcome:** D-058 approved Stage 3 entry and the dataset-independent gallery record. `cpp/gallery_record.hpp` and REC-01..05 establish the opaque Face ID plus fixed 128-double representation and record-level validation. The offline CSV importer, duplicate-ID check, index, search and grouping remain later bounded tasks.

**Task 2 outcome:** D-059 authorized autonomous Stage 3 continuation and a decision subagent resolved importer details as D-060. `cpp/gallery_import.hpp/.cpp` and IMP-01..09 implement/test the D-038 offline CSV reader with full-format checks, custom duplicate detection and transactional replacement. Index, search and grouping remain later bounded tasks.

**Task 3 outcome:** A D-059 decision subagent resolved hyperplane storage/signature and later L-table ownership as D-061. `cpp/lsh_signature.hpp/.cpp` and LSH-01..05/09..11 verify table-major Gaussian draws, sign/bit order, numeric checks and transactional outputs. LSH-06/07 and the index-build portion of LSH-10 remain for the next index task.

**Task 4 outcome:** A D-059 decision subagent resolved transactional index/bucket boundaries as D-062. `cpp/lsh_index.hpp/.cpp` and LSH-06/07/10, CAND-01/04 and INDEX-01..04 verify complete L-table construction, exact bucket lookup, empty gallery, invalid input, move ownership and failed rebuild preservation. Candidate merging/deduplication, cosine ranking, exact search and grouping remain later bounded tasks.

**Task 5 outcome:** A D-059 decision subagent selected D-063's reusable epoch-stamp collector. `cpp/candidate_collector.hpp/.cpp` and CAND-02/03/05/06, COL-01..04 verify deterministic table/bucket traversal, duplicate removal, counters, invalid indices, epoch wrap and transactional failure behavior. Cosine ranking, exact search and grouping remain later bounded tasks.

**Task 6 outcome:** A D-059 decision subagent selected D-064's shared direct binary64 cosine scorer and norm preflight. `cpp/cosine.hpp/.cpp`, COS-01..04/06..07 and INDEX-05 verify numeric boundaries, output preservation and index gallery/query preflight. COS-05 cross-path reuse remains for ranking, exact search and grouping tasks.

**Task 7 outcome:** A D-059 decision subagent selected D-065's transactional raw ranked LSH search. `cpp/search.hpp/.cpp`, QUERY-01/02/06..08 and RANK-01..03 verify candidate/score/heap composition, tie order, r=0/r>c, counters, empty raw result and failure preservation. Exact baseline and grouping remain separate tasks.

**Task 8 outcome:** A D-059 decision subagent selected D-066's exact all-gallery baseline. `search_exact`, QUERY-03..05 and EXACT-01/02 verify n comparisons, shared cosine/heap ties, raw LSH recall loss, r bounds, zero K/L and transactional input/allocation failures. Union-Find grouping remains a separate task.

**Task 9 outcome:** A D-059 decision subagent selected D-067's custom triangular packed bitmap for D-046 co-bucket pair generation. `cpp/co_bucket_pairs.hpp/.cpp`, CLUST-09/10/11-pairs and PAIR-01..03 verify canonical deduplication, limited pair-source coverage, index-change rebuild, empty/singleton, corruption and allocation failure. Cosine-threshold unions and query group resolution remain later bounded tasks.

**Task 10 outcome:** A D-059 decision subagent selected D-068's transactional predicted component owner. `cpp/predicted_components.hpp/.cpp`, CLUST-12..15/17/18/20-component and COMP-01 verify inclusive tau, transitive and redundant unions, manifest/index/tau keying, unlabeled size summary, missing/invalid tau, fresh rebuild and allocation-failure preservation. Query-to-group resolution and worker readiness remain later tasks.

**Task 11 outcome:** A D-059 decision subagent selected D-069's raw top-hit group resolution. `cpp/raw_group.hpp/.cpp`, GROUP-01/02/07/08 and RESOLVE-01/02 verify LSH/exact top-hit selection, complete ordered Face IDs, no-hit/missing-tau statuses, stale/corrupt errors and transactional allocation failure. Worker readiness, Python confidence display and photo URL mapping remain their predefined later stages.

**Task 12 outcome:** A D-059 gate-review subagent selected D-070's final standalone C++ integration fixture. `tests/test_engine_integration.cpp` and ENGINE-01 run synthetic CSV import through production LSH index, raw LSH/exact search, explicit-tau components and raw group output in one binary. It checks hand-calculated cosine, counters and member order, closing the AC-3-01 full-path evidence gap without beginning Stage 4/5/8.

**Gate outcome:** Stage 3 PASS under D-059. A forced C++14 rebuild ran 114/114 named synthetic cases, 4/4 production allocation checks and the toolchain smoke. ENGINE-01 verified the complete standalone C++ path. AC-3-01..08 are PASS; no STL container/algorithm substitute, Python, IPC, model or dataset metric was used. Stage 4 retains its separate user approval gate.

**Exit:** Standalone C++ engine builds/tests independently and matches its accepted contracts; user approves Stage 4.

## Stage 4 — Python gallery/query embedding pipeline

**Goal:** Produce trusted 128-D embeddings independently of the C++ engine.

**Entry and task method:** The user approved Stage 4 under D-071 with the same bounded, project-grounded subagent, test, document, commit and push sequence used for Stage 3. Stage 5 still requires separate gate approval. Task 1 under D-072 builds the frozen label-independent CelebA image manifest in memory and validates the source digest, selected counts/checksums, disjointness, Face IDs and existing safe paths without dlib, decoding or Person IDs.

**Task 1 outcome:** `python/celeba_manifest.py` generated the exact D-037 selection read-only from the supplied extract: 8,000 gallery, 1,000 validation and 1,000 final-test existing paths with the recorded source and selected-list hashes. Nine Python tests passed, including synthetic drift, missing path, duplicate/split leakage, opaque Face ID and path-escape cases. This is only an in-memory image manifest; no image was decoded and no embedding or Person ID was produced.

**Task 2 outcome:** D-073's project-grounded subagent selected the D-038 Python gallery CSV encoder. `python/gallery_export.py` validates each selected gallery Face ID as accepted or rejected with a reason, emits only accepted 128-finite-vector rows in frozen order with the actual count and `.17g` ASCII/LF fields, and retains rejection/source details outside the C++ file. Six Python tests and a test-only one-shot C++ importer harness passed, including exact binary64 boundary round-trip. No persistent worker, gallery file or real embedding was produced.

**Task 3 outcome:** D-074's read-only PY-09 preflight recorded Python 3.13 x64, the official dlib 20.0.1 source SHA-256 and build requirements, official model sources, and missing local dlib/CMake/MSVC/weight prerequisites in `docs/STAGE4_MODEL_PREFLIGHT.md`. No installation or download occurred. PY-09's installed-package and actual weight-hash checks remain blocked pending the separate dependency approval required by root instructions.

**Task 4 outcome:** Under D-075, `python/embedding_validation.py` now enforces one 128-finite-binary64 descriptor boundary with typed `INVALID_EMBEDDING`, and the D-073 exporter reuses it. Four new synthetic PY-05 cases plus the existing manifest/exporter cases passed (19/19 combined, including the read-only selected-dataset check and one-shot C++ importer fixture). No Python norm/cosine search, real dlib inference or Person ID was added.

**Task 5 outcome:** D-076's project-grounded subagent checked the official dlib API/example and selected one path-based gallery/query adapter. `python/face_embedding.py` lazily constructs the detector, five-point predictor and ResNet recognizer once, then follows RGB load → one-upsample detection → exactly one face → landmarks → 150×150 chip/0.25 padding → zero-jitter aligned-chip descriptor → D-075 validation for each image. Six fake-dlib tests cover call order, reuse and typed failure paths; the combined Stage 4 suite passed 25/25. Real inference and uploaded-byte decoding are still unverified or deferred.

**Task 6 outcome:** D-077's project-grounded review selected the explicit official VS 2022 x64 MSVC/CMake/Windows SDK installation route under the user's dependency approval. The signed Microsoft bootstrapper returned exit 0; `vswhere` found every requested component, and the x64 developer environment compiled and ran a C++17 smoke program. Actual versions, installer SHA-256 and drive-space readings are in `STAGE4_MODEL_PREFLIGHT.md`. This closes the toolchain prerequisite only; dlib and model weights are the next separate approved setup tasks.

**Task 7 outcome:** D-078's project-grounded review selected a SHA-256-verified official PyPI 20.0.1 source build in an ignored local Python 3.13 x64 environment with pip dependency/index/build isolation disabled. The offline MSVC/CMake build succeeded; the local import/version/API checks and AMD64 extension header passed. Source, wheel and installed extension digests are in `STAGE4_MODEL_PREFLIGHT.md`. Model weights and real inference remain separate Task 8 work.

**Task 8 outcome:** D-079's project-grounded review selected only the two official dlib-models files at pinned repository commit `fd81b6308a6a73d4ce08859eb2f4b628a21e27a2`. Both `.bz2` files were downloaded, extracted with Python's standard-library bz2 and hashed in compressed/decompressed form under ignored local storage. The local dlib five-point predictor and ResNet constructors loaded the extracted files. Exact hashes and sizes are in `STAGE4_MODEL_PREFLIGHT.md`. No image inference or dataset embedding was performed; the next bounded task verifies real 128-D output.

**Task 9 outcome:** D-080's project-grounded review selected a bounded first-10-per-split real-dlib smoke probe. `tests/test_face_embedding_real.py` used one loaded embedder for frozen gallery/validation/final-test paths; the first image in each split succeeded with 128 finite values and exactly repeatable output, and a corrupt local image returned `IMAGE_READ_ERROR`. Focused tests passed 2/2 and the complete Stage 4 Python suite passed 27/27. Exact image references/hashes and limits are in `STAGE4_REAL_INFERENCE.md`. Bulk export and held-out query precomputation remain separate tasks; no identity or benchmark result is claimed.

**Task 10 outcome:** D-081's project-grounded review selected one in-memory batch-accounting path before persistent files or the 10,000-image run. `python/embedding_batch.py` preflights manifest IDs, split consistency, duplicates and path containment, then records each accepted 128-finite vector or approved typed D-035 rejection in original order. Four focused synthetic tests and the full 31/31 Stage 4 Python suite passed with real-dlib probes enabled. No dataset-wide batch or query file format was created; those remain separate bounded tasks.

**Task 11 outcome:** D-082's project-grounded review selected a versioned local artifact bundle. `python/embedding_artifacts.py` preserves D-038 `gallery.csv`, writes counted validation/test query CSVs and a complete label-free audit with frozen-slice/model/file hashes, validates all four staged files and publishes a new run directory only after readback. Synthetic tests cover exact C++ importer compatibility, numeric/order/count round trip, zero accepted queries, tampering, partial-write failure and no overwrite. Focused tests passed 8/8; the complete Stage 4 Python suite passed 39/39 with real-dlib probes enabled. No full 10,000-image run or benchmark was performed.

**Task 12 outcome:** D-083's project-grounded review separated a synthetic-tested resumable runner from the later real full-data execution. `python/embedding_run.py` processes 100-image manifest-order chunks through D-081, writes atomic local JSON checkpoints with source/model/image hashes, validates all saved chunks before reuse, reconstructs complete batches and publishes through D-082 only when every split has accepted vectors. Five focused synthetic tests cover resume without duplicate inference, changed image/model/vector, torn/gapped checkpoints, no partial final and empty-accepted splits. The complete Stage 4 Python suite passed 44/44 with real-dlib probes enabled. No 10,000-image run or benchmark was performed.

**Task 13 outcome:** D-084/PY-14 completed the exact frozen 8,000/1,000/1,000 image run and published an ignored local artifact bundle containing 7,750 gallery, 967 validation and 971 final-test accepted 128-D vectors, with every rejection recorded. Strict readback and a one-shot production C++14 importer check of the actual gallery CSV passed; the full Python suite passed 48/48 with opt-in real-artifact tests enabled. Counts, reasons, file hashes and timing limits are in `STAGE4_DATA_RUN.md`. The label-independent Stage 4 path is complete. AC-4-04's Person ID portion and AC-4-09's known/unknown identity partitions remain blocked without valid labels; Stage 5 still requires its separate user gate.

**Gate status:** Stage 4 remains **IN PROGRESS** under the complete acceptance list because verified identity annotations are absent. The approved label-independent pipeline and its real export/precomputed-query criteria passed. No identity-dependent criterion is waived. The user subsequently approved the label-independent Stage 5 path as D-085.

- Read approved CelebA slice and any verified identity metadata. Explicitly approved label-independent image/embedding work may proceed without Person IDs; identity-aware splits and validation remain blocked until valid annotations exist.
- Build image-disjoint gallery/validation/query manifest, including known/unknown identity partitions only where verified labels permit.
- Apply same approved detection/alignment/preprocessing and pretrained model to gallery and query images.
- Validate exactly 128 finite floats; preserve Face ID and any verified Person ID evaluation metadata; export gallery search records in the approved format.
- Precompute held-out query embeddings for K/L experiments and validation embeddings needed for the approved rejection protocol.

**Exit:** Applicable count/shape/finite-value/image-disjointness tests pass. Identity-aware label/split criteria pass only with verified annotations; if blocked, report them as blocked and obtain a decision before claiming full stage completion or proceeding. User approval is required for Stage 5.

## Stage 5 — Python/C++ integration

**Goal:** Join the independently working components.

**Entry and task method:** The user approved the label-independent Stage 5 path under D-085 and requested the same bounded agentic sequence as Stage 3/4. A project-grounded subagent reviews unsettled Stage 5 technical choices; each task is tested, documented, committed and pushed before the next. Stage 6 retains a separate user gate. Task 1 under D-086 builds the persistent C++ worker startup/READY/QUIT slice only, using explicit gallery/K/L/seed CLI arguments and the existing importer/index. SEARCH, optional tau and the Python client remain later bounded tasks.

**Task 1 outcome:** D-086's startup worker accepts explicit gallery/K/L/seed arguments, imports D-038 in binary mode, builds one LSH index, flushes `READY` only after success, stays live, and handles `QUIT`/`BYE`. Invalid startup fails without READY; unsupported lines receive bounded `ERROR,0,BAD_REQUEST` until SEARCH is separately implemented. Synthetic and real 7,750-record startup tests cover import/index failures, strict CLI, live readiness, malformed lines and clean shutdown. Full search framing, optional tau and Python ownership remain later Stage 5 tasks.

**Task 2 outcome:** D-087/D-088 add an optional explicit tau with a required opaque gallery CSV digest key, and build predicted Union-Find components before READY when requested. Invalid tau/key or a failed requested build produces no READY; absence of tau retains the ready search path without components. Four focused synthetic tests cover finite thresholds, numeric edge cases, key rules and injected component-build failure; the existing seven component cases and CLUST-20 failure case pass. The later Python client must verify the audit/file digest and pass its key, and SEARCH framing remains a separate task.

**Task 3 outcome:** D-089's standalone `cpp/search_request.hpp/.cpp` parses raw D-039 SEARCH line content into an owned 128-D request without running search or touching the worker loop. REQ-01..07 pass for byte/field limits, request ID/mode/r, finite decimal and shared cosine-norm validation, typed errors and unchanged output on failure. Worker SEARCH execution/response framing and Windows pipe-byte behavior remain separate Stage 5 tasks.

**Task 4 outcome:** D-090's standalone `cpp/response_protocol.hpp/.cpp` transactionally encodes D-039 counted RESULT/MATCH/PHOTO/END frames and typed ERROR lines from existing C++ result types. RESP-01..07 pass synthetic LSH/EXACT/no-hit, score/ID/count/group-order, 1,000-member group and error-ID cases. The serializer requires a complete D-038 imported gallery with unique Face IDs, and the later worker supplies algorithm-only timing. It is not yet wired into the live worker or Python client.

**Task 5 outcome:** D-091's standalone C++ executor composes the existing raw LSH/exact search, top-hit group resolver and counted response encoder. It times only the search call, reuses the initialized collector, preserves empty raw LSH results, and emits typed error frames for invalid vectors or failed search/group/serialization. EXEC-01..06 pass on synthetic fixtures. Live worker SEARCH wiring and Python lifecycle remain later bounded Stage 5 tasks.

**Task 6 outcome:** D-092/D-093 connect SEARCH to the same ready C++ worker, initialize its reusable collector before READY, count binary stdin bytes exactly and enforce increasing session request IDs. Synthetic live-pipe tests cover sequential LSH/EXACT, correlated typed errors and recovery, 4,096-byte physical line boundary, truncated EOF, optional predicted group and QUIT with CRLF. Python process ownership, response validation and restart/deadlines remain later tasks.

**Task 7 outcome:** D-094 adds a pure-Python counted response decoder, independently tested against valid raw LSH/EXACT/no-hit/large-group and malformed ID/count/score/group/line cases. It validates expected configuration and frozen Face ID membership without any process, image, Person ID or service confidence. Python worker ownership and request/lifecycle handling remain later bounded Stage 5 tasks.

**Task 8 outcome:** D-095 adds a pure-Python 132-field SEARCH encoder that validates ID/mode/r/128-D vector and returns bounded ASCII/LF bytes. PYREQ-01..05 pass, including a one-shot encoded request through the live C++ worker and D-094 decoder. Persistent Python process ownership, deadlines and restart remain later Stage 5 tasks.

**Task 9 outcome:** D-096 adds Python worker startup/QUIT ownership with strict D-082 artifact/digest preflight, explicit CLI arguments, optional tau/key, background bounded READY/BYE reads, continuous stderr draining, monotonic configurable deadlines and reaped failure cleanup. PYSTART-01..06 pass on real C++ and fake worker fixtures. SEARCH lifecycle, request serialization under a lock, full response assembly and later-request restart remain separate Stage 5 work.

**Maintenance H1 outcome:** D-097 moved 37 ignored generated test/smoke/importer executables from the project root to `tests/bin/`, updated Makefile and five active Python harness paths, and retained only the runtime `sfr_worker.exe` at root. Fresh directory creation, the full available Python suite and all existing C++ test targets passed. Stage 5 SEARCH lifecycle remains the next development task.

**Task 10 outcome:** D-098 adds locked, sequential Python SEARCH calls through the same persistent worker, with session request IDs, D-095 encoding, a single bounded stdout pump, one deadline across the complete counted response, and D-094 validation. PYSEARCH-01..09 cover real LSH/EXACT/tau searches, concurrent callers/readiness, correlated errors, worker exit, timeout/EOF/truncated/mismatched frames, a 1,000-member synthetic group and unsolicited output detected on the next request. No automatic later-request restart or service confidence is claimed; those remain later tasks.

**Task 11 outcome:** D-099 adds later-request recovery after a failed query, failed startup or worker exit between requests. A replacement must pass the same frozen gallery digest/Face ID and READY checks before a new query is sent; the failed query is never retried. PYRESTART-01..06 cover query failure, timeout, bad replacement READY, changed bundle, concurrent later callers, never-started state and explicit close. The label-independent Stage 5 integration path is ready for its acceptance review; Stage 6 remains a separate user gate.

**Gate status:** Stage 5 **PASS** under D-100. AC-5-01..06 have passing IPC evidence in `docs/PROGRESS.md`, including startup against the actual 7,750-record gallery. Stage 6 application-service tests remain in Stage 6; its separate user approval has not been given.

- C++ imports offline gallery export and builds/loads the index once.
- Python starts and holds one persistent C++ process.
- Implement approved stdin/stdout framing; stderr diagnostics; ready handshake; sequential query request/response; failure detection.
- Send only 128-D query vector plus approved options, never ground-truth Person ID.
- Verify multiple sequential queries reuse the index.

**Exit:** Stage 5 IPC integration tests and AC-5-01..06 pass. Application-service integration tests belong to Stage 6. User approval is required before Stage 6 begins.

## Stage 6 — Python application service

**Goal:** Separate orchestration from HTTP concerns.

**Entry and task method:** The user approved the bounded Stage 6 agentic sequence as D-101. Project-grounded subagents review unsettled technical choices; each task is tested, documented, committed and pushed before the next. Stage 7 retains its own user gate.

**Task 1 outcome:** D-102 adds a verified artifact-backed `GalleryCatalog` that resolves accepted gallery Face IDs to current, contained local files and relative image references. CAT-01..06 use synthetic fixtures for accepted order, rejected/unknown IDs, missing files, symlink escape, invalid roots and tampered/unsafe audits. Query embedding, result assembly, confidence and fallback remain separate Stage 6 tasks.

**Task 2 outcome:** D-104 adds pure `RawResult` to photo-reference mapping. MAP-01..05 verify ranked order and scores, complete groups larger than ranked results, exact/empty results, worker error rejection and transactional failure on unknown/missing/escaping photos. No path, Person ID, inference, confidence or fallback enters the mapped value.

**Task 3 outcome:** D-105 adds internal trusted-path query orchestration for nonempty galleries. SVCPATH-01..07 cover one fresh embedding and vector-only worker request, input bounds, repeated calls on one worker, typed failures, gallery identity checks and a live C++ worker fixture. Upload bytes, public empty-gallery handling, confidence and exact fallback remain separate Stage 6 tasks.

**Task 4 outcome:** D-106 adds an internal JPEG/PNG byte adapter with 10 MiB preflight, explicit local temp-root configuration, unique closed-before-inference files and unconditional cleanup. UPLOAD-01..06 cover boundary, invalid-input, staging/error and concurrent-path behavior. Public `UNVERIFIED`/empty-gallery/fallback response policy remains later Stage 6 work.

**Task 5 outcome:** D-107 adds pure unlabeled service response projection with the approved message, unconfirmed ranked candidates, complete separately marked predicted group, availability reason and C++ diagnostics. SVCRESP-01..05 test status/message, group, no-hit/missing-tau, direct/fallback mode metadata, invalid combinations and absence of paths/Person IDs/probabilities. Runtime exact fallback and empty-gallery orchestration remain next; identity-calibrated confidence remains blocked without labels.

**Task 6 outcome:** D-108 adds the public label-independent byte-search method. A nonempty gallery uses one fresh query embedding; only a normal LSH result with zero candidates triggers a separately marked EXACT request on that same vector and worker. A truly empty gallery returns `UNVERIFIED`/`EMPTY_GALLERY` without inference or IPC. NORMAL-01..07 cover direct LSH/EXACT, fallback, typed failures, empty-gallery validation and the unchanged raw benchmark path. Numeric `CONFIDENT`/`REJECTED` calibration remains blocked without verified identity labels; the Stage 6 gate review follows.

**Gate status:** The approved label-independent Stage 6 path **PASS** on focused service tests and the full Python suite (127 passed, 6 opt-in real-asset tests skipped); SVCPATH-06 exercises a synthetic gallery through the live C++ worker. AC-6-01..04 pass. AC-6-05 passes for explicit `UNVERIFIED`/unconfirmed closest candidates and no identified group, while its numeric identity-confidence portion remains **BLOCKED** without verified in-gallery/out-of-gallery labels. No Stage 7 work is authorized by this review; user approval of its gate is required.

- Provide service operations to freshly embed each normal query image, call C++, and map returned Face IDs/group IDs to local image references. Establish the approved rejection criterion using validation data before applying it at the approved layer; rejection keeps ranked closest gallery candidates and marks them unconfirmed.
- Keep service independently testable without FastAPI.
- No LSH/cosine/heap/exact logic in Python.

**Exit:** Service tests pass with C++ test process; user approves Stage 7.

## Stage 7 — local FastAPI and Swagger UI

**Goal:** Provide the selected minimal browser interaction.

**Entry and task method:** D-109 approved the Stage 6 gate and Stage 7 planning. D-110 subsequently authorized the complete Stage 7 sequence one bounded, tested, documented, committed and pushed task at a time without pausing for routine approvals. New dependencies, scope or architecture still require explicit approval. Stage 8 retains a separate gate.

**Task 1 outcome:** D-111 pins the minimal Python 3.13 API runtime dependencies in `requirements-api.txt`. An initial FastAPI 0.168.4 install exposed an OpenTelemetry API/SDK conflict; the user approved FastAPI 0.140.2 and removal of only the newly installed conflicting API copy. The final FastAPI/Uvicorn/multipart import, OpenAPI and real multipart request smoke, `pip check` and existing Python suite pass. No API source route has been implemented yet.

**Task 2 outcome:** The FastAPI app factory now exposes `GET /health` and generated `/docs`/OpenAPI. It delegates readiness to `SearchService.health()` and reports only Python readiness, worker/catalog agreement and accepted gallery count. API-01's three synthetic cases pass; search, photo and launch tasks follow separately.

**Task 3 outcome:** `POST /search` now accepts the D-053 multipart JPEG/PNG, mode and r fields; it reads at most 10 MiB plus one byte before service inference and delegates to `search_unverified_image_bytes`. Swagger exposes the typed success/error schemas. API-02/03/08 synthetic tests cover defaults, explicit values, bad input, typed failures, exact D-052 wording and a complete 61-photo unverified group with r=1. Photo serving and loopback launch remain separate tasks.

**Task 4 outcome:** `python.run_api` now requires the frozen run directory, gallery image root, worker, both model paths, query temp directory, K/L/seed and port. It accepts optional tau and D-040 timeout overrides, starts the one persistent worker, binds Uvicorn only to `127.0.0.1`, and closes the worker on normal exit or server failure. API-04/06 mocked startup tests pass. `docs/RUN_LOCAL_API.md` records a repeatable local command; live loopback verification remains in the final integration task.

**Task 5 outcome:** An opt-in `tests/test_api_real.py` exercises a live loopback Uvicorn server against the frozen accepted gallery, official dlib models, one accepted validation image and persistent C++ worker. It verifies the bound socket, `/health`, `/docs`, a real multipart `/search` response and live worker reuse. E2E-01 passes for the unlabeled `UNVERIFIED` path; photo route and identity-dependent confident/rejected claims remain separate.

**Task 6 outcome:** `tests/test_api_group_live.py` runs a deterministic synthetic multipart query through FastAPI, the service and a real C++ worker with explicit tau=1.0. The returned `candidate_group_unverified` contains both accepted gallery Face IDs and photo URLs even when r=1; `identified_group` remains absent. E2E-02 passes for predicted/unverified component transport, not same-person truth.

**Task 7 outcome:** Under the user's explicit review-agent delegation, D-112 fixes the photo-error mapping. `GET /photos/{face_id}` delegates to the service/catalog, serves only a resolved known gallery file, and returns stable path-free 404/500 errors for unknown, absent, unsafe or unresolved photos. API-07 and CAT-07 synthetic tests pass; the real loopback test opens a returned candidate's photo URL and verifies the exact catalog image bytes. The complete default Python suite and opt-in live API test pass. The Stage 7 gate review follows separately.

**Task 8 outcome:** D-113 pins the official Swagger UI 5.36.0 JS/CSS and license notices with verified release integrity and file hashes. `/docs` now serves only local `/docs-assets` JS/CSS and a `data:` favicon; CDN-backed default docs/ReDoc are disabled. API-05 synthetic checks, the default suite, the opt-in real API test and a one-off Chrome file-picker/Execute/photo smoke with external requests blocked pass. The Stage 7 gate review follows separately; identity-dependent claims remain blocked without valid labels.

**Gate status:** Stage 7 **PASS for the approved label-independent API and D-114 visual path** under `docs/STAGE7_GATE.md`. AC-7-01..04/06/08 pass. AC-7-05 passes for synthetic response serialization only; real confident identification remains **BLOCKED** without verified labels and a calibrated criterion. AC-7-07 passes for exact `UNVERIFIED` wording and unconfirmed ranked candidates; validated out-of-gallery rejection remains **BLOCKED** for the same reason. The default suite passed 149/156 with 7 opt-in skips; the separately enabled real API test, Swagger browser upload and visual-page browser upload with blocked external requests passed. Stage 8 requires explicit user gate approval and has not begun.

**User-approved follow-on Task 9 (D-114):** After seeing the JSON-only interface, the user explicitly requested direct visual display of matching photos. A minimal local page at `/` now uploads through the unchanged `/search`, renders ranked photo cards from `/photos/{face_id}`, and shows a predicted group only with an unverified heading. `/docs` remains available. API-09 synthetic route/asset tests and E2E-06 real browser upload/image rendering passed with external requests blocked. This amends the Stage 7 label-independent gate with AC-7-08; no Stage 8 work has begun.

- Add approved health/search routes over the Python application service.
- Enable interactive Swagger docs at `/docs`.
- Bind local server to `127.0.0.1`; no cloud or external exposure.
- Validate upload, JSON response, confident group-photo references, rejected-query wording/ranked candidate references and error handling.
- D-114 approves only the minimal local visual photo page; do not add React or a broader frontend without separate approval.

**Exit:** API tests and manual Swagger upload procedure pass; user approves Stage 8.

## Stage 8 — dataset-backed K/L evaluation and Union-Find group assessment

**Goal:** Produce the mandatory evidence, not merely a demo.

**Current override (D-123/D-124):** Final coverage is the user-approved six-row experiment: three paired K/L settings, seed 1, first 100 accepted queries per split, full gallery, 20 warm-ups and three repeats with preserved raw evidence. Historical 60-index task descriptions below do not require a new full sweep. The user approved completing Stage 8 then Stage 9 sequentially; review the Stage 8 report before Stage 9 and retain explicit identity/tau blockers.

**Entry and task method:** D-115 records the user's approval to enter Stage 8 after the Stage 7 label-independent gate. D-116 approved Task 1, the D-045/EVAL-29 optimized-build/full-gallery/K=16,L=16 preflight, which **passed** as recorded in `docs/STAGE8_PREFLIGHT.md`. D-117 then authorized the remaining Stage 8 routine tasks sequentially without returning for each approval. Keep each task bounded, tested, documented, committed and pushed; unsettled decisions remain separate and the Stage 8 gate still requires approval before Stage 9.

**Task 2 outcome:** `evaluation/benchmark_grid.json` fixes D-042's K/L/seed/r values and D-044's split order in one configuration file. `evaluation/benchmark_plan.py` strictly validates that file and returns two exact-baseline steps followed by 60 distinct index steps in ascending K, L, seed order, each serving validation then final test before release. Synthetic tests pass; this is a schedule only, with no index build, query, timing, metric or Stage 8 acceptance claim yet.

**Task 3 outcome:** `evaluation/neighbour_metrics.py` computes D-042 Candidate Recall@5, Final Neighbour Recall@5 and Top-1 neighbour overlap from complete Face ID evidence. It rejects incomplete candidate census, duplicate/unknown Face IDs and impossible result counts. Hand-checkable synthetic EVAL-02 tests pass; no dataset metric has been calculated.

**Task 4 outcome:** `evaluation/candidate_census.py` performs D-118's one extra untimed raw LSH request at `r=reported_candidate_count`, verifies the full unique Face ID set and stable Top-5 against the raw `r=5` result, and retains census `algorithm_ns` separately. Synthetic failure tests and one full-gallery/K=16,L=16 saved-vector check pass. This does not run the 60-setting benchmark or produce recall claims.

**Task 5 outcome:** `evaluation/timing_aggregation.py` derives the D-043/D-044 three-repeat per-query medians, split median, nearest-rank p95 and exact/LSH median speedup from raw C++ nanoseconds, returning unavailable speedup for a zero LSH denominator. Hand-calculated EVAL-10/EVAL-25 fixtures pass; no dataset latency is claimed.

**Task 6 outcome:** C++ `SearchResult.algorithm_ns` now measures inside `search_lsh` from candidate collection through Max Heap pops and inside `search_exact` from after query prevalidation through Max Heap pops. Executor group resolution and response serialization occur after the measured interval. Focused and full optimized C++ tests plus one full-gallery LSH/EXACT worker smoke pass. No benchmark latency claim is made yet.

**Task 7 outcome:** A ready C++ `LshIndex` now retains its own D-043 `build_nanoseconds` measurement from just before hyperplane generation through the ready replacement index. Gallery validation/import and failed builds are outside a published measurement. Tests cover successful builds, failed-rebuild preservation and move ownership. Benchmark orchestration and D-044 storage accounting remain separate tasks; no dataset build-time result is claimed.

**Task 8 outcome:** The custom `HashTable` and ready `LshIndex` now expose checked D-044 accounted storage components: hyperplane capacity, table objects, slot arrays, nodes, packed key buffers and bucket index buffers. Small fixtures check exact capacity bytes and summed totals; gallery and peak query scratch remain separate pending measurements. No dataset storage result is claimed.

**Task 9 outcome:** `accounted_gallery_storage()` now reports the accepted gallery's custom record-array capacity, separating inline embedding slots from remaining record metadata, plus the logical Face ID character count. Opaque `std::string` heap allocations remain excluded. Empty, reserved, populated and cleared synthetic fixtures pass; query scratch and dataset capture remain pending.

**Task 10 outcome:** Successful raw LSH and exact C++ searches now retain `scratch_capacity_bytes` separately from index/gallery storage. LSH counts reusable collector stamps plus candidate, score and heap buffers; exact counts score and heap buffers. These buffers remain live together through ranking, so their final capacities are the largest simultaneous stable capacities for that search. Transient reallocations, allocator overhead and returned ranked output are excluded. Synthetic tests pass; the worker protocol remains unchanged and dataset capture is pending.

**Task 11 outcome:** `evaluation/validation_frontier.py` requires all 60 approved seed-level validation summaries and computes each K/L setting's three-seed mean Final Neighbour Recall@5 and median C++ search time. It marks nondominated settings while retaining every setting and its seed rows. Synthetic EVAL-28 fixtures cover dominance, exact ties, final-test rejection and incomplete/invalid grids. No dataset frontier is claimed.

**Task 12 outcome:** Under D-120, the existing C++ worker accepts optional `--evaluation-output <new local file>` for benchmark use. It writes an ASCII/LF versioned index/build/gallery capacity row before READY and one request-ID/mode/query-scratch row for each successful SEARCH before its unchanged stdout result. Existing files are refused rather than overwritten; without the option normal worker output is unchanged. Focused serializer, live worker and full regression tests pass. D-121 fixes K=4/L=1/seed=1 startup for exact baselines only. The Python sidecar reader and 60-run orchestration remain pending.

**Task 13 outcome:** `evaluation/measurement_file.py` strictly parses D-120's versioned ASCII/LF file and requires exact worker startup K/L/seed/gallery count, reconciled index/gallery capacity totals, and exactly the successful request ID/mode sequence in order. Malformed, missing, extra, duplicate, noncanonical and overflow fields fail. Synthetic and optimized full-gallery one-index sidecar joins pass. The 60-run orchestrator remains pending.

**Task 14 outcome:** Python `WorkerClient` now accepts an optional new `evaluation_output` path for D-120 benchmark sessions, passes it as one explicit worker argument, and refuses an existing or invalid path before spawn. The ordinary application client remains unchanged when the option is absent. A live synthetic client SEARCH produces a strictly joined sidecar; the full Python regression passes. The benchmark runner and raw record writer remain pending.

**Task 15 outcome:** Under D-122, `evaluation/benchmark_records.py` strictly validates/writes canonical raw observation and untimed census CSVs plus manifests, while `evaluation/benchmark_runner.py` executes the approved 62-step plan through an injected client, allocates fresh sidecars, applies warm-up/three-repeat/census rules, reuses exact baselines, joins sidecars and aborts without retry on failure. Synthetic 62-step, failure/tamper and raw-recomputation tests pass; no dataset benchmark has been run.

**Task 16 pre-run hardening outcome (2026-12-24):** Runner/records now append/rollback per-step raw rows, hash in chunks, and stream census parsing (`iter_census`) with an incremental SHA-256 check; `WorkerClient` uses batched stdout reads and response-protocol gallery-map caching. The real sweep `stage8_celeba_60index_9a0498d` was started and interrupted for time after exact baselines plus four completed LSH indexes (partial raw preserved; no completed manifest). `tests/bin/sfr_worker_eval_preflight.exe` was rebuilt; optimized C++ suite passed; full Python suite passed **222 tests, 8 opt-in skipped**. A local 100-query/split seed-1 demo sample (`results/demo_sample/`) shows start/mid/boundary tradeoffs but is not a Stage 8 result. Audit/summary/chart/report modules and synthetic tests are implemented but the full real run, final artifact audit, final summaries/charts/report and Stage 8 gate remain pending.

- Use precomputed held-out query embeddings and identical gallery/query vectors for each LSH configuration and exact baseline.
- Run every approved K/L combination and seed/repeat.
- Capture label-independent neighbour recall, query latency, speedup, candidate/comparison counts, build time and memory where measurable. Person accuracy and rejection/false-identification assessment require verified in-gallery/out-of-gallery truth; keep those tasks blocked without it.
- Generate raw observations, summary tables, recall-vs-time/speedup and K/L plots, plus interpretation.
- Evaluate Union-Find photo groups against independent Person ID labels using approved metrics where verified labels exist; otherwise report the blocked criterion and seek a decision.
- Keep algorithm timing separate from model/API/IPC overhead.

**Exit:** Evaluation can be regenerated from recorded manifest/commands; all result artifacts audited; user approves Stage 9.

## Stage 9 — end-to-end regression and final delivery

**Final outcome (2026-12-24):** `STAGE9_GATE.md` records passed approved retrieval/delivery checks, real Chrome Swagger/visual uploads, runtime persistence, report/demo/complexity/traceability and the preserved historical quarantine-path test failure. Identity/tau-dependent outcomes remain blocked. No further implementation task remains within the approved Stage 8/9 scope; final user acceptance is pending.

**Current entry (D-124):** The D-123 reduced Stage 8 gate is documented in `STAGE8_GATE.md`, with retrieval criteria passed and identity/tau criteria explicitly blocked. The user approved completing Stage 9 in sequence; no routine entry approval is pending. Regression, real upload/browser checks and final documentation are the remaining work.

**Goal:** Validate the local user journey and prepare final course deliverables.

- Rebuild from clean instructions.
- Upload query image through Swagger; verify embedding, IPC, C++ search, group lookup and response.
- Run complete regression, NFR and slide-traceability reviews.
- Verify complexity explanations against actual implementation.
- Finalize results, known limitations, references, AI declaration and demo/report.

**Exit:** All criteria pass with evidence; user accepts completion.
