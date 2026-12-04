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


def _blend(mat):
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


def tex_mat(col, var=0.10, scale=2.5, grime=0.22, ripple=0.0, ripple_scale=1.0, brick=None, grain=0.0):
    """flat emission colour with texture: plaster/sand noise, darker base (grime), sand ripples, bricks or wood grain"""
    k = (col, var, scale, grime, ripple, ripple_scale, brick, grain)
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


def house(name, x, y, w, d, h, col, yaw=0.0, door="#5A3A22", windows=1, glow=False, vigas=True, shade=(1.0, 1.12, 0.8, 1.22, 0.9), ao=True):
    """a flat-roofed mud-brick house: plaster box, parapet, beam ends, a door and small windows, a soft contact shadow"""
    global AO_M
    root = kit.empty((x, y, 0), name)
    root.rotation_euler = (0, 0, yaw)
    parts = [box(name + "Body", -w / 2, -d / 2, 0, w / 2, d / 2, h, col, shade),
             box(name + "Lip", -w / 2 - 0.06, -d / 2 - 0.06, h, w / 2 + 0.06, d / 2 + 0.06, h + 0.14, _hexf(col, 1.04), shade, grime=0.0)]
    if vigas:
        n = max(2, int(w / 0.8))
        for i in range(n):
            vx = -w / 2 + (i + 0.5) * w / n
            parts.append(box(name + f"Viga{i}", vx - 0.05, -d / 2 - 0.28, h - 0.42, vx + 0.05, -d / 2 + 0.01, h - 0.32, "#5C3E26", shade, grime=0.0, var=0.05))
    dx = random.uniform(-w * 0.25, w * 0.25)
    dh = min(1.7, h * 0.55)
    parts.append(box(name + "DoorFrame", dx - 0.36, -d / 2 - 0.03, 0, dx + 0.36, -d / 2 + 0.01, dh + 0.1, _hexf(col, 0.86), shade, grime=0.0))
    parts.append(box(name + "Door", dx - 0.28, -d / 2 - 0.05, 0, dx + 0.28, -d / 2 + 0.01, dh, door, shade, grime=0.0, var=0.06, grain=0.12, ripple_scale=9.0))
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


def pivot(name, loc, parent):
    e = kit.empty(loc, name)
    kit.parent(e, parent)
    return e


