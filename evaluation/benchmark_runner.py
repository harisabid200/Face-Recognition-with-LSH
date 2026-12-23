"""Stage 8 Task 15 deterministic benchmark runner and raw record writer.

The runner orchestrates the approved plan through an injected worker client.
It does not implement search algorithms or calculate the final summaries.
"""

from pathlib import Path
import re

from .benchmark_plan import ExactBaseline, IndexRun, load_plan
from .benchmark_records import (CensusObservation, RawObservation, RecordError,
                                encode_census, encode_observations,
                                sha256_file, write_manifest)
from .candidate_census import collect_candidate_census
from .measurement_file import read_measurements
from .neighbour_metrics import compute_neighbour_metrics
from python.embedding_artifacts import ArtifactError, read_artifacts
from python.response_protocol import RawResult
from python.worker_client import WorkerClient


class BenchmarkRunnerError(ValueError):
    """A benchmark run cannot start or cannot continue."""


class BenchmarkRunFailure(BenchmarkRunnerError):
    """A benchmark step failed after outputs were created."""

    def __init__(self, message, manifest_path, step_order, failure):
        super().__init__(message)
        self.manifest_path = manifest_path
        self.step_order = step_order
        self.failure = failure


class _StageFailure(Exception):
    def __init__(self, stage, error):
        super().__init__(str(error))
        self.stage = stage
        self.error = error


_EXACT_STARTUP = (4, 1, 1)
_ENVIRONMENT_KEYS = ("env_id", "compiler", "target", "build_flags",
                     "source_commit", "os", "cpu", "ram_bytes")
_RUN = re.compile(r"[A-Za-z0-9_-]+\Z")
_ENV_ID = re.compile(r"[A-Za-z0-9_.-]+\Z")
_RESERVED = frozenset(("CON", "PRN", "AUX", "NUL",
                       *(f"COM{i}" for i in range(1, 10)),
                       *(f"LPT{i}" for i in range(1, 10))))
_SPLITS = ("validation", "test")


