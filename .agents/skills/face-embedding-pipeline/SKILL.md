---
name: face-embedding-pipeline
description: Build and validate the Python gallery/query image pipeline producing pretrained 128-D face embeddings.
---

- Read `docs/PROJECT_CONTEXT.md`, `docs/DATASET_VALIDATION.md`, `docs/DATA_CONTRACT.md` and `docs/ARCHITECTURE.md`.
- Use only the approved Kaggle CelebA subset. Use a verified identity annotation mapping only for tasks that require Person IDs.
- If Person IDs are absent, stop identity-aware known/unknown splits, person accuracy, false-identification/rejection validation and ground-truth cluster evaluation. Explicitly approved label-independent embedding work may proceed at the appropriate stage. Never infer or generate Person IDs from filenames, attributes, embeddings, visual similarity or cluster output.
- Use only approved detector, preprocessing and pretrained model/version.
- Ensure gallery and query images are disjoint and use the same pipeline/model.
- Produce exactly 128 finite values per accepted face.
- Export gallery Face ID + exactly 128 finite embedding values in the approved format. Retain verified Person ID separately as evaluation/validation metadata when available; do not require it in C++ search records.
- Precompute held-out query embeddings for the LSH-vs-exact benchmark. Exact-neighbour recall against exact search does not require Person IDs; person-level and known/unknown metrics do.
- Keep query truth label out of engine requests.
- Do not implement search, LSH, cosine ranking, exact baseline or Union-Find in Python.
- Ask before installing dependencies or downloading model weights.