class Rig:
    """a person as flat layers. view 'front' (talking) or 'side' (walking, facing local +X). facing -1 mirrors."""

    def __init__(self, name, loc, pal, view="front", facing=1, hood=False, beard=None, turban=False, scale=1.0, short_beard=False):
        self.view = view
        self.root = kit.empty(loc, name)
        face_cam(self.root)
        self.inner = pivot(name + "In", (0, 0, 0), self.root)
        self.inner.scale = (facing * scale, scale, scale)
        P = self.inner
        robe, robe_d, wrap, skin, sandal, belt = (flat(pal[k]) for k in ("robe", "robe_d", "wrap", "skin", "sandal", "belt"))
        robe = tex_mat(pal["robe"], var=0.05, scale=7.0, grime=0.28)          # cloth: a breath of weave, darker toward the hem
        skin_d = flat(pal.get("skin_d", "#5E3A28"))
        if view == "front":
            self.feet = [piece(name + "FootL", ell(-0.1, 0.035, 0.075, 0.035), 0.02, sandal, P),
                         piece(name + "FootR", ell(0.1, 0.035, 0.075, 0.035), 0.02, sandal, P)]
            piece(name + "Robe", [(-0.24, 1.36), (-0.26, 1.18), (-0.27, 0.6), (-0.31, 0.06), (0.31, 0.06), (0.27, 0.6), (0.26, 1.18),
                                  (0.24, 1.36), (0.12, 1.43), (-0.12, 1.43)], 0.0, robe, P, rim=0.014)
            piece(name + "Fold", [(0.03, 1.3), (0.1, 1.3), (0.16, 0.08), (0.05, 0.08)], -0.003, robe_d, P)
            piece(name + "Belt", [(-0.27, 0.80), (0.27, 0.80), (0.27, 0.87), (-0.27, 0.87)], -0.004, belt, P)
            piece(name + "Neck", [(-0.05, 1.36), (0.06, 1.36), (0.06, 1.47), (-0.05, 1.47)], -0.002, skin_d, P)
            self.arms = []
            for side in (-1, 1):
                pv = pivot(name + ("ArmL" if side < 0 else "ArmR"), (0.245 * side, -0.03, 1.33), P)
                piece(name + "Sleeve", [(-0.065, 0.03), (0.065, 0.03), (0.08 * side + 0.0, -0.48), (-0.06 * side, -0.5)] if side > 0 else
                      [(-0.065, 0.03), (0.065, 0.03), (0.06, -0.5), (-0.08, -0.48)], 0.0, robe, pv)
                piece(name + "Hand", ell(0.0, -0.545, 0.055, 0.06), -0.002, skin, pv)
                self.arms.append(pv)
            self.head = pivot(name + "Head", (0, -0.01, 1.6), P)
            H = self.head
            if hood:
                piece(name + "Hood", ell(0, 0.03, 0.21, 0.25, -0.4, math.pi + 0.4) + [(-0.27, -0.32), (0.27, -0.32)], 0.008, flat(pal["hood"]), H, rim=0.012)
            elif turban:
                piece(name + "TurbanBack", ell(0, 0.0, 0.155, 0.17), 0.004, wrap, H)
            else:
                piece(name + "WrapBack", ell(0, 0.01, 0.165, 0.185, -0.6, math.pi + 0.6) + [(-0.18, -0.24), (0.18, -0.24)], 0.004, wrap, H, rim=0.012)
            piece(name + "Face", ell(0.015, -0.01, 0.118, 0.142), 0.0, skin, H)
            if hood:   # the hood's own shadow over the brow and eyes, following the hood opening (not a band)
                piece(name + "Shade", ell(0.015, -0.01, 0.118, 0.142, 0.12, math.pi - 0.12, 16) + ell(0.015, 0.075, 0.112, 0.05, math.pi - 0.12, 0.12, 12),
                      -0.002, skin_d, H)
            else:
                piece(name + "Shade", ell(0.02, 0.03, 0.118, 0.042), -0.002, skin_d, H)        # shadow over the eyes: no eyes drawn
            if beard and short_beard:
                piece(name + "Beard", [(-0.112, -0.015), (-0.07, -0.05), (0.1, -0.05), (0.142, -0.015), (0.13, -0.1), (0.075, -0.165), (0.015, -0.18),
                                       (-0.045, -0.165), (-0.1, -0.1)], -0.004, flat(beard), H)
            elif beard:
                piece(name + "Beard", [(-0.10, -0.045), (-0.05, -0.062), (0.08, -0.062), (0.13, -0.045), (0.11, -0.19), (0.05, -0.34), (0.01, -0.37), (-0.04, -0.33), (-0.09, -0.17)],
                      -0.004, flat(beard), H)
            if hood:
                piece(name + "HoodRim", ell(0, 0.03, 0.21, 0.25, 0.3, math.pi - 0.3) + ell(0.015, 0.0, 0.125, 0.15, math.pi - 0.3, 0.3), -0.006, flat(pal["hood"]), H)
            elif turban:
                piece(name + "Turban", ell(0.0, 0.06, 0.17, 0.16, -0.05, math.pi + 0.05) + [(-0.15, 0.04), (0.15, 0.04)], -0.006, wrap, H, rim=0.012)
                piece(name + "TurbanFold", ell(0.02, 0.12, 0.12, 0.06, 0.2, math.pi - 0.2), -0.007, flat(pal.get("wrap_d", "#D8CFC0")), H)
            else:
                piece(name + "Brow", ell(0, 0.01, 0.165, 0.185, 0.35, math.pi - 0.35) + ell(0.015, 0.0, 0.12, 0.125, math.pi - 0.35, 0.35), -0.006, wrap, H)
            self.mouth = pivot(name + "Mouth", (0.03, -0.008, -0.075), H)
            piece(name + "MouthIn", ell(0, 0, 0.034, 0.02), 0.0, flat("#3A1612"), self.mouth)
        else:   # side view, facing +X
            self.feet = [piece(name + "FootFar", ell(0, 0.035, 0.085, 0.035), 0.03, flat("#2E2018"), P),
                         None]
            self.far_arm = pivot(name + "ArmFar", (0.0, 0.02, 1.32), P)
            piece(name + "SleeveFar", [(-0.06, 0.03), (0.06, 0.03), (0.05, -0.5), (-0.05, -0.5)], 0.0, robe_d, self.far_arm)
            piece(name + "HandFar", ell(0.0, -0.54, 0.05, 0.055), -0.001, skin_d, self.far_arm)
            piece(name + "Robe", [(-0.15, 1.40), (-0.19, 1.12), (-0.23, 0.6), (-0.27, 0.06), (0.23, 0.06), (0.19, 0.6), (0.17, 1.12),
                                  (0.13, 1.40), (0.0, 1.45)], 0.0, robe, P, rim=0.014)
            piece(name + "Belt", [(-0.22, 0.80), (0.20, 0.80), (0.20, 0.87), (-0.22, 0.87)], -0.004, belt, P)
            piece(name + "Neck", [(-0.03, 1.38), (0.06, 1.38), (0.07, 1.48), (-0.03, 1.48)], -0.002, skin_d, P)
            self.feet[1] = piece(name + "FootNear", ell(0, 0.035, 0.085, 0.035), -0.03, sandal, P)
            self.near_arm = pivot(name + "ArmNear", (0.0, -0.04, 1.32), P)
            piece(name + "Sleeve", [(-0.065, 0.03), (0.065, 0.03), (0.06, -0.5), (-0.06, -0.5)], 0.0, robe, self.near_arm)
            piece(name + "Hand", ell(0.0, -0.545, 0.055, 0.06), -0.002, skin, self.near_arm)
            self.head = pivot(name + "Head", (0.02, -0.01, 1.61), P)
            H = self.head
            piece(name + "TurbanBack", ell(-0.03, 0.0, 0.135, 0.15), 0.004, wrap, H)
            piece(name + "Face", ell(0.035, -0.01, 0.105, 0.14) , 0.0, skin, H)
            piece(name + "Nose", [(0.12, 0.0), (0.165, -0.035), (0.12, -0.05)], -0.001, skin, H)
            piece(name + "Shade", ell(0.07, 0.03, 0.075, 0.04), -0.002, skin_d, H)
            piece(name + "Turban", ell(-0.01, 0.07, 0.17, 0.15, -0.2, math.pi + 0.25) + [(-0.17, 0.02), (0.15, 0.03)], -0.006, wrap, H, rim=0.012)
            piece(name + "TurbanFold", ell(0.0, 0.13, 0.12, 0.055, 0.2, math.pi - 0.2), -0.007, flat(pal.get("wrap_d", "#CDB690")), H)
            if short_beard and beard:
                piece(name + "Beard", [(-0.03, 0.0), (0.06, -0.05), (0.135, -0.05), (0.14, -0.1), (0.09, -0.17), (0.02, -0.16), (-0.04, -0.08)],
                      -0.004, flat(beard), H)
            self.mouth = pivot(name + "Mouth", (0.10, -0.008, -0.08), H)
            piece(name + "MouthIn", ell(0, 0, 0.022, 0.016), 0.0, flat("#3A1612"), self.mouth)
        self.mouth.scale = (1, 1, 0.25)
        # shadow on the ground (not on the turning rig)
        sm, _ = soft_glow("#2A140A", 0.0, name + "Shadow", power=1.2, alpha=0.45)
        self.shadow = card(name + "Shadow", 0.9 * scale, 0.5 * scale, (loc[0], loc[1], loc[2] + 0.01), sm, upright=False)

    def place(self, fr_abs, loc):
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

    def stand_feet(self, fr_abs):
        for foot in self.feet:
            foot.location = (0.0, foot.location[1], 0.0)
            foot.keyframe_insert("location", frame=L(fr_abs))


