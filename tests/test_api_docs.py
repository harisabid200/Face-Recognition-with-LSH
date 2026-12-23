"""API-05: Swagger documentation uses only local, pinned assets."""

import re
import unittest
from pathlib import Path

from python.api import create_app
from tests.asgi_probe import request


class LocalSwaggerTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(None)

    def test_api05_docs_references_only_local_assets(self):
        response = request(self.app, "GET", "/docs")
        self.assertEqual(response.status, 200)
        html = response.body.decode("utf-8")
        self.assertIn("Swagger UI", html)
        self.assertIn("/docs-assets/swagger-ui-bundle.js", html)
        self.assertIn("/docs-assets/swagger-ui.css", html)
        self.assertIn('"validatorUrl": null', html)
        for url in re.findall(r'(?:src|href)="([^"]+)"', html):
            self.assertTrue(url.startswith(("/", "data:")), url)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)
        self.assertEqual(request(self.app, "GET", "/redoc").status, 404)

    def test_api05_local_assets_are_served_unmodified(self):
        asset_dir = Path(__file__).resolve().parents[1] / "python" / "static" / "swagger_ui"
        for name, content_type in (("swagger-ui-bundle.js", "javascript"),
                                   ("swagger-ui.css", "text/css")):
            with self.subTest(name=name):
                response = request(self.app, "GET", "/docs-assets/" + name)
                self.assertEqual(response.status, 200)
                self.assertIn(content_type, response.headers["content-type"])
                self.assertEqual(response.body, (asset_dir / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
