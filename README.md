# Scalable Face Recognition Using Smart Hashing

**Portable setup:** See [PORTABLE_SETUP.md](docs/PORTABLE_SETUP.md). Run `python -m python.project init`, edit ignored `project.local.json` only if your paths differ, then use `doctor`, `build`, `prepare`, and `run`. The example config contains no machine-specific paths. The optional `download --accept-dataset-terms` command obtains the selected dataset through your authenticated Kaggle CLI, or accepts an existing source ZIP with `--archive`. Assets and credentials stay local; no package/model/data download occurs at application startup. The current worker supports Windows/MinGW; other operating systems are not claimed.

For the DSA presentation, start with [the complete implementation study notes](docs/DSA_STUDY_NOTES.md) and [the viva quick sheet](docs/DSA_VIVA_QUICK_SHEET.md). They explain the C++ code and give worked exercises; Python is covered as the supporting image/interface layer.

## Final delivery status (2026-12-24)

The user-approved reduced Stage 8 evaluation is complete: full 7,750-photo gallery, three paired K/L settings, seed 1 and 100 frozen queries per validation/test split. Raw evidence, measured tables/charts and limitations are recorded in [STAGE8_GATE.md](docs/STAGE8_GATE.md). Final regression/delivery evidence is in [STAGE9_GATE.md](docs/STAGE9_GATE.md); [FINAL_REPORT.md](docs/FINAL_REPORT.md) explains architecture, algorithms and remaining identity-label blockers. Start the visual photo interface using [DEMO_GUIDE.md](docs/DEMO_GUIDE.md).

Current behavior is unverified neighbour retrieval with closest photo display. Verified person identification, calibrated unknown-person rejection and dataset-backed group quality remain blocked without labels; no dataset grouping threshold was invented. The original full-grid benchmark descriptions below are historical, superseded for final delivery by D-123. Earlier progress text below is retained as project history.

This repository contains the project specifications, four custom C++ DSA structures, a standalone C++ gallery/search engine, the approved Python embedding pipeline and a local FastAPI interface with Swagger plus a visual photo search page. The label-independent Stage 4 run persisted 9,688 accepted 128-D vectors. Stage 5 Python/C++ integration, the Stage 6 label-independent service path and the Stage 7 label-independent API path passed their gates. Stage 8's optimized worker/full-gallery preflight passed; the K/L benchmark has not run.

## Current entry point

Stages 0, 1, 2, 3 and 5 passed their applicable gates. Stage 4's label-independent image/embedding path is complete, while its identity criteria remain blocked without verified Person IDs. The C++ worker handles persistent SEARCH, and Python has strict request/response codecs, startup/QUIT, sequential raw SEARCH and later-request recovery. Stage 6's label-independent service and Stage 7's label-independent local API passed their gates. D-115 opened Stage 8, D-116's preflight passed, and D-117 authorizes its remaining routine tasks one at a time; the benchmark has not run. Read root `AGENTS.md`, `docs/STAGES.md`, `docs/ACCEPTANCE_CRITERIA.md`, `docs/TEST_PLAN.md` and `docs/PROGRESS.md` before each bounded task.

To search one local JPEG/PNG from the command line, use [the manual search guide](docs/RUN_LOCAL_SEARCH.md). For direct photo viewing, open `http://127.0.0.1:8000/` after starting the local server; [the API guide](docs/RUN_LOCAL_API.md) has the command and steps. Swagger `/docs` remains available for JSON and API details.

Swagger's pinned JavaScript/CSS now load from the loopback API, so `/docs` needs no external browser asset host. See [the asset provenance](docs/STAGE7_SWAGGER_ASSETS.md).

Project GitHub remote: `https://github.com/harisabid200/Face-Recognition-with-LSH`, branch `main`. Completed work is committed with a relevant message and pushed after review, as required by root `AGENTS.md`. Dataset images, identity labels, embeddings and model weights remain outside commits unless separately approved.

## Confirmed decisions

- Project: **Scalable Face Recognition Using Smart Hashing**.
- Dataset source supplied by user: Kaggle `jessicali9530/celeba-dataset`, storage resource/version `29561/37705`. Stage 0 inspected 202,599 extracted images and four CSVs with no identity mapping. D-037 freezes an image-disjoint 8,000/1,000/1,000 label-independent slice; Stage 4 accepted 7,750 gallery, 967 validation and 971 final-test embeddings, with every rejection recorded.
- Output: return the person's gallery photo group on confident identification; otherwise explicitly report no confident identification and show ranked closest available candidates as unconfirmed.
- Embeddings: D-035/D-036 select official dlib's pretrained 128-dimensional ResNet descriptor, frontal detector and five-point alignment. The approved source build and weights were verified, and the frozen image run completed under D-084.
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

Valid identity annotations are absent, so person-level accuracy, calibrated unknown-person rejection and ground-truth cluster quality remain blocked. The final dataset-scale suitability of the initial 32-bit MinGW target needs later-stage verification. A measured runtime K/L preference and identity-aware threshold objective await their relevant evaluation stages. Current decisions and remaining questions are in `docs/DECISIONS.md` and `docs/OPEN_QUESTIONS.md`.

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
│   └── bin/          # ignored generated test executables
├── evaluation/      # K/L experiments and report outputs
└── .agents/skills/  # project-specific Codex skills
```

## Status

Stage 5 passed its IPC gate; Stage 6's label-independent service and Stage 7's label-independent API path passed their gates. Run `mingw32-make build-worker smoke test-engine-integration test-search-executor` for representative C++ checks and `python -m unittest discover -s tests -p 'test_*.py' -q` for the Python suite. Generated test executables go to ignored `tests/bin/`; the runtime `sfr_worker.exe` remains at the root. Evidence and limitations are in `docs/PROGRESS.md` and `docs/STAGE7_GATE.md`.
