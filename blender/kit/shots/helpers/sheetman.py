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
        t = (fr - self.f_sw) / float(self.fade) if self.fade > 0 else 1.0     # fade 0: a hard cut, as anime does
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

    def __init__(self, nt, d, nv, with_normals, solid_cover=True, uv=None, prefix="v"):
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
            t.image = bpy.data.images.load(os.path.join(d, f"{prefix}{i}.png"), check_existing=True)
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


def _fcurves(idb):
    """all F-curves of an ID's action: Blender 4.4+ keeps them in slotted actions (layers -> strips -> channelbags)"""
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act, fcs = ad.action, []
    if hasattr(act, "layers") and len(act.layers):
        for layer in act.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", []):
                    fcs.extend(cb.fcurves)
    if not fcs and hasattr(act, "fcurves"):
        fcs = list(act.fcurves)
    return fcs


def _step_keys(nt, nodes):
    """make these value nodes' keys step (CONSTANT) instead of easing between frames"""
    tags = ['nodes["%s"]' % n.name for n in nodes]
    n = 0
    for fc in _fcurves(nt):
        if any(t in fc.data_path for t in tags):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
                n += 1
    return n


def _sway_uv(nt, sway_node, top=0.42, widen=1.0):
    """UV warp: the robe's lower part swings sideways by sway * ((top - v)/top)^2 (feet and hem move, chest stays)"""
    Nn, Lk = nt.nodes, nt.links.new
    tc = Nn.new("ShaderNodeTexCoord")
    sp = Nn.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["UV"], sp.inputs[0])
    a = Nn.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[0].default_value = top; Lk(sp.outputs[1], a.inputs[1])
    b = Nn.new("ShaderNodeMath"); b.operation = "DIVIDE"; b.use_clamp = True; Lk(a.outputs[0], b.inputs[0]); b.inputs[1].default_value = top
    c = Nn.new("ShaderNodeMath"); c.operation = "POWER"; Lk(b.outputs[0], c.inputs[0]); c.inputs[1].default_value = 2.0
    d = Nn.new("ShaderNodeMath"); d.operation = "MULTIPLY"; Lk(c.outputs[0], d.inputs[0]); Lk(sway_node.outputs[0], d.inputs[1])
    e = Nn.new("ShaderNodeMath"); e.operation = "SUBTRACT"; Lk(sp.outputs[0], e.inputs[0]); Lk(d.outputs[0], e.inputs[1])
    ux = e.outputs[0]
    if abs(widen - 1.0) > 1e-6:                    # the card is wider than the sheet view (room for walk frames)
        w1 = Nn.new("ShaderNodeMath"); w1.operation = "MULTIPLY_ADD"; Lk(ux, w1.inputs[0])
        w1.inputs[1].default_value = widen; w1.inputs[2].default_value = 0.5 - 0.5 * widen
        ux = w1.outputs[0]
    cb = Nn.new("ShaderNodeCombineXYZ"); Lk(ux, cb.inputs[0]); Lk(sp.outputs[1], cb.inputs[1])
    return cb.outputs[0]


