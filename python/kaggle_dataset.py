"""Acquire the approved CelebA source through the user's official Kaggle CLI."""

import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tempfile
import zipfile

from .celeba_manifest import build_celeba_manifest
from .embedding_backends import file_hash
from .project_config import kaggle_executable


DATASET = "jessicali9530/celeba-dataset"
_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *("COM" + str(i) for i in range(1, 10)),
                     *("LPT" + str(i) for i in range(1, 10))}


class DatasetSetupError(ValueError):
    pass


def extract_checked(archive, destination):
    """Extract only new regular files/directories; reject escaping/linked paths."""
    root = Path(destination).resolve()
    root.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive) as zipped:
        if sum(item.file_size for item in zipped.infolist()) > shutil.disk_usage(root).free:
            raise DatasetSetupError("Not enough free space for the advertised extracted dataset size.")
        for member in zipped.infolist():
            name = member.filename.replace("\\", "/")
            parts = PurePosixPath(name)
            if (parts.is_absolute() or ".." in parts.parts or
                    any(any(c in part for c in ':\x00<>"|?*') or
                        part.endswith((" ", ".")) or
                        part.split(".")[0].upper() in _WINDOWS_RESERVED
                        for part in parts.parts) or
                    stat.S_ISLNK(member.external_attr >> 16)):
                raise DatasetSetupError("Archive contains an unsafe path or symbolic link.")
            target = (root / Path(*parts.parts)).resolve()
            if not target.is_relative_to(root):
                raise DatasetSetupError("Archive member escapes the extraction directory.")
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(member) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, length=1024 * 1024)


def acquire(target, *, accept_terms=False, archive=None, runner=subprocess.run):
    """Publish a new local dataset only after strict frozen-manifest validation."""
    if not accept_terms:
        raise DatasetSetupError("Read the Kaggle/CelebA terms, then pass --accept-dataset-terms explicitly.")
    destination = Path(target).resolve()
    if destination.exists():
        raise DatasetSetupError("Dataset destination already exists; configure that folder or choose a new destination.")
    executable = None
    if archive is None:
        executable = kaggle_executable()
        if executable is None:
            raise DatasetSetupError("Kaggle CLI is missing. Install/authenticate it explicitly as documented in docs/PORTABLE_SETUP.md.")
    elif not Path(archive).is_file():
        raise DatasetSetupError("The supplied local ZIP archive does not exist.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".celeba-download-", dir=destination.parent))
    try:
        if archive is None:
            completed = runner([executable, "datasets", "download", "-d", DATASET,
                                "-p", str(staging)], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                               check=False)
            if completed.returncode != 0:
                raise DatasetSetupError("Kaggle download failed. Check CLI login, dataset access/terms and network; no credentials were logged.")
            archives = list(staging.glob("*.zip"))
            if len(archives) != 1:
                raise DatasetSetupError("Kaggle did not produce exactly one dataset ZIP; inspect the local staging folder.")
            archive_path = archives[0]
        else:
            archive_path = Path(archive).resolve()
        extracted = staging / "extracted"
        extract_checked(archive_path, extracted)
        source = extracted
        # Accept a single enclosing archive folder, without changing any image refs.
        if not (source / "list_eval_partition.csv").is_file():
            children = [p for p in source.iterdir() if p.is_dir()]
            if len(children) == 1 and (children[0] / "list_eval_partition.csv").is_file():
                source = children[0]
        manifest = build_celeba_manifest(source)
        receipt = {"format": "SFRDATASETDOWNLOAD", "version": 1, "dataset": DATASET,
                   "requested_release": "Kaggle current release; accepted only if frozen content checks match",
                   "archive_sha256": file_hash(archive_path),
                   "source_csv_sha256": manifest.source_csv_sha256,
                   "selection_sha256": manifest.combined_sha256,
                   "selected_counts": {name: len(getattr(manifest, name))
                                       for name in ("gallery", "validation", "test")}}
        with (source / "sfr_download_receipt.json").open("x", encoding="utf-8") as handle:
            json.dump(receipt, handle, indent=2)
            handle.write("\n")
        if destination.exists():
            raise DatasetSetupError("Dataset destination appeared during download; refusing to replace it.")
        source.rename(destination)
        # Keep original ZIP/staging for provenance/recovery; no recursive deletion.
        return destination
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
        if isinstance(error, DatasetSetupError):
            raise
        raise DatasetSetupError("Dataset validation/extraction failed; existing data is unchanged and staging is preserved.") from error
