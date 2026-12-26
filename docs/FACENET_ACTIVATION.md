# FaceNet activation evidence — D-127

Status: **IN PROGRESS**. Runtime/model preflight passed; full frozen-slice preparation is running. Dataset-backed API acceptance is pending publication of the separate FaceNet bundle.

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
- The real FaceNet API test is still skipped until its complete persisted bundle is available. It is not counted as passed above.

## Remaining activation checks

Finish atomic publication of `celeba_d037_facenet128_v1`, report measured per-split outcomes/checksums, verify existing-bundle reuse without inference, run the opt-in real FaceNet upload/worker/photo test, check the new startup shortcut, and document final acceptance. Existing dlib and identity/tau boundaries remain unchanged. No new K/L or model-quality comparison experiment is authorized by this addition.
