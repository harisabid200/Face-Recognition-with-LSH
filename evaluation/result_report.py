"""Deterministic Stage 8 human-readable reports from a ResultBundle."""

from pathlib import Path
import argparse
import json
import math
import sys

from .result_summary import SummaryError, build_result_bundle

_REPORT_FILES = ("interpretation.md", "blocked_grouping.md")
_STORAGE_FIELDS = (
    "accounted_index_bytes", "hyperplane_bytes", "table_object_bytes",
    "slot_bytes", "node_bytes", "key_bytes", "bucket_bytes",
    "gallery_storage_bytes", "gallery_embedding_slot_bytes",
    "gallery_metadata_slot_bytes", "gallery_logical_face_id_chars")
_EXACT_COLUMNS = (
    "split", "query_count", "candidate_count", "cosine_comparisons",
    "median_algorithm_ns", "p95_algorithm_ns", "peak_query_scratch_bytes")
_VALIDATION_COLUMNS = (
    "k", "l", "seed_count", "candidate_recall_at_5", "final_recall_at_5",
    "top1_neighbor_overlap", "mean_candidate_count",
    "mean_cosine_comparisons", "median_algorithm_ns", "p95_algorithm_ns",
    "exact_median_algorithm_ns", "speedup_vs_exact")
_FRONTIER_COLUMNS = (
    "k", "l", "mean_final_recall_at_5", "mean_candidate_recall_at_5",
    "mean_top1_neighbor_overlap", "median_algorithm_ns",
    "seed_1_final_recall_at_5", "seed_2_final_recall_at_5",
    "seed_3_final_recall_at_5", "seed_1_median_algorithm_ns",
    "seed_2_median_algorithm_ns", "seed_3_median_algorithm_ns",
    "on_frontier")
_STORAGE_COLUMNS = (
    "k", "l", "index_build_ns", "accounted_index_bytes", "hyperplane_bytes",
    "table_object_bytes", "slot_bytes", "node_bytes", "key_bytes",
    "bucket_bytes", "gallery_storage_bytes", "gallery_embedding_slot_bytes",
    "gallery_metadata_slot_bytes", "gallery_logical_face_id_chars",
    "peak_query_scratch_bytes")
_GROUPING_BLOCKED_FIELDS = (
    "component_count", "singleton_count", "largest_component",
    "size_distribution", "pairwise_tp", "pairwise_fp", "pairwise_fn",
    "pairwise_precision", "pairwise_recall", "pairwise_f1",
    "mixed_identity_component_count")


class ReportError(ValueError):
    """The ResultBundle or report target cannot support report generation."""


def _fail(message):
    raise ReportError(message)


def _require_bundle(bundle):
    for name in ("run_id", "manifest", "exact", "seeds", "settings",
                 "frontier", "blocked", "definitions", "inputs"):
        if not hasattr(bundle, name):
            _fail(f"result bundle is missing {name}")
    if type(bundle.run_id) is not str or not bundle.run_id:
        _fail("result bundle run_id is invalid")


def _field(row, name):
    try:
        return row[name]
    except (KeyError, TypeError) as error:
        raise ReportError(f"result row is missing field: {name}") from error


def _fmt(value):
    if value is None:
        return "unavailable"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            _fail("result value must be finite")
        return str(value)
    if isinstance(value, (dict, list, tuple)):
        try:
            return json.dumps(value, ensure_ascii=True, sort_keys=True,
                              separators=(",", ":"))
        except (TypeError, ValueError) as error:
            raise ReportError("cannot render result field") from error
    if isinstance(value, str):
        return value
    _fail("unsupported result field type")


def _cell(value):
    return _fmt(value).replace("|", "\\|").replace("\n", " ")


def _table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(_cell(value) for value in row) + " |")
    return lines


def _rows_for(rows, headers):
    return [tuple(_field(row, header) for header in headers) for row in rows]


def _split_rows(rows, split):
    return sorted((row for row in rows if _field(row, "split") == split),
                  key=lambda row: (int(_field(row, "k")),
                                   int(_field(row, "l")),
                                   int(_field(row, "seed"))
                                   if "seed" in row else 0))


def _setting_sort_key(row):
    return (str(_field(row, "split")), int(_field(row, "k")),
            int(_field(row, "l")),
            int(_field(row, "seed")) if "seed" in row else 0)


