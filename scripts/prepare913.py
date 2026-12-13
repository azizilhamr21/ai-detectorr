"""Buat manifest tambahan khusus latih. Tidak mengubah pembagian fase 9.12."""
from collections import Counter
import hashlib
import json

import numpy as np

from scripts.evaluate99 import ROOT, inspect_pixels
from scripts.fetch913 import OLD, OUT, camera
from scripts.train910 import accept

BASE = '7f44860d12b4ccd4d00798d505b8cb4f2ffbbe31cb292e500747f0d0d18db641'


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def artist(record):
    return record['attribution'].get('Artist', {}).get('value', '').strip().casefold()


def check(path, record):
    data = path.read_bytes()
    if (hashlib.sha1(data).hexdigest() != path.stem
            or hashlib.sha256(data).hexdigest() != record['sha']
            or not record['model'] or camera(data, record['device']) != record['model']):
        raise ValueError('Foto atau EXIF berubah ' + path.name)
    license_name = record['attribution']['LicenseShortName']['value']
    if license_name not in {'CC BY-SA 4.0', 'CC BY 4.0', 'CC0', 'CC BY-SA 3.0'}:
        raise ValueError('Lisensi tidak sesuai')
    pixel, fp, _ = inspect_pixels(data)
    return {record['sha'], pixel, record['source']}, fp


def main():
    base = read(ROOT / 'models/phase912_research' / BASE / 'manifest.json')
    if hashlib.sha256(json.dumps(base).encode()).hexdigest() != BASE:
        raise ValueError('Manifest 9.12 berubah')
    seen, fingerprints = set(), []
    for _, sha, *_ in base:
        with np.load(ROOT / '.cache/phase912_v1' / (sha + '.npz'), allow_pickle=False) as cached:
            seen.update((sha, str(cached['pixel'])))
            fingerprints.append(int(str(cached['fp'])))
    old = [read(p) for p in OLD.glob('*.json')]
    if not old:
        raise ValueError('Metadata ponsel 9.12 tidak tersedia')
    authors = {artist(r) for r in old}
    seen.update(r['source'] for r in old)
    rows, drops = [], Counter()
    for meta in sorted(OUT.glob('*.json')):
        record = read(meta)
        keys, fp = check(meta.with_suffix('.jpg'), record)
        if not artist(record) or artist(record) in authors:
            drops['atribusi kosong atau sama dengan validasi'] += 1
        elif not accept(seen, fingerprints, keys, fp):
            drops['duplikat atau mirip'] += 1
        else:
            rows.append(dict(record, file=meta.stem + '.jpg', split='train', label=0))
    if not rows:
        raise ValueError('Tidak ada foto yang lolos')
    data = json.dumps(dict(base=BASE, rows=rows), sort_keys=True, indent=2).encode()
    digest = hashlib.sha256(data).hexdigest()
    folder = OUT / 'manifests'
    folder.mkdir(exist_ok=True)
    target = folder / (digest + '.json')
    if not target.exists():
        with target.open('xb') as f:
            f.write(data)
    if target.read_bytes() != data:
        raise ValueError('Konflik manifest')
    print(len(base), len(rows), Counter(r['model'] for r in rows), drops,
          len({artist(r) for r in rows}), digest)


if __name__ == '__main__':
    main()
