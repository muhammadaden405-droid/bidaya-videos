# ================================================================ acting (absolute seconds)
def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


def bump(t, a, b, ramp=0.4):
    """0 outside [a, b], 1 inside, smooth ramps"""
    return smooth((t - a) / ramp) * (1 - smooth((t - b + ramp) / ramp))


def move(P, keys):
    """keys: [(t, (x, y, z))] for every drawing of a Person (and its shadow)"""
    for t_, p_ in keys:
        for r_ in P.v.values():
            r_.place(q(t_), p_)


SINKS = [(3.0, 5.6, 6.0), (43.0, 46.6, None)]          # (start, swallowed, restored) — the hook shows the end first


# --- the palace and Qārūn go down into the ground (twice: the flash-forward hook, then for real); the crack opens first
pk, qk, ck = [(0.0, 0.0)], [], [(L(q(0.0)), (0.02, 0.02, 1))]
for t0_, t1_, back_ in SINKS:
    pk += [(t0_, 0.0), (t0_ + 0.5, -0.15), (t1_, -7.5)]
    qk += [(t0_ - 0.01, (0, 4.4, 0)), (t0_ + 0.5, (0, 4.4, -0.1)), (t1_ - 0.6, (0, 4.4, -2.4)), (t1_, (0, 4.4, -2.6))]
    ck += [(L(q(t0_ - 0.4)), (0.02, 0.02, 1)), (L(q(t0_ + 0.2)), (1, 1, 1))]
    if back_:
        pk += [(back_ - 0.02, -7.5), (back_, 0.0)]
        qk += [(back_ - 0.02, (0, 4.4, -2.6)), (back_, (0, 4.4, 0))]
        ck += [(L(q(back_ - 0.02)), (1, 1, 1)), (L(q(back_)), (0.02, 0.02, 1))]
kit.key(PALACE, "location", [(L(q(t_)), (0, 7.5, z_)) for t_, z_ in pk], ease="linear")
kit.key(CRACK, "scale", ck, ease="out")
WIN[CRACK] = [(2.5, 6.0), (42.4, 200)]
for ob_ in tree(CRACK):
    WIN[ob_] = WIN[CRACK]
move(QR, [(0.0, (0, 4.4, 0))] + qk)
for s_, (x_, y_) in zip(SV, ((-1.0, 4.9), (1.0, 4.9))):
    move(s_, [(0.0, (x_, y_, 0)), (2.99, (x_, y_, 0)), (3.5, (x_, y_, -0.1)), (5.0, (x_, y_, -2.6)), (5.98, (x_, y_, -2.6)), (6.0, (x_, y_, 0))])
kit.key(PARASOL, "location", [(L(q(0.0)), (0.65, 4.95, 0)), (L(q(2.99)), (0.65, 4.95, 0)), (L(q(5.0)), (0.65, 4.95, -2.6)),
                              (L(q(5.98)), (0.65, 4.95, -2.6)), (L(q(6.0)), (0.65, 4.95, 0))], ease="linear")
# the dust: rises from the crack while it swallows them, and thins out
for i, d_ in enumerate(DUST):
    x0_ = d_.location[0]
    keys_s, keys_l = [], []
    for t0_, t1_, back_ in SINKS:
        a_ = t0_ + 0.2 + 0.08 * i
        keys_s += [(L(q(a_ - 0.01)), (0.05, 0.05, 0.05)), (L(q(a_ + 1.2)), (1.0, 1.0, 1.0)), (L(q(t1_ + 1.2)), (1.4, 1.4, 1.4)), (L(q(t1_ + 1.8)), (0.05, 0.05, 0.05))]
        keys_l += [(L(q(a_)), (x0_, 6.0, 0.4)), (L(q(t1_ + 1.8)), (x0_ + random.uniform(-1.5, 1.5), 5.4, 2.6 + random.uniform(0, 1.5)))]
    kit.key(d_, "scale", keys_s, ease="linear")
    kit.key(d_, "location", keys_l, ease="out")
    WIN[d_] = [(t0_ + 0.15, t1_ + 1.85) for t0_, t1_, back_ in SINKS]
for r_ in RUBBLE:
    WIN[r_] = [(47.0, 200)]

# --- visibility: the walking Qārūn and servants only in the procession; the standing ones only at the gate
for P_ in [QR] + SV:
    P_.window([(0.0, 22.5)] + ([(42.4, 200)] if P_ is QR else []))
