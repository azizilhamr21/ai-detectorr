"""Foto Commons dengan EXIF untuk eksperimen lokal 9.19."""
import json
import time
from urllib.parse import urlsplit

import requests

from scripts.phones912 import API, OUT as OLD


DATA = OLD.parent / 'phase919'
META = DATA / 'metadata_v2'
PHONE = 'iPhone 17 Pro'
DEVICES = [PHONE, 'iPhone 16 Pro', 'Google Pixel 9 Pro', 'Samsung Galaxy S24 Ultra',
           'iPhone 15', 'Google Pixel 9', 'Samsung Galaxy S21 Ultra', 'iPhone 14',
           'Xiaomi 13 Pro', 'Vivo X100 Pro', 'Oppo Find X5 Pro', 'Google Pixel 6 Pro',
           'Samsung Galaxy S22 Ultra', 'iPhone 13 Pro', 'Google Pixel 8 Pro',
           'Samsung Galaxy S23', 'Xiaomi 12 Pro', 'OnePlus 9 Pro', 'iPhone 12 Pro']
UA = 'AiDetectorPhotoStudy/1.0 (https://github.com/azizilhamr21/ai-detectorr)'


def artist(r):
    return r['attribution'].get('Artist', {}).get('value', '').strip().casefold()


def session():
    s = requests.Session()
    s.trust_env = False
    s.headers['User-Agent'] = UA
    return s


def metadata():
    META.mkdir(exist_ok=True, parents=True)
    with session() as s:
        for device in DEVICES:
            dest = META / (device + '.json')
            if dest.exists():
                continue
            params = dict(action='query', format='json', formatversion=2,
                          generator='categorymembers', gcmtype='file', gcmlimit=50,
                          gcmtitle='Category:Taken with ' + device, prop='imageinfo',
                          iiprop='url|size|sha1|commonmetadata|extmetadata',
                          iiextmetadatafilter='LicenseShortName|Artist|LicenseUrl')
            rows = []
            for _ in range(36 if device == PHONE else 12):
                time.sleep(0.6)
                resp = s.get(API, params=params, timeout=45)
                resp.raise_for_status()
                page = resp.json()
                for entry in page.get('query', {}).get('pages', []):
                    info = entry['imageinfo'][0]
                    meta = info['extmetadata']
                    model = next((x['value'] for x in info.get('commonmetadata', []) if x['name']=='Model'), '')
                    if not model or (device.startswith('iPhone') and model != device):
                        continue
                    if meta.get('LicenseShortName', {}).get('value') not in {
                            'CC BY-SA 4.0', 'CC BY 4.0', 'CC0', 'CC BY-SA 3.0'}:
                        continue
                    if not (info['size'] <= 6<<20 and min(info['width'], info['height'])>=800
                            and info['width']*info['height']<=20000000 and max(info['width'],info['height'])<=8192
                            and urlsplit(info['url']).path.lower().endswith(('.jpg','.jpeg'))):
                        continue
                    r = dict(device=device, model=model, attribution=meta, source=info['descriptionurl'],
                             url=info['url'], size=info['size'], key=info['sha1'])
                    if artist(r):
                        rows.append(r)
                if 'continue' not in page or len(rows) >= (320 if device == PHONE else 155):
                    break
                params.update(page['continue'])
            print(device, len(rows), len(set(artist(r) for r in rows)))
            with dest.open('x', encoding='utf8') as f:
                json.dump(rows, f)


if __name__ == '__main__':
    metadata()
