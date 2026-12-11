"""Story 6 (15 s, vertical): the man who killed a hundred, seen through the eyes of a cameraman who follows him.
POV handheld: follow from behind -> over-the-shoulder with a focus pull -> slow push-in on the scholar -> whip pan as the
man turns into a side alley full of evening light -> the camera stops and lets him go.
Characters: the 12-view Nano Banana sheets (shots/characters/cut12), one camera-facing card each.
Set: a narrow town lane in real surfaces (shots/assets), low golden sun down the alley."""
import json
import math
import os

import bpy
from mathutils import Vector
import blender_kit as kit
import style_blocks as sb

a = kit.args()
FPS, N = a.fps, a.frames
START = a.get("start", 1, int)
OFF = START - 1
HERE = os.path.dirname(os.path.abspath(a.get("env", "shots/s6-pov/env.json")))
SHOTS = os.path.join(HERE, "..")
ASSETS = os.path.join(SHOTS, "assets")
TOTAL = 450
TIMING = json.load(open(os.path.join(HERE, "timing.json"))) if os.path.exists(os.path.join(HERE, "timing.json")) else {}


def T(name, default):                    # beat times in seconds (from the voice timing once recorded)
    return float(TIMING.get(name, default))


def F(sec):
    return int(round(sec * FPS)) + 1


def L(fr):
    return fr - OFF


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def smoother(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def lerp(p, q, u):
    return tuple(x + (y - x) * u for x, y in zip(p, q))


kit.setup(view="AgX", look="Medium High Contrast", bloom=0, motion_blur=a.get("mb", 0.35, float), world="#9FB4C8")
sc = bpy.context.scene


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt


# ================================================================ real surfaces
_img = {}


def img(tid, mp, noncolor):
    for ext in ("jpg", "png"):
        p = os.path.join(ASSETS, "textures", tid, mp + "." + ext)
        if os.path.exists(p):
            if p not in _img:
                im = bpy.data.images.load(p, check_existing=True)
                if noncolor:
                    im.colorspace_settings.name = "Non-Color"
                _img[p] = im
            return _img[p]
    return None


_pbr = {}


def pbr(tid, tile=2.0, tint=None, bump=1.0):
    k = (tid, tile, tint, bump)
    if k in _pbr:
        return _pbr[k]
    m, nt = new_mat("Real_" + tid)
    Nn, Lk = nt.nodes, nt.links.new
    tc, mp = Nn.new("ShaderNodeTexCoord"), Nn.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tile,) * 3
    Lk(tc.outputs["Object"], mp.inputs["Vector"])
    bs, out = Nn.new("ShaderNodeBsdfPrincipled"), Nn.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])

    def tex(name, nc):
        im = img(tid, name, nc)
        if im is None:
            return None
        t = Nn.new("ShaderNodeTexImage")
        t.image, t.projection, t.projection_blend = im, "BOX", 0.25
        Lk(mp.outputs[0], t.inputs["Vector"])
        return t.outputs["Color"]
    c = tex("color", False)
    if tint:
        mx = Nn.new("ShaderNodeMix"); mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"; mx.inputs[0].default_value = 1.0
        Lk(c, mx.inputs[6]); mx.inputs[7].default_value = kit.rgb(tint); c = mx.outputs[2]
    ao = tex("ao", True)
    if ao is not None:
        mx = Nn.new("ShaderNodeMix"); mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"; mx.inputs[0].default_value = 0.85
        Lk(c, mx.inputs[6]); Lk(ao, mx.inputs[7]); c = mx.outputs[2]
    # big soft variation so long walls never look tiled
    nz = Nn.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.15
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    mr = Nn.new("ShaderNodeMapRange"); mr.inputs[3].default_value, mr.inputs[4].default_value = 0.8, 1.1
    Lk(nz.outputs["Fac"], mr.inputs[0])
    mm = Nn.new("ShaderNodeVectorMath"); mm.operation = "SCALE"
    Lk(c, mm.inputs[0]); Lk(mr.outputs[0], mm.inputs["Scale"]); c = mm.outputs[0]
    Lk(c, bs.inputs["Base Color"])
    r = tex("rough", True)
    if r is not None:
        Lk(r, bs.inputs["Roughness"])
    else:
        bs.inputs["Roughness"].default_value = 0.85
    n = tex("normal", True)
    if n is not None and bump:
        nm = Nn.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
        Lk(n, nm.inputs["Color"]); Lk(nm.outputs[0], bs.inputs["Normal"])
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.25
    _pbr[k] = m
    return m


