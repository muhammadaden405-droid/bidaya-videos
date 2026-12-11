"""Real-world backgrounds for the story scenes: the 2D characters stay exactly as drawn, the sets become real lit surfaces.

realify(text, sky=..., ...) patches an assembled scene's text (the way bare_patch does):
  * every set surface (anything that is NOT a drawn, camera-facing cut-out and NOT a glow/shadow card) gets a real
    PBR material from shots/assets (Poly Haven / ambientCG, CC0): colour, normal, roughness and AO maps, lit by a real
    sun and sky. The story's palette colour is kept as a tint, so each story keeps its own colours;
  * boxes lose their hand-painted face shading (real light shades them now);
  * the world becomes a real sky (an HDRI photo of the sky). EEVEE takes the HDRI's own sun as a shadow-casting sun,
    so the shadows always agree with the sky;
  * EEVEE gets ray-traced reflections and ambient occlusion (one sample, denoised).
Characters (Person, Fallen, apes...) are found as anything under a camera-facing (LOCKED_TRACK to the camera) parent;
they keep their flat colours and the story's light field.
Assets: python3 shots/helpers/fetch_assets.py (manifest: assets_manifest.json), then analyse_assets.py (colour means, sun).
"""

REAL_CODE = r'''
# ================================================================ realworld (shots/helpers/realworld.py): real sets, drawn people
import json as _json
ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/x/env.json"))), "..", "assets")
_AINFO = _json.load(open(os.path.join(ASSET_DIR, "analysis.json")))
# the old colour-only photo textures -> the real material that replaces them
REAL_MAP = {"plastered_wall_02": "clay_plaster", "red_plaster_weathered": "red_plaster_weathered", "rough_block_wall": "rustic_stone_wall_02",
            "weathered_brown_planks": "weathered_brown_planks", "old_planks_02": "old_planks_02", "dark_wood": "rough_wood", "sand_01": "sand_01",
            "aerial_sand": "coast_sand_01", "gravelly_sand": "sandy_gravel_02", "mud_cracked_dry_03": "mud_cracked_dry_03",
            "floor_bricks_02": "clay_floor_001"}
# no photo given: guess the surface from the object's name (first match wins)
NAME_MAP = [(("Foam", "Spray", "Surf"), "FOAM"),
            (("Bank", "Berm"), "coast_sand_01"),
            (("Channel", "Canal", "Ditch", "Trench", "Pond"), "WATER"),
            (("Win", "Glow", "Flame", "Shaft", "Sky", "Star", "Moon", "Sun"), None),
            (("Sea", "Water", "River", "Pool"), "WATER"),
            (("Cliff", "Crag", "Ridge"), "cliff_side"),
            (("Rock", "Cave", "Boulder", "Stone", "Mount", "Hill"), "worn_rock_natural_01"),
            (("Beach", "Shore"), "coast_sand_01"),
            (("Ground", "Sand", "Dune", "Desert", "Lane", "Yard", "Road", "Path", "Street", "Plain"), "sand_01"),
            (("Floor",), "clay_floor_001"),
            (("Door", "Viga", "Beam", "Plank", "Ladder", "Post", "Pole", "Stall", "Table", "Boat", "Wood", "Shutter", "Gate", "Crate",
              "Bench", "Mast", "Oar", "Rail", "Rung", "Shelf", "Chest", "Box"), "weathered_planks"),
            (("Roof", "Thatch", "Awning", "Canopy", "Shade"), "reed_roof_04"),
            (("Wall", "House", "Body", "Lip", "Tower", "Parapet", "Arch", "Well", "Step", "Gate", "Pillar", "Column", "Cap"), "clay_plaster")]
GENERIC = "clay_plaster"
_pbr_cache, _img_cache = {}, {}


def _img(tid, mapname, noncolor):
    p = None
    for ext in ("jpg", "png"):
        c = os.path.join(ASSET_DIR, "textures", tid, mapname + "." + ext)
        if os.path.exists(c):
            p = c
    if p is None:
        return None
    if p not in _img_cache:
        im = bpy.data.images.load(p, check_existing=True)
        if noncolor:
            im.colorspace_settings.name = "Non-Color"
        _img_cache[p] = im
    return _img_cache[p]


def pbr(tid, col=None, tint=0.6, tile=2.0, bump=1.0, rough=None, macro=0.18):
    """a real surface from shots/assets/textures/<tid>. col (palette hex) tints it by `tint` (0 = the photo's own colour,
    1 = our colour with the photo's light and dark). macro: large soft variation so big areas never look tiled."""
    k = (tid, col, round(tint, 3), tile, bump, rough, macro)
    if k in _pbr_cache:
        return _pbr_cache[k]
    mat, nt = _new("Real_" + tid)
    N, Lk = nt.nodes, nt.links.new
    tc, mp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0 / tile,) * 3
    Lk(tc.outputs["Object"], mp.inputs["Vector"])

    def tex(mapname, noncolor):
        im = _img(tid, mapname, noncolor)
        if im is None:
            return None
        n = N.new("ShaderNodeTexImage")
        n.image, n.projection, n.projection_blend = im, "BOX", 0.25
        Lk(mp.outputs[0], n.inputs["Vector"])
        return n.outputs["Color"]
    bs, out = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])
    c = tex("color", False)
    base = c
    if col is not None and tint > 0:
        mean = _AINFO["textures"].get(tid, {}).get("mean_lin", [0.25, 0.25, 0.25])
        dv = N.new("ShaderNodeVectorMath"); dv.operation = "DIVIDE"
        Lk(c, dv.inputs[0]); dv.inputs[1].default_value = [max(1e-3, m) for m in mean]
        mu = N.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"
        Lk(dv.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = kit.rgb(col)[:3]
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[0].default_value = tint
        Lk(c, mx.inputs[6]); Lk(mu.outputs[0], mx.inputs[7])
        base = mx.outputs[2]
    ao = tex("ao", True)
    if ao is not None:
        am = N.new("ShaderNodeMix"); am.data_type, am.blend_type = "RGBA", "MULTIPLY"; am.inputs[0].default_value = 0.85
        Lk(base, am.inputs[6]); Lk(ao, am.inputs[7]); base = am.outputs[2]
    if macro:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 0.06, 2.0
        Lk(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs[3].default_value, mr.inputs[4].default_value = 1.0 - macro, 1.0 + macro * 0.6
        Lk(nz.outputs["Fac"], mr.inputs[0])
        mm = N.new("ShaderNodeMix"); mm.data_type, mm.blend_type = "RGBA", "MULTIPLY"; mm.inputs[0].default_value = 1.0
        Lk(base, mm.inputs[6]); cm = N.new("ShaderNodeCombineColor")
        for i in range(3):
            Lk(mr.outputs[0], cm.inputs[i])
        Lk(cm.outputs[0], mm.inputs[7]); base = mm.outputs[2]
    Lk(base, bs.inputs["Base Color"])
    r_ = tex("rough", True)
    if rough is not None or r_ is None:
        bs.inputs["Roughness"].default_value = rough if rough is not None else 0.85
    else:
        Lk(r_, bs.inputs["Roughness"])
    nm_ = tex("normal", True)
    if nm_ is not None and bump > 0:
        nmap = N.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = bump
        Lk(nm_, nmap.inputs["Color"]); Lk(nmap.outputs[0], bs.inputs["Normal"])
    for nm2, v in (("Specular IOR Level", 0.3),):
        if nm2 in bs.inputs:
            bs.inputs[nm2].default_value = v
    _pbr_cache[k] = mat
    return mat


def water_mat(col):
    """sea or river: dark tinted water, small moving waves, sky reflections (ray traced)"""
    k = ("WATER", col)
    if k in _pbr_cache:
        return _pbr_cache[k]
    mat, nt = _new("Real_water")
    N, Lk = nt.nodes, nt.links.new
    bs, out = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])
    bs.inputs["Base Color"].default_value = kit.rgb(_hexf(col, 0.55))
    bs.inputs["Roughness"].default_value = 0.07
    tc, nz = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 6.0
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    nz.inputs["W"].default_value = 0.0
    nz.inputs["W"].keyframe_insert("default_value", frame=1)
    nz.inputs["W"].default_value = 12.0
    nz.inputs["W"].keyframe_insert("default_value", frame=3000)
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.25, 0.05
    Lk(nz.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs[0], bs.inputs["Normal"])
    if nt.animation_data and nt.animation_data.action:
        for fc in kit._fcurves(nt):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    _pbr_cache[k] = mat
    return mat


def foam_mat(col):
    """sea foam: lit, broken white over wet sand (not a flat glowing strip)"""
    k = ("FOAM", col)
    if k in _pbr_cache:
        return _pbr_cache[k]
    mat, nt = _new("Real_foam")
    N, Lk = nt.nodes, nt.links.new
    bs, out = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial")
    Lk(bs.outputs[0], out.inputs["Surface"])
    tc, nz = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 11.0, 10.0
    Lk(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.5, 0.6
    ramp.color_ramp.elements[0].color = kit.rgb("#6E6A5E")         # wet sand
    ramp.color_ramp.elements[1].color = kit.rgb(_hexf(col, 0.92))  # foam
    Lk(nz.outputs["Fac"], ramp.inputs[0]); Lk(ramp.outputs[0], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.35
    _pbr_cache[k] = mat
    return mat


REAL_GENERIC = []


def _drawn(ob):
    """a drawn cut-out (person, animal, painted card) that turns to face the camera: it stays exactly as drawn"""
    o = ob
    while o is not None:
        for c in o.constraints:
            if c.type in ("LOCKED_TRACK", "TRACK_TO", "DAMPED_TRACK") and c.target == CAM:
                return True
        o = o.parent
    return False


def _by_name(name):
    for keys, tid in NAME_MAP:
        if any(k_ in name for k_ in keys):
            return tid, True
    return GENERIC, False


REAL_LOG = {}


def real_pass(tint=0.6, keep=()):
    """swap every set surface's flat material for the real one. keep: object-name parts to leave as they are"""
    for ob in bpy.data.objects:
        if ob.type != "MESH" or _drawn(ob) or any(k_ in ob.name for k_ in keep):
            continue
        for sl in ob.material_slots:
            m = sl.material
            if m is None or m.name in BLENDED_MATS or m.get("kcol") is None:
                continue
            if any(n.bl_idname == "ShaderNodeEmission" and not n.inputs["Strength"].is_linked and n.inputs["Strength"].default_value > 1.25
                   for n in m.node_tree.nodes):
                continue                                    # a light source (window pane, flame): stays glowing
            col, img, tile = m["kcol"], m["kimg"], m["ktile"]
            tid, named = (REAL_MAP.get(img.replace("_soft", "")), True) if img else _by_name(ob.name)
            if tid is None and img:
                tid, named = _by_name(ob.name)
            if not named:
                REAL_GENERIC.append(ob.name)
            if tid is None:
                continue
            if tid == "WATER":
                sl.material = water_mat(col)
            elif tid == "FOAM":
                sl.material = foam_mat(col)
            else:
                sl.material = pbr(tid, col, tint=tint if named else 0.9, tile=max(1.0, tile if img else 2.0), bump=1.0 if named else 0.5)
            REAL_LOG[tid] = REAL_LOG.get(tid, 0) + 1
    print("KIT real surfaces", REAL_LOG)
    print("KIT real generic (no name match):", sorted(set(REAL_GENERIC))[:80])


def real_sky(hdri, strength=1.0, rot_deg=0.0, cam_strength=None, sun_shadow=True):
    """the world becomes a real sky photo (HDRI). cam_strength: how bright the sky looks to the camera (default: as lit).
    EEVEE pulls the HDRI's sun out as a shadow-casting sun."""
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    N, Lk = nt.nodes, nt.links.new
    tc, mp, env_ = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexEnvironment")
    env_.image = bpy.data.images.load(os.path.join(ASSET_DIR, "hdris", hdri + ".hdr"), check_existing=True)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    Lk(tc.outputs["Generated"], mp.inputs["Vector"]); Lk(mp.outputs[0], env_.inputs["Vector"])
    bg, out = N.new("ShaderNodeBackground"), N.new("ShaderNodeOutputWorld")
    bg.inputs["Strength"].default_value = strength
    Lk(env_.outputs["Color"], bg.inputs["Color"])
    if cam_strength is not None:
        bg2, lp, mx = N.new("ShaderNodeBackground"), N.new("ShaderNodeLightPath"), N.new("ShaderNodeMixShader")
        bg2.inputs["Strength"].default_value = cam_strength
        Lk(env_.outputs["Color"], bg2.inputs["Color"])
        Lk(lp.outputs["Is Camera Ray"], mx.inputs[0]); Lk(bg.outputs[0], mx.inputs[1]); Lk(bg2.outputs[0], mx.inputs[2])
        Lk(mx.outputs[0], out.inputs["Surface"])
    else:
        Lk(bg.outputs[0], out.inputs["Surface"])
    for attr, val in (("sun_threshold", 6.0), ("sun_angle", math.radians(1.5)), ("use_sun_shadow", sun_shadow), ("sun_shadow_maximum_resolution", 0.002)):
        try:
            setattr(w, attr, val)
        except Exception as ex:
            print("KIT note: world", attr, ex)


def real_eevee():
    ee = bpy.context.scene.eevee
    done = []
    for attr, val in (("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True), ("shadow_ray_count", 1),
                      ("shadow_step_count", 6), ("use_fast_gi", True), ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("fast_gi_distance", 3.0),
                      ("fast_gi_quality", 0.6), ("use_volumetric_shadows", False)):
        try:
            setattr(ee, attr, val); done.append(attr)
        except Exception:
            pass
    try:
        ro = ee.ray_tracing_options
        ro.use_denoise, ro.denoise_temporal = True, False
        ro.resolution_scale = "1"
        done.append("denoise")
    except Exception:
        pass
    print("KIT eevee real:", done)
'''


