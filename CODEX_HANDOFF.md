# Codex High-Level Handoff

**Current delivery handoff (2026-12-24):** D-123 replaces final 60-index execution with three paired K/L settings, seed 1, first 100 accepted queries per split and full accepted gallery, with all raw/timing rules preserved. The audited final run is `results/stage8_reduced_verified_v1`; Stage 8 review is in `docs/STAGE8_GATE.md`. D-124 authorizes Stage 9 completion in sequence. Use `docs/STAGE9_GATE.md`, `docs/FINAL_REPORT.md` and `docs/DEMO_GUIDE.md` for final evidence and demo. Identity-dependent criteria remain blocked without verified labels and explicit tau. Historical handoff instructions below do not reopen completed stages or override D-123/D-124. Preserve the user's unrelated uncommitted `docs/RUN_LOCAL_SEARCH.md` edit.

## Stage 0 audit instructions (completed and approved)

Stage 0 evidence is in `docs/PROGRESS.md` and `docs/DATASET_VALIDATION.md`. Stages 0, 1, 2 and 3 have passed; Stage 4 is in progress under D-071. The audit instructions below are historical and retained for traceability. Current task rules and remaining blockers are in root `AGENTS.md`, `docs/STAGES.md` and `docs/OPEN_QUESTIONS.md`; Stage 5 requires its separate gate.

For the completed Stage 0 audit, the agent read root `AGENTS.md` and every path in `FILE_INDEX.md` before any implementation. The numbered audit instructions below describe that completed task; current development follows the stage gates in `docs/STAGES.md`.

1. Inspect the actual repository structure, existing code, compiler/toolchain, build/test system, data directories and existing agent instructions. Preserve all user work.
2. Inspect the already-downloaded CelebA archive contents in place. Do not redownload it. Record its actual file listing, image count, filename format and whether `identity_CelebA.txt` or another documented filename-to-Person-ID mapping is present. Do not infer identity labels.
3. The user-provided download URL points to Kaggle storage resource/version `29561/37705`; the canonical dataset page is `https://www.kaggle.com/datasets/jessicali9530/celeba-dataset`. Do not store the temporary signed URL/query signature in repository docs or logs.
4. The user reported `list_attr_celeba`, `list_bbox_celeba`, `list_eval_partition`, and `list_landmarks_align_celeba`, but did not report `identity_CelebA.txt`. Public descriptions also do not list the identity annotation file. The completed audit found no identity mapping in the extract; D-026/D-027 now approve a label-independent path in principle. Missing verified labels still block person-level metrics, known/unknown split construction and false-identification evaluation.
5. Read all relevant docs and `.agents/skills/*/SKILL.md`. Treat only `CONFIRMED` and accepted `DECISIONS.md` entries as settled. A recommendation is not approval.
6. Report repository facts, the actual dataset file listing, identity-label status, constraints, conflicts and only the questions blocking Stage 1.
7. Do not install dependencies, download a model, obtain identity labels from an unapproved source, create code, or change data before approval.
8. Update `docs/PROGRESS.md` with audit evidence. Record decisions only after explicit confirmation.

## Project outcome

Given a query face photo, return an identified person's gallery photo group when confidence permits; otherwise explicitly reject identification and display ranked closest available gallery candidates as unconfirmed. Use pretrained 128-D face embeddings. Python performs image preprocessing and embedding extraction for gallery and query images. C++ performs all identification/search and clustering logic:

- custom Dynamic Array, Hash Table/buckets, Max Heap and Union-Find under root `templates/`;
- random-hyperplane LSH with `K` independent hyperplanes/bits per table and `L` independent tables;
- exact matching-bucket candidate retrieval and deduplication;
- cosine similarity and custom Max Heap re-ranking;
- exact/brute-force gallery scan as baseline;
- Union-Find clustering of predicted gallery-photo components under the approved D-046..D-051 pair, cosine, explicit-tau and build rules; unlabeled groups are unverified.

The user selected a sliced/subset of CelebA from Kaggle. On confident identification, return multiple gallery photos for the identified person. If confidence fails, say no confident identification was found and show ranked closest available gallery candidates as unconfirmed. Ground-truth Person IDs are for evaluation only, not prediction or cluster construction.

