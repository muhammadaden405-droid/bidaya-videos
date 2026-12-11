"""The sound layer for Story 5 from real CC0 recordings only (Freesound via the LAION freesound dataset; list in sfx/SOURCES.txt).
No music, no static room tone. Clips chosen with the listening models (AudioSet classifier + CLAP) and laid on the words they serve.
usage: python3 sfx_s5.py <clip dir> [<story 1 clip dir>]  -> sfx-layer.wav (48 kHz mono)"""
import json, os, subprocess, sys, wave
import numpy as np

SR = 48000
DUR = len(json.load(open("env.json"))) / 30
N = int(SR * DUR)
DIRS = sys.argv[1:] or ["sfx"]
rng = np.random.default_rng(7)
out = np.zeros(N)


def load(fid):
    p = next(os.path.join(d, f"{fid}.flac") for d in DIRS if os.path.exists(os.path.join(d, f"{fid}.flac")))
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).astype(float)


def rms(x): return float(np.sqrt((x ** 2).mean()) + 1e-9)
def seg(x, a, b): return x[int(a * SR): int(b * SR)].copy()
def norm(x, peak=1.0): return x / (np.abs(x).max() + 1e-9) * peak


def fade(x, a=0.01, b=0.05):
    x = x.copy(); na, nb = min(len(x), int(a * SR)), min(len(x), int(b * SR))
    if na: x[:na] *= np.linspace(0, 1, na)
    if nb: x[-nb:] *= np.linspace(1, 0, nb)
    return x


# the viral cut: every time below is written against the first cut's narration and mapped onto the new voice (tmap.json)
import bisect
_TM = json.load(open("tmap.json")); _TO, _TN = [p_[0] for p_ in _TM], [p_[1] for p_ in _TM]


def M(t):
    if t >= DUR - 1e-6: return DUR                       # "the end" stays the end
    i_ = max(1, min(len(_TO) - 1, bisect.bisect_right(_TO, t)))
    return _TN[i_ - 1] + (t - _TO[i_ - 1]) * (_TN[i_] - _TN[i_ - 1]) / (_TO[i_] - _TO[i_ - 1])


def add_new(t, sig, gain):                               # t in the new voice's seconds
    i = int(t * SR); j = min(N, i + len(sig))
    if j > i: out[i:j] += sig[: j - i] * gain


def add(t, sig, gain):
    add_new(M(t), sig, gain)


def hit_at(t_hit, x, gain, pk=None):
    p = int(np.argmax(np.abs(x))) if pk is None else int(pk * SR)
    add_new(max(0.0, M(t_hit) - p / SR), x, gain)


def lowpass(x, hz):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / hz) ** 4)
    return np.fft.irfft(X, len(x))


