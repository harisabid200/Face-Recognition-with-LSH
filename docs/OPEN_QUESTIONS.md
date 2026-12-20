# Open Questions — Resolve at the Relevant Stage

**Rule:** Ask only questions that block the current stage. Do not dump every future question at once. All unresolved choices require explicit confirmation.

## Git setup (resolved branch choice)

The user supplied `https://github.com/harisabid200/Face-Recognition-with-LSH` and requested initialization plus a push after each completed task. `git ls-remote --symref ... HEAD` returned no refs. The user requested standard practice, so `main` is selected and recorded as D-025. No force-push or data/model asset upload is authorized.

## Stage 0 findings and decision register (2026-12-17)

The extracted dataset is at `C:\Users\DELL\Downloads\archive`. It contains 202,599 images and the four reported CSVs; no filename-to-Person-ID mapping exists among its extracted files. The original ZIP was not inspected. D-037 selected a label-independent 10,000-image slice. Python 3.13.0, MinGW.org g++ 6.3.0 and `mingw32-make` are available; the C++14 toolchain smoke build exists under D-028. The user approved the full `docs/STAGE1_CLOSURE_PROPOSAL.md` contract as D-051..D-053. Numbered questions below now distinguish approved label-independent rules from later implementation and identity-label blockers.

**Current gate (2026-12-20):** Stage 3 PASS under D-059; Stage 4's label-independent path completed D-084/PY-14, while AC-4-04's Person ID portion and AC-4-09 remain BLOCKED without valid labels. The user approved Stage 5's label-independent agentic sequence as D-085. D-086 Task 1's persistent C++ startup/READY/QUIT path passed 8/8 focused tests and the full Python suite passed 56/56 with real assets enabled. SEARCH, optional tau component startup and the Python client remain separate Stage 5 tasks. Stage 6 retains its own user gate; no identity confidence or benchmark claim is unblocked.

**Stage 5 Task 1 startup choice resolved:** D-086 fixes strict explicit `--gallery`, `--k`, `--l`, `--seed` CLI parsing, binary D-038 import, index-before-READY and persistent QUIT/BYE. The worker loaded the real 7,750-record gallery in the startup test. Optional `--tau` is rejected until a separate transactional grouping startup task; SEARCH and Python subprocess lifecycle remain open. Agents reviewed technical choices and implementation defects; they did not authorize a scope change. No new dependency or C++ facility was introduced.

**Stage 4 Task 1 resolved:** The frozen label-independent manifest is reproducible and image-disjoint on the supplied extract. Its entries contain split, opaque Face ID, namespace, source key and relative image reference, with no Person ID. No persistent manifest serialization, image decode or embedding inference has occurred. The exact local manifest file schema and output location can be fixed in a later bounded Stage 4 task before persistent file output; model installation/download still needs its own approval under the dependency rule.

**Stage 4 Task 2 resolved:** D-073's standard-library exporter and test-only C++ importer round trip passed on synthetic embeddings. Accepted rows use D-038 ASCII/LF and `.17g` with actual accepted count; every selected gallery image is accounted for as an embedding or recorded rejection. The in-memory exporter does not yet write a local gallery file or produce real embeddings. D-077..D-079 later closed the approved setup prerequisites; real inference remains open. No identity-dependent validation is unblocked.

**Stage 4 Task 3 preflight:** D-074 and `STAGE4_MODEL_PREFLIGHT.md` record official `dlib` 20.0.1 source provenance and SHA-256, the official two model file sources and Python 3.13 x64. PY-09A's read-only inventory passed. The user later gave root-rule-5 setup approval; D-077 installed/verified CMake/MSVC/SDK, D-078 built/verified official dlib, and D-079 downloaded/hashed both official weights. PY-09 provenance/availability is now PASS; actual image-output tests remain open. No third-party wheel or model switch is approved.

**Stage 4 Task 4 resolved:** D-075's shared `validate_embedding` enforces exactly 128 finite binary64 values, preserves finite signed-zero/subnormal/maximum values, and reports `INVALID_EMBEDDING` for dimension/type/numeric failures. The gallery exporter reuses it; PY-05's synthetic boundary tests pass. Real descriptor output, identical gallery/query inference and model provenance checks remain blocked until approved setup.

