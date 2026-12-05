# ================================================================ acting (absolute seconds)
F_LINES = [(5.75, 8.18), (10.66, 15.11), (18.76, 21.63), (21.93, 24.14), (24.43, 26.07), (26.52, 35.11)]


def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


def bump(t, a, b, ramp=0.4):
    """0 outside [a, b], 1 inside, smooth ramps"""
    return smooth((t - a) / ramp) * (1 - smooth((t - b + ramp) / ramp))


# --- the father on his bed: his mouth follows his voice, his head nods as he speaks and trembles on "By Allah"; he dies at 35.9
for t0_, t1_ in F_LINES:
    for fr in run(t0_ - 0.2, t1_ + 0.2):
        e = min(1.0, env(fr) * 1.2) if t0_ <= T(fr) <= t1_ else 0.0
        FMOUTH.rotation_euler = (0, 0.16 * e, 0)
        FMOUTH.keyframe_insert("rotation_euler", frame=L(fr))
for fr in list(run(0.0, 36.6, 2)) + list(run(59.0, END_T + 0.3, 2)):
    t = T(fr)
    talk_ = max((min(1.0, env(fr) * 1.2) if a_ <= t <= b_ else 0.0) for a_, b_ in F_LINES)
    trem = 0.012 * math.sin(t * 41) * bump(t, 26.5, 35.1)
    dead = smooth((t - 35.9) / 0.5) if t < 59.0 else 0.0
    FHEAD.rotation_euler = (0, -0.3 + 0.05 * talk_ + 0.015 * math.sin(t * 1.1) + trem - 0.26 * dead + 0.08 * bump(t, 26.5, 35.1), 0)
    FHEAD.keyframe_insert("rotation_euler", frame=L(fr))
FMOUTH.rotation_euler = (0, 0, 0)
FMOUTH.keyframe_insert("rotation_euler", frame=L(q(35.4)))
FMOUTH.keyframe_insert("rotation_euler", frame=L(q(59.0)))

# --- the sons
for s_ in SONS:
    s_.breathe(0, 36.7)
    s_.breathe(59.0, END_T + 0.5)
    for i_ in (0, 1):
        s_.arm(i_, [(0, 4)]); s_.elbow(i_, [(0, -5)])
S1.talk(8.53, 10.31, gain=1.2)
S1.elbow(1, [(8.5, -5), (8.8, 40), (10.2, 38), (10.6, -5)])                # a hand to his chest
S1.arm(1, [(8.5, 4), (8.8, 14), (10.2, 12), (10.6, 4)])
S1.head_keys([(0, 0, -0.01, -3), (8.5, 0, -0.01, -3), (8.9, 0, 0.004, 0), (10.4, 0, 0.0, 0),
              (18.8, 0, 0.0, 0), (19.05, 0, 0.014, 5), (21.0, 0, 0.01, 3),
              (26.6, 0, -0.012, -4), (35.0, 0, -0.012, -4), (36.0, 0, -0.02, -8), (59.0, 0, -0.01, -3)])
S2.head_keys([(0, 0, -0.012, 2), (18.8, 0, -0.012, 2), (19.1, 0, 0.012, -4), (21.9, 0, 0.01, -3), (22.3, 0.0, 0.004, 7), (24.2, 0, 0.004, 6),
              (26.6, 0, -0.012, 2), (35.8, 0, -0.012, 2), (36.2, 0, -0.02, 4), (59.0, 0, -0.012, 2)])
S3.head_keys([(0, 0, -0.01, 3), (18.8, 0, -0.01, 3), (19.15, 0, 0.012, 6), (21.9, 0, 0.01, 4), (22.35, 0.0, 0.004, -7), (24.2, 0, 0.004, -6),
              (26.6, 0, -0.012, 3), (35.8, 0, -0.012, 3), (36.2, 0, -0.018, 5), (59.0, 0, -0.01, 3)])
S2.arm(1, [(35.9, 4), (36.3, 20), (59.0, 20), (59.05, 4)])                 # a hand to his face when his father dies
S2.elbow(1, [(35.9, -5), (36.3, -150), (59.0, -150), (59.05, -5)])
# curtains: a slow drift, then the wind on "scatter me in the wind" (the lamp flame bends with it)
for fr in list(run(0.0, 36.6, 2)) + list(run(59.0, END_T + 0.3, 2)):
    t = T(fr)
    g = bump(t, 24.3, 26.4, 0.35)
    for k_, c_ in enumerate(CURTAINS):
        c_.rotation_euler = (-(0.04 + 0.03 * math.sin(t * 1.3 + k_)) - g * (0.5 + 0.15 * math.sin(t * 7 + k_ * 2)), 0, 0.1 * g * math.sin(t * 5 + k_))
        c_.keyframe_insert("rotation_euler", frame=L(fr))
    fl = 1.0 + 0.1 * math.sin(t * 21) + 0.06 * math.sin(t * 33)
    LAMP_FL.scale = (fl, 1, 1 + 0.12 * math.sin(t * 17) + 0.4 * bump(t, 18.7, 19.5, 0.15))
    LAMP_FL.rotation_euler = (0, -0.5 * g, 0)
    LAMP_FL.keyframe_insert("scale", frame=L(fr))
    LAMP_FL.keyframe_insert("rotation_euler", frame=L(fr))
for ob_ in (LAMP_FL, LAMP_GL):
    WIN[ob_] = [(0.0, 36.5), (59.0, 200.0)]
