import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.main import app


class WebTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_page_and_assets(self):
        page = self.client.get("/app/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("frame-ancestors 'none'", page.headers["content-security-policy"])
        for asset in ("/app/app.js", "/app/app.css"):
            self.assertIn(asset, page.text)
            response = self.client.get(asset)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(self.client.get("/").json()["status"], "running")

    def test_only_public_assets(self):
        for path in (".env", "main.py", "%2e%2e%2fREADME.md", "history.sqlite3"):
            self.assertEqual(self.client.get("/app/" + path).status_code, 404)

    def test_video_rejected(self):
        for endpoint in ("/api/upload", "/api/predict"):
            response = self.client.post(endpoint, files={
                "file": ("clip.mp4", bytes.fromhex("000000186674797069736f6d"), "video/mp4")
            })
            self.assertEqual(response.status_code, 415)
            self.assertEqual(response.json()["error"]["code"], "invalid_image")
