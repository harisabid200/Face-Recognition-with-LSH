"""Deterministic Stage 8 summary tables from D-122 raw benchmark records."""

from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import math
import sys

from .benchmark_plan import load_plan
from .benchmark_records import (RecordError, iter_census, read_manifest,
                                read_observations, sha256_file)
from .timing_aggregation import (QueryTimes, TimingError, split_speedup,
                                 summarize_times)
from .validation_frontier import (FrontierError, SeedValidation,
                                  validation_frontier)

_SPLITS = ("validation", "test")
_STORAGE_FIELDS = (
    "accounted_index_bytes", "hyperplane_bytes", "table_object_bytes",
    "slot_bytes", "node_bytes", "key_bytes", "bucket_bytes",
    "gallery_storage_bytes", "gallery_embedding_slot_bytes",
    "gallery_metadata_slot_bytes", "gallery_logical_face_id_chars")
_PERSON_COLUMNS = ("top1_person_correct_if_verified",
                   "top1_person_accuracy_status")
SEED_COLUMNS = (
    "split", "k", "l", "seed", "query_count", "candidate_recall_at_5",
    "final_recall_at_5", "top1_neighbor_overlap", "mean_candidate_count",
    "mean_cosine_comparisons", "median_algorithm_ns", "p95_algorithm_ns",
    "exact_median_algorithm_ns", "speedup_vs_exact", "index_build_ns",
    *_STORAGE_FIELDS, "peak_query_scratch_bytes", *_PERSON_COLUMNS)
SETTING_COLUMNS = (
    "split", "k", "l", "seed_count", "candidate_recall_at_5",
    "final_recall_at_5", "top1_neighbor_overlap", "seed_final_recall_min",
    "seed_final_recall_max", "mean_candidate_count",
    "mean_cosine_comparisons", "median_algorithm_ns", "p95_algorithm_ns",
    "exact_median_algorithm_ns", "speedup_vs_exact", "index_build_ns",
    *_STORAGE_FIELDS, "peak_query_scratch_bytes", *_PERSON_COLUMNS)
EXACT_COLUMNS = (
    "split", "query_count", "candidate_count", "cosine_comparisons",
    "median_algorithm_ns", "p95_algorithm_ns", "peak_query_scratch_bytes")
FRONTIER_COLUMNS = (
    "k", "l", "mean_final_recall_at_5", "mean_candidate_recall_at_5",
    "mean_top1_neighbor_overlap", "median_algorithm_ns",
    "seed_1_final_recall_at_5", "seed_2_final_recall_at_5",
    "seed_3_final_recall_at_5", "seed_1_median_algorithm_ns",
    "seed_2_median_algorithm_ns", "seed_3_median_algorithm_ns", "on_frontier")
_SUMMARY_FILES = ("settings_by_seed.csv", "settings.csv",
                  "exact_baselines.csv", "validation_frontier.csv",
                  "summary.json")
_INDEX_RAW_FIELDS = (
    "index_build_ns", "accounted_index_bytes", "hyperplane_bytes",
    "table_object_bytes", "slot_bytes", "node_bytes", "key_bytes",
    "bucket_bytes", "gallery_storage_bytes", "gallery_embedding_slot_bytes",
    "gallery_metadata_slot_bytes", "gallery_logical_face_id_chars")
_INDEX_MANIFEST_FIELDS = (
    "build_ns", "index_total_bytes", "hyperplane_bytes",
    "table_object_bytes", "slot_bytes", "node_bytes", "key_bytes",
    "bucket_bytes", "gallery_record_slot_bytes",
    "gallery_embedding_slot_bytes", "gallery_metadata_slot_bytes",
    "gallery_logical_face_id_chars")


class SummaryError(ValueError):
    """The D-122 raw run cannot support a trustworthy Stage 8 summary."""


@dataclass(frozen=True)
class ResultBundle:
    run_id: str
    manifest: dict
    exact: tuple
    seeds: tuple
    settings: tuple
    frontier: tuple
    blocked: dict
    definitions: dict
    inputs: dict


def _fail(message): raise SummaryError(message)


def _mean(values):
    values = tuple(values)
    if not values:
        _fail("cannot average an empty field")
    return math.fsum(values) / len(values)


