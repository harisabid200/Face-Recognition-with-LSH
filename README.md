# Scalable Face Recognition Using Smart Hashing — Codex Handoff Pack

This is the complete project-control/documentation pack for Codex (36 Markdown files, including scoped instructions and five local skills). It is not implementation code.

## Current entry point

Stage 0 repository/dataset audit is complete and its gate was approved. Read root `AGENTS.md`, `docs/STAGES.md`, `docs/ACCEPTANCE_CRITERIA.md`, `docs/TEST_PLAN.md` and `docs/PROGRESS.md` before proposing a Stage 1 task. Stage approval permits planning only: obtain explicit approval for the specific bounded task before implementation, then test, document, report and stop for the next approval.

Project GitHub remote: `https://github.com/harisabid200/Face-Recognition-with-LSH`, branch `main`. Completed work is committed with a relevant message and pushed after review, as required by root `AGENTS.md`. Dataset images, identity labels, embeddings and model weights remain outside commits unless separately approved.

## Confirmed decisions

- Project: **Scalable Face Recognition Using Smart Hashing**.
- Dataset source supplied by user: Kaggle `jessicali9530/celeba-dataset`, storage resource/version `29561/37705`; use a slice/subset. Stage 0 inspected the supplied extracted directory: 202,599 images and four CSVs, with no identity mapping. The original ZIP and project slice remain unverified.
- Output: return the person's gallery photo group on confident identification; otherwise explicitly report no confident identification and show ranked closest available candidates as unconfirmed.
- Embeddings: pretrained 128-dimensional face embeddings; exact model/version not selected.
- Python: face image preprocessing and 128-D embedding extraction for gallery and runtime queries.
- C++: all identification, LSH, candidate retrieval, cosine ranking, Max Heap, exact-search and Union-Find clustering logic.
- Custom structures under repository-root `templates/`: Dynamic Array, Hash Table/buckets, Max Heap and Union-Find.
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

## Open choices

Embedding model/detector/preprocessing, identity annotation file, slice/split, final dataset-scale C++ toolchain suitability, export file format, pipe framing, K/L grid/seeds/repeats, Gaussian hyperplane distribution approval, exact retrieval/metric policies, Union-Find pair-generation/threshold semantics, and whether Swagger JSON photo references are enough or a visual HTML result gallery is also wanted. Initial C++14 build tooling and the facility allowlist are recorded as D-028/D-029. See `docs/OPEN_QUESTIONS.md`.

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

Stage 0 audit evidence is recorded in `docs/PROGRESS.md`, and the user approved its gate. Stage 1 task planning is under way; no specific Stage 1 implementation task has been approved. Implementation remains **NOT STARTED**. No code or dependency installation occurred.
