
# ================================================================ acting (absolute seconds)
BY = MY + 0.55
# the boulder: rolls in from the right and slams shut at the start; shifts at each prayer (33%, 66%); rolls away at the end
kit.key(BOULDER, "location", [(L(q(0.0)), (2.9, BY, 1.3)), (L(q(0.36)), (-0.06, BY, 1.3)), (L(q(0.48)), (0.0, BY, 1.3)),
                              (L(q(36.0)), (0.0, BY, 1.3)), (L(q(36.6)), (0.32, BY, 1.3)),
                              (L(q(55.2)), (0.32, BY, 1.3)), (L(q(55.7)), (0.78, BY, 1.3)),
                              (L(q(79.95)), (0.78, BY, 1.3)), (L(q(81.0)), (3.6, BY, 1.3))], ease="in_out")
kit.key(BOULDER, "rotation_euler", [(L(q(0.0)), (0, 2.2, 0)), (L(q(0.36)), (0, -0.05, 0)), (L(q(0.48)), (0, 0, 0)),
                                    (L(q(36.0)), (0, 0, 0)), (L(q(36.6)), (0, -0.25, 0)),
                                    (L(q(55.2)), (0, -0.25, 0)), (L(q(55.7)), (0, -0.6, 0)),
                                    (L(q(79.95)), (0, -0.6, 0)), (L(q(81.0)), (0, -2.9, 0))], ease="in_out")
for i_, d_ in enumerate(DUST):
    s0 = random.uniform(0.2, 0.4)
    kit.key(d_, "scale", [(L(q(0.36)), (s0, s0, s0)), (L(q(3.2)), (2.6, 2.6, 2.6))], ease="out")
    window(d_, [(0.36, 4.1)])


def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


ekeys(DUST_E, [(0.34, 0.0), (0.4, 0.9), (1.5, 0.6), (3.6, 0.0)])
ekeys(CRACK_E, [(0.0, 0.0), (0.36, 0.0), (0.5, 1.6), (36.0, 1.6), (36.6, 2.0), (55.2, 2.0), (55.7, 2.4), (79.95, 2.4), (80.6, 0.0)])
ekeys(SHAFT_E, [(0.0, 1.4), (0.3, 1.2), (0.38, 0.0), (55.2, 0.0), (55.7, 0.45), (79.95, 0.45), (80.8, 1.5)])
kit.key(CRACK, "scale", [(L(q(36.0)), (1, 1, 1)), (L(q(36.6)), (2.2, 1, 1)), (L(q(55.2)), (2.2, 1, 1)), (L(q(55.7)), (4.5, 1, 1))], ease="in_out")
# rain: each layer falls 5 m in 0.55 s and loops; it stops when the rock is gone
for k_, par in enumerate(RAIN):
    for fr in run(0, END_T + 1):
        par.location = (0, 0, -(((T(fr) + k_ * 0.27) / 0.55) % 1.0) * 5.0)
        par.keyframe_insert("location", frame=L(fr))
    for fc in kit._fcurves(par):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    window(par, [(0, 80.8)])
WIN[SUNBREAK] = [(80.0, 200.0)]                   # the sun breaks through only when the rock is gone
# the men: breathing; at the slam they turn to the sound
for m_ in CAVE_MEN:
    m_.breathe(0, END_T + 0.5)
    m_.arm(0, [(0, 4)]); m_.arm(1, [(0, 4)]); m_.elbow(0, [(0, -5)]); m_.elbow(1, [(0, -5)])
