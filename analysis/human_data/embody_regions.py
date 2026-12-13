#!/usr/bin/env python3
"""Divide the emBODY silhouette (mask.png, 522 x 171) into the 13 regions of our task.

The borders come from the relative heights of each body part in the silhouette of
the coloring page that the human participant of our experiment used (see
experiment/predictions.en.md, P6-P7). The result is embody_regions.npy, which is
already in this folder, so you only need this script to see or change how the
regions were drawn.

Usage:
  python3 analysis/human_data/embody_regions.py mask.png PREVIEW.png OUT.npy

mask.png is the white-on-black body silhouette of the emBODY tool (522 rows,
171 columns). It is not in this repository.
"""
import numpy as np
from PIL import Image

REGIONS = ['paalaki', 'kasvot', 'kaula', 'hartiat', 'rinta', 'vatsa', 'alavatsa', 'olkavarret', 'kyynarvarret',
           'kadet', 'reidet', 'saaret', 'jalkaterat']
I = {a: i for i, a in enumerate(REGIONS)}
# Landmarks (rows): head 3-70, neck 70-96, shoulder line 90/96, armpit 168, wrist 255, fingertips 303,
# crotch 318, ankle 482, sole 521.
# Proportions of the coloring page: crown 0.435 of the head; torso 90-264: shoulders < 0.161, chest < 0.471,
# belly < 0.759; arm 100-288: shoulders < 0.096, upper arms < 0.532; leg 258-410: thighs < 0.539.
CROWN = 3 + 0.435 * 67              # 32
T0, T1 = 90, 318                    # torso from the shoulder line to the crotch
T_SHOULDER, T_CHEST, T_BELLY = [T0 + f * (T1 - T0) for f in (0.161, 0.471, 0.759)]
A0, WRIST = 96, 255                 # arm from the shoulder line to the wrist
A_SHOULDER, A_UPPER = [A0 + f * (WRIST - A0) for f in (0.096, 0.532)]
L0, ANKLE = 318, 482                # leg from the crotch to the ankle
KNEE = L0 + 0.539 * (ANKLE - L0)


def runs_of(row):
    """Return the (start, end) column pairs of the filled stretches of one row."""
    x, out = 0, []
    while x < len(row):
        if row[x]:
            s = x
            while x < len(row) and row[x]:
                x += 1
            out.append((s, x - 1))
        else:
            x += 1
    return out


def torso(y):
    return I['hartiat'] if y < T_SHOULDER else I['rinta'] if y < T_CHEST else I['vatsa'] if y < T_BELLY else I['alavatsa']


def arm(y):
    return I['hartiat'] if y < A_SHOULDER else I['olkavarret'] if y < A_UPPER else I['kyynarvarret'] if y < WRIST else I['kadet']


def label(mask_path):
    """Return a 522 x 171 int8 array: region index 0-12 inside the body, -1 outside."""
    m = np.array(Image.open(mask_path)) > 128
    L = np.full(m.shape, -1, dtype=np.int8)
    for y in range(m.shape[0]):
        for a, b in runs_of(m[y]):
            for x in range(a, b + 1):
                if y < 70:
                    L[y, x] = I['paalaki'] if y < CROWN else I['kasvot']
                elif y < 84:
                    L[y, x] = I['kaula']
                elif y < 96:
                    L[y, x] = I['kaula'] if 60 <= x <= 110 else I['hartiat']
                elif y < 306:
                    rj = runs_of(m[y])
                    if len(rj) == 3:
                        part = 'torso' if (a, b) == rj[1] else 'arm'
                    else:
                        part = 'arm' if (x < 36 or x > 133) else 'torso'
                    L[y, x] = torso(y) if part == 'torso' else arm(y)
                elif y < L0:
                    L[y, x] = I['alavatsa']
                elif y < KNEE:
                    L[y, x] = I['reidet']
                elif y < ANKLE:
                    L[y, x] = I['saaret']
                else:
                    L[y, x] = I['jalkaterat']
    return L


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    L = label(sys.argv[1])
    print({a: int((L == i).sum()) for a, i in I.items()}, 'outside', int((L < 0).sum()))
    print('borders', round(CROWN), [round(v) for v in (T_SHOULDER, T_CHEST, T_BELLY, A_SHOULDER, A_UPPER, KNEE)])
    palette = np.array([[230, 159, 0], [86, 180, 233], [0, 158, 115], [240, 228, 66], [0, 114, 178], [213, 94, 0],
                        [204, 121, 167], [120, 120, 120], [200, 200, 200], [255, 255, 255], [150, 80, 40],
                        [60, 60, 160], [250, 120, 120]], dtype=np.uint8)
    img = np.zeros(L.shape + (3,), dtype=np.uint8)
    for i in range(13):
        img[L == i] = palette[i]
    Image.fromarray(img).resize((171 * 2, 522 * 2), Image.NEAREST).save(sys.argv[2])
    np.save(sys.argv[3], L)
