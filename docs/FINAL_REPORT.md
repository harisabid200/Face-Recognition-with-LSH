# Scalable Face Recognition Using Smart Hashing

**Follow-on native-128 FaceNet (D-126/D-127, 2026-12-26):** The optional configuration-selected FaceNet recognizer is activated alongside default dlib. It uses the same dlib detector/five-point alignment with its own chip160/prewhitening path, an isolated TensorFlow 2.21.0 CPU environment and separately persisted 7,750/967/971 vectors from the same full frozen source selection. Real local HTTP search/photo tests passed. C++ algorithms and 128-D IPC are unchanged. All benchmark tables in this report remain **dlib** results; no FaceNet quality/speed comparison or calibrated person identification is claimed. See [activation evidence](FACENET_ACTIVATION.md) and [setup](FACENET_SETUP.md).

## Project result and evidence

The implementation searches a local gallery from an uploaded face photo and displays ranked gallery images. Python extracts a fresh pretrained 128-dimensional dlib descriptor for the query. A persistent C++ worker retrieves and ranks gallery Face IDs using either random-hyperplane LSH or exact search. Four custom C++ structures support the engine: Dynamic Array, Hash Table/buckets, Max Heap and Union-Find.

The project currently provides **label-independent face-neighbour retrieval**. Verified identity annotations are absent. Therefore a returned neighbour is unconfirmed, person accuracy and validated unknown-person rejection remain blocked, and the live service returns `UNVERIFIED`. A cosine similarity is not an identity probability. This limitation also applies when a query resembles a returned photo very closely.

Final acceptance evidence belongs in [the Stage 8 gate](STAGE8_GATE.md) and [the Stage 9 gate](STAGE9_GATE.md). Those gate records determine which final checks have actually passed; this report does not replace their measured results.

## Architecture and data flow

| Component | Responsibility |
|---|---|
| Python image pipeline | Decode RGB, detect exactly one face, obtain five landmarks, align a 150-pixel face chip with padding 0.25, and extract one 128-D dlib ResNet descriptor without random jitter. |
| Offline artifacts | Persist accepted gallery and query vectors, stable Face IDs, image-reference audit, split provenance and rejection reasons. |
| C++ engine | Import gallery, build LSH tables, deduplicate bucket candidates, compute cosine scores, rank with a Max Heap, run exact search and build optional predicted Union-Find components. |
| Python service | Own worker lifecycle, validate pipe messages, map Face IDs to gallery photos and apply the approved unverified/confidence response policy. |
| Local FastAPI | Offer the visual photo page at `/`, Swagger at `/docs`, upload search, health and gallery-photo endpoints. |

Gallery embeddings are imported offline. At runtime only the query vector and approved request fields cross stdin/stdout pipes. C++ retains its gallery/index across sequential requests. Query truth, Person IDs and image paths are not search inputs. The API binds to `127.0.0.1`; the approved interface has no database, model training or cloud deployment.

The gallery and query preprocessing are identical. Corrupt images, no-face images, multiple-face images, model errors and invalid descriptors have recorded failure paths. The API gives closest candidates for successful unverified searches. An empty normal application LSH result can trigger a separately flagged exact fallback; raw benchmark LSH does not silently fall back.

## Dataset and persisted embeddings

The selected source is the user-supplied Kaggle CelebA release `jessicali9530/celeba-dataset`, storage resource/version `29561/37705`. The frozen image-disjoint selection contains 8,000 gallery, 1,000 validation and 1,000 final-test paths. The completed preprocessing run accepted **7,750 gallery, 967 validation and 971 test descriptors**, totaling **9,688** persisted vectors. The 312 rejected images were not replaced. See [the full preprocessing record](STAGE4_DATA_RUN.md) for rejection counts, model hashes and artifact hashes.

The C++ contract uses opaque Face IDs and 128 finite values, independent of CelebA filename conventions. Verified labels could later be joined as evaluation metadata after source/coverage validation. An additional dataset adapter remains outside the approved implementation.

The original directory inventory was 202,599 images. The later user-approved quarantine left the 9,688 accepted photos in place and moved unused/rejected photos outside that directory. Saved vectors remain reusable; launching the application does not repeat gallery embedding inference.

## Algorithms and custom structures

Each of `L` tables contains `K` independently drawn Gaussian hyperplanes. A query's dot sign with each hyperplane determines one packed signature bit: a negative dot yields 0, otherwise 1. The table uses exact signature matching. Candidate indices from matching buckets are merged with an epoch-stamp array, then each unique candidate is cosine-scored once. A bottom-up custom Max Heap returns the top `r`, breaking equal-score ties by frozen gallery index. Exact search scores every gallery vector with the same cosine and ranking implementation.

| Structure | Implementation and cost |
|---|---|
| Dynamic Array | Owned raw contiguous allocation; checked growth; amortized O(1) append, O(n) growth/copy and O(1) indexing through `get`. |
| Hash Table | Owned slot array and chained nodes containing packed signatures and custom bucket arrays; expected constant bucket lookup for fixed signature width under suitable distribution, with linear chain worst case. |
| Max Heap | Custom array storage, O(c) bottom-up construction from c scores, and O(log c) extraction. |
| Union-Find | Custom parent/size arrays, path compression and union-by-size; deterministic equal-size tie rule; amortized O(alpha(n)) operations. |

