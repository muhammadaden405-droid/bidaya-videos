"""Library for the PS2-style Blender shots (from the street test): a white mannequin in a long robe and head wrap walks toward the camera down an ancient stone street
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


WALLS = [pbr(f"Plaster{i}", c, rough=0.9, noise=0.35, scale=3, bump=0.25) for i, c in
         enumerate(("#d9a35f", "#c8714a", "#e3c48f", "#efe3c8", "#b9885a", "#d48a52"))]
PLASTER, PLASTER2 = WALLS[0], WALLS[2]
DOORS = [pbr(f"Door{i}", c, rough=0.7, noise=0.3, scale=12, bump=0.2) for i, c in enumerate(("#2f5f8a", "#3d7a74", "#5a3d26"))]
CLOTH = [pbr(f"Awning{i}", c, rough=0.9, noise=0.3, scale=20) for i, c in enumerate(("#b8372f", "#d9a43a", "#2e6aa6", "#e6dcc4"))]
POT = pbr("Pot", "#a85a35", rough=0.8, noise=0.3, scale=10)
WOOD = pbr("Wood", "#5a3d26", rough=0.7, noise=0.3, scale=12, bump=0.2)
DARK = pbr("Window", "#1c1714", rough=0.9)


def box(name, size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name, o.scale = name, size
    o.data.materials.append(mat)
    return o




def street(y0=-8.0, y1=40.0, far=42):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 10, 0))
    g = bpy.context.object
    g.scale = (60, 80, 1)
    g.data.materials.append(paving())
    for side in (-1, 1):
        y = y0
        while y < y1:
            w = random.uniform(4.5, 7.5)
            h = random.uniform(3.8, 6.5)
            d = 4.0
            x = side * (2.3 + d / 2 + random.uniform(0, 0.4))
            box("House", (d, w - 0.15, h), (x, y + w / 2, h / 2), random.choice(WALLS))
            box("Parapet", (d + 0.1, w - 0.1, 0.25), (x, y + w / 2, h + 0.12), PLASTER2)
            fx = x - side * d / 2
            for k in range(random.randint(1, 2)):
                wy = y + w * (0.25 + 0.5 * k) + random.uniform(-0.3, 0.3)
                box("Win", (0.1, 0.55, 0.75), (fx - side * 0.02, wy, h * 0.62), DARK)
            if random.random() < 0.75:
                box("Door", (0.12, 1.0, 2.1), (fx - side * 0.03, y + w * 0.5, 1.05), random.choice(DOORS))
            if random.random() < 0.55:                            # a cloth awning over the street side
                box("Hanging", (0.03, random.uniform(0.7, 1.1), random.uniform(1.2, 1.8)), (fx - side * 0.03, y + w * random.uniform(0.2, 0.8), random.uniform(2.2, 2.8)), random.choice(CLOTH))
            for k in range(random.randint(0, 2)):                 # clay pots by the walls
                bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=random.uniform(0.15, 0.25), depth=random.uniform(0.35, 0.6), location=(fx - side * 0.35, y + random.uniform(0.5, w - 0.5), 0.25))
                bpy.context.object.data.materials.append(POT)
            for bx in range(3):                                   # roof beam ends poking out
                box("Beam", (0.5, 0.12, 0.12), (fx - side * 0.2, y + 0.5 + bx * (w - 1) / 2, h - 0.3), WOOD)
            y += w
    # far end: a wall and hills so the street doesn't open onto nothing
    box("FarWall", (12, 1, 7), (0, far, 3.5), PLASTER2)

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
    sun = kit.light("SUN", (-6, 8, 6), (0, 0, 0), 4.6, "#ffd9a0")
    sun.data.angle = math.radians(1.5)
    sun.data.use_shadow_jitter = False
    sc.eevee.use_shadows = True
    if hasattr(sc.eevee, "use_gtao"):
        sc.eevee.use_gtao = True



# ------------------------------------------------------------------ people
def human(gender=1.0, muscle=0.55, weight=0.5, height=0.55, skin="#9a6a48", hair="#1d1510", beard_style="full"):
    h = HS.create_human()
    HOP.set_value("gender", gender, entity_reference=h)
    HOP.set_value("muscle", muscle, entity_reference=h)
    HOP.set_value("weight", weight, entity_reference=h)
    HOP.set_value("height", height, entity_reference=h)
    TS.reapply_macro_details(h)
    rig = HS.add_builtin_rig(h, "default")
    h.data.materials.clear()
    h.data.materials.append(pbr("Skin", skin, rough=0.6, noise=0.12, scale=60))
    for p in h.data.polygons:
        p.material_index = 0
        p.use_smooth = False                     # PS2: faceted, flat shaded
    dec = h.modifiers.new("PS2", "DECIMATE")
    dec.ratio = 0.22
    beard(h, rig, hair, beard_style)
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
        sh_x = abs((M @ rig.data.bones["upperarm01.L"].head_local).x) - 0.01
        cut = co.z > neck_z or co.z < 0.16 or (body_idx and not any(gr.group in body_idx for gr in v.groups)) or abs(co.x) < sh_x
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
    d.strength, d.mid_level = max(puff, 0.045), 0.0
    sm = r.modifiers.new("Loose", "SMOOTH")            # cloth hangs over the body: no chest or stomach shapes show
    sm.factor, sm.iterations = 1.0, 32
    r.modifiers.new("PS2", "DECIMATE").ratio = 0.3
    for p in me.polygons:
        p.use_smooth = False
    bpy.context.view_layer.objects.active = r
    while r.modifiers[0].name != "Puff":
        bpy.ops.object.modifier_move_up(modifier="Puff")
    while r.modifiers[1].name != "Loose":
        bpy.ops.object.modifier_move_up(modifier="Loose")
    tunic(h, rig, me.materials[0])
    nb = rig.data.bones["neck01"]                      # a cloth collar hides the cut edge at the neck
    nc = rig.matrix_world @ nb.head_local
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.03, major_segments=16, minor_segments=6, location=nc + Vector((0, 0.005, 0.01)))
    col = bpy.context.object
    col.scale = (1.0, 0.9, 0.8)
    col.data.materials.append(me.materials[0])
    on_bone(col, rig, "neck01")
    return r


def tunic(h, rig, mat):
    """the robe over the chest and back: a plain tapered garment from the shoulders to below the waist, its weights
    copied from the nearest body skin (so it bends with the spine), loose enough that no anatomy shows"""
    M = rig.matrix_world
    neck_z = (M @ rig.data.bones["neck01"].head_local).z
    sh = abs((M @ rig.data.bones["upperarm01.L"].head_local).x)
    top, bottom = neck_z + 0.01, 0.92
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.27, radius2=sh * 1.12, depth=top - bottom, location=(0, 0.0, (top + bottom) / 2), end_fill_type="NOTHING")
    t = bpy.context.object
    t.name = "Tunic"
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=6)
    bpy.ops.object.mode_set(mode="OBJECT")
    for v in t.data.vertices:
        v.co.y *= 0.8                               # a little flatter front to back, still loose over the chest
        k = (v.co.z + (top - bottom) / 2) / (top - bottom)
        if k > 0.86:                                # round the shoulders in toward the neck
            v.co.x *= 1 - (k - 0.86) * 2.4
            v.co.y *= 1 - (k - 0.86) * 1.6
    for g in h.vertex_groups:
        t.vertex_groups.new(name=g.name)
    dt = t.modifiers.new("W", "DATA_TRANSFER")
    dt.object = h
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = t
    bpy.ops.object.modifier_apply(modifier="W")
    am = t.modifiers.new("Armature", "ARMATURE")
    am.object = rig
    t.parent = rig
    t.data.materials.append(mat)
    t.modifiers.new("Thick", "SOLIDIFY").thickness = 0.01
    for p in t.data.polygons:
        p.use_smooth = False
    return t


def skirt(h, rig, color, top=1.02, bottom=0.12, r1=0.2, r2=0.40, name="Skirt"):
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
    # one piece of cloth: each hem point follows both legs equally, so the skirt sways instead of splitting into trousers
    vg = {g.name: g for g in s.vertex_groups}
    pairs = [(n, n[:-2] + ".R") for n in vg if n.endswith(".L") and n[:-2] + ".R" in vg and ("leg" in n or "foot" in n or "pelvis" in n)]
    for v in s.data.vertices:
        for a_, b_ in pairs:
            wa = wb = 0.0
            try:
                wa = vg[a_].weight(v.index)
            except RuntimeError:
                pass
            try:
                wb = vg[b_].weight(v.index)
            except RuntimeError:
                pass
            if wa or wb:
                m = (wa + wb) / 2
                vg[a_].add([v.index], m, "REPLACE")
                vg[b_].add([v.index], m, "REPLACE")
    am = s.modifiers.new("Armature", "ARMATURE")
    am.object = rig
    s.parent = rig
    s.data.materials.append(pbr(name + "Mat", color, rough=0.85, noise=0.25, scale=40, bump=0.15))
    for p in s.data.polygons:
        p.use_smooth = True
    sol = s.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.01
    s.modifiers.new("PS2", "DECIMATE").ratio = 0.35
    for p in s.data.polygons:
        p.use_smooth = False
    return s


def eye_band(h, rig, color="#0b0909", puff=0.004, smooth=0, name="EyeBand"):
    """series rule, no eyes: the face's own skin around the eye line, copied, pushed 4 mm out and coloured near-black.
    Same armature and weights as the body, so it stays on the face in every frame."""
    eb = [b for b in rig.data.bones if b.name in ("eye.L", "eye.R")]
    hb = rig.data.bones["head"]
    hz0, hz1 = (rig.matrix_world @ hb.head_local).z, (rig.matrix_world @ hb.tail_local).z
    ez = sum((rig.matrix_world @ b.head_local).z for b in eb) / len(eb) if eb else hz0 + 0.42 * (hz1 - hz0)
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
        if abs(co.z - ez) < (0.026 if not smooth else 0.032) and co.z > hz0 and co.y < (rig.matrix_world @ hb.head_local).y - 0.035:
            keep.add(v.index)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    if smooth:                                 # no eyes: iron the eyelids and sockets flat, keep the patch's edge in place
        inner = [v for v in bm.verts if not v.is_boundary]
        for _ in range(smooth):
            bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(r.data)
    bm.free()
    r.data.materials.clear()
    r.data.materials.append(pbr("EyeShadow", color, rough=1.0) if not smooth else pbr("EyeSkin", color, rough=0.6, noise=0.12, scale=60))
    for p in r.data.polygons:
        p.use_smooth = False
    for mod in list(r.modifiers):
        if mod.type != "ARMATURE":
            r.modifiers.remove(mod)
    d = r.modifiers.new("Puff", "DISPLACE")
    d.strength, d.mid_level = puff, 0.0
    bpy.context.view_layer.objects.active = r
    while r.modifiers[0].name != "Puff":
        bpy.ops.object.modifier_move_up(modifier="Puff")
    print("EYEBAND verts", len(r.data.vertices), "eye z", round(ez, 3))
    return r


def beard(h, rig, color, style="full"):
    """dark hair and a short beard cut from the head's own skin (jaw below the mouth, sideburns, back of the head)"""
    hb = rig.data.bones["head"]
    M = rig.matrix_world
    hz0, hz1 = (M @ hb.head_local).z, (M @ hb.tail_local).z
    eb = [b for b in rig.data.bones if b.name in ("eye.L", "eye.R")]
    ez = sum((M @ b.head_local).z for b in eb) / len(eb) if eb else hz0 + 0.42 * (hz1 - hz0)
    cy = (M @ hb.head_local).y
    mz = ez - 0.072                             # mouth line
    r = h.copy()
    r.data = h.data.copy()
    r.name = "Hair"
    bpy.context.collection.objects.link(r)
    bpy.context.view_layer.objects.active = r
    for o in bpy.context.selected_objects:
        o.select_set(False)
    r.select_set(True)
    if r.data.shape_keys:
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
        if co.z < hz0 - 0.02 or co.z > ez + 0.06:
            continue
        front = co.y < cy - 0.03
        jaw = style != "none" and co.z < mz - (0.012 if style == "full" else 0.03) and co.z > hz0 - (0.02 if style == "full" else -0.005)
        side = False
        back = False                           # no hair patch at the back: its cut edge came out ragged; the turban covers it
        if (front and jaw) or side or back:
            keep.add(v.index)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.to_mesh(r.data)
    bm.free()
    r.data.materials.clear()
    r.data.materials.append(pbr("Hair", color, rough=0.9, noise=0.4, scale=200))
    for mod in list(r.modifiers):
        if mod.type != "ARMATURE":
            r.modifiers.remove(mod)
    d = r.modifiers.new("Puff", "DISPLACE")
    d.strength, d.mid_level = 0.005, 0.0
    while r.modifiers[0].name != "Puff":
        bpy.ops.object.modifier_move_up(modifier="Puff")
    return r


