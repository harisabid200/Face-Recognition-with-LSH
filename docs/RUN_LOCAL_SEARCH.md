# Run one local image search now

Stage 6 can search one JPEG or PNG image without the Stage 7 FastAPI interface. Run these PowerShell commands from the project root. The dataset, frozen gallery, models, virtual environment and `sfr_worker.exe` must remain at the local paths used below. Replace only the query-image path for your image.

```powershell
cd 'D:\University\3rd Semester\DSA\Project'
$env:SFR_QUERY_IMAGE = 'C:\path\to\one-face-image.jpg'
@'
import os
from pathlib import Path

from python.application_service import SearchService
from python.face_embedding import DlibFaceEmbedder
from python.gallery_catalog import GalleryCatalog
from python.worker_client import WorkerClient

root = Path.cwd()
query = Path(os.environ['SFR_QUERY_IMAGE']).resolve(strict=True)
media_types = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png'}
media_type = media_types.get(query.suffix.lower())
if media_type is None:
    raise ValueError('Query must be a JPEG or PNG image')

run_dir = root / 'local_assets' / 'derived' / 'celeba_d037_dlib2001_v1'
image_root = Path(r'C:\Users\DELL\Downloads\archive')
model_dir = root / 'local_assets' / 'models'
embedder = DlibFaceEmbedder(
    model_dir / 'shape_predictor_5_face_landmarks.dat',
    model_dir / 'dlib_face_recognition_resnet_model_v1.dat',
)
catalog = GalleryCatalog(run_dir, image_root)

# K=4, L=1, seed=1 is an explicit demo setting from the approved grid,
# not a measured or selected runtime default.
worker = WorkerClient(
    run_dir=run_dir,
    worker_executable=root / 'sfr_worker.exe',
    k=4, l=1, seed=1,
).start()
try:
    service = SearchService(embedder, worker, catalog,
                            query_temp_dir=root / 'local_assets')
    result = service.search_unverified_image_bytes(
        query.read_bytes(), media_type=media_type, mode='LSH', r=5,
    )
    print(result.status, result.retrieval_mode)
    print(result.message)
    for candidate in result.ranked_candidates:
        photo = catalog.resolve(candidate.face_id)
        print(candidate.cosine_score, photo.file_path)
finally:
    worker.close()
'@ | .\.venv\Scripts\python.exe -
```

The command prints local gallery photo paths you can open. The `/photos/{face_id}` URLs in the service response will become usable when the separately approved local FastAPI layer is built. If the query has no face, more than one detected face, invalid image content or more than 10 MiB, the existing typed pipeline rejects it. The group is unavailable here because no cosine threshold `tau` is supplied. Any matches remain `UNVERIFIED`: cosine scores rank similarity, but are not identity probabilities or confirmed same-person results.

On 2026-12-22, a local smoke run of the same service/worker path with accepted validation image `162792.jpg`, K=4/L=1/seed=1 and `r=5` returned `UNVERIFIED`, retrieval `LSH` and five gallery photo paths. The service removed its temporary query file. This is a functional smoke check, not a K/L benchmark or person-accuracy result.