def realify(text, sky="kloofendal_43d_clear_puresky", sky_strength=1.0, sky_rot=0.0, cam_strength=None, tint=0.6, keep=(),
            hide_painted_sky=True):
    """patch an assembled story scene's text so its sets are real (see the module doc)"""
    t = text
    a0 = "    for f in shade:\n        ob.data.materials.append(tex_mat(_hexf(col, f), **tk))"
    assert a0 in t, "box() not found"
    t = t.replace(a0, "    for f in ((1.0,) * 5 if REAL_ON else shade):\n        ob.data.materials.append(tex_mat(_hexf(col, f), **tk))")
    a1 = "    _tex[k] = mat\n    return mat"
    assert a1 in t, "tex_mat() not found"
    t = t.replace(a1, '    mat["kcol"], mat["kimg"], mat["ktile"] = col, img or "", tile\n' + a1)
    a2 = '        _mats[k] = sb.emit_mat(color, strength, name or "Flat")'
    assert a2 in t, "flat() not found"
    t = t.replace(a2, a2 + '\n        _mats[k]["kcol"], _mats[k]["kimg"], _mats[k]["ktile"] = color, "", 2.0')
    a3 = "# ================================================================ materials and shapes"
    assert a3 in t
    t = t.replace(a3, "REAL_ON = True\n" + a3, 1)
    fin = t.rfind("sb.finish(")
    assert fin > 0
    hide = ""
    if hide_painted_sky:       # the painted sky cards and the old world would sit in front of / replace the real sky
        hide = ("for ob_ in bpy.data.objects:\n"
                "    if ob_.type == 'MESH' and any(sl.material and 'Sky' in sl.material.name for sl in ob_.material_slots):\n"
                "        ob_.hide_render = True\n        ob_.animation_data_clear()\n")
    tailcode = (REAL_CODE + f"\nreal_pass(tint={tint!r}, keep={tuple(keep)!r})\n" + hide +
                f"real_sky({sky!r}, strength={sky_strength!r}, rot_deg={sky_rot!r}, cam_strength={cam_strength!r})\nreal_eevee()\n")
    return t[:fin] + tailcode + t[fin:]
