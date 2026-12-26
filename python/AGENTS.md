# Python Agent Instructions

- Follow-on D-126 adds an optional configuration-selected native-128 FaceNet recognizer using the existing dlib detector/five-point alignment. Keep legacy dlib as default and existing bundles unchanged. FaceNet runtime/model downloads still need separate approval; synthetic adapter integration is not evidence of real inference or better accuracy. See docs/FACENET_SETUP.md. Never mix same-length vectors from different models/preprocessing profiles.

- Read root `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/DATA_CONTRACT.md` and `docs/PROJECT_CONTEXT.md`.
- Python owns gallery/query image processing and pretrained 128-D embedding extraction, then application-service orchestration and local FastAPI.
- Use identical approved preprocessing/model for gallery and query. Never infer or fabricate Person IDs from filenames, facial attributes, embeddings or other indirect information.
- Gallery search records require D-038's stable opaque SHA-256 Face ID and exactly 128 finite embedding values in the approved versioned offline CSV. Keep the Face ID-to-image/source manifest and any verified Person ID separately in Python evaluation/validation metadata; neither path nor Person ID is a C++ search field.
- Keep dataset-specific image/annotation reading outside the generic C++ search contract. CelebA is the selected course-project source; no alternate dataset adapter is approved. A future valid identity mapping may be joined for evaluation without changing prediction inputs.
- Missing Person IDs block only identity-dependent pipeline tasks: identity-aware known/unknown splits, person accuracy, false-identification/rejection validation and ground-truth group evaluation. Explicitly approved label-independent embedding/export work may proceed within its stage gate; it cannot claim those blocked outcomes.
- At runtime use D-039's counted ASCII lines to send only the 128-D query vector and approved mode/result-count options to the persistent C++ subprocess, with one outstanding request ID. Never send query ground-truth Person ID. Follow D-040's configurable 300s startup/60s search deadlines, no-retry and later-request restart policy.
- D-052 makes the application service own confidence status and a separately flagged exact fallback for empty normal LSH candidates; without labels return `UNVERIFIED` and never call a predicted candidate group an identified person. D-053 fixes local FastAPI upload/photo/error schemas; D-111 approves the exact Stage 7 FastAPI/Uvicorn/`python-multipart` pins in `requirements-api.txt`.
- Do not implement LSH, cosine ranking, exact search, Max Heap or Union-Find in Python.
- FastAPI is a thin local layer over the Python service; expose Swagger UI `/docs`, bind loopback, do not implement search algorithms in routes.
- D-114 explicitly approves a minimal local HTML/CSS/JavaScript page that displays existing ranked photo URLs and clearly marks predicted groups unverified. Do not add React, another frontend framework or search algorithms to the page. Map returned Face IDs/group IDs to safe local image references.
- Ask before installing dependencies or downloading models; update data/progress/test docs.
