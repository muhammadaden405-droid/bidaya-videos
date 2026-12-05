"""Story 2, Sealed Inside a Cave: the whole vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: al-Bukhari, from Ibn Umar (al-Bidaya 2/163-164). The woman in the third man's story is never shown.
Characters, camera, light field and visibility come from Story 1 (shots/s1-full/s1-full.py); sets, shots and acting are new.
Times are absolute seconds of the narration (shots/s2-cave/words.json). --arg start=F renders from absolute frame F (chunks).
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
ENV = json.load(open(a.get("env", "shots/s2-cave/env.json")))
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


TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s2-cave/env.json"))), "..", "s1-full", "textures")   # shared with Story 1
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

# ================================================================ Story 2 cast: three men, each with his own colour
MAN1 = dict(robe="#4F6B3A", robe_d="#3C5229", wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#2E2A1E")
MAN2 = dict(robe="#B8742E", robe_d="#8E5821", wrap="#F0E6D2", wrap_d="#D8CBB2", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#5A3416")
MAN3 = dict(robe="#1F6E6A", robe_d="#165552", wrap="#E6E0D2", wrap_d="#CCC4B2", skin="#86583A", skin_d="#5A3A26", sandal="#2E2420", belt="#123E3B")

# ================================================================ SET 1: the cave (origin 0, 0, 0). The mouth faces +Y; outside is the rainy hillside.
MOUTH_Y = 4.0
ROCK_C = ["#3A3430", "#423A34", "#36302C", "#2E2926"]


def cave_r(th, y, seed):
    """jagged radius of the cave's cross-section at angle th (0..pi) and depth y"""
    return (2.6 + 0.22 * math.sin(th * 5 + seed) + 0.15 * math.sin(th * 11 + y * 1.7 + seed * 2) + 0.12 * math.sin(y * 0.9 + seed)
            + 0.25 * math.sin(th) * math.sin(y * 0.45 + 1.0))


NT, rings = 22, []
ys = [-7.0 + 0.5 * i for i in range(int((MOUTH_Y + 7.0) / 0.5) + 1)]
verts, faces = [], []
for j, y in enumerate(ys):
    for i in range(NT + 1):
        th = math.pi * i / NT
        r = cave_r(th, y, 1.3)
        verts.append((r * math.cos(th) * 1.05, y, max(0.0, r * math.sin(th) * 1.15 - 0.15)))
for j in range(len(ys) - 1):
    for i in range(NT):
        a_ = j * (NT + 1) + i
        faces.append((a_, a_ + 1, a_ + NT + 2, a_ + NT + 1))
sb.mesh_obj("CaveRock", verts, faces, tex_mat("#3E3632", var=0.16, scale=1.6, grime=0.35, ripple=0.06, ripple_scale=0.8))
sb.mesh_obj("CaveBack", [(v[0], ys[0], v[2]) for v in verts[:NT + 1]] + [(0, ys[0], 0.4)], [tuple(range(NT + 1))], flat("#1C1816"))
ground_poly("CaveFloor", [(-3.4, -7.2), (3.4, -7.2), (3.4, MOUTH_Y + 0.6), (-3.4, MOUTH_Y + 0.6)], 0.0,
            tex_mat("#5A4E44", var=0.1, scale=0.9, grime=0.0, img="gravelly_sand", tile=1.6))
for i in range(30):                                   # loose stones on the floor
    x, y, r = random.uniform(-2.2, 2.2), random.uniform(-6, 3.5), random.uniform(0.04, 0.16)
    if abs(x) < 1.4 and -2.0 < y < 0.5:
        continue
    ground_poly(f"Stone{i}", ell(x, y, r, r * 0.7, n=9), 0.005, flat(random.choice(("#4A4038", "#3A322C", "#544840"))))
# the mouth: a wall of rock with an arch opening, seen from inside
ARCH_W, ARCH_H = 1.15, 2.35
outer = [(v[0] * 1.02, v[2] * 1.02) for v in verts[(len(ys) - 1) * (NT + 1):]]
inner = [(ARCH_W * math.cos(math.pi * i / NT) * (1 + 0.06 * math.sin(i * 1.7)), ARCH_H * math.sin(math.pi * i / NT) * (1 + 0.05 * math.sin(i * 2.3)))
         for i in range(NT + 1)]
mv = [(x, MOUTH_Y, z) for x, z in outer] + [(x, MOUTH_Y + 0.02, z) for x, z in inner]
mf = [(i, i + 1, NT + 2 + i, NT + 1 + i) for i in range(NT)]
sb.mesh_obj("MouthWall", mv, mf, tex_mat("#3A332E", var=0.16, scale=1.6, grime=0.35, ripple=0.06, ripple_scale=0.8))
# the boulder: a lumpy rock that seals the arch (rolled in from the right at the start, rolled away at the end)
bm_v, bm_f = [], []
NU, NV = 16, 10
for j in range(NV + 1):
    ph_ = math.pi * j / NV
    for i in range(NU):
        th = 2 * math.pi * i / NU
        r = 1.0 + 0.09 * math.sin(th * 3 + j) + 0.07 * math.sin(ph_ * 4 + i * 0.7) + 0.05 * math.sin(th * 7 + ph_ * 5)
        bm_v.append((r * math.sin(ph_) * math.cos(th), r * math.sin(ph_) * math.sin(th) * 0.75, r * math.cos(ph_)))
for j in range(NV):
    for i in range(NU):
        a_, b_ = j * NU + i, j * NU + (i + 1) % NU
        bm_f.append((a_, b_, b_ + NU, a_ + NU))
BOULDER = kit.empty((0.0, MOUTH_Y + 0.55, 1.3), "Boulder")
bo = sb.mesh_obj("BoulderRock", bm_v, bm_f, tex_mat("#4A4440", var=0.18, scale=1.3, grime=0.4, ripple=0.05, ripple_scale=0.9))
bo.scale = (1.55, 1.2, 1.45)
bo.parent = BOULDER
# the crack of light around the boulder (grows as the rock moves)
CRACK_M, CRACK_E = soft_glow("#DDE8F6", 1.6, "Crack", power=1.4, alpha=0.9)
CRACK = card("CrackGlow", 0.16, 2.6, (-1.05, MOUTH_Y - 0.05, 1.15), CRACK_M)
SHAFT_M, SHAFT_E = soft_glow("#D8E4F2", 1.0, "CaveShaft", power=1.3, alpha=0.22)
SHAFT = card("CaveShaft", 1.4, 4.2, (-0.6, MOUTH_Y - 1.6, 1.2), SHAFT_M)
SHAFT.rotation_euler = (math.radians(68), 0, math.radians(8))
# dust after the slam
DUST_M, DUST_E = soft_glow("#8A7A6A", 0.6, "Dust", power=1.6, alpha=0.5)
DUST = []
for i in range(9):
    d_ = card(f"Dust{i}", 1.0, 1.0, (random.uniform(-1.3, 1.3), MOUTH_Y - random.uniform(0.3, 1.6), random.uniform(0.2, 1.6)), DUST_M)
    DUST.append(d_)
# outside: rainy hillside under a grey sky
ground_poly("Hill", [(-60, MOUTH_Y + 0.3), (60, MOUTH_Y + 0.3), (60, 90), (-60, 90)], -0.02,
            tex_mat("#5E5A4C", var=0.1, scale=0.3, grime=0.0, img="sandy_gravel", tile=3.0))
