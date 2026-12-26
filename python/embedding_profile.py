"""Strict model provenance shared by persisted runs and backend selection."""

import re


FACENET_ID = "20170512-110547"
FACENET_RUNTIME = "2.21.0"
FACENET_PREPROCESSING = "dlib5-chip160-pad025-prewhiten-v1"
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_LEGACY_KEYS = {"dlib_version", "landmark_sha256", "recognition_sha256"}
_FACENET_KEYS = _LEGACY_KEYS | {
    "backend", "model_id", "dimension", "runtime_version", "preprocessing"}


def checked_profile(model):
    """Accept legacy dlib or the explicitly described native-128 FaceNet path."""
    if not isinstance(model, dict) or set(model) not in (_LEGACY_KEYS, _FACENET_KEYS):
        raise ValueError("invalid model provenance")
    if model["dlib_version"] != "20.0.1" or any(
        not isinstance(model[key], str) or not _HEX.fullmatch(model[key])
        for key in ("landmark_sha256", "recognition_sha256")
    ):
        raise ValueError("invalid model version or hash")
    if set(model) == _FACENET_KEYS and (
        model["backend"] != "facenet128" or model["model_id"] != FACENET_ID or
        type(model["dimension"]) is not int or model["dimension"] != 128 or
        model["runtime_version"] != FACENET_RUNTIME or
        model["preprocessing"] != FACENET_PREPROCESSING
    ):
        raise ValueError("unsupported FaceNet profile")
    return dict(model)


def profile_version(model):
    return 2 if "backend" in checked_profile(model) else 1
