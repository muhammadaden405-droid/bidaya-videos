"""Story 5, The Village That Woke Up as Apes: the whole vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: Qur'an, al-A'raf 7:163-166, with Ibn 'Abbas's account (Tafsir al-Tabari). The apes are dark silhouettes only.
Characters, camera, light field and visibility come from Story 1 (shots/s1-full/s1-full.py); sets, shots and acting are new.
Times are absolute seconds of the narration (shots/s5-sabbath/words.json). --arg start=F renders from absolute frame F (chunks).
"""
import json
import math
import os
import random

import bpy
from mathutils import Quaternion, Vector
import blender_kit as kit
import style_blocks as sb

a = kit.args()
FPS, N = a.fps, a.frames
START = a.get("start", 1, int)
OFF = START - 1
A0, A1 = START - 2, START + N + 1                  # absolute frames this run needs keys for (with a margin)
ENV = json.load(open(a.get("env", "shots/s5-sabbath/env.json")))
random.seed(11)


TMAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s5-sabbath/env.json"))), "tmap.json")))
_TO, _TN = [p_[0] for p_ in TMAP], [p_[1] for p_ in TMAP]


def _pw(x, xs, ys):
    import bisect
    i_ = max(1, min(len(xs) - 1, bisect.bisect_right(xs, x)))
    return ys[i_ - 1] + (x - xs[i_ - 1]) * (ys[i_] - ys[i_ - 1]) / (xs[i_] - xs[i_ - 1])


def NT(t_new):       # a time in the NEW voice -> script time (use it for anything written against the new narration)
    return _pw(t_new, _TN, _TO)


def q(t):            # absolute frame of a (script) time
    return int(round(_pw(t, _TO, _TN) * FPS)) + 1


def L(fr_abs):       # local frame of an absolute frame
    return fr_abs - OFF


def T(fr_abs):
    return _pw((fr_abs - 1) / FPS, _TN, _TO)


def run(t0, t1, step=1):
    """absolute frames inside [t0, t1] that this run needs"""
    return range(max(q(t0), A0), min(q(t1), A1) + 1, step)


def env(fr_abs):
    i = fr_abs - 1
    return ENV[i] if 0 <= i < len(ENV) else 0.0


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(p, q_, u):
    return tuple(x + (y - x) * u for x, y in zip(p, q_))


kit.setup(view="Standard", bloom=0, motion_blur=0, world="#F6D8A8")
sc = bpy.context.scene

REAL_ON = True
# ================================================================ materials and shapes
_mats = {}


def flat(color, name=None, strength=1.0):
    k = (color, strength)
    if k not in _mats:
        _mats[k] = sb.emit_mat(color, strength, name or "Flat")
        _mats[k]["kcol"], _mats[k]["kimg"], _mats[k]["ktile"] = color, "", 2.0
    return _mats[k]


BLENDED_MATS = set()


def _blend(mat):
    BLENDED_MATS.add(mat.name)
    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    else:
        mat.blend_method = "BLEND"


def _new(name):
    mat = bpy.data.materials.new(sb.nm(name))
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return mat, nt


def _math(nt, op, a_, b_=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for k, v in ((0, a_), (1, b_)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def _finish_glow(nt, alpha_sock, color, strength):
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = kit.rgb(color)
    em.inputs["Strength"].default_value = strength
    tr, mix, out = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(alpha_sock, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return em


def soft_glow(color, strength, name, power=1.8, alpha=1.0):
    """soft elliptical glow card (UV). Returns (material, emission node)."""
    mat, nt = _new(name)
    tc, sp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sp.inputs[0])
    dx = _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", sp.outputs["X"], 2.0), 1.0)
    dy = _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", sp.outputs["Y"], 2.0), 1.0)
    d = _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", dx, dx), _math(nt, "MULTIPLY", dy, dy)))
    al = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, d, clamp=True), power), alpha, clamp=True)
    em = _finish_glow(nt, al, color, strength)
    _blend(mat)
    return mat, em


def column_glow(color, strength, name, side_power=1.6, alpha=1.0):
    """a soft standing column of light: soft sides, rounded top, fading into the ground at the base"""
    mat, nt = _new(name)
    tc, sp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sp.inputs[0])
    hx = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", sp.outputs["X"], 2.0), 1.0)), clamp=True), side_power)
    top = _math(nt, "POWER", _math(nt, "SINE", _math(nt, "MULTIPLY", sp.outputs["Y"], math.pi)), 0.55)
    base = _math(nt, "MULTIPLY", sp.outputs["Y"], 5.0, clamp=True)
    v = _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", top, _math(nt, "MULTIPLY", _math(nt, "LESS_THAN", sp.outputs["Y"], 0.5), base)), _math(nt, "MINIMUM", base, 1.0))
    al = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", hx, v), alpha, clamp=True)
    em = _finish_glow(nt, al, color, strength)
    _blend(mat)
    return mat, em


