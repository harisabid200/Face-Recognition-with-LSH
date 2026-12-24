# Stage 9 final delivery review — 2026-12-24

**PASS for the approved label-independent retrieval delivery; identity-dependent outcomes remain BLOCKED.** D-124 authorized completion after the reduced Stage 8 review. This is not a claim that every original identity acceptance criterion passed. Final user acceptance remains the user's decision.

## Executed verification

Commands were run from repository root using the existing environment; nothing was installed or downloaded.

| Check / exact command | Result |
|---|---|
| `mingw32-make -B 'CXXFLAGS=-std=c++14 -Wall -Wextra -pedantic -O2 -DNDEBUG' smoke test-dynamic-array test-hash-table test-max-heap test-union-find test-gallery-record test-gallery-import test-lsh-signature test-lsh-index test-candidates test-cosine test-search-lsh test-search-exact test-co-bucket-pairs test-predicted-components test-raw-group test-engine-integration test-search-request test-response-protocol test-search-executor test-evaluation-output` | Exit 0; 148 named checks, four production allocation checks and smoke passed; 0 failed/skipped. Forced rebuild verifies current headers/source. |
| `mingw32-make -B build-worker build-worker-group-failure build-real-gallery-import build-gallery-export-roundtrip` | Exit 0; application worker and three integration helpers rebuilt with ordinary C++14 flags. |
| `.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q` | 226 run: **217 passed, 9 opt-in skipped, 0 failed**. Synthetic API error-test output includes an intentional multipart parser diagnostic. |
| `$env:RUN_API_REAL_TESTS='1'; $env:CELEBA_DATASET_ROOT='C:\Users\DELL\Downloads\archive'; .venv\Scripts\python.exe -m unittest tests.test_api_real -q` | **1 passed**, 0 failed/skipped. Fresh dlib inference, real loopback upload/photo serving, five unverified ranked candidates, repeat determinism and same worker PID. |
| `$env:RUN_FINAL_ASSET_TESTS='1'; $env:CELEBA_DATASET_ROOT='C:\Users\DELL\Downloads\archive'; .venv\Scripts\python.exe -m unittest tests.test_final_assets -v` | **1 passed**, 0 failed/skipped. All 9,688 accepted image paths exist, remain contained, have unique Face IDs and match persisted split counts/hashes. |
| `.venv\Scripts\python.exe tests/browser/swagger_smoke.py` | Exit 0. Chrome file picker/Execute, real HTTP 200 upload, five ranked results and HTTP 200 JPEG; host 127.0.0.1, zero external requests. |
| `.venv\Scripts\python.exe tests/browser/visual_smoke.py` | Exit 0. Five real photo cards, all decoded at width 178, HTTP 200, visible unverified status; injected synthetic two-photo group correctly labeled; zero external requests. Screenshot remains local. |
| `.venv\Scripts\python.exe -m pip check` | No broken requirements. |
| `rg -n -e std::vector -e std::unordered_map -e std::map -e std::priority_queue -e std::sort cpp templates -g '*.cpp' -g '*.hpp'` | No banned structure/algorithm usages found in implementation source. Custom ownership/growth, chains, heap and parent arrays also reviewed. |
| `.venv\Scripts\python.exe -m evaluation.reduced_benchmark audit results/stage8_reduced_verified_v1` | Exit 0, six rows; hashes, complete raw schedule, candidate evidence, timing arithmetic and storage reconcile; see STAGE8_GATE.md. |

The nine default skips are optional local-asset checks, not passes. Real API and final accepted-photo checks were separately enabled above. Existing original-manifest/dlib/full-artifact probes require the pre-quarantine selected-image layout and were not silently redefined.

## Historical dataset-path failure retained

An initial full-suite invocation enabled `RUN_API_REAL_TESTS=1` and `CELEBA_DATASET_ROOT`, which also enabled the historical original-dataset inventory check. It ran 225 tests with one error and six skips: `test_approved_extracted_dataset` failed on selected image `000220.jpg`. The user-approved quarantine moved unused/rejected photos out of the original image directory. That historical builder requires every original selected path, including rejected photos, whereas final runtime/benchmark use persisted accepted artifacts. No dataset files were restored or fabricated, and no test was disabled to hide the failure. The default suite, separate real API check and new accepted-photo inventory passed. Rebuilding the original 10,000-source-image preprocessing selection requires access to the quarantined selected photos or the original extract; this remains an environment limitation for that historical regeneration path.

