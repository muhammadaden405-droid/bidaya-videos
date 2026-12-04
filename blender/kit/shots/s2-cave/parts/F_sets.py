
# ================================================================ flashback helpers
WORKER = dict(robe="#8C7A5E", robe_d="#6E5F48", wrap="#D8CBB0", wrap_d="#BFB194", skin="#7A4E32", skin_d="#553522", sandal="#3A2A20", belt="#4A3A2A")
KID = dict(robe="#C9A46A", robe_d="#A88650", wrap="#E8DCC4", wrap_d="#CFC1A6", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#6A4A2A")
KID2 = dict(robe="#8E5A7A", robe_d="#704560", wrap="#E8DCC4", wrap_d="#CFC1A6", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#4A2A3A")


def cow(name, loc, col, spot, flip=1):
    """a cow in side profile, a flat cut-out facing local +X (flip -1 faces -X); returns its root"""
    root = kit.empty(loc, name)
    root.scale = (flip * 0.95, 1, 0.95)
    m, d, s = flat(col), flat(_hexf(col, 0.72)), flat(spot)
    shapes = [
        (curve([(-0.55, 0.55), (-0.6, 0.8), (-0.5, 1.0), (0.0, 1.04), (0.45, 1.0), (0.58, 0.9), (0.6, 0.62), (0.45, 0.5), (-0.4, 0.5)], 5), m),
        (ell(-0.15, 0.82, 0.16, 0.12), s), (ell(0.25, 0.7, 0.12, 0.1), s),
        (curve([(0.5, 0.95), (0.62, 1.04), (0.82, 1.0), (0.92, 0.82), (0.86, 0.72), (0.7, 0.74), (0.58, 0.84)], 4), m),     # head
        (ell(0.88, 0.76, 0.06, 0.05), flat("#C89A8A")),                                                                      # muzzle
        (curve([(0.66, 1.02), (0.62, 1.1), (0.6, 1.16), (0.66, 1.1)], 2), flat("#E8E0D0")),                                  # horn
        (curve([(0.6, 1.0), (0.5, 1.04), (0.46, 0.98), (0.56, 0.95)], 2), d),                                                # ear
        (curve([(-0.58, 0.9), (-0.7, 0.7), (-0.72, 0.5), (-0.67, 0.5), (-0.64, 0.72)], 3), d),                               # tail
    ]
    for k_, x_ in enumerate((-0.45, -0.32, 0.3, 0.42)):
        shapes.append(([(x_ - 0.04, 0.0), (x_ + 0.04, 0.0), (x_ + 0.045, 0.55), (x_ - 0.045, 0.55)], d if k_ % 2 else m))
    layered(name + "Body", shapes, root, 0.0)
    return root


def sleeper(name, loc, blanket, cover, skin, head_left=True):
    """an old person asleep under a blanket, seen from the side: a long mound, the head on a pillow (face turned away)"""
    root = kit.empty(loc, name)
    sx = -1 if head_left else 1
    shapes = [(curve([(-0.95, 0.0), (0.95, 0.0), (0.95, 0.06), (-0.95, 0.06)], 2), flat("#5A3E2A")),                    # mat
              (ell(sx * 0.78, 0.13, 0.18, 0.07), flat("#D8CDB8")),                                                       # pillow
              (ell(sx * 0.74, 0.25, 0.11, 0.11), flat(skin)),
              (ell(sx * 0.72, 0.29, 0.125, 0.1, 0, math.pi), flat(cover)),
              (ell(0.0, 0.06, 0.78, 0.26, 0, math.pi), flat(blanket)),
              (curve([(-0.5, 0.2), (0.0, 0.3), (0.5, 0.18), (0.5, 0.15), (0.0, 0.26), (-0.5, 0.17)], 3), flat(_hexf(blanket, 0.8)))]
    layered(name + "Body", shapes, root, 0.0)
    return root


# ================================================================ SET 2: Man 1's field, a warm memory (origin 300, 0, 0). Camera looks +Y.
X2 = 300
ground_poly("FieldGround", [(X2 - 80, -30), (X2 + 80, -30), (X2 + 80, 120), (X2 - 80, 120)], 0,
            tex_mat("#B08A58", var=0.08, scale=0.4, grime=0.0, img="mud_cracked_dry_03", tile=3.0))
ground_poly("Paddy", [(X2 - 4.5, 2.0), (X2 + 4.5, 2.0), (X2 + 4.5, 12.0), (X2 - 4.5, 12.0)], 0.004, flat("#7A6A48"))
RICE_G, RICE_Y = flat("#6E9A3E"), flat("#D8B048")
RICE_ROWS = []
for r_ in range(9):
    y_ = 2.5 + r_ * 1.05
    for layer, mat_ in (("G", RICE_G), ("Y", RICE_Y)):
        row = kit.empty((X2, y_, 0.0), f"Rice{layer}{r_}")
        for i in range(18):
            x_ = -4.2 + i * 0.5 + random.uniform(-0.08, 0.08)
            h_ = random.uniform(0.32, 0.45) * (1.12 if layer == "Y" else 1.0)
            piece(f"Tuft{layer}{r_}_{i}", [(x_ - 0.11, 0), (x_ - 0.02, h_ * 0.8), (x_, 0.02), (x_ + 0.03, h_), (x_ + 0.04, 0.02), (x_ + 0.13, h_ * 0.75),
                                           (x_ + 0.1, 0.0)], -0.01 * (layer == "Y"), mat_, row)
        row.scale = (1, 1, 0.05)
        RICE_ROWS.append((layer, row))
for k, (dist, col, amp, h0) in enumerate(((40, "#C9A878", 3.0, 1.0), (65, "#D9BE92", 5.0, 2.5))):
    xs = [X2 - 90 + i * 4 for i in range(46)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.12 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"FieldHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
card("FieldSky", 300, 140, (X2, 90, -8), vgrad_mat("FieldSky", "#FFF0D2", "#F4C890", 0.55), base=True)
card("FieldSun", 30, 30, (X2 + 8, 85, 16), soft_glow("#FFF6E2", 2.0, "FieldSun", power=1.0)[0])
house("FieldHut", X2 + 5.5, 14.0, 3.0, 2.2, 2.4, "#D9B98A", windows=1)
for i, (x, y, h, ln) in enumerate(((-6.5, 16, 5.5, 1), (8.5, 22, 6.2, -1))):
    palm(f"FieldPalm{i}", (X2 + x, y, 0), h, ln * 0.5)
SACK = kit.empty((X2 + 0.55, -0.35, 0), "RiceSack")
layered("Sack", [(curve([(-0.13, 0.0), (0.13, 0.0), (0.15, 0.16), (0.1, 0.26), (0.05, 0.3), (-0.05, 0.3), (-0.1, 0.26), (-0.15, 0.16)], 4), flat("#C8A878")),
                 (curve([(-0.06, 0.28), (0.06, 0.28), (0.04, 0.34), (-0.04, 0.34)], 2), flat("#8A6A44"))], SACK, 0.0)
face_cam(SACK)
COWS = [cow("Cow0", (X2 - 1.8, 5.5, 0), "#8A5A3A", "#EDE4D4", -1), cow("Cow1", (X2 - 0.4, 6.6, 0), "#EDE4D4", "#4A3A2E", -1),
        cow("Cow2", (X2 + 1.2, 5.9, 0), "#6A4A34", "#E0D6C4", -1), cow("Cow3", (X2 + 2.6, 7.0, 0), "#A8744A", "#F0E8DA", -1),
        cow("Cow4", (X2 + 0.3, 8.4, 0), "#5A4030", "#E8DECC", -1)]
M1F = Person("Man1F", (X2 + 0.15, 0.0, 0), MAN1, yaw=150, turban=True, beard="#8C8680")
close_set("field")

# ================================================================ SET 3: Man 2's home at night (origin 600, 0, 0). Back wall at y 2.
X3 = 600
for i in range(16):
    x = X3 - 4 + i * 0.5
    wall_poly(f"HPlank{i}", [(0.012, 0), (0.488, 0), (0.488, 3.2), (0.012, 3.2)], 0,
              tex_mat("#4E3A28" if i % 2 else "#463422", var=0.08, scale=3.0, grime=0.3, img="old_planks_02", tile=1.6), loc=(x, 2.0, 0))
wall_poly("HBacking", [(-4.5, 0), (4.5, 0), (4.5, 3.2), (-4.5, 3.2)], 0, flat("#140C06"), loc=(X3, 2.04, 0))
for sx in (-4.0, 4.0):
    wall_poly(f"HSide{sx}", [(-5, 0), (2, 0), (2, 3.2), (-5, 3.2)], 0, tex_mat("#3E2E20", var=0.08, scale=3.0, grime=0.3, img="old_planks_02", tile=1.6),
              loc=(X3 + sx, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("HCeiling", [(X3 - 6, -5), (X3 + 6, -5), (X3 + 6, 2.05), (X3 - 6, 2.05)], 3.1, flat("#22180F"))
ground_poly("HFloor", [(X3 - 6, -4), (X3 + 6, -4), (X3 + 6, 2), (X3 - 6, 2)], 0, tex_mat("#4A3A2A", var=0.08, scale=2.0, grime=0.0, img="weathered_brown_planks", tile=1.4))
HWIN_M, HWIN_E = soft_glow("#5A70A8", 1.2, "HomeWinPane", power=0.2)
wall_poly("HWin", [(-0.4, 0), (0.4, 0), (0.4, 0.75), (-0.4, 0.75)], -0.01, HWIN_M, loc=(X3 + 1.8, 2.0, 1.7))
for bx in (-0.13, 0.13):
    wall_poly(f"HWinBar{bx}", [(-0.025, 0), (0.025, 0), (0.025, 0.75), (-0.025, 0.75)], -0.02, flat("#2A1E14"), loc=(X3 + 1.8 + bx, 2.0, 1.7))
DAWN_M, DAWN_E = soft_glow("#FFC890", 0.0, "Dawn", power=1.4, alpha=0.6)
DAWN = card("DawnGlow", 3.0, 3.0, (X3 + 1.8, 1.95, 2.05), DAWN_M)
DSHAFT_M, DSHAFT_E = soft_glow("#FFC890", 0.0, "DawnShaft", power=1.4, alpha=0.22)
DSHAFT = card("DawnShaft", 0.8, 3.4, (X3 + 1.45, 1.7, 1.3), DSHAFT_M)
DSHAFT.rotation_euler = (0, math.radians(-30), 0)
wall_poly("Lamp", [(-0.1, 0.0), (0.1, 0.0), (0.06, 0.08), (-0.06, 0.08)], -0.05, flat("#8A5A30"), loc=(X3 - 1.6, 1.6, 0.02))
LAMP_FL = card("LampFlame", 0.06, 0.12, (X3 - 1.6, 1.52, 0.17), soft_glow("#FFD27A", 3.0, "LampFlame", power=0.9)[0])
LAMP_GM, LAMP_GE = soft_glow("#FFB25A", 0.9, "LampGlow", power=1.5, alpha=0.7)
card("LampGlow", 2.6, 2.6, (X3 - 1.6, 1.5, 0.5), LAMP_GM)
PARENTS = [sleeper("Father", (X3 - 0.55, 1.45, 0.0), "#6A5A7A", "#EDE8DE", "#9A6A48"), sleeper("Mother", (X3 + 1.25, 1.5, 0.0), "#7A4A4A", "#3A3048", "#9A6A48", False)]
# the cup of milk he holds (shown in front of his hands)
CUP = kit.empty((0, 0, 0), "Cup")
layered("CupBody", [(curve([(-0.055, 0.0), (0.055, 0.0), (0.07, 0.09), (-0.07, 0.09)], 2), flat("#C8A070")),
                    (ell(0.0, 0.09, 0.07, 0.016), flat("#F6F2EA"))], CUP, 0.0)
M2H = Person("Man2H", (X3 + 0.3, -0.6, 0), MAN2, yaw=-90, turban=True, beard="#3A2414")
KIDS = [Person("Kid0", (X3 - 0.08, -0.95, 0), KID, yaw=-70, turban=False, scale=0.58),
        Person("Kid1", (X3 + 0.68, -1.0, 0), KID2, yaw=-110, turban=False, scale=0.52)]
close_set("home")

# ================================================================ SET 4: the lamp-lit room, the gold, the door (origin 900, 0, 0). Door in the right wall.
X4 = 900
wall_poly("RBack", [(-5, 0), (5, 0), (5, 3.2), (-5, 3.2)], 0, tex_mat("#5A4030", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8), loc=(X4, 2.0, 0))
wall_poly("RDoorWallA", [(-5, 0), (0.6, 0), (0.6, 3.2), (-5, 3.2)], 0, tex_mat("#503828", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
          loc=(X4 + 2.2, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("RDoorWallB", [(1.7, 0), (3, 0), (3, 3.2), (1.7, 3.2)], 0, tex_mat("#503828", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
          loc=(X4 + 2.2, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("RDoorTop", [(0.6, 2.3), (1.7, 2.3), (1.7, 3.2), (0.6, 3.2)], 0, tex_mat("#503828", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
          loc=(X4 + 2.2, 0, 0)).rotation_euler = (0, 0, math.radians(90))
wall_poly("RLeftWall", [(-5, 0), (3, 0), (3, 3.2), (-5, 3.2)], 0, flat("#2E2018"), loc=(X4 - 2.6, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("RCeiling", [(X4 - 6, -5), (X4 + 6, -5), (X4 + 6, 2.05), (X4 - 6, 2.05)], 3.1, flat("#24180F"))
ground_poly("RFloor", [(X4 - 6, -4), (X4 + 6, -4), (X4 + 6, 2), (X4 - 6, 2)], 0, tex_mat("#5A4230", var=0.08, scale=3.0, grime=0.0, img="floor_bricks_02", tile=1.4))
ground_poly("RNight", [(X4 + 2.3, -2), (X4 + 30, -2), (X4 + 30, 6), (X4 + 2.3, 6)], -0.01, flat("#1A2236"))
card("RNightSky", 30, 12, (X4 + 14, 0.5, -1), flat("#2A3656"), yaw=90, base=True)
card("RMoon", 3, 3, (X4 + 13.5, 1.6, 4.0), soft_glow("#DDE6FF", 1.4, "RMoon", power=1.0)[0], yaw=90)
ground_poly("Cloth", [(X4 + 0.15, 0.9), (X4 + 1.25, 0.9), (X4 + 1.3, 1.7), (X4 + 0.1, 1.7)], 0.006, flat("#7A2A2A"))
COIN_M = flat("#E8B840", "GoldFace", 1.1)
COIN_IN = flat("#C8962E")
COIN_D = flat("#B8862A")
COINS = []
for i in range(26):                                       # the hundred dinars: a heap and loose coins on the cloth
    a_, r_ = random.uniform(0, 6.283), random.uniform(0, 0.28) * (1.0 if i < 18 else 1.6)
    cx_, cy_ = X4 + 0.7 + r_ * math.cos(a_), 1.3 + r_ * 0.6 * math.sin(a_)
    c_ = kit.empty((cx_, cy_, 0.01 + (0.03 if i < 10 else 0.0) + 0.012 * (i % 3)), f"Coin{i}")
    ground_poly(f"CoinFace{i}", ell(0, 0, 0.045, 0.045, n=12), 0.002, COIN_M).parent = c_
    ground_poly(f"CoinRing{i}", ell(0, 0, 0.031, 0.031, n=12), 0.0025, COIN_IN).parent = c_
    ground_poly(f"CoinMid{i}", ell(0, 0, 0.026, 0.026, n=12), 0.003, COIN_M).parent = c_
    ground_poly(f"CoinEdge{i}", ell(0.003, -0.004, 0.045, 0.045, n=12), 0.0, COIN_D).parent = c_
    c_.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 0)
    COINS.append(c_)
COIN_GLOW = card("CoinGlow", 1.2, 1.2, (X4 + 0.7, 1.25, 0.2), soft_glow("#FFD070", 0.35, "CoinGlow", power=1.8, alpha=0.35)[0])
wall_poly("RLamp", [(-0.1, 0.0), (0.1, 0.0), (0.06, 0.08), (-0.06, 0.08)], -0.05, flat("#8A5A30"), loc=(X4 - 1.5, 1.7, 0.02))
RLAMP_FL = card("RLampFlame", 0.06, 0.12, (X4 - 1.5, 1.62, 0.17), soft_glow("#FFD27A", 3.0, "RLampFlame", power=0.9)[0])
RLAMP_GM, RLAMP_GE = soft_glow("#FFB25A", 0.9, "RLampGlow", power=1.5, alpha=0.7)
card("RLampGlow", 2.6, 2.6, (X4 - 1.5, 1.6, 0.5), RLAMP_GM)
M3R = Person("Man3R", (X4 + 0.6, 0.2, 0), MAN3, yaw=-120, turban=True, beard="#1E1410", short_beard=True)
close_set("room3")
