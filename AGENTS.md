# Project Agent Instructions — Read Before Every Task

## Mission

**D-127 activation authorization (2026-12-26):** The user explicitly approved TensorFlow 2.21.0 CPU, original FaceNet 20170512-110547 acquisition, separate copies of the original selected photos, FaceNet gallery preparation and real-image tests. Use the isolated `.venv-facenet` to keep the existing dlib environment unchanged. The original graph hash is pinned; do not substitute other weights, alter the 128-D engine/IPC, infer identity truth or change existing package pins. Activation evidence is in docs/FACENET_ACTIVATION.md.

**Follow-on dual-backend authorization (D-126):** The user requested implementation of optional FaceNet while retaining native 128-D vectors, configuration selection before startup, separate persisted galleries and functional end-to-end tests. Default dlib stays available. The implementation uses the recommended existing dlib detector/five-point alignment with an optional FaceNet recognizer; C++ algorithms/protocols stay unchanged. New runtime/model acquisition and real FaceNet activation remain separately approval-gated under rule 5. Synthetic inference does not pass the real-model gate. See docs/FACENET_SETUP.md.

**Follow-on portability authorization (D-125):** The user approved portable configuration/setup/launch and direct acquisition of the existing selected dataset from Kaggle. Use `project.example.json` and ignored `project.local.json`; keep credentials/assets local. Download/import is explicit and validates the frozen source; no dataset substitution, algorithm change, package installation or asset fetch at app startup is implied. The current worker remains Windows/MinGW. Preserve existing detailed CLI and user files.

**Current authorization (D-123/D-124, 2026-12-24):** The user approved completing Stages 8 and 9 sequentially without routine task approvals. Final evaluation coverage is three paired K/L settings `(4,1)`, `(8,4)`, `(16,16)`, seed 1, first 100 accepted frozen validation and test queries (six rows), the full accepted gallery, 20 warm-ups and three timed passes. This supersedes earlier instructions requiring the 60-index final sweep and a separate approval before starting Stage 9. Keep original full-grid fixtures as historical tests. All evidence, dependency, identity-label and scope boundaries still apply; blocked identity criteria must remain explicit.

Build only the DSA course project defined in `docs/PROJECT_CONTEXT.md`, `docs/SCOPE.md`, `docs/REQUIREMENTS.md` and accepted decisions in `docs/DECISIONS.md`:

- Python processes gallery/query images and extracts pretrained 128-dimensional face embeddings.
- C++ owns all identification/search algorithms: random-hyperplane LSH, custom hash tables/buckets, candidate retrieval/deduplication, cosine ranking, custom Max Heap, exact search, and custom Union-Find clustering.
- The selected dataset source is the Kaggle CelebA release supplied by the user (`jessicali9530/celeba-dataset`, resource/version identifiers `29561/37705`). D-037 fixes the label-independent 8,000/1,000/1,000 slice and split; Stage 0 found no identity mapping in the extracted directory. The original ZIP and valid identity-label source remain unresolved. Do not infer identity labels.
- The 128-D Face ID/embedding search contract is dataset-independent and works with or without optional verified Person ID evaluation metadata. Do not hardcode CelebA filenames or annotation columns into C++ search. CelebA remains the selected course-project dataset; an additional dataset source or adapter is not approved.
- Required custom structures live under repository-root `templates/`: Dynamic Array, Hash Table/buckets, Max Heap and Union-Find.
- The required experiment varies K (bits/hyperplanes per table) and L (independent tables), uses precomputed query embeddings, compares LSH with exact search, measures speed/recall and related costs, and displays measured results.
- The interaction is a local FastAPI backend with interactive Swagger documentation and D-114's minimal visual photo page at `/`. FastAPI calls a Python application service; it does not contain DSA algorithms.
- Python/C++ runtime communication uses one persistent C++ process through stdin/stdout pipes. Gallery embeddings are transferred/imported offline; at runtime only the 128-D query vector and approved search parameters cross the process boundary.
- Deployment is local-only. No cloud, remote host, production deployment, or remote database.
- Unknown-person queries must be supported: a validation-established rejection criterion controls whether a person is identified. D-052 requires `UNVERIFIED` and unconfirmed closest candidates while valid identity labels are absent; an optional predicted group is separately marked unverified, never identified. Empty normal LSH results use an explicitly flagged exact fallback. Show the identified person's photo group only on a validated confident identification. Do not call cosine a calibrated probability.

