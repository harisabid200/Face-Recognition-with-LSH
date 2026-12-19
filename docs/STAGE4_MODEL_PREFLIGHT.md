# Stage 4 Model and Build Preflight — 2026-12-19

## Scope and status

This is a read-only PY-09 preflight under D-035/D-036/D-071. No package, build tool or model file was installed or downloaded. The selected pipeline is the official dlib 20.0.1 source build, frontal detector, official five-point predictor and official 128-D ResNet weights; gallery and query must use the same RGB, 150×150 aligned-chip path with 0.25 padding and no random jitter. This preflight does not establish actual inference output.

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

The PY-09 source/toolchain inventory is complete, but PY-09's installed package and actual model-file hash checks remain **BLOCKED**. AC-4-01..03/06 and real AC-4-07 cannot pass until the approved package and weights are available and tested. The label-independent manifest/export tasks can pass without them; verified Person IDs are still needed only for identity-aware criteria.

Root `AGENTS.md` rule 5 requires separate permission before installing/downloading dependencies or weights, despite D-071's routine task authorization. The reviewable request is to approve the official VS 2022 C++ Build Tools x64/CMake route, the PyPI dlib 20.0.1 source archive verified against the hash above, and the two named files from the official dlib model repository. After approval, record actual installer/package/weight versions and hashes, build into the local Python 3.13 environment, verify `import dlib`, then run a bounded real 128-D single-face inference test. A provided compliant toolchain and already downloaded official weights would also be usable after provenance/hash checks.
