"""Evaluasi terpisah. Jangan menyetel parameter dari sampel p009-p016."""
import hashlib
from io import BytesIO
import json

from PIL import Image, ImageOps

from backend.app.detector import Detector, ROOT
from backend.app.provenance import inspect_origin
from backend.app.mark import visible_mark
from backend.app.research import TextureDetector
from scripts.fetch_phase97 import OUT
from scripts.texture_probe import legacy


def versions(data):
    yield "original", data
    with Image.open(BytesIO(data)) as im:
        image = ImageOps.exif_transpose(im).convert("RGB")
    for mode, img, fmt in [
        ("jpeg80", image, "JPEG"),
        ("resize", image.resize((512, 512)), "PNG"),
        ("screen_proxy", ImageOps.expand(image.resize((768, 768)), 32, "#101d34"), "PNG"),
    ]:
        buf = BytesIO()
        img.save(buf, format=fmt, quality=80)
        yield mode, buf.getvalue()


def summarize(rows, cnn, texture):
    results = {}
    for path in rows:
        with Image.open(path) as source:
            original_format = source.format
        for mode, data in versions(path.read_bytes()):
            counts = results.setdefault(mode, dict(n=0, cnn_ai=0, texture_ai=0, declared_ai=0,
                                                   both_real=0, declared_despite_both_real=0,
                                                   corner_mark=0, mark_despite_both_real=0))
            a = cnn.predict(data)["label"] == "AI_GENERATED"
            b = texture.predict(data)["label"] == "AI_GENERATED"
            fmt = original_format if mode == "original" else ("JPEG" if mode == "jpeg80" else "PNG")
            origin = inspect_origin(data, fmt)
            if origin == "unavailable":
                raise RuntimeError("Pemeriksaan metadata tidak tersedia")
            declared = origin == "ai_declared"
            mark = visible_mark(data)
            counts["corner_mark"] += mark
            counts["mark_despite_both_real"] += mark and not (a or b)
            counts["n"] += 1
            counts["cnn_ai"] += a
            counts["texture_ai"] += b
            counts["declared_ai"] += declared
            counts["both_real"] += not (a or b)
            counts["declared_despite_both_real"] += declared and not (a or b)
    return results


def run():
    old, groups = legacy()
    test = [OUT / f"p{i:03}.png" for i in range(9, 17)]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in test}
    if len(set(hashes.values())) != 8 or set(hashes.values()) & {hashlib.sha256(p.read_bytes()).hexdigest() for p, _ in old}:
        raise ValueError("Sampel duplikat")
    cnn = Detector()
    if hashlib.sha256(cnn.path.read_bytes()).hexdigest() != "23f727eecda7ce69d5992d9702b2f19f7eedac43d7cad9ae290accc591562a1a":
        raise ValueError("Checkpoint berubah")
    texture = TextureDetector()
    results = {"sha256": hashes}
    for name, paths in [
        ("references", [p for (p, y) in old if not y]),
        ("previous", [p for (p, _), g in zip(old, groups) if g == "nanobanana"]),
        ("new", test),
    ]:
        results[name] = summarize(paths, cnn, texture)
        print(name, results[name], flush=True)
    (ROOT / "docs/origin_results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run()
