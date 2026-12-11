"""Pack an upgraded walk sequence (v{i}.png colour+alpha, n{i}.png normals) into two grid textures for the shader.

    python3 walk_atlas.py <walk_dir> [--scale 0.75] [--cols 7] [--pad 6]

Writes atlas_c.png, atlas_n.png and adds "atlas": {cols, rows, cw, ch, pad, W, H} to walk.json.
One texture with the drawing picked by a keyed number is exact under motion blur (an image sequence is not)."""
import argparse
import json
import math
import os

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("walk"); ap.add_argument("--scale", type=float, default=0.75)
ap.add_argument("--cols", type=int, default=7); ap.add_argument("--pad", type=int, default=6)
args = ap.parse_args()
wj = json.load(open(os.path.join(args.walk, "walk.json")))
n = len(wj["frames"])
w0, h0 = Image.open(os.path.join(args.walk, "v0.png")).size
cw, ch = int(round(w0 * args.scale)), int(round(h0 * args.scale))
C = args.cols
R = math.ceil(n / C)
P = args.pad
W, H = C * (cw + 2 * P), R * (ch + 2 * P)
ac = Image.new("RGBA", (W, H), (0, 0, 0, 0))
an = Image.new("RGB", (W, H), (128, 128, 255))
for i in range(n):
    c, r = i % C, i // C
    x, y = c * (cw + 2 * P) + P, r * (ch + 2 * P) + P
    ac.paste(Image.open(os.path.join(args.walk, f"v{i}.png")).convert("RGBA").resize((cw, ch), Image.LANCZOS), (x, y))
    an.paste(Image.open(os.path.join(args.walk, f"n{i}.png")).convert("RGB").resize((cw, ch), Image.LANCZOS), (x, y))
ac.save(os.path.join(args.walk, "atlas_c.png"))
an.save(os.path.join(args.walk, "atlas_n.png"))
wj["atlas"] = {"cols": C, "rows": R, "cw": cw, "ch": ch, "pad": P, "W": W, "H": H}
json.dump(wj, open(os.path.join(args.walk, "walk.json"), "w"), indent=1)
print("atlas", W, "x", H, "cells", n)
