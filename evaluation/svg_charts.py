"""Deterministic pure-stdlib SVG charts from Stage 8 result bundles."""

from pathlib import Path
from xml.sax.saxutils import escape as _xml_escape
import argparse
import json
import math
import sys

from .result_summary import SummaryError, build_result_bundle

_SPLITS = ("validation", "test")
_CHART_FILES = (
    "validation_recall_vs_query_time.svg",
    "test_recall_vs_query_time.svg",
    "validation_recall_heatmap.svg",
    "test_recall_heatmap.svg",
    "validation_query_time_heatmap.svg",
    "test_query_time_heatmap.svg",
)
_NS = "http://www.w3.org/2000/svg"
_RECALL_FORMULA = (
    "Final Neighbour Recall@5 = |exact Top-5 intersect LSH Top-5| / min(5,n)"
)


class ChartError(ValueError):
    """A result bundle cannot support the requested deterministic SVG charts."""


def _fail(message):
    raise ChartError(message)


def _esc(value):
    return _xml_escape(str(value), {'"': "&quot;", "'": "&apos;"})


def _number(value, label):
    if type(value) is bool or not isinstance(value, (int, float)):
        _fail(f"invalid numeric {label}")
    result = float(value)
    if not math.isfinite(result):
        _fail(f"non-finite {label}")
    return result


def _recall(value, label):
    result = _number(value, label)
    if not 0.0 <= result <= 1.0:
        _fail(f"{label} is outside 0..1")
    return result


def _rows(bundle, name):
    rows = getattr(bundle, name, None)
    if rows is None:
        return ()
    try:
        return tuple(rows)
    except TypeError:
        _fail(f"invalid bundle {name}")


def _manifest_value(bundle, key, default="unavailable"):
    manifest = getattr(bundle, "manifest", None)
    if not isinstance(manifest, dict):
        return default
    value = manifest.get(key)
    if isinstance(value, dict):
        value = value.get("env_id")
    if value is None or value == "":
        return default
    return str(value)


def _env_id(bundle):
    return _manifest_value(bundle, "environment")


def _split_settings(bundle, split):
    return [row for row in _rows(bundle, "settings")
            if isinstance(row, dict) and row.get("split") == split]


def _split_seeds(bundle, split):
    return [row for row in _rows(bundle, "seeds")
            if isinstance(row, dict) and row.get("split") == split]


def _split_exact(bundle, split):
    rows = [row for row in _rows(bundle, "exact")
            if isinstance(row, dict) and row.get("split") == split]
    if not rows:
        return None
    if len(rows) != 1:
        _fail(f"expected exactly one exact baseline row for {split}")
    row = rows[0]
    return {
        "median_ns": _number(row.get("median_algorithm_ns"),
                             "exact median_algorithm_ns"),
        "p95_ns": _number(row.get("p95_algorithm_ns"),
                          "exact p95_algorithm_ns"),
    }


def _setting_key(row):
    return (int(row.get("k")), int(row.get("l")))


def _ordered_settings(rows):
    ordered = sorted(rows, key=_setting_key)
    keys = [_setting_key(row) for row in ordered]
    if len(set(keys)) != len(keys):
        _fail("duplicate K/L setting rows for split")
    return ordered


def _ms(ns):
    return _number(ns, "query time") / 1000000.0


def _fmt_ms_value(ns):
    return f"{_ms(ns):.4f} ms"


def _fmt_ms_ms(ms_value):
    return f"{ms_value:.4f} ms"


def _caption_lines(bundle, split, *, kind, exact_ms, exact_p95_ms,
                   extra=()):
    run_id = _esc(getattr(bundle, "run_id", "unavailable"))
    env_id = _esc(_env_id(bundle))
    lines = [
        f"Run ID: {run_id} | Split: {_esc(split)} | Environment: {env_id}",
        f"Metric formula: {_RECALL_FORMULA} (D-042).",
        "Timing: per-query median of three repeats; split median; "
        "nearest-rank p95 = sorted query medians at one-based rank "
        "ceil(0.95*q) (D-043).",
        f"Exact baseline: median = {_fmt_ms_ms(exact_ms)}, "
        f"p95 = {_fmt_ms_ms(exact_p95_ms)}; measured once per split and "
        "reused across all settings.",
    ]
    lines.extend(extra)
    if split == "validation":
        lines.append(
            "Validation Pareto frontier (D-045): mean three-seed Final "
            "Neighbour Recall@5 versus median of three seed validation "
            "medians; every setting and seed variation shown.")
    else:
        lines.append(
            "Assessment-only on final test split; no frontier is selected "
            "from test data (D-045).")
    return lines


