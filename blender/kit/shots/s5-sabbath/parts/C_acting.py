# ================================================================ acting (absolute seconds)
def ekeys(node, keys):
    for t_, v_ in keys:
        node.inputs["Strength"].default_value = v_
        node.inputs["Strength"].keyframe_insert("default_value", frame=L(q(t_)))


def move(P, keys):
    for t_, p_ in keys:
        for r_ in P.v.values():
            r_.place(q(t_), p_)


def wins(obs, w):
    for o_ in obs:
        WIN[o_] = w
        for c_ in tree(o_):
            WIN[c_] = w


# --- the man on the ladder: at the top in the hook, then we see him climb; he looks over and down
BOT, TOPP = (-1.5, 4.0, 0), (-1.5, 4.4, 1.75)   # on the ladder's slope (y = 4.12 + 0.23 z, minus a little); shoulders at the wall top
TOPP2 = (-1.5, 4.5, 2.15)                       # the opening: one rung higher, so from the closed side his face clears the wall
move(CLIMBER, [(0.0, TOPP2), (1.15, TOPP2), (1.2, BOT), (4.3, BOT)])   # the hook: his face over the wall
for fr in run(4.3, 6.1, 2):
    u = (T(fr) - 4.3) / 1.8
    p_ = lerp(BOT, TOPP2, u)
    for r_ in CLIMBER.v.values():
        r_.place(fr, (p_[0], p_[1], p_[2] + 0.03 * math.sin(u * 6 * math.pi)))
move(CLIMBER, [(6.1, TOPP2), (8.1, TOPP2), (8.15, TOPP), (69.75, TOPP), (69.8, TOPP2)])   # the end loops to the hook
CLIMBER.window([(0.0, 8.1), (48.7, 54.95), (69.8, 200)])
CLIMBER.force.append((0.0, 200, "side"))        # always in profile: a flat back view reads as cardboard
for t_ in (6.1, 51.0):
    CLIMBER.force.append((t_, t_ + 1.55 if t_ == 51.0 else t_ + 2.0, "side"))
CLIMBER.force.append((S_RISE, NT(8.1), "front"))
CLIMBER.force.append((0.0, S_GATE, "front"))     # the hook
CLIMBER.force.append((69.8, 200, "front"))       # the loop back to the hook  # seen from the closed side of the wall: his face over the top
# arms: from behind, hands grip the wall top (elbows out); climbing, hands go rung over rung; side-on at the top, forearms rest on the wall
REST, RE_, PULL = (75, 30), (190, 0), (116, 40)   # profile: forearms on the wall top; reach up the rails; pull in at chest
LEAN = REST
FREST = (16, 6)                                   # the opening, seen from the front over the wall: arms down behind the wall
def climb_arm(first):
    k_ = [(0, FREST), (1.15, FREST), (1.2, (154, 0)), (4.3, (154, 0))]
    for j_, t_ in enumerate((4.6, 4.9, 5.2, 5.5, 5.8)):
        k_.append((t_, RE_ if (j_ % 2 == 0) == first else PULL))
    k_ = [kk_ for kk_ in k_ if kk_[0] < S_RISE - 0.05]  # once we watch him from the closed side, his hands stay on the ladder, behind the wall
    k_ += [(S_RISE - 0.04, k_[-1][1]), (S_RISE, FREST), (8.1, FREST), (8.15, REST), (48.6, LEAN), (50.95, LEAN), (51.0, REST), (52.5, REST), (52.55, LEAN), (69.75, LEAN), (69.8, FREST)]
    return k_
for i_ in (0, 1):
    k_ = climb_arm(i_ == 0)
    CLIMBER.arm(i_, [(t_, v_[0]) for t_, v_ in k_])
    CLIMBER.elbow(i_, [(t_, v_[1]) for t_, v_ in k_])
CLIMBER.head_keys([(0, 0, 0, 0), (6.6, 0, 0, 0), (7.0, 0.01, -0.02, 14), (8.1, 0.01, -0.02, 14),
                   (48.6, 0, 0, 0), (51.6, 0, 0, 0), (52.0, 0.01, -0.025, 16), (55.0, 0.01, -0.025, 16), (69.8, 0, 0, 0)])

# --- the gate: shut at dawn; open in the day; shut and bolted at night; opened again at dawn
for h_, sg_ in zip(GATE, (1, -1)):
    ks_ = [(0.0, 0), (33.3, 0), (33.4, 80), (45.6, 80), (46.6, 0), (55.3, 0), (55.95, 78)]
    kit.key(h_, "rotation_euler", [(L(q(t_)), (0, 0, math.radians(a_ * sg_))) for t_, a_ in ks_], ease="in_out")
