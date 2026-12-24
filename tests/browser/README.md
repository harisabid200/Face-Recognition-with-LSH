# Optional local browser smoke checks

Run from repository root on the project machine after `mingw32-make build-worker`:

```powershell
.venv\Scripts\python.exe tests/browser/swagger_smoke.py
.venv\Scripts\python.exe tests/browser/visual_smoke.py
```

These manual developer checks use the already available Playwright package and installed Chrome. They are not required runtime dependencies and install nothing. They start an ephemeral loopback Uvicorn server, use approved local dlib models/frozen gallery/accepted query photo, block external browser requests, assert successful upload/photo rendering and shut down their server and worker. The visual script's two-photo group is injected synthetic presentation evidence, not a dataset grouping result. The screenshot stays in ignored `local_assets/`.

The scripts originated as Stage 7 local probes and were preserved here for reproducible Stage 9 checks. They use the configured project-machine dataset path; see `docs/DEMO_GUIDE.md` for normal usage and `docs/STAGE9_GATE.md` for executed evidence.
