
# ================================================================ Story 2 cast: three men, each with his own colour
MAN1 = dict(robe="#4F6B3A", robe_d="#3C5229", wrap="#E8DFC9", wrap_d="#CFC3A8", skin="#8A5A3C", skin_d="#5E3A28", sandal="#4A3326", belt="#2E2A1E")
MAN2 = dict(robe="#B8742E", robe_d="#8E5821", wrap="#F0E6D2", wrap_d="#D8CBB2", skin="#9A6A48", skin_d="#6A4630", sandal="#3A2A20", belt="#5A3416")
MAN3 = dict(robe="#1F6E6A", robe_d="#165552", wrap="#E6E0D2", wrap_d="#CCC4B2", skin="#86583A", skin_d="#5A3A26", sandal="#2E2420", belt="#123E3B")

# ================================================================ SET 1: the cave (origin 0, 0, 0). The mouth faces +Y; outside is the rainy hillside.
MOUTH_Y = 4.0
ROCK_C = ["#3A3430", "#423A34", "#36302C", "#2E2926"]


def cave_r(th, y, seed):
    """jagged radius of the cave's cross-section at angle th (0..pi) and depth y"""
    return (2.6 + 0.22 * math.sin(th * 5 + seed) + 0.15 * math.sin(th * 11 + y * 1.7 + seed * 2) + 0.12 * math.sin(y * 0.9 + seed)
            + 0.25 * math.sin(th) * math.sin(y * 0.45 + 1.0))


NT, rings = 22, []
ys = [-7.0 + 0.5 * i for i in range(int((MOUTH_Y + 7.0) / 0.5) + 1)]
verts, faces = [], []
for j, y in enumerate(ys):
    for i in range(NT + 1):
        th = math.pi * i / NT
        r = cave_r(th, y, 1.3)
        verts.append((r * math.cos(th) * 1.05, y, max(0.0, r * math.sin(th) * 1.15 - 0.15)))
for j in range(len(ys) - 1):
    for i in range(NT):
        a_ = j * (NT + 1) + i
        faces.append((a_, a_ + 1, a_ + NT + 2, a_ + NT + 1))
sb.mesh_obj("CaveRock", verts, faces, tex_mat("#3E3632", var=0.16, scale=1.6, grime=0.35, ripple=0.06, ripple_scale=0.8))
sb.mesh_obj("CaveBack", [(v[0], ys[0], v[2]) for v in verts[:NT + 1]] + [(0, ys[0], 0.4)], [tuple(range(NT + 1))], flat("#1C1816"))
ground_poly("CaveFloor", [(-3.4, -7.2), (3.4, -7.2), (3.4, MOUTH_Y + 0.6), (-3.4, MOUTH_Y + 0.6)], 0.0,
            tex_mat("#5A4E44", var=0.1, scale=0.9, grime=0.0, img="gravelly_sand", tile=1.6))
for i in range(30):                                   # loose stones on the floor
    x, y, r = random.uniform(-2.2, 2.2), random.uniform(-6, 3.5), random.uniform(0.04, 0.16)
    if abs(x) < 1.4 and -2.0 < y < 0.5:
        continue
    ground_poly(f"Stone{i}", ell(x, y, r, r * 0.7, n=9), 0.005, flat(random.choice(("#4A4038", "#3A322C", "#544840"))))
# the mouth: a wall of rock with an arch opening, seen from inside
ARCH_W, ARCH_H = 1.15, 2.35
outer = [(v[0] * 1.02, v[2] * 1.02) for v in verts[(len(ys) - 1) * (NT + 1):]]
inner = [(ARCH_W * math.cos(math.pi * i / NT) * (1 + 0.06 * math.sin(i * 1.7)), ARCH_H * math.sin(math.pi * i / NT) * (1 + 0.05 * math.sin(i * 2.3)))
         for i in range(NT + 1)]
