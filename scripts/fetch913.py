"""Sampel latih tambahan Commons, maksimum 60 MiB foto per pemanggilan."""
import argparse
from io import BytesIO
import hashlib
import json
import re
from time import sleep

from PIL import Image
import requests

from scripts.phones912 import OUT as OLD, candidates

OUT = OLD.parent / 'phase913'
PHONES = {
    'Samsung Galaxy A52': ('SM-A525F', 'SM-A525M'),
    'Samsung Galaxy S10': ('SM-G973F', 'SM-G973U1', 'SM-G973N', 'Samsung Galaxy S10'),
    'Xiaomi Mi 9': ('MI 9', 'Xiaomi Mi 9'),
    'Huawei P30 Pro': ('VOG-L29', 'VOG-AL10', 'VOG-L04'),
    'OnePlus 6': ('ONEPLUS A6003', 'ONEPLUS A6000'),
}
DEVICES = {
    'iPhone 13': 'iPhone 13',
    'Google Pixel 7': 'Pixel 7',
    'Samsung Galaxy S21': 'SM-G991',
    'Canon EOS 600D': 'Canon EOS 600D',
    'Nikon D7000': 'NIKON D7000',
}


def camera(data, device, codes=None):
    with Image.open(BytesIO(data)) as img:
        if (img.format != 'JPEG' or max(img.size) > 8192
                or img.width * img.height > 20_000_000):
            return None
        model = str(img.getexif().get(272, '')).strip()
        expected = codes or (PHONES[device] if device in PHONES else (DEVICES[device],))
        if model in expected or (device == 'Samsung Galaxy S21' and re.fullmatch('SM-G991[A-Z0-9]+', model)):
            img.load()
            return model
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phones', action='store_true')
    devices = PHONES if parser.parse_args().phones else DEVICES
    collect(devices, OUT)


def collect(devices, folder, codes=None):
    folder.mkdir(exist_ok=True, parents=True)
    with requests.Session() as session:
        session.trust_env = False
        session.headers['User-Agent'] = 'AiDetectorPhotoStudy/1.0 (https://github.com/azizilhamr21/ai-detectorr)'
        for device in devices:
            remaining = 12 << 20
            count = 0
            sleep(1)
            options = sorted(candidates(session, device), key=lambda r: r['size'])
            for info in options:
                if count >= 8 or info['size'] + 1 > remaining:
                    break
                key = info['sha1']
                if not re.fullmatch('[0-9a-f]{40}', key) or min(info['width'], info['height']) < 800:
                    continue
                path = folder / (key + '.jpg')
                if path.exists():
                    data = path.read_bytes()
                else:
                    sleep(2)
                    with session.get(info['url'], stream=True, timeout=45, allow_redirects=False) as r:
                        if r.status_code == 429:
                            r.raise_for_status()
                        if r.status_code != 200:
                            continue
                        remaining -= info['size'] + 1
                        data = r.raw.read(info['size'] + 1)
                if hashlib.sha1(data).hexdigest() != key:
                    continue
                try:
                    model = camera(data, device, codes[device] if codes else None)
                except (OSError, ValueError):
                    continue
                if not model:
                    continue
                record = dict(device=device, model=model, source=info['descriptionurl'],
                              attribution=info['extmetadata'], sha=hashlib.sha256(data).hexdigest())
                if not path.exists():
                    with path.open('xb') as f:
                        f.write(data)
                meta = path.with_suffix('.json')
                if not meta.exists():
                    with meta.open('x', encoding='utf8') as f:
                        json.dump(record, f)
                count += 1
            print(device, count, flush=True)


if __name__ == '__main__':
    main()