# ================================================================ characters, 3D: smooth faceless mannequins in robes (real volume, soft backlit shading)
_mm = {}


def mann_mat(col, shade=0.62, lit=1.12, rim="#FFE6B8", rim_amt=0.9):
    """emission shading from the surface direction (light from high behind and above), plus a warm rim at the silhouette"""
    k = (col, shade, lit, rim_amt)
    if k in _mm:
        return _mm[k]
    mat, nt = _new("Mann")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dp = nt.nodes.new("ShaderNodeVectorMath")
    dp.operation = "DOT_PRODUCT"
    dp.inputs[1].default_value = (0.25, 0.35, 0.9)
    nt.links.new(geo.outputs["Normal"], dp.inputs[0])
    fac = _math(nt, "ADD", _math(nt, "MULTIPLY", dp.outputs["Value"], 0.5), 0.5, clamp=True)
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position, rp.color_ramp.elements[0].color = 0.25, kit.rgb(_hexf(col, shade))
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.85, kit.rgb(_hexf(col, lit))
    nt.links.new(fac, rp.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    rim_s = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 3.0), rim_amt)
    em2 = nt.nodes.new("ShaderNodeEmission")
    em2.inputs["Color"].default_value = kit.rgb(rim)
    nt.links.new(rim_s, em2.inputs["Strength"])
    add, out = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(em2.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    _mm[k] = mat
    return mat


def lathe(name, prof, mat, parent, loc=(0, 0, 0), sy=0.78, seg=28, sx=1.0, oy=None):
    """surface of revolution around local Z from a profile [(radius, z)], squashed front-to-back by sy. oy(z) shifts rings in y."""
    v, f = [], []
    for r, z in prof:
        dy = oy(z) if oy else 0.0
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((r * sx * math.cos(a), r * sy * math.sin(a) + dy, z))
    for j in range(len(prof) - 1):
        for i in range(seg):
            a_, b_ = j * seg + i, j * seg + (i + 1) % seg
            f.append((a_, b_, b_ + seg, a_ + seg))
    f.append(tuple(range(seg))[::-1]); f.append(tuple(range((len(prof) - 1) * seg, len(prof) * seg)))
    ob = sb.mesh_obj(name, v, f, mat, smooth_shade=True)
    ob.location = loc
    kit.parent(ob, parent)
    return ob


def blob(name, c, r, mat, parent, n=10):
    """an ellipsoid of radii r=(rx, ry, rz) at c"""
    prof = [(math.sin(math.pi * i / n) + 1e-4, -math.cos(math.pi * i / n)) for i in range(n + 1)]
    ob = lathe(name, prof, mat, parent, loc=c, sy=r[1] / r[0], seg=24)
    ob.scale = (r[0], r[0], r[2])
    return ob


class Mann:
    """a person as a 3D mannequin in a robe. Same interface as Rig. The root turns toward the camera (lock Z) unless fixed_yaw
    is given; the body inside is turned by `turn` degrees (front: toward the listener, side: 90 = profile, facing root +X)."""

    def __init__(self, name, loc, pal, view="front", facing=1, hood=False, beard=None, turban=False, scale=1.0, short_beard=False,
                 turn=None, fixed_yaw=None):
        self.view = view
        self.root = kit.empty(loc, name)
        if fixed_yaw is None:
            face_cam(self.root)
        else:
            self.root.rotation_euler = (0, 0, math.radians(fixed_yaw))
        self.inner = pivot(name + "In", (0, 0, 0), self.root)
        self.inner.scale = (facing * scale, scale, scale)
        self.body = pivot(name + "Body", (0, 0, 0), self.inner)
        self.body.rotation_euler = (0, 0, math.radians(turn if turn is not None else (90 if view == "side" else 26)))
        B = self.body
        robe, robe_d = mann_mat(pal["robe"]), mann_mat(pal["robe_d"])
        skin, wrap = mann_mat(pal["skin"], shade=0.7, rim_amt=0.6), mann_mat(pal["wrap"], shade=0.72)
        belt, sandal = mann_mat(pal["belt"], rim_amt=0.4), mann_mat(pal["sandal"], rim_amt=0.3)
        lean = lambda z: 0.02 * max(0.0, (0.9 - z))          # the hem trails a touch behind
        lathe(name + "Robe", [(0.27, 0.04), (0.3, 0.1), (0.27, 0.45), (0.235, 0.85), (0.215, 1.12), (0.215, 1.26), (0.19, 1.36),
                              (0.13, 1.43), (0.07, 1.46)], robe, B, sy=0.72, oy=lean)
        lathe(name + "Belt", [(0.236, 0.8), (0.24, 0.83), (0.24, 0.88), (0.236, 0.91)], belt, B, sy=0.74)
        lathe(name + "Neck", [(0.05, 1.42), (0.05, 1.55)], skin, B)
        self.feet = [blob(name + "FootL", (-0.1, -0.12, 0.035), (0.06, 0.11, 0.04), sandal, B),
                     blob(name + "FootR", (0.1, -0.12, 0.035), (0.06, 0.11, 0.04), sandal, B)]
        self.arms = []
        for side in (-1, 1):
            pv = pivot(name + ("ArmL" if side < 0 else "ArmR"), (0.215 * side, 0, 1.33), B)
            lathe(name + ("SleeveL" if side < 0 else "SleeveR"), [(0.055, 0.02), (0.065, -0.1), (0.075, -0.38), (0.085, -0.5), (0.07, -0.52)],
                  robe_d if side < 0 else robe, pv, sy=1.0, seg=16)
            blob(name + ("HandL" if side < 0 else "HandR"), (0, 0, -0.56), (0.042, 0.042, 0.055), skin, pv)
            self.arms.append(pv)
        self.near_arm, self.far_arm = self.arms[1], self.arms[0]
        self.head = pivot(name + "Head", (0, 0, 1.53), B)
        self.nod = pivot(name + "Nod", (0, 0, 0), self.head)
        self.nod.scale = (1.22, 1.22, 1.22)
        H = self.nod
        blob(name + "Skull", (0, 0, 0.12), (0.1, 0.11, 0.128), skin, H)
        blob(name + "Nose", (0, -0.1, 0.1), (0.018, 0.025, 0.028), skin, H)          # just a nose: the mannequin stays faceless
        if hood:
            blob(name + "Hood", (0, 0.045, 0.14), (0.14, 0.135, 0.165), mann_mat(pal["hood"]), H)
        if turban:
            blob(name + "TurbanCap", (0, 0.005, 0.2), (0.108, 0.115, 0.07), wrap, H)
            for k_, (z, r) in enumerate(((0.165, 0.118), (0.205, 0.112), (0.24, 0.096))):
                lathe(name + f"Turban{k_}", [(r - 0.008, z - 0.022), (r, z - 0.012), (r + 0.006, z), (r, z + 0.012), (r - 0.008, z + 0.022)],
                      mann_mat(pal["wrap"] if k_ % 2 == 0 else pal.get("wrap_d", pal["wrap"]), shade=0.72), H, sy=1.04, oy=lambda z: 0.004)
        if beard:
            bm = mann_mat(beard, shade=0.75, rim_amt=0.7)
            if short_beard:
                blob(name + "Beard", (0, -0.035, 0.045), (0.098, 0.085, 0.075), bm, H)
            else:
                blob(name + "Beard", (0, -0.05, 0.0), (0.09, 0.07, 0.16), bm, H)
        sm, _ = soft_glow("#2A140A", 0.0, name + "Shadow", power=1.2, alpha=0.45)
        self.shadow = card(name + "Shadow", 0.9 * scale, 0.5 * scale, (loc[0], loc[1], loc[2] + 0.01), sm, upright=False)

    place = Rig.place
    breathe = Rig.breathe
    stand_feet = None

    def talk(self, t0, t1, gain=1.0):
        """no mouth: the head lifts and dips with the voice, like someone speaking"""
        for fr in run(t0 - 0.2, t1 + 0.2, 2):
            on = t0 <= T(fr) <= t1
            e = min(1.0, env(fr) * gain) if on else 0.0
            self.nod.rotation_euler = (math.radians(-7 * e + 2.5 * math.sin(T(fr) * 3.1) * (1 if on else 0)), 0, 0)
            self.nod.keyframe_insert("rotation_euler", frame=L(fr))

    def arm(self, i, keys):
        pv = self.arms[i]
        sign = 1 if i == 0 else -1
        for t, deg in keys:
            pv.rotation_euler = (math.radians(-0.35 * deg), math.radians(deg * sign), 0)
            pv.keyframe_insert("rotation_euler", frame=L(q(t)))

    def head_keys(self, keys):
        base = self.head.location.copy()
        for t, dx, dz, tilt in keys:
            self.head.location = (base[0], base[1], base[2] + dz)
            self.head.rotation_euler = (math.radians(-dz * 600), math.radians(tilt), math.radians(-dx * 900))
            self.head.keyframe_insert("location", frame=L(q(t)))
            self.head.keyframe_insert("rotation_euler", frame=L(q(t)))
        self.head.location = base

    def walk(self, t0, t1, p0, p1, period=0.62):
        """walk toward body -Y (= root +X for a side figure): feet step, arms swing, a small bob and sway"""
        for fr in run(t0, t1):
            t = T(fr)
            u = (t - t0) / (t1 - t0)
            ph = 2 * math.pi * (t - t0) / period
            loc = lerp(p0, p1, u)
            self.place(fr, (loc[0], loc[1], loc[2] + 0.025 * abs(math.sin(ph))))
            for k, foot in enumerate(self.feet):
                sn = math.sin(ph + k * math.pi)
                foot.location = (foot.location[0], -0.12 - 0.16 * sn, 0.035 + max(0.0, 0.05 * math.cos(ph + k * math.pi)))
                foot.keyframe_insert("location", frame=L(fr))
            for k, pv in enumerate(self.arms):
                pv.rotation_euler = (math.radians(22 * math.sin(ph + k * math.pi)), math.radians(6 if k else -6), 0)
                pv.keyframe_insert("rotation_euler", frame=L(fr))
            self.body.rotation_euler.y = math.radians(2.5 * math.sin(ph))
            self.body.keyframe_insert("rotation_euler", frame=L(fr))

    def stand(self, fr_abs):
        for foot in self.feet:
            foot.location = (foot.location[0], -0.12, 0.035)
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
    piece(name + "Robe", robe, 0.0, R, man, rim=0.014)
    piece(name + "Fold", [(-0.80, 0.02), (-0.30, 0.10), (0.20, 0.14), (0.25, 0.10), (-0.30, 0.05), (-0.78, 0.0)], -0.004, RD, man)
    piece(name + "Belt", [(-0.10, 0.0), (-0.04, 0.0), (0.02, 0.30), (-0.05, 0.30)], -0.005, BE, man)
    piece(name + "NearFoot", arc(-0.98, 0.04, 0.09, 0.045, 0, 2 * math.pi)[:-1], -0.01, SA, man)
    piece(name + "Face", arc(0.78, 0.07, 0.09, 0.07, -math.pi * 0.9, math.pi * 0.2, 12) + [(0.74, 0.12)], -0.025, SD, man)
    piece(name + "Beard", [(0.70, 0.0), (0.87, 0.0), (0.89, 0.035), (0.81, 0.055), (0.72, 0.035)], -0.027, flat("#2B1A12"), man)
    piece(name + "Wrap", arc(0.70, 0.13, 0.17, 0.15, -0.2, math.pi * 1.05, 18) + [(0.56, 0.02), (0.66, 0.0)], -0.03, W, man, rim=0.012)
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


KILLER = dict(robe="#9E2430", robe_d="#7A1A24", wrap="#E6D3B3", wrap_d="#CDB690", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#3A2A22")
MONK = dict(robe="#1F2442", robe_d="#161A33", hood="#1F2442", wrap="#1F2442", skin="#A0704E", skin_d="#6E4A32", sandal="#2A2420", belt="#12142A")
SCHOLAR = dict(robe="#2F5596", robe_d="#24447A", wrap="#F2EEE6", wrap_d="#DCD5C8", skin="#7E5236", skin_d="#583822", sandal="#3A2A20", belt="#1E2E52")

# ================================================================ SET 1: the desert road (origin 0, 0, 0)
SAND, ROAD = "#C9955E", "#DDB07A"
ground_poly("Ground", [(-200, -70), (200, -70), (200, 260), (-200, 260)], 0, tex_mat(SAND, var=0.07, scale=0.12, grime=0.0, ripple=0.06, ripple_scale=0.35))
ground_poly("Road", [(-1.35, -70), (1.35, -70), (1.05, 30), (0.55, 160), (-0.55, 160), (-1.05, 30)], 0.004, tex_mat(ROAD, var=0.09, scale=0.6, grime=0.0, ripple=0.03, ripple_scale=0.8))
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
          windows=random.choice((0, 1, 2)), glow=random.random() < 0.35, shade=(1.0, 0.8, 1.1, 0.7, 0.9), ao=False)
# the monk's hut on a mound beside the road
card("Mound", 9, 2.2, (-9, 14, 0), soft_glow("#C08A55", 1.0, "Mound", power=0.5)[0], base=True)
hut = house("Hut", -9, 14.9, 3.2, 1.8, 2.4, "#B98F68", door="#2E1E12", windows=0)
hut.location.z = 0.5
wall_poly("HutWin", [(-0.3, 0), (0.3, 0), (0.3, 0.45), (-0.3, 0.45)], -0.01, flat("#FFD98A", strength=1.6), loc=(-8.4, 14, 1.7))
card("HutWinGlow", 2.0, 2.0, (-8.4, 13.95, 1.95), soft_glow("#FFC870", 1.2, "HutWinGlow", power=1.6, alpha=0.6)[0])
# air
dust = kit.motes(80, center=(0, 0, 1.4), spread=(12, 24, 2.8), size=0.011, color="#FFF0D0", strength=1.4, seed=5)
kit.key(dust, "location", [(L(1), (0.6, 0, 1.4)), (L(q(61)), (-8, 0.5, 1.6))], ease="linear")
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
K_STAND = Mann("KStand", (0.2, -8, 0), KILLER, view="front", turban=True, beard="#2B1A12", short_beard=True, turn=0)
K_WALK = Mann("KWalk", (0, -8, 0), KILLER, view="side", turban=True, beard="#2B1A12", short_beard=True, fixed_yaw=90)
LIE_AT = (-0.57, -0.52, 0.0)
K_LIE_M = Mann("KLie", LIE_AT, KILLER, view="side", turban=True, beard="#2B1A12", short_beard=True, fixed_yaw=45)
K_LIE_M.inner.rotation_euler = (0, math.radians(88), 0)
K_LIE_M.inner.location = (0, 0, 0.19)
K_LIE_M.arms[1].rotation_euler = (math.radians(-165), 0, 0)
K_LIE_M.arms[0].rotation_euler = (math.radians(-25), math.radians(-10), 0)
K_LIE_M.shadow.scale = (2.4, 1.6, 1)
K_LIE_M.shadow.location = (0.05, 0.1, 0.01)
K_LIE_M.shadow.rotation_euler = (0, 0, math.radians(45))
K_LIE = K_LIE_M.root
K_LIE["shadow"] = K_LIE_M.shadow.name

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
                                   (5.8, 30, 6.8, -1), (-4.8, 44, 5.4, 1), (8.0, -14, 6.0, -1), (-7.5, -20, 5.0, 1))):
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
close_set("road")

