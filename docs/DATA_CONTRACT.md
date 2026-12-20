# Data Contract

Core logical fields and optional ground-truth metadata are described below; concrete formats must be approved before implementation.

The 128-D embedding/search contract is dataset-independent. Its required search fields are stable Face ID and embedding, regardless of whether verified Person ID annotations exist. D-038 selects a versioned offline CSV with opaque Face IDs; dataset-specific filenames/annotation columns are handled outside the C++ search engine. No concrete alternate-dataset reader/adapter is part of the current scope. A later validated mapping may join Person IDs to Face IDs in evaluation metadata without changing prediction inputs.

## 1. Gallery embedding record

| Field | Meaning | Status |
|---|---|---|
| `face_id` | Stable unique opaque image/face record ID; D-038 specifies lowercase SHA-256 hex for offline gallery records | Required |
| `person_id` | Verified ground-truth identity label for the selected dataset | Required only for identity-dependent validation/evaluation; retained separately from search input when available. Not required in gallery search records or query requests. |
| `embedding` | Exactly 128 finite floating-point values | Required |
| `image_ref` | Relative local image reference for returning/displaying group photos | Held in Python's manifest; D-053 serves only known Face IDs whose resolved paths remain inside the configured gallery root. |
| `split` | Gallery/validation/query membership in manifest | Required for reproducibility; may remain outside C++ record |

Reject/flag duplicate Face IDs, malformed rows, partial vectors, NaN/infinity and invalid numbers according to an approved policy. Missing Person IDs block identity-dependent splits and evaluation, but do not invalidate an explicitly approved label-independent search record. Never infer Person ID from filenames, attributes or other indirect information. Never silently pad/truncate or discard records without a recorded count/policy.

Under D-035, the Python embedding path accepts only a readable image with exactly one detected face and one 128-value finite descriptor. Failed gallery images are excluded from the exported search records with a recorded Face ID/source reference and reason/count; failed runtime queries return D-053 typed API errors. No identity label is inferred from a rejected or accepted image.

## 2. Query request to C++

- Operation (e.g. `SEARCH`).
- Exactly 128 finite floats.
- Approved result count/search configuration.
- Optional request ID for correlation.

The query's ground-truth Person ID must never be included. The evaluation harness holds it separately and joins it after the C++ result.

## 3. C++ response to Python

Required logical content:

- status/error code and request ID;
- ranked Face IDs with approved predicted cluster identifiers, if applicable; ground-truth Person ID is joined only by the evaluator;
- cosine scores;
- candidate count and cosine-comparison count;
- algorithm query timing and K/L configuration where measured;
- group member Face IDs for the selected Union-Find component, if clustering semantics approved.

D-052 assigns confidence/rejection to the Python application service, not the raw C++ protocol. A rejected query still has ranked closest available gallery candidates, explicitly unconfirmed, and no identified-person group. An unlabeled query returns `UNVERIFIED`; any `candidate_group_unverified` is a predicted photo set, never an identified-person group. No ground-truth Person ID may enter C++ search or its confidence decision. Cosine is a similarity score, not a calibrated probability.

## 3a. User-facing search response

- `CONFIDENT` result: `identified_group` plus ranked candidates, only after a validation-established criterion.
- `REJECTED` result: `No confident match found. We could not confidently identify this person in the gallery. These are the closest available matches, ranked by similarity. They are not confirmed to be the same person.` Include ranked closest available candidates, all unconfirmed, with no identified group.
- `UNVERIFIED` result without valid identity labels: use the same no-confident-identification message and unconfirmed ranked candidates. If predicted components exist, `candidate_group_unverified` may be returned separately and must never be called an identified-person group.
- D-052: Python service owns confidence; a normal empty LSH candidate set with nonempty gallery triggers a separate `EXACT` request marked `EXACT_FALLBACK`. The raw LSH benchmark result remains empty and unchanged. A truly empty gallery has an explicit no-candidates reason. Numeric confidence calibration requires verified in-gallery/out-of-gallery validation truth and held-out final assessment; no unlabeled threshold is invented.

Python resolves Face IDs to local image references; C++ should not receive HTTP/absolute URL concerns.

