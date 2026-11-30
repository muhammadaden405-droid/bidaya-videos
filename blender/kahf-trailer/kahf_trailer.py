"""Companions of the Cave, 15-second trailer, PS2 style (low-poly MPFB people, flat shading, low resolution).
One shot per render: --arg shot=1..6 (frames: 60, 60, 75, 75, 75, 60), --size 540x960.
Rules kept: no eyes (a dark band on every face), mouths visible, the number of young men never countable
(overlapping, cut by the frame), main characters distinct from each other and from the muted crowd, no music."""
import math
import os
import random
import sys

import bpy
import blender_kit as kit
from mathutils import Vector

a = kit.args()
SHOT = int(a.get("shot", "1"))
END = a.frames
random.seed(10 + SHOT)
DUSK = SHOT in (3, 4)
kit.setup(view="AgX", look="Punchy", motion_blur=0, bloom=0.12, world=("#c9876a" if DUSK else "#7fa8d8"))
sc = bpy.context.scene
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else "/home/user/Blender Kit/shots/street-test")
sys.path.insert(0, "/home/user/Blender Kit/shots/street-test")
import kahf_lib as L  # noqa: E402  (needs kit.setup first: setup clears unused materials)

STONE = L.pbr("Stone", "#9a8f80", rough=0.9, noise=0.4, scale=4, bump=0.4)
ROCK = L.pbr("Rock", "#8a6f55", rough=0.95, noise=0.6, scale=2.5, bump=1.0)
DOG = L.pbr("Dog", "#b98a55", rough=0.85, noise=0.3, scale=30)
GREEN = L.pbr("Plant", "#4f6b2e", rough=0.9, noise=0.4, scale=8)

# ------------------------------------------------------------------ the four young men (from the owner's Flow character sheets)
YOUTH = {
    1: dict(height=0.55, muscle=0.55, weight=0.45, skin="#9a6a48", beard="short", robe="#24406e", wrap="#eee5cf", sash="#6d4a2c"),
    2: dict(height=0.72, muscle=0.85, weight=0.62, skin="#7a4e33", beard="full", robe="#4f5a2f", wrap="#8a6a45", sash="#5a4636"),
    3: dict(height=0.32, muscle=0.35, weight=0.35, skin="#a67550", beard="none", robe="#8a3f2a", wrap="#d8c59a", sash="#6b5233"),
    4: dict(height=0.6, muscle=0.5, weight=0.42, skin="#8e5e3e", beard="full", robe="#3a3c44", wrap="#55575e", sash="#26324f"),
}
CROWD = [("#6b5a45", "#cbb896", "#a67550"), ("#5c5247", "#8c7a5e", "#7a4e33"), ("#75644c", "#b7a37f", "#8e5e3e")]


def person(robe_c, wrap_c, skin, beard="full", height=0.5, muscle=0.5, weight=0.5, sash_c=None, satchel=False):
    h, rig = L.human(gender=1.0, muscle=muscle, weight=weight, height=height, skin=skin, hair="#17110d", beard_style=beard)
    L.eye_band(h, rig, color=skin, puff=0.007, smooth=14, name="EyeSkin")       # no eyes: the sockets smoothed into plain skin
    L.robe(h, rig, robe_c, name="Robe")
    L.skirt(h, rig, robe_c, name="Skirt")
    L.head_wrap(h, rig, wrap_c)
    if sash_c:
        L.sash(rig, sash_c)
    if satchel:
        sb = rig.pose.bones["spine05"]
        c = rig.matrix_world @ sb.head
        bpy.ops.mesh.primitive_cube_add(size=1, location=c + Vector((0.2, 0.02, -0.12)))
        bag = bpy.context.object
        bag.scale = (0.05, 0.16, 0.13)
        bag.data.materials.append(L.WOOD)
        L.on_bone(bag, rig, "spine05")
    return h, rig


def youth(n):
    y = YOUTH[n]
    return person(y["robe"], y["wrap"], y["skin"], y["beard"], y["height"], y["muscle"], y["weight"], y["sash"], y.get("satchel", False))[1]


AXS = {}


def calibrate_spine(rig):
    """which local axis/sign of spine03 bends the head forward (-y, the way the body faces)"""
    pb = rig.pose.bones["spine03"]
    pb.rotation_mode = "XYZ"
    best = None
    for ax in range(3):
        for sg in (1, -1):
            e = [0, 0, 0]
            e[ax] = math.radians(30 * sg)
            pb.rotation_euler = e
            bpy.context.view_layer.update()
            y = (rig.matrix_world @ rig.pose.bones["head"].head).y
            if best is None or y < best[0]:
                best = (y, ax, sg)
    pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    AXS["spine"] = best[1:]