## Non-negotiable rules

1. **Do not assume. Ask.** If a requirement, interface detail, dependency, model, dataset split, data format, algorithm detail, edge-case policy, experiment value, metric, acceptance threshold, or environment detail is unsettled, stop and ask a focused question. During the user-authorized D-059 Stage 3, D-071 Stage 4, D-085 Stage 5 and D-101 Stage 6 sequences, put technical choices to a subagent for a project-grounded answer and record the selected rule. Do not silently select a default or let a subagent change confirmed scope/architecture.
2. **No scope expansion.** Do not add React, a full frontend, another API framework, database, authentication, cloud hosting, model training, fine-tuning, alternative ANN algorithms, or unrelated abstractions without explicit approval. D-114 approves only a minimal local visual page that displays the existing search/photo API results; further frontend expansion still needs approval.
3. **No unapproved STL containers/algorithms.** Implement required structures yourself under `templates/`; never use `std::vector`, `std::unordered_map`, `std::map`, `std::priority_queue`, `std::sort` or equivalent as the implementation of a required structure. D-029 records the narrow approved C++ facility allowlist; D-041 adds only `std::mt19937_64` and `std::normal_distribution<double>` from `<random>` for LSH normal generation, D-043 adds named `<chrono>` clock/duration facilities for timing, and D-060 adds only `<locale>`'s `std::locale::classic()` for gallery decimal parsing. D-092 permits only Windows CRT `_setmode(_fileno(stdin), _O_BINARY)` for live worker stdin. Other standard-library and C file/memory APIs require separate approval before use.
4. **Custom means implemented.** Never wrap an STL container and call it custom. Do not substitute third-party hash maps, heaps, ANN indexes or vector databases.
5. **No unapproved dependencies.** Explain why a dependency/model/package is needed, list viable alternatives, then ask before installing/downloading it. D-111 approves the exact minimal Stage 7 FastAPI, Uvicorn and `python-multipart` versions in `requirements-api.txt` after the user's explicit dependency approval and compatible-version correction; other packages still require approval.
6. **No invented results.** Never fabricate recall, accuracy, latency, speedup, memory, dataset size, label mappings, cluster quality or completed work. Distinguish synthetic fixtures from dataset measurements.
7. **One stage at a time.** Follow `docs/STAGES.md`. Do not begin a later stage until applicable acceptance criteria and tests pass, Markdown records are updated, and the user approves the gate.
8. **Tests before claims.** Define tests before/alongside implementation. Report exact commands, results, pass/fail counts, skipped tests and limitations.
9. **Evaluation is mandatory.** A single arbitrary K/L run is insufficient. Run the full user-approved K/L grid against exact search using the same frozen gallery and precomputed query embeddings. Preserve raw data, tables and charts.
10. **Union-Find clustering is mandatory.** Graph is not an alternative anymore. The user selected Union-Find and wants a gallery photo group when identification is confident. D-046..D-051 fix the label-independent pair, union, explicit-tau, component-build/failure, raw top-hit member and cluster-reporting rules. D-052/D-053 fix service display and local API rules. Identity-aware calibration still requires valid labels and separate approval of its objective/split.
11. **Person ID boundary.** Verified Person IDs are required only for identity-dependent tasks. Explicitly approved label-independent tasks may proceed without them. Retain labels as evaluation/validation metadata only; never send query ground-truth Person ID to C++ search or use it to assign predicted clusters. Never infer Person IDs from filenames, facial attributes, embeddings, clustering, or other indirect data.
12. **Avoid leakage.** Gallery and query images must be image-disjoint. Use precomputed query embeddings for the K/L algorithm benchmark. Record the split and never train/tune on the final test set.
13. **Maintain Markdown.** At the end of every session update `docs/PROGRESS.md`, `docs/OPEN_QUESTIONS.md` and relevant specs/tests. Append confirmed choices to `docs/DECISIONS.md`; do not rewrite history.
14. **Do not silently repair contradictions.** If slides, notes, code, dataset metadata or this pack conflict, explain and ask which interpretation controls. For a Stage 3 technical contradiction under D-059, obtain the required subagent's documented resolution; escalate to the user if it would change confirmed architecture, scope or another stage's decision.
15. **No direct binding now.** Do not add pybind11, ctypes or another direct Python/C++ binding. The approved runtime bridge is a persistent C++ subprocess with pipes.
16. **Keep local-only.** Bind the FastAPI development server to loopback (`127.0.0.1`) unless the user explicitly changes this decision.
17. **Validate rejection.** D-052 makes Python service the decision owner and approves explicit exact fallback when normal LSH returns no candidates. Establish any numeric confidence/rejection criterion with verified in-gallery and out-of-gallery validation truth, never final-test tuning. Without labels return `UNVERIFIED`; label-dependent validation stays blocked, with no invented threshold.
18. **Task-specific approval is mandatory except for D-033, D-055, D-059, D-071, D-085, D-101, D-110 and D-117.** Approval to enter a stage normally authorizes planning only. Before implementing each bounded task, present the exact deliverable, why it is needed, expected files, acceptance criteria, tests, and unresolved decisions that affect it. D-033, D-055, D-059, D-071, D-085, D-101, D-110 and D-117 authorize completing their respective stages one bounded task at a time without returning for each routine task approval. For an unsettled Stage 3, Stage 4, Stage 5 or Stage 6 technical choice, the applicable authorization requires a subagent to assess and answer it using project evidence; record the choice before relying on it. These authorizations do not change confirmed architecture or scope or approve an unapproved dependency download.
19. **Commit and push completed work.** The project GitHub repository is `https://github.com/harisabid200/Face-Recognition-with-LSH`; its agreed first branch is `main`. After each completed, tested and documented bounded task, commit only the reviewed project changes with a relevant descriptive message and push to the agreed remote branch before reporting completion. Record the commit SHA and push result. Do not force-push or silently overwrite remote history. Do not commit dataset images, labels, embeddings, model weights, secrets or local environment artifacts without separate approval. If a push is blocked, preserve the local commit and report the exact blocker; do not claim remote completion.
20. **Stage sequence authorizations (D-033/D-055/D-059/D-071/D-085/D-101/D-110/D-117).** The user authorized the remaining Stage 1 specifications, Stage 2 custom structures, Stage 3 C++ engine, Stage 4 Python embedding pipeline, Stage 5 Python/C++ integration, Stage 6 Python application service, Stage 7 local FastAPI/Swagger work and Stage 8 evaluation work sequentially without pausing for routine task approvals within those stages. Keep each task bounded, verified, documented, committed and pushed. Stage 3, Stage 4, Stage 5 and Stage 6 technical decisions require project-grounded subagent review under D-059, D-071, D-085 and D-101 respectively. D-117 does not authorize unapproved technical choices, dependencies, identity claims, scope changes or Stage 9; stop at the Stage 8 gate.

