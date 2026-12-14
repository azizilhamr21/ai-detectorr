"""Fase 9.16. Latih satu kandidat lokal dengan biaya positif palsu lebih besar."""
import hashlib
import json
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from backend.app.research import COMBINED, COMBINED_HASH, verified
from scripts.train914 import CACHE, FEATURES, ROOT, features, manifest, masks, compare, margin

OUT = ROOT / 'models/phase916_research'


def weights(y, extra):
    # Total bobot tetap agar regularisasi tetap sebanding.
    w = np.where(y == 0, 1.6 / (y == 0).sum(), 1.0 / (y == 1).sum())
    w[extra] *= 4
    return w * len(y) / w.sum()


def run():
    warnings.simplefilter('error', ConvergenceWarning)
    rows, _ = manifest()
    split, sha, y, _ = map(np.array, zip(*rows))
    train, valid = masks(split)
    if (train.sum(), valid.sum()) != (10421, 106) or len(set(sha)) != len(rows):
        raise ValueError('Periksa partisi')

    def matrix(mask, jpeg=False):
        return np.stack([np.concatenate(features(
            CACHE / 'jpeg80' if jpeg else FEATURES if part == 'extra' else CACHE, key))
            for part, key in zip(split[mask], sha[mask])])

    print('Membaca fitur latih', flush=True)
    x = matrix(train)
    scaler = StandardScaler()
    z = scaler.fit_transform(x)
    model = LogisticRegression(alpha=100., max_iter=1000)
    model.fit(z, y[train], sample_weight=weights(y[train], split[train] == 'extra'))
    params = dict(mean=scaler.mean_, scale=scaler.scale_, coef=model.coef_, intercept=model.intercept_)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'combined.npz'
    if not path.exists():
        with path.open('xb') as f:
            np.savez(f, **params)
    with np.load(path, allow_pickle=False) as saved:
        if not all(np.array_equal(saved[k], v) for k, v in params.items()):
            raise ValueError('Bobot lokal berbeda')
    report = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), baseline=COMBINED_HASH)
    with np.load(verified(COMBINED, COMBINED_HASH), allow_pickle=False) as old:
        for variant in ('original', 'jpeg80'):
            a = matrix(valid, variant == 'jpeg80')
            before, after = margin(a, old), margin(a, params)
            report[variant] = {}
            for group in ('openfake', 'phone', 'hdr'):
                idx = split[valid] == group
                result = compare(y[valid][idx], before[idx], after[idx])
                report[variant][group] = result
                print(variant, group, result)
    from scripts.train914 import save
    save(OUT / 'report.json', report)
    print(report['sha256'])


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        run()
