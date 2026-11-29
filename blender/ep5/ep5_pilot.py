"""Episode 5 pilot (al-Bidaya, Shiri ed., 11/182): the Qarmatian strikes the Black Stone. Four 9:16 shots, one per render.
  python .claude/skills/blender-shots/scripts/render_blender.py shots/ep5-pilot/ep5_pilot.py --out shots/ep5-pilot/shot1.mp4
         --size 1080x1920 --frames 45 --arg shot=1          (shot 2: 45 frames, shot 3: 18 frames, shot 4: 30 frames)
Look: cel-shaded 3D anime (three flat tones + a hard rim band, ink outlines from flipped solidify shells), a painted
dusty-daylight sky, Makkah's bare hills. The raider's eyes are never modelled: a soft dark band, parented to his head, sits
where they would be, under the brow and the head wrap, so it stays locked to the face in every frame.
Source details kept: the Kaaba's cover stripped and torn (bare grey stone), the Black Stone set in its corner (no frame),
one man with a heavy club. Nothing else in focus.
"""
import math
import random

import bmesh
import bpy
import blender_kit as kit
from mathutils import Vector

a = kit.args()
SHOT = int(a.get("shot", "1"))
CHARS = a.get("chars", "1") == "1"      # chars=0: background plate only (2D characters are drawn in Remotion)
random.seed(5)

SKIN, SKIN_DK = "#B97E55", "#8E5A3A"
ROBE, WRAP, SASH = "#2A2320", "#1E1A1C", "#5A3A26"
WOOD, IRON = "#6B4628", "#4A4C50"
STONE_A, STONE_B, MORTAR = "#8E8B86", "#A3A09A", "#6E6B66"
SAND = "#D9B47E"
INK = "#160F0C"
BLACKSTONE = "#141214"
RIM = "#FFE0A8"
SUN_DIRS = {1: (0.84, -0.14, 0.62), 2: (-0.55, 0.62, 0.56), 3: (-0.55, 0.62, 0.56), 4: (-0.70, 0.55, 0.50)}
SUN_DIR = Vector(SUN_DIRS[SHOT]).normalized()           # per shot: behind / beside the subject, high: rim light

kit.setup(view="Standard", bloom=0.25, motion_blur=(0.6 if SHOT == 3 and CHARS else 0), world="#BFC8C8")
sc = bpy.context.scene
sc.eevee.use_shadows = True


# ------------------------------------------------------------------ painted sky (world): elevation gradient, brushy clouds, sun halo
def painted_sky():
    w = sc.world
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputWorld")
    tc = N.new("ShaderNodeTexCoord")
    d = tc.outputs["Generated"]                                  # view direction in world space
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(d, sep.inputs[0])
    grad = N.new("ShaderNodeValToRGB")
    cr = grad.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.86, 0.70, 0.48, 1)
    cr.elements[1].position, cr.elements[1].color = 0.75, (0.36, 0.55, 0.72, 1)
    e = cr.elements.new(0.16)
    e.color = (0.86, 0.80, 0.68, 1)
    e = cr.elements.new(0.40)
    e.color = (0.60, 0.70, 0.76, 1)
    L.new(sep.outputs["Z"], grad.inputs[0])
    # brushy clouds: stretched distorted noise, cut into two flat tones
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 7.0)
    L.new(d, mp.inputs[0])
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 4.0
    nz.inputs["Distortion"].default_value = 0.6
    L.new(mp.outputs[0], nz.inputs["Vector"])
    cut = N.new("ShaderNodeValToRGB")
    cc = cut.color_ramp
    cc.interpolation = "CONSTANT"
    cc.elements[0].position, cc.elements[0].color = 0.0, (0, 0, 0, 1)
    cc.elements[1].position, cc.elements[1].color = 0.62, (0.55, 0.55, 0.55, 1)
    e = cc.elements.new(0.70)
    e.color = (1, 1, 1, 1)
    L.new(nz.outputs["Fac"], cut.inputs[0])
    band = N.new("ShaderNodeMapRange")                            # clouds only in a band above the horizon
    band.inputs[1].default_value, band.inputs[2].default_value = 0.05, 0.35
    band.inputs[3].default_value, band.inputs[4].default_value = 0.0, 1.0
    band.interpolation_type = "SMOOTHSTEP"
    L.new(sep.outputs["Z"], band.inputs[0])
    m1 = N.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    L.new(cut.outputs["Color"], m1.inputs[0])
    L.new(band.outputs[0], m1.inputs[1])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(m1.outputs[0], mix.inputs["Factor"])
    L.new(grad.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (1.0, 0.93, 0.80, 1)
    # sun halo
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(d, dot.inputs[0])
    dot.inputs[1].default_value = SUN_DIR
    halo = N.new("ShaderNodeMapRange")
    halo.inputs[1].default_value, halo.inputs[2].default_value = 0.80, 1.0
    halo.inputs[3].default_value, halo.inputs[4].default_value = 0.0, 1.0
    halo.interpolation_type = "SMOOTHSTEP"
    L.new(dot.outputs["Value"], halo.inputs[0])
    mix2 = N.new("ShaderNodeMix")
    mix2.data_type, mix2.blend_type = "RGBA", "SCREEN"
    L.new(halo.outputs[0], mix2.inputs["Factor"])
    L.new(mix.outputs[2], mix2.inputs[6])
    mix2.inputs[7].default_value = (1.0, 0.90, 0.65, 1)
    cam_bg = N.new("ShaderNodeBackground")
    L.new(mix2.outputs[2], cam_bg.inputs["Color"])
    lit_bg = N.new("ShaderNodeBackground")                       # what the scene is lit by: dim, so cel shade stays dark
    lit_bg.inputs["Color"].default_value = (0.75, 0.70, 0.62, 1)
    lit_bg.inputs["Strength"].default_value = 0.18
    lp = N.new("ShaderNodeLightPath")
    ms = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], ms.inputs[0])
    L.new(lit_bg.outputs[0], ms.inputs[1])
    L.new(cam_bg.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])


