# Stage 8 Task 1 — optimized worker and largest-index preflight

**Status: PASS for EVAL-29.** This is a capacity and correctness preflight, not a K/L benchmark or an identity evaluation. The user approved this bounded task and independent agent review after D-115's Stage 8 entry approval.

## Frozen input and machine

- Bundle: ignored `local_assets/derived/celeba_d037_dlib2001_v1/`, verified by `read_artifacts`. Accepted gallery **7,750/8,000**; accepted validation **967/1,000**; accepted final test **971/1,000**. No failed image was replaced. The gallery CSV is **21,379,944 bytes**, SHA-256 `cf35b482e2d6878a5a7c8ca251a302ccd35c08837c71408e935536d733c20790`.
- Index: **K=16, L=16, seed=1**, with **no tau** and therefore no predicted component build. The one sample query came from the first accepted frozen validation vector. The final-test vectors were verified but not queried or used for a choice.
- Compiler: MinGW.org `g++.exe` GCC **6.3.0**; target reported by `g++ -dumpmachine`: **`mingw32` (32-bit)**. Build command flags: `-std=c++14 -Wall -Wextra -pedantic -O2 -DNDEBUG`. GNU Make **3.82.90**.
- Host: Microsoft Windows 11 Pro, version **10.0.26300**, 64-bit; Intel Core i5-9400H at 2.50 GHz, 8 logical processors; physical RAM **8,361,512,960 bytes**. Machine details were read with `Get-CimInstance`.
- Source revision at task start: `d46fbba2aeea30bf784784234b7ab7e8f5fa620f`. **The tested source is the Task 1 completion commit containing this report**, which adds the binary64 cosine and LSH-09 fixture corrections; its exact SHA is recorded in the completion message and Git history. The separate ignored executable `tests/bin/sfr_worker_eval_preflight.exe` has SHA-256 `575774a6c5f965e6b8f90d44d27ee766d91297341726400edf12e8db311bbae6`.

## Correctness findings and tests

An initial optimized run failed `COS-06`: 32-bit x87 retained widened norm/dot intermediates and bypassed the required direct binary64 underflow check. `cpp/cosine.cpp` now stores arithmetic results at binary64 boundaries before checking them, preserving D-064's specified numeric behavior. A broader optimized run then failed `LSH-09` because its independent normal draw remained in an x87 register while the generated normal was stored as binary64. The test now stores the reference draw as binary64 before exact equality. The hyperplane generator and its seed/order contract were not changed. No test was disabled or weakened.

| Check | Exact command or procedure | Result |
|---|---|---|
| Optimized worker build | `mingw32-make -B 'CXXFLAGS=-std=c++14 -Wall -Wextra -pedantic -O2 -DNDEBUG' 'WORKER_EXE=tests/bin/sfr_worker_eval_preflight.exe' build-worker` | PASS, separate ignored executable; root worker untouched |
| Optimized C++ suite | `mingw32-make -B 'CXXFLAGS=-std=c++14 -Wall -Wextra -pedantic -O2 -DNDEBUG'` with the 20 smoke and `test-*` targets below in two batches; then repeat all 20 targets without `-B`, saving output in ignored `tests/bin/stage8_optimized_cpp_tests.log` | PASS: **138/138** named checks, **0** fail, **0** skip; toolchain smoke also passed |
| Normal-build numeric regression | `mingw32-make -B test-cosine test-lsh-signature` | PASS: **15/15** named checks, **0** fail, **0** skip |
| Python regression | `.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q` | PASS: **149/156**, **0** fail, **7** opt-in skips |
| Full-gallery worker preflight | One-off Python stdin script using `read_artifacts(run_dir)`, then `WorkerClient(run_dir=..., worker_executable=..., k=16, l=16, seed=1, tau=None)`, `start()`, raw `search(mode='LSH', r=5, embedding=first_validation_vector)`, raw `search(mode='EXACT', r=5, embedding=same_vector)`, `close()` | PASS: `READY` confirmed 7,750 gallery IDs; both searches returned 5 ranked results; exact reported 7,750 comparisons; clean `BYE`/exit |

The 20 optimized suite targets were `smoke`, `test-dynamic-array`, `test-hash-table`, `test-max-heap`, `test-union-find`, `test-gallery-record`, `test-gallery-import`, `test-lsh-signature`, `test-lsh-index`, `test-candidates`, `test-cosine`, `test-search-lsh`, `test-search-exact`, `test-co-bucket-pairs`, `test-predicted-components`, `test-raw-group`, `test-engine-integration`, `test-search-request`, `test-response-protocol` and `test-search-executor`.

The first optimized build/test batch used `test-gallery-import test-lsh-index test-candidates test-cosine test-search-lsh test-search-exact test-engine-integration test-search-executor test-search-request test-response-protocol`. The second used `smoke test-dynamic-array test-hash-table test-max-heap test-union-find test-gallery-record test-lsh-signature test-co-bucket-pairs test-predicted-components test-raw-group`. After fixing the two failures, the affected batches and then all 20 targets were rerun. The full-gallery stdin check was:

```python
audit, parsed = read_artifacts(run_dir)
assert (len(parsed["gallery"][0]), len(parsed["validation"][0]), len(parsed["test"][0])) == (7750, 967, 971)
client = WorkerClient(run_dir=run_dir, worker_executable=worker,
                      k=16, l=16, seed=1, tau=None)
client.start()
assert client.ready and len(client.gallery_face_ids) == 7750
query = parsed["validation"][1][0]
lsh = client.search(mode="LSH", r=5, embedding=query)
exact = client.search(mode="EXACT", r=5, embedding=query)
assert len(lsh.ranked) == len(exact.ranked) == 5
assert exact.comparison_count == 7750
client.close()
```

The preflight LSH response reported 3,303 candidates/comparisons; exact reported 7,750. These are diagnostics from **one** validation query, not recall, timing, a configuration ranking or a same-person claim. The saved worker executable and test log remain ignored local artifacts, not Git assets.

## Acceptance and limits

- **EVAL-29 / D-045 preflight: PASS.** The approved 32-bit target loaded the full accepted gallery and the largest approved K/L index; the optimized worker and correctness tests passed. A toolchain change is not needed for this preflight.
- **Stage 8 AC-8-01..10: pending** the separately approved bounded evaluation tasks; this preflight does not satisfy the 60-run grid or chart requirements.
- Verified Person IDs are still absent. Person accuracy, validated known/unknown rejection and ground-truth group assessment remain blocked. No tau was supplied, so this task did not assess predicted groups.
