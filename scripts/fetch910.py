"""Ambil hanya core/train OpenFake untuk riset lokal."""
import argparse
import hashlib
import json
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import requests

HOST = "datasets-server.huggingface.co"
OUT = Path(__file__).resolve().parents[1] / "datasets/raw/phase910"
LOCAL = threading.local()


def read(url, limit):
    if urlsplit(url).scheme != "https" or urlsplit(url).netloc != HOST:
        raise ValueError("Host tidak sesuai")
    if not hasattr(LOCAL, "session"):
        LOCAL.session = requests.Session()
        LOCAL.session.trust_env = False
    for attempt in range(3):
        try:
            with LOCAL.session.get(url, stream=True, timeout=25, allow_redirects=False) as r:
                if r.status_code == 200:
                    data = r.raw.read(limit + 1, decode_content=True)
                    if len(data) > limit:
                        return None
                    return data
                if r.status_code == 429:
                    time.sleep(min(60, int(r.headers.get("Retry-After", "10"))))
                elif r.status_code < 500:
                    return None
        except (requests.RequestException, OSError):
            pass
        time.sleep(2 ** attempt)
    return None


def fetch(entry, folder=OUT):
    row = entry["row"]
    index = int(entry["row_idx"])
    path = folder / f"{index}.json"
    if path.exists():
        return 1
    image = row["image"]
    if (row["label"] not in ("real", "fake") or not row["model"] or not image
            or image["width"] * image["height"] > 20_000_000
            or max(image["width"], image["height"]) > 8192):
        return 0
    data = read(image["src"], 2 << 20)
    if not data:
        return 0
    sha = hashlib.sha256(data).hexdigest()
    record = dict(id=row["row_id"], label=row["label"], model=row["model"],
                  source_sha=row["image_sha256"], sha=sha)
    target = folder / (sha + ".img")
    try:
        with target.open("xb") as f:
            f.write(data)
    except FileExistsError:
        pass
    with path.open("x", encoding="utf8") as f:
        json.dump(record, f)
    return 1


def main(recover=False):
    OUT.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUT).free < 7 << 30:
        raise RuntimeError("Ruang disk kurang")
    with ThreadPoolExecutor(6) as pool:
        existing = {int(p.stem) // 100 for p in OUT.glob('*.json')}
        size = 25 if recover else 100
        for offset in range(0, 2600, size):
            if recover and offset // 100 in existing:
                continue
            url = (f"https://{HOST}/rows?dataset=ComplexDataLab%2FOpenFake"
                   f"&config=core&split=train&offset={offset}&length={size}")
            raw = read(url, 4 << 20)
            if not raw:
                print("Metadata gagal", offset, flush=True)
                if offset == 0 and not recover:
                    raise RuntimeError("Tidak dapat membaca core/train")
                continue
            rows = json.loads(raw)["rows"]
            print(offset, sum(pool.map(fetch, rows)), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--recover', action='store_true', help='Coba lagi halaman kosong')
    main(parser.parse_args().recover)