**Stage 4 Task 5 resolved at synthetic control-flow level:** D-076's path-based dlib adapter applies one shared detect → landmark → align → embed method for gallery/query images and maps D-035 rejection reasons without a partial vector. The official API documents `compute_face_descriptor(chip,0)` after `get_face_chip(size=150,padding=0.25)`; fake-dlib tests pass. Actual dlib 20.0.1 output and image-byte upload decoding remain open. No model or alternate package was installed.

**Stage 4 Task 6 toolchain prerequisite resolved:** The user explicitly approved setup. D-077 used the signed official VS 2022 bootstrapper and explicit x64 MSVC/CMake/SDK component IDs; installation returned 0, all components were detected by `vswhere`, and an x64 C++17 smoke compile/run passed. Provenance and disk readings are in `STAGE4_MODEL_PREFLIGHT.md`. D-078/D-079 subsequently completed the official dlib source and weight setup. Actual inference and any image-byte handling remain separate bounded tasks. No verified Person ID source has appeared.

**Stage 4 Task 7 source-build prerequisite resolved:** D-078 verified the sole official PyPI dlib 20.0.1 archive hash, built it offline against the approved MSVC/CMake tools in ignored `.venv`, and checked version, required API names and AMD64 extension. No extra Python package was downloaded by pip. D-079 later downloaded/hashed both official weights. Actual 128-D inference remains open; no third-party wheel was substituted.

**Stage 4 Task 8 weight prerequisite resolved:** D-079 pinned the official dlib-models commit, downloaded only the approved five-point and ResNet archives, extracted them with standard-library bz2, recorded all four actual hashes and loaded both constructors. Exact provenance is in `STAGE4_MODEL_PREFLIGHT.md`. No image was embedded, and no Person ID was inferred.

**Stage 4 Task 9 real small-sample inference resolved:** D-080 verified one accepted, repeatable 128-finite descriptor from the first frozen image in each of gallery, validation and final-test, using one shared adapter, plus typed corrupt-image rejection. Exact references/hashes and the first-10 smoke bound are in `STAGE4_REAL_INFERENCE.md`. Full gallery/held-out query processing and persistence remain open; no identity truth or benchmark measurement was inferred.

**Stage 4 Task 10 in-memory accounting resolved:** D-081's `embed_entries` preflights one split, preserves every accepted or approved typed rejected Face ID and source image reference, and aborts on unsafe/duplicate/unknown failures. Synthetic PY-11 and full-suite tests passed. D-038 fixed only the gallery CSV; D-082 subsequently resolved query-vector and audit persistence, and D-084 completed the full 10,000-image generation. No Person ID is required for these label-independent outputs.

**Stage 4 Task 11 persistence resolved:** D-082 records `SFRQUERY,1,128,<split>,<count>` validation/test files, D-038 gallery bytes, version-1 label-free audit with source/model/file hashes and one selected-image outcome, and staging/readback before immutable publication. Synthetic PY-12 tests pass, including C++ gallery import and tamper/failure cases. D-084 subsequently published the actual complete 8,000/1,000/1,000 local run. Identity-dependent work still requires verified labels.

**Stage 4 Task 12 resume policy resolved:** D-083's 100-image sequential runner validates model/slice/image-content hashes and ordered complete outcomes in every saved chunk before resuming, and publishes only after all splits have accepted vectors. Synthetic PY-13 interruption, resume and tamper tests passed. D-084's Task 13 then completed the full execution, real gallery CSV import check and actual exclusion counts. No Person IDs were required for these label-independent tasks.

**Stage 4 Task 13 data generation resolved:** D-084's approved CLI verified the official dlib/model assets, validated and resumed the first 17 saved chunks, processed all selected images exactly once and published the run `celeba_d037_dlib2001_v1`. PY-14's real manifest readback and production C++14 gallery importer check passed. Actual split/reason counts, file hashes and elapsed-time limitations are in `STAGE4_DATA_RUN.md`. The local CSVs persist for later import without repeating image inference. The unresolved identity mapping still blocks Person ID validation, known/unknown partitions, calibrated rejection and verified group quality; Stage 5 has its own approval gate.

**Task 2 resolved:** D-059 authorized Stage 3 implementation and delegated technical choices to a project-grounded subagent. The subagent resolved D-038 importer choices as D-060. The transactional CSV importer passed IMP-01..09; the Python-exporter round trip and worker readiness remain later-stage tests. D-061's subagent review resolved L-table ownership via a custom index class owning `new HashTable[L]`/`delete[]`; no move-only Dynamic Array extension is needed for that design.