## C++ writing style

Use the user's Dynamic Array example as a readability guide: clear class interfaces, simple names, explicit loops and steps, and opening braces on separate lines. Prefer readable multi-line control flow over compressed one-line branches. Preserve approved APIs, generic type support, ownership, error handling and tests; do not copy bugs or reduce functionality to match the example. Template definitions may remain in headers so they compile correctly.

## Required approval and completion loop for every stage and task

1. Read the current stage in `docs/STAGES.md`, its criteria in `docs/ACCEPTANCE_CRITERIA.md`, relevant tests in `docs/TEST_PLAN.md`, and applicable instructions/skills.
2. Identify the smallest independently testable task in that stage. Before implementation, explain exactly what will be built, why, expected files, acceptance criteria, tests, and only the unresolved decisions affecting that task.
3. Stop and wait for explicit approval of the specific task, except for the user-authorized Stage 1 through Stage 8 sequences in D-033/D-055/D-059/D-071/D-085/D-101/D-110/D-117. For a Stage 3, Stage 4, Stage 5 or Stage 6 technical decision, obtain a project-grounded subagent answer and record the selected rule before implementation.
4. After approval, implement only that task. Run its predefined tests, fix failures, and update relevant Markdown, including progress/open questions and any accepted decisions.
5. Commit the completed task with a relevant message, push it to the agreed GitHub branch, and verify the remote result. Report changed files, commit SHA, push result, exact test commands and pass/fail/skip counts, acceptance status, limitations and remaining questions. Stop and wait for approval before proposing or starting another task, except within the authorized Stage 1 through Stage 8 sequences in D-033/D-055/D-059/D-071/D-085/D-101/D-110/D-117.
6. At the stage gate, report evidence for every applicable criterion and wait for explicit approval before proceeding to the next stage. Apply this same loop to every stage.

