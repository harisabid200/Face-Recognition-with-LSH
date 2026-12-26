# File Index

## Start / agent instructions
- `AGENTS.md` — global rules, scope boundaries, stage gates, no-assumption policy.
- `docs/AGENTS.md` — documentation-specific update rules.
- `CODEX_HANDOFF.md` — Stage 0 first-task instruction and complete approved architecture.
- `README.md` — public project overview, quick start, measured results and limitations.
- `start.cmd` — repo-relative local application launcher; `--check` runs readiness checks.
- `project.facenet.example.json` — version-2 optional native-128 FaceNet configuration with a separate artifact directory.
- `docs/FACENET_SETUP.md` — FaceNet setup, pinned provenance, isolated environment and native-128 startup instructions.
- `docs/FACENET_ACTIVATION.md` — approved original-model acquisition, graph/native-128 evidence, isolated runtime and activation tests.
- `docs/QUERY_RETRIEVAL_AUDIT.md` — actual reported-query exact/LSH failure reproduction, vector checks, table-count probes and unresolved recognition-quality boundary.
- `requirements-facenet.txt`, `requirements-facenet-lock.txt` — optional direct dependencies and tested Windows/Python 3.13 environment snapshot.
- `start-facenet.cmd` — explicit isolated-environment/config launcher; `--check` verifies readiness.
- `python/embedding_backends.py`, `python/embedding_profile.py`, `python/facenet_embedding.py` — backend construction, versioned model compatibility and optional native-128 adapter.
- `requirements-api.txt` — pinned minimal local FastAPI, multipart-upload and ASGI-server packages for Stage 7.

## Project context/specification (`docs/`)
- `docs/PROJECT_CONTEXT.md` — original problem statement, dataset provenance, confirmed/open design.
- `docs/DATASET_VALIDATION.md` — actual CelebA file/identity-label checks and usage-term blocker.
- `docs/SCOPE.md` — required/out-of-scope boundaries and scope-change control.
- `docs/REQUIREMENTS.md` — FR/NFR requirements.
- `docs/TRACEABILITY_MATRIX.md` — FR/NFR/Phase 2 slide requirement -> tests/review mapping.
- `docs/ARCHITECTURE.md` — Python/C++/FastAPI/persistent IPC boundaries.
- `docs/DATA_CONTRACT.md` — approved offline gallery CSV and counted-line runtime pipe formats plus logical schemas.
- `docs/DSA_DESIGN.md` — custom Dynamic Array, Hash Table, Max Heap and Union-Find requirements.
- `docs/ALGORITHMS.md` — embedding, LSH, candidate ranking, exact search and clustering contracts.
- `docs/COMPLEXITY.md` — complexity variables and actual implementation verification rule.
- `docs/CLUSTERING_PLAN.md` — selected Union-Find, approved raw grouping rules and remaining validation/display choices.
- `docs/EVALUATION_PLAN.md` — mandatory K/L speed/recall experiment.
- `docs/RESULTS_FORMAT.md` — raw observations, summary tables, plots and cluster report.
- `docs/RUN_LOCAL_SEARCH.md` — tested PowerShell instructions for one manual local image search before Stage 7.

## Control / quality
- `docs/DECISIONS.md` — append-only confirmed choices.
- `docs/OPEN_QUESTIONS.md` — blockers grouped by stage; Codex asks only current-stage questions.
- `docs/PROGRESS.md` — current state and session log.
- `docs/STAGES.md` — user-approved development order and stage gates.
- `docs/ACCEPTANCE_CRITERIA.md` — measurable pass conditions by stage.
- `docs/TEST_PLAN.md` — predefined unit, integration, API, cluster and evaluation test IDs.
- `docs/AI_AND_CHANGE_CONTROL.md` — AI-use disclosure and scope/change-control process.
- `docs/REFERENCES.md` — algorithm/dataset/reference sources.
- `docs/STAGE1_CLOSURE_PROPOSAL.md` — approved Stage 1 closing contract, recorded by D-051..D-053.
- `docs/STAGE4_MODEL_PREFLIGHT.md` — D-074 read-only official dlib source/model/build-tool provenance and local prerequisite report.

