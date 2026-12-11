# Phase 3 — CIFAKE dataset preparation

Run from the repository root using the backend virtual environment:

```
python -m unittest discover -s tests -p test_phase3.py -v
python scripts/prepare_dataset.py
```

Dependencies: Pillow, NumPy and Matplotlib. The CLI expects 120,000 input files in `datasets/raw/cifake/{train,test}/{REAL,FAKE}` by default. Raw data remains untouched; all outputs are in `datasets/processed/cifake/` and should be ignored by Git. CSV paths are relative to `datasets/raw/cifake`, not the manifest directory. Labels: REAL=0, AI_GENERATED=1 (source FAKE). Splits are deterministic with seed 42. Identical decoded RGB pixels are deduplicated globally; groups with contradictory labels are excluded completely, same-label duplicates retain a test example if available. The original test split is never reassigned to training/validation. The remaining training data is split approximately 80/20 per class. Test counts may decline after cleaning. Near-duplicates, semantic overlap and mislabeled unique samples are not detected. The 32x32 RGB float32 [0,1] preprocessing helper is called on demand; no image copies are made. Model-specific normalization, augmentation, training and external generalization tests are deferred. CIFAKE is a low-resolution baseline, not a representative real-world detector benchmark. No model predictions are produced by this phase.

Before committing inspect the JSON report, raw counts, exclusions, class distribution and all local tests. Do not commit datasets, venv, or model weights.