ekeys(LAMP_GE, [(18.6, 0.9), (18.75, 1.6), (19.6, 0.9)])

# --- the night: fire behind the wall, smoke and sparks; the sons watch with their backs to us
for s_ in SONS_Y:
    s_.breathe(36.8, 38.7)
    for i_ in (0, 1):
        s_.arm(i_, [(36.8, 4)]); s_.elbow(i_, [(36.8, -5)])
SONS_Y[1].head_keys([(36.8, 0, -0.012, 0)])
ekeys(FIRE_GE, [(36.85, 0.6), (37.6, 1.3)])
for ob_ in FIRE_GL:
    kit.key(ob_, "scale", [(L(q(36.85)), (0.05, 0.05, 0.05)), (L(q(37.6)), (1, 1, 1))], ease="out")
ekeys(FLAME_E, [(36.85, 0.0), (37.3, 2.2)])
ekeys(FLAME_E2, [(36.85, 0.0), (37.3, 1.8)])
for fr in run(36.8, 38.7):
    t = T(fr)
    grow = smooth((t - 36.85) / 0.7)
    for i_, p_ in enumerate(FLAMES):
        p_.scale = (1, 1, max(0.01, grow * (0.85 + 0.25 * math.sin(t * 13 + i_ * 1.7) + 0.12 * math.sin(t * 29 + i_))))
        p_.rotation_euler = (0, 0.12 * math.sin(t * 6 + i_), 0)
        p_.keyframe_insert("scale", frame=L(fr))
        p_.keyframe_insert("rotation_euler", frame=L(fr))
    for i_, s_ in enumerate(SMOKE):
        u = ((t - 36.85) * 0.45 + i_ / len(SMOKE)) % 1.0
        s_.location = (X2 + 0.5 * math.sin(i_ * 2.1) + 0.8 * u, 3.9 + 0.2 * i_ / 8, 2.4 + 5.0 * u)
        sc = (0.5 + 1.6 * u) * grow
        s_.scale = (sc, sc, sc)
        s_.keyframe_insert("location", frame=L(fr))
        s_.keyframe_insert("scale", frame=L(fr))
    for i_, s_ in enumerate(SPARKS):
        ph = i_ * 0.618
        u = ((t - 36.85) * 0.8 + ph) % 1.0
        s_.location = (X2 - 1.5 + 3.0 * ((i_ * 0.37) % 1.0) + 0.3 * math.sin(t * 3 + i_), 3.55, 2.2 + 3.6 * u)
        s_.scale = (grow, grow, grow)
        s_.keyframe_insert("location", frame=L(fr))
        s_.keyframe_insert("scale", frame=L(fr))
for p_ in FLAMES + SMOKE + SPARKS:
    for fc in kit._fcurves(p_):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

# --- the ash: thrown on the wind, it spreads over land and sea (slow motion during the freeze); then the earth gathers it back
SRC = (X3 - 1.5, 1.0, 1.2)


def tw(t):
    return t if t < 39.6 else 39.6 + (min(t, 41.85) - 39.6) * 0.15


for i_, a_ in enumerate(ASH):
    if i_ % 2:
        dst = (X3 + random.uniform(3, 16), random.uniform(3, 25), random.uniform(0.5, 4.0))
    else:
        dst = (X3 + random.uniform(-14, -1), random.uniform(3, 22), random.uniform(0.5, 4.0))
    t_i, dur, ph = 38.6 + random.uniform(0, 0.35), random.uniform(1.0, 1.5), random.uniform(0, 6.28)

    def scat(t):
        u = max(0.0, min(1.0, (tw(t) - t_i) / dur))
        e = 1 - (1 - u) ** 2
        return (SRC[0] + (dst[0] - SRC[0]) * e + 0.5 * u * math.sin(5 * u + ph), SRC[1] + (dst[1] - SRC[1]) * e,
                SRC[2] + (dst[2] - SRC[2]) * e + 1.2 * math.sin(math.pi * u))
    p1 = scat(41.85)
    keys = []
    for fr in run(38.6, 44.3, 2):
        t = T(fr)
        if t < 41.85:
            p = scat(t)
        else:                                          # after the freeze the wind carries it off and it thins to nothing
            k = t - 41.85
            p = (p1[0] + 2.2 * k, p1[1] + 1.2 * k, p1[2] + 0.4 * k + 0.2 * math.sin(k * 3 + ph))
        keys.append((L(fr), p))
    if keys:
        kit.key(a_, "location", keys, ease="linear")
    kit.key(a_, "scale", [(L(q(42.2)), (1, 1, 1)), (L(q(44.2)), (0.05, 0.05, 0.05))])
    WIN[a_] = [(t_i, 44.2)]
for w_ in WAVES:                                      # the sea moves
    x0_, y0_, z0_ = w_.location
    kit.key(w_, "location", [(L(q(38.6)), (x0_, y0_, z0_)), (L(q(59.2)), (x0_ - 3.0, y0_ - 1.2, z0_))], ease="linear")
for ob_ in (SUN, SUNW):                                # an unlit glow card reads dark, so the sun is hidden until it breaks through, then grows
    WIN[ob_] = [(53.75, 200.0)]
    kit.key(ob_, "scale", [(L(q(53.75)), (0.02, 0.02, 0.02)), (L(q(55.6)), (1, 1, 1))], ease="out")