def kneel(rig, frame, bow=0.0):
    """kneeling on the stone; bow 0 = upright on the knees, 1 = forehead to the ground"""
    for side in ("L", "R"):
        lax, lsg = L.AX[f"leg.{side}"]
        L.pose_key(rig, f"upperleg01.{side}", L.rot3(lax, lsg * (8 + 52 * bow)), frame)
        L.pose_key(rig, f"lowerleg01.{side}", L.rot3(lax, -lsg * (95 + 40 * bow)), frame)
    ax, sg = AXS["spine"]
    for b, k in (("spine03", 0.45), ("spine02", 0.35), ("spine01", 0.25)):
        L.pose_key(rig, b, L.rot3(ax, sg * 120 * k * bow), frame)
    L.pose_key(rig, "neck01", L.rot3(ax, sg * 15 * bow), frame)
    for side, s in (("L", 1), ("R", -1)):
        L.pose_key(rig, f"upperarm01.{side}", (55 * bow, 0, -40 * s), frame)
        L.pose_key(rig, f"lowerarm01.{side}", (10 * bow, 0, 0), frame)
    rig.location.z = -0.40 - 0.18 * bow
    rig.keyframe_insert("location", index=2, frame=frame)


def bake(rig, name):
    """freeze a posed person (all their meshes) into one static mesh, so a crowd can share it"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == rig or (o.find_armature() == rig))]
    meshes = []
    for o in parts:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        ob = bpy.data.objects.new(name + o.name, me)
        sc.collection.objects.link(ob)
        meshes.append(ob)
    for o in parts + [rig]:
        bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    j = bpy.context.object
    j.name = name
    for p in j.data.polygons:
        p.use_smooth = False
    return j


def crowd_variants(bow):
    out = []
    for i, (rc, wc, sk) in enumerate(CROWD):
        h, rig = person(rc, wc, sk, beard=("full", "short", "full")[i], height=0.45 + 0.1 * i, weight=0.5 + 0.08 * i)
        kneel(rig, 1, bow)
        sc.frame_set(1)
        out.append(bake(rig, f"Crowd{i}_{bow}"))
    return out


def crowd_grid(variants_up, variants_down, x0, x1, y0, y1, dx=0.8, dy=1.15, wave_from=0, wave_step=0, face_y=-1, clear=()):
    """a kneeling crowd; with wave_step each row switches from upright to bowed a little after the one in front"""
    rows = 0
    y = y0
    while y < y1:
        x = x0
        while x <= x1:
            k = random.randrange(len(variants_up or variants_down))
            jx, jy = random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12)
            if any((x - cx) ** 2 + (y - cy) ** 2 < r ** 2 for cx, cy, r in clear):     # keep space around the standing young men
                x += dx
                continue
            rz = math.radians(random.uniform(-8, 8) + (0 if face_y < 0 else 180))
            for vset, show_from, show_to in ((variants_up, 1, wave_from + rows * wave_step if wave_step else (0 if variants_down else 10 ** 6)),
                                            (variants_down, (wave_from + rows * wave_step) if wave_step else 1, 10 ** 6)):
                if not vset or show_to <= show_from:
                    continue
                o = vset[k].copy()
                sc.collection.objects.link(o)
                o.location = (x + jx, y + jy, 0)
                o.rotation_euler = (0, 0, rz)
                if show_from > 1:
                    o.hide_render = True
                    o.keyframe_insert("hide_render", frame=1)
                    o.hide_render = False
                    o.keyframe_insert("hide_render", frame=show_from)
                if show_to < 10 ** 6:
                    o.hide_render = False
                    o.keyframe_insert("hide_render", frame=1)
                    o.hide_render = True
                    o.keyframe_insert("hide_render", frame=show_to)
            x += dx
        y += dy
        rows += 1
    for vs in (variants_up, variants_down):
        for v in vs:
            v.hide_render = True
            v.location.z = -50


def idol(loc, scale=3.6):
    h, rig = L.human(gender=1.0, muscle=0.9, weight=0.6, height=0.7, skin="#9a8f80", beard_style="full")
    L.robe(h, rig, "#9a8f80", name="IdolRobe")
    L.skirt(h, rig, "#9a8f80", r2=0.42, name="IdolSkirt")
    L.head_wrap(h, rig, "#9a8f80")
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.parent == rig or o.find_armature() == rig):
            o.data.materials.clear()
            o.data.materials.append(STONE)
    L.arms_down(rig, 1)
    rig.scale = (scale, scale, scale)
    rig.location = loc
    L.box("Pedestal", (2.6, 2.6, 1.6), (loc[0], loc[1], 0.8), STONE)
    rig.location.z = 1.6
    return rig


def walk_away(rig, start, end, x, y0, speed=1.2 / 30):
    rig.rotation_euler = (0, 0, math.radians(180))
    kit.key(rig, "location", [(start, (x, y0, 0)), (end, (x, y0 + speed * (end - start), 0))], ease="linear")
    L.walk(rig, start, end)


def rocks(center, n, spread, size, mat=None):
    for i in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(center[0] + random.uniform(-spread[0], spread[0]),
                                                                              center[1] + random.uniform(-spread[1], spread[1]),
                                                                              center[2] + random.uniform(-spread[2], spread[2])))
        r = bpy.context.object
        r.scale = [size * random.uniform(0.6, 1.4) for _ in range(3)]
        r.rotation_euler = [random.uniform(0, 3) for _ in range(3)]
        r.data.materials.append(mat or ROCK)


def dog(loc, rz=0.0, lying=True):
    """a low-poly sandy dog; lying with its forelegs stretched out in front (al-Kahf 18:18)"""
    root = kit.empty((0, 0, 0), "Dog")
    parts = []

    def blob(p, s, prim="sphere"):
        if prim == "sphere":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1, location=p)
        elif prim == "cone":
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=1, depth=1, location=p)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1, depth=1, location=p)
        o = bpy.context.object
        o.scale = s
        o.data.materials.append(DOG)
        parts.append(o)
        return o
    z = 0.16 if lying else 0.42
    blob((0, 0.05, z), (0.13, 0.36, 0.13))                      # body, nose toward -y
    blob((0, -0.36, z + 0.12), (0.1, 0.12, 0.1))                # head
    blob((0, -0.48, z + 0.09), (0.045, 0.09, 0.045))            # snout
    for sx in (-0.06, 0.06):
        e = blob((sx, -0.34, z + 0.2), (0.022, 0.014, 0.045), "cone")
        if lying:
            blob((sx, -0.42, 0.05), (0.035, 0.22, 0.035), "cyl").rotation_euler = (math.radians(90), 0, 0)    # forelegs stretched
            blob((sx * 1.6, 0.3, 0.08), (0.05, 0.14, 0.06))     # folded hind legs
        else:
            blob((sx, -0.22, 0.2), (0.03, 0.03, 0.2), "cyl")
            blob((sx, 0.3, 0.2), (0.03, 0.03, 0.2), "cyl")
    blob((0, 0.45, z + 0.08), (0.025, 0.18, 0.025), "cyl").rotation_euler = (math.radians(60), 0, 0)          # tail
    bpy.context.view_layer.update()            # the leg rotations must be in matrix_world before joining
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    d = bpy.context.object
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    d.name = "DogBody"
    d.location = loc
    d.rotation_euler = (0, 0, rz)
    bpy.data.objects.remove(root, do_unlink=True)
    return d


def cliff(face_y, mouth_x=0.0):
    """a rock cliff face across the view with the dark cave mouth in it"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, face_y + 3, 4))
    c = bpy.context.object
    c.scale = (24, 6, 8)
    sub = c.modifiers.new("S", "SUBSURF")
    sub.levels = sub.render_levels = 3
    sub.subdivision_type = "SIMPLE"
    tex = bpy.data.textures.new("RockDisp", "CLOUDS")
    tex.noise_scale = 0.9
    dsp = c.modifiers.new("D", "DISPLACE")
    dsp.texture, dsp.strength = tex, 0.9
    c.data.materials.append(ROCK)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1, location=(mouth_x, face_y - 0.05, 1.25))
    m = bpy.context.object
    m.name = "CaveMouth"
    m.scale = (1.15, 0.5, 1.35)
    m.data.materials.append(L.pbr("CaveDark", "#050403", rough=1))
    rocks((0, face_y - 1.2, 0.3), 18, (7, 1.0, 0.2), 0.6)


