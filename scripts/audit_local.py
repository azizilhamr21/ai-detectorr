"""Pemeriksaan lokal tanpa menulis ke basis data pengguna."""
import csv
import hashlib
import json
import random
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
from fastapi.testclient import TestClient
from app import main
from scripts.prepare_dataset import inspect_image
from scripts.evaluate_model import test_rows


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def audit():
    raw = ROOT / "datasets/raw"
    folder = ROOT / "datasets/processed/cifake"
    model = ROOT / "models/cifake_cnn_v1"
    rows, fingerprint = test_rows(folder)
    config = read(ROOT / "docs/calibration.json")
    report = read(model / "evaluation/evaluation_report.json")
    check(fingerprint == config["manifest_sha256"] == read(model / "training_report.json")["config"]["fingerprint"], "train")
    check(digest(model / "best.pt") == config["model_sha256"] == report["model_sha256"], "best.pt")
    check(digest(folder / "test.csv") == config["test_manifest_sha256"] == report["test_manifest_sha256"], "test")
    with (model / "evaluation/predictions.csv").open(encoding="utf-8-sig") as f:
        predictions = list(csv.DictReader(f))
    check(len(predictions) == len(rows) == report["samples"], "jumlah prediksi")
    correct = 0
    for (p, y), item in zip(rows, predictions):
        check((p, y) == (item["path"], int(item["actual"])), "urutan data uji")
        correct += (float(item["ai_score"]) > .5) == y
    check(abs(correct / len(rows) - report["accuracy"]) < 1e-10, "akurasi")
    print("Prediksi CIFAKE", correct, len(rows))
    for split in ("train", "validation", "test"):
        with (folder / (split + ".csv")).open(encoding="utf-8-sig") as f:
            records = list(csv.DictReader(f))
        for row in random.Random(86).sample(records, 128):
            path = (raw / "cifake" / row["path"]).resolve()
            check(path.is_relative_to((raw / "cifake").resolve()), "lokasi")
            check(inspect_image(path)["pixel_sha256"] == row["pixel_sha256"], "piksel")
        print(split, len(records), "128 piksel cocok")
        del records
    for phase, file, key in [("phase8", "external_eval", "sha256"), ("phase85", "transfer_probe", "external_sha256")]:
        mapping = read(ROOT / "docs" / (file + ".json"))[key]
        for name, value in mapping.items():
            path = (raw / phase / name).resolve()
            check(path.is_relative_to((raw / phase).resolve()) and digest(path) == value, phase)
        print(phase, len(mapping))
    with tempfile.TemporaryDirectory() as tmp, patch.object(main, "HISTORY_DB", Path(tmp) / "audit.db"), TestClient(main.app) as client:
        for url in ["/app/", "/app/app.js", "/app/app.css", "/api/health", "/api/info"]:
            client.get(url).raise_for_status()
        files = {"file": ("x.jpg", (raw / "cifake" / rows[0][0]).read_bytes(), "image/jpeg")}
        client.post("/api/upload", files=files).raise_for_status()
        result = client.post("/api/predict", files=files)
        result.raise_for_status()
        check(client.get("/api/history").json()["items"][0]["id"] == result.json()["id"], "riwayat")
        print("API OK", result.json()["detection"]["device"])


if __name__ == "__main__":
    audit()
