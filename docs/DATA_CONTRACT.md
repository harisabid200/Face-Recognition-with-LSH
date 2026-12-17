# Data Contract

Core logical fields and optional ground-truth metadata are described below; concrete formats must be approved before implementation.

The 128-D embedding/search contract is dataset-independent. Its required search fields are stable Face ID and embedding, regardless of whether verified Person ID annotations exist. Dataset-specific filenames/annotation columns are handled outside the C++ search engine; no concrete alternate-dataset adapter or interchange format is selected by this contract. A later validated mapping may join Person IDs to Face IDs in evaluation metadata without changing prediction inputs.

## 1. Gallery embedding record

| Field | Meaning | Status |
|---|---|---|
| `face_id` | Stable unique image/face record ID | Required |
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

## 5. Offline gallery format and runtime pipe format — OPEN

Gallery format (CSV vs binary), record delimiter/schema, precision and versioning remain open. Runtime pipe framing, encoding, message size, readiness/error messages and response format remain open. Compare options and ask before selecting. Do not rely on raw C++ struct memory layout across languages.
