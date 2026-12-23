"""API-09: the local visual search page and assets are reachable."""

import re
import unittest
from pathlib import Path

from python.api import create_app
from tests.asgi_probe import request


class VisualSearchPageTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(None)

    def test_api09_root_has_upload_form_and_result_sections(self):
        response = request(self.app, "GET", "/")
        self.assertEqual(response.status, 200)
        html = response.body.decode("utf-8")
        self.assertIn('id="search-form"', html)
        self.assertIn('id="results-grid"', html)
        self.assertIn('id="predicted-group"', html)
        self.assertIn('src="/ui-assets/search.js"', html)
        self.assertIn('href="/ui-assets/search.css"', html)
        for url in re.findall(r'(?:src|href)="([^"]+)"', html):
            self.assertTrue(url.startswith(("/", "data:")), url)

    def test_api09_local_assets_serve_exact_files(self):
        asset_dir = Path(__file__).resolve().parents[1] / "python" / "static" / "search_ui"
        for name in ("search.js", "search.css"):
            with self.subTest(name=name):
                response = request(self.app, "GET", "/ui-assets/" + name)
                self.assertEqual(response.status, 200)
                self.assertEqual(response.body, (asset_dir / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
