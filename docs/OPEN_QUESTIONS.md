# Open Questions — Resolve at the Relevant Stage

**Rule:** Ask only questions that block the current stage. Do not dump every future question at once. All unresolved choices require explicit confirmation.

## Git setup (resolved branch choice)

The user supplied `https://github.com/harisabid200/Face-Recognition-with-LSH` and requested initialization plus a push after each completed task. `git ls-remote --symref ... HEAD` returned no refs. The user requested standard practice, so `main` is selected and recorded as D-025. No force-push or data/model asset upload is authorized.

## Stage 0 findings and decision register (2026-12-17)

The extracted dataset is at `C:\Users\DELL\Downloads\archive`. It contains 202,599 images and the four reported CSVs; no filename-to-Person-ID mapping exists among its extracted files. The original ZIP was not inspected. D-037 subsequently selected a label-independent 10,000-image slice. Python 3.13.0, MinGW.org g++ 6.3.0 and `mingw32-make` are available; the C++14 toolchain smoke build exists under D-028. The numbered questions below remain the detailed decision prompts; `docs/STAGE1_CLOSURE_PROPOSAL.md` consolidates the remaining Stage 1 recommendations for review. Its recommendations are proposals only until approved.

| Questions | Stage and why choice matters | Options / recommendation (not approved) |
|---|---|---|
| 1, 25, 54 — Person ID source and permitted unlabeled work | **Partly resolved by D-026/D-027:** user has no labels now; dataset-independent label-free search path is approved in principle. D-033 authorizes the remaining Stage 1 sequence; later implementation tasks retain their normal approvals. Identity-dependent Stage 4/6/8 work remains blocked. | Future annotation source, provenance, slice coverage and identity-aware split are open. No alternative dataset source or labels were selected. |
| 2, 23, 24 — slice and split | **Label-independent slice resolved by D-037:** 8,000 gallery, 1,000 validation and 1,000 final-test image paths selected deterministically from the existing partition CSV. | Identity-aware known/unknown partitioning still requires verified Person IDs and a separately versioned manifest; partition values alone are not identity truth. |
| 3–7 — C++ standard, build system, layout, STL/C API boundary | **Resolved for initial builds by D-028/D-029:** C++14, installed MinGW.org g++/`mingw32-make`, preserved layout and narrow facility allowlist. | The `mingw32` target's suitability for final dataset-scale work remains open; reassess before that workload. Unlisted C++/C APIs require a new explicit decision if needed. |
| 10–13 — Dynamic Array, Hash Table, Heap, Union-Find APIs | **Resolved by D-030/D-031/D-032/D-034:** all four custom-structure primitive contracts and future tests approved. | Pair generation, union trigger and grouping output are separate Stage 1 questions. No custom structure source has been implemented. |
| 14–16 — ranking, empty candidates and cosine edge cases | **Partly resolved by D-032:** face-level heap ranking and deterministic score/index tie rule approved. | Numeric r default/limit, grouping selection from ranked faces, empty-candidate retrieval and zero-norm/clamp policy remain open before their relevant tasks. |
| 17–22 — embedding model, detection, dependencies, image errors and image refs | **Questions 17–21 resolved at specification level by D-035/D-036:** official dlib source, frontal detector, five-point alignment and 128-D ResNet model selected; actual package build and model output await Stage 4. | Question 22 remains open: safe local image references. Windows x64 build prerequisites for official dlib are not installed/verified; no dependency/model download occurred. |
| 26–30 — gallery format and persistent pipe protocol | **Resolved by D-038/D-039/D-040:** offline CSV, counted-line runtime framing, serialized requests, readiness and 300s/60s worker failure/restart policy specified. | No importer or IPC has been implemented; startup command-line syntax and K/L config are later Stage 1 details. |
| 31 — hyperplane distribution | **RESOLVED by D-041:** independent `N(0,I_128)` normals, approved generator/draw order and packed-bit mapping. | D-042 fixes the experiment grid and seeds; no measured suitability claim yet. |
| 32–41 — K/L grid, seeds, metrics, timing, memory and selection rule | **D-042..D-045 resolve the grid, seeds, query source, neighbour metrics, timing/repeats, storage, arithmetic, run order, validation Pareto rule and optimized-build preflight.** | A single runtime default still needs a later user-approved quality/speed preference; actual MinGW 32-bit full-gallery suitability remains unverified. Person ID accuracy and known/unknown metrics remain blocked without labels. |
| 42–48 — Union-Find pair, union, threshold, query-component and output rules | **Questions 42–46 and raw member part of 48 resolved by D-046..D-050:** co-bucket/cosine/tau/static build, top-hit component and all members in gallery order; predicted groups are unverified. | Identity-aware calibration objective/metric, build-failure policy, application display/limits and truth metric remain open; false merges are transitive. |
| 8–9, 49–51 — API schema, image display and error/result limits | Stage 1 before Stage 6/7; affects service and Swagger contract. | JSON photo references in Swagger versus separately approved gallery UI; typed error/result-count policies. **Recommend:** keep initial Swagger JSON and define safe local references and explicit error shapes. |
| 52–53 — rejection owner, threshold and no-candidate retrieval | Stage 1 before Stage 3/6/8; prevents false identity claims and ensures candidates are still shown. | Criterion at C++ or service layer; exact fallback or another approved retrieval mechanism for empty LSH candidates. **Recommend:** validate threshold on known/unknown validation queries, keep final test untouched, and consider an explicitly reported exact fallback for runtime empty buckets without contaminating the LSH benchmark. |
| 55 — label instruction conflict | **RESOLVED by D-021.** Person ID is required only for identity-dependent work; explicitly approved label-independent tasks may proceed at their existing stage gates. | Embedding skill and `python/AGENTS.md` aligned. This does not approve a specific task or waive blocked identity metrics. |

