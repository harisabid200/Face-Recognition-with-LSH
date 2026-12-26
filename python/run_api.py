"""Start the approved local API with an explicit frozen gallery and worker."""

import argparse
from pathlib import Path

import uvicorn

from .api import create_app
from .application_service import SearchService
from .embedding_backends import create_embedder, model_profile, require_gallery_profile
from .gallery_catalog import GalleryCatalog
from .worker_client import WorkerClient


def _port(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("port must be an integer") from error
    if number < 1 or number > 65535:
        raise argparse.ArgumentTypeError("port must be in 1..65535")
    return number


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local face search Swagger API")
    parser.add_argument("--run-dir", type=Path, required=True,
                        help="verified frozen embedding artifact directory")
    parser.add_argument("--image-root", type=Path, required=True,
                        help="root containing accepted gallery photos")
    parser.add_argument("--worker", type=Path, required=True,
                        help="compiled persistent C++ worker executable")
    parser.add_argument("--landmark-model", type=Path, required=True)
    parser.add_argument("--recognition-model", type=Path, required=True)
    parser.add_argument("--embedding-backend", choices=("dlib", "facenet128"), default="dlib")
    parser.add_argument("--query-temp-dir", type=Path, required=True)
    parser.add_argument("--k", type=int, required=True)
    parser.add_argument("--l", type=int, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--tau", type=str)
    parser.add_argument("--startup-timeout", type=float, default=300.0)
    parser.add_argument("--search-timeout", type=float, default=60.0)
    parser.add_argument("--port", type=_port, required=True)
    return parser


def main(argv=None) -> None:
    parser = make_parser()
    args = parser.parse_args(argv)
    temp_root = args.query_temp_dir.resolve(strict=True)
    if not temp_root.is_dir():
        parser.error("query temp directory must be an existing directory")

    try:
        expected = model_profile(args.embedding_backend, args.landmark_model, args.recognition_model)
        require_gallery_profile(args.run_dir, expected)
    except (OSError, ValueError, ImportError) as error:
        parser.error("selected embedding profile/gallery is unavailable or incompatible: " + str(error))

    worker = WorkerClient(run_dir=args.run_dir, worker_executable=args.worker,
                          k=args.k, l=args.l, seed=args.seed, tau=args.tau,
                          startup_timeout=args.startup_timeout,
                          search_timeout=args.search_timeout)
    catalog = GalleryCatalog(args.run_dir, args.image_root)
    embedder = create_embedder(args.embedding_backend, args.landmark_model, args.recognition_model)
    try:
        worker.start()
        service = SearchService(embedder, worker, catalog, query_temp_dir=temp_root)
        app = create_app(service)
        uvicorn.run(app, host="127.0.0.1", port=args.port, reload=False, workers=1)
    finally:
        try:
            worker.close()
        finally:
            close = getattr(embedder, "close", None)
            if close is not None:
                close()


if __name__ == "__main__":
    main()
