# Codex High-Level Handoff

## Stage 0 audit instructions (completed and approved)

Stage 0 evidence is in `docs/PROGRESS.md` and `docs/DATASET_VALIDATION.md`. The user approved its gate. Stage 1 task planning is authorized, but implementation requires separate approval for the specific task under root `AGENTS.md`. The following instructions describe the completed audit task and are retained for traceability.

Read root `AGENTS.md` and every path in `FILE_INDEX.md`. Do not write implementation code yet.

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
- Union-Find clustering of same-person photos under a still-to-be-approved pair-generation/union rule.

The user selected a sliced/subset of CelebA from Kaggle. On confident identification, return multiple gallery photos for the identified person. If confidence fails, say no confident identification was found and show ranked closest available gallery candidates as unconfirmed. Ground-truth Person IDs are for evaluation only, not prediction or cluster construction.

**Confirmed label boundary (D-021):** Person ID is required only for identity-dependent tasks. Explicitly approved label-independent C++ structures/search, image embeddings, IPC and exact-neighbour K/L work may proceed at their normal stage gates without it. Identity-aware known/unknown splits, person accuracy, rejection/false-identification validation and ground-truth Union-Find evaluation remain blocked until verified annotations exist. Never infer Person IDs from filenames, attributes or other indirect data; do not present predicted groups as verified same-person groups without truth.

**Stage 1 Task 1 choice (D-026/D-027):** The user currently has no identity labels. Keep the engine generic for approved 128-D Face ID/embedding records with optional evaluation-only labels. CelebA remains the selected course-project dataset. Future labels can be joined only after source and filename coverage validation. This choice does not approve a specific later implementation task or make label-dependent acceptance criteria pass.

## Approved interaction and integration architecture

- Local FastAPI backend with its interactive Swagger documentation (`/docs`) is approved as the initial user interaction.
- FastAPI calls a Python application service. It does not own image embedding or C++ algorithms.
- Python starts and manages one persistent C++ executable and communicates via stdin/stdout pipes.
- The C++ executable is developed and tested independently before Python integration.
- Gallery embeddings are exported/imported offline through an approved documented file format (format still open).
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
- Top-1 person-identification accuracy (and any additionally approved metric);
- C++ algorithm query time and speedup;
- candidate count and cosine-comparison count;
- index build time and memory where measurable.

Produce raw per-query/configuration data, a summary table, recall-vs-time/speedup plot, K/L recall and latency displays, and a written interpretation. Keep embedding/API latency separate from algorithm-only timing. Do not choose the K/L grid, seeds, repeats, sample sizes or numeric pass thresholds without approval.

## Unresolved choices — ask at the relevant stage

- No identity mapping exists in the inspected extract and the user currently has no labels; a future valid external annotation source and access terms remain open.
- Exact subset/split and image-level closed-set query policy.
- Embedding model/version, detector/alignment/preprocessing and Python dependencies.
- D-028/D-029 select initial C++14/`mingw32-make` tooling and the narrow C++ facility allowlist. Final dataset-scale suitability of the `mingw32` target and any later request for additional facilities remain open.
- C++ compiler/standard/build/test setup.
- Gallery export format and byte-level framing for pipes.
- Random hyperplane distribution: recommend independent `N(0,I_128)` normals (canonical cosine random-hyperplane family), but user approval is still required. Record deterministic seeds.
- K/L grid, number of seeds/repeats/queries, Recall@r denominator, timing/memory method and acceptance criteria.
- Union-Find candidate-pair generation, similarity/union rule, threshold selection, cluster evaluation metric and when clustering is run.
- Exact result-group behavior, image reference/thumbnail delivery through Swagger, and whether a small HTML gallery is desired (not currently approved).
- Error policy for no face/multiple faces, zero-norm vectors, empty LSH candidates and C++ process failure; unknown-person rejection behavior is confirmed, but threshold and empty-candidate retrieval mechanism are open.
- Known/unknown validation split and method for establishing a confidence/rejection criterion without tuning on final test data.

## Development policy

Do not use assumptions to fill these gaps. Explain options and trade-offs, recommend when useful, and ask. Keep `docs/PROGRESS.md`, `docs/DECISIONS.md`, `docs/OPEN_QUESTIONS.md`, test evidence and experiment provenance current. Do not add React, a database, cloud hosting, model training, alternative ANN algorithms or direct Python/C++ bindings.