## Stage 2 implementation and checks
- `templates/dynamic_array.hpp` — D-030 custom contiguous Dynamic Array implementation.
- `tests/test_dynamic_array.cpp` — deterministic DA-01..08 structure tests and allocation/copy failure fixtures.
- `tests/test_dynamic_array_default.cpp` — isolated smoke check using the production allocation path.
- `templates/hash_table.hpp` — D-031/D-054 packed SignatureKey and custom separate-chaining Hash Table.
- `tests/test_hash_table.cpp` — deterministic HASH-01..06 and LSH-08 tests with allocation-failure fixtures.
- `tests/test_hash_table_default.cpp` — isolated smoke check using the production Hash Table allocation path.
- `templates/max_heap.hpp` — D-032 custom finite-score Max Heap with deterministic score/index ranking.
- `tests/test_max_heap.cpp` — deterministic HEAP-01..07 tests and allocation-failure fixtures.
- `tests/test_max_heap_default.cpp` — isolated smoke check using the production Max Heap allocation path.
- `templates/union_find.hpp` — D-034 custom parent/size Union-Find with path compression and deterministic union-by-size.
- `tests/test_union_find.cpp` — deterministic UF-01..12 primitive tests, including reset failure and path inspection.
- `tests/test_union_find_default.cpp` — isolated smoke check using the production Union-Find allocation path.
- `Makefile` — approved C++14 smoke, engine and worker test targets; generated test executables are built under ignored `tests/bin/`.
- `.gitignore` — excludes generated local test executables and runtime worker from Git.

## Stage 3 implementation and checks
- `cpp/gallery_record.hpp` — D-058 dataset-independent opaque Face ID and fixed 128-double record with record-level validation.
- `tests/test_gallery_record.cpp` — REC-01..05 synthetic record validation/storage tests.
- `cpp/gallery_import.hpp` and `cpp/gallery_import.cpp` — D-038/D-060 transactional offline ASCII/LF CSV importer.
- `tests/test_gallery_import.cpp` — IMP-01..08 valid/malformed/duplicate/numeric/transaction tests.
- `tests/test_gallery_import_failure.cpp` — IMP-09 injected allocation-failure transaction check.
- `cpp/lsh_signature.hpp` and `cpp/lsh_signature.cpp` — D-041/D-061 Gaussian hyperplane generation and canonical packed signatures.
- `tests/test_lsh_signature.cpp` — deterministic LSH-01..05/09..10 sign, bit-order, draw-order and numeric tests.
- `tests/test_lsh_signature_failure.cpp` — LSH-11 injected allocation-failure transaction check.
- `cpp/lsh_index.hpp` and `cpp/lsh_index.cpp` — D-062 transactional L-table index and exact-bucket lookup.
- `tests/test_lsh_index.cpp` — LSH-06/07/10, CAND-01/04 and INDEX-01..03 synthetic index fixtures.
- `tests/test_lsh_index_failure.cpp` — INDEX-04 injected failed-rebuild preservation check.
- `cpp/candidate_collector.hpp` and `cpp/candidate_collector.cpp` — D-063 reusable epoch-stamp candidate merge and deduplication.
- `tests/test_candidates.cpp` — CAND-02/03/05/06 and COL-01..03 deterministic collector tests.
- `tests/test_candidates_failure.cpp` — COL-04 injected allocation-failure preservation check.
- `cpp/cosine.hpp` and `cpp/cosine.cpp` — D-064 shared direct binary64 norm validation and cosine scoring.
- `tests/test_cosine.cpp` — COS-01..04/06..07 deterministic numeric and clamp checks.
- `tests/test_cosine_index.cpp` — INDEX-05 index preflight and failed-rebuild preservation check.
- `cpp/search.hpp` and `cpp/search.cpp` — D-065 raw ranked LSH search and result counters.
- `tests/test_search_lsh.cpp` — QUERY-01/02/06..08 and RANK-01/02 deterministic search tests.
- `tests/test_search_lsh_failure.cpp` — RANK-03 injected allocation-failure result preservation check.
- `tests/test_search_exact.cpp` — QUERY-03..05 and EXACT-01 deterministic baseline and raw-LSH comparison tests.
- `tests/test_search_exact_failure.cpp` — EXACT-02 injected allocation-failure result preservation check.
- `cpp/co_bucket_pairs.hpp` and `cpp/co_bucket_pairs.cpp` — D-067 custom packed co-bucket pair deduplication and stream.
- `tests/test_co_bucket_pairs.cpp` — CLUST-09/10/11-pairs and PAIR-01/02 deterministic pair-source tests.
- `tests/test_co_bucket_pairs_failure.cpp` — PAIR-03 failed-rebuild preservation test.
- `cpp/predicted_components.hpp` and `cpp/predicted_components.cpp` — D-068 transactional cosine-threshold custom Union-Find component owner.
- `tests/test_predicted_components.cpp` — CLUST-12..15/17/18 and COMP-01 synthetic component tests.
- `tests/test_predicted_components_failure.cpp` — CLUST-20 component allocation-failure preservation check.
- `cpp/raw_group.hpp` and `cpp/raw_group.cpp` — D-069 raw top-hit component Face ID output.
- `tests/test_raw_group.cpp` — GROUP-01/02/07/08 and RESOLVE-01 synthetic resolution tests.
- `tests/test_raw_group_failure.cpp` — RESOLVE-02 injected allocation-failure preservation check.
- `tests/test_engine_integration.cpp` — ENGINE-01 synthetic CSV-to-search-to-group standalone C++ integration fixture.