def _mean_optional(values):
    present = [value for value in values if value is not None]
    if not present:
        return None
    if any(type(value) not in (int, float) for value in present):
        _fail("measured mean input must be numeric")
    return math.fsum(present) / len(present)


def _numeric(value, name):
    if type(value) not in (int, float) or not math.isfinite(value):
        _fail(f"measured {name} must be a finite number")
    return value


def _flatten(prefix, value):
    if isinstance(value, dict):
        lines = []
        for key in sorted(value):
            child = f"{prefix}.{key}" if prefix else str(key)
            lines.extend(_flatten(child, value[key]))
        return lines
    if isinstance(value, (list, tuple)):
        return [(prefix, _fmt(list(value)))]
    return [(prefix, _fmt(value))]


def _provenance_lines(bundle):
    inputs = bundle.inputs
    manifest = bundle.manifest
    lines = ["## Provenance", "", f"- run_id: {bundle.run_id}"]
    for key in ("manifest", "observations", "census"):
        entry = inputs.get(key)
        if isinstance(entry, dict):
            lines.append(f"- input.{key}.path: {_fmt(entry.get('path'))}")
            lines.append(f"- input.{key}.sha256: {_fmt(entry.get('sha256'))}")
        else:
            _fail(f"result inputs are missing {key}")
    counts = inputs.get("counts")
    if not isinstance(counts, dict):
        _fail("result inputs are missing counts")
    for key, value in _flatten("input.counts", counts):
        lines.append(f"- {key}: {value}")
    for section in ("dataset", "model", "environment", "worker"):
        value = manifest.get(section)
        if isinstance(value, dict):
            for key, item in _flatten(section, value):
                lines.append(f"- manifest.{key}: {item}")
    benchmark = manifest.get("benchmark")
    if isinstance(benchmark, dict):
        for key in ("k_values", "l_values", "seeds", "r", "splits",
                    "distribution", "warmup_policy", "repeats",
                    "tau", "predicted_group_assessment"):
            if key in benchmark:
                lines.append(f"- manifest.benchmark.{key}: "
                             f"{_fmt(benchmark[key])}")
    return lines


def _formula_lines(bundle):
    lines = [
        "## Formulas and accounting rules",
        "",
        "- Candidate Recall@5: |exact Top-5 intersect LSH candidate census| "
        "/ min(5, gallery count); D-042.",
        "- Final Neighbour Recall@5: |exact Top-5 intersect LSH Top-5| "
        "/ min(5, gallery count); D-042.",
        "- Top-1 Neighbour Overlap: 1 when the LSH and exact first-ranked "
        "Face IDs match, else 0; never person accuracy; D-042.",
        "- Timing: per-query median of three C++ algorithm_ns samples, split "
        "median of query medians, and one-based nearest-rank "
        "ceil(0.95 * query_count) p95; D-043.",
        "- Speedup vs exact: exact split median / LSH split median; "
        "unavailable when the LSH median denominator is zero; D-044.",
        "- Storage: accounted owned capacity bytes; allocator overhead, "
        "opaque std::string allocations, process/OS memory and transient "
        "reallocations are excluded; D-044/D-120.",
        "- Validation Pareto frontier: three-seed mean validation Final "
        "Neighbour Recall@5 against median of seed validation medians; final "
        "test rows excluded; D-045.",
        "- Ratio and recall metrics are not calibrated probabilities.",
        ""]
    definitions = bundle.definitions
    if isinstance(definitions, dict) and definitions:
        lines.extend(["### Recorded definitions", ""])
        for key in sorted(definitions):
            lines.append(f"- {key}: {_fmt(definitions[key])}")
        lines.append("")
    return lines


def _exact_lines(bundle):
    rows = sorted(bundle.exact, key=lambda row: str(_field(row, "split")))
    lines = ["## Exact baselines", ""]
    lines.extend(_table(_EXACT_COLUMNS, _rows_for(rows, _EXACT_COLUMNS)))
    lines.append("")
    return lines


