"""Kalibrasi suhu pada validasi CIFAKE dan evaluasi model beku."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from scipy.optimize import minimize_scalar
from scipy.special import expit
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.detector import Detector
from ml.baseline import ManifestDataset, read_splits
from scripts.evaluate_model import test_rows


def arrays(margins, labels):
    z, y = np.asarray(margins, dtype=float), np.asarray(labels)
    if (z.ndim != 1 or y.shape != z.shape or not z.size
            or not np.isfinite(z).all() or not np.isin(y, [0, 1]).all()):
        raise ValueError("Data skor tidak valid")
    return z, y.astype(float)


def loss(z, y):
    return float(np.logaddexp(0, (1 - 2 * y) * z).mean())


def fit(validation, labels):
    z, y = arrays(validation, labels)
    if len(np.unique(y)) != 2:
        raise ValueError("Validasi memerlukan kedua kelas")
    result = minimize_scalar(lambda t: loss(z / t, y), bounds=(0.1, 10), method="bounded")
    if not result.success:
        raise ValueError("Optimasi gagal")
    return float(result.x) if result.fun < loss(z, y) else 1.0


def measure(margins, labels, temperature=1.0):
    z, y = arrays(margins, labels)
    if not 0.1 <= temperature <= 10:
        raise ValueError("Suhu tidak valid")
    z = z / temperature
    p = expit(z)
    # ECE untuk peluang kelas AI, 15 interval sama lebar, termasuk p=1.
    bins = np.minimum((15 * p).astype(int), 14)
    ece = abs(np.bincount(bins, weights=p - y)).sum() / len(y)
    return dict(ece=float(ece), brier=float(np.mean((p - y)**2)), nll=loss(z, y),
                accuracy=float(np.mean((z > 0) == y)), samples=len(y))


@torch.inference_mode()
def infer(detector, dataset):
    margins, labels = [], []
    for x, y in DataLoader(dataset, batch_size=128, shuffle=False):
        logits = detector.model(x.to(detector.device)).cpu().double()
        margins.extend((logits[:, 1] - logits[:, 0]).tolist())
        labels.extend(y.tolist())
    return arrays(margins, labels)


def compare(data, temperature):
    return dict(raw=measure(*data), calibrated=measure(*data, temperature))


def run():
    manifests = ROOT / "datasets/processed/cifake"
    raw = ROOT / "datasets/raw/cifake"
    splits, fingerprint = read_splits(manifests)
    detector = Detector()
    detector.load()
    checkpoint = torch.load(detector.path, map_location="cpu", weights_only=True)
    if checkpoint.get("manifest_sha256") != fingerprint:
        raise ValueError("Manifest berbeda dari pelatihan")
    validation = infer(detector, ManifestDataset(raw, splits["validation"]))
    temperature = fit(*validation)
    report = dict(temperature=temperature, model_sha256=detector.digest,
                  manifest_sha256=fingerprint, validation=compare(validation, temperature))

    rows, _ = test_rows(manifests)
    report["test_manifest_sha256"] = hashlib.sha256((manifests / "test.csv").read_bytes()).hexdigest()
    report["test"] = compare(infer(detector, ManifestDataset(raw, rows)), temperature)
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
