"""Read-only strict audit of D-122 Stage 8 raw benchmark outputs.

This module only inspects files. It streams the potentially multi-GB raw CSVs
one line at a time so memory use stays bounded.
"""

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

from .benchmark_plan import ExactBaseline, IndexRun, load_plan
from .benchmark_records import (CENSUS_COLUMNS, OBSERVATION_COLUMNS,
                                RecordError, read_manifest)
from .measurement_file import MeasurementError, read_measurements
from python.embedding_artifacts import ArtifactError, read_artifacts


class AuditError(ValueError):
    """The raw benchmark run cannot be trusted or is incomplete."""


_MAX_U64 = (1 << 64) - 1
_RUN = re.compile(r"[A-Za-z0-9_-]+\Z")
_FACE = re.compile(r"[0-9a-f]{64}\Z")
_PLAN_STEPS = 62
_EXACT_STARTUP = (4, 1, 1)
_SPLITS = ("validation", "test")
_LSH_DISTRIBUTION = "gaussian_n0_i128"
_EXACT_DISTRIBUTION = "not_applicable"

_OBSERVATION_INDEX_NAMES = (
    "index_build_ns", "accounted_index_bytes", "hyperplane_bytes",
    "table_object_bytes", "slot_bytes", "node_bytes", "key_bytes",
    "bucket_bytes", "gallery_storage_bytes",
    "gallery_embedding_slot_bytes", "gallery_metadata_slot_bytes",
    "gallery_logical_face_id_chars",
)


