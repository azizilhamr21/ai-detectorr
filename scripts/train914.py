"""Bandingkan tiga kepala linear dengan dan tanpa 60 foto fase 9.13."""
import hashlib
import json
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits
import torch

from backend.app.research import verified
from scripts.features912 import CACHE, ROOT, encode, load_backbone, prepare
from scripts.prepare913 import BASE, OUT
from scripts.train912 import fit, margin, metrics

EXTRA = 'c301b8a9f98f89b2fadbbc8231ee415348e15f1357d658cef6f2770fabc6385a'
REPORT = '201f00582342e21630d9c4c1908eb70ff39ae1c74725e0722f0e41acc7c0ba5f'
OLD = ROOT / 'models/phase912_research' / BASE
NEW = ROOT / 'models/phase914_research' / EXTRA
FEATURES = ROOT / '.cache/phase914_v1'


def manifest():
    base = json.loads((OLD / 'manifest.json').read_bytes())
    if hashlib.sha256(json.dumps(base).encode()).hexdigest() != BASE:
        raise ValueError('Manifest dasar berubah')
    extra = json.load(verified(OUT / 'manifests' / (EXTRA + '.json'), EXTRA))
    if extra['base'] != BASE or len(extra['rows']) != 60:
        raise ValueError('Sampel tidak sesuai')
    seen = {r[1] for r in base}
    for r in extra['rows']:
        if r['split'] != 'train' or r['label'] != 0 or r['sha'] in seen:
            raise ValueError('Pemisahan data salah')
        seen.add(r['sha'])
        base.append(['extra', r['sha'], 0, r['device']])
    return base, extra['rows']


def extract(rows):
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print('Ekstraksi', len(rows), device, flush=True)
    models = [load_backbone(k, device)[0] for k in ('efficientnet_b0', 'convnext_tiny')]
    FEATURES.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(rows), 8):
        batch = [prepare((OUT / r['file'], r['sha'])) for r in rows[i:i+8]]
        encode(batch, models, device, FEATURES)


def masks(split):
    train = np.isin(split, ['old', 'new', 'extra'])
    evaluation = np.isin(split, ['openfake', 'phone', 'hdr'])
    if not (train | evaluation | (split == 'dev')).all():
        raise ValueError('Partisi tidak dikenal')
    return train, evaluation


def compare(y, before, after):
    old, new = metrics(y, before), metrics(y, after)
    ok = (before > 0) == y
    now = (after > 0) == y
    return dict(before=old, after=new, fixed=int((~ok & now).sum()), lost=int((ok & ~now).sum()))


def features(folder, sha):
    with np.load(folder / (sha + '.npz'), allow_pickle=False) as f:
        return f['texture'], f['semantic']


def save(path, data):
    if not path.exists():
        with path.open('x', encoding='utf8') as f:
            json.dump(data, f, indent=2)
    if json.loads(path.read_bytes()) != data:
        raise ValueError('Konflik ' + path.name)


def run():
    warnings.simplefilter('error', ConvergenceWarning)
    rows, extra = manifest()
    original = json.load(verified(OLD / 'report.json', REPORT))
    extract(extra)
    split, _, y, source = map(np.array, zip(*rows))
    train, evaluation = masks(split)
    if train.sum() != 10421 or evaluation.sum() != 106:
        raise ValueError('Jumlah data salah')
    print('Membaca cache fitur', flush=True)
    t, s = (np.stack(col) for col in zip(*(features(FEATURES if part == 'extra' else CACHE, sha)
                                         for part, sha, *_ in rows)))
    jt, js = (np.stack(col) for col in zip(*(features(CACHE / 'jpeg80', r[1])
                                             for r, use in zip(rows, evaluation) if use)))
    groups = {k: (split == k)[evaluation] for k in ('openfake', 'phone', 'hdr')}
    for device in sorted(set(source[split == 'phone'])):
        groups[device] = groups['phone'] & (source[evaluation] == device)
    NEW.mkdir(exist_ok=True, parents=True)
    save(NEW / 'manifest.json', rows)
    report = dict(base=BASE, extra=EXTRA, hashes={}, train=int(train.sum()),
                  manifest=hashlib.sha256((NEW / 'manifest.json').read_bytes()).hexdigest())
    for name, x, jpeg in [('texture', t, jt), ('convnext', s, js),
                          ('combined', np.column_stack((t, s)), np.column_stack((jt, js)))]:
        print('Melatih', name, flush=True)
        params = fit(x[train], y[train])
        path = NEW / (name + '.npz')
        if not path.exists():
            with path.open('xb') as f:
                np.savez(f, **params)
        report['hashes'][name] = hashlib.sha256(path.read_bytes()).hexdigest()
        baseline = verified(OLD / path.name, original['hashes'][name])
        with np.load(baseline, allow_pickle=False) as old, np.load(path, allow_pickle=False) as new:
            if not all(np.allclose(new[k], v, atol=1e-6) for k, v in params.items()):
                raise ValueError('Bobot berbeda')
            for key, matrix in [(name, x[evaluation]), (name + '_jpeg', jpeg)]:
                before, after = margin(matrix, old), margin(matrix, new)
                report[key] = {}
                for group, mask in groups.items():
                    result = compare(y[evaluation][mask], before[mask], after[mask])
                    if result['before'] != original[key][group]:
                        raise ValueError('Hasil dasar berubah')
                    report[key][group] = result
                print(key, [report[key][g]['after'] for g in ('openfake', 'phone', 'hdr')], flush=True)
    save(NEW / 'report.json', report)


if __name__ == '__main__':
    with threadpool_limits(limits=3):
        run()