def flat_dark(col):
    m, nt = new_mat("Dark")
    bs, o = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
    bs.inputs["Base Color"].default_value = kit.rgb(col); bs.inputs["Roughness"].default_value = 1.0
    nt.links.new(bs.outputs[0], o.inputs["Surface"])
    return m


def box(name, x0, y0, z0, x1, y1, z1, mat):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return sb.mesh_obj(name, v, f, mat)


# ================================================================ the town lane (runs along +Y), the scholar's door at its end,
# a side alley to the right (+X) at y -0.6..1.0 that opens onto the evening light
PL = pbr("clay_plaster", 2.0)
PLY = pbr("yellow_plaster", 2.0)
PLR = pbr("red_plaster_weathered", 2.0)
STN = pbr("rustic_stone_wall_02", 1.6)
WRN = pbr("clay_plaster", 2.2, tint="#E9CFA8")
WOOD = pbr("weathered_planks", 1.0)
DOORW = pbr("weathered_brown_planks", 0.9)
box("Ground", -40, -40, -0.1, 60, 40, 0.0, pbr("stony_dirt_path", 2.5))
box("LaneDust", -1.55, -16, 0.0, 1.55, 2.6, 0.003, pbr("sandy_gravel_02", 2.0, bump=0.6))
W = 1.6
BEAM = pbr("weathered_planks", 0.6, tint="#5A3E28")


def beam(name, x, y, z, out):
    """a round roof beam (viga) poking out of a wall by `out` metres (sign = direction along x)"""
    bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=abs(out) + 0.3, vertices=12,
                                        location=(x + out / 2 - (0.15 if out > 0 else -0.15), y, z), rotation=(0, math.pi / 2, 0))
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(BEAM)
    return ob


# left side houses (x <= -1.6): segments with different heights and finishes
for y0, y1, h, m in ((-16, -9.5, 3.4, PL), (-9.5, -5.0, 3.9, STN), (-5.0, -1.2, 3.2, PLY), (-1.2, 2.6, 3.7, WRN)):
    box(f"HouseL{y0}", -W - 4, y0, 0, -W, y1, h, m)
    for k in range(int((y1 - y0) / 0.8)):                       # roof beams poking out just under the parapet
        beam(f"VigaL{y0}_{k}", -W, y0 + 0.4 + k * 0.8, h - 0.5, 0.38)
# right side houses (x >= 1.6), broken by the alley at y -0.6..1.0
for y0, y1, h, m in ((-16, -8.0, 3.6, STN), (-8.0, -3.2, 3.3, PLR), (-3.2, -0.6, 3.8, PL), (1.0, 2.6, 3.5, PLY)):
    box(f"HouseR{y0}", W, y0, 0, W + 4, y1, h, m)
    for k in range(int((y1 - y0) / 0.8)):
        beam(f"VigaR{y0}_{k}", W, y0 + 0.4 + k * 0.8, h - 0.5, -0.38)
# the end wall with the scholar's doorway (x -0.55..0.55, 2.25 high), two small windows, an awning, a warm lamp-lit inside
box("EndL", -W - 4, 2.6, 0, -0.55, 3.2, 3.6, PL)
box("EndR", 0.55, 2.6, 0, W + 4, 3.2, 3.6, PL)
box("EndTop", -0.55, 2.6, 2.25, 0.55, 3.2, 3.6, PL)
box("Lintel", -0.7, 2.55, 2.2, 0.7, 2.62, 2.36, WOOD)
for nm, x0 in (("WinL", -1.38), ("WinR", 0.98)):
    box(nm, x0, 2.56, 1.55, x0 + 0.4, 2.62, 2.05, flat_dark("#120C08"))
    box(nm + "Sill", x0 - 0.06, 2.5, 1.5, x0 + 0.46, 2.62, 1.56, WOOD)
    box(nm + "Top", x0 - 0.06, 2.5, 2.05, x0 + 0.46, 2.62, 2.11, WOOD)
    for k in range(3):                                          # wooden bars
        xx = x0 + 0.1 + k * 0.1
        box(f"{nm}Bar{k}", xx - 0.012, 2.53, 1.56, xx + 0.012, 2.56, 2.05, WOOD)