**D-053 local API contract:** `GET /health`, `POST /search` multipart JPEG/PNG image with mode `LSH` (default) or `EXACT` and r default 5 in 1..50 bounded by accepted gallery count, and `GET /photos/{face_id}` for manifest-checked local images. For a truly empty gallery, the service returns an explicit no-candidates result before issuing a worker request, since no positive `r` can satisfy the gallery-count bound. `POST /search` rejects more than 10 MiB or unsupported media before embedding. JSON includes status, message, requested/actual retrieval mode, fallback flag, ranked Face ID/cosine/local photo URL entries, grouping availability, complete identified or unverified candidate group, and diagnostics for candidates/comparisons/`algorithm_ns`. Errors use `{code,message}` with status 400/413/415/422/503/504/500 as defined in `docs/STAGE1_CLOSURE_PROPOSAL.md`. No absolute dataset path, traceback or arbitrary path input is exposed. Bind to loopback; startup configuration requires explicit gallery path/K/L/seed and optional tau, with no unmeasured K/L default.

## 4. Experiment record

Every raw observation must be traceable to:

- run ID, query ID, mode (LSH/EXACT), K, L, distribution identifier, seed, model ID/version, d=128;
- gallery/query split manifest IDs;
- query Person ID in evaluation-only storage only for identity-dependent runs with verified labels, never in engine request;
- returned Face IDs/scores sufficient to recompute neighbour metrics; verified Person IDs joined only by the evaluator when person metrics are authorized;
- Candidate Recall@r and final neighbour recall; person correctness only when verified truth is available;
- C++ query time, candidate count, cosine comparisons;
- build time and memory method/value when measured;
- warm-ups/repetitions/aggregation statistic and hardware/compiler/build metadata.

## 5. Offline gallery CSV format — APPROVED (D-038)

**Stage 3 Task 1 record boundary (D-058):** `cpp/gallery_record.hpp` represents one accepted record as an opaque `std::string` Face ID plus a fixed `double[128]` embedding. Its record-level validator checks 64 lowercase hexadecimal ID characters and 128 finite values. It does not parse CSV, check duplicate IDs or validate row counts; the later importer must enforce the rest of D-038 transactionally. C++ receives no Person ID, dataset filename or image path.

- Python assigns a stable opaque Face ID before export: lowercase hexadecimal SHA-256 of `UTF8(dataset_namespace) || 0x00 || UTF8(source_key)`. Namespace and source key must be nonempty, stable within a frozen manifest, and contain no zero byte; Python rejects duplicate source keys or resulting Face IDs. For this CelebA release, namespace is `celeba-kaggle-29561-37705-v1` and source key is the unique six-digit `.jpg` image filename. A checkable example is `000001.jpg` → `0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d`.
- Python retains a separate local manifest mapping each Face ID to its dataset namespace, source key, gallery image reference and split. If verified Person IDs become available, join them to this manifest for validation/evaluation only. Face ID is not a Person ID and no hash or filename conveys identity truth. A future dataset would need its own Python source reader/key mapping; the C++ gallery format and search algorithms remain unchanged when it yields 128-D vectors. This task does not approve a new dataset adapter.
- File encoding is ASCII with LF line endings. Header is exactly `SFRGALLERY,1,128,<record_count>` where count is an unsigned decimal integer equal to the number of following data rows. Each data row has exactly 129 comma-separated fields: a 64-character lowercase hexadecimal Face ID, then exactly 128 finite decimal numbers. Writer uses Python `format(float(value), '.17g')`; C++ parses binary64 and checks full-token consumption and finiteness. No quotes or escaped fields are needed because IDs and numeric tokens cannot contain commas or line breaks. Reject blank/extra rows, wrong version/dimension/count, malformed numbers, duplicate IDs and out-of-order fields; do not silently pad/truncate.
- Export rows follow the frozen gallery selection in ascending source filename order, after the D-035 image/embedding acceptance policy. The header count is the actual accepted gallery record count; every excluded selected image and reason must appear in the local manifest/report. A benchmark freezes that accepted gallery and uses it unchanged for every K/L configuration and exact search. The original 8,000 selected paths are not silently replaced if some fail preprocessing. C++ treats record order as stable for D-032 score ties.
- C++ import is all-or-nothing: any validation, allocation or read failure reports an error, does not publish a partial gallery/index and cannot send a ready handshake. Person IDs, source paths, image references and HTTP fields are absent from this file. A small fixture round-trip must verify count, IDs, dimension and numeric values before Stage 4/5 claims.

