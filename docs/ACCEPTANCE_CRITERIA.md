# Acceptance Criteria

## Follow-on D-126 — optional native-128 FaceNet

| Criterion | Current status/evidence |
|---|---|
| Native-128 backend selected before startup; reject 512/nonfinite/zero output | PASS synthetic adapter/config tests |
| Persist/reuse separate bundles and resumable checkpoints; reject wrong backend/weights/preprocessing | PASS synthetic version-2 persistence/mismatch tests; legacy version 1 preserved |
| New vectors integrate with actual C++/API/photo path without engine/protocol change | PASS synthetic inference with real C++ worker, LSH/exact API/photo requests and persisted-byte checks |
| Existing dlib behavior and saved artifacts remain usable | PASS full regression, readiness and real dlib image/API/worker/photo checks |
| Real FaceNet runtime/model acquisition and CPU inference preflight | PASS D-127 original-source download/hashes, isolated runtime and native-128 CPU preflight |
| Dataset-backed FaceNet saved gallery and real FaceNet API queries | PASS D-127: 7,750/967/971 persisted vectors, no-inference reuse, and real HTTP LSH/exact/photo tests |
| No invented identity confidence, same-person grouping or quality improvement | PASS: UNVERIFIED policy and existing identity/tau blockers retained |

These are follow-on criteria, not a rewrite of the historical Stage 0–9 evidence. D-127 completed the real-model criteria above; identity/tau-dependent claims remain blocked as before.

A stage passes only when every applicable criterion has evidence and the user approves the gate. “Code exists” is not acceptance.

## Global

- **AC-G-01 Scope:** no unapproved feature/dependency/algorithm/UI/infrastructure.
- **AC-G-02 No assumptions:** unsettled choices asked and recorded.
- **AC-G-03 Custom DSA:** required structures are genuinely custom under `templates/`; no STL substitution.
- **AC-G-04 Tests:** all relevant tests pass; skips/omissions are reported and not counted as pass.
- **AC-G-05 Documentation:** progress, decisions, open questions, requirements, tests and references current.
- **AC-G-06 Reproducibility:** data split/model/seeds/K/L grid/commands/environment recorded.
- **AC-G-07 Evidence integrity:** no invented or cherry-picked results; raw experiment data retained.
- **AC-G-08 Ground truth isolation:** query labels never reach search or predicted clustering.
- **AC-G-09 Local-only:** API binds to loopback; no remote/cloud deployment.

## Stage 0 — audit

- **AC-0-01:** actual repository/code/build/test setup inspected and reported.
- **AC-0-02:** actual dataset archive file inventory inspected and recorded.
- **AC-0-03:** identity annotation presence/absence and coverage established, or explicitly marked blocker.
- **AC-0-04:** no code/dependency/model/data changes made.
- **AC-0-05:** blocking questions only, progress log updated.

## Stage 1 — specification/foundation

- **AC-1-01:** model/detector/preprocessing, dataset subset/split, C++ toolchain and Python environment approved.
- **AC-1-02:** wider C++ standard-library allowlist recorded.
- **AC-1-03:** custom structure APIs/invariants and no-STL boundary approved.
- **AC-1-04:** gallery file format and pipe protocol/framing approved.
- **AC-1-05:** hyperplane distribution/seed policy and K/L experiment protocol approved.
- **AC-1-06:** Union-Find pair/union/threshold/output/evaluation semantics approved.
- **AC-1-07:** FastAPI route schemas/error shapes, local-only behavior and photo result display contract approved.
- **AC-1-08:** FR/NFR/slides traceability and tests approved.
- **AC-1-09:** data/search contracts distinguish required 128-D Face ID/embedding fields from optional verified Person ID evaluation metadata; the selected CelebA source is preserved and identity-dependent criteria remain blocked until valid annotations exist.

## Stage 2 — custom structures

- **AC-2-01:** Dynamic Array passes all boundary, capacity, ownership and stress tests.
- **AC-2-02:** Hash Table resolves collisions, stores buckets, handles resize/rehash and missing keys correctly.
- **AC-2-03:** Max Heap maintains invariant, handles ties and returns the approved top-r ranking.
- **AC-2-04:** Union-Find handles singleton, union, path compression, rank/size, duplicate and transitive cases.
- **AC-2-05:** no required structure wraps an STL container or algorithm.
- **AC-2-06:** each ADT/API, invariant, memory ownership and complexity documented.

## Stage 3 — standalone C++ engine

- **AC-3-01:** C++ engine builds and runs independently of Python/FastAPI.
- **AC-3-02:** K/L are configurable and result counters expose actual used configuration.
- **AC-3-03:** each table has its own approved hyperplanes; sign rule and bit order correct.
- **AC-3-04:** exact-signature buckets are queried and candidate IDs deduplicated correctly.
- **AC-3-05:** cosine similarity + custom Max Heap return correct deterministic ranking.
- **AC-3-06:** exact baseline performs full gallery comparison and consistent ranking.
- **AC-3-07:** LSH and exact use same score/tie semantics.
- **AC-3-08:** Union-Find group logic is implemented only if its relationship rule was approved; otherwise the blocker is explicit.

## Stage 4 — Python embeddings

