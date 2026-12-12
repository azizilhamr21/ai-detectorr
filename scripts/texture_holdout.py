"""Uji tambahan AI saja pada ID baru yang tersedia lokal."""
import hashlib
import json
from io import BytesIO

import numpy as np
from PIL import Image
import pyarrow.parquet as pq

from backend.app.research import TextureDetector
from ml.texture import features
from scripts.train_pairs import DATA, ROOT, MANIFEST


def run():
    data = (DATA / "pairs.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != MANIFEST:
        raise ValueError("Manifest berubah")
    known = json.loads(data)
    prompts = {r[3] for r in known}
    seen = {r[2] for r in known}
    detector = TextureDetector()
    detector.load()
    result = {}
    for group in ("sd15", "sdxl", "kandinsky22"):
        folder = ROOT / "datasets/raw/phase86/data" / group
        images = {}
        for path in sorted(folder.glob("*.parquet")):
            columns = ["source_real_id", "generator", "label", "prompt", "sha256", "image"]
            for batch in pq.ParquetFile(path).iter_batches(batch_size=8, columns=columns, use_threads=False):
                for row in batch.to_pylist():
                    source = row["source_real_id"]
                    if int(source.removeprefix("real_")) <= 500:
                        continue
                    prompt = " ".join((row["prompt"] or "").lower().split())
                    digest = hashlib.sha256(prompt.encode()).hexdigest()
                    if not prompt or digest in prompts or row["sha256"] in seen:
                        continue
                    payload = row["image"]
                    if (row["generator"] != group or row["label"] != 1 or
                            hashlib.sha256(payload).hexdigest() != row["sha256"]):
                        raise ValueError("Data berubah")
                    with Image.open(BytesIO(payload)) as image:
                        if image.size != (512, 512) or image.mode != "RGB" or image.format != "PNG":
                            raise ValueError("Format berubah")
                    prompts.add(digest)
                    seen.add(row["sha256"])
                    images[source] = payload
        rows = [(BytesIO(images[key]), 1) for key in sorted(images)[:100]]
        if not rows:
            raise ValueError("Sampel kurang")
        x, _ = features(detector.model, rows, ["original"], detector.device)
        p = detector.params
        x -= p["mean"]
        x /= p["scale"]
        z = x @ p["coef"].T + p["intercept"]
        result[group] = {"detected": int(np.sum(z > 0)), "total": len(rows),
                         "sha256": hashlib.sha256(b"".join(r.getvalue() for r, _ in rows)).hexdigest()}
        print(group, result[group], flush=True)
    (ROOT / "docs/texture_holdout.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    run()