M1.head_keys([(0, 0, 0, 0), (0.45, 0, 0.01, 3), (2.6, 0, 0.0, 0)])
M2.head_keys([(0, 0, 0, 0), (0.5, 0.01, 0.0, -4), (2.6, 0.0, -0.01, -2)])
M3.head_keys([(0, 0, 0, 0), (0.55, -0.01, 0.0, 4), (2.6, 0.0, -0.012, 3)])
# Man 1 speaks: an open hand on "the truth"
M1.talk(6.15, 12.82, gain=1.2)
M1.elbow(1, [(6.15, -5), (7.3, -5), (7.7, 48), (9.3, 44), (9.8, -5)])
M1.arm(1, [(6.15, 4), (7.3, 4), (7.7, 12), (9.3, 10), (9.8, 4)])
M1.head_keys([(6.2, 0, 0, 0), (7.6, 0, 0.012, 2), (9.4, 0, 0, -2), (12.8, 0, -0.005, 0)])
# one by one, they raise their hands to Allah (palms up, in front of the chest), and keep them up until the rock is gone
for m_, t_ in ((M1, 13.45), (M2, 14.05), (M3, 14.65)):
    for i_ in (0, 1):
        m_.arm(i_, [(t_, 4), (t_ + 0.45, 26), (81.6, 26), (82.1, 4)])
        m_.elbow(i_, [(t_, -5), (t_ + 0.45, -142), (81.6, -142), (82.1, -5)])
# each man pleads in his own voice; the others' heads bowed
M1.talk(31.48, 35.96, gain=1.2)
M2.talk(51.12, 55.16, gain=1.2)
M3.talk(75.87, 79.86, gain=1.2)
M1.head_keys([(13.45, 0, 0, 0), (13.95, 0, 0.015, 0), (31.4, 0, 0.015, 0), (33.0, 0, 0.012, 3), (35.9, 0, 0.015, -2), (36.2, 0, 0.0, 0),
              (55.2, 0, 0.0, 0), (55.5, 0.0, 0.0, -4), (81.3, 0, 0.0, 0), (81.6, 0, 0.012, 0)])
M2.head_keys([(14.05, 0, -0.01, -2), (14.55, 0, 0.012, 0), (51.0, 0, 0.012, 0), (53.0, 0, 0.01, -3), (55.1, 0, 0.012, 0), (55.4, 0.0, 0.0, 3),
              (81.3, 0, 0.0, 0), (81.6, 0, 0.012, 0)])
M3.head_keys([(14.65, 0, -0.012, 3), (15.15, 0, 0.012, 0), (55.5, 0, 0.0, 0), (56.2, 0, -0.012, 3), (75.8, 0, -0.01, 2), (77.5, 0, 0.0, -2),
              (79.8, 0, -0.01, 0), (81.3, 0, 0.0, 0), (81.6, 0, 0.012, 0)])
# they walk out into the light, single file, and stop; on "they begged" the hands go up again
for m_, p0, p1, t0_, t1_ in ((M1, (0.05, -0.2, 0), (0.0, MY + 2.8, 0), 82.3, 84.9), (M2, (-0.72, -0.9, 0), (-0.6, MY + 2.2, 0), 82.5, 85.1),
                             (M3, (0.74, -1.0, 0), (0.62, MY + 2.0, 0), 82.7, 85.3)):
    m_.walk(t0_, t1_, p0, p1, period=0.6)
    m_.stand_feet(q(t1_ + 0.05))
    for i_ in (0, 1):
        m_.arm(i_, [(t1_ + 0.05, 4), (t1_ + 0.5, 26), (END_T, 26)])
        m_.elbow(i_, [(t1_ + 0.05, -5), (t1_ + 0.5, -142), (END_T, -142)])

# seen from behind, hands raised in front of the chest are hidden by the body: the back drawings keep their arms down
for m_ in CAVE_MEN:
    r_ = m_.v["back"]
    for pv in r_.arms + r_.elbows:
        pv.animation_data_clear()
    for i_ in (0, 1):
        r_.arm(i_, [(0, 4)]); r_.elbow(i_, [(0, -5)])

