# Portable local setup

For the optional configuration-selected native-128 FaceNet extension, see [FACENET_SETUP.md](FACENET_SETUP.md). Its runtime/models are separate prerequisites, not implicitly installed by these commands. D-127 activated it on the prepared machine: use `.\start-facenet.cmd` (or `--check`), with its isolated environment/config and separate saved bundle; dlib remains `.\start.cmd`. Version-1 configuration and the existing dlib bundle remain supported unchanged.

Run commands from the cloned repository root. The current C++ worker targets Windows/MinGW C++14 because it uses the approved Windows CRT binary stdin setup; Linux/macOS builds are not claimed. Use the tested Python 3.13 x64 environment. Dataset images, models, embeddings, credentials and environments remain local and ignored by Git. Runtime/compiler/model contracts remain those tested in [STAGE9_GATE.md](STAGE9_GATE.md) and [STAGE4_MODEL_PREFLIGHT.md](STAGE4_MODEL_PREFLIGHT.md).

## Configure and start

```powershell
python -m venv .venv
# After installing the approved dependencies described below:
.\.venv\Scripts\python.exe -m python.project init
```

Edit `project.local.json` if you already have assets elsewhere. Relative paths resolve against the config file's directory, not the current terminal directory. The versioned `project.example.json` uses only relative paths:

- `dataset_root`: extracted CelebA root containing `list_eval_partition.csv` and `img_align_celeba/img_align_celeba/`.
- `artifact_dir`: saved `gallery.csv`, validation/test query CSVs and `audit.json` bundle.
- `model_dir`: the two approved `.dat` files.
- `worker`: built `sfr_worker.exe`.
- `query_temp_dir`: temporary query uploads, created at launch.
- `k`, `l`, `seed`, `port`: explicit demo settings; `(4,1,1)` is not an automatically selected best configuration.

```powershell
.\.venv\Scripts\python.exe -m python.project doctor
.\.venv\Scripts\python.exe -m python.project build
.\.venv\Scripts\python.exe -m python.project prepare
.\.venv\Scripts\python.exe -m python.project run
```

After setup, the shorter command is `.\start.cmd`; `.\start.cmd --check` runs the same readiness check as `doctor`. The script locates the repository's `.venv` and config regardless of the terminal's current directory, preserves the current directory, and returns the delegated command's exit code. Missing environment/configuration produces setup instructions; it installs/downloads nothing. The shortcut works from PowerShell or Command Prompt without changing PowerShell execution policy.

Open `http://127.0.0.1:8000/` for photos or `/docs` for Swagger. Ctrl+C shuts down the server/worker. For another config use `python -m python.project --config path/to/config.json run`. Initialization refuses to overwrite an existing local config. The original detailed `python.run_api` CLI remains available.

`doctor` checks dependencies, models, existing saved vectors, photo paths and build tools; it installs nothing. `build` uses the existing MinGW Makefile. `prepare` validates/reuses an existing bundle without gallery inference; if absent it runs the unchanged frozen CelebA embedding pipeline, verifying official model hashes. A new bundle is written only under repo-local `local_assets/derived/<run_id>`; an existing bundle can be configured elsewhere. Preparation needs all 10,000 selected source photos, including images later rejected by preprocessing. Accepted-only/quarantined setups can reuse a complete bundle but cannot regenerate it without restoring access to those selected inputs. New preparation may take over an hour on this project's machine.

## Download the selected dataset directly from Kaggle

