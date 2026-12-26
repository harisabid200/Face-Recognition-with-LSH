# Optional native-128 FaceNet backend

On the prepared machine, run `.\start-facenet.cmd` and open **http://127.0.0.1:8000/**. Use `.\start-facenet.cmd --check` for readiness, `.\start.cmd` for dlib, and Ctrl+C to stop. Start only one on the same port. Fresh clones need the environment and local assets below.

## Delivery status

The configuration, optional adapter, provenance checks, resumable persistence and API/worker integration are implemented. Synthetic inference has passed through the actual C++ worker and API. **D-127 activation passed:** real CPU inference, persisted 7,750/967/971 gallery/validation/test vectors, no-inference bundle reuse and real local HTTP image search/photo tests. See [activation evidence](FACENET_ACTIVATION.md). The default dlib path and saved bundle remain available.

The user selected native 128-D vectors, configuration selection before startup, and functional integration rather than a new model-comparison benchmark. This implementation uses the recommended existing dlib detector/five-point alignment; FaceNet replaces the recognition model only. It still requires dlib. This is a separately versioned preprocessing variant, not a claim to reproduce upstream MTCNN-based accuracy.

## Runtime and model preflight — approval pending

The user-approved runtime is **TensorFlow 2.21.0, Windows x64 CPU**, using `tf.compat.v1` graph/session inference. [TensorFlow's Windows configurations](https://www.tensorflow.org/install/source_windows) and [published package](https://pypi.org/project/tensorflow/2.21.0/) list Python 3.13 support. It is loaded only for FaceNet. No GPU, ONNX conversion, training, projection or 512-D truncation is included.

The alternative is exporting the same native-128 graph to ONNX and using ONNX Runtime. That would require approved conversion tooling and numerical-equivalence verification of the converted artifact. Direct TensorFlow inference was selected because it avoids that conversion layer; the original graph passed a native-128 CPU inference preflight.

The approved and retrieved model is David Sandberg's historical **20170512-110547** Inception-ResNet-v1 release. [The upstream model discussion](https://github.com/davidsandberg/facenet/issues/711) and [Intel's example documentation](https://movidius.github.io/ncappzoo/networks/facenet.html) identify that release and its historical upstream download:

`https://drive.google.com/file/d/0B5MzpY9kBtDVZ2RpVDYwWmxoSUk/view`

The user explicitly approved this runtime, original model download, separate source-photo copies and real tests on 2026-12-26 (D-127). The original Google Drive archive was downloaded through its standard large-file confirmation form; no mirror or alternate model was used. Recorded archive SHA-256: `24a020c3d7794a590d834c4963f8a7c59819b8950a54fcb08e10b2a253ab0a30` (191,972,345 bytes). Extracted graph SHA-256: `8bdc3aed34e577113a656b8e5d0274346f8967fa7f0f9d6f3fdcd9608a29b9e4` (93,333,131 bytes). These are observed reproducibility pins, not independently published author digests. The loader now pins this graph as well as checking the local profile.

TensorFlow needs `flatbuffers>=25.9.23`, while the working dlib environment has 25.2.10. To preserve it, FaceNet uses **`.venv-facenet`**, with the same Python 3.13 x64, NumPy 2.3.2, Pillow 11.3.0 and approved API versions. The existing official-source-built dlib extension/package was copied unchanged into the isolated environment; its binary hash was checked against the original. No third-party dlib binary provider was substituted. The original 159-entry package snapshot remained unchanged. Both environments pass `pip check`.

Fresh machines must prepare the approved x64 build tools and official-source-built dlib 20.0.1 as described in [the original model/build record](STAGE4_MODEL_PREFLIGHT.md). After creating `.venv-facenet`, install the optional package set from `requirements-facenet.txt`, or the tested full Windows/Python 3.13 snapshot in `requirements-facenet-lock.txt`. The lock includes dlib's version; it does not provide an official binary wheel. The runtime setup on this machine reused the already tested local source build rather than rebuilding it. No package/model installation occurs at app startup.

```powershell
python -m venv .venv-facenet
# With the official dlib source build/toolchain prepared for this environment:
.\.venv-facenet\Scripts\python.exe -m pip install -r requirements-facenet-lock.txt
.\.venv-facenet\Scripts\python.exe -m pip check
```

The original frozen graph omits declared input/phase rank; the adapter accepts that legacy metadata while supplying only RGB160 image batches and scalar false inference mode. Its output is explicitly `[None,128]`, and its trained bottleneck weights are 1792?128. Real repeated inference produced 128 finite values and identical vectors on three calls. Explicit incompatible input shapes and 512-D outputs remain rejected. The common `facenet-pytorch` pretrained models output 512 values and are not used.


## Local assets and provenance

Keep the approved landmark file in `model_dir`. FaceNet additionally expects:

- `20170512-110547.pb`: locally supplied frozen graph, with `input:0` float32 `[None,160,160,3]`, `embeddings:0` float32 `[None,128]`, and scalar boolean `phase_train:0`.
- `20170512-110547.profile.json`: the following complete profile with real, recorded lowercase SHA-256 values. The known values below correspond to the retrieved original graph and approved landmark file.

```json
{
  "backend": "facenet128",
  "model_id": "20170512-110547",
  "dimension": 128,
  "runtime_version": "2.21.0",
  "dlib_version": "20.0.1",
  "preprocessing": "dlib5-chip160-pad025-prewhiten-v1",
  "landmark_sha256": "c4b1e9804792707d3a405c2c16a80a20269e6675021f64a41d30fffafbc41888",
  "recognition_sha256": "8bdc3aed34e577113a656b8e5d0274346f8967fa7f0f9d6f3fdcd9608a29b9e4"
}
```

The launcher checks hashes against this profile and the saved gallery. The landmark hash must match the existing approved official file. A locally recorded graph hash proves consistency with the selected local artifact; it does not establish publisher authenticity. Preserve source URL, retrieval date, archive hash and graph hash in the local acquisition record after approval. Models/profiles remain under ignored `local_assets/`.

Gallery and query use the same path: RGB decode → dlib frontal detection with one upsample → exactly one face → approved five-point landmarks → 160×160 chip, padding 0.25 → per-image prewhitening → FaceNet inference with `phase_train=False`. Pixels are float32; prewhitening subtracts their mean and divides by `max(std, 1/sqrt(number_of_values))`. No random crop, flip or jitter is used. Reject missing/multiple faces, unreadable images and invalid/zero output. A 512-D graph is rejected before a session is opened; output is never reduced to 128.

## Configure, prepare and run

```powershell
if (!(Test-Path project.facenet.local.json)) { Copy-Item project.facenet.example.json project.facenet.local.json }
# Edit only the new local file to point to your complete source and model directories.
.\.venv-facenet\Scripts\python.exe -m python.project --config project.facenet.local.json prepare
.\.venv-facenet\Scripts\python.exe -m python.project --config project.facenet.local.json doctor
.\.venv-facenet\Scripts\python.exe -m python.project --config project.facenet.local.json run
```

Create the new config only if it does not already exist; preserve any existing settings. Backend changes take effect on restart. The photo page and Swagger requests remain unchanged; there is no per-query model switch. Stop the existing server before starting the other backend on the same port. Use `.\start-facenet.cmd` for the FaceNet environment/config, or `.\start.cmd` for the existing dlib environment/config. Each supports `--check`. Legacy version-1 configs continue to mean dlib. Version 2 adds exactly `embedding_backend`, either `dlib` or `facenet128`.

Use a **different artifact directory** for each backend. `prepare` verifies/reuses a compatible existing bundle without inference and rejects incompatible bundles; it never overwrites them. FaceNet audits and checkpoints use version 2 with the full profile. Legacy dlib audits/checkpoints remain version 1 and are not rewritten. Gallery/query CSVs and C++ pipe messages remain 128-D version 1. Python checks model compatibility before starting the worker.

FaceNet must process the original frozen 8,000/1,000/1,000 source selection; do not inherit dlib's accepted-only selection or rejection outcomes. On this machine, the original directory contains the 9,688 dlib-accepted photos; all 312 selected rejected photos were confirmed present in the previously recorded quarantine. D-127 created a separate ignored source view with all 10,000 selected photos (9,688 from the original folder, 312 from quarantine), checked every copied image against its original checkpoint hash, and revalidated the frozen manifest. Original folders and the dlib bundle were retained. Do not move/delete original or quarantined images, silently drop missing paths, or copy existing dlib vectors into FaceNet records. New accepted/rejected counts are measured outcomes, not assumed to equal dlib's counts.

## Verification

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_facenet_embedding tests.test_embedding_backends tests.test_embedding_run tests.test_project_setup tests.test_run_api -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -q

# Enable only after the approved real model/runtime and complete bundle are ready:
$env:FACENET_LOCAL_CONFIG = (Resolve-Path project.facenet.local.json).Path
.\.venv-facenet\Scripts\python.exe -m unittest tests.test_facenet_real -v
Remove-Item Env:FACENET_LOCAL_CONFIG
```

Synthetic tests cover graph/output dimensions, invalid numbers, image rejection, prewhitening, session reuse/cleanup, config compatibility, model/hash mismatch, resumable persistence and actual C++/API integration. The opt-in test runs a real ephemeral loopback HTTP listener through the normal launcher, performs fresh real-image LSH/exact queries and photo retrieval, then verifies saved bundle bytes remain unchanged. It is a self-query integration check, not a held-out accuracy benchmark or browser test. The default suite skips this local-asset test; the separately enabled final run passed as recorded in FACENET_ACTIVATION.md.

Without valid identity labels, both backends continue returning `UNVERIFIED`. No identity threshold, calibrated confidence, verified groups or quality improvement is claimed. Dataset grouping tau remains deferred. Existing dlib benchmark results remain dlib results; a FaceNet comparison experiment is outside this addition.
