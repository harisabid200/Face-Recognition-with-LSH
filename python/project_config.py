"""Portable local configuration. Relative paths belong to the config directory."""

from dataclasses import dataclass
import json
from pathlib import Path
import shutil
import sys


ROOT = Path(__file__).resolve().parents[1]
PATH_KEYS = ("dataset_root", "artifact_dir", "model_dir", "worker", "query_temp_dir")
FIELDS = {"version", *PATH_KEYS, "k", "l", "seed", "port"}


class ConfigError(ValueError):
    pass


def kaggle_executable():
    executable = shutil.which("kaggle")
    if executable is not None:
        return executable
    sibling = Path(sys.executable).with_name("kaggle.exe" if sys.platform == "win32" else "kaggle")
    return str(sibling) if sibling.is_file() else None


@dataclass(frozen=True)
class ProjectConfig:
    dataset_root: Path
    artifact_dir: Path
    model_dir: Path
    worker: Path
    query_temp_dir: Path
    k: int
    l: int
    seed: int
    port: int
    embedding_backend: str = "dlib"


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ConfigError("duplicate configuration key")
        value[key] = item
    return value


def load_config(path=None):
    file = Path(path).resolve() if path is not None else ROOT / "project.local.json"
    try:
        value = json.loads(file.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ConfigError("Cannot read configuration; run python -m python.project init first.") from error
    if type(value) is not dict or type(value.get("version")) is not int:
        raise ConfigError("invalid project configuration")
    if value["version"] == 1 and set(value) == FIELDS:
        backend = "dlib"
    elif (value["version"] == 2 and set(value) == FIELDS | {"embedding_backend"} and
          value["embedding_backend"] in ("dlib", "facenet128")):
        backend = value["embedding_backend"]
    else:
        raise ConfigError("configuration must match version 1 dlib or version 2 backend example")
    paths = {}
    for key in PATH_KEYS:
        text = value[key]
        if type(text) is not str or not text.strip() or "\x00" in text:
            raise ConfigError("invalid path setting: " + key)
        path_value = Path(text).expanduser()
        paths[key] = (file.parent / path_value).resolve()
    for key in ("k", "l", "seed", "port"):
        if type(value[key]) is not int:
            raise ConfigError("integer required: " + key)
    if (value["k"] < 1 or value["l"] < 1 or
            not 0 <= value["seed"] < 2**64 or not 1 <= value["port"] <= 65535):
        raise ConfigError("K/L must be positive, seed uint64, and port 1..65535")
    return ProjectConfig(**paths, embedding_backend=backend,
                         **{k: value[k] for k in ("k", "l", "seed", "port")})


def initialize(path=None):
    file = Path(path).resolve() if path is not None else ROOT / "project.local.json"
    # Exclusive creation preserves any existing local configuration.
    with file.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write((ROOT / "project.example.json").read_text(encoding="utf-8"))
    return file
