"""Eksperimen kecil dengan ekstraktor fitur beku. Tidak mengubah model aplikasi."""
import gc
import hashlib
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from sklearn.linear_model import LogisticRegression
from torchvision import models

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.detector import Detector
from backend.app.image_validation import validate_image
from ml.baseline import image_tensor, read_splits
from scripts.calibrate import compare, fit
from scripts.evaluate_model import test_rows

WEIGHTS = {
    "efficientnet_b0": (models.EfficientNet_B0_Weights.DEFAULT,
                        "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934"),
    "convnext_tiny": (models.ConvNeXt_Tiny_Weights.DEFAULT,
                      "983f1562536e84ff750a1576fb08e54de751dbf2e17c0d8a4a13704341fdcd3d"),
}
REAL = "fruits.jpg baboon.jpg building.jpg left01.jpg messi5.jpg butterfly.jpg graf1.png basketball1.png rubberwhale1.png home.jpg sudoku.png box.png".split()


def sample(rows, count, seed):
    rng = random.Random(seed)
    return [row for label in (0, 1) for row in
            rng.sample([r for r in rows if r[1] == label], count)]


def read_json(name):
    return json.loads((ROOT / "docs" / name).read_text(encoding="utf-8-sig"))


def external():
    names = ["real/" + name for name in REAL]
    names += [f"{g}/p{i:03}.{ext}" for g, ext in
              [("dalle", "png"), ("bing", "jpg"), ("nanobanana", "png")] for i in range(5, 9)]
    seen = set(read_json("external_eval.json")["sha256"].values())
    hashes, rows = {}, []
    for name in names:
        path = ROOT / "datasets/raw/phase85" / name
        data = path.read_bytes()
        validate_image(data)
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen:
            raise ValueError("Duplikat sampel eksternal")
        seen.add(digest)
        hashes[name] = digest
        rows.append((path, int(not name.startswith("real/"))))
    return rows, hashes


def load_backbone(name, device):
    weights, expected = WEIGHTS[name]
    path = ROOT / ".cache/torch/hub/checkpoints" / weights.url.split("/")[-1]
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError("Hash bobot tidak cocok")
    state = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    with torch.device("meta"):
        model = getattr(models, name)(weights=None)
    model.load_state_dict(state, assign=True)
    model.classifier[-1] = torch.nn.Identity()
    return model.eval().requires_grad_(False).to(device), weights.transforms()


@torch.inference_mode()
def extract(model, transform, rows, device, augment=False):
    batches, labels = [], []
    for start in range(0, len(rows), 8):
        images = []
        for path, label in rows[start:start + 8]:
            if transform is None:
                x = image_tensor(path)
            else:
                with Image.open(path) as image:
                    x = transform(ImageOps.exif_transpose(image).convert("RGB"))
            images.append(x)
            labels.append(label)
            if augment:
                images.append(x.flip(-1))
                labels.append(label)
        batches.append(model(torch.stack(images).to(device)).cpu().numpy())
    return np.concatenate(batches), np.array(labels)


def summarize(margins, labels, temperature):
    scores = compare((margins, labels), temperature)
    scores["false_positive"] = int(np.sum((margins > 0) & (labels == 0)))
    scores["false_negative"] = int(np.sum((margins <= 0) & (labels == 1)))
    return scores


def experiment(name, device, sets):
    if name == "baseline":
        detector = Detector(device=device)
        detector.load()
        model, transform = detector.model, None
        config = read_json("calibration.json")
        if detector.digest != config["model_sha256"]:
            raise ValueError("Model acuan berubah")
        temperature = config["temperature"]

        def predict(rows):
            z, y = extract(model, transform, rows, device)
            return z[:, 1] - z[:, 0], y
    else:
        model, transform = load_backbone(name, device)
        x, y = extract(model, transform, sets["train"], device, augment=True)
        head = LogisticRegression(alpha=1, max_iter=1000).fit(x, y)
        if head.n_iter_.max() >= head.max_iter:
            raise ValueError("Regresi belum konvergen")

        def predict(rows):
            features, labels = extract(model, transform, rows, device)
            return head.decision_function(features), labels

        temperature = fit(*predict(sets["validation"]))
    result = {"temperature": temperature}
    for key in ("test", "external"):
        margins, labels = predict(sets[key])
        result[key] = summarize(margins, labels, temperature)
        if key == "external":
            result[key]["correct"] = {
                group: sum(int((margin > 0) == y) for (path, y), margin in zip(sets[key], margins)
                           if path.parent.name == group)
                for group in ("real", "bing", "dalle", "nanobanana")
            }
    return result


def run():
    folder = ROOT / "datasets/processed/cifake"
    splits, fingerprint = read_splits(folder)
    splits["test"], _ = test_rows(folder)
    config = read_json("calibration.json")
    if (fingerprint != config["manifest_sha256"] or
            hashlib.sha256((folder / "test.csv").read_bytes()).hexdigest() != config["test_manifest_sha256"]):
        raise ValueError("Manifest CIFAKE berubah")
    root = (ROOT / "datasets/raw/cifake").resolve()
    sets = {}
    for key, n in [("train", 512), ("validation", 128), ("test", 256)]:
        sets[key] = [((root / p).resolve(), y) for p, y in sample(splits[key], n, 85)]
        if any(not p.is_relative_to(root) for p, _ in sets[key]):
            raise ValueError("Jalur tidak aman")
    sets["external"], hashes = external()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    report = dict(device=device, seed=85, external_sha256=hashes)
    for name in ["baseline", *WEIGHTS]:
        print(name, file=sys.stderr, flush=True)
        report[name] = experiment(name, device, sets)
        gc.collect()
        torch.cuda.empty_cache()
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
