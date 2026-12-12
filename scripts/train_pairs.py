"""Pelatihan kepala linear untuk riset nonkomersial. Tidak dipakai API."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.transfer_probe import (Detector, WEIGHTS, extract, fit, load_backbone,
                                    read_json, sample, summarize, test_rows)

DATA = ROOT / "datasets/processed/phase86"
MANIFEST = "a708788359fc90390fdf43bcfb69f7266710e8552f80e5ec39f617a2cd3e9cd3"


def partition(records):
    prompts = {}
    for source, group, sha, prompt in records:
        if not re.fullmatch(r"real_\d{6}", source) or group not in ("real", "sd15", "sdxl", "kandinsky22"):
            raise ValueError("Nama tidak valid")
        if group != "real" and (not prompt or prompts.setdefault(source, prompt) != prompt):
            raise ValueError("Deskripsi tidak konsisten")
    sets = {"train": [], "validation": [], "test": []}
    for source, group, sha, _ in records:
        bucket = int(prompts[source][:8], 16) % 100
        split = "train" if bucket < 65 else "validation" if bucket < 80 else "test"
        if group == "kandinsky22" and split != "test":
            continue
        sets[split].append((source, group, sha))
    return sets


def report(z, y, groups, temperature):
    result = summarize(z, y, temperature)
    result["correct_total"] = {}
    for group in sorted(set(groups)):
        mask = np.array(groups) == group
        result["correct_total"][group] = [int(np.sum((z[mask] > 0) == y[mask])), int(mask.sum())]
    return result


def passes(counts):
    for group in ("real", "sd15", "sdxl", "kandinsky22"):
        correct, total = counts.get(group, (0, 0))
        if not total or correct / total < (.90 if group == "real" else .80):
            return False
    return True


def rows_for(records):
    rows = []
    for source, group, sha in records:
        path = DATA / f"{source}_{group}.png"
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
            raise ValueError("Gambar berubah")
        rows.append((path, int(group != "real")))
    return rows


def run():
    data = (DATA / "pairs.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != MANIFEST:
        raise ValueError("Manifest tidak cocok")
    sets = partition(json.loads(data))
    counts = {key: dict(Counter(r[1] for r in records)) for key, records in sets.items()}
    print(counts, file=sys.stderr, flush=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, transform = load_backbone("efficientnet_b0", device)
    x, y = extract(model, transform, rows_for(sets["train"]), device, augment=True)
    head = LogisticRegression(alpha=1, class_weight="balanced", max_iter=1000).fit(x, y)
    if head.n_iter_.max() >= 1000:
        raise ValueError("Belum konvergen")

    def candidate(rows):
        features, labels = extract(model, transform, rows, device)
        return head.decision_function(features), labels

    temp = fit(*candidate(rows_for(sets["validation"])))
    config = read_json("calibration.json")
    baseline = Detector(device=device)
    baseline.load()
    if baseline.digest != config["model_sha256"]:
        raise ValueError("CNN berubah")
    result = dict(counts=counts, device=device, temperature=temp, manifest=MANIFEST,
                  backbone=WEIGHTS["efficientnet_b0"][1], baseline=baseline.digest)

    def compare(name, rows, groups):
        margins, labels = candidate(rows)
        logits, _ = extract(baseline.model, None, rows, device)
        result[name] = {
            "efficientnet": report(margins, labels, groups, temp),
            "cnn": report(logits[:, 1] - logits[:, 0], labels, groups, config["temperature"])
        }
        print(name, file=sys.stderr, flush=True)

    compare("paired", rows_for(sets["test"]), [r[1] for r in sets["test"]])
    result["passes_paired"] = passes(result["paired"]["efficientnet"]["correct_total"])
    legacy, groups = [], []
    for phase, file, key in [("phase8", "external_eval", "sha256"), ("phase85", "transfer_probe", "external_sha256")]:
        for name, digest in read_json(file + ".json")[key].items():
            folder = ROOT / "datasets/raw" / phase
            path = (folder / name).resolve()
            if not path.is_relative_to(folder.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Data eksternal berubah")
            legacy.append((path, int(path.parent.name != "real")))
            groups.append(path.parent.name)
    compare("legacy", legacy, groups)
    manifests = ROOT / "datasets/processed/cifake"
    test, _ = test_rows(manifests)
    if hashlib.sha256((manifests / "test.csv").read_bytes()).hexdigest() != config["test_manifest_sha256"]:
        raise ValueError("Data CIFAKE berubah")
    rows = [(ROOT / "datasets/raw/cifake" / p, y) for p, y in sample(test, 256, 85)]
    compare("cifake", rows, ["ai" if y else "real" for _, y in rows])
    out = ROOT / "models/phase86_research"
    out.mkdir(exist_ok=True)
    target = out / "head.npz"
    if target.exists():
        with np.load(target, allow_pickle=False) as saved:
            result["matches_local_head"] = bool(
                np.allclose(saved["coef"], head.coef_)
                and np.allclose(saved["intercept"], head.intercept_)
                and np.isclose(saved["temperature"], temp)
                and saved["manifest"] == MANIFEST
                and saved["backbone"] == result["backbone"]
            )
        return result
    with target.open("xb") as f:
        np.savez(f, coef=head.coef_, intercept=head.intercept_, temperature=temp,
                 backbone=result["backbone"], manifest=MANIFEST)
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
