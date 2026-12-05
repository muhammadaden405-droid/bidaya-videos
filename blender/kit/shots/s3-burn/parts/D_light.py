X_ = _xyz.outputs["X"]
g1, g2, g3 = _m("GREATER_THAN", X_, 150.0), _m("GREATER_THAN", X_, 450.0), _m("GREATER_THAN", X_, 750.0)
in_room, in_yard = _m("SUBTRACT", 1.0, g1), _m("SUBTRACT", g1, g2)
in_coast, in_light = _m("SUBTRACT", g2, g3), g3
ROOM_AMB, YARD_AMB, COAST_AMB, LIGHT_AMB = _val("RoomAmb", 1.0), _val("YardAmb", 1.0), _val("CoastAmb", 1.0), _val("LightAmb", 1.0)
amb = _v("ADD", _v("ADD", _v("SCALE", _col("#4E3E34"), None, _m("MULTIPLY", in_room, ROOM_AMB.outputs[0])),
                   _v("SCALE", _col("#262C46"), None, _m("MULTIPLY", in_yard, YARD_AMB.outputs[0]))),
         _v("ADD", _v("SCALE", _col("#A6AEBA"), None, _m("MULTIPLY", in_coast, COAST_AMB.outputs[0])),
            _v("SCALE", _col("#4A423C"), None, _m("MULTIPLY", in_light, LIGHT_AMB.outputs[0]))))
LIGHT_V = {"RoomAmb": ROOM_AMB, "YardAmb": YARD_AMB, "CoastAmb": COAST_AMB, "LightAmb": LIGHT_AMB}
