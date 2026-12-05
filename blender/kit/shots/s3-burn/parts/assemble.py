"""Builds shots/s3-burn/s3-burn.py from the Story 1 scene's shared parts plus the Story 3 parts in this folder."""
import os
S1 = "/home/user/Blender Kit/shots/s1-full/s1-full.py"; H = os.path.dirname(os.path.abspath(__file__))
L = open(S1).read().split("\n")
def ln(a, b): return "\n".join(L[a - 1:b])
def part(n): return open(os.path.join(H, n)).read()
head = ln(7, 1131).replace("shots/s1-full/env.json", "shots/s3-burn/env.json").replace(
    'TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s3-burn/env.json"))), "textures")',
    'TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s3-burn/env.json"))), "..", "s1-full", "textures")   # shared with Story 1')
doc = '''"""Story 3, Burn My Body and Scatter Me: the whole vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: Sahih al-Bukhari and Sahih Muslim (al-Humaydi, al-Jam' bayn al-Sahihayn, no. 1775). The body is never shown; Allah is never shown or voiced.
Characters, camera, light field and visibility come from Story 1 (shots/s1-full/s1-full.py); sets, shots and acting are new.
Times are absolute seconds of the narration (shots/s3-burn/words.json). --arg start=F renders from absolute frame F (chunks).
"""'''
cam = ln(1587, 1665).replace('ORIG = {"road": R, "room": RM, "door": D, "map": MP}\n', "").replace("if 36.1 <= t0 < 37.0:", "if t0 in FREEZE:")
views = ln(1791, 1851)
lf = ln(1899, 1953)
lightdef = ln(1966, 1971)
tail = ln(2005, 2070)
fin = 'sb.finish(bloom=0.45, vignette=0.38, grain=0.02, haze=0.25, haze_color="#8A8C94", haze_start=9.0, haze_depth=70.0, paint=5)\n'
palmdef = ln(1228, 1250)
out = "\n".join([doc, head, palmdef, part("A_sets.py"), part("B_shots.py"), cam, part("C_acting.py"), views, lf, part("D_light.py"), lightdef,
                 part("E_lights.py"), tail, fin])
open("/home/user/Blender Kit/shots/s3-burn/s3-burn.py", "w").write(out)
print(len(out.split("\n")), "lines")
