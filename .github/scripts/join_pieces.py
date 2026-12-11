"""Joins the newest render of every piece of a Blender shot into one video.

For each piece i of CHUNKS it takes the newest branch render/<SHOT>-n<CHUNKS>-<run>-c<i>. Pieces never re-rendered since
the switch to piece naming come from OLD_FULL_RUN (branches render/<SHOT>-<run>-c<i>), but only when OLD_FULL_CHUNKS equals
CHUNKS. Each piece's frame count and the total are checked; writes out/full.mp4 and out/pieces.txt (which run each piece is from).
Usage: python3 join_pieces.py <repo-url>   (env SHOT, TOTAL, CHUNKS, OLD_FULL_RUN, OLD_FULL_CHUNKS)
"""
import os, re, subprocess, sys

url = sys.argv[1]
shot, total, chunks = os.environ["SHOT"], int(os.environ["TOTAL"]), int(os.environ["CHUNKS"])
old_run = os.environ.get("OLD_FULL_RUN", "")
old_ok = old_run and os.environ.get("OLD_FULL_CHUNKS", "") == str(chunks)

def run(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=k.pop("text", True), **k).stdout

heads = [l.split("\t")[1][len("refs/heads/"):] for l in run("git", "ls-remote", url, f"refs/heads/render/{shot}-*").splitlines()]
best = {}
for br in heads:
    m = re.fullmatch(rf"render/{re.escape(shot)}-n(\d+)-(\d+)-c(\d+)", br)
    if m and int(m[1]) == chunks:
        run_id, i = int(m[2]), int(m[3])
    else:
        m = re.fullmatch(rf"render/{re.escape(shot)}-(\d+)-c(\d+)", br)
        if not (m and old_ok and m[1] == old_run):
            continue
        run_id, i = int(m[1]), int(m[2])
    if i < chunks and run_id > best.get(i, (0, ""))[0]:
        best[i] = (run_id, br)

missing = [i for i in range(chunks) if i not in best]
if missing:
    sys.exit(f"No render yet for pieces {missing}. Render them first, e.g. commit message [render {','.join(map(str, missing))}]")

os.makedirs("out/pieces", exist_ok=True)
run("git", "init", "-q", "join-repo")
run("git", "-C", "join-repo", "fetch", "-q", "--depth", "1", url, *[f"+refs/heads/{b}:refs/p/{i}" for i, (_, b) in best.items()])
lst, log, n_all = [], [], 0
for i in range(chunks):
    a, b = total * i // chunks + 1, total * (i + 1) // chunks
    f = f"out/pieces/{i:03d}.mp4"
    with open(f, "wb") as fh:
        fh.write(subprocess.run(["git", "-C", "join-repo", "show", f"refs/p/{i}:chunk.mp4"], check=True, capture_output=True).stdout)
    n = int(run("ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f))
    if n != b - a + 1:
        sys.exit(f"Piece {i} ({best[i][1]}) has {n} frames, expected {b - a + 1} (frames {a}-{b})")
    n_all += n
    lst.append(f"file 'pieces/{i:03d}.mp4'")
    log.append(f"piece {i}: frames {a}-{b} from run {best[i][0]} ({best[i][1]})")
open("out/list.txt", "w").write("\n".join(lst) + "\n")
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "out/list.txt", "-c", "copy", "-movflags", "+faststart", "out/full.mp4")
n = int(run("ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", "out/full.mp4"))
if n != total:
    sys.exit(f"Joined video has {n} frames, expected {total}")
open("out/pieces.txt", "w").write("\n".join(log) + "\n")
print("\n".join(log)); print(f"joined {n} frames -> out/full.mp4")
