# Project Context

**Follow-on D-126:** The user requested implementing an additional configuration-selected FaceNet backend with native 128-D output, separate persisted gallery and functional end-to-end tests. Dlib stays the working default. This extends the earlier dlib-only recognition choice; it does not change the dataset, C++ engine, local-only interface, identity-label boundaries or historical results. The recommended dlib detector/alignment is reused. D-127 approved the runtime/model and real CPU preflight passed; full activation evidence is maintained separately; see FACENET_SETUP.md.

Status labels: `CONFIRMED`, `OPEN`, `PROPOSED`, `BLOCKED`. Only confirmed decisions and accepted decision-log entries are implementation authority.

## 1. Original problem statement (user supplied)

> Given a face image, identify the person from a gallery. Use pretrained embeddings (128-d from dlib/FaceNet) on a dataset such as LFW or a class-made dataset. Extract the vectors offline in Python, then run all the identification logic in C++/Java. Approximate search using random-hyperplane LSH buckets stored in hash tables.
>
> Data structures: Multiple hash tables with bit-signature keys, a heap for re-ranking candidates, and a union-find or graph structure to cluster the same person across photos.
>
> Analysis: Trade-off of speed against recall as the number of tables and bits changes, compared with exact search.

## 2. Project objective and expected output

- **Project — CONFIRMED:** Scalable Face Recognition Using Smart Hashing (DSA course project).
- **Task — CONFIRMED:** Given one query face photo and a gallery, identify the person and return that person's gallery photo group when confidence permits. If confidence fails, explicitly report no confident identification and still show ranked closest available candidates as unconfirmed.
- The output must not stop at a single nearest face record. The group is expected to be represented by Face IDs/image references and, subject to UI clarification, displayed as a collection.
- **Ground-truth separation — CONFIRMED RULE:** Verified dataset Person IDs, when available, are retained for evaluation/validation only. The algorithm predicts from embeddings and may not use query truth to search or construct predicted clusters. Explicitly approved label-independent work needs no Person ID.

## 3. Dataset and labels

- **Dataset choice — CONFIRMED:** A sliced/subset of CelebA.
- **User-provided source — CONFIRMED:** Kaggle `jessicali9530/celeba-dataset`; Google storage resource/version identifiers `29561/37705`. Canonical landing page: https://www.kaggle.com/datasets/jessicali9530/celeba-dataset . Do not store the temporary signed URL/query signature in docs or logs.
- **Stage 0 extracted-directory finding:** The user-supplied path `C:\Users\DELL\Downloads\archive` contains 202,599 aligned JPEGs and the four reported CSV annotations, but no Person ID mapping among its extracted files. The original ZIP was not supplied for inspection. D-037 subsequently approved a deterministic 10,000-image label-independent slice; see `DATASET_VALIDATION.md` for its checksums.
- **User-reported entries:** `list_attr_celeba`, `list_bbox_celeba`, `list_eval_partition`, `list_landmarks_align_celeba`. The user did not report `identity_CelebA.txt`; this does not establish that the extracted directory lacks it.
- **Official identity metadata — IMPORTANT:** The official CelebA page lists “Identities Annotations” separately and says face identities are released upon request for research purposes. The official page also limits dataset use to non-commercial research and restricts redistribution. See https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html .
- **Label-dependent requirement (D-021):** Every image used for identity-aware known/unknown splits, person accuracy, rejection/false-identification validation or ground-truth cluster evaluation must map to a valid, verified Person ID. Those tasks remain blocked without annotations. Explicitly approved label-independent image/embedding, C++ engine and neighbour-recall work may proceed at their normal stage gates.
- D-026/D-027 and D-042 approve the label-independent face-embedding/LSH-vs-exact nearest-neighbour path using Face IDs. Union-Find can form predicted groups under D-046..D-050, but group quality cannot be validated against true identities without labels.
- Never infer, generate or fabricate Person IDs from filenames/order, attributes, partitions, embeddings, visual appearance or clusters; do not automatically fetch an unofficial label mirror. D-037 fixes the label-independent 10,000-image selection and image-disjoint split; accepted embedding counts, identity counts, label source, identity-aware split and terms assessment remain open until the relevant later stage.