- **AC-4-01:** approved model/version and preprocessing recorded.
- **AC-4-02:** gallery and runtime query use identical preprocessing/model.
- **AC-4-03:** every accepted embedding has exactly 128 finite values.
- **AC-4-04:** Face ID mapping is preserved; where verified Person ID annotations exist, their mapping is fully validated and retained for evaluation only. Missing labels block label-dependent criteria explicitly.
- **AC-4-05:** gallery/query partitions are image-disjoint and recorded.
- **AC-4-06:** no-face/multi-face/corrupt/model failure policies tested.
- **AC-4-07:** gallery export round-trips into the C++ importer within approved precision.
- **AC-4-08:** held-out query embeddings are precomputed for the benchmark.
- **AC-4-09:** approved validation embeddings and image-disjoint known/unknown identity partitions are prepared where verified labels permit; missing label support is reported as a blocker, not inferred.
- **AC-4-10:** label-independent embedding/export tests can run only on an explicitly approved path; missing Person IDs do not invalidate those records, while identity-aware split and accuracy criteria remain blocked.

## Stage 5 — Python/C++ IPC

- **AC-5-01:** Python starts C++ and receives readiness only after gallery/index initialization succeeds.
- **AC-5-02:** valid 128-D query is framed/sent/received correctly.
- **AC-5-03:** multiple sequential queries reuse the same live process/index.
- **AC-5-04:** stdout contains protocol only; diagnostics use stderr.
- **AC-5-05:** malformed messages, process exit, timeout and restart behavior are controlled and tested.
- **AC-5-06:** ground-truth Person ID is absent from all engine requests.

## Stage 6 — Python application service

- **AC-6-01:** service orchestrates query embedding + C++ request + result mapping.
- **AC-6-02:** no LSH/cosine/exact ranking/Union-Find logic is implemented in Python.
- **AC-6-03:** returned Face IDs map to valid local gallery image references.
- **AC-6-04:** service works in tests without an HTTP client/UI.
- **AC-6-05:** on a rejected identification, service supplies ranked closest available gallery candidates and the explicit unconfirmed status; it does not label a group as identified. The confidence criterion is fixed using approved in-gallery/out-of-gallery validation data before final testing.

## Stage 7 — FastAPI

- **AC-7-01:** FastAPI routes call service functions only.
- **AC-7-02:** `/docs` supports an upload and response inspection.
- **AC-7-03:** server binds to `127.0.0.1` only.
- **AC-7-04:** API error responses are stable and documented.
- **AC-7-05:** a confident API response contains the identified person's group of gallery photo references per approved contract.
- **AC-7-06:** no React, database, authentication or remote deployment has been added.
- **AC-7-07:** `/docs` response for an unknown-person query says `No confident match found. We could not confidently identify this person in the gallery. These are the closest available matches, ranked by similarity. They are not confirmed to be the same person.` and displays ranked closest available candidates. Scores are not called probabilities.
- **AC-7-08 (D-114):** the local `/` page accepts a query image, uses the existing search API and displays returned ranked gallery photos directly. Predicted groups are visibly unverified; identified groups appear only for a `CONFIDENT` service response. The page makes no external asset requests.

## Stage 8 — evaluation/clustering

**D-123 amendment:** AC-8-01/05/06/07 apply to the final six-row reduced experiment (three paired configurations, seed 1, first 100 accepted queries per split, full gallery, 20 warm-ups, three repeats). Historical full-grid/three-seed execution is superseded. Report limited coverage; do not claim independent K/L effects or seed variation. D-124 authorizes entering Stage 9 after documenting the Stage 8 review, with identity-dependent blocked outcomes retained.

- **AC-8-01:** all user-approved K/L combinations and seeds/repeats run on identical precomputed query embeddings and gallery.
- **AC-8-02:** LSH and exact are measured under identical C++ timing boundaries.
- **AC-8-03:** Candidate Recall@r and final exact-neighbour Top-r recall are reported independently of Person ID; person Top-1 accuracy is separately reported only from verified identity truth and otherwise remains blocked.
- **AC-8-04:** query time, speedup, candidate count, cosine comparisons, build time and memory where measurable are recorded.
- **AC-8-05:** raw observations and run manifest preserved; summary tables recompute from raw data.
- **AC-8-06:** recall-vs-time/speedup and K/L recall/latency charts have units and config labels.
- **AC-8-07:** interpretation reports losses and cases where LSH is slower than exact; no universal-best claim without a stated criterion.
- **AC-8-08:** where verified Person ID labels exist, Union-Find predicted groups are evaluated against held-out labels; labels are not clustering inputs. Without labels, this criterion is blocked and reported.
- **AC-8-09:** cluster chain-merge behavior is tested without labels; identity false positives/negatives are reported only when verified Person IDs are available and otherwise remain blocked.
- **AC-8-10:** known/unknown validation and held-out test sets are documented; false identifications and rejection outcomes are measured where verified identity truth permits. Missing labels are recorded as a blocker to these claims, never replaced by inferred truth.

## Stage 9 — final delivery

- **AC-9-01:** clean build/regression succeeds from documented commands.
- **AC-9-02:** a real query uploaded through Swagger completes full pipeline.
- **AC-9-03:** response returns the approved group of photos.
- **AC-9-04:** FR/NFR and slide traceability review complete.
- **AC-9-05:** complexity and worked examples match the actual code/logic.
- **AC-9-06:** final K/L tables/charts/report are reproducible.
- **AC-9-07:** AI declaration, source references, limitations and known failures documented.