**Task 3 resolved:** D-061's subagent review also fixed table-major copyable hyperplane storage and the signature primitive interface. LSH-01..05/09..11 pass on synthetic fixtures. The next bounded Stage 3 task is index construction and exact-bucket lookup; it must verify LSH-06/07 and the index-build part of LSH-10 before moving to candidate merging.

**Task 4 resolved:** D-062's subagent review fixed transactional L-table ownership and raw exact-bucket lookup. LSH-06/07/10, CAND-01/04 and INDEX-01..04 pass on synthetic fixtures. Candidate merging/deduplication was completed in Task 5; full direct cosine-norm preflight remains with the later shared D-051 scorer task. No Person ID is needed for these label-independent primitives.

**Task 5 resolved:** D-063's subagent review selected reusable custom epoch stamps for candidate deduplication. CAND-02/03/05/06 and COL-01..04 pass on synthetic fixtures, including corrupt bucket indices, epoch wrap and allocation failure. Shared D-051 cosine scoring and preflight followed in Task 6.

**Task 6 resolved:** D-064's subagent review selected one direct binary64 cosine and a reusable norm validator. COS-01..04/06..07 and INDEX-05 pass, including numerical failure, clamp and failed-rebuild preservation. COS-05 cross-path use awaits exact and grouping implementation. Raw ranked LSH search followed in Task 7.

**Task 7 resolved:** D-065's subagent review selected transactional raw LSH ranking using candidate collector, shared cosine and custom Max Heap. QUERY-01/02/06..08 and RANK-01..03 pass, including ties, r bounds, empty raw results, counters and allocation failure. Exact all-gallery search followed in Task 8; no Person IDs were needed.

**Task 8 resolved:** D-066's subagent review selected exact all-gallery scoring and custom-heap ranking with n comparisons, K=L=0 and unused internal seed=0. QUERY-03..05 and EXACT-01/02 pass, including a raw LSH recall-loss fixture and allocation failure. D-046 pair generation followed in Task 9.

**Task 9 resolved:** D-067's subagent review selected a checked custom packed triangular bitmap for co-bucket pair deduplication. CLUST-09/10/11-pairs and PAIR-01..03 pass, including index-change rebuild, corrupt bucket and allocation-failure preservation. D-047/D-048 cosine-threshold Union-Find construction followed in Task 10.

**Task 10 resolved:** D-068's subagent review selected a transactional predicted-component owner keyed by caller-supplied accepted-gallery manifest identifier, n/K/L/seed/tau. CLUST-12..15/17/18/20-component and COMP-01 pass, including threshold equality, transitive chain, redundant edges, unlabeled histogram, missing/invalid tau, index-change rebuild and allocation-failure preservation. D-050 raw top-hit group member resolution followed in Task 11. Worker `READY` on requested-build failure belongs to Stage 5 integration.

**Task 11 resolved:** D-069's subagent review selected transactional top-hit component Face ID output for raw LSH and exact results, with AVAILABLE/NO_HIT/MISSING_TAU statuses and strict stale/corrupt error handling. GROUP-01/02/07/08 and RESOLVE-01/02 pass on synthetic fixtures. The earlier Task 10 cycle test ID was corrected from duplicate GROUP-01 to COMP-01. The next bounded Stage 3 task is the standalone engine gate review; worker readiness, Python confidence and photo URL mapping remain in their predefined later stages.

**Task 12 resolved:** D-070's gate-review subagent selected one full-path synthetic C++ fixture before AC-3-01 could pass. ENGINE-01 passed from D-038 CSV import through the production index, raw LSH/exact search, explicit-tau components and raw group Face IDs. COS-05 was checked with independent expected scores 1 and -1. AC-3-01..08 subsequently passed; no Python, worker, dataset benchmark or label-dependent metric was run.