def _median_three(values):
    if len(values) != 3:
        _fail("expected exactly three seed values")
    return sorted(values)[1]


def _speedup(exact_median, lsh_median):
    return None if lsh_median == 0 else exact_median / lsh_median


def _read_manifest(path, run_id):
    if type(run_id) is not str or not run_id:
        _fail("invalid benchmark run_id")
    try:
        manifest = read_manifest(path)
    except RecordError as error:
        raise SummaryError(f"invalid manifest: {error}") from error
    if manifest["run_id"] != run_id:
        _fail("manifest run_id differs from requested run_id")
    if manifest["status"] != "completed":
        _fail("manifest status is not completed")
    if manifest["failures"]:
        _fail("manifest contains failures")
    return manifest


def _read_outputs(root, run_id, manifest):
    outputs = manifest["outputs"]
    for key, name in (("observations", "observations.csv"),
                      ("census", "census.csv")):
        expected = f"raw/{run_id}/{name}"
        entry = outputs[key]
        if entry["path"] != expected:
            _fail(f"manifest {key} path differs from D-122 layout")
        if type(entry["sha256"]) is not str:
            _fail(f"manifest {key} SHA-256 is missing")
    try:
        observation_path = root / outputs["observations"]["path"]
        if sha256_file(observation_path) != outputs["observations"]["sha256"]:
            _fail("observations SHA-256 differs from manifest")
        observations = read_observations(observation_path)
    except RecordError as error:
        raise SummaryError(f"invalid raw observations: {error}") from error
    return (observations, root / outputs["census"]["path"],
            outputs["census"]["sha256"])


def _manifest_steps(manifest, gallery_count):
    plan = load_plan()
    entries = manifest["steps"]
    if len(entries) != len(plan):
        _fail("manifest step count differs from approved plan")
    exact_count, index_measurements = 0, {}
    for order, (step, entry) in enumerate(zip(plan, entries)):
        if entry["order"] != order or entry["status"] != "completed":
            _fail("manifest step order or status is invalid")
        if hasattr(step, "split"):
            if entry["type"] != "exact" or entry["splits"] != [step.split]:
                _fail("manifest exact baseline step differs from plan")
            exact_count += 1
            continue
        startup = entry["startup"]
        if entry["type"] != "index" or entry["splits"] != list(step.splits):
            _fail("manifest index step differs from plan")
        if (startup["k"], startup["l"], startup["seed"]) != (
                step.k, step.l, step.seed):
            _fail("manifest index startup differs from plan")
        index = entry.get("index_measurement")
        if not isinstance(index, dict):
            _fail(f"step {entry['name']} is missing index_measurement")
        components = sum((index["hyperplane_bytes"], index["table_object_bytes"],
                          index["slot_bytes"], index["node_bytes"],
                          index["key_bytes"], index["bucket_bytes"]))
        if index["index_total_bytes"] != components:
            _fail("step index capacity columns do not reconcile")
        if index["gallery_record_slot_bytes"] != (
                index["gallery_embedding_slot_bytes"] +
                index["gallery_metadata_slot_bytes"]):
            _fail("step gallery capacity columns do not reconcile")
        if index["gallery_logical_face_id_chars"] != 64 * gallery_count:
            _fail("step logical Face ID characters differ")
        key = (step.k, step.l, step.seed)
        if key in index_measurements:
            _fail("manifest repeats an index configuration")
        index_measurements[key] = index
    if exact_count != 2 or len(index_measurements) != 60:
        _fail("manifest must contain two exact baselines and 60 index runs")
    return plan, index_measurements


def _index_values(row):
    return tuple(getattr(row, name) for name in _INDEX_RAW_FIELDS)


def _manifest_index_values(index):
    return tuple(index[name] for name in _INDEX_MANIFEST_FIELDS)


def _lsh_signature(row):
    return (row.result_face_ids, row.candidate_count,
            row.cosine_comparisons, row.recall_candidate_at_5,
            row.recall_final_at_5, row.top1_neighbor_overlap)


