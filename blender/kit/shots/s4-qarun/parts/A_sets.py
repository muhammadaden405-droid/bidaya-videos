# ================================================================ Story 4 cast: Qārūn, his servants, his people. Mūsā is never shown.
QARUN = dict(robe="#7A1E3A", robe_d="#5A142A", wrap="#E8C45A", wrap_d="#B08A2A", skin="#9A6A48", skin_d="#6A4630", sandal="#C8A040", belt="#E8B840")
SERVANT = dict(robe="#C8B89A", robe_d="#A89878", wrap="#7A2A2A", wrap_d="#5A1C1C", skin="#7A4E32", skin_d="#553420", sandal="#4A3326", belt="#6A5030")
PEOPLE = [dict(robe="#2E4A6E", robe_d="#233A58", wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#1C2A40"),
          dict(robe="#7A6430", robe_d="#5E4C24", wrap="#F0E6D2", wrap_d="#D8CBB2", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#4A3A1A"),
          dict(robe="#3E6A54", robe_d="#2E5240", wrap="#E6E0D2", wrap_d="#CCC4B2", skin="#86583A", skin_d="#5A3A26", sandal="#2E2420", belt="#1E3A2C"),
          dict(robe="#6A4A3A", robe_d="#523828", wrap="#EDE4D0", wrap_d="#D2C6AE", skin="#94603E", skin_d="#62402A", sandal="#3A2A20", belt="#3A2418"),
          dict(robe="#4A4A6A", robe_d="#383852", wrap="#E4DCCB", wrap_d="#C9BFA9", skin="#7E5236", skin_d="#553620", sandal="#2E2420", belt="#2A2A3A"),
          dict(robe="#8A5A2E", robe_d="#6A4422", wrap="#F2EAD8", wrap_d="#D8CCB4", skin="#A0704C", skin_d="#6E4A32", sandal="#4A3326", belt="#4A2E16")]
GOLD = "#E8B840"
# headwear in many colours: plain, striped (a light wrap with dark bands), indigo, saffron, rust, dark green
for p_, (w_, wd_) in zip(PEOPLE, (("#EDE6D6", "#4A6A90"), ("#D08A3A", "#A0662A"), ("#2E3E62", "#202C48"), ("#F0E8D4", "#A84A38"),
                                ("#B0563A", "#84402A"), ("#4A6A4E", "#36503A"))):
    p_["wrap"], p_["wrap_d"] = w_, wd_
for p_ in PEOPLE:
    p_.setdefault("hood", _hexf(p_["wrap_d"], 0.85))


def key_shape(s=1.0):
    """a big old key, lying in the XZ plane, ring at the top"""
    ring = ell(0, 0.0, 0.11 * s, 0.11 * s, n=16)
    shaft = [(-0.025 * s, -0.08 * s), (0.025 * s, -0.08 * s), (0.025 * s, -0.55 * s), (-0.025 * s, -0.55 * s)]
    bit = [(0.02 * s, -0.42 * s), (0.11 * s, -0.42 * s), (0.11 * s, -0.47 * s), (0.07 * s, -0.47 * s), (0.07 * s, -0.52 * s), (0.02 * s, -0.52 * s)]
    return ring, shaft, bit


def key(name, loc, s, parent=None, rot=0.0, col=GOLD):
    root = kit.empty(loc, name)
    root.rotation_euler = (0, math.radians(rot), 0)
    ring, shaft, bit = key_shape(s)
    m = flat(col)
    wall_poly(name + "Ring", ring, 0.0, m).parent = root
    wall_poly(name + "Hole", ell(0, 0, 0.055 * s, 0.055 * s, n=12), -0.002, flat("#3A2614")).parent = root
    wall_poly(name + "Shaft", shaft, 0.0, m).parent = root
    wall_poly(name + "Bit", bit, 0.0, m).parent = root
    if parent is not None:
        root.parent = parent
    return root


# ================================================================ SET 1: Qārūn's street and palace (origin 0, 0, 0). Camera looks +Y; the palace front at y 6.
SAND = tex_mat("#C8A878", var=0.08, scale=0.6, grime=0.0, img="aerial_sand", tile=3.0)
ground_poly("TownGround", [(-60, -30), (60, -30), (60, 60), (-60, 60)], 0, SAND)
ground_poly("Street", [(-30, 1.0), (30, 1.0), (30, 5.0), (-30, 5.0)], 0.002, tex_mat("#B89870", var=0.08, scale=1.2, grime=0.0, img="gravelly_sand", tile=2.0))
card("TownSky", 300, 120, (0, 70, -8), vgrad_mat("TownSky", "#F4D8A8", "#7AA4C8", 0.55), base=True)
for k, (dist, col, amp, h0) in enumerate(((48, "#C8A882", 2.5, 0.8), (62, "#B4A08C", 5.0, 2.0))):
    xs = [-90 + i * 6 for i in range(31)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.11 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"TownHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
# the palace: a great plastered hall with a golden gate, columns and a dome. Everything is parented to PALACE so it can sink.
PALACE = kit.empty((0, 7.5, 0), "Palace")
pal_parts = [house("PalHall", 0, 0, 8.0, 3.2, 4.6, "#E2CCA2", door="#C89A30", windows=4, vigas=False, ao=False)]
dome = kit.empty((0, 0.5, 4.6), "PalDomeRoot")
wall_poly("PalDome", ell(0, 0, 1.6, 1.5, 0, math.pi, n=20), 0.0, tex_mat("#E8C060", var=0.05, scale=3.0, grime=0.0)).parent = dome
wall_poly("PalDomeTip", [(-0.05, 1.45), (0.05, 1.45), (0.03, 2.0), (-0.03, 2.0)], -0.01, flat(GOLD)).parent = dome
pal_parts.append(dome)
for i, cx in enumerate((-3.4, -1.7, 1.7, 3.4)):
    c = kit.empty((cx, -1.75, 0), f"PalCol{i}")
    wall_poly(f"PalColShaft{i}", [(-0.16, 0), (0.16, 0), (0.16, 3.9), (-0.16, 3.9)], 0.0, tex_mat("#F0E2C4", var=0.05, scale=3.0, grime=0.1)).parent = c
    wall_poly(f"PalColCap{i}", [(-0.28, 3.9), (0.28, 3.9), (0.22, 4.15), (-0.22, 4.15)], -0.01, flat(GOLD)).parent = c
    wall_poly(f"PalColBase{i}", [(-0.26, 0), (0.26, 0), (0.22, 0.18), (-0.22, 0.18)], -0.01, flat(GOLD)).parent = c
    pal_parts.append(c)
beam = kit.empty((0, -1.78, 4.1), "PalBeam")
wall_poly("PalBeamBody", [(-4.1, 0), (4.1, 0), (4.1, 0.5), (-4.1, 0.5)], 0.0, flat("#D8BC88")).parent = beam
wall_poly("PalBeamTrim", [(-4.1, 0.1), (4.1, 0.1), (4.1, 0.18), (-4.1, 0.18)], -0.01, flat(GOLD)).parent = beam
pal_parts.append(beam)
for i, sx in enumerate((-1, 1)):
    b = kit.empty((sx * 2.6, -1.9, 0), f"PalBanner{i}")
    wall_poly(f"PalBannerCloth{i}", [(-0.3, 1.6), (0.3, 1.6), (0.3, 3.7), (0, 3.4), (-0.3, 3.7)], 0.0, flat("#8A1E30")).parent = b
    wall_poly(f"PalBannerTrim{i}", [(-0.3, 3.6), (0.3, 3.6), (0.3, 3.7), (-0.3, 3.7)], -0.005, flat(GOLD)).parent = b
    pal_parts.append(b)
steps = kit.empty((0, -1.7, 0), "PalSteps")
for i in range(3):
    wall_poly(f"PalStep{i}", [(-2.4 + 0.2 * i, 0.12 * i), (2.4 - 0.2 * i, 0.12 * i), (2.4 - 0.2 * i, 0.12 * (i + 1)), (-2.4 + 0.2 * i, 0.12 * (i + 1))],
              -0.3 + 0.1 * i, flat(_hexf("#E8D4AA", 1.0 - 0.06 * i))).parent = steps
pal_parts.append(steps)
for p_ in pal_parts:
    p_.parent = PALACE
card("PalaceAO", 10.5, 5.0, (0, 7.5, 0.006), soft_glow("#4A2812", 0.0, "PalaceAO", power=1.0, alpha=0.35)[0], upright=False)
# the street: plain houses either side, palms, a well
for i, (x, y, w, h, col) in enumerate(((-9.5, 7.5, 4.0, 3.0, "#C8AE86"), (-14.0, 8.5, 3.6, 2.6, "#BEA27C"), (9.5, 7.5, 4.2, 3.2, "#C6AA80"),
                                         (14.2, 8.2, 3.8, 2.5, "#BBA07A"), (-19, 9.0, 4.0, 2.8, "#C2A67E"), (19, 9.0, 4.0, 2.7, "#C0A47C"))):
    house(f"TownHouse{i}", x, y, w, 2.8, h, col, windows=2)
for i, (x, y, h, lean) in enumerate(((-6.0, 9.5, 5.2, -0.4), (6.2, 9.8, 5.6, 0.35), (-12, 4.0, 4.4, 0.3), (12.5, 4.2, 4.8, -0.3), (-25, 12, 5, 0.2))):
    palm(f"TownPalm{i}", (x, y, 0), h, lean)
# the other side of the street (seen in the reverse shots of the crowd): houses facing the palace, and sky behind them
for i, (x, w, h, col) in enumerate(((-12.5, 4.0, 2.8, "#C4A87E"), (-7.5, 4.6, 3.1, "#CAB088"), (-2.5, 4.2, 2.7, "#BEA27A"), (2.5, 4.4, 3.0, "#C8AC84"),
                                     (7.5, 4.2, 2.6, "#C0A47C"), (12.5, 4.6, 3.2, "#C6AA82"))):
    house(f"SouthHouse{i}", x, -9.6, w, 2.6, h, col, yaw=math.pi, windows=2)
card("TownSkyS", 300, 120, (0, -70, -8), vgrad_mat("TownSkyS", "#F4D8A8", "#7AA4C8", 0.55), base=True, yaw=180)
for i, (x, h, lean) in enumerate(((-5.2, 4.6, 0.3), (5.0, 5.0, -0.35))):
    palm(f"SouthPalm{i}", (x, -11.6, 0), h, lean)
# the crack that swallows him and his house (hidden until the ground opens), and the dust it throws up
CRACK = kit.empty((0, 6.2, 0.006), "CrackRoot")
cr_ = []
for i in range(25):
    x = -5.2 + 10.4 * i / 24
    cr_.append((x, 0.3 * math.sin(i * 2.3) + random.uniform(-0.15, 0.15)))
crack = [(x, y + 0.8 + 0.5 * math.sin(i * 0.9)) for i, (x, y) in enumerate(cr_)] + [(x, y - 0.8 - 0.4 * math.sin(i * 1.3)) for i, (x, y) in reversed(list(enumerate(cr_)))]
ground_poly("Crack", crack, 0.0, flat("#1E140C")).parent = CRACK
ground_poly("CrackRim", [(x * 1.06, y * 1.25) for x, y in crack], -0.001, flat("#8A6A48")).parent = CRACK
for i in range(6):
    a_ = random.uniform(-4.5, 4.5)
    ground_poly(f"CrackBranch{i}", [(a_, 0), (a_ + random.uniform(-1.5, 1.5), random.choice((-1, 1)) * random.uniform(1.6, 3.0)), (a_ + 0.25, 0.05)], 0.0,
                flat("#2A1C10")).parent = CRACK
CRACK.scale = (0.02, 0.02, 1)
DUST_M, DUST_E = soft_glow("#C8AA80", 0.8, "Dust", power=1.3, alpha=0.75)
DUST = [card(f"Dust{i}", 3.0, 3.0, (random.uniform(-5, 5), 6.0 + random.uniform(-1, 1), 0.5), DUST_M) for i in range(16)]
RUBBLE = [ground_poly(f"Rubble{i}", ell(random.uniform(-4.5, 4.5), 6.2 + random.uniform(-0.8, 0.8), random.uniform(0.2, 0.5), random.uniform(0.12, 0.3), n=8),
                      0.004, flat("#6A5038")) for i in range(14)]
# the people: Qārūn at his gate with two servants; the crowd along the street
QR = Person("Qarun", (0, 4.4, 0), QARUN, yaw=-90, turban=True, beard="#1A120C", scale=1.04)
SV = [Person("Servant1", (-1.0, 4.9, 0), SERVANT, yaw=-90, turban=False, short_beard=True, beard="#2B1A12"),
      Person("Servant2", (1.0, 4.9, 0), SERVANT, yaw=-90, turban=False)]
PARASOL = kit.empty((0.65, 4.95, 0), "Parasol")
wall_poly("ParasolPole", [(-0.02, 0), (0.02, 0), (0.02, 2.35), (-0.02, 2.35)], 0.0, flat("#5A3A1A")).parent = PARASOL
wall_poly("ParasolTop", ell(0, 2.3, 0.75, 0.3, 0, math.pi, n=14), -0.01, flat("#C8302E")).parent = PARASOL
wall_poly("ParasolTrim", [(-0.75, 2.27), (0.75, 2.27), (0.75, 2.32), (-0.75, 2.32)], -0.012, flat(GOLD)).parent = PARASOL
CROWD_POS = [(-4.2, 1.3, 75), (-2.9, 1.0, 95), (-1.5, 1.4, 100), (1.6, 1.2, 80), (3.0, 1.0, 100), (4.4, 1.4, 105),
             (-5.6, 2.4, 40), (5.8, 2.3, 140)]
CROWD = []
for i, (x, y, yw) in enumerate(CROWD_POS):
    CROWD.append(Person(f"Crowd{i}", (x, y, 0), dict(PEOPLE[i % len(PEOPLE)], bare=(i in (4, 7))), yaw=yw, turban=(i % 3 == 0), beard=("#2B1A12" if i % 2 else "#1A120C"),
                        short_beard=(i % 3 == 0), hood=(i % 3 == 2)))
# the procession: the same three men again, drawn walking along the street (facing +X)
QP = Person("QarunP", (-6.0, 3.0, 0), QARUN, yaw=0, turban=True, beard="#1A120C", scale=1.04)
SVP = [Person("Servant1P", (-6.9, 3.35, 0), SERVANT, yaw=0, turban=False, short_beard=True, beard="#2B1A12"),
       Person("Servant2P", (-7.6, 2.75, 0), SERVANT, yaw=0, turban=False)]
YOUNG = CROWD[1]                                   # the young man who wishes he were Qārūn
ELDER = Person("Elder", (-3.9, 0.7, 0), dict(robe="#E8E0D0", robe_d="#C8BEAC", wrap="#F4F0E6", wrap_d="#D8D2C4", skin="#8A5A3C", skin_d="#5E3A28",
                                              sandal="#3A2A20", belt="#8A7A60"), yaw=20, turban=True, beard="#E6E2DA")   # one of the people of knowledge
close_set("town")

# ================================================================ SET 2: his treasury (origin 300, 0, 0): heaps of gold, and the keys.
X2 = 300
TPL = tex_mat("#6A4E36", var=0.1, scale=2.2, grime=0.35, img="plastered_wall_02", tile=1.8)
wall_poly("TrBack", [(-6, 0), (6, 0), (6, 4.5), (-6, 4.5)], 0, TPL, loc=(X2, 4.0, 0))
for sx in (-5.0, 5.0):
    wall_poly(f"TrSide{sx}", [(-6, 0), (4.0, 0), (4.0, 4.5), (-6, 4.5)], 0, TPL, loc=(X2 + sx, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("TrFloor", [(X2 - 6, -8), (X2 + 6, -8), (X2 + 6, 4.0), (X2 - 6, 4.0)], 0, tex_mat("#4A3626", var=0.08, scale=3.0, grime=0.0, img="floor_bricks_02", tile=1.4))
ground_poly("TrCeil", [(X2 - 6, -8), (X2 + 6, -8), (X2 + 6, 4.05), (X2 - 6, 4.05)], 4.4, flat("#1E140C"))
for i in range(4):
    wall_poly(f"TrArch{i}", ell(-3.6 + 2.4 * i, 1.6, 0.8, 2.0, 0, math.pi, n=14), -0.01, flat("#3A2818"), loc=(X2, 4.0, 0))
    wall_poly(f"TrArchIn{i}", [(-4.4 + 2.4 * i, 0), (-2.8 + 2.4 * i, 0), (-2.8 + 2.4 * i, 1.6), (-4.4 + 2.4 * i, 1.6)], -0.01, flat("#3A2818"), loc=(X2, 4.0, 0))
GOLDM = flat("#F0C040", "TrGold", 1.15)
COINM = flat("#FFE080", "TrCoin", 1.2)
for i, (x, y, rx, h) in enumerate(((-2.6, 2.6, 1.6, 1.1), (0.4, 3.0, 2.0, 1.4), (3.0, 2.5, 1.5, 1.0), (-0.9, 1.2, 1.0, 0.55), (2.0, 1.0, 0.9, 0.45))):
    wall_poly(f"TrHeap{i}", ell(0, 0, rx, h, 0, math.pi, n=16), 0.0, GOLDM, loc=(X2 + x, y, 0))
    for j in range(10):
        a_ = random.uniform(0.15, math.pi - 0.15)
        wall_poly(f"TrCoin{i}_{j}", ell(0, 0, 0.06, 0.06, n=10), 0.0, COINM,
                  loc=(X2 + x + rx * 0.85 * math.cos(a_) * random.uniform(0.3, 1.0), y - 0.01, h * 0.85 * math.sin(a_) * random.uniform(0.4, 1.0)))
for i, x in enumerate((-4.2, 4.2)):
    wall_poly(f"TrChest{i}", [(-0.6, 0), (0.6, 0), (0.6, 0.7), (-0.6, 0.7)], 0, tex_mat("#5A3A22", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.0), loc=(X2 + x, 1.8, 0))
    wall_poly(f"TrChestGold{i}", ell(0, 0.7, 0.55, 0.25, 0, math.pi, n=10), 0.01, GOLDM, loc=(X2 + x, 1.8, 0))
    wall_poly(f"TrChestBand{i}", [(-0.6, 0.55), (0.6, 0.55), (0.6, 0.6), (-0.6, 0.6)], -0.005, flat(GOLD), loc=(X2 + x, 1.8, 0))
card("TrGlow", 9.0, 5.0, (X2, 2.2, 1.2), soft_glow("#FFC860", 0.45, "TrGlow", power=1.6, alpha=0.4)[0])
# the keys pile up on the floor (they appear one by one), then four strong men carry a pole hung with keys
KEYS = []
for i in range(26):
    k_ = key(f"PileKey{i}", (X2 - 1.2 + random.uniform(-0.9, 0.9) + 0.0, 0.2 + 0.02 * i, 0.12 + 0.045 * (i // 4) + random.uniform(0, 0.05)),
             random.uniform(0.7, 1.0), rot=random.uniform(60, 120))
    KEYS.append(k_)
POLE = kit.empty((X2 - 6.0, -0.2, 1.55), "KeyPole")
wall_poly("KeyPoleBar", [(-1.9, -0.03), (1.9, -0.03), (1.9, 0.03), (-1.9, 0.03)], -0.02, flat("#5A3A1A")).parent = POLE
for i in range(16):
    key(f"PoleKey{i}", (-1.6 + 0.21 * i, 0.005 * (i % 2), -0.02), 0.75 + 0.15 * (i % 3), parent=POLE, rot=random.uniform(-10, 10))
CARRIERS = [Person(f"Carrier{i}", (X2 - 6.0 - 1.5 + 1.0 * i, -0.15 + 0.1 * (i % 2), 0), dict(PEOPLE[(i + 2) % len(PEOPLE)], bare=(i % 2 == 1)), yaw=0, turban=(i % 2 == 0),
                   hood=False, beard="#1E1410", short_beard=True, scale=1.05) for i in range(4)]
close_set("treasury")
