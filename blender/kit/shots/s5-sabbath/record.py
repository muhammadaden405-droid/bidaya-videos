"""Story 2 voice: one Gemini TTS request per voice (lines joined by <long pause>), takes cached in vo/takes/.
Key read from a private file outside the repo (argv[1]); never stored here. Usage: python3 record.py KEYFILE [N M1 M2 M3]"""
import base64, json, os, sys, time, urllib.request, urllib.error, wave
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(H, "s5_lines.json")))
TAKES = os.path.join(H, "vo/takes"); SR = 24000
key = open(sys.argv[1]).read().strip()
def tts(who):
    ls = [l for l in D["lines"] if l[1] == who]; parts = []
    for i, l in enumerate(ls):
        parts.append({"text": l[2] + (" <long pause>" if i < len(ls) - 1 else ""),
                      "speechMetadata": {"style": D["base"][who] + " " + l[3]}})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": D["voices"][who]}}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{D['model']}:generateContent",
                                 json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
    try: r = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e: raise SystemExit(f"{who}: HTTP {e.code} {e.read()[:600].decode()}")
    print(who, "usage", r.get("usageMetadata"))
    return np.frombuffer(base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]), np.int16)
for who in sys.argv[2:] or ["N", "W"]:
    p = os.path.join(TAKES, who + ".wav")
    if os.path.exists(p): print("cached", who); continue
    x = tts(who); w = wave.open(p, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes()); w.close()
    print("recorded", who, round(len(x) / SR, 1), "s")
