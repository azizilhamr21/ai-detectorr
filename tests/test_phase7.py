import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory

from local_client import local_client

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.main import app


class WebTests(unittest.TestCase):
    def setUp(self):
        self.client = local_client(self, app)
        self.addCleanup(self.client.close)

    def test_page_and_assets(self):
        page = self.client.get("/app/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("frame-ancestors 'none'", page.headers["content-security-policy"])
        self.assertNotIn("/src/", page.text)
        for asset in ("/app/app.js", "/app/app.css"):
            self.assertIn(asset, page.text)
            response = self.client.get(asset)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(self.client.get("/").json()["status"], "running")

    def test_missing_build(self):
        with TemporaryDirectory() as root, patch("app.main.WEB_ROOT", Path(root)):
            response = self.client.get("/app/")
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["error"]["code"], "frontend_missing")

    def test_only_public_assets(self):
        for path in (".env", "main.py", "%2e%2e%2fREADME.md", "history.sqlite3",
                     "package.json", "vite.config.ts", "src/main.tsx", "app.js.map"):
            self.assertEqual(self.client.get("/app/" + path).status_code, 404)

    def test_video_rejected(self):
        for endpoint in ("/api/upload", "/api/predict"):
            response = self.client.post(endpoint, files={
                "file": ("clip.mp4", bytes.fromhex("000000186674797069736f6d"), "video/mp4")
            })
            self.assertEqual(response.status_code, 415)
            self.assertEqual(response.json()["error"]["code"], "invalid_image")
