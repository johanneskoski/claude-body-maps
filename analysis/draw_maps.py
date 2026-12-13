#!/usr/bin/env python3
"""Draw body maps side by side: one row per respondent, one column per emotion.

Stronger is orange and weaker is blue. Each row is scaled by its own largest
absolute value.

Usage:
  python3 analysis/draw_maps.py analysis/human_data/embody_regions.npy OUT.png NAME=matrix.npy [NAME=matrix.npy ...]

Each matrix is 14 x 13 (emotions x regions, in the order of experiment/keys.md),
for example results/human_average.npy.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAMES = ['surprise', 'love', 'anger', 'neutral', 'shame', 'happiness', 'fear', 'envy', 'sadness', 'pride',
         'disgust', 'anxiety', 'contempt', 'depression']
ORDER = [5, 1, 9, 0, 2, 6, 11, 10, 12, 7, 4, 13, 8, 3]   # display order: positive first, neutral last
UP = np.array([232, 132, 46])
DOWN = np.array([70, 120, 220])
BASE = np.array([42, 46, 62])
BACKGROUND = (14, 16, 26)


def font(size):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf']:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def body(labels, values, mx):
    """Color one silhouette from 13 region values."""
    img = np.zeros(labels.shape + (3,), dtype=float)
    img[:] = BACKGROUND
    for i in range(13):
        v = values[i] / mx if mx > 0 else 0
        a = min(1.0, abs(v))
        img[labels == i] = BASE * (1 - a) + (UP if v >= 0 else DOWN) * a
    return Image.fromarray(img.astype(np.uint8))


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    labels = np.load(sys.argv[1])
    out = sys.argv[2]
    rows = [(a.split('=', 1)[0], np.load(a.split('=', 1)[1])) for a in sys.argv[3:]]
    w, h, left, top = 86, 262, 120, 40
    picture = Image.new('RGB', (left + w * 14 + 10, top + (h + 16) * len(rows) + 10), BACKGROUND)
    d = ImageDraw.Draw(picture)
    f, fs = font(15), font(13)
    for j, e in enumerate(ORDER):
        d.text((left + j * w + w // 2, top - 22), NAMES[e], fill=(220, 220, 230), font=fs, anchor='mm')
    for r, (name, M) in enumerate(rows):
        mx = np.nanmax(np.abs(M))
        y0 = top + r * (h + 16)
        d.text((left - 12, y0 + h // 2), name, fill=(235, 235, 240), font=f, anchor='rm')
        for j, e in enumerate(ORDER):
            k = body(labels, M[e], mx).resize((int(171 * (h - 10) / 522), h - 10), Image.LANCZOS)
            picture.paste(k, (left + j * w + (w - k.width) // 2, y0 + 5))
    picture.save(out)
    print('wrote', out)


if __name__ == '__main__':
    main()
