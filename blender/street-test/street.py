"""5-second style test: a white mannequin in a long robe and head wrap walks toward the camera down an ancient stone street
(the 'realistic 3D world, white faceless people' look). Humans: MPFB (CC0 MakeHuman assets) with the default rig.
--arg probe=1 renders a pose test instead (legs and arms at known angles) to check the bone axes."""
import importlib
import math
import random

import bpy
import blender_kit as kit
from mathutils import Matrix, Vector

a = kit.args()
END = a.frames
LEG_SIGN = float(a.get("legsign", "1"))
ARM_SIGN = float(a.get("armsign", "1"))
DOWN_SIGN = float(a.get("downsign", "-1"))
random.seed(4)

kit.setup(view="AgX", look="Medium High Contrast", motion_blur=0, bloom=0.15, world="#a9c3dc")
sc = bpy.context.scene
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")


def imp(name, key):
    import sys
    for m in list(sys.modules):
        if m.endswith(name):
            return getattr(importlib.import_module(m), key)


HS = imp("mpfb.services.humanservice", "HumanService")
HOP = imp("mpfb.entities.objectproperties", "HumanObjectProperties")
TS = imp("mpfb.services.targetservice", "TargetService")


# ------------------------------------------------------------------ materials
def pbr(name, color, rough=0.6, noise=0.0, scale=8.0, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = kit.rgb(color)
    bs.inputs["Roughness"].default_value = rough
    if noise or bump:
        tc = nt.nodes.new("ShaderNodeNewGeometry")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 8
        nt.links.new(tc.outputs["Position"], nz.inputs["Vector"])
        if noise:
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs["Factor"].default_value = noise
            mx.inputs[6].default_value = kit.rgb(color)
            gray = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(nz.outputs["Color"], gray.inputs[0])
            nt.links.new(gray.outputs[0], mx.inputs[7])
            nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
        if bump:
            b = nt.nodes.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            nt.links.new(nz.outputs["Fac"], b.inputs["Height"])
            nt.links.new(b.outputs["Normal"], bs.inputs["Normal"])
    return m


def paving():
    m = bpy.data.materials.new("Paving")
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = kit.rgb("#b9a585")
    br.inputs["Color2"].default_value = kit.rgb("#9c8a6c")
    br.inputs["Mortar"].default_value = kit.rgb("#5e5242")
    br.inputs["Mortar Size"].default_value = 0.03
    br.inputs["Brick Width"].default_value = 0.6
    br.inputs["Row Height"].default_value = 0.3
    nt.links.new(tc.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], bs.inputs["Base Color"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.35
    nt.links.new(br.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = 0.85
    return m


WHITE = pbr("Mannequin", "#e9e7e2", rough=0.55)
PLASTER = pbr("Plaster", "#d8c8a8", rough=0.9, noise=0.35, scale=3, bump=0.25)
PLASTER2 = pbr("Plaster2", "#cdb48e", rough=0.9, noise=0.4, scale=3, bump=0.25)
WOOD = pbr("Wood", "#5a3d26", rough=0.7, noise=0.3, scale=12, bump=0.2)
DARK = pbr("Window", "#1c1714", rough=0.9)


# ------------------------------------------------------------------ the street (along y, toward the camera at -y)
def box(name, size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name, o.scale = name, size
    o.data.materials.append(mat)
    return o


bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 10, 0))
g = bpy.context.object
g.scale = (60, 80, 1)
g.data.materials.append(paving())
for side in (-1, 1):
    y = -8.0
    while y < 40:
        w = random.uniform(4.5, 7.5)
        h = random.uniform(3.8, 6.5)
        d = 4.0
        x = side * (2.3 + d / 2 + random.uniform(0, 0.4))
        box("House", (d, w - 0.15, h), (x, y + w / 2, h / 2), PLASTER if random.random() < 0.6 else PLASTER2)
        box("Parapet", (d + 0.1, w - 0.1, 0.25), (x, y + w / 2, h + 0.12), PLASTER2)
        fx = x - side * d / 2
        for k in range(random.randint(1, 2)):
            wy = y + w * (0.25 + 0.5 * k) + random.uniform(-0.3, 0.3)
            box("Win", (0.1, 0.55, 0.75), (fx - side * 0.02, wy, h * 0.62), DARK)
        if random.random() < 0.6:
            box("Door", (0.12, 1.0, 2.1), (fx - side * 0.03, y + w * 0.5, 1.05), WOOD)
        for bx in range(3):                                   # roof beam ends poking out
            box("Beam", (0.5, 0.12, 0.12), (fx - side * 0.2, y + 0.5 + bx * (w - 1) / 2, h - 0.3), WOOD)
        y += w
# far end: a wall and hills so the street doesn't open onto nothing
box("FarWall", (12, 1, 7), (0, 42, 3.5), PLASTER2)

# sky + sun
w = sc.world
nt = w.node_tree
bg = nt.nodes["Background"]
try:
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(-145)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.45
except Exception as e:
    print("KIT note: no sky texture:", e)
sun = kit.light("SUN", (-6, 8, 9), (0, 0, 0), 4.2, "#fff1dc")
sun.data.angle = math.radians(1.5)
sun.data.use_shadow_jitter = False
sc.eevee.use_shadows = True
if hasattr(sc.eevee, "use_gtao"):
    sc.eevee.use_gtao = True


# ------------------------------------------------------------------ people
def human(gender=1.0, muscle=0.55, weight=0.5, height=0.55):
    h = HS.create_human()
    HOP.set_value("gender", gender, entity_reference=h)
    HOP.set_value("muscle", muscle, entity_reference=h)
    HOP.set_value("weight", weight, entity_reference=h)
    HOP.set_value("height", height, entity_reference=h)
    TS.reapply_macro_details(h)
    rig = HS.add_builtin_rig(h, "default")
    h.data.materials.clear()
    h.data.materials.append(WHITE)
    for p in h.data.polygons:
        p.material_index = 0
        p.use_smooth = True
    return h, rig


BODY_PARTS = ("head", "neck", "jaw", "eye", "tongue", "teeth", "finger", "metacarpal", "wrist", "foot", "toe", "special")


def robe(h, rig, color, puff=0.022, name="Robe"):
    """the body copied, head/hands/feet removed, pushed out along the normals; same armature and weights"""
    r = h.copy()
    r.data = h.data.copy()
    r.name = name
    bpy.context.collection.objects.link(r)
    bpy.context.view_layer.objects.active = r
    if r.data.shape_keys:                      # bake the body shape (height, muscle...) before cutting by height
        for o in bpy.context.selected_objects:
            o.select_set(False)
        r.select_set(True)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    me = r.data
    gi = {g.index: g.name for g in r.vertex_groups}
    M = rig.matrix_world
    neck_z = (M @ rig.data.bones["neck01"].head_local).z + 0.02
    wr = [(M @ rig.data.bones[f"wrist.{s}"].head_local, M @ rig.data.bones[f"lowerarm01.{s}"].head_local) for s in ("L", "R")]
    body_idx = {g.index for g in r.vertex_groups if g.name == "body"}
    drop = []
    for v in me.vertices:
        co = h.matrix_world @ v.co
        cut = co.z > neck_z or co.z < 0.16 or (body_idx and not any(gr.group in body_idx for gr in v.groups))
        for w, el in wr:
            if (co - el).dot((w - el).normalized()) > (w - el).length - 0.02 and (co - w).length < 0.35:
                cut = True
        if cut:
            drop.append(v.index)
    for v in []:
        best, bw = None, 0
        for gr in v.groups:
            if gi.get(gr.group, "") in ("body", "HelperGeometry") or gi.get(gr.group, "").startswith(("helper", "joint")):
                continue
            if gr.weight > bw:
                best, bw = gi.get(gr.group, ""), gr.weight
        in_body = any(gi.get(gr.group, "") == "body" for gr in v.groups)
        if not in_body or best is None or any(k in best for k in BODY_PARTS) or v.co.z < 0.16:
            drop.append(v.index)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(pbr(name + "Mat", color, rough=0.85, noise=0.25, scale=40, bump=0.15))
    for mod in list(r.modifiers):
        if mod.type != "ARMATURE":
            r.modifiers.remove(mod)
    d = r.modifiers.new("Puff", "DISPLACE")
    d.strength, d.mid_level = puff, 0.0
    bpy.context.view_layer.objects.active = r
    while r.modifiers[0].name != "Puff":
        bpy.ops.object.modifier_move_up(modifier="Puff")
    return r


def skirt(h, rig, color, top=1.02, bottom=0.12, r1=0.2, r2=0.34, name="Skirt"):
    """the long lower robe: a flared cone, its weights copied from the nearest body skin so it follows the legs"""
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r2, radius2=r1, depth=top - bottom, location=(0, 0.01, (top + bottom) / 2), end_fill_type="NOTHING")
    s = bpy.context.object
    s.name = name
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=8)
    bpy.ops.object.mode_set(mode="OBJECT")
    for v in s.data.vertices:                 # oval, a little deeper at the back
        v.co.x *= 1.05
        v.co.y *= 0.82
    for g in h.vertex_groups:
        s.vertex_groups.new(name=g.name)
    dt = s.modifiers.new("W", "DATA_TRANSFER")
    dt.object = h
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = s
    bpy.ops.object.modifier_apply(modifier="W")
    am = s.modifiers.new("Armature", "ARMATURE")
    am.object = rig
    s.parent = rig
    s.data.materials.append(pbr(name + "Mat", color, rough=0.85, noise=0.25, scale=40, bump=0.15))
    for p in s.data.polygons:
        p.use_smooth = True
    sol = s.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.01
    return s


