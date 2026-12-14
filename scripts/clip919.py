"""CLIP ViT-B/32 resmi, ekstraktor visual beku pada CUDA."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256, file_digest
from io import BytesIO
import json
import sys

import numpy as np
from PIL import Image, ImageOps
import torch

from scripts.pack918 import ROOT, dataset
from scripts.fetch917 import DATA as OLD
from scripts.commons919 import DATA

WEIGHT = ROOT / '.cache/torch/hub/checkpoints/ViT-B-32.pt'
DIGEST = '40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af'
CACHE = ROOT / '.cache/phase919_clip'
PRIOR = '808a4c56b007d283f3f0066f4adcd58cee439de4a5d7234a89f70f9c09a545b8'


def validation():
    data = (ROOT / '.cache/phase915' / (PRIOR+'.json')).read_bytes()
    if sha256(data).hexdigest() != PRIOR:
        raise ValueError('Laporan 9.15 berubah')
    rows = []
    paths = {}
    for kind in ['phones', 'ai']:
        for p in (OLD.parent / 'phase915' / kind).glob('*.json'):
            key = json.loads(p.read_bytes())['sha']
            paths[key] = p.with_suffix('.jpg') if kind == 'phones' else p.parent / (key+'.img')
    for r in json.loads(data)['rows']:
        if r['variant'] == 'source':
            rows.append(dict(sha=r['sha'], label=int(r['kind']=='ai'), model=r['source'],
                             file=paths[r['sha']].relative_to(ROOT).as_posix()))
    return rows


def preprocess(job):
    path, key = job
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != key:
        raise ValueError('Hash foto berubah')
    with Image.open(BytesIO(raw)) as im:
        if im.width*im.height > 20000000 or im.format not in ('JPEG','PNG','WEBP'):
            raise ValueError('Format di luar batas')
        if im.format == 'JPEG':
            im.draft('RGB', (448,448))
        im = ImageOps.exif_transpose(im).convert('RGB')
        return np.asarray(ImageOps.fit(im, (224,224), Image.Resampling.BICUBIC))


def base():
    for r in dataset()['additions']:
        yield OLD / r['file'], r['sha']
    for r in validation():
        yield ROOT / r['file'], r['sha']


def new():
    for folder in ('photos','hdr'):
        for p in sorted((DATA / folder).glob('*.json')):
            yield p.with_suffix('.jpg'), json.loads(p.read_bytes())['sha']


@torch.inference_mode()
def extract(tasks):
    CACHE.mkdir(exist_ok=True, parents=True)
    done = {p.stem for p in CACHE.glob('*.npy')}
    pending = [(p,k) for p,k in tasks if k not in done]
    if not pending:
        return
    with WEIGHT.open('rb') as f:
        if file_digest(f, 'sha256').hexdigest() != DIGEST:
            raise ValueError('Checkpoint berubah')
        f.seek(0)
        model = torch.jit.load(f, map_location='cpu').eval().visual.cuda()
    mean = torch.tensor([.48145466,.4578275,.40821073],device='cuda')[None,:,None,None]
    std = torch.tensor([.26862954,.26130258,.27577711],device='cuda')[None,:,None,None]
    with ThreadPoolExecutor(3) as pool:
        for i in range(0,len(pending),32):
            batch = pending[i:i+32]
            x = torch.from_numpy(np.stack(list(pool.map(preprocess,batch)))).cuda()
            z = (x.permute(0,3,1,2).float()/255-mean)/std
            v = model(z.half()).float()
            v = torch.nn.functional.normalize(v, dim=1).cpu().numpy()
            if not np.isfinite(v).all() or v.shape != (len(batch),512):
                raise ValueError('Fitur CLIP tidak valid')
            for (_,key), vector in zip(batch,v):
                with (CACHE / (key+'.npy')).open('xb') as f:
                    np.save(f, vector, allow_pickle=False)
            if i%320==0 or i+32>=len(pending):
                print(i+len(batch), '/', len(pending))


if __name__ == '__main__':
    extract(new() if '--phones' in sys.argv else base())
