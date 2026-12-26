"""Run the approved frozen CelebA slice through the Stage 4 image pipeline."""

import argparse
import json
import time
from pathlib import Path

from .celeba_manifest import build_celeba_manifest
from .embedding_artifacts import read_artifacts
from .embedding_run import run_embeddings
from .embedding_backends import FACENET_FILENAME, create_embedder, model_profile


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the approved local Stage 4 CelebA embedding run")
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--embedding-backend", choices=("dlib", "facenet128"), default="dlib")
    parser.add_argument("--model-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "local_assets" / "models")
    args = parser.parse_args()

    model_root = args.model_dir.resolve()
    landmark = model_root / "shape_predictor_5_face_landmarks.dat"
    recognition = model_root / (FACENET_FILENAME if args.embedding_backend == "facenet128" else
                                 "dlib_face_recognition_resnet_model_v1.dat")
    model = model_profile(args.embedding_backend, landmark, recognition)

    manifest = build_celeba_manifest(args.dataset_root)
    if (len(manifest.gallery), len(manifest.validation), len(manifest.test)) != (8000, 1000, 1000):
        raise RuntimeError("frozen CelebA split count differs from D-037")
    embedder = create_embedder(args.embedding_backend, landmark, recognition)

    started = time.perf_counter()
    try:
        final = run_embeddings(manifest, args.dataset_root, embedder, model, args.run_id)
    finally:
        close = getattr(embedder, "close", None)
        if close is not None:
            close()
    if final is None:
        raise RuntimeError("full run did not publish an artifact bundle")
    elapsed = time.perf_counter() - started
    audit, parsed = read_artifacts(final, manifest)
    summary = {
        "run_id": args.run_id,
        "artifact_dir": str(final),
        "preprocessing_elapsed_seconds": elapsed,
        "files": audit["files"],
        "splits": {
            split: {
                "selected": audit["splits"][split]["selected"],
                "accepted": audit["splits"][split]["accepted"],
                "rejected": audit["splits"][split]["rejected"],
                "query_or_gallery_rows": len(parsed[split][0]),
            }
            for split in ("gallery", "validation", "test")
        },
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
