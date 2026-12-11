"""Turn a generated walk loop (key frames + FILM in-betweens on a flat background) into a sheet-style view sequence.

    python3 walk_frames.py <keys_dir> <film_dir> <out_dir> --order 4,5,6,7,2,3 --snap 6-7,3-4 --stand 0
        [--ref <cut dir>/v6.png] [--widen 1.3]

keys_dir has f<k>.png, film_dir has p<a><b>_<nn>.png (nn = 1..7 in-betweens at t = nn/8).
Writes v0..v{N-1}.png (RGBA, the sheet view's scale and framing on a canvas `widen` times as wide), views.json for
char_upgrade.py, and walk.json: the loop phase (0..1) of every frame and which frame is the standing pose.
--snap a-b: pairs where one foot hands over to the other; their middle in-betweens (FILM ghosts) are dropped, so the
drawing snaps there the way hand-drawn anime does.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("keys"); ap.add_argument("film"); ap.add_argument("out")
ap.add_argument("--order", default="4,5,6,7,2,3")
ap.add_argument("--snap", default="6-7,3-4")
ap.add_argument("--stand", type=int, default=0)
ap.add_argument("--ref", required=True, help="the sheet view these frames replace (sets scale and framing)")
ap.add_argument("--widen", type=float, default=1.3)
ap.add_argument("--n", type=int, default=7)
ap.add_argument("--drop", default="", help="extra in-betweens to leave out (ghosted), e.g. p67_02,p23_03")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

order = [int(x) for x in args.order.split(",")]
snaps = {tuple(int(v) for v in s.split("-")) for s in args.snap.split(",") if s}
N = args.n
drop = {N // 2, N // 2 + 1, N // 2 + 2} if N >= 5 else {N // 2 + 1}

frames = []                                                  # (path, phase)
for k, a in enumerate(order):
    b = order[(k + 1) % len(order)]
    frames.append((os.path.join(args.keys, f"f{a}.png"), k / len(order)))
    for i in range(1, N + 1):
        if (a, b) in snaps and i in drop:
            continue
        if f"p{a}{b}_{i:02d}" in set(args.drop.split(",")):
            continue
        frames.append((os.path.join(args.film, f"p{a}{b}_{i:02d}.png"), (k + i / (N + 1)) / len(order)))
frames.append((os.path.join(args.keys, f"f{args.stand}.png"), -1.0))

# framing from the sheet view: figure top, height and centre
ref = np.asarray(Image.open(args.ref).convert("RGBA"))
RH, RW = ref.shape[:2]
ys, xs = np.nonzero(ref[..., 3] > 128)
ref_top, ref_bot, ref_cx = ys.min(), ys.max(), (xs.min() + xs.max()) / 2.0
CW = int(round(RW * args.widen))
CW += (CW - RW) % 2


def key_out(img):
    a = np.asarray(img.convert("RGB"), np.float32)
    bg = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]), axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(2))
    near = dist < 22
    lab, _ = ndi.label(near)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bgm = np.isin(lab, list(border))
    # beige pockets enclosed by the figure (between the legs, between an arm and the robe): tighter test, and never in
    # the turban (its cream is the colour nearest the background)
    tight = dist < 16
    plab, pn = ndi.label(tight & ~bgm)
    if pn:
        ys_, xs_ = np.nonzero(~bgm)
        y_turban = ys_.min() + 0.3 * (ys_.max() - ys_.min()) if len(ys_) else 0
        sizes = ndi.sum(np.ones_like(dist), plab, range(1, pn + 1))
        cy = ndi.center_of_mass(np.ones_like(dist), plab, range(1, pn + 1))
        for k in range(pn):
            if sizes[k] >= 6 and cy[k][0] > y_turban:
                bgm |= plab == (k + 1)
    alpha = (~bgm).astype(np.float32)
    band = ndi.binary_dilation(bgm, iterations=2) & ~ndi.binary_erosion(bgm, iterations=1)
    alpha[band] = np.clip((dist[band] - 6) / 18.0, 0, 1)
    alpha = np.maximum(alpha, (~ndi.binary_dilation(bgm, iterations=2)).astype(np.float32))
    # at the feet nothing is near beige (skin, sandals, red robe): clear even tiny gaps there, with a looser match
    ys2, xs2 = np.nonzero(~bgm)
    if len(ys2):
        y_feet = ys2.min() + 0.82 * (ys2.max() - ys2.min())
        low = np.zeros_like(bgm); low[int(y_feet):] = True
        bgm |= low & (dist < 34)
    # beige flecks stuck on the outline (pale pixels within 2 px of the background) go too
    nearbg = ndi.binary_dilation(bgm, iterations=2) & (dist < 38)
    alpha[nearbg] = 0.0
    alpha = ndi.minimum_filter(alpha, size=3)                           # pull the edge in 1 px: no beige fringe
    alpha = ndi.gaussian_filter(alpha, 0.8)                             # the GIF's dithered outline -> a smooth line
    alpha = np.clip((alpha - 0.5) * 2.2 + 0.5, 0, 1)
    solid = alpha > 0.98
    _, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
    col = a[iy, ix]                                                     # edge colour from the nearest solid pixel
    return col, alpha


# the figure's turban top and height in the standing key frame set the scale for the whole loop
c0, a0 = key_out(Image.open(os.path.join(args.keys, f"f{args.stand}.png")))
ys0, xs0 = np.nonzero(a0 > 0.5)
top0 = ys0.min()
tx = np.nonzero(a0[top0:top0 + 30] > 0.5)[1]
cx0 = tx.mean()
s = (ref_bot - ref_top) / float(ys0.max() - top0)
print("scale", round(s, 3), "canvas", CW, RH)

meta = []
for idx, (p, ph) in enumerate(frames):
    col, al = key_out(Image.open(p))
    rgba = np.dstack([col, al * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    W, H = im.size
    im = im.resize((int(round(W * s)), int(round(H * s))), Image.LANCZOS)
    canvas = Image.new("RGBA", (CW, RH), (0, 0, 0, 0))
    ox = int(round(CW / 2.0 + (ref_cx - RW / 2.0) - cx0 * s))
    oy = int(round(ref_top - top0 * s))
    canvas.alpha_composite(im, (ox, oy)) if ox >= 0 and oy >= 0 else canvas.paste(im, (ox, oy), im)
    canvas.save(os.path.join(args.out, f"v{idx}.png"))
    meta.append({"src": os.path.basename(p), "phase": ph})

refinfo = json.load(open(os.path.join(os.path.dirname(args.ref), "views.json")))
json.dump({"nviews": len(frames), "height": refinfo["height"], "width": int(round(refinfo["width"] * CW / RW)), "bg": [0, 0, 0],
           "views": []}, open(os.path.join(args.out, "views.json"), "w"), indent=1)
json.dump({"frames": meta, "stand": len(frames) - 1, "widen": CW / float(RW), "loop_steps": 2},
          open(os.path.join(args.out, "walk.json"), "w"), indent=1)
print(len(frames), "frames")