for P_ in [QP] + SVP:
    P_.window([(22.5, 42.4)])
WIN[PARASOL] = [(0.0, 42.4)]
for ob_ in tree(PARASOL):
    WIN[ob_] = WIN[PARASOL]

# --- at the gate: he stands proud, breathing; he answers his people with a wave of the hand
QR.breathe(0, 22.6)
QR.breathe(42.4, END_T + 0.5)
for i_ in (0, 1):
    QR.arm(i_, [(0, 6)]); QR.elbow(i_, [(0, 30)])                 # hands on his belt
QR.talk(19.0, 22.15, gain=1.2)
QR.arm(1, [(19.3, 6), (19.7, 35), (21.3, 30), (21.9, 6)])        # "because of the knowledge I have": a flick of the hand
QR.elbow(1, [(19.3, 30), (19.7, 60), (21.3, 55), (21.9, 30)])
QR.head_keys([(0, 0, 0.0, 0), (19.0, 0, 0.0, 0), (19.4, 0, 0.012, -6), (21.4, 0, 0.012, -5), (22.0, 0, 0.0, 0),
              (43.0, 0, 0.0, 0), (43.6, 0, 0.0, 8), (46.0, 0, 0.0, 12)])
QR.arm(0, [(42.9, 6), (43.6, 60), (46.6, 120)]); QR.elbow(0, [(42.9, 30), (43.6, 10), (46.6, 0)])   # he reaches up as he goes down
QR.arm(1, [(42.9, 6), (43.6, 55), (46.6, 110)]); QR.elbow(1, [(42.9, 30), (43.6, 10), (46.6, 0)])
for s_ in SV:
    s_.breathe(0, 22.6)
    for i_ in (0, 1):
        s_.arm(i_, [(0, 4)]); s_.elbow(i_, [(0, 40)])

# --- the procession along the street: slow, proud steps; the parasol over him
QP.walk(22.55, 40.2, (-6.0, 3.0, 0), (3.0, 3.0, 0), period=0.95)
SVP[0].walk(22.55, 40.2, (-6.9, 3.35, 0), (2.1, 3.35, 0), period=0.95)
SVP[1].walk(22.55, 40.2, (-7.6, 2.75, 0), (1.4, 2.75, 0), period=0.95)
# walks are keyed only on the frames a chunk renders: pin where each walk starts and ends, so every chunk agrees
for P_, a_, b_ in ((QP, (-6.0, 3.0, 0), (3.0, 3.0, 0)), (SVP[0], (-6.9, 3.35, 0), (2.1, 3.35, 0)), (SVP[1], (-7.6, 2.75, 0), (1.4, 2.75, 0))):
    move(P_, [(22.55, a_), (40.2, b_)])
pk_ = [(L(q(0.0)), (0.65, 4.95, 0)), (L(q(22.5)), (0.65, 4.95, 0)), (L(q(22.55)), (-6.55, 3.35, 0)), (L(q(40.2)), (2.45, 3.35, 0))]
for fr in run(22.55, 40.2, 3):
    t = T(fr)
    x_ = -6.0 + 9.0 * (t - 22.55) / (40.2 - 22.55)
    pk_.append((L(fr), (x_ - 0.55, 3.35, 0.02 * abs(math.sin(2 * math.pi * (t - 22.55) / 0.95)))))
kit.key(PARASOL, "location", pk_, ease="linear")

# --- the crowd: they watch, they turn their heads after him; the young man wishes; the man of knowledge warns him
for i_, P_ in enumerate(CROWD + [ELDER]):
    P_.breathe(0, END_T + 0.5)
    for k_ in (0, 1):
        P_.arm(k_, [(0, 4)]); P_.elbow(k_, [(0, -5)])
