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


kit.setup(view="AgX", look="Medium High Contrast", bloom=0, motion_blur=0, world="#9FB4C8")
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
# left side houses (x <= -1.6): segments with different heights and finishes
for y0, y1, h, m in ((-16, -9.5, 3.4, PL), (-9.5, -5.0, 3.9, STN), (-5.0, -1.2, 3.2, PLY), (-1.2, 2.6, 3.7, WRN)):
    box(f"HouseL{y0}", -W - 4, y0, 0, -W, y1, h, m)
    for k in range(int((y1 - y0) / 0.7)):                       # roof beams poking out of the wall
        yy = y0 + 0.35 + k * 0.7
        box(f"VigaL{y0}_{k}", -W, yy - 0.06, h - 0.45, -W + 0.32, yy + 0.06, h - 0.33, WOOD)
# right side houses (x >= 1.6), broken by the alley at y -0.6..1.0
for y0, y1, h, m in ((-16, -8.0, 3.6, STN), (-8.0, -3.2, 3.3, PLR), (-3.2, -0.6, 3.8, PL), (1.0, 2.6, 3.5, PLY)):
    box(f"HouseR{y0}", W, y0, 0, W + 4, y1, h, m)
    for k in range(int((y1 - y0) / 0.7)):
        yy = y0 + 0.35 + k * 0.7
        box(f"VigaR{y0}_{k}", W - 0.32, yy - 0.06, h - 0.45, W, yy + 0.06, h - 0.33, WOOD)
# the end wall with the scholar's doorway (x -0.55..0.55, 2.25 high)
box("EndL", -W - 4, 2.6, 0, -0.55, 3.2, 3.6, PL)
box("EndR", 0.55, 2.6, 0, W + 4, 3.2, 3.6, PL)
box("EndTop", -0.55, 2.6, 2.25, 0.55, 3.2, 3.6, PL)
box("Lintel", -0.7, 2.55, 2.2, 0.7, 2.62, 2.36, WOOD)
box("DoorDark", -0.6, 3.15, 0, 0.6, 3.6, 2.3, flat_dark("#0E0A08"))
box("DoorLeaf", 0.5, 2.62, 0, 0.56, 3.5, 2.2, DOORW)
box("Step", -0.7, 2.25, 0, 0.7, 2.62, 0.12, pbr("large_sandstone_blocks", 1.0))
# the alley to the right: walls along it, open at the far end onto low hills
for x0, x1, h, m in ((W, 7.0, 3.4, WRN), (7.0, 12.0, 3.0, STN), (12.0, 16.0, 2.6, PL)):
    box(f"AlleyS{x0}", x0, -4.6, 0, x1, -0.6, h, m)
    box(f"AlleyN{x0}", x0, 1.0, 0, x1, 5.0, h + 0.3, PLY if m is PL else m)
box("AlleyDust", W, -0.6, 0.0, 40, 1.0, 0.003, pbr("sandy_gravel_02", 2.0, bump=0.6))
# low hills far beyond the alley's end
hills = pbr("dry_ground_rocks", 6.0)
for k, (cx, cy, r, hz) in enumerate(((34, -6, 10, 3.2), (40, 6, 12, 4.0), (30, 14, 8, 2.4))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(cx, cy, 0), segments=32, ring_count=16)
    ob = bpy.context.active_object
    ob.scale = (r, r, hz)
    ob.data.materials.append(hills)

# ================================================================ props (real 3D models)


def prop(mid, loc, rot=0.0, scale=1.0):
    p = os.path.join(ASSETS, "models", mid, mid + ".gltf")
    if not os.path.exists(p):
        print("KIT note: no model", mid)
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    root = kit.empty(loc, "Prop_" + mid)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.rotation_euler = (0, 0, math.radians(rot))
    root.scale = (scale,) * 3


