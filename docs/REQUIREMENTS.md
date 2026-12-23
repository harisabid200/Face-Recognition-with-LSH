# Requirements

Status: `CONFIRMED`, `OPEN` or `PROPOSED`. Confirmed user decisions are recorded in `DECISIONS.md`.

## Functional requirements

- **FR-01 Dataset source — CONFIRMED:** Use the user-provided Kaggle CelebA dataset source (`jessicali9530/celeba-dataset`, resource/version `29561/37705`) as a subset. D-037 freezes the 8,000/1,000/1,000 label-independent gallery/validation/final-test image split; identity-aware partitions remain blocked without verified Person IDs.
- **FR-02 Identity metadata — BLOCKED FOR IDENTITY-DEPENDENT TASKS:** Preserve Face ID for every image and verified Person ID only where an approved annotation supplies it. Never derive Person ID from filenames, attributes or other indirect data. Missing labels block identity-aware known/unknown splits, person accuracy, rejection/false-identification validation and ground-truth cluster evaluation; explicitly approved embedding, C++ search and exact-neighbour comparison do not require labels.
- **FR-03 Gallery preprocessing — CONFIRMED:** Python applies the approved face detection/alignment/preprocessing to gallery images.
- **FR-04 Embeddings — CONFIRMED:** Use the D-035/D-036 official dlib pretrained ResNet model/source package to produce exactly 128 finite floats for each usable face; verify the actual output and build in Stage 4.
- **FR-05 Query preprocessing — CONFIRMED:** Query photo goes through the same Python processing/model as gallery images.
- **FR-06 Offline gallery transfer — CONFIRMED (D-038):** Python exports the versioned offline CSV with opaque SHA-256 Face IDs and exactly 128 finite embedding values; a separate Python manifest maps IDs to source images. Person ID remains evaluation metadata only when verified annotations are available. C++ validates and atomically imports gallery search records without using Person ID for prediction.
- **FR-07 Custom DSA — CONFIRMED:** C++ implements Dynamic Array, Hash Table/buckets, Max Heap and Union-Find under root `templates/`; no STL substitution. D-029 specifies the approved non-container C++ facility allowlist; unlisted facilities need separate approval.
- **FR-08 LSH index — CONFIRMED:** C++ builds L independent random-hyperplane tables, each with K hyperplanes/bits.
- **FR-09 Signature — CONFIRMED (D-041):** For dot product `<0`, bit 0; for `>=0`, bit 1; hyperplane j sets packed bit j at byte `j/8`, position `j%8`, using independent Gaussian normals generated in table/hyperplane/component order.
- **FR-10 Candidate retrieval — CONFIRMED:** Query exact matching buckets for all L tables; merge and deduplicate Face IDs. Neighbor-bucket probing and exact fallback are not approved.
- **FR-11 Ranking — CONFIRMED:** C++ computes cosine similarity and ranks using the custom Max Heap.
- **FR-12 Exact baseline — CONFIRMED:** C++ compares each query against every gallery embedding.
- **FR-13 Union-Find — CONFIRMED (D-046..D-051):** Implement custom Union-Find to group gallery photos. Generate unique candidate pairs from shared LSH buckets without Person IDs; score each once with D-051 cosine and union only finite scores `>=` explicit tau in `[-1,1]`. Build complete components once after a static gallery index and rebuild from singleton state if gallery/K/L/seed/tau changes. Without tau, search works and grouping is unavailable with a reason; requested grouping-build failure fails startup without `READY`. Unlabeled components are predicted/unverified, never generated Person IDs; identity-aware calibration/truth evaluation remain blocked without valid labels.
- **FR-14 Group output — CONFIRMED (D-050/D-052/D-053):** Raw LSH/exact search selects the complete component of its top-ranked gallery Face ID and returns every member once in frozen gallery order; no query vector joins the gallery. The service exposes `identified_group` only under validated confidence, or `candidate_group_unverified` as an explicitly unconfirmed prediction without labels. Swagger JSON maps Face IDs to safe local photo URLs and returns complete groups.
- **FR-15 Parameter sweep — CONFIRMED:** K and L must be externally configurable per experiment; do not hardcode a single pair.
- **FR-16 Trade-off measurement — CONFIRMED (D-042):** Compare all 20 K/L settings for seeds {1,2,3} with exact search on the same frozen gallery and precomputed accepted validation/final-test query embeddings; report label-independent Recall@5/Top-1 neighbour metrics separately from blocked identity metrics.
- **FR-17 Metrics — CONFIRMED CONTENT (D-042/D-043/D-044):** Report approximate-neighbour Recall@5 and Top-1 overlap separately from person-level identification accuracy. Neighbour recall and work metrics need no Person ID; person accuracy requires verified truth and remains blocked without it. Record timed C++ search observations, per-query medians, split/seed median and nearest-rank p95, median-ratio speedup, candidate/comparison counts, index build time and D-044 accounted C++ storage with stated exclusions.
- **FR-18 Results display — CONFIRMED:** Produce raw data, summary tables, charts and written analysis showing speed/recall changes as K and L vary.
- **FR-19 IPC — CONFIRMED (D-039/D-040):** Python communicates with one persistent C++ process using versioned counted ASCII stdin/stdout lines and serialized request IDs. Gallery import occurs offline; runtime query vector is sent without ground-truth label. Python enforces configurable 300s startup/60s search defaults, no silent current-query retry and fresh-worker recovery before a later request.
- **FR-20 Python service — CONFIRMED (D-052):** A Python application service coordinates embedding, C++ client, exact fallback on empty normal LSH results, confidence status and result-photo mapping; C++ owns all DSA algorithms.
- **FR-21 API — CONFIRMED (D-053/D-114):** Local FastAPI `GET /health`, `POST /search`, `GET /photos/{face_id}`, interactive Swagger `/docs`, and a minimal visual photo page at `/`, calling the Python service. The page renders existing ranked/group photo URLs and never implements C++ search logic. No broader frontend framework is approved.
- **FR-22 Local deployment — CONFIRMED:** Local-only, loopback binding. No cloud/remote deployment.
- **FR-23 Error handling — CONFIRMED CONTRACT (D-035/D-039/D-040/D-051..D-053):** Reject invalid image/vector/cosine inputs, malformed IPC and typed worker failures; never retry the failed query silently. D-052 supplies explicitly marked exact fallback when normal LSH returns no candidates. D-053 fixes local HTTP error shapes/statuses. Executable behavior awaits later stages.
- **FR-24 Unknown-person rejection — CONFIRMED BEHAVIOR (D-052):** With no verified identity labels, return `UNVERIFIED`, the approved no-confident-identification message and ranked closest candidates marked unconfirmed; any candidate group is explicitly unverified. A validated `CONFIDENT`/`REJECTED` decision later requires verified in-gallery/out-of-gallery validation truth and held-out assessment; no numeric threshold is invented from the unlabeled slice. A rejected result never presents an identified group. Cosine is not a calibrated probability.
- **FR-25 Runtime/benchmark query distinction — CONFIRMED:** Each normal image query produces a fresh Python 128-D embedding. The K/L benchmark reuses precomputed query embeddings across all LSH settings and exact search.

