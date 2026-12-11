import csv
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from scripts.prepare_dataset import inspect_image, preprocess_image, prepare, split_rows, validate_manifest


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'raw'
        self.out = Path(self.tmp.name) / 'processed'
        for split in ('train', 'test'):
            for name in ('REAL', 'FAKE'):
                (self.root / split / name).mkdir(parents=True)
        i = 0
        for split in ('train', 'test'):
            for name in ('REAL', 'FAKE'):
                for j in range(5 if split == 'train' else 2):
                    i += 1
                    Image.new('RGB', (32, 32), (i, 20, 30)).save(self.root / split / name / f'{j}.png')

    def test_preprocess(self):
        x = preprocess_image(self.root / 'train/REAL/0.png')
        self.assertEqual(x.shape, (32, 32, 3))
        self.assertEqual(str(x.dtype), 'float32')
        self.assertTrue(0 <= x.min() <= x.max() <= 1)

    def test_corrupt(self):
        p = self.root / 'train/REAL/bad.png'
        p.write_bytes(b'not an image')
        with self.assertRaises(OSError):
            inspect_image(p)

    def test_same_pixels_different_encoding(self):
        a = self.root / 'train/REAL/0.png'
        b = self.root / 'train/REAL/copy.png'
        with Image.open(a) as im:
            im.save(b, compress_level=0)
        self.assertNotEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(inspect_image(a)['pixel_sha256'], inspect_image(b)['pixel_sha256'])

    def test_split_dedup_and_conflicts(self):
        rows = []
        for label in (0, 1):
            for i in range(6):
                rows.append(dict(path=f'{label}/{i}', source_split='test' if i == 5 else 'train', label=label, pixel_sha256=f'{label}-{i}'))
        rows.append(dict(rows[5], path='duplicate', source_split='train'))
        rows.append(dict(rows[0], path='conflict', label=1))
        a, rejected = split_rows(rows)
        self.assertEqual(a, split_rows(list(reversed(rows)))[0])
        self.assertEqual(len(rejected), 3)
        self.assertNotIn('duplicate', [r['path'] for r in a])
        self.assertIn('0/5', [r['path'] for r in a])
        self.assertNotIn('0/0', [r['path'] for r in a])
        validate_manifest(a)
        with self.assertRaises(ValueError):
            validate_manifest(a + [a[0]])

    def test_full_pipeline(self):
        (self.root / 'train/REAL/bad.png').write_bytes(b'bad')
        summary = prepare(self.root, self.out, expected_count=15)
        self.assertEqual(summary['retained'], 14)
        self.assertEqual(summary['rejected'], 1)
        self.assertEqual(summary['splits']['validation'], {'REAL': 1, 'AI_GENERATED': 1})
        self.assertEqual(summary['splits']['test'], {'REAL': 2, 'AI_GENERATED': 2})
        for name in ('manifest.csv', 'rejected.csv', 'train.csv', 'validation.csv', 'test.csv', 'class_distribution.png', 'dataset_report.json'):
            self.assertTrue((self.out / name).is_file())
        with (self.out / 'manifest.csv').open() as f:
            self.assertEqual(len(list(csv.DictReader(f))), 14)
        self.assertTrue((self.root / 'train/REAL/bad.png').exists())

    def test_wrong_count(self):
        with self.assertRaisesRegex(ValueError, 'Expected 120000'):
            prepare(self.root, self.out, expected_count=120000)
        self.assertFalse(self.out.exists())

    def test_missing_folder(self):
        with self.assertRaisesRegex(ValueError, 'Missing dataset folder'):
            prepare(self.root / 'missing', self.out)

    def test_nested_output_rejected(self):
        with self.assertRaises(ValueError):
            prepare(self.root, self.root / 'output')


if __name__ == '__main__':
    unittest.main()