## Acceptance review

| Criterion | Status | Evidence/limit |
|---|---|---|
| AC-9-01 reproducible build/regression | PASS for available runtime assets; historical re-extraction limited | Forced optimized/current-worker builds and default suite pass. Original full-image preprocessing checks require the pre-quarantine layout described above. |
| AC-9-02 real Swagger pipeline | PASS | Chrome real upload plus loopback integration, fresh inference, persisted gallery, worker and photo response. |
| AC-9-03 photo group | PASS for implementation/synthetic transport; real identity outcome BLOCKED | C++ Union-Find/component/raw-group suites and API group tests pass; browser labels synthetic predicted groups. No dataset tau/identity truth was supplied, so no real identified group is claimed. |
| AC-9-04 requirements/slide review | PASS for implemented scope with explicit blockers | Review below and TRACEABILITY_MATRIX.md. Team/member/course-policy fields must be supplied by the student; no names, dates or course acceptance invented. |
| AC-9-05 complexity/example | PASS | FINAL_REPORT.md and COMPLEXITY.md match direct loops/ownership; WORKED_EXAMPLE.md independently traces signs, dedup, cosine, heap ties and explicit-tau grouping. |
| AC-9-06 reproducible reduced results | PASS locally | Raw, hashes and runner preserved; versioned sidecars/manifest/CSV/JSON/SVG/report. Raw is 145,997,754 bytes and intentionally local; rerun required on a fresh checkout. |
| AC-9-07 declaration/references/limits | PASS as documentation | FINAL_REPORT.md honestly declares Codex/OpenCode/DeepSeek assistance and identifies source provenance and limitations; institutional disclosure/approval is not asserted. |

## Requirement and slide review

- FR-01..06: approved dataset/model/128-D pipeline, persisted artifacts and accepted counts; original preprocessing regeneration has the quarantine-path limitation above. FR-02's verified labels remain unavailable.
- FR-07..12/15: C++ custom LSH/hash/candidate/cosine/heap/exact tests pass; D-123 fixes final paired settings without changing engine parameters or architecture.
- FR-13..14: Union-Find mechanics, full-member transport and display policy pass synthetic tests; dataset identity/group quality remains blocked by labels/tau.
- FR-16..18/25: reduced raw-backed comparison, precomputed queries, costs and reproducible tables/charts pass; single seed/100-query scope limits generalization and cannot isolate K versus L.
- FR-19..24: framed persistent subprocess, service fallback/error handling, fresh query inference, thin FastAPI, loopback visual/Swagger/photo paths pass. Validated confident/rejected identity outcomes remain blocked under D-052.
- NFR-01..12/14..15: custom source/complexity, contracts, split integrity, failure/recovery, local operation and traceable measured evidence reviewed through tests and documents. NFR-13's identity validation remains BLOCKED without independent truth. No claim of person accuracy or probability is made.
- DOC-01..12 / Phase 2 slide content: project title/scope, architecture, data records, custom ADTs, algorithms, complexity, worked build/query example, error cases, evaluation, stage history and AI/source declaration are covered by FINAL_REPORT.md, WORKED_EXAMPLE.md, DEMO_GUIDE.md, stage gates and TRACEABILITY_MATRIX.md. These are report/demo source materials, not a generated slide deck or an assertion of course acceptance. Student/team allocation metadata and institutional policy confirmation remain the student's responsibility.

## Delivered behavior and limits

The local photo page accepts a query image, creates a fresh 128-D embedding and displays actual closest gallery images using the persistent C++ LSH or exact engine. Results correctly remain `UNVERIFIED`; no numeric rejection threshold or Person ID was invented. Saved gallery embeddings are reused. Dataset-backed predicted groups await explicit tau; verified same-person groups and calibrated confidence await valid annotations and validation. A measured runtime K/L preference has not been automatically selected.

See [DEMO_GUIDE.md](DEMO_GUIDE.md) for launch/stop commands and [FINAL_REPORT.md](FINAL_REPORT.md) for the final project explanation. No later stage or unapproved feature is started.
