# ================================================================ Story 3 cast: the rich old father and his three sons
FATHER = dict(robe="#5A1E2E", robe_d="#44162A", wrap="#F2EADA", wrap_d="#D8CDB8", skin="#8E5E40", skin_d="#62402C", sandal="#3A2A20", belt="#C8A040")
SON1 = dict(robe="#2E4A6E", robe_d="#233A58", wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#1C2A40")
SON2 = dict(robe="#7A6430", robe_d="#5E4C24", wrap="#F0E6D2", wrap_d="#D8CBB2", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#4A3A1A")
SON3 = dict(robe="#3E6A54", robe_d="#2E5240", wrap="#E6E0D2", wrap_d="#CCC4B2", skin="#86583A", skin_d="#5A3A26", sandal="#2E2420", belt="#1E3A2C")
OLD_BEARD = "#E6E2DA"


def bedridden(name, loc, pal):
    """the old father lying propped on pillows, seen from the side (head left, face up toward his feet), a flat cut-out facing -Y.
    Returns (root, head pivot, mouth pivot)."""
    root = kit.empty(loc, name)
    sk, skd = flat(pal["skin"]), flat(pal["skin_d"])
    layered(name + "Bed", [
        (curve([(-1.12, 0.0), (-0.48, 0.0), (-0.5, 0.15), (-0.6, 0.31), (-0.84, 0.42), (-1.06, 0.36), (-1.14, 0.16)], 4), flat("#9A6A3A")),
        (ell(-0.82, 0.1, 0.3, 0.1), flat("#B8864A")),
        (curve([(-0.62, 0.0), (1.12, 0.0), (1.13, 0.13), (0.98, 0.21), (0.62, 0.22), (0.2, 0.3), (-0.2, 0.37), (-0.5, 0.35), (-0.63, 0.26)], 4),
         tex_mat(pal["robe"], var=0.06, scale=6.0, grime=0.0)),
        (curve([(-0.5, 0.315), (0.2, 0.275), (0.6, 0.195), (0.97, 0.175), (0.97, 0.15), (0.6, 0.17), (0.2, 0.25), (-0.5, 0.29)], 3), flat("#C8A040")),
        (ell(-0.36, 0.36, 0.09, 0.045), flat(pal["robe_d"])),
        (ell(-0.29, 0.375, 0.05, 0.035), sk)], root, 0.0)
    # the head is the cast's own side-view head (as the sons and every man in Story 1 and 2), laid back on the pillows
    H = pivot(name + "Head", (-0.74, -0.012, 0.37), root)
    wd = pal["wrap_d"]
    piece(name + "Hair", ell(-0.045, -0.02, 0.1, 0.12), 0.004, flat("#8A8680"), H)
    piece(name + "Face", FACE_S, 0.0, sk, H)
    piece(name + "Ear", ell(-0.02, -0.015, 0.024, 0.036), -0.0015, skd, H)
    piece(name + "Nose", curve([(0.12, 0.012), (0.158, -0.03), (0.165, -0.048), (0.13, -0.052), (0.12, -0.03)], 3), -0.001, sk, H)
    piece(name + "Shade", ell(0.07, 0.03, 0.075, 0.04), -0.002, skd, H)
    piece(name + "Turban", TURBAN_S, -0.006, flat(pal["wrap"]), H)
    layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, flat(pal["wrap"]))], H, -0.0068, step=-0.0003)
    # he speaks with his jaw: the beard drops and the dark of the mouth shows behind it (no mouth drawn on the beard)
    piece(name + "MouthIn", ell(0.1, -0.075, 0.035, 0.022), -0.003, flat("#3A1612"), H)
    M = pivot(name + "Jaw", (0.0, 0.0, -0.02), H)
    piece(name + "Beard", [(x, z + 0.02) for x, z in BEARD_SIDE], -0.004, flat(OLD_BEARD), M)
    return root, H, M


# ================================================================ SET 1: the rich man's room at night (origin 0, 0, 0). Back wall at y 2.4; camera looks +Y.
PLASTER = tex_mat("#7A5A40", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8)
wall_poly("RmBack", [(-3.4, 0), (3.4, 0), (3.4, 3.2), (-3.4, 3.2)], 0, PLASTER, loc=(0, 2.4, 0))
for sx in (-3.2, 3.2):
    wall_poly(f"RmSide{sx}", [(-5, 0), (2.5, 0), (2.5, 3.2), (-5, 3.2)], 0, tex_mat("#6A4C36", var=0.1, scale=2.2, grime=0.3, img="plastered_wall_02", tile=1.8),
              loc=(sx, 0, 0)).rotation_euler = (0, 0, math.radians(90))