## Identity annotation blocker for Stage 1 and label-dependent work

**Stage 1 Task 1 decision recorded (D-026/D-027):** the user currently has no identity labels and approved a dataset-independent 128-D search contract with or without optional labels. D-033 subsequently authorizes the remaining Stage 1 tasks one at a time; it does not approve Stage 2 implementation, select the image slice, change the dataset source, authorize model/dependency installation, or waive identity-dependent acceptance criteria.

1. **Current availability answered:** the extracted directory has no identity annotation and the user currently has no separate labels. A future valid mapping source, provenance and coverage remain open. The original ZIP was not inspected.
2. **Location and image slice answered by D-037:** extracted directory is `C:\Users\DELL\Downloads\archive`; deterministic 10,000-image membership and checksums are in `DATASET_VALIDATION.md`. Identity membership remains unknown without labels.

## Stage 1 — environment and specification

3. **Resolved by D-028 for initial builds:** Windows NT `10.0.26300.0` x64, Python 3.13.0, installed MinGW.org g++ 6.3.0 targeting `mingw32`, C++14. The final dataset-scale suitability of a 32-bit target remains unverified; reassess before that workload.
4. **Resolved by D-028:** `mingw32-make` with the root Makefile and `mingw32-make smoke` for initial C++ builds/tests. No third-party test framework was added.
5. **Resolved for this task:** existing `templates/`, `cpp/`, `python/`, `tests/`, `evaluation/` layout preserved; only the approved root Makefile, ignored smoke executable and smoke source were added.
6. **Resolved by D-029:** only the listed standard-library facilities are approved; STL containers/algorithms cannot substitute for custom structures. Unlisted facilities require separate approval.
7. **Resolved by D-029 for current work:** C file/memory APIs (`FILE*`, `malloc/free`, `memcpy`, etc.) are unapproved and must not be used without a later explicit decision.
8. Confirm minimal FastAPI route contract (previous proposal: `GET /health`, `POST /search`), request fields, result count, HTTP status/error shapes and health readiness details.
9. Is Swagger JSON with photo IDs/paths/URLs sufficient, or do you require a visible thumbnail grid? A separate HTML page is not currently approved.

## C++ custom structures and engine — before Stage 2/3

