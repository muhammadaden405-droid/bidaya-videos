"""Upgrade a cut character (shots/characters/cut12/<x>) for lit, sharp, close-up use.

  python3 char_upgrade.py <cut_dir> <out_dir> --models <dir with RealESRGAN_x4plus_anime_6B.pth and da3s/> --da3 <da3 loader dir>

For every view v{i}.png it writes, at 4x resolution:
  v{i}.png   colour + alpha (Real-ESRGAN anime 6B; alpha upscaled through the same model so edges stay clean)
  n{i}.png   tangent-space normal map (OpenGL: X right, Y up) from Depth Anything 3 depth, rounded at the silhouette
  preview.jpg  colour | normals | test lighting from the left, for a check by eye
views.json is copied with height/width scaled.
"""
import argparse
import json
import os
import sys

import numpy as np
import torch
from PIL import Image
from scipy import ndimage

ap = argparse.ArgumentParser()
ap.add_argument("cut")
ap.add_argument("out")
ap.add_argument("--models", required=True)
ap.add_argument("--da3", required=True)
ap.add_argument("--thick", type=float, default=0.32, help="body depth range in metres the depth map is scaled to")
ap.add_argument("--round", type=float, default=0.06, help="radius in metres of the rounding at the silhouette")
ap.add_argument("--height", type=float, default=1.78)
ap.add_argument("--alpha-resize", action="store_true", help="upscale the alpha with Lanczos instead of the model (2x faster)")
args = ap.parse_args()
torch.set_num_threads(os.cpu_count() or 4)
os.makedirs(args.out, exist_ok=True)

import spandrel  # noqa: E402
up = spandrel.ModelLoader().load_from_file(os.path.join(args.models, "RealESRGAN_x4plus_anime_6B.pth")).eval()
sys.path.insert(0, args.da3)
import da3load  # noqa: E402
da3 = da3load.DepthAnything3.from_pretrained(os.path.join(args.models, "da3s")).eval()


def upscale(rgb):                      # HxWx3 float 0..1 -> 4H x 4W x 3
    t = torch.from_numpy(rgb).permute(2, 0, 1)[None].float()
    with torch.no_grad():
        o = up(t)
    return o[0].permute(1, 2, 0).clamp(0, 1).numpy()


info = json.load(open(os.path.join(args.cut, "views.json")))
nv = info.get("nviews", 8)
prev = []
for i in range(nv):
    im = np.asarray(Image.open(os.path.join(args.cut, f"v{i}.png")).convert("RGBA")).astype(np.float32) / 255
    rgb, a = im[..., :3], im[..., 3]
    rgb4 = upscale(rgb)
    if args.alpha_resize:
        ai = Image.fromarray((a * 255 + 0.5).astype(np.uint8), "L")
        a4 = np.asarray(ai.resize((ai.width * 4, ai.height * 4), Image.LANCZOS)).astype(np.float32) / 255
        a4 = np.clip((a4 - 0.5) * 1.5 + 0.5, 0, 1)              # crisp the soft resize back to a drawn edge
    else:
        a4 = upscale(np.repeat(a[..., None], 3, 2)).mean(2)
        a4 = np.clip((a4 - 0.06) / 0.88, 0, 1)
    H, W = a4.shape
    # depth: the figure on neutral grey
    grey = np.full_like(rgb4, 0.55)
    comp = rgb4 * a4[..., None] + grey * (1 - a4[..., None])
    pil = Image.fromarray((comp * 255).astype(np.uint8))
    ds = []                                                   # average flipped / multi-resolution passes: kills the patch grid
    for res in (630, 868):
        for flip in (False, True):
            src = pil.transpose(Image.FLIP_LEFT_RIGHT) if flip else pil
            dd = np.asarray(da3.inference([src], process_res=res).depth[0], dtype=np.float32)
            dd = np.asarray(Image.fromarray(dd).resize((W, H), Image.BICUBIC))
            dd = dd[:, ::-1] if flip else dd
            dd = (dd - np.median(dd)) / (np.percentile(dd, 90) - np.percentile(dd, 10) + 1e-6)
            ds.append(dd)
    d = np.mean(ds, 0)
    m = a4 > 0.5
    px = args.height / H                                     # metres per pixel
    near = -d                                                 # larger = nearer the camera
    lo, hi = np.percentile(near[m], 3), np.percentile(near[m], 97)
    z = np.clip((near - lo) / max(hi - lo, 1e-6), 0, 1) * args.thick
    z[~m] = 0.0
    # fill the background with the edge depth (no cliff at the outline), then add a round falloff at the silhouette
    idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
    z = z[idx[0], idx[1]]
    dist = ndimage.distance_transform_edt(m) * px
    R = args.round
    s = np.clip(dist / R, 0, 1)
    z = z + R * np.sqrt(1 - (1 - s) ** 2) - R
    z = ndimage.gaussian_filter(z, 7.0 * H / 2180)
    gy, gx = np.gradient(z, px)
    nx, ny, nz = -gx, gy, np.ones_like(z)                     # image y points down, normal-map Y points up
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / ln, ny / ln, nz / ln], -1)
    n[a4 < 0.02] = (0, 0, 1)
    # colour bleed into the transparent area so linear filtering never pulls in grey
    col = rgb4.copy()
    edge = a4 < 0.5
    idx2 = ndimage.distance_transform_edt(edge, return_distances=False, return_indices=True)
    col[edge] = rgb4[idx2[0], idx2[1]][edge]
    Image.fromarray((np.dstack([col, a4]) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(args.out, f"v{i}.png"))
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(os.path.join(args.out, f"n{i}.png"))
    if i in (0, nv // 8 + 1, nv // 4, nv // 2):
        L = np.array([-0.75, 0.25, 0.6]); L /= np.linalg.norm(L)
        lam = np.clip((n * L).sum(-1), 0, 1)
        lit = np.clip(col * (0.45 + 0.75 * lam[..., None]), 0, 1)
        bg = np.full_like(col, 0.35)
        strip = [col * a4[..., None] + bg * (1 - a4[..., None]), (n * 0.5 + 0.5), lit * a4[..., None] + bg * (1 - a4[..., None])]
        prev.append(np.concatenate(strip, 1))
    print("view", i, "done", W, "x", H, flush=True)

out = dict(info)
out.update(height=info["height"] * 4, width=info["width"] * 4, upgraded="realesrgan-anime6B x4 + da3-small normals")
json.dump(out, open(os.path.join(args.out, "views.json"), "w"), indent=1)
pv = np.concatenate(prev, 0)
Image.fromarray((pv * 255).astype(np.uint8)).resize((pv.shape[1] // 3, pv.shape[0] // 3), Image.LANCZOS).save(os.path.join(args.out, "preview.jpg"), quality=88)
print("KIT upgraded", args.out)