ground_poly("RmCeiling", [(-4, -6), (4, -6), (4, 2.45), (-4, 2.45)], 3.1, flat("#24180F"))
ground_poly("RmFloor", [(-4, -6), (4, -6), (4, 2.4), (-4, 2.4)], 0, tex_mat("#5A4230", var=0.08, scale=3.0, grime=0.0, img="floor_bricks_02", tile=1.4))
ground_poly("Rug", [(-2.3, -1.6), (2.5, -1.6), (2.5, 2.0), (-2.3, 2.0)], 0.003, flat("#C8A050"))
ground_poly("RugIn", [(-2.2, -1.5), (2.4, -1.5), (2.4, 1.9), (-2.2, 1.9)], 0.004, tex_mat("#7A2A24", var=0.08, scale=5.0, grime=0.0))
ground_poly("RugMid", [(-1.7, -1.1), (1.9, -1.1), (1.9, 1.5), (-1.7, 1.5)], 0.005, flat("#5A1E1E"))
for i in range(5):
    ground_poly(f"RugDiamond{i}", [(-1.3 + 0.75 * i, -0.85), (-1.1 + 0.75 * i, -0.65), (-1.3 + 0.75 * i, -0.45), (-1.5 + 0.75 * i, -0.65)], 0.006, flat("#C8A050"))
# a hanging tapestry behind the sons, and the window with its curtains
wall_poly("Tapestry", [(-0.95, 1.05), (1.5, 1.05), (1.5, 2.75), (-0.95, 2.75)], -0.01, flat("#C8A050"), loc=(0, 2.4, 0))
wall_poly("TapestryIn", [(-0.88, 1.12), (1.43, 1.12), (1.43, 2.68), (-0.88, 2.68)], -0.015, tex_mat("#2E3E66", var=0.08, scale=5.0, grime=0.1), loc=(0, 2.4, 0))
for i in range(3):
    wall_poly(f"TapArch{i}", ell(-0.45 + 0.75 * i, 1.35, 0.26, 1.0, 0, math.pi, n=14), -0.02, flat("#8A3A30"), loc=(0, 2.4, 0))
RWIN_M, RWIN_E = soft_glow("#5A70A8", 1.1, "RmWinPane", power=0.2)
wall_poly("RmWin", [(-0.42, 0), (0.42, 0), (0.42, 0.95), (-0.42, 0.95)], -0.01, RWIN_M, loc=(2.35, 2.4, 1.25))
wall_poly("RmWinArch", ell(0, 0.95, 0.42, 0.3, 0, math.pi, n=12), -0.01, RWIN_M, loc=(2.35, 2.4, 1.25))
for bx in (-0.14, 0.14):
    wall_poly(f"RmWinBar{bx}", [(-0.02, 0), (0.02, 0), (0.02, 1.2), (-0.02, 1.2)], -0.02, flat("#2A1E14"), loc=(2.35 + bx, 2.4, 1.25))
card("RmMoon", 0.22, 0.22, (2.5, 2.37, 1.95), soft_glow("#E8EEFF", 2.0, "RmMoon", power=0.8)[0])
CURTAINS = []
for k_, cx in enumerate((1.82, 2.88)):
    par = kit.empty((cx, 2.3, 2.5), f"Curtain{k_}")
    c_ = card(f"CurtainCloth{k_}", 0.44, 1.65, (0, 0, -0.82), tex_mat("#B89A64", var=0.1, scale=4.0, grime=0.1))
    c_.parent = par
    CURTAINS.append(par)
