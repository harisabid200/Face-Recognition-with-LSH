"""Versioned local files for the approved offline gallery and frozen query vectors."""

import hashlib
import json
import math
import re
import uuid
from pathlib import Path

from .embedding_batch import EmbeddingBatch
from .embedding_validation import validate_embedding
from .gallery_export import AcceptedEmbedding, RejectedImage, encode_gallery_csv


class ArtifactError(ValueError):
    """An artifact bundle is incomplete, inconsistent or unsafe."""


_HEX = re.compile(r"[0-9a-f]{64}\Z")
_RUN = re.compile(r"[A-Za-z0-9_-]+\Z")
_SPLITS = ("gallery", "validation", "test")
_FILES = {"gallery": "gallery.csv", "validation": "validation_queries.csv", "test": "test_queries.csv"}
_REASONS = {"IMAGE_READ_ERROR", "NO_FACE", "MULTIPLE_FACES", "MODEL_ERROR", "INVALID_EMBEDDING"}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _safe_ref(value):
    if not isinstance(value, str) or not value or "\x00" in value:
        return False
    path = Path(value)
    return bool(path.name) and not path.is_absolute() and not path.drive and ".." not in path.parts


def _checked_batch(entries, batch):
    if not isinstance(batch, EmbeddingBatch) or batch.selected_count != len(entries):
        raise ArtifactError("batch selected count differs from manifest")
    accepted = {}
    rejected = {}
    for item in batch.accepted:
        if item.face_id in accepted:
            raise ArtifactError("duplicate accepted Face ID")
        accepted[item.face_id] = item
    for item in batch.rejected:
        if (item.face_id in rejected or item.face_id in accepted or
                not isinstance(item.reason, str) or item.reason not in _REASONS):
            raise ArtifactError("duplicate or invalid rejection")
        rejected[item.face_id] = item
    if len(accepted) + len(rejected) != len(entries):
        raise ArtifactError("batch does not cover every selected image")

    rows = []
    seen = set()
    for entry in entries:
        if entry.face_id in seen or not _HEX.fullmatch(entry.face_id) or not _safe_ref(entry.image_ref):
            raise ArtifactError("invalid manifest Face ID or reference")
        seen.add(entry.face_id)
        item = accepted.get(entry.face_id) or rejected.get(entry.face_id)
        if item is None or (item.source_key, item.image_ref) != (entry.source_key, entry.image_ref):
            raise ArtifactError("batch metadata differs from manifest")
        row = {"face_id": entry.face_id, "namespace": entry.namespace,
               "source_key": entry.source_key, "image_ref": entry.image_ref}
        if entry.face_id in accepted:
            try:
                validate_embedding(item.values)
            except Exception as error:
                raise ArtifactError("invalid accepted vector") from error
            row.update(status="accepted", reason=None)
        else:
            row.update(status="rejected", reason=item.reason)
        rows.append(row)
    if [x.face_id for x in batch.accepted] != [x["face_id"] for x in rows if x["status"] == "accepted"]:
        raise ArtifactError("accepted records are out of manifest order")
    if [x.face_id for x in batch.rejected] != [x["face_id"] for x in rows if x["status"] == "rejected"]:
        raise ArtifactError("rejected records are out of manifest order")
    return rows


def _query_csv(split, batch):
    lines = [f"SFRQUERY,1,128,{split},{len(batch.accepted)}\n"]
    for item in batch.accepted:
        values = validate_embedding(item.values)
        lines.append(item.face_id + "," + ",".join(format(value, ".17g") for value in values) + "\n")
    return "".join(lines).encode("ascii")


def _pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ArtifactError("duplicate JSON key")
        result[key] = value
    return result


