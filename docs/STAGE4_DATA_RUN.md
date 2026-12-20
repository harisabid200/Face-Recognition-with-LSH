# Stage 4 Full CelebA Embedding Run — 2026-12-20

## Scope and storage

D-084/PY-14 processed the exact D-037 frozen, image-disjoint 8,000-gallery / 1,000-validation / 1,000-final-test selection from `C:\Users\DELL\Downloads\archive`. The published run ID is `celeba_d037_dlib2001_v1` at ignored local path `local_assets/derived/celeba_d037_dlib2001_v1/`. It contains `gallery.csv`, `validation_queries.csv`, `test_queries.csv` and `audit.json`. Accepted 128-D vectors are persisted in those CSVs; the 100-image checkpoints also remain under the ignored `.work` directory. Later stages can import these files without rerunning dlib, provided the local artifacts remain available. None of these files, the dataset, or the model weights is committed to Git.

The checked-in `python/run_celeba_embeddings.py` CLI verified dlib 20.0.1 and both D-079 extracted model hashes before building the frozen manifest. One D-076 embedder and D-083's sequential 100-image runner processed every selected image. The initial process completed 17 chunks, then stopped with its session; the resumed invocation validated those checkpoints and completed the remaining chunks. No selected image was replaced or assigned a Person ID. The final bundle was published only after complete readback.

## Observed outcomes

| Split | Selected | Accepted 128-D vectors | Rejected | Rejection reasons |
|---|---:|---:|---:|---|
| Gallery | 8,000 | 7,750 | 250 | `NO_FACE` 242; `MULTIPLE_FACES` 8 |
| Validation | 1,000 | 967 | 33 | `NO_FACE` 33 |
| Final test | 1,000 | 971 | 29 | `NO_FACE` 27; `MULTIPLE_FACES` 2 |
| **Total** | **10,000** | **9,688** | **312** | `NO_FACE` 302; `MULTIPLE_FACES` 10 |

No selected image in this run produced `IMAGE_READ_ERROR`, `MODEL_ERROR` or `INVALID_EMBEDDING`; synthetic and bounded real error-policy tests cover those branches where applicable. These are image-processing outcomes, not identification accuracy or known/unknown truth.

| Published file | Bytes | SHA-256 |
|---|---:|---|
| `gallery.csv` | 21,379,944 | `cf35b482e2d6878a5a7c8ca251a302ccd35c08837c71408e935536d733c20790` |
| `validation_queries.csv` | 2,667,854 | `11a00797130e5654e085f9faa600db5a3ada8a20903e2de0fe118b38072bcfe3` |
| `test_queries.csv` | 2,679,068 | `447e4924b13631842f1094382291ece4d226cbf572e0986492d64e6f60f88182` |
| `audit.json` | 2,412,798 | `72798d934ba40e63f148d035d67816af310d69f36f5b57e68cbe6c79c0c3d2a1` |

The audit records the D-037 source/selection digests, dlib version, extracted weight hashes, every selected Face ID/source reference/outcome, and accepted CSV digests. The resumed invocation reported `preprocessing_elapsed_seconds=4479.840396800078` (74.66 minutes), including checkpoint validation, remaining image processing and publication. The first 17-chunk invocation's elapsed time was not captured, so this is **not** a total preprocessing time or a search/index benchmark measurement.

## Independent verification

Commands from the repository root:

```powershell
mingw32-make build-real-gallery-import
.venv\Scripts\python.exe -m python.run_celeba_embeddings --dataset-root C:\Users\DELL\Downloads\archive --run-id celeba_d037_dlib2001_v1
.venv\Scripts\python.exe -m unittest discover -s tests -p test_real_gallery_import_harness.py -v
$env:RUN_CELEBA_ARTIFACT_TESTS='1'; $env:CELEBA_DATASET_ROOT='C:\Users\DELL\Downloads\archive'; .venv\Scripts\python.exe -m unittest discover -s tests -p test_real_celeba_artifacts.py -v
$env:RUN_DLIB_REAL_TESTS='1'; $env:RUN_CELEBA_ARTIFACT_TESTS='1'; $env:CELEBA_DATASET_ROOT='C:\Users\DELL\Downloads\archive'; .venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q
```

The run CLI published once; rerunning it with the same run ID would be refused rather than overwrite the bundle. The focused importer harness passed **2/2** synthetic cases. The independent opt-in `tests/test_real_celeba_artifacts.py` passed **2/2** on the published files, and the full Stage 4 Python suite passed **48/48**, failed **0**, skipped **0**, with both real-dlib and real-artifact tests enabled. PY-14 rebuilt the D-037 manifest and called `read_artifacts(run, manifest)`, checking all four file contents, digest and record order, 10,000 one-to-one outcomes, image-disjoint Face IDs, 128 finite values per accepted record, and source/model metadata. It then piped the actual 21,379,944-byte gallery CSV to `check_real_gallery_import.exe`. The existing C++14 production importer returned exit 0 and exactly:

```text
SFRIMPORT,7750,f16ae16e907b41c5073022e309455c3eb2820a322dafaaaed443fdd89a9254bd,516a19dbb257a74972a8791801896d5146b56f5560ff7e53e38c45657eedefc3
```

The count and endpoint Face IDs equal the accepted gallery audit order. This is an offline importer check, not the Stage 5 persistent worker or a search result. PY-14 and real AC-4-07/08 are **PASS**. AC-4-04's verified Person ID portion and AC-4-09's known/unknown identity partitions remain **BLOCKED** because the supplied extract has no valid identity mapping. No person or cluster quality claim is made.

## Stage 4 acceptance status

| Criterion | Status | Evidence or blocker |
|---|---|---|
| AC-4-01 | PASS | Official dlib 20.0.1 and both extracted model SHA-256 values verified; fixed RGB/alignment path and provenance recorded. |
| AC-4-02 | PASS for the Stage 4 pipeline | One `DlibFaceEmbedder.embed_image` path handles gallery and query images; real frozen images from all three splits and fake-dlib call-order tests passed. API/runtime orchestration belongs to later stages. |
| AC-4-03 | PASS | Strict readback validated 9,688 accepted vectors as exactly 128 finite values. |
| AC-4-04 | PARTIAL/BLOCKED | All Face IDs map to frozen source references and outcomes in order; the Person ID mapping portion cannot run without valid annotations. |
| AC-4-05 | PASS | D-037 manifest hashes, split counts and image-disjoint Face IDs matched the audit. |
| AC-4-06 | PASS | Actual no-face/multi-face counts plus synthetic no-face, multi-face, corrupt, model and invalid-vector failure tests; bounded real corrupt-image test passed. |
| AC-4-07 | PASS | Actual gallery CSV passed strict readback and the production C++14 offline importer with count/endpoint IDs matching the audit. |
| AC-4-08 | PASS | All accepted held-out validation/final-test embeddings are persisted in separate versioned query CSVs. |
| AC-4-09 | BLOCKED | Validation vectors exist, but image-disjoint known/unknown **identity** partitions require verified Person IDs. |
| AC-4-10 | PASS | D-026/D-027 and D-071 authorize the label-independent path; no Person IDs or identity claims were inferred. |

Stage 4 remains **IN PROGRESS** against its full acceptance list. The label-independent path is ready for the separately approved Stage 5 gate; identity-dependent items remain blocked.
