from io import BytesIO
import unittest

from PIL import Image

from scripts.evaluate99 import inspect_pixels, variants
from scripts.fetch910 import read
from scripts.train910 import accept


class TrainingTests(unittest.TestCase):
    def test_reserved_validation(self):
        seen, fingerprints = set(), []
        self.assertTrue(accept(seen, fingerprints, {"source", "pixel"}, 0))
        self.assertFalse(accept(seen, fingerprints, {"source"}, 255))
        self.assertFalse(accept(seen, fingerprints, {"pixel"}, 255))
        self.assertFalse(accept(seen, fingerprints, {"near"}, 31))
        self.assertTrue(accept(seen, fingerprints, {"other"}, 63))

    def test_reencoding(self):
        image = Image.new("RGB", (80, 64), "orange")
        buf = BytesIO()
        image.save(buf, format="PNG")
        pixel, fp, jpeg = variants(buf.getvalue())
        self.assertEqual((pixel, fp), inspect_pixels(buf.getvalue())[:2])
        with Image.open(BytesIO(jpeg)) as encoded:
            self.assertEqual(encoded.format, "JPEG")
            self.assertEqual(encoded.size, image.size)

    def test_untrusted_origin(self):
        for url in ("https://example.org/", "http://datasets-server.huggingface.co/"):
            with self.assertRaises(ValueError):
                read(url, 100)