# ================================================================ SET 2: the monk's hut, inside (origin 300, 0, 0)
X2 = 300
for i in range(16):
    x = X2 - 4 + i * 0.5
    wall_poly(f"Plank{i}", [(0.012, 0), (0.488, 0), (0.488, 3.4), (0.012, 3.4)], 0, tex_mat("#5A3A22" if i % 2 else "#4E321D", var=0.12, scale=3.0, grime=0.3, grain=0.22, ripple_scale=1.6), loc=(x, 2.0, 0))
    wall_poly(f"PlankGap{i}", [(0, 0), (0.5, 0), (0.5, 3.4), (0, 3.4)], 0.01, flat("#1E120A"), loc=(x, 2.0, 0))
ground_poly("RoomFloor", [(X2 - 6, -4), (X2 + 6, -4), (X2 + 6, 2), (X2 - 6, 2)], 0, tex_mat("#3A2618", var=0.12, scale=2.0, grime=0.0, grain=0.2, ripple_scale=1.2))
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
room_dust = kit.motes(40, center=(X2 + 0.3, 0.8, 1.4), spread=(4, 2.5, 2.2), size=0.006, color="#FFD9A0", strength=1.2, seed=9)
K_ROOM = Mann("KRoom", (X2 - 1.1, 0.2, 0), KILLER, view="front", facing=1, turban=True, beard="#2B1A12", short_beard=True)
MONK_R = Mann("Monk", (X2 + 0.95, 1.0, -0.26), MONK, view="front", facing=-1, hood=True, beard="#E8E4DC")
close_set("room")