# the bed: a low wooden platform with a mattress, the blanket over him
wall_poly("BedFront", [(-1.3, 0), (1.25, 0), (1.25, 0.38), (-1.3, 0.38)], 0, tex_mat("#4A3020", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.2), loc=(0, 0.45, 0))
wall_poly("BedTrim", [(-1.3, 0.3), (1.25, 0.3), (1.25, 0.34), (-1.3, 0.34)], -0.005, flat("#C8A040"), loc=(0, 0.45, 0))
wall_poly("MattEdge", [(-1.3, 0.38), (1.25, 0.38), (1.25, 0.46), (-1.3, 0.46)], -0.004, flat("#CFC2A8"), loc=(0, 0.45, 0))
ground_poly("Mattress", [(-1.3, 0.45), (1.25, 0.45), (1.25, 1.4), (-1.3, 1.4)], 0.44, flat("#D8CCB4"))
ground_poly("BlanketTop", [(-0.5, 0.6), (1.15, 0.6), (1.15, 1.3), (-0.5, 1.3)], 0.46, tex_mat(FATHER["robe"], var=0.06, scale=6.0, grime=0.0))
FATHER_BED, FHEAD, FMOUTH = bedridden("FatherBed", (0.0, 0.95, 0.44), FATHER)
# the oil lamp on a stand by his head
wall_poly("LampStand", [(-0.03, 0), (0.03, 0), (0.03, 0.68), (-0.03, 0.68)], 0, flat("#6A4A2A"), loc=(-1.62, 1.05, 0))
wall_poly("LampStandTop", [(-0.14, 0.66), (0.14, 0.66), (0.14, 0.7), (-0.14, 0.7)], -0.005, flat("#8A6A3A"), loc=(-1.62, 1.05, 0))
wall_poly("RmLamp", [(-0.12, 0.0), (0.12, 0.0), (0.07, 0.09), (-0.07, 0.09)], -0.01, flat("#C8963A"), loc=(-1.62, 1.05, 0.7))
LAMP_FL = card("RmLampFlame", 0.06, 0.13, (-1.66, 1.03, 0.86), soft_glow("#FFD27A", 3.0, "RmLampFlame", power=0.9)[0])
LAMP_GM, LAMP_GE = soft_glow("#FFB25A", 0.9, "RmLampGlow", power=1.5, alpha=0.7)
LAMP_GL = card("RmLampGlow", 2.4, 2.4, (-1.62, 1.0, 0.95), LAMP_GM)
# his wealth: an open chest of gold and brass jars along the wall
wall_poly("ChestFront", [(-0.4, 0), (0.4, 0), (0.4, 0.48), (-0.4, 0.48)], 0, tex_mat("#5A3A22", var=0.08, scale=3.0, grime=0.2, img="dark_wood", tile=1.0),
          loc=(2.35, 1.35, 0))
wall_poly("ChestBand", [(-0.4, 0.38), (0.4, 0.38), (0.4, 0.42), (-0.4, 0.42)], -0.005, flat("#C8A040"), loc=(2.35, 1.35, 0))
ground_poly("ChestTop", [(1.95, 1.35), (2.75, 1.35), (2.75, 1.95), (1.95, 1.95)], 0.48, flat("#3A2416"))
ground_poly("ChestGold", ell(2.35, 1.62, 0.33, 0.22, n=14), 0.5, flat("#E8B840", "RmGold", 1.1))
wall_poly("ChestLid", [(-0.4, 0), (0.4, 0), (0.4, 0.42), (-0.4, 0.42)], 0, flat("#4A3020"), loc=(2.35, 1.95, 0.48))
card("ChestGlow", 1.0, 0.8, (2.35, 1.6, 0.6), soft_glow("#FFD070", 0.35, "ChestGlow", power=1.8, alpha=0.35)[0])
for i, (x, h) in enumerate(((-2.6, 0.55), (-2.3, 0.4), (2.9, 0.5))):
    wall_poly(f"Jar{i}", curve([(-0.12, 0.0), (0.12, 0.0), (0.16, h * 0.5), (0.07, h * 0.85), (0.09, h), (-0.09, h), (-0.07, h * 0.85), (-0.16, h * 0.5)], 4),
              0, flat("#B8863A"), loc=(x, 2.1, 0))
# the three sons stand behind the bed, looking down at him
S1 = Person("Son1", (-0.35, 1.8, 0), SON1, yaw=-115, turban=True, beard="#2B1A12")
S2 = Person("Son2", (0.38, 1.92, 0), SON2, yaw=-125, turban=True, beard="#3A2414", short_beard=True)
S3 = Person("Son3", (1.05, 1.78, 0), SON3, yaw=-135, turban=True, beard="#1E1410", short_beard=True)
SONS = (S1, S2, S3)
close_set("room")

