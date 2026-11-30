#!/usr/bin/env python3
"""Free anime stills for Episode 5 with a local ComfyUI (no API, no cost): Animagine XL 4.0 + the SDXL-Lightning
8-step LoRA, run on the CPU. ComfyUI must be running (python main.py --cpu --listen 127.0.0.1 --port 8188).

  python3 tools/ep5_comfy.py <out.png> <prompt.txt> [--seed N] [--w 832 --h 1472] [--steps 8]
      [--init img.png --denoise 0.55]     second pose of a pair: start from the first image so the pair lines up

The prompt file holds the positive prompt; the negative prompt is fixed below (eyes, frames, crowds, text).
"""
import argparse, json, os, shutil, time, urllib.request, uuid

HOST = "http://127.0.0.1:8188"
COMFY = os.environ.get("COMFY_DIR", "/home/user/tools/ComfyUI")
NEG = ("hood, hooded cloak, chinese clothes, frog buttons, kimono, white robe, gold robe, eyes, visible eyes, pupils, eyelashes, glowing eyes, crown, jewelry, silver frame, metal frame, ornament on stone, "
       "crowd, extra people, multiple people, text, watermark, signature, logo, pagoda, cherry blossoms, japanese architecture, "
       "low quality, worst quality, blurry face, bad hands, extra fingers, missing fingers, deformed, lowres, jpeg artifacts")


def api(path, body=None):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def graph(prompt, seed, w, h, steps, init=None, denoise=1.0, lora=True, cfg=1.6, sampler="euler", scheduler="sgm_uniform"):
    g = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "animagine-xl-4.0.safetensors"}},
        "2": {"class_type": "LoraLoader", "inputs": {"model": ["1", 0], "clip": ["1", 1],
              "lora_name": "sdxl_lightning_8step_lora.safetensors", "strength_model": 1.0 if lora else 0.0,
              "strength_clip": 1.0 if lora else 0.0}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 1], "text": prompt}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 1], "text": NEG}},
        "6": {"class_type": "KSampler", "inputs": {"model": ["2", 0], "positive": ["3", 0], "negative": ["4", 0],
              "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": sampler, "scheduler": scheduler,
              "denoise": denoise}},
        "7": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["6", 0], "vae": ["1", 2], "tile_size": 512,
              "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},   # tiled: the full-size decode runs out of RAM on CPU
        "8": {"class_type": "SaveImage", "inputs": {"images": ["7", 0], "filename_prefix": "ep5"}},
    }
    if init:
        name = f"ep5init-{uuid.uuid4().hex[:8]}.png"
        shutil.copy(init, os.path.join(COMFY, "input", name))
        g["9"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g["10"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["9", 0], "vae": ["1", 2]}}
        g["6"]["inputs"]["latent_image"] = ["10", 0]
    else:
        g["5"] = {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        g["6"]["inputs"]["latent_image"] = ["5", 0]
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("prompt")
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--w", type=int, default=832)
    ap.add_argument("--h", type=int, default=1472)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--init")
    ap.add_argument("--denoise", type=float, default=0.55)
    ap.add_argument("--plain", action="store_true", help="no Lightning LoRA: the model's own look (25 steps, CFG 5, euler a)")
    a = ap.parse_args()
    text = open(a.prompt).read().strip()
    t = time.time()
    kw = dict(lora=False, cfg=5.0, sampler="euler_ancestral", scheduler="normal") if a.plain else {}
    pid = api("/prompt", {"prompt": graph(text, a.seed, a.w, a.h, a.steps, a.init, a.denoise if a.init else 1.0, **kw)})["prompt_id"]
    while True:
        time.sleep(3)
        hist = api(f"/history/{pid}")
        if pid in hist:
            st = hist[pid].get("status", {})
            if st.get("status_str") == "error":
                raise SystemExit("ComfyUI error: " + json.dumps(st)[:1500])
            img = next(i for o in hist[pid]["outputs"].values() for i in o.get("images", []))
            src = os.path.join(COMFY, "output", img.get("subfolder", ""), img["filename"])
            shutil.copy(src, a.out)
            print(f"{a.out}  {time.time() - t:.0f}s  seed {a.seed}")
            return


if __name__ == "__main__":
    main()
