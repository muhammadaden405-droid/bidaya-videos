#!/usr/bin/env python3
"""Anime frames and clips for the Episode 4 anime test, through the Gemini API.

The key is read from the GEMINI_API_KEY environment variable only (pass it on the command line, never in a file).

  python3 tools/ep4_ai.py image <out.png> <aspect 9:16|16:9> <prompt.txt> [ref.png ...]
      Gemini 3 Pro Image; reference images keep the cast looking the same across shots.
  python3 tools/ep4_ai.py video <out.mp4> <first_frame.png> <seconds> <prompt.txt>
      Gemini Omni 1.2 Flash image-to-video, 9:16, 1080p. One take per call: each call is billed.
"""
import base64, json, os, sys, time, urllib.request

KEY = os.environ["GEMINI_API_KEY"]
BASE = "https://generativelanguage.googleapis.com/v1beta"


def post(url, body, timeout=900):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": KEY})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:1500]}")


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode()


def find(o, pred):
    if isinstance(o, dict):
        if pred(o):
            return o
        for v in o.values():
            r = find(v, pred)
            if r is not None:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find(v, pred)
            if r is not None:
                return r
    return None


def image(out, aspect, prompt_file, *refs):
    parts = [{"text": open(prompt_file).read()}] + [{"inline_data": {"mime_type": "image/png", "data": b64(r)}} for r in refs]
    d = post(f"{BASE}/models/gemini-3-pro-image:generateContent", {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect, "imageSize": "2K"}},
    })
    p = find(d, lambda x: "inlineData" in x or "inline_data" in x)
    if not p:
        sys.exit("no image returned: " + json.dumps(d)[:1500])
    data = (p.get("inlineData") or p.get("inline_data"))["data"]
    open(out, "wb").write(base64.b64decode(data))
    print(out, (d.get("usageMetadata") or {}))


def video(out, frame, secs, prompt_file):
    t = time.time()
    d = post(f"{BASE}/interactions", {
        "model": "gemini-omni-1.2-flash",
        "input": [{"type": "image", "data": b64(frame), "mime_type": "image/png"}, {"type": "text", "text": open(prompt_file).read()}],
        "response_format": {"type": "video", "aspect_ratio": "9:16", "resolution": "1080p", "duration": f"{secs}s"},
        "generation_config": {"video_config": {"task": "image_to_video"}},
        "store": False,
    })
    v = find(d, lambda x: x.get("type") == "video" and ("data" in x or "uri" in x))
    if not v:
        sys.exit("no video returned: " + json.dumps(d)[:1500])
    if "data" in v:
        open(out, "wb").write(base64.b64decode(v["data"]))
    else:
        req = urllib.request.Request(v["uri"], headers={"x-goog-api-key": KEY})
        open(out, "wb").write(urllib.request.urlopen(req, timeout=600).read())
    print(out, f"{time.time() - t:.0f}s", json.dumps(d.get("usage") or d.get("usage_metadata") or {})[:300])


if __name__ == "__main__":
    {"image": image, "video": video}[sys.argv[1]](*sys.argv[2:])