def _parse_csv(data, split):
    if not data.endswith(b"\n") or b"\r" in data:
        raise ArtifactError("CSV must use LF-terminated rows")
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeError as error:
        raise ArtifactError("CSV must be ASCII") from error
    if not lines or not lines[0]:
        raise ArtifactError("CSV header is empty")
    header = lines[0].split(",")
    prefix = ["SFRGALLERY", "1", "128"] if split == "gallery" else ["SFRQUERY", "1", "128", split]
    if header[:len(prefix)] != prefix or len(header) != len(prefix) + 1:
        raise ArtifactError("CSV header differs from versioned contract")
    count_text = header[-1]
    if not count_text.isascii() or not count_text.isdecimal() or str(int(count_text)) != count_text:
        raise ArtifactError("invalid CSV count")
    if len(lines) - 1 != int(count_text):
        raise ArtifactError("CSV row count differs from header")
    ids = []
    seen_ids = set()
    vectors = []
    for line in lines[1:]:
        fields = line.split(",")
        if len(fields) != 129 or not _HEX.fullmatch(fields[0]) or fields[0] in seen_ids:
            raise ArtifactError("invalid or duplicate CSV Face ID/field count")
        try:
            vector = tuple(float(token) for token in fields[1:])
        except ValueError as error:
            raise ArtifactError("invalid CSV number") from error
        if any(not math.isfinite(value) or format(value, ".17g") != token
               for value, token in zip(vector, fields[1:])):
            raise ArtifactError("nonfinite or noncanonical CSV number")
        ids.append(fields[0])
        seen_ids.add(fields[0])
        vectors.append(vector)
    return tuple(ids), tuple(vectors)


def read_artifacts(run_dir, manifest=None):
    """Check all four files, audit coverage, numeric rows and optional frozen manifest."""
    directory = Path(run_dir)
    try:
        audit = json.loads((directory / "audit.json").read_text(encoding="utf-8"),
                           object_pairs_hook=_pairs_no_duplicates)
    except (OSError, ValueError, UnicodeError) as error:
        raise ArtifactError("cannot read valid audit JSON") from error
    if not isinstance(audit, dict) or set(audit) != {"format", "version", "slice", "model", "files", "splits"}:
        raise ArtifactError("invalid audit schema")
    if audit["format"] != "SFRARTIFACTS" or type(audit["version"]) is not int or audit["version"] != 1:
        raise ArtifactError("unsupported audit version")
    if (not isinstance(audit["files"], dict) or not isinstance(audit["splits"], dict) or
            set(audit["files"]) != set(_FILES.values()) or set(audit["splits"]) != set(_SPLITS)):
        raise ArtifactError("missing audit file or split")
    if not isinstance(audit["model"], dict) or set(audit["model"]) != {"dlib_version", "landmark_sha256", "recognition_sha256"}:
        raise ArtifactError("invalid model provenance")
    if audit["model"]["dlib_version"] != "20.0.1" or any(
        not isinstance(audit["model"][key], str) or not _HEX.fullmatch(audit["model"][key])
        for key in ("landmark_sha256", "recognition_sha256")
    ):
        raise ArtifactError("invalid model version or hash")
    slice_keys = {"source_csv_sha256", "gallery_sha256", "validation_sha256", "test_sha256", "combined_sha256"}
    if not isinstance(audit["slice"], dict) or set(audit["slice"]) != slice_keys or any(
        not isinstance(value, str) or not _HEX.fullmatch(value) for value in audit["slice"].values()
    ):
        raise ArtifactError("invalid frozen slice hashes")
    if manifest is not None and any(audit["slice"][key] != getattr(manifest, key) for key in slice_keys):
        raise ArtifactError("frozen slice hashes differ")

    parsed = {}
    all_ids = set()
    for split in _SPLITS:
        name = _FILES[split]
        try:
            data = (directory / name).read_bytes()
        except OSError as error:
            raise ArtifactError("missing vector CSV") from error
        if audit["files"][name] != _sha(data):
            raise ArtifactError("vector CSV digest differs")
        ids, vectors = _parse_csv(data, split)
        block = audit["splits"][split]
        if not isinstance(block, dict) or set(block) != {"selected", "accepted", "rejected", "entries"}:
            raise ArtifactError("invalid split audit block")
        entries = block["entries"]
        if not isinstance(entries, list) or any(type(block[key]) is not int or block[key] < 0
                                                for key in ("selected", "accepted", "rejected")):
            raise ArtifactError("invalid split counts")
        if block["selected"] != len(entries) or block["accepted"] + block["rejected"] != len(entries):
            raise ArtifactError("split counts differ")
        seen = set()
        accepted_ids = []
        for row in entries:
            if not isinstance(row, dict) or set(row) != {"face_id", "namespace", "source_key", "image_ref", "status", "reason"}:
                raise ArtifactError("invalid image audit row")
            face_id = row["face_id"]
            if not isinstance(face_id, str) or not _HEX.fullmatch(face_id) or face_id in seen or not _safe_ref(row["image_ref"]):
                raise ArtifactError("duplicate/unsafe image audit row")
            if not all(isinstance(row[key], str) and row[key] for key in ("namespace", "source_key")):
                raise ArtifactError("invalid image source metadata")
            seen.add(face_id)
            if row["status"] == "accepted" and row["reason"] is None:
                accepted_ids.append(face_id)
            elif (row["status"] != "rejected" or not isinstance(row["reason"], str) or
                  row["reason"] not in _REASONS):
                raise ArtifactError("invalid image status or reason")
            if face_id in all_ids:
                raise ArtifactError("Face ID appears in more than one split")
            all_ids.add(face_id)
        if block["accepted"] != len(accepted_ids) or block["rejected"] != len(entries) - len(accepted_ids):
            raise ArtifactError("audit outcome counts differ")
        if ids != tuple(accepted_ids):
            raise ArtifactError("CSV Face IDs differ from audit order")
        if manifest is not None:
            expected = getattr(manifest, split)
            if len(expected) != len(entries) or any(
                (row["face_id"], row["namespace"], row["source_key"], row["image_ref"]) !=
                (item.face_id, item.namespace, item.source_key, item.image_ref)
                for row, item in zip(entries, expected)
            ):
                raise ArtifactError("audit entries differ from frozen manifest")
        parsed[split] = (ids, vectors)
    return audit, parsed