mv = [(x, MOUTH_Y, z) for x, z in outer] + [(x, MOUTH_Y + 0.02, z) for x, z in inner]
mf = [(i, i + 1, NT + 2 + i, NT + 1 + i) for i in range(NT)]
sb.mesh_obj("MouthWall", mv, mf, tex_mat("#3A332E", var=0.16, scale=1.6, grime=0.35, ripple=0.06, ripple_scale=0.8))
# the boulder: a lumpy rock that seals the arch (rolled in from the right at the start, rolled away at the end)
bm_v, bm_f = [], []
NU, NV = 16, 10
for j in range(NV + 1):
    ph_ = math.pi * j / NV
    for i in range(NU):
        th = 2 * math.pi * i / NU
        r = 1.0 + 0.09 * math.sin(th * 3 + j) + 0.07 * math.sin(ph_ * 4 + i * 0.7) + 0.05 * math.sin(th * 7 + ph_ * 5)
        bm_v.append((r * math.sin(ph_) * math.cos(th), r * math.sin(ph_) * math.sin(th) * 0.75, r * math.cos(ph_)))
for j in range(NV):
    for i in range(NU):
        a_, b_ = j * NU + i, j * NU + (i + 1) % NU
        bm_f.append((a_, b_, b_ + NU, a_ + NU))
BOULDER = kit.empty((0.0, MOUTH_Y + 0.55, 1.3), "Boulder")
bo = sb.mesh_obj("BoulderRock", bm_v, bm_f, tex_mat("#4A4440", var=0.18, scale=1.3, grime=0.4, ripple=0.05, ripple_scale=0.9))
bo.scale = (1.55, 1.2, 1.45)
bo.parent = BOULDER
# the crack of light around the boulder (grows as the rock moves)
CRACK_M, CRACK_E = soft_glow("#DDE8F6", 1.6, "Crack", power=1.4, alpha=0.9)
CRACK = card("CrackGlow", 0.16, 2.6, (-1.05, MOUTH_Y - 0.05, 1.15), CRACK_M)
SHAFT_M, SHAFT_E = soft_glow("#D8E4F2", 1.0, "CaveShaft", power=1.3, alpha=0.22)
SHAFT = card("CaveShaft", 1.4, 4.2, (-0.6, MOUTH_Y - 1.6, 1.2), SHAFT_M)
SHAFT.rotation_euler = (math.radians(68), 0, math.radians(8))
# dust after the slam
DUST_M, DUST_E = soft_glow("#8A7A6A", 0.6, "Dust", power=1.6, alpha=0.5)
DUST = []
for i in range(9):
    d_ = card(f"Dust{i}", 1.0, 1.0, (random.uniform(-1.3, 1.3), MOUTH_Y - random.uniform(0.3, 1.6), random.uniform(0.2, 1.6)), DUST_M)
    DUST.append(d_)
# outside: rainy hillside under a grey sky
ground_poly("Hill", [(-60, MOUTH_Y + 0.3), (60, MOUTH_Y + 0.3), (60, 90), (-60, 90)], -0.02,
            tex_mat("#5E5A4C", var=0.1, scale=0.3, grime=0.0, img="sandy_gravel", tile=3.0))
for k, (dist, col, amp, h0) in enumerate(((22, "#5A6068", 2.0, 0.6), (38, "#6E7680", 3.5, 1.5), (60, "#8A929C", 5.0, 3.0))):
    xs = [-90 + i * 4 for i in range(46)]
    ph = random.uniform(0, 6)
    top = [h0 + amp * (0.5 + 0.5 * math.sin(x * 0.06 + ph)) * (0.6 + 0.4 * math.sin(x * 0.13 + ph * 2)) for x in xs]
    n = len(xs)
    sb.mesh_obj(f"Ridge{k}", [(x, dist, -0.5) for x in xs] + [(x, dist, t) for x, t in zip(xs, top)],
                [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], flat(col))
SKY_RAIN = card("RainSky", 240, 120, (0, 80, -8), vgrad_mat("RainSky", "#A9B4C2", "#5C6674", 0.6), base=True)
# seen from outside, the camera looks back at the mountain: a dark mountain mass and a grey sky behind it
xs_ = [-40 + i * 2 for i in range(41)]
top_ = [4.5 + 6.5 * math.exp(-((x - 1.5) / 11.0) ** 2) + 0.5 * math.sin(x * 0.7) + 0.3 * math.sin(x * 1.9) for x in xs_]
n_ = len(xs_)
sb.mesh_obj("Mountain", [(x, -6.0, -0.5) for x in xs_] + [(x, -6.0, t) for x, t in zip(xs_, top_)],
            [(i, i + 1, n_ + i + 1, n_ + i) for i in range(n_ - 1)], tex_mat("#4A4440", var=0.12, scale=0.5, grime=0.3, ripple=0.04, ripple_scale=0.5))
