"""Gabungkan cache lama per blok tanpa memuat seluruhnya ke RAM."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HASH = '2e62ab4a7e89f4f998ac16331b6b6cbf1b96222f467b8e68399ecc6e5b1ba7f3'
CACHE = ROOT / '.cache/phase918_v1'


def dataset():
    data = (ROOT / 'datasets/processed/phase917' / (HASH + '.json')).read_bytes()
    if sha256(data).hexdigest() != HASH:
        raise ValueError('Manifest berubah')
    return json.loads(data)


def feature(item):
    folder, key = item
    with np.load(folder / (key + '.npz'), allow_pickle=False) as f:
        return np.concatenate((f['texture'], f['semantic']))


def blocks(rows):
    for start in range(0, len(rows), 256):
        yield CACHE / 'legacy' / f'{start}.npz', rows[start:start+256]


def run():
    old = [r for r in dataset()['train'] if r['part'] != 'phase917']
    (CACHE / 'legacy').mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(3) as pool:
        for path, rows in blocks(old):
            if path.exists():
                continue
            tasks = [(ROOT / '.cache' / ('phase914_v1' if r['part'] == 'extra' else 'phase912_v1'),
                      r['sha']) for r in rows]
            x = np.stack(list(pool.map(feature, tasks)))
            with path.open('xb') as f:
                np.savez(f, x=x, sha=[r['sha'] for r in rows])
            print(path.stem, x.shape)


if __name__ == '__main__':
    run()