## 4. Language responsibilities and architecture

- **Python — CONFIRMED:** Gallery and query image loading, detection/alignment/preprocessing and pretrained embedding extraction. Embedding output is exactly 128 finite floats. Python also hosts the application service and FastAPI interaction layer.
- **C++ — CONFIRMED:** All DSA identification/search/clustering logic: custom gallery record storage, random-hyperplane signatures, LSH tables/buckets, candidate retrieval and deduplication, cosine scoring, custom Max Heap, exact/brute-force search, and Union-Find clustering.
- **Dataset independence — CONFIRMED:** C++ consumes the approved 128-D Face ID/embedding contract, not CelebA-specific filenames or annotation columns. It can search and form predicted components without Person IDs. Verified labels may be added later for evaluation; the course project's selected data source remains CelebA.
- Python may orchestrate K/L runs, collect C++ counters/results and generate tables/charts; it must not implement a duplicate LSH/exact identification engine.
- Java is not selected; do not add a Java implementation.

## 5. User interaction and local runtime

- **CONFIRMED:** Local FastAPI backend with FastAPI's interactive Swagger documentation at `/docs` as the initial interface.
- **D-114 APPROVED:** A minimal local visual search page at `/` now displays candidate photos and separately marked group photos through the existing API; Swagger remains available.
- FastAPI receives an image upload and passes the request to a Python application service.
- The Python service calls the image/embedding pipeline and a C++ process client.
- **CONFIRMED:** Persistent C++ executable process with stdin/stdout pipes. C++ is started once, loads the gallery and constructs/loads its index once, then handles sequential search requests. Python sends query vectors; C++ sends structured results/counters.
- Standard output is reserved for framed protocol messages; diagnostics go to standard error.
- **CONFIRMED:** Local-only. Bind FastAPI to loopback (`127.0.0.1`); no remote deployment/cloud.
- Direct bindings (pybind11/ctypes) are not in the current plan.
- **D-039/D-040 APPROVED:** Versioned counted ASCII stdin/stdout protocol, request IDs, single outstanding request, configurable 300s startup/60s search deadlines and no-retry/later-request restart policy. D-053 approves complete Swagger JSON and manifest-backed local photo URLs; D-114 later approves the minimal local page displaying those URLs.

## 6. Embeddings and image handling

- **Dimension — CONFIRMED:** d=128 values per face embedding.
- **Model type — CONFIRMED:** Pretrained only; no training/fine-tuning.
- **APPROVED by D-035/D-036:** official `dlib` 20.0.1 source package with pretrained `dlib_face_recognition_resnet_model_v1.dat` (128-D), dlib frontal detector and `shape_predictor_5_face_landmarks.dat`. Package/weight files have not been installed or downloaded; Stage 4 will verify hashes and actual output.
- **APPROVED by D-035:** RGB decode; exactly one detected face; dlib five-point alignment via `get_face_chip` at 150×150 pixels and padding 0.25; descriptor inference without random jitter. No additional image normalization is selected.
- Gallery and runtime query must use identical approved preprocessing/model/version.
- **APPROVED by D-035/D-053:** reject no-face, multiple-face, corrupt/unreadable-image, landmark/model-failure and non-128/non-finite output with recorded reasons and typed API errors.

## 7. Gallery identities and split

- Gallery search record always includes stable Face ID and 128-D embedding; verified Person ID is retained separately for identity-dependent evaluation when an approved annotation is available.
- Query image must be distinct from gallery images.
- A query's true Person ID, when available, is held by the evaluation harness only and never sent to C++.
- A closed-set split (query identities appear in gallery through different photos) is required for known-person Top-1 accuracy. An out-of-gallery identity set is also needed to validate rejection and false identifications. Without verified Person IDs, image-level nearest-neighbour recall can still be measured if approved, but person accuracy, ground-truth cluster quality and known/unknown evaluation are unavailable.
- D-037 fixes the image-disjoint label-independent slice/split. A future valid identity-mapping source and identity-aware split remain open; the user currently has no labels.