# ------------------------------------------------------------------ materials
def _clear(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt


def toon(color, name="Toon", base=None, rim=0.85, rim_col=RIM, shade=(0.50, 0.42, 0.50), mid=(0.80, 0.74, 0.72)):
    """Cel shading: diffuse -> Shader to RGB -> 3 flat tones (shade / mid / lit) x base colour, + a hard rim band on the
    sun side. base: optional function(node_tree) -> colour socket (textures)."""
    mat = bpy.data.materials.new(name)
    nt = _clear(mat)
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    dif = N.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = N.new("ShaderNodeShaderToRGB")
    L.new(dif.outputs[0], s2r.inputs[0])
    rp = N.new("ShaderNodeValToRGB")
    c = rp.color_ramp
    c.interpolation = "CONSTANT"
    c.elements[0].position, c.elements[0].color = 0.0, (*shade, 1)
    c.elements[1].position, c.elements[1].color = 0.12, (*mid, 1)
    e = c.elements.new(0.40)
    e.color = (1, 1, 1, 1)
    L.new(s2r.outputs["Color"], rp.inputs["Fac"])
    mul = N.new("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    if base:
        L.new(base(nt), mul.inputs[6])
    else:
        mul.inputs[6].default_value = kit.rgb(color)
    L.new(rp.outputs["Color"], mul.inputs[7])
    col = mul.outputs[2]
    if rim:
        geo = N.new("ShaderNodeNewGeometry")
        dt = N.new("ShaderNodeVectorMath")
        dt.operation = "DOT_PRODUCT"
        L.new(geo.outputs["Normal"], dt.inputs[0])
        dt.inputs[1].default_value = SUN_DIR
        lw = N.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        m = N.new("ShaderNodeMath")
        m.operation = "MULTIPLY"
        L.new(lw.outputs["Facing"], m.inputs[0])
        L.new(dt.outputs["Value"], m.inputs[1])
        st = N.new("ShaderNodeMath")
        st.operation = "GREATER_THAN"
        st.inputs[1].default_value = 0.30
        L.new(m.outputs[0], st.inputs[0])
        sm = N.new("ShaderNodeMath")
        sm.operation = "MULTIPLY"
        sm.inputs[1].default_value = rim
        L.new(st.outputs[0], sm.inputs[0])
        add = N.new("ShaderNodeMix")
        add.data_type, add.blend_type = "RGBA", "ADD"
        L.new(sm.outputs[0], add.inputs["Factor"])
        L.new(col, add.inputs[6])
        add.inputs[7].default_value = kit.rgb(rim_col)
        col = add.outputs[2]
    em = N.new("ShaderNodeEmission")
    L.new(col, em.inputs["Color"])
    L.new(em.outputs[0], out.inputs[0])
    return mat


def _worldpos(nt):
    g = nt.nodes.new("ShaderNodeNewGeometry")
    return g.outputs["Position"]


def stone_base(nt):
    """bare masonry courses on both walls: bricks on (x + y, z) in world space"""
    N, L = nt.nodes, nt.links
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(_worldpos(nt), sep.inputs[0])
    ad = N.new("ShaderNodeMath")
    ad.operation = "ADD"
    L.new(sep.outputs["X"], ad.inputs[0])
    L.new(sep.outputs["Y"], ad.inputs[1])
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(ad.outputs[0], cb.inputs["X"])
    L.new(sep.outputs["Z"], cb.inputs["Y"])
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = kit.rgb(STONE_A)
    br.inputs["Color2"].default_value = kit.rgb(STONE_B)
    br.inputs["Mortar"].default_value = kit.rgb(MORTAR)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.025
    br.inputs["Brick Width"].default_value = 0.95
    br.inputs["Row Height"].default_value = 0.42
    br.offset = 0.5
    L.new(cb.outputs[0], br.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise")                              # painted unevenness
    nz.inputs["Scale"].default_value = 1.2
    L.new(cb.outputs[0], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 0.35
    L.new(br.outputs["Color"], mx.inputs[6])
    L.new(nz.outputs["Color"], mx.inputs[7])
    return mx.outputs[2]


def wood_base(nt):
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    wv = N.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "Z"
    wv.inputs["Scale"].default_value = 3.0
    wv.inputs["Distortion"].default_value = 6.0
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.interpolation = "CONSTANT"
    rp.color_ramp.elements[0].color = kit.rgb("#5A3A20")
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.55, kit.rgb(WOOD)
    L.new(wv.outputs["Fac"], rp.inputs[0])
    return rp.outputs["Color"]


def sand_base(nt):
    N, L = nt.nodes, nt.links
    nz = N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.35
    L.new(_worldpos(nt), nz.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.interpolation = "CONSTANT"
    rp.color_ramp.elements[0].color = kit.rgb("#C9A06B")
    rp.color_ramp.elements[1].position, rp.color_ramp.elements[1].color = 0.5, kit.rgb(SAND)
    L.new(nz.outputs["Fac"], rp.inputs[0])
    return rp.outputs["Color"]


def flat(color, name="Flat", strength=1.0):
    return kit.emission(color, strength, name)


INK_SHELL = kit.emission(INK, 1.0, "InkShell")
INK_SHELL.use_backface_culling = True
_n = [0]


def nm(s):
    _n[0] += 1
    return f"{s}{_n[0]}"


# ------------------------------------------------------------------ geometry helpers (local coords when a parent is given)
def _finish(ob, mat, par, loc, rot, scale, line, smooth=True, sub=0):
    ob.name = nm(ob.name)
    if par is not None:
        ob.parent = par
    ob.location = loc
    ob.rotation_euler = kit.rot(*rot)
    ob.scale = scale
    if mat is not None:
        ob.data.materials.append(mat)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    if sub:
        m = ob.modifiers.new("Sub", "SUBSURF")
        m.levels = m.render_levels = sub
    if line:
        mod = ob.modifiers.new("Outline", "SOLIDIFY")
        mod.thickness, mod.offset, mod.use_flip_normals, mod.use_rim = line, 1.0, True, False
        mod.material_offset = 1
        ob.data.materials.append(INK_SHELL)
    return ob


def ball(loc, scale, mat, par=None, rot=(0, 0, 0), line=0.003, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=seg, ring_count=seg // 2, location=(0, 0, 0))
    return _finish(bpy.context.object, mat, par, loc, rot, scale, line)


def cyl(r, h, loc, mat, par=None, rot=(0, 0, 0), line=0.003, verts=28, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=(0, 0, 0))
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=h, vertices=verts, location=(0, 0, 0))
    return _finish(bpy.context.object, mat, par, loc, rot, (1, 1, 1), line)


def box(size, loc, mat, par=None, rot=(0, 0, 0), line=0.003, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    ob = bpy.context.object
    if bevel:
        bm = ob.modifiers.new("Bevel", "BEVEL")
        bm.width, bm.segments = bevel, 3
    return _finish(ob, mat, par, loc, rot, size, line, smooth=bool(bevel))


def dome(loc, scale, mat, par=None, cut=-0.25, rot=(0, 0, 0), line=0.003):
    """a sphere with everything below local z=cut removed (head-wrap caps)"""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=40, ring_count=20, location=(0, 0, 0))
    ob = bpy.context.object
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    return _finish(ob, mat, par, loc, rot, scale, line)


def joint(loc=(0, 0, 0), par=None, rot=(0, 0, 0), name="J"):
    e = kit.empty((0, 0, 0), nm(name))
    e.empty_display_size = 0.02
    if par is not None:
        e.parent = par
    e.location = loc
    e.rotation_euler = kit.rot(*rot)
    return e


def ground(mat_z=0.0, size=400):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, mat_z))
    g = bpy.context.object
    g.name = "Ground"
    g.data.materials.append(toon(SAND, "Sand", base=sand_base, rim=0))
    return g


def hills(radius=140.0, a0=0, a1=360, color="#B48A66", height=16.0, seed=1, center=(0, 0)):
    """Makkah's bare hills: a jagged ridge ring, flat painted colour (haze-lightened)"""
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    verts, faces = [], []
    n = 220
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        hgt = height * (0.55 + 0.25 * math.sin(3 * t + ph[0]) + 0.15 * math.sin(7 * t + ph[1])
                        + 0.08 * math.sin(17 * t + ph[2]) + 0.04 * math.sin(41 * t + ph[3]))
        x, y = center[0] + radius * math.cos(t), center[1] + radius * math.sin(t)
        verts += [(x, y, -2.0), (x, y, hgt)]
        if i:
            b = 2 * (i - 1)
            faces.append((b, b + 2, b + 3, b + 1))
    me = bpy.data.meshes.new(nm("Hills"))
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(me.name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(flat(color, nm("HillCol")))
    return ob


def sun_light(strength=3.2):
    s = kit.light("SUN", tuple(SUN_DIR * 30), (0, 0, 0), strength, "#FFF1DC", name="Sun")
    s.data.angle = math.radians(0.8)
    s.data.use_shadow_jitter = False
    return s


def fill_light(loc, target, power=60.0):
    f = kit.light("AREA", loc, target, power, "#9FB4D0", 2.0, "Fill")
    f.data.use_shadow_jitter = False
    f.data.use_shadow = False
    return f


def dust(center, spread, count=60, size=0.01, strength=2.0):
    return kit.motes(count=count, center=center, spread=spread, size=size, color="#FFE6C0", strength=strength, seed=11)


def haze_card(loc, w, h, rot=(90, 0, 0), color="#F2D9AE", alpha=0.35):
    """a soft dust veil: a plane whose alpha fades to 0 at the top"""
    mat = bpy.data.materials.new(nm("Haze"))
    nt = _clear(mat)
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Generated"], sp.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs[1].default_value, mr.inputs[2].default_value = 0.0, 1.0
    mr.inputs[3].default_value, mr.inputs[4].default_value = alpha, 0.0
    L.new(sp.outputs["Y"], mr.inputs[0])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = kit.rgb(color)
    tr = N.new("ShaderNodeBsdfTransparent")
    ms = N.new("ShaderNodeMixShader")
    L.new(mr.outputs[0], ms.inputs[0])
    L.new(tr.outputs[0], ms.inputs[1])
    L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])
    kit._blended(mat)
    ob = kit.rect(w, h, material=mat, loc=loc, name=nm("HazeCard"))
    ob.rotation_euler = kit.rot(*rot)
    ob.visible_shadow = False
    return ob


def eye_shadow(par, scale, name="EyeShadow"):
    """The soft dark band over the eyes, a shell just outside the head. Object-space band (local z between -0.10 and
    0.55 of the unit sphere, soft edges), front only (local y < 0). Parented to the head: locked in every frame."""
    mat = bpy.data.materials.new(nm(name))
    nt = _clear(mat)
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sp.inputs[0])

    def ss(src, a0, a1, b0, b1):
        m = N.new("ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        m.inputs[1].default_value, m.inputs[2].default_value = a0, a1
        m.inputs[3].default_value, m.inputs[4].default_value = b0, b1
        L.new(src, m.inputs[0])
        return m.outputs[0]

    lo = ss(sp.outputs["Z"], -0.22, -0.06, 0.0, 1.0)       # soft lower edge, just under the eyes
    hi = ss(sp.outputs["Z"], 0.50, 0.70, 1.0, 0.0)          # runs up into the head wrap
    fr = ss(sp.outputs["Y"], -0.10, 0.25, 1.0, 0.0)         # front of the face only
    m1 = N.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    L.new(lo, m1.inputs[0])
    L.new(hi, m1.inputs[1])
    m2 = N.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    L.new(m1.outputs[0], m2.inputs[0])
    L.new(fr, m2.inputs[1])
    m3 = N.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    m3.inputs[1].default_value = 0.96
    L.new(m2.outputs[0], m3.inputs[0])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = kit.rgb("#0B0708")
    tr = N.new("ShaderNodeBsdfTransparent")
    ms = N.new("ShaderNodeMixShader")
    L.new(m3.outputs[0], ms.inputs[0])
    L.new(tr.outputs[0], ms.inputs[1])
    L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs[0])
    kit._blended(mat)
    ob = ball((0, 0, 0), scale, mat, par, line=0, seg=48)
    ob.visible_shadow = False
    return ob


# ------------------------------------------------------------------ props
M = {}


def mats():
    M["skin"] = toon(SKIN, "Skin", shade=(0.62, 0.45, 0.45), mid=(0.86, 0.74, 0.70))
    M["skin_dk"] = toon(SKIN_DK, "SkinDk", rim=0.5)
    M["robe"] = toon(ROBE, "Robe", rim=1.0)
    M["wrap"] = toon(WRAP, "Wrap", rim=1.0)
    M["sash"] = toon(SASH, "Sash")
    M["wood"] = toon(WOOD, "Wood", base=wood_base)
    M["iron"] = toon(IRON, "Iron", rim=1.0, rim_col="#FFF0D0")
    M["mouth"] = flat("#2A0C0C", "Mouth")
    M["teeth"] = toon("#E9E1D2", "Teeth", rim=0)
    M["lip"] = toon("#9A5A42", "Lip", rim=0.4)


def club(par, loc=(0, 0, 0), rot=(0, 0, 0), along=-1, line=0.003):
    """heavy club: a wooden shaft and a thick iron-bound wooden head. along=+1: head toward local +Z, -1: toward -Z."""
    root = joint(loc, par, rot, "Club")
    s = along
    cyl(0.021, 0.78, (0, 0, s * 0.30), M["wood"], root, line=line)
    cyl(0.052, 0.20, (0, 0, s * 0.78), M["wood"], root, line=line, r2=0.058)
    for z in (0.70, 0.86):
        cyl(0.061, 0.035, (0, 0, s * z), M["iron"], root, line=line)
    ball((0, 0, s * 0.885), (0.058, 0.058, 0.03), M["wood"], root, line=line)
    return root


FINGERS = [  # z, length scale, knuckle angle
    (0.031, 1.00, -62), (0.010, 1.06, -60), (-0.011, 0.98, -58), (-0.031, 0.80, -55)]


def hand(par, loc=(0, 0, 0), rot=(0, 0, 0), detail=True, line=0.0028):
    """A right hand gripping a vertical shaft (shaft axis = local Z, through the origin). Returns (root, finger joints)."""
    root = joint(loc, par, rot, "Hand")
    R = 0.038
    fj = []
    for z, ls, phi in FINGERS:
        p = math.radians(phi)
        base = joint((R * math.cos(p), R * math.sin(p), z), root, (0, 0, phi + 122), "Fbase")
        chain, j = [], base
        for k, (L0, r) in enumerate(((0.040, 0.0092), (0.026, 0.0086), (0.021, 0.0080))):
            L0 *= ls
            ball((L0 / 2, 0, 0), (L0 / 2 + 0.004, r, r * 1.05), M["skin"], j, line=line, seg=20 if not detail else 28)
            if k == 2:
                ball((L0 - 0.003, -0.002, 0), (0.006, 0.006, 0.0065), M["skin"], j, line=0, seg=16)
            nj = joint((L0, 0, 0), j, (0, 0, 0), "Fj")
            chain.append(nj)
            j = nj
        fj.append((base, chain))
    # palm/back of hand: sits on the -X/-Y side, knuckles toward the fingers
    ball((-0.024, -0.034, 0.0), (0.046, 0.021, 0.047), M["skin"], root, rot=(0, 0, -35), line=line)
    if detail:
        for z, ls, phi in FINGERS:                                        # knuckle bumps
            p = math.radians(phi)
            ball((R * math.cos(p) - 0.004, R * math.sin(p) - 0.006, z), (0.011, 0.010, 0.0095), M["skin"], root, line=0, seg=16)
        for z in (0.020, 0.0, -0.020):                                    # tendons on the back of the hand
            ball((-0.034, -0.050, z * 0.9), (0.030, 0.0025, 0.0022), M["skin_dk"], root, rot=(0, 0, -35), line=0, seg=12)
    # thumb: from the palm's top edge, across the front of the index finger
    tb = joint((-0.0374, 0.0066, 0.046), root, (0, 0, 48), "Thumb")       # wraps the other way round the shaft
    ball((0.020, 0, 0), (0.025, 0.0110, 0.0110), M["skin"], tb, line=line)
    t2 = joint((0.040, 0, 0), tb, (0, 0, -55), "Thumb2")
    ball((0.014, 0, 0), (0.018, 0.0100, 0.0100), M["skin"], t2, line=line)
    ball((0.025, 0.002, 0), (0.0065, 0.0065, 0.007), M["skin"], t2, line=0, seg=16)
    # wrist and sleeve toward -X
    d = Vector((-0.574, -0.819, 0.0))                                      # forearm direction, out from the heel of the palm
    for off, r, h, m, r2 in ((0.085, 0.030, 0.10, "skin", 0.034), (0.27, 0.046, 0.30, "robe", 0.052), (0.13, 0.040, 0.03, "sash", None)):
        cyl(r, h, tuple(d * off + Vector((0, 0, -0.004))), M[m], root, rot=(-90, 0, -125 + 90), line=line, r2=r2)
    return root, fj


def curl(fj, frame, heading, c1, c2, ease="out"):
    for base, chain in fj:
        rz = base.rotation_euler.copy()
        kit.key(base, "rotation_euler", [(frame, (rz.x, rz.y, math.radians(heading + base["phi"])), ease)])
        kit.key(chain[0], "rotation_euler", [(frame, (0, 0, math.radians(c1)), ease)])
        kit.key(chain[1], "rotation_euler", [(frame, (0, 0, math.radians(c2)), ease)])


def head(par, loc, scale=1.0, face=True, line=0.003):
    """Head (centre at loc), face toward local -Y. Returns dict of parts to animate."""
    h = joint(loc, par, (0, 0, 0), "Head")
    k = scale
    ball((0, 0, 0), (0.092 * k, 0.102 * k, 0.122 * k), M["skin"], h, line=line)
    ball((0, -0.030 * k, -0.074 * k), (0.068 * k, 0.068 * k, 0.050 * k), M["skin"], h, line=line)       # strong jaw
    ball((0, -0.083 * k, 0.034 * k), (0.072 * k, 0.026 * k, 0.020 * k), M["skin"], h, line=0)            # brow ridge
    parts = {"root": h}
    if face:
        ball((0, -0.101 * k, -0.006 * k), (0.013 * k, 0.020 * k, 0.030 * k), M["skin"], h, rot=(-12, 0, 0), line=line * 0.7)
        mo = joint((0, -0.091 * k, -0.060 * k), h, (0, 0, 0), "Mouth")
        inner = ball((0, 0, 0), (0.027 * k, 0.010 * k, 0.004 * k), M["mouth"], mo, line=line * 0.6)
        teeth = ball((0, -0.002 * k, 0.003 * k), (0.019 * k, 0.006 * k, 0.0035 * k), M["teeth"], mo, line=0)
        up = ball((0, -0.004 * k, 0.006 * k), (0.026 * k, 0.008 * k, 0.0045 * k), M["lip"], mo, line=line * 0.5)
        lo = ball((0, -0.003 * k, -0.006 * k), (0.022 * k, 0.008 * k, 0.005 * k), M["lip"], mo, line=line * 0.5)
        sneer = ball((0.016 * k, -0.005 * k, 0.008 * k), (0.010 * k, 0.006 * k, 0.004 * k), M["lip"], mo, line=line * 0.5)
        crease = ball((0.034 * k, -0.075 * k, -0.034 * k), (0.004 * k, 0.004 * k, 0.020 * k), M["skin_dk"], h,
                      rot=(0, -18, 0), line=0, seg=12)                                                     # sneer crease
        parts.update(mouth=mo, inner=inner, teeth=teeth, up=up, lo=lo, sneer=sneer, crease=crease)
    eye_shadow(h, (0.096 * k, 0.106 * k, 0.126 * k))
    # head wrap: cap, a thick wound band at the brow (it overhangs the eyes), and a tail behind
    dome((0, 0.006 * k, 0.020 * k), (0.104 * k, 0.114 * k, 0.118 * k), M["wrap"], h, cut=0.05, line=line)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.18, major_segments=48, minor_segments=12)
    band = _finish(bpy.context.object, M["wrap"], h, (0, 0.004 * k, 0.040 * k), (-8, 0, 0),
                   (0.100 * k, 0.110 * k, 0.11 * k), line)
    tail = joint((0, 0.10 * k, 0.03 * k), h, (0, 0, 0), "Tail")
    t1 = box((0.05 * k, 0.012 * k, 0.16 * k), (0, 0.004, -0.08 * k), M["wrap"], tail, line=line, bevel=0.004)
    parts.update(band=band, tail=tail)
    return parts


