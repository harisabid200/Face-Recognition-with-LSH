# System Architecture — Approved Decisions and Remaining Contracts

**Follow-on D-126:** Configuration selects legacy dlib or an optional native-128 FaceNet recognizer before startup. Both use the existing dlib detector/five-point landmarks, with separately recorded chip/preprocessing settings. Backend construction and model/gallery validation stay in Python; C++ algorithms and pipes are unchanged. Only the selected recognition runtime is loaded. Existing dlib bundles stay intact; FaceNet bundles are separate. D-127 approved the original model/runtime; real CPU preflight passed in an isolated environment. Full persisted-gallery and real HTTP/API activation passed; see FACENET_ACTIVATION.md. See FACENET_SETUP.md.

## 1. Component boundaries

### Python owns

- Reading approved gallery/query images.
- Approved face detection, alignment and preprocessing.
- Pretrained 128-D embedding inference.
- Offline gallery export.
- Python application service orchestration.
- Persistent C++ process lifecycle/client and IPC transport.
- FastAPI routes and Swagger UI.
- Mapping returned Face IDs/cluster member IDs to local gallery image references.
- Running the experiment driver and generating tables/charts from C++ results (not reimplementing search).

### C++ owns

- Importing and validating gallery records.
- Custom Dynamic Array, Hash Table/buckets, Max Heap and Union-Find.
- Hyperplane generation/loading, signatures and LSH index construction.
- Candidate bucket retrieval and deduplication.
- Cosine scoring, Max Heap ranking and result metadata.
- Exact/brute-force search.
- Union-Find grouping/clustering under the approved pair/union rule.
- Search work counters and algorithm-only timings.

Python must not implement a second LSH, cosine-ranking or exact-search engine. The approximate and exact identification paths execute in C++.

**Stage 1 image pipeline contract (D-035/D-036):** Python will use official dlib 20.0.1 with its frontal detector, five-point landmark model and pretrained 128-D ResNet descriptor model. Load images as RGB; detect exactly one face, align its landmark shape with `get_face_chip(size=150, padding=0.25)`, then compute one descriptor with no random jitter. Gallery and runtime query images follow the identical path. Reject and record unreadable/corrupt, no-face, multi-face, landmark/model-failure and wrong-dimension/non-finite cases. The model and package have been selected, not installed or empirically validated; Stage 4 must verify actual output shape and environment compatibility.