# ================================================================ SET 2: night, behind a wall a fire (origin 300, 0, 0). The body is never shown.
X2 = 300
ground_poly("YardGround", [(X2 - 40, -20), (X2 + 40, -20), (X2 + 40, 3.0), (X2 - 40, 3.0)], 0,
            tex_mat("#3A2E26", var=0.1, scale=0.9, grime=0.0, img="gravelly_sand", tile=1.6))
wall_poly("YardWall", [(-9, 0), (9, 0), (9, 2.3), (-9, 2.3)], 0, tex_mat("#5A4434", var=0.12, scale=1.4, grime=0.35, img="rough_block_wall", tile=1.4),
          loc=(X2, 3.0, 0))
wall_poly("YardWallCap", [(-9, 2.3), (9, 2.3), (9, 2.4), (-9, 2.4)], -0.01, flat("#3A2C22"), loc=(X2, 3.0, 0))
for i, (x, h) in enumerate(((-7.5, 4.5), (6.5, 5.5))):
    palm(f"YardPalm{i}", (X2 + x, 6.0, 0), h, 0.4 * (1 if i else -1))
card("YardSky", 200, 80, (X2, 60, -6), vgrad_mat("YardSky", "#2A2448", "#0C1020", 0.5), base=True)
for i in range(40):
    card(f"Star{i}", 0.12, 0.12, (X2 + random.uniform(-60, 60), 58, random.uniform(8, 40)), soft_glow("#E8EEFF", 1.5, f"Star{i}", power=0.6)[0])
FIRE_GM, FIRE_GE = soft_glow("#FF7A30", 0.0, "FireGlow", power=1.6, alpha=0.85)
FIRE_GL = [card(f"FireGlow{i}", w, w, (X2 + x, 3.6, z), FIRE_GM) for i, (x, z, w) in enumerate(((0.0, 2.2, 6.0), (-0.9, 2.6, 3.5), (1.0, 2.4, 3.8)))]
FLAME_M, FLAME_E = soft_glow("#FFB040", 0.0, "Flame", power=0.9, alpha=0.95)
FLAME_M2, FLAME_E2 = soft_glow("#FF6A20", 0.0, "Flame2", power=1.1, alpha=0.9)
FLAMES = []
for i in range(9):
    par = kit.empty((X2 - 1.4 + 0.35 * i, 3.4 + 0.06 * (i % 3), 2.15), f"FlameP{i}")
    w_, h_ = random.uniform(0.35, 0.55), random.uniform(0.8, 1.5)
    fl_ = card(f"Flame{i}", w_, h_, (0, 0, 0), FLAME_M if i % 2 else FLAME_M2, base=True)
    fl_.parent = par
    par.scale = (1, 1, 0.01)
    FLAMES.append(par)
SMOKE_M, SMOKE_E = soft_glow("#2A2422", 0.5, "Smoke", power=1.4, alpha=0.55)
SMOKE = [card(f"Smoke{i}", 2.0, 2.0, (X2, 3.8, 3.0), SMOKE_M) for i in range(8)]
SPARK_M, SPARK_E = soft_glow("#FFC060", 3.0, "Spark", power=0.7)
SPARKS = [card(f"Spark{i}", 0.04, 0.04, (X2, 3.6, 2.4), SPARK_M) for i in range(40)]
SONS_Y = [Person("Son1Y", (X2 - 0.75, 0.7, 0), SON1, yaw=90, turban=True, beard="#2B1A12"),
          Person("Son2Y", (X2 + 0.05, 0.95, 0), SON2, yaw=90, turban=True, beard="#3A2414", short_beard=True),
          Person("Son3Y", (X2 + 0.8, 0.7, 0), SON3, yaw=95, turban=True, beard="#1E1410", short_beard=True)]
close_set("yard")