box("Awning", -0.9, 2.0, 2.44, 0.9, 2.62, 2.49, WOOD)
for k, xx in enumerate((-0.82, 0.82)):
    box(f"AwnPost{k}", xx - 0.035, 2.03, 0.0, xx + 0.035, 2.1, 2.44, WOOD)
inside = new_mat("Inside")[0]                                    # a dim, lamp-warm room behind the door
nti = inside.node_tree
bsi, emi, adi, oi = (nti.nodes.new("ShaderNodeBsdfPrincipled"), nti.nodes.new("ShaderNodeEmission"),
                     nti.nodes.new("ShaderNodeAddShader"), nti.nodes.new("ShaderNodeOutputMaterial"))
bsi.inputs["Base Color"].default_value = kit.rgb("#3A2616")
emi.inputs["Color"].default_value = kit.rgb("#C07A3A"); emi.inputs["Strength"].default_value = 0.12
nti.links.new(bsi.outputs[0], adi.inputs[0]); nti.links.new(emi.outputs[0], adi.inputs[1]); nti.links.new(adi.outputs[0], oi.inputs["Surface"])
box("DoorDark", -0.6, 4.4, 0, 0.6, 4.5, 2.3, inside)
box("DoorSideL", -0.6, 3.2, 0, -0.55, 4.4, 2.3, inside)
box("DoorSideR", 0.55, 3.2, 0, 0.6, 4.4, 2.3, inside)
box("DoorCeil", -0.6, 3.2, 2.25, 0.6, 4.4, 2.3, inside)
leaf = box("DoorLeaf", 0.0, 0.0, 0.0, -0.06, 1.05, 2.18, DOORW)     # hinged on the right jamb, swung half open inwards
leaf.location, leaf.rotation_euler = (0.55, 2.66, 0.0), (0, 0, math.radians(38))
box("Step", -0.7, 2.25, 0, 0.7, 2.62, 0.12, pbr("large_sandstone_blocks", 1.0))
# the alley to the right: walls along it, open at the far end. A low courtyard wall (x 3.6..6.4) lets the evening sun
# pour a pool of light across the alley floor: that is where he walks to.
for x0, x1, h, m in ((W, 3.6, 3.4, WRN), (3.6, 6.4, 1.05, STN), (6.4, 12.0, 3.0, STN), (12.0, 16.0, 2.6, PL)):
    box(f"AlleyS{x0}", x0, -4.6, 0, x1, -0.6, h, m)
for x0, x1, h, m in ((W, 7.0, 3.7, PLY), (7.0, 12.0, 3.3, STN), (12.0, 16.0, 2.9, PLY)):
    box(f"AlleyN{x0}", x0, 1.0, 0, x1, 5.0, h, m)
box("Coping", 3.6, -0.75, 1.05, 6.4, -0.55, 1.12, pbr("large_sandstone_blocks", 1.0))
box("AlleyDust", W, -0.6, 0.0, 40, 1.0, 0.003, pbr("sandy_gravel_02", 2.0, bump=0.6))
box("Yard", 3.6, -4.6, 0.0, 6.4, -0.6, 0.003, pbr("sandy_gravel_02", 2.0, bump=0.6))
# soft desert hills far beyond the alley's end
hills = pbr("sandy_gravel_02", 40.0, tint="#D9B58A")
for k, (cx, cy, r, hz) in enumerate(((70, -14, 30, 5.0), (85, 16, 36, 7.0), (60, 30, 22, 3.6))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(cx, cy, 0), segments=48, ring_count=24)
    ob = bpy.context.active_object
    ob.scale = (r, r, hz)
    ob.data.materials.append(hills)
    bpy.ops.object.shade_smooth()

# ================================================================ props (real 3D models)


def prop(mid, loc, rot=0.0, scale=1.0, keep=None):
    """import a glTF model under one empty; `keep`: only the node names starting with it (others are deleted)"""
    p = os.path.join(ASSETS, "models", mid, mid + ".gltf")
    if not os.path.exists(p):
        print("KIT note: no model", mid)
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    if keep:
        for o in [o for o in new if o.type == "MESH" and not o.name.startswith(keep)]:
            bpy.data.objects.remove(o, do_unlink=True)
        new = [o for o in bpy.data.objects if o not in before]
    root = kit.empty(loc, "Prop_" + mid)
    for o in new:
        if o.parent is None:
            o.parent = root
            if keep:
                o.location = (0, 0, 0)
    root.rotation_euler = (0, 0, math.radians(rot))
    root.scale = (scale,) * 3