kit.key(BOLT, "location", [(L(q(t_)), (x_, 4.96, 1.25)) for t_, x_ in
                           ((0.0, 1.8), (33.3, 1.8), (33.4, 0.3), (46.8, 0.3), (47.4, 1.8), (55.0, 1.8), (55.3, 0.3))], ease="in_out")
# --- sky and torches: night only between 44.4 and 48.75
wins([NIGHT_SKY] + STARS + TORCHES + TGLOWS, [(44.35, 48.75)])
wins([DAWN_SKY, DAWN_SKYS], [(0.0, 44.35), (48.75, 200)])
ekeys(TORCH_E, [(44.4, 3.0), (46.0, 3.4), (47.5, 2.8)])

# --- the day: the warner and his people face the fishermen with their catch; the others shrug
for P_ in [WARNER] + WCOMP + FISHT + OTHERS:
    P_.window([(33.4, 44.4)])
    P_.breathe(33.4, 44.5)
    for i_ in (0, 1):
        P_.arm(i_, [(33.4, 4)]); P_.elbow(i_, [(33.4, -5)])
WARNER.arm(1, [(33.8, 4), (34.2, 50), (35.0, 45), (35.4, 4)])            # he points to the fishermen
WARNER.elbow(1, [(33.8, -5), (34.2, 10), (35.0, 8), (35.4, -5)])
WARNER.talk(39.64, 44.05, gain=1.2)
WARNER.arm(0, [(40.2, 4), (40.6, 22), (43.4, 20), (43.9, 4)])            # a hand to his chest
WARNER.elbow(0, [(40.2, -5), (40.6, 120), (43.4, 115), (43.9, -5)])
WARNER.head_keys([(39.5, 0, 0, 0), (41.4, 0, 0.012, 6), (42.6, 0, 0.0, -3), (43.6, 0, 0.004, 2)])
for k_, P_ in enumerate(OTHERS):                                          # "why bother?": a shrug, palms out
    P_.arm(0, [(35.9, 4), (36.3, 30), (38.2, 28), (38.7, 4)]); P_.arm(1, [(35.9, 4), (36.3, 30), (38.2, 28), (38.7, 4)])
    P_.elbow(0, [(35.9, -5), (36.3, 60), (38.2, 55), (38.7, -5)]); P_.elbow(1, [(35.9, -5), (36.3, 60), (38.2, 55), (38.7, -5)])
    P_.head_keys([(35.8, 0, 0, 0), (36.3, 0, 0.012, 8 if k_ else -8), (38.4, 0, 0.01, 6 if k_ else -6), (38.8, 0, 0, 0)])
# the olive-robed man of "the others" is the drawn character (sheet 4, sharpened 4x) instead of the paper-doll one
import sys as _sys
_SHOTS = os.path.join(os.path.dirname(os.path.abspath(a.get("env", "shots/s5-sabbath/env.json"))), "..")
_sys.path.insert(0, os.path.join(_SHOTS, "helpers"))
import sheetman  # noqa: E402
OTHERS[1].window([(900.0, 900.1)])                                        # the old one is never seen
OLIVE = sheetman.SheetMan("Olive", os.path.join(_SHOTS, "characters", "cut12hd", "s4"), 1.74, CAM, L=L, hold=False)
OLIVE_POS, OLIVE_YAW = (-2.8, 2.1, 0.0), -20.0                           # beside his friend, turned towards the warners
window(OLIVE.root, [(33.4, 44.4)])
for fr in sorted(CAMV):
    if q(33.3) <= fr <= q(44.5):
        t_ = T(fr)
        shrug_ = smooth((t_ - 35.9) / 0.4) * (1 - smooth((t_ - 38.2) / 0.5))   # "why warn them?": a small lift of the shoulders
        OLIVE.key(fr, OLIVE_POS, OLIVE_YAW, CAMV[fr][0], 0.004 * math.sin(t_ * 1.9) + 0.012 * shrug_, 0.4 * math.sin(t_ * 0.8))
for k_, P_ in enumerate(FISHT):
    P_.head_keys([(33.4, 0, 0, 0), (34.3, 0, 0.008, 5 * (1 if k_ % 2 else -1)), (36.0, 0, 0.0, 0)])

