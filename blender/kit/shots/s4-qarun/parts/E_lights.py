acc = amb
for nm_, pos_, hx_, r_, st_ in (("TrGoldL", (X2, 2.4, 0.8), "#FFC860", 3.2, 1.1),
                                ("TrLamp", (X2 - 3.0, 1.0, 2.6), "#FFB060", 2.4, 0.7),
                                ("TrLamp2", (X2 + 3.0, 1.0, 2.6), "#FFB060", 2.4, 0.6),
                                ("GateGold", (0.0, 5.2, 1.5), "#FFD890", 2.5, 0.25)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the town dims a little as the ground opens (dust over the sun), and the next morning is pale and cool
lkey("TownAmb", [(2.7, 1.0), (4.0, 0.82), (5.9, 0.82), (6.1, 1.0), (42.6, 1.0), (44.0, 0.8), (48.1, 0.8), (48.25, 0.88)])
