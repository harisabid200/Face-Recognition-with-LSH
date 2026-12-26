"""Local setup checks and one-command launch; installs/downloads nothing implicitly."""

import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .project_config import ROOT, ConfigError, initialize, load_config, kaggle_executable
from .embedding_backends import FACENET_FILENAME, model_profile
from .embedding_profile import FACENET_RUNTIME


def recognition_path(config):
    filename = (FACENET_FILENAME if config.embedding_backend == "facenet128" else
                "dlib_face_recognition_resnet_model_v1.dat")
    return config.model_dir / filename


def configured_profile(config, *, require_runtime=True):
    return model_profile(config.embedding_backend,
                         config.model_dir / "shape_predictor_5_face_landmarks.dat",
                         recognition_path(config), require_runtime=require_runtime)


def check_models(config):
    try:
        configured_profile(config, require_runtime=False)
        return True
    except (OSError, ValueError):
        return False


def doctor(config):
    from .embedding_artifacts import read_artifacts
    checks = {"windows_worker_platform": os.name == "nt",
              "tested_python_3_13": sys.version_info[:2] == (3, 13),
              "cpp_compiler": shutil.which("g++") is not None,
              "make": shutil.which("mingw32-make") is not None,
              "worker": config.worker.is_file(),
              "models_verified": check_models(config),
              "dataset_directory": config.dataset_root.is_dir(),
              "kaggle_cli_optional": kaggle_executable() is not None}
    packages = {}
    for package in ("dlib", "numpy", "Pillow", "fastapi", "uvicorn", "python-multipart"):
        try:
            packages[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            packages[package] = None
    if config.embedding_backend == "facenet128":
        try:
            packages["tensorflow"] = metadata.version("tensorflow")
        except metadata.PackageNotFoundError:
            packages["tensorflow"] = None
    checks["python_packages"] = all(packages.values()) and packages["dlib"] == "20.0.1"
    if config.embedding_backend == "facenet128":
        checks["python_packages"] = checks["python_packages"] and packages["tensorflow"] == FACENET_RUNTIME
    try:
        audit, parsed = read_artifacts(config.artifact_dir)
        checks["saved_embeddings_verified"] = True
        try:
            checks["saved_model_matches"] = audit["model"] == configured_profile(config, require_runtime=False)
        except (OSError, ValueError):
            checks["saved_model_matches"] = False
        checks["accepted_photos_present"] = all(
            (config.dataset_root / row["image_ref"]).resolve().is_relative_to(config.dataset_root) and
            (config.dataset_root / row["image_ref"]).is_file()
            for split in audit["splits"].values() for row in split["entries"]
            if row["status"] == "accepted")
        counts = {name: len(data[0]) for name, data in parsed.items()}
    except (ValueError, OSError):
        checks["saved_embeddings_verified"] = False
        checks["saved_model_matches"] = False
        checks["accepted_photos_present"] = False
        counts = {}
    required = ("windows_worker_platform", "worker", "models_verified", "python_packages",
                "saved_embeddings_verified", "saved_model_matches", "accepted_photos_present")
    return {"embedding_backend": config.embedding_backend,
            "checks": checks, "packages": packages, "accepted_counts": counts,
            "ready_to_run": all(checks[name] for name in required),
            "next_steps": "See docs/PORTABLE_SETUP.md for missing prerequisites; doctor never installs anything."}


def prepare(config):
    from .embedding_artifacts import read_artifacts
    if config.artifact_dir.exists():
        audit, _ = read_artifacts(config.artifact_dir)
        if audit["model"] != configured_profile(config, require_runtime=False):
            raise ConfigError("Saved bundle belongs to a different embedding backend/weights; use a separate run directory.")
        print("Verified existing embedding bundle; no inference repeated.")
        return
    if config.artifact_dir.parent != (ROOT / "local_assets" / "derived").resolve():
        raise ConfigError("New bundles must use local_assets/derived/<run_id>; existing bundles may be elsewhere.")
    if not check_models(config):
        raise ConfigError("Selected model files/profile are missing or hashes differ; see docs/FACENET_SETUP.md.")
    configured_profile(config)
    subprocess.run([sys.executable, "-m", "python.run_celeba_embeddings",
                    "--dataset-root", str(config.dataset_root), "--run-id", config.artifact_dir.name,
                    "--model-dir", str(config.model_dir),
                    "--embedding-backend", config.embedding_backend], cwd=ROOT, check=True)


def launch(config):
    report = doctor(config)
    if not report["ready_to_run"]:
        missing = [key for key, ok in report["checks"].items()
                   if not ok and key not in ("kaggle_cli_optional", "make", "cpp_compiler", "tested_python_3_13")]
        raise ConfigError("Setup incomplete: " + ", ".join(missing) + ". Run doctor; see docs/PORTABLE_SETUP.md.")
    from .run_api import main as run_api
    config.query_temp_dir.mkdir(parents=True, exist_ok=True)
    run_api(["--run-dir", str(config.artifact_dir), "--image-root", str(config.dataset_root),
             "--worker", str(config.worker),
             "--landmark-model", str(config.model_dir / "shape_predictor_5_face_landmarks.dat"),
             "--recognition-model", str(recognition_path(config)),
             "--embedding-backend", config.embedding_backend,
             "--query-temp-dir", str(config.query_temp_dir), "--k", str(config.k), "--l", str(config.l),
             "--seed", str(config.seed), "--port", str(config.port)])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="local JSON config; paths resolve relative to this file")
    parser.add_argument("action", choices=("init", "doctor", "download", "build", "prepare", "run"))
    parser.add_argument("--accept-dataset-terms", action="store_true",
                        help="acknowledge the selected Kaggle/CelebA terms for local download/import")
    parser.add_argument("--archive", type=Path,
                        help="use an existing selected-source ZIP instead of contacting Kaggle")
    args = parser.parse_args(argv)
    try:
        if args.action == "init":
            print("Created " + str(initialize(args.config)))
            return 0
        config = load_config(args.config)
        if args.action == "doctor":
            report = doctor(config)
            print(json.dumps(report, indent=2))
            return 0 if report["ready_to_run"] else 1
        if args.action == "download":
            from .kaggle_dataset import DatasetSetupError, acquire
            try:
                target = acquire(config.dataset_root, accept_terms=args.accept_dataset_terms,
                                 archive=args.archive)
            except DatasetSetupError as error:
                raise ConfigError(str(error)) from error
            print("Validated dataset ready at " + str(target))
        elif args.action == "build":
            make = shutil.which("mingw32-make")
            if os.name != "nt" or make is None or shutil.which("g++") is None:
                raise ConfigError("The current worker requires Windows, MinGW g++ and mingw32-make; see setup guide.")
            if config.worker != ROOT / "sfr_worker.exe":
                raise ConfigError("The build command targets this repository's sfr_worker.exe; adjust worker path or build manually.")
            subprocess.run([make, "build-worker"], cwd=ROOT, check=True)
        elif args.action == "prepare":
            prepare(config)
        else:
            launch(config)
        return 0
    except ConfigError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError, ImportError, subprocess.SubprocessError):
        # No environment values, credentials or downloader output are logged here.
        print("Setup command failed. Check paths/prerequisites with doctor and docs/PORTABLE_SETUP.md.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