class _WalkLayer:
    """a drawn walk cycle packed in one grid texture (walk_atlas.py): the drawing is picked by a keyed number, held
    from half a frame before each frame so every motion-blur sample sees the same drawing. Faded in by self.w"""

    def __init__(self, nt, walk_dir, with_normals):
        Nn, Lk = nt.nodes, nt.links.new
        at = json.load(open(os.path.join(walk_dir, "walk.json")))["atlas"]
        C, W, H, P, cw, ch = at["cols"], float(at["W"]), float(at["H"]), at["pad"], at["cw"], at["ch"]
        tc = Nn.new("ShaderNodeTexCoord")
        sp = Nn.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["UV"], sp.inputs[0])
        self.idx = Nn.new("ShaderNodeValue"); self.idx.outputs[0].default_value = 0.0

        def m(op, x, y=None, c=None, clamp=False):
            n = Nn.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
            for k, v in enumerate((x, y, c)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    n.inputs[k].default_value = v
                else:
                    Lk(v, n.inputs[k])
            return n.outputs[0]
        k = m("FLOOR", m("ADD", self.idx.outputs[0], 0.5))          # a whole drawing number, always
        r = m("FLOOR", m("DIVIDE", k, float(C)))
        c = m("MULTIPLY_ADD", r, -float(C), k)
        u = m("ADD", sp.outputs[0], 0.0, clamp=True)
        v = m("ADD", sp.outputs[1], 0.0, clamp=True)
        U = m("ADD", m("MULTIPLY", u, cw / W), m("MULTIPLY_ADD", c, (cw + 2 * P) / W, P / W))
        V = m("ADD", m("MULTIPLY", v, ch / H), m("MULTIPLY_ADD", r, -(ch + 2 * P) / H, 1 - (P + ch) / H))
        uv = Nn.new("ShaderNodeCombineXYZ"); Lk(U, uv.inputs[0]); Lk(V, uv.inputs[1])

        def tex(name, noncolor):
            t = Nn.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(os.path.join(walk_dir, name), check_existing=True)
            if noncolor:
                t.image.colorspace_settings.name = "Non-Color"
            t.interpolation, t.extension = "Linear", "CLIP"
            Lk(uv.outputs[0], t.inputs["Vector"])
            return t
        cimg = tex("atlas_c.png", False)
        self.color, self.alpha = cimg.outputs["Color"], cimg.outputs["Alpha"]
        self.normal = tex("atlas_n.png", True).outputs["Color"] if with_normals else None
        self.w = Nn.new("ShaderNodeValue"); self.w.outputs[0].default_value = 0.0

    def hold_keys(self, nt):
        """make the drawing-number keys step (no blending between drawings)"""
        return _step_keys(nt, [self.idx])

    def mix(self, nt, a, b, kind):
        n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA" if kind == "rgb" else "FLOAT"
        nt.links.new(self.w.outputs[0], n.inputs[0])
        if kind == "rgb":
            nt.links.new(a, n.inputs[6]); nt.links.new(b, n.inputs[7]); return n.outputs[2]
        nt.links.new(a, n.inputs[2]); nt.links.new(b, n.inputs[3]); return n.outputs[0]

    def set(self, w, idx, frame, hard=False):
        self.w.outputs[0].default_value = w
        self.w.outputs[0].keyframe_insert("default_value", frame=frame - 0.5 if hard else frame)
        prefs = bpy.context.preferences.edit
        old_interp = prefs.keyframe_new_interpolation_type
        prefs.keyframe_new_interpolation_type = "CONSTANT"
        self.idx.outputs[0].default_value = float(idx)
        self.idx.outputs[0].keyframe_insert("default_value", frame=frame - 0.5)
        prefs.keyframe_new_interpolation_type = old_interp


class SheetMan:
    def __init__(self, name, cut_dir, height, cam, L=lambda f: f, lit=True, sun=None, blend=0.08,
                 emit=0.2, rough=0.72, glow=0.9, shadow_strength=1.0, contact=0.55, hold=True, hold_fade=6, feet=False, walk_dir=None, hard=False):
        info = json.load(open(os.path.join(cut_dir, "views.json")))
        self.feet_info = json.load(open(os.path.join(cut_dir, "feet.json"))) if feet and os.path.exists(os.path.join(cut_dir, "feet.json")) else None
        body = "b" if self.feet_info else "v"
        self.nv, self.blend, self.name, self.L, self.cam = info.get("nviews", 8), blend, name, L, cam
        self.lit = lit and os.path.exists(os.path.join(cut_dir, "n0.png"))
        self.sun = sun
        self.hard = hard                       # hard: one drawing per frame, switches are cuts (keyed half a frame early,
        self.hold = _Hold(self.nv, fade=0 if hard else hold_fade) if hold else None   # stepped: motion blur never mixes two)
        hp = info["height"]
        pad = 4 * hp / 545 if hp > 1000 else 4                    # the cutter's 4 px pad, scaled with the upgrade
        hgt = height * hp / (hp - 2 * pad)
        self.walk_info = json.load(open(os.path.join(walk_dir, "walk.json"))) if walk_dir else None
        widen = self.walk_info["widen"] if self.walk_info else 1.0
        wid = hgt * info["width"] / hp * widen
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
        self.mix = _ViewMix(nt, cut_dir, self.nv, self.lit, uv=_sway_uv(nt, sw, widen=widen), prefix=body)
        self.walk = _WalkLayer(nt, walk_dir, self.lit) if walk_dir else None
        self.walk_nt = nt
        m_col, m_alpha, m_nrm = self.mix.color, self.mix.alpha, self.mix.normal
        if self.walk:
            m_col = self.walk.mix(nt, m_col, self.walk.color, "rgb")
            m_alpha = self.walk.mix(nt, m_alpha, self.walk.alpha, "f")
            if self.lit:
                m_nrm = self.walk.mix(nt, m_nrm, self.walk.normal, "rgb")
        tr, mxs, out = Nn.new("ShaderNodeBsdfTransparent"), Nn.new("ShaderNodeMixShader"), Nn.new("ShaderNodeOutputMaterial")
        if self.lit:
            bs = Nn.new("ShaderNodeBsdfPrincipled")
            Lk(m_col, bs.inputs["Base Color"])
            bs.inputs["Roughness"].default_value = rough
            if "Specular IOR Level" in bs.inputs:
                bs.inputs["Specular IOR Level"].default_value = 0.25
            nm = Nn.new("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs["Strength"].default_value = 1.0
            Lk(m_nrm, nm.inputs["Color"]); Lk(nm.outputs[0], bs.inputs["Normal"])
            em = Nn.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = emit
            Lk(m_col, em.inputs["Color"])
            ad = Nn.new("ShaderNodeAddShader"); Lk(bs.outputs[0], ad.inputs[0]); Lk(em.outputs[0], ad.inputs[1])
            surf = ad.outputs[0]
            self.glow = em.inputs["Strength"]
        else:
            em = Nn.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = glow
            Lk(m_col, em.inputs["Color"])
            surf = em.outputs[0]
            self.glow = em.inputs["Strength"]
        Lk(m_alpha, mxs.inputs[0]); Lk(tr.outputs[0], mxs.inputs[1]); Lk(surf, mxs.inputs[2])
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
            self.cmix = _ViewMix(cnt, cut_dir, self.nv, False, solid_cover=False, uv=_sway_uv(cnt, csw, widen=widen), prefix=body)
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
        # the object's origin sits 6 m under the ground: blended surfaces are drawn far-to-near by origin, so the
        # shadow on the ground is always drawn before (under) the robe and the feet
        sv = [(math.cos(k * math.pi / 12) * 0.36, math.sin(k * math.pi / 12) * 0.2, 6.006) for k in range(24)]
        self.contact = sb.mesh_obj(name + "Contact", sv, [tuple(range(24))], sm)
        self.contact.parent = self.root
        self.contact.location = (0, 0, -6.0)
        self.contact.visible_shadow = False
        # ---- the feet: two small camera-facing cards placed on the ground each frame (always drawn just behind the
        # body card, so the robe covers the tops of the legs)
        self.foot_cards, self.foot_mix, self.foot_w = [], [], []
        if self.feet_info:
            fi = self.feet_info
            mpp = hgt / hp                                          # metres per sheet pixel
            cw, chh = fi["canvas"]
            ax, ay = fi["anchor"]
            for k, pre in enumerate(("fa", "fb")):
                x0, x1 = -ax * mpp, (cw - ax) * mpp
                zb, zt = -ay * mpp, (chh - ay) * mpp
                ob = sb.mesh_obj(f"{name}Foot{k}", [(x0, 0, zb), (x1, 0, zb), (x1, 0, zt), (x0, 0, zt)], [(0, 1, 2, 3)])
                uvl = ob.data.uv_layers.new(name="UV")
                for li, uvv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                    uvl.data[li].uv = uvv
                con = ob.constraints.new("LOCKED_TRACK")
                con.target, con.track_axis, con.lock_axis = cam, "TRACK_NEGATIVE_Y", "LOCK_Z"
                ob.visible_shadow = False
                fm, fnt = _mat(f"{name}FootMat{k}")
                fmix = _ViewMix(fnt, cut_dir, self.nv, False, prefix=pre)
                ftr, fmx, fo = fnt.nodes.new("ShaderNodeBsdfTransparent"), fnt.nodes.new("ShaderNodeMixShader"), fnt.nodes.new("ShaderNodeOutputMaterial")
                fbs = fnt.nodes.new("ShaderNodeBsdfPrincipled"); fbs.inputs["Roughness"].default_value = rough
                fem = fnt.nodes.new("ShaderNodeEmission"); fem.inputs["Strength"].default_value = emit if self.lit else glow
                fnt.links.new(fmix.color, fbs.inputs["Base Color"]); fnt.links.new(fmix.color, fem.inputs["Color"])
                fad = fnt.nodes.new("ShaderNodeAddShader")
                fnt.links.new(fbs.outputs[0], fad.inputs[0]); fnt.links.new(fem.outputs[0], fad.inputs[1])
                fw = fnt.nodes.new("ShaderNodeValue"); fw.outputs[0].default_value = 0.0      # 1 = the drawn walk shows
                inv = fnt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
                fnt.links.new(fw.outputs[0], inv.inputs[1])
                fa_ = fnt.nodes.new("ShaderNodeMath"); fa_.operation = "MULTIPLY"
                fnt.links.new(fmix.alpha, fa_.inputs[0]); fnt.links.new(inv.outputs[0], fa_.inputs[1])
                self.foot_w.append(fw)
                fnt.links.new(fa_.outputs[0], fmx.inputs[0]); fnt.links.new(ftr.outputs[0], fmx.inputs[1])
                fnt.links.new(fad.outputs[0] if self.lit else fem.outputs[0], fmx.inputs[2])
                fnt.links.new(fmx.outputs[0], fo.inputs["Surface"])
                kit._blended(fm)
                ob.data.materials.append(fm)
                self.foot_cards.append(ob)
                self.foot_mix.append(fmix)
        ALL.append(self)

    def key(self, fr, pos, yaw_deg, cam_pos, bob=0.0, roll=0.0, write=True, sway=0.0, feet=None, walk=None):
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
        fk = f - 0.5 if self.hard else f
        self.mix.set(ws, fk)
        if self.foot_cards and feet is not None:
            from mathutils import Vector
            C = Vector(cam_pos)
            P0 = Vector((pos[0], pos[1], C.z))
            hz = C - P0
            hz.z = 0.0
            hv = hz.normalized() if hz.length > 1e-6 else Vector((0, -1, 0))
            for ob, fmix, P in zip(self.foot_cards, self.foot_mix, feet):
                P = Vector(P)
                den = (P - C).dot(hv)
                k = (-0.035 - (C - P0).dot(hv)) / den if abs(den) > 1e-6 else 1.0   # along the eye ray, just behind the body
                k = max(0.05, k)
                ob.location = C + (P - C) * k
                ob.scale = (k, k, k)
                ob.keyframe_insert("location", frame=f); ob.keyframe_insert("scale", frame=f)
                fmix.set(ws, fk)
        if self.walk is not None:
            ww, widx = walk if walk is not None else (0.0, 0)
            if self.hard:
                ww = 1.0 if ww >= 0.5 else 0.0
            self.walk.set(ww, widx, f, hard=self.hard)
            for fw in self.foot_w:
                fw.outputs[0].default_value = ww
                fw.outputs[0].keyframe_insert("default_value", frame=fk)
        for sw in self.sways:
            sw.outputs[0].default_value = sway
            sw.outputs[0].keyframe_insert("default_value", frame=f)
        if self.caster is not None:
            sd = self.sun.rotation_euler.to_matrix() @ __import__("mathutils").Vector((0, 0, 1))   # unparented sun: no depsgraph needed
            eye = (pos[0] + sd.x * 100, pos[1] + sd.y * 100)
            self.cmix.set(_view_weights(self.nv, 0.02, pos, yaw_deg, eye), f)


def finish_walks():
    """call once after all key() calls: drawn walks step from drawing to drawing"""
    n = 0
    for man in ALL:
        if getattr(man, "walk", None) is not None:
            n += man.walk.hold_keys(man.walk_nt)
        if getattr(man, "hard", False):
            n += _step_keys(man.walk_nt, list(man.mix.w) + ([man.walk.w] if man.walk else []))
            for ob, fmix, fw in zip(man.foot_cards, man.foot_mix, man.foot_w):
                n += _step_keys(ob.data.materials[0].node_tree, list(fmix.w) + [fw])
    print("KIT walk keys held:", n)
    return n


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


# ================================================================ walking feet (cut-out rig: planted feet that step)
class Walker:
    """Procedural footsteps for a sheet character whose feet were cut off with feet_cut.py.
    Each foot stays planted on the ground until the body has moved too far from where that foot belongs, then steps
    (alternating, never both in the air) to where it will belong when it lands. Start, stop and turning in place
    all come out of the same rule, so a foot never slides while it is on the ground.

    path: list of ((x, y), yaw_deg) for frames 1..N in order. Returns per frame: dict(feet=[(x,y,z) left, right],
    bob, roll, sway). Deterministic: the same path gives the same steps in every render chunk."""

    def __init__(self, fps, lat=0.1, swing=0.33, gap=0.22, lead=0.28, thresh=0.22, settle=0.05, lift=0.075):
        self.fps, self.lat, self.swing, self.gap, self.lead = fps, lat, swing, gap, lead
        self.thresh, self.settle, self.lift = thresh, settle, lift

    def run(self, path):
        from mathutils import Vector
        fps, n = self.fps, len(path)
        B = [Vector((p[0][0], p[0][1])) for p in path]
        yaw = [p[1] for p in path]

        def at(i):                                    # body pos at frame index i (0-based), extrapolated past the ends
            if i < 0:
                return B[0] + (B[0] - B[1]) * (-i)
            if i >= n:
                return B[-1] + (B[-1] - B[-2]) * (i - n + 1)
            return B[i]

        def vel(i):
            return (at(i + 1) - at(i - 1)) * (fps / 2.0)

        def right(i):
            y = math.radians(yaw[max(0, min(n - 1, i))])
            return Vector((math.sin(y), -math.cos(y)))

        def target(i, side):                          # side -1 = his left, +1 = his right
            return at(i) + right(i) * (side * self.lat) + vel(i) * self.lead

        sides = (-1, 1)
        v0 = vel(0)
        feet = [{"p": target(0, sides[0]), "sw": None, "land": -999},
                {"p": target(0, sides[1]) - v0 * (self.swing + self.gap), "sw": None, "land": -999}]
        D = max(2, int(round(self.swing * fps)))
        G = int(round(self.gap * fps))
        still = 0
        out = []
        self.events = []                              # (frame index, foot 0 left / 1 right, step length)
        for i in range(n):
            spd = vel(i).length
            still = still + 1 if spd < 0.05 else 0
            # finish swings
            for j, ft in enumerate(feet):
                if ft["sw"] is not None and i >= ft["sw"]["end"]:
                    ft["p"], ft["sw"], ft["land"] = ft["sw"]["to"], None, i
            # maybe start one step
            if all(ft["sw"] is None for ft in feet):
                errs = [(ft["p"] - target(i, sides[j])).length for j, ft in enumerate(feet)]
                j = 0 if errs[0] >= errs[1] else 1
                other = feet[1 - j]
                need = errs[j] > self.thresh or (still > int(0.25 * fps) and errs[j] > self.settle)
                if need and i - other["land"] >= G:
                    to = target(i + D, sides[j])
                    feet[j]["sw"] = {"from": feet[j]["p"].copy(), "to": to, "start": i, "end": i + D}
                    self.events.append((i, j, (to - feet[j]["p"]).length))
            # pose this frame
            pts, bob, roll, sway = [], 0.0, 0.0, 0.0
            for j, ft in enumerate(feet):
                if ft["sw"] is None:
                    pts.append((ft["p"].x, ft["p"].y, 0.0))
                    continue
                sw = ft["sw"]
                g = (i - sw["start"]) / float(sw["end"] - sw["start"])
                e = g * g * g * (g * (g * 6 - 15) + 10)
                p = sw["from"].lerp(sw["to"], e)
                d = (sw["to"] - sw["from"]).length
                k = min(1.0, d / 0.45)
                h = self.lift * (0.35 + 0.65 * k) * math.sin(math.pi * g) * (1 - 0.25 * g)
                pts.append((p.x, p.y, h))
                s = math.sin(math.pi * g)
                bob += 0.024 * k * s                  # the body rises as the free leg passes under it
                roll += -sides[j] * 1.5 * k * s       # weight leans over the planted foot
                sway += sides[j] * 0.03 * k * s       # the hem kicks toward the swinging leg
            out.append({"feet": pts, "bob": bob, "roll": roll, "sway": sway})
        return out


def walk_track(events, n, cadence=17, min_step=0.3, fade=4):
    """drawn-walk timing from Walker.events: per frame (weight 0..1, loop phase 0..1).
    Phase 0 = the right foot starts its swing (its sole shows), 0.5 = the left foot does. Small settling steps and
    standing show the standing drawing (weight 0)."""
    ev = [e for e in events if e[2] >= min_step]
    ph = [None] * n
    for k, (f0, j, _) in enumerate(ev):
        f1 = ev[k + 1][0] if k + 1 < len(ev) and ev[k + 1][0] - f0 <= 2 * cadence else f0 + cadence
        base = 0.0 if j == 1 else 0.5
        for i in range(f0, min(n, f1)):
            ph[i] = (base + 0.5 * (i - f0) / float(f1 - f0)) % 1.0
    if ev and ev[0][0] > 0:                            # already walking when the shot starts
        f0, j, _ = ev[0]
        base = 0.0 if j == 1 else 0.5
        for i in range(0, f0):
            ph[i] = (base + 0.5 * (i - f0) / float(cadence)) % 1.0 if f0 - i <= 2 * cadence else None
    on = [1.0 if p is not None else 0.0 for p in ph]
    w = []
    for i in range(n):                                 # short fades at the starts and stops
        lo, hi = max(0, i - fade), min(n, i + fade + 1)
        w.append(sum(on[lo:hi]) / float(hi - lo) if on[i] else 0.0)
    last = 0.0
    out = []
    for i in range(n):
        if ph[i] is not None:
            last = ph[i]
        out.append((w[i], last))
    return out
