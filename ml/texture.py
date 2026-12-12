"""Representasi tekstur dua skala untuk riset lokal."""
from io import BytesIO

import numpy as np
import torch
from PIL import Image, ImageOps


def variant(image, mode):
    if mode == "resize":
        return image.resize((320, 320), Image.Resampling.LANCZOS)
    if mode == "jpeg":
        buf = BytesIO()
        image.save(buf, format="JPEG", quality=80)
        buf.seek(0)
        with Image.open(buf) as compressed:
            return compressed.convert("RGB")
    if mode != "original":
        raise ValueError(mode)
    return image


@torch.inference_mode()
def features(model, rows, modes, device):
    batches = []
    for i in range(0, len(rows), 6):
        images = []
        for path, _ in rows[i:i+6]:
            with Image.open(path) as source:
                image = ImageOps.exif_transpose(source).convert("RGB")
            for mode in modes:
                view = variant(image, mode)
                for size in (224, 448):
                    square = ImageOps.fit(view, (size, size), Image.Resampling.BILINEAR)
                    crop = ImageOps.fit(square, (224, 224)) if size == 224 else square.crop((112,112,336,336))
                    images.append(np.asarray(crop))
        x = torch.from_numpy(np.stack(images)).to(device).permute(0, 3, 1, 2).float() / 255
        x = (x - x.new_tensor([.485, .456, .406])[:, None, None]) / x.new_tensor([.229, .224, .225])[:, None, None]
        layers = []
        for index, layer in enumerate(model.features):
            x = layer(x)
            if index in (1, 2, 3, 4, 5):
                layers.extend([x.mean((2, 3)), x.std((2, 3))])
            if index == 5:
                break
        batches.append(torch.cat(layers, 1).reshape(len(images)//2, -1).cpu().numpy())
    return np.concatenate(batches), np.repeat([label for _, label in rows], len(modes))