def sun(dir_from, power=4.6, color="#ffd9a0"):
    s = kit.light("SUN", dir_from, (0, 0, 0), power, color)
    s.data.angle = math.radians(1.5)
    s.data.use_shadow_jitter = False
    return s



def cams(spec, end):
    """several camera angles in one render: each camera is bound to a timeline marker, with its own move and depth of field.
    spec: [(start, loc0, loc1, look0, look1, lens, focus_m, fstop), ...]"""
    for i, (at, l0, l1, k0, k1, lens, focus, fstop) in enumerate(spec):
        stop = spec[i + 1][0] - 1 if i + 1 < len(spec) else end
        c = kit.camera(l0, k0, lens=lens, name=f"Cam{i}")
        kit.key(c, "location", [(at, l0), (stop, l1)], ease="in_out")
        kit.key(kit.aim(c), "location", [(at, k0), (stop, k1)], ease="in_out")
        kit.depth_of_field(c, focus, fstop)
        kit.shake(c, 0.006, 22)
        m = sc.timeline_markers.new(f"cam{i}", frame=at)
        m.camera = c
    sc.camera = bpy.data.objects["Cam0"]


def haze(color, ys, width=14, height=14, alpha=0.1):
    """layered haze cards across the view: things further away fade into the air (depth)"""
    for y in ys:
        mat = bpy.data.materials.new(f"Haze{y}")
        mat.use_nodes = True
        nt = mat.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = kit.rgb(color)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        kit._blended(mat)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y, height / 2 - 0.5))
        o = bpy.context.object
        o.scale = (width, height, 1)
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.materials.append(mat)
        o.visible_shadow = False


