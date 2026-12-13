"""Percobaan ambang foto ponsel tanpa perubahan model aplikasi."""
import hashlib
import json

import numpy as np
import torch

from backend.app.research import verified
from ml.texture import features
from scripts.fetch911 import DATA
from scripts.train910 import ROOT, inspect_pixels, load_backbone

MANIFEST = '796de2e3f53f06f968501b6faf2664e45d63ebb7f574dbaab506d9906924498e'
HEAD = 'cc4c254f2da95932310e7da1c69f301996fadbd478ee606d04e33c054c0e6b87'
MODEL = ROOT / 'models/phase910_research' / MANIFEST
PHONE_MANIFEST = 'e1c874099a5ee8dda63d8d56370625e9a7dad6e60ebb12051b22c84d4d511a65'


def threshold(dev):
    # Maksimal satu positif palsu per versi dari 30 foto pengembangan.
    if dev.shape != (30, 2) or not np.isfinite(dev).all():
        raise ValueError('Data pengembangan tidak sesuai')
    return max(0., float(np.sort(dev, axis=0)[-2].max()))


def openfake():
    m = json.loads((MODEL / 'manifest.json').read_text(encoding='utf8'))
    if hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest() != MANIFEST:
        raise ValueError('Manifest model berubah')
    hashes, external = [], []
    for split, folder in [('train', 'phase910'), ('validation', 'phase99')]:
        for sha, label, _, _ in m[split]:
            path = ROOT / 'datasets/raw' / folder / (sha + '.img')
            data = verified(path, sha).getvalue()
            _, h, _ = inspect_pixels(data)
            hashes.append(h)
            if split == 'validation':
                external.append((path, label))
    return hashes, external


def phones_for_validation(hashes):
    records = json.loads(verified(DATA / 'manifest.json', PHONE_MANIFEST).getvalue())
    if len(records) != 60:
        raise ValueError('Jumlah foto tidak sesuai')
    phones, fp = [], []
    for index, r in enumerate(records):
        path = DATA / (hashlib.sha256(r['name'].encode()).hexdigest() + '.jpg')
        data = verified(path, r['sha']).getvalue()
        _, h, _ = inspect_pixels(data)
        if any((h ^ other).bit_count() <= 5 for other in fp):
            print('Dikeluarkan, mirip sesama HDR+', index)
            continue
        if any((h ^ other).bit_count() <= 5 for other in hashes):
            print('Dikeluarkan, mirip OpenFake', index)
            continue
        fp.append(h)
        phones.append((path, 0))
    if len(phones) <= 30:
        raise ValueError('Tidak ada validasi terpisah')
    print('Validasi ponsel', len(phones) - 30, flush=True)
    return phones


def run(inputs=None):
    hashes, external = inputs or openfake()
    phones = phones_for_validation(hashes)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    net, _ = load_backbone('efficientnet_b0', device)
    with np.load(verified(MODEL / 'head.npz', HEAD), allow_pickle=False) as weights:
        params = dict(weights)

    def margins(rows):
        x, _ = features(net, rows, ['original', 'jpeg'], device)
        z = (x - params['mean']) / params['scale']
        scores = (z @ params['coef'].T + params['intercept']).reshape(-1, 2)
        if not np.isfinite(scores).all():
            raise ValueError('Skor tidak valid')
        return scores

    dev = margins(phones[:30])
    limit = threshold(dev)
    print('Ambang', limit, flush=True)
    val = margins(phones[30:])
    regression = margins(external)
    ai = np.array([bool(label) for _, label in external])
    for t in [0., limit]:
        print(t, 'FP pengembangan', (dev > t).sum(0), 'FP ponsel', (val > t).sum(0),
              'FP OpenFake', (regression[~ai] > t).sum(0), 'TP OpenFake', (regression[ai] > t).sum(0))


if __name__ == '__main__':
    run()
