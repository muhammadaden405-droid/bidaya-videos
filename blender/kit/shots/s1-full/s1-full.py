"""Story 1, The Killer of 100: the whole ~60 s vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: al-Bukhari and Muslim (text checked on Shamela, al-Bayhaqi al-Sunan al-Kubra 8/31). Angels are light only.
Times are absolute seconds of the narration (shots/s1-full/words.json). --arg start=F renders from absolute frame F, so the
video can be rendered in chunks (each chunk: --frames N --arg start=F).
  python .claude/skills/blender-shots/scripts/render_blender.py shots/s1-full/s1-full.py --out shots/s1-full/s1-full.mp4 --size 1080x1920 --frames 1808 --long-ok --stills 60,300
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
ENV = json.load(open(a.get("env", "shots/s1-full/env.json")))
random.seed(11)


def q(t):            # absolute frame of a time
    return int(round(t * FPS)) + 1


def L(fr_abs):       # local frame of an absolute frame
    return fr_abs - OFF


def T(fr_abs):
    return (fr_abs - 1) / FPS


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

# ================================================================ materials and shapes
_mats = {}


def flat(color, name=None, strength=1.0):
    k = (color, strength)
    if k not in _mats:
        _mats[k] = sb.emit_mat(color, strength, name or "Flat")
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


TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s1-full/env.json"))), "textures")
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
    _tex[k] = mat
    return mat


def box(name, x0, y0, z0, x1, y1, z1, col, shade=(1.0, 1.12, 0.8, 1.22, 0.9), **tk):
    """a box whose faces are shaded by hand (front -Y, +X side, -X side, top, back): flat colour that still reads as 3D"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (2, 3, 7, 6)]
    ob = sb.mesh_obj(name, v, faces)
    for f in shade:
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
                                            (NAPE_HAIR, flat(hair or beard or "#2B1A12")), (TURBAN_BACK, wrap)]
                        + [([(-x, z - 0.02) for x, z in b], flat(_hexf(pal.get("wrap_d", "#D8CFC0"), 0.92))) for b in TURBAN_BANDS]
                        + [(TURBAN_BACK_EDGE, wd), (TAIL_BACK, wrap), (fold(0.04, 0.0, 0.065, -0.39, 0.003, 0.006, 0.006), wd)], H, 0.006)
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
                piece(name + "WrapBack", ell(0, 0.01, 0.165, 0.185, -0.6, math.pi + 0.6) + [(-0.18, -0.24), (0.18, -0.24)], 0.004, wrap, H)
            if not hood:
                for ex in (-0.118, 0.122):
                    piece(name + f"Ear{ex}", ell(ex, -0.005, 0.022, 0.034), 0.002, skin_d, H)
            piece(name + "Face", FACE_EGG, 0.0, skin, H)
            if hood:   # the hood's own shadow over the brow and eyes, following the hood opening (not a band)
                piece(name + "Shade", ell(0.0, -0.01, 0.118, 0.142, 0.12, math.pi - 0.12, 16) + ell(0.0, 0.075, 0.112, 0.05, math.pi - 0.12, 0.12, 12),
                      -0.002, skin_d, H)
            else:
                piece(name + "Shade", BRIM_SHADE, -0.002, skin_d, H)        # shadow under the turban over the eyes: no eyes drawn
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
                piece(name + "Brow", ell(0, 0.01, 0.165, 0.185, 0.35, math.pi - 0.35) + ell(0.015, 0.0, 0.12, 0.125, math.pi - 0.35, 0.35), -0.006, wrap, H)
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
            piece(name + "TurbanTail", TAIL_S, 0.006, flat(wd), H)
            piece(name + "Face", FACE_S, 0.0, skin, H)
            piece(name + "Ear", ell(-0.02, -0.015, 0.024, 0.036), -0.0015, skin_d, H)
            piece(name + "Nose", curve([(0.12, 0.012), (0.158, -0.03), (0.165, -0.048), (0.13, -0.052), (0.12, -0.03)], 3), -0.001, skin, H)
            piece(name + "Shade", ell(0.07, 0.03, 0.075, 0.04), -0.002, skin_d, H)
            piece(name + "Turban", TURBAN_S, -0.006, wrap, H)
            layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, wrap)], H, -0.0068, step=-0.0003)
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

# ================================================================ SET 1: the desert road (origin 0, 0, 0)
SAND, ROAD = "#C9955E", "#DDB07A"
ground_poly("Ground", [(-200, -70), (200, -70), (200, 260), (-200, 260)], 0, tex_mat(SAND, var=0.07, scale=0.12, grime=0.0, ripple=0.04, ripple_scale=0.35, img="sand_01", tile=3.5))
ground_poly("Road", [(-1.35, -70), (1.35, -70), (1.05, 30), (0.55, 160), (-0.55, 160), (-1.05, 30)], 0.004, tex_mat(ROAD, var=0.09, scale=0.6, grime=0.0, img="gravelly_sand", tile=2.0))
for i in range(40):
    side = random.choice((-1, 1))
    y, x, r = random.uniform(-20, 16), side * random.uniform(1.4, 3.6), random.uniform(0.05, 0.13)
    ground_poly(f"Peb{i}", ell(x, y, r, r * 0.7, n=10), 0.006, flat("#A97A4C"))