def _sha256_file(path):
    digest = hashlib.sha256()
    try:
        with Path(path).open("rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
    except OSError as error:
        raise AuditError(f"cannot hash file: {path}") from error
    return digest.hexdigest()


class _CanonicalLineStream:
    """Stream one canonical ASCII/LF CSV while hashing its exact bytes."""

    def __init__(self, path, kind):
        self.kind = kind
        self.path = Path(path)
        self._digest = hashlib.sha256()
        self.bytes_read = 0
        self.line_number = 0
        self._closed = False
        try:
            self._handle = self.path.open("rb")
        except OSError as error:
            raise AuditError(f"cannot read {kind} CSV: {path}") from error

    def next_line(self):
        if self._closed:
            raise AuditError(f"{self.kind} CSV is closed")
        try:
            raw = self._handle.readline()
        except OSError as error:
            raise AuditError(f"cannot read {self.kind} CSV") from error
        if not raw:
            return None
        self.bytes_read += len(raw)
        self._digest.update(raw)
        self.line_number += 1
        if not raw.endswith(b"\n"):
            raise AuditError(
                f"{self.kind} CSV line {self.line_number} is not LF-terminated")
        if b"\r" in raw:
            raise AuditError(
                f"{self.kind} CSV line {self.line_number} contains a CR byte")
        try:
            text = raw[:-1].decode("ascii")
        except UnicodeDecodeError as error:
            raise AuditError(
                f"{self.kind} CSV line {self.line_number} is not ASCII") from error
        if not text:
            raise AuditError(
                f"{self.kind} CSV line {self.line_number} is empty")
        return text

    @property
    def sha256(self):
        return self._digest.hexdigest()

    def close(self):
        if not self._closed:
            self._closed = True
            self._handle.close()


def _uint(token, field, where):
    if (not token or not token.isascii() or not token.isdecimal() or
            len(token) > 20 or (len(token) > 1 and token[0] == "0")):
        raise AuditError(f"{where}: noncanonical unsigned field {field}")
    value = int(token)
    if value > _MAX_U64:
        raise AuditError(f"{where}: {field} exceeds uint64")
    return value


def _recall(token, field, where):
    if token == "":
        raise AuditError(f"{where}: missing recall field {field}")
    try:
        value = float(token)
    except ValueError as error:
        raise AuditError(f"{where}: invalid recall field {field}") from error
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise AuditError(f"{where}: invalid recall field {field}")
    if format(value, ".17g") != token:
        raise AuditError(f"{where}: noncanonical recall field {field}")
    return value


def _face_tuple(token, field, expected_length, where, gallery_set=None):
    values = () if token == "" else tuple(token.split(";"))
    if len(values) != expected_length:
        raise AuditError(f"{where}: {field} length differs from count")
    seen = set()
    for face in values:
        if not _FACE.fullmatch(face):
            raise AuditError(f"{where}: invalid Face ID in {field}")
        if face in seen:
            raise AuditError(f"{where}: duplicate Face ID in {field}")
        if gallery_set is not None and face not in gallery_set:
            raise AuditError(f"{where}: {field} contains a non-gallery Face ID")
        seen.add(face)
    return values


def _census_candidates(token, count, where, gallery_set=None):
    values = [] if token == "" else token.split(";")
    if len(values) != count:
        raise AuditError(
            f"{where}: candidate_face_ids length differs from candidate_count")
    seen = set()
    for face in values:
        if not _FACE.fullmatch(face):
            raise AuditError(f"{where}: invalid candidate Face ID")
        if face in seen:
            raise AuditError(f"{where}: duplicate candidate Face ID")
        if gallery_set is not None and face not in gallery_set:
            raise AuditError(f"{where}: candidate Face ID is not in the gallery")
        seen.add(face)
    return values, seen


def _parse_observation_base(fields, where):
    if len(fields) != len(OBSERVATION_COLUMNS):
        raise AuditError(f"{where}: observation field count differs")
    if fields[14] != "":
        raise AuditError(
            f"{where}: top1_person_correct_if_verified must remain blank")
    run_id = fields[0]
    request_id = _uint(fields[1], "request_id", where)
    query_id = fields[2]
    if not _FACE.fullmatch(query_id):
        raise AuditError(f"{where}: invalid query_id")
    split = fields[3]
    mode = fields[4]
    k = _uint(fields[5], "k", where)
    l = _uint(fields[6], "l", where)
    distribution = fields[7]
    seed = _uint(fields[8], "seed", where)
    repeat = _uint(fields[9], "repeat", where)
    if repeat not in (1, 2, 3):
        raise AuditError(f"{where}: invalid repeat")
    algorithm_ns = _uint(fields[15], "algorithm_ns", where)
    candidate_count = _uint(fields[16], "candidate_count", where)
    comparisons = _uint(fields[17], "cosine_comparisons", where)
    if comparisons != candidate_count:
        raise AuditError(
            f"{where}: cosine_comparisons differs from candidate_count")
    result_ids = _face_tuple(
        fields[10], "result_face_ids", min(5, candidate_count), where)
    scratch = _uint(fields[30], "peak_query_scratch_bytes", where)
    return (
        run_id, request_id, query_id, split, mode, k, l, distribution, seed,
        repeat, result_ids, fields[11], fields[12], fields[13], algorithm_ns,
        candidate_count, comparisons, fields[18:30], scratch, fields[31],
    )


def _validate_exact_observation(base, *, where, expected_run_id,
                                expected_env_id, expected_split,
                                expected_query_id, expected_repeat,
                                expected_request_id, expected_scratch,
                                gallery_count, gallery_set=None):
    (run_id, request_id, query_id, split, mode, k, l, distribution, seed,
     repeat, result_ids, recall_c, recall_f, top1_overlap, algorithm_ns,
     candidate_count, comparisons, index_fields, scratch, env_id) = base
    if run_id != expected_run_id:
        raise AuditError(f"{where}: run_id differs from manifest")
    if env_id != expected_env_id:
        raise AuditError(f"{where}: env_id differs from manifest environment")
    if split != expected_split or mode != "EXACT":
        raise AuditError(f"{where}: split or mode differs from expected step")
    if expected_query_id is not None and query_id != expected_query_id:
        raise AuditError(f"{where}: query order differs from frozen query order")
    if repeat != expected_repeat:
        raise AuditError(f"{where}: repeat differs from expected writer order")
    if (k, l, seed) != (0, 0, 0):
        raise AuditError(f"{where}: exact observation must report K=L=seed=0")
    if distribution != _EXACT_DISTRIBUTION:
        raise AuditError(f"{where}: exact distribution differs")
    if (recall_c, recall_f, top1_overlap) != ("", "", ""):
        raise AuditError(f"{where}: exact observation must carry blank metrics")
    if any(token != "" for token in index_fields):
        raise AuditError(
            f"{where}: exact observation must carry blank index measurements")
    if request_id != expected_request_id:
        raise AuditError(
            f"{where}: request_id does not match the expected step request")
    if scratch != expected_scratch:
        raise AuditError(
            f"{where}: peak_query_scratch_bytes differs from sidecar")
    if candidate_count != gallery_count:
        raise AuditError(f"{where}: exact candidate_count differs from gallery")
    if gallery_set is not None:
        for face in result_ids:
            if face not in gallery_set:
                raise AuditError(
                    f"{where}: exact result contains a non-gallery Face ID")
    return query_id, result_ids, candidate_count, comparisons


def _validate_lsh_observation(base, *, where, expected_run_id,
                              expected_env_id, expected_split,
                              expected_query_id, expected_repeat,
                              expected_request_id, expected_scratch,
                              startup, expected_index_values, gallery_count,
                              gallery_set=None):
    (run_id, request_id, query_id, split, mode, k, l, distribution, seed,
     repeat, result_ids, recall_c_token, recall_f_token, top1_token,
     algorithm_ns, candidate_count, comparisons, index_fields, scratch,
     env_id) = base
    if run_id != expected_run_id:
        raise AuditError(f"{where}: run_id differs from manifest")
    if env_id != expected_env_id:
        raise AuditError(f"{where}: env_id differs from manifest environment")
    if split != expected_split or mode != "LSH":
        raise AuditError(f"{where}: split or mode differs from expected step")
    if query_id != expected_query_id:
        raise AuditError(f"{where}: query order differs from frozen query order")
    if repeat != expected_repeat:
        raise AuditError(f"{where}: repeat differs from expected writer order")
    if (k, l, seed) != startup:
        raise AuditError(f"{where}: K/L/seed differs from step startup")
    if distribution != _LSH_DISTRIBUTION:
        raise AuditError(f"{where}: LSH distribution differs")
    if request_id != expected_request_id:
        raise AuditError(
            f"{where}: request_id does not match the expected step request")
    if scratch != expected_scratch:
        raise AuditError(
            f"{where}: peak_query_scratch_bytes differs from sidecar")
    if candidate_count > gallery_count:
        raise AuditError(f"{where}: candidate_count exceeds gallery size")
    if gallery_set is not None:
        for face in result_ids:
            if face not in gallery_set:
                raise AuditError(
                    f"{where}: LSH result contains a non-gallery Face ID")

    recall_c = _recall(recall_c_token, "recall_candidate_at_5", where)
    recall_f = _recall(recall_f_token, "recall_final_at_5", where)
    if top1_token == "":
        raise AuditError(f"{where}: missing top1_neighbor_overlap")
    top1 = _uint(top1_token, "top1_neighbor_overlap", where)
    if top1 not in (0, 1):
        raise AuditError(f"{where}: invalid top1_neighbor_overlap")
    if recall_f > recall_c:
        raise AuditError(f"{where}: final recall exceeds candidate recall")
    if top1 == 1 and recall_f == 0:
        raise AuditError(
            f"{where}: top1 overlap contradicts final neighbour recall")
    if candidate_count == 0 and (recall_c != 0 or recall_f != 0 or top1 != 0):
        raise AuditError(f"{where}: empty candidate set must have zero metrics")

    index_values = tuple(
        _uint(token, name, where)
        for token, name in zip(index_fields, _OBSERVATION_INDEX_NAMES))
    for name, value, expected in zip(
            _OBSERVATION_INDEX_NAMES, index_values, expected_index_values):
        if value != expected:
            raise AuditError(
                f"{where}: {name} differs from manifest step.index_measurement")
    if index_values[1] != sum(index_values[2:8]):
        raise AuditError(
            f"{where}: accounted_index_bytes capacity components do not reconcile")
    if index_values[8] != index_values[9] + index_values[10]:
        raise AuditError(
            f"{where}: gallery_storage_bytes capacity columns do not reconcile")
    if index_values[11] != 64 * gallery_count:
        raise AuditError(
            f"{where}: gallery_logical_face_id_chars differs from 64*gallery")
    return (result_ids, candidate_count, comparisons,
            recall_c, recall_f, top1)


def _validate_census_row(fields, *, where, expected_run_id,
                         expected_request_id, expected_query_id,
                         expected_split, startup, expected_scratch,
                         timed_candidate_count, timed_result_ids,
                         gallery_count, gallery_set=None):
    if len(fields) != len(CENSUS_COLUMNS):
        raise AuditError(f"{where}: census field count differs")
    run_id = fields[0]
    request_id = _uint(fields[1], "request_id", where)
    query_id = fields[2]
    if not _FACE.fullmatch(query_id):
        raise AuditError(f"{where}: invalid census query_id")
    split = fields[3]
    k = _uint(fields[4], "k", where)
    l = _uint(fields[5], "l", where)
    distribution = fields[6]
    seed = _uint(fields[7], "seed", where)
    candidate_count = _uint(fields[8], "candidate_count", where)
    comparisons = _uint(fields[9], "cosine_comparisons", where)
    _uint(fields[10], "algorithm_ns", where)
    scratch = _uint(fields[11], "peak_query_scratch_bytes", where)
    candidate_token = fields[12]

    if run_id != expected_run_id:
        raise AuditError(f"{where}: run_id differs from manifest")
    if request_id != expected_request_id:
        raise AuditError(
            f"{where}: request_id does not match the expected census request")
    if query_id != expected_query_id:
        raise AuditError(f"{where}: census query order differs")
    if split != expected_split:
        raise AuditError(f"{where}: census split differs")
    if (k, l, seed) != startup:
        raise AuditError(f"{where}: census K/L/seed differs from step startup")
    if distribution != _LSH_DISTRIBUTION:
        raise AuditError(f"{where}: census distribution differs")
    if comparisons != candidate_count:
        raise AuditError(
            f"{where}: census cosine_comparisons differs from candidate_count")
    if scratch != expected_scratch:
        raise AuditError(
            f"{where}: census peak_query_scratch_bytes differs from sidecar")
    if candidate_count > gallery_count:
        raise AuditError(f"{where}: census candidate_count exceeds gallery size")
    if candidate_count != timed_candidate_count:
        raise AuditError(
            f"{where}: census candidate count differs from timed LSH row")
    candidates, seen = _census_candidates(
        candidate_token, candidate_count, where, gallery_set=gallery_set)
    if list(candidates[:len(timed_result_ids)]) != list(timed_result_ids):
        raise AuditError(
            f"{where}: LSH Top-5 is not the prefix of the candidate census")
    return candidates, seen, candidate_count, comparisons


def _step_name(order, step):
    if isinstance(step, ExactBaseline):
        return f"{order:02d}-exact-{step.split}"
    return f"{order:02d}-lsh-k{step.k:03d}-l{step.l:02d}-s{step.seed}"


def _request_layout(kind, splits, query_counts, warmups):
    layouts = {}
    next_id = 1
    for split in splits:
        q = query_counts[split]
        w = warmups[split]
        warmup_start = next_id
        next_id += w
        timed_base = next_id
        next_id += 3 * q
        census_base = None
        if kind == "index":
            census_base = next_id
            next_id += q
        layouts[split] = {
            "q": q, "w": w, "warmup_start": warmup_start,
            "timed_base": timed_base, "census_base": census_base,
        }
    return layouts, next_id - 1


def _expected_request_sequence(kind, splits, layouts):
    mode = "EXACT" if kind == "exact" else "LSH"
    items = []
    for split in splits:
        layout = layouts[split]
        q = layout["q"]
        for request_id in range(
                layout["warmup_start"],
                layout["warmup_start"] + layout["w"]):
            items.append((request_id, mode))
        for pass_index in range(3):
            base = layout["timed_base"] + pass_index * q
            for offset in range(q):
                items.append((base + offset, mode))
        if kind == "index":
            base = layout["census_base"]
            for offset in range(q):
                items.append((base + offset, mode))
    return tuple(items)


def _expected_index_values(index_measurement):
    return (
        index_measurement["build_ns"],
        index_measurement["index_total_bytes"],
        index_measurement["hyperplane_bytes"],
        index_measurement["table_object_bytes"],
        index_measurement["slot_bytes"],
        index_measurement["node_bytes"],
        index_measurement["key_bytes"],
        index_measurement["bucket_bytes"],
        index_measurement["gallery_record_slot_bytes"],
        index_measurement["gallery_embedding_slot_bytes"],
        index_measurement["gallery_metadata_slot_bytes"],
        index_measurement["gallery_logical_face_id_chars"],
    )


def _prepare_steps(manifest, plan, query_counts, warmups, run_id):
    entries = manifest["steps"]
    if len(entries) != _PLAN_STEPS or len(plan) != _PLAN_STEPS:
        raise AuditError(
            f"manifest has {len(entries)} steps; expected {_PLAN_STEPS}")
    prepared = []
    for order, (step, entry) in enumerate(zip(plan, entries)):
        if isinstance(step, ExactBaseline):
            kind = "exact"
            splits = (step.split,)
            startup = {"k": _EXACT_STARTUP[0], "l": _EXACT_STARTUP[1],
                       "seed": _EXACT_STARTUP[2]}
            role = "excluded_exact_startup"
            expected_warmups = {step.split: warmups[step.split]}
        else:
            kind = "index"
            splits = tuple(step.splits)
            startup = {"k": step.k, "l": step.l, "seed": step.seed}
            role = "lsh_grid"
            expected_warmups = {split: warmups[split] for split in splits}
        name = _step_name(order, step)
        layouts, successful_requests = _request_layout(
            kind, splits, query_counts, warmups)
        sidecar_rel = f"raw/{run_id}/sidecars/{name}.measure"
        if entry["order"] != order:
            raise AuditError(f"step order differs at manifest entry {order}")
        if entry["name"] != name:
            raise AuditError(
                f"step {order}: name differs from approved plan: {name}")
        if entry["type"] != kind:
            raise AuditError(f"step {name}: type differs from approved plan")
        if entry["status"] != "completed":
            raise AuditError(f"step {name}: status is not completed")
        if entry["splits"] != list(splits):
            raise AuditError(f"step {name}: splits differ from approved plan")
        if entry["r"] != step.r:
            raise AuditError(f"step {name}: r differs from approved plan")
        if entry["startup"] != startup:
            raise AuditError(f"step {name}: startup differs from approved plan")
        if entry["warmups"] != expected_warmups:
            raise AuditError(
                f"step {name}: warmups differ from expected min(20,q) counts")
        if entry["timed_repeats"] != 3:
            raise AuditError(f"step {name}: timed_repeats must be 3")
        if entry["successful_requests"] != successful_requests:
            raise AuditError(
                f"step {name}: successful_requests differs from expected")
        if entry["index_measurement_role"] != role:
            raise AuditError(
                f"step {name}: index_measurement_role differs from approved plan")
        if entry["sidecar"]["path"] != sidecar_rel:
            raise AuditError(f"step {name}: sidecar path differs from D-122 layout")
        if kind == "exact" and "index_measurement" in entry:
            raise AuditError(
                f"step {name}: exact startup index measurement must be excluded")
        if kind == "index":
            if "index_measurement" not in entry:
                raise AuditError(
                    f"step {name}: missing index_measurement in manifest")
            expected_index_values = _expected_index_values(
                entry["index_measurement"])
        else:
            expected_index_values = None
        prepared.append({
            "order": order, "name": name, "type": kind, "splits": splits,
            "startup": startup, "warmups": expected_warmups,
            "layouts": layouts, "successful_requests": successful_requests,
            "sidecar_rel": sidecar_rel, "manifest_entry": entry,
            "expected_index_values": expected_index_values,
        })
    return prepared


def _verify_manifest_configuration(manifest, plan):
    if manifest["status"] != "completed":
        raise AuditError("manifest status is not completed")
    if manifest["failures"]:
        raise AuditError("manifest failures list is not empty")
    if manifest["dataset"]["identity_labels"] != "unavailable":
        raise AuditError("manifest dataset identity_labels must be unavailable")
    benchmark = manifest["benchmark"]
    if benchmark["tau"] != "not_supplied":
        raise AuditError("manifest benchmark tau must be not_supplied")
    if benchmark["predicted_group_assessment"] != "blocked_without_explicit_tau":
        raise AuditError(
            "manifest predicted_group_assessment must be blocked_without_explicit_tau")
    exact_startup = benchmark["exact_baseline_startup"]
    if (exact_startup["k"], exact_startup["l"], exact_startup["seed"]) != _EXACT_STARTUP:
        raise AuditError("exact baseline startup must be (4, 1, 1)")
    if exact_startup["decision"] != "D-121":
        raise AuditError("exact baseline startup decision must be D-121")
    if exact_startup["excluded_from_lsh_index_measurements"] is not True:
        raise AuditError("exact startup index must be excluded from LSH measurements")
    index_steps = [step for step in plan if isinstance(step, IndexRun)]
    exact_steps = [step for step in plan if isinstance(step, ExactBaseline)]
    if len(index_steps) != 60 or len(exact_steps) != 2:
        raise AuditError("approved plan does not contain 2 exact and 60 index steps")
    if benchmark["k_values"] != sorted({step.k for step in index_steps}):
        raise AuditError("manifest benchmark k_values differ from approved plan")
    if benchmark["l_values"] != sorted({step.l for step in index_steps}):
        raise AuditError("manifest benchmark l_values differ from approved plan")
    if benchmark["seeds"] != sorted({step.seed for step in index_steps}):
        raise AuditError("manifest benchmark seeds differ from approved plan")
    if benchmark["splits"] != list(_SPLITS):
        raise AuditError("manifest benchmark splits differ from approved plan")
    if benchmark["r"] != 5:
        raise AuditError("manifest benchmark r must be 5")
    if benchmark["repeats"] != 3:
        raise AuditError("manifest benchmark repeats must be 3")
    if benchmark["distribution"] != _LSH_DISTRIBUTION:
        raise AuditError("manifest benchmark distribution differs")


def _read_step_sidecar(info, results_root, gallery_count):
    name = info["name"]
    sidecar_path = results_root / info["sidecar_rel"]
    if not sidecar_path.is_file():
        raise AuditError(f"step {name}: sidecar file is missing")
    digest = _sha256_file(sidecar_path)
    if digest != info["manifest_entry"]["sidecar"]["sha256"]:
        raise AuditError(f"step {name}: sidecar SHA-256 differs from manifest")
    expected_requests = _expected_request_sequence(
        info["type"], info["splits"], info["layouts"])
    if len(expected_requests) != info["successful_requests"]:
        raise AuditError(f"step {name}: internal expected request count differs")
    startup = info["startup"]
    try:
        measurement = read_measurements(
            sidecar_path, k=startup["k"], l=startup["l"], seed=startup["seed"],
            gallery_count=gallery_count, expected_requests=expected_requests)
    except MeasurementError as error:
        raise AuditError(f"step {name}: invalid sidecar: {error}") from error
    if info["type"] == "index":
        index = measurement.index
        expected_index = {
            "build_ns": index.build_ns,
            "hyperplane_bytes": index.hyperplane_bytes,
            "table_object_bytes": index.table_object_bytes,
            "slot_bytes": index.slot_bytes,
            "node_bytes": index.node_bytes,
            "key_bytes": index.key_bytes,
            "bucket_bytes": index.bucket_bytes,
            "index_total_bytes": index.index_total_bytes,
            "gallery_record_slot_bytes": index.gallery_record_slot_bytes,
            "gallery_embedding_slot_bytes": index.gallery_embedding_slot_bytes,
            "gallery_metadata_slot_bytes": index.gallery_metadata_slot_bytes,
            "gallery_logical_face_id_chars": index.gallery_logical_face_id_chars,
        }
        if info["manifest_entry"].get("index_measurement") != expected_index:
            raise AuditError(
                f"step {name}: manifest index_measurement differs from sidecar")
    try:
        sidecar_bytes = sidecar_path.stat().st_size
    except OSError as error:
        raise AuditError(f"step {name}: cannot stat sidecar") from error
    scratch = tuple(row.scratch_capacity_bytes for row in measurement.queries)
    return scratch, digest, sidecar_bytes, len(expected_requests)


def _scratch_for(scratch, request_id, where):
    if request_id < 1 or request_id > len(scratch):
        raise AuditError(f"{where}: request_id is outside the sidecar")
    return scratch[request_id - 1]


def _verify_sidecar_entries(sidecar_dir, prepared):
    if not sidecar_dir.is_dir():
        raise AuditError("sidecars directory is missing")
    expected = {Path(info["sidecar_rel"]).name for info in prepared}
    try:
        entries = list(sidecar_dir.iterdir())
    except OSError as error:
        raise AuditError("cannot list sidecars directory") from error
    actual = {entry.name: entry for entry in entries}
    missing = sorted(expected - set(actual))
    extra = sorted(set(actual) - expected)
    if missing or extra:
        raise AuditError(
            f"sidecar file set differs: missing={missing}, extra={extra}")
    for name, entry in actual.items():
        if not entry.is_file():
            raise AuditError(f"sidecar entry is not a file: {name}")


def _verify_artifact_bundle(artifact_dir, manifest):
    try:
        audit_info, parsed = read_artifacts(Path(artifact_dir))
    except (ArtifactError, OSError) as error:
        raise AuditError(f"cannot read frozen artifact bundle: {error}") from error
    if audit_info["slice"] != manifest["dataset"]["slice_sha256"]:
        raise AuditError("artifact slice hashes differ from manifest")
    for split in ("gallery", "validation", "test"):
        artifact_counts = audit_info["splits"][split]
        manifest_counts = manifest["dataset"]["counts"][split]
        for key in ("selected", "accepted", "rejected"):
            if artifact_counts[key] != manifest_counts[key]:
                raise AuditError(
                    f"artifact {split} {key} count differs from manifest")
    for key in ("dlib_version", "landmark_sha256", "recognition_sha256"):
        if audit_info["model"][key] != manifest["model"][key]:
            raise AuditError(f"artifact model {key} differs from manifest")
    if manifest["model"]["dimension"] != 128:
        raise AuditError("manifest model dimension must be 128")
    return parsed


def _verify_worker_executable(worker_executable, manifest):
    path = Path(worker_executable)
    if not path.is_file():
        raise AuditError("worker executable is missing")
    digest = _sha256_file(path)
    if digest != manifest["worker"]["sha256"]:
        raise AuditError("worker executable SHA-256 differs from manifest")
    return digest


def _audit_step(info, *, results_root, run_id, env_id, query_counts,
                gallery_count, exact_tops, query_orders, observation_stream,
                census_stream, gallery_set):
    name = info["name"]
    kind = info["type"]
    startup = info["startup"]
    startup_tuple = (startup["k"], startup["l"], startup["seed"])
    scratch, sidecar_digest, sidecar_bytes, request_rows = _read_step_sidecar(
        info, results_root, gallery_count)
    step_observation_rows = 0
    step_census_rows = 0

    if kind == "exact":
        split = info["splits"][0]
        q = query_counts[split]
        layout = info["layouts"][split]
        known_order = query_orders[split]
        if known_order is not None and len(known_order) != q:
            raise AuditError(
                f"step {name}: frozen query order length differs from count")
        discovered = []
        discovered_set = set()
        split_tops = exact_tops[split]
        for index in range(q):
            expected_query = (known_order[index]
                              if known_order is not None else None)
            query_id = None
            first_signature = None
            for repeat in range(1, 4):
                where = (f"step {name} split {split} query {index} "
                         f"repeat {repeat}")
                line = observation_stream.next_line()
                if line is None:
                    raise AuditError(f"{where}: observations ended early")
                base = _parse_observation_base(line.split(","), where)
                expected_request_id = (
                    layout["timed_base"] + (repeat - 1) * q + index)
                expected_scratch = _scratch_for(
                    scratch, expected_request_id, where)
                actual_query, result_ids, candidate_count, comparisons = (
                    _validate_exact_observation(
                        base, where=where, expected_run_id=run_id,
                        expected_env_id=env_id, expected_split=split,
                        expected_query_id=(expected_query if repeat == 1
                                           else query_id),
                        expected_repeat=repeat,
                        expected_request_id=expected_request_id,
                        expected_scratch=expected_scratch,
                        gallery_count=gallery_count,
                        gallery_set=gallery_set))
                if query_id is None:
                    query_id = actual_query
                elif actual_query != query_id:
                    raise AuditError(
                        f"{where}: query_id changes across repeats")
                signature = (result_ids, candidate_count, comparisons)
                if first_signature is None:
                    first_signature = signature
                elif signature != first_signature:
                    raise AuditError(
                        f"{where}: repeated exact results differ")
                step_observation_rows += 1
            if known_order is not None:
                if query_id != known_order[index]:
                    raise AuditError(
                        f"step {name} split {split}: query order differs "
                        f"from frozen query order at index {index}")
            else:
                if query_id in discovered_set:
                    raise AuditError(
                        f"step {name} split {split}: duplicate query {query_id}")
                discovered.append(query_id)
                discovered_set.add(query_id)
            if query_id in split_tops:
                raise AuditError(
                    f"step {name} split {split}: duplicate exact query {query_id}")
            split_tops[query_id] = first_signature[0]
        if known_order is None:
            query_orders[split] = tuple(discovered)
        return (step_observation_rows, step_census_rows,
                sidecar_digest, sidecar_bytes, request_rows)

    for split in info["splits"]:
        q = query_counts[split]
        layout = info["layouts"][split]
        order = query_orders[split]
        if order is None or len(order) != q:
            raise AuditError(
                f"step {name} split {split}: frozen query order is unavailable")
        for index in range(q):
            query_id = order[index]
            first_signature = None
            timed_result_ids = None
            timed_candidate_count = None
            timed_metrics = None
            for repeat in range(1, 4):
                where = (f"step {name} split {split} query {index} "
                         f"repeat {repeat}")
                line = observation_stream.next_line()
                if line is None:
                    raise AuditError(f"{where}: observations ended early")
                base = _parse_observation_base(line.split(","), where)
                expected_request_id = (
                    layout["timed_base"] + (repeat - 1) * q + index)
                expected_scratch = _scratch_for(
                    scratch, expected_request_id, where)
                (result_ids, candidate_count, comparisons,
                 recall_c, recall_f, top1) = _validate_lsh_observation(
                    base, where=where, expected_run_id=run_id,
                    expected_env_id=env_id, expected_split=split,
                    expected_query_id=query_id, expected_repeat=repeat,
                    expected_request_id=expected_request_id,
                    expected_scratch=expected_scratch, startup=startup_tuple,
                    expected_index_values=info["expected_index_values"],
                    gallery_count=gallery_count, gallery_set=gallery_set)
                signature = (result_ids, candidate_count, comparisons,
                             recall_c, recall_f, top1)
                if first_signature is None:
                    first_signature = signature
                    timed_result_ids = result_ids
                    timed_candidate_count = candidate_count
                    timed_metrics = (recall_c, recall_f, top1)
                elif signature != first_signature:
                    raise AuditError(
                        f"{where}: repeated LSH results differ")
                step_observation_rows += 1

            census_where = (f"step {name} split {split} query {index} census")
            line = census_stream.next_line()
            if line is None:
                raise AuditError(f"{census_where}: census ended early")
            expected_census_id = layout["census_base"] + index
            census_scratch = _scratch_for(
                scratch, expected_census_id, census_where)
            candidates, candidate_seen, _count, _comparisons = (
                _validate_census_row(
                    line.split(","), where=census_where,
                    expected_run_id=run_id,
                    expected_request_id=expected_census_id,
                    expected_query_id=query_id, expected_split=split,
                    startup=startup_tuple, expected_scratch=census_scratch,
                    timed_candidate_count=timed_candidate_count,
                    timed_result_ids=timed_result_ids,
                    gallery_count=gallery_count, gallery_set=gallery_set))
            step_census_rows += 1

            exact_top = exact_tops[split].get(query_id)
            if exact_top is None:
                raise AuditError(
                    f"{census_where}: exact baseline truth is missing")
            denominator = min(5, gallery_count)
            if len(exact_top) != denominator:
                raise AuditError(
                    f"{census_where}: exact Top-5 is incomplete")
            candidate_hits = 0
            for face in exact_top:
                if face in candidate_seen:
                    candidate_hits += 1
            final_set = set(timed_result_ids)
            final_hits = 0
            for face in exact_top:
                if face in final_set:
                    final_hits += 1
            candidate_recall = candidate_hits / denominator
            final_recall = final_hits / denominator
            top1_overlap = int(
                bool(timed_result_ids) and timed_result_ids[0] == exact_top[0])
            if (timed_metrics !=
                    (candidate_recall, final_recall, top1_overlap)):
                raise AuditError(
                    f"{census_where}: recomputed neighbour metrics differ "
                    f"from recorded observation")

    return (step_observation_rows, step_census_rows, sidecar_digest,
            sidecar_bytes, request_rows)


def audit_run(results_root, run_id, *, artifact_dir=None,
              worker_executable=None):
    """Audit one completed D-122 run and return a JSON-serializable report."""
    if type(run_id) is not str or not _RUN.fullmatch(run_id):
        raise AuditError("invalid benchmark run_id")
    root = Path(results_root)
    if not root.is_dir():
        raise AuditError("results root is not a directory")
    manifest_path = root / "manifests" / (run_id + ".json")
    try:
        manifest = read_manifest(manifest_path)
    except RecordError as error:
        raise AuditError(f"invalid manifest: {error}") from error
    if manifest["run_id"] != run_id:
        raise AuditError("manifest run_id differs from requested run_id")
    plan = load_plan()
    _verify_manifest_configuration(manifest, plan)
    manifest_sha = _sha256_file(manifest_path)

    counts = manifest["dataset"]["counts"]
    query_counts = {
        split: counts[split]["accepted"] for split in _SPLITS
    }
    gallery_count = counts["gallery"]["accepted"]
    if gallery_count <= 0:
        raise AuditError("manifest gallery has no accepted vectors")
    warmups = {split: min(20, query_counts[split]) for split in _SPLITS}

    gallery_set = None
    query_orders = {split: None for split in _SPLITS}
    if artifact_dir is not None:
        parsed_artifacts = _verify_artifact_bundle(artifact_dir, manifest)
        for split in _SPLITS:
            ids = parsed_artifacts[split][0]
            if len(ids) != query_counts[split]:
                raise AuditError(
                    f"artifact {split} query count differs from manifest")
            query_orders[split] = tuple(ids)
        gallery_ids = parsed_artifacts["gallery"][0]
        if len(gallery_ids) != gallery_count:
            raise AuditError("artifact gallery count differs from manifest")
        gallery_set = frozenset(gallery_ids)

    worker_sha = None
    if worker_executable is not None:
        worker_sha = _verify_worker_executable(worker_executable, manifest)

    prepared = _prepare_steps(manifest, plan, query_counts, warmups, run_id)
    observations_rel = f"raw/{run_id}/observations.csv"
    census_rel = f"raw/{run_id}/census.csv"
    if manifest["outputs"]["observations"]["path"] != observations_rel:
        raise AuditError("manifest observations path differs from D-122 layout")
    if manifest["outputs"]["census"]["path"] != census_rel:
        raise AuditError("manifest census path differs from D-122 layout")
    observations_path = root / observations_rel
    census_path = root / census_rel
    if not observations_path.is_file():
        raise AuditError("observations CSV is missing")
    if not census_path.is_file():
        raise AuditError("census CSV is missing")
    sidecar_dir = root / "raw" / run_id / "sidecars"
    _verify_sidecar_entries(sidecar_dir, prepared)

    index_steps = [step for step in plan if isinstance(step, IndexRun)]
    env_id = manifest["environment"]["env_id"]
    exact_tops = {split: {} for split in _SPLITS}
    observation_exact = 0
    observation_lsh = 0
    census_rows = 0
    sidecar_bytes_total = 0
    sidecar_query_rows = 0
    step_summaries = []

    observations_stream = _CanonicalLineStream(
        observations_path, "observations")
    census_stream = _CanonicalLineStream(census_path, "census")
    try:
        header = observations_stream.next_line()
        if header is None:
            raise AuditError("observations CSV is empty")
        if header != ",".join(OBSERVATION_COLUMNS):
            raise AuditError("observations CSV header differs")
        header = census_stream.next_line()
        if header is None:
            raise AuditError("census CSV is empty")
        if header != ",".join(CENSUS_COLUMNS):
            raise AuditError("census CSV header differs")

        for info in prepared:
            (step_obs, step_census, sidecar_digest, sidecar_bytes,
             request_rows) = _audit_step(
                info, results_root=root, run_id=run_id, env_id=env_id,
                query_counts=query_counts, gallery_count=gallery_count,
                exact_tops=exact_tops, query_orders=query_orders,
                observation_stream=observations_stream,
                census_stream=census_stream, gallery_set=gallery_set)
            if info["type"] == "exact":
                observation_exact += step_obs
            else:
                observation_lsh += step_obs
            census_rows += step_census
            sidecar_bytes_total += sidecar_bytes
            sidecar_query_rows += request_rows
            step_summaries.append({
                "order": info["order"],
                "name": info["name"],
                "type": info["type"],
                "splits": list(info["splits"]),
                "observations": step_obs,
                "census": step_census,
                "successful_requests": info["successful_requests"],
                "sidecar": {
                    "path": info["sidecar_rel"],
                    "bytes": sidecar_bytes,
                    "sha256": sidecar_digest,
                },
                "index_measurement_verified": info["type"] == "index",
            })

        extra = observations_stream.next_line()
        if extra is not None:
            raise AuditError(
                f"observations CSV has an extra row at line "
                f"{observations_stream.line_number}")
        extra = census_stream.next_line()
        if extra is not None:
            raise AuditError(
                f"census CSV has an extra row at line "
                f"{census_stream.line_number}")
    finally:
        observations_stream.close()
        census_stream.close()

    observation_total = observation_exact + observation_lsh
    expected_query_denominator = sum(query_counts.values())
    expected_exact_rows = 3 * expected_query_denominator
    expected_lsh_rows = (len(index_steps) * 3 *
                         expected_query_denominator)
    expected_total_rows = expected_exact_rows + expected_lsh_rows
    expected_census_rows = len(index_steps) * expected_query_denominator
    if observation_exact != expected_exact_rows:
        raise AuditError(
            f"exact observation count {observation_exact} differs from "
            f"expected {expected_exact_rows}")
    if observation_lsh != expected_lsh_rows:
        raise AuditError(
            f"LSH observation count {observation_lsh} differs from "
            f"expected {expected_lsh_rows}")
    if observation_total != expected_total_rows:
        raise AuditError(
            f"observation count {observation_total} differs from "
            f"expected {expected_total_rows}")
    if census_rows != expected_census_rows:
        raise AuditError(
            f"census count {census_rows} differs from expected "
            f"{expected_census_rows}")
    if observations_stream.sha256 != manifest["outputs"]["observations"]["sha256"]:
        raise AuditError("observations SHA-256 differs from manifest")
    if census_stream.sha256 != manifest["outputs"]["census"]["sha256"]:
        raise AuditError("census SHA-256 differs from manifest")

    exact_validation_requests = (
        warmups["validation"] + 3 * query_counts["validation"])
    exact_test_requests = warmups["test"] + 3 * query_counts["test"]
    index_step_requests = (
        warmups["validation"] + 4 * query_counts["validation"] +
        warmups["test"] + 4 * query_counts["test"])
    total_expected_requests = sum(
        info["successful_requests"] for info in prepared)

    report = {
        "run_id": run_id,
        "manifest_path": manifest_path.as_posix(),
        "manifest_sha256": manifest_sha,
        "counts": {
            "steps": len(prepared),
            "exact_steps": 2,
            "index_steps": len(index_steps),
            "gallery": gallery_count,
            "validation_queries": query_counts["validation"],
            "test_queries": query_counts["test"],
            "warmups": dict(warmups),
            "observations": {
                "total": observation_total,
                "exact": observation_exact,
                "lsh": observation_lsh,
                "expected_total": expected_total_rows,
                "expected_exact": expected_exact_rows,
                "expected_lsh": expected_lsh_rows,
            },
            "census": {
                "rows": census_rows,
                "expected": expected_census_rows,
            },
            "sidecars": {
                "count": len(prepared),
                "query_rows": sidecar_query_rows,
                "bytes": sidecar_bytes_total,
            },
            "requests": {
                "exact_validation": exact_validation_requests,
                "exact_test": exact_test_requests,
                "index_step": index_step_requests,
                "total_expected": total_expected_requests,
            },
        },
        "files": {
            "observations": {
                "path": observations_rel,
                "bytes": observations_stream.bytes_read,
                "sha256": observations_stream.sha256,
            },
            "census": {
                "path": census_rel,
                "bytes": census_stream.bytes_read,
                "sha256": census_stream.sha256,
            },
            "sidecars": {
                "count": len(prepared),
                "bytes": sidecar_bytes_total,
            },
        },
        "steps": step_summaries,
        "failures": [],
        "artifact_dir_verified": artifact_dir is not None,
        "worker_executable_verified": worker_executable is not None,
    }
    if worker_sha is not None:
        report["worker_sha256"] = worker_sha
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Audit D-122 Stage 8 raw benchmark outputs")
    parser.add_argument("results_root")
    parser.add_argument("run_id")
    parser.add_argument("--artifact-dir")
    parser.add_argument("--worker-executable")
    arguments = parser.parse_args(argv)
    try:
        report = audit_run(
            Path(arguments.results_root), arguments.run_id,
            artifact_dir=arguments.artifact_dir,
            worker_executable=arguments.worker_executable)
    except AuditError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=True),
              file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())