def _kl_effect_lines(validation_rows):
    lines = [
        "## Validation K/L effects",
        "",
        "Derived arithmetic means of validation setting rows (seed-combined "
        "summary values). These are summaries of measured rows, not new "
        "measurements.",
        ""]
    for label, key_name in (("K", "k"), ("L", "l")):
        values = sorted({int(_field(row, key_name))
                         for row in validation_rows})
        aggregate_rows = []
        for value in values:
            group = [row for row in validation_rows
                     if int(_field(row, key_name)) == value]
            aggregate_rows.append((
                value,
                _mean_optional([_field(row, "candidate_recall_at_5")
                                for row in group]),
                _mean_optional([_field(row, "final_recall_at_5")
                                for row in group]),
                _mean_optional([_field(row, "top1_neighbor_overlap")
                                for row in group]),
                _mean_optional([_field(row, "median_algorithm_ns")
                                for row in group]),
                _mean_optional([_field(row, "speedup_vs_exact")
                                for row in group]),
                len(group)))
        lines.extend([f"### Effects by {label}", ""])
        lines.extend(_table((
            key_name, "mean_candidate_recall_at_5",
            "mean_final_recall_at_5", "mean_top1_neighbor_overlap",
            "mean_median_algorithm_ns", "mean_speedup_vs_exact",
            "setting_count"), aggregate_rows))
        lines.append("")
    return lines


def _validation_lines(bundle):
    validation = _split_rows(bundle.settings, "validation")
    lines = ["## Validation speed/recall trade-offs", ""]
    lines.extend(_table(_VALIDATION_COLUMNS,
                        _rows_for(validation, _VALIDATION_COLUMNS)))
    lines.append("")
    lines.extend(_kl_effect_lines(validation))

    frontier = sorted(bundle.frontier,
                      key=lambda row: (int(_field(row, "k")),
                                       int(_field(row, "l"))))
    on_frontier = sum(1 for row in frontier
                      if _field(row, "on_frontier") is True)
    lines.extend([
        "## Validation Pareto frontier (D-045)",
        "",
        f"Frontier setting count: {on_frontier} of {len(frontier)} "
        "validation settings. Final-test rows are excluded from this rule.",
        ""])
    lines.extend(_table(_FRONTIER_COLUMNS,
                        _rows_for(frontier, _FRONTIER_COLUMNS)))
    lines.append("")

    seed_rows = []
    for row in validation:
        minimum = _numeric(_field(row, "seed_final_recall_min"),
                           "seed_final_recall_min")
        maximum = _numeric(_field(row, "seed_final_recall_max"),
                           "seed_final_recall_max")
        seed_rows.append((_field(row, "k"), _field(row, "l"),
                          minimum, maximum, maximum - minimum))
    lines.extend([
        "## Seed variance",
        "",
        "Validation seed final-recall minimum, maximum and observed span "
        "across seeds {1,2,3}; per-seed values appear in the frontier table.",
        ""])
    lines.extend(_table(("k", "l", "seed_final_recall_min",
                         "seed_final_recall_max", "seed_final_recall_span"),
                        seed_rows))
    lines.append("")
    return lines


def _speedup_lines(bundle):
    settings = sorted(bundle.settings, key=_setting_sort_key)
    slow_settings = []
    unavailable_settings = 0
    for row in settings:
        speedup = _field(row, "speedup_vs_exact")
        if speedup is None:
            unavailable_settings += 1
        elif _numeric(speedup, "speedup_vs_exact") < 1:
            slow_settings.append((_field(row, "split"), _field(row, "k"),
                                  _field(row, "l"), speedup,
                                  _field(row, "median_algorithm_ns"),
                                  _field(row, "exact_median_algorithm_ns")))
    seeds = sorted(bundle.seeds, key=_setting_sort_key)
    slow_seeds = []
    unavailable_seeds = 0
    for row in seeds:
        speedup = _field(row, "speedup_vs_exact")
        if speedup is None:
            unavailable_seeds += 1
        elif _numeric(speedup, "speedup_vs_exact") < 1:
            slow_seeds.append((_field(row, "split"), _field(row, "k"),
                               _field(row, "l"), _field(row, "seed"),
                               speedup, _field(row, "median_algorithm_ns"),
                               _field(row, "exact_median_algorithm_ns")))
    lines = [
        "## Cases where LSH is slower than exact (speedup < 1)",
        "",
        f"Setting cases with speedup < 1: {len(slow_settings)}; "
        f"settings with unavailable speedup (zero denominator): "
        f"{unavailable_settings}.",
        ""]
    if slow_settings:
        lines.extend(_table(("split", "k", "l", "speedup_vs_exact",
                             "median_algorithm_ns",
                             "exact_median_algorithm_ns"), slow_settings))
    else:
        lines.append("Setting cases with speedup < 1: none observed.")
    lines.extend([
        "",
        f"Seed cases with speedup < 1: {len(slow_seeds)}; seeds with "
        f"unavailable speedup (zero denominator): {unavailable_seeds}.",
        ""])
    if slow_seeds:
        lines.extend(_table(("split", "k", "l", "seed", "speedup_vs_exact",
                             "median_algorithm_ns",
                             "exact_median_algorithm_ns"), slow_seeds))
    else:
        lines.append("Seed cases with speedup < 1: none observed.")
    lines.append("")
    return lines