for k, (dist, col, amp, h0) in enumerate(((22, "#5A6068", 2.0, 0.6), (38, "#6E7680", 3.5, 1.5), (60, "#8A929C", 5.0, 3.0))):
    xs = [-90 + i * 4 for i in range(46)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.06 + ph)) * (0.6 + 0.4 * math.sin(x * 0.13 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"Ridge{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
SKY_RAIN = card("RainSky", 240, 120, (0, 80, -8), vgrad_mat("RainSky", "#A9B4C2", "#5C6674", 0.6), base=True)
# seen from outside, the camera looks back at the mountain: a dark mountain mass and a grey sky behind it
xs_ = [-40 + i * 2 for i in range(41)]
top_ = [4.5 + 6.5 * math.exp(-((x - 1.5) / 11.0) ** 2) + 0.5 * math.sin(x * 0.7) + 0.3 * math.sin(x * 1.9) for x in xs_]
n_ = len(xs_)
sb.mesh_obj("Mountain", [(x, -6.0, -0.5) for x in xs_] + [(x, -6.0, t) for x, t in zip(xs_, top_)],
            [(i, i + 1, n_ + i + 1, n_ + i) for i in range(n_ - 1)], tex_mat("#4A4440", var=0.12, scale=0.5, grime=0.3, ripple=0.04, ripple_scale=0.5))
card("HillSky", 300, 140, (0, -70, -10), vgrad_mat("HillSky", "#AEB8C6", "#5E6876", 0.6), base=True, yaw=180)
SUNBREAK = card("SunBreak", 50, 50, (6, 78, 14), soft_glow("#FFF0D0", 1.8, "SunBreak", power=1.3, alpha=0.9)[0])
# the outside face of the hill around the cave mouth (seen from outside): a rocky slope, highest over the arch
HILL_M = tex_mat("#5A544C", var=0.16, scale=1.2, grime=0.35, ripple=0.05, ripple_scale=0.8)
def _jag(x0, x1, z0, z1, n, seed):
    return [(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n + 0.35 * math.sin(i * 2.1 + seed) + 0.2 * math.sin(i * 4.7 + seed)) for i in range(n + 1)]
left = [(-14, 0.0), (-1.05, 0.0), (-1.05, ARCH_H)] + list(reversed(_jag(-14, -1.05, 0.8, 5.6, 12, 1.0)))
right = [(1.05, 0.0), (14, 0.0)] + list(reversed(_jag(1.05, 14, 5.8, 1.0, 12, 2.0)))[:-1] + [(1.05, 5.8), (1.05, ARCH_H)]
top = [(-1.05, ARCH_H)] + [(ARCH_W * math.cos(math.pi * i / NT), ARCH_H * math.sin(math.pi * i / NT)) for i in range(NT + 1)][::-1][1:-1] + \
      [(1.05, ARCH_H), (1.05, 5.8)] + [(-1.05 + 2.1 * (1 - i / 4), 5.7 + 0.25 * math.sin(i * 2.0)) for i in range(5)]
for nm_, pts in (("HillL", left), ("HillR", right)):
    wall_poly(nm_, pts, 0, HILL_M, loc=(0, MOUTH_Y + 0.6, 0))
wall_poly("HillTop", [(-1.05, ARCH_H), (1.05, ARCH_H), (1.05, 5.8), (-1.05, 5.7)], 0, HILL_M, loc=(0, MOUTH_Y + 0.6, 0))
for i in range(14):                                    # scrub and rocks on the hillside
    x, y = random.choice((-1, 1)) * random.uniform(1.8, 10), random.uniform(MOUTH_Y + 1.5, 16)
    r = random.uniform(0.2, 0.7)
    wall_poly(f"Shrub{i}", ell(0, 0, r, r * 0.65, 0, math.pi, n=10), 0, flat(random.choice(("#3E4A34", "#4A5238", "#58544A"))), loc=(x, y, 0))
# rain: two layers of streaks that fall and loop (one parent each, keyed as a saw so it never stops)
RAIN_M, _ = soft_glow("#C8D4E2", 0.9, "Rain", power=1.2, alpha=0.45)
RAIN = []
for layer in range(2):
    par = kit.empty((0, 0, 0), f"RainLayer{layer}")
    for i in range(70):
        x, y, z = random.uniform(-6, 6), random.uniform(MOUTH_Y + 0.8, MOUTH_Y + 14), random.uniform(0, 6)
        st_ = card(f"Rain{layer}_{i}", 0.012, random.uniform(0.25, 0.45), (x, y, z), RAIN_M)
        st_.rotation_euler = (0, math.radians(8), 0)
        st_.parent = par
    RAIN.append(par)

# ================================================================ the three men in the cave
M1 = Person("Man1", (0.05, -0.2, 0), MAN1, yaw=90, turban=True, beard="#8C8680")
M2 = Person("Man2", (-0.72, -0.9, 0), MAN2, yaw=70, turban=True, beard="#3A2414")
M3 = Person("Man3", (0.74, -1.0, 0), MAN3, yaw=110, turban=True, beard="#1E1410", short_beard=True)
CAVE_MEN = (M1, M2, M3)
close_set("cave")


# ================================================================ flashback helpers
WORKER = dict(robe="#8C7A5E", robe_d="#6E5F48", wrap="#D8CBB0", wrap_d="#BFB194", skin="#7A4E32", skin_d="#553522", sandal="#3A2A20", belt="#4A3A2A")
KID = dict(robe="#C9A46A", robe_d="#A88650", wrap="#E8DCC4", wrap_d="#CFC1A6", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#6A4A2A")
KID2 = dict(robe="#8E5A7A", robe_d="#704560", wrap="#E8DCC4", wrap_d="#CFC1A6", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#4A2A3A")


def cow(name, loc, col, spot, flip=1):
    """a cow in side profile, a flat cut-out facing local +X (flip -1 faces -X); returns its root"""
    root = kit.empty(loc, name)
    root.scale = (flip * 0.95, 1, 0.95)
    m, d, s = flat(col), flat(_hexf(col, 0.72)), flat(spot)
    shapes = [
        (curve([(-0.55, 0.55), (-0.6, 0.8), (-0.5, 1.0), (0.0, 1.04), (0.45, 1.0), (0.58, 0.9), (0.6, 0.62), (0.45, 0.5), (-0.4, 0.5)], 5), m),
        (ell(-0.15, 0.82, 0.16, 0.12), s), (ell(0.25, 0.7, 0.12, 0.1), s),
        (curve([(0.5, 0.95), (0.62, 1.04), (0.82, 1.0), (0.92, 0.82), (0.86, 0.72), (0.7, 0.74), (0.58, 0.84)], 4), m),     # head
        (ell(0.88, 0.76, 0.06, 0.05), flat("#C89A8A")),                                                                      # muzzle
        (curve([(0.66, 1.02), (0.62, 1.1), (0.6, 1.16), (0.66, 1.1)], 2), flat("#E8E0D0")),                                  # horn
        (curve([(0.6, 1.0), (0.5, 1.04), (0.46, 0.98), (0.56, 0.95)], 2), d),                                                # ear
        (curve([(-0.58, 0.9), (-0.7, 0.7), (-0.72, 0.5), (-0.67, 0.5), (-0.64, 0.72)], 3), d),                               # tail
    ]
    for k_, x_ in enumerate((-0.45, -0.32, 0.3, 0.42)):
        shapes.append(([(x_ - 0.04, 0.0), (x_ + 0.04, 0.0), (x_ + 0.045, 0.55), (x_ - 0.045, 0.55)], d if k_ % 2 else m))
    layered(name + "Body", shapes, root, 0.0)
    return root


def sleeper(name, loc, blanket, cover, skin, head_left=True):
    """an old person asleep under a blanket, seen from the side: a long mound, the head on a pillow (face turned away)"""
    root = kit.empty(loc, name)
    sx = -1 if head_left else 1
    shapes = [(curve([(-0.95, 0.0), (0.95, 0.0), (0.95, 0.06), (-0.95, 0.06)], 2), flat("#5A3E2A")),                    # mat
              (ell(sx * 0.78, 0.13, 0.18, 0.07), flat("#D8CDB8")),                                                       # pillow
              (ell(sx * 0.74, 0.25, 0.11, 0.11), flat(skin)),
              (ell(sx * 0.72, 0.29, 0.125, 0.1, 0, math.pi), flat(cover)),
              (ell(0.0, 0.06, 0.78, 0.26, 0, math.pi), flat(blanket)),
              (curve([(-0.5, 0.2), (0.0, 0.3), (0.5, 0.18), (0.5, 0.15), (0.0, 0.26), (-0.5, 0.17)], 3), flat(_hexf(blanket, 0.8)))]
    layered(name + "Body", shapes, root, 0.0)
    return root


# ================================================================ SET 2: Man 1's field, a warm memory (origin 300, 0, 0). Camera looks +Y.
X2 = 300
ground_poly("FieldGround", [(X2 - 80, -30), (X2 + 80, -30), (X2 + 80, 120), (X2 - 80, 120)], 0,
            tex_mat("#B08A58", var=0.08, scale=0.4, grime=0.0, img="mud_cracked_dry_03", tile=3.0))
ground_poly("Paddy", [(X2 - 4.5, 2.0), (X2 + 4.5, 2.0), (X2 + 4.5, 12.0), (X2 - 4.5, 12.0)], 0.004, flat("#7A6A48"))
RICE_G, RICE_Y = flat("#6E9A3E"), flat("#D8B048")
RICE_ROWS = []
for r_ in range(9):
    y_ = 2.5 + r_ * 1.05
    for layer, mat_ in (("G", RICE_G), ("Y", RICE_Y)):
        row = kit.empty((X2, y_, 0.0), f"Rice{layer}{r_}")
        for i in range(18):
            x_ = -4.2 + i * 0.5 + random.uniform(-0.08, 0.08)
            h_ = random.uniform(0.32, 0.45) * (1.12 if layer == "Y" else 1.0)
            piece(f"Tuft{layer}{r_}_{i}", [(x_ - 0.11, 0), (x_ - 0.02, h_ * 0.8), (x_, 0.02), (x_ + 0.03, h_), (x_ + 0.04, 0.02), (x_ + 0.13, h_ * 0.75),
                                           (x_ + 0.1, 0.0)], -0.01 * (layer == "Y"), mat_, row)
        row.scale = (1, 1, 0.05)
        RICE_ROWS.append((layer, row))
for k, (dist, col, amp, h0) in enumerate(((40, "#C9A878", 3.0, 1.0), (65, "#D9BE92", 5.0, 2.5))):
    xs = [X2 - 90 + i * 4 for i in range(46)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.12 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"FieldHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
card("FieldSky", 300, 140, (X2, 90, -8), vgrad_mat("FieldSky", "#FFF0D2", "#F4C890", 0.55), base=True)
card("FieldSun", 30, 30, (X2 + 8, 85, 16), soft_glow("#FFF6E2", 2.0, "FieldSun", power=1.0)[0])
house("FieldHut", X2 + 5.5, 14.0, 3.0, 2.2, 2.4, "#D9B98A", windows=1)
for i, (x, y, h, ln) in enumerate(((-6.5, 16, 5.5, 1), (8.5, 22, 6.2, -1))):
    palm(f"FieldPalm{i}", (X2 + x, y, 0), h, ln * 0.5)
SACK = kit.empty((X2 + 0.55, -0.35, 0), "RiceSack")
layered("Sack", [(curve([(-0.13, 0.0), (0.13, 0.0), (0.15, 0.16), (0.1, 0.26), (0.05, 0.3), (-0.05, 0.3), (-0.1, 0.26), (-0.15, 0.16)], 4), flat("#C8A878")),
                 (curve([(-0.06, 0.28), (0.06, 0.28), (0.04, 0.34), (-0.04, 0.34)], 2), flat("#8A6A44"))], SACK, 0.0)
face_cam(SACK)
COWS = [cow("Cow0", (X2 - 1.8, 5.5, 0), "#8A5A3A", "#EDE4D4", -1), cow("Cow1", (X2 - 0.4, 6.6, 0), "#EDE4D4", "#4A3A2E", -1),
        cow("Cow2", (X2 + 1.2, 5.9, 0), "#6A4A34", "#E0D6C4", -1), cow("Cow3", (X2 + 2.6, 7.0, 0), "#A8744A", "#F0E8DA", -1),
        cow("Cow4", (X2 + 0.3, 8.4, 0), "#5A4030", "#E8DECC", -1)]
M1F = Person("Man1F", (X2 + 0.15, 0.0, 0), MAN1, yaw=150, turban=True, beard="#8C8680")
close_set("field")

# ================================================================ SET 3: Man 2's home at night (origin 600, 0, 0). Back wall at y 2.
X3 = 600
for i in range(16):
    x = X3 - 4 + i * 0.5
    wall_poly(f"HPlank{i}", [(0.012, 0), (0.488, 0), (0.488, 3.2), (0.012, 3.2)], 0,
              tex_mat("#4E3A28" if i % 2 else "#463422", var=0.08, scale=3.0, grime=0.3, img="old_planks_02", tile=1.6), loc=(x, 2.0, 0))
wall_poly("HBacking", [(-4.5, 0), (4.5, 0), (4.5, 3.2), (-4.5, 3.2)], 0, flat("#140C06"), loc=(X3, 2.04, 0))
for sx in (-4.0, 4.0):
    wall_poly(f"HSide{sx}", [(-5, 0), (2, 0), (2, 3.2), (-5, 3.2)], 0, tex_mat("#3E2E20", var=0.08, scale=3.0, grime=0.3, img="old_planks_02", tile=1.6),
              loc=(X3 + sx, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("HCeiling", [(X3 - 6, -5), (X3 + 6, -5), (X3 + 6, 2.05), (X3 - 6, 2.05)], 3.1, flat("#22180F"))
ground_poly("HFloor", [(X3 - 6, -4), (X3 + 6, -4), (X3 + 6, 2), (X3 - 6, 2)], 0, tex_mat("#4A3A2A", var=0.08, scale=2.0, grime=0.0, img="weathered_brown_planks", tile=1.4))
HWIN_M, HWIN_E = soft_glow("#5A70A8", 1.2, "HomeWinPane", power=0.2)
wall_poly("HWin", [(-0.4, 0), (0.4, 0), (0.4, 0.75), (-0.4, 0.75)], -0.01, HWIN_M, loc=(X3 + 1.8, 2.0, 1.7))
for bx in (-0.13, 0.13):
    wall_poly(f"HWinBar{bx}", [(-0.025, 0), (0.025, 0), (0.025, 0.75), (-0.025, 0.75)], -0.02, flat("#2A1E14"), loc=(X3 + 1.8 + bx, 2.0, 1.7))
DAWN_M, DAWN_E = soft_glow("#FFC890", 0.0, "Dawn", power=1.4, alpha=0.6)
DAWN = card("DawnGlow", 3.0, 3.0, (X3 + 1.8, 1.95, 2.05), DAWN_M)
DSHAFT_M, DSHAFT_E = soft_glow("#FFC890", 0.0, "DawnShaft", power=1.4, alpha=0.22)
DSHAFT = card("DawnShaft", 0.8, 3.4, (X3 + 1.45, 1.7, 1.3), DSHAFT_M)
DSHAFT.rotation_euler = (0, math.radians(-30), 0)
wall_poly("Lamp", [(-0.1, 0.0), (0.1, 0.0), (0.06, 0.08), (-0.06, 0.08)], -0.05, flat("#8A5A30"), loc=(X3 - 1.6, 1.6, 0.02))
LAMP_FL = card("LampFlame", 0.06, 0.12, (X3 - 1.6, 1.52, 0.17), soft_glow("#FFD27A", 3.0, "LampFlame", power=0.9)[0])
LAMP_GM, LAMP_GE = soft_glow("#FFB25A", 0.9, "LampGlow", power=1.5, alpha=0.7)
card("LampGlow", 2.6, 2.6, (X3 - 1.6, 1.5, 0.5), LAMP_GM)
PARENTS = [sleeper("Father", (X3 - 0.55, 1.45, 0.0), "#6A5A7A", "#EDE8DE", "#9A6A48"), sleeper("Mother", (X3 + 1.25, 1.5, 0.0), "#7A4A4A", "#3A3048", "#9A6A48", False)]
# the cup of milk he holds (shown in front of his hands)
CUP = kit.empty((0, 0, 0), "Cup")
layered("CupBody", [(curve([(-0.055, 0.0), (0.055, 0.0), (0.07, 0.09), (-0.07, 0.09)], 2), flat("#C8A070")),
                    (ell(0.0, 0.09, 0.07, 0.016), flat("#F6F2EA"))], CUP, 0.0)
M2H = Person("Man2H", (X3 + 0.3, -0.6, 0), MAN2, yaw=-90, turban=True, beard="#3A2414")
KIDS = [Person("Kid0", (X3 - 0.08, -0.95, 0), KID, yaw=-70, turban=False, scale=0.58),
        Person("Kid1", (X3 + 0.68, -1.0, 0), KID2, yaw=-110, turban=False, scale=0.52)]
close_set("home")

# ================================================================ SET 4: the lamp-lit room, the gold, the door (origin 900, 0, 0). Door in the right wall.
X4 = 900
wall_poly("RBack", [(-5, 0), (5, 0), (5, 3.2), (-5, 3.2)], 0, tex_mat("#5A4030", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8), loc=(X4, 2.0, 0))
wall_poly("RDoorWallA", [(-5, 0), (0.6, 0), (0.6, 3.2), (-5, 3.2)], 0, tex_mat("#503828", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
          loc=(X4 + 2.2, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("RDoorWallB", [(1.7, 0), (3, 0), (3, 3.2), (1.7, 3.2)], 0, tex_mat("#503828", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
          loc=(X4 + 2.2, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("RDoorTop", [(0.6, 2.3), (1.7, 2.3), (1.7, 3.2), (0.6, 3.2)], 0, tex_mat("#503828", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
          loc=(X4 + 2.2, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("RLeftWall", [(-5, 0), (3, 0), (3, 3.2), (-5, 3.2)], 0, flat("#2E2018"), loc=(X4 - 2.6, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("RCeiling", [(X4 - 6, -5), (X4 + 6, -5), (X4 + 6, 2.05), (X4 - 6, 2.05)], 3.1, flat("#24180F"))
ground_poly("RFloor", [(X4 - 6, -4), (X4 + 6, -4), (X4 + 6, 2), (X4 - 6, 2)], 0, tex_mat("#5A4230", var=0.08, scale=3.0, grime=0.0, img="floor_bricks_02", tile=1.4))
ground_poly("RNight", [(X4 + 2.3, -2), (X4 + 30, -2), (X4 + 30, 6), (X4 + 2.3, 6)], -0.01, flat("#1A2236"))
card("RNightSky", 30, 12, (X4 + 14, 0.5, -1), flat("#2A3656"), yaw=90, base=True)
card("RMoon", 3, 3, (X4 + 13.5, 1.6, 4.0), soft_glow("#DDE6FF", 1.4, "RMoon", power=1.0)[0], yaw=90)
ground_poly("Cloth", [(X4 + 0.15, 0.9), (X4 + 1.25, 0.9), (X4 + 1.3, 1.7), (X4 + 0.1, 1.7)], 0.006, flat("#7A2A2A"))
COIN_M = flat("#E8B840", "GoldFace", 1.1)
COIN_IN = flat("#C8962E")
COIN_D = flat("#B8862A")
COINS = []
for i in range(26):                                       # the hundred dinars: a heap and loose coins on the cloth
    a_, r_ = random.uniform(0, 6.283), random.uniform(0, 0.28) * (1.0 if i < 18 else 1.6)
    cx_, cy_ = X4 + 0.7 + r_ * math.cos(a_), 1.3 + r_ * 0.6 * math.sin(a_)
    c_ = kit.empty((cx_, cy_, 0.01 + (0.03 if i < 10 else 0.0) + 0.012 * (i % 3)), f"Coin{i}")
    ground_poly(f"CoinFace{i}", ell(0, 0, 0.045, 0.045, n=12), 0.002, COIN_M).parent = c_
    ground_poly(f"CoinRing{i}", ell(0, 0, 0.031, 0.031, n=12), 0.0025, COIN_IN).parent = c_
    ground_poly(f"CoinMid{i}", ell(0, 0, 0.026, 0.026, n=12), 0.003, COIN_M).parent = c_
    ground_poly(f"CoinEdge{i}", ell(0.003, -0.004, 0.045, 0.045, n=12), 0.0, COIN_D).parent = c_
    c_.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 0)
    COINS.append(c_)
COIN_GLOW = card("CoinGlow", 1.2, 1.2, (X4 + 0.7, 1.25, 0.2), soft_glow("#FFD070", 0.35, "CoinGlow", power=1.8, alpha=0.35)[0])
wall_poly("RLamp", [(-0.1, 0.0), (0.1, 0.0), (0.06, 0.08), (-0.06, 0.08)], -0.05, flat("#8A5A30"), loc=(X4 - 1.5, 1.7, 0.02))
RLAMP_FL = card("RLampFlame", 0.06, 0.12, (X4 - 1.5, 1.62, 0.17), soft_glow("#FFD27A", 3.0, "RLampFlame", power=0.9)[0])
RLAMP_GM, RLAMP_GE = soft_glow("#FFB25A", 0.9, "RLampGlow", power=1.5, alpha=0.7)
card("RLampGlow", 2.6, 2.6, (X4 - 1.5, 1.6, 0.5), RLAMP_GM)
M3R = Person("Man3R", (X4 + 0.6, 0.2, 0), MAN3, yaw=-120, turban=True, beard="#1E1410", short_beard=True)
close_set("room3")


# ================================================================ timeline: shots (absolute seconds of narration.wav), camera per shot
# (t0, set, cam_from, cam_to, aim_from, aim_to, lens)   positions relative to the set origin
MY = MOUTH_Y
SHOTS = [
    (0.00, "cave", (-0.9, 1.7, 0.95), (-0.8, 2.0, 0.95), (0.4, MY, 1.3), (0.4, MY, 1.3), 30),             # the boulder slams across
    (1.40, "cave", (1.0, -3.6, 1.4), (0.9, -3.2, 1.38), (-0.3, MY, 1.15), (-0.3, MY, 1.15), 35),           # dust, the last crack
    (2.60, "cave", (0.1, 3.1, 1.5), (0.1, 2.7, 1.5), (0.0, -0.75, 1.35), (0.0, -0.75, 1.35), 35),          # three faces
    (4.10, "cave", (3.6, 15.5, 1.9), (3.1, 14.0, 1.8), (0.0, MY, 2.3), (0.0, MY, 2.2), 30),                # outside: sealed, rain
    (5.90, "cave", (0.35, 1.0, 1.58), (0.3, 0.78, 1.58), (0.05, -0.2, 1.52), (0.05, -0.2, 1.52), 35),      # Man 1: by Allah
    (9.40, "cave", (1.6, 1.2, 1.45), (1.4, 0.95, 1.45), (-0.3, -0.6, 1.38), (-0.3, -0.6, 1.38), 35),       # the others listen
    (13.00, "cave", (0.2, 2.6, 1.9), (0.15, 2.2, 1.8), (0.0, -0.8, 1.1), (0.0, -0.8, 1.15), 35),           # one by one, hands raised
    # --- Man 1's memory: the worker, the rice, the cows
    (16.20, "field", (0.9, -3.6, 1.6), (0.8, -3.1, 1.6), (-0.6, 4.0, 1.0), (-0.8, 5.0, 1.0), 35),          # the worker leaves without his wage
    (20.90, "field", (1.5, 0.6, 0.5), (0.6, 0.9, 0.55), (-0.5, 5.0, 0.3), (-0.5, 5.0, 0.35), 30),          # he planted it, it grew
    (23.00, "field", (-3.5, -2.5, 2.6), (-3.0, -2.0, 2.4), (0.3, 6.5, 0.5), (0.3, 6.5, 0.5), 35),          # until he bought cows
    (24.20, "field", (-0.3, -3.4, 1.5), (-0.3, -3.1, 1.5), (-0.4, 0.3, 1.3), (-0.4, 0.3, 1.3), 35),        # the worker comes back
    (27.60, "field", (-2.0, -0.4, 1.45), (-1.8, -0.35, 1.45), (-0.3, 0.4, 1.3), (-0.3, 0.4, 1.3), 35),     # go and take all those cows
    (29.30, "field", (3.5, -3.0, 2.2), (3.0, -2.5, 2.0), (-1.0, 7.0, 0.6), (-1.5, 7.5, 0.6), 35),          # they came from your rice
    (31.40, "cave", (0.35, 1.0, 1.55), (0.3, 0.75, 1.55), (0.05, -0.2, 1.45), (0.05, -0.2, 1.45), 35),     # Man 1: relieve us of this rock
    (35.95, "cave", (-0.9, 1.7, 0.95), (-0.85, 1.85, 0.95), (0.4, MY, 1.3), (0.4, MY, 1.3), 30),           # the rock grinds: 33%
    # --- Man 2's memory: the old parents, the milk, the night
    (36.90, "home", (-0.2, -4.2, 1.5), (-0.1, -3.6, 1.45), (0.3, 1.2, 0.8), (0.3, 1.2, 0.8), 35),
    (39.20, "home", (0.5, -2.3, 1.3), (0.45, -2.0, 1.3), (0.3, -0.6, 1.15), (0.3, -0.6, 1.15), 35),
    (41.70, "home", (-0.95, -0.2, 0.6), (-0.8, 0.0, 0.55), (-1.05, 1.45, 0.22), (-1.05, 1.45, 0.22), 35),           # they had fallen asleep
    (43.10, "home", (0.2, -2.6, 0.9), (0.25, -2.3, 0.95), (0.3, -0.7, 0.75), (0.3, -0.7, 0.75), 35),       # the children crying
    (46.00, "home", (-0.9, -2.9, 1.4), (-0.8, -2.6, 1.4), (0.4, 0.3, 1.1), (0.4, 0.3, 1.1), 35),           # he would not wake them
    (49.00, "home", (1.3, -2.6, 1.4), (1.2, -2.2, 1.5), (0.6, 0.3, 1.3), (0.6, 0.3, 1.4), 28),             # until dawn
    (51.00, "cave", (-0.55, 1.0, 1.55), (-0.6, 0.75, 1.55), (-0.72, -0.9, 1.45), (-0.72, -0.9, 1.45), 35), # Man 2: relieve us
    (55.15, "cave", (1.0, -3.6, 1.4), (0.95, -3.3, 1.4), (-0.3, MY, 1.15), (-0.3, MY, 1.2), 35),           # the rock shifts: 66%, the sky
    (55.60, "cave", (0.6, 0.9, 1.5), (0.68, 0.55, 1.5), (0.74, -1.0, 1.45), (0.74, -1.0, 1.45), 35),       # FREEZE: the third man
    # --- Man 3's memory: the gold and the door (the woman is never shown)
    (57.45, "room3", (-0.6, -2.6, 1.45), (-0.5, -2.3, 1.45), (0.5, 0.3, 1.3), (0.5, 0.3, 1.3), 35),
    (60.60, "room3", (0.1, -1.2, 1.5), (0.15, -1.0, 1.5), (0.6, 0.2, 1.45), (0.6, 0.2, 1.45), 35),
    (63.30, "room3", (0.0, 0.55, 1.0), (0.1, 0.7, 0.85), (0.7, 1.3, 0.0), (0.7, 1.3, 0.0), 35),      # a hundred dinars
    (65.60, "room3", (0.0, -1.0, 1.45), (0.25, -0.65, 1.48), (0.6, 0.2, 1.45), (0.6, 0.2, 1.45), 35),      # she said:
    (68.10, "room3", (-1.1, 0.6, 0.45), (-1.15, 0.8, 0.42), (-1.5, 1.62, 0.2), (-1.5, 1.62, 0.2), 40),    # "Fear Allah..." (text on screen)
    (71.70, "room3", (-0.8, 0.9, 0.45), (-0.7, 0.95, 0.45), (2.0, 1.0, 0.8), (2.2, 1.0, 0.85), 30),          # he leaves her, and the gold
    (75.80, "cave", (0.6, 1.0, 1.55), (0.65, 0.75, 1.55), (0.74, -1.0, 1.45), (0.74, -1.0, 1.45), 35),     # Man 3: relieve us
    (79.85, "cave", (-0.9, 1.7, 0.95), (-0.8, 1.5, 0.95), (0.4, MY, 1.3), (0.4, MY, 1.4), 30),             # the boulder rolls away
    (81.25, "cave", (1.0, -3.6, 1.4), (0.9, -3.0, 1.4), (-0.3, MY, 1.15), (-0.3, MY, 1.3), 35),            # Allah relieved them
    (82.60, "cave", (2.6, 12.0, 1.4), (2.2, 11.0, 1.4), (0.0, MY, 1.2), (0.0, MY + 1.5, 1.3), 30),         # they walked out
    (84.00, "cave", (0.3, MY + 5.5, 1.5), (0.25, MY + 5.0, 1.5), (0.0, MY + 2.4, 1.3), (0.0, MY + 2.4, 1.3), 35),   # they begged
    (85.90, "cave", (0.2, -2.8, 1.3), (-0.7, 1.5, 1.0), (0.0, MY + 3.0, 1.3), (0.4, MY, 1.3), 30),         # what is your hidden deed? (loops)
]
END_T = 91.78
ORBIT = {0.00: 8, 2.60: -10, 4.10: 18, 13.00: 12, 16.20: 10, 23.00: 16, 29.30: -14, 36.90: 8, 46.00: -10, 57.45: 10, 82.60: -12, 84.00: 16}
FX = {1.40: dict(roll=(-4, 0)),
      2.60: dict(ease="in_out"),
      5.90: dict(zoom=(38, 44)),
      20.90: dict(ease="in_out"),
      31.40: dict(zoom=(38, 46), ease="in_out"),
      35.95: dict(roll=(3, -2)),
      51.00: dict(zoom=(38, 46), ease="in_out"),
      55.15: dict(roll=(-3, 2)),
      55.60: dict(zoom=(40, 50)),
      65.60: dict(zoom=(35, 48), ease="in_out"),
      75.80: dict(zoom=(38, 48), ease="in_out"),
      79.85: dict(roll=(-3, 0)),
      85.90: dict(ease="in_out")}
EASE = {"in_out": smooth, "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u), "in": lambda u: u ** 3}
HANDHELD = {0.00: 0.016, 1.40: 0.014, 35.95: 0.03, 55.15: 0.03, 79.85: 0.03}
SMOOTH = {20.90, 23.00, 49.00, 55.60, 85.90}
FREEZE = {55.60}
ORIG = {"cave": (0, 0, 0), "field": (X2, 0, 0), "home": (X3, 0, 0), "room3": (X4, 0, 0)}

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
BY = MY + 0.55
# the boulder: rolls in from the right and slams shut at the start; shifts at each prayer (33%, 66%); rolls away at the end
kit.key(BOULDER, "location", [(L(q(0.0)), (2.9, BY, 1.3)), (L(q(0.36)), (-0.06, BY, 1.3)), (L(q(0.48)), (0.0, BY, 1.3)),
                              (L(q(36.0)), (0.0, BY, 1.3)), (L(q(36.6)), (0.32, BY, 1.3)),
                              (L(q(55.2)), (0.32, BY, 1.3)), (L(q(55.7)), (0.78, BY, 1.3)),
                              (L(q(79.95)), (0.78, BY, 1.3)), (L(q(81.0)), (3.6, BY, 1.3))], ease="in_out")
kit.key(BOULDER, "rotation_euler", [(L(q(0.0)), (0, 2.2, 0)), (L(q(0.36)), (0, -0.05, 0)), (L(q(0.48)), (0, 0, 0)),
                                    (L(q(36.0)), (0, 0, 0)), (L(q(36.6)), (0, -0.25, 0)),
                                    (L(q(55.2)), (0, -0.25, 0)), (L(q(55.7)), (0, -0.6, 0)),
                                    (L(q(79.95)), (0, -0.6, 0)), (L(q(81.0)), (0, -2.9, 0))], ease="in_out")
for i_, d_ in enumerate(DUST):
    s0 = random.uniform(0.2, 0.4)
    kit.key(d_, "scale", [(L(q(0.36)), (s0, s0, s0)), (L(q(3.2)), (2.6, 2.6, 2.6))], ease="out")
    window(d_, [(0.36, 4.1)])


def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


ekeys(DUST_E, [(0.34, 0.0), (0.4, 0.9), (1.5, 0.6), (3.6, 0.0)])
ekeys(CRACK_E, [(0.0, 0.0), (0.36, 0.0), (0.5, 1.6), (36.0, 1.6), (36.6, 2.0), (55.2, 2.0), (55.7, 2.4), (79.95, 2.4), (80.6, 0.0)])
ekeys(SHAFT_E, [(0.0, 1.4), (0.3, 1.2), (0.38, 0.0), (55.2, 0.0), (55.7, 0.45), (79.95, 0.45), (80.8, 1.5)])
kit.key(CRACK, "scale", [(L(q(36.0)), (1, 1, 1)), (L(q(36.6)), (2.2, 1, 1)), (L(q(55.2)), (2.2, 1, 1)), (L(q(55.7)), (4.5, 1, 1))], ease="in_out")
# rain: each layer falls 5 m in 0.55 s and loops; it stops when the rock is gone
for k_, par in enumerate(RAIN):
    for fr in run(0, END_T + 1):
        par.location = (0, 0, -(((T(fr) + k_ * 0.27) / 0.55) % 1.0) * 5.0)
        par.keyframe_insert("location", frame=L(fr))
    for fc in kit._fcurves(par):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    window(par, [(0, 80.8)])
WIN[SUNBREAK] = [(80.0, 200.0)]                   # the sun breaks through only when the rock is gone
# the men: breathing; at the slam they turn to the sound
for m_ in CAVE_MEN:
    m_.breathe(0, END_T + 0.5)
    m_.arm(0, [(0, 4)]); m_.arm(1, [(0, 4)]); m_.elbow(0, [(0, -5)]); m_.elbow(1, [(0, -5)])
M1.head_keys([(0, 0, 0, 0), (0.45, 0, 0.01, 3), (2.6, 0, 0.0, 0)])
M2.head_keys([(0, 0, 0, 0), (0.5, 0.01, 0.0, -4), (2.6, 0.0, -0.01, -2)])
M3.head_keys([(0, 0, 0, 0), (0.55, -0.01, 0.0, 4), (2.6, 0.0, -0.012, 3)])
# Man 1 speaks: an open hand on "the truth"
M1.talk(6.15, 12.82, gain=1.2)
M1.elbow(1, [(6.15, -5), (7.3, -5), (7.7, 48), (9.3, 44), (9.8, -5)])
M1.arm(1, [(6.15, 4), (7.3, 4), (7.7, 12), (9.3, 10), (9.8, 4)])
M1.head_keys([(6.2, 0, 0, 0), (7.6, 0, 0.012, 2), (9.4, 0, 0, -2), (12.8, 0, -0.005, 0)])
# one by one, they raise their hands to Allah (palms up, in front of the chest), and keep them up until the rock is gone
for m_, t_ in ((M1, 13.45), (M2, 14.05), (M3, 14.65)):
    for i_ in (0, 1):
        m_.arm(i_, [(t_, 4), (t_ + 0.45, 26), (81.6, 26), (82.1, 4)])
        m_.elbow(i_, [(t_, -5), (t_ + 0.45, -142), (81.6, -142), (82.1, -5)])
# each man pleads in his own voice; the others' heads bowed
M1.talk(31.48, 35.96, gain=1.2)
M2.talk(51.12, 55.16, gain=1.2)
M3.talk(75.87, 79.86, gain=1.2)
M1.head_keys([(13.45, 0, 0, 0), (13.95, 0, 0.015, 0), (31.4, 0, 0.015, 0), (33.0, 0, 0.012, 3), (35.9, 0, 0.015, -2), (36.2, 0, 0.0, 0),
              (55.2, 0, 0.0, 0), (55.5, 0.0, 0.0, -4), (81.3, 0, 0.0, 0), (81.6, 0, 0.012, 0)])
M2.head_keys([(14.05, 0, -0.01, -2), (14.55, 0, 0.012, 0), (51.0, 0, 0.012, 0), (53.0, 0, 0.01, -3), (55.1, 0, 0.012, 0), (55.4, 0.0, 0.0, 3),
              (81.3, 0, 0.0, 0), (81.6, 0, 0.012, 0)])
M3.head_keys([(14.65, 0, -0.012, 3), (15.15, 0, 0.012, 0), (55.5, 0, 0.0, 0), (56.2, 0, -0.012, 3), (75.8, 0, -0.01, 2), (77.5, 0, 0.0, -2),
              (79.8, 0, -0.01, 0), (81.3, 0, 0.0, 0), (81.6, 0, 0.012, 0)])
# they walk out into the light, single file, and stop; on "they begged" the hands go up again
for m_, p0, p1, t0_, t1_ in ((M1, (0.05, -0.2, 0), (0.0, MY + 2.8, 0), 82.3, 84.9), (M2, (-0.72, -0.9, 0), (-0.6, MY + 2.2, 0), 82.5, 85.1),
                             (M3, (0.74, -1.0, 0), (0.62, MY + 2.0, 0), 82.7, 85.3)):
    m_.walk(t0_, t1_, p0, p1, period=0.6)
    m_.stand_feet(q(t1_ + 0.05))
    for i_ in (0, 1):
        m_.arm(i_, [(t1_ + 0.05, 4), (t1_ + 0.5, 26), (END_T, 26)])
        m_.elbow(i_, [(t1_ + 0.05, -5), (t1_ + 0.5, -142), (END_T, -142)])

# seen from behind, hands raised in front of the chest are hidden by the body: the back drawings keep their arms down
for m_ in CAVE_MEN:
    r_ = m_.v["back"]
    for pv in r_.arms + r_.elbows:
        pv.animation_data_clear()
    for i_ in (0, 1):
        r_.arm(i_, [(0, 4)]); r_.elbow(i_, [(0, -5)])

# --- Man 1's memory
WORK_A = Person("WorkerA", (X2 - 0.9, 0.6, 0), WORKER, yaw=95, turban=True, beard="#2B1A12", short_beard=True)
WORK_B = Person("WorkerB", (X2 - 3.8, 0.9, 0), WORKER, yaw=-15, turban=True, beard="#2B1A12", short_beard=True)
close_set("field_late")
SETS["field"] += SETS.pop("field_late")
WORK_A.window([(16.2, 20.9), (29.3, 31.4)])
WORK_B.window([(24.2, 29.3)])
for p_ in (M1F, WORK_A, WORK_B):
    p_.breathe(16.2, 31.5)
    p_.arm(0, [(16.2, 4)]); p_.arm(1, [(16.2, 4)]); p_.elbow(0, [(16.2, -5)]); p_.elbow(1, [(16.2, -5)])
WORK_A.walk(16.6, 20.6, (X2 - 0.9, 0.6, 0), (X2 - 1.6, 8.5, 0))
WORK_A.walk(29.4, 31.4, (X2 - 0.4, 4.8, 0), (X2 - 3.2, 9.0, 0))
WORK_B.walk(24.3, 25.6, (X2 - 3.8, 0.9, 0), (X2 - 0.85, 0.5, 0))
WORK_B.stand_feet(q(25.65))
WORK_B.elbow(1, [(25.9, -5), (26.3, 46), (27.3, 44), (27.6, -5)])
WORK_B.arm(1, [(25.9, 4), (26.3, 12), (27.3, 10), (27.6, 4)])
M1F.head_keys([(16.2, 0, 0, 0), (17.0, 0, 0.0, -3), (24.3, 0, 0, 0), (25.6, 0.0, 0.0, 3)])
M1F.arm(0, [(28.2, 4), (28.6, 62), (30.0, 60), (30.4, 4)])
M1F.elbow(0, [(28.2, -5), (28.6, 6), (30.0, 6), (30.4, -5)])
window(SACK, [(16.2, 21.1)])
for layer, row in RICE_ROWS:
    a_, b_ = (21.1, 22.5) if layer == "G" else (22.3, 23.0)
    kit.key(row, "scale", [(L(q(a_)), (1, 1, 0.05 if layer == "G" else 0.001)), (L(q(b_)), (1, 1, 1))], ease="out")
    if layer == "Y":
        window(row, [(22.3, 40.0)])
for i_, c_ in enumerate(COWS):
    fx_ = c_.scale.x
    t_ = 23.15 + i_ * 0.09
    kit.key(c_, "scale", [(L(q(t_)), (fx_ * 0.01, 1, 0.01)), (L(q(t_ + 0.25)), (fx_ * 1.06, 1, 1.0)), (L(q(t_ + 0.35)), (fx_, 1, 0.95))], ease="out")
    x0_, y0_, _ = c_.location
    keys = [(L(q(29.4)), (x0_, y0_, 0))]
    for fr in run(29.4, 31.4, 3):
        u = (T(fr) - 29.4) / 2.0
        keys.append((L(fr), (x0_ - 2.6 * u, y0_ + 1.6 * u, 0.02 * abs(math.sin(T(fr) * 9 + i_)))))
    kit.key(c_, "location", keys, ease="linear")
    window(c_, [(23.1, 31.4)])

# --- Man 2's memory: he holds the cup all night; the children cry at his feet, then sleep; dawn comes
CUP.parent = M2H.v["front"].root
CUP.location = (0.0, -0.06, 1.07)                 # in his hands: his fingers wrap the sides of the cup
CUP.scale = (1.25, 1.25, 1.25)
layered("CupHands", [(ell(-0.066, 0.035, 0.026, 0.042), flat(MAN2["skin"])), (ell(0.066, 0.035, 0.026, 0.042), flat(MAN2["skin"])),
                     (curve([(-0.078, 0.05), (-0.05, 0.052), (-0.05, 0.046), (-0.078, 0.044)], 2), flat(MAN2["skin_d"])),
                     (curve([(0.078, 0.05), (0.05, 0.052), (0.05, 0.046), (0.078, 0.044)], 2), flat(MAN2["skin_d"]))], CUP, -0.003)
close_set("home_late")
SETS["home"] += SETS.pop("home_late")
M2H.breathe(36.9, 51.0)
for i_ in (0, 1):
    M2H.arm(i_, [(36.9, 26)])
    M2H.elbow(i_, [(36.9, -142)])
M2H.head_keys([(36.9, 0, 0.0, 0), (41.7, 0, 0.0, 0), (42.6, 0.0, -0.012, -6), (46.0, 0.0, -0.012, -6), (47.5, 0, -0.006, 2), (50.9, 0, -0.01, 0)])
for k_ in KIDS:
    k_.window([(43.1, 46.0)])
    k_.breathe(43.1, 46.0)
    k_.arm(0, [(43.1, 4)]); k_.elbow(0, [(43.1, -5)])
    k_.arm(1, [(43.1, 20)]); k_.elbow(1, [(43.1, -150)])                          # a hand to the face
KIDS[0].head_keys([(43.1 + 0.32 * j, 0, (-0.012 if j % 2 else 0.0), (-4 if j % 2 else -2)) for j in range(9)])
KIDS[1].head_keys([(43.25 + 0.3 * j, 0, (-0.01 if j % 2 else 0.0), (3 if j % 2 else 5)) for j in range(9)])
for fr in run(36.9, 51.0, 2):                     # lamp flicker
    t = T(fr)
    fl = 1.0 + 0.1 * math.sin(t * 21) + 0.06 * math.sin(t * 33)
    LAMP_FL.scale = (fl, 1, 1 + 0.12 * math.sin(t * 17))
    LAMP_FL.keyframe_insert("scale", frame=L(fr))
ekeys(DAWN_E, [(49.2, 0.0), (50.8, 1.3)])
ekeys(DSHAFT_E, [(49.2, 0.0), (50.8, 0.8)])
ekeys(HWIN_E, [(49.2, 1.2), (50.8, 0.6)])

# --- Man 3's memory: he alone with the lamp; the gold comes; he leaves it and walks out of the door
M3W = Person("Man3W", (X4 + 0.7, 0.3, 0), MAN3, yaw=10, turban=True, beard="#1E1410", short_beard=True)
close_set("room3_late")
SETS["room3"] += SETS.pop("room3_late")
M3R.window([(57.4, 71.7)])
M3W.window([(71.7, 75.8)])
for p_ in (M3R, M3W):
    p_.breathe(57.4, 75.8)
    p_.arm(0, [(57.4, 4)]); p_.arm(1, [(57.4, 4)]); p_.elbow(0, [(57.4, -5)]); p_.elbow(1, [(57.4, -5)])
M3R.head_keys([(57.4, 0, -0.012, -5), (60.6, 0, -0.016, -7), (65.6, 0, -0.01, -3), (67.4, 0, 0.0, 0), (67.6, 0.0, 0.008, 4), (71.6, 0.0, 0.004, 2)])
M3W.walk(72.3, 74.6, (X4 + 0.7, 0.3, 0), (X4 + 2.9, 1.15, 0))
for c_ in COINS:
    window(c_, [(63.3, 200.0)])
for i_, c_ in enumerate(COINS):
    z1 = c_.location.z
    t_ = 63.4 + i_ * 0.035
    kit.key(c_, "location", [(L(q(t_)), (c_.location.x, c_.location.y, z1 + 0.6)), (L(q(t_ + 0.22)), (c_.location.x, c_.location.y, z1))], ease="in")
WIN[COIN_GLOW] = [(63.6, 200.0)]
for fr in run(57.4, 75.8, 2):
    t = T(fr)
    fl = 1.0 + 0.1 * math.sin(t * 19) + 0.06 * math.sin(t * 31)
    RLAMP_FL.scale = (fl, 1, 1 + 0.12 * math.sin(t * 15))
    RLAMP_FL.keyframe_insert("scale", frame=L(fr))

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

X_, Y_ = _xyz.outputs["X"], _xyz.outputs["Y"]
g1, g2, g3 = _m("GREATER_THAN", X_, 150.0), _m("GREATER_THAN", X_, 450.0), _m("GREATER_THAN", X_, 750.0)
in_cave_set, in_field = _m("SUBTRACT", 1.0, g1), _m("SUBTRACT", g1, g2)
in_home, in_room3 = _m("SUBTRACT", g2, g3), g3
outside = _m("MULTIPLY", _m("GREATER_THAN", Y_, MOUTH_Y + 0.35), in_cave_set)
inside = _m("MULTIPLY", _m("SUBTRACT", 1.0, outside), in_cave_set)
CAVE_AMB, OUT_AMB, HOME_AMB = _val("CaveAmb", 1.0), _val("OutAmb", 1.0), _val("HomeAmb", 1.0)
amb = _v("ADD", _v("ADD", _v("SCALE", _col("#6A6E7A"), None, _m("MULTIPLY", inside, CAVE_AMB.outputs[0])),
                   _v("SCALE", _col("#A4AEBC"), None, _m("MULTIPLY", outside, OUT_AMB.outputs[0]))),
         _v("ADD", _v("ADD", _v("SCALE", _col("#FFF2DC"), None, in_field), _v("SCALE", _col("#3E4266"), None, _m("MULTIPLY", in_home, HOME_AMB.outputs[0]))),
            _v("SCALE", _col("#5A4636"), None, in_room3)))
LIGHT_V = {"CaveAmb": CAVE_AMB, "OutAmb": OUT_AMB, "HomeAmb": HOME_AMB}

def light(name, pos, hx, radius, strength):
    d = _v("DISTANCE", _geo.outputs["Position"], pos)
    fall = _m("DIVIDE", 1.0, _m("ADD", 1.0, _m("POWER", _m("DIVIDE", d.node.outputs["Value"], radius), 2.0)))   # soft inverse-square pool
    LIGHT_V[name] = _val(name, strength)
    return _v("SCALE", _col(hx), None, _m("MULTIPLY", fall, LIGHT_V[name].outputs[0]))

acc = amb
for nm_, pos_, hx_, r_, st_ in (("Mouth", (0.0, MOUTH_Y - 0.3, 1.3), "#D8E2F0", 2.4, 0.0),
                                ("Crack", (-1.05, MOUTH_Y - 0.3, 1.2), "#DDE6F2", 1.1, 0.0),
                                ("Sun", (0.0, MOUTH_Y + 3.0, 4.0), "#FFE2B0", 5.0, 0.0),
                                ("HLamp", (X3 - 1.6, 1.5, 0.3), "#FFB060", 1.3, 1.6),
                                ("HNight", (X3 + 1.8, 1.9, 2.0), "#7088C8", 1.4, 0.5),
                                ("HDawn", (X3 + 1.8, 1.9, 2.0), "#FFC890", 2.0, 0.0),
                                ("RLamp", (X4 - 1.5, 1.6, 0.3), "#FFB060", 1.3, 1.7),
                                ("Gold", (X4 + 0.7, 1.3, 0.2), "#FFD070", 0.6, 0.0),
                                ("DoorNight", (X4 + 2.2, 1.15, 1.2), "#6A80C0", 1.2, 0.6)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the open mouth floods the cave with grey daylight until the boulder seals it; then only the crack, wider at each prayer;
# at the end the rock rolls away and the sun breaks through
lkey("Mouth", [(0.0, 0.8), (0.3, 0.6), (0.38, 0.0), (55.2, 0.0), (55.7, 0.35), (79.95, 0.35), (80.9, 1.8)])
lkey("Crack", [(0.0, 0.0), (0.38, 0.0), (0.5, 0.9), (36.0, 0.9), (36.6, 1.3), (55.2, 1.3), (55.7, 1.6), (79.95, 1.6), (80.9, 0.0)])
lkey("Sun", [(80.0, 0.0), (81.0, 0.55)])
lkey("CaveAmb", [(0.0, 1.0), (0.38, 0.78), (79.95, 0.78), (80.9, 1.05)])
lkey("OutAmb", [(0.0, 1.0), (80.0, 1.0), (81.0, 1.2)])
lkey("HLamp", [(49.2, 1.6), (50.8, 0.9)])
lkey("HNight", [(49.2, 0.5), (50.8, 0.0)])
lkey("HDawn", [(49.2, 0.0), (50.8, 1.1)])
lkey("HomeAmb", [(49.2, 1.0), (50.8, 1.35)])
lkey("Gold", [(63.4, 0.0), (64.4, 0.5)])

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
sb.finish(bloom=0.45, vignette=0.38, grain=0.02, haze=0.25, haze_color="#9AA6B4", haze_start=9.0, haze_depth=70.0, paint=5)
