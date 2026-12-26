# Optional native-128 FaceNet backend

## Delivery status

The configuration, optional adapter, provenance checks, resumable persistence and API/worker integration are implemented. Synthetic inference has passed through the actual C++ worker and API. **Real FaceNet inference and a dataset-backed FaceNet gallery are not yet validated:** TensorFlow and the FaceNet weights have not been installed/downloaded. The default dlib path and saved bundle remain available.

The user selected native 128-D vectors, configuration selection before startup, and functional integration rather than a new model-comparison benchmark. This implementation uses the recommended existing dlib detector/five-point alignment; FaceNet replaces the recognition model only. It still requires dlib. This is a separately versioned preprocessing variant, not a claim to reproduce upstream MTCNN-based accuracy.

## Runtime and model preflight — approval pending

The proposed runtime is **TensorFlow 2.21.0, Windows x64 CPU**, using `tf.compat.v1` graph/session inference. [TensorFlow's Windows configurations](https://www.tensorflow.org/install/source_windows) and [published package](https://pypi.org/project/tensorflow/2.21.0/) list Python 3.13 support. It is loaded only for FaceNet. No GPU, ONNX conversion, training, projection or 512-D truncation is included.

The alternative is exporting the same native-128 graph to ONNX and using ONNX Runtime. That would require approved conversion tooling and numerical-equivalence verification of the converted artifact. Direct TensorFlow inference is proposed first because it avoids that conversion layer; existing dlib remains the available option while approval/preflight is pending.

The candidate is David Sandberg's historical **20170512-110547** Inception-ResNet-v1 release. [The upstream model discussion](https://github.com/davidsandberg/facenet/issues/711) and [Intel's example documentation](https://movidius.github.io/ncappzoo/networks/facenet.html) identify that release and its historical upstream download:

`https://drive.google.com/file/d/0B5MzpY9kBtDVZ2RpVDYwWmxoSUk/view`

Before installation/download, obtain the separate dependency/model approval required by root AGENTS.md rule 5. First resolve the proposed TensorFlow pin against the installed package constraints without changing existing pins. If a conflict requires dependency changes, stop for approval; do not silently replace them. Then verify source availability/terms, record the actual archive/graph SHA-256 and check the graph in a small CPU inference preflight. No authoritative publisher hash or functioning download is asserted here. If the original artifact is unavailable or incompatible, stop and report that blocker; do not substitute a different model or an unreviewed mirror. The alternative common `facenet-pytorch` pretrained models output 512 values and do not meet this requirement.

## Local assets and provenance

Keep the approved landmark file in `model_dir`. FaceNet additionally expects:

- `20170512-110547.pb`: locally supplied frozen graph, with `input:0` float32 `[None,160,160,3]`, `embeddings:0` float32 `[None,128]`, and scalar boolean `phase_train:0`.
- `20170512-110547.profile.json`: the following complete profile with real, recorded lowercase SHA-256 values. Placeholders below are deliberately invalid and must not be treated as hashes.

```json
{
  "backend": "facenet128",
  "model_id": "20170512-110547",
  "dimension": 128,
  "runtime_version": "2.21.0",
  "dlib_version": "20.0.1",
  "preprocessing": "dlib5-chip160-pad025-prewhiten-v1",
  "landmark_sha256": "<actual approved landmark SHA-256>",
  "recognition_sha256": "<actual reviewed graph SHA-256>"
}
```

The launcher checks hashes against this profile and the saved gallery. The landmark hash must match the existing approved official file. A locally recorded graph hash proves consistency with the selected local artifact; it does not establish publisher authenticity. Preserve source URL, retrieval date, archive hash and graph hash in the local acquisition record after approval. Models/profiles remain under ignored `local_assets/`.

Gallery and query use the same path: RGB decode → dlib frontal detection with one upsample → exactly one face → approved five-point landmarks → 160×160 chip, padding 0.25 → per-image prewhitening → FaceNet inference with `phase_train=False`. Pixels are float32; prewhitening subtracts their mean and divides by `max(std, 1/sqrt(number_of_values))`. No random crop, flip or jitter is used. Reject missing/multiple faces, unreadable images and invalid/zero output. A 512-D graph is rejected before a session is opened; output is never reduced to 128.

## Configure, prepare and run after the preflight passes

```powershell
Copy-Item project.facenet.example.json project.facenet.local.json
# Edit only the new local file to point to your complete source and model directories.
.\.venv\Scripts\python.exe -m python.project --config project.facenet.local.json prepare
.\.venv\Scripts\python.exe -m python.project --config project.facenet.local.json doctor
.\.venv\Scripts\python.exe -m python.project --config project.facenet.local.json run
```

Create the new config only if it does not already exist; preserve any existing settings. Backend changes take effect on restart. The photo page and Swagger requests remain unchanged; there is no per-query model switch. Stop the existing server before starting the other backend on the same port. To use `start.cmd`, configure the selected backend in `project.local.json`; legacy version-1 configs continue to mean dlib. Version 2 adds exactly `embedding_backend`, either `dlib` or `facenet128`.

Use a **different artifact directory** for each backend. `prepare` verifies/reuses a compatible existing bundle without inference and rejects incompatible bundles; it never overwrites them. FaceNet audits and checkpoints use version 2 with the full profile. Legacy dlib audits/checkpoints remain version 1 and are not rewritten. Gallery/query CSVs and C++ pipe messages remain 128-D version 1. Python checks model compatibility before starting the worker.

FaceNet must process the original frozen 8,000/1,000/1,000 source selection; do not inherit dlib's accepted-only selection or rejection outcomes. On this machine, the original directory contains the 9,688 dlib-accepted photos; all 312 selected rejected photos were confirmed present in the previously recorded quarantine. A separate complete local source view or restored authorized source is needed before bulk preparation. Do not move/delete original or quarantined images, silently drop missing paths, or copy existing dlib vectors into FaceNet records. New accepted/rejected counts are measured outcomes, not assumed to equal dlib's counts.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_facenet_embedding tests.test_embedding_backends tests.test_embedding_run tests.test_project_setup tests.test_run_api -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q

# Enable only after the approved real model/runtime and complete bundle are ready:
$env:FACENET_LOCAL_CONFIG = (Resolve-Path project.facenet.local.json).Path
.\.venv\Scripts\python.exe -m unittest tests.test_facenet_real -v
Remove-Item Env:FACENET_LOCAL_CONFIG
```

Synthetic tests cover graph/output dimensions, invalid numbers, image rejection, prewhitening, session reuse/cleanup, config compatibility, model/hash mismatch, resumable persistence and actual C++/API integration. The opt-in test performs fresh real-image LSH/exact queries and photo retrieval through the API, with only the blocking web-server call replaced; it verifies saved bundle bytes remain unchanged. It is a self-query integration check, not a held-out accuracy benchmark or browser test. Default skipping of this test is explicitly a remaining limitation.

Without valid identity labels, both backends continue returning `UNVERIFIED`. No identity threshold, calibrated confidence, verified groups or quality improvement is claimed. Dataset grouping tau remains deferred. Existing dlib benchmark results remain dlib results; a FaceNet comparison experiment is outside this addition.
