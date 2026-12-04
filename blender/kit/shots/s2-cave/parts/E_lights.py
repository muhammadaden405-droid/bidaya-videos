acc = amb
for nm_, pos_, hx_, r_, st_ in (("Mouth", (0.0, MOUTH_Y - 0.3, 1.3), "#D8E2F0", 2.4, 0.0),
                                ("Crack", (-1.05, MOUTH_Y - 0.3, 1.2), "#DDE6F2", 1.1, 0.0),
                                ("Sun", (0.0, MOUTH_Y + 3.0, 4.0), "#FFE2B0", 5.0, 0.0),
                                ("HLamp", (X3 - 1.6, 1.5, 0.3), "#FFB060", 1.3, 1.6),
                                ("HNight", (X3 + 1.8, 1.9, 2.0), "#7088C8", 1.4, 0.5),
                                ("HDawn", (X3 + 1.8, 1.9, 2.0), "#FFC890", 2.0, 0.0),
                                ("RLamp", (X4 - 1.5, 1.6, 0.3), "#FFB060", 1.3, 1.7),
                                ("Gold", (X4 + 0.7, 1.3, 0.2), "#FFD070", 0.6, 0.0),
                                ("DoorNight", (X4 + 2.2, 1.15, 1.2), "#6A80C0", 1.2, 0.6)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the open mouth floods the cave with grey daylight until the boulder seals it; then only the crack, wider at each prayer;
# at the end the rock rolls away and the sun breaks through
lkey("Mouth", [(0.0, 0.8), (0.3, 0.6), (0.38, 0.0), (55.2, 0.0), (55.7, 0.35), (79.95, 0.35), (80.9, 1.8)])
lkey("Crack", [(0.0, 0.0), (0.38, 0.0), (0.5, 0.9), (36.0, 0.9), (36.6, 1.3), (55.2, 1.3), (55.7, 1.6), (79.95, 1.6), (80.9, 0.0)])
lkey("Sun", [(80.0, 0.0), (81.0, 0.55)])
lkey("CaveAmb", [(0.0, 1.0), (0.38, 0.78), (79.95, 0.78), (80.9, 1.05)])
lkey("OutAmb", [(0.0, 1.0), (80.0, 1.0), (81.0, 1.2)])
lkey("HLamp", [(49.2, 1.6), (50.8, 0.9)])
lkey("HNight", [(49.2, 0.5), (50.8, 0.0)])
lkey("HDawn", [(49.2, 0.0), (50.8, 1.1)])
lkey("HomeAmb", [(49.2, 1.0), (50.8, 1.35)])
lkey("Gold", [(63.4, 0.0), (64.4, 0.5)])
