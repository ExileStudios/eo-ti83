"""Build the TI-83 Plus data for the EO demake from the real EO maps and graphics.

Writes ../asm/data.inc (spasm include) and preview PNGs in ../mockup/.

Projection: EO isometric at 1/4 scale. Tile (x, y) centre in a map's background crop:
    (ORX + 8 + 8(x - y), ORY + 4 + 4(x + y))
Screen: the player's tile centre sits at screen (PX, PY), so the camera (crop pixel at screen 0,0) is
    camx = CX0 + 8(x - y), camy = CY0 + 4(x + y)
The background is cut into 8x8 cells (two bit planes: A = weight 2, B = weight 1), deduplicated, and stored as a
row-major map of 16-bit cell pointers. Cell = 8 bytes of plane A rows then 8 bytes of plane B rows.
"""
import os

import numpy as np
from PIL import Image, ImageOps

import background
import convert as cv
import egf
import enf

HERE = os.path.dirname(os.path.abspath(__file__))
ASM = os.path.join(HERE, "..", "asm")
MOCK = os.path.join(HERE, "..", "mockup")

PX, PY = 48, 38       # screen position of the player's tile centre
FEET = 2              # sprite bottom row sits this many pixels below the tile centre
STYLE = "flat"

# Tile specs a player cannot stand on (eoserv Map_Tile::Walkable)
BLOCKING = {0, 1, 2, 3, 4, 5, 6, 7, 9, 16, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28}

# Directions as in EO: 0 down (y+1), 1 left (x-1), 2 up (y-1), 3 right (x+1)
MAPS = [
    dict(id=192, label="map_room", region=(0, 0, 12, 12), style="textured",
         warps=[((12, y), 1, (16, 28), 3) for y in (5, 6, 7, 8)],
         npcs=[dict(set="mommy", at=(7, 9), box=(5, 8, 9, 11))]),
    dict(id=190, label="map_town", region=(13, 21, 25, 31), style="flat",
         warps=[((14, 28), 0, (10, 6), 1)],
         npcs=[dict(set="piglet", at=(22, 27), box=(20, 26, 25, 31)),
               dict(set="piglet", at=(24, 29), box=(20, 26, 25, 31))]),
]


def tile_center(o, x, y):
    return o[0] + 8 + 8 * (x - y), o[1] + 4 + 4 * (x + y)


def walk_grid(m, spec):
    x0, y0, x1, y1 = spec["region"]
    w, h = x1 - x0 + 1, y1 - y0 + 1
    g = np.zeros((h, w), dtype=np.uint8)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y - y0, x - x0] = 0 if m.specs.get((x, y)) in BLOCKING else 1
    for i, ((x, y), _, _, _) in enumerate(spec["warps"]):
        g[y - y0, x - x0] = 2 + i
    return g