| Questions | Stage and why choice matters | Options / recommendation (not approved) |
|---|---|---|
| 1, 25, 54 — Person ID source and permitted unlabeled work | **Partly resolved by D-026/D-027:** user has no labels now; dataset-independent label-free search path is approved. D-055 authorizes autonomous Stage 2 structures; identity-dependent Stage 4/6/8 work remains blocked. | Future annotation source, provenance, slice coverage and identity-aware split are open. No alternative dataset source or labels were selected. |
| 2, 23, 24 — slice and split | **Label-independent slice resolved by D-037:** 8,000 gallery, 1,000 validation and 1,000 final-test image paths selected deterministically from the existing partition CSV. | Identity-aware known/unknown partitioning still requires verified Person IDs and a separately versioned manifest; partition values alone are not identity truth. |
| 3–7 — C++ standard, build system, layout, STL/C API boundary | **Resolved for initial builds by D-028/D-029:** C++14, installed MinGW.org g++/`mingw32-make`, preserved layout and narrow facility allowlist. | The `mingw32` target's suitability for final dataset-scale work remains open; reassess before that workload. Unlisted C++/C APIs require a new explicit decision if needed. |
| 10–13 — Dynamic Array, Hash Table, Heap, Union-Find APIs | **Current APIs resolved by D-030/D-031/D-032/D-034/D-054 and Stage 2 PASS:** all four custom structures passed independent tests and the gate. D-057 clarifies that the array must support every operation and type actually needed by this project. | No concrete extra sequence operation is presently required by the specified engine uses. Stage 3 must decide how it owns L move-only `HashTable` objects; direct `DynamicArray<HashTable>` storage would require move-only append/growth support beyond D-030. Specify and test that extension if selected. Label-independent grouping rules are D-046..D-053; grouping logic belongs to Stage 3. |
| 14–16 — ranking, empty candidates and cosine edge cases | **Resolved for Stage 1 by D-032/D-050..D-053:** face ranking, raw top-hit group, API r default/limit, service exact fallback and shared cosine numeric policy approved. | Executable validation awaits later stages; no identity confidence threshold can be calibrated without labels. |
| 17–22 — embedding model, detection, dependencies, image errors and image refs | **Questions 17–22 resolved at specification level by D-035/D-036/D-038/D-053:** dlib model/pipeline, image errors and manifest-contained local photo route specified. | Actual dlib build/output and safe path implementation await later stages; no dependency/model download occurred. |
| 26–30 — gallery format and persistent pipe protocol | **Partly implemented under D-086:** offline CSV, counted runtime lines, serialized requests, readiness/failure and explicit gallery/K/L/seed startup configuration specified by D-038..D-040/D-053. Exact CLI flags and the C++ READY/QUIT startup path now pass IPC-01/08/11/12. | SEARCH parsing/result framing, optional tau and Python process ownership remain Stage 5 tasks. |
| 31 — hyperplane distribution | **RESOLVED by D-041:** independent `N(0,I_128)` normals, approved generator/draw order and packed-bit mapping. | D-042 fixes the experiment grid and seeds; no measured suitability claim yet. |
| 32–41 — K/L grid, seeds, metrics, timing, memory and selection rule | **D-042..D-045 resolve the grid, seeds, query source, neighbour metrics, timing/repeats, storage, arithmetic, run order, validation Pareto rule and optimized-build preflight.** | A single runtime default still needs a later user-approved quality/speed preference; actual MinGW 32-bit full-gallery suitability remains unverified. Person ID accuracy and known/unknown metrics remain blocked without labels. |
| 42–48 — Union-Find pair, union, threshold, query-component and output rules | **Label-independent path resolved by D-046..D-053:** co-bucket/cosine/tau/static build, top-hit all-member output, requested-build failure, unverified display and component-size metrics. | Identity-aware tau calibration objective/split and truth assessment remain blocked until valid labels; false merges are transitive. |
| 8–9, 49–51 — API schema, image display and error/result limits | **Resolved at Stage 1 contract level by D-053:** local Swagger routes, multipart image/r, photo containment, complete groups and typed HTTP errors. | `python-multipart` exact compatible version/install await Stage 7; actual route/path tests await implementation. |
| 52–53 — rejection owner, threshold and no-candidate retrieval | **Label-independent path resolved by D-052:** Python service owns status, returns `UNVERIFIED` without labels and explicitly flags exact fallback for empty normal LSH results. | Numeric known/unknown confidence threshold and validation remain blocked until valid identity annotations and an approved identity-aware split. |
| 55 — label instruction conflict | **RESOLVED by D-021.** Person ID is required only for identity-dependent work; explicitly approved label-independent tasks may proceed at their existing stage gates. | Embedding skill and `python/AGENTS.md` aligned. This does not approve a specific task or waive blocked identity metrics. |

## Identity annotation blocker for label-dependent work

**Stage 1 Task 1 decision recorded (D-026/D-027):** the user currently has no identity labels and approved a dataset-independent 128-D search contract with or without optional labels. D-033 subsequently authorizes the remaining Stage 1 tasks one at a time; it does not approve Stage 2 implementation, select the image slice, change the dataset source, authorize model/dependency installation, or waive identity-dependent acceptance criteria.

