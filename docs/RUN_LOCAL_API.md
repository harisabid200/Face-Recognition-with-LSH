# Run the local Swagger API

From the project root in PowerShell, start the API with explicit frozen gallery,
model, worker and LSH settings:

```powershell
cd 'D:\University\3rd Semester\DSA\Project'
.\.venv\Scripts\python.exe -m python.run_api `
  --run-dir '.\local_assets\derived\celeba_d037_dlib2001_v1' `
  --image-root 'C:\Users\DELL\Downloads\archive' `
  --worker '.\sfr_worker.exe' `
  --landmark-model '.\local_assets\models\shape_predictor_5_face_landmarks.dat' `
  --recognition-model '.\local_assets\models\dlib_face_recognition_resnet_model_v1.dat' `
  --query-temp-dir '.\local_assets' `
  --k 4 --l 1 --seed 1 --port 8000
```

The `K=4, L=1, seed=1` values are an explicit demo configuration from the
approved grid. They are not a measured runtime recommendation. The optional
`--tau` creates predicted, unverified photo groups; it has no default. Optional
`--startup-timeout` and `--search-timeout` use 300 and 60 seconds by default.

Open `http://127.0.0.1:8000/docs` in a browser and use `POST /search` to upload
one JPEG or PNG. `mode` defaults to `LSH`; `r` defaults to 5. `GET /health`
reports readiness and the accepted gallery count. Stop the server with Ctrl+C;
the Python launcher closes the persistent C++ worker. The server binds to
`127.0.0.1` only.

D-113 serves Swagger UI JavaScript and CSS from this repository at
`/docs-assets`; `/docs` can load without external network access. The pinned
asset source, integrity and license files are recorded in
`docs/STAGE7_SWAGGER_ASSETS.md`.

In Swagger, expand `POST /search`, select **Try it out**, choose the query file,
then select **Execute**. Inspect the HTTP status and JSON response. A successful
upload returns HTTP 200 even when `status` is `UNVERIFIED`; this status means
identity has not been validated. A photo URL returns HTTP 404 only when that
individual gallery photo is unknown or unavailable.

Each ranked candidate includes a `/photos/{face_id}` URL. Open it relative to
`http://127.0.0.1:8000` to view that gallery image individually. Swagger shows
the search response as JSON; it does not display a thumbnail grid. An unknown
or currently missing photo returns HTTP 404; an unsafe local photo reference
returns HTTP 500 with a path-free JSON error.

The repeatable opt-in live smoke test uses the same saved assets and one
accepted validation photo:

```powershell
$env:RUN_API_REAL_TESTS = '1'
$env:CELEBA_DATASET_ROOT = 'C:\Users\DELL\Downloads\archive'
.\.venv\Scripts\python.exe -m unittest tests.test_api_real -q
```

Without verified identity annotations, search results remain `UNVERIFIED` and
ranked photo candidates are unconfirmed. Cosine scores are similarities, not
identity probabilities. A numeric confidence threshold and confirmed person
group are unavailable until separately approved identity validation exists.
