# Stage 7 gate review — local FastAPI, Swagger and visual search

**Status: PASS for the approved label-independent path; identity-dependent
outcomes remain BLOCKED.** The API runs on `127.0.0.1`, uses a persistent C++
worker, accepts a real query JPEG through Swagger or D-114's visual page,
returns ranked gallery photo URLs, and displays actual result images. D-113
removed external Swagger asset requests. No Person ID, calibrated confidence threshold, person accuracy,
verified same-person group or final K/L result is claimed. Stage 8 has not
started and requires a separate user gate approval.

## Acceptance criteria

| Criterion | Status | Evidence and limit |
|---|---|---|
| AC-7-01 thin routes | PASS | `python/api.py` delegates readiness, search and photo lookup to `SearchService`; API-01..03/07/08 route tests pass. Search/cluster algorithms remain in C++. |
| AC-7-02 Swagger upload | PASS | A headless Chrome run opened `/docs`, used the file picker and **Execute** for a real accepted validation JPEG, inspected HTTP 200 JSON with five ranked candidates, and opened a returned JPEG URL. External page requests were blocked; zero were attempted. Manual steps are in `docs/RUN_LOCAL_API.md`. |
| AC-7-03 loopback | PASS | `python.run_api` fixes host `127.0.0.1`; API-04/06 startup tests, the opt-in live test and browser smoke observed a loopback socket. |
| AC-7-04 stable errors | PASS | API-03/07 cover malformed/oversize/unsupported uploads, typed image/model/worker failures and photo 404/500 with path-free `{code,message}`. OpenAPI documents error schemas. |
| AC-7-05 confident group | PASS for approved response shape; BLOCKED for real confident identification | API-08 serializes a synthetic `CONFIDENT` response with the complete three-photo `identified_group` even when `r=1`. Without verified labels and a calibrated criterion the live service correctly emits no identified group. |
| AC-7-06 scope | PASS | D-114 explicitly approved the minimal local HTML/CSS/JavaScript photo page after the initial gate. No React, database, authentication, remote deployment or broader frontend was added. |
| AC-7-07 unknown-person wording | PASS for unlabeled `UNVERIFIED` response; BLOCKED for validated out-of-gallery rejection | API-08 and live upload return D-052's exact message and unconfirmed ranked candidates. Verified out-of-gallery truth and a rejection threshold are unavailable without valid identity labels. Cosine remains a similarity, not a probability. |
| AC-7-08 visual photo page (D-114) | PASS | API-09 route/asset tests and E2E-06 real browser upload show five ranked image cards; all five gallery images decoded at width 178 pixels. A synthetic two-photo predicted group appeared under an explicit unverified heading. External page requests: zero. |

## Executed checks

| Command/check | Result |
|---|---|
| `.venv\Scripts\python.exe -m unittest tests.test_api_docs tests.test_api_search tests.test_api_photos tests.test_api_health -q` | 15 passed, 0 failed, 0 skipped. |
| `.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q` | 149 passed of 156, 0 failed, 7 opt-in skipped after D-114. |
| `.venv\Scripts\python.exe -m unittest tests.test_api_visual tests.test_api_docs -q` | 4 passed, 0 failed, 0 skipped; `/` and local assets, plus `/docs` regression. |
| `$env:RUN_API_REAL_TESTS='1'; $env:CELEBA_DATASET_ROOT='C:\Users\DELL\Downloads\archive'; .venv\Scripts\python.exe -m unittest tests.test_api_real -q` | 1 passed, 0 failed, 0 skipped; real dlib inference, persistent worker, loopback upload and exact candidate photo bytes. |
| `.venv\Scripts\python.exe tests\bin\stage7_browser_smoke.py` | One-off ignored local Chrome/Playwright probe passed: HTTP 200 search, 5 ranked candidates, HTTP 200 photo, 0 failed requests, 0 external request attempts. It was run with external page requests blocked and elevated local process permission; it is not a committed CI test. |
| `.venv\Scripts\python.exe tests\bin\stage7_visual_smoke.py` | One-off ignored local Chrome/Playwright probe passed on D-114's `/` page: HTTP 200 real search, 5 rendered candidate cards and 5 decoded gallery photos, synthetic 2-photo predicted group labelled unverified, 0 external requests. Screenshot in ignored `local_assets/visual_search_smoke.png`. |
| `.venv\Scripts\python.exe -m pip check` | No broken requirements. |
| `git diff --cached --check` before Task 8 commit | Passed. D-113's upstream assets are marked `-text -diff` to preserve verified bytes. |

The default suite's seven skips are opt-in real asset checks; they are not
counted as passes. The separately enabled real API test above passed. A valid
Person ID mapping is still absent from the extracted dataset, so E2E-04/05
cannot establish actual unknown-person rejection or confident identification.
The approved Stage 8 K/L and grouping evaluation remains the next stage, only
after explicit user approval.