def raider(loc, facing=0.0, line=0.010):
    """Full-body raider (silhouette shots): feet at the root, facing local -Y. Returns joints."""
    root = joint(loc, None, (0, 0, facing), "Raider")
    hips = joint((0, 0, 0.95), root, (0, 0, 0), "Hips")
    cyl(0.33, 0.98, (0, 0, -0.47), M["robe"], hips, line=line, r2=0.19)                         # robe skirt
    spine = joint((0, 0, 0.05), hips, (0, 0, 0), "Spine")
    ball((0, 0, 0.27), (0.20, 0.13, 0.30), M["robe"], spine, line=line)                         # torso
    cyl(0.20, 0.07, (0, 0, 0.02), M["sash"], spine, line=line)                                  # sash
    neck = joint((0, 0, 0.53), spine, (0, 0, 0), "Neck")
    cyl(0.05, 0.10, (0, 0, 0.03), M["skin"], neck, line=line)
    hd = head(neck, (0, 0, 0.15), scale=1.0, face=False, line=line * 0.6)
    arms = {}
    for side in (-1, 1):
        sh = joint((side * 0.19, 0, 0.45), spine, (0, 0, 0), "Shoulder")
        ball((0, 0, -0.02), (0.075, 0.075, 0.08), M["robe"], sh, line=line)
        cyl(0.055, 0.30, (0, 0, -0.15), M["robe"], sh, line=line, r2=0.048)
        el = joint((0, 0, -0.30), sh, (0, 0, 0), "Elbow")
        cyl(0.046, 0.26, (0, 0, -0.13), M["robe"], el, line=line, r2=0.038)
        wr = joint((0, 0, -0.28), el, (0, 0, 0), "Wrist")
        ball((0, 0, -0.04), (0.035, 0.03, 0.05), M["skin"], wr, line=line)
        arms[side] = (sh, el, wr)
    cb = club(arms[1][2], (0, 0, -0.05), (0, 0, 0), along=-1, line=line * 0.6)
    return {"root": root, "hips": hips, "spine": spine, "neck": neck, "head": hd, "arms": arms, "club": cb}


