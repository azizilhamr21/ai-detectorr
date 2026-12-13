from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from backend.app import main, research
from local_client import local_client
from ml.combined import views


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.db = Path(folder) / 'history.db'
        self.enterContext(patch.object(main, 'HISTORY_DB', self.db))
        self.client = self.enterContext(local_client(self, main.app))
        buf = BytesIO()
        Image.new('RGB', (96, 128)).save(buf, 'JPEG')
        self.files = {'file': ('ok.jpg', buf.getvalue(), 'image/jpeg')}

    def test_conflict_before_inference(self):
        with patch.object(main.detector, 'predict') as predict:
            response = self.client.post('/api/predict?compare_combined=true&compare_texture=true',
                                        files=self.files)
            self.assertEqual(response.status_code, 400)
            predict.assert_not_called()
        self.assertFalse(self.db.exists())

    def test_corrupt_head(self):
        path = self.db.parent / 'invalid.npz'
        path.write_bytes(b'invalid')
        with patch.object(research, 'COMBINED', path):
            with self.assertRaisesRegex(ValueError, 'Bobot'):
                research.CombinedDetector().load()

    def test_invalid_upload(self):
        with patch.object(main.combined, 'predict') as predict:
            response = self.client.post('/api/predict?compare_combined=true',
                                        files={'file': ('bad.jpg', b'bad', 'image/jpeg')})
            self.assertEqual(response.status_code, 415)
            predict.assert_not_called()

    def test_two_views(self):
        self.assertEqual(views(Image.new('RGB', (900, 1600))).shape, (2, 224, 224, 3))
