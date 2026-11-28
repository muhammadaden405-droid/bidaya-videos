#!/usr/bin/env python3
"""2.5D camera on the owner's Gemini anime stills: depth-parallax moves, smash zooms with motion blur and shake,
flickering lamplight. Writes the 450-frame 9:16 picture track (no text, no sound) for the Remotion overlay pass."""
import subprocess, numpy as np, cv2
from PIL import Image

W, H, FPS, N = 1080, 1920, 30, 450
WORK_W = 1620

def load(i):
    im = Image.open(f"up/{i}.png").convert("RGB")
    h = int(round(im.height * WORK_W / im.width))
    im = np.asarray(im.resize((WORK_W, h), Image.LANCZOS)).astype(np.float32) / 255
    d = np.asarray(Image.open(f"depth/{i}.png").convert("L").resize((WORK_W, h), Image.BICUBIC)).astype(np.float32) / 255
    d = cv2.GaussianBlur(d, (0, 0), 9)
    hsv = cv2.cvtColor((im * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    warm = ((hsv[..., 0] > 8) & (hsv[..., 0] < 30) & (hsv[..., 1] > 90) & (hsv[..., 2] > 150)).astype(np.float32)
    glow = cv2.GaussianBlur(warm, (0, 0), 25)
    return im, d, glow

IMG = {i: load(i) for i in (1, 2, 3, 4, 5)}

# shot: (from, to, image, keys[(frame, zoom, cx, cy, tx, ty, smash)], shake)
SHOTS = [
    (0, 106, 1, [(0, 1.38, .5, .36, 0, 0, 0), (44, 1.06, .5, .52, 0, -.012, 0), (56, 1.08, .47, .6, 0, -.012, 0),
                 (61, 1.55, .42, .74, .006, 0, 1), (106, 1.62, .43, .745, .012, 0, 0)], .0),
    (106, 203, 2, [(106, 1.02, .5, .55, -.02, 0, 0), (168, 1.16, .47, .42, .02, 0, 0), (172, 1.24, .46, .41, .022, 0, 1),
                   (203, 1.28, .46, .41, .026, 0, 0)], .0),
    (203, 284, 3, [(203, 1.2, .5, .68, 0, .02, 0), (284, 1.32, .55, .33, 0, -.02, 0)], .003),
    (284, 383, 4, [(284, 1.0, .5, .5, 0, 0, 0), (289, 1.12, .52, .45, .008, 0, 1), (333, 1.16, .52, .44, -.008, 0, 0),
                   (339, 1.34, .5, .35, 0, 0, 1), (383, 1.38, .5, .34, .006, 0, 0)], .002),
    (383, 450, 5, [(383, 1.04, .5, .5, .02, 0, 0), (450, 1.2, .47, .36, -.02, 0, 0)], .0),
]

def ease(t):
    return t * t * (3 - 2 * t)

def expo(t):
    return 1 - 2 ** (-10 * t) if t < 1 else 1

def cam(shot, f):
    keys = shot[2 + 1]
    k = 0
    while k < len(keys) - 2 and f >= keys[k + 1][0]:
        k += 1
    a, b = keys[k], keys[min(k + 1, len(keys) - 1)]
    t = 0 if b[0] == a[0] else min(1, max(0, (f - a[0]) / (b[0] - a[0])))
    e = expo(t) if b[6] else ease(t)
    v = [a[j] + (b[j] - a[j]) * e for j in range(1, 6)]
    # shake: decays after each smash, plus the shot's steady tremor
    amp = shot[4]
    for kk in keys:
        if kk[6] and f >= kk[0]:
            amp += 0.012 * np.exp(-(f - kk[0]) / 4.5)
    v[1] += amp * np.sin(f * 2.9 + 1.3)
    v[2] += amp * np.cos(f * 3.7)
    return v

ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = (xs / W - .5), (ys / H - .5)

def frame(shot, f):
    im, d, glow = IMG[shot[2]]
    h, w = d.shape
    z, cx, cy, tx, ty = cam(shot, f)
    aspect = (H / W) * (w / h)            # source normalised height per output height
    cx = min(max(cx, .5 / z), 1 - .5 / z); cy = min(max(cy, .5 * aspect / z), 1 - .5 * aspect / z)
    nx = cx + U / z; ny = cy + V * aspect / z
    mx, my = (nx * (w - 1)).astype(np.float32), (ny * (h - 1)).astype(np.float32)
    dd = cv2.remap(d, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    mx2 = mx - (dd - .45) * tx * w * 1.0
    my2 = my - (dd - .45) * ty * h * 1.0
    mx2, my2 = mx2.astype(np.float32), my2.astype(np.float32)
    out = cv2.remap(im, mx2, my2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    g = cv2.remap(glow, mx2, my2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    flick = .1 * np.sin(f * .9) + .06 * np.sin(f * 2.3 + 1) + .04 * np.sin(f * 5.1)
    out = out + g[..., None] * np.array([1.0, .62, .25], np.float32) * (.1 + flick)
    return out

def render(f):
    shot = next(s for s in SHOTS if s[0] <= f < s[1])
    # motion blur on fast smash zooms: average sub-frames
    z0 = cam(shot, f)[0]; z1 = cam(shot, f + .5)[0]
    if abs(z1 - z0) > .012:
        acc = sum(frame(shot, f + o) for o in (-.4, -.2, 0, .2)) / 4
    else:
        acc = frame(shot, f)
    return (np.clip(acc, 0, 1) * 255).astype(np.uint8)

p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", "plates.mp4"], stdin=subprocess.PIPE)
for f in range(N):
    p.stdin.write(render(f).tobytes())
p.stdin.close(); p.wait()
print("plates.mp4 done")
