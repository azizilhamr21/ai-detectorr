"""Pemisahan berdasarkan atribusi, SHA, identitas sumber dan dHash."""
from collections import Counter
from hashlib import sha256
import argparse
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from scripts.commons919 import DATA, PHONE, artist
from scripts.evaluate99 import inspect_pixels
from scripts.pack918 import ROOT, dataset
from scripts.prepare917 import exclusions, verified_image
from scripts.train910 import accept

OUT = ROOT / 'datasets/processed/phase919'


def creator(r):
    return sha256(artist(r).encode()).hexdigest()


def records(folder):
    for path in sorted((DATA / folder).glob('*.json')):
        r = json.loads(path.read_bytes())
        r['file'] = path.with_suffix('.jpg').relative_to(ROOT).as_posix()
        yield r


def check(r):
    data = verified_image(ROOT / r['file'], r['sha'])
    cached = ROOT / '.cache/phase919_pixels' / (r['sha'] + '.json')
    if cached.exists():
        entry = json.loads(cached.read_bytes())
        if entry['model'] != r['model']:
            raise ValueError('Model cache berbeda')
        return entry['pixel'], entry['fp'], entry['brightness']
    with Image.open(BytesIO(data)) as im:
        if im.format != 'JPEG' or str(im.getexif().get(272,'')).strip() != r['model']:
            raise ValueError('Model EXIF tidak sesuai')
    pixel, fp, image = inspect_pixels(data)
    brightness = image.convert('L').resize((1,1), Image.Resampling.BOX).getpixel((0,0))
    cached.parent.mkdir(parents=True,exist_ok=True)
    with cached.open('x') as f:
        json.dump(dict(model=r['model'],pixel=pixel,fp=fp,brightness=brightness), f)
    return pixel, fp, brightness


def prior():
    seen, hashes, authors = exclusions()
    for r in dataset()['additions']:
        hashes.append(int(r['fp']))
        seen.update((r['sha'], r['pixel']))
        if 'attribution' in r:
            authors.add(artist(r))
            seen.add(r['source'])
        else:
            seen.update((r['source_sha'], r['id']))
    return seen, hashes, authors


def separate(photos, authors):
    eligible = [r for r in photos if artist(r) and artist(r) not in authors]
    counts = Counter(creator(r) for r in eligible if r['model'] == PHONE)
    if len(counts) < 2:
        raise ValueError('Atribusi iPhone kurang')
    dominant = counts.most_common(1)[0][0]
    reserved = set(counts) - {dominant}
    return ([r for r in eligible if r['model'] == PHONE and creator(r) in reserved],
            [r for r in eligible if creator(r) not in reserved])


def run():
    seen, hashes, authors = prior()
    photos = list(records('photos'))
    valid, train = separate(photos, authors)
    rows = []
    rejected = Counter()
    old = json.loads((DATA.parent / 'phase911/manifest.json').read_bytes())
    dates = {r['name'].split('/')[-2].split('_')[1] for r in old}
    for split, items in [('validation', valid), ('train', train), ('train', records('hdr'))]:
        for r in items:
            if 'name' in r and Path(r['name']).stem.split('_')[1] in dates:
                raise ValueError('Tanggal HDR+ sama')
            if 'attribution' in r and r['attribution']['LicenseShortName']['value'] not in {
                    'CC BY-SA 4.0', 'CC BY 4.0', 'CC BY-SA 3.0', 'CC0'}:
                raise ValueError('Lisensi tidak cocok')
            if r['model'] == 'HDR+':
                rejected['missing_model'] += 1
                continue
            pixel, fp, brightness = check(r)
            if not accept(seen, hashes, {r['source'], r['sha'], pixel}, fp):
                rejected['similar'] += 1
                continue
            rows.append(dict(file=r['file'], sha=r['sha'], model=r['model'], iso=r['iso'], label=0,
                             group=creator(r) if 'attribution' in r else None, split=split,
                             brightness=brightness, pixel=pixel, fp=str(fp)))
            if len(rows) % 100 == 0:
                print('Diterima',len(rows))
    print('Awal Commons', len(photos), 'terpilih', len(valid)+len(train), rejected)
    for split in ('validation','train'):
        print(split,Counter(r['model'] for r in rows if r['split']==split))
    if not any(r['split']=='validation' for r in rows):
        raise ValueError('Validasi kosong')
    payload = json.dumps(rows,sort_keys=True,indent=2).encode()
    OUT.mkdir(parents=True,exist_ok=True)
    path = OUT / (sha256(payload).hexdigest()+'.json')
    if not path.exists():
        with path.open('xb') as f:
            f.write(payload)
    if path.read_bytes()!=payload:
        raise ValueError('Manifest berubah')
    print(path.stem)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache',action='store_true')
    if parser.parse_args().cache:
        for folder in ('photos','hdr'):
            for i,r in enumerate(records(folder)):
                if r['model'] != 'HDR+':
                    check(r)
                if i%100 == 0:
                    print(folder,i)
    else:
        run()
