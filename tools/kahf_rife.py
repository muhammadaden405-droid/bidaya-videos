"""Smooth the Kahf storyboard frames with RIFE v4.26 (Practical-RIFE, MIT): invent in-between frames between each pair
of keyframes, then encode each shot as a 30 fps clip. Usage: python tools/kahf_rife.py  (CPU; ~2-3 s per frame at HD)."""
import os, subprocess, sys
import numpy as np, torch
from PIL import Image
RIFE = "/home/user/tools/Practical-RIFE"
sys.path.insert(0, RIFE)
torch.set_grad_enabled(False)
from train_log.RIFE_HDv3 import Model
m = Model(); m.load_model(os.path.join(RIFE, "train_log"), -1); m.eval(); m.device()
K = "public/kahf"
W, H = 1920, 1088            # RIFE wants multiples of 32; cropped to 1080 when encoding

def load(name):
    im = Image.open(f"{K}/{name}_h.jpg").convert("RGB")
    l, t = (im.width - W) // 2, (im.height - H) // 2
    a = np.asarray(im.crop((l, t, l + W, t + H))).astype(np.float32) / 255
    return torch.from_numpy(a).permute(2, 0, 1)[None]

def save(x, path):
    a = (x[0].permute(1, 2, 0).clamp(0, 1).numpy() * 255).round().astype(np.uint8)
    Image.fromarray(a).save(path, quality=93)

for shot, n in (("1", 150), ("2", 150)):          # 5 s per shot
    keys = [load(f"{shot}{c}") for c in "ABCDEFGHI"]
    out = f"/tmp/kahf_rife_{shot}"; os.makedirs(out, exist_ok=True)
    gaps = len(keys) - 1
    for i in range(n):
        u = i / (n - 1); u = u * u * (3 - 2 * u)        # ease in and out: slow start, settle at the end
        p = u * gaps
        g = min(int(p), gaps - 1); t = p - g
        a, b = keys[g], keys[g + 1]
        x = a if t < 1e-3 else b if t > 1 - 1e-3 else m.inference(a, b, timestep=t, scale=1.0)
        save(x, f"{out}/f{i:04d}.jpg"); print(shot, i, flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-r", "30", "-i", f"{out}/f%04d.jpg", "-vf", "crop=1920:1080:0:4",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", f"{K}/rife_{shot}.mp4"], check=True)
print("RIFE done")