card("HillSky", 300, 140, (0, -70, -10), vgrad_mat("HillSky", "#AEB8C6", "#5E6876", 0.6), base=True, yaw=180)
SUNBREAK = card("SunBreak", 50, 50, (6, 78, 14), soft_glow("#FFF0D0", 1.8, "SunBreak", power=1.3, alpha=0.9)[0])
# the outside face of the hill around the cave mouth (seen from outside): a rocky slope, highest over the arch
HILL_M = tex_mat("#5A544C", var=0.16, scale=1.2, grime=0.35, ripple=0.05, ripple_scale=0.8)
def _jag(x0, x1, z0, z1, n, seed):
    return [(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n + 0.35 * math.sin(i * 2.1 + seed) + 0.2 * math.sin(i * 4.7 + seed)) for i in range(n + 1)]
left = [(-14, 0.0), (-1.05, 0.0), (-1.05, ARCH_H)] + list(reversed(_jag(-14, -1.05, 0.8, 5.6, 12, 1.0)))
right = [(1.05, 0.0), (14, 0.0)] + list(reversed(_jag(1.05, 14, 5.8, 1.0, 12, 2.0)))[:-1] + [(1.05, 5.8), (1.05, ARCH_H)]
top = [(-1.05, ARCH_H)] + [(ARCH_W * math.cos(math.pi * i / NT), ARCH_H * math.sin(math.pi * i / NT)) for i in range(NT + 1)][::-1][1:-1] + \
      [(1.05, ARCH_H), (1.05, 5.8)] + [(-1.05 + 2.1 * (1 - i / 4), 5.7 + 0.25 * math.sin(i * 2.0)) for i in range(5)]
for nm_, pts in (("HillL", left), ("HillR", right)):
    wall_poly(nm_, pts, 0, HILL_M, loc=(0, MOUTH_Y + 0.6, 0))
wall_poly("HillTop", [(-1.05, ARCH_H), (1.05, ARCH_H), (1.05, 5.8), (-1.05, 5.7)], 0, HILL_M, loc=(0, MOUTH_Y + 0.6, 0))
for i in range(14):                                    # scrub and rocks on the hillside
    x, y = random.choice((-1, 1)) * random.uniform(1.8, 10), random.uniform(MOUTH_Y + 1.5, 16)
    r = random.uniform(0.2, 0.7)
    wall_poly(f"Shrub{i}", ell(0, 0, r, r * 0.65, 0, math.pi, n=10), 0, flat(random.choice(("#3E4A34", "#4A5238", "#58544A"))), loc=(x, y, 0))
# rain: two layers of streaks that fall and loop (one parent each, keyed as a saw so it never stops)
RAIN_M, _ = soft_glow("#C8D4E2", 0.9, "Rain", power=1.2, alpha=0.45)
RAIN = []
for layer in range(2):
    par = kit.empty((0, 0, 0), f"RainLayer{layer}")
    for i in range(70):
        x, y, z = random.uniform(-6, 6), random.uniform(MOUTH_Y + 0.8, MOUTH_Y + 14), random.uniform(0, 6)
        st_ = card(f"Rain{layer}_{i}", 0.012, random.uniform(0.25, 0.45), (x, y, z), RAIN_M)
        st_.rotation_euler = (0, math.radians(8), 0)
        st_.parent = par
    RAIN.append(par)

# ================================================================ the three men in the cave
M1 = Person("Man1", (0.05, -0.2, 0), MAN1, yaw=90, turban=True, beard="#8C8680")
M2 = Person("Man2", (-0.72, -0.9, 0), MAN2, yaw=70, turban=True, beard="#3A2414")
M3 = Person("Man3", (0.74, -1.0, 0), MAN3, yaw=110, turban=True, beard="#1E1410", short_beard=True)
CAVE_MEN = (M1, M2, M3)
close_set("cave")
