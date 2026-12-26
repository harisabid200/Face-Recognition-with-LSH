# FaceNet activation evidence — D-127

Status: **PASS for the approved label-independent FaceNet activation**. Original-model CPU inference, full frozen-slice preparation, persisted-bundle reuse and real loopback HTTP/API/photo tests passed. Identity confidence/group quality remain outside this pass and blocked without the previously required truth/tau.

**Subsequent retrieval issue (2026-12-26):** Functional activation did not establish adequate LSH retrieval quality. The user's reported query reproduced 0/5 exact-neighbour retention with demo K4/L1, versus 5/5 with K4/L4 on that one case. See [the audit](QUERY_RETRIEVAL_AUDIT.md). A validated quality-oriented runtime configuration and person-photo acceptance criterion remain unresolved; this activation pass must not be described as verified person recognition.

## Authorized assets and isolation

The user explicitly approved TensorFlow 2.21.0 CPU, the original FaceNet 20170512-110547 download, separate copies of the selected source photos, gallery preparation and real-image tests on 2026-12-26. No alternate model or mirror was used.

| Item | Recorded evidence |
|---|---|
| Original model source | `https://drive.google.com/file/d/0B5MzpY9kBtDVZ2RpVDYwWmxoSUk/view` |
| Archive | 191,972,345 bytes; SHA-256 `24a020c3d7794a590d834c4963f8a7c59819b8950a54fcb08e10b2a253ab0a30` |
| Extracted frozen graph | 93,333,131 bytes; SHA-256 `8bdc3aed34e577113a656b8e5d0274346f8967fa7f0f9d6f3fdcd9608a29b9e4` |
| Runtime | TensorFlow 2.21.0, CPU, Python 3.13 x64 in ignored `.venv-facenet` |
| Existing dlib extension reused | Official-source-built 20.0.1; unchanged binary SHA-256 `7c4dbe47674f30b13e000a610094d25b78eacfffa8ea8cb63c9ed234cbb13b5d` |
| Source view | 10,000 copied photos: 9,688 original accepted paths + 312 selected quarantined inputs |
| Source integrity | Every copied photo matched its original chunk's SHA-256; checkpoint record digests/model/slice and the frozen source manifest were checked |
| Frozen combined selection SHA-256 | `22d7d095c7f902d4c9c49a68c699056c8d44e53e15615b9b93227c522f7bdbf3` |

Model hashes are observed pins from the original source, not independently published author digests. Archive, weights, images, manifests, vectors, environment and acquisition/install receipts remain ignored/local. No dataset files were moved/deleted. Local receipts are under `local_assets/facenet_preflight/`.

The initial constrained dependency dry run correctly rejected TensorFlow in the current environment: it requires `flatbuffers>=25.9.23`, whereas the existing environment has 25.2.10. The new isolated environment avoids changing that installation; its full 159-entry package snapshot remained unchanged. Dlib's existing locally source-built package, extension and distribution metadata were reused byte-for-byte; no third-party binary provider was downloaded. Both environments pass `pip check`. The tested isolated package snapshot is in `requirements-facenet-lock.txt`.

## Real graph preflight

The original frozen graph declares unknown input/phase shapes, which the initially strict synthetic adapter rejected. Introspection confirmed `input:0` float32, scalar inference-mode usage, `embeddings:0` explicitly `[None,128]`, and trained bottleneck weights 1792×128. The compatibility fix accepts omitted input/phase metadata while supplying only RGB160 batches and scalar `False`; it still rejects incompatible declared inputs and non-native-128 outputs. The graph is never converted, sliced, projected or retrained.

Three fresh inferences on one real selected image produced 128 finite coordinates, identical repeated vectors and norm 1.0000000288291537. This is a functional/numerical smoke check, not identity accuracy or an embedding speed benchmark. The original graph hash is now pinned in the loader; changing both graph and local sidecar cannot bypass that check.

## Regression evidence so far

- `.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q`: **257 run, 247 passed, 10 opt-in skipped, 0 failures**, 50.221s.
- `.venv-facenet\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q`: **257 run, 247 passed, 10 opt-in skipped, 0 failures**, 47.014s.
- Both environment `python.exe -m pip check` commands: passed.
- Added regression coverage for unknown legacy input/phase metadata, incompatible declared image sizes, and tampering with both graph and profile.
- Final FaceNet suite with `$env:FACENET_LOCAL_CONFIG = (Resolve-Path project.facenet.local.json).Path` and `.venv-facenet\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q`: **257 run, 248 passed, 9 unrelated opt-in skipped, 0 failures**, 77.375s. This enabled the real model/C++ HTTP test.
- The real FaceNet test starts an ephemeral `127.0.0.1` Uvicorn listener through the normal launcher, fetches `/`, `/docs`, `/health`, uploads a real image in EXACT and LSH modes, receives five UNVERIFIED candidates, downloads returned photo bytes, shuts down and checks all four saved files remain unchanged. The configured blocking server call is replaced by the test's real ephemeral listener. It is not a browser or held-out accuracy test.
- Original dlib `$env:RUN_API_REAL_TESTS='1'`, `$env:CELEBA_DATASET_ROOT=<existing original root>`, `.venv\Scripts\python.exe -m unittest tests.test_api_real -v`: **1 passed**, 31.157s, real loopback uploads/photo retrieval with persistent-worker checks.
- `mingw32-make smoke test-engine-integration test-search-executor`: toolchain smoke and 7 named checks passed.
- `start-facenet.cmd --check` reports ready; missing-environment/invalid-argument/CWD checks passed. The original package snapshot and dlib gallery digest remain unchanged.

## Persisted FaceNet result and acceptance

The separate `local_assets/derived/celeba_d037_facenet128_v1` bundle was atomically published after all original selected inputs had outcomes:

| Split | Selected | Accepted 128-D vectors | Rejected |
|---|---|---|---|
| Gallery | 8,000 | 7,750 | 250 |
| Validation | 1,000 | 967 | 33 |
| Test | 1,000 | 971 | 29 |
| Total | 10,000 | 9,688 | 312 |

The unchanged pipeline reported 876.279s for the embedding-run portion, excluding adapter construction; this is not a C++ algorithm benchmark. Counts match dlib's counts on these inputs; the vectors are independently generated and their CSV digest differs from dlib's. No inference about model accuracy follows from equal acceptance counts.

| Saved file | SHA-256 |
|---|---|
| `audit.json` | `179d9948da510fa0d57159d8473e7364e0596b4dc11c7a837bf3f8251c4bbb35` |
| `gallery.csv` | `2e72a5f5ce135b327f0df61393490054a556e45fd61ec1ce2af3206c654b6a7b` |
| `validation_queries.csv` | `5f8fdc1f7deb5255cb67786b1257b9444d8c00cc2d5e5853e724465315a760f1` |
| `test_queries.csv` | `8258428a7402fd3ee247d04a9744b421ff8165308ba6fc3bdb2883a0439f63a5` |

A real `prepare` reuse check blocked any inference subprocess and still completed successfully; all four digests stayed identical. Startup loads these saved vectors and builds the in-memory C++ index once for that worker; it does not regenerate gallery embeddings. Real query images still receive fresh embeddings.

Start FaceNet with `.\start-facenet.cmd`, or dlib with `.\start.cmd`, then open `http://127.0.0.1:8000/`. Run one server on that port at a time and stop it with Ctrl+C. These use separate local configs/environments/bundles. All approved activation checks passed. Existing identity/tau boundaries remain unchanged; no FaceNet quality/K-L comparison was run, and historical measured results remain dlib results.