1. **Current availability answered:** the extracted directory has no identity annotation and the user currently has no separate labels. A future valid mapping source, provenance and coverage remain open. The original ZIP was not inspected.
2. **Location and image slice answered by D-037:** extracted directory is `C:\Users\DELL\Downloads\archive`; deterministic 10,000-image membership and checksums are in `DATASET_VALIDATION.md`. Identity membership remains unknown without labels.

## Stage 1 — environment and specification

3. **Resolved by D-028 for initial builds:** Windows NT `10.0.26300.0` x64, Python 3.13.0, installed MinGW.org g++ 6.3.0 targeting `mingw32`, C++14. The final dataset-scale suitability of a 32-bit target remains unverified; reassess before that workload.
4. **Resolved by D-028:** `mingw32-make` with the root Makefile and `mingw32-make smoke` for initial C++ builds/tests. No third-party test framework was added.
5. **Resolved for this task:** existing `templates/`, `cpp/`, `python/`, `tests/`, `evaluation/` layout preserved; only the approved root Makefile, ignored smoke executable and smoke source were added.
6. **Resolved by D-029:** only the listed standard-library facilities are approved; STL containers/algorithms cannot substitute for custom structures. Unlisted facilities require separate approval.
7. **Resolved by D-029 for current work:** C file/memory APIs (`FILE*`, `malloc/free`, `memcpy`, etc.) are unapproved and must not be used without a later explicit decision.
8. **RESOLVED by D-053:** local `GET /health`, `POST /search`, `GET /photos/{face_id}` and `/docs`; multipart JPEG/PNG with LSH/EXACT and r default 5/max 50, typed `{code,message}` errors and readiness fields. Exact `python-multipart` version/install await Stage 7.
9. **RESOLVED by D-053:** Swagger JSON with safe manifest-backed local photo URLs and complete group member lists is sufficient; no HTML thumbnail grid is approved.

## C++ custom structures and engine — Stage 2/3

10. **RESOLVED by D-030 and Stage 2 Task 1:** generic copy-constructible `DynamicArray<T>` with owned raw storage, 1-then-doubling growth, exact `reserve`, append/read/clear, null invalid `get`, deep copy and ownership move. DA-01..08 pass in the dedicated C++14 test target.
11. **RESOLVED by D-031/D-054 and Stage 2 Task 2:** separate chaining, owned packed signature key with transactional `assign`, custom Dynamic Array bucket of record indices, 8-slot initial table and 75% distinct-key growth/rehash. HASH-01..06 and LSH-08 pass in dedicated C++14 fixtures. D-041/D-042 govern later LSH bit order/grid, not this structure.
12. **RESOLVED by D-032/D-053 and Stage 2 Task 3:** all scored face candidates, bottom-up heapify, score-descending/index-ascending exact-tie comparator and `min(r,c)` extraction; D-053 sets API r default 5/max 50. HEAP-01..07 pass in the custom C++14 Max Heap test target.
13. **RESOLVED by D-034 and Stage 2 Task 4:** custom parent/root-size arrays, path compression and union-by-size; smaller root index wins equal-size ties. UF-01..12 pass in the C++14 primitive target. D-046..D-053 resolve the label-independent grouping rules for later stages; identity-aware calibration remains open under question 44.
14. **RESOLVED by D-032/D-050/D-052:** LSH and exact use the same face-level score/index ranking; both raw modes select the top-ranked gallery Face ID's complete component. D-052 controls application display/rejection on the label-independent path.
15. **RESOLVED by D-052:** normal application LSH-empty/nonempty-gallery results trigger a separate EXACT request flagged `EXACT_FALLBACK`; raw LSH benchmark metrics remain unchanged. Truly empty gallery yields explicit no-candidates reason.
16. **RESOLVED by D-051:** shared double-precision 128-D cosine; reject zero norm/non-finite intermediates and clamp only overshoot within `1e-12` of ±1.

## Python image pipeline — before model/dependency installation