With dimension `d=128`, `B` visited bucket entries, `c` unique candidates and requested output `r`, expected LSH query work is `O(L*K*d + B + c*d + c + min(r,c)*log(c+1))`, excluding collector initialization and rare epoch reset. Exact search costs `O(n*d + n + min(r,n)*log(n+1))`. Index signature construction costs `O(n*L*K*d)`, plus hash-table insertion work. LSH is not guaranteed faster for every gallery or K/L setting. Full implementation bounds and collision cases are in [COMPLEXITY.md](COMPLEXITY.md).

Union-Find candidate edges come from deduplicated co-bucket gallery pairs. A pair joins only if cosine reaches an explicit finite threshold tau. Components are built transactionally from singleton state and rebuilt when their gallery/index/threshold key changes. The query is never inserted into the gallery. Transitive chain merges are structurally tested. No dataset tau was supplied, so real grouping assessment remains blocked under D-119; this report makes no same-person cluster claim.

## Reduced evaluation approved by the user

The final reduced experiment compares three paired settings, `(K,L)=(4,1),(8,4),(16,16)`, on validation and test: **six setting/split rows**. It uses seed 1, the first 100 accepted frozen queries in each split and the complete accepted 7,750-vector gallery. Each mode/configuration warms 20 queries and runs three timed passes. Exact truth and timing are measured once per split and reused. This reduced study replaces the earlier full grid for the approved delivery; it does not estimate variation over three seeds or isolate independent K and L effects.

C++ timing covers search algorithm work, excluding image/model work, IPC, formatting and photo-group expansion. Query timing summaries use each query's three-repeat median, then the split median and nearest-rank p95. Speedup is exact split median divided by LSH split median. Candidate Recall@5 uses a complete additional untimed candidate census; Final Neighbour Recall@5 and Top-1 neighbour overlap compare ranked Face IDs against exact search. These metrics describe neighbour retrieval, not person accuracy.

Accounted C++ storage reports owned capacities for index components, gallery slots and query scratch separately. It excludes allocator/alignment overhead, opaque string allocations and process RAM. The final gate must identify the raw files, run manifest, source/binary hashes, measured tables and chart regeneration commands. Earlier aggregate-only demonstration tables and interrupted raw runs are historical partial evidence and must not be combined with the final run.

Use [the Stage 8 evidence](STAGE8_GATE.md) for final measured values and artifact locations. No universal runtime default is selected by this report, and final-test observations must not tune a preference or rejection threshold.

## Limitations and remaining blocked outcomes

- Missing verified Person IDs block person Top-1 accuracy, identity-aware known/unknown splits, false-identification/rejection calibration and ground-truth cluster quality.
- Missing explicit tau blocks dataset-backed predicted groups. Synthetic group fixtures establish mechanics and response behavior only.
- A 100-query/split, single-seed experiment provides a bounded comparison of three paired settings; it supports no full-grid or general scaling claim.
- Faces that never share an LSH bucket cannot be joined under the approved grouping rule. Transitive unions can join endpoints that were not directly compared.
- The application accepts one detected face per image. The selected data source, local assets and approved dependencies must be available to run a real demo.

## Reproduction and demonstration

Follow [DEMO_GUIDE.md](DEMO_GUIDE.md) to start the photo interface, upload an image, inspect Swagger and close the server. Follow the final gate's exact commands to regenerate measured results. Preserve raw observations and manifests; do not reconstruct measurements from rounded table values. The stage gate records distinguish passed tests, opt-in skips and blocked identity outcomes.

## AI assistance declaration

Codex and OpenCode, including the user's DeepSeek-assisted OpenCode work, materially assisted project planning, specifications, implementation, debugging, test design, reviews, evaluation tooling and documentation. Agent review and automated tests were used, but do not remove the student's responsibility to understand, verify and explain the submitted code and results. This work should not be represented as entirely manually written. The student must adapt this declaration to the institution's actual disclosure requirements; no institutional policy compliance is asserted here. See [AI_AND_CHANGE_CONTROL.md](AI_AND_CHANGE_CONTROL.md).

## Source provenance

The following existing project references describe the selected data, pretrained model and algorithm foundations. They are not substituted for local execution evidence or a new verification of licensing/terms.

- Liu et al., *Deep Learning Face Attributes in the Wild* (ICCV 2015), [CelebA project](https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html), and the [user-selected Kaggle release](https://www.kaggle.com/datasets/jessicali9530/celeba-dataset).
- [dlib official Python face-recognition example](https://github.com/davisking/dlib/blob/master/python_examples/face_recognition.py), [model repository](https://github.com/davisking/dlib-models) and [official 20.0.1 source distribution](https://pypi.org/project/dlib/20.0.1/).
- Charikar, *Similarity Estimation Techniques from Rounding Algorithms* (STOC 2002), [DOI](https://doi.org/10.1145/509907.509965).
- [Python subprocess documentation](https://docs.python.org/3/library/subprocess.html) and [FastAPI upload documentation](https://fastapi.tiangolo.com/tutorial/request-files/).

Additional provenance and the distinction between selected and unselected alternatives are in [REFERENCES.md](REFERENCES.md).