## Stage 4 implementation and checks

- `python/__init__.py` — Python pipeline package marker.
- `python/celeba_manifest.py` — D-037/D-038 immutable in-memory frozen CelebA image manifest and opaque Face ID derivation.
- `tests/test_celeba_manifest.py` — synthetic and read-only extracted-dataset manifest checks (DSDATA-02/07/11/12, DATA-04/09/13/14).
- `python/gallery_export.py` — D-038 in-memory Python gallery CSV encoder with complete selected-image acceptance/rejection accounting.
- `tests/test_gallery_export.py` — synthetic exporter validation and one-shot C++ importer round-trip (DATA-01..05/07/08/15 where applicable).
- `tests/test_gallery_export_roundtrip.cpp` — test-only stdin harness for exact binary64/order verification through the existing C++ importer.
- `python/embedding_validation.py` — D-075 shared 128-finite-binary64 descriptor validator for later gallery/query inference and current exporter.
- `tests/test_embedding_validation.py` — synthetic PY-05 dimension/type/finite/binary64 boundary checks.
- `python/face_embedding.py` — D-076 path-based approved dlib gallery/query image-to-descriptor adapter, with lazy model loading and typed failures.
- `tests/test_face_embedding.py` — fake-dlib PY-02..05 synthetic control-flow and failure fixtures.
- `tests/test_face_embedding_real.py` — opt-in real dlib inference fixtures; the frozen Stage 4 run is recorded in `docs/STAGE4_DATA_RUN.md`.

## Stage 5 implementation and checks

- `cpp/worker_main.cpp` — persistent local C++ worker with READY/QUIT, bounded SEARCH pipe framing and optional predicted components.
- `cpp/search_request.hpp/.cpp`, `cpp/search_executor.hpp/.cpp`, `cpp/response_protocol.hpp/.cpp` — raw request parsing, C++ search/group composition and counted response encoding.
- `python/search_request_protocol.py`, `python/response_protocol.py` — pure Python SEARCH encoder and counted response decoder.
- `python/worker_client.py` — verified artifact preflight and Python startup/QUIT, sequential raw SEARCH and later-request worker recovery.
- `tests/test_worker_startup.py`, `tests/test_worker_tau.py`, `tests/test_worker_search.py`, `tests/test_worker_client.py` — worker startup, live SEARCH and lifecycle failure fixtures.
- `tests/test_search_request_protocol.py`, `tests/test_response_protocol.py` — Python pipe codec fixtures, including one-shot live worker round trip.
- `tests/bin/` — ignored local output directory for 37 generated test/smoke/importer executables; `sfr_worker.exe` is the separate runtime worker at root.

## Stage 6 implementation and checks

- `python/gallery_catalog.py` — verified accepted-gallery Face ID to relative image reference and contained local file resolver.
- `tests/test_gallery_catalog.py` — synthetic CAT-01..07 catalog, safety and artifact-integrity fixtures.
- `python/service_mapping.py` — pure validated raw C++ result to ranked/group photo-reference mapping.
- `tests/test_service_mapping.py` — synthetic MAP-01..05 order, full group, empty/error and path-leak fixtures.
- `python/application_service.py` — trusted-path and byte-input fresh embedding, raw worker search and normal unlabeled exact-fallback orchestration.
- `tests/test_application_service_path.py` — SVCPATH-01..07 synthetic orchestration and live C++ worker fixtures.
- `tests/test_application_service_bytes.py` — UPLOAD-01..06 bounded JPEG/PNG byte staging and cleanup fixtures.
- `python/service_response.py` — D-052 unlabeled result projection and explicit empty-gallery response.
- `tests/test_service_response.py` — SVCRESP-01..05 unlabeled message, group, mode and no-leak fixtures.
- `tests/test_service_unverified_search.py` — NORMAL-01..07 normal service search, exact fallback, empty-gallery and failure fixtures.

## Stage 7 implementation and checks

