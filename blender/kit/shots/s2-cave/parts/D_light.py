
X_, Y_ = _xyz.outputs["X"], _xyz.outputs["Y"]
g1, g2, g3 = _m("GREATER_THAN", X_, 150.0), _m("GREATER_THAN", X_, 450.0), _m("GREATER_THAN", X_, 750.0)
in_cave_set, in_field = _m("SUBTRACT", 1.0, g1), _m("SUBTRACT", g1, g2)
in_home, in_room3 = _m("SUBTRACT", g2, g3), g3
outside = _m("MULTIPLY", _m("GREATER_THAN", Y_, MOUTH_Y + 0.35), in_cave_set)
inside = _m("MULTIPLY", _m("SUBTRACT", 1.0, outside), in_cave_set)
CAVE_AMB, OUT_AMB, HOME_AMB = _val("CaveAmb", 1.0), _val("OutAmb", 1.0), _val("HomeAmb", 1.0)
amb = _v("ADD", _v("ADD", _v("SCALE", _col("#6A6E7A"), None, _m("MULTIPLY", inside, CAVE_AMB.outputs[0])),
                   _v("SCALE", _col("#A4AEBC"), None, _m("MULTIPLY", outside, OUT_AMB.outputs[0]))),
         _v("ADD", _v("ADD", _v("SCALE", _col("#FFF2DC"), None, in_field), _v("SCALE", _col("#3E4266"), None, _m("MULTIPLY", in_home, HOME_AMB.outputs[0]))),
            _v("SCALE", _col("#5A4636"), None, in_room3)))
LIGHT_V = {"CaveAmb": CAVE_AMB, "OutAmb": OUT_AMB, "HomeAmb": HOME_AMB}