Sources for the selected specification: [dlib's official Python face-recognition example](https://github.com/davisking/dlib/blob/master/python_examples/face_recognition.py), [dlib Python API](https://dlib.net/python/index.html), [official model files](https://github.com/davisking/dlib-models), and [official dlib 20.0.1 source distribution](https://pypi.org/project/dlib/20.0.1/). These sources support the intended model/API; they are not evidence of a successful local build or inference.

The C++ search/index/grouping logic operates on the approved 128-D gallery and query contract rather than CelebA filenames or CSV columns. The selected project dataset remains CelebA; Python's approved input/export boundary supplies generic Face IDs and embeddings to C++. Verified Person IDs, if supplied later, remain outside prediction and are joined for validation/evaluation only. Without them, the search and predicted grouping paths can be tested, but person-level correctness and rejection confidence cannot be validated.

## 2. Offline gallery flow

1. Python reads the approved CelebA subset and any verified, approved identity annotations; label-dependent work remains blocked if annotations are absent.
2. Python applies the same approved face detector/preprocessing/model intended for query images.
3. Python creates one 128-D embedding for each valid image and retains Face ID plus Person ID metadata only where verified; Person ID stays outside prediction input.
4. Python writes the D-038 versioned gallery CSV containing opaque Face IDs and 128-D vectors, while retaining source/image references and optional verified Person IDs separately.
5. C++ imports and validates the gallery records.
6. C++ stores embeddings/records using custom structures and builds the configured LSH index. The gallery/index is retained for subsequent queries.

Identity labels are needed for person-level evaluation, known/unknown identity splits, rejection validation and ground-truth cluster assessment. They are not needed for explicitly approved image embedding, LSH/exact search, IPC or neighbour-recall tasks. They must not drive predicted search or Union-Find cluster membership. Without labels, a predicted component cannot be called a verified same-person group.

## 3. Runtime flow

1. User opens local FastAPI Swagger UI at `/docs` and uploads a query image.
2. FastAPI validates request/file shape and calls the Python application service.
3. Python service decodes image, detects/selects face according to approved policy, applies the same preprocessing/model, and validates exactly 128 finite floats.
4. Python sends only the query vector and allowed search options to the persistent C++ process. Never include query Person ID.
5. C++ hashes the query against each table, reads exact matching buckets, deduplicates candidates, computes cosine similarity and ranks via custom Max Heap.
6. C++ returns ranked face/cluster identifiers, similarity and counters in the agreed response protocol.
7. D-052 makes the Python application service the confidence owner. It resolves ranked Face IDs through its local manifest, uses an explicitly flagged exact fallback when a normal LSH result is empty, and returns `UNVERIFIED` with unconfirmed candidates when labels cannot support validation. A future confident identification may return `identified_group`; an unlabeled predicted component is only `candidate_group_unverified`.

D-052 fixes the service decision owner and empty-LSH-candidate exact fallback for normal application searches, while preserving raw LSH benchmark observations. A raw cosine score must not be presented as a calibrated probability. Validation of confident/unknown outcomes still needs both in-gallery and out-of-gallery verified identities; Person IDs remain evaluation/validation metadata, never search-request input.

D-053 approves Swagger JSON with local photo URLs and `GET /photos/{face_id}`. D-114 later approves a minimal local photo page that consumes those same endpoints without adding search logic or a frontend framework.

## 4. Persistent process + pipes (approved)

- Python starts the C++ executable once for a running application session.
- C++ reads D-039 versioned counted ASCII lines from stdin and writes the corresponding counted result/`ERROR` lines to stdout, using one outstanding request ID at a time.
- Diagnostic/log output must go to stderr, never stdout.
- First message must establish readiness only after gallery import/index initialization has succeeded.
- Subsequent sequential requests reuse the existing gallery/index; do not restart/rebuild per query.
- Python validates response framing, handles process exit and rejects malformed responses.
- Gallery data is transferred offline via the agreed file contract. Query embeddings are sent over the pipes as individual runtime requests.
- D-039 fixes framing, field grammar, a 4,096-byte line limit, request correlation and sequential processing. D-040 fixes configurable 300-second startup and 60-second search defaults, no retry of a failed query, and fresh-worker startup before a later request. D-043 fixes algorithm timing; D-053 requires explicit startup gallery/K/L/seed with optional tau and argument-list launching. D-086 fixes the CLI spellings `--gallery`, `--k`, `--l`, `--seed`; D-087 adds optional `--tau` with a caller-verified `--gallery-key` digest before transactional grouping/READY. SEARCH framing and Python ownership follow in separate bounded tasks before the final contract is claimed.
- pybind11/ctypes/direct bindings are not used in the current architecture.

## 5. FastAPI/local interaction (approved)

- FastAPI is a thin local interaction layer over the Python application service.
- D-053 fixes `GET /health`, `POST /search`, `GET /photos/{face_id}`, the Swagger upload/result schema and typed status/error mapping in `docs/DATA_CONTRACT.md`.
- Swagger UI at `/docs` remains available for upload and JSON inspection. D-114's visual page at `/` submits to the same `/search` API and shows returned `/photos/{face_id}` images directly.
- D-113 serves pinned Swagger JavaScript/CSS and the favicon locally; the browser does not need a remote asset host to load `/docs`.
- Bind to `127.0.0.1` only. No cloud, remote exposure, authentication, database or React.
- FastAPI must not import/implement C++ DSA algorithms; it calls application-service functions only.

## 6. Development sequence (user-approved)

1. Standalone C++ engine: structures and algorithm paths testable without Python/FastAPI.
2. Python embedding pipeline: gallery and query embeddings from images.
3. Python/C++ integration: offline import plus persistent IPC query vector exchange.
4. Python application service: coordinate embeddings, IPC and image references.
5. FastAPI: local endpoints and Swagger UI.
6. End-to-end tests through the interface.
7. Dataset-backed K/L trade-off report and Union-Find group evaluation, with precomputed query embeddings.

Detailed gates are in `docs/STAGES.md`.

## 7. Fair evaluation architecture

For each approved K/L configuration, use the same fixed gallery and precomputed query vectors for both LSH and exact search. The C++ executable performs both paths. Time only C++ algorithm work for the principal LSH-vs-exact comparison. Keep Python embedding inference, process startup, API upload and serialization/IPC time separately. Capture query latency, candidate count, cosine comparisons, build time and memory where measurable. Produce raw records, summary tables and charts.

## 8. Failure boundaries

Test and define behavior at each boundary: missing identity labels, unreadable image, no face, multiple faces, non-128 output, NaN/infinite values, malformed gallery record, invalid/truncated IPC request, C++ process exit, malformed response, no candidate bucket, zero norm, absent cluster, and missing photo path. Open policies are listed in `docs/OPEN_QUESTIONS.md`; do not silently decide them.
