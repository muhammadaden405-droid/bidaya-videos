"""Builds s5-viral.py: the assembled Story 5 scene (parts/assemble.py -> s5-sabbath.py) with real-world sets (helpers/realworld.py)."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "helpers"))
from realworld import realify
t = open(os.path.join(H, "s5-sabbath.py")).read()
NIGHT = """
# ================================================================ night (script time 44.35-48.75): the real sky goes dark, the torches light the gate
for _n in bpy.context.scene.world.node_tree.nodes:
    if _n.type == 'BACKGROUND':
        _s = _n.inputs["Strength"]; _v0 = _s.default_value
        for _t, _v in ((44.30, _v0), (44.35, _v0 * 0.05), (48.70, _v0 * 0.05), (48.75, _v0)):
            _s.default_value = _v
            _s.keyframe_insert("default_value", frame=L(q(_t)))
"""
open(os.path.join(H, "s5-viral.py"), "w").write(realify(t, sky="citrus_orchard_road_puresky", sky_strength=1.0) + NIGHT)
print("ok")
