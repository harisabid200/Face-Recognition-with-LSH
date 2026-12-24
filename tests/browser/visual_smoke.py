"""One-off local browser smoke for the approved visual search page."""

import asyncio
import json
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
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                external = []

                def local_only(route):
                    if route.request.url.startswith(base + "/"):
                        route.continue_()
                    else:
                        external.append(route.request.url)
                        route.abort()

                page.route("**/*", local_only)
                page.goto(base + "/", wait_until="networkidle", timeout=30000)
                assert page.title() == "Face Photo Search"
                page.locator("#image").set_input_files(str(query))
                assert page.locator("#query-preview").is_visible()
                with page.expect_response(
                    lambda response: response.url.endswith("/search") and
                    response.request.method == "POST", timeout=120000,
                ) as event:
                    page.get_by_role("button", name="Search photos").click()
                response = event.value
                result = response.json()
                assert response.status == 200 and result["status"] == "UNVERIFIED"
                assert len(result["ranked_candidates"]) == 5
                page.locator("#results-grid .photo-card").first.wait_for(timeout=15000)
                assert page.locator("#results-grid .photo-card").count() == 5
                assert page.locator("#result-status").inner_text() == "Identity unverified"
                first_image = page.locator("#results-grid img").first
                first_image.scroll_into_view_if_needed()
                page.wait_for_function(
                    "img => img.complete && img.naturalWidth > 0",
                    arg=first_image.element_handle(), timeout=30000,
                )
                widths = []
                for card_image in page.locator("#results-grid img").all():
                    card_image.scroll_into_view_if_needed()
                    page.wait_for_function(
                        "img => img.complete && img.naturalWidth > 0",
                        arg=card_image.element_handle(), timeout=30000,
                    )
                    widths.append(card_image.evaluate("img => img.naturalWidth"))
                assert len(widths) == 5 and min(widths) > 0
                assert first_image.get_attribute("src") == result["ranked_candidates"][0]["photo_url"]
                assert page.locator("#predicted-group").is_hidden()
                assert external == [], external
                shot = root / "local_assets" / "visual_search_smoke.png"
                page.screenshot(path=str(shot), full_page=True)
                grouped = dict(result)
                grouped["candidate_group_unverified"] = [
                    {"face_id": item["face_id"], "photo_url": item["photo_url"]}
                    for item in result["ranked_candidates"][:2]
                ]
                grouped["grouping_available"] = True
                grouped["grouping_reason"] = "PREDICTED_UNVERIFIED"
                page.route(base + "/search", lambda route: route.fulfill(
                    status=200, content_type="application/json", body=json.dumps(grouped)))
                page.get_by_role("button", name="Search photos").click()
                page.locator("#group-grid .photo-card").first.wait_for(timeout=15000)
                assert page.locator("#group-heading").inner_text() == "Predicted photo group (unverified)"
                assert page.locator("#group-grid .photo-card").count() == 2
                assert page.locator("#group-note").inner_text().endswith("not been verified.")
                print(json.dumps({"search_http": response.status,
                                  "ranked_cards": page.locator("#results-grid .photo-card").count(),
                                  "predicted_group_cards": page.locator("#group-grid .photo-card").count(),
                                  "first_image_natural_width": first_image.evaluate("img => img.naturalWidth"),
                                  "all_image_widths": widths,
                                  "status": page.locator("#result-status").inner_text(),
                                  "external_requests": len(external),
                                  "bound_host": bound[0][0],
                                  "screenshot": str(shot)}))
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
