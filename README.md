# Scalable Face Recognition Using Smart Hashing

A local photo search application built for a **Data Structures and Algorithms course**. Python extracts pretrained 128-dimensional face embeddings; a C++14 engine retrieves and ranks gallery photos using random-hyperplane LSH and custom data structures.

**[Setup guide](docs/PORTABLE_SETUP.md)** · **[DSA study notes](docs/DSA_STUDY_NOTES.md)** · **[Final report](docs/FINAL_REPORT.md)** · **[Measured results](results/stage8_reduced_verified_v1/report.md)**

> The current application finds visually similar faces and displays ranked photos. Results are **UNVERIFIED**: verified identity labels are unavailable, so person identification and calibrated unknown-person rejection have not been established. Cosine similarity is not an identity probability.

## What you can do

- Upload a JPEG or PNG through the local photo page and view matching gallery images directly.
- Search using LSH or the exact cosine baseline over the same persisted gallery embeddings.
- Use interactive Swagger documentation to inspect the API.
- Study custom Dynamic Array, Hash Table, Max Heap and Union-Find implementations in C++.
- Review a measured K/L trade-off experiment against exact search.

The application runs locally. Uploaded query images are processed on your machine. Gallery vectors are generated once and saved; the worker loads them and builds its in-memory index at startup, then serves successive searches through the same process.

**Optional FaceNet extension:** [Native-128 FaceNet setup](docs/FACENET_SETUP.md) describes configuration-selected FaceNet with separate persisted vectors. The original graph and separate 7,750-photo gallery passed real CPU/HTTP search tests. After setup, run `.\start-facenet.cmd`; use one backend at a time on port 8000. [Activation evidence](docs/FACENET_ACTIVATION.md) records the hashes and environment isolation. Dlib remains the working default. No 512-D model or dimension reduction is used.

**Known retrieval issue:** The demo K4/L1 setting missed all five FaceNet exact neighbours for a reported query. [The reproduced audit](docs/QUERY_RETRIEVAL_AUDIT.md) records the failure and table-count probes. Runtime/HTTP test success does not establish matching quality. Use EXACT to inspect full-gallery embedding neighbours while a quality-oriented LSH default awaits validation; person identities remain unverified.

## Start the application

**Already configured?** Open PowerShell in the repository and run:

```powershell
.\start.cmd
```

Open **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**, choose a photo and search. Keep the terminal open; press **Ctrl+C** there to stop the server and worker. Port 8000 is the example setting; use the server's printed URL if you change it.

```powershell
.\start.cmd --check    # Check local prerequisites without starting the server
```

The equivalent Python command is:

```powershell
.\.venv\Scripts\python.exe -m python.project run
```

Neither launcher installs packages nor downloads assets.

## Set up a fresh clone

**Supported setup:** Windows, Python 3.13 x64, MinGW `g++`/`mingw32-make` for the search worker, and the approved official dlib source build. The tested dlib build uses Visual Studio x64 C++ tools and CMake. Linux/macOS support has not been verified.

```powershell
git clone https://github.com/harisabid200/Face-Recognition-with-LSH.git
cd Face-Recognition-with-LSH
python -m venv .venv
```

