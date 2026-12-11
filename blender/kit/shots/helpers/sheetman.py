"""SheetMan: a character drawn from an N-view sheet (Nano Banana turnaround, cut with cutout_sheet.py and upgraded with
char_upgrade.py), shown on one upright card that always faces the camera and swaps to the view that matches the camera's
angle to him.

lit=True (needs the n{i}.png normal maps from char_upgrade.py):
  * the card is shaded by the scene's sun and sky through the normal map, so he gets real light direction, warm key,
    cool shade and rim light, and walls' shadows fall across him;
  * an invisible caster card turned to the sun throws his true silhouette as a shadow on the ground;
  * light linking keeps that caster from shading his own card (call sheet_lighting(sun) once after making the men).

Use (in a scene script):
    sys.path.insert(0, os.path.join(SHOTS, "helpers")); import sheetman
    man = sheetman.SheetMan("Man", "<shots>/characters/cut12hd/s1", 1.78, CAM, L=L, sun=SUN)
    man.key(frame, (x, y), yaw_deg, cam_pos, bob, roll)      # every frame
    sheetman.sheet_lighting(SUN)
Views: v0 front; v(n/4) profile facing image-right (camera on his right side); v(n/2) back.
"""
import json
import math
import os

import bpy
import blender_kit as kit
import style_blocks as sb

ALL = []


def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt


def _smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _view_u(nv, pos, yaw_deg, eye):
    """camera bearing around the man in view steps (0 = front view, 1 = next view, ...)"""
    dx, dy = eye[0] - pos[0], eye[1] - pos[1]
    yw = math.radians(yaw_deg)
    fx, fy = math.cos(yw), math.sin(yw)
    rx, ry = fy, -fx
    ang = math.degrees(math.atan2(dx * rx + dy * ry, dx * fx + dy * fy)) % 360.0
    return ang / (360.0 / nv)


class _Hold:
    """view switching with hysteresis: a card shows ONE drawn view, and only crossfades (over `fade` frames) once the
    camera has moved clearly past the half-way bearing. A lingering camera never sits half-blended between two
    drawings (that was the ghosted beard / doubled eye band). Feed it every frame from 1 in order, so separately
    rendered chunks agree."""

    def __init__(self, nv, margin=0.14, fade=6):
        self.nv, self.margin, self.fade = nv, margin, fade
        self.cur, self.prev, self.f_sw, self.last = None, None, -999, None

    def step(self, fr, u):
        nv = self.nv
        if self.cur is None:
            self.cur = int(round(u)) % nv
        d = (u - self.cur + nv / 2) % nv - nv / 2                 # signed distance from the shown view, in steps
        if abs(d) > 0.5 + self.margin:
            self.prev, self.cur, self.f_sw = self.cur, int(round(u)) % nv, fr
        ws = [0.0] * nv
        t = (fr - self.f_sw) / float(self.fade)
        if self.prev is not None and t < 1.0:
            t = _smooth(t)
            ws[self.prev] += 1 - t
            ws[self.cur] += t
        else:
            ws[self.cur] = 1.0
        return ws


def _view_weights(nv, blend, pos, yaw_deg, eye):
    u = _view_u(nv, pos, yaw_deg, eye)
    i0 = int(math.floor(u)) % nv
    s = u - math.floor(u)
    t = _smooth((s - (0.5 - blend)) / (2 * blend))
    ws = [0.0] * nv
    ws[i0] += 1 - t
    ws[(i0 + 1) % nv] += t
    return ws