def _group_rows(observations, census_path, census_sha, *, run_id, env_id,
                gallery_count, query_counts, configs):
    total_queries = sum(query_counts.values())
    if len(observations) != 3 * total_queries * (1 + len(configs)):
        _fail("observation row count differs from manifest-derived count")
    exact_by_split = {split: {} for split in _SPLITS}
    lsh_by, config_set, observed_ids = {}, set(configs), set()
    for row in observations:
        if row.run_id != run_id or row.env_id != env_id:
            _fail("observation run_id or env_id differs from manifest")
        if row.mode == "EXACT":
            if row.candidate_count != gallery_count:
                _fail("exact baseline candidate count differs from gallery")
            repeats = exact_by_split[row.split].setdefault(row.query_id, {})
        else:
            key = (row.k, row.l, row.seed)
            if key not in config_set:
                _fail("observation reports an unapproved LSH configuration")
            repeats = lsh_by.setdefault((*key, row.split), {}).setdefault(row.query_id, {})
        if row.repeat in repeats:
            _fail("duplicate observation repeat row")
        repeats[row.repeat] = row
        observed_ids.update(row.result_face_ids)
    exact_top = {}
    for split in _SPLITS:
        rows_by_query = exact_by_split[split]
        if len(rows_by_query) != query_counts[split]:
            _fail(f"{split} exact baseline query count differs from manifest")
        exact_top[split] = {}
        for query_id, repeats in rows_by_query.items():
            if set(repeats) != {1, 2, 3}:
                _fail("exact query does not have repeats 1..3")
            first = repeats[1]
            if any(_lsh_signature(repeats[r])[:3] != _lsh_signature(first)[:3]
                   for r in (2, 3)):
                _fail("exact repeated results differ")
            exact_top[split][query_id] = first.result_face_ids
    expected_keys = {(k, l, seed, split) for k, l, seed in configs for split in _SPLITS}
    if set(lsh_by) != expected_keys:
        _fail("LSH observation groups differ from approved configurations")

    expected_census = len(configs) * total_queries
    census_count = 0
    census_hits = {}
    try:
        census_rows = iter_census(census_path, expected_sha256=census_sha)
        for row in census_rows:
            if row.run_id != run_id:
                _fail("census run_id differs from manifest")
            key = (row.k, row.l, row.seed)
            if key not in config_set:
                _fail("census reports an unapproved LSH configuration")
            group_key = (*key, row.split)
            group = lsh_by.get(group_key)
            if group is None or row.query_id not in group:
                _fail("census query set differs from timed LSH query set")
            repeats = group[row.query_id]
            first = repeats.get(1)
            if first is None:
                _fail("LSH query is missing repeat 1")
            if row.query_id not in exact_top[row.split]:
                _fail("census query is missing exact baseline truth")
            census_key = (*group_key, row.query_id)
            if census_key in census_hits:
                _fail("duplicate census row")
            census_count += 1
            if census_count > expected_census:
                _fail("census row count differs from manifest-derived count")
            if (row.candidate_count != first.candidate_count or
                    row.cosine_comparisons != first.cosine_comparisons):
                _fail("census work counts differ from timed LSH row")
            if row.candidate_count > gallery_count:
                _fail("census candidate count exceeds gallery size")
            if tuple(row.candidate_face_ids[:len(first.result_face_ids)]) != \
                    first.result_face_ids:
                _fail("LSH Top-5 is not the census prefix")
            exact_ids = exact_top[row.split][row.query_id]
            exact_set = set(exact_ids)
            candidate_set = set(row.candidate_face_ids)
            lsh_top = first.result_face_ids
            candidate_hits = len(exact_set & candidate_set)
            final_hits = len(exact_set & set(lsh_top))
            top1_overlap = int(bool(lsh_top) and lsh_top[0] == exact_ids[0])
            census_hits[census_key] = (candidate_hits, final_hits, top1_overlap)
            observed_ids.update(row.candidate_face_ids)
    except RecordError as error:
        raise SummaryError(f"invalid census record: {error}") from error
    if census_count != expected_census:
        _fail("census row count differs from manifest-derived count")
    if not observed_ids or len(observed_ids) > gallery_count:
        _fail("observed Face IDs are inconsistent with manifest gallery count")
    if len(observed_ids) < min(5, gallery_count):
        _fail("observed Face IDs cannot cover the Top-5 denominator")
    return exact_by_split, lsh_by, census_hits, exact_top, frozenset(observed_ids)


