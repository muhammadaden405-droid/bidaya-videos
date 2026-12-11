"""Cut the feet off a 12-view sheet character so they can walk as separate pieces (cut-out animation rig).

    python3 feet_cut.py <cut_dir> [--robe-ratio 0.5] [--top 0.84]

For every view v{i}.png it writes
  b{i}.png   the body with the feet and ankles removed (the robe hem stays)
  fa{i}.png  the man's LEFT foot on a fixed canvas, sole contact at the canvas bottom centre, the ankle drawn up
             into a short leg that the robe hides
  fb{i}.png  the man's RIGHT foot, same canvas
and feet.json (canvas size in px, anchor, lateral foot spacing in px of the front view).
Feet = opaque pixels low in the picture that are not robe-coloured ((r-g)/r below --robe-ratio).
Views where the two feet overlap into one blob (side views) borrow the nearest view's separated feet.
"""
import argparse
import json
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("cut")
ap.add_argument("--robe-ratio", type=float, default=0.5)
ap.add_argument("--top", type=float, default=0.84, help="feet are searched below this fraction of the height")
ap.add_argument("--leg", type=float, default=0.11, help="leg length drawn above the ankle, fraction of height")
args = ap.parse_args()

info = json.load(open(os.path.join(args.cut, "views.json")))
nv = info.get("nviews", 12)
src = [np.asarray(Image.open(os.path.join(args.cut, f"v{i}.png")).convert("RGBA")).astype(np.float32) for i in range(nv)]
H, W = src[0].shape[:2]
y0 = int(H * args.top)


def feet_mask(a):
    r, g, al = a[..., 0], a[..., 1], a[..., 3]
    robe = (r - g) / np.maximum(r, 1) > args.robe_ratio
    m = (al > 110) & ~robe
    m[:y0] = False
    m = ndi.binary_opening(m, iterations=1)
    lab, n = ndi.label(m)
    if n == 0:
        return m, []
    areas = ndi.sum(m, lab, range(1, n + 1))
    big = max(areas)
    comps = [k + 1 for k in np.argsort(-areas) if areas[k] > 0.15 * big][:2]
    return m, [(lab == c) for c in comps]


masks, comps = [], []
for i in range(nv):
    m, cs = feet_mask(src[i])
    masks.append(m)
    comps.append(cs)
    print(f"v{i}: {len(cs)} foot blob(s)", [int(c.sum()) for c in cs])

# canvas: wide enough for the widest foot, tall enough for foot + leg
boxes = []
for cs in comps:
    for c in cs:
        ys, xs = np.nonzero(c)
        boxes.append((xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))
cw = int(max(b[0] for b in boxes) * 1.25) + 8
leg = int(H * args.leg)
foot_h = int(max(b[1] for b in boxes)) + 6
ch = foot_h + leg
margin = 3


def place(a, c):
    """foot blob c of image a -> RGBA canvas, sole bottom centre at (cw/2, ch-margin), ankle drawn up into a leg"""
    ys, xs = np.nonzero(c)
    cx = (xs.min() + xs.max()) / 2.0
    out = np.zeros((ch, cw, 4), np.float32)
    dx = int(round(cw / 2 - cx))
    dy = (ch - margin - 1) - ys.max()
    cc = ndi.binary_dilation(c, iterations=1) & (a[..., 3] > 10)
    yy, xx = np.nonzero(cc)
    ty, tx = yy + dy, xx + dx
    ok = (ty >= 0) & (ty < ch) & (tx >= 0) & (tx < cw)
    out[ty[ok], tx[ok]] = a[yy[ok], xx[ok]]
    # the leg: the ankle's full width (measured a little below where the hem cut it) drawn straight up; the robe hides
    # it except while the foot is out behind him
    top = ys.min() + dy
    spans = []
    for y in range(top + 4, min(top + 40, ch)):
        on = np.nonzero(out[y, :, 3] > 200)[0]
        if len(on) > 3:
            spans.append((y, on[0], on[-1]))
    if spans:
        spans.sort(key=lambda r: r[2] - r[1])
        ys_sel = [r for r in spans[:max(3, len(spans) // 3)]]          # the narrowest rows = the ankle, not the sandal
        l = int(np.median([r[1] for r in ys_sel])) + 1
        r_ = int(np.median([r[2] for r in ys_sel])) - 1
        yb = int(np.median([r[0] for r in ys_sel]))
        row = out[yb - 1:yb + 2, l:r_ + 1].mean(axis=0)
        base = np.median(row[:, :3], axis=0)                       # one skin tone, shaded like a round shin
        wdt = r_ - l + 1
        xs_ = (np.arange(wdt) + 0.5) / wdt * 2 - 1
        shade = 0.72 + 0.3 * np.sqrt(np.clip(1 - (xs_ - 0.25) ** 2 / 1.6, 0, 1))
        for y in range(0, yb):
            taper = 1.0 - 0.12 * (1 - y / max(1, yb))              # a touch narrower up the shin
            half = wdt * taper / 2
            cx_ = (l + r_) / 2
            xx_ = np.arange(l, r_ + 1)
            inside = np.abs(xx_ - cx_) <= half
            rowc = np.zeros((wdt, 4), np.float32)
            rowc[:, :3] = base[None, :] * shade[:, None]
            rowc[:, 3] = np.where(inside, 255, 0)
            edge = np.abs(np.abs(xx_ - cx_) - half) < 0.8            # soft edge
            rowc[edge, 3] = 128
            seg = out[y, l:r_ + 1]
            keep = seg[:, 3:4] > 200
            out[y, l:r_ + 1] = np.where(keep, seg, rowc)
    return out, cx


def ang_cos(i):
    return math.cos(math.radians(i * 360.0 / nv))


good = [i for i in range(nv) if len(comps[i]) == 2]
spacing = None
for i in range(nv):
    a = src[i]
    use = i
    if len(comps[i]) != 2:                                   # borrow the nearest view with two separate feet
        use = min(good, key=lambda j: min(abs(j - i), nv - abs(j - i)))
    ca, cb = comps[use]
    pa, xa = place(src[use], ca)
    pb, xb = place(src[use], cb)
    if xa < xb:                                              # pa = screen-left blob
        left_scr, right_scr = pa, pb
    else:
        left_scr, right_scr = pb, pa
    # the man's LEFT foot is on screen right when the view faces us (cos > 0), on screen left from behind
    if ang_cos(use) >= 0:
        fa, fb = right_scr, left_scr
    else:
        fa, fb = left_scr, right_scr
    if i == 0 and len(comps[0]) == 2:
        spacing = abs(xa - xb)
    Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8)).save(os.path.join(args.cut, f"fa{i}.png"))
    Image.fromarray(np.clip(fb, 0, 255).astype(np.uint8)).save(os.path.join(args.cut, f"fb{i}.png"))
    # the body without its own feet
    b = a.copy()
    rm = ndi.binary_dilation(masks[i], iterations=2) if len(comps[i]) else masks[i]
    rm[:y0] = False
    b[rm, 3] = 0
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save(os.path.join(args.cut, f"b{i}.png"))

json.dump({"canvas": [cw, ch], "anchor": [cw / 2.0, margin], "leg_px": leg, "spacing_px": spacing, "H": H, "W": W},
          open(os.path.join(args.cut, "feet.json"), "w"), indent=1)
print("canvas", cw, ch, "spacing", spacing)