## Non-functional requirements

- **NFR-01 Explainability:** C++ algorithms and structures must be understandable and defensible in a DSA viva.
- **NFR-02 Reproducibility:** Record dataset slice/split, model/version, query set, hyperplane distribution, seeds, K/L grid, repetitions, environment and benchmark commands.
- **NFR-03 Fair comparison:** LSH and exact use identical gallery/query vectors and comparable C++ timing boundaries.
- **NFR-04 Data integrity:** Face IDs, Person IDs and all 128 coordinates survive export/import within approved numeric precision.
- **NFR-05 No leakage:** Query Person ID is evaluation-only and absent from the search request/cluster construction.
- **NFR-06 Custom DSA:** No STL containers/algorithms replace required structures; broader allowed standard-library facilities require explicit approval.
- **NFR-07 Evidence:** All claims backed by actual test output or measured data; synthetic fixtures clearly labeled.
- **NFR-08 Scope control:** No unapproved features/dependencies/algorithms.
- **NFR-09 Maintainability:** Markdown progress, decisions, open questions, requirements, tests and experiment provenance stay current.
- **NFR-10 Runtime robustness:** Persistent process has framed protocol, validation, stderr diagnostics, failure detection and no indefinite hangs, subject to approved timeout/restart behavior.
- **NFR-11 Locality/privacy:** API binds to loopback; no external service upload or remote exposure. D-113 serves pinned Swagger UI assets locally, so `/docs` does not need remote browser asset requests.
- **NFR-12 Result traceability:** Every returned face/photo reference maps to a known gallery record; every benchmark row is traceable to its config and query.
- **NFR-13 Open-set validation:** Record the known/unknown validation split, threshold-selection method, false-identification outcomes and final-test separation. If verified identity labels are unavailable, report that limitation and obtain a decision before label-dependent validation; do not invent identities.
- **NFR-14 Label boundary:** Every task states whether verified Person ID is needed. Explicitly approved label-independent tasks may proceed at their existing stage gate; missing labels never justify fabricated identity metrics or a verified-person claim.
- **NFR-15 Dataset-independent search contract — CONFIRMED:** C++ search/index and predicted Union-Find grouping accept approved 128-D gallery/query records with stable Face IDs whether Person ID metadata is present or absent. CelebA remains the selected project dataset. Dataset-specific source columns/paths must not be required by the C++ search contract; verified labels may be joined later for evaluation without entering prediction.

See `docs/TRACEABILITY_MATRIX.md` for requirement-to-test-to-slide coverage.