def _validate_lsh_and_metrics(lsh_by, census_hits, exact_top, exact_by_split,
                              index_measurements, gallery_set, *,
                              gallery_count, query_counts, configs):
    denominator = min(5, len(gallery_set))
    timing_by, computed = {}, {}
    for k, l, seed in configs:
        expected_index = _manifest_index_values(index_measurements[(k, l, seed)])
        for split in _SPLITS:
            key = (k, l, seed, split)
            group = lsh_by[key]
            if len(group) != query_counts[split]:
                _fail("LSH query count differs from manifest")
            if set(group) != set(exact_by_split[split]):
                _fail("LSH query set differs from exact baseline query set")
            timing_inputs = []
            for query_id in tuple(sorted(group)):
                repeats = group[query_id]
                if set(repeats) != {1, 2, 3}:
                    _fail("LSH query does not have repeats 1..3")
                first = repeats[1]
                for repeat in (2, 3):
                    if _lsh_signature(repeats[repeat]) != _lsh_signature(first):
                        _fail("LSH repeated results or stored metrics differ")
                if first.candidate_count > gallery_count:
                    _fail("LSH candidate count exceeds gallery size")
                for repeat in (1, 2, 3):
                    if _index_values(repeats[repeat]) != expected_index:
                        _fail("LSH index storage differs from manifest")
                census_key = (*key, query_id)
                if census_key not in census_hits:
                    _fail("census query set differs from timed LSH query set")
                candidate_hits, final_hits, top1_overlap = census_hits[census_key]
                candidate_recall = candidate_hits / denominator
                final_recall = final_hits / denominator
                if (first.recall_candidate_at_5 != candidate_recall or
                        first.recall_final_at_5 != final_recall or
                        first.top1_neighbor_overlap != top1_overlap):
                    _fail("stored neighbour metrics differ from recomputation")
                computed[census_key] = (
                    candidate_recall, final_recall, top1_overlap)
                timing_inputs.append(QueryTimes(
                    query_id, tuple(repeats[r].algorithm_ns for r in (1, 2, 3))))
            try:
                timing_by[key] = summarize_times(tuple(timing_inputs))
            except TimingError as error:
                raise SummaryError(f"invalid LSH timing: {error}") from error
    return timing_by, computed


def _blocked_fields():
    return {
        "person_accuracy": {
            "status": "blocked", "reason": "verified identity labels unavailable",
            "top1_person_correct_if_verified": None, "value": None},
        "unknown_person_validation": {
            "status": "blocked", "reason": "verified identity labels unavailable",
            "threshold": None, "false_identifications": None, "rejections": None},
        "grouping": {
            "status": "blocked_without_explicit_tau", "decision": "D-119",
            "reason": "explicit grouping threshold tau not supplied and "
                      "verified identity labels unavailable",
            "tau": None, "component_count": None, "singleton_count": None,
            "largest_component": None, "size_distribution": None,
            "pairwise_tp": None, "pairwise_fp": None, "pairwise_fn": None,
            "pairwise_precision": None, "pairwise_recall": None,
            "pairwise_f1": None, "mixed_identity_component_count": None}}


def _exact_rows(exact_by_split, exact_timing, gallery_count):
    rows = []
    for split in _SPLITS:
        query_ids = tuple(sorted(exact_by_split[split]))
        try:
            summary = summarize_times(tuple(QueryTimes(
                query_id, tuple(exact_by_split[split][query_id][repeat]
                                .algorithm_ns for repeat in (1, 2, 3)))
                for query_id in query_ids))
        except TimingError as error:
            raise SummaryError(f"invalid exact timing: {error}") from error
        exact_timing[split] = summary
        peak = max(row.peak_query_scratch_bytes
                   for repeats in exact_by_split[split].values()
                   for row in repeats.values())
        rows.append({"split": split, "query_count": len(query_ids),
                     "candidate_count": gallery_count,
                     "cosine_comparisons": gallery_count,
                     "median_algorithm_ns": summary.median_ns,
                     "p95_algorithm_ns": summary.p95_ns,
                     "peak_query_scratch_bytes": peak})
    return rows