def vgrad_mat(name, c0, c1, p1=0.6):
    """flat card whose colour runs from c0 (bottom) to c1 (top, reached at UV height p1)"""
    mat, nt = _new(name)
    tc, sp, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0.0, kit.rgb(c0)
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = p1, kit.rgb(c1)
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["UV"], sp.inputs[0]); nt.links.new(sp.outputs["Y"], rp.inputs[0])
    nt.links.new(rp.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat


def _hexf(col, f):
    c = col.lstrip("#")
    return "#" + "".join(f"{max(0, min(255, int(int(c[i:i + 2], 16) * f))):02X}" for i in (0, 2, 4))


_tex = {}


TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s5-sabbath/env.json"))), "..", "s1-full", "textures")   # shared with Story 1
# Poly Haven (CC0) colour maps and their mean brightness: the photo gives the detail, our palette colour gives the hue
TEX_MEAN = {"sand_01": 0.587, "aerial_sand": 0.562, "gravelly_sand": 0.46, "sandy_gravel": 0.646, "plastered_wall_02": 0.7,
            "red_plaster_weathered": 0.449, "old_planks_02": 0.341, "weathered_brown_planks": 0.311, "dark_wood": 0.217,
            "rough_block_wall": 0.468, "floor_bricks_02": 0.432, "mud_cracked_dry_03": 0.689}


def tex_mat(col, var=0.10, scale=2.5, grime=0.22, ripple=0.0, ripple_scale=1.0, brick=None, grain=0.0, img=None, tile=2.0, tk=0.9):
    """flat emission colour with texture: plaster/sand noise, darker base (grime), sand ripples, bricks or wood grain.
    img: a Poly Haven photo texture (tile = metres per repeat) whose light and dark, scaled by tk, are laid over the colour"""
    k = (col, var, scale, grime, ripple, ripple_scale, brick, grain, img, tile, tk)
    if k in _tex:
        return _tex[k]
    mat, nt = _new("Tex")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 8.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    v = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", nz.outputs["Fac"], 0.5), 2 * var), 1.0)
    if grime:
        sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sp.inputs[0])
        g = _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", sp.outputs["Z"], 3.0, clamp=True)), grime))
        v = _math(nt, "MULTIPLY", v, g)
    if ripple or grain:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.inputs["Scale"].default_value = ripple_scale
        wv.inputs["Distortion"].default_value = 7.0 if ripple else 3.0
        wv.inputs["Detail"].default_value = 3.0
        if grain:
            wv.bands_direction = "Z"
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        v = _math(nt, "MULTIPLY", v, _math(nt, "ADD", 1.0, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", wv.outputs["Fac"], 0.5), 2 * (ripple or grain))))
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    if brick:
        bk = nt.nodes.new("ShaderNodeTexBrick")
        bk.inputs["Color1"].default_value, bk.inputs["Color2"].default_value = kit.rgb(col), kit.rgb(_hexf(col, 0.88))
        bk.inputs["Mortar"].default_value = kit.rgb(brick[0])
        bk.inputs["Scale"].default_value, bk.inputs["Mortar Size"].default_value = brick[1], 0.015
        nt.links.new(tc.outputs["Object"], bk.inputs["Vector"])
        nt.links.new(bk.outputs["Color"], em.inputs["Color"])
    elif img:
        it = nt.nodes.new("ShaderNodeTexImage")
        it.image = bpy.data.images.load(os.path.join(TEX_DIR, img + ".jpg"), check_existing=True)
        it.projection, it.projection_blend = "BOX", 0.25
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0 / tile,) * 3
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], it.inputs["Vector"])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(it.outputs["Color"], bw.inputs[0])
        f = _math(nt, "ADD", 1.0 - tk, _math(nt, "MULTIPLY", bw.outputs[0], tk / TEX_MEAN[img.replace("_soft", "")]))
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[6].default_value = kit.rgb(col)
        cmb = nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            nt.links.new(f, cmb.inputs[i])
        nt.links.new(cmb.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = kit.rgb(col)
    nt.links.new(v, em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    mat["kcol"], mat["kimg"], mat["ktile"] = col, img or "", tile
    _tex[k] = mat
    return mat


def box(name, x0, y0, z0, x1, y1, z1, col, shade=(1.0, 1.12, 0.8, 1.22, 0.9), **tk):
    """a box whose faces are shaded by hand (front -Y, +X side, -X side, top, back): flat colour that still reads as 3D"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6)]
    ob = sb.mesh_obj(name, v, faces)
    for f in ((1.0,) * 5 if REAL_ON else shade):
        ob.data.materials.append(tex_mat(_hexf(col, f), **tk))
    for i, poly in enumerate(ob.data.polygons):
        poly.material_index = i
    return ob


AO_M = None


def house(name, x, y, w, d, h, col, yaw=0.0, door="#5A3A22", windows=1, glow=False, vigas=True, shade=(1.0, 1.12, 0.8, 1.22, 0.9), ao=True,
          img="plastered_wall_02"):
    """a flat-roofed mud-brick house: plaster box, parapet, beam ends, a door and small windows, a soft contact shadow"""
    global AO_M
    root = kit.empty((x, y, 0), name)
    root.rotation_euler = (0, 0, yaw)
    parts = [box(name + "Body", -w / 2, -d / 2, 0, w / 2, d / 2, h, col, shade, img=img + "_soft", tile=2.6, tk=0.5),
             box(name + "Lip", -w / 2 - 0.06, -d / 2 - 0.06, h, w / 2 + 0.06, d / 2 + 0.06, h + 0.14, _hexf(col, 1.04), shade, grime=0.0, img=img + "_soft", tile=2.6, tk=0.5)]
    if vigas:
        n = max(2, int(w / 0.8))
        for i in range(n):
            vx = -w / 2 + (i + 0.5) * w / n
            parts.append(box(name + f"Viga{i}", vx - 0.05, -d / 2 - 0.28, h - 0.42, vx + 0.05, -d / 2 + 0.01, h - 0.32, "#5C3E26", shade, grime=0.0, var=0.05))
    dx = random.uniform(-w * 0.25, w * 0.25)
    dh = min(1.7, h * 0.55)
    parts.append(box(name + "DoorFrame", dx - 0.36, -d / 2 - 0.03, 0, dx + 0.36, -d / 2 + 0.01, dh + 0.1, _hexf(col, 0.86), shade, grime=0.0))
    parts.append(box(name + "Door", dx - 0.28, -d / 2 - 0.05, 0, dx + 0.28, -d / 2 + 0.01, dh, door, shade, grime=0.0, var=0.06, img="weathered_brown_planks_soft", tile=1.2, tk=0.5))
    for i in range(windows):
        wx = random.uniform(-w / 2 + 0.4, w / 2 - 0.4)
        if abs(wx - dx) < 0.6:
            continue
        wz = h * 0.62
        wc = "#FFC870" if glow else "#2E1E14"
        parts.append(box(name + f"Win{i}", wx - 0.17, -d / 2 - 0.04, wz, wx + 0.17, -d / 2 + 0.01, wz + 0.3, wc, (1.0, 1.0, 1.0, 1.0, 1.0) if glow else shade, grime=0.0, var=0.02))
    for ob in parts:
        kit.parent(ob, root)
    if ao:
        if AO_M is None:
            AO_M = soft_glow("#4A2812", 0.0, "HouseAO", power=1.0, alpha=0.38)[0]
        a = card(name + "AO", w + 1.6, d + 1.6, (0, 0, 0.008), AO_M, upright=False)
        kit.parent(a, root)
    return root



def _uv(ob):
    me = ob.data
    uv = me.uv_layers.new(name="UV")
    for i, li in enumerate(me.loops):
        uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][li.vertex_index]


def card(name, w, h, loc, mat, upright=True, base=False, yaw=0.0):
    """quad. upright: XZ plane facing -Y; else flat on the ground. base: origin at the bottom edge."""
    z0 = 0.0 if base else -h / 2
    if upright:
        verts = [(-w / 2, 0, z0), (w / 2, 0, z0), (w / 2, 0, z0 + h), (-w / 2, 0, z0 + h)]
    else:
        verts = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    ob = sb.mesh_obj(name, verts, [(0, 1, 2, 3)], mat)
    _uv(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(yaw))
    return ob


def ground_poly(name, pts, z, mat):
    return sb.mesh_obj(name, [(x, y, z) for x, y in pts], [tuple(range(len(pts)))], mat)


def wall_poly(name, pts, y, mat, loc=(0, 0, 0)):
    ob = sb.mesh_obj(name, [(x, y, z) for x, z in pts], [tuple(range(len(pts)))], mat)
    ob.location = loc
    return ob


def ell(cx, cy, rx, ry, a0=0.0, a1=2 * math.pi, n=24):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + (0 if a1 - a0 >= 2 * math.pi - 1e-6 else 1))]


def face_cam(ob):
    con = ob.constraints.new("LOCKED_TRACK")
    con.target, con.lock_axis, con.track_axis = CAM, "LOCK_Z", "TRACK_NEGATIVE_Y"


CAM = kit.camera((0, -7, 4), (0, 1, 0.5), lens=35)
AIM = kit.aim(CAM)
CAM.constraints[0].use_target_z = True          # the aim's Z axis is the camera's up: lets a shot roll (dutch tilt)
AIM.rotation_mode = "QUATERNION"
DOF = kit.depth_of_field(CAM, focus=6.0, fstop=1.8)

# ================================================================ set bookkeeping and visibility
SETS = {}
_seen = set(o.name for o in bpy.data.objects)
WIN = {}             # object -> list of (t0, t1) windows (absolute seconds), intersected with its set's shots


def close_set(name):
    global _seen
    new = [o for o in bpy.data.objects if o.name not in _seen and o.type != "CAMERA" and o != AIM]
    SETS[name] = new
    _seen |= set(o.name for o in new)


def tree(root):
    out = [root]
    for c in root.children:
        out += tree(c)
    return out


def window(root, wins):
    for o in tree(root):
        WIN[o] = wins


# ================================================================ characters: 2.5D layered cut-outs that face the camera
M_RIM = flat("#FFE3B0", "Rim", 1.5)


def piece(name, pts, depth, mat, parent, rim=0.0):
    ob = sb.mesh_obj(name, [(x, depth, z) for x, z in pts], [tuple(range(len(pts)))], mat)
    kit.parent(ob, parent)
    if rim:
        r = sb.mesh_obj(name + "Rim", [(x, depth + 0.004, z + rim) for x, z in pts], [tuple(range(len(pts)))], M_RIM)
        kit.parent(r, parent)
    return ob


def curve(pts, n=5):
    """closed Catmull-Rom curve through the points: smooth, flowing outlines instead of hard corners"""
    out, m = [], len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    return out


def mirror_half(half):
    """right half from the top centre down to the bottom centre -> the whole symmetric outline"""
    return half + [(-x, z) for x, z in reversed(half[1:-1])]


ROBE_FRONT = curve(mirror_half([(0.0, 1.475), (0.07, 1.47), (0.15, 1.44), (0.222, 1.40), (0.256, 1.33), (0.262, 1.22), (0.249, 1.02),
                                (0.238, 0.86), (0.25, 0.6), (0.282, 0.32), (0.304, 0.16), (0.29, 0.11), (0.15, 0.097), (0.0, 0.095)]))
ROBE_SIDE = curve([(0.07, 1.47), (0.15, 1.40), (0.18, 1.25), (0.172, 1.0), (0.178, 0.75), (0.21, 0.37), (0.25, 0.15), (0.225, 0.1),
                   (0.0, 0.094), (-0.24, 0.1), (-0.272, 0.14), (-0.232, 0.42), (-0.2, 0.8), (-0.19, 1.1), (-0.168, 1.33), (-0.1, 1.45), (-0.02, 1.48)])
SLEEVE_R = curve([(-0.062, -0.04), (-0.048, 0.04), (0.0, 0.074), (0.054, 0.046), (0.076, -0.03), (0.086, -0.2), (0.1, -0.38), (0.11, -0.478),
                  (0.06, -0.505), (-0.02, -0.514), (-0.07, -0.49), (-0.066, -0.3), (-0.062, -0.15)])
SLEEVE_L = [(-x, z) for x, z in SLEEVE_R]
SLEEVE_SIDE = curve([(-0.07, 0.0), (-0.04, 0.062), (0.03, 0.07), (0.07, 0.01), (0.076, -0.25), (0.092, -0.465), (0.05, -0.51),
                     (-0.04, -0.515), (-0.086, -0.48), (-0.076, -0.25)])


# ---------------------------------------------------------------- approved designs: face C, hand C, feet D (sketch-parts.png, sketch-feet.png)
FACE_EGG = curve(mirror_half([(0.0, 0.13), (0.085, 0.115), (0.118, 0.04), (0.112, -0.05), (0.085, -0.115), (0.045, -0.15), (0.0, -0.158)]))
BRIM_SHADE = curve([(-0.118, 0.06), (0.0, 0.07), (0.12, 0.06), (0.118, 0.005), (0.06, 0.018), (0.0, 0.03), (-0.06, 0.018), (-0.118, 0.005)], 6)
NOSE = curve([(0.0, 0.02), (0.016, -0.02), (0.022, -0.042), (0.0, -0.05), (-0.018, -0.044), (-0.006, -0.02)], 5)
BEARD_SHORT = curve(mirror_half([(0.0, -0.075), (0.06, -0.06), (0.105, -0.03), (0.118, -0.02), (0.114, -0.09), (0.095, -0.135), (0.07, -0.16),
                                 (0.055, -0.18), (0.035, -0.175), (0.02, -0.2), (0.0, -0.19)]), 6)
BEARD_LONG = curve(mirror_half([(0.0, -0.075), (0.06, -0.06), (0.105, -0.03), (0.118, -0.02), (0.114, -0.11), (0.098, -0.2), (0.075, -0.27),
                                (0.06, -0.31), (0.042, -0.3), (0.03, -0.35), (0.014, -0.335), (0.0, -0.37)]), 6)
MOUSTACHE = curve(mirror_half([(0.0, -0.048), (0.035, -0.05), (0.07, -0.068), (0.078, -0.09), (0.05, -0.08), (0.0, -0.072)]), 5)
MOUTH_SHAPE = [(x, z + 0.096) for x, z in curve(mirror_half([(0.0, -0.085), (0.024, -0.087), (0.03, -0.095), (0.018, -0.106), (0.0, -0.108)]), 5)]
LIP_LINE = [(x, z + 0.096) for x, z in curve(mirror_half([(0.0, -0.1), (0.018, -0.101), (0.02, -0.104), (0.0, -0.106)]), 4)]


# ---------------------------------------------------------------- approved: outfit B drape, broader sloped shoulders, arms at the sides, hand L
ROBE_DRAPE = curve(mirror_half([(0.0, 1.475), (0.07, 1.47), (0.15, 1.45), (0.212, 1.415), (0.248, 1.36), (0.262, 1.27), (0.258, 1.1),
                                (0.238, 0.86), (0.252, 0.6), (0.286, 0.32), (0.31, 0.15), (0.296, 0.105), (0.24, 0.092), (0.19, 0.1),
                                (0.13, 0.09), (0.07, 0.098), (0.0, 0.092)]))
SLEEVE_HANG = curve([(-0.085, 0.05), (-0.035, 0.03), (0.01, 0.0), (0.035, -0.05), (0.048, -0.14), (0.062, -0.34), (0.085, -0.5), (0.09, -0.57),
                     (0.045, -0.6), (-0.03, -0.61), (-0.075, -0.585), (-0.07, -0.4), (-0.075, -0.2), (-0.085, -0.05)], 6)
CUFF_HANG = curve([(-0.075, -0.555), (0.088, -0.54), (0.09, -0.57), (0.045, -0.6), (-0.03, -0.61), (-0.075, -0.585)], 4)
SLEEVE_JOINT = [(0.068 * math.cos(math.radians(a)), 0.068 * math.sin(math.radians(a))) for a in range(-25, 206, 15)] + \
    curve([(-0.07, -0.04), (-0.045, -0.145), (-0.038, -0.345), (-0.043, -0.53), (0.002, -0.555), (0.077, -0.545), (0.122, -0.515),
           (0.117, -0.445), (0.094, -0.285), (0.08, -0.085), (0.07, -0.035)], 5)[:-4]
def _arc(r, a0, a1, step=15):
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(a0, a1 + 1, step)]


# upper sleeve (shoulder joint at 0,0) and forearm sleeve (elbow joint at 0,0): each starts in a round cap centred on its joint,
# so the arm bends and lifts as one piece of cloth
UPPER_SLV = _arc(0.068, -25, 205) + [(-0.068, -0.06), (-0.06, -0.17), (-0.056, -0.3), (-0.05, -0.34), (0.092, -0.34), (0.098, -0.3),
                                     (0.085, -0.17), (0.07, -0.05)]
ELBOW = (0.021, -0.29)
FORE_SLV = _arc(0.077, -10, 190) + curve([(-0.076, -0.04), (-0.074, -0.15), (-0.08, -0.235), (-0.086, -0.268), (-0.04, -0.295), (0.04, -0.29),
                                          (0.106, -0.262), (0.1, -0.2), (0.088, -0.1), (0.077, -0.03)], 4)[:-3]
FORE_CUFF = curve([(-0.083, -0.248), (0.103, -0.236), (0.106, -0.262), (0.04, -0.29), (-0.04, -0.295), (-0.086, -0.268)], 3)


def build_arm(name, pv, side, sleeve, fold_c, robe_l, cuff, skin, skin_l, sx=1.0, hand_side=None, thumb=True, rest=-5.0):
    """a cloth arm on the shoulder pivot pv: upper sleeve, a rounded elbow, forearm sleeve with the cuff, hand L. Returns the elbow pivot."""
    f = lambda pts: [(side * sx * x, z) for x, z in pts]
    piece(name + "Upper", f(UPPER_SLV), 0.0, sleeve, pv)
    piece(name + "UpperFold", f(fold(0.03, -0.07, 0.035, -0.28, 0.004, 0.01, 0.004)), -0.001, fold_c, pv)
    el = pivot(name + "Elbow", (side * sx * ELBOW[0], -0.004, ELBOW[1]), pv)
    el.rotation_euler = (0, math.radians(rest * -side), 0)        # rest: a slight natural bend in toward the body
    piece(name + "Fore", f(FORE_SLV), 0.0, sleeve, el)
    layered(name + "ForeFold", [(f(fold(0.01, -0.06, 0.035, -0.235, 0.005, 0.013, 0.006)), fold_c),
                                (f(fold(0.048, -0.08, 0.066, -0.22, 0.002, 0.005, 0.004)), robe_l), (f(FORE_CUFF), cuff)], el, -0.001)
    hs = side if hand_side is None else hand_side
    hand = [([(hs * sx * x + side * sx * 0.012, z - 0.255) for x, z in pts], c) for pts, c in hand_l_shapes(skin, skin_l, dz=0.0, thumb=thumb)]
    layered(name + "Hand", hand, el, 0.004)
    return el


HAND_L = curve([(-0.024, 0.0), (0.024, 0.0), (0.03, -0.05), (0.026, -0.1), (0.008, -0.13), (-0.012, -0.125), (-0.024, -0.09), (-0.028, -0.045)], 6)
THUMB_L = curve([(-0.026, -0.03), (-0.01, -0.035), (-0.004, -0.07), (-0.012, -0.092), (-0.026, -0.085), (-0.03, -0.055)], 5)


def fold(x0, z0, x1, z1, w0, w1, bend=0.0):
    """a soft tapered fold from (x0,z0) to (x1,z1)"""
    xm, zm = (x0 + x1) / 2 + bend, (z0 + z1) / 2
    return curve([(x0 - w0, z0), (xm - (w0 + w1) / 2, zm), (x1 - w1, z1), (x1 + w1, z1), (xm + (w0 + w1) / 2, zm), (x0 + w0, z0)], 4)


def hand_l_shapes(skin, skin_l, mirror=1, sx=1.0, dz=-0.545, hs=1.12, thumb=True, shade=None):
    """hand L: one soft mitten shape and a lighter thumb on the body side, hanging below the cuff; shadow on the right"""
    m = lambda pts: [(mirror * sx * x * hs, dz + z * hs) for x, z in pts]
    out = [(m(HAND_L), skin)]
    if shade is not None:
        out.append((shade_right(m(HAND_L), 0.006, 0.0, 0.0, -0.2), shade))
    return out + ([(m(THUMB_L), skin_l)] if thumb else [])


def clip(poly, f):
    """Sutherland-Hodgman: the part of a polygon where f(x, z) >= 0 (f linear)"""
    out = []
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        fa, fb = f(*a), f(*b)
        if fa >= 0 and fb >= 0:
            out.append(b)
        elif fa >= 0 > fb or fb >= 0 > fa:
            t = fa / (fa - fb)
            c = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out += [c, b] if fb >= 0 else [c]
    return out


def shade_right(pts, x_top, x_bot, z_top, z_bot):
    """the shadow side: everything right of the line (x_top, z_top) -> (x_bot, z_bot)"""
    return clip(pts, lambda x, z: x - (x_top + (x_bot - x_top) * (z_top - z) / (z_top - z_bot)))


def below(pts, z0):
    return clip(pts, lambda x, z: z0 - z)


TURBAN_F = curve([(-0.16, 0.035), (-0.178, 0.1), (-0.155, 0.175), (-0.09, 0.225), (0.0, 0.24), (0.09, 0.228), (0.155, 0.18), (0.18, 0.105),
                  (0.165, 0.035), (0.08, 0.052), (0.0, 0.058), (-0.08, 0.05)], 5)
TURBAN_BANDS = [curve([(-0.17, 0.09), (-0.05, 0.15), (0.09, 0.215), (0.12, 0.2), (-0.04, 0.122), (-0.168, 0.062)], 3),
                curve([(-0.12, 0.048), (0.02, 0.1), (0.168, 0.158), (0.175, 0.13), (0.03, 0.076), (-0.085, 0.042)], 3)]
TURBAN_BRIM = curve([(-0.165, 0.03), (-0.08, 0.045), (0.0, 0.052), (0.08, 0.047), (0.168, 0.03), (0.172, 0.07), (0.08, 0.085), (0.0, 0.09),
                     (-0.08, 0.083), (-0.17, 0.068)], 3)
TURBAN_TAIL = curve([(-0.13, 0.05), (-0.105, 0.0), (-0.135, -0.12), (-0.16, -0.25), (-0.2, -0.27), (-0.208, -0.15), (-0.178, 0.02)], 4)
TURBAN_S = curve([(-0.16, 0.03), (-0.178, 0.1), (-0.145, 0.18), (-0.05, 0.228), (0.05, 0.228), (0.13, 0.18), (0.162, 0.1), (0.15, 0.035),
                  (0.06, 0.05), (-0.05, 0.045)], 5)
TAIL_S = curve([(-0.15, 0.06), (-0.12, 0.02), (-0.15, -0.12), (-0.175, -0.24), (-0.215, -0.25), (-0.205, -0.12), (-0.185, 0.03)], 4)
BEARD_SIDE_L = curve([(-0.02, -0.01), (0.05, -0.045), (0.13, -0.05), (0.146, -0.12), (0.125, -0.24), (0.085, -0.33), (0.045, -0.37), (0.02, -0.3),
                      (-0.035, -0.14)], 5)
TURBAN_BACK = curve([(-0.165, 0.0), (-0.178, 0.1), (-0.155, 0.175), (-0.09, 0.225), (0.0, 0.24), (0.09, 0.228), (0.155, 0.18), (0.18, 0.105),
                     (0.168, 0.0), (0.09, 0.012), (0.0, 0.016), (-0.09, 0.012)], 5)
TURBAN_BACK_EDGE = curve([(-0.17, -0.01), (-0.08, 0.0), (0.0, 0.006), (0.08, 0.0), (0.17, -0.01), (0.175, 0.03), (0.08, 0.04), (0.0, 0.045),
                          (-0.08, 0.04), (-0.172, 0.03)], 3)
TAIL_BACK = curve([(-0.01, 0.07), (0.05, 0.06), (0.075, -0.05), (0.085, -0.2), (0.105, -0.33), (0.095, -0.4), (0.03, -0.405), (0.035, -0.3),
                   (0.03, -0.17), (0.0, -0.05)], 5)
NAPE_HAIR = curve(mirror_half([(0.0, 0.02), (0.1, 0.02), (0.108, -0.02), (0.078, -0.06), (0.04, -0.078), (0.0, -0.082)]), 5)
BACK_COLLAR = curve([(-0.13, -0.13), (-0.06, -0.12), (0.0, -0.118), (0.06, -0.12), (0.13, -0.13), (0.12, -0.17), (-0.12, -0.17)], 3)
BACK_COLLAR_LINE = curve([(-0.11, -0.122), (0.0, -0.11), (0.11, -0.122), (0.1, -0.135), (0.0, -0.126), (-0.1, -0.135)], 3)
HOOD_FULL = ell(0, 0.03, 0.21, 0.25, -0.4, math.pi + 0.4) + [(-0.27, -0.32), (0.27, -0.32)]
# the monk in profile (facing +x): a hood that hugs the head and falls into the back of the robe
HOOD_S = curve([(0.15, 0.045), (0.152, 0.095), (0.115, 0.165), (0.03, 0.208), (-0.08, 0.21), (-0.165, 0.155), (-0.198, 0.04), (-0.192, -0.1),
                (-0.184, -0.21), (-0.18, -0.33), (0.0, -0.33), (-0.05, -0.1), (-0.03, 0.03)], 6)
HOOD_S_IN = curve([(0.14, 0.05), (0.04, 0.06), (-0.06, 0.02), (-0.08, -0.07), (-0.05, -0.15), (-0.03, -0.08), (-0.02, 0.0)], 5)
HOOD_S_SIDE = curve([(0.1, 0.07), (0.0, 0.055), (-0.05, 0.0), (-0.062, -0.08), (-0.05, -0.16), (-0.04, -0.32), (-0.18, -0.32), (-0.185, 0.0),
                     (-0.12, 0.15), (0.02, 0.18)], 6)
HOOD_S_LIP = curve([(0.158, 0.04), (0.165, 0.075), (0.13, 0.105), (0.04, 0.11), (0.0, 0.085), (0.06, 0.07), (0.12, 0.055)], 5)
FACE_S = curve([(-0.06, 0.06), (0.06, 0.07), (0.125, 0.04), (0.14, 0.0), (0.135, -0.07), (0.11, -0.14), (0.04, -0.16), (-0.05, -0.12), (-0.075, -0.03)], 5)
FACE_S_HOOD = curve([(-0.07, 0.06), (0.06, 0.07), (0.125, 0.04), (0.14, 0.0), (0.135, -0.07), (0.11, -0.14), (0.04, -0.16), (-0.07, -0.12)], 5)
NOSE_S = curve([(0.12, 0.012), (0.158, -0.03), (0.165, -0.048), (0.13, -0.052), (0.12, -0.03)], 3)
BEARD_S_HOOD = curve([(-0.035, -0.05), (0.03, -0.07), (0.1, -0.068), (0.132, -0.068), (0.14, -0.1), (0.13, -0.17), (0.105, -0.25), (0.075, -0.31),
                      (0.055, -0.345), (0.035, -0.29), (0.0, -0.2), (-0.035, -0.12)], 6)
MOUST_S = curve([(0.11, -0.055), (0.14, -0.06), (0.142, -0.08), (0.115, -0.09), (0.1, -0.075)], 4)


def heel_shapes(x, skin, sole, strap):
    """a foot seen from behind under the hem: heel, sole edge, the sandal strap"""
    return [(curve([(x - 0.045, 0.0), (x + 0.045, 0.0), (x + 0.05, 0.05), (x + 0.035, 0.1), (x - 0.035, 0.1), (x - 0.05, 0.05)], 4), skin),
            ([(x - 0.05, 0.0), (x + 0.05, 0.0), (x + 0.05, 0.014), (x - 0.05, 0.014)], sole),
            ([(x - 0.047, 0.05), (x + 0.047, 0.05), (x + 0.045, 0.062), (x - 0.045, 0.062)], strap)]


BEARD_SIDE = curve([(-0.02, -0.01), (0.05, -0.045), (0.13, -0.05), (0.143, -0.09), (0.125, -0.15), (0.075, -0.19), (0.015, -0.175), (-0.035, -0.08)], 4)


def eyes(name, H, brow_col, d=-0.0035):
    """simple almond eyes with a catch-light, and brows"""
    for k, ex in enumerate((-0.048, 0.05)):
        piece(f"{name}Eye{k}", ell(ex, -0.004, 0.019, 0.0105, n=16), d, flat("#20120C"), H)
        piece(f"{name}Glint{k}", ell(ex + 0.007, 0.0, 0.0045, 0.0045, n=8), d - 0.0008, flat("#F4E6D0"), H)
        sg = 1 if ex > 0 else -1
        piece(f"{name}Brow{k}", curve([(sg * 0.022, 0.024), (sg * 0.05, 0.032), (sg * 0.08, 0.026), (sg * 0.08, 0.017), (sg * 0.05, 0.022),
                                       (sg * 0.024, 0.015)], 3), d - 0.0004, flat(brow_col), H)


def layered(name, shapes, parent, d0, step=-0.0008):
    """shapes [(pts, material)] drawn back to front, each a hair nearer the camera"""
    for k, (pts, mat) in enumerate(shapes):
        piece(f"{name}{k}", pts, d0 + step * k, mat, parent)


def hand_shapes(skin, skin_l, mirror=1, sx=1.0):
    m = lambda pts: [(mirror * sx * x, z) for x, z in pts]
    out = [(m(curve([(-0.036, -0.47), (0.034, -0.47), (0.038, -0.53), (-0.04, -0.53)], 4)), skin)]
    for i, x in enumerate((-0.027, -0.009, 0.009, 0.026)):
        ln = (0.05, 0.058, 0.055, 0.045)[i]
        out.append((m(curve([(x - 0.009, -0.52), (x + 0.009, -0.52), (x + 0.008, -0.52 - ln), (x, -0.528 - ln), (x - 0.008, -0.52 - ln)], 4)), skin))
    out.append((m(curve([(-0.03, -0.49), (-0.016, -0.5), (-0.02, -0.545), (-0.034, -0.552), (-0.046, -0.52)], 5)), skin_l))
    return out


def _rot(pts, a, cx, cz):
    c, s_ = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (z - cz) * s_, cz + (x - cx) * s_ + (z - cz) * c) for x, z in pts]


SOLE_M = flat("#3A281C")


def foot_front_shapes(x, side, skin, skin_d, skin_l, strap):
    """feet D, front: a natural foot turned out a little, big toe inside, strap across and round the ankle, thin sole"""
    m = lambda pts: _rot([(x + side * px, z) for px, z in pts], side * 0.12, x, 0.0)
    out = [(m(curve([(-0.06, 0.0), (0.062, 0.0), (0.066, 0.013), (-0.064, 0.013)], 4)), SOLE_M),
           (m(curve([(-0.03, 0.15), (0.03, 0.15), (0.033, 0.075), (0.05, 0.045), (0.058, 0.022), (0.05, 0.012), (-0.05, 0.012),
                     (-0.056, 0.024), (-0.046, 0.05), (-0.034, 0.075)], 5)), skin)]
    toes = [(-0.034, 0.018, 0.019), (-0.011, 0.014, 0.012), (0.009, 0.013, 0.011), (0.027, 0.012, 0.01), (0.043, 0.011, 0.009)]
    for tx, tz, r in toes:
        out.append((m(ell(-tx, tz, r, r * 0.9, n=12)), skin))
    for tx, tz, r in toes[:-1]:
        gx = -(tx + r * 0.95)
        out.append((m([(gx - 0.0015, 0.004), (gx + 0.0015, 0.004), (gx + 0.0012, 0.024), (gx - 0.0012, 0.024)]), skin_d))
    out.append((m(curve([(-0.03, 0.105), (0.0, 0.11), (0.03, 0.105), (0.02, 0.07), (-0.02, 0.07)], 4)), skin_l))
    out.append((m(curve([(-0.05, 0.038), (0.0, 0.046), (0.052, 0.038), (0.05, 0.052), (0.0, 0.06), (-0.048, 0.052)], 4)), strap))
    out.append((m([(-0.034, 0.083), (0.034, 0.083), (0.033, 0.093), (-0.033, 0.093)]), strap))
    return out


def foot_side_shapes(skin, skin_d, skin_l, strap):
    """feet D, profile (toes toward +x): sole, foot, light on the instep, toe, strap over the toes and round the ankle"""
    return [(curve([(-0.075, 0.0), (0.13, 0.0), (0.135, 0.012), (-0.078, 0.012)], 4), SOLE_M),
            (curve([(-0.05, 0.15), (0.02, 0.15), (0.03, 0.08), (0.08, 0.05), (0.122, 0.03), (0.128, 0.015), (0.11, 0.011), (-0.06, 0.011),
                    (-0.072, 0.03), (-0.06, 0.07)], 5), skin),
            (curve([(0.03, 0.1), (0.07, 0.065), (0.06, 0.058), (0.02, 0.085)], 3), skin_l),
            (ell(0.118, 0.02, 0.013, 0.01, n=12), skin_d),
            ([(0.04, 0.012), (0.06, 0.012), (0.085, 0.052), (0.068, 0.06)], strap),
            ([(-0.055, 0.082), (0.03, 0.082), (0.03, 0.092), (-0.055, 0.092)], strap)]


def pivot(name, loc, parent):
    e = kit.empty(loc, name)
    kit.parent(e, parent)
    return e


class Rig:
    """a person as flat layers. view 'front' (talking) or 'side' (walking, facing local +X). facing -1 mirrors."""

    def __init__(self, name, loc, pal, view="front", facing=1, hood=False, beard=None, turban=False, scale=1.0, short_beard=False, hair=None):
        self.view = view
        self.pos = {}
        self.root = kit.empty(loc, name)
        face_cam(self.root)
        self.tilt = pivot(name + "Tilt", (0, 0, 0), self.root)
        self.tilt_con = self.tilt.constraints.new("LOCKED_TRACK")
        self.tilt_con.target, self.tilt_con.lock_axis, self.tilt_con.track_axis = CAM, "LOCK_X", "TRACK_NEGATIVE_Y"
        self.tilt_con.influence = 0.0
        self.inner = pivot(name + "In", (0, 0, 0), self.tilt)
        self.inner.scale = (facing * scale, scale, scale)
        P = self.inner
        robe, robe_d, wrap, skin, sandal, belt = (flat(pal[k]) for k in ("robe", "robe_d", "wrap", "skin", "sandal", "belt"))
        robe = tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.28)          # cloth: a breath of weave, darker toward the hem
        skin_d = flat(pal.get("skin_d", "#5E3A28"))
        skin_l, cheek = flat(_hexf(pal["skin"], 1.07)), flat(_hexf(pal["skin"], 1.12))
        strap = sandal
        if view == "back":
            self.feet = [pivot(name + "FootL", (0, 0, 0), P), pivot(name + "FootR", (0, 0, 0), P)]
            for k_, x_ in enumerate((-0.1, 0.1)):
                layered(name + f"Heel{k_}", heel_shapes(x_, skin, flat("#3A281C"), sandal), self.feet[k_], 0.02)
            robe_l, fold_c = flat(_hexf(pal["robe"], 1.12)), flat(_hexf(pal["robe"], 0.84))
            piece(name + "Robe", ROBE_DRAPE, 0.0, robe, P)
            drape = [(below(ROBE_DRAPE, 0.2), fold_c)]
            for x0, x1, w, b in ((-0.16, -0.24, 0.026, -0.012), (-0.07, -0.1, 0.022, 0.0), (0.06, 0.1, 0.024, 0.012), (0.16, 0.235, 0.022, 0.012)):
                drape += [(fold(x0, 0.8, x1, 0.15, 0.008, w, b), fold_c), (fold(x0 + 0.034, 0.79, x1 + 0.04, 0.16, 0.003, w * 0.4, b), robe_l)]
            drape += [(fold(-0.1, 1.4, -0.13, 0.9, 0.012, 0.004, -0.01), fold_c), (fold(0.1, 1.4, 0.13, 0.9, 0.012, 0.004, 0.01), fold_c),
                      (fold(0.0, 1.43, 0.0, 0.88, 0.005, 0.006), robe_d),
                      (curve([(-0.24, 0.79), (0.0, 0.775), (0.24, 0.79), (0.242, 0.875), (0.0, 0.865), (-0.242, 0.875)], 3), belt)]
            layered(name + "Drape", drape, P, -0.002, step=-0.0004)
            self.arms, self.elbows = [], []
            sleeve_m = tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.0)
            for side in (-1, 1):
                pv = pivot(name + ("ArmL" if side < 0 else "ArmR"), (0.19 * side, -0.03, 1.31), P)
                self.elbows.append(build_arm(name + ("ArmL" if side < 0 else "ArmR"), pv, side, sleeve_m, fold_c, robe_l, robe_d, skin, skin_l, thumb=False))
                self.arms.append(pv)
            self.head = pivot(name + "Head", (0, -0.01, 1.6), P)
            H = self.head
            if hood:
                hd = flat(pal["hood"])
                layered(name + "HoodBack", [(HOOD_FULL, hd), ([(-0.006, 0.255), (0.006, 0.255), (0.008, -0.3), (-0.008, -0.3)], robe_d),
                                            (fold(-0.12, 0.12, -0.2, -0.28, 0.003, 0.012, -0.01), robe_d),
                                            (fold(0.12, 0.12, 0.2, -0.28, 0.003, 0.012, 0.01), robe_d)], H, 0.0)
            else:
                wd = flat(pal.get("wrap_d", "#D8CFC0"))
                layered(name + "HeadBack", [([(-0.045, -0.06), (0.045, -0.06), (0.048, -0.17), (-0.048, -0.17)], skin_d),
                                            (BACK_COLLAR, robe), (BACK_COLLAR_LINE, robe_d),
                                            (ell(-0.12, 0.0, 0.02, 0.032), skin_d), (ell(0.12, 0.0, 0.02, 0.032), skin_d),
                                            (NAPE_HAIR, flat(hair or beard or "#2B1A12")), ((ell(0, 0.0, 0.135, 0.17) if pal.get("bare") else TURBAN_BACK), (flat(hair or beard or "#2B1A12") if pal.get("bare") else wrap))]
                        + [([(-x, z - 0.02) for x, z in b], flat(_hexf(pal.get("wrap_d", "#D8CFC0"), 0.92))) for b in TURBAN_BANDS if not pal.get("bare")]
                        + ([] if pal.get("bare") else [(TURBAN_BACK_EDGE, wd), (TAIL_BACK, wrap), (fold(0.04, 0.0, 0.065, -0.39, 0.003, 0.006, 0.006), wd)]), H, 0.006)
            self.mouth = pivot(name + "Mouth", (0, 0, 0), H)
        elif view == "front":
            self.feet = [pivot(name + "FootL", (0, 0, 0), P), pivot(name + "FootR", (0, 0, 0), P)]
            layered(name + "FootL", foot_front_shapes(-0.1, -1, skin, skin_d, skin_l, strap), self.feet[0], 0.02)
            layered(name + "FootR", foot_front_shapes(0.1, 1, skin, skin_d, skin_l, strap), self.feet[1], 0.02)
            robe_l = flat(_hexf(pal["robe"], 1.12))
            sash_l = flat(_hexf(pal["belt"], 1.3))
            robe_s = flat(_hexf(pal["robe"], 0.8))
            fold_c = flat(_hexf(pal["robe"], 0.84))
            skin_s = flat(_hexf(pal["skin"], 0.86))
            piece(name + "Robe", ROBE_DRAPE, 0.0, robe, P)
            drape = [(below(ROBE_DRAPE, 0.2), fold_c)]
            for x0, x1, w, b in ((-0.16, -0.24, 0.026, -0.012), (-0.07, -0.1, 0.022, 0.0), (0.06, 0.1, 0.024, 0.012), (0.16, 0.235, 0.022, 0.012)):
                drape += [(fold(x0, 0.8, x1, 0.15, 0.008, w, b), fold_c), (fold(x0 + 0.034, 0.79, x1 + 0.04, 0.16, 0.003, w * 0.4, b), robe_l)]
            for x0, x1 in ((-0.13, -0.2), (0.12, 0.19)):
                drape.append((fold(x0, 0.87, x1, 1.3, 0.012, 0.004, 0.012), fold_c))
            drape += [(curve([(-0.075, 1.47), (0.075, 1.47), (0.03, 1.3), (0.0, 1.27), (-0.03, 1.3)], 4), flat(pal.get("under", "#E8DCC4"))),
                      (curve([(-0.09, 1.465), (-0.075, 1.47), (0.0, 1.29), (0.075, 1.47), (0.09, 1.465), (0.0, 1.26)], 3), robe_d),
                      (fold(0.0, 1.27, 0.005, 0.87, 0.008, 0.008), robe_d),
                      (curve([(-0.045, 1.42), (0.055, 1.42), (0.05, 1.5), (-0.04, 1.5)], 3), skin_d),
                      (curve([(-0.24, 0.79), (0.0, 0.775), (0.24, 0.79), (0.242, 0.875), (0.0, 0.865), (-0.242, 0.875)], 3), belt),
                      (curve([(-0.24, 0.83), (0.0, 0.822), (0.24, 0.83), (0.24, 0.838), (0.0, 0.83), (-0.24, 0.838)], 3), sash_l),
                      (ell(0.07, 0.825, 0.032, 0.03), sash_l),
                      (curve([(0.055, 0.81), (0.085, 0.81), (0.1, 0.62), (0.075, 0.6), (0.06, 0.64)], 4), belt),
                      (curve([(0.075, 0.81), (0.1, 0.81), (0.13, 0.66), (0.112, 0.64), (0.09, 0.68)], 4), sash_l)]
            layered(name + "Drape", drape, P, -0.002, step=-0.0004)
            self.arms, self.elbows = [], []
            sleeve_m = tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.0)
            for side in (-1, 1):
                pv = pivot(name + ("ArmL" if side < 0 else "ArmR"), (0.19 * side, -0.03, 1.31), P)
                self.elbows.append(build_arm(name + ("ArmL" if side < 0 else "ArmR"), pv, side, sleeve_m, fold_c, robe_l, robe_d, skin, skin_l))
                self.arms.append(pv)
            self.head = pivot(name + "Head", (0, -0.01, 1.6), P)
            H = self.head
            if hood:
                piece(name + "Hood", ell(0, 0.03, 0.21, 0.25, -0.4, math.pi + 0.4) + [(-0.27, -0.32), (0.27, -0.32)], 0.008, flat(pal["hood"]), H)
            elif turban:
                piece(name + "TurbanTail", TURBAN_TAIL, 0.006, flat(pal.get("wrap_d", "#D8CFC0")), H)
            else:
                piece(name + "HairBack", ell(0, 0.0, 0.127, 0.16, -0.3, math.pi + 0.3), 0.004, flat(hair or beard or "#2B1A12"), H) if pal.get("bare") else piece(name + "WrapBack", ell(0, 0.01, 0.165, 0.185, -0.6, math.pi + 0.6) + [(-0.18, -0.24), (0.18, -0.24)], 0.004, wrap, H)
            if not hood:
                for ex in (-0.118, 0.122):
                    piece(name + f"Ear{ex}", ell(ex, -0.005, 0.022, 0.034), 0.002, skin_d, H)
            piece(name + "Face", FACE_EGG, 0.0, skin, H)
            if hood:   # the hood's own shadow over the brow and eyes, following the hood opening (not a band)
                piece(name + "Shade", ell(0.0, -0.01, 0.118, 0.142, 0.12, math.pi - 0.12, 16) + ell(0.0, 0.075, 0.112, 0.05, math.pi - 0.12, 0.12, 12),
                      -0.002, skin_d, H)
            else:
                piece(name + "Shade", curve([(-0.11, 0.042), (0.0, 0.052), (0.11, 0.042), (0.108, 0.012), (0.05, 0.02), (0.0, 0.026), (-0.05, 0.02), (-0.108, 0.012)], 6) if pal.get("bare") else BRIM_SHADE, -0.002, skin_d, H)        # shadow under the turban over the eyes: no eyes drawn
            piece(name + "Nose", NOSE, -0.003, skin_d, H)
            if beard:
                piece(name + "Beard", BEARD_SHORT if short_beard else BEARD_LONG, -0.004, flat(beard), H)
                piece(name + "Moustache", MOUSTACHE, -0.011, flat(beard), H)
            if hood:
                piece(name + "HoodRim", ell(0, 0.03, 0.21, 0.25, 0.3, math.pi - 0.3) + ell(0.015, 0.0, 0.125, 0.15, math.pi - 0.3, 0.3), -0.006, flat(pal["hood"]), H)
            elif turban:
                wd = pal.get("wrap_d", "#D8CFC0")
                piece(name + "Turban", TURBAN_F, -0.006, wrap, H)
                layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, wrap)],
                        H, -0.0068, step=-0.0003)
            else:
                piece(name + "HairCap", ell(0, 0.005, 0.124, 0.15, 0.1, math.pi - 0.1) + ell(0, 0.055, 0.1, 0.06, math.pi - 0.1, 0.1), -0.006, flat(hair or beard or "#2B1A12"), H) if pal.get("bare") else piece(name + "Brow", ell(0, 0.01, 0.165, 0.185, 0.35, math.pi - 0.35) + ell(0.015, 0.0, 0.12, 0.125, math.pi - 0.35, 0.35), -0.006, wrap, H)
            self.mouth = pivot(name + "Mouth", (0.0, -0.008, -0.096), H)
            piece(name + "MouthIn", MOUTH_SHAPE, 0.0, flat("#3A1612"), self.mouth)
            piece(name + "Lip", LIP_LINE, -0.0005, flat("#6A2A22"), self.mouth)
        else:   # side view, facing +X
            self.feet = [pivot(name + "FootFar", (0, 0, 0), P), None]
            layered(name + "FootFar", foot_side_shapes(skin_d, flat("#3A2418"), skin_d, flat("#2A1C14")), self.feet[0], 0.03)
            self.far_arm = pivot(name + "ArmFar", (0.0, 0.02, 1.34), P)
            self.far_elbow = build_arm(name + "ArmFar", self.far_arm, 1, robe_d, robe_d, robe_d, flat(_hexf(pal["robe_d"], 0.85)), skin_d, skin_d,
                                       sx=0.85, hand_side=-1, thumb=False, rest=0.0)
            robe_s, fold_c = flat(_hexf(pal["robe"], 0.8)), flat(_hexf(pal["robe"], 0.84))
            piece(name + "Robe", ROBE_SIDE, 0.0, robe, P)
            layered(name + "Drape", [(below(ROBE_SIDE, 0.2), fold_c),
                                     (fold(-0.06, 0.8, -0.13, 0.15, 0.008, 0.024, -0.01), fold_c), (fold(0.05, 0.8, 0.11, 0.16, 0.008, 0.022, 0.01), robe_d),
                                     (fold(-0.02, 0.8, -0.03, 0.15, 0.003, 0.008, 0.0), flat(_hexf(pal["robe"], 1.12))),
                                     (curve([(0.06, 1.47), (0.125, 1.43), (0.1, 1.37), (0.07, 1.4)], 3), flat(pal.get("under", "#E8DCC4"))),
                                     ([(-0.199, 0.79), (0.18, 0.79), (0.18, 0.874), (-0.197, 0.874)], belt),
                                     (curve([(-0.19, 0.82), (-0.155, 0.82), (-0.165, 0.62), (-0.195, 0.6), (-0.21, 0.66)], 4), belt)], P, -0.002, step=-0.0004)
            piece(name + "Neck", [(-0.03, 1.38), (0.06, 1.38), (0.07, 1.5), (-0.03, 1.5)], 0.002, skin_d, P)
            self.feet[1] = pivot(name + "FootNear", (0, 0, 0), P)
            layered(name + "FootNear", foot_side_shapes(skin, skin_d, skin_l, strap), self.feet[1], 0.015)
            self.near_arm = pivot(name + "ArmNear", (0.0, -0.04, 1.34), P)
            self.near_elbow = build_arm(name + "ArmNear", self.near_arm, 1, tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.0), fold_c,
                                        flat(_hexf(pal["robe"], 1.12)), robe_d, skin, skin_l, sx=0.85, hand_side=-1, rest=0.0)
            self.head = pivot(name + "Head", (0.02, -0.01, 1.61), P)
            H = self.head
            wd = pal.get("wrap_d", "#CDB690")
            if hood:
                hd = flat(pal["hood"])
                layered(name + "HoodS", [(HOOD_S, hd), (HOOD_S_IN, robe_d), (FACE_S_HOOD, skin), (NOSE_S, skin), (ell(0.07, 0.03, 0.075, 0.04), skin_d),
                                         (HOOD_S_SIDE, hd), (BEARD_S_HOOD, flat(beard or "#E8E4DC")), (MOUST_S, flat(beard or "#E8E4DC")),
                                         (HOOD_S_LIP, hd)], H, 0.004)
                self.mouth = pivot(name + "Mouth", (0.10, -0.03, -0.08), H)
                piece(name + "MouthIn", ell(0, 0, 0.001, 0.001), 0.0, skin_d, self.mouth)
        if view == "side" and not hood:
            P, H = self.inner, self.head
            piece(name + "Hair", ell(-0.045, -0.02, 0.1, 0.12), 0.004, flat(hair or beard or "#2B1A12"), H)
            None if pal.get("bare") else piece(name + "TurbanTail", TAIL_S, 0.006, flat(wd), H)
            piece(name + "Face", FACE_S, 0.0, skin, H)
            piece(name + "Ear", ell(-0.02, -0.015, 0.024, 0.036), -0.0015, skin_d, H)
            piece(name + "Nose", curve([(0.12, 0.012), (0.158, -0.03), (0.165, -0.048), (0.13, -0.052), (0.12, -0.03)], 3), -0.001, skin, H)
            piece(name + "Shade", ell(0.07, 0.03, 0.075, 0.04), -0.002, skin_d, H)
            piece(name + "HairCapS", ell(-0.01, 0.0, 0.13, 0.14, 0.45, math.pi + 0.5) + [(-0.06, -0.03), (0.0, 0.04), (0.06, 0.06)], -0.0012, flat(hair or beard or "#2B1A12"), H) if pal.get("bare") else piece(name + "Turban", TURBAN_S, -0.006, wrap, H)
            None if pal.get("bare") else layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, wrap)], H, -0.0068, step=-0.0003)
            if beard:
                piece(name + "Beard", BEARD_SIDE if short_beard else BEARD_SIDE_L, -0.004, flat(beard), H)
            self.mouth = pivot(name + "Mouth", (0.10, -0.008, -0.08), H)
            piece(name + "MouthIn", ell(0, 0, 0.022, 0.016), 0.0, flat("#3A1612"), self.mouth)
        self.mouth.scale = (1, 1, 0.25)
        # shadow on the ground (not on the turning rig)
        sm, _ = soft_glow("#2A140A", 0.0, name + "Shadow", power=1.2, alpha=0.45)
        self.shadow = card(name + "Shadow", 0.9 * scale, 0.5 * scale, (loc[0], loc[1], loc[2] + 0.01), sm, upright=False)

    def place(self, fr_abs, loc):
        self.pos[fr_abs] = tuple(loc)
        self.root.location = loc
        self.root.keyframe_insert("location", frame=L(fr_abs))
        self.shadow.location = (loc[0], loc[1], 0.01 if loc[2] < 0.2 else -5)
        self.shadow.keyframe_insert("location", frame=L(fr_abs))

    def talk(self, t0, t1, gain=1.0):
        """mouth follows the voice (only between t0 and t1; closed outside)"""
        for fr in run(t0 - 0.2, t1 + 0.2):
            on = t0 <= T(fr) <= t1
            e = min(1.0, env(fr) * gain) if on else 0.0
            self.mouth.scale = (1.0 + 0.15 * e, 1.0, 0.25 + 1.6 * e)
            self.mouth.keyframe_insert("scale", frame=L(fr))

    def arm(self, i, keys):
        """keys: [(t, degrees)] for arm i (front: 0 = screen-left arm, 1 = right). Positive raises it outward."""
        pv = self.arms[i]
        sign = 1 if i == 0 else -1
        for t, deg in keys:
            pv.rotation_euler = (0, math.radians(deg * sign), 0)
            pv.keyframe_insert("rotation_euler", frame=L(q(t)))

    def elbow(self, i, keys):
        """keys: [(t, degrees)] forearm bend for arm i, same sign as arm(): positive lifts the forearm outward/up"""
        pv = self.elbows[i]
        sign = 1 if i == 0 else -1
        for t, deg in keys:
            pv.rotation_euler = (0, math.radians(deg * sign), 0)
            pv.keyframe_insert("rotation_euler", frame=L(q(t)))

    def head_keys(self, keys):
        """keys: [(t, dx, dz, tilt_deg)] small head moves (turns, nods, shakes)"""
        base = self.head.location.copy()
        for t, dx, dz, tilt in keys:
            self.head.location = (base[0] + dx, base[1], base[2] + dz)
            self.head.rotation_euler = (0, math.radians(tilt), 0)
            self.head.keyframe_insert("location", frame=L(q(t)))
            self.head.keyframe_insert("rotation_euler", frame=L(q(t)))
        self.head.location = base

    def breathe(self, t0, t1):
        for fr in run(t0, t1, 4):
            s = 1.0 + 0.008 * math.sin(T(fr) * 2.4)
            self.inner.scale.z = abs(self.inner.scale.x) * 0 + s * abs(self.inner.scale.y)
            self.inner.keyframe_insert("scale", frame=L(fr))

    def walk(self, t0, t1, p0, p1, period=0.62):
        """walk from p0 to p1 between t0 and t1 (side view): stepping feet, swinging arms, bob"""
        if self.view != "side":
            for fr in run(t0, t1):
                t = T(fr)
                u = (t - t0) / (t1 - t0)
                ph = 2 * math.pi * (t - t0) / period
                loc = lerp(p0, p1, u)
                self.place(fr, (loc[0], loc[1], loc[2] + 0.025 * abs(math.sin(ph))))
                for k, foot in enumerate(self.feet):
                    foot.location = (0.0, foot.location[1], max(0.0, 0.045 * math.cos(ph + k * math.pi)))
                    foot.keyframe_insert("location", frame=L(fr))
                for k, pv in enumerate(self.arms):
                    pv.rotation_euler = (0, math.radians((4 + 5 * math.sin(ph + k * math.pi)) * (1 if k == 0 else -1)), 0)
                    pv.keyframe_insert("rotation_euler", frame=L(fr))
            return
        for fr in run(t0, t1):
            t = T(fr)
            u = (t - t0) / (t1 - t0)
            ph = 2 * math.pi * (t - t0) / period
            loc = lerp(p0, p1, u)
            self.place(fr, (loc[0], loc[1], loc[2] + 0.025 * abs(math.sin(ph))))
            for k, foot in enumerate(self.feet):
                s = math.sin(ph + k * math.pi)
                foot.location = (0.14 * s, foot.location[1], max(0.0, 0.05 * math.cos(ph + k * math.pi)))
                foot.keyframe_insert("location", frame=L(fr))
            self.near_arm.rotation_euler = (0, math.radians(-20 * math.sin(ph)), 0)
            self.far_arm.rotation_euler = (0, math.radians(20 * math.sin(ph)), 0)
            self.near_arm.keyframe_insert("rotation_euler", frame=L(fr))
            self.far_arm.keyframe_insert("rotation_euler", frame=L(fr))
            sn = math.sin(ph)
            self.near_elbow.rotation_euler = (0, math.radians(-(8 + 16 * max(0.0, sn))), 0)
            self.far_elbow.rotation_euler = (0, math.radians(-(8 + 16 * max(0.0, -sn))), 0)
            self.near_elbow.keyframe_insert("rotation_euler", frame=L(fr))
            self.far_elbow.keyframe_insert("rotation_euler", frame=L(fr))

    def stand_feet(self, fr_abs):
        for foot in self.feet:
            foot.location = (0.0, foot.location[1], 0.0)
            foot.keyframe_insert("location", frame=L(fr_abs))


def lying(name, loc):
    """the fallen man: profile, face-down, near arm reaching toward the town (+X). Returns its root (faces the camera)."""
    man = kit.empty(loc, name)
    face_cam(man)
    R, RD, W, S, SD, SA, BE = (flat(c) for c in ("#9E2430", "#7A1A24", "#E6D3B3", "#8A5A3C", "#6E4630", "#4A3326", "#3A2A22"))
    R = tex_mat("#9E2430", var=0.05, scale=7.0, grime=0.0)

    def arc(cx, cz, rx, rz, a0, a1, n=16):
        return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cz + rz * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    piece(name + "FarArm", [(0.42, 0.20), (0.62, 0.10), (0.78, 0.03), (0.86, 0.0), (0.70, 0.0), (0.50, 0.06), (0.34, 0.12)], 0.07, RD, man)
    piece(name + "FarFoot", arc(-0.96, 0.05, 0.10, 0.05, 0, 2 * math.pi)[:-1], 0.07, SA, man)
    robe = ([(-0.92, 0.0), (-0.92, 0.10)] + arc(-0.55, 0.12, 0.38, 0.12, math.pi, math.pi * 0.5, 8)
            + arc(0.12, 0.18, 0.58, 0.16, math.pi * 0.85, math.pi * 0.25, 14) + [(0.58, 0.20), (0.62, 0.08), (0.60, 0.0)])
    piece(name + "Robe", robe, 0.0, R, man)
    piece(name + "Fold", [(-0.80, 0.02), (-0.30, 0.10), (0.20, 0.14), (0.25, 0.10), (-0.30, 0.05), (-0.78, 0.0)], -0.004, RD, man)
    piece(name + "Belt", [(-0.10, 0.0), (-0.04, 0.0), (0.02, 0.30), (-0.05, 0.30)], -0.005, BE, man)
    piece(name + "NearFoot", arc(-0.98, 0.04, 0.09, 0.045, 0, 2 * math.pi)[:-1], -0.01, SA, man)
    piece(name + "Face", arc(0.78, 0.07, 0.09, 0.07, -math.pi * 0.9, math.pi * 0.2, 12) + [(0.74, 0.12)], -0.025, SD, man)
    piece(name + "Beard", [(0.70, 0.0), (0.87, 0.0), (0.89, 0.035), (0.81, 0.055), (0.72, 0.035)], -0.027, flat("#2B1A12"), man)
    piece(name + "Wrap", arc(0.70, 0.13, 0.17, 0.15, -0.2, math.pi * 1.05, 18) + [(0.56, 0.02), (0.66, 0.0)], -0.03, W, man)
    piece(name + "WrapFold", arc(0.68, 0.16, 0.10, 0.08, 0.3, math.pi * 0.95, 10), -0.034, flat("#CDB690"), man)
    piece(name + "Sleeve", [(0.38, 0.20), (0.62, 0.10), (0.98, 0.05), (1.14, 0.05), (1.14, 0.0), (0.95, 0.0), (0.60, 0.02), (0.34, 0.10)], -0.07, R, man)
    piece(name + "Hand", arc(1.20, 0.035, 0.07, 0.04, 0, 2 * math.pi)[:-1], -0.072, S, man)
    tail = pivot(name + "Tail", (0.60, -0.035, 0.22), man)
    piece(name + "WrapTail", [(0, 0.02), (-0.30, 0.09), (-0.40, 0.04), (-0.28, -0.01), (0, -0.02)], 0.0, W, tail, rim=0.008)
    for fr in run(0, 61, 3):
        t = T(fr)
        g = 0.55 + 0.45 * math.sin(t * 1.3)
        tail.rotation_euler = (0, math.radians(g * (12 * math.sin(t * 9.0) + 7 * math.sin(t * 15.7)) - 8), 0)
        tail.keyframe_insert("rotation_euler", frame=L(fr))
    sm, _ = soft_glow("#3A1E0E", 0.0, name + "Shadow", power=1.1, alpha=0.5)
    man["shadow"] = card(name + "Shadow", 2.6, 1.0, (loc[0] + 0.1, loc[1] + 0.15, 0.012), sm, upright=False).name
    return man


def lying_a(name, loc, pal):
    """the fallen man, pose A (sketch-lying.png): face-down along the road, head toward the town (+X), the far arm
    stretched past his head toward it, the near arm along his side. He lies along world X (he does not turn with the
    camera) and tilts about his long axis to face it, so he reads from the drone shots as well as from the ground."""
    man = kit.empty(loc, name)
    tilt = pivot(name + "Tilt", (0, 0, 0), man)
    con = tilt.constraints.new("LOCKED_TRACK")
    con.target, con.lock_axis, con.track_axis = CAM, "LOCK_X", "TRACK_NEGATIVE_Y"
    robe = tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.0)
    robe_d, robe_l = flat(pal["robe_d"]), flat(_hexf(pal["robe"], 1.12))
    far, far_c, far_sk = flat(_hexf(pal["robe"], 0.7)), flat(_hexf(pal["robe"], 0.57)), flat(pal["skin_d"])
    skin, skin_d, skin_l = flat(pal["skin"]), flat(pal["skin_d"]), flat(_hexf(pal["skin"], 1.07))
    wrap, wrap_d, belt, beard = flat(pal["wrap"]), flat(pal["wrap_d"]), flat(pal["belt"]), flat("#2B1A12")
    sole, sole_far = flat("#3A281C"), flat("#2A1C14")
    X = lambda pts: [(x - 0.1, z) for x, z in pts]                 # centre the body on the root

    def hand_at(x, z, ang, col, thumb=True):
        out = [(_rot([(px * 1.1 + x, pz * 1.1 + z) for px, pz in HAND_L], ang, x, z), col)]
        if thumb:
            out.append((_rot([(px * 1.1 + x, pz * 1.1 + z) for px, pz in THUMB_L], ang, x, z), skin_l))
        return out

    def sleeve(x0, z0, x1, z1, w0, w1, col, cuff):
        a_ = math.atan2(z1 - z0, x1 - x0)
        nx, nz = -math.sin(a_), math.cos(a_)
        mid = lambda t, w, sg: (x0 + (x1 - x0) * t + nx * w * sg, z0 + (z1 - z0) * t + nz * w * sg)
        pts = [mid(0, w0, 1), mid(0.5, (w0 + w1) / 2 * 1.05, 1), mid(1, w1, 1), mid(1, w1, -1), mid(0.5, (w0 + w1) / 2 * 1.05, -1), mid(0, w0, -1)]
        return [(curve(pts, 4), col), ([mid(0.88, w1 * 1.05, 1), mid(1, w1 * 1.1, 1), mid(1, w1 * 1.1, -1), mid(0.88, w1 * 1.05, -1)], cuff)]

    sh = []
    for col, so, o in ((far_sk, sole_far, 0.05), (skin, sole, 0.0)):        # feet on their toes, soles up
        sh += [(curve([(-0.76 + o, 0.13), (-0.79 + o, 0.06), (-0.87 + o, 0.012), (-0.95 + o, 0.006), (-0.94 + o, 0.035), (-0.86 + o, 0.1),
                       (-0.8 + o, 0.15)], 4), col),
               (curve([(-0.8 + o, 0.15), (-0.86 + o, 0.1), (-0.94 + o, 0.035), (-0.955 + o, 0.045), (-0.875 + o, 0.12), (-0.815 + o, 0.17)], 3), so)]
    sh += sleeve(0.45, 0.24, 1.08, 0.07, 0.07, 0.065, far, far_c) + hand_at(1.1, 0.065, math.radians(90), far_sk, False)
    sh.append((curve([(-0.8, 0.012), (-0.83, 0.09), (-0.78, 0.175), (-0.6, 0.165), (-0.4, 0.2), (-0.2, 0.28), (-0.06, 0.262), (0.05, 0.235),
                      (0.2, 0.275), (0.38, 0.31), (0.52, 0.3), (0.6, 0.24), (0.6, 0.06), (0.45, 0.008), (0.0, 0.0), (-0.45, 0.0)], 5), robe))
    for x0, ztop in ((-0.56, 0.17), (-0.32, 0.22), (0.18, 0.27), (0.36, 0.3)):            # cloth falling to the ground
        sh.append((fold(x0, ztop - 0.02, x0 - 0.02, 0.015, 0.004, 0.014, 0.0), robe_d))
    sh.append((fold(-0.2, 0.26, -0.24, 0.02, 0.003, 0.008, 0.0), robe_l))
    sh.append((curve([(-0.82, 0.03), (-0.3, 0.012), (0.3, 0.008), (0.58, 0.02), (0.58, 0.045), (0.3, 0.035), (-0.3, 0.04), (-0.81, 0.06)], 3), robe_d))
    sh.append((curve([(0.02, 0.005), (0.055, 0.005), (0.07, 0.245), (0.035, 0.25)], 3), belt))
    sh.append((curve([(0.02, 0.06), (0.05, 0.06), (-0.05, 0.012), (-0.18, 0.006), (-0.18, 0.022), (-0.06, 0.03)], 3), belt))
    sh += [(ell(0.81, 0.07, 0.1, 0.07), skin),                                             # head resting on its cheek
           (curve([(0.86, 0.12), (0.9, 0.075), (0.915, 0.06), (0.895, 0.055), (0.87, 0.08)], 3), skin_d),
           (curve([(0.76, 0.02), (0.86, 0.012), (0.95, 0.008), (0.955, 0.035), (0.91, 0.055), (0.82, 0.05)], 4), beard),
           (ell(0.71, 0.155, 0.11, 0.095), wrap),
           (curve([(0.61, 0.13), (0.7, 0.19), (0.79, 0.235), (0.8, 0.215), (0.7, 0.165), (0.61, 0.105)], 3), wrap_d),
           (curve([(0.63, 0.19), (0.69, 0.225), (0.75, 0.248), (0.755, 0.232), (0.69, 0.205), (0.635, 0.17)], 3), wrap_d),
           (curve([(0.79, 0.075), (0.82, 0.21), (0.845, 0.2), (0.815, 0.07)], 3), wrap)]
    sh += sleeve(0.42, 0.2, 0.05, 0.06, 0.075, 0.07, robe, robe_d) + hand_at(0.04, 0.06, math.radians(-75), skin)
    layered(name + "Body", [(X(p), m) for p, m in sh], tilt, 0.0, step=-0.0008)
    # the turban's loose end on the ground, stirred by the wind
    tail = pivot(name + "Tail", (0.6 - 0.1, 0.002, 0.1), tilt)
    piece(name + "TailCloth", [(x - 0.5, z - 0.1) for x, z in curve([(0.6, 0.12), (0.54, 0.05), (0.42, 0.012), (0.3, 0.006), (0.3, 0.022), (0.44, 0.03),
                                                                    (0.56, 0.09)], 3)], 0.0, wrap_d, tail)
    for fr in run(0.0, 60.3, 2):
        t = T(fr)
        tail.rotation_euler = (0, math.radians(3 * math.sin(t * 2.1) + 1.5 * math.sin(t * 5.3)), 0)
        tail.keyframe_insert("rotation_euler", frame=L(fr))
    sm, _ = soft_glow("#3A1E0E", 0.0, name + "Shadow", power=1.1, alpha=0.5)
    man["shadow"] = card(name + "Shadow", 2.6, 1.0, (loc[0] + 0.1, loc[1] + 0.15, 0.012), sm, upright=False).name
    return man


class Person:
    """one man drawn three ways (front, side, back) standing in the same spot. yaw: the way he faces in the world (degrees, 0 = +X,
    90 = +Y). Each frame the camera's angle to him picks the drawing that matches, so as the camera moves round him he turns."""
    ALL = []

    def __init__(self, name, loc, pal, yaw, facing=1, **kw):
        self.name, self.loc, self.yaw = name, tuple(loc), math.radians(yaw)
        self.v = {k: Rig(name + k[0].upper(), loc, pal, view=k, facing=facing if k != "side" else 1, **kw) for k in ("front", "side", "back")}
        self.wins, self.force = None, []
        Person.ALL.append(self)

    def window(self, wins):
        self.wins = wins

    def pos(self, fr):
        d = self.v["side"].pos
        if not d:
            return self.loc
        ks = [k for k in d if k <= fr]
        return d[max(ks)] if ks else d[min(d)]

    def walk(self, *a_, **kw):
        for r in self.v.values():
            r.walk(*a_, **kw)

    def breathe(self, t0, t1):
        for r in self.v.values():
            r.breathe(t0, t1)

    def talk(self, t0, t1, gain=1.0):
        for k in ("front", "side"):
            self.v[k].talk(t0, t1, gain)

    def head_keys(self, keys):
        for r in self.v.values():
            r.head_keys(keys)

    def stand_feet(self, fr):
        for r in self.v.values():
            r.stand_feet(fr)

    def arm(self, i, keys):
        self.v["front"].arm(i, keys)
        self.v["back"].arm(1 - i, keys)
        pv = self.v["side"].near_arm if i == 1 else self.v["side"].far_arm
        for t, deg in keys:                       # an arm lifted out to the side, seen side-on, comes forward
            pv.rotation_euler = (0, math.radians(-(deg - 4) * 0.8), 0)
            pv.keyframe_insert("rotation_euler", frame=L(q(t)))

    def elbow(self, i, keys):
        self.v["front"].elbow(i, keys)
        self.v["back"].elbow(1 - i, keys)
        pv = self.v["side"].near_elbow if i == 1 else self.v["side"].far_elbow
        for t, deg in keys:
            pv.rotation_euler = (0, math.radians(-max(0.0, deg + 5) * 0.9), 0)
            pv.keyframe_insert("rotation_euler", frame=L(q(t)))


def lying_shapes_profile(pal, mats):
    """the fallen man in profile (pose A), head toward local +x, face to the ground (sketch-lying2.png, head 1)"""
    m = mats
    sh = []
    for col, so, o in ((m["far_sk"], m["sole_far"], 0.05), (m["skin"], m["sole"], 0.0)):        # feet on their toes, soles up
        sh += [(curve([(-0.76 + o, 0.13), (-0.79 + o, 0.06), (-0.87 + o, 0.012), (-0.95 + o, 0.006), (-0.94 + o, 0.035), (-0.86 + o, 0.1),
                       (-0.8 + o, 0.15)], 4), col),
               (curve([(-0.8 + o, 0.15), (-0.86 + o, 0.1), (-0.94 + o, 0.035), (-0.955 + o, 0.045), (-0.875 + o, 0.12), (-0.815 + o, 0.17)], 3), so)]
    sh += lie_sleeve(0.45, 0.24, 1.36, 0.1, 0.07, 0.062, m["far"], m["far_c"]) + lie_hand(1.385, 0.098, math.radians(93), m["skin_d"], m, True)   # reaching for the town
    sh.append((curve([(-0.8, 0.012), (-0.83, 0.09), (-0.78, 0.175), (-0.6, 0.165), (-0.4, 0.2), (-0.2, 0.28), (-0.06, 0.262), (0.05, 0.235),
                      (0.2, 0.275), (0.38, 0.31), (0.52, 0.3), (0.6, 0.24), (0.6, 0.06), (0.45, 0.008), (0.0, 0.0), (-0.45, 0.0)], 5), m["robe"]))
    for x0, ztop in ((-0.56, 0.17), (-0.32, 0.22), (0.18, 0.27), (0.36, 0.3)):
        sh.append((fold(x0, ztop - 0.02, x0 - 0.02, 0.015, 0.004, 0.014, 0.0), m["robe_d"]))
    sh.append((fold(-0.2, 0.26, -0.24, 0.02, 0.003, 0.008, 0.0), m["robe_l"]))
    sh.append((curve([(-0.82, 0.03), (-0.3, 0.012), (0.3, 0.008), (0.58, 0.02), (0.58, 0.045), (0.3, 0.035), (-0.3, 0.04), (-0.81, 0.06)], 3), m["robe_d"]))
    sh.append((curve([(0.02, 0.005), (0.055, 0.005), (0.07, 0.245), (0.035, 0.25)], 3), m["belt"]))
    sh.append((curve([(0.02, 0.06), (0.05, 0.06), (-0.05, 0.012), (-0.18, 0.006), (-0.18, 0.022), (-0.06, 0.03)], 3), m["belt"]))
    # the head: his side-view head turned face-down, the turban's loose end lying on the road
    sh.append((curve([(0.6, 0.12), (0.54, 0.05), (0.42, 0.012), (0.3, 0.006), (0.3, 0.022), (0.44, 0.03), (0.56, 0.09)], 3), m["wrap_d"]))
    head = [(ell(-0.045, -0.02, 0.1, 0.12), m["beard"]), (FACE_S, m["skin"]), (ell(-0.02, -0.015, 0.024, 0.036), m["skin_d"]), (NOSE_S, m["skin"]),
            (ell(0.07, 0.03, 0.075, 0.04), m["skin_d"]), (BEARD_SIDE, m["beard"]), (TURBAN_S, m["wrap"])] + \
           [(b, m["wrap_d"]) for b in TURBAN_BANDS] + [(TURBAN_BRIM, m["wrap"])]
    ca, sa = math.cos(math.radians(-78)), math.sin(math.radians(-78))
    sh += [([(0.74 + x * ca - z * sa, 0.175 + x * sa + z * ca) for x, z in pts], c) for pts, c in head]
    sh += lie_sleeve(0.42, 0.2, 0.05, 0.06, 0.075, 0.07, m["robe"], m["robe_d"]) + lie_hand(0.04, 0.06, math.radians(-75), m["skin"], m)
    return [([(x - 0.1, z) for x, z in pts], c) for pts, c in sh]


def lying_shapes_top(pal, m):
    """the fallen man from above: face-down along the road, head and reaching arm toward the town (local +z = world +y)"""
    sh = []
    for x in (-0.085, 0.09):                                    # soles, toes dug in
        sh += [(curve([(x - 0.045, -0.82), (x + 0.045, -0.82), (x + 0.05, -0.92), (x + 0.03, -1.0), (x - 0.03, -1.0), (x - 0.05, -0.92)], 4), m["sole"]),
               (curve([(x - 0.032, -0.84), (x + 0.032, -0.84), (x + 0.036, -0.92), (x + 0.02, -0.975), (x - 0.02, -0.975), (x - 0.036, -0.92)], 4), m["sandal"])]
    sh += lie_sleeve(0.17, 0.42, 0.3, 1.02, 0.075, 0.065, m["robe"], m["robe_d"]) + lie_hand(0.305, 1.04, math.radians(178), m["skin"], m)
    sh.append((curve(mirror_half([(0.0, 0.56), (0.13, 0.55), (0.25, 0.48), (0.27, 0.3), (0.22, 0.05), (0.23, -0.3), (0.27, -0.62), (0.3, -0.83),
                                  (0.18, -0.87), (0.0, -0.84)]), 5), m["robe"]))
    for x0, x1 in ((-0.15, -0.2), (-0.06, -0.07), (0.07, 0.08), (0.16, 0.21)):
        sh += [(fold(x0, -0.05, x1, -0.82, 0.004, 0.016, 0.0), m["robe_d"]), (fold(x0 + 0.03, -0.08, x1 + 0.035, -0.8, 0.002, 0.006, 0.0), m["robe_l"])]
    sh += [(fold(0.0, 0.5, 0.0, 0.1, 0.012, 0.004), m["robe_d"]),
           (curve([(-0.225, 0.02), (0.0, 0.0), (0.225, 0.02), (0.228, 0.1), (0.0, 0.085), (-0.228, 0.1)], 3), m["belt"]),
           (curve([(0.06, 0.04), (0.1, 0.04), (0.15, -0.18), (0.11, -0.2), (0.09, -0.1)], 4), m["belt"])]
    sh += lie_sleeve(-0.2, 0.44, -0.31, -0.08, 0.075, 0.068, m["robe"], m["robe_d"]) + lie_hand(-0.315, -0.1, math.radians(5), m["skin"], m)
    sh += [(ell(-0.11, 0.62, 0.05, 0.05), m["beard"]), (ell(-0.115, 0.67, 0.022, 0.03), m["skin_d"]),
           (curve([(0.1, 0.62), (0.2, 0.6), (0.3, 0.6), (0.38, 0.62), (0.38, 0.65), (0.3, 0.64), (0.2, 0.65), (0.11, 0.67)], 3), m["wrap_d"]),
           (ell(0.0, 0.7, 0.125, 0.15), m["wrap"]),
           (curve([(-0.11, 0.65), (-0.02, 0.6), (0.1, 0.68), (0.06, 0.71), (-0.03, 0.66), (-0.1, 0.7)], 3), m["wrap_d"]),
           (curve([(-0.1, 0.76), (0.0, 0.7), (0.11, 0.76), (0.07, 0.79), (-0.01, 0.74), (-0.08, 0.8)], 3), m["wrap_d"]),
           (ell(0.0, 0.73, 0.04, 0.04), m["wrap_d"])]
    return sh


def lie_hand(x, z, ang, col, m, thumb=True):
    out = [(_rot([(px * 1.1 + x, pz * 1.1 + z) for px, pz in HAND_L], ang, x, z), col)]
    if thumb:
        out.append((_rot([(px * 1.1 + x, pz * 1.1 + z) for px, pz in THUMB_L], ang, x, z), m["skin_l"]))
    return out


def lie_sleeve(x0, z0, x1, z1, w0, w1, col, cuff):
    a_ = math.atan2(z1 - z0, x1 - x0)
    nx, nz = -math.sin(a_), math.cos(a_)
    mid = lambda t, w, sg: (x0 + (x1 - x0) * t + nx * w * sg, z0 + (z1 - z0) * t + nz * w * sg)
    pts = [mid(0, w0, 1), mid(0.5, (w0 + w1) / 2 * 1.05, 1), mid(1, w1, 1), mid(1, w1, -1), mid(0.5, (w0 + w1) / 2 * 1.05, -1), mid(0, w0, -1)]
    return [(curve(pts, 4), col), ([mid(0.88, w1 * 1.05, 1), mid(1, w1 * 1.1, 1), mid(1, w1 * 1.1, -1), mid(0.88, w1 * 1.05, -1)], cuff)]


class Fallen:
    """the fallen man lying along the road (world +y, toward the good town): a drawing from above for high cameras, and his profile on a
    card standing along his body for low ones (one card for each side, so the near arm is always nearest)."""

    def __init__(self, name, loc, pal):
        self.loc = loc
        m = dict(robe=tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.0), robe_d=flat(pal["robe_d"]), robe_l=flat(_hexf(pal["robe"], 1.12)),
                 far=flat(_hexf(pal["robe"], 0.7)), far_c=flat(_hexf(pal["robe"], 0.57)), far_sk=flat(pal["skin_d"]),
                 skin=flat(pal["skin"]), skin_d=flat(pal["skin_d"]), skin_l=flat(_hexf(pal["skin"], 1.07)), wrap=flat(pal["wrap"]),
                 wrap_d=flat(pal["wrap_d"]), belt=flat(pal["belt"]), beard=flat("#2B1A12"), sole=flat("#3A281C"), sole_far=flat("#2A1C14"),
                 sandal=flat(pal["sandal"]))
        self.v = {}
        top = kit.empty((loc[0], loc[1] - 0.9, 0.016), name + "Top")          # pivot at his feet
        self.lean = pivot(name + "TopLean", (0, 0, 0), top)
        body = pivot(name + "TopBody", (0, 0.9, 0), self.lean)
        body.rotation_euler = (math.radians(-90), 0, 0)
        layered(name + "TopBody", lying_shapes_top(pal, m), body, 0.0, step=-0.0008)
        self.v["top"] = top
        prof = lying_shapes_profile(pal, m)
        for key, yaw, mx in (("px", 90, 1), ("nx", -90, -1)):
            root = kit.empty(loc, name + key)
            root.rotation_euler = (0, 0, math.radians(yaw))
            root.scale = (mx, 1, 1)
            tilt = pivot(name + key + "Tilt", (0, 0, 0), root)
            con = tilt.constraints.new("LOCKED_TRACK")
            con.target, con.lock_axis, con.track_axis = CAM, "LOCK_X", "TRACK_NEGATIVE_Y"
            con.influence = 0.0                       # no leaning after the camera: he stays flat on the ground
            layered(name + key + "Body", prof, tilt, 0.0, step=-0.0008)
            self.v[key] = root
        sm, _ = soft_glow("#3A1E0E", 0.0, name + "Shadow", power=1.1, alpha=0.5)
        self.shadow = card(name + "Shadow", 2.4, 1.0, (loc[0], loc[1], 0.012), sm, upright=False, yaw=90)
        self.wins = None

    def window(self, wins):
        self.wins = wins



KILLER = dict(robe="#9E2430", robe_d="#7A1A24", wrap="#E6D3B3", wrap_d="#CDB690", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#3A2A22")
MONK = dict(robe="#1F2442", robe_d="#161A33", hood="#1F2442", wrap="#1F2442", skin="#A0704E", skin_d="#6E4A32", sandal="#2A2420", belt="#12142A")
SCHOLAR = dict(robe="#2F5596", robe_d="#24447A", wrap="#F2EEE6", wrap_d="#DCD5C8", skin="#7E5236", skin_d="#583822", sandal="#3A2A20", belt="#1E2E52")
TRUNK, FROND = flat("#6E4C30"), flat("#5F6236")
def palm(name, loc, hgt, lean):
    root = kit.empty(loc, name)
    face_cam(root)
    pts_l, pts_r = [], []
    for i in range(9):
        u = i / 8
        x, w = lean * u * u * hgt * 0.25, 0.13 - 0.05 * u
        pts_l.append((x - w, u * hgt)); pts_r.append((x + w, u * hgt))
    piece(name + "Trunk", pts_l + pts_r[::-1], 0.0, TRUNK, root)
    tx, tz = lean * hgt * 0.25, hgt
    for j, a in enumerate((-2.6, -2.0, -1.3, -0.5, 0.25, 0.9, 1.6, 2.4)):
        dx, dz = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
        ln = random.uniform(1.4, 2.1)
        nx, nz = -dz, dx
        pts = []
        for i in range(7):
            u = i / 6
            px, pz = tx + dx * ln * u, tz + dz * ln * u - 0.9 * ln * u * u * 0.5
            pts.append((px + nx * 0.18 * math.sin(u * math.pi), pz + nz * 0.18 * math.sin(u * math.pi)))
        back = [(tx + dx * ln * (i / 6), tz + dz * ln * (i / 6) - 0.45 * ln * (i / 6) ** 2) for i in range(6, -1, -1)]
        piece(name + f"Frond{j}", pts + back, -0.01 - 0.002 * j, FROND, root)
    return root
# ================================================================ Story 5 cast: the man on the ladder, the warners, the Sabbath-breakers.
# The apes are only ever dark silhouettes in shadow (no faces, no gore).
def palx(robe, robe_d, wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", belt="#3A2418"):
    return dict(robe=robe, robe_d=robe_d, wrap=wrap, wrap_d=wrap_d, skin=skin, skin_d=skin_d, sandal="#3A2A20", belt=belt, hood=_hexf(wrap_d, 0.85))


WARNER_P = palx("#E4DCCB", "#C6BCA8", wrap="#F4F0E6", wrap_d="#D8D2C4", belt="#8A7A60")
CLIMB_P = palx("#5A6E8A", "#46586E", wrap="#D08A3A", wrap_d="#A0662A", skin="#94603E", skin_d="#62402A", belt="#2A3446")
WC_P = [palx("#6A7A5A", "#525E46", wrap="#2E3E62", wrap_d="#202C48", skin="#86583A", skin_d="#5A3A26"), palx("#8A6E4A", "#6E5638", wrap="#F0E8D4", wrap_d="#A84A38", skin="#9A6A48", skin_d="#6A4630")]
FISH_P = [palx("#3E5E7A", "#2E4A62", wrap="#EDE6D6", wrap_d="#4A6A90", skin="#7E5236", skin_d="#553620", belt="#1C2A40"), palx("#7A3E2E", "#5E2E22", wrap="#8A7A62", wrap_d="#6E604C", skin="#A0704C", skin_d="#6E4A32"),
          dict(palx("#5A5A3A", "#46462C", wrap="#B0563A", wrap_d="#84402A", skin="#8A5A3C", skin_d="#5E3A28"), bare=True)]
OTHER_P = [palx("#4A4A6A", "#383852", wrap="#4A6A4E", wrap_d="#36503A"), dict(bare=True, **palx("#7A6430", "#5E4C24", wrap="#C8B89A", wrap_d="#7A5A3A", skin="#9A6A48", skin_d="#6A4630"))]
APE_C = "#1A1512"


def ape(name, loc, s=1.0, facing=1):
    """an ape as a flat dark silhouette (hunched, knuckles on the ground), always turned to the camera. Returns (root, head pivot, body)."""
    root = kit.empty(loc, name)
    face_cam(root)
    inn = pivot(name + "In", (0, 0, 0), root)
    inn.scale = (facing * s, s, s)
    m = flat(APE_C)
    body = pivot(name + "Body", (0, 0, 0), inn)
    # a chimp-like profile, knuckle-walking: long straight front arms, shoulders high, the back sloping down to a low rump,
    # short bent hind legs, a low head thrust forward with a heavy brow and a jutting muzzle
    piece(name + "Torso", curve([(-0.34, 0.48), (-0.26, 0.62), (-0.08, 0.76), (0.1, 0.84), (0.24, 0.8), (0.3, 0.66), (0.22, 0.5),
                                 (0.02, 0.4), (-0.26, 0.38)], 4), 0.0, m, body)
    piece(name + "LegB", [(-0.36, 0.48), (-0.2, 0.44), (-0.1, 0.26), (-0.04, 0.06), (0.06, 0.0), (-0.16, 0.0), (-0.18, 0.08), (-0.24, 0.24), (-0.36, 0.34)], 0.001, m, body)
    piece(name + "LegF", [(-0.24, 0.46), (-0.08, 0.42), (0.0, 0.24), (0.06, 0.05), (0.14, 0.0), (-0.06, 0.0), (-0.08, 0.08), (-0.12, 0.24), (-0.22, 0.36)], -0.001, m, body)
    piece(name + "ArmB", [(0.04, 0.8), (0.2, 0.8), (0.27, 0.42), (0.33, 0.07), (0.38, 0.0), (0.22, 0.0), (0.2, 0.08), (0.15, 0.42)], 0.002, m, body)
    piece(name + "ArmF", [(0.1, 0.78), (0.26, 0.76), (0.34, 0.42), (0.42, 0.07), (0.47, 0.0), (0.31, 0.0), (0.29, 0.08), (0.21, 0.42)], -0.002, m, body)
    piece(name + "Neck", [(0.12, 0.84), (0.26, 0.83), (0.36, 0.78), (0.38, 0.68), (0.3, 0.62), (0.16, 0.66)], -0.0005, m, body)
    H = pivot(name + "Head", (0.28, 0.0, 0.74), body)
    piece(name + "Skull", ell(0.07, 0.0, 0.1, 0.1, n=18), -0.001, m, H)
    piece(name + "Muzzle", ell(0.15, -0.045, 0.085, 0.06, n=14), -0.0012, m, H)
    piece(name + "Brow", ell(0.12, 0.045, 0.075, 0.032, n=10), -0.0011, m, H)
    piece(name + "Ear", ell(0.02, 0.02, 0.035, 0.045, n=10), -0.0013, m, H)
    sm_ = soft_glow("#0A0604", 0.0, name + "Shadow", power=1.2, alpha=0.5)[0]
    sh_ = card(name + "Shadow", 0.9 * s, 0.4 * s, (loc[0], loc[1], 0.012), sm_, upright=False)
    return root, H, body, sh_


# ================================================================ SET 1: the walled town at the sea (origin 0, 0, 0). The wall runs along y 5;
# the warners' side is toward the camera (y < 5), the Sabbath-breakers' quarter is behind it.
SAND = tex_mat("#B8A07C", var=0.08, scale=0.6, grime=0.0, img="aerial_sand", tile=3.0)
ground_poly("TownGround", [(-60, -40), (60, -40), (60, 60), (-60, 60)], 0, SAND)
ground_poly("Lane", [(-14, 1.2), (14, 1.2), (14, 4.95), (-14, 4.95)], 0.002, tex_mat("#A88E6C", var=0.08, scale=1.2, grime=0.0, img="gravelly_sand", tile=2.0))
ground_poly("Yard", [(-14, 5.3), (14, 5.3), (14, 9.2), (-14, 9.2)], 0.002, tex_mat("#9A8466", var=0.08, scale=1.2, grime=0.0, img="gravelly_sand", tile=2.0))
DAWN_SKY = card("TownSky", 300, 320, (0, 70, -8), vgrad_mat("TownSkyDawn", "#F2C8A0", "#7090B8", 0.55), base=True)
DAWN_SKYS = card("TownSkyS", 300, 320, (0, -70, -8), vgrad_mat("TownSkyDawnS", "#F2C8A0", "#7090B8", 0.55), base=True, yaw=180)
NIGHT_SKY = card("TownSkyN", 300, 320, (0, 69, -8), vgrad_mat("TownSkyNight", "#2A2448", "#0C1020", 0.5), base=True)
for i in range(30):
    card(f"TStar{i}", 0.12, 0.12, (random.uniform(-60, 60), 67, random.uniform(10, 40)), soft_glow("#E8EEFF", 1.5, f"TStar{i}", power=0.6)[0])
STARS = [o for o in bpy.data.objects if o.name.startswith("TStar")]
for k, (dist, col, amp, h0) in enumerate(((50, "#A8B0B4", 2.0, 0.6), (64, "#9AA2AA", 4.0, 1.6))):
    xs = [-90 + i * 6 for i in range(31)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.11 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"TownHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
# the dividing wall, with a gate (two leaves on hinges) and a bolt on the warners' side
WALLM = tex_mat("#8A7058", var=0.12, scale=1.4, grime=0.35, img="rough_block_wall", tile=1.4)
WALL_H = 3.2
for nm_, x0_, x1_, z0_ in (("WallL", -14, 1.0, 0.0), ("WallR", 2.6, 14, 0.0), ("WallTop", 1.0, 2.6, 2.55)):
    wall_poly(nm_, [(x0_, z0_), (x1_, z0_), (x1_, WALL_H), (x0_, WALL_H)], 0, WALLM, loc=(0, 5.0, 0))
    wall_poly(nm_ + "Back", [(x0_, z0_), (x1_, z0_), (x1_, WALL_H), (x0_, WALL_H)], 0, WALLM, loc=(0, 5.3, 0))
ground_poly("WallCap", [(-14, 4.95), (14, 4.95), (14, 5.35), (-14, 5.35)], WALL_H, flat("#5E4A3A"))
wall_poly("GateJambL", [(0.95, 0), (1.05, 0), (1.05, 2.6), (0.95, 2.6)], -0.01, flat("#4A3A2C"), loc=(0, 5.0, 0))
wall_poly("GateJambR", [(2.55, 0), (2.65, 0), (2.65, 2.6), (2.55, 2.6)], -0.01, flat("#4A3A2C"), loc=(0, 5.0, 0))
GATE = []
for k_, (hx_, sgn_) in enumerate(((1.05, 1), (2.55, -1))):
    h_ = kit.empty((hx_, 5.02, 0), f"GateHinge{k_}")
    lf_ = wall_poly(f"GateLeaf{k_}", [(0, 0), (0.75 * sgn_, 0), (0.75 * sgn_, 2.5), (0, 2.5)], 0.0,
                    tex_mat("#5A3A22", var=0.06, scale=3.0, grime=0.2, img="weathered_brown_planks_soft", tile=1.2, tk=0.5))
    lf_.parent = h_
    for j_ in range(3):
        wall_poly(f"GateStrap{k_}{j_}", [(0.05 * sgn_, 0.4 + 0.8 * j_), (0.7 * sgn_, 0.4 + 0.8 * j_), (0.7 * sgn_, 0.47 + 0.8 * j_), (0.05 * sgn_, 0.47 + 0.8 * j_)],
                  -0.008, flat("#2A2018")).parent = h_
    GATE.append(h_)
BOLT = kit.empty((1.8, 4.96, 1.25), "Bolt")
wall_poly("BoltBar", [(-0.7, -0.05), (0.7, -0.05), (0.7, 0.05), (-0.7, 0.05)], -0.02, flat("#3A2A1C")).parent = BOLT
for bx_ in (0.75, 2.85):
    wall_poly(f"BoltHook{bx_}", [(bx_ - 0.06, 1.15), (bx_ + 0.06, 1.15), (bx_ + 0.06, 1.35), (bx_ - 0.06, 1.35)], -0.03, flat("#2A2018"), loc=(0, 5.0, 0))
# the ladder leaning on the wall
LADDER = kit.empty((-1.5, 4.12, 0), "Ladder")
LADDER.rotation_euler = (math.radians(-13), 0, 0)
LWOOD = flat("#7A5634")
for sx_ in (-0.22, 0.22):
    wall_poly(f"LadderRail{sx_}", [(sx_ - 0.035, 0), (sx_ + 0.035, 0), (sx_ + 0.035, 3.25), (sx_ - 0.035, 3.25)], -0.02, LWOOD).parent = LADDER   # top just under the wall top: never across his chest from the far side
for j_ in range(10):
    wall_poly(f"LadderRung{j_}", [(-0.22, 0.28 + 0.31 * j_), (0.22, 0.28 + 0.31 * j_), (0.22, 0.32 + 0.31 * j_), (-0.22, 0.32 + 0.31 * j_)], -0.015, LWOOD).parent = LADDER
for ob_ in LADDER.children:                    # real thickness: the ladder reads as wood from the side too, not a paper strip
    m_ = ob_.modifiers.new("Thick", "SOLIDIFY"); m_.thickness = 0.07 if "Rail" in ob_.name else 0.045; m_.offset = 0
# houses: the warners' side (behind the camera, seen in reverse shots) and the closed quarter behind the wall
for i, (x, w, h, col) in enumerate(((-9.0, 4.0, 2.8, "#C4A87E"), (-4.5, 4.2, 3.0, "#CAB088"), (0.5, 4.4, 2.7, "#BEA27A"), (5.2, 4.0, 3.0, "#C8AC84"),
                                     (9.6, 4.2, 2.6, "#C0A47C"))):
    house(f"WHouse{i}", x, -4.6, w, 2.6, h, col, yaw=math.pi, windows=2)
for i, (x, w, h, col) in enumerate(((-9.0, 4.0, 3.4, "#B49A76"), (-4.6, 4.2, 3.8, "#AE9470"), (0.2, 4.4, 3.6, "#B89E78"), (4.8, 4.0, 3.9, "#AA906C"),
                                     (9.2, 4.4, 3.5, "#B29874"))):
    house(f"QHouse{i}", x, 10.8, w, 2.6, h, col, door="#3A2416", windows=2)
for i, (x, y, h, lean) in enumerate(((-6.5, 3.0, 4.8, -0.3), (6.8, 2.6, 5.2, 0.35), (-11, 8.0, 5.0, 0.3), (12, 7.5, 4.6, -0.3), (3.5, -8.0, 4.8, 0.2))):
    palm(f"TownPalm{i}", (x, y, 0), h, lean)
# the wall's shadow over the yard at dawn (the apes stand in it)
card("YardShade", 28, 3.8, (0, 7.2, 0.006), soft_glow("#1A120C", 0.0, "YardShade", power=0.6, alpha=0.45)[0], upright=False)
# torches by the gate (lit at night)
TORCH_M, TORCH_E = soft_glow("#FFC060", 3.0, "Torch", power=0.9)
TORCHES = [card(f"Torch{i}", 0.08, 0.18, (x_, 4.9, 2.25), TORCH_M) for i, x_ in enumerate((0.6, 3.0))]
TGLOW_M, TGLOW_E = soft_glow("#FFA050", 0.9, "TorchGlow", power=1.6, alpha=0.6)
TGLOWS = [card(f"TorchGlow{i}", 2.6, 2.6, (x_, 4.85, 2.2), TGLOW_M) for i, x_ in enumerate((0.6, 3.0))]
for i, x_ in enumerate((0.6, 3.0)):
    wall_poly(f"TorchHolder{i}", [(x_ - 0.03, 1.9), (x_ + 0.03, 1.9), (x_ + 0.03, 2.2), (x_ - 0.03, 2.2)], -0.03, flat("#2A2018"), loc=(0, 5.0, 0))
# people in the town
CLIMBER = Person("Climber", (-1.5, 3.7, 0), CLIMB_P, yaw=90, turban=True, beard="#1E1410", short_beard=True)
WARNER = Person("Warner", (-0.6, 3.2, 0), WARNER_P, yaw=0, turban=True, beard="#E6E2DA")
WCOMP = [Person("WComp0", (-1.4, 3.6, 0), WC_P[0], yaw=10, turban=False, beard="#2B1A12"),
         Person("WComp1", (-1.2, 2.6, 0), WC_P[1], yaw=-10, turban=True, beard="#1A120C", short_beard=True)]
FISHT = [Person(f"FishT{i}", (3.2 + 0.9 * i, 3.4 - 0.4 * (i % 2), 0), FISH_P[i], yaw=180, turban=(i == 0), hood=(i == 1), beard="#1E1410", short_beard=(i == 2))
         for i in range(3)]
OTHERS = [Person(f"Other{i}", (-3.6 + 0.8 * i, 1.8 + 0.3 * i, 0), OTHER_P[i], yaw=-35 + 20 * i, turban=(i == 0), beard="#2B1A12", short_beard=bool(i)) for i in range(2)]
# at dawn, after the apes are seen: the warner and two of his people at the open gate, facing into the yard
GMEN = [Person("WarnerG", (1.5, 5.6, 0), WARNER_P, yaw=90, turban=True, beard="#E6E2DA"),
        Person("WCompG0", (2.4, 5.9, 0), WC_P[0], yaw=80, turban=False, beard="#2B1A12"),
        Person("WCompG1", (0.7, 5.9, 0), WC_P[1], yaw=100, turban=True, beard="#1A120C", short_beard=True)]
# the apes: start in the yard behind the wall
APE_POS = [(0.6, 7.6, 1), (1.9, 8.1, -1), (3.0, 7.3, -1), (-0.8, 8.3, 1), (2.6, 9.0, -1), (-2.0, 7.2, 1)]
APES = [ape(f"Ape{i}", (x_, y_, 0), 1.0 + 0.1 * ((i * 7) % 3) / 2, f_) for i, (x_, y_, f_) in enumerate(APE_POS)]
close_set("town")

# ================================================================ SET 2: the shore (origin 300, 0, 0): the sea from y 4, boats, the fishermen; the fish.
X2 = 300
ground_poly("Sea", [(X2 - 100, 4.0), (X2 + 100, 4.0), (X2 + 100, 140), (X2 - 100, 140)], -0.02, tex_mat("#4E7A8E", var=0.08, scale=0.3, grime=0.0))
shore_ = [(X2 + x, 4.0 + 0.25 * math.sin(x * 0.7)) for x in range(-60, 61, 2)]
ground_poly("Beach", [(X2 - 60, -40)] + shore_ + [(X2 + 60, -40)], 0.0, tex_mat("#C8B08C", var=0.08, scale=0.5, grime=0.0, img="aerial_sand", tile=3.0))
ground_poly("Foam", [(x, y + 0.25) for x, y in shore_] + [(x, y - 0.06) for x, y in reversed(shore_)], 0.003, flat("#E2EAEE"))
card("SeaSky", 300, 320, (X2, 130, -8), vgrad_mat("SeaSky", "#F0D8B8", "#6E9AC0", 0.55), base=True)
card("SeaSkyS", 300, 320, (X2, -70, -8), vgrad_mat("SeaSkyS", "#F0D8B8", "#6E9AC0", 0.55), base=True, yaw=180)
for i, (x, y, w, h, col) in enumerate(((-11, 0.5, 3.6, 2.6, "#C4A87E"), (-15, 2.5, 3.8, 2.9, "#BEA27A"), (-19, 0.8, 4.0, 2.7, "#C8AC84"),
                                         (12, -0.5, 3.6, 2.5, "#C0A47C"), (16, 1.6, 4.0, 3.0, "#C6AA82"))):
    house(f"SeaHouse{i}", X2 + x, y, w, 2.6, h, col, windows=2)
for i, (x, y, h, lean) in enumerate(((-8, 2.0, 4.8, 0.3), (8.5, 1.5, 5.2, -0.35), (-13, -2.5, 4.4, 0.2))):
    palm(f"SeaPalm{i}", (X2 + x, y, 0), h, lean)
BOATW = tex_mat("#6A4A2E", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.0)
for i, (x, y, yw) in enumerate(((4.5, 2.6, 15), (6.6, 2.0, -10), (-5.0, 2.8, 5))):
    b_ = kit.empty((X2 + x, y, 0), f"Boat{i}")
    b_.rotation_euler = (0, 0, math.radians(yw))
    wall_poly(f"BoatHull{i}", [(-1.4, 0.35), (1.4, 0.35), (1.1, 0.0), (-1.1, 0.0)], 0.0, BOATW).parent = b_
    wall_poly(f"BoatRim{i}", [(-1.45, 0.32), (1.45, 0.32), (1.45, 0.38), (-1.45, 0.38)], -0.005, flat("#3A2A1C")).parent = b_
# the hung nets by the boats (idle on the Sabbath)
NETM = flat("#3A3A34")
for i in range(9):
    wall_poly(f"HangNetV{i}", [(-1.8 + 0.4 * i, 0.2), (-1.78 + 0.4 * i, 0.2), (-1.78 + 0.4 * i, 1.6), (-1.8 + 0.4 * i, 1.6)], 0.0, NETM, loc=(X2 + 1.5, 1.0, 0))
for j in range(5):
    wall_poly(f"HangNetH{j}", [(-1.8, 0.3 + 0.3 * j), (1.4, 0.3 + 0.3 * j), (1.4, 0.32 + 0.3 * j), (-1.8, 0.32 + 0.3 * j)], 0.0, NETM, loc=(X2 + 1.5, 1.0, 0))
# the fish: backs and fins at the surface, everywhere close to shore (only on the Sabbath)
FISHM, RIPM, SHEENM = flat("#2C4654"), flat("#8EAEBC"), flat("#B8C8D0")
FISH = []
for i in range(110):
    fx_, fy_ = X2 + random.uniform(-9, 9), random.uniform(4.5, 14)
    r_ = kit.empty((fx_, fy_, 0.0), f"Fish{i}")
    a_ = random.uniform(0, 6.28)
    l_ = random.uniform(0.35, 0.6)
    r_.rotation_euler = (0, 0, a_)
    ground_poly(f"FishBack{i}", ell(0, 0, l_, 0.26 * l_, n=12), 0.0, FISHM).parent = r_
    ground_poly(f"FishSheen{i}", ell(0.05 * l_, 0.04 * l_, 0.6 * l_, 0.08 * l_, n=10), 0.003, SHEENM).parent = r_
    ground_poly(f"FishTail{i}", [(-l_ * 0.9, 0), (-l_ * 1.3, 0.16 * l_), (-l_ * 1.3, -0.16 * l_)], 0.0, FISHM).parent = r_
    FISH.append(r_)
# the trick: channels dug from the sea into the sand, nets on posts; the trapped fish; the baskets
CHANNELS = []
for i, cx_ in enumerate((-3.0, 0.0, 3.0)):
    CHANNELS.append(ground_poly(f"Channel{i}", [(X2 + cx_ - 0.35, 4.2), (X2 + cx_ + 0.35, 4.2), (X2 + cx_ + 0.3, 1.4), (X2 + cx_ - 0.3, 1.4)], 0.004,
                                flat("#4A6C7C")))
    CHANNELS.append(ground_poly(f"ChannelBank{i}", [(X2 + cx_ - 0.55, 4.2), (X2 + cx_ + 0.55, 4.2), (X2 + cx_ + 0.5, 1.2), (X2 + cx_ - 0.5, 1.2)], 0.0035,
                                flat("#8A765A")))
NETS = []
for i, cx_ in enumerate((-3.0, 0.0, 3.0)):
    for px_ in (-0.9, 0.9):
        NETS.append(wall_poly(f"NetPost{i}{px_}", [(cx_ + px_ - 0.04, -0.2), (cx_ + px_ + 0.04, -0.2), (cx_ + px_ + 0.04, 0.9), (cx_ + px_ - 0.04, 0.9)], 0.0,
                              flat("#4A3420"), loc=(X2, 4.6, 0)))
    for j in range(7):
        NETS.append(wall_poly(f"NetV{i}{j}", [(cx_ - 0.9 + 0.3 * j, -0.1), (cx_ - 0.88 + 0.3 * j, -0.1), (cx_ - 0.88 + 0.3 * j, 0.75), (cx_ - 0.9 + 0.3 * j, 0.75)],
                              -0.005, NETM, loc=(X2, 4.6, 0)))
    for j in range(4):
        NETS.append(wall_poly(f"NetH{i}{j}", [(cx_ - 0.9, 0.0 + 0.22 * j), (cx_ + 0.9, 0.0 + 0.22 * j), (cx_ + 0.9, 0.02 + 0.22 * j), (cx_ - 0.9, 0.02 + 0.22 * j)],
                              -0.005, NETM, loc=(X2, 4.6, 0)))
TRAPPED = []
for i in range(18):
    cx_ = (-3.0, 0.0, 3.0)[i % 3]
    r_ = kit.empty((X2 + cx_ + random.uniform(-0.18, 0.18), random.uniform(1.6, 3.9), 0.006), f"Trapped{i}")
    ground_poly(f"TrappedBody{i}", ell(0, 0, 0.07, 0.24, n=10), 0.0, flat("#9AAAB4")).parent = r_
    TRAPPED.append(r_)
BASKETS = []
for i, bx_ in enumerate((-1.6, 1.5, 4.2)):
    b_ = kit.empty((X2 + bx_, 1.1, 0), f"Basket{i}")
    wall_poly(f"BasketBody{i}", curve([(-0.35, 0.45), (0.35, 0.45), (0.28, 0.0), (-0.28, 0.0)], 2), 0.0, flat("#8A6A3A")).parent = b_
    for j in range(5):
        wall_poly(f"BasketFish{i}{j}", ell(-0.22 + 0.11 * j, 0.47, 0.09, 0.05, n=10), 0.005, flat("#B4C0C8")).parent = b_
    BASKETS.append(b_)
SEAFISHERS = [Person(f"SeaFisher{i}", (X2 - 0.9 + 0.9 * i, 1.6 + 0.3 * (i % 2), 0), FISH_P[i], yaw=-90 + (-25, 0, 25)[i], turban=(i == 0), hood=(i == 1),
                     beard="#1E1410", short_beard=(i == 2)) for i in range(3)]
close_set("sea")


# ================================================================ timeline: shots (absolute seconds of narration.wav), camera per shot
# (t0, set, cam_from, cam_to, aim_from, aim_to, lens)   positions relative to the set origin
TOP = (-1.5, 4.67, 3.5)                       # the man's head at the top of the ladder
WF = (-0.6, 3.2, 1.58)                        # the warner's face (daytime)
# viral cut: times are script times (the first cut's narration); NT(t) turns a time in the new voice into script time
S_GATE, S_CLIMB, S_RISE, S_FACE = NT(1.29), NT(3.65), NT(4.79), NT(5.85)     # "one side of town" / "A man climbed" / "to look over" / "What he saw"
S_SAVED = NT(63.2)                                                          # "Allah saved those who forbade the evil"
YARD_HEAD = (-1.5, 4.5, 3.62)                                              # his face above the wall top, seen from the closed side
SHOTS = [
    (0.00, "town", (-1.35, 7.4, 3.4), (-1.42, 7.0, 3.47), YARD_HEAD, YARD_HEAD, 36),                            # the hook: his face peering over the wall
    (S_GATE, "town", (2.3, 0.9, 1.5), (2.1, 1.6, 1.5), (1.8, 5.0, 1.4), (1.8, 5.0, 1.4), 32),                  # one side of town didn't open its doors
    (S_CLIMB, "town", (-4.4, 2.7, 1.2), (-4.2, 2.9, 2.0), (-1.5, 4.2, 1.3), (-1.5, 4.5, 2.6), 30),            # a man climbed a ladder
    (S_RISE, "town", (-1.2, 8.7, 2.95), (-1.25, 8.2, 3.1), YARD_HEAD, YARD_HEAD, 32),                          # from the closed side: his face rises over the wall
    (S_FACE, "town", (-1.4, 7.1, 3.45), (-1.45, 6.8, 3.5), YARD_HEAD, YARD_HEAD, 40),                           # what he saw...: push in on his face
    (8.10, "sea", (-6.0, -10.0, 6.0), (-4.0, -8.0, 5.0), (0.0, 10.0, 0.0), (0.0, 10.0, 0.0), 24),              # N2 go back to that town by the sea
    (11.70, "sea", (2.2, -2.6, 1.2), (1.6, -2.0, 1.2), (0.6, 3.0, 0.7), (0.6, 3.0, 0.7), 30),                  # forbade them to fish on the Sabbath
    (14.50, "sea", (1.0, 2.0, 2.3), (1.2, 2.7, 1.9), (2.0, 9.0, 0.0), (2.0, 9.0, 0.0), 28),                    # N3 the day the fish came
    (17.30, "sea", (0.4, 3.4, 0.55), (0.6, 3.6, 0.5), (1.0, 6.5, 0.0), (1.2, 6.5, 0.0), 35),                   # right up to the surface
    (18.95, "sea", (1.0, 2.0, 2.3), (1.1, 2.4, 2.1), (2.0, 9.0, 0.0), (2.0, 9.0, 0.0), 28),                    # every other day: none
    (21.30, "sea", (0.2, -1.4, 1.6), (0.1, -1.0, 1.6), (0.0, 1.8, 1.45), (0.0, 1.8, 1.45), 34),                # N4 some of them came up with a trick
    (23.25, "sea", (-3.6, -1.2, 1.7), (-3.0, -0.8, 1.6), (0.0, 4.0, 0.4), (0.0, 4.0, 0.4), 28),                # Friday: nets and channels
    (28.95, "sea", (2.4, -0.2, 1.3), (2.0, 0.2, 1.3), (0.0, 2.6, 0.8), (0.0, 2.6, 0.8), 32),                   # when the Sabbath ended, they collected them
    (33.45, "town", (0.8, -1.3, 1.7), (0.6, -0.9, 1.7), (0.8, 3.3, 1.3), (0.8, 3.3, 1.3), 28),                 # N5 one group warned them
    (34.95, "town", (-2.3, -0.2, 1.6), (-2.4, 0.1, 1.6), (-3.2, 2.0, 1.5), (-3.2, 2.0, 1.5), 36),              # another group said: why bother
    (39.55, "town", (0.75, 2.6, 1.6), (0.65, 2.75, 1.6), WF, WF, 44),                                          # W1 so we have an excuse before our Lord
    (44.40, "town", (2.9, 1.1, 1.4), (2.7, 1.6, 1.4), (1.8, 4.9, 1.3), (1.8, 4.9, 1.3), 30),                   # N6 at night the warners shut themselves off
    (46.75, "town", (3.2, 2.9, 0.9), (3.0, 3.1, 0.95), (1.6, 4.95, 1.3), (1.6, 4.95, 1.3), 32),              # they locked the doors
    (48.75, "town", (-4.0, 3.3, 1.4), (-3.95, 3.35, 1.45), TOP, TOP, 34),                                     # FREEZE: what did he see?
    (51.00, "town", (-3.6, 3.9, 3.55), (-3.45, 4.0, 3.6), (-1.5, 4.6, 3.15), (-1.5, 4.6, 3.1), 30),         # N7 then he looked down
    (52.55, "town", (-1.5, 5.0, 4.35), (-1.3, 5.4, 4.1), (0.4, 8.2, 0.5), (0.6, 8.0, 0.5), 28),                # they were apes
    (54.95, "town", (2.0, 0.6, 1.4), (2.0, 1.3, 1.4), (1.8, 6.5, 1.1), (1.8, 6.5, 1.0), 30),                   # N8 they opened the doors
    (56.15, "town", (2.2, 9.3, 1.5), (2.0, 9.0, 1.5), (1.7, 5.6, 1.2), (1.7, 5.6, 1.2), 30),                   # the apes knew their relatives
    (59.25, "town", (3.9, 6.1, 1.0), (3.75, 6.2, 1.0), (2.3, 6.1, 0.9), (2.3, 6.1, 0.9), 36),                  # came to them, smelled their clothes, wept
    (62.65, "town", (1.45, 7.3, 1.45), (1.45, 7.1, 1.48), (1.5, 5.6, 1.58), (1.5, 5.6, 1.58), 42),             # W2 didn't we forbid you?
    (64.20, "town", (2.7, 7.6, 1.25), (2.6, 7.45, 1.22), (1.5, 6.3, 0.85), (1.5, 6.3, 0.85), 36),            # N9 they nodded: yes
    (S_SAVED, "town", (2.05, 8.7, 1.3), (1.95, 8.3, 1.35), (1.8, 5.4, 1.5), (1.8, 5.4, 1.5), 32),              # Allah saved those who forbade the evil
    (67.10, "town", (-1.0, 2.0, 4.5), (-2.0, -1.5, 7.5), (0.5, 7.5, 0.5), (0.5, 7.5, 0.5), 26),                # N10 Allah said: be apes, despised
    (69.85, "town", (-1.3, 7.8, 3.36), (-1.35, 7.4, 3.4), YARD_HEAD, YARD_HEAD, 36),                            # (loops to his face over the wall)
]
END_T = 71.77
ORBIT = {8.10: 8, 14.50: -6, 23.25: 6, 33.45: -6, 52.55: 6, 56.15: -6, 67.10: 6}
FX = {0.00: dict(ease="in_out"),
      S_RISE: dict(ease="in_out"),
      S_FACE: dict(zoom=(40, 48), ease="in_out"),
      S_SAVED: dict(ease="in_out"),
      17.30: dict(ease="in_out"),
      39.55: dict(zoom=(42, 48)),
      46.75: dict(zoom=(32, 36)),
      48.75: dict(zoom=(32, 36)),
      51.00: dict(zoom=(30, 36), ease="in_out"),
      52.55: dict(ease="expo"),
      62.65: dict(zoom=(42, 48)),
      67.10: dict(ease="in_out"),
      69.85: dict(ease="in_out")}
EASE = {"in_out": smooth, "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u), "in": lambda u: u ** 3}
HANDHELD = {1.20: 0.012, 52.55: 0.03, 54.95: 0.02, 56.15: 0.016, 59.25: 0.014}
SMOOTH = {0.00, S_RISE, S_FACE, 8.10, 14.50, 18.95, 48.75, S_SAVED, 67.10, 69.85}
FREEZE = {48.75}
ORIG = {"town": (0, 0, 0), "sea": (X2, 0, 0)}

CAMV = {}
def wob(t, seed):
    """smooth deterministic noise in about -1..1 (the same in every render chunk)"""
    a, b, c = seed * 1.618, seed * 2.718, seed * 0.577
    return (math.sin(t * 6.283 + a) + 0.6 * math.sin(t * 13.38 + b) + 0.3 * math.sin(t * 29.5 + c)) / 1.9
SF = [q(s[0]) for s in SHOTS] + [q(END_T) + 1]



def shot_at(fr):
    i = max(k for k in range(len(SHOTS)) if SF[k] <= fr)
    return i


CAMPOS = {}
for fr in range(A0, A1 + 1):
    i = shot_at(max(1, fr))
    t0, st, c0, c1, a0_, a1_, lens = SHOTS[i][:7]
    u = (fr - SF[i]) / max(1, SF[i + 1] - SF[i] - 1)
    fx = FX.get(t0, {})
    e = EASE[fx["ease"]](u) if "ease" in fx else 0.3 * smooth(u) + 0.7 * u
    o = ORIG[st]
    if t0 in FREEZE:                         # FREEZE: slow motion feel, the camera still creeping in
        e = u * 0.7
    cp = tuple(x + y for x, y in zip(lerp(c0, c1, e), o))
    ap = tuple(x + y for x, y in zip(lerp(a0_, a1_, e), o))
    orb = ORBIT.get(t0, 0.0)
    if orb:
        ang = math.radians(orb) * (smooth(u) - 0.5)
        dx, dy = cp[0] - ap[0], cp[1] - ap[1]
        cp = (ap[0] + dx * math.cos(ang) - dy * math.sin(ang), ap[1] + dx * math.sin(ang) + dy * math.cos(ang), cp[2])
    tt, ts = fr / FPS, (fr - SF[i]) / FPS
    dist = math.dist(cp, ap)
    v = (Vector(ap) - Vector(cp)).normalized()
    rgt = v.cross(Vector((0, 0, 1))).normalized()
    upv = rgt.cross(v)
    drone = st == "map" or max(c0[2], c1[2]) >= 3.5
    focus_k, roll_x = 1.0, 0.0
    if drone or t0 in SMOOTH:
        # drone: steady glide, a slow float in the air, banking into its turn
        cp = tuple(Vector(cp) + rgt * 0.025 * wob(tt * 0.18, i + 1) + upv * 0.018 * wob(tt * 0.14, i + 5))
        roll_x = -0.07 * ORBIT.get(t0, 0.0) + 0.5 * wob(tt * 0.1, i + 9)
    else:
        # handheld: sway and breathing, small pan/tilt wander, a touch of roll, the operator settling the frame at the cut
        hh = HANDHELD.get(t0, 0.009)
        k = hh / 0.01
        cp = tuple(Vector(cp) + rgt * hh * wob(tt * 0.7, i + 2) + upv * hh * (0.8 * wob(tt * 0.9, i + 3) + 0.5 * math.sin(tt * 1.6))
                   + (rgt * wob(tt * 7.0, i + 4) + upv * wob(tt * 8.3, i + 6)) * 0.0012 * k)
        ang = math.radians(0.3 * k)
        settle = math.exp(-ts / 0.22) * math.cos(6.283 * ts / 0.55)
        sx_, sz_ = (1 if i % 2 else -1), (1 if i % 3 else -1)
        ap = tuple(Vector(ap) + rgt * dist * (ang * wob(tt * 0.5, i + 7) + math.radians(1.1) * settle * sx_)
                   + upv * dist * (ang * 0.7 * wob(tt * 0.6, i + 8) + math.radians(0.6) * settle * sz_))
        roll_x = 0.6 * k * wob(tt * 0.4, i + 10)
        focus_k = 1.0 + 0.12 * math.exp(-ts / 0.18)            # focus pulled in at the start of the shot
    CAM.location, AIM.location = cp, ap
    CAMPOS[fr] = cp
    if "zoom" in fx:
        ze = EASE[fx["zease"]](u) if "zease" in fx else e
        lens = fx["zoom"][0] + (fx["zoom"][1] - fx["zoom"][0]) * ze
    CAM.data.lens = lens
    CAMV[fr] = (tuple(cp), tuple(ap), lens)
    CAM.data.keyframe_insert("lens", frame=L(fr))
    # dutch tilt: the camera's up direction (the aim's Z axis) turned about the view direction
    r0, r1 = fx.get("roll", (0.0, 0.0))
    v = (Vector(ap) - Vector(cp)).normalized()
    up = Vector((0, 0, 1))
    up = (up - v * up.dot(v)).normalized()
    up = Quaternion(v, math.radians(r0 + (r1 - r0) * e + roll_x)) @ up
    AIM.rotation_quaternion = up.to_track_quat("Z", "Y")
    AIM.keyframe_insert("rotation_quaternion", frame=L(fr))
    DOF.focus_distance = max(0.3, dist * 0.98 * focus_k)
    DOF.aperture_fstop = 3.2 if st == "map" else 1.8
    CAM.keyframe_insert("location", frame=L(fr))
    AIM.keyframe_insert("location", frame=L(fr))
    DOF.keyframe_insert("focus_distance", frame=L(fr))
    DOF.keyframe_insert("aperture_fstop", frame=L(fr))
for fc in kit._fcurves(CAM) + kit._fcurves(AIM) + kit._fcurves(CAM.data):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
# ================================================================ acting (absolute seconds)
def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


def move(P, keys):
    for t_, p_ in keys:
        for r_ in P.v.values():
            r_.place(q(t_), p_)


def wins(obs, w):
    for o_ in obs:
        WIN[o_] = w
        for c_ in tree(o_):
            WIN[c_] = w


# --- the man on the ladder: at the top in the hook, then we see him climb; he looks over and down
BOT, TOPP = (-1.5, 4.0, 0), (-1.5, 4.4, 1.75)   # on the ladder's slope (y = 4.12 + 0.23 z, minus a little); shoulders at the wall top
TOPP2 = (-1.5, 4.5, 2.15)                       # the opening: one rung higher, so from the closed side his face clears the wall
move(CLIMBER, [(0.0, TOPP2), (1.15, TOPP2), (1.2, BOT), (4.3, BOT)])   # the hook: his face over the wall
for fr in run(4.3, 6.1, 2):
    u = (T(fr) - 4.3) / 1.8
    p_ = lerp(BOT, TOPP2, u)
    for r_ in CLIMBER.v.values():
        r_.place(fr, (p_[0], p_[1], p_[2] + 0.03 * math.sin(u * 6 * math.pi)))
move(CLIMBER, [(6.1, TOPP2), (8.1, TOPP2), (8.15, TOPP), (69.75, TOPP), (69.8, TOPP2)])   # the end loops to the hook
CLIMBER.window([(0.0, 8.1), (48.7, 54.95), (69.8, 200)])
CLIMBER.force.append((0.0, 200, "side"))        # always in profile: a flat back view reads as cardboard
for t_ in (6.1, 51.0):
    CLIMBER.force.append((t_, t_ + 1.55 if t_ == 51.0 else t_ + 2.0, "side"))
CLIMBER.force.append((S_RISE, NT(8.1), "front"))
CLIMBER.force.append((0.0, S_GATE, "front"))     # the hook
CLIMBER.force.append((69.8, 200, "front"))       # the loop back to the hook  # seen from the closed side of the wall: his face over the top
# arms: from behind, hands grip the wall top (elbows out); climbing, hands go rung over rung; side-on at the top, forearms rest on the wall
REST, RE_, PULL = (75, 30), (190, 0), (116, 40)   # profile: forearms on the wall top; reach up the rails; pull in at chest
LEAN = REST
FREST = (16, 6)                                   # the opening, seen from the front over the wall: arms down behind the wall
def climb_arm(first):
    k_ = [(0, FREST), (1.15, FREST), (1.2, (154, 0)), (4.3, (154, 0))]
    for j_, t_ in enumerate((4.6, 4.9, 5.2, 5.5, 5.8)):
        k_.append((t_, RE_ if (j_ % 2 == 0) == first else PULL))
    k_ = [kk_ for kk_ in k_ if kk_[0] < S_RISE - 0.05]  # once we watch him from the closed side, his hands stay on the ladder, behind the wall
    k_ += [(S_RISE - 0.04, k_[-1][1]), (S_RISE, FREST), (8.1, FREST), (8.15, REST), (48.6, LEAN), (50.95, LEAN), (51.0, REST), (52.5, REST), (52.55, LEAN), (69.75, LEAN), (69.8, FREST)]
    return k_
for i_ in (0, 1):
    k_ = climb_arm(i_ == 0)
    CLIMBER.arm(i_, [(t_, v_[0]) for t_, v_ in k_])
    CLIMBER.elbow(i_, [(t_, v_[1]) for t_, v_ in k_])
CLIMBER.head_keys([(0, 0, 0, 0), (6.6, 0, 0, 0), (7.0, 0.01, -0.02, 14), (8.1, 0.01, -0.02, 14),
                   (48.6, 0, 0, 0), (51.6, 0, 0, 0), (52.0, 0.01, -0.025, 16), (55.0, 0.01, -0.025, 16), (69.8, 0, 0, 0)])

# --- the gate: shut at dawn; open in the day; shut and bolted at night; opened again at dawn
for h_, sg_ in zip(GATE, (1, -1)):
    ks_ = [(0.0, 0), (33.3, 0), (33.4, 80), (45.6, 80), (46.6, 0), (55.3, 0), (55.95, 78)]
    kit.key(h_, "rotation_euler", [(L(q(t_)), (0, 0, math.radians(a_ * sg_))) for t_, a_ in ks_], ease="in_out")
kit.key(BOLT, "location", [(L(q(t_)), (x_, 4.96, 1.25)) for t_, x_ in
                           ((0.0, 1.8), (33.3, 1.8), (33.4, 0.3), (46.8, 0.3), (47.4, 1.8), (55.0, 1.8), (55.3, 0.3))], ease="in_out")
# --- sky and torches: night only between 44.4 and 48.75
wins([NIGHT_SKY] + STARS + TORCHES + TGLOWS, [(44.35, 48.75)])
wins([DAWN_SKY, DAWN_SKYS], [(0.0, 44.35), (48.75, 200)])
ekeys(TORCH_E, [(44.4, 3.0), (46.0, 3.4), (47.5, 2.8)])

# --- the day: the warner and his people face the fishermen with their catch; the others shrug
for P_ in [WARNER] + WCOMP + FISHT + OTHERS:
    P_.window([(33.4, 44.4)])
    P_.breathe(33.4, 44.5)
    for i_ in (0, 1):
        P_.arm(i_, [(33.4, 4)]); P_.elbow(i_, [(33.4, -5)])
WARNER.arm(1, [(33.8, 4), (34.2, 50), (35.0, 45), (35.4, 4)])            # he points to the fishermen
WARNER.elbow(1, [(33.8, -5), (34.2, 10), (35.0, 8), (35.4, -5)])
WARNER.talk(39.64, 44.05, gain=1.2)
WARNER.arm(0, [(40.2, 4), (40.6, 22), (43.4, 20), (43.9, 4)])            # a hand to his chest
WARNER.elbow(0, [(40.2, -5), (40.6, 120), (43.4, 115), (43.9, -5)])
WARNER.head_keys([(39.5, 0, 0, 0), (41.4, 0, 0.012, 6), (42.6, 0, 0.0, -3), (43.6, 0, 0.004, 2)])
for k_, P_ in enumerate(OTHERS):                                          # "why bother?": a shrug, palms out
    P_.arm(0, [(35.9, 4), (36.3, 30), (38.2, 28), (38.7, 4)]); P_.arm(1, [(35.9, 4), (36.3, 30), (38.2, 28), (38.7, 4)])
    P_.elbow(0, [(35.9, -5), (36.3, 60), (38.2, 55), (38.7, -5)]); P_.elbow(1, [(35.9, -5), (36.3, 60), (38.2, 55), (38.7, -5)])
    P_.head_keys([(35.8, 0, 0, 0), (36.3, 0, 0.012, 8 if k_ else -8), (38.4, 0, 0.01, 6 if k_ else -6), (38.8, 0, 0, 0)])
# the olive-robed man of "the others" is the drawn character (sheet 4, sharpened 4x) instead of the paper-doll one
import sys as _sys
_SHOTS = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s5-sabbath/env.json"))), "..")
_sys.path.insert(0, os.path.join(_SHOTS, "helpers"))
import sheetman  # noqa: E402
OTHERS[1].window([(900.0, 900.1)])                                        # the old one is never seen
OLIVE = sheetman.SheetMan("Olive", os.path.join(_SHOTS, "characters", "cut12hd", "s4"), 1.74, CAM, L=L, hold=False)
OLIVE_POS, OLIVE_YAW = (-2.8, 2.1, 0.0), -20.0                           # beside his friend, turned towards the warners
window(OLIVE.root, [(33.4, 44.4)])
for fr in sorted(CAMV):
    if q(33.3) <= fr <= q(44.5):
        t_ = T(fr)
        shrug_ = smooth((t_ - 35.9) / 0.4) * (1 - smooth((t_ - 38.2) / 0.5))   # "why warn them?": a small lift of the shoulders
        OLIVE.key(fr, OLIVE_POS, OLIVE_YAW, CAMV[fr][0], 0.004 * math.sin(t_ * 1.9) + 0.012 * shrug_, 0.4 * math.sin(t_ * 0.8))
for k_, P_ in enumerate(FISHT):
    P_.head_keys([(33.4, 0, 0, 0), (34.3, 0, 0.008, 5 * (1 if k_ % 2 else -1)), (36.0, 0, 0.0, 0)])

# --- dawn at the gate: the men walk in; the apes come to them, smell their clothes and weep; one nods
# they wait at the gate on their side (there from the first frame of the shot), then go in one by one through the
# middle of the opening (x 1.0-2.6, wall y 5.0-5.3) and spread out to their places in the yard
GDOOR = (1.8, 5.15, 0)
for k_, (P_, (x_, y_), (sx_, sy_)) in enumerate(zip(GMEN, ((1.5, 5.6), (2.4, 5.9), (0.7, 5.9)), ((1.8, 3.9), (1.55, 3.3), (2.05, 2.7)))):
    S_, F_ = (sx_, sy_, 0), (x_, y_, 0)
    ta_ = 55.55 + 0.3 * k_
    tb_ = ta_ + math.dist(S_, GDOOR) / 1.4
    tc_ = tb_ + math.dist(GDOOR, F_) / 1.4
    P_.window([(54.9, 69.85)])
    P_.walk(ta_, tb_, S_, GDOOR, period=0.6)
    P_.walk(tb_, tc_, GDOOR, F_, period=0.6)
    move(P_, [(54.9, S_), (ta_ - 0.02, S_), (tb_, GDOOR), (tc_, F_)])   # (pinned: walks key only a chunk's own frames)
    P_.breathe(tc_, 69.9)
    for i_ in (0, 1):
        P_.arm(i_, [(55.0, 4)]); P_.elbow(i_, [(55.0, -5)])
GMEN[0].talk(62.73, 63.92, gain=1.3)
GMEN[0].head_keys([(56.1, 0, 0, 0), (62.6, 0, -0.01, 6), (64.0, 0, -0.012, 8), (66.8, 0, -0.016, 10)])
GMEN[1].head_keys([(56.1, 0, 0, 0), (59.6, 0, -0.012, 8), (62.4, 0, -0.012, 6)])
GMEN[1].arm(0, [(59.4, 4), (59.9, 14), (62.4, 12)]); GMEN[1].elbow(0, [(59.4, -5), (59.9, 40), (62.4, 38)])   # he draws back his hand
APE_TO = {0: (1.5, 6.45), 1: (2.4, 6.4), 2: (0.85, 6.5), 3: (-0.2, 7.6), 4: (2.9, 7.7), 5: (-1.1, 7.0)}
for i_, (root_, H_, body_, sh_) in enumerate(APES):
    x0_, y0_, _ = APE_POS[i_]
    x1_, y1_ = APE_TO[i_]
    ks_, ss_ = [(L(q(0.0)), (x0_, y0_, 0)), (L(q(56.2 + 0.25 * i_)), (x0_, y0_, 0))], []
    for fr in run(56.2 + 0.25 * i_, 58.9 + 0.2 * i_, 2):
        u = (T(fr) - 56.2 - 0.25 * i_) / (2.7 - 0.05 * i_)
        u = max(0.0, min(1.0, u))
        x_, y_ = x0_ + (x1_ - x0_) * smooth(u), y0_ + (y1_ - y0_) * smooth(u)
        ks_.append((L(fr), (x_, y_, 0.04 * abs(math.sin(u * 7 * math.pi)))))
        ss_.append((L(fr), (x_, y_, 0.012)))
    ks_.append((L(q(59.2 + 0.2 * i_)), (x1_, y1_, 0)))
    ss_ = [(L(q(56.2 + 0.25 * i_)), (x0_, y0_, 0.012))] + ss_ + [(L(q(59.2 + 0.2 * i_)), (x1_, y1_, 0.012))]
    kit.key(root_, "location", ks_, ease="linear")
    if ss_:
        kit.key(sh_, "location", ss_, ease="linear")
    wins([root_, sh_], [(51.0, 200)])
    WIN[sh_] = [(51.0, 200)]
    hk_ = [(0.0, 0.0), (55.5, 0.0), (56.0, 0.15 * (1 if i_ % 2 else -1)), (58.0, 0.05)]
    kit.key(H_, "rotation_euler", [(L(q(t_)), (0, a_, 0)) for t_, a_ in hk_], ease="in_out")
# ape 1 smells the man's robe, then weeps (its shoulders shake)
_, H1, B1, _ = APES[1]
kit.key(B1, "rotation_euler", [(L(q(59.3)), (0, 0, 0)), (L(q(60.2)), (0, math.radians(14), 0)), (L(q(62.3)), (0, math.radians(12), 0)), (L(q(63.0)), (0, 0, 0))],
        ease="in_out")
kit.key(H1, "rotation_euler", [(L(q(59.3)), (0, 0.05, 0)), (L(q(60.4)), (0, math.radians(-10), 0)), (L(q(61.3)), (0, math.radians(18), 0))], ease="in_out")
for fr in run(61.4, 63.2, 2):
    B1.location = (0, 0, 0.012 * abs(math.sin(T(fr) * 14)))
    B1.keyframe_insert("location", frame=L(fr))
_, H2, B2, _ = APES[2]
for fr in run(60.0, 62.6, 2):
    B2.location = (0, 0, 0.01 * abs(math.sin(T(fr) * 12 + 1)))
    B2.keyframe_insert("location", frame=L(fr))
# ape 0 nods: yes
_, H0, _, _ = APES[0]
kit.key(H0, "rotation_euler", [(L(q(t_)), (0, math.radians(a_), 0)) for t_, a_ in
                               ((64.5, 0), (64.9, 24), (65.3, 0), (65.75, 24), (66.2, 0), (66.6, 10))], ease="in_out")

# --- the shore: fish crowd the surface on the Sabbath; none on other days
for i_, f_ in enumerate(FISH):
    x_, y_, _ = f_.location
    ph_ = random.uniform(0, 6.28)
    ks_ = []
    for fr in run(14.4, 18.95, 3):
        t = T(fr)
        ks_.append((L(fr), (x_ + 0.15 * math.sin(t * 0.8 + ph_), y_ - 0.25 * (t - 14.4) * (0.5 + 0.5 * math.sin(ph_)), 0.03 * math.sin(t * 5 + ph_) - 0.01)))
    kit.key(f_, "location", ks_, ease="linear")
wins(FISH, [(14.4, 18.95)])
wins(CHANNELS + NETS, [(23.2, 200)])
for i_, f_ in enumerate(TRAPPED):
    x_, y_, z_ = f_.location
    ks_ = []
    for fr in run(26.0, 31.0, 3):
        t = T(fr)
        ks_.append((L(fr), (x_ + 0.05 * math.sin(t * 7 + i_), y_ + 0.1 * math.sin(t * 2 + i_), z_)))
    kit.key(f_, "location", ks_, ease="linear")
    kit.key(f_, "scale", [(L(q(29.6 + 0.08 * i_)), (1, 1, 1)), (L(q(29.9 + 0.08 * i_)), (0.01, 0.01, 0.01))])
wins(TRAPPED, [(26.0, 31.4)])
wins(BASKETS, [(28.9, 200)])
for k_, b_ in enumerate(BASKETS):
    for j_, c_ in enumerate(tree(b_)[1:]):
        if "Fish" in c_.name:
            a_ = 29.6 + 0.2 * j_ + 0.3 * k_
            kit.key(c_, "scale", [(L(q(a_ - 0.01)), (0.01, 0.01, 0.01)), (L(q(a_ + 0.15)), (1, 1, 1))], ease="out")
SPOS = {21.0: [(-0.6, 1.7), (0.0, 2.1), (0.6, 1.7)], 23.2: [(-2.3, 1.6), (0.7, 1.5), (3.7, 1.6)], 28.9: [(-1.0, 1.6), (-0.65, 2.2), (1.0, 1.8)]}   # on the sand beside the channel, in the collecting shot
for k_, P_ in enumerate(SEAFISHERS):
    p0_, p1_, p2_ = ((X2 + v_[k_][0], v_[k_][1], 0) for v_ in SPOS.values())
    ks_ = [(21.0, p0_), (23.18, p0_), (23.2, p1_), (28.88, p1_), (28.9, p2_)]
    move(P_, ks_)
    P_.window([(21.2, 33.5)])
    P_.breathe(21.2, 33.5)
    P_.head_keys([(21.2, 0, 0, 0), (21.6, 0.004 * (1 - k_), -0.012, (-8, 0, 8)[k_]), (23.1, 0, -0.01, 0), (31.0, 0, 0, 0)])
    # Friday: digging and hauling (arms down and up); Sunday: lifting the fish into the baskets
    a0_, e0_ = [(21.2, 4)], [(21.2, -5)]
    for j_ in range(6):
        t_ = 23.4 + 0.42 * j_ + 0.13 * k_
        a0_ += [(t_, 25), (t_ + 0.21, 8)]
        e0_ += [(t_, 70), (t_ + 0.21, 20)]
    for j_ in range(4):
        t_ = 29.3 + 0.45 * j_ + 0.1 * k_
        a0_ += [(t_, 10), (t_ + 0.22, 30)]
        e0_ += [(t_, 10), (t_ + 0.22, 60)]
    a0_ += [(31.0, 4)]; e0_ += [(31.0, -5)]
    for i_ in (0, 1):
        P_.arm(i_, a0_); P_.elbow(i_, e0_)

# ================================================================ views: each man shows the drawing that matches the camera's angle to him
def runs(seq):
    """{frame: key} -> {key: [(t0, t1)]} in seconds such that q(t) gives back the frames"""
    out, cur, f0 = {}, None, None
    for fr in sorted(seq) + [None]:
        k = seq.get(fr) if fr is not None else None
        if fr is not None and k == cur and fr == prev + 1:
            prev = fr
            continue
        if cur is not None:
            out.setdefault(cur, []).append((T(f0), T(prev + 1)))
        cur, f0, prev = k, fr, fr
    return out


def own_wins(base, extra):
    if base is None:
        return extra
    return [(max(a0, b0), min(a1, b1)) for a0, a1 in base for b0, b1 in extra if max(a0, b0) < min(a1, b1)]


VIEW_LOG = {}
for P_ in Person.ALL:
    fx_, fy_ = math.cos(P_.yaw), math.sin(P_.yaw)
    seq, mir, cur = {}, {}, None
    for fr in range(A0, A1 + 1):
        if fr not in CAMPOS:
            continue
        px_, py_, _ = P_.pos(fr)
        cx_, cy_ = CAMPOS[fr][0] - px_, CAMPOS[fr][1] - py_
        d_ = math.hypot(cx_, cy_) or 1e-6
        c_ = (cx_ * fx_ + cy_ * fy_) / d_                 # 1: the camera is in front of him, -1: behind
        h_ = 0.08 if cur else 0.0                          # a little hysteresis: no flicker on the threshold
        if cur == "front":
            v_ = "front" if c_ > 0.5 - h_ else ("back" if c_ < -0.5 else "side")
        elif cur == "back":
            v_ = "back" if c_ < -0.5 + h_ else ("front" if c_ > 0.5 else "side")
        elif cur == "side":
            v_ = "front" if c_ > 0.5 + h_ else ("back" if c_ < -0.5 - h_ else "side")
        else:
            v_ = "front" if c_ > 0.5 else ("back" if c_ < -0.5 else "side")
        for t0_, t1_, k_ in P_.force:
            if t0_ <= T(fr) <= t1_:
                v_ = k_
        cur = v_
        seq[fr] = v_
        mir[fr] = 1 if fx_ * (-cy_) + fy_ * cx_ > 0 else -1   # side view: he faces screen right or left
    wv = runs(seq)
    VIEW_LOG[P_.name] = {k: [(round(a0, 2), round(a1, 2)) for a0, a1 in w] for k, w in wv.items()}
    for k, r in P_.v.items():
        w = own_wins(P_.wins, wv.get(k, []))
        for o in tree(r.root) + [r.shadow]:
            WIN[o] = w
    inn = P_.v["side"].inner
    for fr, m_ in mir.items():
        inn.scale.x = m_
        inn.keyframe_insert("scale", index=0, frame=L(fr))
    for fc in kit._fcurves(inn):
        if fc.data_path == "scale" and fc.array_index == 0:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
# ================================================================ flat-character audit (only with --arg audit=<file>): every frame where a person
# is on screen, large enough to read, in a back or side view (flat cut-out angles). Summarised by shots/helpers/flat_audit.py.
if a.get("audit"):
    _rows = []
    for fr in sorted(CAMV):
        cp_, ap_, lens_ = CAMV[fr]
        f_ = (Vector(ap_) - Vector(cp_)).normalized(); r_ = f_.cross(Vector((0, 0, 1))).normalized(); u_ = r_.cross(f_)
        tv_ = 18.0 / lens_; th_ = tv_ * float(a.get("aspect", 0.5625))      # vertical Short: width / height
        t_ = T(fr)
        for P_ in Person.ALL:
            if P_.wins is not None and not any(w0 <= t_ <= w1 for w0, w1 in P_.wins):
                continue
            vl_ = VIEW_LOG.get(P_.name, {})
            v_ = next((k for k, ws in vl_.items() if any(w0 <= t_ <= w1 for w0, w1 in ws)), None)
            if v_ not in ("back", "side"):
                continue
            px_, py_, pz_ = P_.pos(fr)
            d_ = Vector((px_, py_, pz_ + 0.9)) - Vector(cp_); z_ = d_.dot(f_)
            if z_ <= 0.2:
                continue
            x_, y_ = d_.dot(r_) / z_, d_.dot(u_) / z_
            if abs(x_) > th_ * 1.05 or abs(y_) > tv_ * 1.1:
                continue
            _rows.append((round(t_, 3), P_.name, v_, round(x_ / th_, 2), round(1.75 / z_ / (2 * tv_), 3)))
    json.dump(_rows, open(a.get("audit"), "w"))

LF = bpy.data.node_groups.new("LightField", "ShaderNodeTree")
LF.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
_ln = LF.nodes
_go = _ln.new("NodeGroupOutput")
_geo = _ln.new("ShaderNodeNewGeometry")
_xyz = _ln.new("ShaderNodeSeparateXYZ")
LF.links.new(_geo.outputs["Position"], _xyz.inputs[0])


def _m(op, a_, b_=None, clamp=False):
    n = _ln.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for k_, v_ in enumerate((a_, b_)):
        if v_ is None:
            continue
        if isinstance(v_, (int, float)):
            n.inputs[k_].default_value = v_
        else:
            LF.links.new(v_, n.inputs[k_])
    return n.outputs[0]


def _v(op, a_, b_=None, scale=None):
    n = _ln.new("ShaderNodeVectorMath")
    n.operation = op
    for k_, v_ in enumerate((a_, b_)):
        if v_ is None:
            continue
        if isinstance(v_, tuple):
            n.inputs[k_].default_value = v_
        else:
            LF.links.new(v_, n.inputs[k_])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = scale
        else:
            LF.links.new(scale, n.inputs["Scale"])
    return n.outputs[0]


def _val(name, v):
    n = _ln.new("ShaderNodeValue")
    n.name = name
    n.outputs[0].default_value = v
    return n


def _col(hx, k=1.0):
    c = kit.rgb(hx)
    return (c[0] * k, c[1] * k, c[2] * k)


X_, Y_ = _xyz.outputs["X"], _xyz.outputs["Y"]
g1, g2, g3 = _m("GREATER_THAN", X_, 150.0), _m("GREATER_THAN", X_, 450.0), _m("GREATER_THAN", X_, 750.0)
in_road, in_room = _m("SUBTRACT", 1.0, g1), _m("SUBTRACT", g1, g2)
X_ = _xyz.outputs["X"]
g1 = _m("GREATER_THAN", X_, 150.0)
in_town, in_sea = _m("SUBTRACT", 1.0, g1), g1
TOWN_AMB, SEA_AMB = _val("TownAmb", 1.0), _val("SeaAmb", 1.0)
amb = _v("ADD", _v("SCALE", _col("#F4ECE6"), None, _m("MULTIPLY", in_town, TOWN_AMB.outputs[0])),
         _v("SCALE", _col("#FFF6EA"), None, _m("MULTIPLY", in_sea, SEA_AMB.outputs[0])))
LIGHT_V = {"TownAmb": TOWN_AMB, "SeaAmb": SEA_AMB}

def light(name, pos, hx, radius, strength):
    d = _v("DISTANCE", _geo.outputs["Position"], pos)
    fall = _m("DIVIDE", 1.0, _m("ADD", 1.0, _m("POWER", _m("DIVIDE", d.node.outputs["Value"], radius), 2.0)))   # soft inverse-square pool
    LIGHT_V[name] = _val(name, strength)
    return _v("SCALE", _col(hx), None, _m("MULTIPLY", fall, LIGHT_V[name].outputs[0]))

acc = amb
for nm_, pos_, hx_, r_, st_ in (("TorchL", (0.6, 4.6, 2.2), "#FFA050", 2.4, 0.0),
                                ("TorchR", (3.0, 4.6, 2.2), "#FFA050", 2.4, 0.0),
                                ("DuskSun", (X2 + 6.0, 30.0, 4.0), "#FF9A50", 30.0, 0.0)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the town: dawn (cool, low) for the hook and the apes, full day for the warning, night with torches for the locked doors
lkey("TownAmb", [(0.0, 0.78), (33.35, 0.78), (33.4, 1.0), (44.3, 1.0), (44.35, 0.3), (48.7, 0.3), (48.75, 0.78)])
lkey("TorchL", [(44.3, 0.0), (44.35, 1.3), (48.7, 1.3), (48.75, 0.0)])
lkey("TorchR", [(44.3, 0.0), (44.35, 1.2), (48.7, 1.2), (48.75, 0.0)])
# the shore: Friday at dusk (warm and low), then day again
lkey("SeaAmb", [(23.2, 1.0), (23.25, 0.62), (26.0, 0.62), (26.05, 1.0)])
lkey("DuskSun", [(23.2, 0.0), (23.25, 0.35), (26.0, 0.35), (26.05, 0.0)])

for fc_ in (LF.animation_data.action.fcurves if LF.animation_data and LF.animation_data.action and hasattr(LF.animation_data.action, "fcurves") else []):
    for kp_ in fc_.keyframe_points:
        kp_.interpolation = "LINEAR"

_lit = 0
for mat_ in bpy.data.materials:
    if not mat_.node_tree or mat_.name in BLENDED_MATS or "Sky" in mat_.name or mat_ == M_RIM:
        continue
    nt_ = mat_.node_tree
    for em_ in [n for n in nt_.nodes if n.bl_idname == "ShaderNodeEmission"]:
        st_ = em_.inputs["Strength"]
        if not st_.is_linked and st_.default_value > 1.25:            # the light sources themselves (window panes, flame) stay as they are
            continue
        ci_ = em_.inputs["Color"]
        mx_ = nt_.nodes.new("ShaderNodeMix")
        mx_.data_type, mx_.blend_type = "RGBA", "MULTIPLY"
        mx_.inputs[0].default_value = 1.0
        if ci_.is_linked:
            src_ = ci_.links[0].from_socket
            nt_.links.remove(ci_.links[0])
            nt_.links.new(src_, mx_.inputs[6])
        else:
            mx_.inputs[6].default_value = ci_.default_value
        gn_ = nt_.nodes.new("ShaderNodeGroup")
        gn_.node_tree = LF
        nt_.links.new(gn_.outputs[0], mx_.inputs[7])
        nt_.links.new(mx_.outputs[2], ci_)
        _lit += 1
print("KIT lit surfaces", _lit)

# ================================================================ see-through cards (glows, dust, light shafts, mounds, soft shadows) cast no
# shadows: with one render sample their shadows came out different every frame and flickered on walls and ceilings
for ob_ in bpy.data.objects:
    if ob_.type == "MESH" and any(sl.material and sl.material.name in BLENDED_MATS for sl in ob_.material_slots):
        ob_.visible_shadow = False

# ================================================================ visibility: an object shows only in its set's shots (and its own windows)
set_wins = {k: [] for k in SETS}
for i, s in enumerate(SHOTS):
    set_wins[s[1]].append((SF[i], SF[i + 1]))


def inter(A, B):
    out = []
    for a0_, a1_ in A:
        for b0, b1 in B:
            lo, hi = max(a0_, b0), min(a1_, b1)
            if lo < hi:
                out.append((lo, hi))
    return out


for name, obs in SETS.items():
    for ob in obs:
        wins = set_wins[name]
        if ob in WIN:
            wins = inter(wins, [(q(t0), q(t1)) for t0, t1 in WIN[ob]])
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=-100000)
        for f0, f1 in sorted(wins):
            ob.hide_render = False
            ob.keyframe_insert("hide_render", frame=L(f0))
            ob.hide_render = True
            ob.keyframe_insert("hide_render", frame=L(f1))

# ================================================================ finish

# ================================================================ realworld (shots/helpers/realworld.py): real sets, drawn people
import json as _json
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/x/env.json"))), "..", "assets")
_AINFO = _json.load(open(os.path.join(ASSET_DIR, "analysis.json")))
# the old colour-only photo textures -> the real material that replaces them
REAL_MAP = {"plastered_wall_02": "clay_plaster", "red_plaster_weathered": "red_plaster_weathered", "rough_block_wall": "rustic_stone_wall_02",
            "weathered_brown_planks": "weathered_brown_planks", "old_planks_02": "old_planks_02", "dark_wood": "rough_wood", "sand_01": "sand_01",
            "aerial_sand": "coast_sand_01", "gravelly_sand": "sandy_gravel_02", "mud_cracked_dry_03": "mud_cracked_dry_03",
            "floor_bricks_02": "clay_floor_001"}
# no photo given: guess the surface from the object's name (first match wins)
NAME_MAP = [(("Foam", "Spray", "Surf"), "FOAM"),
            (("Bank", "Berm"), "coast_sand_01"),
            (("Channel", "Canal", "Ditch", "Trench", "Pond"), "WATER"),
            (("Win", "Glow", "Flame", "Shaft", "Sky", "Star", "Moon", "Sun"), None),
            (("Sea", "Water", "River", "Pool"), "WATER"),
            (("Cliff", "Crag", "Ridge"), "cliff_side"),
            (("Rock", "Cave", "Boulder", "Stone", "Mount", "Hill"), "worn_rock_natural_01"),
            (("Beach", "Shore"), "coast_sand_01"),
            (("Ground", "Sand", "Dune", "Desert", "Lane", "Yard", "Road", "Path", "Street", "Plain"), "sand_01"),
            (("Floor",), "clay_floor_001"),
            (("Door", "Viga", "Beam", "Plank", "Ladder", "Post", "Pole", "Stall", "Table", "Boat", "Wood", "Shutter", "Gate", "Crate",
              "Bench", "Mast", "Oar", "Rail", "Rung", "Shelf", "Chest", "Box"), "weathered_planks"),
            (("Roof", "Thatch", "Awning", "Canopy", "Shade"), "reed_roof_04"),
            (("Wall", "House", "Body", "Lip", "Tower", "Parapet", "Arch", "Well", "Step", "Gate", "Pillar", "Column", "Cap"), "clay_plaster")]
GENERIC = "clay_plaster"
_pbr_cache, _img_cache = {}, {}


def _img(tid, mapname, noncolor):
    p = None
    for ext in ("jpg", "png"):
        c = os.path.join(ASSET_DIR, "textures", tid, mapname + "." + ext)
        if os.path.exists(c):
            p = c
    if p is None:
        return None
    if p not in _img_cache:
        im = bpy.data.images.load(p, check_existing=True)
        if noncolor:
            im.colorspace_settings.name = "Non-Color"
        _img_cache[p] = im
    return _img_cache[p]


def pbr(tid, col=None, tint=0.6, tile=2.0, bump=1.0, rough=None, macro=0.18):
    """a real surface from shots/assets/textures/<tid>. col (palette hex) tints it by `tint` (0 = the photo's own colour,
    1 = our colour with the photo's light and dark). macro: large soft variation so big areas never look tiled."""
    k = (tid, col, round(tint, 3), tile, bump, rough, macro)
    if k in _pbr_cache:
        return _pbr_cache[k]
    mat, nt = _new("Real_" + tid)
    N, Lk = nt.nodes, nt.links.new
    tc, mp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / tile,) * 3
    Lk(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(mapname, noncolor):
        im = _img(tid, mapname, noncolor)
        if im is None:
            return None
        n = N.new("ShaderNodeTexImage")
        n.image, n.projection, n.projection_blend = im, "BOX", 0.25
        Lk(mp.outputs[0], n.inputs["Vector"])
        return n.outputs["Color"]
    bs, out = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])
    c = tex("color", False)
    base = c
    if col is not None and tint > 0:
        mean = _AINFO["textures"].get(tid, {}).get("mean_lin", [0.25, 0.25, 0.25])
        dv = N.new("ShaderNodeVectorMath"); dv.operation = "DIVIDE"
        Lk(c, dv.inputs[0]); dv.inputs[1].default_value = [max(1e-3, m) for m in mean]
        mu = N.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"
        Lk(dv.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = kit.rgb(col)[:3]
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[0].default_value = tint
        Lk(c, mx.inputs[6]); Lk(mu.outputs[0], mx.inputs[7])
        base = mx.outputs[2]
    ao = tex("ao", True)
    if ao is not None:
        am = N.new("ShaderNodeMix"); am.data_type, am.blend_type = "RGBA", "MULTIPLY"; am.inputs[0].default_value = 0.85
        Lk(base, am.inputs[6]); Lk(ao, am.inputs[7]); base = am.outputs[2]
    if macro:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 0.06, 2.0
        Lk(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value, mr.inputs[4].default_value = 1.0 - macro, 1.0 + macro * 0.6
        Lk(nz.outputs["Fac"], mr.inputs[0])
        mm = N.new("ShaderNodeMix"); mm.data_type, mm.blend_type = "RGBA", "MULTIPLY"; mm.inputs[0].default_value = 1.0
        Lk(base, mm.inputs[6]); cm = N.new("ShaderNodeCombineColor")
        for i in range(3):
            Lk(mr.outputs[0], cm.inputs[i])
        Lk(cm.outputs[0], mm.inputs[7]); base = mm.outputs[2]
    Lk(base, bs.inputs["Base Color"])
    r_ = tex("rough", True)
    if rough is not None or r_ is None:
        bs.inputs["Roughness"].default_value = rough if rough is not None else 0.85
    else:
        Lk(r_, bs.inputs["Roughness"])
    nm_ = tex("normal", True)
    if nm_ is not None and bump > 0:
        nmap = N.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = bump
        Lk(nm_, nmap.inputs["Color"]); Lk(nmap.outputs[0], bs.inputs["Normal"])
    for nm2, v in (("Specular IOR Level", 0.3),):
        if nm2 in bs.inputs:
            bs.inputs[nm2].default_value = v
    _pbr_cache[k] = mat
    return mat


def water_mat(col):
    """sea or river: dark tinted water, small moving waves, sky reflections (ray traced)"""
    k = ("WATER", col)
    if k in _pbr_cache:
        return _pbr_cache[k]
    mat, nt = _new("Real_water")
    N, Lk = nt.nodes, nt.links.new
    bs, out = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])
    bs.inputs["Base Color"].default_value = kit.rgb(_hexf(col, 0.55))
    bs.inputs["Roughness"].default_value = 0.07
    tc, nz = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 6.0
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["W"].default_value = 0.0
    nz.inputs["W"].keyframe_insert("default_value", frame=1)
    nz.inputs["W"].default_value = 12.0
    nz.inputs["W"].keyframe_insert("default_value", frame=3000)
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.25, 0.05
    Lk(nz.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs[0], bs.inputs["Normal"])
    if nt.animation_data and nt.animation_data.action:
        for fc in kit._fcurves(nt):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    _pbr_cache[k] = mat
    return mat


def foam_mat(col):
    """sea foam: lit, broken white over wet sand (not a flat glowing strip)"""
    k = ("FOAM", col)
    if k in _pbr_cache:
        return _pbr_cache[k]
    mat, nt = _new("Real_foam")
    N, Lk = nt.nodes, nt.links.new
    bs, out = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])
    tc, nz = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 11.0, 10.0
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.5, 0.6
    ramp.color_ramp.elements[0].color = kit.rgb("#6E6A5E")         # wet sand
    ramp.color_ramp.elements[1].color = kit.rgb(_hexf(col, 0.92))  # foam
    Lk(nz.outputs["Fac"], ramp.inputs[0]); Lk(ramp.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.35
    _pbr_cache[k] = mat
    return mat


REAL_GENERIC = []


def _drawn(ob):
    """a drawn cut-out (person, animal, painted card) that turns to face the camera: it stays exactly as drawn"""
    o = ob
    while o is not None:
        for c in o.constraints:
            if c.type in ("LOCKED_TRACK", "TRACK_TO", "DAMPED_TRACK") and c.target == CAM:
                return True
        o = o.parent
    return False


def _by_name(name):
    for keys, tid in NAME_MAP:
        if any(k_ in name for k_ in keys):
            return tid, True
    return GENERIC, False


REAL_LOG = {}


def real_pass(tint=0.6, keep=()):
    """swap every set surface's flat material for the real one. keep: object-name parts to leave as they are"""
    for ob in bpy.data.objects:
        if ob.type != "MESH" or _drawn(ob) or any(k_ in ob.name for k_ in keep):
            continue
        for sl in ob.material_slots:
            m = sl.material
            if m is None or m.name in BLENDED_MATS or m.get("kcol") is None:
                continue
            if any(n.bl_idname == "ShaderNodeEmission" and not n.inputs["Strength"].is_linked and n.inputs["Strength"].default_value > 1.25
                   for n in m.node_tree.nodes):
                continue                                    # a light source (window pane, flame): stays glowing
            col, img, tile = m["kcol"], m["kimg"], m["ktile"]
            tid, named = (REAL_MAP.get(img.replace("_soft", "")), True) if img else _by_name(ob.name)
            if tid is None and img:
                tid, named = _by_name(ob.name)
            if not named:
                REAL_GENERIC.append(ob.name)
            if tid is None:
                continue
            if tid == "WATER":
                sl.material = water_mat(col)
            elif tid == "FOAM":
                sl.material = foam_mat(col)
            else:
                sl.material = pbr(tid, col, tint=tint if named else 0.9, tile=max(1.0, tile if img else 2.0), bump=1.0 if named else 0.5)
            REAL_LOG[tid] = REAL_LOG.get(tid, 0) + 1
    print("KIT real surfaces", REAL_LOG)
    print("KIT real generic (no name match):", sorted(set(REAL_GENERIC))[:80])


def real_sky(hdri, strength=1.0, rot_deg=0.0, cam_strength=None, sun_shadow=True):
    """the world becomes a real sky photo (HDRI). cam_strength: how bright the sky looks to the camera (default: as lit).
    EEVEE pulls the HDRI's sun out as a shadow-casting sun."""
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, Lk = nt.nodes, nt.links.new
    tc, mp, env_ = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexEnvironment")
    env_.image = bpy.data.images.load(os.path.join(ASSET_DIR, "hdris", hdri + ".hdr"), check_existing=True)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    Lk(tc.outputs["Generated"], mp.inputs["Vector"]); Lk(mp.outputs[0], env_.inputs["Vector"])
    bg, out = N.new("ShaderNodeBackground"), N.new("ShaderNodeOutputWorld")
    bg.inputs["Strength"].default_value = strength
    Lk(env_.outputs["Color"], bg.inputs["Color"])
    if cam_strength is not None:
        bg2, lp, mx = N.new("ShaderNodeBackground"), N.new("ShaderNodeLightPath"), N.new("ShaderNodeMixShader")
        bg2.inputs["Strength"].default_value = cam_strength
        Lk(env_.outputs["Color"], bg2.inputs["Color"])
        Lk(lp.outputs["Is Camera Ray"], mx.inputs[0]); Lk(bg.outputs[0], mx.inputs[1]); Lk(bg2.outputs[0], mx.inputs[2])
        Lk(mx.outputs[0], out.inputs["Surface"])
    else:
        Lk(bg.outputs[0], out.inputs["Surface"])
    for attr, val in (("sun_threshold", 6.0), ("sun_angle", math.radians(1.5)), ("use_sun_shadow", sun_shadow), ("sun_shadow_maximum_resolution", 0.002)):
        try:
            setattr(w, attr, val)
        except Exception as ex:
            print("KIT note: world", attr, ex)


def real_eevee():
    ee = bpy.context.scene.eevee
    done = []
    for attr, val in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True), ("shadow_ray_count", 1),
                      ("shadow_step_count", 6), ("use_fast_gi", True), ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("fast_gi_distance", 3.0),
                      ("fast_gi_quality", 0.6), ("use_volumetric_shadows", False)):
        try:
            setattr(ee, attr, val); done.append(attr)
        except Exception:
            pass
    try:
        ro = ee.ray_tracing_options
        ro.use_denoise, ro.denoise_temporal = True, False
        ro.resolution_scale = "1"
        done.append("denoise")
    except Exception:
        pass
    print("KIT eevee real:", done)

real_pass(tint=0.6, keep=())
for ob_ in bpy.data.objects:
    if ob_.type == 'MESH' and any(sl.material and 'Sky' in sl.material.name for sl in ob_.material_slots):
        ob_.hide_render = True
        ob_.animation_data_clear()
real_sky('citrus_orchard_road_puresky', strength=1.0, rot_deg=0.0, cam_strength=None)
real_eevee()
sb.finish(bloom=0.45, vignette=0.38, grain=0.02, haze=0.25, haze_color="#C8C4BC", haze_start=9.0, haze_depth=70.0, paint=5)

# ================================================================ night (script time 44.35-48.75): the real sky goes dark, the torches light the gate
for _n in bpy.context.scene.world.node_tree.nodes:
    if _n.type == 'BACKGROUND':
        _s = _n.inputs["Strength"]; _v0 = _s.default_value
        for _t, _v in ((44.30, _v0), (44.35, _v0 * 0.05), (48.70, _v0 * 0.05), (48.75, _v0)):
            _s.default_value = _v
            _s.keyframe_insert("default_value", frame=L(q(_t)))