def on_bone(obj, rig, bone):
    """parent an object to a bone, keeping where it is now"""
    bpy.context.view_layer.update()            # scale/rotation set just before must be in matrix_world, or they are lost
    mw = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    obj.matrix_world = mw


def head_wrap(h, rig, color):
    hb = rig.pose.bones["head"]
    top = rig.matrix_world @ hb.tail
    base = rig.matrix_world @ hb.head
    c = base.lerp(top, 0.66)
    parts = []
    for k, (dz, rad, tilt, roll) in enumerate(((-0.005, 0.088, -10, 4), (0.022, 0.083, 6, -5), (0.046, 0.072, -4, 7), (0.064, 0.055, 9, -3))):
        bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=0.019, major_segments=20, minor_segments=8,
                                         location=c + Vector((0, 0.012, dz)))
        t = bpy.context.object
        t.scale = (1.0, 1.14, 0.95)
        t.rotation_euler = (math.radians(tilt), math.radians(roll), math.radians(k * 37))
        parts.append(t)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.085, location=c + Vector((0, 0.012, 0.035)))
    cap = bpy.context.object
    cap.scale = (0.95, 1.1, 0.62)
    parts.append(cap)
    bpy.ops.mesh.primitive_cube_add(size=1, location=c + Vector((0.02, 0.105, -0.09)))
    tail = bpy.context.object                       # the loose end hanging down the back of the neck
    tail.scale = (0.07, 0.012, 0.2)
    tail.rotation_euler = (math.radians(12), 0, math.radians(6))
    parts.append(tail)
    mat = pbr("Wrap", color, rough=0.9, noise=0.2, scale=50, bump=0.2)
    for o in parts:
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = False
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
            pose_key(rig, f"upperleg01.{side}", rot3(lax, lsg * 17 * math.sin(p)), f)
            pose_key(rig, f"lowerleg01.{side}", rot3(lax, -lsg * (6 + 34 * max(0.0, math.sin(p + 1.4)))), f)
            pose_key(rig, f"foot.{side}", rot3(lax, lsg * 10 * math.sin(p - 0.8)), f)
        arms_down(rig, f, swing=16 * math.sin(ph))
        pose_key(rig, "spine03", (0, 3 * math.sin(ph), 0), f)
        rig.location.z = -0.02 * abs(math.cos(ph))
        rig.keyframe_insert("location", index=2, frame=f)


def stand(rig, frame, look=0):
    arms_down(rig, frame)
    pose_key(rig, "neck01", (0, look, 0), frame)