def _storage_lines(bundle):
    validation = _split_rows(bundle.settings, "validation")
    rows = sorted({(int(_field(row, "k")), int(_field(row, "l"))): row
                   for row in validation}.values(),
                  key=lambda row: (int(_field(row, "k")),
                                   int(_field(row, "l"))))
    lines = [
        "## Storage and index build costs",
        "",
        "Accounted ready-index capacity and build time from measured setting "
        "rows (validation split; storage is reported separately from "
        "peak query scratch). Exclusions: allocator overhead, opaque "
        "std::string allocations, process/OS memory and transient "
        "reallocations are not included; D-044/D-120.",
        ""]
    lines.extend(_table(_STORAGE_COLUMNS,
                        _rows_for(rows, _STORAGE_COLUMNS)))
    lines.append("")
    return lines


def _test_lines(bundle):
    test_rows = _split_rows(bundle.settings, "test")
    lines = [
        "## Final-test assessment-only results",
        "",
        "Final-test rows are reported for assessment only. They are not used "
        "for parameter selection, tuning or the D-045 validation frontier.",
        "",
        "No universal-best K/L setting and no runtime default is claimed; "
        "choosing a runtime default requires a later user-approved "
        "quality/speed preference.",
        ""]
    lines.extend(_table(_VALIDATION_COLUMNS,
                        _rows_for(test_rows, _VALIDATION_COLUMNS)))
    lines.append("")
    return lines


def _blocked_summary_lines(bundle):
    blocked = bundle.blocked
    lines = ["## Blocked identity and grouping assessment", ""]
    if not isinstance(blocked, dict):
        _fail("result bundle blocked section is invalid")
    for name in ("person_accuracy", "unknown_person_validation", "grouping"):
        entry = blocked.get(name)
        if not isinstance(entry, dict):
            _fail(f"result bundle is missing blocked.{name}")
        for key in sorted(entry):
            lines.append(f"- blocked.{name}.{key}: {_fmt(entry[key])}")
    lines.extend([
        "",
        "Dataset-backed person accuracy, unknown-person validation and "
        "predicted-group assessment remain blocked. D-119 defers explicit "
        "tau; no same-person quality is claimed and no Person IDs are "
        "inferred.",
        ""])
    return lines


def render_interpretation_markdown(bundle):
    """Render deterministic interpretation Markdown from measured bundle values."""
    _require_bundle(bundle)
    lines = [f"# Stage 8 Result Interpretation - {bundle.run_id}", "",
             "Generated only from validated ResultBundle measured values.",
             ""]
    lines.extend(_provenance_lines(bundle))
    lines.append("")
    lines.extend(_formula_lines(bundle))
    lines.extend(_exact_lines(bundle))
    lines.extend(_validation_lines(bundle))
    lines.extend(_speedup_lines(bundle))
    lines.extend(_storage_lines(bundle))
    lines.extend(_test_lines(bundle))
    lines.extend(_blocked_summary_lines(bundle))
    return "\n".join(lines).rstrip() + "\n"