def dust_near(center, n=60):
    kit.motes(count=n, center=center, spread=(3.0, 4.0, 2.0), size=0.007, color="#ffe9c8", strength=2.5)


# ======================================================================================== the shots
hero = None
if SHOT in (1, 2, 3):
    L.street(-8, 44, far=46)
    sun((-6, 8, 6) if not DUSK else (-8, 14, 2.2), 4.6 if not DUSK else 3.6, "#ffd9a0" if not DUSK else "#ff9a5a")

if SHOT == 1:
    # the crowd bows row by row toward the idol at the end of the street
    first = None
    idol((0, 34, 0))
    tmp_h, tmp_rig = L.human()
    L.calibrate(tmp_rig)
    calibrate_spine(tmp_rig)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == tmp_rig or o.find_armature() == tmp_rig)] + [tmp_rig]:
        bpy.data.objects.remove(o, do_unlink=True)
    up = crowd_variants(0.0)
    down = crowd_variants(1.0)
    crowd_grid(up, down, -1.8, 1.8, 10, 29, wave_from=8, wave_step=2, face_y=1)
    haze("#cfe0f0", (20, 27, 33), alpha=0.1)
    dust_near((0.3, 9, 1.5))
    cams([(1, (0.6, 3.0, 6.0), (0.4, 6.0, 4.4), (0, 24, 2.2), (0, 28, 3.0), 28, 18, 8.0),
          (21, (0.4, 11.0, 0.6), (0.2, 13.0, 0.7), (0, 30, 1.8), (0, 30, 2.6), 24, 6, 2.0),
          (41, (1.5, 26.5, 1.2), (1.2, 27.5, 1.4), (0, 34, 6.5), (0, 34, 7.6), 30, 9, 4.0)], END)

if SHOT == 2:
    # among the bowed crowd, one young man still standing; another further back, half hidden
    tmp_h, tmp_rig = L.human()
    L.calibrate(tmp_rig)
    calibrate_spine(tmp_rig)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == tmp_rig or o.find_armature() == tmp_rig)] + [tmp_rig]:
        bpy.data.objects.remove(o, do_unlink=True)
    down = crowd_variants(1.0)
    crowd_grid([], down, -2.0, 2.0, 6.5, 22, face_y=1, clear=((0.15, 9.0, 1.0), (-1.3, 14.5, 0.9), (0.2, 7.6, 0.9)))
    y1 = youth(1)
    y1.location = (0.15, 9.0, 0)
    y1.rotation_euler = (0, 0, math.radians(10))
    L.stand(y1, 1)
    L.stand(y1, END)
    y3 = youth(3)
    y3.location = (-1.3, 14.5, 0)
    y3.rotation_euler = (0, 0, math.radians(-15))
    L.stand(y3, 1)
    idol((0, 34, 0))
    haze("#cfe0f0", (20, 27, 33), alpha=0.1)
    dust_near((0.4, 7, 1.4))
    cams([(1, (1.2, 4.2, 0.7), (0.7, 6.0, 0.9), (0.15, 9, 1.3), (0.15, 9, 1.4), 35, 4.0, 2.2),
          (21, (0.9, 8.3, 1.62), (0.75, 8.5, 1.62), (0.15, 9, 1.62), (0.15, 9, 1.62), 55, 0.9, 2.0),
          (41, (0.3, 7.7, 0.45), (0.25, 7.95, 0.5), (0.15, 9.3, 2.0), (0.15, 9.3, 2.3), 24, 1.5, 2.8)], END)