1. Install the approved image dependencies and API packages using [the dependency and model instructions](docs/PORTABLE_SETUP.md#dependencies-and-models). The tested image environment uses official source-built `dlib==20.0.1`, NumPy 2.3.2 and Pillow 11.3.0. API pins are in [requirements-api.txt](requirements-api.txt). No dependencies or compilers are bundled.
2. Initialize your local configuration:

   ```powershell
   .\.venv\Scripts\python.exe -m python.project init
   ```

   Edit `project.local.json` if your assets are elsewhere. Paths in [project.example.json](project.example.json) are relative to the config file; no original developer path is required. Existing configuration is never overwritten.
3. Obtain the selected CelebA dataset. You can point `dataset_root` at an existing extracted copy, import a downloaded ZIP, or use the explicit Kaggle helper below.
4. Obtain the two approved dlib model files and place them in `model_dir`. [The setup guide](docs/PORTABLE_SETUP.md#dependencies-and-models) lists their official source and required SHA-256 hashes.
5. Build the worker, prepare the persisted embedding bundle, and check readiness:

   ```powershell
   .\.venv\Scripts\python.exe -m python.project build
   .\.venv\Scripts\python.exe -m python.project prepare
   .\start.cmd --check
   .\start.cmd
   ```

First-time embedding preparation can take over an hour on the project machine. A compatible existing bundle is verified and reused without rerunning gallery inference. A fresh clone contains source, documentation and small result artifacts; it does not contain the dataset, models, environment or embeddings.

### Optional direct Kaggle acquisition

After installing and authenticating the official Kaggle CLI yourself and reviewing the dataset terms:

```powershell
.\.venv\Scripts\python.exe -m python.project download --accept-dataset-terms
```

Or import an existing source ZIP without contacting Kaggle:

```powershell
.\.venv\Scripts\python.exe -m python.project download --archive 'C:\datasets\celeba.zip' --accept-dataset-terms
```

The helper uses the selected `jessicali9530/celeba-dataset` source, validates the frozen partition/selection and required image paths, and refuses to overwrite an existing destination. Kaggle account access and dataset terms apply. Credentials stay outside Git. See [the complete acquisition guide](docs/PORTABLE_SETUP.md#download-the-selected-dataset-directly-from-kaggle) for authentication, extraction layout, disk requirements and source-version limitations. Authenticated live acquisition has not been tested in this environment; synthetic ZIP/provider tests cover the helper.

## How it works

```mermaid
flowchart LR
    A[Local photo page or Swagger] --> B[Python service]
    B --> C[dlib detection, alignment and 128-D embedding]
    C --> D[Persistent C++ worker through pipes]
    G[Saved gallery vectors] --> D
    D --> E[LSH or exact search and Max Heap ranking]
    E --> F[Face IDs and cosine scores]
    F --> B
    B --> H[Ranked photos with UNVERIFIED status]
```

Python owns image processing, file mapping and the interface. C++ owns LSH signatures, hash buckets, candidate deduplication, cosine ranking, heap selection, exact search and Union-Find grouping. Person names and query identity labels are never search inputs. The C++ embedding/Face ID contract is dataset-independent; the approved image-selection adapter currently targets CelebA.

| Custom structure | Role | Implementation |
|---|---|---|
| Dynamic Array | Owned, growable storage used throughout the engine | [dynamic_array.hpp](templates/dynamic_array.hpp) |
| Hash Table | Separate-chaining signature lookup and gallery buckets | [hash_table.hpp](templates/hash_table.hpp) |
| Max Heap | Highest-score-first ranked retrieval | [max_heap.hpp](templates/max_heap.hpp) |
| Union-Find | Components from approved co-bucket, cosine-threshold edges | [union_find.hpp](templates/union_find.hpp) |

The required structures are implemented directly, without substituting STL containers. For the actual function call sequence, complexity, ownership and worked examples, read [DSA study notes](docs/DSA_STUDY_NOTES.md), [the viva sheet](docs/DSA_VIVA_QUICK_SHEET.md) and [the architecture](docs/ARCHITECTURE.md).

## Measured LSH versus exact search

These results use **dlib embeddings**. FaceNet functional activation does not rerun or replace this experiment.

The approved reduced experiment uses the full **7,750-photo accepted gallery**, seed **1**, and **100 frozen validation plus 100 frozen test queries**. Each mode uses 20 warm-ups and three timed passes over precomputed query vectors. These are C++ algorithm timings; they exclude image embedding, IPC and rendering.

| K | L | Split | Final Recall@5 | Top-1 overlap | LSH median | Exact median | Speedup |
|---|---|---|---|---|---|---|---|
| 4 | 1 | Validation | 0.594 | 0.640 | 11.000 ms | 16.001 ms | 1.455x |
| 8 | 4 | Validation | 0.854 | 0.870 | 9.428 ms | 16.001 ms | 1.697x |
| 16 | 16 | Validation | 0.848 | 0.890 | 5.999 ms | 16.001 ms | 2.667x |
| 4 | 1 | Test | 0.558 | 0.650 | 8.999 ms | 17.028 ms | 1.892x |
| 8 | 4 | Test | 0.838 | 0.900 | 10.000 ms | 17.028 ms | 1.703x |
| 16 | 16 | Test | 0.850 | 0.910 | 6.004 ms | 17.028 ms | 2.836x |

Recall here measures agreement with **exact embedding neighbours**, not correct-person accuracy. Numbers are rounded from [the measured CSV](results/stage8_reduced_verified_v1/summary.csv). The validation Pareto frontier contains `(8,4)` and `(16,16)` among these three settings; no universally best configuration or measured runtime preference was selected. Example runtime `(4,1)` remains an explicit demo setting.

[Validation chart](results/stage8_reduced_verified_v1/validation.svg) · [Test chart](results/stage8_reduced_verified_v1/test.svg) · [Audit and evaluation gate](docs/STAGE8_GATE.md)

This is a single-seed, three-setting experiment, not the originally proposed 60-index sweep. Small summaries, charts and manifests are tracked. Large raw records and local assets are excluded; reproducing the full audit requires the local raw records or a new run with the documented inputs.

## Local interface

| Address | Purpose |
|---|---|
| `http://127.0.0.1:8000/` | Upload a photo and view ranked images |
| `http://127.0.0.1:8000/docs` | Interactive Swagger API documentation |
| `http://127.0.0.1:8000/health` | Service readiness |
| `POST /search` | Submit an image query |
| `GET /photos/{face_id}` | Display an authorized gallery photo |

The server binds to `127.0.0.1`. Empty normal LSH candidate sets trigger the approved, explicitly flagged exact fallback in the Python service. See [the API guide](docs/RUN_LOCAL_API.md) for request/response details.

## Tests and verification

With the approved environment installed:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q
mingw32-make smoke test-dynamic-array test-hash-table test-max-heap test-union-find test-engine-integration test-search-executor
```

On the prepared machine, the final FaceNet activation regression recorded **257 Python tests: 248 passed, 9 unrelated opt-in skipped, 0 failures**, with the real FaceNet HTTP test enabled. The default original-environment run passed 247 with 10 opt-in skips. See [activation evidence](docs/FACENET_ACTIVATION.md). [The Stage 9 gate](docs/STAGE9_GATE.md) records the optimized C++ checks and real interface tests. Skipped asset-dependent tests are not counted as passes. [The test plan](docs/TEST_PLAN.md) lists individual targets and opt-in requirements.

## Repository guide

```text
cpp/                 C++ search engine, worker and protocol
templates/           Four custom DSA structures
python/              Embedding pipeline, process bridge, service and API
evaluation/          Benchmark collection, audit, summaries and charts
tests/               Python/C++ tests and synthetic fixtures
docs/                Design, decisions, evidence and presentation notes
results/             Small reviewed experiment artifacts
project.example.json Portable configuration template
start.cmd            Local launcher; --check runs readiness checks
```

See [FILE_INDEX.md](FILE_INDEX.md) for the detailed map and [DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for presentation steps.

## Limitations and data use

- Verified Person IDs are absent. Person-level accuracy and validated known/unknown rejection remain blocked. Labels must never be inferred from filenames or predicted clusters.
- Union-Find mechanics are implemented and tested. Dataset-backed groups are unavailable until an explicit grouping threshold is supplied; no threshold or same-person claim was invented.
- The accepted embedding bundle contains 7,750 gallery, 967 validation and 971 test vectors. Preparing it again requires the original 10,000 selected inputs, including images later rejected by preprocessing.
- Runtime support is the tested local Windows setup. Assets and third-party dependencies require separate preparation; cloning alone is insufficient.
- Dataset images, model weights, credentials and personal configuration remain local. Users must obtain assets for their own authorized use under the relevant terms.

Dataset: [Kaggle CelebA source](https://www.kaggle.com/datasets/jessicali9530/celeba-dataset) and [official CelebA project/agreement](https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html). Models: [official dlib models](https://github.com/davisking/dlib-models). Remaining blockers and historical decisions are maintained in [OPEN_QUESTIONS.md](docs/OPEN_QUESTIONS.md) and [DECISIONS.md](docs/DECISIONS.md).