class _ViewMix:
    """node group-ish helper: N image textures mixed by N value nodes. outputs colour, coverage alpha, (normal colour)"""

    def __init__(self, nt, d, nv, with_normals, solid_cover=True, uv=None):
        Nn, Lk = nt.nodes, nt.links.new
        self.w = []
        col = wa = cov = nrm = None

        def add(x, y, vec):
            n = Nn.new("ShaderNodeVectorMath" if vec else "ShaderNodeMath"); n.operation = "ADD"
            Lk(x, n.inputs[0]); Lk(y, n.inputs[1]); return n.outputs[0]

        def scale(v, s):
            n = Nn.new("ShaderNodeVectorMath"); n.operation = "SCALE"; Lk(v, n.inputs[0]); Lk(s, n.inputs["Scale"]); return n.outputs[0]
        for i in range(nv):
            t = Nn.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(os.path.join(d, f"v{i}.png"), check_existing=True)
            t.interpolation, t.extension = "Linear", "CLIP"
            if uv is not None:
                Lk(uv, t.inputs["Vector"])
            wv = Nn.new("ShaderNodeValue"); wv.outputs[0].default_value = 1.0 if i == 0 else 0.0
            self.w.append(wv)
            m = Nn.new("ShaderNodeMath"); m.operation = "MULTIPLY"; Lk(t.outputs["Alpha"], m.inputs[0]); Lk(wv.outputs[0], m.inputs[1])
            c = scale(t.outputs["Color"], m.outputs[0])
            if solid_cover:     # a view counts fully once its weight passes 1/3: mid-blend outline = union, never see-through
                w3 = Nn.new("ShaderNodeMath"); w3.operation = "MULTIPLY"; w3.inputs[1].default_value = 3.0; w3.use_clamp = True
                Lk(wv.outputs[0], w3.inputs[0])
                cv = Nn.new("ShaderNodeMath"); cv.operation = "MULTIPLY"; Lk(t.outputs["Alpha"], cv.inputs[0]); Lk(w3.outputs[0], cv.inputs[1])
                cvo = cv.outputs[0]
            else:
                cvo = m.outputs[0]
            nn = None
            if with_normals:
                tn = Nn.new("ShaderNodeTexImage")
                tn.image = bpy.data.images.load(os.path.join(d, f"n{i}.png"), check_existing=True)
                tn.image.colorspace_settings.name = "Non-Color"
                tn.interpolation, tn.extension = "Linear", "CLIP"
                if uv is not None:
                    Lk(uv, tn.inputs["Vector"])
                nn = scale(tn.outputs["Color"], m.outputs[0])
            if col is None:
                col, wa, cov, nrm = c, m.outputs[0], cvo, nn
            else:
                col, wa, cov = add(col, c, True), add(wa, m.outputs[0], False), add(cov, cvo, False)
                if with_normals:
                    nrm = add(nrm, nn, True)
        mx = Nn.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 1e-4; Lk(wa, mx.inputs[0])
        inv = Nn.new("ShaderNodeMath"); inv.operation = "DIVIDE"; inv.inputs[0].default_value = 1.0; Lk(mx.outputs[0], inv.inputs[1])
        self.color = scale(col, inv.outputs[0])
        cl = Nn.new("ShaderNodeClamp"); Lk(cov, cl.inputs[0])
        self.alpha = cl.outputs[0]
        self.normal = None
        if with_normals:
            flat = Nn.new("ShaderNodeMix"); flat.data_type = "RGBA"       # where no view covers: flat normal
            Lk(cl.outputs[0], flat.inputs[0]); flat.inputs[6].default_value = (0.5, 0.5, 1.0, 1.0)
            Lk(scale(nrm, inv.outputs[0]), flat.inputs[7])
            self.normal = flat.outputs[2]

    def set(self, ws, frame):
        for i, wv in enumerate(self.w):
            wv.outputs[0].default_value = ws[i]
            wv.outputs[0].keyframe_insert("default_value", frame=frame)


