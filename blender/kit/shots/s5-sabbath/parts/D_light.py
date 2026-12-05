X_ = _xyz.outputs["X"]
g1 = _m("GREATER_THAN", X_, 150.0)
in_town, in_sea = _m("SUBTRACT", 1.0, g1), g1
TOWN_AMB, SEA_AMB = _val("TownAmb", 1.0), _val("SeaAmb", 1.0)
amb = _v("ADD", _v("SCALE", _col("#F4ECE6"), None, _m("MULTIPLY", in_town, TOWN_AMB.outputs[0])),
         _v("SCALE", _col("#FFF6EA"), None, _m("MULTIPLY", in_sea, SEA_AMB.outputs[0])))
LIGHT_V = {"TownAmb": TOWN_AMB, "SeaAmb": SEA_AMB}
