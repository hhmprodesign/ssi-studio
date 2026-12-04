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
PICK = {
 "textures": ["bicolour_gravel", "forest_ground_04", "aerial_grass_rock", "rocky_terrain", "castle_brick_01", "oak_wood_planks",
              "bark_willow", "painted_metal_shutter"],
 "hdris": ["kloofendal_48d_partly_cloudy_puresky"],
 "models": ["fir_sapling_medium", "grass_medium_01", "fern_02", "shrub_01", "rock_moss_set_01"],
}
got = {}
for t, picks in PICK.items():
    for n in picks:
        try:
            f = json.loads(get(f"https://api.polyhaven.com/files/{n}"))
            d = os.path.join(OUT, t, n); os.makedirs(d, exist_ok=True)
            if t == "hdris":
                u = f["hdri"]["2k"]["hdr"]["url"]; open(os.path.join(d, n + ".hdr"), "wb").write(get(u))
            elif t == "textures":
                for key in ("Diffuse", "nor_gl", "Rough"):
                    if key in f and "1k" in f[key]:
                        e = f[key]["1k"]; e = e.get("jpg") or e.get("png")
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
