"""Clear slivers of the source sheet's pale background trapped between the arms and the body in upgraded walk
drawings (v{i}.png). Only looks in a band at belt height; leaves small highlights inside the hands alone.

    python3 walk_slivers.py <walk_dir> [--bg 250,245,228] [--dist 48] [--band 0.36,0.66] [--min 30] [--dry]

Backs the originals up to <walk_dir>/orig_sliver/ once, then rewrites v{i}.png. Rebuild the atlas afterwards."""
import argparse
import glob
import os
import re
import shutil

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("walk")
ap.add_argument("--bg", default="250,245,228")
ap.add_argument("--dist", type=float, default=48)
ap.add_argument("--band", default="0.36,0.66")
ap.add_argument("--min", type=int, default=30)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()
bg = np.array([float(v) for v in args.bg.split(",")])
b0, b1 = (float(v) for v in args.band.split(","))
bak = os.path.join(args.walk, "orig_sliver")
files = sorted(glob.glob(os.path.join(args.walk, "v*.png")), key=lambda p: int(re.findall(r"v(\d+)\.png", p)[0]))
if not args.dry and not os.path.isdir(bak):
    os.makedirs(bak)
    for f in files:
        shutil.copy2(f, bak)
for f in files:
    src = os.path.join(bak, os.path.basename(f)) if os.path.isdir(bak) else f
    a = np.asarray(Image.open(src).convert("RGBA")).astype(float)
    h, w = a.shape[:2]
    rgb, al = a[..., :3], a[..., 3]
    dist = np.sqrt(((rgb - bg) ** 2).sum(2))
    pale = (dist < args.dist) & (al > 8)
    band = np.zeros_like(pale)
    band[int(h * b0):int(h * b1)] = True
    lab, n = ndi.label(pale & band)
    kill = np.zeros_like(pale)
    # skin: warm, clearly redder than blue; a pale spot ringed mostly by skin is a hand highlight
    skin = (rgb[..., 0] > 150) & (rgb[..., 0] - rgb[..., 2] > 45) & (rgb[..., 1] > 100) & (rgb[..., 0] - rgb[..., 1] < 80)
    kept = 0
    for k in range(1, n + 1):
        m = lab == k
        if m.sum() < args.min:
            continue
        ring = ndi.binary_dilation(m, iterations=3) & ~m & (al > 128)
        if ring.sum() and (skin & ring).sum() / ring.sum() > 0.6:
            kept += 1
            continue
        kill |= m
    kill = ndi.binary_dilation(kill, iterations=2) & (dist < args.dist + 25)
    nk = int(kill.sum())
    print(os.path.basename(f), "cleared", nk, "px, kept highlights", kept)
    if args.dry or nk == 0:
        continue
    na = al.copy()
    na[kill] = 0
    # soft, crisp-ish edge where the sliver was
    soft = ndi.gaussian_filter(na, 0.8)
    edge = ndi.binary_dilation(kill, iterations=2) & ~kill
    na[edge] = np.minimum(na[edge], soft[edge])
    # bleed the colour of the nearest solid pixel into the new edge so no pale fringe remains
    solid = (na > 200) & ~ndi.binary_dilation(kill, iterations=3)
    _, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
    near = ndi.binary_dilation(kill, iterations=4)
    rgb2 = rgb.copy()
    rgb2[near] = rgb[iy[near], ix[near]]
    out = np.dstack([rgb2, na]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(f)
