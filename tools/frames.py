"""Pull frames out of a harness .rgb capture into one contact sheet PNG (x4) for inspection.

    python frames.py CAPTURE.rgb FPS OUT.png t1 t2 ...   (times in seconds)
"""
import sys

from PIL import Image

W, H = 96, 64


def main():
    path, fps, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    times = [float(t) for t in sys.argv[4:]]
    data = open(path, "rb").read()
    n = len(data) // (W * H * 3)
    ims = []
    for t in times:
        i = min(n - 1, int(round(t * fps)))
        ims.append(Image.frombytes("RGB", (W, H), data[i * W * H * 3:(i + 1) * W * H * 3]))
    cols = min(4, len(ims))
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (W * 4 + 6), rows * (H * 4 + 6)), (255, 255, 255))
    for k, im in enumerate(ims):
        sheet.paste(im.resize((W * 4, H * 4), Image.NEAREST), ((k % cols) * (W * 4 + 6), (k // cols) * (H * 4 + 6)))
    sheet.save(out)
    print(n, "frames in capture")


if __name__ == "__main__":
    main()