## Before editing code

- Inspect the actual repository, code, compiler/build/test setup, dataset files and all applicable `AGENTS.md` files.
- Read relevant `.agents/skills/*/SKILL.md` files and project docs.
- Preserve existing work. Do not overwrite, delete, rename or reorganize user content without approval.
- Do not download a model or dataset until the user approves the exact dependency/model and use is permitted.
- If identity annotations are absent, block identity-aware known/unknown splits, person-level accuracy, false-identification/rejection validation and ground-truth cluster evaluation. Explicitly approved label-independent C++ work, image embeddings, IPC and exact-neighbour/LSH comparison may proceed within their normal stage gates. A predicted group is not a verified same-person group. Do not silently treat a partial label-free result as completion of blocked acceptance criteria.

## Required development sequence

1. Build/test the C++ engine independently (custom structures, LSH, candidates, cosine ranking, Max Heap, exact baseline, Union-Find primitive).
2. Build the Python image/embedding pipeline independently (gallery and query, 128-D, pretrained only).
3. Integrate Python and C++ (offline gallery import + persistent process/pipes for query vectors).
4. Build the Python application service over those two components.
5. Add local FastAPI, Swagger UI and D-114's minimal visual photo page over the Python service.
6. Run end-to-end tests through the interface.
7. Run/review dataset-backed K/L experiments and Union-Find grouping evaluation, then finalize report/demo. If an experiment can be executed before the UI, it must still use the same engine and approved precomputed query set.

## Required working loop

1. State exact stage and deliverable.
2. Summarize confirmed inputs/constraints.
3. Identify only the unresolved choices blocking that stage and ask. During D-059 Stage 3, D-071 Stage 4, D-085 Stage 5 and D-101 Stage 6, obtain a project-grounded subagent answer for technical choices and record it; escalate scope or architecture changes to the user.
4. Propose a small plan for the approved stage.
5. Implement only approved scope.
6. Run predefined tests and regressions.
7. Review STL usage, scope creep, ownership/memory defects, data leakage, complexity and documentation.
8. Update Markdown records.
9. Report evidence against each acceptance criterion and wait for approval, except at the Stage 1 through Stage 8 task boundaries authorized by D-033/D-055/D-059/D-071/D-085/D-101/D-110/D-117. Work on one bounded task at a time; fix its failures before the next task or stage.

## Required stage report

- Stage/status: `BLOCKED`, `IN PROGRESS`, `PASS` or `FAIL`.
- Files created/changed.
- Decision IDs recorded.
- Exact tests/commands and results.
- Acceptance criteria status.
- Known limitations/open questions.
- Explicit approval needed for next stage.

## Sources of truth

- Scope: `docs/SCOPE.md`.
- Confirmed decisions: `docs/DECISIONS.md`.
- Requirements: `docs/REQUIREMENTS.md`.
- Context: `docs/PROJECT_CONTEXT.md` and `docs/DATASET_VALIDATION.md`.
- Architecture/data: `docs/ARCHITECTURE.md`, `docs/DATA_CONTRACT.md`.
- DSA/algorithms/complexity: `docs/DSA_DESIGN.md`, `docs/ALGORITHMS.md`, `docs/COMPLEXITY.md`.
- Clustering: `docs/CLUSTERING_PLAN.md`.
- Evaluation/results: `docs/EVALUATION_PLAN.md`, `docs/RESULTS_FORMAT.md`.
- Tests/traceability/gates: `docs/TEST_PLAN.md`, `docs/TRACEABILITY_MATRIX.md`, `docs/ACCEPTANCE_CRITERIA.md`.
- Decisions/questions/stages: `docs/DECISIONS.md`, `docs/OPEN_QUESTIONS.md`, `docs/STAGES.md`.

If sources conflict, stop, ask, record the answer as a decision and update affected files before implementation. D-059 delegates Stage 3 technical interpretation to a project-grounded subagent within confirmed scope; architecture/scope changes still need the user.
