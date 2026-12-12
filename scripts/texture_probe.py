"""Fase 9.6. Riset nonkomersial, hanya bobot dan data lokal."""
import hashlib
import json

import numpy as np
import torch
from ml.texture import features
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from scripts.train_pairs import (DATA, MANIFEST, ROOT, WEIGHTS, fit, load_backbone,
                                 partition, read_json, report, rows_for)


def legacy():
    rows, groups = [], []
    for phase, file, key in [("phase8", "external_eval", "sha256"), ("phase85", "transfer_probe", "external_sha256")]:
        for name, digest in read_json(file + ".json")[key].items():
            folder = ROOT / "datasets/raw" / phase
            path = (folder / name).resolve()
            if not path.is_relative_to(folder.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError("Data eksternal berubah")
            rows.append((path, int(path.parent.name != "real")))
            groups.append(path.parent.name)
    return rows, groups


def run():
    data = (DATA / "pairs.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != MANIFEST:
        raise ValueError("Manifest berubah")
    sets = partition(json.loads(data))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model, _ = load_backbone("efficientnet_b0", device)
    modes = ["original", "jpeg", "resize"]
    x, y = features(model, rows_for(sets["train"]), modes, device)
    scale = StandardScaler().fit(x)
    head = LogisticRegression(alpha=10, class_weight="balanced", max_iter=1000).fit(scale.transform(x), y)
    if head.n_iter_.max() >= 1000:
        raise ValueError("Belum konvergen")

    def margins(rows, variants):
        features_x, labels = features(model, rows, variants, device)
        return head.decision_function(scale.transform(features_x)), labels

    z, labels = margins(rows_for(sets["validation"]), modes)
    temp = fit(z, labels)
    result = dict(manifest=MANIFEST, backbone=WEIGHTS["efficientnet_b0"][1], device=device,
                  temperature=temp, validation=report(z, labels, np.repeat([r[1] for r in sets["validation"]], 3), temp))
    print("validation", result["validation"]["correct_total"], flush=True)
    groups = [r[1] for r in sets["test"]]
    z, labels = margins(rows_for(sets["test"]), modes)
    for i, mode in enumerate(modes):
        result[mode] = report(z[i::3], labels[i::3], groups, temp)
    rows, groups = legacy()
    result["legacy"] = report(*margins(rows, ["original"]), groups, temp)
    for key in modes + ["legacy"]:
        print(key, result[key]["correct_total"], flush=True)
    out = ROOT / "models/phase96_research"
    out.mkdir(exist_ok=True)
    target = out / "texture.npz"
    params = dict(mean=scale.mean_, scale=scale.scale_, coef=head.coef_, intercept=head.intercept_, temperature=temp)
    if target.exists():
        with np.load(target, allow_pickle=False) as saved:
            if not all(np.allclose(saved[k], v) for k, v in params.items()):
                raise ValueError("Parameter lokal berbeda")
    else:
        with target.open("xb") as f:
            np.savez(f, **params)
    (ROOT / "docs/texture_results.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    run()
