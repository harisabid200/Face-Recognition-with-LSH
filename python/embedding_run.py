"""Resume checked image chunks and publish one complete Stage 4 artifact run."""

import hashlib
import json
import os
import re
from pathlib import Path

from .embedding_artifacts import ArtifactError, publish_artifacts
from .embedding_batch import BatchAccepted, BatchRejected, EmbeddingBatch, embed_entries
from .embedding_validation import EmbeddingValidationError, validate_embedding


class EmbeddingRunError(ValueError):
    """A checkpoint or image input differs from the frozen run."""


_SPLITS = ("gallery", "validation", "test")
_HASH_KEYS = ("source_csv_sha256", "gallery_sha256", "validation_sha256", "test_sha256", "combined_sha256")
_REASONS = frozenset(("IMAGE_READ_ERROR", "NO_FACE", "MULTIPLE_FACES", "MODEL_ERROR", "INVALID_EMBEDDING"))
_HEX = re.compile(r"[0-9a-f]{64}\Z")
_RUN = re.compile(r"[A-Za-z0-9_-]+\Z")
_CHUNK_SIZE = 100


def _image_hash(root, entry):
    relative = Path(entry.image_ref)
    if relative.is_absolute() or relative.drive or ".." in relative.parts:
        raise EmbeddingRunError("unsafe image reference")
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise EmbeddingRunError("selected image is missing or escapes dataset root")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _checked_model(model):
    if (not isinstance(model, dict) or set(model) !=
            {"dlib_version", "landmark_sha256", "recognition_sha256"} or
            model["dlib_version"] != "20.0.1" or any(
                not isinstance(model[key], str) or not _HEX.fullmatch(model[key])
                for key in ("landmark_sha256", "recognition_sha256"))):
        raise EmbeddingRunError("invalid model provenance")
    return dict(model)


def _chunk_specs(manifest):
    for split in _SPLITS:
        entries = getattr(manifest, split)
        for offset in range(0, len(entries), _CHUNK_SIZE):
            yield split, offset, entries[offset:offset + _CHUNK_SIZE]


def _name(split, offset):
    return f"{split}_{offset:06d}.json"


def _canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EmbeddingRunError("duplicate checkpoint JSON key")
        result[key] = value
    return result


def _read_chunk(path, split, offset, entries, root, hashes, model):
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_keys)
    except (OSError, ValueError, UnicodeError) as error:
        raise EmbeddingRunError("checkpoint cannot be decoded") from error
    if (not isinstance(data, dict) or set(data) !=
            {"format", "version", "split", "offset", "slice", "model", "records", "records_sha256"} or
            data["format"] != "SFRCHUNK" or type(data["version"]) is not int or data["version"] != 1 or
            data["split"] != split or type(data["offset"]) is not int or data["offset"] != offset or
            data["slice"] != hashes or data["model"] != model or
            not isinstance(data["records"], list) or len(data["records"]) != len(entries)):
        raise EmbeddingRunError("checkpoint header or count differs")
    if data["records_sha256"] != hashlib.sha256(_canonical_bytes(data["records"])).hexdigest():
        raise EmbeddingRunError("checkpoint record digest differs")
    accepted = []
    rejected = []
    for item, entry in zip(data["records"], entries):
        if (not isinstance(item, dict) or set(item) !=
                {"face_id", "source_key", "image_ref", "image_sha256", "status", "values", "reason"} or
                (item["face_id"], item["source_key"], item["image_ref"]) !=
                (entry.face_id, entry.source_key, entry.image_ref) or
                item["image_sha256"] != _image_hash(root, entry)):
            raise EmbeddingRunError("checkpoint image identity or content differs")
        if item["status"] == "accepted" and item["reason"] is None:
            try:
                values = validate_embedding(item["values"])
            except (EmbeddingValidationError, TypeError) as error:
                raise EmbeddingRunError("invalid checkpoint vector") from error
            accepted.append(BatchAccepted(entry.face_id, entry.source_key, entry.image_ref, values))
        elif (item["status"] == "rejected" and item["values"] is None and
              isinstance(item["reason"], str) and item["reason"] in _REASONS):
            rejected.append(BatchRejected(entry.face_id, entry.source_key, entry.image_ref, item["reason"]))
        else:
            raise EmbeddingRunError("invalid checkpoint outcome")
    return EmbeddingBatch(len(entries), tuple(accepted), tuple(rejected))


