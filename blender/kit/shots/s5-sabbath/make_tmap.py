"""Time map from the first cut's narration (v1-original/words.json, segments.json) to the viral cut's (words.json, segments.json).
Anchors: every line's start and end, plus every word both versions of a line share (matched in order). Writes tmap.json:
a list of [old_seconds, new_seconds] pairs, increasing in both. The scene's q()/T() use it, so all shots and acting
written against the first cut's timing land on the same words in the new voice."""
import difflib
import json
import os
import re

H = os.path.dirname(os.path.abspath(__file__))
OW = json.load(open(os.path.join(H, "v1-original", "words.json")))
NW = json.load(open(os.path.join(H, "words.json")))
OS = json.load(open(os.path.join(H, "v1-original", "segments.json")))
NS = {s["id"]: s for s in json.load(open(os.path.join(H, "segments.json")))}


def norm(w):
    return re.sub(r"[^a-z']", "", w.lower().replace("’", "'"))


def words_in(ws, s):
    return [w for w in ws if s["start"] - 0.05 <= w[1] < s["end"] + 0.05]


# hand anchors where the wording changed a lot (old seconds -> new seconds); they replace the word matches of that line
OVERRIDE = {
    # N4: trick 19.1; "nets set on Friday" over the Friday shot; "fish collected on Sunday" over the collecting at natural speed
    # each shot's action plays at its own speed: the rest of the Friday work is skipped at the cut (old 24.67-28.95)
    "N4": [(21.327, 19.131), (23.25, 21.2), (24.67, 22.618), (28.95, 22.62), (31.43, 25.09)],
    # N10: "Allah saved those who forbade the evil" is new (its own warners shot); the old "Allah said: Be apes" lands on
    # "And to those who defied Him... Be apes, despised"
    "N10": [(67.179, 65.42)],
}
pairs = [(0.0, 0.0)]
for so in OS:
    sn = NS[so["id"]]
    if so["id"] in OVERRIDE:
        pairs.extend(OVERRIDE[so["id"]])
        if so["id"] == "N10":
            ow = [w for w in words_in(OW, so) if norm(w[0]) in ("be", "apes", "despised")]
            nw = [w for w in words_in(NW, sn) if norm(w[0]) in ("be", "apes", "despised")]
            pairs.extend((x[1], y[1]) for x, y in zip(ow, nw))
        pairs.append((so["end"], sn["end"]))
        continue
    pairs.append((so["start"], sn["start"]))
    ow, nw = words_in(OW, so), words_in(NW, sn)
    sm = difflib.SequenceMatcher(a=[norm(w[0]) for w in ow], b=[norm(w[0]) for w in nw], autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            a, b = ow[blk.a + k], nw[blk.b + k]
            pairs.append((a[1], b[1]))
    pairs.append((so["end"], sn["end"]))
o_end = max(s["end"] for s in OS) + 0.6
n_end = max(s["end"] for s in NS.values()) + 0.6
pairs.append((o_end, n_end))
pairs.append((o_end + 100, n_end + 100))
# keep strictly increasing in both
pairs.sort()
clean = []
for o, n in pairs:
    if clean and (o <= clean[-1][0] + 1e-3 or n <= clean[-1][1] + 1e-3):
        continue
    clean.append((round(o, 3), round(n, 3)))
json.dump(clean, open(os.path.join(H, "tmap.json"), "w"))
print(len(clean), "anchors; end", o_end, "->", n_end)