def _try(stage, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except Exception as error:
        raise _StageFailure(stage, error) from error


def _text(value, name):
    if (type(value) is not str or not value or "\n" in value or "\r" in value or
            any(ord(char) < 32 or ord(char) > 126 for char in value)):
        raise BenchmarkRunnerError(f"invalid environment field: {name}")
    return value


def _environment(value):
    if type(value) is not dict or set(value) != set(_ENVIRONMENT_KEYS):
        raise BenchmarkRunnerError("environment metadata fields differ")
    result = {}
    for key in _ENVIRONMENT_KEYS:
        if key == "ram_bytes":
            if type(value[key]) is not int or value[key] <= 0:
                raise BenchmarkRunnerError("invalid environment field: ram_bytes")
            result[key] = value[key]
        elif key == "env_id":
            if type(value[key]) is not str or not _ENV_ID.fullmatch(value[key]):
                raise BenchmarkRunnerError("invalid environment field: env_id")
            result[key] = value[key]
        else:
            result[key] = _text(value[key], key)
    return result


class _Requests:
    def __init__(self):
        self.items = []
        self.ids = set()

    def add_pair(self, request_id, mode):
        if request_id in self.ids:
            raise ValueError("duplicate session request ID")
        self.ids.add(request_id)
        self.items.append((request_id, mode))

    def add(self, result):
        self.add_pair(result.request_id, result.mode)

    def __len__(self):
        return len(self.items)


def _step_name(order, step):
    if isinstance(step, ExactBaseline):
        return f"{order:02d}-exact-{step.split}"
    return f"{order:02d}-lsh-k{step.k:03d}-l{step.l:02d}-s{step.seed}"


def _raw_signature(result):
    return (tuple(match.face_id for match in result.ranked),
            result.candidate_count, result.comparison_count)


def _require_result(result, *, mode, k, l):
    if not isinstance(result, RawResult):
        raise ValueError("worker returned a typed error frame or invalid result")
    if result.mode != mode:
        raise ValueError("worker result mode differs from request")
    if mode == "LSH" and (result.k != k or result.l != l):
        raise ValueError("worker LSH result K/L differs from index")
    if mode == "EXACT" and (result.k != 0 or result.l != 0):
        raise ValueError("worker EXACT result must report K=L=0")
    return result


def _search(client, requests, *, mode, r, embedding, k, l):
    result = _require_result(client.search(mode=mode, r=r, embedding=embedding),
                             mode=mode, k=k, l=l)
    requests.add(result)
    return result


def _run_warmups(client, requests, *, ids, vectors, r, mode, k, l,
                 progress, split):
    progress[split] = 0
    count = min(20, len(ids))
    for index in range(count):
        _search(client, requests, mode=mode, r=r, embedding=vectors[index], k=k, l=l)
        progress[split] = index + 1
    return count


def _run_timed_passes(client, requests, *, ids, vectors, r, mode, k, l):
    timed = {query_id: [] for query_id in ids}
    for _ in range(3):
        for query_id, vector in zip(ids, vectors):
            timed[query_id].append(
                _search(client, requests, mode=mode, r=r, embedding=vector, k=k, l=l)
            )
    for query_id in ids:
        signatures = {_raw_signature(result) for result in timed[query_id]}
        if len(signatures) != 1:
            raise ValueError("repeated search results differ for one query")
    return timed


def _scratch_map(measurement):
    return {query.request_id: query.scratch_capacity_bytes
            for query in measurement.queries}


def _query_scratch(scratch, request_id):
    if request_id not in scratch:
        raise ValueError("sidecar query row is missing")
    return scratch[request_id]


def _step_entry(order, step, startup, splits, warmups, expected, sidecar,
                output_root, status="completed"):
    sidecar_rel = sidecar.relative_to(output_root).as_posix()
    entry = {
        "order": order,
        "name": _step_name(order, step),
        "type": "exact" if isinstance(step, ExactBaseline) else "index",
        "status": status,
        "splits": list(splits),
        "r": step.r,
        "startup": {"k": startup[0], "l": startup[1], "seed": startup[2]},
        "warmups": dict(warmups),
        "timed_repeats": 3,
        "successful_requests": len(expected),
        "sidecar": {"path": sidecar_rel,
                    "sha256": sha256_file(sidecar) if sidecar.exists() else None},
        "index_measurement_role": ("excluded_exact_startup"
                                   if isinstance(step, ExactBaseline) else "lsh_grid"),
    }
    return entry


def _execute_exact(step, order, factory, sidecar, output_root, artifact_dir,
                   worker_executable, gallery_ids, split_vectors, exact_tops,
                   environment, run_id, context):
    split = step.split
    ids, vectors = split_vectors[split]
    startup = _EXACT_STARTUP
    requests = context["requests"]
    warmups = context["warmups"]
    rows = context["rows"]
    client = _try("startup", factory, run_dir=artifact_dir,
                  worker_executable=worker_executable,
                  k=startup[0], l=startup[1], seed=startup[2], tau=None,
                  evaluation_output=sidecar)
    closed = False
    try:
        _try("startup", client.start)
        _try("search", _run_warmups, client, requests,
             ids=ids, vectors=vectors, r=step.r, mode="EXACT",
             k=startup[0], l=startup[1], progress=warmups, split=split)
        timed = _try("search", _run_timed_passes, client, requests,
                     ids=ids, vectors=vectors, r=step.r, mode="EXACT",
                     k=startup[0], l=startup[1])
        _try("close", client.close)
        closed = True
    finally:
        if not closed:
            try:
                client.close()
            except Exception:
                pass

    measurement = _try("measurement", read_measurements, sidecar,
                       k=startup[0], l=startup[1], seed=startup[2],
                       gallery_count=len(gallery_ids),
                       expected_requests=tuple(requests.items))
    scratch = _try("measurement", _scratch_map, measurement)
    for query_id in ids:
        exact_top = tuple(match.face_id for match in timed[query_id][0].ranked)
        exact_tops[split][query_id] = exact_top
        for repeat, result in enumerate(timed[query_id], 1):
            rows.append(_try("write", RawObservation,
                run_id=run_id, request_id=result.request_id, query_id=query_id,
                split=split, mode="EXACT", k=0, l=0, distribution="not_applicable",
                seed=0, repeat=repeat, result_face_ids=exact_top,
                recall_candidate_at_5=None, recall_final_at_5=None,
                top1_neighbor_overlap=None, algorithm_ns=result.algorithm_ns,
                candidate_count=result.candidate_count,
                cosine_comparisons=result.comparison_count,
                index_build_ns=None, accounted_index_bytes=None,
                hyperplane_bytes=None, table_object_bytes=None, slot_bytes=None,
                node_bytes=None, key_bytes=None, bucket_bytes=None,
                gallery_storage_bytes=None, gallery_embedding_slot_bytes=None,
                gallery_metadata_slot_bytes=None,
                gallery_logical_face_id_chars=None,
                peak_query_scratch_bytes=_query_scratch(scratch, result.request_id),
                env_id=environment["env_id"],
            ))
    entry = _step_entry(order, step, startup, [split], warmups, requests,
                        sidecar, output_root)
    return entry


def _execute_index(step, order, factory, sidecar, output_root, artifact_dir,
                   worker_executable, gallery_ids, split_vectors, exact_tops,
                   environment, run_id, context):
    startup = (step.k, step.l, step.seed)
    requests = context["requests"]
    warmups = context["warmups"]
    rows = context["rows"]
    census_rows = context["census"]
    client = _try("startup", factory, run_dir=artifact_dir,
                  worker_executable=worker_executable,
                  k=startup[0], l=startup[1], seed=startup[2], tau=None,
                  evaluation_output=sidecar)
    split_data = {}
    gallery_set = frozenset(gallery_ids)
    closed = False
    try:
        _try("startup", client.start)
        for split in step.splits:
            ids, vectors = split_vectors[split]
            _try(
                "search", _run_warmups, client, requests, ids=ids, vectors=vectors,
                r=step.r, mode="LSH", k=startup[0], l=startup[1],
                progress=warmups, split=split)
            timed = _try("search", _run_timed_passes, client, requests,
                         ids=ids, vectors=vectors, r=step.r, mode="LSH",
                         k=startup[0], l=startup[1])
            census = {}
            for query_id, vector in zip(ids, vectors):
                value = _try("census", collect_candidate_census, client,
                             timed_result=timed[query_id][0], embedding=vector)
                _try("census", requests.add_pair, value.request_id, "LSH")
                census[query_id] = value
            metrics = {}
            for query_id in ids:
                exact_top = exact_tops[split].get(query_id)
                if exact_top is None:
                    raise _StageFailure(
                        "metrics", ValueError("exact baseline truth is missing for query"))
                census_value = census[query_id]
                first = timed[query_id][0]
                metrics[query_id] = _try(
                    "metrics", compute_neighbour_metrics,
                    exact_top=exact_top,
                    lsh_top=tuple(match.face_id for match in first.ranked),
                    lsh_candidates=census_value.face_ids,
                    reported_candidate_count=first.candidate_count,
                    gallery_face_ids=gallery_set)
            split_data[split] = (ids, timed, census, metrics)
        _try("close", client.close)
        closed = True
    finally:
        if not closed:
            try:
                client.close()
            except Exception:
                pass

    measurement = _try("measurement", read_measurements, sidecar,
                       k=startup[0], l=startup[1], seed=startup[2],
                       gallery_count=len(gallery_ids),
                       expected_requests=tuple(requests.items))
    scratch = _try("measurement", _scratch_map, measurement)
    index = measurement.index
    for split in step.splits:
        ids, timed, census, metrics = split_data[split]
        for query_id in ids:
            metric = metrics[query_id]
            for repeat, result in enumerate(timed[query_id], 1):
                rows.append(_try("write", RawObservation,
                    run_id=run_id, request_id=result.request_id,
                    query_id=query_id, split=split, mode="LSH",
                    k=step.k, l=step.l, distribution="gaussian_n0_i128",
                    seed=step.seed, repeat=repeat,
                    result_face_ids=tuple(match.face_id for match in result.ranked),
                    recall_candidate_at_5=metric.candidate_recall_at_5,
                    recall_final_at_5=metric.final_recall_at_5,
                    top1_neighbor_overlap=metric.top_1_overlap,
                    algorithm_ns=result.algorithm_ns,
                    candidate_count=result.candidate_count,
                    cosine_comparisons=result.comparison_count,
                    index_build_ns=index.build_ns,
                    accounted_index_bytes=index.index_total_bytes,
                    hyperplane_bytes=index.hyperplane_bytes,
                    table_object_bytes=index.table_object_bytes,
                    slot_bytes=index.slot_bytes, node_bytes=index.node_bytes,
                    key_bytes=index.key_bytes, bucket_bytes=index.bucket_bytes,
                    gallery_storage_bytes=index.gallery_record_slot_bytes,
                    gallery_embedding_slot_bytes=index.gallery_embedding_slot_bytes,
                    gallery_metadata_slot_bytes=index.gallery_metadata_slot_bytes,
                    gallery_logical_face_id_chars=index.gallery_logical_face_id_chars,
                    peak_query_scratch_bytes=_query_scratch(scratch, result.request_id),
                    env_id=environment["env_id"],
                ))
            census_value = census[query_id]
            census_rows.append(_try("write", CensusObservation,
                run_id=run_id, request_id=census_value.request_id,
                query_id=query_id, split=split, k=step.k, l=step.l,
                distribution="gaussian_n0_i128", seed=step.seed,
                candidate_count=census_value.candidate_count,
                cosine_comparisons=census_value.comparison_count,
                algorithm_ns=census_value.algorithm_ns,
                peak_query_scratch_bytes=_query_scratch(scratch, census_value.request_id),
                candidate_face_ids=census_value.face_ids,
            ))
    entry = _step_entry(order, step, startup, step.splits, warmups, requests,
                        sidecar, output_root)
    entry["index_measurement"] = {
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
    return entry


def _write_outputs(observations_path, census_path, observations, census):
    def rows_bytes(data, encoder):
        if not data:
            return b""
        return encoder(data).split(b"\n", 1)[1]
    try:
        observation_data = rows_bytes(observations, encode_observations)
        census_data = rows_bytes(census, encode_census)
        if observation_data:
            with observations_path.open("ab") as handle:
                handle.write(observation_data)
        if census_data:
            with census_path.open("ab") as handle:
                handle.write(census_data)
    except (OSError, RecordError) as error:
        raise _StageFailure("write", error) from error


def _output_file(path, output_root):
    return {"path": path.relative_to(output_root).as_posix(),
            "sha256": sha256_file(path) if path.exists() else None}


def _base_manifest(run_id, audit, environment, worker_executable, plan):
    index_steps = [step for step in plan if isinstance(step, IndexRun)]
    splits = list(index_steps[0].splits) if index_steps else list(_SPLITS)
    counts = {}
    for split in ("gallery", "validation", "test"):
        block = audit["splits"][split]
        counts[split] = {"selected": block["selected"],
                         "accepted": block["accepted"],
                         "rejected": block["rejected"]}
    return {
        "format": "SFRBENCHMARK",
        "version": 1,
        "run_id": run_id,
        "status": "completed",
        "dataset": {
            "source": "kaggle:jessicali9530/celeba-dataset",
            "resource_version": "29561/37705",
            "slice_sha256": dict(audit["slice"]),
            "counts": counts,
            "identity_labels": "unavailable",
        },
        "model": {
            "dlib_version": audit["model"]["dlib_version"],
            "landmark_sha256": audit["model"]["landmark_sha256"],
            "recognition_sha256": audit["model"]["recognition_sha256"],
            "dimension": 128,
        },
        "benchmark": {
            "k_values": sorted({step.k for step in index_steps}),
            "l_values": sorted({step.l for step in index_steps}),
            "seeds": sorted({step.seed for step in index_steps}),
            "r": index_steps[0].r if index_steps else 5,
            "splits": splits,
            "distribution": "gaussian_n0_i128",
            "warmup_policy": "min(20,accepted_query_count) untimed queries per split/mode/configuration",
            "repeats": 3,
            "timing_boundary": "D-043 steady_clock algorithm_ns inside search_lsh/search_exact",
            "accounted_storage": ("D-044/D-120 owned capacity bytes; allocator overhead, "
                                  "opaque std::string allocations, process/OS memory and "
                                  "transient reallocations excluded"),
            "candidate_census": ("D-118 one untimed LSH request per accepted query at "
                                 "r=reported_candidate_count; excluded from timed samples"),
            "exact_baseline_startup": {"k": _EXACT_STARTUP[0],
                                       "l": _EXACT_STARTUP[1],
                                       "seed": _EXACT_STARTUP[2],
                                       "decision": "D-121",
                                       "excluded_from_lsh_index_measurements": True},
            "tau": "not_supplied",
            "predicted_group_assessment": "blocked_without_explicit_tau",
        },
        "environment": dict(environment),
        "worker": {"executable_name": Path(worker_executable).name,
                   "sha256": sha256_file(Path(worker_executable))},
        "steps": [],
        "failures": [],
        "outputs": {},
    }


def _failure_record(order, step, stage, error):
    code = getattr(error, "code", None)
    if code is None:
        code = type(error).__name__
    return {
        "step_order": order,
        "step": _step_name(order, step),
        "stage": stage,
        "error_code": str(code),
        "message": str(error),
    }


def run_benchmark(*, run_id, artifact_dir, worker_executable, output_root,
                  environment, client_factory=None):
    """Run the approved 62-step plan and write raw records plus one manifest."""
    if (type(run_id) is not str or not _RUN.fullmatch(run_id) or
            run_id.upper() in _RESERVED):
        raise BenchmarkRunnerError("invalid benchmark run_id")
    checked_environment = _environment(environment)
    factory = client_factory or WorkerClient
    if not callable(factory):
        raise BenchmarkRunnerError("invalid client factory")
    artifact_dir = Path(artifact_dir).absolute()
    worker_executable = Path(worker_executable).absolute()
    output_root = Path(output_root).absolute()
    try:
        audit, parsed = read_artifacts(artifact_dir)
    except ArtifactError as error:
        raise BenchmarkRunnerError("invalid frozen artifact bundle") from error
    if not worker_executable.is_file():
        raise BenchmarkRunnerError("worker executable is missing")
    plan = load_plan()

    manifest_dir = output_root / "manifests"
    raw_run = output_root / "raw" / run_id
    sidecar_dir = raw_run / "sidecars"
    manifest_path = manifest_dir / (run_id + ".json")
    if output_root.exists() and not output_root.is_dir():
        raise BenchmarkRunnerError("output root must be a directory")
    if manifest_path.exists() or raw_run.exists():
        raise BenchmarkRunnerError("benchmark run output already exists")
    try:
        manifest_dir.mkdir(parents=True, exist_ok=True)
        raw_run.mkdir(parents=True, exist_ok=False)
        sidecar_dir.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        raise BenchmarkRunnerError("cannot prepare benchmark output directory") from error
    observations_path = raw_run / "observations.csv"
    census_path = raw_run / "census.csv"
    observations_path.write_bytes(encode_observations(()))
    census_path.write_bytes(encode_census(()))

    manifest = _base_manifest(run_id, audit, checked_environment,
                              worker_executable, plan)
    gallery_ids = parsed["gallery"][0]
    split_vectors = {split: parsed[split] for split in _SPLITS}
    exact_tops = {split: {} for split in _SPLITS}
    steps = []

    for order, step in enumerate(plan):
        sidecar = sidecar_dir / (_step_name(order, step) + ".measure")
        startup = (_EXACT_STARTUP if isinstance(step, ExactBaseline)
                   else (step.k, step.l, step.seed))
        context = {"requests": _Requests(), "warmups": {},
                   "rows": [], "census": []}
        try:
            if isinstance(step, ExactBaseline):
                entry = _execute_exact(
                    step, order, factory, sidecar, output_root, artifact_dir,
                    worker_executable, gallery_ids, split_vectors, exact_tops,
                    checked_environment, run_id, context)
            else:
                entry = _execute_index(
                    step, order, factory, sidecar, output_root, artifact_dir,
                    worker_executable, gallery_ids, split_vectors, exact_tops,
                    checked_environment, run_id, context)
            _write_outputs(observations_path, census_path,
                           context["rows"], context["census"])
            steps.append(entry)
        except Exception as caught:
            failure = (caught if isinstance(caught, _StageFailure)
                       else _StageFailure("step", caught))
            if failure.stage != "write":
                try:
                    _write_outputs(observations_path, census_path,
                                   context["rows"], context["census"])
                except _StageFailure:
                    pass
            failures = [_failure_record(order, step, failure.stage, failure.error)]
            failed_entry = _step_entry(
                order, step, startup,
                [step.split] if isinstance(step, ExactBaseline) else step.splits,
                context["warmups"], context["requests"], sidecar, output_root,
                status="failed")
            steps.append(failed_entry)
            manifest["steps"] = steps
            manifest["failures"] = failures
            manifest["status"] = "failed"
            manifest["outputs"] = {
                "observations": _output_file(observations_path, output_root),
                "census": _output_file(census_path, output_root),
            }
            try:
                write_manifest(manifest_path, manifest)
            except RecordError as error:
                raise BenchmarkRunnerError(
                    "benchmark failed and manifest could not be written") from error
            raise BenchmarkRunFailure(
                "benchmark run failed", manifest_path, order, failures[0]) from failure.error

    manifest["steps"] = steps
    manifest["outputs"] = {
        "observations": _output_file(observations_path, output_root),
        "census": _output_file(census_path, output_root),
    }
    try:
        write_manifest(manifest_path, manifest)
    except RecordError as error:
        raise BenchmarkRunnerError("cannot write completed benchmark manifest") from error
    return manifest_path
