# Phase 4: CIFAKE CNN baseline

Uses existing Phase 3 manifests without copying images. Labels REAL=0 and AI_GENERATED=1. Training and validation only; test CSV is not opened. No pretrained weights. RGB, EXIF transpose, bilinear 32x32, float32 [0,1], CHW. CNN: 32/64/128 channels, batch norm, ReLU, max pooling, global average pooling, dropout, two logits. AdamW, cross entropy, early stopping on validation loss. FP32.

PowerShell from project root with backend venv active:

```powershell
python -m unittest discover -s tests -p test_phase4.py -v
python scripts/train_model.py --device cuda --epochs 1 --limit-per-class 256 --output models/phase4_smoke
python scripts/train_model.py --device cuda --epochs 10 --batch-size 64 --workers 0
python scripts/train_model.py --device cuda --epochs 10 --batch-size 64 --workers 0 --resume
```

Default output models/cifake_cnn_v1 contains last.pt (optimizer + checkpoint), best.pt (weights and metadata), training_report.json (metrics by epoch). Resume restarts at the next completed epoch; any partial epoch is repeated. Same config/manifest required; epochs may increase, but patience already reached stops training. No concurrent runs in one output folder. A new run requires an empty output folder. Keep artifacts on D, not in Git. Only load trusted local checkpoints (weights_only=True, no model-object pickle). Manifest hashes are checked for duplicate paths/pixels and change on resume, not recomputed from every image; do not modify raw images after Phase 3. CPU tests do not validate CUDA or real dataset accuracy. Windows defaults to workers=0 to reduce RAM/spawn overhead; try workers=2 if stable. If CUDA OOM before a completed epoch, start in a new output directory with batch size 32. Do not silently substitute CPU. Smoke artifacts must not be deployed. Test-set evaluation and cross-generator generalization belong to Phase 5; this low-resolution model is not proof that arbitrary images are AI-generated.
