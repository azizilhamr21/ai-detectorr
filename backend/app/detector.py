"""Local trusted checkpoint inference; no uploaded model files."""
import hashlib
import logging
import os
import threading
from io import BytesIO
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

class Detector:
    def __init__(self, path=None, device=None):
        self.path = Path(path or ROOT / 'models/cifake_cnn_v1/best.pt')
        self.preference = device or os.getenv('AI_DETECTOR_DEVICE', 'auto')
        self.lock = threading.Lock()
        self.model = None
        self.device = None

    def load(self):
        import torch
        from ml.baseline import ARCH, LABELS, LightweightCNN
        if self.preference not in ('auto', 'cpu', 'cuda'):
            raise ValueError('Invalid device setting')
        raw = self.path.read_bytes()
        checkpoint = torch.load(BytesIO(raw), map_location='cpu', weights_only=True)
        if (checkpoint.get('architecture') != ARCH or checkpoint.get('labels') != LABELS
            or checkpoint.get('smoke') is not False or checkpoint.get('input') != {'size':32,'color':'RGB','layout':'CHW','range':[0,1]}):
            raise ValueError('Incompatible checkpoint')
        model = LightweightCNN()
        model.load_state_dict(checkpoint['model_state'], strict=True)
        if not all(torch.isfinite(t).all().item() for t in model.state_dict().values()):
            raise ValueError('Non-finite weights')
        device = 'cuda' if self.preference == 'auto' and torch.cuda.is_available() else ('cpu' if self.preference == 'auto' else self.preference)
        try:
            model.to(device).eval()
        except RuntimeError:
            if self.preference != 'auto' or device != 'cuda':
                raise
            device = 'cpu'; model.to(device).eval()
        self.device = device
        self.digest = hashlib.sha256(raw).hexdigest()
        self.epoch = checkpoint['best_epoch']
        self.model = model

    def predict(self, data):
        import torch
        from ml.baseline import image_tensor, LABELS
        with self.lock:
            if self.model is None:
                self.load()
            x = image_tensor(BytesIO(data)).unsqueeze(0)
            with torch.inference_mode():
                scores = self.model(x.to(self.device)).softmax(1)[0].cpu()
            if not torch.isfinite(scores).all():
                raise ValueError('Non-finite prediction')
            label = int(scores.argmax())
            return {'label': LABELS[label], 'confidence': float(scores[label]), 'scores': {LABELS[i]:float(scores[i]) for i in LABELS}, 'device':self.device, 'model_sha256':self.digest, 'best_epoch':self.epoch, 'warning':'Uncalibrated score; CIFAKE baseline is not proof of image origin.'}

detector = Detector()
