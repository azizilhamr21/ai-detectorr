"""Latih kepala linear pada OpenFake core/train, tanpa membuka core/test."""
from collections import Counter
import hashlib
import json
import re
import warnings

import numpy as np
import torch
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from ml.texture import features
from scripts.evaluate99 import DATA, ROOT, inspect_pixels
from scripts.transfer_probe import load_backbone, WEIGHTS


def accept(seen, fingerprints, keys, fingerprint):
    if seen.intersection(keys) or any((fingerprint ^ f).bit_count() <= 5 for f in fingerprints):
        return False
    seen.update(keys)
    fingerprints.append(fingerprint)
    return True


def prepare():
    seen, fingerprints = set(), []
    splits, dropped = {}, Counter()
    for split, folder in [('validation', DATA), ('train', ROOT / 'datasets/raw/phase910')]:
        rows = []
        for path in sorted(folder.glob('*.json'), key=lambda p: int(p.stem)):
            r = json.loads(path.read_text(encoding='utf-8-sig'))
            sha = r['sha']
            if not re.fullmatch('[0-9a-f]{64}', sha) or r['label'] not in ('real', 'fake'):
                raise ValueError(path.name)
            image = folder / (sha + '.img')
            data = image.read_bytes()
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError('Hash berubah ' + path.name)
            try:
                pixel, fp, _ = inspect_pixels(data)
            except (ValueError, OSError):
                if split == 'validation':
                    raise
                dropped['format'] += 1
                continue
            if not accept(seen, fingerprints, {r['id'], r['source_sha'], sha, pixel}, fp):
                if split == 'validation':
                    raise ValueError('Duplikat validasi')
                dropped['mirip'] += 1
                continue
            rows.append((image, int(r['label'] == 'fake'), r['model'], r['id']))
        splits[split] = rows
    return splits, dict(dropped)


def run():
    warnings.simplefilter('error', ConvergenceWarning)
    splits, dropped = prepare()
    train, val = splits['train'], splits['validation']
    counts = Counter(r[1] for r in train)
    if min(counts[0], counts[1]) < 100 or Counter(r[1] for r in val) != {0: 24, 1: 24}:
        raise ValueError('Data belum lengkap')
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(device, counts, dropped, flush=True)
    net, _ = load_backbone('efficientnet_b0', device)
    modes = ['original', 'jpeg']
    x, y = features(net, [r[:2] for r in train], modes, device)
    scale = StandardScaler().fit(x)
    head = LogisticRegression(C=0.01, class_weight='balanced', max_iter=1000)
    head.fit(scale.transform(x), y)
    manifest = {k: [(p.stem, label, model, rid) for p, label, model, rid in rows]
                for k, rows in splits.items()}
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    out = ROOT / 'models/phase910_research' / digest
    out.mkdir(parents=True, exist_ok=True)
    params = dict(mean=scale.mean_, scale=scale.scale_, coef=head.coef_, intercept=head.intercept_)
    target = out / 'head.npz'
    if not target.exists():
        with target.open('xb') as f:
            np.savez(f, **params)
    with np.load(target, allow_pickle=False) as saved:
        if not all(np.allclose(saved[k], v, atol=1e-6) for k, v in params.items()):
            raise ValueError('Kandidat berbeda, berkas lama dipertahankan')
    report = dict(manifest=digest, device=device, excluded=dropped, train=dict(counts),
                  generators=dict(Counter(r[2] for r in train if r[1])),
                  backbone=WEIGHTS['efficientnet_b0'][1],
                  head=hashlib.sha256(target.read_bytes()).hexdigest())
    x, y = features(net, [r[:2] for r in val], modes, device)
    pred = head.predict(scale.transform(x))
    for i, mode in enumerate(modes):
        a, b = pred[i::2], y[i::2]
        report[mode] = dict(correct=int((a == b).sum()), tp=int(a[b == 1].sum()),
                            fp=int(a[b == 0].sum()), by_source=dict(Counter(
                                row[2] for row, ai in zip(val, a) if ai)))
        print(mode, report[mode], flush=True)
    for name, content in [('manifest', manifest), ('report', report)]:
        path = out / (name + '.json')
        if not path.exists():
            with path.open('x', encoding='utf8') as f:
                json.dump(content, f, indent=2)
    print(out)


if __name__ == '__main__':
    run()
