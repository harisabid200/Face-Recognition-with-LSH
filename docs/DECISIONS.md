# Decision Log

Only explicit user-approved choices belong in the accepted-decision table. Recommendations remain proposed until approved. Append; never rewrite history.

## Accepted decisions

| ID | Date | Decision | Evidence / context |
|---|---|---|---|
| D-001 | 2026-12-17 | Use a sliced/subset version of CelebA. | Explicit user choice. Exact subset/count/split remain open. |
| D-002 | 2026-12-17 | Face embeddings are exactly 128-dimensional. | Supplied problem statement and project discussion. Exact model/version remains open. |
| D-003 | 2026-12-17 | Python owns image preprocessing and pretrained embedding extraction; C++ owns all identification/search logic. | Explicit project architecture. |
| D-004 | 2026-12-17 | LSH uses K hyperplanes/bits per table and L independent tables; dot < 0 => 0, dot >= 0 => 1. | Explicitly discussed and shown in project slides. |
| D-005 | 2026-12-17 | Cosine similarity ranks candidates; a custom Max Heap performs re-ranking; exact search compares every gallery embedding. | Explicit project design. |
| D-006 | 2026-12-17 | Project-owned data structures are implemented under root `templates/`; Dynamic Array instead of `std::vector` was explicit. | User's no-STL/custom-DSA requirement. Wider standard-library allowlist still requires clarification. |
| D-007 | 2026-12-17 | K/L speed-versus-recall comparison against exact search is mandatory and must be displayed. | Explicitly reaffirmed with original problem statement. |
| D-008 | 2026-12-17 | The clustering structure is custom Union-Find (not Graph). | User explicitly selected Union-Find. Clustering relationship/threshold semantics remain open. |
| D-009 | 2026-12-17 | The system must return a group of photos belonging to the identified person, not only one face match. | User explicitly confirmed group-of-photos output. How the group is derived/displayed remains open. |
| D-010 | 2026-12-17 | Use precomputed query embeddings for the LSH-vs-exact algorithm benchmark. | Explicit user confirmation; prevents image-model inference from contaminating algorithm timing. |
| D-011 | 2026-12-17 | Use local FastAPI with its interactive documentation as the user interaction layer. | User approved the previously discussed Option B. Swagger UI `/docs` is the initial interface. |
| D-012 | 2026-12-17 | Python and C++ communicate at runtime through a persistent C++ process using stdin/stdout pipes. | User explicitly selected this approach. |
| D-013 | 2026-12-17 | Development sequence: standalone C++ engine; Python embedding pipeline; integrate C++/Python; Python application service; FastAPI; end-to-end tests. | User explicitly approved this sequence. Dataset evaluation/report remains mandatory after core integration. |
| D-014 | 2026-12-17 | Current deployment is local-only. | User explicitly confirmed local system. |
| D-015 | 2026-12-17 | Direct Python/C++ binding (e.g. pybind11/ctypes) is not part of the current implementation. | User explicitly said future binding is not right now. |
| D-016 | 2026-12-17 | Dataset download source supplied: Kaggle CelebA dataset, `jessicali9530/celeba-dataset`, storage resource/version identifiers `29561/37705`. | User supplied the signed storage download URL. Exact extracted contents are not yet inspected. |
| D-017 | 2026-12-17 | Support queries for people absent from the gallery. Always show ranked closest available gallery candidates. Identify a person and show their gallery photo group only when a validation-established confidence/rejection criterion is met; otherwise explicitly state that no confident identification was made and that the candidates are unconfirmed. | Explicit documentation-synchronization request. Threshold, calibration method, and empty-LSH-candidate retrieval mechanism remain open. |
| D-018 | 2026-12-17 | Normal runtime queries generate a fresh 128-D embedding from the submitted image. K/L experiments instead reuse the same precomputed query embeddings across every configuration and exact search. | Explicit documentation-synchronization request; model inference stays outside algorithm timing. |
| D-019 | 2026-12-17 | The user reported archive entries `list_attr_celeba`, `list_bbox_celeba`, `list_eval_partition`, and `list_landmarks_align_celeba`; the user did not report `identity_CelebA.txt`. | User report only; actual extracted directory and identity-label availability remain unverified. |
| D-020 | 2026-12-17 | Development is strictly sequential: one bounded task and stage at a time, tests and Markdown records before a gate, and explicit user approval before the next stage. | Explicit documentation-synchronization request. This documentation task does not start a development stage. |
| D-021 | 2026-12-17 | Person ID is required only for tasks genuinely dependent on identity truth. Explicitly approved label-independent work may proceed without it within existing stage gates. Never infer, generate or fabricate Person IDs from filenames, attributes or other indirect data. Label-dependent work remains blocked until valid identity annotations are available. | Explicit user clarification resolving the root/Python/embedding-skill instruction conflict; architecture, scope and stage sequence unchanged. |
| D-022 | 2026-12-17 | Stage 0 audit gate is approved; proceed to Stage 1 task planning. | Explicit user approval of Stage 0 review. No Stage 1 implementation task was approved. |
| D-023 | 2026-12-17 | Every stage uses a task-specific approval loop: propose the smallest independently testable task with deliverable, reason, files, acceptance criteria, tests and blockers; implement only after specific approval; test, document and report; stop for the next approval. Stage approval alone permits planning, not implementation. | Explicit user instruction to save this method in root `AGENTS.md` and apply it to every stage. |
| D-024 | 2026-12-17 | Use `https://github.com/harisabid200/Face-Recognition-with-LSH` as this project's GitHub remote. Initialize the local repository and push completed work after each bounded task with a relevant commit message. Do not overwrite remote history or commit unapproved data/model assets. | Explicit user request. First branch name remains pending confirmation because the remote currently has no refs. |
| D-025 | 2026-12-17 | Use `main` as the initial branch for the empty GitHub repository. | User requested standard practice when asked to choose; GitHub documents `main` as its default branch name for new repositories. |
| D-026 | 2026-12-17 | No identity labels are currently available to the user for the selected CelebA extract. Continue the project through explicitly approved label-independent tasks at their normal stage gates; identity-aware splits, person accuracy, rejection calibration and ground-truth group evaluation remain blocked until a valid annotation mapping is supplied and validated. | User approved Stage 1 Task 1 and confirmed they currently have no identity labels. This does not approve a later implementation task or waive required outcomes. |
| D-027 | 2026-12-17 | The search system is dataset-independent at the approved 128-D embedding/search contract: search and predicted grouping work with or without Person ID metadata, and valid identity labels can be joined later for validation/evaluation. The selected CelebA slice remains this project's dataset; no replacement dataset, new model or additional adapter is approved. | User explicitly requested a system independent of dataset and compatible with present or future labels. Labels must not influence C++ search or predicted Union-Find components. |
| D-028 | 2026-12-17 | Use the installed MinGW.org `g++ 6.3.0` targeting `mingw32`, C++14 (`-std=c++14`), `mingw32-make`, and the root `Makefile` for the Stage 1 smoke and initial independent C++ builds. This does not establish suitability for the final full-scale dataset workload; reassess the 32-bit target before that workload. No compiler installation is approved. | User explicitly approved the Stage 1 Task 2 proposal. `mingw32-make smoke` compiled and ran the C++14 smoke fixture. |
| D-029 | 2026-12-17 | C++ facility allowlist: language `new`/`delete`; `<string>` for IDs/messages/serialization, `<iostream>`, `<fstream>`, `<sstream>` for I/O, `<cmath>`, `<limits>`, `<cstdint>`, `<cstddef>`, `<new>`, and `<utility>` for move utilities. These facilities may not replace custom Dynamic Array, Hash Table/buckets, Max Heap or Union-Find. STL containers/algorithms, smart pointers, exception-library types, and C file/memory APIs such as `FILE*`, `malloc/free` and `memcpy` are not approved for use; any additional facility needs explicit approval before use. Structure APIs and error policy remain open. | User approved the stated facility-list recommendation for Task 2; this records its exact headers and boundary. |

## Proposed — not yet accepted

- Random hyperplane components drawn independently from standard normal `N(0, I_128)`; this is the canonical isotropic random-hyperplane family for cosine LSH. The choice is theory-grounded but is not claimed empirically optimal for this CelebA slice. User approval required before implementation.
- Candidate photo pairs for Union-Find generated from LSH bucket co-membership, then verified by cosine threshold before union.
- Cluster threshold selected on validation data, never tuned on final test queries.
- One local C++ worker process with serialized requests initially.
- Swagger JSON response returns matched photo IDs/references; a separate visual HTML gallery is not approved.
- Standard-normal Gaussian random-hyperplane distribution and an explicit reproducibility seed policy.

## Not yet decided

See `docs/OPEN_QUESTIONS.md`. An entry becomes accepted only after explicit user approval and update of this log.
