import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

import torch
from PIL import Image
from ml.baseline import LightweightCNN, ManifestDataset, image_tensor, read_splits
from scripts.train_model import parser, train


class Phase4Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data, self.manifests = self.root/'data', self.root/'manifests'
        self.manifests.mkdir()
        self.rows = {}
        for split in ('train', 'validation'):
            rows = []
            for label, name in ((0, 'REAL'), (1, 'FAKE')):
                for i in range(2):
                    path = f'train/{name}/{split}{i}.png'
                    file = self.data/path
                    file.parent.mkdir(parents=True, exist_ok=True)
                    im = Image.new('RGB', (32, 32), (label*150 + i, 40 if split=='train' else 90, 100))
                    im.save(file)
                    rows.append(dict(path=path, source_split='train', split=split, label=label,
                                     class_name='REAL' if label==0 else 'AI_GENERATED',
                                     pixel_sha256=hashlib.sha256(b'32x32:'+im.tobytes()).hexdigest()))
            self.rows[split] = rows
            self.write(split)
        torch.set_num_threads(1)

    def write(self, split):
        with (self.manifests/f'{split}.csv').open('w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(self.rows[split][0])); w.writeheader(); w.writerows(self.rows[split])

    def args(self, *extra):
        return parser().parse_args(['--data', str(self.data), '--manifests', str(self.manifests), '--output', str(self.root/'model'), '--device', 'cpu', '--epochs', '1', '--batch-size', '2', '--threads', '1', '--no-progress', *extra])

    def test_load_manifest_without_test(self):
        rows, digest = read_splits(self.manifests)
        self.assertEqual(len(rows['train']), 4)
        self.assertEqual(len(digest), 64)
        self.assertFalse((self.manifests/'test.csv').exists())

    def test_tensor_preprocessing(self):
        rows, _ = read_splits(self.manifests)
        x, label = ManifestDataset(self.data, rows['train'])[0]
        self.assertEqual(tuple(x.shape), (3, 32, 32))
        self.assertEqual(x.dtype, torch.float32)
        self.assertEqual(label, 0)
        self.assertGreaterEqual(x.min().item(), 0)
        self.assertLessEqual(x.max().item(), 1)

    def test_model_output(self):
        self.assertEqual(tuple(LightweightCNN()(torch.rand(2,3,32,32)).shape), (2,2))

    def test_duplicate_rejected(self):
        self.rows['validation'][0]['pixel_sha256'] = self.rows['train'][0]['pixel_sha256']
        self.write('validation')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            read_splits(self.manifests)

    def test_unsafe_manifest_path(self):
        self.rows['train'][0]['path'] = 'train/REAL/../../bad.png'
        self.write('train')
        with self.assertRaises(ValueError):
            read_splits(self.manifests)

    def test_label_mismatch(self):
        self.rows['train'][0]['class_name'] = 'AI_GENERATED'
        self.write('train')
        with self.assertRaises(ValueError):
            read_splits(self.manifests)

    def test_training_export_resume_and_no_overwrite(self):
        self.assertEqual(len(train(self.args())), 1)
        p = self.root/'model'
        artifact = torch.load(p/'best.pt', weights_only=True)
        model = LightweightCNN(); model.load_state_dict(artifact['model_state'])
        self.assertFalse(artifact['smoke'])
        with self.assertRaises(ValueError):
            train(self.args())
        self.assertEqual(len(train(self.args('--resume','--epochs','2'))), 2)
        with self.assertRaisesRegex(ValueError, 'Resume configuration'):
            train(self.args('--resume','--batch-size','4'))

    def test_smoke_marked(self):
        train(self.args('--limit-per-class','1'))
        self.assertTrue(torch.load(self.root/'model'/'best.pt', weights_only=True)['smoke'])


if __name__ == '__main__':
    unittest.main()