def _blocked_svg(bundle, split, chart_label):
    width, height = 960, 430
    run_id = _esc(getattr(bundle, "run_id", "unavailable"))
    env_id = _esc(_env_id(bundle))
    lines = [
        f"BLOCKED: dataset-backed {_esc(split)} {_esc(chart_label)} data "
        "is unavailable in this result bundle.",
        "No points, values, seeds or baseline lines are invented.",
        f"Run ID: {run_id} | Split: {_esc(split)} | Environment: {env_id}",
    ]
    body = [
        f'<svg xmlns="{_NS}" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        f"<title>{_esc(chart_label)} - {_esc(split)} (BLOCKED)</title>",
        '<rect x="40" y="45" width="880" height="340" '
        'fill="#fdecea" stroke="#b2182b" stroke-width="2"/>',
        '<text x="65" y="105" font-family="Arial, sans-serif" '
        'font-size="28" font-weight="bold" fill="#b2182b">BLOCKED</text>',
    ]
    y = 150
    for line in lines:
        body.append(
            f'<text x="65" y="{y}" font-family="Arial, sans-serif" '
            f'font-size="14" fill="#222222">{line}</text>')
        y += 34
    body.append("</svg>")
    return "\n".join(body) + "\n"


def _shade(value, low, high):
    if high <= low:
        ratio = 0.5
    else:
        ratio = (value - low) / (high - low)
    ratio = max(0.0, min(1.0, ratio))
    start = (247, 251, 255)
    end = (8, 48, 107)
    red = int(round(start[0] + (end[0] - start[0]) * ratio))
    green = int(round(start[1] + (end[1] - start[1]) * ratio))
    blue = int(round(start[2] + (end[2] - start[2]) * ratio))
    return f"#{red:02x}{green:02x}{blue:02x}", ratio


def _legend_color_bar(x, y, low_label, high_label):
    parts = []
    segments = 10
    seg_width = 18
    for index in range(segments):
        ratio = index / (segments - 1)
        color, _ = _shade(ratio, 0.0, 1.0)
        parts.append(
            f'<rect x="{x + index * seg_width}" y="{y}" width="{seg_width}" '
            f'height="14" fill="{color}" stroke="#777777" stroke-width="0.5"/>')
    parts.append(
        f'<text x="{x}" y="{y + 30}" font-family="Arial, sans-serif" '
        f'font-size="11" fill="#222222">{_esc(low_label)}</text>')
    parts.append(
        f'<text x="{x + (segments - 1) * seg_width}" '
        f'y="{y + 30}" text-anchor="end" font-family="Arial, sans-serif" '
        f'font-size="11" fill="#222222">{_esc(high_label)}</text>')
    return parts