def eye_band(h, rig):
    """series rule, no eyes: the face's own skin around the eye line, copied, pushed 4 mm out and coloured near-black.
    Same armature and weights as the body, so it stays on the face in every frame."""
    eb = [b for b in rig.data.bones if b.name in ("eye.L", "eye.R")]
    hb = rig.data.bones["head"]
    hz0, hz1 = (rig.matrix_world @ hb.head_local).z, (rig.matrix_world @ hb.tail_local).z
    ez = sum((rig.matrix_world @ b.head_local).z for b in eb) / len(eb) if eb else hz0 + 0.42 * (hz1 - hz0)
    r = h.copy()
    r.data = h.data.copy()
    r.name = "EyeBand"
    bpy.context.collection.objects.link(r)
    bpy.context.view_layer.objects.active = r
    if r.data.shape_keys:                      # bake the body shape (height, muscle...) before cutting by height
        for o in bpy.context.selected_objects:
            o.select_set(False)
        r.select_set(True)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    gi = {g.index: g.name for g in r.vertex_groups}
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(r.data)
    keep = set()
    for v in bm.verts:
        dv = r.data.vertices[v.index]
        if not any(gi.get(gr.group, "") == "body" for gr in dv.groups):
            continue
        co = h.matrix_world @ v.co
        if abs(co.z - ez) < 0.026 and co.z > hz0 and co.y < (rig.matrix_world @ hb.head_local).y - 0.035:
            keep.add(v.index)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.to_mesh(r.data)
    bm.free()
    r.data.materials.clear()
    r.data.materials.append(pbr("EyeShadow", "#0b0909", rough=1.0))
    for mod in list(r.modifiers):
        if mod.type != "ARMATURE":
            r.modifiers.remove(mod)
    d = r.modifiers.new("Puff", "DISPLACE")
    d.strength, d.mid_level = 0.004, 0.0
    bpy.context.view_layer.objects.active = r
    while r.modifiers[0].name != "Puff":
        bpy.ops.object.modifier_move_up(modifier="Puff")
    print("EYEBAND verts", len(r.data.vertices), "eye z", round(ez, 3))
    return r


