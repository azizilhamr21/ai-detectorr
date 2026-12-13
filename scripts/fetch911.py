"""Sampel deterministik JPEG HDR+ Google, Hasinoff dkk., CC BY-SA."""
import base64
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DATA = Path(__file__).resolve().parents[1] / 'datasets/raw/phase911'
BASE = 'https://storage.googleapis.com'
PREFIX = '20171106_subset/results_20171023/'


def client():
    session = requests.Session()
    session.trust_env = False
    session.mount('https://', HTTPAdapter(max_retries=Retry(
        total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
    return session


def fetch(item):
    name = item['name']
    size = int(item['size'])
    path = DATA / (hashlib.sha256(name.encode()).hexdigest() + '.jpg')
    if path.exists():
        data = path.read_bytes()
    else:
        with client() as session, session.get(
                BASE + '/hdrplusdata/' + quote(name), timeout=45, stream=True,
                allow_redirects=False) as response:
            response.raise_for_status()
            data = response.raw.read(size + 1)
    if len(data) != size or base64.b64encode(hashlib.md5(data).digest()).decode() != item['md5Hash']:
        raise ValueError('Integritas JPEG gagal')
    if not path.exists():
        with path.open('xb') as f:
            f.write(data)
    return dict(name=name, file=path.name, sha=hashlib.sha256(data).hexdigest())


def main():
    DATA.mkdir(exist_ok=True, parents=True)
    items = []
    params = dict(prefix=PREFIX, fields='nextPageToken,items(name,size,md5Hash)')
    with client() as session:
        while True:
            response = session.get(BASE + '/storage/v1/b/hdrplusdata/o', params=params, timeout=40)
            response.raise_for_status()
            page = response.json()
            items.extend(i for i in page['items'] if i['name'].endswith('/final.jpg')
                         and int(i['size']) <= 10 << 20)
            if not page.get('nextPageToken'):
                break
            params['pageToken'] = page['nextPageToken']
    items.sort(key=lambda i: hashlib.sha256(i['name'].encode()).digest())
    if len(items) < 60:
        raise ValueError(len(items))
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(fetch, items[:60]))
    path = DATA / 'manifest.json'
    if not path.exists():
        with path.open('x', encoding='utf8') as f:
            json.dump(rows, f, sort_keys=True)
    if json.loads(path.read_text(encoding='utf8')) != rows:
        raise ValueError('Manifest berbeda')
    print(len(rows), hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
