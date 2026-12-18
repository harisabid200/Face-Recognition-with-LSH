# Data Contract

Core logical fields and optional ground-truth metadata are described below; concrete formats must be approved before implementation.

The 128-D embedding/search contract is dataset-independent. Its required search fields are stable Face ID and embedding, regardless of whether verified Person ID annotations exist. D-038 selects a versioned offline CSV with opaque Face IDs; dataset-specific filenames/annotation columns are handled outside the C++ search engine. No concrete alternate-dataset reader/adapter is part of the current scope. A later validated mapping may join Person IDs to Face IDs in evaluation metadata without changing prediction inputs.

## 1. Gallery embedding record

| Field | Meaning | Status |
|---|---|---|
| `face_id` | Stable unique opaque image/face record ID; D-038 specifies lowercase SHA-256 hex for offline gallery records | Required |
| `person_id` | Verified ground-truth identity label for the selected dataset | Required only for identity-dependent validation/evaluation; retained separately from search input when available. Not required in gallery search records or query requests. |
| `embedding` | Exactly 128 finite floating-point values | Required |
| `image_ref` | Relative local image reference for returning/displaying group photos | Needed by application; exact path/security contract open |
| `split` | Gallery/validation/query membership in manifest | Required for reproducibility; may remain outside C++ record |

Reject/flag duplicate Face IDs, malformed rows, partial vectors, NaN/infinity and invalid numbers according to an approved policy. Missing Person IDs block identity-dependent splits and evaluation, but do not invalidate an explicitly approved label-independent search record. Never infer Person ID from filenames, attributes or other indirect information. Never silently pad/truncate or discard records without a recorded count/policy.

Under D-035, the Python embedding path accepts only a readable image with exactly one detected face and one 128-value finite descriptor. Failed gallery images are excluded from the exported search records with a recorded Face ID/source reference and reason/count; failed runtime queries return a typed pipeline error once the API error shape is approved. No identity label is inferred from a rejected or accepted image. The concrete export/error serialization remains a later contract.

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

The response must distinguish confident identification from rejection. A rejected query still has ranked closest available gallery candidates, but these are explicitly unconfirmed and no component may be presented as the identified person's group. The layer responsible for the confidence decision and the exact protocol fields remain open; no ground-truth Person ID may enter that decision. Similarity is a score, not a calibrated probability.

## 3a. User-facing search response

- Confident result: identified gallery photo group plus ranked candidates according to the approved contract.
- Rejected result: `No confident match found. We could not confidently identify this person in the gallery. These are the closest available matches, ranked by similarity. They are not confirmed to be the same person.` Include the ranked closest available gallery candidates.
- The rejection criterion must be chosen on approved validation data with in-gallery and out-of-gallery queries. Threshold, candidate count, score presentation, and the mechanism for an empty LSH bucket set remain open.

Python resolves Face IDs to local image references; C++ should not receive HTTP/absolute URL concerns.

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

- Python assigns a stable opaque Face ID before export: lowercase hexadecimal SHA-256 of `UTF8(dataset_namespace) || 0x00 || UTF8(source_key)`. Namespace and source key must be nonempty, stable within a frozen manifest, and contain no zero byte; Python rejects duplicate source keys or resulting Face IDs. For this CelebA release, namespace is `celeba-kaggle-29561-37705-v1` and source key is the unique six-digit `.jpg` image filename. A checkable example is `000001.jpg` → `0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d`.
- Python retains a separate local manifest mapping each Face ID to its dataset namespace, source key, gallery image reference and split. If verified Person IDs become available, join them to this manifest for validation/evaluation only. Face ID is not a Person ID and no hash or filename conveys identity truth. A future dataset would need its own Python source reader/key mapping; the C++ gallery format and search algorithms remain unchanged when it yields 128-D vectors. This task does not approve a new dataset adapter.
- File encoding is ASCII with LF line endings. Header is exactly `SFRGALLERY,1,128,<record_count>` where count is an unsigned decimal integer equal to the number of following data rows. Each data row has exactly 129 comma-separated fields: a 64-character lowercase hexadecimal Face ID, then exactly 128 finite decimal numbers. Writer uses Python `format(float(value), '.17g')`; C++ parses binary64 and checks full-token consumption and finiteness. No quotes or escaped fields are needed because IDs and numeric tokens cannot contain commas or line breaks. Reject blank/extra rows, wrong version/dimension/count, malformed numbers, duplicate IDs and out-of-order fields; do not silently pad/truncate.
- Export rows follow the frozen gallery selection in ascending source filename order, after the D-035 image/embedding acceptance policy. The header count is the actual accepted gallery record count; every excluded selected image and reason must appear in the local manifest/report. A benchmark freezes that accepted gallery and uses it unchanged for every K/L configuration and exact search. The original 8,000 selected paths are not silently replaced if some fail preprocessing. C++ treats record order as stable for D-032 score ties.
- C++ import is all-or-nothing: any validation, allocation or read failure reports an error, does not publish a partial gallery/index and cannot send a ready handshake. Person IDs, source paths, image references and HTTP fields are absent from this file. A small fixture round-trip must verify count, IDs, dimension and numeric values before Stage 4/5 claims.

## 6. Runtime pipe format — OPEN

Runtime pipe framing, encoding, message size, readiness/error messages and response format remain open. Do not rely on raw C++ struct memory layout across languages.
