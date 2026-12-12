"""Kandidat khusus riset nonkomersial. Dipanggil hanya bila dipilih."""
import hashlib
from io import BytesIO
import os
from threading import Lock

from .detector import ROOT

HEAD = ROOT / "models/phase96_research/texture.npz"
HEAD_HASH = "8513e4cfde8c3f9179665783bff732afc6e3284430f2b209faedfb6ff2ef68d4"
BACKBONE = ROOT / ".cache/torch/hub/checkpoints/efficientnet_b0_rwightman-7f5810bc.pth"
BACKBONE_HASH = "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934"


def verified(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Bobot riset tidak cocok")
    return BytesIO(data)


class TextureDetector:
    def __init__(self):
        self.lock = Lock()
        self.model = None

    def load(self):
        import numpy as np
        import torch
        from torchvision.models import efficientnet_b0

        with np.load(verified(HEAD, HEAD_HASH), allow_pickle=False) as saved:
            self.params = dict(saved)
        state = torch.load(verified(BACKBONE, BACKBONE_HASH), map_location="cpu", weights_only=True)
        net = efficientnet_b0(weights=None)
        net.load_state_dict(state, strict=True)
        self.device = "cuda" if os.getenv("AI_DETECTOR_DEVICE") != "cpu" and torch.cuda.is_available() else "cpu"
        self.model = net.requires_grad_(False).eval().to(self.device)

    def predict(self, data):
        import numpy as np
        from ml.texture import features

        with self.lock:
            if self.model is None:
                self.load()
            x, _ = features(self.model, [(BytesIO(data), 0)], ["original"], self.device)
            p = self.params
            x -= p["mean"]
            x /= p["scale"]
            margin = ((x @ p["coef"].T + p["intercept"]) / p["temperature"]).item()
            if not np.isfinite(margin):
                raise ValueError("Skor tidak valid")
            return {"model": "texture96", "label": "AI_GENERATED" if margin > 0 else "REAL"}


texture = TextureDetector()