def _sway_uv(nt, sway_node, top=0.42):
    """UV warp: the robe's lower part swings sideways by sway * ((top - v)/top)^2 (feet and hem move, chest stays)"""
    Nn, Lk = nt.nodes, nt.links.new
    tc = Nn.new("ShaderNodeTexCoord")
    sp = Nn.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["UV"], sp.inputs[0])
    a = Nn.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[0].default_value = top; Lk(sp.outputs[1], a.inputs[1])
    b = Nn.new("ShaderNodeMath"); b.operation = "DIVIDE"; b.use_clamp = True; Lk(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = top
    c = Nn.new("ShaderNodeMath"); c.operation = "POWER"; Lk(b.outputs[0], c.inputs[0]); c.inputs[1].default_value = 2.0
    d = Nn.new("ShaderNodeMath"); d.operation = "MULTIPLY"; Lk(c.outputs[0], d.inputs[0]); Lk(sway_node.outputs[0], d.inputs[1])
    e = Nn.new("ShaderNodeMath"); e.operation = "SUBTRACT"; Lk(sp.outputs[0], e.inputs[0]); Lk(d.outputs[0], e.inputs[1])
    cb = Nn.new("ShaderNodeCombineXYZ"); Lk(e.outputs[0], cb.inputs[0]); Lk(sp.outputs[1], cb.inputs[1])
    return cb.outputs[0]


class SheetMan:
    def __init__(self, name, cut_dir, height, cam, L=lambda f: f, lit=True, sun=None, blend=0.08,
                 emit=0.2, rough=0.72, glow=0.9, shadow_strength=1.0, contact=0.55, hold=True, hold_fade=6):
        info = json.load(open(os.path.join(cut_dir, "views.json")))
        self.nv, self.blend, self.name, self.L, self.cam = info.get("nviews", 8), blend, name, L, cam
        self.lit = lit and os.path.exists(os.path.join(cut_dir, "n0.png"))
        self.sun = sun
        self.hold = _Hold(self.nv, fade=hold_fade) if hold else None
        hp = info["height"]
        pad = 4 * hp / 545 if hp > 1000 else 4                    # the cutter's 4 px pad, scaled with the upgrade
        hgt = height * hp / (hp - 2 * pad)
        wid = hgt * info["width"] / hp
        z0 = -hgt * pad / hp
        self.root = kit.empty((0, 0, 0), name)
        self.bob = kit.empty((0, 0, 0), name + "Bob")
        self.bob.parent = self.root

        def card(nm, target):
            ob = sb.mesh_obj(nm, [(-wid / 2, 0, z0), (wid / 2, 0, z0), (wid / 2, 0, z0 + hgt), (-wid / 2, 0, z0 + hgt)], [(0, 1, 2, 3)])
            uv = ob.data.uv_layers.new(name="UV")
            for li, uvv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                uv.data[li].uv = uvv
            ob.parent = self.bob
            con = ob.constraints.new("LOCKED_TRACK")
            con.target, con.track_axis, con.lock_axis = target, "TRACK_NEGATIVE_Y", "LOCK_Z"
            return ob
        # ---- the visible card
        self.card = card(name + "Card", cam)
        self.card.visible_shadow = False
        m, nt = _mat(name + "Views")
        Nn, Lk = nt.nodes, nt.links.new
        self.sways = []
        sw = Nn.new("ShaderNodeValue"); sw.outputs[0].default_value = 0.0; self.sways.append(sw)
        self.mix = _ViewMix(nt, cut_dir, self.nv, self.lit, uv=_sway_uv(nt, sw))
        tr, mxs, out = Nn.new("ShaderNodeBsdfTransparent"), Nn.new("ShaderNodeMixShader"), Nn.new("ShaderNodeOutputMaterial")
        if self.lit:
            bs = Nn.new("ShaderNodeBsdfPrincipled")
            Lk(self.mix.color, bs.inputs["Base Color"])
            bs.inputs["Roughness"].default_value = rough
            if "Specular IOR Level" in bs.inputs:
                bs.inputs["Specular IOR Level"].default_value = 0.25
            nm = Nn.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = 1.0
            Lk(self.mix.normal, nm.inputs["Color"]); Lk(nm.outputs[0], bs.inputs["Normal"])
            em = Nn.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = emit
            Lk(self.mix.color, em.inputs["Color"])
            ad = Nn.new("ShaderNodeAddShader"); Lk(bs.outputs[0], ad.inputs[0]); Lk(em.outputs[0], ad.inputs[1])
            surf = ad.outputs[0]
            self.glow = em.inputs["Strength"]
        else:
            em = Nn.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = glow
            Lk(self.mix.color, em.inputs["Color"])
            surf = em.outputs[0]
            self.glow = em.inputs["Strength"]
        Lk(self.mix.alpha, mxs.inputs[0]); Lk(tr.outputs[0], mxs.inputs[1]); Lk(surf, mxs.inputs[2])
        Lk(mxs.outputs[0], out.inputs["Surface"])
        kit._blended(m)
        self.card.data.materials.append(m)
        # ---- the shadow caster: his silhouette as the sun sees it, invisible to the camera
        self.caster = None
        if self.lit and sun is not None:
            aim = bpy.data.objects.get("SheetSunAim")
            if aim is None:
                aim = kit.empty((0, 0, 0), "SheetSunAim")
                aim.parent = sun
                aim.location = (0, 0, 1000.0)                      # a sun light points down its -Z: +Z is toward the sun
            self.caster = card(name + "Caster", aim)
            cm, cnt = _mat(name + "CasterMat")
            csw = cnt.nodes.new("ShaderNodeValue"); csw.outputs[0].default_value = 0.0; self.sways.append(csw)
            self.cmix = _ViewMix(cnt, cut_dir, self.nv, False, solid_cover=False, uv=_sway_uv(cnt, csw))
            ctr, cdf, cmx, co = (cnt.nodes.new("ShaderNodeBsdfTransparent"), cnt.nodes.new("ShaderNodeBsdfDiffuse"),
                                 cnt.nodes.new("ShaderNodeMixShader"), cnt.nodes.new("ShaderNodeOutputMaterial"))
            gt = cnt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
            cnt.links.new(self.cmix.alpha, gt.inputs[0])
            sh = cnt.nodes.new("ShaderNodeMath"); sh.operation = "MULTIPLY"; sh.inputs[1].default_value = shadow_strength
            cnt.links.new(gt.outputs[0], sh.inputs[0])
            cnt.links.new(sh.outputs[0], cmx.inputs[0]); cnt.links.new(ctr.outputs[0], cmx.inputs[1]); cnt.links.new(cdf.outputs[0], cmx.inputs[2])
            cnt.links.new(cmx.outputs[0], co.inputs["Surface"])
            for attr, val in (("surface_render_method", "DITHERED"), ("use_transparent_shadow", True)):
                try:
                    setattr(cm, attr, val)
                except Exception:
                    pass
            self.caster.data.materials.append(cm)
            for attr in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
                try:
                    setattr(self.caster, attr, False)
                except Exception:
                    pass
        # ---- soft contact shadow right under the feet (the sun shadow alone floats him when the sun is low or behind)
        sm, snt = _mat(name + "Contact")
        gr, tc_, ramp = snt.nodes.new("ShaderNodeTexGradient"), snt.nodes.new("ShaderNodeTexCoord"), snt.nodes.new("ShaderNodeValToRGB")
        gr.gradient_type = "SPHERICAL"
        snt.links.new(tc_.outputs["Object"], gr.inputs["Vector"]); snt.links.new(gr.outputs["Fac"], ramp.inputs["Fac"])
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0, 0, 0, 1), (1, 1, 1, 1)
        tr2, bk, mx2 = snt.nodes.new("ShaderNodeBsdfTransparent"), snt.nodes.new("ShaderNodeEmission"), snt.nodes.new("ShaderNodeMixShader")
        bk.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
        mul = snt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = contact
        snt.links.new(ramp.outputs["Color"], mul.inputs[0])
        snt.links.new(mul.outputs[0], mx2.inputs[0]); snt.links.new(tr2.outputs[0], mx2.inputs[1]); snt.links.new(bk.outputs[0], mx2.inputs[2])
        o2 = snt.nodes.new("ShaderNodeOutputMaterial"); snt.links.new(mx2.outputs[0], o2.inputs["Surface"])
        kit._blended(sm)
        sv = [(math.cos(k * math.pi / 12) * 0.36, math.sin(k * math.pi / 12) * 0.2, 0.006) for k in range(24)]
        self.contact = sb.mesh_obj(name + "Contact", sv, [tuple(range(24))], sm)
        self.contact.parent = self.root
        self.contact.visible_shadow = False
        ALL.append(self)

    def key(self, fr, pos, yaw_deg, cam_pos, bob=0.0, roll=0.0, write=True, sway=0.0):
        """write=False only advances the view-switch state (call it for every frame from 1 so chunks agree)"""
        if self.hold is not None:
            ws = self.hold.step(fr, _view_u(self.nv, pos, yaw_deg, cam_pos))
        else:
            ws = _view_weights(self.nv, self.blend, pos, yaw_deg, cam_pos)
        if not write:
            return
        f = self.L(fr)
        self.root.location = (pos[0], pos[1], 0.0)
        self.root.keyframe_insert("location", frame=f)
        self.bob.location = (0, 0, bob)
        self.bob.rotation_euler = (0, math.radians(roll), 0)
        self.bob.keyframe_insert("location", frame=f); self.bob.keyframe_insert("rotation_euler", frame=f)
        self.mix.set(ws, f)
        for sw in self.sways:
            sw.outputs[0].default_value = sway
            sw.outputs[0].keyframe_insert("default_value", frame=f)
        if self.caster is not None:
            sd = self.sun.rotation_euler.to_matrix() @ __import__("mathutils").Vector((0, 0, 1))   # unparented sun: no depsgraph needed
            eye = (pos[0] + sd.x * 100, pos[1] + sd.y * 100)
            self.cmix.set(_view_weights(self.nv, 0.02, pos, yaw_deg, eye), f)