# --- dawn at the gate: the men walk in; the apes come to them, smell their clothes and weep; one nods
# they wait at the gate on their side (there from the first frame of the shot), then go in one by one through the
# middle of the opening (x 1.0-2.6, wall y 5.0-5.3) and spread out to their places in the yard
GDOOR = (1.8, 5.15, 0)
for k_, (P_, (x_, y_), (sx_, sy_)) in enumerate(zip(GMEN, ((1.5, 5.6), (2.4, 5.9), (0.7, 5.9)), ((1.8, 3.9), (1.55, 3.3), (2.05, 2.7)))):
    S_, F_ = (sx_, sy_, 0), (x_, y_, 0)
    ta_ = 55.55 + 0.3 * k_
    tb_ = ta_ + math.dist(S_, GDOOR) / 1.4
    tc_ = tb_ + math.dist(GDOOR, F_) / 1.4
    P_.window([(54.9, 69.85)])
    P_.walk(ta_, tb_, S_, GDOOR, period=0.6)
    P_.walk(tb_, tc_, GDOOR, F_, period=0.6)
    move(P_, [(54.9, S_), (ta_ - 0.02, S_), (tb_, GDOOR), (tc_, F_)])   # (pinned: walks key only a chunk's own frames)
    P_.breathe(tc_, 69.9)
    for i_ in (0, 1):
        P_.arm(i_, [(55.0, 4)]); P_.elbow(i_, [(55.0, -5)])
GMEN[0].talk(62.73, 63.92, gain=1.3)
GMEN[0].head_keys([(56.1, 0, 0, 0), (62.6, 0, -0.01, 6), (64.0, 0, -0.012, 8), (66.8, 0, -0.016, 10)])
GMEN[1].head_keys([(56.1, 0, 0, 0), (59.6, 0, -0.012, 8), (62.4, 0, -0.012, 6)])
GMEN[1].arm(0, [(59.4, 4), (59.9, 14), (62.4, 12)]); GMEN[1].elbow(0, [(59.4, -5), (59.9, 40), (62.4, 38)])   # he draws back his hand
APE_TO = {0: (1.5, 6.45), 1: (2.4, 6.4), 2: (0.85, 6.5), 3: (-0.2, 7.6), 4: (2.9, 7.7), 5: (-1.1, 7.0)}
for i_, (root_, H_, body_, sh_) in enumerate(APES):
    x0_, y0_, _ = APE_POS[i_]
    x1_, y1_ = APE_TO[i_]
    ks_, ss_ = [(L(q(0.0)), (x0_, y0_, 0)), (L(q(56.2 + 0.25 * i_)), (x0_, y0_, 0))], []
    for fr in run(56.2 + 0.25 * i_, 58.9 + 0.2 * i_, 2):
        u = (T(fr) - 56.2 - 0.25 * i_) / (2.7 - 0.05 * i_)
        u = max(0.0, min(1.0, u))
        x_, y_ = x0_ + (x1_ - x0_) * smooth(u), y0_ + (y1_ - y0_) * smooth(u)
        ks_.append((L(fr), (x_, y_, 0.04 * abs(math.sin(u * 7 * math.pi)))))
        ss_.append((L(fr), (x_, y_, 0.012)))
    ks_.append((L(q(59.2 + 0.2 * i_)), (x1_, y1_, 0)))
    ss_ = [(L(q(56.2 + 0.25 * i_)), (x0_, y0_, 0.012))] + ss_ + [(L(q(59.2 + 0.2 * i_)), (x1_, y1_, 0.012))]
    kit.key(root_, "location", ks_, ease="linear")
    if ss_:
        kit.key(sh_, "location", ss_, ease="linear")
    wins([root_, sh_], [(51.0, 200)])
    WIN[sh_] = [(51.0, 200)]
    hk_ = [(0.0, 0.0), (55.5, 0.0), (56.0, 0.15 * (1 if i_ % 2 else -1)), (58.0, 0.05)]
    kit.key(H_, "rotation_euler", [(L(q(t_)), (0, a_, 0)) for t_, a_ in hk_], ease="in_out")
# ape 1 smells the man's robe, then weeps (its shoulders shake)
_, H1, B1, _ = APES[1]
kit.key(B1, "rotation_euler", [(L(q(59.3)), (0, 0, 0)), (L(q(60.2)), (0, math.radians(14), 0)), (L(q(62.3)), (0, math.radians(12), 0)), (L(q(63.0)), (0, 0, 0))],
        ease="in_out")
kit.key(H1, "rotation_euler", [(L(q(59.3)), (0, 0.05, 0)), (L(q(60.4)), (0, math.radians(-10), 0)), (L(q(61.3)), (0, math.radians(18), 0))], ease="in_out")
for fr in run(61.4, 63.2, 2):
    B1.location = (0, 0, 0.012 * abs(math.sin(T(fr) * 14)))
    B1.keyframe_insert("location", frame=L(fr))