prop("wooden_barrels_01", (-1.2, -3.8, 0), 20, keep="wooden_barrels_01_barrel01")
prop("wicker_basket_01", (-1.3, -2.7, 0), 0)
prop("planter_pot_clay", (1.3, -1.7, 0), 0, 1.25)
prop("planter_pot_clay", (1.36, -2.3, 0), 40, 0.9)
prop("wooden_crate_01", (1.2, -6.4, 0), 12)
prop("wooden_crate_02", (1.25, -7.0, 0), -8)
prop("planter_pot_clay", (-1.25, 1.95, 0), 0)
prop("wooden_bucket_01", (1.05, 2.25, 0), 0)
prop("brass_pot_01", (-1.3, -8.6, 0), 0)
prop("wooden_lantern_01", (-0.98, 2.3, 0), 0)
prop("wicker_basket_02", (7.2, 0.75, 0), 0)
prop("wooden_stool_01", (-1.2, 0.9, 0), 30)
prop("searsia_lucida", (5.0, -2.4, 0), 0, 1.2)
prop("wild_rooibos_bush", (14.0, 0.8, 0), 0)
prop("searsia_lucida", (17.0, -0.4, 0), 0)

# ================================================================ light: a low warm evening sun from behind the cameraman
info = json.load(open(os.path.join(ASSETS, "analysis.json")))["hdris"]["citrus_orchard_road_puresky"]
SUN_AZ, SUN_EL = math.radians(a.get("az", -76, float)), math.radians(a.get("el", 19, float))   # direction TO the sun
rot = math.pi - 2 * math.pi * (info["sun_u"] - 0.5) + SUN_AZ    # turns the HDRI so its sun sits where the lamp is
w = sc.world
w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ASSETS, "hdris", "citrus_orchard_road_puresky.hdr"), check_existing=True)
mp.inputs["Rotation"].default_value = (0, 0, rot)
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs["Vector"])
warm = nt.nodes.new("ShaderNodeMix"); warm.data_type = "RGBA"; warm.blend_type = "MULTIPLY"
warm.inputs[0].default_value = 1.0; warm.inputs[7].default_value = kit.rgb("#FFD2A6")      # an evening sky for the eye
nt.links.new(env.outputs["Color"], warm.inputs[6])
bgn, bg2, lp, mxs, out = (nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeLightPath"),
                          nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputWorld"))
bgn.inputs["Strength"].default_value = 1.15
bg2.inputs["Strength"].default_value = 0.75
nt.links.new(warm.outputs[2], bgn.inputs["Color"]); nt.links.new(env.outputs["Color"], bg2.inputs["Color"])
nt.links.new(lp.outputs["Is Camera Ray"], mxs.inputs[0]); nt.links.new(bg2.outputs[0], mxs.inputs[1]); nt.links.new(bgn.outputs[0], mxs.inputs[2])
nt.links.new(mxs.outputs[0], out.inputs["Surface"])
for attr, val in (("sun_threshold", 1e5), ("use_sun_shadow", False)):
    try:
        setattr(w, attr, val)
    except Exception:
        pass
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sc.collection.objects.link(sun)
sun.data.energy, sun.data.color, sun.data.angle = 4.6, kit.rgb("#FFC184")[:3], math.radians(3.0)
sun.rotation_euler = Vector((math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL))).to_track_quat("Z", "Y").to_euler()
for attr, val in (("shadow_maximum_resolution", 0.0008), ("use_shadow_jitter", True), ("shadow_jitter_overblur", 10.0),
                  ("shadow_filter_radius", 2.0)):
    try:
        setattr(sun.data, attr, val)
    except Exception:
        pass
ee = sc.eevee
for attr, val in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True), ("use_fast_gi", True),
                  ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("fast_gi_distance", 3.0), ("shadow_resolution_scale", 1.0),
                  ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_shadow_jitter_viewport", True)):
    try:
        setattr(ee, attr, val)
    except Exception:
        pass

