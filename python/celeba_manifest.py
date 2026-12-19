"""Validate the frozen, label-independent CelebA image selection (D-037/D-038)."""

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path


class ManifestError(ValueError):
    """The approved image selection cannot be built safely."""


@dataclass(frozen=True)
class ManifestEntry:
    split: str
    face_id: str
    namespace: str
    source_key: str
    image_ref: str


@dataclass(frozen=True)
class CelebaManifest:
    gallery: tuple[ManifestEntry, ...]
    validation: tuple[ManifestEntry, ...]
    test: tuple[ManifestEntry, ...]
    source_csv_sha256: str
    gallery_sha256: str
    validation_sha256: str
    test_sha256: str
    combined_sha256: str


@dataclass(frozen=True)
class _SliceSpec:
    source_csv_sha256: str
    salt: bytes
    counts: tuple[int, int, int]
    checksums: tuple[str, str, str, str]
    namespace: str


_SPLITS = ("gallery", "validation", "test")
_PARTITIONS = {"0": "gallery", "1": "validation", "2": "test"}
_IMAGE_DIR = Path("img_align_celeba") / "img_align_celeba"
_IMAGE_NAME = re.compile(r"[0-9]{6}\.jpg")

_APPROVED_SLICE = _SliceSpec(
    source_csv_sha256="62b4e7ba17c331076e4bd867cef693fae43835b5d6de4ef87108ae05cb7e0a95",
    salt=b"celeba-slice-v1\x00",
    counts=(8000, 1000, 1000),
    checksums=(
        "74915c9ea0d6fe300dfa18402416dc9879f39c724610b9c6e45e19d977aeefbf",
        "09617d00a820e5c1ca0d9f76b1773c350973364b6ef43dbd10c725b7580fb374",
        "d8aec0e14c8a020063bff2e856ae90ce866d9530df46d243378554323beb29d3",
        "22d7d095c7f902d4c9c49a68c699056c8d44e53e15615b9b93227c522f7bdbf3",
    ),
    namespace="celeba-kaggle-29561-37705-v1",
)


def make_face_id(namespace: str, source_key: str) -> str:
    """Derive an opaque Face ID; neither input is an identity label."""
    if not isinstance(namespace, str) or not namespace or "\x00" in namespace:
        raise ManifestError("dataset namespace must be nonempty and contain no NUL")
    if not isinstance(source_key, str) or not source_key or "\x00" in source_key:
        raise ManifestError("source key must be nonempty and contain no NUL")

    try:
        source = namespace.encode("utf-8") + b"\x00" + source_key.encode("utf-8")
    except UnicodeError as error:
        raise ManifestError("namespace and source key must be valid UTF-8") from error

    return hashlib.sha256(source).hexdigest()


def build_celeba_manifest(dataset_root: Path) -> CelebaManifest:
    """Build the approved in-memory manifest without decoding or changing images."""
    return _build_manifest(Path(dataset_root), _APPROVED_SLICE)


def _build_manifest(dataset_root: Path, spec: _SliceSpec) -> CelebaManifest:
    source_csv = dataset_root / "list_eval_partition.csv"
    try:
        source_bytes = source_csv.read_bytes()
    except OSError as error:
        raise ManifestError(f"cannot read partition CSV: {source_csv}") from error

    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if source_hash != spec.source_csv_sha256:
        raise ManifestError("partition CSV SHA-256 differs from the frozen source")

    try:
        source_text = source_bytes.decode("ascii")
    except UnicodeError as error:
        raise ManifestError("partition CSV must be ASCII") from error

    names: dict[str, list[str]] = {split: [] for split in _SPLITS}
    seen_names: set[str] = set()
    reader = csv.reader(io.StringIO(source_text, newline=""), strict=True)
    try:
        if next(reader, None) != ["image_id", "partition"]:
            raise ManifestError("partition CSV header must be image_id,partition")

        for row in reader:
            if len(row) != 2:
                raise ManifestError("partition CSV has a row with the wrong field count")
            filename, partition = row
            if _IMAGE_NAME.fullmatch(filename) is None:
                raise ManifestError(f"invalid image filename: {filename}")
            if partition not in _PARTITIONS:
                raise ManifestError(f"invalid image partition for {filename}")
            if filename in seen_names:
                raise ManifestError(f"duplicate image filename: {filename}")
            seen_names.add(filename)
            names[_PARTITIONS[partition]].append(filename)
    except csv.Error as error:
        raise ManifestError("malformed partition CSV") from error

    selected: dict[str, list[str]] = {}
    canonical: dict[str, bytes] = {}
    for split, count, expected_hash in zip(_SPLITS, spec.counts, spec.checksums[:3]):
        if len(names[split]) < count:
            raise ManifestError(f"too few source images in {split}")

        ranked = sorted(
            names[split],
            key=lambda filename: (
                hashlib.sha256(spec.salt + filename.encode("ascii")).digest(),
                filename,
            ),
        )
        selected[split] = sorted(ranked[:count])
        canonical[split] = "".join(
            f"{split},{filename}\n" for filename in selected[split]
        ).encode("utf-8")
        if hashlib.sha256(canonical[split]).hexdigest() != expected_hash:
            raise ManifestError(f"{split} selected-list SHA-256 differs from the frozen slice")

    combined = b"".join(canonical[split] for split in _SPLITS)
    if hashlib.sha256(combined).hexdigest() != spec.checksums[3]:
        raise ManifestError("combined selected-list SHA-256 differs from the frozen slice")

    root = dataset_root.resolve()
    image_root = (root / _IMAGE_DIR).resolve()
    if not image_root.is_relative_to(root) or not image_root.is_dir():
        raise ManifestError("image root is missing or escapes the dataset root")

    entries: dict[str, tuple[ManifestEntry, ...]] = {}
    seen_ids: set[str] = set()
    for split in _SPLITS:
        split_entries = []
        for filename in selected[split]:
            image_ref = (_IMAGE_DIR / filename).as_posix()
            image_path = root / _IMAGE_DIR / filename
            if image_path.is_symlink():
                raise ManifestError(f"selected image is a symlink: {filename}")
            resolved_image = image_path.resolve()
            if not resolved_image.is_relative_to(image_root) or not resolved_image.is_file():
                raise ManifestError(f"selected image is missing or escapes image root: {filename}")

            face_id = make_face_id(spec.namespace, filename)
            if face_id in seen_ids:
                raise ManifestError(f"duplicate Face ID for selected image: {filename}")
            seen_ids.add(face_id)
            split_entries.append(ManifestEntry(split, face_id, spec.namespace, filename, image_ref))
        entries[split] = tuple(split_entries)

    return CelebaManifest(
        gallery=entries["gallery"],
        validation=entries["validation"],
        test=entries["test"],
        source_csv_sha256=source_hash,
        gallery_sha256=spec.checksums[0],
        validation_sha256=spec.checksums[1],
        test_sha256=spec.checksums[2],
        combined_sha256=spec.checksums[3],
    )