prop("wooden_barrels_01", (-1.25, -3.8, 0), 20)
prop("wicker_basket_01", (-1.3, -2.6, 0), 0)
prop("ceramic_vase_01", (1.32, -1.6, 0), 0)
prop("ceramic_vase_03", (1.3, -2.1, 0), 40)
prop("wooden_crate_01", (1.2, -6.4, 0), 12)
prop("wooden_crate_02", (1.25, -7.0, 0), -8)
prop("planter_pot_clay", (-1.3, 1.9, 0), 0)
prop("wooden_bucket_01", (0.9, 2.2, 0), 0)
prop("antique_ceramic_vase_01", (-1.32, -8.6, 0), 0)
prop("wicker_basket_02", (5.0, 0.75, 0), 0)
prop("wooden_stool_01", (-1.2, 0.9, 0), 30)
prop("wild_rooibos_bush", (14.0, 0.8, 0), 0)
prop("searsia_lucida", (17.0, -0.4, 0), 0)

# ================================================================ sky: low golden sun straight down the alley (+X)
info = json.load(open(os.path.join(ASSETS, "analysis.json")))["hdris"]["citrus_orchard_road_puresky"]
rot = math.pi - 2 * math.pi * (info["sun_u"] - 0.5)          # turns the HDRI so its sun sits at +X
w = sc.world
w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
tc, mp, env = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ASSETS, "hdris", "citrus_orchard_road_puresky.hdr"), check_existing=True)
mp.inputs["Rotation"].default_value = (0, 0, rot)
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs["Vector"])
bgn, bg2, lp, mxs, out = (nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeBackground"), nt.nodes.new("ShaderNodeLightPath"),
                          nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputWorld"))
bgn.inputs["Strength"].default_value = 1.0
bg2.inputs["Strength"].default_value = 0.6
nt.links.new(env.outputs["Color"], bgn.inputs["Color"]); nt.links.new(env.outputs["Color"], bg2.inputs["Color"])
nt.links.new(lp.outputs["Is Camera Ray"], mxs.inputs[0]); nt.links.new(bgn.outputs[0], mxs.inputs[1]); nt.links.new(bg2.outputs[0], mxs.inputs[2])
nt.links.new(mxs.outputs[0], out.inputs["Surface"])
for attr, val in (("sun_threshold", 1e5), ("use_sun_shadow", False)):
    try:
        setattr(w, attr, val)
    except Exception:
        pass
# a warm key from the same direction as the HDRI sun, a little higher so it reaches over the low hills into the alley
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sc.collection.objects.link(sun)
sun.data.energy, sun.data.color, sun.data.angle = 4.2, kit.rgb("#FFC88A")[:3], math.radians(1.5)
SUN_AZ, SUN_EL = math.radians(a.get("az", 0.5, float)), math.radians(a.get("el", 10, float))   # direction TO the sun
sun.rotation_euler = Vector((math.cos(SUN_EL) * math.cos(SUN_AZ), math.cos(SUN_EL) * math.sin(SUN_AZ), math.sin(SUN_EL))).to_track_quat("Z", "Y").to_euler()
ee = sc.eevee
for attr, val in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True), ("use_fast_gi", True),
                  ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("fast_gi_distance", 3.0)):
    try:
        setattr(ee, attr, val)
    except Exception:
        pass

# ================================================================ timing (seconds)
T_STOP = T("stop", 4.0)          # he reaches the scholar
T_ASK0, T_ASK1 = T("ask0", 4.3), T("ask1", 6.6)
T_ANS0, T_ANS1 = T("ans0", 6.9), T("ans1", 11.4)
T_TURN = T("turn", 11.5)
T_END = TOTAL / FPS

# ================================================================ the men (12-view cards)
MAN_STOP = (0.0, 0.45)
SCH_POS = (0.0, 1.95)


import sys  # noqa: E402
sys.path.insert(0, os.path.join(SHOTS, "helpers"))
import sheetman  # noqa: E402


# ================================================================ the man's path
STEP_HZ = 1.85


