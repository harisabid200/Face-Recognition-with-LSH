# Scalable Face Recognition Using Smart Hashing

This repository contains the project specifications, four custom C++ DSA structures and a standalone C++ gallery/search engine. Its importer, production LSH index, raw LSH/exact search and predicted Union-Find group output pass independent component tests and a synthetic full-path C++ integration fixture. Stage 4 Python image preparation is in progress; the local API remains later work.

## Current entry point

Stages 0, 1, 2 and 3 are complete. Stage 4 is in progress under D-071's bounded agentic sequence. Its completed tasks validate the frozen CelebA manifest, synthetic offline gallery CSV round trip, shared 128-D descriptor boundary and a fake-dlib image adapter; D-074 records the model/build preflight. Read root `AGENTS.md`, `docs/STAGES.md`, `docs/ACCEPTANCE_CRITERIA.md`, `docs/TEST_PLAN.md`, `docs/PROGRESS.md` and `docs/STAGE4_MODEL_PREFLIGHT.md` before the next bounded task. Stage 5 requires separate approval.

Project GitHub remote: `https://github.com/harisabid200/Face-Recognition-with-LSH`, branch `main`. Completed work is committed with a relevant message and pushed after review, as required by root `AGENTS.md`. Dataset images, identity labels, embeddings and model weights remain outside commits unless separately approved.

## Confirmed decisions

- Project: **Scalable Face Recognition Using Smart Hashing**.
- Dataset source supplied by user: Kaggle `jessicali9530/celeba-dataset`, storage resource/version `29561/37705`. Stage 0 inspected 202,599 extracted images and four CSVs with no identity mapping. D-037 freezes an image-disjoint 8,000/1,000/1,000 label-independent slice; accepted embedding counts await Stage 4.
- Output: return the person's gallery photo group on confident identification; otherwise explicitly report no confident identification and show ranked closest available candidates as unconfirmed.
- Embeddings: D-035/D-036 select official dlib's pretrained 128-dimensional ResNet descriptor, frontal detector and five-point alignment. Model/build installation and actual inference await Stage 4.
- Python: face image preprocessing and 128-D embedding extraction for gallery and runtime queries.
- C++: all identification, LSH, candidate retrieval, cosine ranking, Max Heap, exact-search and Union-Find clustering logic.
- Custom structures under repository-root `templates/`: Dynamic Array, Hash Table/buckets, Max Heap and Union-Find. All four pass their Stage 2 primitive tests.
- LSH: `K` hyperplanes/bits per table, `L` independent tables; dot product `< 0` => bit 0, otherwise => bit 1.
- Exact-search baseline and required K/L speed-versus-recall comparison are mandatory.
- Benchmark uses precomputed query embeddings, identical gallery/query inputs for LSH and exact, raw results/tables/charts.
- Python/C++ bridge: persistent C++ subprocess with stdin/stdout pipes; gallery transfer offline; runtime query vector sent per search.
- Interaction: local FastAPI backend with interactive Swagger UI (`/docs`), calling a Python application service.
- Development order: standalone C++ engine -> Python embedding pipeline -> Python/C++ integration -> Python application service -> FastAPI -> end-to-end tests -> dataset evaluation/report.
- System is local-only. No cloud/remote deployment.
- pybind11/ctypes/direct bindings are not part of the current plan.

## Important unresolved blocker

The extracted directory at `C:\Users\DELL\Downloads\archive` contains the four reported CSVs and 202,599 images, but no identity mapping among its files. Missing verified labels block person accuracy, known/unknown query validation, false-identification assessment and ground-truth cluster evaluation. Do not infer Person IDs. See `docs/DATASET_VALIDATION.md`.

Person ID is required only for identity-dependent work. Explicitly approved label-independent structures, embeddings, search/IPC and exact-neighbour experiments may proceed under their existing stage gates without labels; those results do not satisfy blocked person-level criteria. See `docs/DECISIONS.md` (D-021).

The search contract is dataset-independent for approved 128-D Face ID/embedding records and accepts optional verified Person ID metadata for evaluation. The user currently has no identity labels; CelebA remains the selected project dataset. Predicted groups and nearest neighbours can be produced without labels, but person correctness and a validated unknown-person rejection threshold cannot yet be established (D-026/D-027).

## Remaining blockers

Valid identity annotations are absent, so person-level accuracy, calibrated unknown-person rejection and ground-truth cluster quality remain blocked. The official dlib source build/model output and the final dataset-scale suitability of the initial 32-bit MinGW target need later-stage verification. A measured runtime K/L preference and identity-aware threshold objective await their relevant evaluation stages. Current decisions and remaining questions are in `docs/DECISIONS.md` and `docs/OPEN_QUESTIONS.md`.

## Suggested repository layout

`templates/` is explicitly required. Existing user structure takes precedence over any proposed layout.

```text
project-root/
├── AGENTS.md
├── CODEX_HANDOFF.md
├── docs/
├── templates/       # custom C++ DSA structures
├── cpp/             # standalone C++ engine
├── python/          # image/embedding pipeline and app service
├── tests/
├── evaluation/      # K/L experiments and report outputs
└── .agents/skills/  # project-specific Codex skills
```

## Status

Stage 2's Dynamic Array, Hash Table, Max Heap and Union-Find implementations are complete. Stage 3's gallery record, offline importer, LSH signatures and exact-bucket index pass synthetic tests; candidate ranking and the complete engine remain to be built. Run `mingw32-make -B smoke test-dynamic-array test-hash-table test-max-heap test-union-find test-gallery-record test-gallery-import test-lsh-signature test-lsh-index` for the current C++14 regression suite. Evidence and limitations are in `docs/PROGRESS.md`.
