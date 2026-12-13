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


COMBINED = ROOT / "models/phase914_research/c301b8a9f98f89b2fadbbc8231ee415348e15f1357d658cef6f2770fabc6385a/combined.npz"
COMBINED_HASH = "90cd6aa3a784ca2cc9f4ecd58d2067b86c6d32e8ca09f911b281d9005c9d9316"
CONVNEXT = BACKBONE.parent / "convnext_tiny-983f1562.pth"
CONVNEXT_HASH = "983f1562536e84ff750a1576fb08e54de751dbf2e17c0d8a4a13704341fdcd3d"


class CombinedDetector:
    def __init__(self):
        self.lock = Lock()
        self.models = None

    def load(self):
        import numpy as np
        import torch
        from torchvision.models import efficientnet_b0, convnext_tiny

        with np.load(verified(COMBINED, COMBINED_HASH), allow_pickle=False) as saved:
            self.params = dict(saved)
        self.device = "cuda" if os.getenv("AI_DETECTOR_DEVICE") != "cpu" and torch.cuda.is_available() else "cpu"
        models = []
        for factory, path, digest in [(efficientnet_b0, BACKBONE, BACKBONE_HASH),
                                      (convnext_tiny, CONVNEXT, CONVNEXT_HASH)]:
            state = torch.load(verified(path, digest), map_location="cpu", weights_only=True)
            with torch.device("meta"):
                model = factory(weights=None)
            model.load_state_dict(state, strict=True, assign=True)
            model.classifier[-1] = torch.nn.Identity()
            models.append(model.requires_grad_(False).eval().to(self.device))
        self.models = models

    def predict(self, data):
        import numpy as np
        from PIL import Image, ImageOps
        from ml.combined import views, vectors

        with self.lock:
            if self.models is None:
                self.load()
            with Image.open(BytesIO(data)) as image:
                inputs = views(ImageOps.exif_transpose(image).convert("RGB"))
            x = np.column_stack(vectors(inputs, self.models, self.device))
            p = self.params
            margin = (((x - p["mean"]) / p["scale"]) @ p["coef"].T + p["intercept"]).item()
            if not np.isfinite(margin):
                raise ValueError("Margin tidak valid")
            return {"model": "combined914", "label": "AI_GENERATED" if margin > 0 else "REAL"}


combined = CombinedDetector()
