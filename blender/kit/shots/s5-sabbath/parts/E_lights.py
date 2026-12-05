acc = amb
for nm_, pos_, hx_, r_, st_ in (("TorchL", (0.6, 4.6, 2.2), "#FFA050", 2.4, 0.0),
                                ("TorchR", (3.0, 4.6, 2.2), "#FFA050", 2.4, 0.0),
                                ("DuskSun", (X2 + 6.0, 30.0, 4.0), "#FF9A50", 30.0, 0.0)):
    acc = _v("ADD", acc, light(nm_, pos_, hx_, r_, st_))
LF.links.new(acc, _go.inputs[0])


def lkey(name, keys, interp=None):
    nd = LIGHT_V[name]
    for t_, v_ in keys:
        nd.outputs[0].default_value = v_
        nd.outputs[0].keyframe_insert("default_value", frame=L(q(t_)))


# the town: dawn (cool, low) for the hook and the apes, full day for the warning, night with torches for the locked doors
lkey("TownAmb", [(0.0, 0.78), (33.35, 0.78), (33.4, 1.0), (44.3, 1.0), (44.35, 0.3), (48.7, 0.3), (48.75, 0.78)])
lkey("TorchL", [(44.3, 0.0), (44.35, 1.3), (48.7, 1.3), (48.75, 0.0)])
lkey("TorchR", [(44.3, 0.0), (44.35, 1.2), (48.7, 1.2), (48.75, 0.0)])
# the shore: Friday at dusk (warm and low), then day again
lkey("SeaAmb", [(23.2, 1.0), (23.25, 0.62), (26.0, 0.62), (26.05, 1.0)])
lkey("DuskSun", [(23.2, 0.0), (23.25, 0.35), (26.0, 0.35), (26.05, 0.0)])
