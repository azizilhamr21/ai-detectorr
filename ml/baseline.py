"""CIFAKE baseline: Phase 3 CSV manifests, lazy RGB decoding and a small CNN."""
import csv
import hashlib
from pathlib import Path, PurePosixPath

import numpy as np
from PIL import Image, ImageOps
import torch
from torch import nn
from torch.utils.data import Dataset

LABELS = {0: 'REAL', 1: 'AI_GENERATED'}
ARCH = 'cifake_cnn_v1'


def read_splits(directory):
    """Load training/validation only. The held-out test manifest is not opened."""
    rows = {}
    seen_paths, seen_hashes = set(), set()
    fingerprint = hashlib.sha256()
    for split in ('train', 'validation'):
        file = Path(directory) / f'{split}.csv'
        fingerprint.update(split.encode())
        fingerprint.update(file.read_bytes())
        entries = []
        with file.open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                path = PurePosixPath(row['path'])
                label = int(row['label'])
                digest = row['pixel_sha256']
                expected = 'REAL' if label == 0 else 'FAKE'
                if (label not in LABELS or row['class_name'] != LABELS[label]
                        or row['split'] != split or row['source_split'] != 'train'
                        or path.is_absolute() or '..' in path.parts or '\\' in row['path']
                        or ':' in row['path'] or path.parts[:2] != ('train', expected)
                        or len(path.parts) < 3):
                    raise ValueError(f'Invalid manifest row: {row["path"]}')
                if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
                    raise ValueError('Invalid pixel hash')
                if str(path).casefold() in seen_paths or digest in seen_hashes:
                    raise ValueError('Duplicate path or pixels across training/validation')
                seen_paths.add(str(path).casefold())
                seen_hashes.add(digest)
                entries.append((str(path), label))
        if {label for _, label in entries} != {0, 1}:
            raise ValueError(f'Missing class in {split}')
        rows[split] = entries
    return rows, fingerprint.hexdigest()


def image_tensor(path):
    with Image.open(path) as im:
        rgb = ImageOps.exif_transpose(im).convert('RGB').resize((32, 32), Image.Resampling.BILINEAR)
        arr = np.asarray(rgb, dtype=np.float32) / np.float32(255)
    return torch.from_numpy(arr).permute(2, 0, 1).contiguous()


class ManifestDataset(Dataset):
    def __init__(self, root, rows):
        self.root = Path(root).resolve()
        self.rows = rows

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        path, label = self.rows[index]
        target = (self.root / path).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError('Image path escapes dataset root')
        return image_tensor(target), label


class LightweightCNN(nn.Module):
    def __init__(self):
        super().__init__()
        blocks = []
        for a, b in ((3, 32), (32, 64), (64, 128)):
            blocks.extend([nn.Conv2d(a, b, 3, padding=1), nn.BatchNorm2d(b), nn.ReLU(), nn.MaxPool2d(2)])
        self.features = nn.Sequential(*blocks)
        self.classifier = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.25), nn.Linear(128, 2))

    def forward(self, x):
        return self.classifier(self.features(x))
