"""One-off (photo-fetch branch only): dump Poly Haven asset lists and download candidate CC0 assets for the
Magnetic Hill episode into studio/ph-cache (same layout as realkit's .cache/polyhaven) so chat can test renders."""
import json, os, sys, urllib.request
sys.path.insert(0, "studio")
UA = {"User-Agent": "SmartStudyIndia-studio/1.0"}
OUT = "studio/ph-cache"; os.makedirs(OUT, exist_ok=True)
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180) as r:
        return r.read()
lists = {}
for t in ("hdris", "textures", "models"):
    a = json.loads(get(f"https://api.polyhaven.com/assets?t={t}"))
    lists[t] = {k: {"cat": v.get("categories"), "tags": v.get("tags")} for k, v in a.items()}
json.dump(lists, open(f"{OUT}/assets.json", "w"))
want = {"hdris": ["kloofendal_48d_partly_cloudy_puresky", "qwantani_puresky", "syferfontein_0d_clear_puresky",
                  "kloofendal_43d_clear_puresky", "industrial_sunset_puresky"],
        "textures": ["aerial_rocks_02", "aerial_rocks_04", "rocky_terrain_02", "rocky_terrain", "coast_sand_rocks_02",
                     "aerial_asphalt_01", "asphalt_02", "rock_face", "dry_riverbed_rock", "brown_mud_rocks_01",
                     "gravel_floor_02", "aerial_beach_01", "rocks_ground_05", "dirt_floor", "sandy_gravel_02"],
        "models": ["rock_moss_set_01", "boulder_01", "rock_09", "namaqualand_boulder_02", "rock_07",
                   "dry_branches_medium_01", "road_barrier_01"]}
os.environ["STUDIO_PH"] = OUT
import types
# reuse realkit.ensure without bpy
src = open("studio/realkit.py").read().replace("import bpy", "")
rk = types.ModuleType("rk"); rk.__file__ = "studio/realkit.py"; exec(compile(src, "realkit", "exec"), rk.__dict__)
got = []
for kind, names in want.items():
    for n in names:
        if n not in lists[kind]:
            print("missing", kind, n); continue
        try:
            rk.ensure(kind, n); got.append(n)
        except Exception as e:
            print("fail", n, e)
print("got", got)
