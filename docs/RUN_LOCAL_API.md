# Run the local face photo UI and Swagger API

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

Open **`http://127.0.0.1:8000/`** on the same computer to use D-114's visual
page. Choose a JPEG or PNG, leave mode `LSH` and photo count `5` unless you
want to change them, then click **Search photos**. The page shows the returned
gallery images directly. Click a photo to open it full size. Any predicted
group appears separately with an explicit **unverified** label; the page does
not turn a similar photo into a confirmed identity.

`GET /health` reports readiness and the accepted gallery count. Stop the
server with Ctrl+C; the Python launcher closes the persistent C++ worker.
The server binds to `127.0.0.1` only. If it was already running when the
visual page was added, stop it and start it again with the command above.

D-113 serves Swagger UI JavaScript and CSS from this repository at
`/docs-assets`; `/docs` can load without external network access. The pinned
asset source, integrity and license files are recorded in
`docs/STAGE7_SWAGGER_ASSETS.md`.

For API/JSON inspection, open **`http://127.0.0.1:8000/docs`**. In Swagger,
expand `POST /search`, select **Try it out**, choose the query file,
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