def _make_chunk(split, offset, entries, root, embedder, hashes, model):
    before = tuple(_image_hash(root, entry) for entry in entries)
    batch = embed_entries(entries, root, embedder)
    after = tuple(_image_hash(root, entry) for entry in entries)
    if before != after:
        raise EmbeddingRunError("image changed during embedding")
    accepted = {item.face_id: item for item in batch.accepted}
    rejected = {item.face_id: item for item in batch.rejected}
    records = []
    for entry, digest in zip(entries, before):
        vector = accepted.get(entry.face_id)
        reason = rejected.get(entry.face_id)
        records.append({
            "face_id": entry.face_id, "source_key": entry.source_key,
            "image_ref": entry.image_ref, "image_sha256": digest,
            "status": "accepted" if vector is not None else "rejected",
            "values": list(vector.values) if vector is not None else None,
            "reason": reason.reason if reason is not None else None,
        })
    data = {"format": "SFRCHUNK", "version": 1, "split": split, "offset": offset,
            "slice": hashes, "model": model, "records": records,
            "records_sha256": hashlib.sha256(_canonical_bytes(records)).hexdigest()}
    return batch, _canonical_bytes(data) + b"\n"


def run_embeddings(manifest, dataset_root, embedder, model, run_id, max_new_chunks=None):
    """Return the published directory, or None after an intentionally bounded partial run."""
    if not isinstance(run_id, str) or not _RUN.fullmatch(run_id):
        raise EmbeddingRunError("run ID must be a safe directory name")
    if max_new_chunks is not None and (type(max_new_chunks) is not int or max_new_chunks < 0):
        raise EmbeddingRunError("invalid new-chunk bound")
    model = _checked_model(model)
    hashes = {key: getattr(manifest, key) for key in _HASH_KEYS}
    if any(not isinstance(value, str) or not _HEX.fullmatch(value) for value in hashes.values()):
        raise EmbeddingRunError("invalid frozen manifest hashes")
    root = Path(dataset_root).resolve()
    if not root.is_dir():
        raise EmbeddingRunError("dataset root is absent")
    derived = Path(__file__).resolve().parents[1] / "local_assets" / "derived"
    final = derived / run_id
    work = derived / (run_id + ".work")
    if final.exists():
        raise EmbeddingRunError("published run already exists")
    specs = tuple(_chunk_specs(manifest))
    expected_names = {_name(split, offset) for split, offset, _ in specs}
    if work.exists():
        if not work.is_dir() or {path.name for path in work.iterdir()} - expected_names:
            raise EmbeddingRunError("unexpected or torn checkpoint file")
    else:
        derived.mkdir(parents=True, exist_ok=True)
        work.mkdir()

    batches = {split: [] for split in _SPLITS}
    seen_gap = False
    for split, offset, entries in specs:
        path = work / _name(split, offset)
        if path.exists():
            if seen_gap:
                raise EmbeddingRunError("checkpoint appears after an unprocessed gap")
            batch = _read_chunk(path, split, offset, entries, root, hashes, model)
            batches[split].append(batch)
        else:
            seen_gap = True
    if max_new_chunks == 0:
        return None

    new_count = 0
    for split, offset, entries in specs:
        path = work / _name(split, offset)
        if path.exists():
            continue
        if max_new_chunks is not None and new_count >= max_new_chunks:
            return None
        batch, payload = _make_chunk(split, offset, entries, root, embedder, hashes, model)
        part = work / (path.name + ".part")
        if part.exists():
            raise EmbeddingRunError("torn checkpoint part exists")
        with part.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        part.replace(path)
        batches[split].append(batch)
        new_count += 1

    merged = []
    for split in _SPLITS:
        entries = getattr(manifest, split)
        accepted = tuple(item for batch in batches[split] for item in batch.accepted)
        rejected = tuple(item for batch in batches[split] for item in batch.rejected)
        if len(accepted) + len(rejected) != len(entries) or not accepted:
            raise EmbeddingRunError("split is incomplete or has no accepted images")
        merged.append(EmbeddingBatch(len(entries), accepted, rejected))
    try:
        return publish_artifacts(manifest, *merged, model, final)
    except ArtifactError as error:
        raise EmbeddingRunError("complete run could not be published") from error