The project uses the official Kaggle CLI as an optional external acquisition tool. It is not imported by the application or automatically installed. If absent, first explicitly install the official `kaggle` package in an environment of your choice (`python -m pip install kaggle`), then authenticate it yourself with `kaggle auth login` or the token methods in [Kaggle's official authentication guide](https://github.com/Kaggle/kaggle-cli/blob/main/docs/README.md#authentication). Do not put credentials in project JSON, paste them into chat or commit them. The helper finds Kaggle on PATH or beside its Python executable, so virtual-environment activation is optional when installed in the same environment.

After reviewing [the selected Kaggle dataset](https://www.kaggle.com/datasets/jessicali9530/celeba-dataset) and [CelebA's agreement](https://mmlab.ie.cuhk.edu.hk/projects/CelebA.html), explicitly run:

```powershell
.\.venv\Scripts\python.exe -m python.project download --accept-dataset-terms
```

This invokes `kaggle datasets download -d jessicali9530/celeba-dataset -p <staging>`, extracts the ZIP locally and validates the unchanged frozen D-037 partition checksum/selection and all selected image paths. It publishes only after validation into `dataset_root`, refuses an existing destination, and retains the downloaded archive/staging for provenance or failed-download inspection. Reserve space for both the complete ZIP and extracted dataset. No image is uploaded anywhere by this helper.

The command requests Kaggle's currently served release, **not** an assumed numeric version: resource version ID 37705 is not silently treated as a Kaggle CLI ordinal. A changed partition CSV, frozen selection or missing selected path fails validation; no replacement split is selected. The original whole-ZIP hash is unavailable, so these checks do not prove every downloaded JPEG is byte-identical to the earlier extract. A receipt records the actual ZIP hash and frozen selection checksums; new embedding checkpoints record their image hashes. Live access depends on the user's Kaggle account, authorization, dataset availability and network. Provider failures are reported without echoing possible credential-bearing output.

If you already downloaded the correct source ZIP through Kaggle, use the offline import path:

```powershell
.\.venv\Scripts\python.exe -m python.project download --archive 'path/to/celeba.zip' --accept-dataset-terms
```

If you already have an extracted folder, simply set `dataset_root` in `project.local.json`; no copy is necessary. The accepted layout is the existing CelebA layout; an unexpected/nested image ZIP must be extracted manually into the documented structure and validated by `prepare`. The helper does not invent another adapter. After acquisition, place the approved model files, then run `build`, `prepare`, `doctor`, `run`. Existing compatible saved embeddings can be configured and reused. A new clone without embeddings must generate them once.

ZIP traversal, absolute/drive paths, symbolic links, Windows device filenames, duplicate-file overwrites and insufficient advertised extraction space are rejected. Failed staging is preserved rather than recursively deleted. The original archive and existing dataset folders are not modified.

Offline tests verify command construction and acquisition/publication boundaries using synthetic ZIPs. No authenticated live download or multi-gigabyte extraction was run in the implementation environment because Kaggle CLI/login were unavailable. Do not interpret offline tests as proof of current account access or a byte-identical provider archive.

## Dependencies and models

No setup command silently installs packages or fetches model weights. The approved API package pins are in `requirements-api.txt`. The image pipeline requires official source-built `dlib==20.0.1`, NumPy and Pillow; the tested environment uses NumPy 2.3.2 and Pillow 11.3.0. The official dlib build requires a suitable x64 C++ build environment and CMake; see the existing Stage 4 build/provenance records. MinGW builds the independent search worker; the official dlib Python extension used Visual Studio's x64 toolchain. Those are separate builds. A fresh clone is not a bundled Python environment or compiler.

After explicitly choosing to install the existing approved packages in your environment, install the API pins with `python -m pip install -r requirements-api.txt`; install/build the image packages using the recorded official source route. Do not substitute an unapproved binary dlib provider. This change does not install or update anything on the current computer.

Obtain the same approved model files from the [official dlib model repository](https://github.com/davisking/dlib-models), extract the `.bz2` archives locally and place these in `model_dir`:

| File | Required extracted SHA-256 |
|---|---|
| `shape_predictor_5_face_landmarks.dat` | `c4b1e9804792707d3a405c2c16a80a20269e6675021f64a41d30fffafbc41888` |
| `dlib_face_recognition_resnet_model_v1.dat` | `55533b28a95800a551ba546ba62fe69625c7e95a7061c338adffead08719da30` |

The launcher verifies these against the saved bundle's model provenance. Users obtain datasets/models for their own authorized use; the repository does not redistribute them. Unverified identity behavior, grouping tau policy and the C++ algorithms remain unchanged.