def on_bone(obj, rig, bone):
    """parent an object to a bone, keeping where it is now"""
    mw = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.matrix_world = mw


def head_wrap(h, rig, color):
    hb = rig.pose.bones["head"]
    top = rig.matrix_world @ hb.tail
    base = rig.matrix_world @ hb.head
    c = base.lerp(top, 0.62)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.032, location=c + Vector((0, 0.005, 0.0)))
    t = bpy.context.object
    t.scale = (1.0, 1.12, 0.9)
    t.rotation_euler = (math.radians(-8), 0, 0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.1, location=c + Vector((0, 0.01, 0.03)))
    cap = bpy.context.object
    cap.scale = (0.95, 1.08, 0.75)
    mat = pbr("Wrap", color, rough=0.9, noise=0.2, scale=50, bump=0.2)
    for o in (t, cap):
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = True
        on_bone(o, rig, "head")


def sash(rig, color):
    sb = rig.pose.bones["spine05"]
    c = rig.matrix_world @ sb.head
    bpy.ops.mesh.primitive_torus_add(major_radius=0.16, minor_radius=0.035, location=c + Vector((0, 0.0, 0.03)))
    s = bpy.context.object
    s.scale = (1.05, 0.78, 1.0)
    s.data.materials.append(pbr("Sash", color, rough=0.8, noise=0.3, scale=30))
    on_bone(s, rig, "spine05")


