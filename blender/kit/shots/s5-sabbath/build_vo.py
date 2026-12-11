"""Story narration: tighten long pauses inside clips, speed each clip to 1.25x (ffmpeg atempo, pitch kept),
lay them on one timeline. Writes narration.wav (48 kHz), segments.json (who speaks when), words.json (script words
timed by Whisper) and env.json (voice loudness per frame at 30 fps, for mouths)."""
import json, os, re, subprocess, difflib, numpy as np, soundfile as sf
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(H, "s5_lines.json")))
TXT = {l[0]: l[2] for l in D["lines"]}; WHO = {l[0]: l[1] for l in D["lines"]}
SR, FPS, SPEED = 48000, 30, 1.25
# (clip, gap before it in final seconds) -- story order; long gaps leave room for the rock beats and the freeze
ORDER = [("N1", .35), ("N2", .50), ("N3", .35), ("N4", .40), ("N5", .40), ("W1", .35), ("N6", .40),
         ("N7", 2.3), ("N8", .50), ("W2", .35), ("N9", .35), ("N10", .50)]
TAIL = .6
def load(cid):
    x, sr = sf.read(os.path.join(H, "vo", cid + ".wav")); assert sr == 24000
    env = np.convolve(np.abs(x), np.ones(240) / 240, "same"); q = env < 0.03 * np.percentile(env, 95)
    keep = np.ones(len(x), bool); i = 0; mx = int(0.45 * sr)
    while i < len(q):               # shorten silences inside a clip to at most 0.45 s (before speed-up)
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if j - i > mx: keep[i + mx // 2: j - mx // 2] = False
            i = j
        else: i += 1
    tmp = os.path.join(H, "vo", "_t.wav"); sf.write(tmp, x[keep], sr, subtype="PCM_16")
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-af", f"atempo={SPEED},aresample={SR}", "-f", "f32le", "-ac", "1", "-"],
                         capture_output=True, check=True).stdout
    os.remove(tmp); return np.frombuffer(out, np.float32)
clips = {c: load(c) for c, _ in ORDER}
t, segs = 0.0, []
for c, g in ORDER:
    t += g; segs.append({"id": c, "who": WHO[c], "start": round(t, 3), "end": round(t + len(clips[c]) / SR, 3), "text": TXT[c]}); t = segs[-1]["end"]
total = t + TAIL; y = np.zeros(int(total * SR) + 1, np.float32)
for s in segs: a = int(s["start"] * SR); y[a:a + len(clips[s["id"]])] += clips[s["id"]]
y *= 0.89 / max(1e-6, np.abs(y).max())
sf.write(os.path.join(H, "narration.wav"), y, SR, subtype="PCM_16")
json.dump(segs, open(os.path.join(H, "segments.json"), "w"), indent=1)
nf = int(np.ceil(total * FPS)); hop = SR // FPS
rms = np.array([np.sqrt(np.mean(y[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(y) else 0 for i in range(nf)])
json.dump([round(float(v), 3) for v in np.clip(rms / np.percentile(rms[rms > 0], 95), 0, 1)], open(os.path.join(H, "env.json"), "w"))
# word timings: Whisper words on each placed clip, mapped onto the script's own words (so captions match the script)
from transformers import pipeline
asr = pipeline("automatic-speech-recognition", model="openai/whisper-small.en", device="cpu")
def nm(w): return {"oh": "o", "denars": "dinars", "an": "on"}.get(re.sub(r"[^a-z0-9']", "", w.lower()), re.sub(r"[^a-z0-9']", "", w.lower()))
words = []
for s in segs:
    x = clips[s["id"]]; a16 = np.interp(np.arange(0, len(x) / SR, 1 / 16000), np.arange(len(x)) / SR, x).astype(np.float32)
    ch = asr({"raw": a16, "sampling_rate": 16000}, return_timestamps="word")["chunks"]
    sw = s["text"].split(); hw = [nm(c["text"]) for c in ch]
    sm = difflib.SequenceMatcher(None, [nm(w) for w in sw], hw, autojunk=False)
    m = {i + k: j + k for i, j, n in sm.get_matching_blocks() for k in range(n)}
    tm = [None] * len(sw)
    for i in m: tm[i] = list(ch[m[i]]["timestamp"])
    dur = len(x) / SR; known = [i for i in range(len(sw)) if tm[i]]
    for i in range(len(sw)):          # fill unmatched words between neighbours
        if tm[i]: continue
        p = max([k for k in known if k < i], default=None); n = min([k for k in known if k > i], default=None)
        a0 = tm[p][1] if p is not None else 0.0; b0 = tm[n][0] if n is not None else dur
        cnt = (n if n is not None else len(sw)) - (p if p is not None else -1) - 1; pos = i - (p if p is not None else -1) - 1
        tm[i] = [a0 + (b0 - a0) * pos / cnt, a0 + (b0 - a0) * (pos + 1) / cnt]
    for w, (a0, b0) in zip(sw, tm): words.append([w, round(s["start"] + a0, 3), round(s["start"] + (b0 if b0 else a0 + .2), 3), s["who"]])
json.dump(words, open(os.path.join(H, "words.json"), "w"))
print("total", round(total, 2), "s =", nf, "frames;", len(words), "words")
for s in segs: print(f'{s["id"]:4s} {s["who"]:2s} {s["start"]:6.2f}-{s["end"]:6.2f}')

json.dump([w[:3] for w in words], open(os.path.join(H, "words-captions.json"), "w"))
