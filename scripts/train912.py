"""Perbandingan dua representasi dan gabungannya untuk riset lokal."""
from collections import Counter
import hashlib
import json
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from backend.app.research import verified
from scripts.evaluate911 import MANIFEST, MODEL, HEAD, PHONE_MANIFEST
from scripts.features912 import CACHE, DATA, EXTRA, PHONES, ROOT, prepare
from scripts.transfer_probe import WEIGHTS
from scripts.train910 import accept


def metadata(folder):
    records = {}
    for p in sorted(folder.glob('*.json'), key=lambda p: int(p.stem)):
        r = json.loads(p.read_text(encoding='utf-8-sig'))
        if r['label'] not in ('fake', 'real') or not r['model']:
            raise ValueError(p.name)
        records.setdefault(r['sha'], r)
    return records


class Index:
    def __init__(self):
        self.seen = set()
        self.hashes = []

    def add(self, keys, fingerprint):
        return accept(self.seen, self.hashes, keys, fingerprint)


def datasets():
    legacy = json.loads((MODEL / 'manifest.json').read_text(encoding='utf8'))
    if hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest() != MANIFEST:
        raise ValueError('Manifest lama tidak cocok')
    index, drops, rows = Index(), Counter(), []

    def add(split, path, sha, label, source, *keys):
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError('Data berubah ' + path.name)
        cached = CACHE / (sha + '.npz')
        if not cached.exists():
            if path.parent == EXTRA and prepare((path, sha))[1] is None:
                drops['format'] += 1
                return
            raise ValueError('Fitur belum tersedia ' + path.name)
        with np.load(cached, allow_pickle=False) as f:
            if not index.add({sha, str(f['pixel']), *keys}, int(str(f['fp']))):
                if split in ('openfake', 'hdr', 'dev'):
                    raise ValueError('Set regresi berubah ' + path.name)
                drops[split] += 1
                return
            rows.append((split, sha, label, source, f['texture'], f['semantic']))

    def old(partition, folder, split):
        info = metadata(folder)
        for sha, label, model, rid in legacy[partition]:
            r = info[sha]
            if rid != r['id'] or model != r['model'] or label != int(r['label'] == 'fake'):
                raise ValueError('Metadata lama berubah')
            add(split, folder / (sha + '.img'), sha, label, model, rid, r['source_sha'])

    old('validation', EXTRA.parent / 'phase99', 'openfake')
    phones = json.loads(verified(DATA / 'manifest.json', PHONE_MANIFEST).getvalue())
    for i, r in enumerate(phones):
        if i == 18:  # Dikecualikan di fase 9.11 karena mirip OpenFake.
            continue
        add('dev' if i <= 30 else 'hdr', DATA / r['file'], r['sha'], 0, 'HDR+')
    # Pertahankan data lama agar pembanding 9.10 dan kandidat tidak bocor ke foto baru.
    old('train', EXTRA.parent / 'phase910', 'old')
    for p in sorted(PHONES.glob('*.json')):
        r = json.loads(p.read_text(encoding='utf8'))
        add('phone', p.with_suffix('.jpg'), r['sha'], 0, r['model'], r['source'])
    for sha, r in metadata(EXTRA).items():
        add('new', EXTRA / (sha + '.img'), sha, int(r['label'] == 'fake'),
            r['model'], r['id'], r['source_sha'])
    return rows, dict(drops)


def metrics(y, scores):
    if y.shape != scores.shape or not np.isfinite(scores).all():
        raise ValueError('Margin tidak valid')
    ai = scores > 0
    return dict(n=len(y), tp=int(ai[y == 1].sum()), fp=int(ai[y == 0].sum()),
                correct=int((ai == y).sum()))


def margin(x, params):
    return (((x - params['mean']) / params['scale']) @ params['coef'].T + params['intercept']).ravel()


def fit(x, y):
    scale = StandardScaler().fit(x)
    classifier = LogisticRegression(alpha=100., max_iter=1000, class_weight='balanced')
    classifier.fit(scale.transform(x), y)
    return dict(mean=scale.mean_, scale=scale.scale_, coef=classifier.coef_, intercept=classifier.intercept_)


def run():
    warnings.simplefilter('error', ConvergenceWarning)
    rows, dropped = datasets()
    manifest = [r[:4] for r in rows]
    digest = hashlib.sha256(json.dumps(manifest).encode()).hexdigest()
    out = ROOT / 'models/phase912_research' / digest
    split, _, y, source = map(np.array, zip(*manifest))
    train = np.isin(split, ['old', 'new'])
    if train.sum() < 10000 or sum(split == 'hdr') != 29 or sum(split == 'openfake') != 48:
        raise ValueError('Data belum lengkap ' + str(Counter(split)))
    if not {'Pixel 8', 'iPhone 15 Pro'} <= set(source[split == 'phone']):
        raise ValueError('Sampel ponsel belum tersedia')
    out.mkdir(exist_ok=True, parents=True)
    texture = np.stack([r[4] for r in rows])
    semantic = np.stack([r[5] for r in rows])
    report = dict(manifest=digest, excluded=dropped, counts=dict(Counter(split.tolist())),
                  train_ai=int(y[train].sum()), generators=len(set(source[train & (y == 1)])),
                  hashes={}, weights={k: WEIGHTS[k][1] for k in ['efficientnet_b0','convnext_tiny']})
    print(report, flush=True)
    groups = {'openfake': split == 'openfake', 'hdr': split == 'hdr', 'phone': split == 'phone'}
    for device in sorted(set(source[split == 'phone'])):
        groups[device] = groups['phone'] & (source == device)
    evaluation = ~train & (split != 'dev')
    compressed = []
    for row, selected in zip(rows, evaluation):
        if selected:
            with np.load(CACHE / 'jpeg80' / (row[1] + '.npz'), allow_pickle=False) as f:
                compressed.append((f['texture'], f['semantic']))
    jt, js = (np.stack(column) for column in zip(*compressed))
    with np.load(verified(MODEL / 'head.npz', HEAD), allow_pickle=False) as saved:
        baseline = margin(texture[evaluation], saved)
        results = {'phase910': baseline, 'phase910_jpeg': margin(jt, saved)}
    for name, x, jpeg in [('texture', texture, jt), ('convnext', semantic, js),
                          ('combined', np.column_stack([texture, semantic]), np.column_stack([jt, js]))]:
        params = fit(x[train], y[train])
        path = out / (name + '.npz')
        if not path.exists():
            with path.open('xb') as f:
                np.savez(f, **params)
        with np.load(path, allow_pickle=False) as saved:
            if not all(np.allclose(saved[k], v, atol=1e-6) for k, v in params.items()):
                raise ValueError('Konflik bobot')
            results[name] = margin(x[evaluation], saved)
            results[name + '_jpeg'] = margin(jpeg, saved)
        report['hashes'][name] = hashlib.sha256(path.read_bytes()).hexdigest()
    for name, scores in results.items():
        report[name] = {k: metrics(y[mask], scores[mask[evaluation]]) for k, mask in groups.items()}
        print(name, report[name], flush=True)
    for name, data in [('manifest', manifest), ('report', report)]:
        path = out / (name + '.json')
        if not path.exists():
            with path.open('x', encoding='utf8') as f:
                json.dump(data, f, indent=2)
        elif json.loads(path.read_text(encoding='utf8')) != json.loads(json.dumps(data)):
            raise ValueError('Konflik laporan')


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        run()
