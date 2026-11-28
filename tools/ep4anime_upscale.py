import sys, numpy as np, ncnn
from PIL import Image
M = "/home/claude/tools-dl/esr/models/"
def up(src, dst, model="realesrgan-x4plus-anime", tile=192, pad=12):
    net = ncnn.Net(); net.opt.use_vulkan_compute = False; net.opt.num_threads = 2
    net.load_param(M + model + ".param"); net.load_model(M + model + ".bin")
    im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255.0
    h, w, _ = im.shape; s = 4
    out = np.zeros((h * s, w * s, 3), np.float32)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            ya, yb = max(0, y0 - pad), min(h, y0 + tile + pad); xa, xb = max(0, x0 - pad), min(w, x0 + tile + pad)
            t = np.ascontiguousarray(im[ya:yb, xa:xb].transpose(2, 0, 1))
            ex = net.create_extractor(); ex.input("data", ncnn.Mat(t))
            _, o = ex.extract("output"); o = np.array(o).transpose(1, 2, 0)
            oy, ox = (y0 - ya) * s, (x0 - xa) * s
            hh, ww = (min(h, y0 + tile) - y0) * s, (min(w, x0 + tile) - x0) * s
            out[y0 * s:y0 * s + hh, x0 * s:x0 * s + ww] = o[oy:oy + hh, ox:ox + ww]
    Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8)).save(dst)
    print(dst, out.shape)
for a in sys.argv[1:]:
    up(f"/home/claude/renders/ep4ai/src/{a}.jpg", f"/home/claude/renders/ep4ai/up/{a}.png")
