"""Local one-shot browser smoke; ignored test artifact, not a project dependency."""

import asyncio
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import uvicorn
from playwright.sync_api import sync_playwright

from python.api import create_app
from python.application_service import SearchService
from python.embedding_artifacts import read_artifacts
from python.face_embedding import DlibFaceEmbedder
from python.gallery_catalog import GalleryCatalog
from python.worker_client import WorkerClient


def main():
    root = Path(__file__).resolve().parents[2]
    run_dir = root / "local_assets" / "derived" / "celeba_d037_dlib2001_v1"
    image_root = Path(r"C:\Users\DELL\Downloads\archive")
    model_dir = root / "local_assets" / "models"
    audit, _ = read_artifacts(run_dir)
    accepted = next(row for row in audit["splits"]["validation"]["entries"]
                    if row["status"] == "accepted")
    query = image_root / accepted["image_ref"]
    worker = WorkerClient(run_dir=run_dir, worker_executable=root / "sfr_worker.exe",
                          k=4, l=1, seed=1)
    server = None
    thread = None
    try:
        catalog = GalleryCatalog(run_dir, image_root)
        embedder = DlibFaceEmbedder(
            model_dir / "shape_predictor_5_face_landmarks.dat",
            model_dir / "dlib_face_recognition_resnet_model_v1.dat",
        )
        worker.start()
        app = create_app(SearchService(embedder, worker, catalog,
                                       query_temp_dir=root / "local_assets"))
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0,
                                               log_level="warning"))
        thread = threading.Thread(target=lambda: asyncio.run(server.serve()), daemon=True)
        thread.start()
        for _ in range(300):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started, "Uvicorn failed to start"
        bound = [sock.getsockname() for item in server.servers for sock in item.sockets]
        assert len(bound) == 1 and bound[0][0] == "127.0.0.1", bound
        base = f"http://127.0.0.1:{bound[0][1]}"

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            try:
                page = browser.new_page()
                failures = []
                blocked_external = []

                def local_only(route):
                    if route.request.url.startswith(base + "/"):
                        route.continue_()
                    else:
                        blocked_external.append(route.request.url)
                        route.abort()

                page.route("**/*", local_only)
                page.on("requestfailed", lambda item: failures.append((item.url, item.failure)))
                page.goto(base + "/docs", wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(5000)
                print({"title": page.title(),
                       "op_ids": page.locator(".opblock").evaluate_all(
                           "items => items.map(item => item.id)"),
                       "body_start": page.locator("body").inner_text()[:250],
                       "failed_requests": failures[:5]})
                operation = page.locator('.opblock:has-text("/search")')
                operation.wait_for(timeout=15000)
                operation.locator(".opblock-summary").click()
                operation.get_by_role("button", name="Try it out").click()
                operation.locator('input[type="file"]').set_input_files(str(query))
                with page.expect_response(
                    lambda response: response.url.endswith("/search") and
                    response.request.method == "POST", timeout=120000,
                ) as event:
                    operation.get_by_role("button", name="Execute").click()
                response = event.value
                result = response.json()
                assert response.status == 200 and result["status"] == "UNVERIFIED", result
                assert len(result["ranked_candidates"]) == 5, result
                assert page.locator(".responses-wrapper").count() > 0
                photo_url = result["ranked_candidates"][0]["photo_url"]
                image_response = page.goto(base + photo_url, wait_until="load",
                                           timeout=30000)
                assert image_response.status == 200
                assert "image/jpeg" in image_response.headers.get("content-type", "")
                assert blocked_external == [], blocked_external
                print({"swagger_file_picker": "PASS", "swagger_execute": "PASS",
                       "search_http": response.status,
                       "ranked_count": len(result["ranked_candidates"]),
                       "photo_http": image_response.status,
                       "bound_host": bound[0][0],
                       "external_requests": len(blocked_external)})
            finally:
                browser.close()
    finally:
        if server is not None:
            server.should_exit = True
        if thread is not None:
            thread.join(timeout=20)
        worker.close()


if __name__ == "__main__":
    main()
