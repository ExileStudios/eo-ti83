"""EO -> TI-83 Plus graphics conversion shared by the mock-ups and the data build.

The view is EO's own isometric projection at 1/4 scale: a 64x32 ground diamond becomes 16x8, one tile step is
(+-8, +4) pixels. Output pixels are 'darkness' levels 0..3 (0 = LCD off/white, 3 = black), shown on the calculator
as two bit planes A (weight 2) and B (weight 1) flickered A, A, B.
"""
import numpy as np
from PIL import Image, ImageOps

import egf
import emf
import render_iso

SCALE = 4
BAYER2 = np.array([[0.0, 0.5], [0.75, 0.25]])
BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=float) / 16.0


def luminance(rgb):
    a = np.asarray(rgb, dtype=float) / 255.0
    return 0.30 * a[..., 0] + 0.55 * a[..., 1] + 0.15 * a[..., 2]


def tone(lum, lo, hi, gamma=1.0):
    t = np.clip((lum - lo) / max(1e-6, hi - lo), 0, 1) ** gamma
    return 1.0 - t  # darkness 0..1


def quantize(dark, levels=4, dither=True, phase=(0, 0)):
    n = levels - 1
    h, w = dark.shape
    if dither:
        t = np.tile(BAYER2, (h // 2 + 2, w // 2 + 2))[phase[1] % 2:phase[1] % 2 + h, phase[0] % 2:phase[0] % 2 + w]
        q = np.floor(dark * n + t)
    else:
        q = np.floor(dark * n + 0.5)
    return np.clip(q, 0, n).astype(np.uint8)


def reduce_rgba(im, factor=SCALE):
    """Alpha-weighted box reduce of an RGBA image (premultiplied average). Returns (rgb float, alpha float)."""
    a = np.asarray(im, dtype=float) / 255.0
    h, w = a.shape[:2]
    H, W = (h + factor - 1) // factor, (w + factor - 1) // factor
    pad = np.zeros((H * factor, W * factor, 4))
    pad[:h, :w] = a
    al = pad[..., 3:4]
    pm = pad[..., :3] * al
    pm = pm.reshape(H, factor, W, factor, 3).mean(axis=(1, 3))
    al = al.reshape(H, factor, W, factor, 1).mean(axis=(1, 3))
    rgb = np.where(al > 1e-6, pm / np.maximum(al, 1e-6), 0)
    return rgb, al[..., 0]


def outline(mask):
    """Pixels just outside a mask (4-neighbourhood)."""
    m = mask
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]
    o[:-1, :] |= m[1:, :]
    o[:, 1:] |= m[:, :-1]
    o[:, :-1] |= m[:, 1:]
    return o & ~m


def lcd_rgb(q, levels=4):
    on = np.array([28, 32, 28], float)
    off = np.array([176, 188, 166], float)
    f = q[..., None].astype(float) / (levels - 1)
    return Image.fromarray((off * (1 - f) + on * f).astype(np.uint8), "RGB")