17. **RESOLVED by D-035:** official `dlib_face_recognition_resnet_model_v1.dat` pretrained 128-D model. Exact downloaded file checksum must be recorded before inference; no weights downloaded in Stage 1.
18. **RESOLVED by D-035:** dlib frontal detector, official five-point landmark predictor, RGB decode, 150×150 aligned chip with 0.25 padding, no random jitter, same for gallery and query.
19. **RESOLVED for source selection by D-036 and preflighted by D-074:** official `dlib` 20.0.1 source distribution; no third-party binary wheel selected. The missing Windows x64 CMake/MSVC prerequisites and official source hash are in `STAGE4_MODEL_PREFLIGHT.md`. Root rule 5 requires separate approval before installing/downloading. No other Python imaging framework is approved.
20. **RESOLVED by D-035/D-053:** reject unreadable/corrupt, no-face, multi-face, landmark/model-failure and non-128/non-finite output with recorded reasons and typed API errors; no partial/fabricated vector.
21. **Specified, empirical check pending:** dlib's official model documents 128-D output; Stage 4 must run a real inference and enforce length/finite validation before accepted records.
22. **RESOLVED at contract level by D-038/D-053:** source image references stay in Python's Face ID manifest; `GET /photos/{face_id}` serves only known IDs whose resolved paths remain under the configured gallery root, with controlled missing-file errors. Actual path safety tests await Stage 7.

## Dataset split and ground truth — before Stage 3/benchmark

23. **RESOLVED for the label-independent benchmark by D-037:** exact deterministic 10,000-image slice and split checksums are documented; Stage 4 will generate the local manifest and decode/validate selected images.
24. **Image-disjoint split resolved by D-037:** 8,000 gallery, 1,000 validation and 1,000 final-test images from distinct source partitions. Known-person plus out-of-gallery identity policy remains blocked until valid labels are available; unknown-person support is still required.
25. Confirm official/approved Person ID label source and terms for deriving/storing embeddings.

## Data exchange and persistent IPC — before Stage 4 integration

26. **RESOLVED by D-038:** versioned offline ASCII CSV; actual file size, parse time and numeric round-trip await implementation and must be reported rather than assumed.
27. **RESOLVED by D-038:** exact header, 64-hex opaque Face IDs, 128 decimal values with 17 significant digits, stable row order and all-or-nothing import. Person IDs/image refs stay in separate Python metadata.
28. **RESOLVED by D-039:** versioned counted ASCII line protocol with 4,096-byte per-line cap, exact search/result/error grammar and request IDs. No direct binding or JSON parser.
29. **RESOLVED by D-039/D-040:** `READY` only after complete gallery/index initialization, `QUIT`/`BYE` for clean shutdown, typed errors, configurable 300s startup/60s search deadlines, no current-query retry and fresh worker before a later request after failure.
30. **RESOLVED by D-039:** one outstanding request per persistent worker; Python serializes access. No concurrent request queue in initial scope.

## LSH distribution and experiment — before Stage 3/6

31. **RESOLVED by D-041:** independent Gaussian normals, caller-supplied 64-bit seed, `std::mt19937_64` plus `std::normal_distribution<double>`, table/hyperplane/component draw order and hyperplane-j-to-packed-bit-j rule. D-042 fixes benchmark seeds under question 34.
32. **RESOLVED by D-042:** K={4,8,12,16}, L={1,2,4,8,16} for the frozen label-independent slice.
33. **RESOLVED by D-042:** all 20 K×L combinations for each seed; no selected-pair shortcut.
34. **RESOLVED by D-042:** independent benchmark seeds {1,2,3}, giving 60 indexed runs and visible seed variation.
35. **RESOLVED by D-042/D-043/D-044:** all successfully embedded images from each frozen 1,000-path validation/final-test selection, with actual counts/failures recorded; first 20 accepted queries warmed per split/mode/configuration; three timed full passes in manifest order; per-query median followed by split/seed median and nearest-rank p95.
36. **Label-independent metric r resolved by D-042:** r=5 for Candidate Recall@5 and final Top-5 overlap against exact; also Top-1 neighbour overlap. Empty-candidate/fallback semantics remain a separate engine decision.
37. Top-1 Person ID accuracy and identity Hit@r still require verified Person IDs and a separate identity-aware split; they remain blocked. Top-1 neighbour overlap is approved under D-042 and must not be called person accuracy.
38. **RESOLVED by D-043/D-044:** build time spans hyperplane generation through a ready index, excluding gallery import. Report accounted C++ index capacities by component, gallery embedding/ID storage and peak query scratch separately; this is not process RAM.
39. **RESOLVED by D-045 for the label-independent benchmark:** do not invent numeric performance pass targets before measurements; report all measured trade-offs honestly. Identity-dependent targets remain blocked without labels.
40. **RESOLVED by D-045 for reporting:** validation Pareto frontier over mean three-seed Final Neighbour Recall@5 and median of three seed-level C++ latency medians; no universal best. A later single runtime default needs a user-approved quality/speed preference and final-test assessment without retuning.
41. **Specification resolved by D-045; environment preflight pending:** final timing uses tested C++14 `-O2 -DNDEBUG` engine with full build/machine/data provenance. The approved MinGW 32-bit target must load the full accepted gallery and K=16/L=16 index; if it fails, ask before changing toolchains.

