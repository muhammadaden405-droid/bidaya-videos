# Episode 5 pilot: 3D background plates

`ep5_pilot.py` builds the 3D backgrounds for the Episode 5 pilot (al-Bidāya, Shīrī ed., 11/182): the dusty Makkah sky,
the hills, and the bare grey Kaaba corner with the Black Stone and the torn cover. The 2D characters are drawn in Remotion
(`src/ep5/`). It is written for the Blender Kit (`blender_kit` helpers, 1-sample EEVEE render policy) and is rendered with the
kit's runner, from the Blender Kit folder:

    python .claude/skills/blender-shots/scripts/render_blender.py shots/ep5-pilot/ep5_pilot.py --out shots/ep5-pilot/bg2.mp4 --size 1080x1920 --frames 45 --arg shot=2 --arg chars=0

Frames per shot: 1 = 45, 2 = 45, 3 = 18, 4 = 30. The renders are in `public/ep5/bg1.mp4` … `bg4.mp4`.
