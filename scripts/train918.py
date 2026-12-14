"""Eksperimen terkontrol fase 9.18, dua kepala linear, tanpa penyetelan pada validasi."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from backend.app.research import COMBINED, COMBINED_HASH, verified
from scripts.features918 import MODES, plan
from scripts.pack918 import CACHE, HASH, ROOT, blocks, dataset, feature
from scripts.train914 import CACHE as LEGACY, manifest, margin, metrics, save

OUT = ROOT / 'models/phase918_research'
HASH916 = '48707e5ec6c950fe72fd21b374adc35ec1b6d848f8d9e187e1f7ce30e6b50f35'
HASH915 = '808a4c56b007d283f3f0066f4adcd58cee439de4a5d7234a89f70f9c09a545b8'


def validation():
    base, _ = manifest()
    old = [(s, k, y, src) for s, k, y, src in base if s in ('openfake', 'phone', 'hdr')]
    report = json.load(verified(ROOT / '.cache/phase915' / (HASH915 + '.json'), HASH915))
    recent = [(r['kind'], r['sha'], int(r['kind'] == 'ai'), r['source'])
              for r in report['rows'] if r['variant'] == 'source']
    if len(old) != 106 or len(recent) != 55:
        raise ValueError('Validasi tidak lengkap')
    return old, recent


def check_split(rows, valid):
    keys = {r['sha'] for r in rows}
    labels = [r['label'] for r in rows]
    if len(keys) != len(rows) or keys.intersection(valid) or set(labels) != {0, 1}:
        raise ValueError('Partisi latih tidak valid')
    if sum(labels) * 2 != len(labels):
        raise ValueError('Kelas tidak seimbang')


def training(data):
    old = [r for r in data['train'] if r['part'] != 'phase917']
    tasks = list(plan(data['additions']))
    rows = old + [r for r, _ in tasks]
    if [(r['sha'], r['label']) for r in rows[:13714]] != [
            (r['sha'], r['label']) for r in data['train']] or len(rows) != 14714:
        raise ValueError('Identitas data tidak cocok')
    x = np.empty((len(rows), 1856), dtype=np.float32)
    i = 0
    for path, block in blocks(old):
        with np.load(path, allow_pickle=False) as f:
            if list(f['sha']) != [r['sha'] for r in block]:
                raise ValueError('Urutan cache lama berubah')
            x[i:i+len(block)] = f['x']
        i += len(block)
    with ThreadPoolExecutor(3) as pool:
        for j in range(0, len(tasks), 256):
            batch = [(CACHE / mode, r['sha']) for r, mode in tasks[j:j+256]]
            x[i:i+len(batch)] = np.stack(list(pool.map(feature, batch)))
            i += len(batch)
    if i != len(rows) or not np.isfinite(x).all():
        raise ValueError('Fitur tidak lengkap')
    return x, np.array([r['label'] for r in rows]), [r['sha'] for r in rows]


def weights(keys):
    from collections import Counter
    counts = Counter(keys)
    return np.array([1. / counts[k] for k in keys])


def fit(x, y, keys, name):
    w = weights(keys)
    scaler = StandardScaler().fit(x, sample_weight=w)
    clf = LogisticRegression(alpha=100., max_iter=1000)
    clf.fit(scaler.transform(x), y, sample_weight=w)
    params = dict(mean=scaler.mean_, scale=scaler.scale_, coef=clf.coef_, intercept=clf.intercept_)
    path = OUT / (name + '.npz')
    if not path.exists():
        with path.open('xb') as f:
            np.savez(f, **params)
    with np.load(path, allow_pickle=False) as f:
        if not all(np.allclose(f[k], v, atol=1e-6) for k, v in params.items()):
            raise ValueError('Bobot lokal berbeda')
        return dict(f), hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(rows, folder, models):
    x = np.stack([feature((folder, r[1])) for r in rows])
    y = np.array([r[2] for r in rows])
    groups = np.array([r[0] for r in rows])
    scores = {name: margin(x, p) for name, p in models.items()}
    result = {}
    for group in ['all'] + sorted(set(groups)):
        mask = groups == group if group != 'all' else np.ones(len(rows), dtype=bool)
        result[group] = {k: metrics(y[mask], v[mask]) for k, v in scores.items()}
    result['samples'] = [dict(sha=r[1], source=r[3], label=r[2],
                              predictions={k: int(v[i] > 0) for k, v in scores.items()})
                         for i, r in enumerate(rows)]
    return result


def run():
    warnings.simplefilter('error', ConvergenceWarning)
    data = dataset()
    old, recent = validation()
    check_split(data['train'], {r[1] for r in old + recent})
    OUT.mkdir(exist_ok=True, parents=True)
    models = {}
    hashes = {'914': COMBINED_HASH, '916': HASH916}
    for name, path in [('914', COMBINED), ('916', ROOT / 'models/phase916_research/combined.npz')]:
        with np.load(verified(path, hashes[name]), allow_pickle=False) as f:
            models[name] = dict(f)
    print('Baca fitur')
    x, y, keys = training(data)
    for name, n in [('control', 13714), ('augmented', 14714)]:
        print('Latih', name, n)
        models[name], hashes[name] = fit(x[:n], y[:n], keys[:n], name)
    del x
    report = dict(manifest=HASH, hashes=hashes, train_sources=13714, augmented_views=1000)
    for name, rows, folder in [('legacy', old, LEGACY), ('legacy80', old, LEGACY / 'jpeg80')] + [
            (mode, recent, CACHE / mode) for mode in MODES]:
        report[name] = evaluate(rows, folder, models)
        print(name, report[name]['all'])
    if report['legacy']['all']['914'] != dict(n=106, tp=22, fp=10, correct=94) or (
            report['source']['all']['914'] != dict(n=55, tp=21, fp=8, correct=45)):
        raise ValueError('Regresi dasar berubah')
    save(OUT / 'report.json', report)


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        run()
