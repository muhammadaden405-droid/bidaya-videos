
# ================================================================ timeline: shots (absolute seconds of narration.wav), camera per shot
# (t0, set, cam_from, cam_to, aim_from, aim_to, lens)   positions relative to the set origin
TOP = (-1.5, 4.67, 3.5)                       # the man's head at the top of the ladder
WF = (-0.6, 3.2, 1.58)                        # the warner's face (daytime)
# viral cut: times are script times (the first cut's narration); NT(t) turns a time in the new voice into script time
S_GATE, S_CLIMB, S_RISE, S_FACE = NT(1.29), NT(3.65), NT(4.79), NT(5.85)     # "one side of town" / "A man climbed" / "to look over" / "What he saw"
S_SAVED = NT(63.2)                                                          # "Allah saved those who forbade the evil"
YARD_HEAD = (-1.5, 4.5, 3.62)                                              # his face above the wall top, seen from the closed side
SHOTS = [
    (0.00, "town", (-1.35, 7.4, 3.4), (-1.42, 7.0, 3.47), YARD_HEAD, YARD_HEAD, 36),                            # the hook: his face peering over the wall
    (S_GATE, "town", (2.3, 0.9, 1.5), (2.1, 1.6, 1.5), (1.8, 5.0, 1.4), (1.8, 5.0, 1.4), 32),                  # one side of town didn't open its doors
    (S_CLIMB, "town", (-4.4, 2.7, 1.2), (-4.2, 2.9, 2.0), (-1.5, 4.2, 1.3), (-1.5, 4.5, 2.6), 30),            # a man climbed a ladder
    (S_RISE, "town", (-1.2, 8.7, 2.95), (-1.25, 8.2, 3.1), YARD_HEAD, YARD_HEAD, 32),                          # from the closed side: his face rises over the wall
    (S_FACE, "town", (-1.4, 7.1, 3.45), (-1.45, 6.8, 3.5), YARD_HEAD, YARD_HEAD, 40),                           # what he saw...: push in on his face
    (8.10, "sea", (-6.0, -10.0, 6.0), (-4.0, -8.0, 5.0), (0.0, 10.0, 0.0), (0.0, 10.0, 0.0), 24),              # N2 go back to that town by the sea
    (11.70, "sea", (2.2, -2.6, 1.2), (1.6, -2.0, 1.2), (0.6, 3.0, 0.7), (0.6, 3.0, 0.7), 30),                  # forbade them to fish on the Sabbath
    (14.50, "sea", (1.0, 2.0, 2.3), (1.2, 2.7, 1.9), (2.0, 9.0, 0.0), (2.0, 9.0, 0.0), 28),                    # N3 the day the fish came
    (17.30, "sea", (0.4, 3.4, 0.55), (0.6, 3.6, 0.5), (1.0, 6.5, 0.0), (1.2, 6.5, 0.0), 35),                   # right up to the surface
    (18.95, "sea", (1.0, 2.0, 2.3), (1.1, 2.4, 2.1), (2.0, 9.0, 0.0), (2.0, 9.0, 0.0), 28),                    # every other day: none
    (21.30, "sea", (0.2, -1.4, 1.6), (0.1, -1.0, 1.6), (0.0, 1.8, 1.45), (0.0, 1.8, 1.45), 34),                # N4 some of them came up with a trick
    (23.25, "sea", (-3.6, -1.2, 1.7), (-3.0, -0.8, 1.6), (0.0, 4.0, 0.4), (0.0, 4.0, 0.4), 28),                # Friday: nets and channels
    (28.95, "sea", (2.4, -0.2, 1.3), (2.0, 0.2, 1.3), (0.0, 2.6, 0.8), (0.0, 2.6, 0.8), 32),                   # when the Sabbath ended, they collected them
    (33.45, "town", (0.8, -1.3, 1.7), (0.6, -0.9, 1.7), (0.8, 3.3, 1.3), (0.8, 3.3, 1.3), 28),                 # N5 one group warned them
    (34.95, "town", (-2.3, -0.2, 1.6), (-2.4, 0.1, 1.6), (-3.2, 2.0, 1.5), (-3.2, 2.0, 1.5), 36),              # another group said: why bother
    (39.55, "town", (0.75, 2.6, 1.6), (0.65, 2.75, 1.6), WF, WF, 44),                                          # W1 so we have an excuse before our Lord
    (44.40, "town", (2.9, 1.1, 1.4), (2.7, 1.6, 1.4), (1.8, 4.9, 1.3), (1.8, 4.9, 1.3), 30),                   # N6 at night the warners shut themselves off
    (46.75, "town", (3.2, 2.9, 0.9), (3.0, 3.1, 0.95), (1.6, 4.95, 1.3), (1.6, 4.95, 1.3), 32),              # they locked the doors
    (48.75, "town", (-4.0, 3.3, 1.4), (-3.95, 3.35, 1.45), TOP, TOP, 34),                                     # FREEZE: what did he see?
    (51.00, "town", (-3.6, 3.9, 3.55), (-3.45, 4.0, 3.6), (-1.5, 4.6, 3.15), (-1.5, 4.6, 3.1), 30),         # N7 then he looked down
    (52.55, "town", (-1.5, 5.0, 4.35), (-1.3, 5.4, 4.1), (0.4, 8.2, 0.5), (0.6, 8.0, 0.5), 28),                # they were apes
    (54.95, "town", (2.0, 0.6, 1.4), (2.0, 1.3, 1.4), (1.8, 6.5, 1.1), (1.8, 6.5, 1.0), 30),                   # N8 they opened the doors
    (56.15, "town", (2.2, 9.3, 1.5), (2.0, 9.0, 1.5), (1.7, 5.6, 1.2), (1.7, 5.6, 1.2), 30),                   # the apes knew their relatives
    (59.25, "town", (3.9, 6.1, 1.0), (3.75, 6.2, 1.0), (2.3, 6.1, 0.9), (2.3, 6.1, 0.9), 36),                  # came to them, smelled their clothes, wept
    (62.65, "town", (1.45, 7.3, 1.45), (1.45, 7.1, 1.48), (1.5, 5.6, 1.58), (1.5, 5.6, 1.58), 42),             # W2 didn't we forbid you?
    (64.20, "town", (2.7, 7.6, 1.25), (2.6, 7.45, 1.22), (1.5, 6.3, 0.85), (1.5, 6.3, 0.85), 36),            # N9 they nodded: yes
    (S_SAVED, "town", (2.05, 8.7, 1.3), (1.95, 8.3, 1.35), (1.8, 5.4, 1.5), (1.8, 5.4, 1.5), 32),              # Allah saved those who forbade the evil
    (67.10, "town", (-1.0, 2.0, 4.5), (-2.0, -1.5, 7.5), (0.5, 7.5, 0.5), (0.5, 7.5, 0.5), 26),                # N10 Allah said: be apes, despised
    (69.85, "town", (-1.3, 7.8, 3.36), (-1.35, 7.4, 3.4), YARD_HEAD, YARD_HEAD, 36),                            # (loops to his face over the wall)
]
END_T = 71.77
ORBIT = {8.10: 8, 14.50: -6, 23.25: 6, 33.45: -6, 52.55: 6, 56.15: -6, 67.10: 6}
FX = {0.00: dict(ease="in_out"),
      S_RISE: dict(ease="in_out"),
      S_FACE: dict(zoom=(40, 48), ease="in_out"),
      S_SAVED: dict(ease="in_out"),
      17.30: dict(ease="in_out"),
      39.55: dict(zoom=(42, 48)),
      46.75: dict(zoom=(32, 36)),
      48.75: dict(zoom=(32, 36)),
      51.00: dict(zoom=(30, 36), ease="in_out"),
      52.55: dict(ease="expo"),
      62.65: dict(zoom=(42, 48)),
      67.10: dict(ease="in_out"),
      69.85: dict(ease="in_out")}
EASE = {"in_out": smooth, "expo": lambda u: 1.0 if u >= 1 else 1 - 2 ** (-10 * u), "in": lambda u: u ** 3}
HANDHELD = {1.20: 0.012, 52.55: 0.03, 54.95: 0.02, 56.15: 0.016, 59.25: 0.014}
SMOOTH = {0.00, S_RISE, S_FACE, 8.10, 14.50, 18.95, 48.75, S_SAVED, 67.10, 69.85}
FREEZE = {48.75}
ORIG = {"town": (0, 0, 0), "sea": (X2, 0, 0)}
