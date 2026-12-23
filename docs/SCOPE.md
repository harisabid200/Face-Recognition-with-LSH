# Scope and Scope Control

## Required scope

1. Use the user-selected Kaggle CelebA source (`jessicali9530/celeba-dataset`, resource/version `29561/37705`) as a sliced/subset gallery. Inspect actual files and verify identity metadata and use terms before using labels.
2. Use pretrained 128-D face embeddings; do not train or fine-tune a model.
3. Python handles gallery/query image decoding, approved face detection/alignment/preprocessing and embedding extraction.
4. C++ performs all identification/search and clustering algorithms.
5. Implement custom project structures under root `templates/`: Dynamic Array, Hash Table/buckets, Max Heap and Union-Find.
6. Implement random-hyperplane LSH with configurable K hyperplanes/bits per table and L independent tables, using the confirmed sign rule.
7. Retrieve exact-signature buckets, merge/deduplicate candidates, rank by cosine similarity with custom Max Heap.
8. Implement exact/brute-force search across the entire gallery as baseline.
9. Implement Union-Find clustering and return a group of gallery photos on confident identification. Pair/union semantics must be explicitly approved before coding.
10. Run a reproducible K/L sweep against exact search using precomputed query embeddings and the same gallery/query set.
11. Measure/display recall and person-identification quality, speed, speedup, candidate counts, cosine comparisons, build time and memory where measurable.
12. Produce raw observations, run manifest, summary tables, charts and a written interpretation.
13. Integrate Python and C++ using offline gallery import and a persistent C++ process with stdin/stdout pipes.
14. Build a Python application service that coordinates embedding, C++ requests and result-photo mapping.
15. Provide a local FastAPI interface and interactive Swagger documentation (`/docs`). D-114 also approves a minimal visual photo page at `/` using the same API. FastAPI must not contain DSA/search logic.
16. Run the entire system locally only; use loopback and no remote/cloud deployment.
17. Maintain Markdown progress, decisions, tests, acceptance evidence and results provenance.
18. Support unknown-person queries: validate a confidence/rejection criterion with verified known and unknown identities when labels exist; show ranked closest available gallery candidates even on rejection, explicitly mark them unconfirmed, and never call cosine a calibrated probability. D-052 fixes a separately flagged exact fallback for empty normal LSH candidates and `UNVERIFIED` behavior without labels. Numeric confidence calibration remains blocked until valid identity annotations and an approved identity-aware split exist.

**Label boundary:** Person IDs are required only for identity-dependent tasks: identity-aware known/unknown splits, person accuracy, false-identification/rejection validation and ground-truth cluster quality. Explicitly approved label-independent work (custom structures, embeddings, search/IPC and exact-neighbour K/L comparison) may proceed within its existing stage gates. Missing labels do not remove the identity-dependent requirements from the final project.

**Dataset boundary:** The 128-D search engine and predicted grouping contract are dataset-independent and accept gallery/query records with or without optional verified identity metadata. This project still uses the user-selected CelebA subset; supporting an additional dataset source or implementing its adapter is not approved by this statement.

## Approved architecture boundaries

- **Python:** image/embedding pipeline, application-service orchestration, FastAPI, experiment orchestration/report presentation only.
- **C++:** custom structures, LSH, candidate retrieval/deduplication, cosine ranking, Max Heap, exact search, Union-Find clustering and algorithmic counters.
- **IPC:** persistent C++ subprocess with stdin/stdout pipes. No pybind11/ctypes/direct binding in current scope.
- **UI:** FastAPI Swagger UI remains available at `/docs`; D-114 approves a minimal local photo page at `/` for direct image viewing. No React or broader frontend is approved.

## Out of scope unless explicitly approved

- Training/fine-tuning/creating an embedding network.
- Third-party vector database, ANN library or prebuilt LSH implementation.
- STL containers/algorithms replacing required custom DSA structures.
- Other ANN algorithms (HNSW, IVF, PQ etc.).
- Live camera/video/CCTV/multi-camera processing.
- Full production web/mobile/desktop application, authentication/accounts, remote hosting/cloud, remote database or managed storage.
- Additional datasets or mixing sources.
- Face attributes, gender/age/emotion classification, tracking or unrelated analytics.
- Direct bindings such as pybind11/ctypes for Python/C++ in this implementation.
- A frontend beyond D-114's minimal local photo page. The API returns an identified group only on confident identification and ranked unconfirmed closest candidates otherwise.
- Any feature not traceable to the problem statement, FR/NFR or explicitly approved interaction/evaluation requirements.

## Scope-change protocol

If a new feature/dependency/algorithm/service is proposed:

1. Stop before implementing.
2. Identify the requirement it serves.
3. Present the smallest in-scope alternative.
4. Explain costs, benefits, tests, complexity and timeline impact.
5. Ask for explicit approval/rejection.
6. If approved, append a dated decision and update scope, requirements, architecture, stages, acceptance and tests.

Silence and common practice are not approval.