AX = {}


def calibrate(rig):
    """find which local axis/sign lowers the upper arm and swings the thigh forward (-y), by trying them"""
    def tip(bone, child):
        bpy.context.view_layer.update()
        return rig.matrix_world @ rig.pose.bones[child].head
    for side in ("L", "R"):
        best = None
        for ax in range(3):
            for sg in (1, -1):
                pb = rig.pose.bones[f"upperarm01.{side}"]
                pb.rotation_mode = "XYZ"
                e = [0, 0, 0]
                e[ax] = math.radians(62 * sg)
                pb.rotation_euler = e
                z = tip(pb, f"lowerarm01.{side}").z
                if best is None or z < best[0]:
                    best = (z, ax, sg)
                pb.rotation_euler = (0, 0, 0)
        AX[f"arm.{side}"] = best[1:]
        best = None
        for ax in range(3):
            for sg in (1, -1):
                pb = rig.pose.bones[f"upperleg01.{side}"]
                pb.rotation_mode = "XYZ"
                e = [0, 0, 0]
                e[ax] = math.radians(25 * sg)
                pb.rotation_euler = e
                y = tip(pb, f"lowerleg01.{side}").y
                if best is None or y < best[0]:
                    best = (y, ax, sg)
                pb.rotation_euler = (0, 0, 0)
        AX[f"leg.{side}"] = best[1:]
    bpy.context.view_layer.update()
    print("AXES", AX)


def rot3(ax, deg, extra=None):
    r = [0.0, 0.0, 0.0]
    r[ax] += deg
    if extra:
        r[extra[0]] += extra[1]
    return r


def pose_key(rig, bone, rot, frame):
    pb = rig.pose.bones[bone]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = [math.radians(v) for v in rot]
    pb.keyframe_insert("rotation_euler", frame=frame)


def arms_down(rig, frame, swing=0.0):
    for side, s in (("L", 1), ("R", -1)):
        # measured on the default rig: local Z lowers the arm from the A-pose to the side (L -, R +), local X swings it
        pose_key(rig, f"upperarm01.{side}", (-swing, 0, -40 * s), frame)
        pose_key(rig, f"lowerarm01.{side}", (-12, 0, 0), frame)


