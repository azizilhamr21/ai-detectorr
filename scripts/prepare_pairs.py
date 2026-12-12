"""Ekstrak pasangan sumber 1–500. Memerlukan PyArrow terpisah."""
import hashlib
import json
import re
from pathlib import Path
from io import BytesIO

from PIL import Image
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "datasets/raw/phase86"
OUT = ROOT / "datasets/processed/phase86"


def prepare():
    seen, records = set(), []
    OUT.mkdir(exist_ok=True, parents=True)
    for file in sorted(RAW.rglob("*.parquet")):
        group = file.parent.name
        if group not in ("real", "sd15", "sdxl", "kandinsky22"):
            raise ValueError(group)
        columns = ["source_real_id", "generator", "label", "image", "sha256", "prompt"]
        for batch in pq.ParquetFile(file).iter_batches(batch_size=8, columns=columns, use_threads=False):
            for row in batch.to_pylist():
                source = row["source_real_id"]
                if not re.fullmatch(r"real_\d{6}", source) or not 1 <= int(source[5:]) <= 500:
                    continue
                data = row["image"]
                sha = hashlib.sha256(data).hexdigest()
                if (row["generator"] != group or row["label"] != int(group != "real")
                        or sha != row["sha256"] or len(data) > 4_000_000):
                    raise ValueError((source, group))
                with Image.open(BytesIO(data)) as im:
                    if im.format != "PNG" or im.size != (512, 512) or im.mode != "RGB":
                        raise ValueError("Format tidak sesuai")
                    pixel = hashlib.sha256(im.tobytes()).hexdigest()
                if pixel in seen:
                    raise ValueError("Piksel duplikat")
                seen.add(pixel)
                path = OUT / f"{source}_{group}.png"
                if not path.exists():
                    with path.open("xb") as f:
                        f.write(data)
                if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                    raise ValueError("Konflik gambar")
                prompt = " ".join((row["prompt"] or "").lower().split())
                records.append([source, group, sha, hashlib.sha256(prompt.encode()).hexdigest() if prompt else None])
    manifest = OUT / "pairs.json"
    payload = json.dumps(sorted(records))
    if manifest.exists():
        if manifest.read_text() != payload:
            raise ValueError("Konflik manifest")
    else:
        with manifest.open("x") as f:
            f.write(payload)
    print(len(records), hashlib.sha256(payload.encode()).hexdigest())


if __name__ == "__main__":
    prepare()
