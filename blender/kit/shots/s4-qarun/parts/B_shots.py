
# ================================================================ timeline: shots (absolute seconds of narration.wav), camera per shot
# (t0, set, cam_from, cam_to, aim_from, aim_to, lens)   positions relative to the set origin
QF = (0.0, 4.4, 1.66)                          # Qārūn's face at his gate
YF = (-2.9, 1.0, 1.55)                         # the young man in the crowd
EF = (-3.9, 0.7, 1.55)                         # the man of knowledge
SHOTS = [
    (O(0.00), "town", (-3.6, -5.2, 0.55), (-3.0, -4.4, 0.7), (0.0, 6.5, 2.2), (0.0, 6.5, 1.6), 26),              # some wished... (no spoiler: he stands in his glory)
    (O(0.95), "town", (-2.8, 2.6, 1.6), (-2.75, 2.4, 1.6), YF, YF, 42),                                            # ...wished they had
    (O(1.70), "town", (0.45, 1.3, 1.55), (0.35, 1.8, 1.6), QF, QF, 40),                                            # his life
    (O(2.55), "town", (2.6, -6.6, 1.35), (1.9, -5.6, 1.45), (0.0, 6.0, 2.6), (0.0, 6.0, 2.6), 26),                 # by morning... (the house, slow ominous push)
    (O(3.55), "town", (-1.0, -1.6, 1.75), (-0.7, -1.2, 1.75), (-0.6, 4.4, 1.5), (0.0, 4.4, 1.5), 34),                # they were thanking Allah they didn't
    (6.15, "town", (0.85, 2.2, 1.55), (0.6, 2.6, 1.62), QF, QF, 42),                                            # N2 his name was Qārūn
    (9.20, "treasury", (0.0, -4.6, 1.7), (0.0, -3.4, 1.5), (0.0, 2.5, 1.0), (0.0, 2.5, 0.9), 28),              # N3 his treasure
    (10.95, "treasury", (-1.2, -1.5, 0.75), (-1.2, -1.15, 0.7), (-1.2, 0.3, 0.3), (-1.2, 0.3, 0.32), 38),       # just its keys...
    (12.35, "treasury", (-3.6, -4.2, 1.3), (-2.4, -4.0, 1.3), (-4.6, -0.1, 1.15), (-3.0, -0.1, 1.15), 30),      # ...a load for strong men
    (O(13.96), "treasury", (-1.2, -1.45, 0.72), (-1.2, -1.2, 0.68), (-1.2, 0.3, 0.3), (-1.2, 0.3, 0.32), 50),   # just the keys.
    (14.65, "town", (-0.8, 0.2, 1.75), (-0.6, 0.5, 1.75), (0.2, 4.4, 1.5), (0.2, 4.4, 1.5), 32),              # N4 his people told him
    (16.90, "town", (-3.3, 3.3, 1.6), (-3.45, 3.0, 1.6), (-4.2, 1.3, 1.5), (-4.2, 1.3, 1.5), 40),               # ...Allah does not love those who exult
    (O(20.15), "town", (0.3, 2.0, 1.66), (0.25, 2.35, 1.66), QF, QF, 45),                                          # Q1 I was only given it...
    (22.55, "town", (4.6, -3.6, 1.5), (3.2, -3.0, 1.5), (-4.0, 3.0, 1.4), (-2.6, 3.0, 1.4), 28),                # N5 he came out in all his glory
    (24.90, "town", (-4.5, 1.9, 0.6), (-3.2, 1.9, 0.65), (-4.8, 3.0, 1.3), (-3.5, 3.0, 1.3), 26),               # the finery, low
    (O(29.66), "town", (-1.6, 5.4, 1.7), (-1.9, 5.2, 1.7), (-3.2, 0.8, 1.45), (-3.4, 0.8, 1.45), 30),        # those who loved this world said:
    (27.40, "town", (-2.8, 2.6, 1.6), (-2.75, 2.35, 1.6), YF, YF, 42),                                          # C1 if only we had what Qārūn has
    (29.95, "town", (-1.0, -1.6, 1.75), (-0.6, -1.4, 1.75), (-1.8, 3.0, 1.5), (-0.6, 3.0, 1.5), 30),            # ...a man of great fortune
    (33.25, "town", (-1.9, -0.4, 1.6), (-2.05, -0.2, 1.6), EF, EF, 38),                                         # N6 the people of knowledge said
    (36.25, "town", (-3.3, -1.9, 1.5), (-3.3, -1.6, 1.5), (-3.4, 0.9, 1.4), (-3.4, 0.9, 1.4), 32),             # ...Allah's reward is better
    (40.20, "town", (3.6, 1.2, 0.95), (3.5, 1.4, 1.0), (2.9, 3.0, 1.62), (2.9, 3.0, 1.62), 34),                 # FREEZE: what do you think happened next?
    (42.45, "town", (2.8, -4.6, 1.0), (2.2, -3.9, 1.1), (0.0, 6.5, 2.2), (0.0, 6.5, 1.0), 26),                  # N7 then Allah made the earth swallow him
    (44.80, "town", (0.6, 1.6, 1.3), (0.5, 1.9, 1.2), (0.0, 4.4, 1.3), (0.0, 4.4, 0.3), 34),                    # ...and his house
    (46.50, "town", (0.2, 7.2, 1.6), (0.2, 6.8, 1.6), (0.0, 1.0, 1.3), (0.0, 1.0, 1.3), 28),                    # no one could help him: the crowd backs away
    (48.25, "town", (2.5, -6.5, 1.4), (2.2, -6.0, 1.45), (0.0, 6.0, 2.0), (0.0, 6.0, 2.0), 26),                 # N8 the next morning
    (51.40, "town", (-1.0, 5.6, 1.6), (-1.0, 5.3, 1.6), (-1.0, 3.3, 1.55), (-1.0, 3.3, 1.55), 42),              # ...if Allah had not been gracious to us
    (54.75, "town", (-4.0, -5.7, 0.5), (-3.6, -5.2, 0.55), (0.0, 6.5, 2.0), (0.0, 6.5, 2.2), 26),               # ...swallowed us too: back where the video starts (loop)
]
END_T = 57.14
ORBIT = {O(0.00): -5, O(2.55): 6, 9.20: -6, 22.55: 6, 42.45: -6, 48.25: 6}
FX = {O(1.70): dict(zoom=(40, 44)),
      6.15: dict(ease="in_out"),
      10.95: dict(zoom=(38, 44)),
      O(20.15): dict(zoom=(42, 48)),
      27.40: dict(zoom=(40, 46)),
      33.25: dict(ease="in_out"),
      40.20: dict(zoom=(34, 38)),
      42.45: dict(roll=(2, -3)),
      48.25: dict(ease="in_out"),
      54.75: dict(ease="in_out")}
EASE = {"in_out": smooth, "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u), "in": lambda u: u ** 3}
HANDHELD = {O(0.00): 0.015, O(3.55): 0.015, 42.45: 0.045, 44.80: 0.04, 46.50: 0.03, 14.65: 0.012}
SMOOTH = {O(0.00), O(2.55), 9.20, 12.35, 22.55, 40.20, 48.25, 54.75}
FREEZE = {40.20}
# viral beats (times in the NEW voice's seconds, through O): snap punch-ins on key words, and impact shakes
PUNCHES = [(O(t_), f_) for t_, f_ in ((1.80, 1.3), (4.90, 1.2), (6.96, 1.28), (17.36, 1.25), (21.87, 1.3), (29.18, 1.22), (34.88, 1.3),
                                      (38.54, 1.32), (49.27, 1.28), (56.85, 1.25))]
SHAKES = [(O(t_), a_) for t_, a_ in ((45.44, 0.06), (47.42, 0.045))]
ORIG = {"town": (0, 0, 0), "treasury": (X2, 0, 0)}
