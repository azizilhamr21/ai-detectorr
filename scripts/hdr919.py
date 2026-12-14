"""Tambahan HDR+ CC BY-SA. Kecualikan tanggal pengambilan set 9.11."""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import threading
from urllib.parse import quote

from PIL import Image
import requests
from scripts.fetch911 import DATA as OLD, BASE, client

DATA = OLD.parent / 'phase919/hdr'
LOCAL = threading.local()


def gallery():
    params = dict(prefix='20171106/gallery_20171023/', fields='nextPageToken,items(name,size,md5Hash)')
    rows = []
    with client() as s:
        while True:
            r = s.get(BASE + '/storage/v1/b/hdrplusdata/o', params=params, timeout=35)
            r.raise_for_status()
            page = r.json()
            rows.extend(page['items'])
            if not page.get('nextPageToken'):
                break
            params['pageToken'] = page['nextPageToken']
    dates = {r['name'].split('/')[-2].split('_')[1] for r in json.loads((OLD/'manifest.json').read_bytes())}
    return sorted((r for r in rows if r['name'].endswith('.jpg') and int(r['size']) < 6 << 20
                   and Path(r['name']).stem.split('_')[1] not in dates), key=lambda r: int(r['size']))


def fetch(item):
    p = DATA / (hashlib.sha256(item['name'].encode()).hexdigest()+'.jpg')
    meta = p.with_suffix('.json')
    if meta.exists():
        return 1
    if not hasattr(LOCAL, 's'):
        LOCAL.s = client()
    url = BASE + '/hdrplusdata/' + quote(item['name'])
    try:
        with LOCAL.s.get(url, timeout=40, stream=True, allow_redirects=False) as r:
            if r.status_code != 200:
                return 0
            data = r.raw.read(int(item['size'])+1)
        if base64.b64encode(hashlib.md5(data).digest()).decode() != item['md5Hash']:
            return 0
        with Image.open(BytesIO(data)) as im:
            if im.format!='JPEG' or im.width*im.height>20000000:
                return 0
            model = str(im.getexif().get(272, '')).strip() or 'HDR+'
            iso = im.getexif().get_ifd(34665).get(34855)
            iso = int(iso) if isinstance(iso,(int,float)) else None
    except (requests.RequestException, OSError, ValueError):
        return 0
    if not p.exists():
        with p.open('xb') as f:
            f.write(data)
    with meta.open('x') as f:
        json.dump(dict(item, source=url, sha=hashlib.sha256(data).hexdigest(), model=model, iso=iso),f)
    return 1


def run():
    DATA.mkdir(parents=True, exist_ok=True)
    items = gallery()
    n = 0
    with ThreadPoolExecutor(5) as pool:
        for start in range(0, 1150, 25):
            n += sum(pool.map(fetch, items[start:start+25]))
            print(start+25,n)
            if n>=975 or (start>=50 and n==0):
                break


if __name__ == '__main__':
    run()
