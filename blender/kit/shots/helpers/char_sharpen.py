"""Colour-only version of char_upgrade.py: sharpen a cut character 4x with Real-ESRGAN anime 6B (no normal maps, so the
character stays flat-lit). usage: python3 char_sharpen.py <cut_dir> <out_dir> <dir with RealESRGAN_x4plus_anime_6B.pth>"""
import json, os, sys
import numpy as np
import torch
from PIL import Image
import spandrel
cut, out, models = sys.argv[1:4]
torch.set_num_threads(os.cpu_count() or 4)
up = spandrel.ModelLoader().load_from_file(os.path.join(models, "RealESRGAN_x4plus_anime_6B.pth")).eval()


def upscale(rgb):
    t = torch.from_numpy(rgb).permute(2, 0, 1)[None].float()
    with torch.no_grad():
        o = up(t)
    return o[0].permute(1, 2, 0).clamp(0, 1).numpy()


info = json.load(open(os.path.join(cut, "views.json")))
for i in range(info.get("nviews", 8)):
    im = np.asarray(Image.open(os.path.join(cut, f"v{i}.png")).convert("RGBA")).astype(np.float32) / 255
    rgb4 = upscale(im[..., :3])
    a4 = np.clip((upscale(np.repeat(im[..., 3:4], 3, 2)).mean(2) - 0.06) / 0.88, 0, 1)
    Image.fromarray((np.dstack([rgb4, a4]) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(out, f"v{i}.png"))
    print("view", i, flush=True)
info.update(height=info["height"] * 4, width=info["width"] * 4, upgraded="realesrgan-anime6B x4, colour only")
json.dump(info, open(os.path.join(out, "views.json"), "w"), indent=1)
print("ok")
