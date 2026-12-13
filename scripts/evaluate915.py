"""Validasi terpisah fase 9.15, tanpa pelatihan atau penyesuaian ambang."""
from collections import Counter
import hashlib
from io import BytesIO
import json
import subprocess

import numpy as np
from PIL import Image

from backend.app.detector import detector
from backend.app.image_validation import validate_image
from backend.app.mark import visible_mark
from backend.app.provenance import inspect_origin
from backend.app.research import combined, verified
from scripts.evaluate99 import CHECKPOINT, inspect_pixels
from scripts.fetch913 import OLD, camera
from scripts.fetch915 import DATA, PHONES
from scripts.prepare913 import artist
from scripts.train910 import accept
from scripts.train914 import CACHE, FEATURES, ROOT, manifest

OUTPUT = ROOT / '.cache/phase915'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def prior():
    base, extra = manifest()
    seen, hashes = set(), []
    for part, sha, *_ in base:
        folder = FEATURES if part == 'extra' else CACHE
        with np.load(folder / (sha + '.npz'), allow_pickle=False) as f:
            seen.update([sha, str(f['pixel'])])
            hashes.append(int(str(f['fp'])))
    for name in ('phase99', 'phase910', 'phase912'):
        for path in (DATA.parent / name).glob('*.json'):
            r = read(path)
            seen.update([r['id'], r['source_sha'], r['sha']])
    photos = extra + [read(p) for p in OLD.glob('*.json')]
    seen.update(r['source'] for r in photos)
    return seen, hashes, {artist(r) for r in photos}, {r[3] for r in base if r[2] == 1}


def variants(data, image):
    yield 'source', data
    for limit, quality in [(1600, 80), (1280, 70)]:
        resized = image.copy()
        resized.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        buf = BytesIO()
        resized.save(buf, format='JPEG', quality=quality)
        yield f'jpeg{limit}', buf.getvalue()


def candidates(index, excluded):
    seen, hashes, authors, known = index
    for kind in ('phones', 'ai'):
        for path in sorted((DATA / kind).glob('*.json')):
            r = read(path)
            phone = kind == 'phones'
            file = path.with_suffix('.jpg') if phone else path.parent / (r['sha'] + '.img')
            data = verified(file, r['sha']).getvalue()
            validate_image(data)
            if phone:
                if (hashlib.sha1(data).hexdigest() != path.stem
                        or camera(data, r['device'], PHONES[r['device']]) != r['model']):
                    raise ValueError('EXIF atau hash berubah')
                if not artist(r) or artist(r) in authors:
                    excluded['artist'] += 1
                    continue
                keys = {r['source']}
            else:
                if r['label'] != 'fake' or not 15000 <= int(path.stem) < 15100:
                    raise ValueError('Sampel AI salah')
                keys = {r['id'], r['source_sha']}
            pixel, fp, image = inspect_pixels(data)
            if not accept(seen, hashes, keys | {r['sha'], pixel}, fp):
                excluded[kind] += 1
                continue
            yield dict(kind=kind, sha=r['sha'], source=r.get('device', r['model']),
                       unseen=None if phone else r['model'] not in known), data, image


def headlines(results):
    script = """
    import {conclusion} from './frontend/src/conclusion.ts'
    import {readFileSync} from 'node:fs'
    const rows = JSON.parse(readFileSync(0, 'utf8'))
    console.log(JSON.stringify(rows.map(conclusion)))
    """
    proc = subprocess.run(['node', '--input-type=module', '-e', script], cwd=ROOT,
                          input=json.dumps(results), encoding='utf8', capture_output=True, check=True)
    return json.loads(proc.stdout)


def summary(rows):
    return dict(n=len(rows), cnn_ai=sum(r['label'] == 'AI_GENERATED' for r in rows),
                combined_ai=sum(r['research']['label'] == 'AI_GENERATED' for r in rows),
                ui=dict(Counter(r['headline'] for r in rows)))


def run(index):
    verified(detector.path, CHECKPOINT)
    rows, excluded = [], Counter()
    for meta, data, image in candidates(index, excluded):
        for variant, raw in variants(data, image):
            fmt = validate_image(raw)['format']
            prediction = detector.predict(raw)
            if prediction['model_sha256'] != CHECKPOINT:
                raise ValueError('Checkpoint CNN berubah')
            rows.append(dict(**meta, variant=variant, label=prediction['label'],
                             research=combined.predict(raw), provenance=inspect_origin(raw, fmt),
                             corner_mark=visible_mark(raw)))
    if {r['kind'] for r in rows} != {'phones', 'ai'}:
        raise ValueError('Dua kelompok wajib tersedia')
    for row, title in zip(rows, headlines(rows), strict=True):
        row['headline'] = title
    report = dict(excluded=dict(excluded), rows=rows, groups={})
    for kind in ('phones', 'ai'):
        for key in ('source', 'jpeg1600', 'jpeg1280'):
            group = [r for r in rows if r['kind'] == kind and r['variant'] == key]
            report['groups'][kind + '_' + key] = summary(group)
    payload = json.dumps(report, sort_keys=True, indent=2).encode()
    digest = hashlib.sha256(payload).hexdigest()
    OUTPUT.mkdir(exist_ok=True, parents=True)
    target = OUTPUT / (digest + '.json')
    if not target.exists():
        with target.open('xb') as f:
            f.write(payload)
    verified(target, digest)
    print(digest, excluded, report['groups'])


if __name__ == '__main__':
    run(prior())
