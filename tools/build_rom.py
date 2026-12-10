"""Build the stub boot ROM image used for the emulator capture (no TI-OS inside).

Layout: page $00 = page0.bin, page $0F = boot screen (768 bytes, 1-bit), page $10+ = program (dw size + bytes
after $BB6D, exactly what Asm(/MirageOS put at $9D95), page $1F = loader.bin. Everything else $FF.
Writes ../build/stub83p.rom and ../mockup/bootscreen_x6.png.
"""
import os
import struct
import sys

import numpy as np
from PIL import Image

import convert as cv
import egf
import font35

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "..", "build")
PAGE = 0x4000


def read_8xp(path):
    d = open(path, "rb").read()
    assert d[:8] == b"**TI83F*", "not an 8xp"
    data = d[55:-2]
    # var entry: 0D 00, len, type, name[8], version, flag, len, then data (size word + bytes)
    hlen = struct.unpack_from("<H", data, 0)[0]
    vlen = struct.unpack_from("<H", data, 2)[0]
    name = data[5:13].rstrip(b"\0").decode()
    body = data[2 + hlen + 2:2 + hlen + 2 + vlen]
    size = struct.unpack_from("<H", body, 0)[0]
    prog = body[2:2 + size]
    assert prog[:2] == b"\xBB\x6D", "not an assembly program"
    chk = sum(d[55:-2]) & 0xFFFF
    assert chk == struct.unpack_from("<H", d, len(d) - 2)[0], "bad checksum"
    return name, prog[2:]


def boot_screen(progname, size):
    img = np.zeros((64, 96), dtype=np.uint8)
    # EO logo from the game's own menu art (gfx001 #30, top-left corner)
    bg = egf.egf(1).get(30, transparent=False).convert("RGB")
    logo = bg.crop((16, 34, 292, 132)).resize((84, 30), Image.LANCZOS)
    lum = cv.luminance(np.asarray(logo, dtype=float))
    img[2:32, 6:90] = (lum < 0.52).astype(np.uint8)
    font35.centered(img, "TI-83 PLUS DEMAKE", 35)
    font35.centered(img, "STUB BOOT ROM, NO TI-OS", 44)
    font35.centered(img, "RUN %s.8XP %dB" % (progname, size), 51)
    font35.centered(img, "ARROWS WALK  CLEAR QUITS", 58)
    return img


def main(prog_path):
    name, prog = read_8xp(prog_path)
    rom = bytearray(b"\xFF" * (32 * PAGE))
    p0 = open(os.path.join(BUILD, "page0.bin"), "rb").read()
    rom[0:len(p0)] = p0
    scr = boot_screen(name, len(prog))
    rom[0x0F * PAGE:0x0F * PAGE + 768] = bytes(np.packbits(scr, axis=1).ravel())
    blob = struct.pack("<H", len(prog)) + prog
    assert len(blob) <= 0x0F * PAGE
    rom[0x10 * PAGE:0x10 * PAGE + len(blob)] = blob
    ld = open(os.path.join(BUILD, "loader.bin"), "rb").read()
    assert len(ld) < PAGE
    rom[0x1F * PAGE:0x1F * PAGE + len(ld)] = ld
    out = os.path.join(BUILD, "stub83p.rom")
    open(out, "wb").write(rom)
    im = cv.lcd_rgb(scr * 3)
    im.resize((96 * 6, 64 * 6), Image.NEAREST).save(os.path.join(HERE, "..", "mockup", "bootscreen_x6.png"))
    print("rom", out, "program", name, len(prog), "bytes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(BUILD, "EOTI.8xp"))