def rag(start, width, length, mat, wall="A", top=13.0):
    """a torn strip of the stripped cover hanging from the roof edge; ragged zigzag bottom"""
    rnd = random.Random(int(start * 100) + len(wall))
    n = 7
    verts, faces = [], []
    for i in range(n + 1):
        u = start + width * i / n
        drop = length * rnd.uniform(0.55, 1.0) if 0 < i < n else length * rnd.uniform(0.2, 0.5)
        for z in (top, top - drop):
            verts.append((u, -0.04, z) if wall == "A" else (-0.04, u, z))
        if i:
            b = 2 * (i - 1)
            faces.append((b, b + 2, b + 3, b + 1))
    me = bpy.data.meshes.new(nm("Rag"))
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(me.name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    sol = ob.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.03
    return ob


def kaaba(line=0.035):
    """Corner (the Black Stone corner) at the origin; walls run along +X and +Y. Bare grey masonry, cover torn away."""
    stone = toon(STONE_A, "Masonry", base=stone_base, rim=0.55, shade=(0.50, 0.48, 0.56), mid=(0.78, 0.76, 0.78))
    box((12.0, 11.0, 13.0), (6.0, 5.5, 6.5), stone, line=line)
    # the Black Stone, set into the corner at about 1.5 m, facing out along the diagonal
    bs = toon(BLACKSTONE, "BlackStone", rim=1.0, rim_col="#FFF3DA", shade=(0.6, 0.6, 0.6), mid=(0.85, 0.85, 0.85))
    ob = ball((-0.02, -0.02, 1.50), (0.17, 0.10, 0.13), bs, rot=(0, 0, 45), line=0.006)
    spec = ball((-0.09, -0.06, 1.56), (0.035, 0.01, 0.018), flat("#5B5A60", "StoneGlint"), rot=(0, 0, 45), line=0)
    # torn remains of the stripped cover: ragged black strips hanging from the roof edge of wall A
    rmat = toon("#121012", "Rag", rim=1.0)
    for x0, w, ln in ((0.6, 0.9, 4.2), (1.7, 0.6, 1.6), (2.6, 1.1, 5.5), (4.1, 0.7, 2.2), (5.2, 1.3, 3.6), (7.4, 0.8, 1.4),
                      (9.0, 1.0, 2.9)):
        rag(x0, w, ln, rmat, wall="A")
    for y0, w, ln in ((0.5, 0.8, 3.1), (1.8, 1.2, 1.7), (3.4, 0.7, 4.4), (5.0, 1.0, 2.0)):
        rag(y0, w, ln, rmat, wall="B")
    # what was ripped down lies heaped at the foot of wall A, out of the way of the Stone
    for i in range(7):
        ball((2.4 + i * 0.55 + random.uniform(-0.2, 0.2), -0.45 + random.uniform(-0.2, 0.2), 0.05),
             (random.uniform(0.35, 0.6), random.uniform(0.25, 0.4), random.uniform(0.10, 0.22)), rmat, line=0.02, seg=16)
    return ob


# ================================================================== SHOT 1: hand tightens on the club, lifts it
def shot1():
    painted_sky()
    sun_light(3.4)
    rig = joint((0, 0, 0), None, (0, 0, 0), "Rig")
    if CHARS:
        shot1_hand(rig)
    shot1_world()


def shot1_hand(rig):
    hr, fj = hand(rig, (0, 0, 0))
    for (base, chain), (z, ls, phi) in zip(fj, FINGERS):
        base["phi"] = phi
    club(rig, (0, 0, -0.06), along=1, line=0.0022)
    # loose grip -> tight squeeze (slight overshoot), then the lift
    curl(fj, 1, 116, 36, 24, "in_out")
    curl(fj, 13, 122, 52, 36, "back")
    curl(fj, 45, 122, 53, 37)
    th = [o for o in hr.children if o.name.startswith("Thumb")][0]
    t2 = th.children[0] if th.children[0].name.startswith("Thumb2") else [c for c in th.children if c.name.startswith("Thumb2")][0]
    kit.key(th, "rotation_euler", [(1, kit.rot(0, -8, 40), "in_out"), (13, kit.rot(0, 0, 48), "back")])
    kit.key(t2, "rotation_euler", [(1, kit.rot(0, 0, -35), "in_out"), (13, kit.rot(0, 0, -53), "back")])
    kit.key(rig, "location", [(1, (0, 0, -0.01)), (10, (0, 0, -0.02), "in_out"), (16, (0, 0, -0.02), "in"),
                              (45, (0, 0, 0.30))], ease="out")
    kit.key(rig, "rotation_euler", [(1, kit.rot(0, 0, 0)), (16, kit.rot(0, 0, 0), "in_out"), (45, kit.rot(-6, -10, 6))])
    # a tremble of effort in the squeeze
    for fr in range(8, 18, 2):
        kit.key(hr, "location", [(fr, (0.0012 * (1 if fr % 4 else -1), 0, 0.0008 * (1 if fr % 4 else -1)), "linear")])


def shot1_world():
    # blurred background: the raider's robe and chest behind his hand, the sky beyond
    ball((-0.70, -0.55, -0.35), (0.42, 0.30, 0.65), M["robe"], line=0.01)
    hills(radius=160, a0=0, a1=180, color="#B99172", height=18, seed=3)
    hills(radius=110, a0=10, a1=170, color="#9E785C", height=12, seed=7)
    ground(-1.6)
    dust((0.0, 0.15, 0.10), (0.5, 0.4, 0.6), count=40, size=0.0018, strength=2.5)
    cam = kit.camera((0.24, 0.23, -0.06), (0.0, 0.0, 0.0), lens=40)
    kit.key(cam, "location", [(1, (0.24, 0.23, -0.06)), (16, (0.24, 0.23, -0.05), "in"), (45, (0.30, 0.28, 0.12))], ease="out")
    kit.key(kit.aim(cam), "location", [(1, (0.0, 0.0, 0.005)), (16, (0.0, 0.0, 0.0), "in"), (45, (0.0, 0.0, 0.25))],
            ease="out")
    kit.shake(cam, 0.002, 18)
    kit.depth_of_field(cam, 0.34, 2.2)
    fill_light((0.5, 0.6, 0.0), (0, 0, 0), 3.0)


# ================================================================== SHOT 2: low angle at the corner, club raised above the Stone
def shot2():
    painted_sky()
    sun_light(3.0)
    kaaba()
    ground()
    hills(radius=150, a0=150, a1=300, color="#BC9576", height=20, seed=2)
    hills(radius=95, a0=160, a1=290, color="#A37D5F", height=11, seed=9)
    if CHARS:
        shot2_raider()
    shot2_cam()


def shot2_raider():
    r = raider((-0.95, -1.15, 0), facing=143)
    sh_l, sh_r = r["arms"][-1][0], r["arms"][1][0]
    el_l, el_r = r["arms"][-1][1], r["arms"][1][1]
    for sh, el, s in ((sh_r, el_r, 1), (sh_l, el_l, -1)):
        kit.key(sh, "rotation_euler", [(1, kit.rot(-75, 0, -s * 8)), (36, kit.rot(-168, s * 4, -s * 14)),
                                       (45, kit.rot(-172, s * 4, -s * 15))], ease="in_out")
        kit.key(el, "rotation_euler", [(1, kit.rot(-60, 0, 0)), (36, kit.rot(-18, 0, 0)), (45, kit.rot(-16, 0, 0))],
                ease="in_out")
    kit.key(r["spine"], "rotation_euler", [(1, kit.rot(6, 0, 0)), (40, kit.rot(-9, 0, 0))], ease="in_out")
    kit.key(r["neck"], "rotation_euler", [(1, kit.rot(4, 0, 0)), (40, kit.rot(-12, 0, 0))], ease="in_out")
    kit.key(r["head"]["tail"], "rotation_euler", [(1, kit.rot(20, 0, 0)), (15, kit.rot(34, 0, 8)), (30, kit.rot(24, 0, -6)),
                                                  (45, kit.rot(36, 0, 6))], ease="in_out")


def shot2_cam():
    dust((-0.6, -2.2, 1.4), (3.0, 2.0, 2.6), count=70, size=0.008, strength=2.2)
    haze_card((-2.0, 3.0, 0.0), 30, 6, rot=(90, 0, -20), alpha=0.45)
    cam = kit.camera((-1.25, -3.05, 0.16), (-0.55, -0.4, 2.7), lens=15)
    kit.key(cam, "location", [(1, (-1.25, -3.05, 0.16)), (45, (-1.20, -2.85, 0.20))], ease="in_out")
    kit.key(kit.aim(cam), "location", [(1, (-0.55, -0.4, 2.55)), (45, (-0.55, -0.4, 2.95))], ease="in_out")
    kit.shake(cam, 0.006, 22)
    fill_light((-3, -6, 2), (-0.9, -1.1, 1.5), 220.0)


# ================================================================== SHOT 3: the swing (motion blur); the cut happens before contact
def shot3():
    painted_sky()
    sun_light(3.0)
    kaaba()
    ground()
    hills(radius=150, a0=100, a1=260, color="#BC9576", height=20, seed=2)
    if CHARS:
        shot3_raider()
    shot3_cam()


def shot3_raider():
    r = raider((-0.62, -0.88, 0), facing=143)
    for side in (-1, 1):
        sh, el, wr = r["arms"][side]
        kit.key(sh, "rotation_euler", [(1, kit.rot(-172, side * 4, -side * 15)), (6, kit.rot(-185, side * 4, -side * 15)),
                                       (18, kit.rot(-82, side * 3, -side * 12), "linear")], ease="in")
        kit.key(el, "rotation_euler", [(1, kit.rot(-16, 0, 0)), (6, kit.rot(-34, 0, 0)), (18, kit.rot(-4, 0, 0))], ease="in")
    kit.key(r["spine"], "rotation_euler", [(1, kit.rot(-9, 0, 0)), (6, kit.rot(-14, 0, 0)), (18, kit.rot(22, 0, 0))],
            ease="in")
    kit.key(r["neck"], "rotation_euler", [(1, kit.rot(-12, 0, 0)), (18, kit.rot(10, 0, 0))], ease="in")


def shot3_cam():
    dust((-0.3, -1.6, 1.5), (2.2, 1.6, 1.8), count=50, size=0.006, strength=2.0)
    cam = kit.camera((1.75, -2.55, 1.35), (-0.35, -0.38, 1.85), lens=26)
    kit.key(cam, "location", [(1, (1.75, -2.55, 1.35)), (18, (1.62, -2.40, 1.30))], ease="in")
    kit.key(kit.aim(cam), "location", [(1, (-0.30, -0.35, 2.05)), (18, (-0.20, -0.25, 1.65))], ease="in")
    kit.shake(cam, 0.012, 40)
    fill_light((2.5, -4, 2.5), (-0.4, -0.5, 1.6), 200.0)


# ================================================================== SHOT 4: medium close-up, sneering up at the sky, mouth opening
def shot4():
    painted_sky()
    sun_light(3.3)
    if CHARS:
        shot4_head()
    shot4_world()


def shot4_head():
    body = joint((0, 0, 0), None, (0, 0, 0), "Body")
    ball((0, 0.02, -0.26), (0.26, 0.15, 0.20), M["robe"], body, line=0.006)                  # shoulders and chest
    cyl(0.13, 0.05, (0, 0.0, -0.11), M["wrap"], body, line=0.005, r2=0.10)                  # wrap end around the neck
    neck = joint((0, 0.0, -0.10), body, (0, 0, 0), "Neck")
    cyl(0.048, 0.14, (0, 0, 0.06), M["skin"], neck, line=0.004)
    hd = head(neck, (0, 0, 0.19), scale=1.0, face=True, line=0.0032)
    shot4_perf(neck, hd)


def shot4_world():
    # the bare grey corner of the Kaaba, out of focus behind him; hills far off
    stone = toon(STONE_A, "MasonryBG", base=stone_base, rim=0.4)
    box((6, 6, 14), (3.6, 5.5, 4.0), stone, line=0.05)
    ground(-1.7)
    hills(radius=140, a0=40, a1=150, color="#BC9576", height=20, seed=4)
    dust((0, -0.15, 0.2), (0.7, 0.5, 0.6), count=35, size=0.0025, strength=2.2)
    cam = kit.camera((0.16, -0.78, 0.02), (0.0, 0.0, 0.17), lens=48)
    kit.key(cam, "location", [(1, (0.16, -0.78, 0.02)), (30, (0.13, -0.70, 0.0))], ease="in_out")
    kit.key(kit.aim(cam), "location", [(1, (0.0, 0.0, 0.16)), (30, (0.0, 0.02, 0.19))], ease="in_out")
    kit.shake(cam, 0.002, 16)
    kit.depth_of_field(cam, 0.76, 2.8)
    fill_light((0.9, -1.2, 0.3), (0, 0, 0.18), 30.0)


def shot4_perf(neck, hd):
    # performance: head tips back to the sky; the lip curls; the mouth opens on "said"
    kit.key(neck, "rotation_euler", [(1, kit.rot(-4, 0, 2)), (30, kit.rot(-24, 0, -4))], ease="in_out")
    kit.key(hd["root"], "rotation_euler", [(1, kit.rot(0, 0, 0)), (30, kit.rot(-6, 4, 0))], ease="in_out")
    kit.key(hd["inner"], "scale", [(1, (0.027, 0.010, 0.004)), (9, (0.027, 0.010, 0.004), "out"),
                                   (22, (0.030, 0.010, 0.017)), (30, (0.031, 0.010, 0.019))], ease="out")
    kit.key(hd["lo"], "location", [(1, (0, -0.003, -0.006)), (9, (0, -0.003, -0.006), "out"), (22, (0, -0.003, -0.020)),
                                   (30, (0, -0.003, -0.022))], ease="out")
    kit.key(hd["teeth"], "location", [(1, (0, -0.002, 0.001)), (9, (0, -0.002, 0.001), "out"), (22, (0, -0.002, 0.006))],
            ease="out")
    kit.key(hd["sneer"], "location", [(1, (0.016, -0.005, 0.007)), (12, (0.017, -0.005, 0.012))], ease="out")
    kit.key(hd["sneer"], "rotation_euler", [(1, kit.rot(0, 0, 0)), (12, kit.rot(0, -22, 0))], ease="out")
    kit.key(hd["up"], "rotation_euler", [(1, kit.rot(0, 0, 0)), (12, kit.rot(0, -9, 0))], ease="out")
    kit.key(hd["mouth"], "location", [(1, (0, -0.091, -0.060)), (22, (0, -0.091, -0.064))], ease="out")
    kit.key(hd["tail"], "rotation_euler", [(1, kit.rot(22, 0, 0)), (12, kit.rot(34, 0, 10)), (30, kit.rot(26, 0, -8))],
            ease="in_out")


mats()
{1: shot1, 2: shot2, 3: shot3, 4: shot4}[SHOT]()
kit.post(bloom=0.22, vignette=0.38, grain=0.03)