def to_cells(q):
    H, W = q.shape
    a = (q >> 1) & 1
    b = q & 1
    keys = []
    for cy in range(H // 8):
        row = []
        for cx in range(W // 8):
            ca = a[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
            cb = b[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8]
            row.append(bytes(np.packbits(ca, axis=1).ravel()) + bytes(np.packbits(cb, axis=1).ravel()))
        keys.append(row)
    return keys


def build_map(spec):
    m, q, o = background.build(spec["id"], style=spec.get("style", STYLE))
    grid = walk_grid(m, spec)
    x0, y0, x1, y1 = spec["region"]
    cs = [tile_center(o, x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1) if grid[y - y0, x - x0]]
    camx_min, camx_max = min(c[0] for c in cs) - PX, max(c[0] for c in cs) - PX
    camy_min, camy_max = min(c[1] for c in cs) - PY, max(c[1] for c in cs) - PY
    X0 = camx_min - 8   # rest positions land on byte boundaries (shift 0)
    Y0 = camy_min - 4
    Wpx = ((camx_max - X0) + 96 + 8 + 7) // 8 * 8
    Hpx = ((camy_max - Y0) + 64 + 4 + 7) // 8 * 8
    canvas = np.zeros((Hpx, Wpx), dtype=np.uint8)
    sy0, sx0 = max(0, Y0), max(0, X0)
    sy1, sx1 = min(q.shape[0], Y0 + Hpx), min(q.shape[1], X0 + Wpx)
    canvas[sy0 - Y0:sy1 - Y0, sx0 - X0:sx1 - X0] = q[sy0:sy1, sx0:sx1]
    orx, ory = o[0] - X0, o[1] - Y0
    return dict(spec=spec, m=m, q=canvas, cx0=orx + 8 - PX, cy0=ory + 4 - PY, grid=grid)


# ---------------------------------------------------------------- sprites

def body_frames():
    """Male player, skin 0, hair style 1 colour 0. Returns {(base_dir, frame): (rgba, (ax, ay))}, base_dir 0 down,
    1 left; frame 0 stand, 1..4 walk."""
    walk = egf.egf(8).get(2)
    stand = egf.egf(8).get(1)
    hair = {0: egf.egf(9).get(2), 1: egf.egf(9).get(4)}
    hoff = {0: (-3, -8), 1: (-2, -8)}
    out = {}
    for d in (0, 1):
        for f in range(5):
            if f == 0:
                body = stand.crop((36 + 18 * d, 0, 54 + 18 * d, 58))
                bw = 18
            else:
                x0 = 208 + 104 * d + 26 * (f - 1)
                body = walk.crop((x0, 0, x0 + 26, 61))
                bw = 26
            im = Image.new("RGBA", (40, 72), (0, 0, 0, 0))
            bx, by = 7 + (26 - bw) // 2, 10
            im.alpha_composite(body, (bx, by))
            hx, hy = hoff[d]
            if f == 0:
                hx -= 4 if d == 0 else 3
            im.alpha_composite(hair[d], (bx + hx + (4 if f == 0 else 0), by + hy))
            bb = body.getbbox()
            out[(d, f)] = (im, (bx + (bb[0] + bb[2]) / 2.0, by + bb[3] - 1))
    return out


def npc_frames(graphic):
    g = egf.egf(21)
    base = (graphic - 1) * 40
    pick = {(0, 0): 1, (1, 0): 3, (0, 1): 5, (0, 2): 6, (0, 3): 7, (0, 4): 8, (1, 1): 9, (1, 2): 10, (1, 3): 11,
            (1, 4): 12}
    boxes = [g.get(base + n).getbbox() for n in pick.values()]
    bottom = max(b[3] for b in boxes)
    out = {}
    for k, n in pick.items():
        im = g.get(base + n)
        out[k] = (im, (im.width / 2.0, bottom - 1))
    return out


def sprite_levels(rgba, anchor, lo, hi, height):
    """16 x height box; anchor (feet) at box column 8, bottom row height-1."""
    ax, ay = anchor
    W4, H4 = 16 * 4, height * 4
    canvas = Image.new("RGBA", (W4, H4), (0, 0, 0, 0))
    canvas.alpha_composite(rgba, (int(round(32 - ax)), int(round(H4 - 2 - ay))))
    rgb, al = cv.reduce_rgba(canvas)
    mask = al >= 0.42
    dark = np.clip((hi - cv.luminance(rgb * 255)) / (hi - lo), 0, 1) * 3
    q = np.clip(np.floor(dark + 0.5), 0, 3).astype(np.uint8)
    ol = cv.outline(mask)
    q = np.where(ol, 3, q)
    return q, mask | ol


def sprite_bytes(q, solid):
    """Rows of [m0 m1 a0 a1 b0 b1]; mask bit 1 = transparent."""
    out = []
    for r in range(q.shape[0]):
        m = np.packbits(~solid[r]).tolist()
        a = np.packbits(((q[r] >> 1) & 1) & solid[r]).tolist()
        b = np.packbits((q[r] & 1) & solid[r]).tolist()
        out += m + a + b
    return out


SETS = {
    "player": dict(src="player", lo=0.10, hi=0.55, height=17),
    "mommy": dict(src=53, lo=0.04, hi=0.45, height=17),
    "piglet": dict(src=154, lo=0.10, hi=0.70, height=12),
}


def build_sprites():
    sets = {}
    for name, s in SETS.items():
        frames = body_frames() if s["src"] == "player" else npc_frames(s["src"])
        data = []
        previews = []
        for d in (0, 1):
            for f in range(5):
                im, anc = frames[(d, f)]
                q, solid = sprite_levels(im, anc, s["lo"], s["hi"], s["height"])
                data.append(sprite_bytes(q, solid))
                previews.append((q, solid))
        sets[name] = dict(height=s["height"], frames=data, previews=previews)
    return sets


# ---------------------------------------------------------------- title

def build_title():
    """EO's own menu art (gfx001 #30, logo top-left) as a 96x64 4-grey screen, RLE packed."""
    bg = egf.egf(1).get(30, transparent=False).convert("RGB")
    crop = bg.crop((4, 4, 4 + 384, 4 + 256))
    small = crop.resize((96, 64), Image.LANCZOS)
    lum = cv.luminance(np.asarray(small, dtype=float))
    lo, hi = np.percentile(lum, 2), np.percentile(lum, 98)
    dark = np.clip((hi - lum) / (hi - lo), 0, 1)
    q = cv.quantize(dark, 4, dither=True)
    # banner strip at the bottom for the caption, drawn by the program's own text
    return q


def rle(data):
    """Pairs (count, value) with count 1..255."""
    out = []
    i = 0
    while i < len(data):
        v = data[i]
        n = 1
        while i + n < len(data) and data[i + n] == v and n < 255:
            n += 1
        out += [n, v]
        i += n
    return out


def planes_of(q):
    a = np.packbits((q >> 1) & 1, axis=1).ravel().tolist()
    b = np.packbits(q & 1, axis=1).ravel().tolist()
    return a, b


# ---------------------------------------------------------------- output

def db_lines(label, data, per=16):
    lines = [label + ":"] if label else []
    for i in range(0, len(data), per):
        lines.append(" .db " + ",".join("$%02X" % v for v in data[i:i + per]))
    return lines


def scene(mp, sets, ents):
    """96x64 levels of what the engine draws: background window + sprites (ents: (set, x, y, dir, frame))."""
    px, py = ents[0][1], ents[0][2]
    camx = mp["cx0"] + 8 * (px - py)
    camy = mp["cy0"] + 4 * (px + py)
    q = mp["q"][camy:camy + 64, camx:camx + 96].copy()
    order = sorted(ents, key=lambda e: PY + 4 * ((e[1] + e[2]) - (px + py)))
    for name, x, y, d, f in order:
        st = sets[name]
        base = 0 if d in (0, 3) else 1
        sq, solid = st["previews"][base * 5 + f]
        if d in (2, 3):
            sq, solid = sq[:, ::-1], solid[:, ::-1]
        sx = PX + 8 * ((x - y) - (px - py))
        sy = PY + 4 * ((x + y) - (px + py))
        h = st["height"]
        left, top = sx - 8, sy + FEET - h + 1
        for r in range(h):
            for c in range(16):
                yy, xx = top + r, left + c
                if 0 <= yy < 64 and 0 <= xx < 96 and solid[r, c]:
                    q[yy, xx] = sq[r, c]
    return q


def main():
    maps = [build_map(s) for s in MAPS]
    sets = build_sprites()

    L = ["; generated by tools/build_data.py - EO maps 192 and 190, EO gfx 003-009, 021", ""]
    L.append("PX = %d" % PX)
    L.append("PY = %d" % PY)
    L.append("FEET = %d" % FEET)
    sizes = {}
    L.append("map_table:")
    for mp in maps:
        L.append(" .dw %s" % mp["spec"]["label"])
    blank = bytes(16)
    for i, mp in enumerate(maps):
        s = mp["spec"]
        lab = s["label"]
        keys = to_cells(mp["q"])
        order = [blank]
        index = {blank: 0}
        for row in keys:
            for k in row:
                if k not in index:
                    index[k] = len(order)
                    order.append(k)
        assert len(order) <= 512, (lab, len(order))
        H, W = len(keys), len(keys[0])
        BW = (W + 7) // 8
        lo = [index[k] & 255 for row in keys for k in row]
        hib = []
        for row in keys:
            bits = [index[k] >> 8 for k in row] + [0] * (BW * 8 - W)
            for b0 in range(0, BW * 8, 8):
                hib.append(sum(bits[b0 + j] << j for j in range(8)))
        x0, y0, x1, y1 = s["region"]
        L.append("%s:" % lab)
        L.append(" .dw %s_lo, %s_hi" % (lab, lab))
        L.append(" .db %d,%d,%d" % (BW, W, H))
        L.append(" .dw %s_cells" % lab)
        L.append(" .dw %d,%d" % (mp["cx0"], mp["cy0"]))
        L.append(" .db %d,%d,%d,%d" % (x0, y0, x1 - x0 + 1, y1 - y0 + 1))
        L.append(" .dw %s_grid, %s_warps, %s_npcs" % (lab, lab, lab))
        L += db_lines("%s_grid" % lab, mp["grid"].ravel().tolist(), mp["grid"].shape[1])
        L.append("%s_warps:" % lab)
        for (wx, wy), tm, (tx, ty), td in s["warps"]:
            L.append(" .db %d,%d,%d,%d" % (tm, tx, ty, td))
        L.append("%s_npcs:" % lab)
        L.append(" .db %d" % len(s["npcs"]))
        for n in s["npcs"]:
            bx0, by0, bx1, by1 = n["box"]
            L.append(" .dw spr_%s" % n["set"])
            L.append(" .db %d,%d,%d,%d,%d,%d" % (n["at"][0], n["at"][1], bx0, by0, bx1, by1))
        L += db_lines("%s_lo" % lab, lo, W)
        L += db_lines("%s_hi" % lab, hib, BW)
        L.append("%s_pad = ($ & 15)" % lab)
        L.append(" .fill (16 - %s_pad) & 15, 0" % lab)
        L.append("%s_cells:" % lab)
        for k in order:
            L.append(" .db " + ",".join("$%02X" % v for v in k))
        sizes[lab] = (23 + mp["grid"].size + 4 * len(s["warps"]) + 1 + 8 * len(s["npcs"]) + len(lo) + len(hib)
                      + 16 * len(order) + 15)
        print(s["id"], "crop", mp["q"].shape, "cells %dx%d" % (W, H), "unique", len(order), "cx0/cy0",
              mp["cx0"], mp["cy0"])
    for name, st in sets.items():
        L.append("spr_%s:" % name)
        L.append(" .db %d" % st["height"])
        for fi, fr in enumerate(st["frames"]):
            L += db_lines(None, fr, 18)
        sizes["spr_" + name] = 1 + sum(len(f) for f in st["frames"])
    with open(os.path.join(ASM, "data.inc"), "w") as f:
        f.write("\n".join(L) + "\n")
    rev = [int("{:08b}".format(v)[::-1], 2) for v in range(256)]
    with open(os.path.join(ASM, "rev.inc"), "w") as f:
        f.write("\n".join(db_lines(None, rev)) + "\n")
    sizes["rev"] = 256
    print("sizes", sizes, "total", sum(sizes.values()))

    # previews: crops, sprite sheet, and the final mock-ups (the engine's own composition)
    for mp in maps:
        cv.lcd_rgb(mp["q"]).save(os.path.join(MOCK, "crop_%d.png" % mp["spec"]["id"]))
    shots = [("mockup_room", maps[0], [("player", 6, 6, 0, 0), ("mommy", 7, 9, 3, 2)]),
             ("mockup_town", maps[1], [("player", 17, 26, 2, 1), ("piglet", 20, 27, 0, 0), ("piglet", 22, 28, 1, 3)])]
    for name, mp, ents in shots:
        im = cv.lcd_rgb(scene(mp, sets, ents))
        im.save(os.path.join(MOCK, name + "_96x64.png"))
        im.resize((96 * 6, 64 * 6), Image.NEAREST).save(os.path.join(MOCK, name + "_x6.png"))
    sheet = np.zeros((20 * 3, 16 * 10 + 9 * 2), dtype=np.uint8)
    solidm = np.zeros_like(sheet, dtype=bool)
    for si, (name, st) in enumerate(sets.items()):
        for fi, (q, solid) in enumerate(st["previews"]):
            h = q.shape[0]
            sheet[si * 20:si * 20 + h, fi * 18:fi * 18 + 16] = q
            solidm[si * 20:si * 20 + h, fi * 18:fi * 18 + 16] = solid
    rgb = np.asarray(cv.lcd_rgb(sheet)).copy()
    rgb[~solidm] = (255, 0, 255)
    Image.fromarray(rgb).resize((sheet.shape[1] * 6, sheet.shape[0] * 6), Image.NEAREST).save(
        os.path.join(MOCK, "sprites_x6.png"))



    return maps, sets


if __name__ == "__main__":
    main()