def publish_artifacts(manifest, gallery_batch, validation_batch, test_batch, model, run_dir):
    """Validate complete batches, stage four files, read back, then publish once."""
    project_root = Path(__file__).resolve().parents[1]
    derived = (project_root / "local_assets" / "derived").resolve()
    target = Path(run_dir).absolute()
    if target.parent.resolve() != derived or not _RUN.fullmatch(target.name):
        raise ArtifactError("run directory must be a named local derived artifact")
    if target.exists():
        raise ArtifactError("published run already exists")
    batches = {"gallery": gallery_batch, "validation": validation_batch, "test": test_batch}
    rows = {split: _checked_batch(getattr(manifest, split), batches[split]) for split in _SPLITS}
    if not isinstance(model, dict) or set(model) != {"dlib_version", "landmark_sha256", "recognition_sha256"}:
        raise ArtifactError("invalid model provenance")
    gallery = encode_gallery_csv(
        manifest,
        tuple(AcceptedEmbedding(item.face_id, item.values) for item in gallery_batch.accepted),
        tuple(RejectedImage(item.face_id, item.reason) for item in gallery_batch.rejected),
    ).csv_bytes
    files = {"gallery.csv": gallery,
             "validation_queries.csv": _query_csv("validation", validation_batch),
             "test_queries.csv": _query_csv("test", test_batch)}
    audit = {
        "format": "SFRARTIFACTS", "version": 1,
        "slice": {key: getattr(manifest, key) for key in
                  ("source_csv_sha256", "gallery_sha256", "validation_sha256", "test_sha256", "combined_sha256")},
        "model": model,
        "files": {name: _sha(data) for name, data in files.items()},
        "splits": {split: {"selected": batches[split].selected_count,
                            "accepted": len(batches[split].accepted),
                            "rejected": len(batches[split].rejected),
                            "entries": rows[split]} for split in _SPLITS},
    }
    derived.mkdir(parents=True, exist_ok=True)
    stage = derived / ("." + target.name + "." + uuid.uuid4().hex + ".staging")
    stage.mkdir()
    for name, data in files.items():
        (stage / name).write_bytes(data)
    (stage / "audit.json").write_bytes((json.dumps(audit, ensure_ascii=False, sort_keys=True,
                                                 separators=(",", ":")) + "\n").encode("utf-8"))
    read_artifacts(stage, manifest)
    if target.exists():
        raise ArtifactError("published run appeared during staging")
    stage.rename(target)
    return target
