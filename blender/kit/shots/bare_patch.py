"""Adds a bareheaded look to the shared Story 1 character (Person): a palette with bare=True gets hair instead of a turban or
head-cloth, in the front, back and side drawings. Applied to an assembled scene's text (line counts stay the same)."""
HAIRC = 'flat(hair or beard or "#2B1A12")'
BARE = 'pal.get("bare")'
REPL = [
    ('(NAPE_HAIR, flat(hair or beard or "#2B1A12")), (TURBAN_BACK, wrap)]',
     f'(NAPE_HAIR, {HAIRC}), ((ell(0, 0.0, 0.135, 0.17) if {BARE} else TURBAN_BACK), ({HAIRC} if {BARE} else wrap))]'),
    ('for b in TURBAN_BANDS]\n                        + [(TURBAN_BACK_EDGE, wd), (TAIL_BACK, wrap), (fold(0.04, 0.0, 0.065, -0.39, 0.003, 0.006, 0.006), wd)], H, 0.006)',
     f'for b in TURBAN_BANDS if not {BARE}]\n                        + ([] if {BARE} else [(TURBAN_BACK_EDGE, wd), (TAIL_BACK, wrap), (fold(0.04, 0.0, 0.065, -0.39, 0.003, 0.006, 0.006), wd)]), H, 0.006)'),
    ('piece(name + "WrapBack", ell(0, 0.01, 0.165, 0.185, -0.6, math.pi + 0.6) + [(-0.18, -0.24), (0.18, -0.24)], 0.004, wrap, H)',
     f'piece(name + "HairBack", ell(0, 0.0, 0.127, 0.16, -0.3, math.pi + 0.3), 0.004, {HAIRC}, H) if {BARE} else '
     'piece(name + "WrapBack", ell(0, 0.01, 0.165, 0.185, -0.6, math.pi + 0.6) + [(-0.18, -0.24), (0.18, -0.24)], 0.004, wrap, H)'),
    ('piece(name + "Brow", ell(0, 0.01, 0.165, 0.185, 0.35, math.pi - 0.35) + ell(0.015, 0.0, 0.12, 0.125, math.pi - 0.35, 0.35), -0.006, wrap, H)',
     f'piece(name + "HairCap", ell(0, 0.005, 0.124, 0.15, 0.1, math.pi - 0.1) + ell(0, 0.055, 0.1, 0.06, math.pi - 0.1, 0.1), -0.006, {HAIRC}, H) if {BARE} else '
     'piece(name + "Brow", ell(0, 0.01, 0.165, 0.185, 0.35, math.pi - 0.35) + ell(0.015, 0.0, 0.12, 0.125, math.pi - 0.35, 0.35), -0.006, wrap, H)'),
    ('            piece(name + "TurbanTail", TAIL_S, 0.006, flat(wd), H)\n',
     f'            None if {BARE} else piece(name + "TurbanTail", TAIL_S, 0.006, flat(wd), H)\n'),
    ('            piece(name + "Turban", TURBAN_S, -0.006, wrap, H)\n            layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, wrap)], H, -0.0068, step=-0.0003)\n',
     f'            piece(name + "HairCapS", ell(-0.01, 0.0, 0.13, 0.14, 0.45, math.pi + 0.5) + [(-0.06, -0.03), (0.0, 0.04), (0.06, 0.06)], -0.0012, {HAIRC}, H) if {BARE} else piece(name + "Turban", TURBAN_S, -0.006, wrap, H)\n'
     f'            None if {BARE} else layered(name + "TurbanWrap", [(b, flat(_hexf(wd, 0.92))) for b in TURBAN_BANDS] + [(TURBAN_BRIM, wrap)], H, -0.0068, step=-0.0003)\n'),
    ('                piece(name + "Shade", BRIM_SHADE, -0.002, skin_d, H)        # shadow under the turban over the eyes: no eyes drawn\n',
     f'                piece(name + "Shade", curve([(-0.11, 0.042), (0.0, 0.052), (0.11, 0.042), (0.108, 0.012), (0.05, 0.02), (0.0, 0.026), (-0.05, 0.02), (-0.108, 0.012)], 6) if {BARE} else BRIM_SHADE, -0.002, skin_d, H)        # shadow under the turban over the eyes: no eyes drawn\n'),
]


def bare(text):
    n = text.count("\n")
    for a, b in REPL:
        assert text.count(a) == 1, a[:60]
        text = text.replace(a, b)
    assert text.count("\n") == n
    return text
