"""Builds shots/s5-sabbath/s5-sabbath.py from the Story 1 scene's shared parts plus the Story 4 parts in this folder."""
import os
S1 = "/home/user/Blender Kit/shots/s1-full/s1-full.py"; H = os.path.dirname(os.path.abspath(__file__))
L = open(S1).read().split("\n")
def ln(a, b): return "\n".join(L[a - 1:b])
def part(n): return open(os.path.join(H, n)).read()
head = ln(7, 1131).replace("shots/s1-full/env.json", "shots/s5-sabbath/env.json").replace(
    'TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s5-sabbath/env.json"))), "textures")',
    'TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s5-sabbath/env.json"))), "..", "s1-full", "textures")   # shared with Story 1')
doc = '''"""Story 5, The Village That Woke Up as Apes: the whole vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: Qur'an, al-A'raf 7:163-166, with Ibn 'Abbas's account (Tafsir al-Tabari). The apes are dark silhouettes only.
Characters, camera, light field and visibility come from Story 1 (shots/s1-full/s1-full.py); sets, shots and acting are new.
Times are absolute seconds of the narration (shots/s5-sabbath/words.json). --arg start=F renders from absolute frame F (chunks).
"""'''
cam = ln(1587, 1665).replace('ORIG = {"road": R, "room": RM, "door": D, "map": MP}\n', "").replace("if 36.1 <= t0 < 37.0:", "if t0 in FREEZE:")
cam = cam.replace("    CAM.data.lens = lens\n", "    CAM.data.lens = lens\n    CAMV[fr] = (tuple(cp), tuple(ap), lens)\n", 1)
assert "CAMV[fr]" in cam
cam = "CAMV = {}\n" + cam
audit = open("/home/user/Blender Kit/shots/helpers/flat_audit_snippet.py").read()
views = ln(1791, 1851)
lf = ln(1899, 1953)
lightdef = ln(1966, 1971)
tail = ln(2005, 2070)
fin = 'sb.finish(bloom=0.45, vignette=0.38, grain=0.02, haze=0.25, haze_color="#C8C4BC", haze_start=9.0, haze_depth=70.0, paint=5)\n'
palmdef = ln(1228, 1250)
out = "\n".join([doc, head, palmdef, part("A_sets.py"), part("B_shots.py"), cam, part("C_acting.py"), views, audit, lf, part("D_light.py"), lightdef,
                 part("E_lights.py"), tail, fin])
exec(open("/home/user/Blender Kit/shots/bare_patch.py").read())
out = bare(out)
open("/home/user/Blender Kit/shots/s5-sabbath/s5-sabbath.py", "w").write(out)
print(len(out.split("\n")), "lines")