def render_blocked_grouping_markdown(bundle):
    """Render deterministic blocked predicted-grouping report; no group metrics."""
    _require_bundle(bundle)
    manifest = bundle.manifest
    benchmark = manifest.get("benchmark", {}) if isinstance(manifest, dict) else {}
    dataset = manifest.get("dataset", {}) if isinstance(manifest, dict) else {}
    grouping = bundle.blocked.get("grouping", {}) if isinstance(
        bundle.blocked, dict) else {}
    tau_manifest = benchmark.get("tau", "not_supplied")
    assessment = benchmark.get("predicted_group_assessment",
                               "blocked_without_explicit_tau")
    identity_labels = dataset.get("identity_labels", "unavailable")
    inputs = bundle.inputs
    lines = [
        f"# Blocked Predicted-Group Assessment - {bundle.run_id}",
        "",
        "Status: BLOCKED",
        "",
        "## Decision and missing inputs",
        "",
        "- Decision: D-119 defers selecting a numeric grouping threshold tau "
        "while verified identity labels are absent.",
        "- Explicit grouping threshold tau: missing (not supplied).",
        f"- Manifest tau: {_fmt(tau_manifest)}",
        f"- Manifest predicted_group_assessment: {_fmt(assessment)}",
        f"- Blocked grouping status: {_fmt(grouping.get('status'))}",
        f"- Blocked grouping decision: {_fmt(grouping.get('decision'))}",
        f"- Blocked grouping tau: {_fmt(grouping.get('tau'))}",
        f"- Identity labels: {_fmt(identity_labels)}",
        "",
        "## Blocked outputs",
        "",
        "The following dataset-backed grouping outputs are BLOCKED and were "
        "not computed. They are not zero and must not be read as zero.",
        ""]
    for name in _GROUPING_BLOCKED_FIELDS:
        lines.append(f"- {name}: BLOCKED (not computed)")
    lines.extend([
        "",
        "Pairwise truth metrics are BLOCKED without verified identity labels. "
        "No Person IDs are inferred from filenames, facial attributes, "
        "embeddings, components or any other indirect data.",
        "",
        "## Synthetic Union-Find test scope",
        "",
        "Synthetic Union-Find structural and chain-merge tests remain in "
        "scope under D-119. Those tests use synthetic fixtures only and do "
        "not establish dataset-backed identity grouping, threshold choice "
        "or group quality.",
        "",
        "## Manifest and run provenance counts",
        ""])
    for key in ("manifest", "observations", "census"):
        entry = inputs.get(key)
        if isinstance(entry, dict):
            lines.append(f"- input.{key}.path: {_fmt(entry.get('path'))}")
            lines.append(f"- input.{key}.sha256: {_fmt(entry.get('sha256'))}")
    counts = inputs.get("counts")
    if isinstance(counts, dict):
        for key, value in _flatten("input.counts", counts):
            lines.append(f"- {key}: {value}")
    lines.append(f"- result.exact_rows: {len(bundle.exact)}")
    lines.append(f"- result.seed_rows: {len(bundle.seeds)}")
    lines.append(f"- result.setting_rows: {len(bundle.settings)}")
    lines.append(f"- result.frontier_rows: {len(bundle.frontier)}")
    return "\n".join(lines).rstrip() + "\n"


def write_reports(bundle, output_dir):
    """Write interpretation.md and blocked_grouping.md; never overwrite."""
    data = {
        "interpretation.md":
            render_interpretation_markdown(bundle).encode("ascii"),
        "blocked_grouping.md":
            render_blocked_grouping_markdown(bundle).encode("ascii")}
    directory = Path(output_dir)
    try:
        if directory.exists() and not directory.is_dir():
            _fail("report output_dir is not a directory")
        if directory.exists():
            for name in _REPORT_FILES:
                if (directory / name).exists():
                    _fail(f"refusing to overwrite existing report: {name}")
        else:
            directory.mkdir(parents=True)
        paths = []
        for name in _REPORT_FILES:
            path = directory / name
            with path.open("xb") as handle:
                handle.write(data[name])
            paths.append(path)
    except OSError as error:
        raise ReportError("cannot write report output") from error
    return tuple(paths)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build deterministic Stage 8 interpretation and blocked "
                    "grouping reports from a completed D-122 benchmark run")
    parser.add_argument("results_root")
    parser.add_argument("run_id")
    parser.add_argument("output_dir", nargs="?")
    arguments = parser.parse_args(argv)
    results_root = Path(arguments.results_root)
    output_dir = (Path(arguments.output_dir) if arguments.output_dir
                  else results_root / "reports" / arguments.run_id)
    try:
        bundle = build_result_bundle(results_root, arguments.run_id)
        paths = write_reports(bundle, output_dir)
    except (SummaryError, ReportError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"run_id": bundle.run_id,
                      "files": [path.as_posix() for path in paths]},
                     ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
