"""D-045 Pareto frontier from complete seed-level validation summaries."""

from dataclasses import dataclass
import math

from .benchmark_plan import IndexRun, load_plan

_MAX_U64 = (1 << 64) - 1


class FrontierError(ValueError):
    """Validation evidence is incomplete or invalid."""


@dataclass(frozen=True)
class SeedValidation:
    split: str
    k: int
    l: int
    seed: int
    mean_final_recall_at_5: float
    median_algorithm_ns: int | float


@dataclass(frozen=True)
class FrontierSetting:
    k: int
    l: int
    mean_final_recall_at_5: float
    median_algorithm_ns: int | float
    seeds: tuple[SeedValidation, SeedValidation, SeedValidation]
    on_frontier: bool


def validation_frontier(rows: tuple[SeedValidation, ...]) -> tuple[FrontierSetting, ...]:
    """Keep all 20 settings; mark nondominated settings using validation only."""
    plan = tuple(step for step in load_plan() if isinstance(step, IndexRun))
    expected = {(step.k, step.l, step.seed) for step in plan}
    if type(rows) is not tuple or len(rows) != len(plan):
        raise FrontierError("exactly 60 validation seed summaries are required")

    by_key = {}
    for row in rows:
        if not isinstance(row, SeedValidation):
            raise FrontierError("invalid validation summary record")
        key = (row.k, row.l, row.seed)
        if (row.split != "validation" or
                any(type(value) is not int for value in key) or
                key not in expected or key in by_key or
                type(row.mean_final_recall_at_5) not in (int, float) or
                not 0 <= row.mean_final_recall_at_5 <= 1 or
                not math.isfinite(row.mean_final_recall_at_5) or
                type(row.median_algorithm_ns) not in (int, float) or
                not 0 <= row.median_algorithm_ns <= _MAX_U64 or
                not math.isfinite(row.median_algorithm_ns)):
            raise FrontierError("invalid or duplicate validation seed summary")
        by_key[key] = row
    if set(by_key) != expected:
        raise FrontierError("missing validation seed summary")

    grouped = []
    settings_order = tuple(dict.fromkeys((step.k, step.l) for step in plan))
    for k, l in settings_order:
        seeds = tuple(by_key[(k, l, seed)] for seed in (1, 2, 3))
        recall = math.fsum(row.mean_final_recall_at_5 for row in seeds) / 3
        time_ns = sorted(row.median_algorithm_ns for row in seeds)[1]
        grouped.append((k, l, recall, time_ns, seeds))

    settings = []
    for k, l, recall, time_ns, seeds in grouped:
        dominated = any(
            (other_recall >= recall and other_time <= time_ns and
             (other_recall > recall or other_time < time_ns))
            for _, _, other_recall, other_time, _ in grouped
        )
        settings.append(FrontierSetting(k, l, recall, time_ns, seeds,
                                        not dominated))
    return tuple(settings)
