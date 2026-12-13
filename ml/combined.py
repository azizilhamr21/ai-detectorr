"""Transformasi identik untuk pelatihan dan inferensi pembanding foto."""
import numpy as np
from PIL import Image, ImageOps
import torch


def views(image):
    full = ImageOps.fit(image, (224, 224), Image.Resampling.BILINEAR)
    crop = ImageOps.fit(image, (448, 448), Image.Resampling.BILINEAR).crop((112,112,336,336))
    return np.stack([np.asarray(full), np.asarray(crop)])


@torch.inference_mode()
def vectors(images, models, device):
    x = torch.from_numpy(images).to(device).permute(0, 3, 1, 2).float() / 255
    x = (x - x.new_tensor([.485, .456, .406])[:, None, None]) / x.new_tensor([.229, .224, .225])[:, None, None]
    semantic = models[1](x[::2]).cpu().numpy()
    layers = []
    for i, layer in enumerate(models[0].features):
        x = layer(x)
        if i:
            layers.extend([x.mean((2, 3)), x.std((2, 3))])
        if i == 5:
            break
    texture = torch.cat(layers, 1).reshape(len(semantic), -1).cpu().numpy()
    if not np.isfinite(texture).all() or not np.isfinite(semantic).all():
        raise ValueError('Fitur tidak valid')
    return texture, semantic