def walk(rig, start, end, period=30, step=0.6):
    """procedural walk on the default rig: thighs swing, knees bend on the forward swing, arms swing opposite"""
    for f in range(start, end + 1, 2):
        ph = 2 * math.pi * (f - start) / period
        for side, o in (("L", 0), ("R", math.pi)):
            p = ph + o
            lax, lsg = AX[f"leg.{side}"]
            pose_key(rig, f"upperleg01.{side}", rot3(lax, lsg * 21 * math.sin(p)), f)
            pose_key(rig, f"lowerleg01.{side}", rot3(lax, -lsg * (6 + 34 * max(0.0, math.sin(p + 1.4)))), f)
            pose_key(rig, f"foot.{side}", rot3(lax, lsg * 10 * math.sin(p - 0.8)), f)
        arms_down(rig, f, swing=16 * math.sin(ph))
        pose_key(rig, "spine03", (0, 3 * math.sin(ph), 0), f)
        rig.location.z = -0.02 * abs(math.cos(ph))
        rig.keyframe_insert("location", index=2, frame=f)


def stand(rig, frame, look=0):
    arms_down(rig, frame)
    pose_key(rig, "neck01", (0, look, 0), frame)


hero, hrig = human(gender=1.0, muscle=0.6, height=0.6)
eye_band(hero, hrig)
robe(hero, hrig, "#2f4c7a", name="Robe")
skirt(hero, hrig, "#2f4c7a", name="Skirt")
head_wrap(hero, hrig, "#efeadf")
sash(hrig, "#6d4a2c")

calibrate(hrig)
extras = []
for (x, y, robe_c, wrap_c, look) in ((-1.55, 3.2, "#6b5a45", "#cbb896", 25), (1.5, 5.5, "#55603f", "#8c7a5e", -30)):
    hh, rr = human(gender=1.0, muscle=0.5, weight=0.6, height=0.5)
    eye_band(hh, rr)
    robe(hh, rr, robe_c, name="RobeX")
    skirt(hh, rr, robe_c, name="SkirtX")
    head_wrap(hh, rr, wrap_c)
    rr.location = (x, y, 0)
    rr.rotation_euler = (0, 0, math.radians(-25 if x < 0 else 25))
    extras.append(rr)

# the hero faces the camera (-y) and walks toward it
hrig.rotation_euler = (0, 0, 0)
SPEED = 1.2 / 30                                         # m per frame (0.6 m steps, a step every 15 frames)
if a.get("probe"):
    hrig.location = (0, 0, 0)
    lax, lsg = AX["leg.L"]
    pose_key(hrig, "upperleg01.L", rot3(lax, lsg * 25), 1)
    pose_key(hrig, "lowerleg01.L", rot3(lax, -lsg * 30), 1)
    arms_down(hrig, 1, swing=20)
    if a.get("probe") == "side":
        for o in bpy.data.objects:
            if o.name.startswith(("Skirt", "Robe")):
                o.hide_render = True
    cam = kit.camera((1.9, 0.0, 1.0), (0, 0, 0.95), lens=30) if a.get("probe") == "side" else kit.camera((0.4, -2.2, 1.55), (0, 0, 1.45), lens=45)
else:
    kit.key(hrig, "location", [(1, (0, 6.0, 0)), (END, (0, 6.0 - SPEED * (END - 1), 0))], ease="linear")
    walk(hrig, 1, END)
    for rr in extras:
        stand(rr, 1, look=0)
        stand(rr, END, look=0)
    cam = kit.camera((0.35, 2.4, 1.45), (0.0, 6.0, 1.35), lens=32)
    kit.key(cam, "location", [(1, (0.35, 2.4, 1.45)), (END, (0.35, 2.4 - SPEED * (END - 1) * 0.92, 1.45))], ease="linear")
    kit.key(kit.aim(cam), "location", [(1, (0.0, 6.0, 1.3)), (END, (0.0, 6.0 - SPEED * (END - 1), 1.3))], ease="linear")
    kit.shake(cam, 0.006, 25)
for fc in kit._fcurves(hrig):
    for kp in fc.keyframe_points:
        if fc.data_path == "location":
            kp.interpolation = "LINEAR"
kit.post(bloom=0.15, vignette=0.3, grain=0.02)