def _seed_row(k, l, seed, split, group, values, timing, exact_median, index):
    first_rows = [group[q][1] for q in sorted(group)]
    try:
        speedup = split_speedup(exact_median, timing)
    except TimingError as error:
        raise SummaryError(f"invalid speedup pairing: {error}") from error
    row = {
        "split": split, "k": k, "l": l, "seed": seed,
        "query_count": len(first_rows),
        "candidate_recall_at_5": _mean(v[0] for v in values),
        "final_recall_at_5": _mean(v[1] for v in values),
        "top1_neighbor_overlap": _mean(v[2] for v in values),
        "mean_candidate_count": _mean(r.candidate_count for r in first_rows),
        "mean_cosine_comparisons": _mean(
            r.cosine_comparisons for r in first_rows),
        "median_algorithm_ns": timing.median_ns, "p95_algorithm_ns": timing.p95_ns,
        "exact_median_algorithm_ns": exact_median.median_ns,
        "speedup_vs_exact": speedup, "index_build_ns": index["build_ns"],
        "accounted_index_bytes": index["index_total_bytes"],
        "hyperplane_bytes": index["hyperplane_bytes"],
        "table_object_bytes": index["table_object_bytes"],
        "slot_bytes": index["slot_bytes"], "node_bytes": index["node_bytes"],
        "key_bytes": index["key_bytes"], "bucket_bytes": index["bucket_bytes"],
        "gallery_storage_bytes": index["gallery_record_slot_bytes"],
        "gallery_embedding_slot_bytes": index["gallery_embedding_slot_bytes"],
        "gallery_metadata_slot_bytes": index["gallery_metadata_slot_bytes"],
        "gallery_logical_face_id_chars": index["gallery_logical_face_id_chars"],
        "peak_query_scratch_bytes": max(
            r.peak_query_scratch_bytes for repeats in group.values()
            for r in repeats.values()),
        "top1_person_correct_if_verified": None,
        "top1_person_accuracy_status": "blocked"}
    return row


def _setting_row(k, l, split, rows, exact_median):
    median_ns = _median_three([r["median_algorithm_ns"] for r in rows])
    result = {
        "split": split, "k": k, "l": l, "seed_count": 3,
        "candidate_recall_at_5": _mean(
            r["candidate_recall_at_5"] for r in rows),
        "final_recall_at_5": _mean(r["final_recall_at_5"] for r in rows),
        "top1_neighbor_overlap": _mean(
            r["top1_neighbor_overlap"] for r in rows),
        "seed_final_recall_min": min(r["final_recall_at_5"] for r in rows),
        "seed_final_recall_max": max(r["final_recall_at_5"] for r in rows),
        "mean_candidate_count": _mean(r["mean_candidate_count"] for r in rows),
        "mean_cosine_comparisons": _mean(
            r["mean_cosine_comparisons"] for r in rows),
        "median_algorithm_ns": median_ns,
        "p95_algorithm_ns": _median_three(
            [r["p95_algorithm_ns"] for r in rows]),
        "exact_median_algorithm_ns": exact_median,
        "speedup_vs_exact": _speedup(exact_median, median_ns),
        "index_build_ns": _median_three([r["index_build_ns"] for r in rows]),
        "peak_query_scratch_bytes": max(
            r["peak_query_scratch_bytes"] for r in rows),
        "top1_person_correct_if_verified": None,
        "top1_person_accuracy_status": "blocked"}
    for field in _STORAGE_FIELDS:
        result[field] = _median_three([r[field] for r in rows])
    return result


def _frontier_rows(frontier_settings, seed_lookup):
    rows = []
    for setting in frontier_settings:
        lookup = [seed_lookup[("validation", setting.k, setting.l, seed)]
                  for seed in (1, 2, 3)]
        seeds = setting.seeds
        row = {
            "k": setting.k, "l": setting.l,
            "mean_final_recall_at_5": setting.mean_final_recall_at_5,
            "mean_candidate_recall_at_5": _mean(
                r["candidate_recall_at_5"] for r in lookup),
            "mean_top1_neighbor_overlap": _mean(
                r["top1_neighbor_overlap"] for r in lookup),
            "median_algorithm_ns": setting.median_algorithm_ns,
            "on_frontier": setting.on_frontier}
        for index in (1, 2, 3):
            row[f"seed_{index}_final_recall_at_5"] = \
                seeds[index - 1].mean_final_recall_at_5
            row[f"seed_{index}_median_algorithm_ns"] = \
                seeds[index - 1].median_algorithm_ns
        rows.append(row)
    return rows