10. **RESOLVED by D-030:** generic copy-constructible `DynamicArray<T>` with owned raw storage, 1-then-doubling growth, exact `reserve`, append/read/clear, null invalid `get`, deep copy and ownership move. Stage 2 implementation/tests remain unapproved.
11. **RESOLVED by D-031/D-041/D-042:** separate chaining, owned packed signature key, custom Dynamic Array bucket of record indices, 8-slot initial table, 75% distinct-key growth/rehash, hyperplane-to-bit order and benchmark K grid. Stage 2 implementation/tests have not started.
12. **RESOLVED by D-032 for the heap:** all scored face candidates, bottom-up heapify, score-descending/index-ascending exact-tie comparator and `min(r,c)` extraction. Numeric r default/maximum remains an application/evaluation choice; Stage 2 implementation/tests remain unapproved.
13. **RESOLVED by D-034:** custom parent/root-size arrays, path compression and union-by-size; smaller root index wins equal-size ties. D-046..D-050 resolve the label-independent pair, edge, tau, build and raw group rules; identity-aware calibration remains open under question 44. Stage 2 implementation has not started.
14. **RESOLVED by D-032/D-050:** LSH and exact use the same face-level score/index ranking; both raw modes select the top-ranked gallery Face ID's complete component. Application display/rejection remains open.
15. Empty candidate-set behavior; exact fallback is not currently approved.
16. Zero-norm cosine vector policy and whether scores should be clamped to [-1,1] for floating-point noise.

## Python image pipeline — before model/dependency installation

17. **RESOLVED by D-035:** official `dlib_face_recognition_resnet_model_v1.dat` pretrained 128-D model. Exact downloaded file checksum must be recorded before inference; no weights downloaded in Stage 1.
18. **RESOLVED by D-035:** dlib frontal detector, official five-point landmark predictor, RGB decode, 150×150 aligned chip with 0.25 padding, no random jitter, same for gallery and query.
19. **RESOLVED for Stage 1 specification by D-036:** official `dlib` 20.0.1 source distribution; no third-party binary wheel selected. Before Stage 4 installation, verify/propose the missing Windows x64 build prerequisites and seek that stage's task approval. No other Python imaging framework is approved.
20. **RESOLVED by D-035:** reject unreadable/corrupt, no-face, multi-face, landmark/model-failure and non-128/non-finite output with recorded reasons; no partial/fabricated vector. API error serialization is still open under question 49.
21. **Specified, empirical check pending:** dlib's official model documents 128-D output; Stage 4 must run a real inference and enforce length/finite validation before accepted records.
22. **Partly resolved by D-038:** source image references stay in Python's Face ID manifest, outside the C++ gallery CSV. Safe path resolution, missing-file behavior and API presentation remain open.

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
45. **RESOLVED by D-049:** for a static accepted gallery, build complete components once after its LSH index when explicit tau exists; key by gallery manifest/K/L/seed/tau and rebuild from fresh singleton state on any change. No partial publish or incremental carryover. Missing tau skips grouping while search remains available; actual build-failure handling remains open.
46. **RESOLVED by D-050:** for both LSH and exact raw results, select the complete component of the top-ranked gallery Face ID; return all members once in frozen gallery order. Query vectors never join the gallery. No hit or missing tau gives zero members with an application availability reason; a corrupt component for a valid top hit is an error. Service display still requires the confidence/rejection rule.
47. Which cluster-quality metrics should be reported against Person ID ground truth (e.g., pairwise precision/recall/F1 or B-cubed)?
48. **Raw member set/order resolved by D-050:** all component Face IDs exactly once in frozen gallery-index order. API image mapping, display limits and rejected/unverified presentation remain open.

## Final error/UX policies

49. How should API respond for no face, multiple faces, no candidates, missing cluster, malformed file, C++ crash or timeout? Unknown-person rejection wording and unconfirmed ranked candidates are confirmed; exact response schema is open.
50. Should similarity score and diagnostic counters be visible to the user, or only in benchmark/debug output?
51. What response/result count limit prevents huge clusters from overwhelming Swagger output?
52. Which layer owns the confidence decision, and what validation protocol and criterion/threshold should be used for in-gallery and out-of-gallery queries? Do not use final-test queries to tune it or call cosine score a probability.
53. How will ranked closest available gallery candidates be produced when LSH returns an empty set, without silently adding an unapproved exact fallback or bucket-probing rule?
54. **Path answered by D-026/D-027/D-033:** a generic label-independent search path is permitted in principle. The remaining Stage 1 tasks may proceed sequentially; Stage 2 and later tasks retain their normal approval loop. Known/unknown validation and false-identification evaluation remain blocked until verified labels exist.
55. **RESOLVED by D-021:** Person ID is required only for identity-dependent tasks; explicitly approved label-independent tasks may proceed. The embedding skill and `python/AGENTS.md` have been aligned. No implementation approval is implied.

Codex must not ask all of these at once. Resolve dataset file inventory first, then only the questions for the stage in progress.
