import sys, numpy as np, onnxruntime as ort
from PIL import Image
s = ort.InferenceSession("/home/claude/tools-dl/depth_vits.onnx", providers=["CPUExecutionProvider"])
i = s.get_inputs()[0]; print(i.name, i.shape, [o.name for o in s.get_outputs()])
for a in sys.argv[1:]:
    im = Image.open(f"up/{a}.png").convert("RGB"); W, H = im.size
    h = w = 518
    x = (np.asarray(im.resize((w, h), Image.BICUBIC)).astype(np.float32) / 255 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    d = s.run(None, {i.name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    d = (d - d.min()) / (d.max() - d.min() + 1e-6)
    Image.fromarray((d * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BICUBIC).save(f"depth/{a}.png")
    print(a, d.shape)