if SHOT == 3:
    # dusk: they slip away down the street, backs to us, overlapping
    tmp_h, tmp_rig = L.human()
    L.calibrate(tmp_rig)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == tmp_rig or o.find_armature() == tmp_rig)] + [tmp_rig]:
        bpy.data.objects.remove(o, do_unlink=True)
    for n, (x, y, off) in zip((1, 2, 3, 4), ((-0.25, 6.0, 0), (0.45, 7.1, 7), (-0.75, 7.8, 13), (0.95, 5.6, 4))):
        r = youth(n)
        walk_away(r, 1 + off % 5, END, x, y)
    haze("#e8a070", (16, 24, 32), alpha=0.12)
    dust_near((0.2, 8, 1.2))
    cams([(1, (0.1, 2.6, 1.2), (0.1, 3.4, 1.25), (0.1, 9, 1.5), (0.1, 9.8, 1.5), 30, 4.5, 4.0),
          (26, (-1.9, 7.0, 0.45), (-1.9, 8.0, 0.45), (0.1, 7.6, 0.6), (0.1, 8.6, 0.6), 35, 2.0, 2.2),
          (51, (0.3, 13.5, 1.7), (0.3, 13.2, 1.7), (0.1, 8.8, 1.5), (0.1, 9.3, 1.5), 45, 4.3, 2.8)], END)

if SHOT == 4:
    # a rocky mountainside at dusk, the cave mouth; the young men climb into it, the dog follows
    w = sc.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value = kit.rgb("#e0946a")
    sun((-10, -4, 3.0), 4.8, "#ffb070")
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    bpy.context.object.data.materials.append(ROCK)
    cliff(6.6)
    tmp_h, tmp_rig = L.human()
    L.calibrate(tmp_rig)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == tmp_rig or o.find_armature() == tmp_rig)] + [tmp_rig]:
        bpy.data.objects.remove(o, do_unlink=True)
    for n, (x, y, off) in zip((2, 4, 1), ((0.3, 3.2, 0), (-0.5, 2.4, 6), (0.7, 1.8, 11))):
        r = youth(n)
        walk_away(r, 1 + off, END, x, y, speed=0.9 / 30)
    d = dog((0.0, 0.4, 0), rz=math.radians(180), lying=False)
    kit.key(d, "location", [(1, (0.0, 0.4, 0)), (END, (0.1, 0.4 + 0.9 / 30 * END, 0))], ease="linear")
    mouth = bpy.data.objects["CaveMouth"]                 # the last angle looks out from inside the mouth
    mouth.hide_render = False
    mouth.keyframe_insert("hide_render", frame=1)
    mouth.hide_render = True
    mouth.keyframe_insert("hide_render", frame=51)
    haze("#e8a070", (4.8,), width=20, alpha=0.06)
    dust_near((0.5, 1.0, 1.0))
    cams([(1, (1.6, -2.4, 0.7), (1.3, -1.8, 0.8), (0, 5, 1.5), (0, 5, 1.5), 24, 5, 5.0),
          (26, (0.9, 0.6, 0.25), (0.9, 1.5, 0.25), (0.1, 1.6, 0.3), (0.1, 2.5, 0.3), 35, 1.2, 2.0),
          (51, (0.1, 6.45, 1.1), (0.1, 6.4, 1.1), (0.3, 1.5, 1.2), (0.3, 1.5, 1.2), 24, 3.0, 3.5)], END)

