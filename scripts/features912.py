"""Ekstraksi dua backbone beku. Cache lokal per SHA-256 gambar."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
import time

import numpy as np
from PIL import Image, ImageOps
import torch

from scripts.evaluate99 import ROOT, inspect_pixels
from scripts.evaluate911 import MODEL, MANIFEST, PHONE_MANIFEST
from scripts.fetch911 import DATA
from scripts.fetch912 import EXTRA
from scripts.phones912 import OUT as PHONES
from scripts.transfer_probe import load_backbone

CACHE = ROOT / '.cache/phase912_v1'


def files():
    legacy = json.loads((MODEL / 'manifest.json').read_text(encoding='utf8'))
    if hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest() != MANIFEST:
        raise ValueError('Manifest 9.10 berubah')
    for split, folder in [('validation', 'phase99'), ('train', 'phase910')]:
        for sha, *_ in legacy[split]:
            yield ROOT / 'datasets/raw' / folder / (sha + '.img'), sha
    raw = (DATA / 'manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != PHONE_MANIFEST:
        raise ValueError('Manifest HDR+ berubah')
    for r in json.loads(raw):
        yield DATA / r['file'], r['sha']
    for p in PHONES.glob('*.json'):
        yield p.with_suffix('.jpg'), json.loads(p.read_text(encoding='utf8'))['sha']
    for p in EXTRA.glob('*.img'):
        yield p, p.stem


def prepare(item, jpeg=False):
    path, sha = item
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError('Hash berubah ' + path.name)
    if path.parent == PHONES:
        with Image.open(BytesIO(data)) as source:
            if source.format == 'MPO':
                # Khusus riset, ambil foto utama tanpa mengubah validator unggahan.
                source.seek(0)
                buf = BytesIO()
                ImageOps.exif_transpose(source).convert('RGB').save(buf, format='PNG')
                data = buf.getvalue()
    try:
        pixel, fp, image = inspect_pixels(data)
    except (OSError, ValueError):
        if path.parent != EXTRA:
            raise
        return sha, None, None, None
    if jpeg:
        buf = BytesIO()
        image.save(buf, format='JPEG', quality=80)
        with Image.open(BytesIO(buf.getvalue())) as compressed:
            image = compressed.convert('RGB')
    full = ImageOps.fit(image, (224, 224), Image.Resampling.BILINEAR)
    crop = ImageOps.fit(image, (448, 448), Image.Resampling.BILINEAR).crop((112,112,336,336))
    return sha, pixel, fp, np.stack([np.asarray(full), np.asarray(crop)])


@torch.inference_mode()
def encode(batch, models, device, cache=CACHE):
    images = np.concatenate([row[3] for row in batch])
    x = torch.from_numpy(images).to(device).permute(0, 3, 1, 2).float() / 255
    x = (x - x.new_tensor([.485, .456, .406])[:, None, None]) / x.new_tensor([.229, .224, .225])[:, None, None]
    semantic = models[1](x[::2]).cpu().numpy()
    layers = []
    for i, layer in enumerate(models[0].features):
        x = layer(x)
        if i:
            layers.extend([x.mean((2, 3)), x.std((2, 3))])
        if i == 5:
            break
    texture = torch.cat(layers, 1).reshape(len(batch), -1).cpu().numpy()
    if not np.isfinite(texture).all() or not np.isfinite(semantic).all():
        raise ValueError('Fitur tidak valid')
    for i, (sha, pixel, fp, _) in enumerate(batch):
        target = cache / (sha + '.npz')
        with target.with_suffix('.tmp').open('wb') as f:
            np.savez(f, pixel=pixel, fp=str(fp), texture=texture[i], semantic=semantic[i])
        target.with_suffix('.tmp').replace(target)


def main(follow, jpeg=False):
    cache = CACHE / 'jpeg80' if jpeg else CACHE
    cache.mkdir(exist_ok=True, parents=True)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    models = [load_backbone(name, device)[0] for name in ('efficientnet_b0', 'convnext_tiny')]
    done = {p.stem for p in cache.glob('*.npz')}
    idle = 0
    with ThreadPoolExecutor(3) as pool:
        while True:
            pending = {}
            for path, sha in files():
                if jpeg and path.parent.name not in ('phase99', 'phase911', 'phones912'):
                    continue
                if sha not in done and (not follow or time.time() - path.stat().st_mtime > 3):
                    pending[sha] = path
            if not pending:
                if not follow or idle >= 18:
                    return
                time.sleep(10)
                idle += 1
                continue
            idle = 0
            items = [(p, sha) for sha, p in pending.items()]
            for start in range(0, len(items), 48):
                batch = []
                for sha, pixel, fp, images in pool.map(lambda item: prepare(item, jpeg), items[start:start+48]):
                    if pixel is None:
                        print('Format dilewati', sha, flush=True)
                    else:
                        batch.append((sha, pixel, fp, images))
                    done.add(sha)
                    if len(batch) == 8:
                        encode(batch, models, device, cache)
                        batch = []
                if batch:
                    encode(batch, models, device, cache)
                if start % 480 == 0 or start+48 >= len(items):
                    print(device, len(done), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--follow', action='store_true')
    parser.add_argument('--jpeg', action='store_true', help='Kompresi ulang set evaluasi saja')
    args = parser.parse_args()
    main(args.follow, args.jpeg)