# ================================================================ timing (seconds)
T_STOP = T("stop", 4.0)          # he reaches the scholar
T_ASK0, T_ASK1 = T("ask0", 4.3), T("ask1", 6.6)
T_ANS0, T_ANS1 = T("ans0", 6.9), T("ans1", 11.2)
T_TURN = T("turn", 11.55)        # a short beat after the answer, then he turns
T_END = TOTAL / FPS

# ================================================================ the men (12-view cards)
MAN_STOP = (0.12, 0.45)
SCH_POS = (-0.05, 1.95)
MAN_YAW = math.degrees(math.atan2(SCH_POS[1] - MAN_STOP[1], SCH_POS[0] - MAN_STOP[0]))
SCH_YAW = -90.0


import sys  # noqa: E402
sys.path.insert(0, os.path.join(SHOTS, "helpers"))
import sheetman  # noqa: E402


# ================================================================ the man's path
STEP_HZ = 1.8
V_WALK, DECEL = 1.25, 0.9        # steady pace, easing to a stop over the last 0.9 s
V_EXIT = 1.45
WALK_LEN = V_WALK * (T_STOP - DECEL) + V_WALK * DECEL / 2
START_Y = MAN_STOP[1] - WALK_LEN


def approach(t):
    """(distance walked, speed 0..1, step phase) on the approach; t may be < 0 (he was already walking)"""
    if t <= T_STOP - DECEL:
        return V_WALK * t, 1.0, t * STEP_HZ * 2 * math.pi
    if t >= T_STOP:
        return WALK_LEN, 0.0, (T_STOP - DECEL / 2) * STEP_HZ * 2 * math.pi
    d = t - (T_STOP - DECEL)
    k = 1 - d / DECEL
    dist = V_WALK * (T_STOP - DECEL) + V_WALK * (d - d * d / (2 * DECEL))
    ph = ((T_STOP - DECEL) + d - d * d / (2 * DECEL)) * STEP_HZ * 2 * math.pi
    return dist, k, ph


def exit_walk(tt):
    """distance walked after the turn, speed 0..1, step phase"""
    w0 = 0.4
    if tt <= w0:
        return 0.0, 0.0, 0.0
    w = tt - w0
    ramp = 0.6
    if w < ramp:
        dist = V_EXIT * w * w / (2 * ramp)
        k = w / ramp
    else:
        dist = V_EXIT * (ramp / 2 + (w - ramp))
        k = 1.0
    return dist, k, dist / V_EXIT * STEP_HZ * 2 * math.pi * 1.05


def man_state(fr):
    """(pos, yaw, bob, roll, sway) of the man in red at a frame"""
    t = (fr - 1) / FPS
    if t <= T_STOP:
        dist, k, ph = approach(t)
        x = MAN_STOP[0] * smooth(dist / WALK_LEN)
        return (x, START_Y + dist), MAN_YAW, 0.0, 0.0, 0.0
    if t < T_TURN:                                      # standing before the scholar: breath, weight shift; he moves as he asks
        ask = smooth((t - T_ASK0) / 0.3) * (1 - smooth((t - T_ASK1) / 0.4))
        bob = 0.004 * math.sin(t * 2.2) + ask * 0.008 * abs(math.sin(t * 6.3))
        roll = 0.3 * math.sin(t * 0.9) + ask * 1.6 * math.sin(t * 2.6)
        return MAN_STOP, MAN_YAW, bob, roll, 0.004 * math.sin(t * 0.9)
    tt = t - T_TURN                                     # turns right (to +X) and walks off down the alley
    yaw = MAN_YAW - MAN_YAW * smoother(tt / 0.75)
    dist, k, ph = exit_walk(tt)
    x = MAN_STOP[0] + 0.15 * smooth(tt / 0.7) + dist
    y = MAN_STOP[1] + (0.2 - MAN_STOP[1]) * smooth(tt / 1.1)
    return (x, y), yaw, 0.0, 0.0, 0.0


# ================================================================ the cameraman (POV): one continuous move
def hand(t):
    """handheld drift: slow layered sines (deterministic), metres, ~1 cm at strength 1"""
    return Vector((0.010 * math.sin(t * 1.3) + 0.006 * math.sin(t * 2.9 + 1.1) + 0.003 * math.sin(t * 6.1 + 0.4),
                   0.006 * math.sin(t * 1.1 + 2.0) + 0.004 * math.sin(t * 3.3),
                   0.008 * math.sin(t * 1.7 + 0.7) + 0.004 * math.sin(t * 4.3 + 2.2)))