for k, (dist, col, amp, h0) in enumerate(((38, "#E2B37C", 2.6, 1.2), (62, "#EDC898", 4.0, 2.2), (95, "#F4DBB4", 6.0, 3.6))):
    xs = [-160 + i * 4 for i in range(81)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.045 + ph)) * (0.6 + 0.4 * math.sin(x * 0.11 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"Dune{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
card("Sky", 520, 260, (0, 140, -6), vgrad_mat("Sky", "#FFF1D2", "#F6C98E", 0.55), base=True)
SUN = card("SunCore", 9, 9, (0, 130, 9.5), soft_glow("#FFF8EA", 6.0, "SunCore", power=0.6)[0])
card("SunGlow", 60, 60, (0, 128, 9.5), soft_glow("#FFE2AE", 1.6, "SunGlow", power=1.6, alpha=0.9)[0])
card("SunWide", 160, 110, (0, 126, 6), soft_glow("#FFD69A", 1.0, "SunWide", power=2.2, alpha=0.6)[0])
# the good town, far ahead under the sun: simple flat-roofed houses
for i in range(34):
    x = random.uniform(-20, 20)
    w, h = random.uniform(1.6, 3.4), random.uniform(1.4, 3.2)
    y = random.uniform(52, 62)
    col = random.choice(("#F6E7CC", "#F1DDBB", "#FAEEDB"))
    house(f"GoodHouse{i}", x, y, w, random.uniform(1.6, 3.0), h, col, windows=2, vigas=random.random() < 0.6, ao=False)
# behind him: the land he came from, a dark town under a dim sky
card("BackSky", 300, 90, (0, -62, -4), vgrad_mat("BackSky", "#6A3A2C", "#2A1618", 0.7), base=True, yaw=180)
for i in range(16):
    x = random.uniform(-16, 16)
    w, h = random.uniform(2.5, 5.0), random.uniform(2.5, 6.0)
    y = random.uniform(-40, -32)
    house(f"BadHouse{i}", x, y, w, random.uniform(2.5, 4.0), h, random.choice(("#3A2222", "#442828", "#301A1A")), yaw=math.pi, door="#1A0E0C",
          windows=random.choice((0, 1, 2)), glow=random.random() < 0.35, shade=(1.0, 0.8, 1.1, 0.7, 0.9), ao=False, img="red_plaster_weathered")
# the monk's hut on a mound beside the road
card("Mound", 9, 2.2, (-9, 16.2, 0),       # behind the hut (its walls run y 14.0-15.8), never in a wall's plane
     soft_glow("#C08A55", 1.0, "Mound", power=0.5)[0], base=True)
hut = house("Hut", -9, 14.9, 3.2, 1.8, 2.4, "#B98F68", door="#2E1E12", windows=0)
hut.location.z = 0.5
wall_poly("HutWin", [(-0.3, 0), (0.3, 0), (0.3, 0.45), (-0.3, 0.45)], -0.04, flat("#FFD98A", strength=1.6), loc=(-8.4, 14, 1.7))
card("HutWinGlow", 2.0, 2.0, (-8.4, 13.95, 1.95), soft_glow("#FFC870", 1.2, "HutWinGlow", power=1.6, alpha=0.6)[0])
# air
streak_m, _ = soft_glow("#F7E2BC", 1.1, "Streak", power=1.5, alpha=0.5)
for i in range(16):
    y, z, ln = random.uniform(-10, 9), random.uniform(0.03, 0.35), random.uniform(1.2, 2.6)
    st = card(f"Streak{i}", ln, 0.05, (0, y, z), streak_m)
    x0, sp = random.uniform(-6, 6), random.uniform(2.2, 3.4)
    period = 12.0 / sp
    keys = []
    for fr in run(0, 61, 15):
        u = ((T(fr) * sp + x0 + 6) % 12) - 6
        keys.append((L(fr), (-u, y, z)))
    if keys:
        kit.key(st, "location", keys, ease="linear")

# --- the people on the road
K_STAND = Person("KStand", (0.2, -8, 0), KILLER, yaw=-90, turban=True, beard="#2B1A12", short_beard=True)
K_WALK = Person("KWalk", (0, -8, 0), KILLER, yaw=90, turban=True, beard="#2B1A12", short_beard=True)
K_LIE = Fallen("KLie", (0.05, 0.1, 0.0), KILLER)

# --- the angels: light only. Two groups facing each other over him, and one more light (the angel in the form of a man)
OUTER, CORE = 1.4, 2.0
GROUPS = {"mercy": (-1, "#FFD98A"), "other": (1, "#A8BDF2")}
G_NODES = {"mercy": [], "other": []}
G_OBJS = {"mercy": [], "other": []}
POOLS = {}
POOL_OBJS = []
for gname, (side, col) in GROUPS.items():
    for j, (dx, dy, h, w) in enumerate(((1.7, 0.9, 2.5, 0.9), (2.4, 0.2, 2.3, 0.85), (2.1, 1.9, 2.4, 0.85), (3.0, 1.3, 2.2, 0.8))):
        x, y = side * dx, dy
        om, oe = column_glow(col, OUTER, f"{gname}Outer{j}", side_power=1.5, alpha=0.85)
        cm, ce = column_glow(col, CORE, f"{gname}Core{j}", side_power=1.2, alpha=0.7)
        o1 = card(f"{gname}Light{j}", w * 2.0, h * 1.1, (x, y, 0.0), om, base=True)
        o2 = card(f"{gname}Core{j}", w * 0.5, h * 0.92, (x, y - 0.02, 0.0), cm, base=True)
        for ob in (o1, o2):
            face_cam(ob)
        G_NODES[gname] += [(oe, OUTER), (ce, CORE)]
        G_OBJS[gname].append((o1, o2, x, y))
    pm, pe = soft_glow(col, 1.0, f"{gname}Pool", power=1.6, alpha=0.6)
    POOLS[gname] = pe
    POOL_OBJS.append(card(f"{gname}Pool", 3.6, 3.0, (side * 2.0, 0.9, 0.01), pm, upright=False))
MSG_M, MSG_E = column_glow("#FFFFFF", 2.4, "Messenger", side_power=1.3, alpha=0.9)
MSG = card("Messenger", 1.6, 3.0, (0, 2.6, 6.0), MSG_M, base=True)
face_cam(MSG)
MSG_HALO = card("MessengerHalo", 5, 5, (0, 2.65, 7.5), soft_glow("#FFF6E0", 1.2, "MsgHalo", power=1.8, alpha=0.7)[0])
face_cam(MSG_HALO)
# --- cinematic depth: distant mesas in the haze, palms and rocks framing the road, sun rays
for k, (dist, col) in enumerate(((78, "#E6BC8C"), (110, "#EFCDA2"))):
    x = -150.0
    while x < 150:
        w, h = random.uniform(10, 26), random.uniform(5, 11) * (1.3 if k else 1.0)
        tw = w * random.uniform(0.45, 0.7)
        wall_poly(f"Mesa{k}_{int(x)}", [(-w / 2, -0.5), (w / 2, -0.5), (tw / 2 + 0.8, h * 0.82), (tw / 2, h), (-tw / 2, h), (-tw / 2 - 1.0, h * 0.78)],
                  0, flat(col), loc=(x + w / 2, dist, 0))
        x += w * random.uniform(1.1, 2.4)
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
for i, (x, y, h, ln) in enumerate(((-5.2, -3.0, 5.6, 1), (4.6, 4.0, 6.4, -1), (6.6, 7.5, 5.2, -1), (-6.4, 22, 6.0, 1),
                                   (5.8, 30, 6.8, -1), (-8.2, 44, 5.4, 1), (8.0, -14, 6.0, -1), (-7.5, -20, 5.0, 1))):
    palm(f"Palm{i}", (x, y, 0), h, ln * 0.6)
for i in range(14):
    side = random.choice((-1, 1))
    x, y, w, h = side * random.uniform(1.8, 4.2), random.uniform(-14, 10), random.uniform(0.5, 1.3), random.uniform(0.25, 0.6)
    rk = kit.empty((x, y, 0), f"Rock{i}")
    face_cam(rk)
    piece(f"Rock{i}Body", [(-w / 2, 0), (w / 2, 0), (w * 0.42, h * 0.7), (w * 0.1, h), (-w * 0.3, h * 0.85), (-w * 0.48, h * 0.4)], 0.0,
          flat(random.choice(("#A9784A", "#9C6C42", "#B3834F"))), rk)
    piece(f"Rock{i}Lit", [(-w * 0.3, h * 0.85), (w * 0.1, h), (w * 0.42, h * 0.7), (w * 0.2, h * 0.62), (-w * 0.25, h * 0.7)], -0.004, flat("#D8A36A"), rk)
CLOUD_M, _ = soft_glow("#5A3218", 0.0, "CloudShadow", power=1.1, alpha=0.42)
for i in range(9):
    w, h = random.uniform(16, 30), random.uniform(9, 16)
    y, x0 = random.uniform(-30, 70), random.uniform(-40, 40)
    cs = card(f"CloudShadow{i}", w, h, (x0, y, 0.015 + 0.001 * i), CLOUD_M, upright=False)
    kit.key(cs, "location", [(L(1), (x0, y, 0.015 + 0.001 * i)), (L(q(61)), (x0 + 22, y + 4, 0.015 + 0.001 * i))], ease="linear")
BIRD_M = flat("#5A4030")
for i in range(6):
    bx, by, bz = random.uniform(-30, -5), random.uniform(25, 55), random.uniform(9, 17)
    bd = kit.empty((bx, by, bz), f"Bird{i}")
    face_cam(bd)
    wing = pivot(f"Bird{i}Wings", (0, 0, 0), bd)
    sz = random.uniform(0.35, 0.55)
    piece(f"Bird{i}Body", [(-sz, 0.15 * sz), (-0.5 * sz, 0.2 * sz), (0, -0.05 * sz), (0.5 * sz, 0.2 * sz), (sz, 0.15 * sz), (0.5 * sz, 0.05 * sz), (0, -0.2 * sz), (-0.5 * sz, 0.05 * sz)], 0.0, BIRD_M, wing)
    sp, ph = random.uniform(2.2, 3.4), random.uniform(0, 6)
    kit.key(bd, "location", [(L(1), (bx, by, bz)), (L(q(61)), (bx + sp * 60, by + 6, bz + random.uniform(-2, 2)))], ease="linear")
    for fr in run(0, 61, 2):
        wing.scale = (1, 1, math.sin(T(fr) * 9 + ph))
        wing.keyframe_insert("scale", frame=L(fr))
FAN = kit.empty((0, 0, 0), "RayFan")
c1 = FAN.constraints.new("COPY_LOCATION"); c1.target = CAM
c2 = FAN.constraints.new("COPY_LOCATION"); c2.target = SUN; c2.influence = 0.2
face_cam(FAN)
SPIN = kit.empty((0, 0, 0), "RaySpin"); SPIN.parent = FAN
RAY_M, _ = soft_glow("#FFE4B0", 1.4, "Ray", power=1.1, alpha=0.34)
for i in range(11):
    ray = card(f"Ray{i}", random.uniform(0.7, 1.9), random.uniform(10, 19), (0, 0, 0), RAY_M, base=True)
    ray.parent = SPIN
    ray.rotation_euler = (0, math.radians(i * 360 / 11 + random.uniform(-12, 12)), 0)
kit.key(SPIN, "rotation_euler", [(L(1), (0, 0, 0)), (L(q(61)), (0, math.radians(14), 0))], ease="linear")

# --- the people he asked on the road (they point him on), and the people of the good land at prayer
TOWN = [dict(robe="#6B5A45", robe_d="#55473A", wrap="#EDE6D6", wrap_d="#D6CDBD", skin="#8E5E3E", skin_d="#62402A", sandal="#3A2A20", belt="#3A3026"),
        dict(robe="#4A5A3A", robe_d="#3A472E", wrap="#E8DFC9", wrap_d="#CFC4AC", skin="#7A4E32", skin_d="#553522", sandal="#2E241C", belt="#2E3824"),
        dict(robe="#7A6A58", robe_d="#625446", wrap="#F2EEE6", wrap_d="#DCD5C8", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#4A3A2C"),
        dict(robe="#5C4A3A", robe_d="#4A3B2E", wrap="#E6D9C0", wrap_d="#CDBFA4", skin="#86563A", skin_d="#5C3A26", sandal="#33261C", belt="#2E241C"),
        dict(robe="#3E4A5A", robe_d="#313B48", wrap="#EEE8DC", wrap_d="#D4CCBE", skin="#7E5236", skin_d="#583822", sandal="#2A2420", belt="#262E3A")]
TA = [Person("TownA0", (-1.05, -5.75, 0), TOWN[0], yaw=-40, turban=True, beard="#2B1A12", short_beard=True),
      Person("TownA1", (-1.6, -5.2, 0), TOWN[1], yaw=-48, turban=True, beard="#8A8278"),
      Person("TownA2", (-1.85, -6.3, 0), TOWN[2], yaw=-22, turban=True, beard="#3A2618", short_beard=True)]
TB = [Person("TownB0", (-0.95, -6.95, 0), TOWN[3], yaw=-40, turban=True, beard="#2B1A12", short_beard=True),
      Person("TownB1", (-1.5, -6.45, 0), TOWN[4], yaw=-46, turban=True, beard="#B8B0A4")]

HIP = 0.85


def above(pts, z0):
    return clip(pts, lambda x, z: z - z0)


class Worshipper:
    """a man at prayer seen from behind (the camera is behind the rows): three upright drawings, standing (qiyam), bowing (ruku) and
    prostrating (sujud), each drawn as the back of a man in that pose. One shows at a time; each squashes or settles into the next."""

    def __init__(self, name, loc, pal, beard="#2B1A12"):
        self.root = kit.empty(loc, name)
        robe = tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.28)
        robe_l, fold_c, robe_d = flat(_hexf(pal["robe"], 1.12)), flat(_hexf(pal["robe"], 0.84)), flat(pal["robe_d"])
        shade = flat(_hexf(pal["robe"], 0.7))
        skin, skin_d, wrap, wd = flat(pal["skin"]), flat(pal["skin_d"]), flat(pal["wrap"]), flat(pal["wrap_d"])
        belt, sole = flat(pal["belt"]), flat("#3A281C")
        self.p = {k: pivot(name + k, (0, 0, 0), self.root) for k in ("stand", "bow", "prost")}
        hem = [(below(ROBE_DRAPE, 0.2), fold_c)]
        for x0, x1, w, b_ in ((-0.16, -0.24, 0.026, -0.012), (-0.07, -0.1, 0.022, 0.0), (0.06, 0.1, 0.024, 0.012), (0.16, 0.235, 0.022, 0.012)):
            hem += [(fold(x0, 0.8, x1, 0.15, 0.008, w, b_), fold_c), (fold(x0 + 0.034, 0.79, x1 + 0.04, 0.16, 0.003, w * 0.4, b_), robe_l)]
        # --- qiyam: standing, hands folded in front, elbows a little out at the sides
        P = self.p["stand"]
        for k_, x_ in enumerate((-0.1, 0.1)):
            layered(name + f"SHeel{k_}", heel_shapes(x_, skin, sole, flat(pal["sandal"])), P, 0.02)
        for sd in (-1, 1):
            piece(name + f"SElbow{sd}", curve([(sd * 0.2, 1.38), (sd * 0.285, 1.25), (sd * 0.305, 1.1), (sd * 0.275, 1.0), (sd * 0.2, 1.02)], 4), 0.004, fold_c, P)
        piece(name + "SRobe", ROBE_DRAPE, 0.0, robe, P)
        up = hem + [(fold(-0.1, 1.4, -0.13, 0.9, 0.012, 0.004, -0.01), fold_c), (fold(0.1, 1.4, 0.13, 0.9, 0.012, 0.004, 0.01), fold_c),
                    (fold(0.0, 1.43, 0.0, 0.88, 0.005, 0.006), robe_d),
                    (curve([(-0.24, 0.79), (0.0, 0.775), (0.24, 0.79), (0.242, 0.875), (0.0, 0.865), (-0.242, 0.875)], 3), belt)]
        layered(name + "SDrape", up, P, -0.002, step=-0.0004)
        H = pivot(name + "SHead", (0, -0.01, 1.6), P)
        layered(name + "SHeadBack", [([(-0.045, -0.06), (0.045, -0.06), (0.048, -0.17), (-0.048, -0.17)], skin_d),
                                     (BACK_COLLAR, robe), (BACK_COLLAR_LINE, robe_d),
                                     (ell(-0.12, 0.0, 0.02, 0.032), skin_d), (ell(0.12, 0.0, 0.02, 0.032), skin_d),
                                     (NAPE_HAIR, flat(beard)), (TURBAN_BACK, wrap)]
                + [([(-x, z - 0.02) for x, z in b], flat(_hexf(pal["wrap_d"], 0.92))) for b in TURBAN_BANDS]
                + [(TURBAN_BACK_EDGE, wd), (TAIL_BACK, wrap), (fold(0.04, 0.0, 0.065, -0.39, 0.003, 0.006, 0.006), wd)], H, -0.004)
        # --- ruku: legs straight, the back level and running away from us: a rounded back, the shoulders beyond it, the top of the turban
        P = self.p["bow"]
        for k_, x_ in enumerate((-0.1, 0.1)):
            layered(name + f"BHeel{k_}", heel_shapes(x_, skin, sole, flat(pal["sandal"])), P, 0.02)
        for sd in (-1, 1):                                   # sleeves going down to the hands on the knees
            layered(name + f"BArm{sd}", [(curve([(sd * 0.2, 1.06), (sd * 0.3, 1.02), (sd * 0.315, 0.86), (sd * 0.3, 0.62), (sd * 0.23, 0.6), (sd * 0.22, 0.85)], 4), fold_c),
                                          (fold(sd * 0.29, 0.98, sd * 0.285, 0.66, 0.004, 0.006, sd * 0.005), shade)], P, 0.006)
        layered(name + "BRobe", [(below(ROBE_DRAPE, 0.9), robe)] + hem, P, 0.0, step=-0.0004)
        piece(name + "BShoulders", curve([(-0.29, 1.02), (-0.27, 1.11), (-0.16, 1.155), (0.0, 1.165), (0.16, 1.155), (0.27, 1.11), (0.29, 1.02)], 5), 0.001, robe_l, P)
        piece(name + "BTurban", ell(0.0, 1.16, 0.12, 0.055), 0.0015, wrap, P)
        piece(name + "BTurbanBand", curve([(-0.1, 1.15), (0.0, 1.185), (0.1, 1.16), (0.09, 1.145), (0.0, 1.168), (-0.095, 1.137)], 3), 0.0012, wd, P)
        back = curve([(-0.25, 0.86), (-0.272, 0.96), (-0.25, 1.04), (-0.15, 1.085), (0.0, 1.095), (0.15, 1.085), (0.25, 1.04), (0.272, 0.96), (0.25, 0.86)], 5)
        layered(name + "BBack", [(back, robe), (curve([(-0.262, 0.93), (0.0, 0.95), (0.262, 0.93), (0.262, 0.975), (0.0, 0.995), (-0.262, 0.975)], 3), belt),
                                 (fold(0.0, 1.085, 0.0, 0.86, 0.008, 0.006), robe_d), (fold(-0.12, 1.06, -0.15, 0.87, 0.003, 0.008, -0.01), fold_c),
                                 (fold(0.12, 1.06, 0.15, 0.87, 0.003, 0.008, 0.01), fold_c),
                                 (curve([(-0.2, 1.06), (0.0, 1.085), (0.2, 1.06), (0.15, 1.075), (0.0, 1.09), (-0.15, 1.075)], 3), robe_l)], P, -0.003, step=-0.0004)
        # --- sujud: kneeling, forehead on the ground: the robe in a mound over the hips, the soles of the feet toward us, elbows off the ground
        P = self.p["prost"]
        for sd in (-1, 1):
            piece(name + f"PElbow{sd}", curve([(sd * 0.24, 0.05), (sd * 0.37, 0.07), (sd * 0.41, 0.15), (sd * 0.36, 0.22), (sd * 0.26, 0.22)], 4), 0.006, fold_c, P)
        mound = curve([(-0.3, 0.02), (-0.325, 0.2), (-0.295, 0.42), (-0.22, 0.575), (-0.1, 0.655), (0.0, 0.67), (0.1, 0.655), (0.22, 0.575),
                       (0.295, 0.42), (0.325, 0.2), (0.3, 0.02)], 6)
        layered(name + "PRobe", [(mound, robe), (curve([(-0.31, 0.02), (0.31, 0.02), (0.32, 0.1), (0.0, 0.085), (-0.32, 0.1)], 3), shade),
                                 (curve([(-0.24, 0.53), (-0.1, 0.6), (0.0, 0.612), (0.1, 0.6), (0.24, 0.53), (0.255, 0.565), (0.1, 0.64), (0.0, 0.652),
                                         (-0.1, 0.64), (-0.255, 0.565)], 3), belt),
                                 (fold(0.0, 0.6, 0.0, 0.14, 0.006, 0.01), robe_d),
                                 (fold(-0.15, 0.55, -0.24, 0.1, 0.004, 0.016, -0.02), fold_c), (fold(0.15, 0.55, 0.24, 0.1, 0.004, 0.016, 0.02), fold_c),
                                 (fold(-0.12, 0.56, -0.18, 0.12, 0.002, 0.006, -0.02), robe_l), (fold(0.12, 0.56, 0.18, 0.12, 0.002, 0.006, 0.02), robe_l)],
                P, 0.0, step=-0.0004)
        for sd in (-1, 1):                                   # toes tucked under, soles and heels facing back
            layered(name + f"PSole{sd}", [(ell(sd * 0.095, 0.075, 0.048, 0.078), sole), (ell(sd * 0.095, 0.13, 0.042, 0.03), skin),
                                          (ell(sd * 0.095, 0.06, 0.03, 0.045), flat(_hexf(pal["skin"], 0.75)))], P, -0.01)
        sm, _ = soft_glow("#2A140A", 0.0, name + "Shadow", power=1.2, alpha=0.4)
        self.shadow = card(name + "Shadow", 0.8, 1.2, (loc[0], loc[1] + 0.3, 0.012), sm, upright=False)

    def act(self, lead):
        """the timeline of one rak'a's movements in this shot; windows per drawing, and a squash/settle as each hands over"""
        g = lambda t: t + lead
        S, B, Pr = self.p["stand"], self.p["bow"], self.p["prost"]

        def k(pv, keys):
            for t, sz in keys:
                pv.scale = (1, 1, sz)
                pv.keyframe_insert("scale", frame=L(q(t)))
        k(S, [(26.3, 1.0), (g(27.15), 1.0), (g(27.3), 0.8), (g(28.05), 0.8), (g(28.2), 1.0), (g(28.38), 1.0), (g(28.48), 0.8)])
        k(B, [(g(27.3), 1.18), (g(27.45), 1.0), (g(27.95), 1.0), (g(28.05), 1.16), (g(28.48), 1.1), (g(28.6), 0.72)])
        k(Pr, [(g(28.6), 1.28), (g(28.75), 1.0)])
        window(S, [(26.3, g(27.3)), (g(28.05), g(28.48))])
        window(B, [(g(27.3), g(28.05)), (g(28.48), g(28.6))])
        window(Pr, [(g(28.6), 29.0)])
        WIN[self.shadow] = [(26.3, 29.0)]


WORSHIP = []
MAT_COLS = ("#7A2E2A", "#2F4A3A", "#6A4A2A", "#5A2A3A", "#3A4A5E")
PRAY_X = -2.6
for r_, y_ in enumerate((46.6, 47.6)):
    for c_ in range(7):
        x_ = PRAY_X + (c_ - 3) * 0.65
        WORSHIP.append((Worshipper(f"Pray{r_}_{c_}", (x_, y_, 0), TOWN[(c_ + 2 * r_) % 5],
                                   beard=("#2B1A12", "#3A2618", "#8A8278")[(c_ + r_) % 3]), (0.0, 0.034, 0.0, 0.067, 0.034, 0.0, 0.034)[(c_ + 3 * r_) % 7]))
WORSHIP.append((Worshipper("Imam", (PRAY_X, 48.7, 0), dict(robe="#E9E2D2", robe_d="#CFC6B2", wrap="#F4F1EA", wrap_d="#DAD3C4",
                                                          skin="#86563A", skin_d="#5C3A26", sandal="#33261C", belt="#B9AE96"), beard="#2B1A12"), -0.08))
PRAY_MATS = []
for w_, lead in WORSHIP:
    x_, y_ = w_.root.location[0], w_.root.location[1]
    m_ = ground_poly(w_.root.name + "Mat", [(x_ - 0.27, y_ - 0.3), (x_ + 0.27, y_ - 0.3), (x_ + 0.27, y_ + 0.85), (x_ - 0.27, y_ + 0.85)], 0.012,
                     flat(MAT_COLS[int(abs(x_ * 7 + y_)) % 5]))
    b_ = ground_poly(w_.root.name + "MatBand", [(x_ - 0.27, y_ - 0.22), (x_ + 0.27, y_ - 0.22), (x_ + 0.27, y_ - 0.16), (x_ - 0.27, y_ - 0.16)], 0.014,
                     flat("#D8C08A"))
    PRAY_MATS += [m_, b_]
close_set("road")

# ================================================================ SET 2: the monk's hut, inside (origin 300, 0, 0)
X2 = 300
for i in range(16):
    x = X2 - 4 + i * 0.5
    wall_poly(f"Plank{i}", [(0.012, 0), (0.488, 0), (0.488, 3.4), (0.012, 3.4)], 0, tex_mat("#5A3A22" if i % 2 else "#4E321D", var=0.08, scale=3.0, grime=0.3, img="old_planks_02", tile=1.6), loc=(x, 2.0, 0))
    wall_poly(f"PlankGap{i}", [(0, 0), (0.5, 0), (0.5, 3.4), (0, 3.4)], 0.01, flat("#1E120A"), loc=(x, 2.0, 0))
ground_poly("RoomCeiling", [(X2 - 6, -5), (X2 + 6, -5), (X2 + 6, 2.05), (X2 - 6, 2.05)], 3.3, tex_mat("#2A1A10", var=0.08, scale=2.0, grime=0.0, img="weathered_brown_planks", tile=1.6))
for i in range(6):
    yb = -4.0 + i * 1.12                           # the last beam stays clear of the back wall (y 2.0)
    box(f"RoomBeam{i}", X2 - 6, yb, 3.12, X2 + 6, yb + 0.18, 3.285, "#3A2616", var=0.1, scale=3, grime=0.0, grain=0.15, ripple_scale=1.5)
for sx in (-4.0, 4.0):
    wall_poly(f"RoomSide{sx}", [(-5, 0), (2, 0), (2, 3.4), (-5, 3.4)], 0, tex_mat("#43291A", var=0.08, scale=3.0, grime=0.3, img="old_planks_02", tile=1.6),
              loc=(X2 + sx, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("RoomFloor", [(X2 - 6, -4), (X2 + 6, -4), (X2 + 6, 2), (X2 - 6, 2)], 0, tex_mat("#3A2618", var=0.08, scale=2.0, grime=0.0, img="weathered_brown_planks", tile=1.4))
wall_poly("Window", [(-0.32, 0), (0.32, 0), (0.32, 0.7), (-0.32, 0.7)], -0.01, flat("#F4D7A0", strength=1.4), loc=(X2 + 1.9, 2.0, 1.9))
for bx in (-0.11, 0.11):
    wall_poly(f"WinBar{bx}", [(-0.02, 0), (0.02, 0), (0.02, 0.7), (-0.02, 0.7)], -0.02, flat("#3A2616"), loc=(X2 + 1.9 + bx, 2.0, 1.9))
card("WinGlow", 2.4, 2.4, (X2 + 1.9, 1.95, 2.25), soft_glow("#FFCF8A", 0.9, "WinGlow", power=1.6, alpha=0.5)[0])
box("Table", X2 + 0.6 - 1.4, 0.6, 0, X2 + 0.6 + 1.4, 1.2, 0.74, "#3B2716", var=0.1, scale=3, grime=0.0, grain=0.15, ripple_scale=1.5)
box("TableTop", X2 + 0.6 - 1.5, 0.55, 0.74, X2 + 0.6 + 1.5, 1.25, 0.82, "#6A4A2E", shade=(1.0, 1.05, 0.85, 1.25, 0.9), var=0.1, scale=3, grime=0.0, grain=0.15, ripple_scale=1.5)
wall_poly("Book", [(-0.25, 0.82), (0.25, 0.82), (0.22, 0.87), (-0.22, 0.87)], -0.02, flat("#D8CDB8"), loc=(X2 + 1.15, 0.58, 0))
wall_poly("Candle", [(-0.035, 0.82), (0.035, 0.82), (0.035, 1.0), (-0.035, 1.0)], -0.03, flat("#EFE4CC"), loc=(X2 + 0.25, 0.56, 0))
FLAME = card("Flame", 0.09, 0.2, (X2 + 0.25, 0.52, 1.1), soft_glow("#FFD27A", 3.0, "Flame", power=0.9)[0])
FLAME_GLOW_M, FLAME_GLOW_E = soft_glow("#FFB25A", 1.0, "CandleGlow", power=1.5, alpha=0.75)
FLAME_GLOW = card("CandleGlow", 3.4, 3.4, (X2 + 0.3, 1.95, 1.3), FLAME_GLOW_M)
SHADOW_M, _ = soft_glow("#0E0806", 0.0, "KillerShadow", power=0.9, alpha=0.85)
WALL_SHADOW = card("KillerWallShadow", 1.6, 3.2, (X2 - 3.0, 1.9, 1.5), SHADOW_M)
BLACK = card("Black", 3, 3, (X2 + 0.35, -0.25, 0.95), flat("#000000"))
shaft = card("WinShaft", 0.9, 3.6, (X2 + 1.15, 1.7, 1.35), soft_glow("#FFD8A0", 1.0, "WinShaft", power=1.2, alpha=0.32)[0])
shaft.rotation_euler = (0, math.radians(-32), 0)
K_ROOM = Person("KRoom", (X2 - 1.1, 0.2, 0), KILLER, yaw=-35, facing=1, turban=True, beard="#2B1A12", short_beard=True)
MONK_R = Person("Monk", (X2 + 0.95, 1.55, -0.15), MONK, yaw=-130, facing=-1, hood=True, beard="#E8E4DC")
close_set("room")

# ================================================================ SET 3: the scholar's house, the doorway and the bright street (origin 600, 0, 0)
X3 = 600
wall_poly("DoorWallL", [(-6, 0), (-0.7, 0), (-0.7, 3.6), (-6, 3.6)], 0, tex_mat("#2E1F16", var=0.1, scale=2.2, grime=0.3, img="rough_block_wall", tile=1.8), loc=(X3, 3.0, 0))
wall_poly("DoorWallR", [(0.7, 0), (6, 0), (6, 3.6), (0.7, 3.6)], 0, tex_mat("#2E1F16", var=0.1, scale=2.2, grime=0.3, img="rough_block_wall", tile=1.8), loc=(X3, 3.0, 0))
wall_poly("DoorLintel", [(-0.7, 2.45), (0.7, 2.45), (0.7, 3.6), (-0.7, 3.6)], 0, tex_mat("#2E1F16", var=0.1, scale=2.2, grime=0.3, img="rough_block_wall", tile=1.8), loc=(X3, 3.0, 0))
wall_poly("DoorJamb", [(-0.78, 0), (-0.7, 0), (-0.7, 2.45), (-0.78, 2.45)], -0.01, flat("#4A3424"), loc=(X3, 3.0, 0))
wall_poly("DoorJambR", [(0.7, 0), (0.78, 0), (0.78, 2.45), (0.7, 2.45)], -0.01, flat("#4A3424"), loc=(X3, 3.0, 0))
leaf = wall_poly("DoorLeaf", [(0, 0), (1.25, 0), (1.25, 2.4), (0, 2.4)], 0, flat("#3E2A1C"), loc=(X3 - 0.7, 3.0, 0))
leaf.rotation_euler = (0, 0, math.radians(-115))
wall_poly("SideWall", [(-3, 0), (3, 0), (3, 3.6), (-3, 3.6)], 0, tex_mat("#2A1C12", var=0.1, scale=2.2, grime=0.3, img="rough_block_wall", tile=1.8), loc=(X3 + 2.6, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("DoorCeiling", [(X3 - 6, -5), (X3 + 6, -5), (X3 + 6, 3.0), (X3 - 6, 3.0)], 3.4, flat("#22170F"))
for i in range(7):
    yb = -4.2 + i * 1.15
    ground_poly(f"DoorBeamWood{i}", [(X3 - 6, yb), (X3 + 6, yb), (X3 + 6, yb + 0.16), (X3 - 6, yb + 0.16)], 3.32, flat("#3A2818"))
wall_poly("SideWallL", [(-4, 0), (3, 0), (3, 3.6), (-4, 3.6)], 0, tex_mat("#2E1F14", var=0.1, scale=2.2, grime=0.3, img="rough_block_wall", tile=1.8), loc=(X3 - 2.6, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("BackWall", [(-6, 0), (6, 0), (6, 3.6), (-6, 3.6)], 0, flat("#24180F"), loc=(X3, -5.0, 0))
ground_poly("DoorFloor", [(X3 - 6, -4), (X3 + 6, -4), (X3 + 6, 3), (X3 - 6, 3)], 0, tex_mat("#4A3422", var=0.08, scale=3.0, grime=0.0, img="floor_bricks_02", tile=1.4))
card("FloorSpill", 2.2, 3.4, (X3 + 0.1, 1.4, 0.006), soft_glow("#FFE2B0", 1.1, "FloorSpill", power=1.2, alpha=0.6)[0], upright=False)
card("DoorBeam", 2.0, 3.0, (X3, 2.2, 1.3), soft_glow("#FFE9C4", 1.0, "DoorBeam", power=1.4, alpha=0.14)[0])
ground_poly("Street", [(X3 - 30, 3), (X3 + 30, 3), (X3 + 30, 80), (X3 - 30, 80)], 0, tex_mat("#EAD0A4", var=0.08, scale=0.5, grime=0.0, img="mud_cracked_dry_03", tile=2.5))
for i, (x, y, w, h, c) in enumerate(((-3.2, 9, 3.0, 4.2, "#EBD3AA"), (3.4, 10, 3.2, 3.6, "#F2DEBA"), (-2.6, 16, 2.6, 3.0, "#F5E4C6"), (2.8, 18, 2.8, 3.4, "#F3E0BE"))):
    house(f"StreetHouse{i}", X3 + x, y, w, 2.4, h, c, windows=2)
for x in (-1.0, 1.0):
    box(f"GatePost{x}", X3 + x - 0.18, 13.8, 0, X3 + x + 0.18, 14.2, 2.6, "#C9A57A")
box("GateTop", X3 - 1.3, 13.75, 2.5, X3 + 1.3, 14.25, 2.9, "#B8936A", grime=0.0)
card("StreetSky", 120, 60, (X3, 40, -2), vgrad_mat("StreetSky", "#FFF4DE", "#F8D9A8", 0.5), base=True)
card("StreetSun", 30, 30, (X3, 38, 9), soft_glow("#FFF6E4", 2.2, "StreetSun", power=1.2)[0])
for i, (x, y, h, ln) in enumerate(((-5.0, 13, 5.8, 1), (5.4, 21, 6.4, -1), (-1.8, 30, 6.8, 1))):
    palm(f"StreetPalm{i}", (X3 + x, y, 0), h, ln * 0.6)
K_DOOR = Person("KDoor", (X3, 3.25, 0), KILLER, yaw=-62, facing=1, turban=True, beard="#2B1A12", short_beard=True)
SCH = Person("Scholar", (X3 + 1.25, 0.9, 0), SCHOLAR, yaw=-150, facing=-1, turban=True, beard="#EDEAE4", hair="#CFC8BC")
close_set("door")

# ================================================================ SET 4: the map (origin 900, 0, 0), seen from above
X4 = 900
ground_poly("Parchment", [(X4 - 10, -12), (X4 + 10, -12), (X4 + 10, 12), (X4 - 10, 12)], 0, flat("#D9BC86"))
ground_poly("BadLand", ell(X4, -4.2, 1.9, 1.5, n=30), 0.004, flat("#4A2C28"))
ground_poly("GoodLand", ell(X4, 4.2, 1.9, 1.5, n=30), 0.004, flat("#B89A3E"))
for i in range(8):
    for land, col, cy in (("Bad", "#22140F", -4.2), ("Good", "#FFF1D2", 4.2)):
        x, y = random.uniform(-1.2, 1.2), cy + random.uniform(-0.8, 0.8)
        ground_poly(f"{land}Icon{i}", [(X4 + x - 0.17, y - 0.13), (X4 + x + 0.17, y - 0.13), (X4 + x + 0.17, y + 0.13), (X4 + x - 0.17, y + 0.13)], 0.008, flat(col))
for i in range(21):
    y = -2.6 + i * 0.25
    ground_poly(f"Dash{i}", [(X4 - 0.03, y), (X4 + 0.03, y), (X4 + 0.03, y + 0.13), (X4 - 0.03, y + 0.13)], 0.006, flat("#6E5232"))
MARK = 0.22                                       # he lay a little nearer the good land
ground_poly("Marker", ell(X4, MARK, 0.14, 0.14, n=20), 0.014, flat("#9E2430"))
card("MarkerGlow", 0.9, 0.9, (X4, MARK, 0.011), soft_glow("#FFD98A", 1.2, "MarkerGlow", power=1.5, alpha=0.8)[0], upright=False)


def bar(name, length, col):
    """a measuring line that grows along +Y from its origin (scale Y draws it)"""
    return sb.mesh_obj(name, [(-0.045, 0, 0), (0.045, 0, 0), (0.045, length, 0), (-0.045, length, 0)], [(0, 1, 2, 3)], flat(col))


BAD_LEN, GOOD_LEN = MARK + 2.5, 2.5 - MARK
LINE_BAD = bar("LineBad", BAD_LEN, "#A83030")     # down to the land of evil
LINE_GOOD = bar("LineGood", GOOD_LEN, "#E8A838")  # up to the good land
LINE_BAD.location, LINE_BAD.rotation_euler = (X4 - 0.22, MARK, 0.02), (0, 0, math.pi)
LINE_GOOD.location = (X4 + 0.22, MARK, 0.02)
for ob, a0, a1 in ((LINE_BAD, 48.9, 49.6), (LINE_GOOD, 49.7, 50.4)):
    kit.key(ob, "scale", [(L(q(a0)), (1, 0.001, 1)), (L(q(a1)), (1, 1, 1))], ease="out")
# compare: both lines stand side by side from the same baseline; the good one is shorter
kit.key(LINE_BAD, "location", [(L(q(52.6)), (X4 - 0.22, MARK, 0.02)), (L(q(53.4)), (X4 - 0.3, -1.6, 0.03))], ease="in_out")
kit.key(LINE_BAD, "rotation_euler", [(L(q(52.6)), (0, 0, math.pi)), (L(q(53.4)), (0, 0, 0))], ease="in_out")
kit.key(LINE_GOOD, "location", [(L(q(52.6)), (X4 + 0.22, MARK, 0.02)), (L(q(53.4)), (X4 + 0.3, -1.6, 0.03))], ease="in_out")
GAP = card("GapGlow", 0.7, BAD_LEN - GOOD_LEN + 0.3, (X4 + 0.3, -1.6 + (BAD_LEN + GOOD_LEN) / 2, 0.025),
           soft_glow("#FFF2C8", 1.6, "GapGlow", power=1.2, alpha=0.9)[0], upright=False)
close_set("map")

# ================================================================ timeline: shots (absolute seconds), camera per shot
# (t0, set, cam_from, cam_to, aim_from, aim_to, lens)   positions relative to the set origin
R, RM, D, MP = (0, 0, 0), (X2, 0, 0), (X3, 0, 0), (X4, 0, 0)
SHOTS = [
    (0.00, "road", (1.8, -4.6, 2.6), (1.6, -4.0, 2.3), (-0.2, 3.5, 0.5), (-0.2, 3.2, 0.45), 35),
    (1.60, "road", (1.4, -3.2, 2.4), (1.2, -2.7, 2.1), (-0.1, 0.9, 0.45), (-0.1, 0.9, 0.45), 35),
    (3.00, "road", (2.6, -2.6, 0.9), (2.2, -2.15, 0.82), (-0.7, 1.1, 1.0), (-0.7, 1.1, 1.05), 35),
    (4.50, "road", (0.75, -11.6, 0.55), (0.5, -10.2, 0.75), (0.2, -8, 1.35), (0.2, -8, 1.4), 35),         # 99: he stands, backlit
    (6.55, "road", (3.0, -8.4, 1.1), (3.0, -6.6, 1.15), (0, -7.8, 1.0), (0, -6.0, 1.0), 35),           # walking, asking
    (8.10, "road", (10, -15, 9), (6.5, -11, 5.5), (0, -4.5, 0), (0, -4.5, 0), 35),                   # small on the long road
    (9.20, "road", (-3.0, 4.0, 1.6), (-4.5, 7.0, 2.0), (-9, 14, 1.8), (-9, 14, 1.8), 35),              # the monk's hut
    (10.25, "room", (0.4, -3.2, 1.45), (0.2, -2.8, 1.45), (-1.1, 0.2, 1.3), (-1.1, 0.2, 1.3), 35),     # I have killed 99
    (11.90, "room", (-0.75, -1.5, 1.58), (-0.8, -1.2, 1.58), (-1.1, 0.2, 1.5), (-1.1, 0.2, 1.5), 35),  # can I still repent?
    (13.30, "room", (0.2, -2.0, 1.35), (0.3, -1.7, 1.3), (0.85, 1.55, 1.22), (0.85, 1.55, 1.22), 35),      # the monk said
    (14.40, "room", (0.78, -0.4, 1.45), (0.8, -0.25, 1.45), (0.95, 1.55, 1.43), (0.95, 1.55, 1.43), 35),   # NO
    (15.00, "room", (0.32, -0.5, 0.98), (0.33, -0.36, 0.95), (0.25, 0.5, 1.02), (0.25, 0.5, 1.0), 35), # candle, shadow, out
    (17.50, "road", (2.7, -8.7, 0.8), (2.7, -7.7, 0.8), (0, -8.0, 1.0), (-0.5, -6.85, 1.05), 35),         # still asking
    (18.60, "road", (1.3, -6.75, 0.28), (1.3, -6.05, 0.28), (0, -6.45, 0.22), (0, -5.85, 0.22), 35),   # feet
    (19.60, "door", (-0.6, -2.6, 1.3), (-0.4, -2.0, 1.3), (0, 3, 1.3), (0, 3, 1.3), 35),               # the scholar's doorway
    (20.80, "door", (-0.2, -1.4, 1.5), (0.0, -1.1, 1.5), (1.25, 0.9, 1.45), (1.25, 0.9, 1.45), 35),    # Yes
    (22.60, "door", (0.3, 0.5, 1.45), (0.25, 0.85, 1.45), (0, 3.25, 1.4), (0, 3.25, 1.42), 35),        # he listens
    (24.90, "door", (0.45, -0.6, 1.55), (0.55, -0.4, 1.55), (1.25, 0.9, 1.5), (1.2, 0.9, 1.5), 35),    # go to such and such a land
    (26.30, "road", (-2.0, 41.6, 1.4), (-2.3, 42.6, 2.9), (-2.6, 48.2, 0.8), (-1.8, 53, 0.6), 28),                           # the good land
    (29.00, "door", (0.7, -0.5, 1.5), (0.75, -0.3, 1.5), (1.25, 0.9, 1.5), (1.25, 0.9, 1.5), 35),      # never go back
    (31.60, "road", (0, -13, 1.2), (0, -19, 2.4), (0, -40, 3.0), (0, -40, 3.0), 35),                   # a land of evil
    (33.30, "road", (3.0, -3.6, 1.1), (3.0, -2.4, 1.1), (0, -3.0, 1.0), (0, -1.8, 1.0), 35),           # he set out
    (34.40, "road", (14, -3, 7), (13, -2, 6.5), (0, -0.5, 0.5), (0, -0.5, 0.5), 35),                   # halfway there
    (35.50, "road", (2.2, -1.45, 0.8), (2.0, -1.2, 0.75), (0, -0.7, 0.7), (0, -0.65, 0.45), 35),         # death came to him
    (36.10, "road", (1.2, -3.2, 2.6), (1.0, -2.7, 2.25), (0.1, 0.1, 0.2), (0.1, 0.1, 0.2), 35),        # FREEZE
    (37.24, "road", (2.6, -2.6, 0.9), (2.25, -2.2, 0.85), (-0.7, 1.1, 1.0), (-0.7, 1.1, 1.05), 35),    # angels of mercy
    (39.60, "road", (0.9, -1.35, 0.55), (0.78, -1.15, 0.5), (0.0, 0.1, 0.25), (0.0, 0.1, 0.25), 35),   # his heart
    (41.60, "road", (-2.2, -2.1, 0.85), (-1.95, -1.8, 0.8), (0.6, 1.0, 0.85), (0.6, 1.0, 0.9), 35),    # angels of punishment
    (43.50, "road", (1.9, -4.4, 2.8), (1.7, -3.8, 2.5), (-0.2, 1.6, 0.45), (-0.2, 1.6, 0.45), 35),             # never a good deed
    (45.40, "road", (1.6, -5.4, 0.6), (1.4, -4.8, 0.7), (0, 2.6, 3.6), (0, 2.6, 1.5), 35),             # an angel came
    (48.40, "map", (0, -1.4, 12.0), (0, -1.1, 10.8), (0, 0, 0), (0, 0, 0), 35),                         # measure
    (50.40, "map", (0.3, -0.9, 5.2), (0.3, -0.7, 4.5), (0, 0.2, 0), (0, 0.2, 0), 35),                  # whichever he is closer to
    (52.50, "map", (0, -1.6, 7.0), (0, -1.2, 6.0), (0, -0.2, 0), (0, -0.1, 0), 35),          # they measured
    (53.80, "map", (0.1, 0.2, 2.6), (0.1, 0.5, 1.9), (0.05, 1.0, 0), (0.05, 1.0, 0), 35),             # closer
    (55.60, "road", (1.6, -2.8, 1.3), (1.2, -2.2, 1.1), (-0.2, 0.5, 0.6), (-0.2, 0.5, 0.7), 35),       # mercy took him
    (56.95, "road", (2.6, -7.6, 4.2), (1.8, -4.6, 2.6), (-0.2, 3.8, 0.6), (-0.2, 3.5, 0.5), 35),             # what's stopping you (loops to frame 1)
]
END_T = 60.27
ORBIT = {33.30: -70, 0.00: 14, 3.00: -16, 8.10: 45, 22.60: 28, 26.30: -18, 34.40: 40, 36.10: 70, 37.24: 22, 41.60: -22, 43.50: 18,
         48.40: 20, 55.60: 50, 56.95: -14}
# per-shot camera language: roll = dutch tilt (deg, start->end), zoom = lens (start->end) with its own easing,
# ease = how the move itself is paced. 4.50 is a dolly zoom: the camera pushes in while the lens widens.
FX = {1.60: dict(roll=(-6, 0)),
      4.50: dict(zoom=(52, 32), ease="in_out"),
      9.20: dict(roll=(0, -3)),
      10.25: dict(roll=(4, 2)),
      11.90: dict(roll=(0, -4), zoom=(35, 44), ease="in_out"),
      13.30: dict(zoom=(35, 40)),
      14.40: dict(zoom=(35, 62), zease="expo"),
      19.60: dict(zoom=(30, 40), ease="in_out"),
      26.30: dict(ease="in_out"),
      31.60: dict(roll=(-7, -3)),
      35.50: dict(zoom=(35, 50), zease="in"),
      37.24: dict(roll=(0, 5)),
      41.60: dict(roll=(0, -5)),
      45.40: dict(zoom=(28, 35), ease="in_out")}
EASE = {"in_out": smooth, "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u), "in": lambda u: u ** 3}
HANDHELD = {10.25: 0.014, 11.90: 0.012, 13.30: 0.012, 14.40: 0.02, 15.00: 0.012, 35.50: 0.018}   # stronger than the default
SMOOTH = {26.30, 36.10}            # crane and bullet-time: no hand in them


def wob(t, seed):
    """smooth deterministic noise in about -1..1 (the same in every render chunk)"""
    a, b, c = seed * 1.618, seed * 2.718, seed * 0.577
    return (math.sin(t * 6.283 + a) + 0.6 * math.sin(t * 13.38 + b) + 0.3 * math.sin(t * 29.5 + c)) / 1.9
SF = [q(s[0]) for s in SHOTS] + [q(END_T) + 1]
ORIG = {"road": R, "room": RM, "door": D, "map": MP}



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
    if 36.1 <= t0 < 37.0:                         # FREEZE: slow motion feel, the camera still creeping in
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
# killer standing on the road (99)
K_STAND.window([(4.5, 6.55)])
K_STAND.breathe(4.5, 6.6)
K_STAND.arm(0, [(4.5, 3), (6.5, 3)]); K_STAND.arm(1, [(4.5, 7), (6.5, 6)])
K_STAND.head_keys([(4.5, 0, 0, 0), (5.6, 0, -0.012, -4), (6.5, 0, -0.012, -4)])
# the walker: three walks, then the fall
K_WALK.window([(6.55, 9.2), (17.5, 19.6), (33.3, 36.1)])
K_WALK.force = [(35.5, 36.2, "side")]
# he stops by people on the road and asks; they point him on up the road (to the monk, and later to the scholar)
K_WALK.walk(6.55, 7.65, (0, -7.8, 0), (0, -6.6, 0))
K_WALK.walk(8.75, 9.2, (0, -6.6, 0), (0, -6.05, 0))
K_WALK.walk(17.5, 17.9, (0, -8.2, 0), (0, -7.7, 0))
K_WALK.walk(18.55, 19.6, (0, -7.7, 0), (0, -6.0, 0), period=0.56)
for a_, b_ in ((7.65, 8.75), (17.9, 18.55)):
    K_WALK.stand_feet(q(a_ + 0.04)); K_WALK.stand_feet(q(b_ - 0.04))
    K_WALK.arm(0, [(a_ + 0.05, 4), (b_ - 0.05, 4)]); K_WALK.arm(1, [(a_ + 0.05, 4), (b_ - 0.05, 4)])
    K_WALK.elbow(0, [(a_ + 0.05, -5), (b_ - 0.05, -5)])
    K_WALK.elbow(1, [(a_ + 0.05, -5), (a_ + 0.3, 42), (b_ - 0.25, 38), (b_ - 0.05, -5)])   # an open, asking hand
    K_WALK.head_keys([(a_, 0, 0, 0), (a_ + 0.3, 0, 0.012, 3), (b_ - 0.15, 0, 0.012, 3), (b_ + 0.05, 0, 0, 0)])
K_WALK.talk(7.6, 8.6)
for i_, (p_, t_) in enumerate(((TA[0], 7.85), (TA[1], 8.0), (TA[2], None), (TB[0], 18.0), (TB[1], 18.12))):
    w0, w1 = ((6.55, 9.2) if i_ < 3 else (17.5, 19.6))
    p_.window([(w0, w1)])
    p_.breathe(w0, w1)
    p_.arm(0, [(w0, 4), (w1, 4)])
    if t_ is None:                                  # he only watches, then turns his head up the road
        p_.arm(1, [(w0, 4), (w1, 4)])
        p_.head_keys([(w0, 0, 0, 0), (8.0, 0, 0, 0), (8.3, 0.012, 0, -5), (w1, 0.012, 0, -5)])
        continue
    p_.arm(1, [(w0, 4), (t_, 4), (t_ + 0.25, 74), (t_ + 0.4, 71), (w1, 70)])
    p_.elbow(1, [(w0, -5), (t_, -5), (t_ + 0.25, 4), (w1, 2)])
    p_.head_keys([(w0, 0, 0, 0), (t_, 0, 0, 0), (t_ + 0.3, 0.012, 0, -6), (t_ + 0.65, 0.012, -0.01, -6), (t_ + 0.9, 0.012, 0, -6)])
    p_.talk(t_ + 0.1, t_ + 0.7, gain=0.0)
# the good land at prayer: standing, bowing, rising, prostrating; the imam leads a breath ahead
for w_, lead in WORSHIP:
    w_.act(lead)
for m_ in PRAY_MATS:
    WIN[m_] = [(26.3, 29.0)]
K_WALK.walk(33.3, 35.55, (0, -3.0, 0), (0, -0.8, 0))           # he falls where the fallen man lies
for fr in run(35.55, 36.1):                       # death came to him: he sinks and falls forward (no violence, no wound)
    u = smooth((T(fr) - 35.6) / 0.42)
    for r_ in K_WALK.v.values():
        r_.inner.rotation_euler = (0, math.radians(88 * u), 0)
        r_.inner.location = (0, 0, 0.2 * u)
        r_.inner.keyframe_insert("rotation_euler", frame=L(fr))
        r_.inner.keyframe_insert("location", frame=L(fr))
    K_WALK.v["side"].near_arm.rotation_euler = (0, math.radians(-60 * u), 0)
    K_WALK.v["side"].near_arm.keyframe_insert("rotation_euler", frame=L(fr))
K_WALK.stand_feet(q(35.6))
# the fallen man: at the start, and from the moment he falls to the end
K_LIE.window([(0, 4.5), (36.1, END_T)])

# the monk's hut: the killer asks, the monk answers
K_ROOM.breathe(10.2, 15.1)
K_ROOM.talk(10.30, 13.30, gain=1.2)
K_ROOM.elbow(0, [(10.25, -5), (11.9, -5), (12.45, 50), (13.3, 46)]); K_ROOM.elbow(1, [(10.25, -5), (11.9, -5), (12.5, 52), (13.3, 48)])
K_ROOM.arm(0, [(10.25, 4), (11.9, 4), (12.45, 12), (13.3, 10)]); K_ROOM.arm(1, [(10.25, 4), (11.9, 4), (12.5, 14), (13.3, 12)])
K_ROOM.head_keys([(10.25, 0, 0, 0), (12.4, 0, 0.01, 4), (13.3, 0, 0.01, 4)])
MONK_R.breathe(10.2, 15.1)
MONK_R.talk(14.45, 14.95, gain=1.4)
MONK_R.arm(0, [(10.25, 4), (15, 4)]); MONK_R.arm(1, [(10.25, 4), (15, 4)])
MONK_R.head_keys([(13.3, 0, 0, 0), (14.42, 0, 0, 0), (14.55, -0.025, 0, 0), (14.68, 0.025, 0, 0), (14.81, -0.02, 0, 0), (14.95, 0, 0, 0)])
window(BLACK, [(15.95, 17.5)])
kit.key(WALL_SHADOW, "location", [(L(q(15.0)), (X2 - 3.0, 1.9, 1.5)), (L(q(15.6)), (X2 + 0.2, 1.9, 1.5))], ease="in_out")
for fr in run(9.0, 17.6, 2):                      # candle flicker, then it goes out
    t = T(fr)
    k = 1.0 if t < 15.62 else max(0.0, 1 - (t - 15.62) / 0.2)
    fl = 1.0 + 0.08 * math.sin(t * 23) + 0.05 * math.sin(t * 37)
    FLAME.scale = (fl * max(k, 0.001), (1 + 0.1 * math.sin(t * 17)) * max(k, 0.001), 1)
    FLAME.keyframe_insert("scale", frame=L(fr))
    FLAME_GLOW_E.inputs["Strength"].default_value = 1.0 * k * (0.92 + 0.08 * math.sin(t * 19))
    FLAME_GLOW_E.inputs["Strength"].keyframe_insert("default_value", frame=L(fr))

# the scholar
K_DOOR.breathe(19.5, 33.4)
K_DOOR.arm(0, [(19.6, 4), (33.3, 4)]); K_DOOR.arm(1, [(19.6, 4), (33.3, 4)])
K_DOOR.head_keys([(19.6, 0, 0, 0), (22.6, 0, 0, 0), (23.6, 0, -0.012, 5), (24.9, 0, -0.012, 5)])
SCH.breathe(19.5, 33.4)
SCH.talk(20.82, 33.30, gain=1.2)
SCH.head_keys([(20.8, 0, 0, 0), (20.95, 0, -0.025, 0), (21.2, 0, 0, 0), (33.3, 0, 0, 0)])                 # "Yes": a nod
SCH.arm(1, [(20.8, 4), (24.9, 4), (25.3, 22), (26.3, 22), (28.8, 6), (29.2, 6), (29.7, 20), (31.1, 20), (31.6, 4), (33.3, 4)])
SCH.elbow(1, [(20.8, -5), (24.9, -5), (25.3, 62), (26.3, 60), (28.8, -5), (29.2, -5), (29.7, 58), (31.1, 56), (31.6, -5)])
SCH.elbow(0, [(20.8, -5), (21.6, -5), (22.2, 50), (24.6, 46), (24.9, -5)])
SCH.arm(0, [(20.8, 4), (21.6, 4), (22.2, 14), (24.6, 12), (24.9, 4), (33.3, 4)])

# the angels: fade in after his death, the dispute, the angel in the form of a man, mercy takes him, loop
lights = [o for g in G_OBJS.values() for (o1, o2, _, _) in g for o in (o1, o2)]
for ob in lights + POOL_OBJS:
    WIN[ob] = [(0, 4.5), (36.6, END_T)]


def strength(gname, keys):
    for t, k in keys:
        for em, base in G_NODES[gname]:
            em.inputs["Strength"].default_value = base * k
            em.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t)))
        POOLS[gname].inputs["Strength"].default_value = k
        POOLS[gname].inputs["Strength"].keyframe_insert("default_value", frame=L(q(t)))


strength("mercy", [(0, 0.8), (0.5, 1.25), (1.2, 0.85), (2.0, 1.4), (2.7, 0.8), (3.6, 1.2), (4.4, 1.3), (36.6, 0.0), (37.3, 0.9),
                   (37.8, 1.5), (40.9, 1.6), (41.6, 0.7), (45.3, 0.8), (55.6, 1.0), (56.3, 2.2), (56.9, 2.4), (56.95, 0.8), (57.6, 1.2), (60.27, 0.8)])
strength("other", [(0, 0.8), (0.9, 1.2), (1.6, 0.8), (2.6, 1.4), (3.3, 0.85), (3.9, 1.25), (4.4, 1.3), (36.6, 0.0), (37.3, 0.9),
                   (37.8, 0.7), (41.6, 0.8), (42.1, 1.5), (45.3, 1.6), (45.6, 0.8), (55.6, 0.8), (56.2, 0.15), (56.9, 0.1), (56.95, 0.8), (57.6, 1.25), (60.27, 0.8)])
# mercy closes in around him when they take him; reset for the loop
for o1, o2, x, y in G_OBJS["mercy"]:
    for ob in (o1, o2):
        kit.key(ob, "location", [(L(q(55.6)), (x, y, 0)), (L(q(56.9)), (x * 0.35, y * 0.5, 0)), (L(q(56.95)), (x, y, 0))], ease="in_out")
# breathing columns
for g in G_OBJS.values():
    for o1, o2, x, y in g:
        ph = random.uniform(0, 6)
        for fr in run(0, 61, 4):
            t = T(fr)
            o1.scale = (1.0 + 0.05 * math.sin(t * 2.1 + ph), 1.0, 1.0 + 0.04 * math.sin(t * 1.7 + ph))
            o1.keyframe_insert("scale", frame=L(fr))
WIN[MSG] = [(45.4, 48.4)]
WIN[MSG_HALO] = [(45.4, 48.4)]
kit.key(MSG, "location", [(L(q(45.4)), (0, 2.6, 5.5)), (L(q(47.2)), (0, 2.6, 0.0))], ease="out")
kit.key(MSG_HALO, "location", [(L(q(45.4)), (0, 2.65, 7.0)), (L(q(47.2)), (0, 2.65, 1.6))], ease="out")
kit.key(GAP, "scale", [(L(q(53.7)), (0.001, 0.001, 1)), (L(q(54.0)), (1, 1, 1))], ease="out")
window(GAP, [(53.7, END_T)])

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
            out.setdefault(cur, []).append(((f0 - 1) / FPS, prev / FPS))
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

lseq = {}
for fr in range(A0, A1 + 1):
    if fr not in CAMPOS:
        continue
    cx_, cy_, cz_ = (CAMPOS[fr][i_] - K_LIE.loc[i_] for i_ in range(3))
    hz_ = math.hypot(cx_, cy_) or 1e-6
    elev_ = math.degrees(math.atan2(cz_, hz_))
    lseq[fr] = "px" if cx_ > 0 else "nx"                  # always lying on his side, seen in profile
for i_ in range(len(SHOTS)):                      # he lies still: one drawing for a whole shot (the one at its middle)
    fs_ = [f for f in range(SF[i_], SF[i_ + 1]) if f in lseq]
    if fs_:
        k_ = lseq[fs_[len(fs_) // 2]]
        for f in fs_:
            lseq[f] = k_
lw = runs(lseq)
for fr in range(A0, A1 + 1):                            # lean the drawing from above up toward a low camera (none when overhead)
    if fr not in CAMPOS:
        continue
    cx_, cy_, cz_ = (CAMPOS[fr][i_] - K_LIE.loc[i_] for i_ in range(3))
    elev_ = math.degrees(math.atan2(cz_, math.hypot(cx_, cy_)))
    K_LIE.lean.rotation_euler = (math.radians(max(0.0, min(55.0, 78.0 - elev_))), 0, 0)
    K_LIE.lean.keyframe_insert("rotation_euler", frame=L(fr))
for key_, base_ in (("px", 0.0), ("nx", 180.0)):          # each profile card swings up to 55 degrees toward the camera (never edge-on)
    root_ = K_LIE.v[key_]
    for fr in range(A0, A1 + 1):
        if fr not in CAMPOS:
            continue
        i_ = max([k for k in range(len(SHOTS)) if SF[k] <= fr] or [0])          # one angle for the whole shot: he lies still while the camera moves
        fm_ = min(max((SF[i_] + SF[i_ + 1]) // 2, A0), A1)
        cp_ = CAMPOS.get(fm_, CAMPOS[fr])
        az_ = math.degrees(math.atan2(cp_[1] - K_LIE.loc[1], cp_[0] - K_LIE.loc[0]))
        dz_ = (az_ - base_ + 180) % 360 - 180
        root_.rotation_euler = (0, 0, math.radians(base_ + max(-40.0, min(40.0, dz_)) + 90))
        root_.keyframe_insert("rotation_euler", frame=L(fr))
VIEW_LOG["Fallen"] = {k: [(round(a0, 2), round(a1, 2)) for a0, a1 in w] for k, w in lw.items()}
for k, r in K_LIE.v.items():
    for o in tree(r):
        WIN[o] = own_wins(K_LIE.wins, lw.get(k, []))
WIN[K_LIE.shadow] = K_LIE.wins
if START == 1:
    json.dump(VIEW_LOG, open(os.path.join(os.path.dirname(TEX_DIR), "views-log.json"), "w"), indent=1)

# ================================================================ light: every surface here glows its own colour (no lamps: lamps and shadows
# flicker at one render sample). This pass multiplies each surface by a light field in world space: the ambient light of its place
# plus soft pools from the real light sources in the story (the candle, the window, the doorway, the angels, the messenger), so near a
# light is bright and warm and away from it falls into shade. Steady every frame, still flat 2D, no cel shadows.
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
in_door, in_map = _m("SUBTRACT", g2, g3), g3
ROAD_AMB = _val("RoadAmb", 1.0)
evil = _m("MULTIPLY", _m("DIVIDE", _m("SUBTRACT", _m("MULTIPLY", Y_, -1.0), 22.0), 10.0, clamp=True), in_road)     # toward the land of evil
road = _v("SCALE", _v("ADD", _v("SCALE", (1.0, 1.0, 1.0), None, _m("SUBTRACT", 1.0, evil)), _v("SCALE", _col("#8E7C86"), None, evil)), None,
          ROAD_AMB.outputs[0])
street = _m("GREATER_THAN", Y_, 3.05)                                                                               # the scholar's street is in the sun
door = _v("ADD", _v("SCALE", _col("#A99A8C"), None, _m("SUBTRACT", 1.0, street)), _v("SCALE", (1.0, 1.0, 1.0), None, street))
amb = _v("ADD", _v("ADD", _v("SCALE", road, None, in_road), _v("SCALE", _col("#6E5A4A"), None, in_room)),
         _v("ADD", _v("SCALE", door, None, in_door), _v("SCALE", (1.0, 1.0, 1.0), None, in_map)))
LIGHT_V = {"RoadAmb": ROAD_AMB}


def light(name, pos, hx, radius, strength):
    d = _v("DISTANCE", _geo.outputs["Position"], pos)
    fall = _m("DIVIDE", 1.0, _m("ADD", 1.0, _m("POWER", _m("DIVIDE", d.node.outputs["Value"], radius), 2.0)))   # soft inverse-square pool
    LIGHT_V[name] = _val(name, strength)
    return _v("SCALE", _col(hx), None, _m("MULTIPLY", fall, LIGHT_V[name].outputs[0]))


acc = amb
for nm_, pos_, hx_, r_, st_ in (("Candle", (X2 + 0.25, 0.52, 1.12), "#FFB060", 1.15, 1.9),
                                ("Window", (X2 + 1.9, 1.9, 2.25), "#FFD49A", 1.3, 0.55),
                                ("Doorway", (X3, 3.4, 1.5), "#FFE9C8", 1.6, 0.75),
                                ("Mercy", (-2.1, 0.9, 0.9), "#FFC96A", 2.3, 0.0),
                                ("Other", (2.1, 0.9, 0.9), "#7FA4FF", 2.3, 0.0),
                                ("Messenger", (0.0, 1.6, 1.3), "#FFF6E6", 3.0, 0.0)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the candle follows its flame (and goes out with it); the angels' light follows their columns, only while they are there
lkey("Candle", [(T(fr), 1.9 * (1.0 if T(fr) < 15.62 else max(0.0, 1 - (T(fr) - 15.62) / 0.2)) * (0.92 + 0.08 * math.sin(T(fr) * 19)))
                for fr in run(9.0, 17.6, 2)])
lkey("Window", [(15.6, 0.55), (15.8, 0.0)])
for gname, lname, keys in (("mercy", "Mercy", [(0, 0.8), (0.5, 1.25), (1.2, 0.85), (2.0, 1.4), (2.7, 0.8), (3.6, 1.2), (4.4, 1.3), (4.48, 1.3), (4.5, 0.0),
                                                (36.6, 0.0), (37.3, 0.9), (37.8, 1.5), (40.9, 1.6), (41.6, 0.7), (45.3, 0.8), (55.6, 1.0), (56.3, 2.2),
                                                (56.9, 2.4), (56.95, 0.8), (57.6, 1.2), (60.27, 0.8)]),
                           ("other", "Other", [(0, 0.8), (0.9, 1.2), (1.6, 0.8), (2.6, 1.4), (3.3, 0.85), (3.9, 1.25), (4.4, 1.3), (4.48, 1.3), (4.5, 0.0),
                                               (36.6, 0.0), (37.3, 0.9), (37.8, 0.7), (41.6, 0.8), (42.1, 1.5), (45.3, 1.6), (45.6, 0.8), (55.6, 0.8),
                                               (56.2, 0.15), (56.9, 0.1), (56.95, 0.8), (57.6, 1.25), (60.27, 0.8)])):
    lkey(lname, [(t_, 1.15 * k_) for t_, k_ in keys])
lkey("Messenger", [(45.35, 0.0), (45.4, 0.0), (46.3, 2.0), (48.35, 1.7), (48.4, 0.0)])
# the road dims a little when the angels are there, so their light reads (same at the end and the start: the loop)
lkey("RoadAmb", [(0.0, 0.8), (4.45, 0.8), (4.5, 1.0), (36.05, 1.0), (36.6, 0.8), (48.4, 0.8), (55.6, 0.8), (END_T, 0.8)])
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
sb.finish(bloom=0.45, vignette=0.32, grain=0.02, haze=0.55, haze_color="#FFE6BC", haze_start=6.0, haze_depth=110.0, paint=5)