def _render_recall_vs_time(bundle, split):
    exact = _split_exact(bundle, split)
    settings = _split_settings(bundle, split)
    seeds = _split_seeds(bundle, split)
    chart_label = "Final Neighbour Recall@5 vs C++ query time"
    if not settings or exact is None or not seeds:
        return _blocked_svg(bundle, split, chart_label)

    ordered = _ordered_settings(settings)
    points = []
    for row in ordered:
        k, l = _setting_key(row)
        recall = _recall(row.get("final_recall_at_5"),
                         f"K={k},L={l} final_recall_at_5")
        median_ns = _number(row.get("median_algorithm_ns"),
                            f"K={k},L={l} median_algorithm_ns")
        points.append((k, l, recall, median_ns))

    seed_points = []
    for row in seeds:
        if row.get("k") is None or row.get("l") is None:
            _fail("seed row is missing k or l")
        k, l = int(row.get("k")), int(row.get("l"))
        recall = _recall(row.get("final_recall_at_5"),
                         f"seed K={k},L={l} final_recall_at_5")
        median_ns = _number(row.get("median_algorithm_ns"),
                            f"seed K={k},L={l} median_algorithm_ns")
        seed_points.append((k, l, recall, median_ns))
    if not seed_points:
        return _blocked_svg(bundle, split, chart_label)

    frontier_map = {}
    if split == "validation":
        for row in _rows(bundle, "frontier"):
            if not isinstance(row, dict) or row.get("k") is None or row.get("l") is None:
                continue
            frontier_map[(int(row["k"]), int(row["l"]))] = bool(
                row.get("on_frontier"))

    exact_median_ms = _ms(exact["median_ns"])
    exact_p95_ms = _ms(exact["p95_ns"])
    x_values = [exact_median_ms, exact_p95_ms]
    x_values.extend(_ms(item[3]) for item in points)
    x_values.extend(_ms(item[3]) for item in seed_points)
    x_max_raw = max(x_values) if x_values else 0.0
    x_max = x_max_raw * 1.05 if x_max_raw > 0 else 1.0

    width, height = 1120, 760
    left, right, top, bottom = 95, 760, 85, 520
    plot_w = right - left
    plot_h = bottom - top

    def sx(value_ms):
        return left + (value_ms / x_max) * plot_w

    def sy(recall):
        return bottom - (recall / 1.05) * plot_h

    parts = [
        f'<svg xmlns="{_NS}" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        f"<title>{_esc(split)}: Final Neighbour Recall@5 vs C++ query time "
        "(ms)</title>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="{left}" y="38" font-family="Arial, sans-serif" '
        f'font-size="20" font-weight="bold" fill="#111111">'
        f'{_esc(split.capitalize())}: Final Neighbour Recall@5 vs C++ query '
        'time (ms)</text>',
        f'<text x="{left}" y="59" font-family="Arial, sans-serif" '
        f'font-size="12" fill="#333333">All K/L settings; seed variation dots; '
        'exact baseline reference lines.</text>',
        f'<rect x="{left}" y="{top}" width="{plot_w}" height="{plot_h}" '
        'fill="#fbfbfb" stroke="#333333" stroke-width="1"/>',
    ]

    for index in range(6):
        value = index / 5.0
        y = sy(value)
        parts.append(
            f'<line x1="{left}" y1="{y:.3f}" x2="{right}" y2="{y:.3f}" '
            'stroke="#dddddd" stroke-width="1"/>')
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.3f}" text-anchor="end" '
            'font-family="Arial, sans-serif" font-size="11" fill="#222222">'
            f'{value:.1f}</text>')

    for index in range(5):
        value = x_max * index / 4.0
        x = sx(value)
        parts.append(
            f'<line x1="{x:.3f}" y1="{top}" x2="{x:.3f}" y2="{bottom}" '
            'stroke="#eeeeee" stroke-width="1"/>')
        parts.append(
            f'<text x="{x:.3f}" y="{bottom + 18}" text-anchor="middle" '
            'font-family="Arial, sans-serif" font-size="11" fill="#222222">'
            f'{value:.4f}</text>')

    parts.append(
        f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" '
        'stroke="#333333" stroke-width="1.5"/>')
    parts.append(
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" '
        'stroke="#333333" stroke-width="1.5"/>')
    parts.append(
        f'<text x="{(left + right) / 2:.3f}" y="{bottom + 44}" '
        'text-anchor="middle" font-family="Arial, sans-serif" font-size="13" '
        'fill="#111111">C++ query time (ms)</text>')
    parts.append(
        f'<text x="30" y="{(top + bottom) / 2:.3f}" text-anchor="middle" '
        f'transform="rotate(-90 30 {(top + bottom) / 2:.3f})" '
        'font-family="Arial, sans-serif" font-size="13" fill="#111111">'
        'Final Neighbour Recall@5</text>')

    parts.append(
        f'<line x1="{sx(exact_median_ms):.3f}" y1="{top}" '
        f'x2="{sx(exact_median_ms):.3f}" y2="{bottom}" stroke="#555555" '
        'stroke-width="1.5" stroke-dasharray="7 4"/>')
    parts.append(
        f'<line x1="{sx(exact_p95_ms):.3f}" y1="{top}" '
        f'x2="{sx(exact_p95_ms):.3f}" y2="{bottom}" stroke="#8c2d04" '
        'stroke-width="1.5" stroke-dasharray="2 3"/>')
    median_label_x = min(max(sx(exact_median_ms) + 4, left + 4), right - 150)
    p95_label_x = min(max(sx(exact_p95_ms) + 4, left + 4), right - 140)
    parts.append(
        f'<text x="{median_label_x:.3f}" y="{top - 10}" '
        'font-family="Arial, sans-serif" font-size="11" fill="#555555">'
        f'Exact median = {_fmt_ms_ms(exact_median_ms)}</text>')
    parts.append(
        f'<text x="{p95_label_x:.3f}" y="{top - 26}" '
        'font-family="Arial, sans-serif" font-size="11" fill="#8c2d04">'
        f'Exact p95 = {_fmt_ms_ms(exact_p95_ms)}</text>')

    parts.append('<g id="seed-variation">')
    for k, l, recall, median_ns in seed_points:
        parts.append(
            f'<circle class="seed-dot" cx="{sx(_ms(median_ns)):.3f}" '
            f'cy="{sy(recall):.3f}" r="2.5" fill="#777777" '
            'fill-opacity="0.65"/>')
    parts.append("</g>")

    parts.append('<g id="settings-points">')
    frontier_labels = []
    for k, l, recall, median_ns in points:
        x = sx(_ms(median_ns))
        y = sy(recall)
        on_frontier = split == "validation" and frontier_map.get((k, l), False)
        if on_frontier:
            frontier_labels.append(f"K={k},L={l}")
            parts.append(
                f'<polygon class="frontier-marker" data-frontier="true" '
                f'points="{x:.3f},{y - 9:.3f} {x + 9:.3f},{y:.3f} '
                f'{x:.3f},{y + 9:.3f} {x - 9:.3f},{y:.3f}" '
                'fill="#fee0d2" stroke="#b2182b" stroke-width="1.5"/>')
            fill = "#b2182b"
        else:
            fill = "#08519c"
        parts.append(
            f'<circle class="setting-point" data-k="{k}" data-l="{l}" '
            f'cx="{x:.3f}" cy="{y:.3f}" r="4" fill="{fill}" '
            'stroke="#111111" stroke-width="0.6"/>')
        label_x = min(x + 6, right + 70)
        parts.append(
            f'<text class="setting-label" x="{label_x:.3f}" '
            f'y="{y - 6:.3f}" font-family="Arial, sans-serif" font-size="10" '
            f'fill="#111111">K={k},L={l}</text>')
    parts.append("</g>")

    if split == "validation":
        parts.append(
            f'<text x="{right + 12}" y="{top + 22}" font-family="Arial, '
            'sans-serif" font-size="11" fill="#b2182b">Frontier settings: '
            f'{_esc(", ".join(frontier_labels) if frontier_labels else "unavailable")}'
            '</text>')
    else:
        parts.append(
            f'<text x="{right + 12}" y="{top + 22}" font-family="Arial, '
            'sans-serif" font-size="11" fill="#333333">Assessment-only; '
            'no frontier on test</text>')

    if split == "validation" and frontier_labels:
        extra = (
            "Validation frontier settings marked: "
            + ", ".join(frontier_labels) + ".",
        )
    elif split == "validation":
        extra = ("Validation frontier settings marked: unavailable in bundle.",)
    else:
        extra = (
            "Test split is assessment-only; no frontier is selected from "
            "test data.",)

    lines = _caption_lines(
        bundle, split, kind="recall_vs_time", exact_ms=exact_median_ms,
        exact_p95_ms=exact_p95_ms, extra=extra)
    y = 570
    for line in lines:
        parts.append(
            f'<text x="{left}" y="{y}" font-family="Arial, sans-serif" '
            f'font-size="11" fill="#222222">{line}</text>')
        y += 23
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _render_heatmap(bundle, split, metric):
    exact = _split_exact(bundle, split)
    settings = _split_settings(bundle, split)
    seeds = _split_seeds(bundle, split)
    if metric == "recall":
        chart_label = "Final Neighbour Recall@5 heatmap"
    else:
        chart_label = "C++ query time heatmap"
    if not settings or exact is None or not seeds:
        return _blocked_svg(bundle, split, chart_label)

    ordered = _ordered_settings(settings)
    ks = sorted({_setting_key(row)[0] for row in ordered})
    ls = sorted({_setting_key(row)[1] for row in ordered})
    if len(ordered) != len(ks) * len(ls):
        _fail("heatmap settings do not form a complete K x L grid")

    seed_lookup = {}
    for row in seeds:
        if row.get("k") is None or row.get("l") is None:
            _fail("seed row is missing k or l")
        key = (int(row.get("k")), int(row.get("l")))
        seed_lookup.setdefault(key, []).append(row)

    cells = {}
    times_all = []
    for row in ordered:
        k, l = _setting_key(row)
        key = (k, l)
        if metric == "recall":
            value = _recall(row.get("final_recall_at_5"),
                            f"K={k},L={l} final_recall_at_5")
            if ("seed_final_recall_min" in row and
                    "seed_final_recall_max" in row):
                low = _recall(row.get("seed_final_recall_min"),
                              f"K={k},L={l} seed_final_recall_min")
                high = _recall(row.get("seed_final_recall_max"),
                               f"K={k},L={l} seed_final_recall_max")
            else:
                seed_rows = seed_lookup.get(key, ())
                if not seed_rows:
                    _fail(f"K={k},L={l} is missing seed recall variation")
                values = [
                    _recall(item.get("final_recall_at_5"),
                            f"seed K={k},L={l} final_recall_at_5")
                    for item in seed_rows]
                low, high = min(values), max(values)
            cells[key] = (value, low, high)
        else:
            median_ns = _number(row.get("median_algorithm_ns"),
                                f"K={k},L={l} median_algorithm_ns")
            value_ms = _ms(median_ns)
            seed_rows = seed_lookup.get(key, ())
            if not seed_rows:
                _fail(f"K={k},L={l} is missing seed query-time variation")
            seed_times = [
                _ms(_number(item.get("median_algorithm_ns"),
                            f"seed K={k},L={l} median_algorithm_ns"))
                for item in seed_rows]
            low, high = min(seed_times), max(seed_times)
            cells[key] = (value_ms, low, high)
            times_all.append(value_ms)

    if metric == "recall":
        scale_low, scale_high = 0.0, 1.0
    else:
        scale_low = min(times_all) if times_all else 0.0
        scale_high = max(times_all) if times_all else 1.0

    exact_median_ms = _ms(exact["median_ns"])
    exact_p95_ms = _ms(exact["p95_ns"])

    cell_w, cell_h = 180, 82
    left, top = 105, 105
    grid_w = len(ls) * cell_w
    grid_h = len(ks) * cell_h
    width = left + grid_w + 75
    caption_y = top + grid_h + 75
    caption_lines = _caption_lines(
        bundle, split, kind=f"{metric}_heatmap", exact_ms=exact_median_ms,
        exact_p95_ms=exact_p95_ms)
    if metric == "recall":
        caption_lines.insert(2,
            "Cell value: three-seed mean Final Neighbour Recall@5; "
            "seed min..max shows seeds 1,2,3 variation.")
    else:
        caption_lines.insert(2,
            "Cell value: query time in ms = median of three seed medians; "
            "seed min..max shows seeds 1,2,3 variation.")
    height = caption_y + 23 * len(caption_lines) + 25

    if metric == "recall":
        title = (f"{split.capitalize()} recall heatmap: Final Neighbour "
                 "Recall@5 (K rows x L columns)")
        scale_title = "Recall scale (0.0 to 1.0)"
    else:
        title = (f"{split.capitalize()} query-time heatmap: C++ query time "
                 "(ms) (K rows x L columns)")
        scale_title = (f"Query time scale ({scale_low:.4f} to "
                       f"{scale_high:.4f} ms)")

    parts = [
        f'<svg xmlns="{_NS}" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        f"<title>{_esc(title)}</title>",
        f'<rect x="0" y="0" width="{width}" height="{height}" '
        'fill="#ffffff"/>',
        f'<text x="{left}" y="38" font-family="Arial, sans-serif" '
        f'font-size="20" font-weight="bold" fill="#111111">'
        f'{_esc(title)}</text>',
        f'<text x="{left}" y="62" font-family="Arial, sans-serif" '
        f'font-size="12" fill="#333333">All {len(ordered)} K/L settings; '
        'each cell shows K/L, value and seed min..max.</text>',
    ]

    for col_index, l_value in enumerate(ls):
        x = left + col_index * cell_w + cell_w / 2.0
        parts.append(
            f'<text x="{x:.3f}" y="{top - 16}" text-anchor="middle" '
            'font-family="Arial, sans-serif" font-size="12" font-weight="bold" '
            f'fill="#111111">L={l_value}</text>')
    for row_index, k_value in enumerate(ks):
        y = top + row_index * cell_h + cell_h / 2.0 + 4
        parts.append(
            f'<text x="{left - 12}" y="{y:.3f}" text-anchor="end" '
            'font-family="Arial, sans-serif" font-size="12" font-weight="bold" '
            f'fill="#111111">K={k_value}</text>')

    for row_index, k_value in enumerate(ks):
        for col_index, l_value in enumerate(ls):
            key = (k_value, l_value)
            if key not in cells:
                _fail(f"missing heatmap cell for K={k_value},L={l_value}")
            value, low, high = cells[key]
            color, ratio = _shade(value, scale_low, scale_high)
            text_color = "#ffffff" if ratio > 0.55 else "#111111"
            x = left + col_index * cell_w
            y = top + row_index * cell_h
            parts.append(
                f'<rect class="heatmap-cell" data-k="{k_value}" '
                f'data-l="{l_value}" x="{x}" y="{y}" width="{cell_w}" '
                f'height="{cell_h}" fill="{color}" stroke="#ffffff" '
                'stroke-width="1.5"/>')
            if metric == "recall":
                value_text = f"recall={value:.3f}"
                range_text = f"seed min..max={low:.3f}..{high:.3f}"
            else:
                value_text = f"time={value:.4f} ms"
                range_text = f"seed min..max={low:.4f}..{high:.4f} ms"
            parts.append(
                f'<text x="{x + 6}" y="{y + 22}" font-family="Arial, '
                f'sans-serif" font-size="11" font-weight="bold" '
                f'fill="{text_color}">K={k_value},L={l_value}</text>')
            parts.append(
                f'<text x="{x + 6}" y="{y + 42}" font-family="Arial, '
                f'sans-serif" font-size="11" fill="{text_color}">'
                f'{_esc(value_text)}</text>')
            parts.append(
                f'<text x="{x + 6}" y="{y + 62}" font-family="Arial, '
                f'sans-serif" font-size="10" fill="{text_color}">'
                f'{_esc(range_text)}</text>')

    legend_x = left
    legend_y = top + grid_h + 18
    parts.append(
        f'<text x="{legend_x}" y="{legend_y - 6}" font-family="Arial, '
        f'sans-serif" font-size="11" fill="#111111">{_esc(scale_title)}</text>')
    if metric == "recall":
        parts.extend(_legend_color_bar(
            legend_x, legend_y + 4, "0.0", "1.0"))
    else:
        parts.extend(_legend_color_bar(
            legend_x, legend_y + 4, f"{scale_low:.4f} ms",
            f"{scale_high:.4f} ms"))

    y = caption_y
    for line in caption_lines:
        parts.append(
            f'<text x="{left}" y="{y}" font-family="Arial, sans-serif" '
            f'font-size="11" fill="#222222">{line}</text>')
        y += 23
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def _render(bundle, split, chart):
    if chart == "recall_vs_time":
        return _render_recall_vs_time(bundle, split)
    if chart == "recall_heatmap":
        return _render_heatmap(bundle, split, "recall")
    if chart == "query_time_heatmap":
        return _render_heatmap(bundle, split, "time")
    _fail("unknown chart type")