def man_xy(t):
    return man_state(int(round(t * FPS)) + 1)[0] if t >= 0 else (MAN_STOP[0] * 0, START_Y + V_WALK * t)


LAG = 0.3                                    # the cameraman follows a moment behind him
P_OTS = Vector((-0.4, -0.5, 1.70))           # over his left shoulder
P_IN = Vector((-0.4, -0.18, 1.67))           # pushed in on the answer (still ~0.9 m behind him)
A_OTS = Vector((-0.02, 1.95, 1.47))
A_IN = Vector((-0.04, 1.95, 1.53))
P_BACK = Vector((-0.8, -0.95, 1.66))         # he turns toward me: I give him room
P_MOUTH = Vector((0.45, -0.05, 1.63))        # then I follow to the alley mouth and stop


def follow_rig(t):
    mx, my = man_xy(t - LAG)
    _, _, phc = approach(t - 0.15)
    kc = 1.0 if t < T_STOP + 0.2 else max(0.0, 1 - (t - T_STOP - 0.2) / 0.6)
    pos = Vector((mx - 0.4 + 0.012 * math.sin(phc / 2) * kc, my - 1.45, 1.66 + 0.018 * math.sin(phc) * kc))
    aim = Vector((mx + 0.05, my + 3.5, 1.42))
    return pos, aim


def head(t, z=1.5):
    x, y = man_xy(t)
    return Vector((x, y, z))


def cam_state(fr):
    """(camera pos, aim point, lens, focus distance) at a frame"""
    t = (fr - 1) / FPS
    sch = Vector((SCH_POS[0], SCH_POS[1], 1.52))
    # ---- position and aim: follow -> over the shoulder -> push-in -> give room, pan with him, follow to the alley mouth
    fpos, faim = follow_rig(min(t, T_STOP + 1.5))
    u1 = smoother((t - (T_STOP - 0.5)) / 1.9)
    pos, aim = fpos.lerp(P_OTS, u1), faim.lerp(A_OTS, u1)
    u2 = smoother((t - T_ANS0) / (T_ANS1 - T_ANS0))
    pos, aim = pos.lerp(P_IN, u2), aim.lerp(A_IN, u2)
    lens = 24.0 + 4.0 * u1 + 6.0 * u2
    tt = t - T_TURN
    if tt > 0:
        back = smoother(tt / 0.9)
        fwd = smoother((tt - 1.0) / 1.7)
        pos = P_IN.lerp(P_BACK, back).lerp(P_MOUTH, fwd)
        stepping = math.sin(min(1.0, max(0.0, (tt - 1.0) / 1.7)) * math.pi)
        pos.z += 0.016 * math.sin((tt - 1.0) * 1.7 * 2 * math.pi) * stepping
        mx, my = man_xy(t - 0.1)
        tgt = Vector((mx + 0.9 * smooth((tt - 0.6) / 0.8), my, 1.42 - 0.12 * smooth((tt - 1.5) / 1.5)))
        pan = smoother((tt - 0.15) / 0.75)
        aim = A_IN.lerp(tgt, pan)
        lens = 34.0 - 7.0 * smoother((tt - 0.1) / 0.9) + 2.0 * smooth((tt - 2.4) / 1.0)
    # ---- handheld: strength blends between the phases (walking > standing still > the held push)
    s = 1.9 - 0.9 * smooth((t - T_STOP + 0.3) / 1.2) - 0.3 * smooth((t - T_ANS0) / 1.5)
    if tt > 0:
        s += 0.9 * smooth(tt / 0.5) * (1 - 0.5 * smooth((tt - 2.6) / 0.8))
    hz = hand(t) * s
    pos = pos + hz
    aim = aim + Vector((hz.x * 0.6, 0, hz.z * 0.6))
    # ---- focus measured along the lens axis: the man, racked to the scholar as he asks, back to the man as he leaves
    axis = (aim - pos).normalized()
    f_man = max(0.5, (head(t, 1.55) - pos).dot(axis))
    f_sch = max(0.5, (sch - pos).dot(axis))
    w = smoother((t - (T_ASK0 + 0.4)) / 0.8) * (1 - smoother((tt - 0.45) / 0.3)) if tt > 0 else smoother((t - (T_ASK0 + 0.4)) / 0.8)
    focus = f_man + (f_sch - f_man) * w
    return tuple(pos), tuple(aim), lens, focus