_, H2, B2, _ = APES[2]
for fr in run(60.0, 62.6, 2):
    B2.location = (0, 0, 0.01 * abs(math.sin(T(fr) * 12 + 1)))
    B2.keyframe_insert("location", frame=L(fr))
# ape 0 nods: yes
_, H0, _, _ = APES[0]
kit.key(H0, "rotation_euler", [(L(q(t_)), (0, math.radians(a_), 0)) for t_, a_ in
                               ((64.5, 0), (64.9, 24), (65.3, 0), (65.75, 24), (66.2, 0), (66.6, 10))], ease="in_out")

# --- the shore: fish crowd the surface on the Sabbath; none on other days
for i_, f_ in enumerate(FISH):
    x_, y_, _ = f_.location
    ph_ = random.uniform(0, 6.28)
    ks_ = []
    for fr in run(14.4, 18.95, 3):
        t = T(fr)
        ks_.append((L(fr), (x_ + 0.15 * math.sin(t * 0.8 + ph_), y_ - 0.25 * (t - 14.4) * (0.5 + 0.5 * math.sin(ph_)), 0.03 * math.sin(t * 5 + ph_) - 0.01)))
    kit.key(f_, "location", ks_, ease="linear")
wins(FISH, [(14.4, 18.95)])
wins(CHANNELS + NETS, [(23.2, 200)])
for i_, f_ in enumerate(TRAPPED):
    x_, y_, z_ = f_.location
    ks_ = []
    for fr in run(26.0, 31.0, 3):
        t = T(fr)
        ks_.append((L(fr), (x_ + 0.05 * math.sin(t * 7 + i_), y_ + 0.1 * math.sin(t * 2 + i_), z_)))
    kit.key(f_, "location", ks_, ease="linear")
    kit.key(f_, "scale", [(L(q(29.6 + 0.08 * i_)), (1, 1, 1)), (L(q(29.9 + 0.08 * i_)), (0.01, 0.01, 0.01))])
wins(TRAPPED, [(26.0, 31.4)])
wins(BASKETS, [(28.9, 200)])
for k_, b_ in enumerate(BASKETS):
    for j_, c_ in enumerate(tree(b_)[1:]):
        if "Fish" in c_.name:
            a_ = 29.6 + 0.2 * j_ + 0.3 * k_
            kit.key(c_, "scale", [(L(q(a_ - 0.01)), (0.01, 0.01, 0.01)), (L(q(a_ + 0.15)), (1, 1, 1))], ease="out")
SPOS = {21.0: [(-0.6, 1.7), (0.0, 2.1), (0.6, 1.7)], 23.2: [(-2.3, 1.6), (0.7, 1.5), (3.7, 1.6)], 28.9: [(-1.0, 1.6), (-0.65, 2.2), (1.0, 1.8)]}   # on the sand beside the channel, in the collecting shot
for k_, P_ in enumerate(SEAFISHERS):
    p0_, p1_, p2_ = ((X2 + v_[k_][0], v_[k_][1], 0) for v_ in SPOS.values())
    ks_ = [(21.0, p0_), (23.18, p0_), (23.2, p1_), (28.88, p1_), (28.9, p2_)]
    move(P_, ks_)
    P_.window([(21.2, 33.5)])
    P_.breathe(21.2, 33.5)
    P_.head_keys([(21.2, 0, 0, 0), (21.6, 0.004 * (1 - k_), -0.012, (-8, 0, 8)[k_]), (23.1, 0, -0.01, 0), (31.0, 0, 0, 0)])
    # Friday: digging and hauling (arms down and up); Sunday: lifting the fish into the baskets
    a0_, e0_ = [(21.2, 4)], [(21.2, -5)]
    for j_ in range(6):
        t_ = 23.4 + 0.42 * j_ + 0.13 * k_
        a0_ += [(t_, 25), (t_ + 0.21, 8)]
        e0_ += [(t_, 70), (t_ + 0.21, 20)]
    for j_ in range(4):
        t_ = 29.3 + 0.45 * j_ + 0.1 * k_
        a0_ += [(t_, 10), (t_ + 0.22, 30)]
        e0_ += [(t_, 10), (t_ + 0.22, 60)]
    a0_ += [(31.0, 4)]; e0_ += [(31.0, -5)]
    for i_ in (0, 1):
        P_.arm(i_, a0_); P_.elbow(i_, e0_)
