"""Reproducible user-approved six-row evaluation; uses the existing C++ worker."""

import argparse
import csv
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
from xml.sax.saxutils import escape

from python.embedding_artifacts import read_artifacts
from python.response_protocol import RawResult
from python.worker_client import WorkerClient
from .candidate_census import collect_candidate_census
from .measurement_file import read_measurements
from .neighbour_metrics import compute_neighbour_metrics
from .timing_aggregation import QueryTimes, summarize_times, split_speedup

CONFIGS = ((4, 1), (8, 4), (16, 16))
SPLITS = ("validation", "test")
POLICY = {"configs": [[k, l] for k, l in CONFIGS], "seed": 1,
          "queries_per_split": 100, "warmups": 20, "repeats": 3, "r": 5,
          "selection": "first accepted queries in frozen manifest order"}


class ReducedError(ValueError):
    """Reduced evidence is incomplete or inconsistent."""


def _json(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _command(*args):
    return subprocess.check_output(args, text=True).strip()


def _signature(result):
    return {key: value for key, value in result.items()
            if key not in ("request_id", "algorithm_ns")}


def run(output_dir, artifact_dir, worker_executable, *, client_factory=WorkerClient):
    """Write all raw observations and sidecars; fail without retry or overwrite."""
    output = Path(output_dir).absolute()
    artifacts = Path(artifact_dir).absolute()
    worker = Path(worker_executable).absolute()
    audit, parsed = read_artifacts(artifacts)
    if any(len(parsed[split][0]) < 100 for split in SPLITS):
        raise ReducedError("100 accepted queries per split are required")
    output.mkdir(parents=True, exist_ok=False)
    (output / "sidecars").mkdir()
    manifest = {"format": "SFRREDUCED", "version": 1, "status": "running",
                "policy": POLICY, "artifact_dir": str(artifacts), "artifact_files": audit["files"],
                "gallery_face_ids": list(parsed["gallery"][0]),
                "query_face_ids": {s: list(parsed[s][0][:100]) for s in SPLITS},
                "model": audit["model"], "slice": audit["slice"],
                "worker_sha256": _hash(worker),
                "environment": {"source_commit": _command("git", "rev-parse", "HEAD"),
                                "os": platform.platform(), "cpu": platform.processor(),
                                "compiler": _command("g++", "--version"),
                                "target": _command("g++", "-dumpmachine"),
                                "build_flags": "-std=c++14 -Wall -Wextra -pedantic -O2 -DNDEBUG"},
                "identity_labels": "unavailable", "tau": None, "steps": []}
    manifest_path = output / "manifest.json"
    manifest_path.write_text(_json(manifest) + "\n", encoding="utf-8")
    try:
        with (output / "raw.jsonl").open("w", encoding="ascii", newline="\n") as raw:
            for name, mode, k, l, splits in _steps():
                client = client_factory(run_dir=artifacts, worker_executable=worker,
                                        k=k, l=l, seed=1,
                                        evaluation_output=output / "sidecars" / (name + ".measure"))
                requests = []
                client.start()
                try:
                    for split in splits:
                        ids, vectors = parsed[split]
                        first_results = {}
                        schedule = [("warmup", 0, i) for i in range(20)]
                        schedule += [("timed", repeat, i) for repeat in (1, 2, 3)
                                     for i in range(100)]
                        for phase, repeat, i in schedule:
                            result = client.search(mode=mode, r=5, embedding=vectors[i])
                            if not isinstance(result, RawResult):
                                raise ReducedError("worker returned an error")
                            requests.append((result.request_id, result.mode))
                            raw.write(_json({"step": name, "split": split, "phase": phase,
                                             "repeat": repeat, "query_id": ids[i],
                                             "result": asdict(result)}) + "\n")
                            if phase == "timed" and repeat == 1:
                                first_results[i] = result
                        if mode == "LSH":
                            for i in range(100):
                                census = collect_candidate_census(
                                    client, timed_result=first_results[i], embedding=vectors[i])
                                requests.append((census.request_id, "LSH"))
                                raw.write(_json({"step": name, "split": split,
                                                 "phase": "census", "repeat": 0,
                                                 "query_id": ids[i],
                                                 "census": asdict(census)}) + "\n")
                        raw.flush()
                finally:
                    client.close()
                measure_path = output / "sidecars" / (name + ".measure")
                measurement = read_measurements(measure_path, k=k, l=l, seed=1,
                                                gallery_count=len(parsed["gallery"][0]),
                                                expected_requests=tuple(requests))
                manifest["steps"].append({"name": name, "index": asdict(measurement.index),
                                          "sidecar_sha256": _hash(measure_path)})
                manifest_path.write_text(_json(manifest) + "\n", encoding="utf-8")
                print("completed " + name, flush=True)
        manifest["status"] = "completed"
        manifest["raw_sha256"] = _hash(output / "raw.jsonl")
        manifest_path.write_text(_json(manifest) + "\n", encoding="utf-8")
    except Exception as error:
        manifest["status"] = "failed"
        manifest["failure"] = type(error).__name__ + ": " + str(error)
        manifest_path.write_text(_json(manifest) + "\n", encoding="utf-8")
        raise
    try:
        return regenerate(output)
    except Exception as error:
        manifest["status"] = "failed"
        manifest["failure"] = "post-run audit: " + type(error).__name__ + ": " + str(error)
        manifest_path.write_text(_json(manifest) + "\n", encoding="utf-8")
        raise


def _steps():
    return [("exact-" + split, "EXACT", 4, 1, (split,)) for split in SPLITS] + [
        (f"lsh-k{k}-l{l}", "LSH", k, l, SPLITS) for k, l in CONFIGS]


def audit(output_dir):
    """Recompute all metrics from raw observations and verify hashed sidecars."""
    output = Path(output_dir)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    if (manifest.get("format") != "SFRREDUCED" or manifest.get("version") != 1 or
            manifest.get("status") != "completed" or manifest.get("policy") != POLICY or
            manifest.get("identity_labels") != "unavailable" or manifest.get("tau") is not None):
        raise ReducedError("invalid reduced manifest or policy")
    if _hash(output / "raw.jsonl") != manifest["raw_sha256"]:
        raise ReducedError("raw evidence hash mismatch")
    artifact_audit, artifact_parsed = read_artifacts(manifest["artifact_dir"])
    if (artifact_audit["files"] != manifest["artifact_files"] or
            list(artifact_parsed["gallery"][0]) != manifest["gallery_face_ids"] or
            any(list(artifact_parsed[s][0][:100]) != manifest["query_face_ids"][s] for s in SPLITS)):
        raise ReducedError("frozen artifact hashes or query selection differ")
    gallery = frozenset(manifest["gallery_face_ids"])
    if len(gallery) != len(manifest["gallery_face_ids"]) or not gallery:
        raise ReducedError("invalid gallery IDs")
    query_ids = manifest["query_face_ids"]
    if any(len(query_ids[s]) != 100 or len(set(query_ids[s])) != 100 for s in SPLITS):
        raise ReducedError("invalid query selection")
    if set(query_ids["validation"]) & set(query_ids["test"]) or any(
            set(query_ids[s]) & gallery for s in SPLITS):
        raise ReducedError("image split overlap")
    with (output / "raw.jsonl").open(encoding="ascii") as handle:
        rows = iter(handle)
        groups, census_rows, timings, indexes = {}, {}, {}, {}
        for position, (name, mode, k, l, splits) in enumerate(_steps()):
            step = manifest["steps"][position]
            path = output / "sidecars" / (name + ".measure")
            if step["name"] != name or _hash(path) != step["sidecar_sha256"]:
                raise ReducedError("step or sidecar hash mismatch")
            expected_requests, timed_request_ids, census_request_ids = [], set(), set()
            for split in splits:
                schedule = [("warmup", 0, i) for i in range(20)]
                schedule += [("timed", r, i) for r in (1, 2, 3) for i in range(100)]
                if mode == "LSH":
                    schedule += [("census", 0, i) for i in range(100)]
                for phase, repeat, i in schedule:
                    try:
                        row = json.loads(next(rows))
                    except (StopIteration, ValueError) as error:
                        raise ReducedError("missing or malformed raw row") from error
                    qid = query_ids[split][i]
                    if (row.get("step"), row.get("split"), row.get("phase"),
                            row.get("repeat"), row.get("query_id")) != (name, split, phase, repeat, qid):
                        raise ReducedError("raw query schedule differs")
                    result = row["census"] if phase == "census" else row["result"]
                    if (type(result["request_id"]) is not int or
                            result["request_id"] != len(expected_requests) + 1 or
                            type(result["algorithm_ns"]) is not int or
                            not 0 <= result["algorithm_ns"] < 2**64):
                        raise ReducedError("invalid request ID or algorithm time")
                    expected_requests.append((result["request_id"], mode))
                    if phase == "census":
                        census_request_ids.add(result["request_id"])
                        census_rows[(name, split, qid)] = result
                    else:
                        _validate_result(result, mode, k, l, gallery,
                                         {face: p for p, face in enumerate(manifest["gallery_face_ids"])})
                        if phase == "timed":
                            timed_request_ids.add(result["request_id"])
                            groups.setdefault((name, split, qid), []).append(result)
                group = [groups[(name, split, q)] for q in query_ids[split]]
                for repeats in group:
                    if len(repeats) != 3 or any(_signature(r) != _signature(repeats[0]) for r in repeats):
                        raise ReducedError("repeated rankings differ")
                timings[(name, split)] = summarize_times(tuple(
                    QueryTimes(q, tuple(r["algorithm_ns"] for r in groups[(name, split, q)]))
                    for q in query_ids[split]))
            measurement = read_measurements(path, k=k, l=l, seed=1,
                                            gallery_count=len(gallery),
                                            expected_requests=tuple(expected_requests))
            if asdict(measurement.index) != step["index"]:
                raise ReducedError("sidecar index differs from manifest")
            indexes[name] = {**asdict(measurement.index),
                             "peak_query_scratch_bytes": max(q.scratch_capacity_bytes for q in measurement.queries if q.request_id in timed_request_ids),
                             "peak_census_scratch_bytes": max((q.scratch_capacity_bytes for q in measurement.queries if q.request_id in census_request_ids), default=0)}
        if next(rows, None) is not None or len(manifest["steps"]) != 5:
            raise ReducedError("extra raw steps or records")
    result_rows = []
    for name, mode, k, l, splits in _steps()[2:]:
        for split in splits:
            metrics, counts = [], []
            for qid in query_ids[split]:
                first = groups[(name, split, qid)][0]
                census = census_rows[(name, split, qid)]
                ids = tuple(census["face_ids"])
                top = tuple(r["face_id"] for r in first["ranked"])
                if (census["candidate_count"] != first["candidate_count"] or
                        census["comparison_count"] != first["comparison_count"] or ids[:len(top)] != top):
                    raise ReducedError("census differs from timed search")
                exact = groups[("exact-" + split, split, qid)][0]
                metrics.append(compute_neighbour_metrics(
                    exact_top=tuple(r["face_id"] for r in exact["ranked"]), lsh_top=top,
                    lsh_candidates=ids, reported_candidate_count=first["candidate_count"],
                    gallery_face_ids=gallery))
                counts.append(first["candidate_count"])
            time = timings[(name, split)]
            exact_time = timings[("exact-" + split, split)]
            result_rows.append({"k": k, "l": l, "seed": 1, "split": split,
                                "queries": 100, "candidate_recall_at_5": sum(m.candidate_recall_at_5 for m in metrics) / 100,
                                "final_recall_at_5": sum(m.final_recall_at_5 for m in metrics) / 100,
                                "top1_neighbor_overlap": sum(m.top_1_overlap for m in metrics) / 100,
                                "median_algorithm_ns": time.median_ns, "p95_algorithm_ns": time.p95_ns,
                                "exact_median_algorithm_ns": exact_time.median_ns,
                                "speedup": split_speedup(exact_time, time),
                                "mean_candidates": sum(counts) / 100,
                                "mean_cosine_comparisons": sum(counts) / 100,
                                **indexes[name]})
    validation = [r for r in result_rows if r["split"] == "validation"]
    for row in result_rows:
        row["validation_frontier"] = any(
            r["k"] == row["k"] and r["l"] == row["l"] and not any(
                other["final_recall_at_5"] >= r["final_recall_at_5"] and
                other["median_algorithm_ns"] <= r["median_algorithm_ns"] and
                (other["final_recall_at_5"] > r["final_recall_at_5"] or
                 other["median_algorithm_ns"] < r["median_algorithm_ns"])
                for other in validation) for r in validation)
    return {"format": "SFRREDUCEDSUMMARY", "version": 1, "policy": POLICY,
            "gallery_count": len(gallery), "rows": result_rows,
            "identity_metrics": "blocked: verified Person IDs unavailable",
            "dataset_grouping": "blocked: explicit tau deferred under D-119",
            "raw_sha256": manifest["raw_sha256"]}


def _validate_result(result, mode, k, l, gallery, positions):
    if (result["mode"] != mode or (result["k"], result["l"]) !=
            ((k, l) if mode == "LSH" else (0, 0)) or
            result["candidate_count"] != result["comparison_count"] or
            not 0 <= result["candidate_count"] <= len(gallery) or
            (mode == "EXACT" and result["candidate_count"] != len(gallery)) or
            type(result["algorithm_ns"]) is not int or result["algorithm_ns"] < 0 or
            len(result["ranked"]) != min(5, result["candidate_count"]) or result["group_face_ids"]):
        raise ReducedError("invalid raw worker result")
    ids = [r["face_id"] for r in result["ranked"]]
    if len(set(ids)) != len(ids) or not set(ids) <= gallery or any(
            not math.isfinite(r["cosine_score"]) or not -1 <= r["cosine_score"] <= 1 for r in result["ranked"]):
        raise ReducedError("invalid ranked evidence")
    ranked = result["ranked"]
    if any((a["cosine_score"] < b["cosine_score"] or
            (a["cosine_score"] == b["cosine_score"] and
             positions[a["face_id"]] > positions[b["face_id"]]))
           for a, b in zip(ranked, ranked[1:])):
        raise ReducedError("ranking order differs")


def regenerate(output_dir):
    """Audit raw inputs, then regenerate deterministic small result artifacts."""
    output = Path(output_dir)
    summary = audit(output)
    (output / "summary.json").write_text(_json(summary) + "\n", encoding="utf-8")
    with (output / "summary.csv").open("w", encoding="ascii", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary["rows"][0]))
        writer.writeheader()
        writer.writerows(summary["rows"])
    for split in SPLITS:
        rows = [r for r in summary["rows"] if r["split"] == split]
        exact_ms = rows[0]["exact_median_algorithm_ns"] / 1e6
        maximum = max(exact_ms, *(r["median_algorithm_ns"] / 1e6 for r in rows)) * 1.2 or 1
        parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="420" viewBox="0 0 720 420">',
                 '<rect width="720" height="420" fill="white"/>',
                 f'<text x="60" y="25">Reduced {split}: 100 queries, seed 1, 3 repeats</text>',
                 '<path d="M60 50V340H680" fill="none" stroke="black"/>',
                 '<text x="240" y="390">C++ search median (ms)</text>',
                 '<text x="5" y="45">Recall@5</text>']
        for tick in range(6):
            x = 60 + 580 * tick / 5
            y = 340 - 270 * tick / 5
            parts += [f'<text x="{x:.2f}" y="362">{maximum*tick/5:.1f}</text>',
                      f'<text x="25" y="{y:.2f}">{tick/5:.1f}</text>']
        exact_x = 60 + 580 * exact_ms / maximum
        parts += [f'<path d="M{exact_x:.2f} 50V340" stroke="gray" stroke-dasharray="5 4"/>',
                  f'<text x="{exact_x-100:.2f}" y="50">Exact: {exact_ms:.2f} ms, recall 1</text>',
                  '<text x="60" y="410">Labels: (K,L); orange = validation frontier among three settings</text>']
        for row in rows:
            x = 60 + 580 * row["median_algorithm_ns"] / 1e6 / maximum
            y = 340 - 270 * row["final_recall_at_5"]
            color = "darkorange" if row["validation_frontier"] else "steelblue"
            parts += [f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="{color}"/>',
                      f'<text x="{x + 8:.2f}" y="{y:.2f}">{escape(str((row["k"], row["l"])))}: {row["final_recall_at_5"]:.3f}, {row["median_algorithm_ns"]/1e6:.2f} ms</text>']
        parts.append('</svg>')
        (output / (split + ".svg")).write_text("\n".join(parts), encoding="utf-8")
    lines = ["# Reduced Stage 8 evaluation", "", "Three paired K/L settings, two image-disjoint query splits, seed 1; first 100 accepted queries per split. Full frozen gallery. 20 warm-ups and three timed passes. Exact baselines are reused. This limited comparison cannot isolate the independent effect of K or L or measure seed variation.", "", "| K | L | split | Final Recall@5 | Candidate Recall@5 | Top-1 overlap | C++ ms | Exact ms | Speedup |", "|---|---|---|---|---|---|---|---|---|"]
    for r in summary["rows"]:
        lines.append(f'|{r["k"]}|{r["l"]}|{r["split"]}|{r["final_recall_at_5"]:.4f}|{r["candidate_recall_at_5"]:.4f}|{r["top1_neighbor_overlap"]:.4f}|{r["median_algorithm_ns"]/1e6:.3f}|{r["exact_median_algorithm_ns"]/1e6:.3f}|{r["speedup"]:.3f}|')
    lines += ["", "Recall measures exact Face ID neighbour overlap, not person accuracy. All speedups, including any below one, are retained. The frontier is selected from validation only; no runtime default is selected. See summary.csv for p95, work counts and build/storage components.", "", "Storage is accounted C++ capacity, excluding allocator/alignment overhead, opaque string allocations, process RAM and transient reallocations. Gallery, index and scratch are separate.", "", "Identity accuracy, calibrated rejection and real group quality remain blocked without verified labels. Dataset grouping remains blocked by deferred tau (D-119). Synthetic Union-Find tests provide structural evidence only."]
    (output / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "audit"))
    parser.add_argument("output")
    parser.add_argument("--artifacts", default="local_assets/derived/celeba_d037_dlib2001_v1")
    parser.add_argument("--worker", default="tests/bin/sfr_worker_eval_preflight.exe")
    args = parser.parse_args()
    result = run(args.output, args.artifacts, args.worker) if args.action == "run" else regenerate(args.output)
    print(_json({"rows": len(result["rows"]), "raw_sha256": result["raw_sha256"]}))


if __name__ == "__main__":
    main()