CAM = kit.camera(loc=(0, -6, 1.6), look_at=(0, 0, 1.4), lens=24)
AIM = kit.aim(CAM)
CAM.data.sensor_fit = "VERTICAL"
CAM.data.sensor_height = 24.0
dof = kit.depth_of_field(CAM, focus=1.4, fstop=2.8)
FR0, FR1 = max(1, START - 1), min(TOTAL, START + N)
WALK_DIR = a.get("walk", os.path.join(SHOTS, "characters", "cut12hd", "s1walk6"))      # the drawn walk cycle, seen from behind
MAN = sheetman.SheetMan("Man", os.path.join(SHOTS, "characters", "cut12hd", "s1"), 1.78, CAM, L=L, sun=sun, feet=True,
                        hold_fade=3, walk_dir=WALK_DIR)
MANS = [man_state(fr) for fr in range(1, TOTAL + 1)]
WALKER = sheetman.Walker(FPS, lat=0.1)
STEPS = WALKER.run([(m[0], m[1]) for m in MANS])     # footsteps: planted feet that step (timing for the drawn walk)
WT = sheetman.walk_track(WALKER.events, TOTAL)
CAMS = [cam_state(fr) for fr in range(1, TOTAL + 1)]
_back = []
for i, m in enumerate(MANS):                          # the drawn walk only where we see his back (within ~40 deg)
    u = sheetman._view_u(12, m[0], m[1], CAMS[i][0])
    _back.append(1.0 if abs(((u - 6 + 6) % 12) - 6) < 1.35 else 0.0)
BACK = [sum(_back[max(0, i - 2):i + 3]) / float(len(_back[max(0, i - 2):i + 3])) for i in range(TOTAL)]
_wj = json.load(open(os.path.join(WALK_DIR, "walk.json")))
_ph = [(k, fm["phase"]) for k, fm in enumerate(_wj["frames"]) if fm["phase"] >= 0]


def walk_frame(phase):
    return min(_ph, key=lambda kp: min(abs(kp[1] - phase), 1 - abs(kp[1] - phase)))[0]
SCH = sheetman.SheetMan("Scholar", os.path.join(SHOTS, "characters", "cut12hd", "s3"), 1.74, CAM, L=L, sun=sun)
for fr in range(1, FR1 + 1):                 # from frame 1 always, so the view switching agrees between chunks
    pos, aim, lens, focus = CAMS[fr - 1]
    wr = fr >= FR0
    if wr:
        CAM.location, AIM.location = pos, aim
        CAM.data.lens, dof.focus_distance = lens, focus
        CAM.keyframe_insert("location", frame=L(fr)); AIM.keyframe_insert("location", frame=L(fr))
        CAM.data.keyframe_insert("lens", frame=L(fr)); CAM.data.keyframe_insert("dof.focus_distance", frame=L(fr))
    p, yw, bb, rl, sw = MANS[fr - 1]
    st = STEPS[fr - 1]
    cs = -math.cos(math.radians(sheetman._view_u(12, p, yw, pos) * 30.0))   # his left/right -> screen left/right
    ww = WT[fr - 1][0] * BACK[fr - 1]
    MAN.key(fr, p, yw, pos, bb + st["bob"] * (1 - ww), rl + cs * st["roll"] * (1 - ww), write=wr,
            sway=(sw + cs * st["sway"]) * (1 - ww), feet=st["feet"], walk=(ww, walk_frame(WT[fr - 1][1])))
    t = (fr - 1) / FPS
    talk = smooth((t - T_ANS0) / 0.3) * (1 - smooth((t - T_ANS1) / 0.3))     # small movement while he speaks
    SCH.key(fr, SCH_POS, SCH_YAW, pos, 0.004 * math.sin(t * 1.9) + talk * 0.005 * abs(math.sin(t * 7.0)),
            0.4 * math.sin(t * 0.8) + talk * 0.9 * math.sin(t * 2.1), write=wr)

assert sheetman.finish_walks() > 0, "drawn-walk keys were not found to hold"
sheetman.sheet_lighting(sun)
sb.finish(bloom=0.16, vignette=0.3, grain=0.02, haze=0.3, haze_color="#F4CFA0", haze_start=7.0, haze_depth=55.0, paint=0)
