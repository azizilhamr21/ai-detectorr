"""Ekstraksi beku fase 9.18. Cache terpisah per transformasi."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json

from PIL import Image
import torch

from backend.app.research import verified
from ml.combined import views
from scripts.features912 import encode, inspect_pixels, load_backbone
from scripts.fetch917 import DATA
from scripts.pack918 import CACHE, dataset

MODES = ('source', 'jpeg', 'screen')


def augment(image, mode):
    if mode == 'source':
        return image
    im = image.copy()
    if mode == 'jpeg':
        im.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        buf = BytesIO()
        im.save(buf, 'JPEG', quality=70)
        return Image.open(BytesIO(buf.getvalue())).convert('RGB')
    if mode == 'screen':
        # Simulasi skala tampilan tanpa antarmuka.
        w, h = im.size
        scale = min(720/w, 1280/h)
        return im.resize((max(1, round(w*scale)), max(1, round(h*scale))), Image.Resampling.BILINEAR)
    raise ValueError(mode)


def plan(rows):
    for r in rows:
        yield r, 'source'
    for y in (0, 1):
        subset = sorted((r for r in rows if r['label'] == y), key=lambda r: r['sha'])
        for i, r in enumerate(subset[:500]):
            yield r, ('jpeg', 'screen')[i % 2]


def prepare(job):
    path, sha, mode = job
    pixel, fp, im = inspect_pixels(verified(path, sha).getvalue())
    return sha, pixel, fp, views(augment(im, mode))


def jobs():
    for r, mode in plan(dataset()['additions']):
        yield DATA / r['file'], r['sha'], mode
    valid = DATA.parent / 'phase915'
    for kind in ('phones', 'ai'):
        for p in sorted((valid / kind).glob('*.json')):
            sha = json.loads(p.read_bytes())['sha']
            path = p.with_suffix('.jpg') if kind == 'phones' else p.parent / (sha + '.img')
            for mode in MODES:
                yield path, sha, mode


def run():
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    models = [load_backbone(k, device)[0] for k in ('efficientnet_b0', 'convnext_tiny')]
    tasks = list(jobs())
    with ThreadPoolExecutor(3) as pool:
        for mode in MODES:
            folder = CACHE / mode
            folder.mkdir(parents=True, exist_ok=True)
            done = {p.stem for p in folder.glob('*.npz')}
            pending = [j for j in tasks if j[2] == mode and j[1] not in done]
            if len(set(j[1] for j in pending)) != len(pending):
                raise ValueError('Sumber ganda')
            print(device, mode, len(pending))
            for start in range(0, len(pending), 64):
                batch = []
                for item in pool.map(prepare, pending[start:start+64]):
                    batch.append(item)
                    if len(batch) == 8:
                        encode(batch, models, device, folder)
                        batch = []
                if batch:
                    encode(batch, models, device, folder)
                if start % 320 == 0 or start+64 >= len(pending):
                    print(mode, min(start+64, len(pending)), '/', len(pending))


if __name__ == '__main__':
    run()