## Union-Find grouping semantics — before clustering logic

42. **RESOLVED by D-046:** enumerate unordered distinct gallery-index pairs from LSH bucket co-membership in one fixed index; canonicalize and deduplicate across buckets/tables with a custom structure. Person IDs never generate pairs. Rebuild components when K/L/seed changes; absent co-bucket pairs cannot merge through this source.
43. **RESOLVED by D-047/D-048:** score each unique co-bucket pair once with the same finite 128-D cosine as search; call `union` only for score `>=` explicitly supplied tau in unlabeled runs. Bucket collision alone is insufficient; identity-aware calibration remains open.
44. **Unlabeled path resolved by D-048:** require caller-supplied finite tau in `[-1,1]`, record it with gallery/K/L/seed, and mark components predicted/unverified; no default or inferred Person IDs. Missing tau leaves search available and grouping unavailable with an explicit reason. **Identity-aware path still open:** if labels arrive, calibrate only on an approved validation split, assess on held-out test, and approve the objective/metric separately.
45. **RESOLVED by D-049/D-051:** for a static accepted gallery, build complete components once after its LSH index when explicit tau exists; key by gallery manifest/K/L/seed/tau and rebuild from fresh singleton state on any change. No partial publish or incremental carryover. Missing tau skips grouping while search remains available; requested-build failure prevents `READY`.
46. **RESOLVED by D-050/D-052:** for both LSH and exact raw results, select the complete component of the top-ranked gallery Face ID; return all members once in frozen gallery order. Query vectors never join the gallery. No hit or missing tau gives zero members with an application availability reason; a corrupt component for a valid top hit is an error. D-052 governs service display.
47. **RESOLVED by D-051 at contract level:** unlabeled component count/singletons/largest/size distribution; with verified labels joined only after prediction, pairwise TP/FP/FN, precision/recall/F1 and mixed-identity components. Undefined denominators retain counts. Truth metrics remain blocked until labels exist.
48. **RESOLVED by D-050/D-052/D-053:** all component Face IDs once in frozen gallery order, complete Swagger JSON without silent truncation, safe photo URLs, `identified_group` only on validated confidence and separate `candidate_group_unverified` without labels.

## Final error/UX policies

49. **RESOLVED at contract level by D-051..D-053:** stable status/message and `{code,message}` HTTP errors with 400/413/415/422/503/504/500 mapping; requested grouping-build failure prevents `READY`; empty gallery or missing tau has explicit reason. Executable error tests await later stages.
50. **RESOLVED by D-053:** return raw cosine score and candidate/comparison/algorithm-nanosecond counters in clearly named JSON fields; never present cosine as probability.
51. **RESOLVED by D-053:** ranked result r defaults to 5 and is limited to 1..50 and accepted gallery count; return all approved group members without silent truncation. Verify practical Swagger behavior in Stage 7.
52. **Label-independent path resolved by D-052:** Python service owns confidence; without valid labels return `UNVERIFIED` and no identified group. Numeric known/unknown validation threshold still requires verified identity-aware in/out-gallery validation truth and held-out assessment.
53. **RESOLVED by D-052:** separate explicitly marked exact fallback supplies closest candidates for empty normal LSH results; raw LSH benchmark observations remain unchanged and no neighboring-bucket probing is added.
54. **Path answered by D-026/D-027/D-033/D-055:** a generic label-independent search path is approved. D-055 authorizes autonomous completion of Stage 2 one bounded structure at a time; later stages retain their normal gates. Known/unknown validation and false-identification evaluation remain blocked until verified labels exist.
55. **RESOLVED by D-021:** Person ID is required only for identity-dependent tasks; explicitly approved label-independent tasks may proceed. The embedding skill and `python/AGENTS.md` have been aligned. No implementation approval is implied.

Codex must not ask all of these at once. Ask only questions that block the current approved task or stage.
