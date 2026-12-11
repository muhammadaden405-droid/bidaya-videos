"""Builds s5-viral.py: the assembled Story 5 scene (parts/assemble.py -> s5-sabbath.py) with real-world sets (helpers/realworld.py)."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "helpers"))
from realworld import realify
t = open(os.path.join(H, "s5-sabbath.py")).read()
open(os.path.join(H, "s5-viral.py"), "w").write(realify(t, sky="citrus_orchard_road_puresky", sky_strength=1.0))
print("ok")
