"""Reference render of an EO map in the game's own isometric projection (full colour).

Positions follow the Verity client's map draw loop (client/game/TMainForm.cpp):
  tile (x, y) -> screen (32x - 32y, 16x + 16y); ground 64x32 at that point; object/overlay at (+30 - w/2, +30 - h);
  down wall at (+0, +31 - h); right wall at (+32, +31 - h).
render() returns (map, image, origin) where origin is the canvas position of tile (0, 0)'s ground top-left.
"""
import os
import sys

from PIL import Image

import egf
import emf

MAPS = os.path.join(os.environ.get("EO_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "eo-data")), "maps")
TOP_MARGIN = 440


def load(mapid):
    return emf.load("%s/%05d.emf" % (MAPS, mapid))


def render(mapid, ground=True, walls=True, objects=True, extra=None, bg=(0, 0, 0, 255), skip=None):
    """skip: optional set of (layer, x, y) to leave out."""
    m = load(mapid)
    W, H = m.width + 1, m.height + 1
    ox = 32 * (H - 1) + 40
    oy = TOP_MARGIN
    img = Image.new("RGBA", (32 * (W + H) + 80, 16 * (W + H) + TOP_MARGIN + 40), bg)
    skip = skip or set()

    def at(x, y):
        return 32 * x - 32 * y + ox, 16 * x + 16 * y + oy

    g3, g4, g5, g6 = (egf.egf(n) for n in (3, 4, 5, 6))
    if ground:
        for y in range(H):
            for x in range(W):
                t = m.layers["ground"].get((x, y), m.fill_tile)
                if t >= 1 and g3.get(t):
                    img.alpha_composite(g3.get(t).crop((0, 0, 64, 32)), at(x, y))
    for y in range(-1, H):
        for x in range(W):
            sx, sy = at(x, y)
            if y >= 0:
                if objects:
                    for lay, g in (("overlay", g5), ("object", g4)):
                        t = m.layers[lay].get((x, y), 0)
                        if t >= 1 and g.get(t) and (lay, x, y) not in skip:
                            im = g.get(t)
                            img.alpha_composite(im, (sx + 30 - im.width // 2, sy + 30 - im.height))
                if extra:
                    extra(img, x, y, sx, sy)
                t = m.layers["downwall"].get((x, y), 0)
                if walls and t >= 1 and g6.get(t) and ("downwall", x, y) not in skip:
                    im = g6.get(t)
                    img.alpha_composite(im.crop((0, 0, 32, im.height)), (sx, sy + 31 - im.height))
            t = m.layers["rightwall"].get((x, y + 1), 0)
            if walls and t >= 1 and g6.get(t) and ("rightwall", x, y + 1) not in skip:
                im = g6.get(t)
                img.alpha_composite(im.crop((0, 0, 32, im.height)), (sx, sy + 31 - im.height + 16))
    return m, img, (ox, oy)


if __name__ == "__main__":
    for mid in map(int, sys.argv[1:]):
        m, im, o = render(mid)
        im.convert("RGB").save("../mockup/ref_iso_%d.png" % mid)
        print(mid, im.size, o)
