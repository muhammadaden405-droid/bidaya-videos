"""Download the shared real-world asset library (all CC0, free) into shots/assets/:
  textures/<id>/  colour, normal (OpenGL), roughness, AO (and displacement when given)  -- Poly Haven + ambientCG
  hdris/<id>.hdr  real skies that light the scene (sky-only "puresky" HDRIs: no modern ground objects)
  models/<id>/    Poly Haven glTF models (rocks, plants, pots, barrels...)
usage: python3 fetch_assets.py [manifest.json] [--only id,id]   (skips files already downloaded; safe to re-run, also on GitHub)
"""
import json, os, sys, urllib.request, zipfile, io

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(H, "..", "assets")
UA = {"User-Agent": "blender-kit-asset-fetch"}
man = json.load(open(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(H, "assets_manifest.json")))
only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)


def ph_files(aid):
    return json.loads(get(f"https://api.polyhaven.com/files/{aid}"))


# Poly Haven map names -> our names
PH_MAPS = {"Diffuse": "color", "nor_gl": "normal", "Rough": "rough", "AO": "ao", "Displacement": "disp"}
done, fail = [], []
for item in man["textures"]:
    aid, src, res = item["id"], item.get("src", "polyhaven"), item.get("res", "2k")
    if only and aid not in only:
        continue
    d = os.path.join(ROOT, "textures", aid)
    if os.path.exists(os.path.join(d, "color.jpg")):
        continue
    try:
        if src == "polyhaven":
            f = ph_files(aid)
            for k, ours in PH_MAPS.items():
                if k in f and res in f[k]:
                    v = f[k][res]
                    v = v.get("jpg") or v.get("png")
                    save(os.path.join(d, ours + "." + v["url"].rsplit(".", 1)[1]), get(v["url"]))
        else:   # ambientCG: one zip per material, maps named <id>_<res>-JPG_Color.jpg etc.
            z = zipfile.ZipFile(io.BytesIO(get(f"https://ambientcg.com/get?file={aid}_{res.upper()}-JPG.zip")))
            for n in z.namelist():
                for key, ours in (("_Color", "color"), ("_NormalGL", "normal"), ("_Roughness", "rough"), ("_AmbientOcclusion", "ao"),
                                  ("_Displacement", "disp")):
                    if key in n and n.lower().endswith(".jpg"):
                        save(os.path.join(d, ours + ".jpg"), z.read(n))
        json.dump({"id": aid, "source": src, "license": "CC0", "res": res, "use": item.get("use", "")},
                  open(os.path.join(d, "info.json"), "w"), indent=1)
        done.append(aid)
    except Exception as e:
        fail.append(f"{aid}: {e}")

for item in man["hdris"]:
    aid, res = item["id"], item.get("res", "4k")
    if only and aid not in only:
        continue
    p = os.path.join(ROOT, "hdris", aid + ".hdr")
    if os.path.exists(p):
        continue
    try:
        save(p, get(ph_files(aid)["hdri"][res]["hdr"]["url"]))
        done.append(aid)
    except Exception as e:
        fail.append(f"{aid}: {e}")

for item in man.get("models", []):
    aid, res = item["id"], item.get("res", "2k")
    if only and aid not in only:
        continue
    d = os.path.join(ROOT, "models", aid)
    if os.path.exists(os.path.join(d, aid + ".gltf")):
        continue
    try:
        g = ph_files(aid)["gltf"][res]["gltf"]
        save(os.path.join(d, aid + ".gltf"), get(g["url"]))
        for rel, v in g.get("include", {}).items():           # the .bin and its textures, at their relative paths
            save(os.path.join(d, rel), get(v["url"]))
        done.append(aid)
    except Exception as e:
        fail.append(f"{aid}: {e}")

print("downloaded", len(done), "| failed", len(fail))
for f in fail:
    print("  FAIL", f)
