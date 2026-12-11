# ================================================================ Story 5 cast: the man on the ladder, the warners, the Sabbath-breakers.
# The apes are only ever dark silhouettes in shadow (no faces, no gore).
def palx(robe, robe_d, wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", belt="#3A2418"):
    return dict(robe=robe, robe_d=robe_d, wrap=wrap, wrap_d=wrap_d, skin=skin, skin_d=skin_d, sandal="#3A2A20", belt=belt, hood=_hexf(wrap_d, 0.85))


WARNER_P = palx("#E4DCCB", "#C6BCA8", wrap="#F4F0E6", wrap_d="#D8D2C4", belt="#8A7A60")
CLIMB_P = palx("#5A6E8A", "#46586E", wrap="#D08A3A", wrap_d="#A0662A", skin="#94603E", skin_d="#62402A", belt="#2A3446")
WC_P = [palx("#6A7A5A", "#525E46", wrap="#2E3E62", wrap_d="#202C48", skin="#86583A", skin_d="#5A3A26"), palx("#8A6E4A", "#6E5638", wrap="#F0E8D4", wrap_d="#A84A38", skin="#9A6A48", skin_d="#6A4630")]
FISH_P = [palx("#3E5E7A", "#2E4A62", wrap="#EDE6D6", wrap_d="#4A6A90", skin="#7E5236", skin_d="#553620", belt="#1C2A40"), palx("#7A3E2E", "#5E2E22", wrap="#8A7A62", wrap_d="#6E604C", skin="#A0704C", skin_d="#6E4A32"),
          dict(palx("#5A5A3A", "#46462C", wrap="#B0563A", wrap_d="#84402A", skin="#8A5A3C", skin_d="#5E3A28"), bare=True)]
OTHER_P = [palx("#4A4A6A", "#383852", wrap="#4A6A4E", wrap_d="#36503A"), dict(bare=True, **palx("#7A6430", "#5E4C24", wrap="#C8B89A", wrap_d="#7A5A3A", skin="#9A6A48", skin_d="#6A4630"))]
APE_C = "#1A1512"


def ape(name, loc, s=1.0, facing=1):
    """an ape as a flat dark silhouette (hunched, knuckles on the ground), always turned to the camera. Returns (root, head pivot, body)."""
    root = kit.empty(loc, name)
    face_cam(root)
    inn = pivot(name + "In", (0, 0, 0), root)
    inn.scale = (facing * s, s, s)
    m = flat(APE_C)
    body = pivot(name + "Body", (0, 0, 0), inn)
    # a chimp-like profile, knuckle-walking: long straight front arms, shoulders high, the back sloping down to a low rump,
    # short bent hind legs, a low head thrust forward with a heavy brow and a jutting muzzle
    piece(name + "Torso", curve([(-0.34, 0.48), (-0.26, 0.62), (-0.08, 0.76), (0.1, 0.84), (0.24, 0.8), (0.3, 0.66), (0.22, 0.5),
                                 (0.02, 0.4), (-0.26, 0.38)], 4), 0.0, m, body)
    piece(name + "LegB", [(-0.36, 0.48), (-0.2, 0.44), (-0.1, 0.26), (-0.04, 0.06), (0.06, 0.0), (-0.16, 0.0), (-0.18, 0.08), (-0.24, 0.24), (-0.36, 0.34)], 0.001, m, body)
    piece(name + "LegF", [(-0.24, 0.46), (-0.08, 0.42), (0.0, 0.24), (0.06, 0.05), (0.14, 0.0), (-0.06, 0.0), (-0.08, 0.08), (-0.12, 0.24), (-0.22, 0.36)], -0.001, m, body)
    piece(name + "ArmB", [(0.04, 0.8), (0.2, 0.8), (0.27, 0.42), (0.33, 0.07), (0.38, 0.0), (0.22, 0.0), (0.2, 0.08), (0.15, 0.42)], 0.002, m, body)
    piece(name + "ArmF", [(0.1, 0.78), (0.26, 0.76), (0.34, 0.42), (0.42, 0.07), (0.47, 0.0), (0.31, 0.0), (0.29, 0.08), (0.21, 0.42)], -0.002, m, body)
    piece(name + "Neck", [(0.12, 0.84), (0.26, 0.83), (0.36, 0.78), (0.38, 0.68), (0.3, 0.62), (0.16, 0.66)], -0.0005, m, body)
    H = pivot(name + "Head", (0.28, 0.0, 0.74), body)
    piece(name + "Skull", ell(0.07, 0.0, 0.1, 0.1, n=18), -0.001, m, H)
    piece(name + "Muzzle", ell(0.15, -0.045, 0.085, 0.06, n=14), -0.0012, m, H)
    piece(name + "Brow", ell(0.12, 0.045, 0.075, 0.032, n=10), -0.0011, m, H)
    piece(name + "Ear", ell(0.02, 0.02, 0.035, 0.045, n=10), -0.0013, m, H)
    sm_ = soft_glow("#0A0604", 0.0, name + "Shadow", power=1.2, alpha=0.5)[0]
    sh_ = card(name + "Shadow", 0.9 * s, 0.4 * s, (loc[0], loc[1], 0.012), sm_, upright=False)
    return root, H, body, sh_


# ================================================================ SET 1: the walled town at the sea (origin 0, 0, 0). The wall runs along y 5;
# the warners' side is toward the camera (y < 5), the Sabbath-breakers' quarter is behind it.
SAND = tex_mat("#B8A07C", var=0.08, scale=0.6, grime=0.0, img="aerial_sand", tile=3.0)
ground_poly("TownGround", [(-60, -40), (60, -40), (60, 60), (-60, 60)], 0, SAND)
ground_poly("Lane", [(-14, 1.2), (14, 1.2), (14, 4.95), (-14, 4.95)], 0.002, tex_mat("#A88E6C", var=0.08, scale=1.2, grime=0.0, img="gravelly_sand", tile=2.0))
ground_poly("Yard", [(-14, 5.3), (14, 5.3), (14, 9.2), (-14, 9.2)], 0.002, tex_mat("#9A8466", var=0.08, scale=1.2, grime=0.0, img="gravelly_sand", tile=2.0))
DAWN_SKY = card("TownSky", 300, 320, (0, 70, -8), vgrad_mat("TownSkyDawn", "#F2C8A0", "#7090B8", 0.55), base=True)
DAWN_SKYS = card("TownSkyS", 300, 320, (0, -70, -8), vgrad_mat("TownSkyDawnS", "#F2C8A0", "#7090B8", 0.55), base=True, yaw=180)
NIGHT_SKY = card("TownSkyN", 300, 320, (0, 69, -8), vgrad_mat("TownSkyNight", "#2A2448", "#0C1020", 0.5), base=True)
for i in range(30):
    card(f"TStar{i}", 0.12, 0.12, (random.uniform(-60, 60), 67, random.uniform(10, 40)), soft_glow("#E8EEFF", 1.5, f"TStar{i}", power=0.6)[0])
STARS = [o for o in bpy.data.objects if o.name.startswith("TStar")]
for k, (dist, col, amp, h0) in enumerate(((50, "#A8B0B4", 2.0, 0.6), (64, "#9AA2AA", 4.0, 1.6))):
    xs = [-90 + i * 6 for i in range(31)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.11 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"TownHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
# the dividing wall, with a gate (two leaves on hinges) and a bolt on the warners' side
WALLM = tex_mat("#8A7058", var=0.12, scale=1.4, grime=0.35, img="rough_block_wall", tile=1.4)
WALL_H = 3.2
for nm_, x0_, x1_, z0_ in (("WallL", -14, 1.0, 0.0), ("WallR", 2.6, 14, 0.0), ("WallTop", 1.0, 2.6, 2.55)):
    wall_poly(nm_, [(x0_, z0_), (x1_, z0_), (x1_, WALL_H), (x0_, WALL_H)], 0, WALLM, loc=(0, 5.0, 0))
    wall_poly(nm_ + "Back", [(x0_, z0_), (x1_, z0_), (x1_, WALL_H), (x0_, WALL_H)], 0, WALLM, loc=(0, 5.3, 0))
ground_poly("WallCap", [(-14, 4.95), (14, 4.95), (14, 5.35), (-14, 5.35)], WALL_H, flat("#5E4A3A"))
wall_poly("GateJambL", [(0.95, 0), (1.05, 0), (1.05, 2.6), (0.95, 2.6)], -0.01, flat("#4A3A2C"), loc=(0, 5.0, 0))
wall_poly("GateJambR", [(2.55, 0), (2.65, 0), (2.65, 2.6), (2.55, 2.6)], -0.01, flat("#4A3A2C"), loc=(0, 5.0, 0))
GATE = []
for k_, (hx_, sgn_) in enumerate(((1.05, 1), (2.55, -1))):
    h_ = kit.empty((hx_, 5.02, 0), f"GateHinge{k_}")
    lf_ = wall_poly(f"GateLeaf{k_}", [(0, 0), (0.75 * sgn_, 0), (0.75 * sgn_, 2.5), (0, 2.5)], 0.0,
                    tex_mat("#5A3A22", var=0.06, scale=3.0, grime=0.2, img="weathered_brown_planks_soft", tile=1.2, tk=0.5))
    lf_.parent = h_
    for j_ in range(3):
        wall_poly(f"GateStrap{k_}{j_}", [(0.05 * sgn_, 0.4 + 0.8 * j_), (0.7 * sgn_, 0.4 + 0.8 * j_), (0.7 * sgn_, 0.47 + 0.8 * j_), (0.05 * sgn_, 0.47 + 0.8 * j_)],
                  -0.008, flat("#2A2018")).parent = h_
    GATE.append(h_)
BOLT = kit.empty((1.8, 4.96, 1.25), "Bolt")
wall_poly("BoltBar", [(-0.7, -0.05), (0.7, -0.05), (0.7, 0.05), (-0.7, 0.05)], -0.02, flat("#3A2A1C")).parent = BOLT
for bx_ in (0.75, 2.85):
    wall_poly(f"BoltHook{bx_}", [(bx_ - 0.06, 1.15), (bx_ + 0.06, 1.15), (bx_ + 0.06, 1.35), (bx_ - 0.06, 1.35)], -0.03, flat("#2A2018"), loc=(0, 5.0, 0))
# the ladder leaning on the wall
LADDER = kit.empty((-1.5, 4.12, 0), "Ladder")
LADDER.rotation_euler = (math.radians(-13), 0, 0)
LWOOD = flat("#7A5634")
for sx_ in (-0.22, 0.22):
    wall_poly(f"LadderRail{sx_}", [(sx_ - 0.035, 0), (sx_ + 0.035, 0), (sx_ + 0.035, 3.25), (sx_ - 0.035, 3.25)], -0.02, LWOOD).parent = LADDER   # top just under the wall top: never across his chest from the far side
for j_ in range(10):
    wall_poly(f"LadderRung{j_}", [(-0.22, 0.28 + 0.31 * j_), (0.22, 0.28 + 0.31 * j_), (0.22, 0.32 + 0.31 * j_), (-0.22, 0.32 + 0.31 * j_)], -0.015, LWOOD).parent = LADDER
for ob_ in LADDER.children:                    # real thickness: the ladder reads as wood from the side too, not a paper strip
    m_ = ob_.modifiers.new("Thick", "SOLIDIFY"); m_.thickness = 0.07 if "Rail" in ob_.name else 0.045; m_.offset = 0
# houses: the warners' side (behind the camera, seen in reverse shots) and the closed quarter behind the wall
for i, (x, w, h, col) in enumerate(((-9.0, 4.0, 2.8, "#C4A87E"), (-4.5, 4.2, 3.0, "#CAB088"), (0.5, 4.4, 2.7, "#BEA27A"), (5.2, 4.0, 3.0, "#C8AC84"),
                                     (9.6, 4.2, 2.6, "#C0A47C"))):
    house(f"WHouse{i}", x, -4.6, w, 2.6, h, col, yaw=math.pi, windows=2)
for i, (x, w, h, col) in enumerate(((-9.0, 4.0, 3.4, "#B49A76"), (-4.6, 4.2, 3.8, "#AE9470"), (0.2, 4.4, 3.6, "#B89E78"), (4.8, 4.0, 3.9, "#AA906C"),
                                     (9.2, 4.4, 3.5, "#B29874"))):
    house(f"QHouse{i}", x, 10.8, w, 2.6, h, col, door="#3A2416", windows=2)
for i, (x, y, h, lean) in enumerate(((-6.5, 3.0, 4.8, -0.3), (6.8, 2.6, 5.2, 0.35), (-11, 8.0, 5.0, 0.3), (12, 7.5, 4.6, -0.3), (3.5, -8.0, 4.8, 0.2))):
    palm(f"TownPalm{i}", (x, y, 0), h, lean)
# the wall's shadow over the yard at dawn (the apes stand in it)
card("YardShade", 28, 3.8, (0, 7.2, 0.006), soft_glow("#1A120C", 0.0, "YardShade", power=0.6, alpha=0.45)[0], upright=False)
# torches by the gate (lit at night)
TORCH_M, TORCH_E = soft_glow("#FFC060", 3.0, "Torch", power=0.9)
TORCHES = [card(f"Torch{i}", 0.08, 0.18, (x_, 4.9, 2.25), TORCH_M) for i, x_ in enumerate((0.6, 3.0))]
TGLOW_M, TGLOW_E = soft_glow("#FFA050", 0.9, "TorchGlow", power=1.6, alpha=0.6)
TGLOWS = [card(f"TorchGlow{i}", 2.6, 2.6, (x_, 4.85, 2.2), TGLOW_M) for i, x_ in enumerate((0.6, 3.0))]
for i, x_ in enumerate((0.6, 3.0)):
    wall_poly(f"TorchHolder{i}", [(x_ - 0.03, 1.9), (x_ + 0.03, 1.9), (x_ + 0.03, 2.2), (x_ - 0.03, 2.2)], -0.03, flat("#2A2018"), loc=(0, 5.0, 0))
# people in the town
CLIMBER = Person("Climber", (-1.5, 3.7, 0), CLIMB_P, yaw=90, turban=True, beard="#1E1410", short_beard=True)
WARNER = Person("Warner", (-0.6, 3.2, 0), WARNER_P, yaw=0, turban=True, beard="#E6E2DA")
WCOMP = [Person("WComp0", (-1.4, 3.6, 0), WC_P[0], yaw=10, turban=False, beard="#2B1A12"),
         Person("WComp1", (-1.2, 2.6, 0), WC_P[1], yaw=-10, turban=True, beard="#1A120C", short_beard=True)]
FISHT = [Person(f"FishT{i}", (3.2 + 0.9 * i, 3.4 - 0.4 * (i % 2), 0), FISH_P[i], yaw=180, turban=(i == 0), hood=(i == 1), beard="#1E1410", short_beard=(i == 2))
         for i in range(3)]
OTHERS = [Person(f"Other{i}", (-3.6 + 0.8 * i, 1.8 + 0.3 * i, 0), OTHER_P[i], yaw=-35 + 20 * i, turban=(i == 0), beard="#2B1A12", short_beard=bool(i)) for i in range(2)]
# at dawn, after the apes are seen: the warner and two of his people at the open gate, facing into the yard
GMEN = [Person("WarnerG", (1.5, 5.6, 0), WARNER_P, yaw=90, turban=True, beard="#E6E2DA"),
        Person("WCompG0", (2.4, 5.9, 0), WC_P[0], yaw=80, turban=False, beard="#2B1A12"),
        Person("WCompG1", (0.7, 5.9, 0), WC_P[1], yaw=100, turban=True, beard="#1A120C", short_beard=True)]
# the apes: start in the yard behind the wall
APE_POS = [(0.6, 7.6, 1), (1.9, 8.1, -1), (3.0, 7.3, -1), (-0.8, 8.3, 1), (2.6, 9.0, -1), (-2.0, 7.2, 1)]
APES = [ape(f"Ape{i}", (x_, y_, 0), 1.0 + 0.1 * ((i * 7) % 3) / 2, f_) for i, (x_, y_, f_) in enumerate(APE_POS)]
close_set("town")

# ================================================================ SET 2: the shore (origin 300, 0, 0): the sea from y 4, boats, the fishermen; the fish.
X2 = 300
ground_poly("Sea", [(X2 - 100, 4.0), (X2 + 100, 4.0), (X2 + 100, 140), (X2 - 100, 140)], -0.02, tex_mat("#4E7A8E", var=0.08, scale=0.3, grime=0.0))
shore_ = [(X2 + x, 4.0 + 0.25 * math.sin(x * 0.7)) for x in range(-60, 61, 2)]
ground_poly("Beach", [(X2 - 60, -40)] + shore_ + [(X2 + 60, -40)], 0.0, tex_mat("#C8B08C", var=0.08, scale=0.5, grime=0.0, img="aerial_sand", tile=3.0))
ground_poly("Foam", [(x, y + 0.25) for x, y in shore_] + [(x, y - 0.06) for x, y in reversed(shore_)], 0.003, flat("#E2EAEE"))
card("SeaSky", 300, 320, (X2, 130, -8), vgrad_mat("SeaSky", "#F0D8B8", "#6E9AC0", 0.55), base=True)
card("SeaSkyS", 300, 320, (X2, -70, -8), vgrad_mat("SeaSkyS", "#F0D8B8", "#6E9AC0", 0.55), base=True, yaw=180)
for i, (x, y, w, h, col) in enumerate(((-11, 0.5, 3.6, 2.6, "#C4A87E"), (-15, 2.5, 3.8, 2.9, "#BEA27A"), (-19, 0.8, 4.0, 2.7, "#C8AC84"),
                                         (12, -0.5, 3.6, 2.5, "#C0A47C"), (16, 1.6, 4.0, 3.0, "#C6AA82"))):
    house(f"SeaHouse{i}", X2 + x, y, w, 2.6, h, col, windows=2)
for i, (x, y, h, lean) in enumerate(((-8, 2.0, 4.8, 0.3), (8.5, 1.5, 5.2, -0.35), (-13, -2.5, 4.4, 0.2))):
    palm(f"SeaPalm{i}", (X2 + x, y, 0), h, lean)
BOATW = tex_mat("#6A4A2E", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.0)
for i, (x, y, yw) in enumerate(((4.5, 2.6, 15), (6.6, 2.0, -10), (-5.0, 2.8, 5))):
    b_ = kit.empty((X2 + x, y, 0), f"Boat{i}")
    b_.rotation_euler = (0, 0, math.radians(yw))
    wall_poly(f"BoatHull{i}", [(-1.4, 0.35), (1.4, 0.35), (1.1, 0.0), (-1.1, 0.0)], 0.0, BOATW).parent = b_
    wall_poly(f"BoatRim{i}", [(-1.45, 0.32), (1.45, 0.32), (1.45, 0.38), (-1.45, 0.38)], -0.005, flat("#3A2A1C")).parent = b_
# the hung nets by the boats (idle on the Sabbath)
NETM = flat("#3A3A34")
for i in range(9):
    wall_poly(f"HangNetV{i}", [(-1.8 + 0.4 * i, 0.2), (-1.78 + 0.4 * i, 0.2), (-1.78 + 0.4 * i, 1.6), (-1.8 + 0.4 * i, 1.6)], 0.0, NETM, loc=(X2 + 1.5, 1.0, 0))
for j in range(5):
    wall_poly(f"HangNetH{j}", [(-1.8, 0.3 + 0.3 * j), (1.4, 0.3 + 0.3 * j), (1.4, 0.32 + 0.3 * j), (-1.8, 0.32 + 0.3 * j)], 0.0, NETM, loc=(X2 + 1.5, 1.0, 0))
# the fish: backs and fins at the surface, everywhere close to shore (only on the Sabbath)
FISHM, RIPM, SHEENM = flat("#2C4654"), flat("#8EAEBC"), flat("#B8C8D0")
FISH = []
for i in range(110):
    fx_, fy_ = X2 + random.uniform(-9, 9), random.uniform(4.5, 14)
    r_ = kit.empty((fx_, fy_, 0.0), f"Fish{i}")
    a_ = random.uniform(0, 6.28)
    l_ = random.uniform(0.35, 0.6)
    r_.rotation_euler = (0, 0, a_)
    ground_poly(f"FishBack{i}", ell(0, 0, l_, 0.26 * l_, n=12), 0.0, FISHM).parent = r_
    ground_poly(f"FishSheen{i}", ell(0.05 * l_, 0.04 * l_, 0.6 * l_, 0.08 * l_, n=10), 0.003, SHEENM).parent = r_
    ground_poly(f"FishTail{i}", [(-l_ * 0.9, 0), (-l_ * 1.3, 0.16 * l_), (-l_ * 1.3, -0.16 * l_)], 0.0, FISHM).parent = r_
    FISH.append(r_)
# the trick: channels dug from the sea into the sand, nets on posts; the trapped fish; the baskets
CHANNELS = []
for i, cx_ in enumerate((-3.0, 0.0, 3.0)):
    CHANNELS.append(ground_poly(f"Channel{i}", [(X2 + cx_ - 0.35, 4.2), (X2 + cx_ + 0.35, 4.2), (X2 + cx_ + 0.3, 1.4), (X2 + cx_ - 0.3, 1.4)], 0.004,
                                flat("#4A6C7C")))
    CHANNELS.append(ground_poly(f"ChannelBank{i}", [(X2 + cx_ - 0.55, 4.2), (X2 + cx_ + 0.55, 4.2), (X2 + cx_ + 0.5, 1.2), (X2 + cx_ - 0.5, 1.2)], 0.0035,
                                flat("#8A765A")))
NETS = []
for i, cx_ in enumerate((-3.0, 0.0, 3.0)):
    for px_ in (-0.9, 0.9):
        NETS.append(wall_poly(f"NetPost{i}{px_}", [(cx_ + px_ - 0.04, -0.2), (cx_ + px_ + 0.04, -0.2), (cx_ + px_ + 0.04, 0.9), (cx_ + px_ - 0.04, 0.9)], 0.0,
                              flat("#4A3420"), loc=(X2, 4.6, 0)))
    for j in range(7):
        NETS.append(wall_poly(f"NetV{i}{j}", [(cx_ - 0.9 + 0.3 * j, -0.1), (cx_ - 0.88 + 0.3 * j, -0.1), (cx_ - 0.88 + 0.3 * j, 0.75), (cx_ - 0.9 + 0.3 * j, 0.75)],
                              -0.005, NETM, loc=(X2, 4.6, 0)))
    for j in range(4):
        NETS.append(wall_poly(f"NetH{i}{j}", [(cx_ - 0.9, 0.0 + 0.22 * j), (cx_ + 0.9, 0.0 + 0.22 * j), (cx_ + 0.9, 0.02 + 0.22 * j), (cx_ - 0.9, 0.02 + 0.22 * j)],
                              -0.005, NETM, loc=(X2, 4.6, 0)))
TRAPPED = []
for i in range(18):
    cx_ = (-3.0, 0.0, 3.0)[i % 3]
    r_ = kit.empty((X2 + cx_ + random.uniform(-0.18, 0.18), random.uniform(1.6, 3.9), 0.006), f"Trapped{i}")
    ground_poly(f"TrappedBody{i}", ell(0, 0, 0.07, 0.24, n=10), 0.0, flat("#9AAAB4")).parent = r_
    TRAPPED.append(r_)
BASKETS = []
for i, bx_ in enumerate((-1.6, 1.5, 4.2)):
    b_ = kit.empty((X2 + bx_, 1.1, 0), f"Basket{i}")
    wall_poly(f"BasketBody{i}", curve([(-0.35, 0.45), (0.35, 0.45), (0.28, 0.0), (-0.28, 0.0)], 2), 0.0, flat("#8A6A3A")).parent = b_
    for j in range(5):
        wall_poly(f"BasketFish{i}{j}", ell(-0.22 + 0.11 * j, 0.47, 0.09, 0.05, n=10), 0.005, flat("#B4C0C8")).parent = b_
    BASKETS.append(b_)
SEAFISHERS = [Person(f"SeaFisher{i}", (X2 - 0.9 + 0.9 * i, 1.6 + 0.3 * (i % 2), 0), FISH_P[i], yaw=-90 + (-25, 0, 25)[i], turban=(i == 0), hood=(i == 1),
                     beard="#1E1410", short_beard=(i == 2)) for i in range(3)]
close_set("sea")
