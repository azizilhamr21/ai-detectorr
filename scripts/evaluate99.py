"""Validasi eksploratif CNN pada salinan dari penampil OpenFake."""
import argparse
import hashlib
import json
import re
from collections import Counter
from io import BytesIO

from PIL import Image, ImageOps

from backend.app.detector import Detector, ROOT

DATA = ROOT / "datasets/raw/phase99"
CHECKPOINT = "23f727eecda7ce69d5992d9702b2f19f7eedac43d7cad9ae290accc591562a1a"


def inspect_pixels(data):
    with Image.open(BytesIO(data)) as source:
        if (source.format not in {"JPEG", "PNG", "WEBP"} or getattr(source, "n_frames", 1) != 1
                or max(source.size) > 8192 or source.width * source.height > 20_000_000):
            raise ValueError("Gambar di luar batas aplikasi")
        image = ImageOps.exif_transpose(source).convert("RGB")
    pixel = hashlib.sha256(str(image.size).encode() + image.tobytes()).hexdigest()
    small = image.convert("L").resize((9, 8))
    fingerprint = sum((small.getpixel((x, y)) > small.getpixel((x+1, y))) << (9*y+x)
                      for y in range(8) for x in range(8))
    return pixel, fingerprint, image


def variants(data):
    pixel, fingerprint, image = inspect_pixels(data)
    buf = BytesIO()
    image.save(buf, "JPEG", quality=80)
    return pixel, fingerprint, buf.getvalue()


def run(compare=False):
    cnn = Detector()
    models = {"cnn": cnn}
    if compare:
        from backend.app.research import TextureDetector
        models["texture"] = TextureDetector()
    if hashlib.sha256(cnn.path.read_bytes()).hexdigest() != CHECKPOINT:
        raise ValueError("Checkpoint berbeda")
    seen, fingerprints, totals = set(), [], Counter()
    groups = {}
    for path in sorted(DATA.glob("*.json")):
        row = json.loads(path.read_text(encoding="utf-8-sig"))
        sha, label = row["sha"], row["label"]
        if not re.fullmatch("[0-9a-f]{64}", sha) or label not in {"real", "fake"}:
            raise ValueError(path.name)
        data = (DATA / (sha + ".img")).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError("Berkas berubah")
        pixel, fingerprint, jpeg = variants(data)
        keys = {row["id"], row["source_sha"], pixel}
        if seen & keys or any((fingerprint ^ f).bit_count() <= 5 for f in fingerprints):
            raise ValueError(f"Periksa kemiripan {path.name}")
        seen.update(keys)
        fingerprints.append(fingerprint)
        totals[label] += 1
        totals["hash_sama"] += sha == row["source_sha"]
        group = groups.setdefault((label, row["model"]), Counter())
        group["n"] += 1
        for name, model in models.items():
            predictions = []
            for mode, payload in [("viewer", data), ("jpeg80", jpeg)]:
                ai = model.predict(payload)["label"] == "AI_GENERATED"
                key = name + "_" + mode + "_ai"
                totals[label + "_" + key] += ai
                group[key] += ai
                predictions.append(int(ai))
            totals[name + "_changed"] += predictions[0] != predictions[1]
            print(path.stem, label, row["model"], name, *predictions)
    if not totals["real"] or not totals["fake"]:
        raise ValueError("Kedua kelas diperlukan")
    for key, counts in groups.items():
        print(key, dict(counts))
    print(dict(totals))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare", action="store_true", help="Sertakan model tekstur riset")
    run(parser.parse_args().compare)