- `docs/STAGE7_SWAGGER_ASSETS.md` — D-113 official Swagger UI 5.36.0 provenance, integrity, hashes and local browser check.
- `docs/STAGE7_GATE.md` — Stage 7 AC-7-01..07 evidence, label-dependent limits and Stage 8 gate status.
- `python/static/swagger_ui/` — pinned Swagger JS/CSS and required license notices served locally by `/docs`.
- `.gitattributes` — preserves the exact verified Swagger asset bytes across checkouts.
- `tests/test_api_docs.py` — API-05 local-only Swagger HTML and static-asset tests.
- `python/static/search_ui/` — D-114 local HTML/CSS/JavaScript page for direct ranked photo and predicted-group viewing.
- `tests/test_api_visual.py` — API-09 root page and local-asset tests; an ignored browser probe covers E2E-06.
- `requirements-api.txt` — pinned approved local API runtime packages.
- `python/api.py` — local FastAPI app factory with health, multipart search and contained gallery-photo routes.
- `tests/asgi_probe.py`, `tests/test_api_health.py`, `tests/test_api_search.py` — standard-library ASGI probe and synthetic API-01..03/08 readiness, upload, error and group cases.
- `python/run_api.py`, `tests/test_run_api.py` — explicit local loopback launcher and API-04/06 startup tests.
- `tests/test_api_real.py` — opt-in real Uvicorn/Swagger/upload integration check over frozen local assets.
- `tests/test_api_group_live.py` — deterministic synthetic multipart API-to-C++ predicted group transport test.
- `tests/test_api_photos.py` — API-07 photo serving, 404/500 and path-disclosure fixtures.
- `docs/RUN_LOCAL_API.md` — current local Swagger startup and upload procedure.

## Final reduced evaluation (D-123)

- `docs/DSA_STUDY_NOTES.md` — full C++ concept/code walkthrough, brief Python map, complexities, exercises and viva explanations.
- `docs/DSA_VIVA_QUICK_SHEET.md` — concise revision sheet for the implemented engine and measured reduced experiment.

- `docs/FINAL_REPORT.md`, `docs/DEMO_GUIDE.md` — final architecture/DSA/limitations/AI declaration and local photo demo commands.
- `docs/WORKED_EXAMPLE.md` — hand-checkable synthetic signatures, candidate deduplication, cosine/heap order and predicted group example.
- `docs/STAGE9_GATE.md` — final build, regression, real browser/API evidence, acceptance and known blockers.
- `tests/test_final_assets.py` — opt-in accepted-photo inventory after the approved quarantine.
- `tests/browser/` — preserved optional local Swagger and visual Chrome smoke checks, with usage notes.

- `evaluation/reduced_benchmark.py`, `tests/test_reduced_benchmark.py` — final six-row evidence runner, raw audit, regeneration and synthetic checks.
- `docs/STAGE8_GATE.md` — reduced dataset results, acceptance status, raw checksum and reproduction commands.
- `results/stage8_reduced_verified_v1/` — final manifest, five sidecars, summary JSON/CSV, two SVG charts and interpretation; large `raw.jsonl` is retained locally and excluded from Git.

## Portable setup (D-125)

- `project.example.json` — versioned relative-path example; `project.local.json` is private and ignored.
- `python/project_config.py`, `python/project.py` — strict local configuration, setup checks, build/prepare and one-command loopback launcher.
- `python/kaggle_dataset.py` — explicit authenticated Kaggle acquisition or local-ZIP import, checked extraction and frozen-source validation.
- `tests/test_project_setup.py`, `tests/test_kaggle_dataset.py` — synthetic portability, no-overwrite, download-failure and archive-boundary tests.
- `docs/PORTABLE_SETUP.md` — clone prerequisites, Kaggle login/download/import, asset layout, preparation/reuse, launch commands and tested limits.

## Scoped instructions
- `templates/AGENTS.md` — custom DSA code rules.
- `cpp/AGENTS.md` — standalone C++ engine and IPC responsibilities.
- `python/AGENTS.md` — Python pipeline/service/FastAPI responsibilities.
- `evaluation/AGENTS.md` — K/L experiment and reporting rules.
- `tests/AGENTS.md` — test quality and evidence rules.
- `docs/AGENTS.md` — documentation update rules.

## Local Codex skills
- `.agents/skills/custom-dsa-structures/SKILL.md`
- `.agents/skills/lsh-face-search/SKILL.md`
- `.agents/skills/face-embedding-pipeline/SKILL.md`
- `.agents/skills/evaluation-tradeoff-analysis/SKILL.md`
- `.agents/skills/test-first-development/SKILL.md`

The index must match actual paths in the archive. Do not add a file to this index without creating it.
