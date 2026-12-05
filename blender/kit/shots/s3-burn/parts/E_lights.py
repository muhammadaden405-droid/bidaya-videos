acc = amb
for nm_, pos_, hx_, r_, st_ in (("RLamp", (-1.62, 1.0, 0.95), "#FFB060", 1.2, 1.4),
                                ("RWin", (2.35, 2.2, 1.7), "#6A80C0", 1.2, 0.5),
                                ("RGold", (2.35, 1.6, 0.6), "#FFD070", 0.5, 0.4),
                                ("Fire", (X2, 3.8, 1.8), "#FF7A30", 3.2, 0.0),
                                ("Gather", (G[0], G[1], 1.2), "#FFE6B0", 2.2, 0.0),
                                ("Beam", (X4, 0.0, 2.6), "#FFE8C0", 1.8, 1.5),
                                ("Halo", (X4, -0.5, 1.6), "#FFC870", 2.5, 0.0)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the room dims while his sins are told, flares at "burn me", goes dark when he dies, and is lit again for the loop
lkey("RoomAmb", [(15.4, 1.0), (17.4, 0.55), (18.6, 0.55), (18.75, 1.0), (35.9, 1.0), (36.6, 0.4), (57.0, 0.4), (57.5, 1.0)])
lkey("RLamp", [(15.4, 1.4), (17.4, 0.9), (18.6, 0.9), (18.75, 2.2), (19.6, 1.4), (35.9, 1.4), (36.5, 0.0), (57.0, 0.0), (57.5, 1.4)])
lkey("Fire", [(36.85, 0.0), (37.7, 2.6)])
lkey("YardAmb", [(36.85, 1.0), (37.7, 1.15)])
lkey("CoastAmb", [(38.6, 1.0), (41.9, 1.0), (44.6, 0.8)])
lkey("Gather", [(42.3, 0.0), (44.6, 2.2), (45.3, 1.2)])
lkey("Halo", [(51.8, 0.0), (53.2, 1.6)])
lkey("LightAmb", [(51.8, 1.0), (53.2, 1.6)])