def _definitions():
    return {
        "candidate_recall_at_5":
            "D-042: |exact Top-5 intersect LSH candidate census| / min(5,n)",
        "final_recall_at_5": "D-042: |exact Top-5 intersect LSH Top-5| / min(5,n)",
        "top1_neighbor_overlap":
            "D-042: 1 when LSH and exact first-ranked Face IDs match, else "
            "0; never person accuracy",
        "timing": "D-043: per-query median of three C++ algorithm_ns samples, "
                  "split median and one-based nearest-rank ceil(0.95*q) p95",
        "speedup_vs_exact": "D-044: exact split median / LSH split median; "
                            "null when LSH median is zero",
        "accounted_storage":
            "D-044/D-120 owned capacity bytes; allocator overhead, opaque "
            "std::string allocations, process/OS memory and transient "
            "reallocations excluded",
        "validation_frontier":
            "D-045: three-seed mean validation Final Neighbour Recall@5 vs "
            "median of seed validation medians; test rows excluded",
        "person_accuracy": "blocked: verified identity labels unavailable; "
                           "top1_person_correct_if_verified remains blank",
        "grouping": "blocked: D-119 defers explicit tau; predicted groups and "
                    "identity metrics are not computed"}


def build_result_bundle(results_root, run_id):
    """Validate one completed D-122 run and derive all Stage 8 summaries."""
    if type(run_id) is not str or not run_id:
        _fail("invalid benchmark run_id")
    root = Path(results_root)
    manifest_path = root / "manifests" / (run_id + ".json")
    manifest = _read_manifest(manifest_path, run_id)
    try:
        manifest_sha = sha256_file(manifest_path)
    except RecordError as error:
        raise SummaryError(f"cannot hash manifest: {error}") from error
    counts = manifest["dataset"]["counts"]
    gallery_count = counts["gallery"]["accepted"]
    query_counts = {split: counts[split]["accepted"] for split in _SPLITS}
    if gallery_count <= 0 or any(v <= 0 for v in query_counts.values()):
        _fail("manifest accepted gallery/query counts must be positive")
    observations, census_path, census_sha = _read_outputs(root, run_id, manifest)
    plan, index_measurements = _manifest_steps(manifest, gallery_count)
    configs = tuple((step.k, step.l, step.seed)
                    for step in plan if not hasattr(step, "split"))
    (exact_by_split, lsh_by, census_hits, exact_top, gallery_set) = _group_rows(
        observations, census_path, census_sha, run_id=run_id,
        env_id=manifest["environment"]["env_id"], gallery_count=gallery_count,
        query_counts=query_counts, configs=configs)
    exact_timing = {}
    exact_rows = _exact_rows(exact_by_split, exact_timing, gallery_count)
    timing_by, computed = _validate_lsh_and_metrics(
        lsh_by, census_hits, exact_top, exact_by_split, index_measurements,
        gallery_set, gallery_count=gallery_count, query_counts=query_counts,
        configs=configs)
    seed_rows = []
    for k, l, seed in configs:
        for split in _SPLITS:
            key = (k, l, seed, split)
            values = [computed[(*key, q)] for q in sorted(lsh_by[key])]
            seed_rows.append(_seed_row(
                k, l, seed, split, lsh_by[key], values, timing_by[key],
                exact_timing[split], index_measurements[(k, l, seed)]))
    seed_lookup = {(r["split"], r["k"], r["l"], r["seed"]): r
                   for r in seed_rows}
    setting_rows = [
        _setting_row(k, l, split, [seed_lookup[(split, k, l, seed)]
                                   for seed in (1, 2, 3)],
                     exact_timing[split].median_ns)
        for k, l in dict.fromkeys((k, l) for k, l, _ in configs)
        for split in _SPLITS]
    validation_seeds = tuple(SeedValidation(
        split="validation", k=r["k"], l=r["l"], seed=r["seed"],
        mean_final_recall_at_5=r["final_recall_at_5"],
        median_algorithm_ns=r["median_algorithm_ns"])
        for r in seed_rows if r["split"] == "validation")
    if len(validation_seeds) != 60:
        _fail("exactly 60 validation seed rows are required for the frontier")
    try:
        frontier_settings = validation_frontier(validation_seeds)
    except FrontierError as error:
        raise SummaryError(f"invalid validation frontier: {error}") from error
    frontier_rows = _frontier_rows(frontier_settings, seed_lookup)
    blocked = _blocked_fields()
    blocked["grouping"]["status"] = manifest["benchmark"][
        "predicted_group_assessment"]
    inputs = {
        "run_id": run_id,
        "manifest": {"path": f"manifests/{run_id}.json", "sha256": manifest_sha},
        "observations": {"path": manifest["outputs"]["observations"]["path"],
                         "sha256": manifest["outputs"]["observations"]["sha256"]},
        "census": {"path": manifest["outputs"]["census"]["path"],
                   "sha256": manifest["outputs"]["census"]["sha256"]},
        "counts": {"gallery": gallery_count,
                   "validation_queries": query_counts["validation"],
                   "test_queries": query_counts["test"],
                   "index_configurations": len(configs),
                   "observations": len(observations),
                   "census_rows": len(census_hits)}}
    return ResultBundle(
        run_id=run_id, manifest=manifest, exact=tuple(exact_rows),
        seeds=tuple(seed_rows), settings=tuple(setting_rows),
        frontier=tuple(frontier_rows), blocked=blocked,
        definitions=_definitions(), inputs=inputs)