def man_state(fr):
    """(pos, yaw, bob, roll) of the man in red at a frame"""
    t = (fr - 1) / FPS
    if t <= T_STOP:                                     # walking up the lane, easing to a stop
        u = t / T_STOP
        e = u * (2 - u) * 0.65 + u * 0.35               # mostly steady pace, slowing at the end
        e = min(1.0, e)
        y = -5.6 + (MAN_STOP[1] + 5.6) * e
        speed = max(0.0, 1 - smooth((t - (T_STOP - 0.6)) / 0.6))
        ph = t * STEP_HZ * math.pi * 2
        return (MAN_STOP[0], y), 90.0, 0.028 * abs(math.sin(ph / 2)) * speed, 1.3 * math.sin(ph / 2) * speed
    if t < T_TURN:                                      # standing before the scholar: a little breath and weight shift
        return MAN_STOP, 90.0, 0.004 * math.sin(t * 2.2), 0.3 * math.sin(t * 0.9)
    tt = t - T_TURN                                     # turns right (to +X) and walks into the alley's light
    yaw = 90.0 - 90.0 * smooth(tt / 0.55)
    walk = max(0.0, tt - 0.35)
    ramp = smooth(walk / 0.5)
    dist = 1.3 * max(0.0, walk - 0.25) * ramp if walk > 0 else 0.0
    dist = 1.3 * (walk - 0.25 + 0.25 * (1 - ramp)) if walk > 0.5 else 1.3 * 0.5 * walk * ramp
    x = MAN_STOP[0] + 0.25 * smooth(tt / 0.6) + max(0.0, dist)
    y = MAN_STOP[1] + (0.2 - MAN_STOP[1]) * smooth(tt / 0.8)
    ph = walk * STEP_HZ * math.pi * 2
    return (x, y), yaw, 0.028 * abs(math.sin(ph / 2)) * ramp, 1.3 * math.sin(ph / 2) * ramp


# ================================================================ the cameraman (POV): positions, aim, lens, focus
def hand(t, amp=1.0):
    """handheld drift: slow layered sines (deterministic), metres"""
    return (amp * (0.010 * math.sin(t * 1.3) + 0.006 * math.sin(t * 2.9 + 1.1) + 0.003 * math.sin(t * 6.1 + 0.4)),
            amp * (0.006 * math.sin(t * 1.1 + 2.0) + 0.004 * math.sin(t * 3.3)),
            amp * (0.008 * math.sin(t * 1.7 + 0.7) + 0.004 * math.sin(t * 4.3 + 2.2)))


