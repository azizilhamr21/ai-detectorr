"""Uji eksploratif pada sampel luar CIFAKE tanpa penyesuaian suhu."""
import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.detector import Detector
from backend.app.image_validation import validate_image
from ml.baseline import image_tensor
from scripts.calibrate import compare

GROUPS = {
    "real": "astronaut.png brick.png camera.png chelsea.png coffee.png coins.png grass.png gravel.png hubble_deep_field.jpg moon.png rocket.jpg".split(),
    **{name: [f"p{i:03}.{ext}" for i in range(1, 5)]
       for name, ext in [("bing", "jpg"), ("dalle", "png"), ("nanobanana", "png")]},
}


def variants(raw):
    yield "original", BytesIO(raw)
    with Image.open(BytesIO(raw)) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        for key, img, fmt in [
            ("jpeg75", rgb, "JPEG"),
            ("resize128", rgb.resize((128, 128), Image.Resampling.BILINEAR), "PNG"),
        ]:
            stream = BytesIO()
            img.save(stream, format=fmt, quality=75)
            stream.seek(0)
            yield key, stream


@torch.inference_mode()
def evaluate(detector, temperature):
    buckets, hashes = {}, {}
    for group, names in GROUPS.items():
        for name in names:
            path = ROOT / "datasets/raw/phase8" / group / name
            data = path.read_bytes()
            validate_image(data)
            digest = hashlib.sha256(data).hexdigest()
            if digest in hashes.values():
                raise ValueError("Duplikat dalam sampel eksternal")
            hashes[f"{group}/{name}"] = digest
            for key, stream in variants(data):
                x = image_tensor(stream).unsqueeze(0).to(detector.device)
                a, b = detector.model(x)[0].tolist()
                buckets.setdefault(key, []).append((b - a, int(group != "real"), group))
    results = {}
    for key, rows in buckets.items():
        z, y, _ = zip(*rows)
        results[key] = compare((z, y), temperature)
        results[key]["correct"] = {
            g: sum((margin > 0) == label for margin, label, group in rows if group == g)
            for g in GROUPS
        }
    return dict(results=results, sha256=hashes)


if __name__ == "__main__":
    config = json.loads((ROOT / "docs/calibration.json").read_text(encoding="utf-8-sig"))
    detector = Detector()
    detector.load()
    if detector.digest != config["model_sha256"]:
        raise ValueError("Checkpoint berbeda")
    print(json.dumps(evaluate(detector, config["temperature"]), indent=2))
