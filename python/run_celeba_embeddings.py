"""Run the approved frozen CelebA slice through the Stage 4 image pipeline."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from .celeba_manifest import build_celeba_manifest
from .embedding_artifacts import read_artifacts
from .embedding_run import run_embeddings
from .face_embedding import DlibFaceEmbedder


_MODEL_HASHES = {
    "shape_predictor_5_face_landmarks.dat": "c4b1e9804792707d3a405c2c16a80a20269e6675021f64a41d30fffafbc41888",
    "dlib_face_recognition_resnet_model_v1.dat": "55533b28a95800a551ba546ba62fe69625c7e95a7061c338adffead08719da30",
}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the approved local Stage 4 CelebA embedding run")
    parser.add_argument("--dataset-root", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--model-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "local_assets" / "models")
    args = parser.parse_args()

    import dlib

    if dlib.__version__ != "20.0.1":
        raise RuntimeError("dlib version differs from the approved 20.0.1 source build")
    model_root = args.model_dir.resolve()
    observed = {name: _sha256_file(model_root / name) for name in _MODEL_HASHES}
    if observed != _MODEL_HASHES:
        raise RuntimeError("official model weight SHA-256 differs from D-079")

    manifest = build_celeba_manifest(args.dataset_root)
    if (len(manifest.gallery), len(manifest.validation), len(manifest.test)) != (8000, 1000, 1000):
        raise RuntimeError("frozen CelebA split count differs from D-037")
    model = {
        "dlib_version": dlib.__version__,
        "landmark_sha256": observed["shape_predictor_5_face_landmarks.dat"],
        "recognition_sha256": observed["dlib_face_recognition_resnet_model_v1.dat"],
    }
    embedder = DlibFaceEmbedder(
        model_root / "shape_predictor_5_face_landmarks.dat",
        model_root / "dlib_face_recognition_resnet_model_v1.dat",
    )

    started = time.perf_counter()
    final = run_embeddings(manifest, args.dataset_root, embedder, model, args.run_id)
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