**Confirmed label boundary (D-021):** Person ID is required only for identity-dependent tasks. Explicitly approved label-independent C++ structures/search, image embeddings, IPC and exact-neighbour K/L work may proceed at their normal stage gates without it. Identity-aware known/unknown splits, person accuracy, rejection/false-identification validation and ground-truth Union-Find evaluation remain blocked until verified annotations exist. Never infer Person IDs from filenames, attributes or other indirect data; do not present predicted groups as verified same-person groups without truth.

**Stage 1 Task 1 choice (D-026/D-027):** The user currently has no identity labels. Keep the engine generic for approved 128-D Face ID/embedding records with optional evaluation-only labels. CelebA remains the selected course-project dataset. Future labels can be joined only after source and filename coverage validation. This choice does not approve a specific later implementation task or make label-dependent acceptance criteria pass.

## Approved interaction and integration architecture

- Local FastAPI backend with its interactive Swagger documentation (`/docs`) is approved as the initial user interaction.
- FastAPI calls a Python application service. It does not own image embedding or C++ algorithms.
- Python starts and manages one persistent C++ executable and communicates via stdin/stdout pipes.
- The C++ executable is developed and tested independently before Python integration.
- Gallery embeddings are exported/imported offline through D-038's approved versioned CSV format.
- At runtime Python generates a fresh validated 128-D query embedding for each image and sends only that vector plus approved search parameters to the already-running C++ process. The C++ process loads/builds the gallery index once and reuses it across sequential queries.
- Direct binding via pybind11/ctypes is not part of this implementation.
- The complete system runs locally only; do not deploy or expose it remotely.

## Required development sequence

1. Independently build/test the C++ engine and custom DSA structures.
2. Build the Python gallery/query embedding pipeline.
3. Integrate them using offline gallery import and persistent subprocess pipes.
4. Implement a Python application service that orchestrates image embedding, C++ IPC and mapping result Face IDs back to gallery image references.
5. Add FastAPI endpoints and Swagger UI over that service.
6. Run end-to-end browser upload tests.
7. Run the required dataset-backed K/L trade-off experiment using precomputed query embeddings; compare to exact search and generate tables/charts. Evaluate Union-Find photo groups against independent identity labels.

See `docs/STAGES.md` for gates. The exact order of evaluation and group-clustering implementation within late stages may be refined only through the documented questions; do not change the agreed component sequence.

## Mandatory evaluation

A single successful query is not completion. Run a user-approved K/L parameter grid on the same frozen gallery and precomputed held-out query embeddings. Run LSH and exact search in C++; compare:

- Candidate Recall@r;
- final top-r neighbour overlap with exact search;
- Top-1 person-identification accuracy only after valid identity labels and an approved identity-aware split; label-independent Face ID neighbour metrics are already specified by D-042;
- C++ algorithm query time and speedup;
- candidate count and cosine-comparison count;
- index build time and memory where measurable.

Produce raw per-query/configuration data, a summary table, recall-vs-time/speedup plot, K/L recall and latency displays, and a written interpretation. Keep embedding/API latency separate from algorithm-only timing. D-037 and D-042..D-045 approve the slice, K/L grid, seeds, repeats and metric/timing method; do not invent numeric performance results or pass targets.

## Remaining choices — ask at the relevant stage

- No identity mapping exists in the inspected extract; verified annotation provenance/coverage and an identity-aware split are needed before person-level metrics, confidence calibration or ground-truth cluster evaluation.
- Official dlib model/source-build availability and actual 128-D output must be verified in Stage 4 before inference claims.
- D-028/D-029 select initial C++14/`mingw32-make` tooling and a narrow facility allowlist. Final dataset-scale suitability of the 32-bit target must be checked before benchmark claims.
- A single runtime K/L setting needs a later quality/speed preference based on measured validation results. Identity-aware tau and confidence objectives need valid labels and a separate approved validation protocol.
- D-111 approved and installed the compatible Stage 7 `python-multipart` version. D-053 approves the local Swagger JSON/photo/error contract; D-114 later approved a minimal local page displaying returned photos directly. No broader frontend is approved.

## Development policy

Do not use assumptions to fill these gaps. Explain options and trade-offs, recommend when useful, and ask. Keep `docs/PROGRESS.md`, `docs/DECISIONS.md`, `docs/OPEN_QUESTIONS.md`, test evidence and experiment provenance current. Do not add React, a database, cloud hosting, model training, alternative ANN algorithms or direct Python/C++ bindings.
