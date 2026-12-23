"""Read the approved Stage 8 grid and describe its deterministic run order.

This module plans runs only. It does not load vectors, start workers or time searches.
"""

from dataclasses import dataclass
import json
from pathlib import Path


_GRID_PATH = Path(__file__).with_name("benchmark_grid.json")
_APPROVED = {
    "version": 1,
    "decisions": ["D-042", "D-044"],
    "k_values": [4, 8, 12, 16],
    "l_values": [1, 2, 4, 8, 16],
    "seeds": [1, 2, 3],
    "r": 5,
    "splits": ["validation", "test"],
}


class PlanError(ValueError):
    """The benchmark configuration differs from the approved contract."""


@dataclass(frozen=True)
class ExactBaseline:
    split: str
    r: int = 5


@dataclass(frozen=True)
class IndexRun:
    k: int
    l: int
    seed: int
    splits: tuple[str, str]
    r: int


def _unique_pairs(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise PlanError("duplicate benchmark configuration field")
        value[key] = item
    return value


def _read_approved_grid(path: Path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"),
                          object_pairs_hook=_unique_pairs)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise PlanError("cannot read benchmark configuration") from error

    if type(data) is not dict or set(data) != set(_APPROVED):
        raise PlanError("unexpected benchmark configuration fields")
    if type(data["version"]) is not int or type(data["r"]) is not int:
        raise PlanError("invalid benchmark configuration number")
    for key in ("k_values", "l_values", "seeds"):
        if type(data[key]) is not list or any(type(item) is not int for item in data[key]):
            raise PlanError("invalid benchmark grid values")
    for key in ("decisions", "splits"):
        if type(data[key]) is not list or any(type(item) is not str for item in data[key]):
            raise PlanError("invalid benchmark configuration labels")
    if data != _APPROVED:
        raise PlanError("benchmark configuration differs from D-042/D-044")
    return data


def load_plan(config_path=None) -> tuple[ExactBaseline | IndexRun, ...]:
    """Return two exact baselines followed by 60 index runs in approved order."""
    grid = _read_approved_grid(Path(config_path) if config_path is not None else _GRID_PATH)
    splits = tuple(grid["splits"])
    plan = [ExactBaseline(split, grid["r"]) for split in splits]
    for k in grid["k_values"]:
        for l in grid["l_values"]:
            for seed in grid["seeds"]:
                plan.append(IndexRun(k, l, seed, splits, grid["r"]))
    return tuple(plan)
