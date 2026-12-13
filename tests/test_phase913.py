import hashlib
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from scripts.fetch913 import camera
from scripts.prepare913 import check, accept


class PhotoTests(unittest.TestCase):
    def setUp(self):
        exif = Image.Exif()
        exif[272] = 'Pixel 7'
        buf = BytesIO()
        Image.new('RGB', (64, 64)).save(buf, 'JPEG', exif=exif)
        self.data = buf.getvalue()

    def test_exif(self):
        self.assertEqual(camera(self.data, 'Google Pixel 7'), 'Pixel 7')
        self.assertIsNone(camera(self.data, 'iPhone 13'))

    def test_phone_model_codes(self):
        for device, model in [('Samsung Galaxy A52', 'SM-A525M'),
                              ('Samsung Galaxy S10', 'SM-G973U1'),
                              ('Huawei P30 Pro', 'VOG-L29'),
                              ('Xiaomi Mi 9', 'MI 9'),
                              ('OnePlus 6', 'ONEPLUS A6003')]:
            with self.subTest(device=device):
                exif = Image.Exif()
                exif[272] = model
                buf = BytesIO()
                Image.new('RGB', (64, 64)).save(buf, 'JPEG', exif=exif)
                self.assertEqual(camera(buf.getvalue(), device), model)
                self.assertIsNone(camera(buf.getvalue(), 'Samsung Galaxy S21'))
                self.assertIsNone(camera(self.data, device))

    def test_integrity_and_license(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / (hashlib.sha1(self.data).hexdigest() + '.jpg')
            path.write_bytes(self.data)
            record = dict(device='Google Pixel 7', model='Pixel 7', source='test',
                          sha=hashlib.sha256(self.data).hexdigest(),
                          attribution={'LicenseShortName': {'value': 'CC0'}})
            keys, fp = check(path, record)
            self.assertIn(record['sha'], keys)
            self.assertFalse(accept(set(), [fp ^ 31], keys, fp))
            self.assertFalse(accept({'test'}, [], keys, fp))
            record['attribution']['LicenseShortName']['value'] = 'unknown'
            with self.assertRaisesRegex(ValueError, 'Lisensi'):
                check(path, record)
            path.write_bytes(self.data + b'x')
            with self.assertRaisesRegex(ValueError, 'EXIF'):
                check(path, record)
