"""Draw the 1280x720 video frame: calculator-style bezel with a 768x512 LCD hole and an honest caption.

    python bezel.py OUT.png
The LCD picture is overlaid by ffmpeg at (LX, LY) underneath this PNG (the hole is transparent).
"""
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
LX, LY, LW, LH = 256, 70, 768, 512


def font(size, bold=False):
    for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), "arial.ttf"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    im = Image.new("RGBA", (W, H), (24, 26, 30, 255))
    d = ImageDraw.Draw(im)
    # calculator body around the screen
    d.rounded_rectangle((LX - 60, LY - 46, LX + LW + 60, LY + LH + 46), 36, fill=(52, 56, 64, 255))
    d.rounded_rectangle((LX - 22, LY - 22, LX + LW + 22, LY + LH + 22), 14, fill=(14, 15, 17, 255))
    d.text((LX - 40, LY - 40), "TI-83 Plus", font=font(22, True), fill=(200, 204, 210, 255))
    d.rectangle((LX, LY, LX + LW - 1, LY + LH - 1), fill=(0, 0, 0, 0))
    d.text((W // 2, 20), "Endless Online  -  TI-83 Plus demake (EOTI)", font=font(26, True),
           fill=(235, 236, 240, 255), anchor="mt")
    cap = ("Emulator capture: EOTI.8xp on the TilEm 2.0 core (TI-83 Plus hardware emulation), own stub boot ROM, "
           "no TI-OS.")
    cap2 = "Scripted key presses, 4-level greyscale averaged over the grey cycle, 96x64 shown at 8x nearest-neighbour."
    d.text((W // 2, LY + LH + 60), cap, font=font(19), fill=(190, 194, 200, 255), anchor="mt")
    d.text((W // 2, LY + LH + 88), cap2, font=font(19), fill=(150, 154, 160, 255), anchor="mt")
    im.save(sys.argv[1])


if __name__ == "__main__":
    main()
