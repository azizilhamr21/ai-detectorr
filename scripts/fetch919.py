"""Pengunduhan terbatas, hanya gambar yang cocok dengan metadata kamera."""
from collections import defaultdict

from hashlib import sha1, sha256
from itertools import zip_longest
import json
import re
import shutil
import time
from urllib.parse import urlsplit

from PIL import Image
from io import BytesIO
import requests
from scripts.commons919 import DATA, META, PHONE, DEVICES, session, artist

PHOTOS = DATA / 'photos'


def pick(rows):
    grouped = defaultdict(list)
    for r in sorted(rows, key=lambda r: r['size']):
        grouped[artist(r)].append(r)
    return [r for group in zip_longest(*grouped.values()) for r in group if r]


def fetch(s, r):
    key = r['key']
    url = urlsplit(r['url'])
    if not re.fullmatch('[a-f0-9]{40}', key) or url.scheme != 'https' or url.netloc != 'upload.wikimedia.org':
        raise ValueError('Lokasi tidak sesuai')
    dest = PHOTOS / (key + '.json')
    if dest.exists():
        return 1
    time.sleep(.8)
    try:
        with s.get(r['url'], stream=True, timeout=30, allow_redirects=False) as response:
            if response.status_code == 429:
                time.sleep(max(30, int(response.headers.get('Retry-After', '60'))))
                return 0
            if response.status_code != 200:
                return 0
            data = response.raw.read(r['size'] + 1)
        if sha1(data).hexdigest() != key:
            return 0
        with Image.open(BytesIO(data)) as im:
            if im.format != 'JPEG' or str(im.getexif().get(272, '')).strip() != r['model']:
                return 0
            if im.width*im.height > 20000000 or max(im.size)>8192:
                return 0
            exif = im.getexif().get_ifd(34665)
            iso = exif.get(34855)
            iso = int(iso) if isinstance(iso, (int,float)) else None
            im.load()
    except (OSError, ValueError, requests.RequestException):
        return 0
    path = dest.with_suffix('.jpg')
    if not path.exists():
        with path.open('xb') as f:
            f.write(data)
    with dest.open('x', encoding='utf8') as f:
        json.dump(dict(r, sha=sha256(data).hexdigest(), iso=iso), f)
    return 1


def run():
    PHOTOS.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(DATA).free < 12 << 30:
        raise ValueError('Ruang tidak cukup')
    n = 0
    with session() as s:
        for device in [PHONE] + [d for d in DEVICES if d != PHONE and d != 'iPhone 16 Pro']:
            path = META / (device + '.json')
            if not path.exists():
                continue
            rows = pick(json.loads(path.read_bytes()))
            cap = 58 if device == PHONE else 10
            count = 0
            for start in range(min(len(rows), 135 if device == PHONE else 18)):
                if count >= cap or n >= 190:
                    break
                count += fetch(s, rows[start])
                if start % 10 == 0:
                    print(device, count, 'total', n+count)
            n += count
            print('Selesai', device, count, n)


if __name__ == '__main__':
    run()