**Stage 3 Task 2 implementation (D-060):** `import_gallery(std::istream&, DynamicArray<GalleryRecord>&, GalleryImportError*)` in `cpp/gallery_import.hpp/.cpp` enforces the C++ side of this contract. It builds a temporary gallery, uses the existing custom Hash Table with the full 256-bit Face ID bytes to detect duplicates, and moves the gallery into place only after complete success. It enforces ASCII/LF, exact header/field/row counts, finite fully consumed classic-locale decimal tokens and unchanged prior output on failure. A nonzero decimal that underflows to zero is rejected. A finite all-zero vector remains format-valid but D-051 must reject it before cosine use. Python export/round-trip is now covered by D-073; worker readiness remains Stage 5.

**Stage 4 Task 2 implementation (D-073):** `python/gallery_export.py` encodes an in-memory D-038 CSV only after every selected gallery Face ID has exactly one valid 128-finite-value embedding or a nonempty rejection reason. It emits accepted rows in frozen source-key order and uses the actual accepted count; rejected source keys/reasons stay in a separate Python report. A synthetic Python export passed a one-shot exact binary64/order check through the existing C++ importer. Persistent file output, real image embeddings and worker readiness remain later work.

**Stage 4 Task 10 batch boundary (D-081):** `python/embedding_batch.py` accepts one ordered split of `ManifestEntry` records and one shared image embedder. It preflights duplicate IDs/source keys/image references and path containment, then returns immutable accepted 128-finite vectors and typed rejected image records with Face ID, source key and image reference. It records exactly one outcome per selected entry, preserves order and aborts on structural or unexpected failures. The in-memory result does not define a persistent query-vector schema or modify the D-038 gallery CSV. Bulk image processing and local persistence remain later Stage 4 tasks.

**Stage 4 Task 11 local artifact boundary (D-082):** A run bundle under ignored `local_assets/derived/` contains D-038 `gallery.csv` unchanged, `validation_queries.csv`, `test_queries.csv` and `audit.json`. Each query CSV is ASCII/LF with `SFRQUERY,1,128,<validation|test>,<accepted_count>` followed by ordered accepted rows of 64-character opaque Face ID and 128 finite `.17g` values. The version-1 UTF-8 audit records the frozen D-037 source/split/combined hashes, dlib version and extracted weight hashes, each CSV's SHA-256, per-split counts, and one selected-entry outcome with relative image reference and typed rejection reason if applicable. It has no vectors, Person IDs or absolute dataset paths. A strict reader validates bytes, counts, order and digests before a new staging directory is renamed to a previously nonexistent final run directory. No existing run is overwritten; the full 10,000-image generation and benchmark remain later tasks.

**Stage 4 Task 12 resumable execution boundary (D-083):** The full frozen slice is processed in manifest order, 100 selected images per chunk, through the same dlib adapter and D-081 batch accounting. Each complete chunk checkpoint under ignored `<run_id>.work/` records split/offset, frozen selection and model provenance, ordered Face IDs, image-content hashes and accepted vectors or typed rejection reasons. A resume validates every checkpoint and current image bytes before new inference; a mismatch or torn/extra checkpoint aborts. A complete 8,000/1,000/1,000 run reconstructs ordered batches and publishes one new D-082 bundle only after each selected image has exactly one outcome. Checkpoint files and the final derived bundle are local and are never committed. Task 12 verifies this on synthetic fixtures; the actual run is the next bounded task.

**Stage 3 Task 4/6 index boundary (D-062/D-064):** index construction borrows the accepted gallery in its frozen order and publishes a complete index only after every table/bucket succeeds. The caller must keep gallery records unchanged while that index is used; record indices in buckets refer to this same order. D-064's shared direct cosine-norm validator now rejects all-zero and finite but unusable gallery/query norms during index build and lookup.

## 6. Runtime pipe format — APPROVED framing (D-039)

**Stage 5 Task 1 implementation (D-086):** `cpp/worker_main.cpp` currently accepts exactly one each of `--gallery`, `--k`, `--l` and `--seed` with checked decimal values. It opens the gallery in binary mode, imports/builds the index, sends and flushes `READY,1,<count>` only on success, and stays live for `QUIT`/`BYE,1`. It emits a bounded `ERROR,0,BAD_REQUEST` for other lines until SEARCH is implemented. Optional `--tau`, SEARCH, Python process ownership and full D-039/D-040 validation remain separate Stage 5 tasks; Task 1 is not a complete runtime protocol implementation.

