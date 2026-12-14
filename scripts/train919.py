"""Dua eksperimen CLIP dan regresi pada sampel yang sama."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import re
import sys
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

from backend.app.research import COMBINED, COMBINED_HASH, verified
from scripts.clip919 import CACHE, ROOT, dataset, validation
from scripts.features912 import prepare, encode, load_backbone
from scripts.pack918 import feature, CACHE as LEGACY
from scripts.prepare919 import OUT as MANIFEST
from scripts.train912 import fit, margin, metrics
from scripts.train914 import save
from scripts.train918 import HASH916

OUT = ROOT / 'models/phase919_research'
HASH918 = '2d519cfba25feca77381f2df9e56f9912d3a2551b04e919d1ecb2d6791c45718'


def check(train, valid):
    keys = [r['sha'] for r in train+valid]
    if len(set(keys)) != len(keys):
        raise ValueError('Ada sumber berulang')
    groups = lambda rows: {r.get('group') for r in rows if r.get('group')}
    if groups(train) & groups(valid):
        raise ValueError('Ada atribusi yang bocor')


def old_features(phones, other):
    folder = ROOT / '.cache/phase919_comparison'
    folder.mkdir(exist_ok=True)
    pending = [r for r in phones if not (folder / (r['sha']+'.npz')).exists()]
    if pending:
        models = [load_backbone(name, 'cuda')[0] for name in ('efficientnet_b0','convnext_tiny')]
        for i in range(0,len(pending),4):
            batch = [prepare((ROOT / r['file'],r['sha'])) for r in pending[i:i+4]]
            encode(batch,models,'cuda',folder)
    return np.stack([feature((folder,r['sha'])) for r in phones]+
                    [feature((LEGACY/'source',r['sha'])) for r in other])


def matrix(rows):
    def load(r):
        return np.load(CACHE/(r['sha']+'.npy'),allow_pickle=False)
    with ThreadPoolExecutor(4) as pool:
        x = np.stack(list(pool.map(load,rows)))
    if x.shape != (len(rows),512) or not np.allclose(np.linalg.norm(x,axis=1),1.,atol=1e-5):
        raise ValueError('Fitur CLIP rusak')
    return x


def run(digest):
    warnings.simplefilter('error', ConvergenceWarning)
    if not re.fullmatch('[a-f0-9]{64}',digest):
        raise ValueError('Hash manifest tidak valid')
    rows = json.load(verified(MANIFEST/(digest+'.json'),digest))
    out = OUT/digest
    out.mkdir(exist_ok=True,parents=True)
    base = dataset()['additions']
    train = base + [r for r in rows if r['split']=='train']
    iphone = [r for r in rows if r['split']=='validation']
    recent = validation()
    valid = iphone + recent
    check(train,valid)
    xt = matrix(train)
    xv = matrix(valid)
    y = np.array([r['label'] for r in train])
    target = np.array([r['label'] for r in valid])
    hashes = {}
    scores = {}
    for name, n in [('clip_base',len(base)),('clip_phone',len(train))]:
        print('Latih',name,n,Counter(y[:n]))
        params = fit(xt[:n],y[:n])
        path = out/(name+'.npz')
        if not path.exists():
            with path.open('xb') as f:
                np.savez(f,**params)
        hashes[name] = sha256(path.read_bytes()).hexdigest()
        with np.load(path,allow_pickle=False) as saved:
            if not all(np.allclose(v,saved[k],atol=1e-6) for k,v in params.items()):
                raise ValueError('Bobot berbeda')
            scores[name] = margin(xv,saved)
    legacy = old_features(iphone,recent)
    for name,path,expected in [
            ('914',COMBINED,COMBINED_HASH),
            ('916',ROOT/'models/phase916_research/combined.npz',HASH916),
            ('918',ROOT/'models/phase918_research/augmented.npz',HASH918)]:
        hashes[name] = expected
        with np.load(verified(path,expected),allow_pickle=False) as params:
            scores[name] = margin(legacy,params)
    groups = {'iphone':np.arange(len(valid))<len(iphone),'phase915':np.arange(len(valid))>=len(iphone)}
    for device in sorted({r['model'] for r in recent if not r['label']}):
        groups[device] = np.array([r['model']==device for r in valid])
    for name,field,lo,hi in [('dark','brightness',0,85),('mid','brightness',85,170),
                             ('bright','brightness',170,256),('low_iso','iso',0,400),('high_iso','iso',400,100000)]:
        groups[name] = np.array([r.get(field) is not None and lo<=r[field]<hi for r in valid])
    results = {}
    for group,mask in groups.items():
        if mask.any():
            results[group] = {m:metrics(target[mask],s[mask]) for m,s in scores.items()}
            print(group,mask.sum(),[(m,k['tp'],k['fp']) for m,k in results[group].items()])
    if results['phase915']['916'] != dict(n=55, correct=47, tp=20, fp=5):
        raise ValueError('Regresi 9.16 berubah')
    samples = [dict(sha=r['sha'],model=r['model'],label=r['label'],
                    predictions={m:int(v[i]>0) for m,v in scores.items()}) for i,r in enumerate(valid)]
    save(out/'report.json',dict(manifest=digest,hashes=hashes,train=len(train),groups=results,samples=samples))


if __name__=='__main__':
    with threadpool_limits(limits=3):
        run(sys.argv[1])
