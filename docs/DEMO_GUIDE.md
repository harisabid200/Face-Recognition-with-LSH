# Local demonstration guide

**Portable alternative (D-125):** Follow [PORTABLE_SETUP.md](PORTABLE_SETUP.md) for a fresh clone. With `project.local.json` configured and `doctor` reporting ready, start using `.\.venv\Scripts\python.exe -m python.project run`. This uses config-relative paths; the older machine-specific command below remains an explicit example for the original project computer.

Run from PowerShell on the project computer. The saved gallery, accepted photos, models, Python environment and compiled worker must be present. Starting the application reuses gallery vectors from `local_assets/derived/celeba_d037_dlib2001_v1`; it generates a fresh embedding only for an uploaded query.

## Start the photo interface

```powershell
cd 'D:\University\3rd Semester\DSA\Project'
mingw32-make build-worker
.\.venv\Scripts\python.exe -m python.run_api `
  --run-dir '.\local_assets\derived\celeba_d037_dlib2001_v1' `
  --image-root 'C:\Users\DELL\Downloads\archive' `
  --worker '.\sfr_worker.exe' `
  --landmark-model '.\local_assets\models\shape_predictor_5_face_landmarks.dat' `
  --recognition-model '.\local_assets\models\dlib_face_recognition_resnet_model_v1.dat' `
  --query-temp-dir '.\local_assets' `
  --k 4 --l 1 --seed 1 --port 8000
```

K=4/L=1/seed=1 is an explicit demonstration setting, not an automatically selected best setting. No grouping threshold is supplied. Wait for startup, then open **http://127.0.0.1:8000/**.

1. Choose a JPEG or PNG containing one face.
2. Select `LSH`, request five photos and press **Search photos**.
3. Inspect the actual ranked gallery images and similarity scores. A returned photo can be opened full size.
4. Repeat with `EXACT` to scan every gallery embedding. The two modes may return different neighbours because LSH examines a subset of candidates.
5. Explain the `UNVERIFIED` status: identity annotations and a validated rejection criterion are unavailable. Closest neighbours remain visible and are unconfirmed. A high cosine score is not a probability.

The same process retains its C++ worker and gallery/index between searches. No-face, multiple-face, invalid-format and oversized uploads have explicit error responses. An empty normal LSH retrieval can use an explicitly flagged exact fallback; this application behavior is excluded from raw LSH experiments.

## Inspect Swagger and health

Open **http://127.0.0.1:8000/docs**. Expand `POST /search`, choose **Try it out**, select the image and press **Execute**. Swagger shows the JSON response; the root page shows photo cards. A successful unverified search returns HTTP 200. HTTP 404 for `/photos/{face_id}` means that individual photo is unknown or unavailable; it does not mean the service rejected the person's identity.

Open **http://127.0.0.1:8000/health** for readiness. Swagger JavaScript and CSS are served locally. The server binds only to loopback.

## Stop

Press **Ctrl+C** in the PowerShell window running the API and wait for shutdown. The launcher closes the persistent C++ worker. Close the browser tab afterward if desired. To restart, repeat the startup command.

## Present the evaluation

Use the final artifact paths and commands in [STAGE8_GATE.md](STAGE8_GATE.md). The approved reduced study contains three K/L settings on two 100-query splits, seed 1, 20 warm-ups and three timed passes against the complete accepted gallery. Present the final regenerated tables/charts together with their raw-evidence manifest. Do not present the interrupted full-grid output or older aggregate-only sample as the final experiment.

State that Candidate Recall@5 and Final Neighbour Recall@5 measure agreement with exact neighbours; they are distinct from person accuracy. Describe storage as accounted C++ capacity. Keep measured C++ search time separate from upload, image processing and IPC time.

## Explain the boundaries

Python owns preprocessing, embeddings, orchestration and HTTP. C++ owns custom structures, LSH, cosine ranking, exact search and Union-Find. Verified Person IDs are evaluation metadata only. Dataset-backed grouping and identity validation remain blocked as recorded in the stage gates; synthetic Union-Find tests demonstrate their implemented mechanics.

For command-line service usage see [RUN_LOCAL_SEARCH.md](RUN_LOCAL_SEARCH.md). For additional API details and opt-in smoke commands see [RUN_LOCAL_API.md](RUN_LOCAL_API.md). Final regression evidence is in [STAGE9_GATE.md](STAGE9_GATE.md).
