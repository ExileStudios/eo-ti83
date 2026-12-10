"""Background of one EO map in 4-grey 'darkness' levels at 1/4 scale (EO isometric projection).

Ground tiles are tone-mapped around their own mean (texture kept but softened); walls and objects get full-contrast
tone mapping and a dark outline where they meet the ground, so they read on a 96x64 screen.
"""
import numpy as np
from PIL import Image

import convert as cv
import egf
import render_iso

# darkness = G0 + (GL - lum) * GK  for ground means; see the ground luminance table in the notes
G0, GL, GK = 0.2, 0.41, 7.0
TEXTURE = 0.55
# objects and walls: full range
OL_HI, OL_LO = 0.72, 0.06


def ground_levels(m, origin, size):
    """Darkness (float) of the ground layer on the full canvas at 1/4 scale."""
    W, H = m.width + 1, m.height + 1
    ox, oy = origin
    dark = np.zeros((size[1] // 4 + 1, size[0] // 4 + 1))
    cover = np.zeros_like(dark, dtype=bool)
    g3 = egf.egf(3)
    cache = {}
    for y in range(H):
        for x in range(W):
            gid = m.layers["ground"].get((x, y), m.fill_tile)
            if gid < 1 or g3.get(gid) is None:
                continue
            if gid not in cache:
                im = g3.get(gid).crop((0, 0, 64, 32))
                rgb, al = cv.reduce_rgba(im)
                lum = cv.luminance(rgb * 255)
                mask = al >= 0.5
                mean = lum[mask].mean() if mask.any() else 0
                d_mean = G0 + (GL - mean) * GK
                d = d_mean + TEXTURE * GK * (mean - lum)
                cache[gid] = (np.clip(d, 0, 3), mask)
            d, mask = cache[gid]
            px, py = (32 * x - 32 * y + ox) // 4, (16 * x + 16 * y + oy) // 4
            reg = dark[py:py + 8, px:px + 16]
            creg = cover[py:py + 8, px:px + 16]
            reg[mask] = d[mask]
            creg[mask] = True
    return dark, cover


def mode_filter(q, levels=4):
    """3x3 majority filter on level images: removes isolated pixels so flat areas repeat exactly."""
    h, w = q.shape
    pad = np.pad(q, 1, mode="edge")
    counts = np.zeros((levels, h, w), dtype=np.int16)
    for dy in range(3):
        for dx in range(3):
            win = pad[dy:dy + h, dx:dx + w]
            for v in range(levels):
                counts[v] += (win == v)
    best = counts.argmax(axis=0).astype(np.uint8)
    keep = counts[q, np.arange(h)[:, None], np.arange(w)[None, :]] >= 3
    return np.where(keep, q, best)


def build(mapid, skip=None, style="textured"):
    """Returns (map, levels uint8 HxW at 1/4 scale, origin at 1/4 scale).

    style 'textured': ground keeps a softened texture, objects dithered.
    style 'flat': ground shades snapped to half levels (pure 2x2 patterns), objects posterized and cleaned with a
    majority filter, so the picture repeats in exact 8x8 cells (much smaller on the calculator)."""
    global TEXTURE
    saved = TEXTURE
    if style == "flat":
        TEXTURE = 0.0
    m, objs, origin = render_iso.render(mapid, ground=False, bg=(0, 0, 0, 0), skip=skip)
    dark, cover = ground_levels(m, origin, objs.size)
    TEXTURE = saved
    rgb, al = cv.reduce_rgba(objs)
    h, w = al.shape
    dark, cover = dark[:h, :w], cover[:h, :w]
    lum = cv.luminance(rgb * 255)
    odark = np.clip((OL_HI - lum) / (OL_HI - OL_LO), 0, 1) * 3
    omask = al >= 0.5
    if style == "flat":
        dark = np.round(dark * 2) / 2
        gq = cv.quantize(dark / 3.0, 4, dither=True)
        oq = mode_filter(cv.quantize(odark / 3.0, 4, dither=False))
        q = np.where(omask, oq, gq).astype(np.uint8)
    else:
        total = np.where(omask, odark, dark)
        q = cv.quantize(total / 3.0, 4, dither=True)
    edge = cv.outline(omask) & cover
    q = np.where(edge, np.maximum(q, 3), q)
    q = np.where(cover | omask, q, 0)
    return m, q, (origin[0] // 4, origin[1] // 4)


if __name__ == "__main__":
    import os
    import sys
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mockup")
    for mid in map(int, sys.argv[1:]):
        m, q, o = build(mid)
        im = cv.lcd_rgb(q)
        im.save(os.path.join(out, "bg_%d.png" % mid))
        im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(os.path.join(out, "bg_%d_x3.png" % mid))
        print(mid, q.shape, o)