def loudest(x, length):
    """the loudest stretch of a long recording"""
    w = int(length * SR); e = np.convolve(x ** 2, np.ones(w), "valid")[:: SR // 20]
    i = int(np.argmax(e)) * (SR // 20)
    return x[i: i + w].copy()


def steady(x, length):
    """the loudest stretch of a recording that has no spikes (peak under 4x its level): a clean, even sound"""
    w, hop = int(length * SR), SR // 20
    best, bi = -1.0, 0
    for i in range(0, len(x) - w, hop):
        y = x[i: i + w]; r = rms(y)
        if np.abs(y).max() < 4.0 * r and r > best:
            best, bi = r, i
    return x[bi: bi + w].copy()


def bed(x, t0, t1, f=0.5):
    t0, t1 = M(t0), M(t1)
    n = int((t1 - t0) * SR); x = x / rms(x)
    while len(x) < n + SR:
        x = np.concatenate([x, x])
    off = rng.integers(0, max(1, len(x) - n)); y = x[off: off + n].copy()
    k = min(int(f * SR), n // 2); y[:k] *= np.linspace(0, 1, k); y[-k:] *= np.linspace(1, 0, k)
    full = np.zeros(N); i = int(t0 * SR); full[i: i + len(y)] = y[: N - i]
    return full


# ------------------------------------------------------------------ the shared short-video layer (clean clips only: 147583 and 186374/246446 were clipped)
BOOM_A = fade(norm(lowpass(seg(load(535554), 0, 2.4), 900)), 0.002, 1.2)
BOOM_B = fade(norm(seg(load(535554), 0, 1.7)), 0.002, 0.9)
RISE = norm(load(402818)); RISE_PK = int(np.argmax(np.convolve(RISE ** 2, np.ones(2400), "same")))
WH = [fade(norm(load(i)), 0.003, 0.2) for i in (449989, 402245)]
DEEP = fade(norm(lowpass(seg(load(449989), 0, 2.5), 1800)), 0.01, 0.6)
BEAT = fade(norm(lowpass(load(390429), 1800)), 0.001, 0.1)
POP = fade(norm(load(541993)), 0.001, 0.1)


def riser(t_hit, length, gain):
    s = RISE[max(0, RISE_PK - int(length * SR)): RISE_PK].copy(); s *= np.linspace(0, 1, len(s)) ** 2
    add_new(M(t_hit) - len(s) / SR, fade(s, 0.05, 0.02), gain)


def place(t0, t1, x, gain, fi=0.3, fo=0.5):
    """a clean stretch of x laid from t0 to t1"""
    add_new(M(t0), fade(norm(steady(x, M(t1) - M(t0))), fi, fo), gain)



def steps(t0, t1, every, gain, jitter=0.03):
    t_ = t0; k = 0
    while t_ < t1:
        add(t_ + rng.uniform(-jitter, jitter), STEP[k % len(STEP)], gain * rng.uniform(0.8, 1.1)); t_ += every; k += 1


def scatter(t0, t1, n, clips, gain):
    for t_ in np.sort(rng.uniform(t0, t1, n)):
        add(t_, clips[rng.integers(len(clips))], gain * rng.uniform(0.4, 1.0))


STEP = [fade(norm(load(i)), 0.002, 0.08) for i in (504219, 504224, 504338, 487866, 487867)]
CREAK = [fade(norm(load(i)), 0.01, 0.1) for i in (504068, 504094)]
DAWN = load(518670)                                              # a dawn chorus with the sea far off
WIND = load(337692)
WAVES = load(392645)
GULLS = load(537854)
SPL = [fade(norm(load(i)), 0.002, 0.1) for i in (478705, 398038)]
SPLASHES = load(482852)
DIG = load(487077)
CROWD = load(480723)
CRICKETS = load(245834)
TORCH = lowpass(load(484338), 3000)
BOLT = fade(norm(loudest(load(391794), 0.9)), 0.005, 0.15)
LATCH = fade(norm(load(213404)), 0.002, 0.1)
GATE = norm(load(483163))

# ------------------------------------------------------------------ dawn in the town: birds, the sea far off; a man climbs a ladder
out += 0.016 * bed(DAWN, 0.0, 8.15, 0.3)
out += 0.012 * bed(WIND, 0.0, 8.15, 0.3)
hit_at(0.30, BOOM_A, 0.20)                                       # the hook
hit_at(0.30, DEEP, 0.06)
for k, t_ in enumerate(np.arange(4.35, 6.1, 0.3)):               # the ladder creaks under him
    add(t_, seg(CREAK[k % 2], 0, 0.5) * np.linspace(1, 0, int(0.5 * SR)), 0.05)
hit_at(6.6, DEEP, 0.07)                                          # he looks down
# ------------------------------------------------------------------ the town by the sea
hit_at(8.1, WH[1], 0.06)
out += 0.021 * bed(WAVES, 8.1, 33.5, 0.5)
out += 0.010 * bed(GULLS, 8.1, 23.2, 0.8)
hit_at(14.5, WH[0], 0.05)                                         # the Sabbath: the fish come up to the surface
scatter(14.6, 18.9, 26, SPL, 0.06)
place(15.0, 18.9, SPLASHES, 0.05, 0.4, 0.4)
hit_at(18.95, DEEP, 0.05)                                         # every other day: none
hit_at(21.3, WH[1], 0.05)                                         # the trick
place(23.3, 26.0, DIG, 0.10, 0.2, 0.4)                             # Friday: they dig the channels
hit_at(26.05, WH[0], 0.05)
place(26.1, 29.0, SPLASHES, 0.06, 0.4, 0.4)                       # Saturday: the fish swim in and are trapped
scatter(26.2, 28.9, 10, SPL, 0.04)
for k, t_ in enumerate(np.arange(29.6, 31.0, 0.3)):               # after the Sabbath: into the baskets
    add(t_, SPL[k % 2], 0.05)
hit_at(31.1, DEEP, 0.06)                                          # as if they had never fished on the Sabbath
# ------------------------------------------------------------------ the town by day: the warners and the others
hit_at(33.45, WH[1], 0.06)
out += 0.014 * bed(CROWD, 33.45, 44.4, 0.4)
out += 0.010 * bed(WIND, 33.45, 44.4, 0.4)
# ------------------------------------------------------------------ night: crickets and torches; the gate shut and bolted
hit_at(44.4, WH[0], 0.05)
out += 0.020 * bed(CRICKETS, 44.4, 48.75, 0.3)
out += 0.012 * bed(TORCH, 44.4, 48.75, 0.3)
add(45.6, fade(seg(GATE, 0, 1.2), 0.05, 0.3), 0.06)
hit_at(46.6, BOOM_B, 0.06)
hit_at(47.38, BOLT, 0.10)
# ------------------------------------------------------------------ the freeze
riser(48.75, 1.0, 0.08)
hit_at(48.75, BOOM_A, 0.22)
hit_at(48.75, POP, 0.05)
tb = 49.1
while tb < 50.8:
    hit_at(tb, BEAT, 0.18); hit_at(tb + 0.24, BEAT, 0.11); tb += 0.75
# ------------------------------------------------------------------ dawn: he looks down; they were apes
out += 0.015 * bed(DAWN, 51.0, DUR, 0.5)
out += 0.010 * bed(WIND, 51.0, DUR, 0.5)
riser(52.55, 0.9, 0.06)
hit_at(52.55, BOOM_A, 0.18)
hit_at(52.55, DEEP, 0.07)
hit_at(55.2, LATCH, 0.06)                                         # they draw the bolt and open the gate
hit_at(55.25, BOLT, 0.07)
add(55.3, fade(seg(GATE, 0, 1.4), 0.05, 0.4), 0.07)
steps(55.45, 56.1, 0.3, 0.04)
hit_at(59.3, DEEP, 0.05)                                          # they smell their clothes and weep
hit_at(64.3, DEEP, 0.05)                                          # they nod: yes
hit_at(67.2, BOOM_B, 0.10)                                        # "Be apes, despised"
hit_at(67.2, DEEP, 0.07)
riser(DUR, 1.3, 0.05)                                             # leads into the hook when it loops

y = out / max(1.0, np.abs(out).max() / 0.98)
with wave.open("sfx-layer.wav", "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((y * 32767).astype(np.int16).tobytes())
print("ok", round(DUR, 2), "s peak", round(float(np.abs(out).max()), 3))