def cam_state(fr):
    """(camera pos, aim point, lens, focus distance) at a frame"""
    t = (fr - 1) / FPS
    mp, _, _, _ = man_state(fr)
    head = (mp[0], mp[1], 1.5)
    sch = (SCH_POS[0], SCH_POS[1], 1.5)
    if t <= T_STOP:                                     # 1. walking right behind him (camera walks too)
        ph = t * STEP_HZ * math.pi * 2
        stepz = 0.016 * math.sin(ph)                    # the cameraman's own footsteps
        side = 0.010 * math.sin(ph / 2)
        pos = (mp[0] + 0.28 + side, mp[1] - 1.35, 1.63 + stepz)
        aim = (mp[0] + 0.05, mp[1] + 3.5, 1.38)
        lens, focus = 24.0, 1.4
        hz = hand(t, 1.0)
    elif t <= T_ANS0:                                   # 2. he stops; I step left for an over-the-shoulder, focus pulls to the scholar
        u = smoother((t - T_STOP) / 1.2)
        p_follow = (MAN_STOP[0] + 0.28, MAN_STOP[1] - 1.35, 1.63)
        p_ots = (-0.55, MAN_STOP[1] - 0.95, 1.6)
        pos = lerp(p_follow, p_ots, u)
        a_follow = (MAN_STOP[0] + 0.05, MAN_STOP[1] + 3.5, 1.38)
        aim = lerp(a_follow, sch, u)
        lens = 24.0 + 8.0 * u
        fu = smoother((t - (T_ASK0 + 0.5)) / 0.7)      # rack focus: his shoulder -> the scholar's face
        focus = 1.0 + (math.dist(p_ots, sch) - 1.0) * fu
        hz = hand(t, 0.8)
    elif t <= T_TURN:                                   # 3. the answer: a slow push past his shoulder onto the scholar
        u = smoother((t - T_ANS0) / (T_ANS1 - T_ANS0))
        p_ots = (-0.55, MAN_STOP[1] - 0.95, 1.6)
        p_in = (-0.42, MAN_STOP[1] - 0.15, 1.5)
        pos = lerp(p_ots, p_in, u)
        aim = lerp(sch, (sch[0], sch[1], 1.55), u)
        lens = 32.0 + 10.0 * u
        focus = math.dist(pos, sch)
        hz = hand(t, 0.6)
    else:                                               # 4. he turns away into the alley: whip pan after him, then I stop
        tt = t - T_TURN
        p_in = (-0.42, MAN_STOP[1] - 0.15, 1.5)
        step = smoother((tt - 1.1) / 1.0)               # I take one step after him... and stop
        pos = (p_in[0] + 0.45 * step, p_in[1] + 0.05 * step, 1.5 + 0.06 * step)
        wp = smoother((tt - 0.35) / 0.45)               # the whip pan
        aim_man = (mp[0] + 0.6, mp[1], 1.35 - 0.1 * smooth((tt - 1.0) / 2.0))
        aim = lerp((sch[0], sch[1], 1.55), aim_man, wp)
        lens = 42.0 - 14.0 * wp
        focus = math.dist(pos, (mp[0], mp[1], 1.2)) if wp > 0.5 else math.dist(pos, sch)
        hz = hand(t, 1.0 + 1.2 * math.exp(-max(0.0, tt - 0.8) * 3.0) * (tt > 0.6))   # the pan settles with a shake
    pos = (pos[0] + hz[0], pos[1] + hz[1], pos[2] + hz[2])
    aim = (aim[0] + hz[0] * 0.6, aim[1], aim[2] + hz[2] * 0.6)
    return pos, aim, lens, focus


CAM = kit.camera(loc=(0, -6, 1.6), look_at=(0, 0, 1.4), lens=24)
AIM = kit.aim(CAM)
CAM.data.sensor_fit = "VERTICAL"
CAM.data.sensor_height = 24.0
dof = kit.depth_of_field(CAM, focus=1.4, fstop=2.8)
CAMPOS = {}
FR0, FR1 = max(1, START - 1), min(TOTAL, START + N)
for fr in range(FR0, FR1 + 1):
    pos, aim, lens, focus = cam_state(fr)
    CAMPOS[fr] = pos
    CAM.location, AIM.location = pos, aim
    CAM.data.lens, dof.focus_distance = lens, focus
    CAM.keyframe_insert("location", frame=L(fr)); AIM.keyframe_insert("location", frame=L(fr))
    CAM.data.keyframe_insert("lens", frame=L(fr)); CAM.data.keyframe_insert("dof.focus_distance", frame=L(fr))

MAN = sheetman.SheetMan("Man", os.path.join(SHOTS, "characters", "cut12hd", "s1"), 1.78, CAM, L=L, sun=sun)
SCH = sheetman.SheetMan("Scholar", os.path.join(SHOTS, "characters", "cut12hd", "s3"), 1.74, CAM, L=L, sun=sun)
for fr in range(FR0, FR1 + 1):
    p, yw, bb, rl = man_state(fr)
    MAN.key(fr, p, yw, CAMPOS[fr], bb, rl)
    t = (fr - 1) / FPS
    talk = 0.006 * math.sin(t * 9.0) if T_ANS0 <= t <= T_ANS1 else 0.0       # small movement while he speaks
    SCH.key(fr, SCH_POS, -90.0, CAMPOS[fr], 0.004 * math.sin(t * 1.9) + abs(talk), 0.4 * math.sin(t * 0.8))

sheetman.sheet_lighting(sun)
sb.finish(bloom=0.12, vignette=0.28, grain=0.02, haze=0.25, haze_color="#F2D2A6", haze_start=6.0, haze_depth=60.0, paint=0)
