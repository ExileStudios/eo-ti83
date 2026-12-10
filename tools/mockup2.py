"""Second round of mock-ups: EO isometric at 1/4 scale, 4-grey, tone-mapping variants, sprites converted apart."""
import os

import numpy as np
from PIL import Image

import convert as cv
import egf
import render_iso

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mockup")
SPAWN = (6, 6)


def player_rgba(frame=0):
    walk = egf.egf(8).get(2)
    x0 = 208 + 26 * frame
    body = walk.crop((x0, 0, x0 + 26, 61))
    hair = egf.egf(9).get(2)
    im = Image.new("RGBA", (30, 64), (0, 0, 0, 0))
    im.alpha_composite(body, (2, 3))
    im.alpha_composite(hair, (1, 0))
    return im


def sprite_levels(rgba, lo, hi, gamma, outline_level=3):
    rgb, al = cv.reduce_rgba(rgba)
    mask = al >= 0.45
    dark = cv.tone(cv.luminance(rgb * 255), lo, hi, gamma)
    q = cv.quantize(dark, 4, dither=False)
    ol = cv.outline(mask)
    full = mask | ol
    q = np.where(ol, outline_level, q)
    return q, full


def scene(mapid, spawn, variant):
    m, img, (ox, oy) = render_iso.render(mapid, bg=(0, 0, 0, 255))
    _, objs, _ = render_iso.render(mapid, ground=False, bg=(0, 0, 0, 0))
    # 1/4 scale background
    rgb, _ = cv.reduce_rgba(img)
    _, oal = cv.reduce_rgba(objs)
    lum = cv.luminance(rgb * 255)
    lo, hi, gamma, edges, eq = variant
    if eq:
        flat = np.sort(lum.ravel())
        flat = flat[flat > 0.02]
        lum = np.interp(lum, flat, np.linspace(0, 1, len(flat)))
    dark = cv.tone(lum, lo, hi, gamma)
    q = cv.quantize(dark, 4, dither=True)
    if edges:
        om = oal >= 0.5
        q = np.where(cv.outline(om) & (np.arange(q.shape[0])[:, None] >= 0), np.maximum(q, 2), q)
    # sprite
    px, py = spawn
    sx, sy = 32 * px - 32 * py + ox, 16 * px + 16 * py + oy
    cx, cy = (sx + 32) // 4, (sy + 16) // 4
    sq, smask = sprite_levels(player_rgba(0), 0.15, 0.85, 0.8)
    top = cy + 6 - sq.shape[0]
    left = cx - sq.shape[1] // 2
    region = q[top:top + sq.shape[0], left:left + sq.shape[1]]
    region[smask] = sq[smask]
    win = q[cy - 36:cy + 28, cx - 48:cx + 48]
    return win


def main():
    variants = {
        "a_lin": (0.05, 0.75, 1.0, False, False),
        "b_bright": (0.05, 0.6, 0.7, False, False),
        "c_bright_edges": (0.05, 0.6, 0.7, True, False),
        "d_equal": (0.0, 1.0, 1.0, False, True),
        "e_equal_edges": (0.0, 1.0, 1.0, True, True),
        "f_equal_soft": (0.0, 1.0, 0.75, True, True),
    }
    tiles = []
    for name, v in variants.items():
        for mapid, spawn in ((192, SPAWN), (190, (18, 27))):
            q = scene(mapid, spawn, v)
            im = cv.lcd_rgb(q)
            im.save(os.path.join(OUT, "v2_%d_%s.png" % (mapid, name)))
            tiles.append((name, im))
    sheet = Image.new("RGB", (2 * (96 * 4 + 8), len(variants) * (64 * 4 + 8)), (255, 255, 255))
    for i, (n, im) in enumerate(tiles):
        sheet.paste(im.resize((96 * 4, 64 * 4), Image.NEAREST), ((i % 2) * (96 * 4 + 8), (i // 2) * (64 * 4 + 8)))
    sheet.save(os.path.join(OUT, "sheet_v2.png"))


if __name__ == "__main__":
    main()
