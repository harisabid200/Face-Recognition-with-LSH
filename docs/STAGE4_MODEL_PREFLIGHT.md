# Stage 4 Model and Build Preflight — 2026-12-19

## Official model weights — 2026-12-20 (D-079)

Stage 4 Task 8 downloaded only the two user-approved [official dlib model files](https://github.com/davisking/dlib-models) from repository commit `fd81b6308a6a73d4ce08859eb2f4b628a21e27a2` (observed by `git ls-remote ... HEAD` before download). The pinned source prefix was `https://raw.githubusercontent.com/davisking/dlib-models/fd81b6308a6a73d4ce08859eb2f4b628a21e27a2/`. Python standard-library `bz2` extracted the files to ignored `local_assets/models/` through temporary files; no partial `.dat` was published. These are observed hashes, not externally published SHA-256 claims.

| Model file | Compressed bytes / SHA-256 | Extracted bytes / SHA-256 |
|---|---|---|
| `shape_predictor_5_face_landmarks.dat` | 5,706,710 / `6e787bbebf5c9efdb793f6cd1f023230c4413306605f24f299f12869f95aa472` | 9,150,489 / `c4b1e9804792707d3a405c2c16a80a20269e6675021f64a41d30fffafbc41888` |
| `dlib_face_recognition_resnet_model_v1.dat` | 21,428,389 / `abb1f61041e434465855ce81c2bd546e830d28bcbed8d27ffbe5bb408b11553a` | 22,466,066 / `55533b28a95800a551ba546ba62fe69625c7e95a7061c338adffead08719da30` |

Both extracted files loaded successfully through `.venv`'s `dlib.shape_predictor(path)` and `dlib.face_recognition_model_v1(path)` constructors. Four file-size/hash checks plus two constructor checks passed (6/6); no image was processed, so 128-D output is still unverified. No weights were committed to Git. PY-09 package/weight provenance checks are now PASS; PY-01/PY-06 and applicable real AC-4 criteria require the next bounded inference test.

## Approved official dlib source build — 2026-12-20 (D-078)

Stage 4 Task 7 downloaded PyPI's sole official `dlib` 20.0.1 source archive, `dlib-20.0.1.tar.gz` (3,327,542 bytes), to ignored `local_assets/dlib-source/`. The measured SHA-256 is `7cb2a09467de032332c743bc967007f016598c66c9c9ebc54a5b66d3d9e46d54`, equal to [PyPI's published digest](https://pypi.org/pypi/dlib/20.0.1/json). The official tag's [build metadata](https://raw.githubusercontent.com/davisking/dlib/v20.0.1/pyproject.toml) lists setuptools, wheel, packaging and Python cmake for isolated builds. To avoid an unapproved extra package download, the build used already installed setuptools 75.6.0 and packaging 24.2, the approved Microsoft CMake, an ignored `.venv` with system site packages, and `pip install --no-build-isolation --no-deps --no-index --no-cache-dir` against the verified local archive. No Python package index or transitive dependency was contacted during installation.

The offline build created a temporary `dlib-20.0.1-cp313-cp313-win_amd64.whl` (2,748,214 bytes; pip-reported SHA-256 `55599dcac75f9879ed7dfb6720dfd2211fb86969d1d9b3aa45888ec062328974`) and installed `dlib` 20.0.1 in `.venv`. Pip removed the temporary wheel after installation; its build digest remains in the local log. `import dlib` and `dlib.__version__` both report 20.0.1 from the local environment. The installed `_dlib_pybind11.cp313-win_amd64.pyd` is 7,971,840 bytes, SHA-256 `7c4dbe47674f30b13e000a610094d25b78eacfffa8ea8cb63c9ed234cbb13b5d`, with PE machine `0x8664` (AMD64). The approved image API names are present. The source archive, build log, virtual environment and installed extension remain local and ignored by Git.

The first virtual-environment creation failed because Python could not write its temporary bundled-pip wheel under the sandbox; no package was installed then. Recreating it with a local temporary directory outside that sandbox restriction succeeded. The corrected build finished and all four Task 7 checks passed: source hash, offline build/install, version/API import, x64 extension. The official model weights are still absent, so this is **not** a real face-inference result. The next bounded task is the separately approved download and hash verification of the official five-point predictor and ResNet weight files.

## Approved toolchain setup — 2026-12-20 (D-077)

After the user explicitly approved the official Build Tools/source-build/model setup, Stage 4 Task 6 installed **only** the Visual Studio 2022 x64 build prerequisites. Microsoft's VS 2022 bootstrapper reported ProductVersion `Visual Studio 2022`, a valid Microsoft Corporation Authenticode signature, 4,472,384 bytes, and SHA-256 `83FD908A87523ED6430A7AB69473FF075EE55F04B69D7C6EE0CEE1B9A30AA2F0`. The bootstrapper is under ignored `local_assets/toolchain/`; it is not committed.

The elevated installer returned exit code **0** with explicit `Microsoft.VisualStudio.Workload.VCTools`, `Microsoft.VisualStudio.Component.VC.Tools.x86.x64`, `Microsoft.VisualStudio.Component.VC.CMake.Project`, and `Microsoft.VisualStudio.Component.Windows11SDK.26100`. Install/cache/shared paths were directed to `D:\VS2022BuildTools`, `D:\VS2022Cache` and `D:\VS2022Shared` with `--nocache`; Windows still placed some SDK/installer files on C:. `vswhere -requires` resolved all four components at `D:\VS2022BuildTools`, installation version `17.14.38010.16`. The Windows SDK include directory `10.0.26100.0` exists. The x64 developer environment reported MSVC `19.44.35230.0` and CMake `3.31.6-msvc6`. A C++17 program compiled under `HostX64\x64` and printed pointer size `8`; Python 3.13.0 also reports 64-bit. Free disk changed from C: 15.64 GiB / D: 47.58 GiB before installation to C: 13.00 GiB / D: 44.63 GiB after installation/verification (rounded readings).

Toolchain task result: **PASS** (component detection, x64 C++17 compile/run: 2/2). An initial `cl /Bv` call without a source filename returned D8003; the corrected `/Bv` compile passed. No dlib package or model weights were installed/downloaded in this task, and no image inference was claimed. The next bounded task is the approved official dlib 20.0.1 source download, SHA-256 verification, local Python 3.13 build and `import dlib` check; official weights follow separately.

## Scope and status

The original 2026-12-19 PY-09 preflight was read-only under D-035/D-036/D-071. At that time, no package, build tool or model file was installed or downloaded. The selected pipeline is the official dlib 20.0.1 source build, frontal detector, official five-point predictor and official 128-D ResNet weights; gallery and query must use the same RGB, 150×150 aligned-chip path with 0.25 padding and no random jitter. The later D-077 toolchain installation is recorded above. Neither task establishes actual inference output.

## Verified local state

| Item | Read-only finding |
|---|---|
| Python | 3.13.0, 64-bit, MSC v.1941 AMD64. |
| Approved `dlib` package | Not importable; no installed distribution found. |
| CMake | No `cmake` command on PATH; no executable at the checked standard `C:\Program Files\CMake\bin\cmake.exe` location. |
| MSVC tools | No `cl` or `vswhere` on PATH; checked standard Visual Studio Installer/2022 Build Tools locations were absent. |
| Existing Python packages | NumPy 2.3.2, Pillow 11.3.0, setuptools 75.6.0 and pip 26.2.1 observed; `wheel` and Python `cmake` distributions not found. These packages are observations, not approval to change the selected image path or add a dependency. |
| Approved weights | Neither approved `.dat`/`.dat.bz2` file was found in the repository or checked Downloads root. This is not a whole-disk inventory. |
| Disk/OS query | Sandbox drive counters returned zero and WMI/CIM denied access, so free disk space was not established by this preflight. |

Read-only commands included `python -c` checks of `sys.version`, bitness and `importlib.metadata`; PowerShell `Get-Command`/`Test-Path`; and a repository file scan for model files. No dataset image was changed.

## Authoritative source and build requirements

- [PyPI dlib 20.0.1](https://pypi.org/project/dlib/20.0.1/) lists one source distribution, `dlib-20.0.1.tar.gz`, with SHA-256 `7cb2a09467de032332c743bc967007f016598c66c9c9ebc54a5b66d3d9e46d54`. It lists no official wheel for this release. The archive hash is a source verification value, not a completed local download.
- [Official dlib compilation instructions](https://dlib.net/compile.html) require Python 3.8+, CMake 3.17+ and a working C++17 compiler for the Python build. The installed MinGW.org toolchain targets 32-bit `mingw32`, while this Python is x64; the project's C++14 engine toolchain remains separate from the Python extension build.
- [Microsoft's Visual Studio Build Tools component directory](https://learn.microsoft.com/en-us/visualstudio/install/workload-component-id-vs-build-tools?view=vs-2022) identifies `Microsoft.VisualStudio.Workload.VCTools` plus the recommended `Microsoft.VisualStudio.Component.VC.Tools.x86.x64` and `Microsoft.VisualStudio.Component.VC.CMake.Project` components. This is the recommended Windows x64 build route for the approved source package. A separately installed official CMake with a compatible x64 MSVC toolchain is an alternative; a separately maintained dlib binary wheel is not the selected D-036 route.
- The [official dlib model repository](https://github.com/davisking/dlib-models) hosts `shape_predictor_5_face_landmarks.dat.bz2` and `dlib_face_recognition_resnet_model_v1.dat.bz2`. Exact compressed and decompressed file hashes must be measured and recorded after approved download. No hash is invented here.

## Gate and next action

The original PY-09 inventory is complete. D-077/D-078/D-079 subsequently verified the build tools, installed dlib package and both official model files. PY-09 is **PASS** for provenance and availability. AC-4-01..03/06 and real AC-4-07 still require actual image inference and gallery/query output tests. Verified Person IDs are needed only for identity-aware criteria.

Root `AGENTS.md` rule 5 required separate permission before installing/downloading dependencies or weights, despite D-071's routine task authorization. The user subsequently approved the official VS 2022 C++ Build Tools x64/CMake route, the PyPI dlib 20.0.1 source archive verified against the hash above, and the two named files from the official dlib model repository. All three setup portions are complete under D-077/D-078/D-079. Next, run a bounded real 128-D single-face inference test on the selected dataset without Person IDs.