# ================================================================ SET 3: land and sea under a windy grey sky (origin 600, 0, 0). The ash scatters and is gathered.
X3 = 600
G = (X3 + 0.5, 4.0)                                    # where the ash is gathered and he stands again
ground_poly("Sea", [(X3 - 100, -20), (X3 + 120, -20), (X3 + 120, 120), (X3 - 100, 120)], -0.03, tex_mat("#4E6C82", var=0.08, scale=0.25, grime=0.0))
shore = [(X3 + 2.5 + 0.35 * y + 0.4 * math.sin(y * 0.4), y) for y in range(-20, 100, 4)]
ground_poly("Land", [(X3 - 100, -20)] + shore + [(X3 - 100, 96)], 0.0, tex_mat("#B8A888", var=0.08, scale=0.4, grime=0.0, img="aerial_sand", tile=3.0))
ground_poly("Foam", [(x + 0.25, y) for x, y in shore] + [(x - 0.05, y) for x, y in reversed(shore)], 0.002, flat("#DCE4EA"))
WAVE_M = flat("#8AA4B6")
for i in range(40):
    y_ = random.uniform(-4, 70)
    x_ = X3 + 2.5 + 0.35 * y_ + random.uniform(2, 30)
    ground_poly(f"Wave{i}", [(x_, y_), (x_ + random.uniform(1.0, 3.0), y_ + 0.3), (x_ + 0.2, y_ + 0.12)], -0.02, WAVE_M)
for k, (dist, col, amp, h0) in enumerate(((45, "#8A8A80", 3.0, 1.0), (70, "#A2A6A6", 5.0, 2.0))):
    xs = [X3 - 100 + i * 4 for i in range(30)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.05 + ph)) * (0.6 + 0.4 * math.sin(x * 0.12 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"CoastHill{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
card("CoastSky", 300, 120, (X3, 95, -8), vgrad_mat("CoastSky", "#D0D6DE", "#7C8794", 0.55), base=True)
for i in range(4):
    palm(f"CoastPalm{i}", (X3 - 4 - 5 * i, 9 + 7 * i, 0), 4.5 + i * 0.6, 0.35)
ASH_M, ASH_E = soft_glow("#2E2A28", 0.4, "Ash", power=1.0, alpha=0.92)
ASH_M2, ASH_E2 = soft_glow("#77716C", 0.6, "Ash2", power=1.0, alpha=0.85)
ASH = []
for i in range(230):
    s_ = random.uniform(0.08, 0.16)
    ASH.append(card(f"Ash{i}", s_, s_, (X3 - 1.5, 1.0, 1.2), ASH_M if i % 3 else ASH_M2))
COLUMN_M, COLUMN_E = soft_glow("#FFF0D0", 0.0, "Column", power=1.2, alpha=0.5)
card("Column", 1.3, 7.0, (G[0], G[1] + 0.05, 0.0), COLUMN_M, base=True)
FLASH_M, FLASH_E = soft_glow("#FFF6E0", 0.0, "Flash", power=1.5, alpha=0.9)
card("Flash", 4.0, 4.0, (G[0], G[1] - 0.1, 1.1), FLASH_M)
FATHER_C = Person("FatherC", (G[0], G[1], 0), FATHER, yaw=-95, turban=True, beard=OLD_BEARD)
close_set("coast")

# ================================================================ SET 4: before his Lord, alone in a shaft of light (origin 900, 0, 0). Nothing else is shown.
X4 = 900
ground_poly("VoidFloor", [(X4 - 60, -30), (X4 + 60, -30), (X4 + 60, 60), (X4 - 60, 60)], 0, flat("#3A3430"))
card("VoidBack", 200, 90, (X4, 40, -10), vgrad_mat("VoidBack", "#4A4038", "#141010", 0.6), base=True)
BEAM_M, BEAM_E = soft_glow("#FFE8C0", 1.0, "Beam", power=1.3, alpha=0.35)
card("Beam", 2.4, 10.0, (X4, 0.25, 0.0), BEAM_M, base=True)
POOL_M, POOL_E = soft_glow("#FFE0B0", 0.9, "Pool", power=1.6, alpha=0.6)
card("Pool", 3.4, 2.4, (X4, 0.0, 0.01), POOL_M, upright=False)
WARM_M, WARM_E = soft_glow("#FFC870", 0.0, "Warm", power=1.4, alpha=0.6)
card("Warm", 14.0, 12.0, (X4, 6.0, 1.0), WARM_M)
MOTE_M, MOTE_E = soft_glow("#FFF0D0", 1.6, "Mote", power=0.8)
MOTES = [card(f"Mote{i}", 0.025, 0.025, (X4 + random.uniform(-1.1, 1.1), random.uniform(-0.6, 0.9), random.uniform(0.2, 3.5)), MOTE_M) for i in range(36)]
FATHER_L = Person("FatherL", (X4, 0.0, 0), FATHER, yaw=-90, turban=True, beard=OLD_BEARD)
close_set("light")
