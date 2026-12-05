"""Story 3, Burn My Body and Scatter Me: the whole vertical Short in one scene (2.5D flat cut-outs in soft flat-colour 3D sets).
Source: Sahih al-Bukhari and Sahih Muslim (al-Humaydi, al-Jam' bayn al-Sahihayn, no. 1775). The body is never shown; Allah is never shown or voiced.
Characters, camera, light field and visibility come from Story 1 (shots/s1-full/s1-full.py); sets, shots and acting are new.
Times are absolute seconds of the narration (shots/s3-burn/words.json). --arg start=F renders from absolute frame F (chunks).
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
ENV = json.load(open(a.get("env", "shots/s3-burn/env.json")))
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


TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s3-burn/env.json"))), "..", "s1-full", "textures")   # shared with Story 1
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
# ================================================================ Story 3 cast: the rich old father and his three sons
FATHER = dict(robe="#5A1E2E", robe_d="#44162A", wrap="#F2EADA", wrap_d="#D8CDB8", skin="#8E5E40", skin_d="#62402C", sandal="#3A2A20", belt="#C8A040")
SON1 = dict(robe="#2E4A6E", robe_d="#233A58", wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#1C2A40")
SON2 = dict(robe="#7A6430", robe_d="#5E4C24", wrap="#F0E6D2", wrap_d="#D8CBB2", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#4A3A1A")
SON3 = dict(robe="#3E6A54", robe_d="#2E5240", wrap="#E6E0D2", wrap_d="#CCC4B2", skin="#86583A", skin_d="#5A3A26", sandal="#2E2420", belt="#1E3A2C")
OLD_BEARD = "#E6E2DA"


def bedridden(name, loc, pal):
    """the old father lying propped on pillows, seen from the side (head left, face up toward his feet), a flat cut-out facing -Y.
    Returns (root, head pivot, mouth pivot)."""
    root = kit.empty(loc, name)
    sk, skd = flat(pal["skin"]), flat(pal["skin_d"])
    layered(name + "Bed", [
        (curve([(-1.12, 0.0), (-0.48, 0.0), (-0.5, 0.15), (-0.6, 0.31), (-0.84, 0.42), (-1.06, 0.36), (-1.14, 0.16)], 4), flat("#9A6A3A")),
        (ell(-0.82, 0.1, 0.3, 0.1), flat("#B8864A")),
        (curve([(-0.62, 0.0), (1.12, 0.0), (1.13, 0.13), (0.98, 0.21), (0.62, 0.22), (0.2, 0.3), (-0.2, 0.37), (-0.5, 0.35), (-0.63, 0.26)], 4),
         tex_mat(pal["robe"], var=0.06, scale=6.0, grime=0.0)),
        (curve([(-0.5, 0.315), (0.2, 0.275), (0.6, 0.195), (0.97, 0.175), (0.97, 0.15), (0.6, 0.17), (0.2, 0.25), (-0.5, 0.29)], 3), flat("#C8A040")),
        (ell(-0.36, 0.36, 0.09, 0.045), flat(pal["robe_d"])),
        (ell(-0.29, 0.375, 0.05, 0.035), sk)], root, 0.0)
    # the head is the cast's own side-view head (as the sons and every man in Story 1 and 2), laid back on the pillows
    H = pivot(name + "Head", (-0.74, -0.012, 0.37), root)
    wd = pal["wrap_d"]
    piece(name + "Hair", ell(-0.045, -0.02, 0.1, 0.12), 0.004, flat("#8A8680"), H)
    piece(name + "Face", FACE_S, 0.0, sk, H)
    piece(name + "Ear", ell(-0.02, -0.015, 0.024, 0.036), -0.0015, skd, H)
    piece(name + "Nose", curve([(0.12, 0.012), (0.158, -0.03), (0.165, -0.048), (0.13, -0.052), (0.12, -0.03)], 3), -0.001, sk, H)
    piece(name + "Shade", ell(0.07, 0.03, 0.075, 0.04), -0.002, skd, H)
    piece(name + "Turban", TURBAN_S, -0.006, flat(pal["wrap"]), H)
    layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, flat(pal["wrap"]))], H, -0.0068, step=-0.0003)
    # he speaks with his jaw: the beard drops and the dark of the mouth shows behind it (no mouth drawn on the beard)
    piece(name + "MouthIn", ell(0.1, -0.075, 0.035, 0.022), -0.003, flat("#3A1612"), H)
    M = pivot(name + "Jaw", (0.0, 0.0, -0.02), H)
    piece(name + "Beard", [(x, z + 0.02) for x, z in BEARD_SIDE], -0.004, flat(OLD_BEARD), M)
    return root, H, M


# ================================================================ SET 1: the rich man's room at night (origin 0, 0, 0). Back wall at y 2.4; camera looks +Y.
PLASTER = tex_mat("#7A5A40", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8)
wall_poly("RmBack", [(-3.4, 0), (3.4, 0), (3.4, 3.2), (-3.4, 3.2)], 0, PLASTER, loc=(0, 2.4, 0))
for sx in (-3.2, 3.2):
    wall_poly(f"RmSide{sx}", [(-5, 0), (2.5, 0), (2.5, 3.2), (-5, 3.2)], 0, tex_mat("#6A4C36", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
              loc=(sx, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("RmCeiling", [(-4, -6), (4, -6), (4, 2.45), (-4, 2.45)], 3.1, flat("#24180F"))
ground_poly("RmFloor", [(-4, -6), (4, -6), (4, 2.4), (-4, 2.4)], 0, tex_mat("#5A4230", var=0.08, scale=3.0, grime=0.0, img="floor_bricks_02", tile=1.4))
ground_poly("Rug", [(-2.3, -1.6), (2.5, -1.6), (2.5, 2.0), (-2.3, 2.0)], 0.003, flat("#C8A050"))
ground_poly("RugIn", [(-2.2, -1.5), (2.4, -1.5), (2.4, 1.9), (-2.2, 1.9)], 0.004, tex_mat("#7A2A24", var=0.08, scale=5.0, grime=0.0))
ground_poly("RugMid", [(-1.7, -1.1), (1.9, -1.1), (1.9, 1.5), (-1.7, 1.5)], 0.005, flat("#5A1E1E"))
for i in range(5):
    ground_poly(f"RugDiamond{i}", [(-1.3 + 0.75 * i, -0.85), (-1.1 + 0.75 * i, -0.65), (-1.3 + 0.75 * i, -0.45), (-1.5 + 0.75 * i, -0.65)], 0.006, flat("#C8A050"))
# a hanging tapestry behind the sons, and the window with its curtains
wall_poly("Tapestry", [(-0.95, 1.05), (1.5, 1.05), (1.5, 2.75), (-0.95, 2.75)], -0.01, flat("#C8A050"), loc=(0, 2.4, 0))
wall_poly("TapestryIn", [(-0.88, 1.12), (1.43, 1.12), (1.43, 2.68), (-0.88, 2.68)], -0.015, tex_mat("#2E3E66", var=0.08, scale=5.0, grime=0.1), loc=(0, 2.4, 0))
for i in range(3):
    wall_poly(f"TapArch{i}", ell(-0.45 + 0.75 * i, 1.35, 0.26, 1.0, 0, math.pi, n=14), -0.02, flat("#8A3A30"), loc=(0, 2.4, 0))
RWIN_M, RWIN_E = soft_glow("#5A70A8", 1.1, "RmWinPane", power=0.2)
wall_poly("RmWin", [(-0.42, 0), (0.42, 0), (0.42, 0.95), (-0.42, 0.95)], -0.01, RWIN_M, loc=(2.35, 2.4, 1.25))
wall_poly("RmWinArch", ell(0, 0.95, 0.42, 0.3, 0, math.pi, n=12), -0.01, RWIN_M, loc=(2.35, 2.4, 1.25))
for bx in (-0.14, 0.14):
    wall_poly(f"RmWinBar{bx}", [(-0.02, 0), (0.02, 0), (0.02, 1.2), (-0.02, 1.2)], -0.02, flat("#2A1E14"), loc=(2.35 + bx, 2.4, 1.25))
card("RmMoon", 0.22, 0.22, (2.5, 2.37, 1.95), soft_glow("#E8EEFF", 2.0, "RmMoon", power=0.8)[0])
CURTAINS = []
for k_, cx in enumerate((1.82, 2.88)):
    par = kit.empty((cx, 2.3, 2.5), f"Curtain{k_}")
    c_ = card(f"CurtainCloth{k_}", 0.44, 1.65, (0, 0, -0.82), tex_mat("#B89A64", var=0.1, scale=4.0, grime=0.1))
    c_.parent = par
    CURTAINS.append(par)
# the bed: a low wooden platform with a mattress, the blanket over him
wall_poly("BedFront", [(-1.3, 0), (1.25, 0), (1.25, 0.38), (-1.3, 0.38)], 0, tex_mat("#4A3020", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.2), loc=(0, 0.45, 0))
wall_poly("BedTrim", [(-1.3, 0.3), (1.25, 0.3), (1.25, 0.34), (-1.3, 0.34)], -0.005, flat("#C8A040"), loc=(0, 0.45, 0))
wall_poly("MattEdge", [(-1.3, 0.38), (1.25, 0.38), (1.25, 0.46), (-1.3, 0.46)], -0.004, flat("#CFC2A8"), loc=(0, 0.45, 0))
ground_poly("Mattress", [(-1.3, 0.45), (1.25, 0.45), (1.25, 1.4), (-1.3, 1.4)], 0.44, flat("#D8CCB4"))
ground_poly("BlanketTop", [(-0.5, 0.6), (1.15, 0.6), (1.15, 1.3), (-0.5, 1.3)], 0.46, tex_mat(FATHER["robe"], var=0.06, scale=6.0, grime=0.0))
FATHER_BED, FHEAD, FMOUTH = bedridden("FatherBed", (0.0, 0.95, 0.44), FATHER)
# the oil lamp on a stand by his head
wall_poly("LampStand", [(-0.03, 0), (0.03, 0), (0.03, 0.68), (-0.03, 0.68)], 0, flat("#6A4A2A"), loc=(-1.62, 1.05, 0))
wall_poly("LampStandTop", [(-0.14, 0.66), (0.14, 0.66), (0.14, 0.7), (-0.14, 0.7)], -0.005, flat("#8A6A3A"), loc=(-1.62, 1.05, 0))
wall_poly("RmLamp", [(-0.12, 0.0), (0.12, 0.0), (0.07, 0.09), (-0.07, 0.09)], -0.01, flat("#C8963A"), loc=(-1.62, 1.05, 0.7))
LAMP_FL = card("RmLampFlame", 0.06, 0.13, (-1.66, 1.03, 0.86), soft_glow("#FFD27A", 3.0, "RmLampFlame", power=0.9)[0])
LAMP_GM, LAMP_GE = soft_glow("#FFB25A", 0.9, "RmLampGlow", power=1.5, alpha=0.7)
LAMP_GL = card("RmLampGlow", 2.4, 2.4, (-1.62, 1.0, 0.95), LAMP_GM)
# his wealth: an open chest of gold and brass jars along the wall
wall_poly("ChestFront", [(-0.4, 0), (0.4, 0), (0.4, 0.48), (-0.4, 0.48)], 0, tex_mat("#5A3A22", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.0),
          loc=(2.35, 1.35, 0))
wall_poly("ChestBand", [(-0.4, 0.38), (0.4, 0.38), (0.4, 0.42), (-0.4, 0.42)], -0.005, flat("#C8A040"), loc=(2.35, 1.35, 0))
ground_poly("ChestTop", [(1.95, 1.35), (2.75, 1.35), (2.75, 1.95), (1.95, 1.95)], 0.48, flat("#3A2416"))
ground_poly("ChestGold", ell(2.35, 1.62, 0.33, 0.22, n=14), 0.5, flat("#E8B840", "RmGold", 1.1))
wall_poly("ChestLid", [(-0.4, 0), (0.4, 0), (0.4, 0.42), (-0.4, 0.42)], 0, flat("#4A3020"), loc=(2.35, 1.95, 0.48))
card("ChestGlow", 1.0, 0.8, (2.35, 1.6, 0.6), soft_glow("#FFD070", 0.35, "ChestGlow", power=1.8, alpha=0.35)[0])
for i, (x, h) in enumerate(((-2.6, 0.55), (-2.3, 0.4), (2.9, 0.5))):
    wall_poly(f"Jar{i}", curve([(-0.12, 0.0), (0.12, 0.0), (0.16, h * 0.5), (0.07, h * 0.85), (0.09, h), (-0.09, h), (-0.07, h * 0.85), (-0.16, h * 0.5)], 4),
              0, flat("#B8863A"), loc=(x, 2.1, 0))
# the three sons stand behind the bed, looking down at him
S1 = Person("Son1", (-0.35, 1.8, 0), SON1, yaw=-115, turban=True, beard="#2B1A12")
S2 = Person("Son2", (0.38, 1.92, 0), SON2, yaw=-125, turban=True, beard="#3A2414", short_beard=True)
S3 = Person("Son3", (1.05, 1.78, 0), SON3, yaw=-135, turban=True, beard="#1E1410", short_beard=True)
SONS = (S1, S2, S3)
close_set("room")

# ================================================================ SET 2: night, behind a wall a fire (origin 300, 0, 0). The body is never shown.
X2 = 300
ground_poly("YardGround", [(X2 - 40, -20), (X2 + 40, -20), (X2 + 40, 3.0), (X2 - 40, 3.0)], 0,
            tex_mat("#3A2E26", var=0.1, scale=0.9, grime=0.0, img="gravelly_sand", tile=1.6))
wall_poly("YardWall", [(-9, 0), (9, 0), (9, 2.3), (-9, 2.3)], 0, tex_mat("#5A4434", var=0.12, scale=1.4, grime=0.35, img="rough_block_wall", tile=1.4),
          loc=(X2, 3.0, 0))
wall_poly("YardWallCap", [(-9, 2.3), (9, 2.3), (9, 2.4), (-9, 2.4)], -0.01, flat("#3A2C22"), loc=(X2, 3.0, 0))
for i, (x, h) in enumerate(((-7.5, 4.5), (6.5, 5.5))):
    palm(f"YardPalm{i}", (X2 + x, 6.0, 0), h, 0.4 * (1 if i else -1))
card("YardSky", 200, 80, (X2, 60, -6), vgrad_mat("YardSky", "#2A2448", "#0C1020", 0.5), base=True)
for i in range(40):
    card(f"Star{i}", 0.12, 0.12, (X2 + random.uniform(-60, 60), 58, random.uniform(8, 40)), soft_glow("#E8EEFF", 1.5, f"Star{i}", power=0.6)[0])
FIRE_GM, FIRE_GE = soft_glow("#FF7A30", 0.0, "FireGlow", power=1.6, alpha=0.85)
FIRE_GL = [card(f"FireGlow{i}", w, w, (X2 + x, 3.6, z), FIRE_GM) for i, (x, z, w) in enumerate(((0.0, 2.2, 6.0), (-0.9, 2.6, 3.5), (1.0, 2.4, 3.8)))]
FLAME_M, FLAME_E = soft_glow("#FFB040", 0.0, "Flame", power=0.9, alpha=0.95)
FLAME_M2, FLAME_E2 = soft_glow("#FF6A20", 0.0, "Flame2", power=1.1, alpha=0.9)
FLAMES = []
for i in range(9):
    par = kit.empty((X2 - 1.4 + 0.35 * i, 3.4 + 0.06 * (i % 3), 2.15), f"FlameP{i}")
    w_, h_ = random.uniform(0.35, 0.55), random.uniform(0.8, 1.5)
    fl_ = card(f"Flame{i}", w_, h_, (0, 0, 0), FLAME_M if i % 2 else FLAME_M2, base=True)
    fl_.parent = par
    par.scale = (1, 1, 0.01)
    FLAMES.append(par)
SMOKE_M, SMOKE_E = soft_glow("#2A2422", 0.5, "Smoke", power=1.4, alpha=0.55)
SMOKE = [card(f"Smoke{i}", 2.0, 2.0, (X2, 3.8, 3.0), SMOKE_M) for i in range(8)]
SPARK_M, SPARK_E = soft_glow("#FFC060", 3.0, "Spark", power=0.7)
SPARKS = [card(f"Spark{i}", 0.04, 0.04, (X2, 3.6, 2.4), SPARK_M) for i in range(40)]
SONS_Y = [Person("Son1Y", (X2 - 0.75, 0.7, 0), SON1, yaw=90, turban=True, beard="#2B1A12"),
          Person("Son2Y", (X2 + 0.05, 0.95, 0), SON2, yaw=90, turban=True, beard="#3A2414", short_beard=True),
          Person("Son3Y", (X2 + 0.8, 0.7, 0), SON3, yaw=95, turban=True, beard="#1E1410", short_beard=True)]
close_set("yard")

# ================================================================ SET 3: land and sea under a windy grey sky (origin 600, 0, 0). The ash scatters and is gathered.
X3 = 600
G = (X3 + 0.5, 4.0)                                    # where the ash is gathered and he stands again
ground_poly("Sea", [(X3 - 100, -20), (X3 + 120, -20), (X3 + 120, 120), (X3 - 100, 120)], -0.03, tex_mat("#4E6C82", var=0.08, scale=0.25, grime=0.0))
shore = [(X3 + 2.5 + 0.35 * y + 0.4 * math.sin(y * 0.4), y) for y in range(-20, 100, 4)]
ground_poly("Land", [(X3 - 100, -20)] + shore + [(X3 - 100, 96)], 0.0, tex_mat("#B8A888", var=0.08, scale=0.4, grime=0.0, img="aerial_sand", tile=3.0))
ground_poly("Foam", [(x + 0.25, y) for x, y in shore] + [(x - 0.05, y) for x, y in reversed(shore)], 0.002, flat("#DCE4EA"))
WAVE_M = flat("#8AA4B6")
for i in range(40):
    y_ = random.uniform(-4, 70)
    x_ = X3 + 2.5 + 0.35 * y_ + random.uniform(2, 30)
    ground_poly(f"Wave{i}", [(x_, y_), (x_ + random.uniform(1.0, 3.0), y_ + 0.3), (x_ + 0.2, y_ + 0.12)], -0.02, WAVE_M)
for k, (dist, col, amp, h0) in enumerate(((45, "#8A8A80", 3.0, 1.0), (70, "#A2A6A6", 5.0, 2.0))):
    xs = [X3 - 100 + i * 4 for i in range(30)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.12 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"CoastHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
card("CoastSky", 300, 120, (X3, 95, -8), vgrad_mat("CoastSky", "#D0D6DE", "#7C8794", 0.55), base=True)
for i in range(4):
    palm(f"CoastPalm{i}", (X3 - 4 - 5 * i, 9 + 7 * i, 0), 4.5 + i * 0.6, 0.35)
ASH_M, ASH_E = soft_glow("#2E2A28", 0.4, "Ash", power=1.0, alpha=0.92)
ASH_M2, ASH_E2 = soft_glow("#77716C", 0.6, "Ash2", power=1.0, alpha=0.85)
ASH = []
for i in range(230):
    s_ = random.uniform(0.08, 0.16)
    ASH.append(card(f"Ash{i}", s_, s_, (X3 - 1.5, 1.0, 1.2), ASH_M if i % 3 else ASH_M2))
COLUMN_M, COLUMN_E = soft_glow("#FFF0D0", 0.0, "Column", power=1.2, alpha=0.5)
card("Column", 1.3, 7.0, (G[0], G[1] + 0.05, 0.0), COLUMN_M, base=True)
FLASH_M, FLASH_E = soft_glow("#FFF6E0", 0.0, "Flash", power=1.5, alpha=0.9)
card("Flash", 4.0, 4.0, (G[0], G[1] - 0.1, 1.1), FLASH_M)
FATHER_C = Person("FatherC", (G[0], G[1], 0), FATHER, yaw=-95, turban=True, beard=OLD_BEARD)
close_set("coast")

# ================================================================ SET 4: before his Lord, alone in a shaft of light (origin 900, 0, 0). Nothing else is shown.
X4 = 900
ground_poly("VoidFloor", [(X4 - 60, -30), (X4 + 60, -30), (X4 + 60, 60), (X4 - 60, 60)], 0, flat("#3A3430"))
card("VoidBack", 200, 90, (X4, 40, -10), vgrad_mat("VoidBack", "#4A4038", "#141010", 0.6), base=True)
BEAM_M, BEAM_E = soft_glow("#FFE8C0", 1.0, "Beam", power=1.3, alpha=0.35)
card("Beam", 2.4, 10.0, (X4, 0.25, 0.0), BEAM_M, base=True)
POOL_M, POOL_E = soft_glow("#FFE0B0", 0.9, "Pool", power=1.6, alpha=0.6)
card("Pool", 3.4, 2.4, (X4, 0.0, 0.01), POOL_M, upright=False)
WARM_M, WARM_E = soft_glow("#FFC870", 0.0, "Warm", power=1.4, alpha=0.6)
card("Warm", 14.0, 12.0, (X4, 6.0, 1.0), WARM_M)
MOTE_M, MOTE_E = soft_glow("#FFF0D0", 1.6, "Mote", power=0.8)
MOTES = [card(f"Mote{i}", 0.025, 0.025, (X4 + random.uniform(-1.1, 1.1), random.uniform(-0.6, 0.9), random.uniform(0.2, 3.5)), MOTE_M) for i in range(36)]
FATHER_L = Person("FatherL", (X4, 0.0, 0), FATHER, yaw=-90, turban=True, beard=OLD_BEARD)
close_set("light")


# ================================================================ timeline: shots (absolute seconds of narration.wav), camera per shot
# (t0, set, cam_from, cam_to, aim_from, aim_to, lens)   positions relative to the set origin
FH = (-0.72, 0.95, 0.82)                       # the father's face on the pillow
SHOTS = [
    (0.00, "room", (0.55, -1.9, 1.25), (0.4, -1.5, 1.2), (-0.4, 1.15, 0.95), (-0.4, 1.15, 0.95), 28),             # the deathbed, his sons around him
    (2.70, "room", (0.0, -0.7, 1.5), (0.05, -0.45, 1.5), (0.35, 1.8, 1.45), (0.35, 1.8, 1.45), 35),             # the sons
    (5.60, "room", (-0.3, -0.25, 0.95), (-0.38, -0.05, 0.93), FH, FH, 40),                                       # F1 what kind of father
    (8.40, "room", (-0.75, 0.35, 1.45), (-0.7, 0.5, 1.45), (-0.35, 1.8, 1.5), (-0.35, 1.8, 1.5), 40),            # S1 the best of fathers
    (10.55, "room", (-0.2, -0.5, 1.05), (-0.4, -0.1, 0.95), FH, FH, 38),                                         # F2 never a single good deed
    (15.35, "room", (-2.3, -2.6, 2.4), (-2.6, -3.0, 2.6), (0.2, 1.3, 0.6), (0.2, 1.3, 0.6), 26),                 # N2 his whole life of sins
    (18.65, "room", (-0.45, 0.1, 1.0), (-0.5, 0.2, 0.98), FH, FH, 45),                                           # F3 burn me
    (21.85, "room", (0.2, -0.2, 1.45), (0.25, 0.0, 1.45), (0.3, 1.8, 1.5), (0.3, 1.8, 1.5), 35),                 # F4 the sons recoil
    (24.35, "room", (0.9, 0.2, 1.6), (1.1, 0.6, 1.65), (2.35, 2.4, 1.7), (2.35, 2.4, 1.7), 32),                  # F5 scatter me in the wind
    (26.45, "room", (-0.2, -0.6, 1.05), (-0.42, 0.0, 0.92), FH, FH, 35),                                         # F6 by Allah...
    (30.80, "room", (1.6, -1.0, 0.9), (1.4, -0.8, 0.9), (0.0, 1.8, 1.5), (0.0, 1.8, 1.5), 30),                   # ...the sons
    (32.90, "room", (-0.55, 0.35, 0.92), (-0.6, 0.45, 0.9), FH, FH, 45),                                         # ...like He has never punished anyone
    (35.55, "room", (0.6, -2.4, 1.3), (0.5, -2.1, 1.25), (-0.3, 1.2, 0.9), (-0.3, 1.2, 0.9), 28),                # N3 he died; the lamp goes out
    (36.85, "yard", (0.3, -3.2, 1.2), (0.2, -2.6, 1.4), (0.0, 3.0, 1.8), (0.0, 3.0, 2.4), 30),                   # ...and they did it: fire behind the wall
    (37.75, "yard", (-1.0, -0.6, 0.6), (-0.9, -0.3, 0.65), (0.5, 4.0, 3.2), (0.5, 4.0, 3.9), 28),                # smoke and sparks rise
    (38.60, "coast", (-3.0, -7.0, 2.8), (-2.0, -6.0, 3.0), (2.0, 12.0, 1.2), (2.0, 12.0, 1.4), 24),              # the ash on the wind, over land and sea
    (39.60, "coast", (1.5, -4.0, 1.6), (1.6, -3.6, 1.7), (4.0, 10.0, 1.5), (4.0, 10.0, 1.5), 28),                # FREEZE: do you think he was forgiven?
    (41.85, "coast", (-1.5, -5.0, 2.2), (-0.8, -3.8, 1.9), (0.5, 4.0, 1.4), (0.5, 4.0, 1.2), 28),                # N4 the earth gathers him
    (44.75, "coast", (0.3, 0.8, 0.6), (0.35, 1.3, 0.65), (0.5, 4.0, 1.4), (0.5, 4.0, 1.5), 30),                  # N5 there he was, standing
    (46.75, "light", (0.0, -4.5, 1.3), (0.0, -3.8, 1.25), (0.0, 0.0, 1.2), (0.0, 0.0, 1.2), 32),                 # N6 what made you do this?
    (49.05, "light", (0.4, -1.6, 1.55), (0.35, -1.3, 1.55), (0.0, 0.0, 1.5), (0.0, 0.0, 1.5), 40),               # F7 fear of You, my Lord
    (51.70, "light", (-1.2, -5.5, 0.8), (-1.0, -6.0, 1.8), (0.0, 0.0, 1.3), (0.0, 0.0, 2.0), 26),                # N7 and Allah forgave him
    (54.10, "light", (0.0, -3.0, 1.4), (0.0, -2.4, 1.45), (0.0, 0.0, 1.4), (0.0, 0.0, 1.45), 30),                # N8 if fear could save a man like him...
    (57.20, "room", (0.9, -2.9, 1.4), (0.55, -1.9, 1.25), (-0.4, 1.15, 0.95), (-0.4, 1.15, 0.95), 28),             # ...what is your fear doing for you? (loops)
]
END_T = 60.71
ORBIT = {0.00: 8, 2.70: -8, 15.35: 10, 30.80: -10, 36.85: 6, 38.60: 10, 41.85: -8, 46.75: 8, 51.70: -12, 57.20: 6}
FX = {5.60: dict(zoom=(40, 46)),
      10.55: dict(ease="in_out"),
      18.65: dict(zoom=(36, 42), ease="expo"),
      21.85: dict(roll=(3, -2)),
      26.45: dict(zoom=(38, 52), ease="in_out"),
      32.90: dict(zoom=(38, 46)),
      39.60: dict(zoom=(28, 32)),
      44.75: dict(ease="in_out"),
      49.05: dict(zoom=(40, 46), ease="in_out"),
      51.70: dict(ease="in_out"),
      54.10: dict(ease="in_out"),
      57.20: dict(ease="in_out")}
EASE = {"in_out": smooth, "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u), "in": lambda u: u ** 3}
HANDHELD = {0.00: 0.012, 18.65: 0.025, 21.85: 0.02, 32.90: 0.018, 36.85: 0.016}
SMOOTH = {15.35, 38.60, 39.60, 41.85, 44.75, 46.75, 51.70, 54.10}
FREEZE = {39.60}
ORIG = {"room": (0, 0, 0), "yard": (X2, 0, 0), "coast": (X3, 0, 0), "light": (X4, 0, 0)}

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
F_LINES = [(5.75, 8.18), (10.66, 15.11), (18.76, 21.63), (21.93, 24.14), (24.43, 26.07), (26.52, 35.11)]


def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


def bump(t, a, b, ramp=0.4):
    """0 outside [a, b], 1 inside, smooth ramps"""
    return smooth((t - a) / ramp) * (1 - smooth((t - b + ramp) / ramp))


# --- the father on his bed: his mouth follows his voice, his head nods as he speaks and trembles on "By Allah"; he dies at 35.9
for t0_, t1_ in F_LINES:
    for fr in run(t0_ - 0.2, t1_ + 0.2):
        e = min(1.0, env(fr) * 1.2) if t0_ <= T(fr) <= t1_ else 0.0
        FMOUTH.rotation_euler = (0, 0.16 * e, 0)
        FMOUTH.keyframe_insert("rotation_euler", frame=L(fr))
for fr in list(run(0.0, 36.6, 2)) + list(run(57.0, END_T + 0.3, 2)):
    t = T(fr)
    talk_ = max((min(1.0, env(fr) * 1.2) if a_ <= t <= b_ else 0.0) for a_, b_ in F_LINES)
    trem = 0.012 * math.sin(t * 41) * bump(t, 26.5, 35.1)
    dead = smooth((t - 35.9) / 0.5) if t < 57.0 else 0.0
    FHEAD.rotation_euler = (0, -0.3 + 0.05 * talk_ + 0.015 * math.sin(t * 1.1) + trem - 0.26 * dead + 0.08 * bump(t, 26.5, 35.1), 0)
    FHEAD.keyframe_insert("rotation_euler", frame=L(fr))
FMOUTH.rotation_euler = (0, 0, 0)
FMOUTH.keyframe_insert("rotation_euler", frame=L(q(35.4)))
FMOUTH.keyframe_insert("rotation_euler", frame=L(q(57.0)))

# --- the sons
for s_ in SONS:
    s_.breathe(0, 36.7)
    s_.breathe(57.0, END_T + 0.5)
    for i_ in (0, 1):
        s_.arm(i_, [(0, 4)]); s_.elbow(i_, [(0, -5)])
S1.talk(8.53, 10.31, gain=1.2)
S1.elbow(1, [(8.5, -5), (8.8, 40), (10.2, 38), (10.6, -5)])                # a hand to his chest
S1.arm(1, [(8.5, 4), (8.8, 14), (10.2, 12), (10.6, 4)])
S1.head_keys([(0, 0, -0.01, -3), (8.5, 0, -0.01, -3), (8.9, 0, 0.004, 0), (10.4, 0, 0.0, 0),
              (18.8, 0, 0.0, 0), (19.05, 0, 0.014, 5), (21.0, 0, 0.01, 3),
              (26.6, 0, -0.012, -4), (35.0, 0, -0.012, -4), (36.0, 0, -0.02, -8), (57.0, 0, -0.01, -3)])
S2.head_keys([(0, 0, -0.012, 2), (18.8, 0, -0.012, 2), (19.1, 0, 0.012, -4), (21.9, 0, 0.01, -3), (22.3, 0.0, 0.004, 7), (24.2, 0, 0.004, 6),
              (26.6, 0, -0.012, 2), (35.8, 0, -0.012, 2), (36.2, 0, -0.02, 4), (57.0, 0, -0.012, 2)])
S3.head_keys([(0, 0, -0.01, 3), (18.8, 0, -0.01, 3), (19.15, 0, 0.012, 6), (21.9, 0, 0.01, 4), (22.35, 0.0, 0.004, -7), (24.2, 0, 0.004, -6),
              (26.6, 0, -0.012, 3), (35.8, 0, -0.012, 3), (36.2, 0, -0.018, 5), (57.0, 0, -0.01, 3)])
S2.arm(1, [(35.9, 4), (36.3, 20), (57.0, 20), (57.05, 4)])                 # a hand to his face when his father dies
S2.elbow(1, [(35.9, -5), (36.3, -150), (57.0, -150), (57.05, -5)])
# curtains: a slow drift, then the wind on "scatter me in the wind" (the lamp flame bends with it)
for fr in list(run(0.0, 36.6, 2)) + list(run(57.0, END_T + 0.3, 2)):
    t = T(fr)
    g = bump(t, 24.3, 26.4, 0.35)
    for k_, c_ in enumerate(CURTAINS):
        c_.rotation_euler = (-(0.04 + 0.03 * math.sin(t * 1.3 + k_)) - g * (0.5 + 0.15 * math.sin(t * 7 + k_ * 2)), 0, 0.1 * g * math.sin(t * 5 + k_))
        c_.keyframe_insert("rotation_euler", frame=L(fr))
    fl = 1.0 + 0.1 * math.sin(t * 21) + 0.06 * math.sin(t * 33)
    LAMP_FL.scale = (fl, 1, 1 + 0.12 * math.sin(t * 17) + 0.4 * bump(t, 18.7, 19.5, 0.15))
    LAMP_FL.rotation_euler = (0, -0.5 * g, 0)
    LAMP_FL.keyframe_insert("scale", frame=L(fr))
    LAMP_FL.keyframe_insert("rotation_euler", frame=L(fr))
for ob_ in (LAMP_FL, LAMP_GL):
    WIN[ob_] = [(0.0, 36.5), (57.0, 200.0)]
ekeys(LAMP_GE, [(18.6, 0.9), (18.75, 1.6), (19.6, 0.9)])

# --- the night: fire behind the wall, smoke and sparks; the sons watch with their backs to us
for s_ in SONS_Y:
    s_.breathe(36.8, 38.7)
    for i_ in (0, 1):
        s_.arm(i_, [(36.8, 4)]); s_.elbow(i_, [(36.8, -5)])
SONS_Y[1].head_keys([(36.8, 0, -0.012, 0)])
ekeys(FIRE_GE, [(36.85, 0.0), (37.6, 1.3)])
ekeys(FLAME_E, [(36.85, 0.0), (37.3, 2.2)])
ekeys(FLAME_E2, [(36.85, 0.0), (37.3, 1.8)])
for fr in run(36.8, 38.7):
    t = T(fr)
    grow = smooth((t - 36.85) / 0.7)
    for i_, p_ in enumerate(FLAMES):
        p_.scale = (1, 1, max(0.01, grow * (0.85 + 0.25 * math.sin(t * 13 + i_ * 1.7) + 0.12 * math.sin(t * 29 + i_))))
        p_.rotation_euler = (0, 0.12 * math.sin(t * 6 + i_), 0)
        p_.keyframe_insert("scale", frame=L(fr))
        p_.keyframe_insert("rotation_euler", frame=L(fr))
    for i_, s_ in enumerate(SMOKE):
        u = ((t - 36.85) * 0.45 + i_ / len(SMOKE)) % 1.0
        s_.location = (X2 + 0.5 * math.sin(i_ * 2.1) + 0.8 * u, 3.9 + 0.2 * i_ / 8, 2.4 + 5.0 * u)
        sc = (0.5 + 1.6 * u) * grow
        s_.scale = (sc, sc, sc)
        s_.keyframe_insert("location", frame=L(fr))
        s_.keyframe_insert("scale", frame=L(fr))
    for i_, s_ in enumerate(SPARKS):
        ph = i_ * 0.618
        u = ((t - 36.85) * 0.8 + ph) % 1.0
        s_.location = (X2 - 1.5 + 3.0 * ((i_ * 0.37) % 1.0) + 0.3 * math.sin(t * 3 + i_), 3.55, 2.2 + 3.6 * u)
        s_.scale = (grow, grow, grow)
        s_.keyframe_insert("location", frame=L(fr))
        s_.keyframe_insert("scale", frame=L(fr))
for p_ in FLAMES + SMOKE + SPARKS:
    for fc in kit._fcurves(p_):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

# --- the ash: thrown on the wind, it spreads over land and sea (slow motion during the freeze); then the earth gathers it back
SRC = (X3 - 1.5, 1.0, 1.2)


def tw(t):
    return t if t < 39.6 else 39.6 + (min(t, 41.85) - 39.6) * 0.15


for i_, a_ in enumerate(ASH):
    if i_ % 2:
        dst = (X3 + random.uniform(3, 16), random.uniform(3, 25), random.uniform(0.5, 4.0))
    else:
        dst = (X3 + random.uniform(-14, -1), random.uniform(3, 22), random.uniform(0.5, 4.0))
    t_i, dur, ph = 38.6 + random.uniform(0, 0.35), random.uniform(1.0, 1.5), random.uniform(0, 6.28)
    fin_ = (G[0] + random.uniform(-0.2, 0.2), G[1] + random.uniform(-0.1, 0.1), random.uniform(0.1, 1.8))
    g_i, gdur = 41.9 + random.uniform(0, 0.4), random.uniform(1.9, 2.3)

    def scat(t):
        u = max(0.0, min(1.0, (tw(t) - t_i) / dur))
        e = 1 - (1 - u) ** 2
        return (SRC[0] + (dst[0] - SRC[0]) * e + 0.5 * u * math.sin(5 * u + ph), SRC[1] + (dst[1] - SRC[1]) * e,
                SRC[2] + (dst[2] - SRC[2]) * e + 1.2 * math.sin(math.pi * u))
    p1 = scat(41.85)
    keys = []
    for fr in run(38.6, 44.8, 2):
        t = T(fr)
        if t < 41.85:
            p = scat(t)
        else:
            e = smooth((t - g_i) / gdur)
            ang = ph + 5.0 * (1 - e)
            sw = 2.0 * e * (1 - e)
            p = (p1[0] + (fin_[0] - p1[0]) * e + sw * math.cos(ang), p1[1] + (fin_[1] - p1[1]) * e + sw * math.sin(ang), p1[2] + (fin_[2] - p1[2]) * e)
        keys.append((L(fr), p))
    if keys:
        kit.key(a_, "location", keys, ease="linear")
    kit.key(a_, "scale", [(L(q(44.35)), (1, 1, 1)), (L(q(44.75)), (0.1, 0.1, 0.1))])
    WIN[a_] = [(t_i, 44.75)]
ekeys(COLUMN_E, [(42.3, 0.0), (44.6, 1.4), (45.4, 0.6)])
ekeys(FLASH_E, [(44.55, 0.0), (44.75, 3.0), (45.4, 0.0)])
FATHER_C.window([(44.72, 200.0)])
FATHER_C.breathe(44.7, 46.8)
for i_ in (0, 1):
    FATHER_C.arm(i_, [(44.7, 4)]); FATHER_C.elbow(i_, [(44.7, -5)])
FATHER_C.head_keys([(44.7, 0, 0.0, 0), (45.3, 0, 0.0, 0), (45.9, 0, -0.012, -5)])

# --- before his Lord: head bowed, hands folded; he answers; the light warms when he is forgiven
FATHER_L.breathe(46.7, 57.3)
for i_ in (0, 1):
    FATHER_L.arm(i_, [(46.7, 10)]); FATHER_L.elbow(i_, [(46.7, -118)])
FATHER_L.head_keys([(46.7, 0, -0.014, -6), (49.0, 0, -0.014, -6), (51.2, 0, -0.016, -7), (52.0, 0, -0.016, -7), (53.2, 0, -0.006, -2)])
FATHER_L.talk(49.14, 51.17, gain=1.2)
ekeys(WARM_E, [(51.8, 0.0), (53.2, 0.8)])
ekeys(BEAM_E, [(51.8, 1.0), (53.2, 1.4)])
for fr in run(46.7, 57.3, 3):
    t = T(fr)
    for i_, m_ in enumerate(MOTES):
        x0_ = X4 - 1.1 + 2.2 * ((i_ * 0.37) % 1.0)
        m_.location = (x0_ + 0.06 * math.sin(t * 0.7 + i_), -0.6 + 1.5 * ((i_ * 0.61) % 1.0), 0.2 + ((i_ * 0.29 + (t - 46.7) * 0.05) % 1.0) * 3.3)
        m_.keyframe_insert("location", frame=L(fr))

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
X_ = _xyz.outputs["X"]
g1, g2, g3 = _m("GREATER_THAN", X_, 150.0), _m("GREATER_THAN", X_, 450.0), _m("GREATER_THAN", X_, 750.0)
in_room, in_yard = _m("SUBTRACT", 1.0, g1), _m("SUBTRACT", g1, g2)
in_coast, in_light = _m("SUBTRACT", g2, g3), g3
ROOM_AMB, YARD_AMB, COAST_AMB, LIGHT_AMB = _val("RoomAmb", 1.0), _val("YardAmb", 1.0), _val("CoastAmb", 1.0), _val("LightAmb", 1.0)
amb = _v("ADD", _v("ADD", _v("SCALE", _col("#4E3E34"), None, _m("MULTIPLY", in_room, ROOM_AMB.outputs[0])),
                   _v("SCALE", _col("#262C46"), None, _m("MULTIPLY", in_yard, YARD_AMB.outputs[0]))),
         _v("ADD", _v("SCALE", _col("#A6AEBA"), None, _m("MULTIPLY", in_coast, COAST_AMB.outputs[0])),
            _v("SCALE", _col("#4A423C"), None, _m("MULTIPLY", in_light, LIGHT_AMB.outputs[0]))))
LIGHT_V = {"RoomAmb": ROOM_AMB, "YardAmb": YARD_AMB, "CoastAmb": COAST_AMB, "LightAmb": LIGHT_AMB}

def light(name, pos, hx, radius, strength):
    d = _v("DISTANCE", _geo.outputs["Position"], pos)
    fall = _m("DIVIDE", 1.0, _m("ADD", 1.0, _m("POWER", _m("DIVIDE", d.node.outputs["Value"], radius), 2.0)))   # soft inverse-square pool
    LIGHT_V[name] = _val(name, strength)
    return _v("SCALE", _col(hx), None, _m("MULTIPLY", fall, LIGHT_V[name].outputs[0]))

acc = amb
for nm_, pos_, hx_, r_, st_ in (("RLamp", (-1.62, 1.0, 0.95), "#FFB060", 1.2, 1.4),
                                ("RWin", (2.35, 2.2, 1.7), "#6A80C0", 1.2, 0.5),
                                ("RGold", (2.35, 1.6, 0.6), "#FFD070", 0.5, 0.4),
                                ("Fire", (X2, 3.8, 1.8), "#FF7A30", 3.2, 0.0),
                                ("Gather", (G[0], G[1], 1.2), "#FFE6B0", 2.2, 0.0),
                                ("Beam", (X4, 0.0, 2.6), "#FFE8C0", 1.8, 1.5),
                                ("Halo", (X4, -0.5, 1.6), "#FFC870", 2.5, 0.0)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the room dims while his sins are told, flares at "burn me", goes dark when he dies, and is lit again for the loop
lkey("RoomAmb", [(15.4, 1.0), (17.4, 0.55), (18.6, 0.55), (18.75, 1.0), (35.9, 1.0), (36.6, 0.4), (57.0, 0.4), (57.5, 1.0)])
lkey("RLamp", [(15.4, 1.4), (17.4, 0.9), (18.6, 0.9), (18.75, 2.2), (19.6, 1.4), (35.9, 1.4), (36.5, 0.0), (57.0, 0.0), (57.5, 1.4)])
lkey("Fire", [(36.85, 0.0), (37.7, 2.6)])
lkey("YardAmb", [(36.85, 1.0), (37.7, 1.15)])
lkey("CoastAmb", [(38.6, 1.0), (41.9, 1.0), (44.6, 0.8)])
lkey("Gather", [(42.3, 0.0), (44.6, 2.2), (45.3, 1.2)])
lkey("Halo", [(51.8, 0.0), (53.2, 1.6)])
lkey("LightAmb", [(51.8, 1.0), (53.2, 1.6)])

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
sb.finish(bloom=0.45, vignette=0.38, grain=0.02, haze=0.25, haze_color="#8A8C94", haze_start=9.0, haze_depth=70.0, paint=5)
