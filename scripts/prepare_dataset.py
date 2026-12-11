"""Inspect CIFAKE, create a deterministic deduplicated dataset manifest, and report EDA."""
import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"REAL": 0, "FAKE": 1}
FORMATS = {"JPEG", "PNG", "WEBP"}
FIELDS = ["path", "source_split", "split", "label", "class_name", "width", "height", "format", "pixel_sha256"]


def inspect_image(path):
    with Image.open(path) as image:
        if image.format not in FORMATS or getattr(image, "n_frames", 1) != 1:
            raise ValueError("unsupported format or animation")
        fmt = image.format
        if image.width * image.height > 20_000_000 or max(image.size) > 8192:
            raise ValueError("image too large")
        image.verify()
    with Image.open(path) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        width, height = rgb.size
        digest = hashlib.sha256(f"{width}x{height}:".encode() + rgb.tobytes()).hexdigest()
    return {"width": width, "height": height, "format": fmt, "pixel_sha256": digest}


def preprocess_image(path, size=32):
    """Return HWC float32 RGB in [0, 1]; no augmentation or model-specific normalization."""
    import numpy as np
    with Image.open(path) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        rgb = rgb.resize((size, size), Image.Resampling.BILINEAR)
        return np.asarray(rgb, dtype=np.float32) / np.float32(255.0)


def scan(root):
    rows, rejected = [], []
    counts = {}
    for split in ("train", "test"):
        for name, label in LABELS.items():
            folder = root / split / name
            if not folder.is_dir():
                raise ValueError(f"Missing dataset folder: {folder}")
            files = sorted(p for p in folder.rglob("*") if p.is_file())
            counts[f"{split}/{name}"] = len(files)
            for path in files:
                relative = path.relative_to(root).as_posix()
                try:
                    if path.is_symlink() or not path.resolve().is_relative_to(root):
                        raise ValueError("unsafe path")
                    meta = inspect_image(path)
                    rows.append(dict(path=relative, source_split=split, label=label,
                                     class_name="REAL" if label == 0 else "AI_GENERATED", **meta))
                except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
                    rejected.append({"path": relative, "reason": f"invalid_image: {type(exc).__name__}: {exc}"})
            print(f"Scanned {split}/{name}: {len(files):,} files", flush=True)
    return rows, rejected, counts


def split_rows(rows, seed=42):
    groups = defaultdict(list)
    for row in rows:
        groups[row["pixel_sha256"]].append(row)
    kept, rejected = [], []
    for digest in sorted(groups):
        group = groups[digest]
        if len({r["label"] for r in group}) > 1:
            rejected.extend({"path": r["path"], "reason": "conflicting_labels"} for r in group)
            continue
        ordered = sorted(group, key=lambda r: (r["source_split"] != "test", r["path"]))
        kept.append(dict(ordered[0]))
        rejected.extend({"path": r["path"], "reason": "duplicate_pixels"} for r in ordered[1:])
    final = []
    for label in (0, 1):
        test = [r for r in kept if r["source_split"] == "test" and r["label"] == label]
        train = sorted((r for r in kept if r["source_split"] == "train" and r["label"] == label), key=lambda r: r["path"])
        if len(train) < 2 or not test:
            raise ValueError(f"Insufficient unique samples for label {label}")
        random.Random(seed + label).shuffle(train)
        n_val = max(1, min(len(train)-1, round(len(train) * 0.2)))
        final.extend(dict(r, split="validation") for r in train[:n_val])
        final.extend(dict(r, split="train") for r in train[n_val:])
        final.extend(dict(r, split="test") for r in test)
    final.sort(key=lambda r: (r["split"], r["path"]))
    validate_manifest(final)
    return final, rejected


def validate_manifest(rows):
    seen, paths = set(), set()
    counts = Counter()
    for row in rows:
        if row["pixel_sha256"] in seen or row["path"] in paths:
            raise ValueError("Duplicate image in manifest")
        seen.add(row["pixel_sha256"])
        paths.add(row["path"])
        if row["split"] not in ("train", "validation", "test") or row["label"] not in (0, 1):
            raise ValueError("Invalid split or label")
        if (row["source_split"] == "test") != (row["split"] == "test"):
            raise ValueError("Original test split was not preserved")
        counts[row["split"], row["label"]] += 1
    if any(not counts[s, label] for s in ("train", "validation", "test") for label in (0, 1)):
        raise ValueError("Missing class in split")
    return counts


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def prepare(root, output, seed=42, expected_count=None):
    root, output = root.resolve(), output.resolve()
    if output.is_relative_to(root) or root.is_relative_to(output):
        raise ValueError("Input and output must be separate, non-nested directories")
    rows, invalid, raw_counts = scan(root)
    scanned = sum(raw_counts.values())
    if expected_count is not None and scanned != expected_count:
        raise ValueError(f"Expected {expected_count} files, found {scanned}")
    final, duplicates = split_rows(rows, seed)
    rejected = invalid + duplicates
    if len(final) + len(rejected) != scanned:
        raise ValueError("Accounting mismatch")
    counts = validate_manifest(final)
    summary = {
        "seed": seed, "raw_counts": raw_counts, "scanned": scanned,
        "valid_before_dedup": len(rows), "retained": len(final), "rejected": len(rejected),
        "rejection_reasons": dict(Counter(r["reason"].split(":")[0] for r in rejected)),
        "raw_valid_formats": dict(Counter(r["format"] for r in rows)),
        "raw_valid_resolutions": dict(Counter(f'{r["width"]}x{r["height"]}' for r in rows)),
        "splits": {s: {"REAL": counts[s, 0], "AI_GENERATED": counts[s, 1]} for s in ("train", "validation", "test")},
        "labels": {"REAL": 0, "AI_GENERATED": 1},
        "preprocessing": {"size": 32, "color": "RGB", "layout": "HWC", "dtype": "float32", "range": [0, 1]},
        "duplicate_method": "exact decoded RGB pixels after EXIF orientation; not perceptual similarity",
    }
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "manifest.csv", final, FIELDS)
    write_csv(output / "rejected.csv", rejected, ["path", "reason"])
    for s in ("train", "validation", "test"):
        write_csv(output / f"{s}.csv", (r for r in final if r["split"] == s), FIELDS)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    splits = list(summary["splits"])
    x = list(range(len(splits)))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for offset, name in ((-0.2, "REAL"), (0.2, "AI_GENERATED")):
        bars = ax.bar([i + offset for i in x], [summary["splits"][s][name] for s in splits], width=0.4, label=name)
        ax.bar_label(bars, fmt="%d", fontsize=8)
    ax.set_xticks(x, splits)
    ax.set_ylabel("Images")
    ax.set_title("CIFAKE — retained samples by split")
    ax.legend()
    ax.margins(y=0.15)
    fig.tight_layout()
    fig.savefig(output / "class_distribution.png", dpi=150)
    plt.close(fig)
    (output / "dataset_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "datasets/raw/cifake")
    parser.add_argument("--output", type=Path, default=ROOT / "datasets/processed/cifake")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--expected-count", type=int, default=120000)
    args = parser.parse_args()
    summary = prepare(args.input, args.output, args.seed, args.expected_count)
    print(json.dumps(summary, indent=2))
    print("Dataset preparation: PASS")


if __name__ == "__main__":
    main()
