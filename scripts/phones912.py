"""JPEG Commons berlisensi terbuka dengan pemeriksaan model EXIF."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit

from PIL import Image
import requests

OUT = Path(__file__).resolve().parents[1] / 'datasets/raw/phones912'
API = 'https://commons.wikimedia.org/w/api.php'


def candidates(session, device):
    params = dict(action='query', format='json', formatversion=2,
                  generator='categorymembers', gcmtype='file', gcmlimit=50,
                  gcmtitle='Category:Taken with ' + device, prop='imageinfo',
                  iiprop='url|size|sha1|extmetadata', iiextmetadatafilter='LicenseShortName|Artist|LicenseUrl')
    for _ in range(4):
        resp = session.get(API, params=params, timeout=30)
        resp.raise_for_status()
        page = resp.json()
        for entry in page.get('query', {}).get('pages', []):
            info = entry['imageinfo'][0]
            meta = info.get('extmetadata', {})
            license_name = meta.get('LicenseShortName', {}).get('value', '')
            url = urlsplit(info['url'])
            if (url.scheme == 'https' and url.netloc == 'upload.wikimedia.org'
                    and url.path.lower().endswith(('.jpg', '.jpeg'))
                    and info['size'] <= 10 << 20 and info['width'] * info['height'] <= 20_000_000
                    and license_name in {'CC BY-SA 4.0', 'CC BY 4.0', 'CC0', 'CC BY-SA 3.0'}):
                yield info
        if 'continue' not in page:
            break
        params.update(page['continue'])
        sleep(1)


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with requests.Session() as session:
        session.trust_env = False
        session.headers['User-Agent'] = 'AiDetectorPhotoStudy/1.0 (https://github.com/azizilhamr21/ai-detectorr)'
        for device in ['iPhone 15 Pro', 'Google Pixel 8']:
            count = 0
            for index, info in enumerate(candidates(session, device)):
                if index >= 40 or count >= 15:
                    break
                path = OUT / (info['sha1'] + '.jpg')
                if path.exists():
                    data = path.read_bytes()
                else:
                    sleep(2)
                    with session.get(info['url'], timeout=60, stream=True, allow_redirects=False) as r:
                        if r.status_code == 429:
                            return
                        if r.status_code != 200:
                            continue
                        data = r.raw.read(info['size'] + 1)
                if hashlib.sha1(data).hexdigest() != info['sha1']:
                    continue
                with Image.open(BytesIO(data)) as img:
                    model = str(img.getexif().get(272, '')).strip()
                    if model != device.removeprefix('Google '):
                        continue
                if not path.exists():
                    with path.open('xb') as f:
                        f.write(data)
                record = dict(model=model, source=info['descriptionurl'], attribution=info['extmetadata'],
                              sha=hashlib.sha256(data).hexdigest())
                if not path.with_suffix('.json').exists():
                    with path.with_suffix('.json').open('x', encoding='utf8') as f:
                        json.dump(record, f)
                count += 1
                print(model, count, flush=True)


if __name__ == '__main__':
    main()
