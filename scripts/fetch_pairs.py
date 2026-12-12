"""Subset riset nonkomersial. Jalankan secara eksplisit dari root."""
import hashlib
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = "Shanmuk4622/ai-detection-dataset-v2"
REV = "fcf133e203bb70ed3ec4c6daedf7180b426f72f8"
OUT = Path(__file__).resolve().parents[1] / "datasets/raw/phase86"


def fetch(entry):
    key = entry["rfilename"]
    name = OUT / key
    sha = entry["lfs"]["sha256"]
    if not name.exists():
        name.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/{key}"
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read(entry["size"] + 1)
        if len(data) != entry["size"] or hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(key)
        with name.open("xb") as f:
            f.write(data)
    with name.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != sha:
            raise ValueError(key)
    print(key, entry["size"], flush=True)


if __name__ == "__main__":
    url = f"https://huggingface.co/api/datasets/{REPO}/revision/{REV}?blobs=true"
    with urllib.request.urlopen(url, timeout=30) as r:
        files = json.load(r)["siblings"]
    needed = {
        "real/real-70beac4d-00000.parquet",
        "data/sd15/sd15-9869edce-00000.parquet",
        "data/sd15/sd15-9869edce-00001.parquet",
        "data/sdxl/sdxl-eedb9c47-00000.parquet",
        "data/kandinsky22/kandinsky22-fa5e04a6-00000.parquet",
    }
    selected = [x for x in files if x["rfilename"] in needed]
    size = sum(x["size"] for x in selected)
    print(len(selected), size, flush=True)
    if len(selected) != len(needed) or size > 560_000_000:
        raise ValueError("Ukuran subset tidak sesuai")
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(fetch, selected))
