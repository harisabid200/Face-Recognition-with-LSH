# Stage 4 Real dlib Smoke Test — 2026-12-20

## Scope

D-080 checks the existing D-076 adapter with the official dlib 20.0.1 package and D-079 model weights. It probes at most the first 10 entries of each D-037 frozen gallery, validation and final-test split, in manifest order, until one image per split is accepted. This is a bounded functional check, not a change to the frozen slice or a benchmark sample. No Person ID, person-accuracy or group-quality claim is made.

## Observed probes

All three first entries succeeded, so each split had one attempt, one acceptance and zero recorded rejections. The same `DlibFaceEmbedder` instance and `embed_image` method processed gallery and query paths. Each accepted result contained exactly 128 finite binary64 values; a second call on the same image returned an exactly equal tuple.

| Split | Frozen image reference | Opaque Face ID | Source image SHA-256 | Attempts / accepted / rejected |
|---|---|---|---|---|
| Gallery | `img_align_celeba/img_align_celeba/000069.jpg` | `f16ae16e907b41c5073022e309455c3eb2820a322dafaaaed443fdd89a9254bd` | `9b8286a41491b29c3fb7c669290d97d7cd75351f0d6c08df41456c513cdf4f49` | 1 / 1 / 0 |
| Validation | `img_align_celeba/img_align_celeba/162792.jpg` | `89524be30e5357ec0f3a36c9f995db21c801e8f826b7cee01a7cd95970c4c41e` | `c7cc5bf03a1918ca5de614fa7d5a5676c04579023f660203f3c71a313c7f2fd9` | 1 / 1 / 0 |
| Final test | `img_align_celeba/img_align_celeba/182638.jpg` | `2d2a8e90b101cb16bc80a8cd5e01d27e41977d18185dcd1fdd99eef2bdf61a73` | `ecdaa221865cad0aff8015530df197658208a79208c9c6c20313f1594fc7acec` | 1 / 1 / 0 |

A separate corrupt local test JPEG yielded typed `IMAGE_READ_ERROR`; the file was removed after the test. No dataset file was changed. The frozen manifest has image-disjoint splits; no identity relationship is inferred from these results.

## Commands and status

Set `RUN_DLIB_REAL_TESTS=1` and `CELEBA_DATASET_ROOT=C:\Users\DELL\Downloads\archive`, then run:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -p test_face_embedding_real.py -v
.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -v
```

Focused real-dlib tests: **2 passed, 0 failed, 0 skipped**. Complete Stage 4 Python suite: **27 passed, 0 failed, 0 skipped**. `git diff --check` passed. PY-01/PY-04/PY-06 now have actual small-sample evidence. PY-02/PY-03 failure branches remain synthetic-only, while bulk gallery export, precomputed query files and identity-aware tests remain for later bounded work or valid labels.
