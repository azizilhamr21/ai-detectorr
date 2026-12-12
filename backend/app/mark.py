"""Petunjuk visual eksperimental. Bukan pembaca SynthID."""
from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def detail(image):
    return np.asarray(image, dtype=np.float32) - np.asarray(image.filter(ImageFilter.GaussianBlur(3)))


def star_edges():
    y, x = np.abs(np.indices((64, 64)) - 31.5)
    distance = np.hypot(31 - x, 31 - y)
    mask = (x < 24) & (y < 24) & (distance >= 31)
    edges = detail(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(0.7)))
    return edges / np.linalg.norm(edges)


STAR = star_edges()


def similarity(image):
    side = min(image.size)
    if side < 480:
        return 0.0
    factor = side / 1024
    w, h = image.size
    box = (w - round(88*factor), h - round(88*factor), w - round(24*factor), h - round(24*factor))
    patch = image.crop(box).convert("L").resize((64, 64), Image.Resampling.BILINEAR)
    edges = detail(patch)
    norm = np.linalg.norm(edges)
    if norm < 120:
        return 0.0
    return float(np.sum(edges * STAR) / norm)


def visible_mark(data):
    with Image.open(BytesIO(data)) as source:
        if min(source.size) < 480:
            return False
        ImageOps.exif_transpose(source, in_place=True)
        return similarity(source) >= 0.60