# --- Man 1's memory
WORK_A = Person("WorkerA", (X2 - 0.9, 0.6, 0), WORKER, yaw=95, turban=True, beard="#2B1A12", short_beard=True)
WORK_B = Person("WorkerB", (X2 - 3.8, 0.9, 0), WORKER, yaw=-15, turban=True, beard="#2B1A12", short_beard=True)
close_set("field_late")
SETS["field"] += SETS.pop("field_late")
WORK_A.window([(16.2, 20.9), (29.3, 31.4)])
WORK_B.window([(24.2, 29.3)])
for p_ in (M1F, WORK_A, WORK_B):
    p_.breathe(16.2, 31.5)
    p_.arm(0, [(16.2, 4)]); p_.arm(1, [(16.2, 4)]); p_.elbow(0, [(16.2, -5)]); p_.elbow(1, [(16.2, -5)])
WORK_A.walk(16.6, 20.6, (X2 - 0.9, 0.6, 0), (X2 - 1.6, 8.5, 0))
WORK_A.walk(29.4, 31.4, (X2 - 0.4, 4.8, 0), (X2 - 3.2, 9.0, 0))
WORK_B.walk(24.3, 25.6, (X2 - 3.8, 0.9, 0), (X2 - 0.85, 0.5, 0))
WORK_B.stand_feet(q(25.65))
WORK_B.elbow(1, [(25.9, -5), (26.3, 46), (27.3, 44), (27.6, -5)])
WORK_B.arm(1, [(25.9, 4), (26.3, 12), (27.3, 10), (27.6, 4)])
M1F.head_keys([(16.2, 0, 0, 0), (17.0, 0, 0.0, -3), (24.3, 0, 0, 0), (25.6, 0.0, 0.0, 3)])
M1F.arm(0, [(28.2, 4), (28.6, 62), (30.0, 60), (30.4, 4)])
M1F.elbow(0, [(28.2, -5), (28.6, 6), (30.0, 6), (30.4, -5)])
window(SACK, [(16.2, 21.1)])
for layer, row in RICE_ROWS:
    a_, b_ = (21.1, 22.5) if layer == "G" else (22.3, 23.0)
    kit.key(row, "scale", [(L(q(a_)), (1, 1, 0.05 if layer == "G" else 0.001)), (L(q(b_)), (1, 1, 1))], ease="out")
    if layer == "Y":
        window(row, [(22.3, 40.0)])
for i_, c_ in enumerate(COWS):
    fx_ = c_.scale.x
    t_ = 23.15 + i_ * 0.09
    kit.key(c_, "scale", [(L(q(t_)), (fx_ * 0.01, 1, 0.01)), (L(q(t_ + 0.25)), (fx_ * 1.06, 1, 1.0)), (L(q(t_ + 0.35)), (fx_, 1, 0.95))], ease="out")
    x0_, y0_, _ = c_.location
    keys = [(L(q(29.4)), (x0_, y0_, 0))]
    for fr in run(29.4, 31.4, 3):
        u = (T(fr) - 29.4) / 2.0
        keys.append((L(fr), (x0_ - 2.6 * u, y0_ + 1.6 * u, 0.02 * abs(math.sin(T(fr) * 9 + i_)))))
    kit.key(c_, "location", keys, ease="linear")
    window(c_, [(23.1, 31.4)])

# --- Man 2's memory: he holds the cup all night; the children cry at his feet, then sleep; dawn comes
CUP.parent = M2H.v["front"].root
CUP.location = (0.0, -0.06, 1.07)                 # in his hands: his fingers wrap the sides of the cup
CUP.scale = (1.25, 1.25, 1.25)
layered("CupHands", [(ell(-0.066, 0.035, 0.026, 0.042), flat(MAN2["skin"])), (ell(0.066, 0.035, 0.026, 0.042), flat(MAN2["skin"])),
                     (curve([(-0.078, 0.05), (-0.05, 0.052), (-0.05, 0.046), (-0.078, 0.044)], 2), flat(MAN2["skin_d"])),
                     (curve([(0.078, 0.05), (0.05, 0.052), (0.05, 0.046), (0.078, 0.044)], 2), flat(MAN2["skin_d"]))], CUP, -0.003)