if SHOT == 5:
    # inside the cave: the sleepers in the dark, the dog stretched at the entrance, sunlight sliding past them
    w = sc.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value = kit.rgb("#9a7550")
    w.inputs["Strength"].default_value = 0.75
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.object.data.materials.append(ROCK)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=5, location=(0, 0, 0))
    dome = bpy.context.object
    dome.scale = (1.0, 1.4, 0.62)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < -3.9 and f.calc_center_median().z < 2.6], context="FACES")
    bm.to_mesh(dome.data)
    bm.free()
    dome.data.materials.append(ROCK)
    dome.modifiers.new("T", "SOLIDIFY").thickness = 0.4
    tmp_h, tmp_rig = L.human()
    L.calibrate(tmp_rig)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and (o.parent == tmp_rig or o.find_armature() == tmp_rig)] + [tmp_rig]:
        bpy.data.objects.remove(o, do_unlink=True)
    for n, (x, y, rz, side) in zip((1, 3, 2, 4), ((-1.8, 0.9, 92, 1), (-0.6, 1.6, 85, -1), (0.6, 1.0, 95, 1), (1.8, 1.7, 88, -1))):
        r = youth(n)
        L.arms_down(r, 1)
        for sd in ("L", "R"):                                          # asleep on the side, knees drawn up a little
            lax, lsg = L.AX[f"leg.{sd}"]
            L.pose_key(r, f"upperleg01.{sd}", L.rot3(lax, lsg * 35), 1)
            L.pose_key(r, f"lowerleg01.{sd}", L.rot3(lax, -lsg * 45), 1)
        r.rotation_euler = (0, math.radians(90 * side), math.radians(rz))
        r.location = (x, y, 0.2)
    dog((0.2, -5.2, 0), rz=math.radians(180))
    fl = kit.light("SPOT", (0.5, -4.2, 2.3), (0.1, 1.2, 0.0), 1800, "#ffd59a", 2.0, "Shaft")
    fl.data.spot_size, fl.data.spot_blend = math.radians(28), 0.25
    fl.data.use_shadow_jitter = False
    rocks((0, 3.5, 0.3), 14, (4.2, 1.5, 0.2), 0.5)                     # fallen stones along the walls
    rocks((-4.0, 0, 0.3), 8, (0.6, 4, 0.3), 0.6)
    rocks((4.0, 0, 0.3), 8, (0.6, 4, 0.3), 0.6)

    sb = sun((0, -10, 3), 5.0, "#ffd9a0")
    con = sb.constraints[0]
    sb.constraints.remove(con)
    kit.key(sb, "rotation_euler", [(1, kit.rot(70, 0, -40)), (END, kit.rot(70, 0, 40))], ease="linear")
    dust_near((0.2, -1, 1.2), 80)
    cams([(1, (0.4, -1.4, 1.3), (0.1, -1.1, 1.2), (0.1, 2.0, 0.2), (0.1, 2.0, 0.2), 24, 2.4, 9.0),
          (26, (-0.6, -3.9, 0.45), (-0.5, -4.1, 0.42), (0.2, -5.25, 0.25), (0.2, -5.25, 0.25), 40, 1.5, 2.8),
          (51, (2.4, -0.6, 0.45), (2.3, -0.2, 0.45), (-0.8, 1.2, 0.2), (-0.8, 1.4, 0.2), 28, 2.6, 9.0)], END)

if SHOT == 6:
    # time-lapse at the cave mouth: day and night flash past, the sun wheels over, plants creep over the entrance
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    bpy.context.object.data.materials.append(ROCK)
    cliff(4.2)
    plants = []
    for i in range(26):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(random.uniform(-1.8, 1.8), random.uniform(3.6, 4.0), random.uniform(0.1, 2.8)))
        p = bpy.context.object
        p.data.materials.append(GREEN)
        s0 = random.uniform(0.15, 0.4)
        kit.key(p, "scale", [(1, (0.01, 0.01, 0.01)), (int(END * random.uniform(0.3, 0.9)), (s0, s0 * 0.6, s0))], ease="out")
    bg = sc.world.node_tree.nodes["Background"]
    keys = []
    for k, fr in enumerate(range(1, END + 1, 6)):
        keys.append((fr, kit.rgb("#7fa8d8" if k % 2 == 0 else "#2a3d6e")))
    kit.key(bg.inputs["Color"], "default_value", keys, ease="in_out")
    sb = sun((0, -6, 6), 4.6)
    sb.constraints.remove(sb.constraints[0])
    kit.key(sb, "rotation_euler", [(1, kit.rot(20, 0, -80)), (END, kit.rot(20, 0, 80 + 360 * 4))], ease="linear")
    kit.key(sb.data, "energy", [(fr, 4.6 if k % 2 == 0 else 1.1) for k, fr in enumerate(range(1, END + 1, 6))], ease="in_out")
    cams([(1, (0.5, -3.5, 1.2), (0.2, -2.6, 1.3), (0, 4.2, 1.4), (0, 4.2, 1.4), 30, 6.5, 6.0),
          (31, (1.5, -6, 2.5), (3, -14, 6), (0, 4, 2.5), (0, 4, 4), 24, 12, 8.0)], END)

kit.post(bloom=0.12, vignette=0.35, grain=0.02)
