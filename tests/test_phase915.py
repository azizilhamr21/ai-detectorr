from io import BytesIO
import unittest

from PIL import Image

from scripts.evaluate915 import variants, summary
from scripts.fetch913 import camera
from scripts.fetch915 import PHONES


class ValidationTests(unittest.TestCase):
    def test_pairing_and_metadata(self):
        photo = Image.new('RGB', (1080, 1920))
        exif = Image.Exif()
        exif[272] = 'Pixel 6'
        buf = BytesIO()
        photo.save(buf, 'JPEG', exif=exif)
        data = buf.getvalue()
        codes = PHONES['Google Pixel 6']
        self.assertEqual(camera(data, 'Google Pixel 6', codes), 'Pixel 6')
        results = dict(variants(data, photo))
        self.assertEqual(results['source'], data)
        for key, size in [('jpeg1600', (900, 1600)), ('jpeg1280', (720, 1280))]:
            with Image.open(BytesIO(results[key])) as image:
                self.assertEqual(image.size, size)
                self.assertFalse(image.getexif())

    def test_no_upscaling(self):
        image = Image.new('RGB', (80, 64))
        for key, raw in variants(b'', image):
            if key != 'source':
                with Image.open(BytesIO(raw)) as resized:
                    self.assertEqual(resized.size, image.size)

    def test_conflict_is_separate(self):
        rows = [dict(label='REAL', research={'label': 'AI_GENERATED'}, headline='conflict')]
        self.assertEqual(summary(rows), dict(n=1, cnn_ai=0, combined_ai=1, ui={'conflict': 1}))