CROWD[0].head_keys([(0, 0, 0, 0), (16.9, 0, 0, 0), (17.2, 0, 0.01, 5), (18.6, 0, 0.0, 0)])
CROWD[0].arm(1, [(16.9, 4), (17.3, 30), (18.5, 28), (18.9, 4)])          # "don't exult": a raised hand
CROWD[0].elbow(1, [(16.9, -5), (17.3, 70), (18.5, 65), (18.9, -5)])
YOUNG.talk(27.42, 32.89, gain=1.2)
YOUNG.head_keys([(0, 0, 0, 0), (27.3, 0, 0, 0), (27.6, 0, 0.01, 6), (32.9, 0, 0.01, 5), (33.4, 0, 0, 0), (35.3, 0, -0.005, -8), (39.8, 0, -0.012, -6)])
YOUNG.arm(0, [(28.0, 4), (28.4, 25), (31.8, 22), (32.4, 4)])              # he reaches toward the procession
YOUNG.elbow(0, [(28.0, -5), (28.4, 35), (31.8, 30), (32.4, -5)])
ELDER.head_keys([(0, 0, 0, 0), (33.3, 0, 0, 0), (33.6, 0, 0.008, -4), (35.2, 0, 0.01, 4), (39.6, 0, 0.0, 0)])
ELDER.arm(1, [(34.9, 4), (35.3, 35), (39.4, 32), (39.9, 4)])               # "woe to you": his hand on the young man's shoulder
ELDER.elbow(1, [(34.9, -5), (35.3, 20), (39.4, 18), (39.9, -5)])
# the swallowing: they step back; the next morning they stand at its edge, heads bowed
for i_, P_ in enumerate(CROWD):
    x_, y_ = CROWD_POS[i_][:2]
    move(P_, [(0.0, (x_, y_, 0)), (46.4, (x_, y_, 0))])
    P_.walk(46.5, 47.7, (x_, y_, 0), (x_ * 1.1, y_ - 1.1, 0), period=0.45)
    P_.head_keys([(0, 0, 0, 0), (3.3, 0, 0, 0), (3.6, 0, 0.012, -8 if i_ % 2 else 8), (5.9, 0, 0.012, -8 if i_ % 2 else 8), (6.0, 0, 0, 0),
                  (46.4, 0, 0, 0), (46.6, 0, 0.012, -8 if i_ % 2 else 8)])
MORNING = [(-4.0, 3.2), (-1.0, 3.3), (-2.6, 3.4), (0.6, 3.5), (2.0, 3.3), (3.4, 3.4), (-5.3, 3.0), (4.8, 3.1)]
for i_, P_ in enumerate(CROWD):
    x_, y_ = CROWD_POS[i_][:2]
    move(P_, [(48.22, (x_ * 1.1, y_ - 1.1, 0)), (48.25, (MORNING[i_][0], MORNING[i_][1], 0))])
    P_.force.append((48.2, END_T + 1, "back") if P_ is not YOUNG else (48.2, 51.3, "back"))
    P_.head_keys([(48.2, 0, -0.015, 0), (END_T, 0, -0.018, 0)])
YOUNG.head_keys([(51.4, 0, -0.015, 0), (52.5, 0, -0.01, -5), (56.0, 0, -0.02, -3)])

# --- the treasury: the keys pile up one by one; the strong men strain under the pole of keys
for i_, k_ in enumerate(KEYS):
    a_ = 10.95 + 0.05 * i_
    kit.key(k_, "scale", [(L(q(a_ - 0.01)), (0.01, 0.01, 0.01)), (L(q(a_ + 0.12)), (1.15, 1.15, 1.15)), (L(q(a_ + 0.22)), (1, 1, 1))], ease="out")
for i_, P_ in enumerate(CARRIERS):
    x0_ = X2 - 6.0 - 1.5 + 1.0 * i_
    y0_ = -0.15 + 0.1 * (i_ % 2)
    P_.walk(12.2, 14.7, (x0_, y0_, 0), (x0_ + 3.2, y0_, 0), period=1.1)
    move(P_, [(12.2, (x0_, y0_, 0)), (14.7, (x0_ + 3.2, y0_, 0))])
    P_.arm(1, [(12.0, 140)]); P_.elbow(1, [(12.0, 40)])                 # a hand up on the pole
    P_.head_keys([(12.0, 0, -0.02, 8)])
pp_ = [(L(q(12.2)), (X2 - 6.0, -0.2, 1.55)), (L(q(14.7)), (X2 - 2.8, -0.2, 1.55))]
for fr in run(12.2, 14.7, 2):
    t = T(fr)
    u = (t - 12.2) / 2.5
    pp_.append((L(fr), (X2 - 6.0 + 3.2 * u, -0.2, 1.55 - 0.035 * abs(math.sin(2 * math.pi * (t - 12.2) / 1.1)))))
kit.key(POLE, "location", pp_, ease="linear")