## 8. LSH contract

- `K` = number of independent random hyperplanes/bits per table; `L` = number of independent tables.
- Each table must have its own independent K hyperplanes.
- For vector x and normal w, compute `dot = x · w`.
- **Sign rule — CONFIRMED:** `< 0` => bit 0; `>= 0` => bit 1 (zero maps to 1).
- Concatenate bits in a fixed documented order to form the key.
- Each custom hash-table key points to a bucket of face-record references/indices.
- Query each table's exact matching bucket, merge candidates, deduplicate Face IDs, cosine-score candidates and rank with custom Max Heap.
- No neighboring-bucket probing or fallback is performed inside raw C++ LSH search. D-052 separately approves a Python application-service EXACT request when a normal LSH search returns no candidates; raw LSH benchmark results remain unchanged.
- D-041 approves independent `N(0,I_128)` normals using the named C++ generator, caller-supplied 64-bit seed, table/hyperplane/component draw order and bit-j packing. This is theoretically appropriate for cosine LSH, not a measured claim of optimality for this slice.
- D-031 approves an owned packed-bit key that supports more than 64 bits and a separate-chaining collision policy. D-042 fixes benchmark K/L grid and seeds; D-052 fixes explicit exact fallback for an empty normal LSH candidate set while preserving raw benchmark results.

## 9. Ranking and exact baseline

- Cosine similarity ranks candidates.
- C++ custom Max Heap performs the re-ranking.
- Exact baseline compares each query against every gallery embedding in C++.
- Both result paths must use identical gallery/query vectors, score semantics and tie policy.
- D-050 uses the top-ranked gallery Face ID's complete raw Union-Find component, excluding Person IDs from prediction. D-052 returns an identified group only on validated confidence; without labels it returns `UNVERIFIED`, closest candidates and any separate unverified candidate group. A rejected result has the exact no-confident-match message in `DATA_CONTRACT.md` and no identified group.
- D-032 fixes face-level ranking at greater finite cosine score first, then smaller frozen-gallery record index on exact ties. D-051 fixes shared 128-D double cosine and numeric errors; D-052 fixes service-owned rejection and explicitly flagged exact fallback for empty normal LSH results; D-053 fixes API r default/limit. A validated known/unknown criterion still requires verified in-gallery/out-of-gallery validation truth, never final-test tuning. Raw cosine is not a probability.

## 10. Required custom DSA

- Implement under root `templates/`: own Dynamic Array, Hash Table/bucket storage, Max Heap and Union-Find.
- User explicitly rejects relying on STL containers as substitutes (Dynamic Array instead of `std::vector` is the given example).
- Do not wrap STL containers. D-029 records the approved non-container C++ facility allowlist; any unlisted standard-library or C file/memory API requires explicit approval before use.

## 11. Mandatory K/L trade-off experiment

- Vary both K and L over D-042's full K={4,8,12,16} × L={1,2,4,8,16} grid with seeds {1,2,3}: 60 indexed runs.
- Use precomputed held-out query embeddings and one frozen gallery for every configuration and the exact baseline.
- For each configuration, build the index; query all approved embeddings; record per-query and aggregate measures.
- Distinguish approximate-neighbour recall from actual person-identification accuracy.
- Required measures: D-042 Candidate Recall@5, final LSH Top-5 overlap and Top-1 neighbour overlap with exact; Top-1 Person-ID accuracy only when verified labels exist; C++ query time, speedup against exact, unique candidate count, cosine comparisons, index build time and memory where reliable/measurable.
- Raw observations, reproducibility manifest, summary tables, recall-vs-time/speedup plots, K/L recall and latency charts, and written interpretation are required.
- Image embedding, FastAPI upload and IPC overhead must not contaminate algorithm-only search timing; report end-to-end time separately if useful.
- D-042 fixes the K/L grid, three seeds, benchmark r=5 and use of every accepted query from the frozen validation/test selections. D-043 fixes 20 warm-ups, three passes, C++ timing boundaries, median/p95 summaries and build-time boundary. D-044 fixes nearest-rank p95, median-ratio speedup, accounted C++ storage and ascending K/L/seed run order. D-045 fixes validation Pareto reporting without invented numeric performance targets and the optimized-build/preflight rule; a single runtime default preference remains open.

