# Python Agent Instructions

- Read root `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/DATA_CONTRACT.md` and `docs/PROJECT_CONTEXT.md`.
- Python owns gallery/query image processing and pretrained 128-D embedding extraction, then application-service orchestration and local FastAPI.
- Use identical approved preprocessing/model for gallery and query. Never infer or fabricate Person IDs from filenames, facial attributes, embeddings or other indirect information.
- Gallery search records require Face ID and exactly 128 finite embedding values. Include verified Person ID only as separate evaluation/validation metadata under an approved data contract; it is not a required C++ search field. The exact export format remains open until approved.
- Keep dataset-specific image/annotation reading outside the generic C++ search contract. CelebA is the selected course-project source; no alternate dataset adapter is approved. A future valid identity mapping may be joined for evaluation without changing prediction inputs.
- Missing Person IDs block only identity-dependent pipeline tasks: identity-aware known/unknown splits, person accuracy, false-identification/rejection validation and ground-truth group evaluation. Explicitly approved label-independent embedding/export work may proceed within its stage gate; it cannot claim those blocked outcomes.
- At runtime send only the 128-D query vector and approved options to the persistent C++ subprocess. Never send query ground-truth Person ID.
- Do not implement LSH, cosine ranking, exact search, Max Heap or Union-Find in Python.
- FastAPI is a thin local layer over the Python service; expose Swagger UI `/docs`, bind loopback, do not implement search algorithms in routes.
- Do not add React or an HTML gallery unless explicitly approved. Map returned Face IDs/group IDs to safe local image references.
- Ask before installing dependencies or downloading models; update data/progress/test docs.