- One Python-owned C++ worker remains live after initialization. Python has at most one outstanding request on that worker, under a process-local lock. Both pipes use ASCII with LF line endings; a receiver accepts one optional trailing CR before LF. Each line is bounded to 4,096 bytes including LF. All protocol fields are comma-separated ASCII without quotes; a field cannot contain a comma, CR or LF. A line that exceeds the limit, has the wrong field count or contains an invalid token is rejected. stdout is protocol-only and diagnostics go to stderr. Python continuously drains stderr or otherwise prevents its pipe from blocking C++.
- C++ sends exactly one startup line `READY,1,<gallery_count>` only after the D-038 gallery has been fully imported and the requested index has been successfully built. The version is literal `1`; gallery count is an unsigned decimal integer. Startup failure sends no `READY`; stderr records the cause and the process exits nonzero. Python rejects an unexpected version, malformed readiness or count inconsistent with its frozen accepted gallery manifest.
- A request line is `SEARCH,<request_id>,<mode>,<r>,<v0>,...,<v127>` with exactly 132 fields: literal `SEARCH`, unsigned decimal request ID greater than zero, `LSH` or `EXACT`, unsigned decimal result count `r`, and exactly 128 finite decimal query values. The request ID is unique within a worker session; Python increments it and does not send another request until the current response finishes. `r` is bounded by the gallery count; D-053 sets the application default to 5 and maximum to 50. The worker validates all fields before search. Query Person ID, source path and image data are absent.
- A successful response begins `RESULT,<request_id>,<mode>,<K>,<L>,<candidate_count>,<comparison_count>,<algorithm_ns>,<ranked_count>,<group_count>`, followed by exactly `ranked_count` lines `MATCH,<face_id>,<cosine_score>`, exactly `group_count` lines `PHOTO,<face_id>`, then `END,<request_id>`. All counts and `algorithm_ns` are unsigned decimal integers; `MATCH` scores are finite decimal values and Face IDs are 64 lowercase hex characters from the imported gallery. For EXACT results, K and L are zero because no LSH configuration is used by that search; for LSH they are the actual session configuration. `ranked_count <= r` and `group_count <= gallery_count`. Under D-050, the raw group is the top-ranked Face ID's complete Union-Find component, with member Face IDs exactly once in frozen gallery-index order. Zero members are valid only for no ranked hit or no built component set because tau was absent; the application provides an explicit availability reason. A missing/corrupt component for a valid top hit is an error, not empty success. Confidence/rejection is not asserted by this raw C++ response; D-052 service logic applies the validation-established criterion and suppresses identified-group display on rejection.
- A recoverable invalid request produces one line `ERROR,<request_id_or_0>,<code>` and no `RESULT`/`END`; ID 0 means a valid request ID could not be parsed. Codes are stable ASCII identifiers, initially `BAD_REQUEST`, `BAD_VECTOR`, `BAD_MODE`, `BAD_RESULT_COUNT` or `SEARCH_FAILED`. Internal diagnostics remain on stderr. Python treats an error as completion of that request only when its parsed ID matches the outstanding request; an uncorrelatable error makes the worker unhealthy. `QUIT` is the clean shutdown request and `BYE,1` acknowledges it.
- Python validates every response line, field count, request ID, declared row count, Face ID membership and end marker. EOF, truncation, extra lines in a frame, unexpected message or process exit cannot be mistaken for success. D-040 fixes the lifecycle policy: configurable 300-second default from process spawn to valid `READY`, and configurable 60-second default from sending a `SEARCH` until its complete correlated response or typed error. Use monotonic wall-clock deadlines; these safeguards do not define the algorithm benchmark timer. On timeout, EOF, crash, malformed/unmatched response or failed startup, the current operation fails, Python marks/terminates the worker and does not silently retry that query. A later request starts a new worker with the same frozen gallery/index configuration and waits for readiness first. `QUIT`/`BYE,1` is normal shutdown; a stalled shutdown is terminated within the search deadline. D-042 fixes benchmark K/L seeds, D-043 fixes the C++ algorithm timing boundary for `algorithm_ns`, and D-050 fixes raw group selection/member order. No JSON parser, direct binding or raw C++ struct transfer is used.