def write_dataset_charts(bundle, output_dir):
    """Write the six deterministic dataset SVG charts; never overwrite."""
    if getattr(bundle, "run_id", None) is None:
        _fail("invalid result bundle")
    directory = Path(output_dir)
    try:
        if directory.exists() and not directory.is_dir():
            _fail("chart output_dir is not a directory")
        if directory.exists():
            for name in _CHART_FILES:
                if (directory / name).exists():
                    _fail(f"refusing to overwrite existing chart file: {name}")
    except OSError as error:
        raise ChartError("cannot inspect chart output directory") from error

    outputs = []
    for split in _SPLITS:
        outputs.append((f"{split}_recall_vs_query_time.svg", split,
                        "recall_vs_time"))
    for split in _SPLITS:
        outputs.append((f"{split}_recall_heatmap.svg", split,
                        "recall_heatmap"))
    for split in _SPLITS:
        outputs.append((f"{split}_query_time_heatmap.svg", split,
                        "query_time_heatmap"))
    if tuple(name for name, _, _ in outputs) != _CHART_FILES:
        _fail("chart output order differs from contract")

    encoded = []
    for name, split, chart in outputs:
        text = _render(bundle, split, chart)
        encoded.append((name, text.encode("utf-8")))

    try:
        if not directory.exists():
            directory.mkdir(parents=True)
        paths = []
        for name, data in encoded:
            path = directory / name
            with path.open("xb") as handle:
                handle.write(data)
            paths.append(path)
    except OSError as error:
        raise ChartError("cannot write chart output") from error
    return tuple(paths)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build deterministic Stage 8 SVG charts from a completed "
                    "D-122 benchmark run")
    parser.add_argument("results_root")
    parser.add_argument("run_id")
    parser.add_argument("output_dir", nargs="?", default=None)
    arguments = parser.parse_args(argv)
    output_dir = (Path(arguments.output_dir) if arguments.output_dir
                  else Path("results") / "charts" / arguments.run_id)
    try:
        bundle = build_result_bundle(Path(arguments.results_root),
                                     arguments.run_id)
        paths = write_dataset_charts(bundle, output_dir)
    except (SummaryError, ChartError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"run_id": bundle.run_id,
                      "files": [path.as_posix() for path in paths]},
                     ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