## 12. Union-Find clustering

- **Structure — CONFIRMED:** Custom Union-Find (not Graph).
- **User output — CONFIRMED:** Return a group of gallery photos when the person is confidently identified; otherwise show ranked closest available candidates as unconfirmed.
- **D-046/D-047 edge rule:** enumerate canonical distinct gallery-index pairs co-occurring in one built LSH index's buckets; deduplicate with a custom structure, score each once with the same 128-D cosine as search and union only finite scores `>=` configurable tau. Bucket collision alone never joins; Person IDs never create edges. Rebuild predicted components if K/L/seed changes. Pairs never co-occurring cannot be joined by this source.
- **D-048 unlabeled threshold path:** require explicit finite tau in `[-1,1]` to build predicted, unverified groups; record tau with gallery/K/L/seed. Missing tau leaves search available and grouping unavailable with a reason. Identity-aware calibration needs valid labels, an approved validation split and separate objective/metric approval.
- **D-049 build lifecycle:** after a static accepted gallery's LSH index is built, build complete components once if tau is supplied; key by gallery manifest/K/L/seed/tau and rebuild from singleton state on any change. No partial component set is published.
- **D-050 raw query group:** for LSH or exact results, select the complete component of the top-ranked gallery Face ID and return all members once in frozen gallery-index order; never insert the query into Union-Find. No hit or missing tau yields zero members with an application-layer reason; a corrupt component for a valid hit is an error. Unlabeled groups remain predicted/unverified.
- **D-051..D-053 completion, D-114 display:** requested component-build failure prevents `READY`; unlabeled component-size statistics remain available while pairwise truth metrics are blocked without labels. Python service owns confidence, shows only an unverified candidate group without labels and uses an explicit exact fallback for empty normal LSH results. Swagger JSON and the minimal local page show complete groups through safe photo URLs; the page does not assign identity.
- **Open label-dependent semantics:** a verified identity source, identity-aware split, numeric confidence/tau calibration objective and held-out truth assessment.
- Union-Find is transitive: A-B and B-C can put A and C in the same component even if direct A-C similarity is low. This must be considered and tested.
- Person IDs are ground truth for evaluating clusters, not cluster-building input.

## 13. Complexity context

Slide-level query shorthand was `O(L*K*d + c + c*d + c log c)`, where d=128 and c=unique candidates. The implementation-level expression must be derived from actual dedup and heap operations. Exact cosine scan is Θ(n*d) similarity work; report full ranking costs separately.

## 14. Explicitly not selected / not permitted without approval

The future identity annotation source and identity-aware split, numeric identity-aware confidence/tau calibration and held-out truth assessment, actual final benchmark machine/toolchain suitability and a single measured runtime K/L preference remain open. D-028/D-029 approve initial C++ tooling/facilities; D-030/D-031/D-032/D-034 approve four custom-structure primitive contracts; D-035/D-036 approve the dlib model/pipeline/source-build specification; D-037 approves the label-independent slice; D-038 approves offline CSV/Face IDs; D-039/D-040 approve counted pipe framing/lifecycle; D-041 approves Gaussian hyperplanes; D-042..D-045 approve the full benchmark protocol; D-046..D-050 approve raw Union-Find grouping; D-051 fixes cosine/clustering failure/metrics; D-052 fixes service confidence/unverified/fallback; D-053 fixes the local API/photo/error contract. No alternative ANN method, ML training, React frontend, database, cloud deployment or direct language binding is approved.
