"""Builds shots/s4-qarun/s4-qarun.py from the Story 1 scene's shared parts plus the Story 4 parts in this folder."""
import os
S1 = "/home/user/Blender Kit/shots/s1-full/s1-full.py"; H = os.path.dirname(os.path.abspath(__file__))
L = open(S1).read().split("\n")
def ln(a, b): return "\n".join(L[a - 1:b])
def part(n): return open(os.path.join(H, n)).read()
head = ln(7, 1131).replace("shots/s1-full/env.json", "shots/s4-qarun/env.json").replace(
    'TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s4-qarun/env.json"))), "textures")',
    'TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s4-qarun/env.json"))), "..", "s1-full", "textures")   # shared with Story 1')
doc = '''"""Story 4, The Richest Man Alive: the whole vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: Qur'an, al-Qasas 28:76-82. Musa is never shown. Characters, camera, light field and visibility come from Story 1
(shots/s1-full/s1-full.py); sets, shots and acting are new. Times are absolute seconds of the narration (shots/s4-qarun/words.json).
--arg start=F renders from absolute frame F (chunks).
"""'''
cam = ln(1587, 1665).replace('ORIG = {"road": R, "room": RM, "door": D, "map": MP}\n', "").replace("if 36.1 <= t0 < 37.0:", "if t0 in FREEZE:")
cam = cam.replace("    CAM.location, AIM.location = cp, ap\n", """    for st_, amp_ in SHAKES:                       # impact: a hard shake that dies away
        d_ = (fr - q(st_)) / FPS
        if 0 <= d_ < 1.2 and SF[i] <= q(st_):
            kk_ = amp_ * math.exp(-d_ / 0.28)
            cp = tuple(Vector(cp) + rgt * kk_ * math.sin(d_ * 71.0) + upv * kk_ * 0.8 * math.cos(d_ * 83.0))
    CAM.location, AIM.location = cp, ap
""", 1)
cam = cam.replace("    CAM.data.lens = lens\n", """    for pt_, pf_ in PUNCHES:                       # snap punch-in on a key word, held to the end of the shot
        if SF[i] <= q(pt_) <= fr:
            lens = lens * pf_
    CAM.data.lens = lens
""", 1)
assert "SHAKES" in cam and "PUNCHES" in cam
cam = cam.replace("    CAM.data.lens = lens\n", "    CAM.data.lens = lens\n    CAMV[fr] = (tuple(cp), tuple(ap), lens)\n", 1)
assert "CAMV[fr]" in cam
cam = "CAMV = {}\n" + cam
audit = open("/home/user/Blender Kit/shots/helpers/flat_audit_snippet.py").read()
views = ln(1791, 1851).replace("((f0 - 1) / FPS, prev / FPS)", "(T(f0), T(prev + 1))")
assert "T(prev + 1)" in views
lf = ln(1899, 1953)
lightdef = ln(1966, 1971)
tail = ln(2005, 2070)
import json as _j
_o = {x["id"]: x for x in _j.load(open(os.path.join(H, "..", "v1-original", "segments.json")))}
_n = {x["id"]: x for x in _j.load(open(os.path.join(H, "..", "segments.json")))}
_A = [(0.0, 0.0), (_o["N2"]["start"], _n["N2"]["start"])]
for _k in ("N2", "N3", "N4", "Q1", "N5", "C1", "N6", "N7", "N8"):
    _A += [(_o[_k]["start"], _n[_k]["start"]), (_o[_k]["end"], _n[_k]["end"])]
_A = sorted(set(_A)) + [(57.14, _n["N8"]["end"] + 0.6)]
warp = f"""
# ================================================================ the new (viral) voice: the old timeline warped line by line onto it
WARP = {[(round(x, 3), round(y, 3)) for x, y in _A]}


def _pw(t, src, dst):
    if t <= src[0]:
        return dst[0] + (t - src[0])
    for i_ in range(1, len(src)):
        if t <= src[i_]:
            u_ = (t - src[i_ - 1]) / max(1e-9, src[i_] - src[i_ - 1])
            return dst[i_ - 1] + u_ * (dst[i_] - dst[i_ - 1])
    return dst[-1] + (t - src[-1])


def W(t):            # old seconds -> new seconds
    return _pw(t, [x for x, _ in WARP], [y for _, y in WARP])


def O(t):            # new seconds (the new voice) -> old seconds (what the scene is written in)
    return _pw(t, [y for _, y in WARP], [x for x, _ in WARP])


def q(t):            # absolute frame of a time (old seconds)
    return int(round(W(t) * FPS)) + 1


def T(fr_abs):       # old seconds at an absolute frame
    return O((fr_abs - 1) / FPS)
"""
fin = 'sb.finish(bloom=0.45, vignette=0.38, grain=0.02, haze=0.25, haze_color="#D8C4A4", haze_start=9.0, haze_depth=70.0, paint=5)\n'
palmdef = ln(1228, 1250)
out = "\n".join([doc, head, warp, palmdef, part("A_sets.py"), part("B_shots.py"), cam, part("C_acting.py"), views, audit, lf, part("D_light.py"), lightdef,
                 part("E_lights.py"), tail, fin])
exec(open("/home/user/Blender Kit/shots/bare_patch.py").read())
out = bare(out)
open("/home/user/Blender Kit/shots/s4-qarun/s4-qarun.py", "w").write(out)
print(len(out.split("\n")), "lines")
