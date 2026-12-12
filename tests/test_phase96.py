import hashlib
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from local_client import local_client
from backend.app import main, research
from ml.baseline import LABELS, image_tensor
from ml.texture import variant


class TextureTests(unittest.TestCase):
    def test_hash_before_loading(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.npz"
            path.write_bytes(b"untrusted")
            with self.assertRaises(ValueError):
                research.verified(path, research.HEAD_HASH)
            self.assertEqual(len(research.HEAD_HASH), hashlib.sha256().digest_size * 2)

    def test_variants_leave_input_unchanged(self):
        im = Image.new("RGB", (512, 512))
        self.assertEqual(variant(im, "resize").size, (320, 320))
        self.assertEqual(variant(im, "jpeg").size, im.size)
        self.assertEqual(variant(im, "original").size, (512, 512))
        with self.assertRaises(ValueError):
            variant(im, "invalid")

    def test_label_order_and_preprocessing(self):
        self.assertEqual(LABELS, {0: "REAL", 1: "AI_GENERATED"})
        buf = BytesIO()
        Image.new("RGB", (1024, 1024), "red").save(buf, "PNG")
        x = image_tensor(buf)
        self.assertEqual(tuple(x.shape), (3, 32, 32))
        self.assertEqual(x[:, 0, 0].tolist(), [1, 0, 0])

    def test_invalid_image_does_not_load_research(self):
        client = self.enterContext(local_client(self, main.app))
        with patch.object(main.texture, "predict") as predict:
            response = client.post("/api/predict?compare_texture=true",
                                   files={"file": ("bad.png", b"bad", "image/png")})
            self.assertEqual(response.status_code, 415)
            predict.assert_not_called()
