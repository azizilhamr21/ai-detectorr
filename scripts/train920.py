"""Penggabung dua margin visual. Data validasi hanya untuk pelaporan."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.model_selection import StratifiedGroupKFold
from threadpoolctl import threadpool_limits

from backend.app.research import verified
from scripts.pack918 import HASH, ROOT, dataset, feature
from scripts.prepare919 import creator
from scripts.train912 import fit, margin, metrics
from scripts.train914 import manifest, save
from scripts.train919 import (OUT as CLIP, HASH916, LEGACY, MANIFEST, check, matrix,
                              old_features, validation)

PHONE = 'cdc8339bf076d5a214c678f1f52ff35b1a6dc70e4e0b3a6cdf0ac93946a9d921'
REPORT = 'b56964596134594d198d83c9f87b874de9e1a151671447ce3f15c270da6d98f4'
OUT = ROOT / 'models/phase920_research'


def load(path, digest):
    with np.load(verified(path, digest), allow_pickle=False) as f:
        return dict(f)


def folds(y, groups):
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=920)
    return cv.split(np.zeros(len(y)), y, groups)


def oof(x, y, groups, n):
    # Setiap lipatan tetap memakai 1.068 foto tambahan khusus latih.
    result = np.full(n, np.nan)
    for i, (train, held) in enumerate(folds(y[:n], groups[:n])):
        idx = np.concatenate((train, np.arange(n, len(y))))
        if set(groups[idx]) & set(groups[held]):
            raise ValueError('Atribusi melintasi lipatan')
        result[held] = margin(x[held], fit(x[idx], y[idx]))
        print('Lipatan', i+1, len(held))
    if not np.isfinite(result).all():
        raise ValueError('Margin tidak lengkap')
    return result


def summarize(y, scores, mask):
    result = {k: metrics(y[mask], v[mask]) for k, v in scores.items()}
    agree = mask & ((scores['916'] > 0) == (scores['919'] > 0))
    result['agree'] = metrics(y[agree], scores['919'][agree])
    result['agree']['ai_sources'] = int(y[agree].sum())
    return result


def run():
    warnings.simplefilter('error', ConvergenceWarning)
    ref = json.load(verified(CLIP/PHONE/'report.json', REPORT))
    phone = json.load(verified(MANIFEST/(PHONE+'.json'), PHONE))
    base = dataset()['additions']
    train = base + [r for r in phone if r['split']=='train']
    iph = [r for r in phone if r['split']=='validation']
    recent = validation()
    valid = iph + recent
    check(train, valid)
    seen = {k for s,k,*_ in manifest()[0] if s in ('old','new','extra')}
    if len(seen)!=10421 or seen.intersection(r['sha'] for r in train+valid):
        raise ValueError('Irisan dengan pelatihan 9.16')
    n = len(base)
    y = np.array([r['label'] for r in train])
    groups = np.array([creator(r) if 'attribution' in r else r.get('group') or r['sha'] for r in train])
    if set(groups) & {r['group'] for r in iph}:
        raise ValueError('Atribusi validasi bocor')
    if (n, len(train), len(iph), len(recent), int(y[:n].sum())) != (5000,6068,23,55,2500):
        raise ValueError('Jumlah sumber tidak cocok')
    old = load(ROOT/'models/phase916_research/combined.npz', HASH916)
    clip = load(CLIP/PHONE/'clip_phone.npz', ref['hashes']['clip_phone'])
    print('Menyiapkan prediksi di luar lipatan')
    c = oof(matrix(train), y, groups, n)
    a = np.empty(n)
    with ThreadPoolExecutor(3) as pool:
        for start in range(0,n,256):
            jobs = [(LEGACY/'source',r['sha']) for r in base[start:start+256]]
            a[start:start+len(jobs)] = margin(np.stack(list(pool.map(feature,jobs))),old)
    params = fit(np.column_stack((a,c)),y[:n])
    OUT.mkdir(parents=True,exist_ok=True)
    path = OUT/'stack.npz'
    if not path.exists():
        with path.open('xb') as f:
            np.savez(f,**params)
    digest = sha256(path.read_bytes()).hexdigest()
    saved = load(path,digest)
    if not all(np.allclose(saved[k],v,atol=1e-7) for k,v in params.items()):
        raise ValueError('Bobot lokal berbeda')
    first = margin(old_features(iph,recent),old)
    second = margin(matrix(valid),clip)
    scores = {'916':first,'919':second,'average':(first+second)/2,
              'stack':margin(np.column_stack((first,second)),saved)}
    rows = []
    for i,(r,b) in enumerate(zip(valid,ref['samples'],strict=True)):
        pred = {name:int(s[i]>0) for name,s in scores.items()}
        if (r['sha'],r['label'],pred['916'],pred['919']) != (
                b['sha'],b['label'],b['predictions']['916'],b['predictions']['clip_phone']):
            raise ValueError('Prediksi dasar berubah')
        rows.append(dict(sha=r['sha'],model=r['model'],label=r['label'],predictions=pred))
    target = np.array([r['label'] for r in valid])
    mask = np.arange(len(valid))<len(iph)
    high = np.array([(r.get('iso') or 0)>=400 for r in valid])
    masks = {'iphone':mask,'phase915':~mask,'high_iso':mask & high}
    for device in sorted({r['model'] for r in recent if not r['label']}):
        masks[device] = np.array([r['model']==device for r in valid])
    results = {k:summarize(target,scores,m) for k,m in masks.items()}
    print('Koefisien baku', saved['coef'], saved['intercept'])
    for name in ('iphone','phase915','high_iso'):
        print(name,results[name])
    save(OUT/'report.json',dict(manifest917=HASH,manifest919=PHONE,report919=REPORT,
         hashes={'916':HASH916,'919':ref['hashes']['clip_phone'],'stack':digest},
         columns=['916','919'],groups=results,samples=rows))


if __name__=='__main__':
    with threadpool_limits(limits=3):
        run()
