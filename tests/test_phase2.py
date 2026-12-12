"""Run from the project root: python -m unittest discover -s tests -p test_phase2.py -v"""
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from local_client import local_client
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.main import MAX_REQUEST_BYTES, app
from app.image_validation import MAX_FILE_BYTES


def sample(fmt="PNG", size=(32, 24)):
    output = BytesIO()
    Image.new("RGB", size, "blue").save(output, format=fmt)
    return output.getvalue()


class Phase2Tests(unittest.TestCase):
    def setUp(self):
        self.client = local_client(self, app)
        self.addCleanup(self.client.close)

    def upload(self, data, name="test.png", mime="image/png"):
        return self.client.post("/api/upload", files={"file": (name, data, mime)})

    def check_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.json()["error"]["code"], code)

    def test_root(self):
        self.assertEqual(self.client.get("/").json()["status"], "running")

    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json()["model"], "not_loaded")

    def test_info(self):
        info = self.client.get("/api/info").json()
        self.assertFalse(info["model_loaded"])
        self.assertEqual(info["limits"]["max_file_bytes"], MAX_FILE_BYTES)

    def test_docs(self):
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertIn("/api/upload", self.client.get("/openapi.json").json()["paths"])

    def test_png(self):
        response = self.upload(sample())
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["image"]["width"], 32)
        self.assertEqual(result["image"]["height"], 24)
        self.assertEqual(result["image"]["format"], "PNG")
        self.assertIsNone(result["detection"]["confidence"])
        self.assertIsNone(result["detection"]["label"])
        self.assertFalse(result["stored"])

    def test_jpeg(self):
        response = self.upload(sample("JPEG"), "test.jpg", "image/jpeg")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["image"]["format"], "JPEG")

    def test_webp(self):
        response = self.upload(sample("WEBP"), "test.webp", "image/webp")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["image"]["format"], "WEBP")

    def test_fake_png(self):
        self.check_error(self.upload(b"not an image"), 415, "invalid_image")

    def test_empty(self):
        self.check_error(self.upload(b""), 400, "empty_file")

    def test_unsupported_gif(self):
        self.check_error(self.upload(sample("GIF"), "test.gif", "image/gif"), 415, "unsupported_format")

    def test_mime_mismatch(self):
        self.check_error(self.upload(sample(), "test.jpg", "image/jpeg"), 415, "mime_mismatch")

    def test_generic_mime(self):
        self.assertEqual(self.upload(sample(), "unknown", "application/octet-stream").status_code, 200)

    def test_corrupted_image(self):
        data = sample()
        self.check_error(self.upload(data[:-12]), 422, "corrupt_image")

    def test_file_limit(self):
        self.check_error(self.upload(b"x" * (MAX_FILE_BYTES + 1)), 413, "file_too_large")

    def test_request_limit(self):
        self.check_error(self.upload(b"x" * (MAX_REQUEST_BYTES + 1)), 413, "request_too_large")

    def test_streaming_request_limit(self):
        def body():
            for _ in range(12):
                yield b"x" * (1024 * 1024)
        response = self.client.post("/api/upload", content=body(), headers={"content-type": "multipart/form-data; boundary=test"})
        self.check_error(response, 413, "request_too_large")

    def test_pixel_limit(self):
        with patch("app.image_validation.MAX_PIXELS", 100):
            self.check_error(self.upload(sample()), 413, "image_too_large")

    def test_dimension_limit(self):
        with patch("app.image_validation.MAX_DIMENSION", 16):
            self.check_error(self.upload(sample()), 413, "image_too_large")

    def test_animated_png(self):
        stream = BytesIO()
        Image.new("RGB", (10, 10), "red").save(stream, format="PNG", save_all=True,
                    append_images=[Image.new("RGB", (10, 10), "blue")], duration=100, loop=0)
        self.check_error(self.upload(stream.getvalue()), 415, "animated_image")

    def test_missing_file(self):
        self.check_error(self.client.post("/api/upload"), 422, "invalid_request")

    def test_filename_not_used_as_path(self):
        response = self.upload(sample(), "../../escape.png")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertFalse(response.json()["stored"])
        self.assertNotIn("escape.png", response.text)

    def test_unknown_endpoint(self):
        self.check_error(self.client.get("/not-found"), 404, "http_404")

    def test_wrong_method(self):
        response = self.client.get("/api/upload")
        self.check_error(response, 405, "http_405")
        self.assertIn("POST", response.headers["allow"])


if __name__ == "__main__":
    unittest.main()
