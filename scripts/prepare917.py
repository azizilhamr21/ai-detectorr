"""Manifest latih lokal. Tidak membaca partisi uji atau melatih model."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import zip_longest
import json
import re

from scripts.evaluate915 import DATA as VALID, prior, read
from scripts.evaluate99 import inspect_pixels
from scripts.fetch913 import camera
from scripts.fetch917 import DATA, TARGET
from scripts.phones917 import PHONES
from scripts.prepare913 import artist
from scripts.train910 import accept
from scripts.train914 import ROOT, EXTRA, manifest

OUTPUT = ROOT / 'datasets/processed/phase917'


def balance(rows, limit):
    # Ambil bergiliran agar sumber kecil tetap terwakili.
    groups = defaultdict(list)
    for row in sorted(rows, key=lambda r: r['sha']):
        groups[row['model']].append(row)
    ordered = [r for batch in zip_longest(*groups.values()) for r in batch if r]
    if len(ordered) < limit:
        raise ValueError(f'Baru tersedia {len(ordered)} dari {limit}')
    return ordered[:limit]


def combined(base, additions):
    old = [dict(part=part, sha=sha, label=y, model=model)
           for part, sha, y, model in base if part in ('old', 'new', 'extra')]
    real = [r for r in old if not r['label']]
    ai = balance([r for r in old if r['label']], len(real))
    rows = real + ai + [dict(part='phase917', **{k: r[k] for k in ('sha', 'model', 'label')})
                        for r in additions]
    if len(set(r['sha'] for r in rows)) != len(rows) or sum(r['label'] for r in rows)*2 != len(rows):
        raise ValueError('Manifest ganda atau tidak seimbang')
    return rows


def verified_image(path, sha):
    if not re.fullmatch('[0-9a-f]{64}', sha):
        raise ValueError('SHA tidak valid')
    data = path.read_bytes()
    if sha256(data).hexdigest() != sha:
        raise ValueError('Berkas berubah')
    return data


def exclusions():
    cache = ROOT / '.cache/phase915/prior.json'
    data = cache.read_bytes() if cache.exists() else b''
    if sha256(data).hexdigest() == 'f877c4289b9a346fb09ca477a386f9e471b45542e983fb553b02686e0affa039':
        keys, hashes, creators, _ = json.loads(data)
        seen, authors = set(keys), set(creators)
    else:
        seen, hashes, authors, _ = prior()
    photos = sorted((VALID / 'phones').glob('*.json'))
    ai = sorted((VALID / 'ai').glob('*.json'))
    if len(photos) < 32 or len(ai) < 23:
        raise ValueError('Validasi 9.15 belum lengkap')
    for p in photos + ai:
        r = read(p)
        if p.parent.name == 'phones':
            authors.add(artist(r))
            seen.add(r['source'])
            image = p.with_suffix('.jpg')
        else:
            seen.update([r['id'], r['source_sha']])
            image = p.parent / (r['sha'] + '.img')
        pixel, fp, _ = inspect_pixels(verified_image(image, r['sha']))
        seen.update([pixel, r['sha']])
        hashes.append(fp)
    return seen, hashes, authors


def load_sample(p):
    r = read(p)
    path = p.with_suffix('.jpg') if p.parent.name == 'phones' else DATA / (r['sha'] + '.img')
    return p, r, path, verified_image(path, r['sha'])


def samples():
    paths = sorted((DATA / 'phones').glob('*.json')) + sorted(DATA.glob('*.json'))
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(paths), 32):
            if i % 640 == 0:
                print('Periksa', i, '/', len(paths), flush=True)
            yield from pool.map(load_sample, paths[i:i+32])


def prepare(index):
    seen, hashes, authors = index
    drops = Counter()
    rows = [[], []]
    for p, r, path, data in samples():
        phone = p.parent.name == 'phones'
        if phone:
            if not artist(r) or artist(r) in authors:
                drops['artist'] += 1
                continue
            if not r['model'] or camera(data, r['device'], PHONES[r['device']]) != r['model']:
                raise ValueError('EXIF berubah')
            if r['attribution']['LicenseShortName']['value'] not in {
                    'CC BY-SA 4.0', 'CC BY 4.0', 'CC0', 'CC BY-SA 3.0'}:
                raise ValueError('Lisensi berubah')
            keys, label = {r['source']}, 0
        else:
            if not 16000 <= int(p.stem) < 26000 or not r['id'] or not r['source_sha']:
                raise ValueError('Identitas sumber tidak lengkap')
            label = {'real': 0, 'fake': 1}[r['label']]
            keys = {r['id'], r['source_sha']}
        try:
            pixel, fp, im = inspect_pixels(data)
        except (OSError, ValueError):
            drops['decode'] += 1
            continue
        if not accept(seen, hashes, keys | {pixel, r['sha']}, fp):
            drops['duplicate_or_similar'] += 1
            continue
        rows[label].append(dict(r, label=label, split='train', pixel=pixel, fp=str(fp),
                                size=list(im.size), file=path.relative_to(DATA).as_posix(),
                                metadata=p.relative_to(DATA).as_posix(),
                                origin='Commons' if phone else 'OpenFake/core/train'))
    print('Tersedia', list(map(len, rows)), drops, flush=True)
    phones = [r for r in rows[0] if r['origin'] == 'Commons']
    others = [r for r in rows[0] if r['origin'] != 'Commons']
    return phones + balance(others, TARGET-len(phones)) + balance(rows[1], TARGET)


def run():
    additions = prepare(exclusions())
    base, _ = manifest()
    rows = combined(base, additions)
    payload = json.dumps(dict(base914=EXTRA, additions=additions, train=rows),
                         sort_keys=True, indent=2).encode()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / (sha256(payload).hexdigest() + '.json')
    if not path.exists():
        with path.open('xb') as f:
            f.write(payload)
    if path.read_bytes() != payload:
        raise ValueError('Konflik manifest')
    print(path.name, Counter(r['label'] for r in rows), Counter(r['origin'] for r in additions))


if __name__ == '__main__':
    run()