close_set("home_late")
SETS["home"] += SETS.pop("home_late")
M2H.breathe(36.9, 51.0)
for i_ in (0, 1):
    M2H.arm(i_, [(36.9, 26)])
    M2H.elbow(i_, [(36.9, -142)])
M2H.head_keys([(36.9, 0, 0.0, 0), (41.7, 0, 0.0, 0), (42.6, 0.0, -0.012, -6), (46.0, 0.0, -0.012, -6), (47.5, 0, -0.006, 2), (50.9, 0, -0.01, 0)])
for k_ in KIDS:
    k_.window([(43.1, 46.0)])
    k_.breathe(43.1, 46.0)
    k_.arm(0, [(43.1, 4)]); k_.elbow(0, [(43.1, -5)])
    k_.arm(1, [(43.1, 20)]); k_.elbow(1, [(43.1, -150)])                          # a hand to the face
KIDS[0].head_keys([(43.1 + 0.32 * j, 0, (-0.012 if j % 2 else 0.0), (-4 if j % 2 else -2)) for j in range(9)])
KIDS[1].head_keys([(43.25 + 0.3 * j, 0, (-0.01 if j % 2 else 0.0), (3 if j % 2 else 5)) for j in range(9)])
for fr in run(36.9, 51.0, 2):                     # lamp flicker
    t = T(fr)
    fl = 1.0 + 0.1 * math.sin(t * 21) + 0.06 * math.sin(t * 33)
    LAMP_FL.scale = (fl, 1, 1 + 0.12 * math.sin(t * 17))
    LAMP_FL.keyframe_insert("scale", frame=L(fr))
ekeys(DAWN_E, [(49.2, 0.0), (50.8, 1.3)])
ekeys(DSHAFT_E, [(49.2, 0.0), (50.8, 0.8)])
ekeys(HWIN_E, [(49.2, 1.2), (50.8, 0.6)])

# --- Man 3's memory: he alone with the lamp; the gold comes; he leaves it and walks out of the door
M3W = Person("Man3W", (X4 + 0.7, 0.3, 0), MAN3, yaw=10, turban=True, beard="#1E1410", short_beard=True)
close_set("room3_late")
SETS["room3"] += SETS.pop("room3_late")
M3R.window([(57.4, 71.7)])
M3W.window([(71.7, 75.8)])
for p_ in (M3R, M3W):
    p_.breathe(57.4, 75.8)
    p_.arm(0, [(57.4, 4)]); p_.arm(1, [(57.4, 4)]); p_.elbow(0, [(57.4, -5)]); p_.elbow(1, [(57.4, -5)])
M3R.head_keys([(57.4, 0, -0.012, -5), (60.6, 0, -0.016, -7), (65.6, 0, -0.01, -3), (67.4, 0, 0.0, 0), (67.6, 0.0, 0.008, 4), (71.6, 0.0, 0.004, 2)])
M3W.walk(72.3, 74.6, (X4 + 0.7, 0.3, 0), (X4 + 2.9, 1.15, 0))
for c_ in COINS:
    window(c_, [(63.3, 200.0)])
for i_, c_ in enumerate(COINS):
    z1 = c_.location.z
    t_ = 63.4 + i_ * 0.035
    kit.key(c_, "location", [(L(q(t_)), (c_.location.x, c_.location.y, z1 + 0.6)), (L(q(t_ + 0.22)), (c_.location.x, c_.location.y, z1))], ease="in")
WIN[COIN_GLOW] = [(63.6, 200.0)]
for fr in run(57.4, 75.8, 2):
    t = T(fr)
    fl = 1.0 + 0.1 * math.sin(t * 19) + 0.06 * math.sin(t * 31)
    RLAMP_FL.scale = (fl, 1, 1 + 0.12 * math.sin(t * 15))
    RLAMP_FL.keyframe_insert("scale", frame=L(fr))
