"""Local-only backend construction and model/gallery compatibility checks."""

import hashlib
from importlib import metadata
import json
from pathlib import Path

from .embedding_profile import checked_profile, FACENET_RUNTIME


MODEL_HASHES = {
    "shape_predictor_5_face_landmarks.dat": "c4b1e9804792707d3a405c2c16a80a20269e6675021f64a41d30fffafbc41888",
    "dlib_face_recognition_resnet_model_v1.dat": "55533b28a95800a551ba546ba62fe69625c7e95a7061c338adffead08719da30",
}
FACENET_FILENAME = "20170512-110547.pb"
# Observed from the user-approved original Google Drive archive on 2026-12-26.
# This is a reproducibility pin, not an independently published author digest.
FACENET_GRAPH_SHA256 = "8bdc3aed34e577113a656b8e5d0274346f8967fa7f0f9d6f3fdcd9608a29b9e4"


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate FaceNet profile key")
        result[key] = value
    return result


def model_profile(backend, landmark_path, recognition_path, *, require_runtime=True):
    """Verify local weights; never fetch weights or import an unused runtime."""
    if backend not in ("dlib", "facenet128"):
        raise ValueError("unsupported embedding backend")
    landmark = file_hash(landmark_path)
    if landmark != MODEL_HASHES["shape_predictor_5_face_landmarks.dat"]:
        raise ValueError("landmark model differs from approved dlib weights")
    recognition = file_hash(recognition_path)
    if backend == "dlib":
        if recognition != MODEL_HASHES["dlib_face_recognition_resnet_model_v1.dat"]:
            raise ValueError("recognition model differs from approved dlib weights")
        profile = {"dlib_version": "20.0.1", "landmark_sha256": landmark,
                   "recognition_sha256": recognition}
    else:
        if recognition != FACENET_GRAPH_SHA256:
            raise ValueError("FaceNet weights differ from the recorded original graph SHA-256")
        # The operator must explicitly supply and review this local provenance file.
        # A matching hash establishes local consistency, not publisher authenticity.
        profile_path = Path(recognition_path).with_suffix(".profile.json")
        profile = checked_profile(json.loads(profile_path.read_text(encoding="utf-8"),
                                             object_pairs_hook=_unique))
        if (profile.get("backend") != backend or profile["landmark_sha256"] != landmark or
                profile["recognition_sha256"] != recognition):
            raise ValueError("FaceNet weights differ from their local profile")
    if require_runtime:
        if metadata.version("dlib") != "20.0.1":
            raise ValueError("dlib runtime differs from approved version")
        if backend == "facenet128" and metadata.version("tensorflow") != FACENET_RUNTIME:
            raise ValueError("TensorFlow runtime differs from FaceNet profile")
    return profile


def require_gallery_profile(run_dir, expected):
    from .embedding_artifacts import read_artifacts
    audit, _ = read_artifacts(run_dir)
    if audit["model"] != checked_profile(expected):
        raise ValueError("selected embedding backend/weights do not match saved gallery")
    return audit


def create_embedder(backend, landmark_path, recognition_path):
    if backend == "dlib":
        from .face_embedding import DlibFaceEmbedder
        return DlibFaceEmbedder(landmark_path, recognition_path)
    if backend == "facenet128":
        from .facenet_embedding import FaceNetFaceEmbedder
        return FaceNetFaceEmbedder(landmark_path, recognition_path)
    raise ValueError("unsupported embedding backend")