def _csv_token(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            _fail("CSV value must be finite")
        return repr(value)
    if isinstance(value, str):
        if not value.isascii() or any(char in value for char in ",\n\r"):
            _fail("CSV string contains unsafe characters")
        return value
    _fail("unsupported CSV value type")


def _csv_bytes(columns, rows):
    lines = [",".join(columns)]
    for row in rows:
        if set(row) != set(columns):
            _fail("summary row fields differ from CSV header")
        lines.append(",".join(_csv_token(row[column]) for column in columns))
    data = ("\n".join(lines) + "\n").encode("ascii")
    if b"\r" in data:
        _fail("CSV output must use LF")
    return data


def _json_bytes(payload):
    try:
        text = json.dumps(payload, ensure_ascii=True, sort_keys=True,
                          allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError) as error:
        raise SummaryError("cannot encode summary JSON") from error
    return (text + "\n").encode("ascii")


def write_summary_tables(bundle, output_dir):
    """Write the deterministic summary tables and JSON; never overwrite."""
    payload = {
        "run_id": bundle.run_id, "manifest": bundle.manifest,
        "exact": list(bundle.exact), "seeds": list(bundle.seeds),
        "settings": list(bundle.settings), "frontier": list(bundle.frontier),
        "blocked": bundle.blocked, "definitions": bundle.definitions,
        "inputs": bundle.inputs}
    data = {
        "settings_by_seed.csv": _csv_bytes(SEED_COLUMNS, bundle.seeds),
        "settings.csv": _csv_bytes(SETTING_COLUMNS, bundle.settings),
        "exact_baselines.csv": _csv_bytes(EXACT_COLUMNS, bundle.exact),
        "validation_frontier.csv": _csv_bytes(FRONTIER_COLUMNS, bundle.frontier),
        "summary.json": _json_bytes(payload)}
    directory = Path(output_dir)
    try:
        if directory.exists() and not directory.is_dir():
            _fail("summary output_dir is not a directory")
        if directory.exists():
            for name in _SUMMARY_FILES:
                if (directory / name).exists():
                    _fail(f"refusing to overwrite existing summary file: {name}")
        else:
            directory.mkdir(parents=True)
        paths = []
        for name in _SUMMARY_FILES:
            path = directory / name
            with path.open("xb") as handle:
                handle.write(data[name])
            paths.append(path)
    except OSError as error:
        raise SummaryError("cannot write summary output") from error
    return tuple(paths)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build deterministic Stage 8 summary tables from a "
                    "completed D-122 benchmark run")
    parser.add_argument("results_root")
    parser.add_argument("run_id")
    parser.add_argument("output_dir")
    arguments = parser.parse_args(argv)
    try:
        bundle = build_result_bundle(Path(arguments.results_root),
                                     arguments.run_id)
        paths = write_summary_tables(bundle, Path(arguments.output_dir))
    except SummaryError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"run_id": bundle.run_id,
                      "files": [path.as_posix() for path in paths]},
                     ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
