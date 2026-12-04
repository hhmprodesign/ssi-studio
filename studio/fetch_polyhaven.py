"""One-off (never merged): download CC0 assets from Poly Haven for realistic Blender shots."""
import json, os, sys, urllib.request
UA = {"User-Agent": "SmartStudyIndia-studio/1.0"}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
        return r.read()
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
idx = {}
for t in ("textures", "hdris", "models"):
    d = json.loads(get(f"https://api.polyhaven.com/assets?t={t}"))
    idx[t] = {k: {"cats": v.get("categories", []), "tags": v.get("tags", [])} for k, v in d.items()}
json.dump(idx, open(os.path.join(OUT, "catalog.json"), "w"))
WANT = {
 "textures": ["gravel", "forest_ground", "aerial_grass_rock", "rocky_terrain", "brown_mud_leaves", "coast_sand_rocks",
              "rock_wall", "stone_wall", "castle_brick", "wood_planks", "bark_willow", "rusty_metal", "painted_metal",
              "forrest_ground", "grass_path", "sparse_grass", "dry_ground", "aerial_rocks", "aerial_beach", "brick_wall"],
 "hdris": ["kloofendal_48d_partly_cloudy_puresky", "kloofendal_43d_clear_puresky", "qwantani_puresky", "partly_cloudy", "puresky"],
 "models": ["pine", "fir", "spruce", "tree", "grass_medium", "grass", "fern", "shrub", "bush", "rock_moss", "boulder"],
}
got = {}
for t, keys in WANT.items():
    names = sorted(idx[t])
    picks = []
    for k in keys:
        m = [n for n in names if k in n and n not in picks]
        picks += m[:2 if t == "models" else 1]
    picks = picks[:14 if t != "hdris" else 3]
    for n in picks:
        try:
            f = json.loads(get(f"https://api.polyhaven.com/files/{n}"))
            d = os.path.join(OUT, t, n); os.makedirs(d, exist_ok=True)
            if t == "hdris":
                u = f["hdri"]["2k"]["hdr"]["url"]; open(os.path.join(d, n + ".hdr"), "wb").write(get(u))
            elif t == "textures":
                for key in ("Diffuse", "nor_gl", "Rough", "Displacement", "arm"):
                    if key in f and "1k" in f[key]:
                        e = f[key]["1k"]; e = e.get("jpg") or e.get("png") or e.get("exr")
                        open(os.path.join(d, key + "." + e["url"].rsplit(".", 1)[1]), "wb").write(get(e["url"]))
            else:
                g = f["gltf"]["1k"]["gltf"]
                open(os.path.join(d, n + ".gltf"), "wb").write(get(g["url"]))
                for rel, inc in g.get("include", {}).items():
                    p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
                    open(p, "wb").write(get(inc["url"]))
            got.setdefault(t, []).append(n); print("ok", t, n, flush=True)
        except Exception as ex:
            print("skip", t, n, ex, flush=True)
json.dump(got, open(os.path.join(OUT, "got.json"), "w"), indent=1)
