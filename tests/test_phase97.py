from io import BytesIO
from pathlib import Path
import unittest

from PIL import Image, PngImagePlugin

from backend.app.provenance import declares_ai, inspect_origin
from backend.app.mark import visible_mark


class OriginTests(unittest.TestCase):
    def test_source_type_and_action_required(self):
        action = {"action": "c2pa.created", "digitalSourceType":
                  "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"}
        claims = [{"label": "c2pa.actions.v2", "data": {"actions": [action]}}]
        self.assertTrue(declares_ai(claims))
        action["action"] = "c2pa.opened"
        self.assertFalse(declares_ai(claims))
        action["action"] = "c2pa.edited"
        action["digitalSourceType"] = "trainedAlgorithmicMedia"
        self.assertFalse(declares_ai(claims))

    def test_keywords_do_not_override_pixels(self):
        png = PngImagePlugin.PngInfo()
        png.add_text("Comment", "Gemini Google SynthID trainedAlgorithmicMedia")
        buf = BytesIO()
        Image.new("RGB", (32, 32)).save(buf, format="PNG", pnginfo=png)
        self.assertEqual(inspect_origin(buf.getvalue(), "PNG"), "no_declaration")
        self.assertFalse(visible_mark(buf.getvalue()))
        self.assertEqual(inspect_origin(b"jumdc2pa", "PNG"), "unverified")

    def test_local_signed_example(self):
        path = Path("datasets/raw/phase8/nanobanana/p001.png")
        if not path.exists():
            self.skipTest("Contoh lokal tidak tersedia")
        data = path.read_bytes()
        self.assertEqual(inspect_origin(data, "PNG"), "ai_declared")
        altered = data.replace(b"trainedAlgorithmicMedia", b"trainedAlgorithmicMediX")
        self.assertEqual(inspect_origin(altered, "PNG"), "unverified")
        with Image.open(path) as source:
            output = BytesIO()
            source.convert("RGB").save(output, "JPEG", quality=90)
        self.assertEqual(inspect_origin(output.getvalue(), "JPEG"), "no_declaration")
        self.assertTrue(visible_mark(output.getvalue()))
