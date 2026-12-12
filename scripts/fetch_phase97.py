"""Delapan PNG publik baru untuk evaluasi terpisah, maksimal 24 MiB."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

REV = "cd1be53a0d3c44ec064557550d4d414e65efdd3e"
REPO = "DeepFakeDetector/manual-gen-images"
OUT = Path(__file__).resolve().parents[1] / "datasets/raw/phase97/nanobanana"


def fetch():
    api = f"https://huggingface.co/api/models/{REPO}/tree/{REV}/images/nanobanana"
    with urlopen(api, timeout=30) as response:
        entries = {r["path"]: r for r in json.load(response)}
    OUT.mkdir(exist_ok=True, parents=True)
    for i in range(9, 17):
        name = f"images/nanobanana/p{i:03}.png"
        entry = entries[name]
        dest = OUT / Path(name).name
        if entry["size"] > 3 * 1024**2:
            raise ValueError(name)
        if dest.exists():
            data = dest.read_bytes()
        else:
            with urlopen(f"https://huggingface.co/{REPO}/resolve/{REV}/{name}", timeout=40) as r:
                data = r.read(entry["size"] + 1)
        if hashlib.sha256(data).hexdigest() != entry["lfs"]["oid"]:
            raise ValueError(name)
        if not dest.exists():
            with dest.open("xb") as f:
                f.write(data)
        print(dest.name, len(data), flush=True)


if __name__ == "__main__":
    fetch()