def sheet_lighting(sun):
    """split the sun in two so his shadow caster darkens the ground but never his own card:
    the scene sun lights everything but the cards; a twin lights only the cards and ignores the casters as blockers."""
    cards = [m.card for m in ALL if m.lit]
    casters = [m.caster for m in ALL if m.caster is not None]
    if not cards:
        return
    def coll(nm, obs):
        c = bpy.data.collections.new(nm)
        for o in obs:
            c.objects.link(o)
        return c
    cards_ex, cards_in, kc = coll("SheetCardsEx", cards), coll("SheetCardsIn", cards), coll("SheetCasters", casters)
    twin = sun.copy()
    twin.data = sun.data.copy()
    twin.name = sun.name + "Cards"
    for col in sun.users_collection:
        col.objects.link(twin)
    try:
        sun.light_linking.receiver_collection = cards_ex
        for it in cards_ex.collection_objects:
            it.light_linking.link_state = "EXCLUDE"
        twin.light_linking.receiver_collection = cards_in               # only the cards
        twin.light_linking.blocker_collection = kc
        for it in kc.collection_objects:
            it.light_linking.link_state = "EXCLUDE"
        print("KIT sheet lighting: linked", len(cards), "cards,", len(casters), "casters")
    except Exception as e:                                          # no linking: drop the casters rather than self-shadow
        print("KIT sheet lighting: no light linking (", e, ") - casters off")
        bpy.data.objects.remove(twin)
        for c in casters:
            c.hide_render = True