# ================================================================ SET 3: the scholar's house, the doorway and the bright street (origin 600, 0, 0)
X3 = 600
wall_poly("DoorWallL", [(-6, 0), (-0.7, 0), (-0.7, 3.6), (-6, 3.6)], 0, tex_mat("#2E1F16", var=0.14, scale=2.2, grime=0.3), loc=(X3, 3.0, 0))
wall_poly("DoorWallR", [(0.7, 0), (6, 0), (6, 3.6), (0.7, 3.6)], 0, tex_mat("#2E1F16", var=0.14, scale=2.2, grime=0.3), loc=(X3, 3.0, 0))
wall_poly("DoorLintel", [(-0.7, 2.45), (0.7, 2.45), (0.7, 3.6), (-0.7, 3.6)], 0, tex_mat("#2E1F16", var=0.14, scale=2.2, grime=0.3), loc=(X3, 3.0, 0))
wall_poly("DoorJamb", [(-0.78, 0), (-0.7, 0), (-0.7, 2.45), (-0.78, 2.45)], -0.01, flat("#4A3424"), loc=(X3, 3.0, 0))
wall_poly("DoorJambR", [(0.7, 0), (0.78, 0), (0.78, 2.45), (0.7, 2.45)], -0.01, flat("#4A3424"), loc=(X3, 3.0, 0))
leaf = wall_poly("DoorLeaf", [(0, 0), (1.25, 0), (1.25, 2.4), (0, 2.4)], 0, flat("#3E2A1C"), loc=(X3 - 0.7, 3.0, 0))
leaf.rotation_euler = (0, 0, math.radians(-115))
wall_poly("SideWall", [(-3, 0), (3, 0), (3, 3.6), (-3, 3.6)], 0, tex_mat("#2A1C12", var=0.14, scale=2.2, grime=0.3), loc=(X3 + 2.6, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("DoorCeiling", [(X3 - 6, -5), (X3 + 6, -5), (X3 + 6, 3.0), (X3 - 6, 3.0)], 3.4, flat("#22170F"))
for i in range(7):
    yb = -4.2 + i * 1.15
    ground_poly(f"DoorBeamWood{i}", [(X3 - 6, yb), (X3 + 6, yb), (X3 + 6, yb + 0.16), (X3 - 6, yb + 0.16)], 3.32, flat("#3A2818"))
wall_poly("SideWallL", [(-4, 0), (3, 0), (3, 3.6), (-4, 3.6)], 0, tex_mat("#2E1F14", var=0.14, scale=2.2, grime=0.3), loc=(X3 - 2.6, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("BackWall", [(-6, 0), (6, 0), (6, 3.6), (-6, 3.6)], 0, flat("#24180F"), loc=(X3, -5.0, 0))
ground_poly("DoorFloor", [(X3 - 6, -4), (X3 + 6, -4), (X3 + 6, 3), (X3 - 6, 3)], 0, tex_mat("#4A3422", var=0.1, scale=3.0, grime=0.0, brick=("#24170E", 1.6)))
card("FloorSpill", 2.2, 3.4, (X3 + 0.1, 1.4, 0.006), soft_glow("#FFE2B0", 1.1, "FloorSpill", power=1.2, alpha=0.6)[0], upright=False)
card("DoorBeam", 2.0, 3.0, (X3, 2.2, 1.3), soft_glow("#FFE9C4", 1.0, "DoorBeam", power=1.4, alpha=0.14)[0])
ground_poly("Street", [(X3 - 30, 3), (X3 + 30, 3), (X3 + 30, 80), (X3 - 30, 80)], 0, tex_mat("#EAD0A4", var=0.08, scale=0.5, grime=0.0, ripple=0.04, ripple_scale=0.6))
for i, (x, y, w, h, c) in enumerate(((-3.2, 9, 3.0, 4.2, "#EBD3AA"), (3.4, 10, 3.2, 3.6, "#F2DEBA"), (-2.6, 16, 2.6, 3.0, "#F5E4C6"), (2.8, 18, 2.8, 3.4, "#F3E0BE"))):
    house(f"StreetHouse{i}", X3 + x, y, w, 2.4, h, c, windows=2)
for x in (-1.0, 1.0):
    box(f"GatePost{x}", X3 + x - 0.18, 13.8, 0, X3 + x + 0.18, 14.2, 2.6, "#C9A57A")
box("GateTop", X3 - 1.3, 13.75, 2.5, X3 + 1.3, 14.25, 2.9, "#B8936A", grime=0.0)
card("StreetSky", 120, 60, (X3, 40, -2), vgrad_mat("StreetSky", "#FFF4DE", "#F8D9A8", 0.5), base=True)
card("StreetSun", 30, 30, (X3, 38, 9), soft_glow("#FFF6E4", 2.2, "StreetSun", power=1.2)[0])
for i, (x, y, h, ln) in enumerate(((-5.0, 13, 5.8, 1), (5.4, 21, 6.4, -1), (-1.8, 30, 6.8, 1))):
    palm(f"StreetPalm{i}", (X3 + x, y, 0), h, ln * 0.6)
door_dust = kit.motes(50, center=(X3, 1.8, 1.3), spread=(1.8, 2.5, 2.4), size=0.006, color="#FFF0D0", strength=1.6, seed=13)
K_DOOR = Mann("KDoor", (X3, 3.25, 0), KILLER, view="front", facing=1, turban=True, beard="#2B1A12", short_beard=True, turn=14)
SCH = Mann("Scholar", (X3 + 1.25, 0.9, 0), SCHOLAR, view="front", facing=-1, turban=True, beard="#EDEAE4")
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
    (0.00, "road", (0.5, -7.6, 4.6), (0.35, -6.3, 3.9), (0, 2.2, 0.9), (0, 1.8, 0.8), 35),
    (1.60, "road", (-0.9, -3.6, 2.7), (-0.7, -3.0, 2.4), (0.15, 0.7, 0.5), (0.15, 0.7, 0.5), 35),
    (3.00, "road", (2.6, -2.6, 0.9), (2.2, -2.15, 0.82), (-0.7, 1.1, 1.0), (-0.7, 1.1, 1.05), 35),
    (4.50, "road", (0.75, -11.6, 0.55), (0.5, -10.2, 0.75), (0.2, -8, 1.35), (0.2, -8, 1.4), 35),         # 99: he stands, backlit
    (6.55, "road", (3.0, -8.4, 1.1), (3.0, -6.6, 1.15), (0, -7.8, 1.0), (0, -6.0, 1.0), 35),           # walking, asking
    (8.10, "road", (10, -15, 9), (6.5, -11, 5.5), (0, -4.5, 0), (0, -4.5, 0), 35),                   # small on the long road
    (9.20, "road", (-3.0, 4.0, 1.6), (-4.5, 7.0, 2.0), (-9, 14, 1.8), (-9, 14, 1.8), 35),              # the monk's hut
    (10.25, "room", (0.4, -3.2, 1.45), (0.2, -2.8, 1.45), (-1.1, 0.2, 1.3), (-1.1, 0.2, 1.3), 35),     # I have killed 99
    (11.90, "room", (-0.75, -1.5, 1.58), (-0.8, -1.2, 1.58), (-1.1, 0.2, 1.5), (-1.1, 0.2, 1.5), 35),  # can I still repent?
    (13.30, "room", (0.2, -2.0, 1.2), (0.3, -1.7, 1.15), (0.85, 1.0, 1.0), (0.85, 1.0, 1.0), 35),      # the monk said
    (14.40, "room", (0.78, -0.55, 1.28), (0.8, -0.4, 1.28), (0.95, 1.0, 1.2), (0.95, 1.0, 1.2), 35),   # NO
    (15.00, "room", (0.32, -0.5, 0.98), (0.33, -0.36, 0.95), (0.25, 0.5, 1.02), (0.25, 0.5, 1.0), 35), # candle, shadow, out
    (17.50, "road", (2.4, -8.4, 0.75), (2.4, -7.1, 0.75), (0, -8.0, 1.0), (0, -6.7, 1.0), 35),         # still asking
    (18.60, "road", (1.3, -6.75, 0.28), (1.3, -6.05, 0.28), (0, -6.45, 0.22), (0, -5.85, 0.22), 35),   # feet
    (19.60, "door", (-0.6, -2.6, 1.3), (-0.4, -2.0, 1.3), (0, 3, 1.3), (0, 3, 1.3), 35),               # the scholar's doorway
    (20.80, "door", (-0.2, -1.4, 1.5), (0.0, -1.1, 1.5), (1.25, 0.9, 1.45), (1.25, 0.9, 1.45), 35),    # Yes
    (22.60, "door", (0.3, 0.5, 1.45), (0.25, 0.85, 1.45), (0, 3.25, 1.4), (0, 3.25, 1.42), 35),        # he listens
    (24.90, "door", (0.45, -0.6, 1.55), (0.55, -0.4, 1.55), (1.25, 0.9, 1.5), (1.2, 0.9, 1.5), 35),    # go to such and such a land
    (26.30, "road", (0.5, 37.0, 1.0), (0.3, 43.0, 2.3), (0, 70, 2.6), (0, 70, 2.6), 22),                           # the good land
    (29.00, "door", (0.7, -0.5, 1.5), (0.75, -0.3, 1.5), (1.25, 0.9, 1.5), (1.25, 0.9, 1.5), 35),      # never go back
    (31.60, "road", (0, -13, 1.2), (0, -19, 2.4), (0, -40, 3.0), (0, -40, 3.0), 35),                   # a land of evil
    (33.30, "road", (3.0, -3.6, 1.1), (3.0, -2.4, 1.1), (0, -3.0, 1.0), (0, -1.8, 1.0), 35),           # he set out
    (34.40, "road", (14, -3, 7), (13, -2, 6.5), (0, -0.5, 0.5), (0, -0.5, 0.5), 35),                   # halfway there
    (35.50, "road", (1.7, -1.4, 0.8), (1.5, -1.1, 0.75), (-0.5, -0.4, 0.75), (-0.3, -0.2, 0.4), 35),         # death came to him
    (36.10, "road", (1.2, -3.2, 2.6), (1.0, -2.7, 2.25), (0.1, 0.1, 0.2), (0.1, 0.1, 0.2), 35),        # FREEZE
    (37.24, "road", (2.6, -2.6, 0.9), (2.25, -2.2, 0.85), (-0.7, 1.1, 1.0), (-0.7, 1.1, 1.05), 35),    # angels of mercy
    (39.60, "road", (1.35, -0.75, 0.6), (1.2, -0.55, 0.52), (0.3, 0.35, 0.18), (0.3, 0.38, 0.18), 35),   # his heart
    (41.60, "road", (-2.6, -2.6, 0.9), (-2.25, -2.2, 0.85), (0.7, 1.1, 1.0), (0.7, 1.1, 1.05), 35),    # angels of punishment
    (43.50, "road", (0.4, -6.8, 4.2), (0.3, -5.9, 3.7), (0, 1.5, 0.6), (0, 1.5, 0.6), 35),             # never a good deed
    (45.40, "road", (0.2, -5.6, 0.6), (0.2, -5.0, 0.7), (0, 2.6, 3.6), (0, 2.6, 1.5), 35),             # an angel came
    (48.40, "map", (0, -1.4, 12.0), (0, -1.1, 10.8), (0, 0, 0), (0, 0, 0), 35),                         # measure
    (50.40, "map", (0.3, -0.9, 5.2), (0.3, -0.7, 4.5), (0, 0.2, 0), (0, 0.2, 0), 35),                  # whichever he is closer to
    (52.50, "map", (0, -1.6, 7.0), (0, -1.2, 6.0), (0, -0.2, 0), (0, -0.1, 0), 35),          # they measured
    (53.80, "map", (0.1, 0.2, 2.6), (0.1, 0.5, 1.9), (0.05, 1.0, 0), (0.05, 1.0, 0), 35),             # closer
    (55.60, "road", (1.6, -2.8, 1.3), (1.2, -2.2, 1.1), (-0.2, 0.5, 0.6), (-0.2, 0.5, 0.7), 35),       # mercy took him
    (56.95, "road", (0.8, -9.8, 5.8), (0.5, -7.6, 4.6), (0, 2.6, 1.0), (0, 2.2, 0.9), 35),             # what's stopping you (loops to frame 1)
]
END_T = 60.27
ORBIT = {8.10: 25, 22.60: 12, 26.30: -18, 34.40: 40, 37.24: 22, 41.60: -22, 43.50: 18, 55.60: 30, 56.95: -14}
HANDHELD = {10.25: 0.012, 11.90: 0.01, 13.30: 0.01, 14.40: 0.016, 15.00: 0.01, 35.50: 0.014}
SF = [q(s[0]) for s in SHOTS] + [q(END_T) + 1]
ORIG = {"road": R, "room": RM, "door": D, "map": MP}


def shot_at(fr):
    i = max(k for k in range(len(SHOTS)) if SF[k] <= fr)
    return i


for fr in range(A0, A1 + 1):
    i = shot_at(max(1, fr))
    t0, st, c0, c1, a0_, a1_, lens = SHOTS[i][:7]
    u = (fr - SF[i]) / max(1, SF[i + 1] - SF[i] - 1)
    e = 0.3 * smooth(u) + 0.7 * u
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
    hh = HANDHELD.get(t0, 0.0)
    if hh:
        tt = fr / FPS
        cp = (cp[0] + hh * (math.sin(tt * 2.3) + 0.5 * math.sin(tt * 5.1)), cp[1], cp[2] + hh * (math.sin(tt * 1.7 + 1) + 0.4 * math.sin(tt * 4.3)))
    CAM.location, AIM.location = cp, ap
    CAM.data.lens = lens
    DOF.focus_distance = max(0.3, math.dist(cp, ap) * 0.98)
    DOF.aperture_fstop = 3.2 if st == "map" else 1.8
    CAM.keyframe_insert("location", frame=L(fr))
    AIM.keyframe_insert("location", frame=L(fr))
    DOF.keyframe_insert("focus_distance", frame=L(fr))
    DOF.keyframe_insert("aperture_fstop", frame=L(fr))
for fc in kit._fcurves(CAM) + kit._fcurves(AIM) + kit._fcurves(CAM.data):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
kit.shake(CAM, 0.006, 6.0)

# ================================================================ acting (absolute seconds)
# killer standing on the road (99)
window(K_STAND.root, [(4.5, 6.55)]); window(K_STAND.shadow, [(4.5, 6.55)])
K_STAND.breathe(4.5, 6.6)
K_STAND.arm(0, [(4.5, 4), (6.5, 4)]); K_STAND.arm(1, [(4.5, 4), (6.5, 4)])
K_STAND.head_keys([(4.5, 0, 0, 0), (5.6, 0, -0.012, -4), (6.5, 0, -0.012, -4)])
# the walker: three walks, then the fall
window(K_WALK.root, [(6.55, 9.2), (17.5, 19.6), (33.3, 36.1)]); window(K_WALK.shadow, [(6.55, 9.2), (17.5, 19.6), (33.3, 36.1)])
K_WALK.walk(6.55, 9.2, (0, -7.8, 0), (0, -4.4, 0))
K_WALK.walk(17.5, 19.6, (0, -8.0, 0), (0, -5.6, 0))
K_WALK.walk(33.3, 35.55, (0, -3.6, 0), LIE_AT)
for fr in run(35.55, 36.1):                       # death came to him: he sinks and falls forward (no violence, no wound)
    u = smooth((T(fr) - 35.6) / 0.42)
    K_WALK.inner.rotation_euler = (0, math.radians(84 * u), 0)
    K_WALK.inner.keyframe_insert("rotation_euler", frame=L(fr))
    K_WALK.inner.keyframe_insert("location", frame=L(fr))
    K_WALK.near_arm.rotation_euler = (math.radians(-150 * u), 0, 0)
    K_WALK.root.rotation_euler = (0, 0, math.radians(90 - 45 * u))
    K_WALK.root.keyframe_insert("rotation_euler", frame=L(fr))
    K_WALK.inner.location = (0, 0, 0.19 * u)
    K_WALK.near_arm.keyframe_insert("rotation_euler", frame=L(fr))
K_WALK.stand(q(35.6))
# the fallen man: at the start, and from the moment he falls to the end
window(K_LIE, [(0, 4.5), (36.1, END_T)])
WIN[bpy.data.objects[K_LIE["shadow"]]] = [(0, 4.5), (36.1, END_T)]

# the monk's hut: the killer asks, the monk answers
K_ROOM.breathe(10.2, 15.1)
K_ROOM.talk(10.30, 13.30, gain=1.2)
K_ROOM.arm(0, [(10.25, 6), (11.9, 6), (12.45, 38), (13.3, 34)]); K_ROOM.arm(1, [(10.25, 6), (11.9, 6), (12.5, 44), (13.3, 40)])
K_ROOM.head_keys([(10.25, 0, 0, 0), (12.4, 0, 0.01, 4), (13.3, 0, 0.01, 4)])
MONK_R.breathe(10.2, 15.1)
MONK_R.talk(14.45, 14.95, gain=1.4)
for pv, sd in ((MONK_R.arms[0], 1), (MONK_R.arms[1], -1)):      # forearms resting forward on the table
    pv.rotation_euler = (math.radians(-20), math.radians(-3 * sd), 0)
    pv.keyframe_insert("rotation_euler", frame=L(q(10.25)))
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
SCH.arm(1, [(20.8, 14), (24.9, 14), (25.3, 82), (26.3, 80), (28.8, 22), (29.2, 22), (29.7, 62), (31.1, 58), (31.6, 16), (33.3, 16)])
SCH.arm(0, [(20.8, 12), (21.6, 12), (22.2, 34), (24.6, 30), (24.9, 12), (33.3, 12)])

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
