"""Legibility mock-ups of the EO start room on a 96x64 1-bit / 4-grey TI-83 Plus screen.

Writes true-size 96x64 PNGs plus x6 nearest-neighbour upscales to ../mockup/:
  iso4_*   : EO's own isometric view at 1/4 scale (16x8 tiles)
  iso3_*   : same at 1/3 scale
  top8_*   : top-down 8x8 tiles, ground un-rotated from the real diamond tiles, objects shrunk
Each in 1-bit threshold, 1-bit ordered dither and 4-level grey (what flicker greyscale gives).
"""
import os

import numpy as np
from PIL import Image, ImageOps

import egf
import emf
import render_iso

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mockup")
SPAWN = (6, 6)

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=float) / 16.0


def player_sprite(frame=0, mirror=False):
    """Male, skin 0, walk frame (down-facing column), with hair style 1 colour 0 on top."""
    walk = egf.egf(8).get(2)
    x0 = 208 * 1 + 104 * 0 + 26 * frame
    body = walk.crop((x0, 0, x0 + 26, 61))
    hair = egf.egf(9).get(2)
    im = Image.new("RGBA", (30, 64), (0, 0, 0, 0))
    im.alpha_composite(body, (2, 3))
    im.alpha_composite(hair, (0, -1))
    if mirror:
        im = ImageOps.mirror(im)
    return im


def to_levels(gray, levels, dither):
    """gray: float array 0 (black) .. 1 (white). Returns int array of darkness 0..levels-1."""
    dark = 1.0 - gray
    n = levels - 1
    if dither:
        h, w = dark.shape
        t = np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]
        q = np.floor(dark * n + t)
    else:
        q = np.floor(dark * n + 0.5)
    return np.clip(q, 0, n).astype(int)


def lcd_image(q, levels):
    """Map darkness levels to an LCD-ish palette (pale grey-green background, dark pixels)."""
    on = np.array([30, 34, 30], float)
    off = np.array([170, 182, 160], float)
    f = q[..., None] / (levels - 1)
    rgb = off * (1 - f) + on * f
    return Image.fromarray(rgb.astype(np.uint8), "RGB")


def save(name, q, levels):
    im = lcd_image(q, levels)
    im.save(os.path.join(OUT, name + ".png"))
    im.resize((96 * 6, 64 * 6), Image.NEAREST).save(os.path.join(OUT, name + "_x6.png"))


def prep(gray_img):
    g = np.asarray(ImageOps.autocontrast(gray_img.convert("L"), cutoff=1), dtype=float) / 255.0
    return g


def iso_view(scale):
    mark = {}

    def extra(img, x, y, sx, sy):
        if (x, y) == SPAWN:
            p = player_sprite(0)
            img.alpha_composite(p, (sx + 32 - 15, sy + 22 - 64))
            mark["pos"] = (sx + 32, sy + 16)

    # The canvas is opaque black, so render()'s bbox crop keeps raw positions.
    m, full = render_iso.render(192, extra=extra)
    cx, cy = mark["pos"]
    bg = Image.new("RGBA", full.size, (0, 0, 0, 255))
    bg.alpha_composite(full)
    small = bg.convert("RGB").resize((round(full.width * scale), round(full.height * scale)), Image.LANCZOS)
    cx, cy = round(cx * scale), round(cy * scale)
    crop = small.crop((cx - 48, cy - 40, cx + 48, cy + 24))
    return crop


def topdown_tiles():
    """Top-down 8x8 per map tile: ground un-rotated from its 64x32 diamond, walls as wall-face strips, objects
    shrunk into the tile."""
    m = emf.load("%s/%05d.emf" % (render_iso.MAPS, 192))
    W, H = m.width + 1, m.height + 1
    T = 8
    S = 4  # supersample
    canvas = Image.new("RGB", (W * T, H * T), (0, 0, 0))
    g3, g4, g6 = egf.egf(3), egf.egf(4), egf.egf(6)
    cache = {}

    def ground(gid):
        if gid in cache:
            return cache[gid]
        src = np.asarray(g3.get(gid, transparent=False).convert("RGB").crop((0, 0, 64, 32)), dtype=float)
        out = np.zeros((T, T, 3))
        for j in range(T):
            for i in range(T):
                acc = np.zeros(3)
                for b in range(S):
                    for a in range(S):
                        u = (i + (a + 0.5) / S) / T
                        v = (j + (b + 0.5) / S) / T
                        sx = int(32 + (u - v) * 32)
                        sy = int((u + v) * 16)
                        acc += src[min(sy, 31), min(max(sx, 0), 63)]
                out[j, i] = acc / (S * S)
        im = Image.fromarray(out.astype(np.uint8), "RGB")
        cache[gid] = im
        return im

    for y in range(H):
        for x in range(W):
            gid = m.layers["ground"].get((x, y), m.fill_tile)
            if gid >= 1:
                canvas.paste(ground(gid), (x * T, y * T))
    for (x, y), gid in list(m.layers["downwall"].items()) + list(m.layers["rightwall"].items()):
        im = g6.get(gid)
        face = im.crop((0, im.height - 64, 32, im.height)).convert("RGB").resize((T, T), Image.LANCZOS)
        canvas.paste(face, (x * T, y * T))
    for (x, y), gid in m.layers["object"].items():
        im = g4.get(gid)
        k = min(T / im.width, T / im.height)
        sm = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        tile = canvas.crop((x * T, y * T, x * T + T, y * T + T)).convert("RGBA")
        tile.alpha_composite(sm, ((T - sm.width) // 2, T - sm.height))
        canvas.paste(tile.convert("RGB"), (x * T, y * T))
    p = player_sprite(0)
    p = p.crop(p.getbbox())
    p = p.resize((7, 12), Image.LANCZOS)
    rgba = canvas.convert("RGBA")
    px, py = SPAWN
    rgba.alpha_composite(p, (px * T, py * T + T - 12))
    cx, cy = px * T + 4, py * T + 4
    big = Image.new("RGB", (W * T + 96, H * T + 64), (0, 0, 0))
    big.paste(rgba.convert("RGB"), (48, 32))
    return big.crop((cx + 48 - 48, cy + 32 - 32, cx + 48 + 48, cy + 32 + 32))


def main():
    os.makedirs(OUT, exist_ok=True)
    views = {"iso4": iso_view(0.25), "iso3": iso_view(1 / 3.0), "top8": topdown_tiles()}
    for name, img in views.items():
        g = prep(img)
        save(name + "_1bit", to_levels(g, 2, False), 2)
        save(name + "_dither", to_levels(g, 2, True), 2)
        save(name + "_grey4", to_levels(g, 4, False), 4)
    # contact sheet of all x3 for side-by-side judging
    names = [n for n in sorted(os.listdir(OUT)) if n.endswith(".png") and "_x6" not in n and not n.startswith(("ref_", "sheet"))]
    sheet = Image.new("RGB", (3 * (96 * 3 + 8), 3 * (64 * 3 + 8)), (255, 255, 255))
    for i, n in enumerate(sorted(names)):
        im = Image.open(os.path.join(OUT, n)).resize((96 * 3, 64 * 3), Image.NEAREST)
        sheet.paste(im, ((i % 3) * (96 * 3 + 8), (i // 3) * (64 * 3 + 8)))
    sheet.save(os.path.join(OUT, "sheet_compare.png"))
    print(sorted(names))


if __name__ == "__main__":
    main()
