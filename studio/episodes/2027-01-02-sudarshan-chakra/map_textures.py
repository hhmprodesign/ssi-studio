"""Makes the colours and the height file for blender_map.py. usage: map_textures.py NEAR_sat_zoom8.jpg WIDE_sat_zoom7.jpg WIDE_dem.npz"""
import os, sys, math, json
import numpy as np, cv2, shapefile
from PIL import Image, ImageDraw; Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..")); import paths
from shapely.geometry import shape
D = os.path.join(HERE, "assets", "map"); W8 = 256 * 256; X0, Y0 = 164 * 256, 92 * 256
def px(lo, la): return (lo + 180) / 360 * W8 - X0, (180 - math.degrees(math.log(math.tan(math.pi / 4 + math.radians(la) / 2)))) / 360 * W8 - Y0
S = Image.open(sys.argv[1]).convert("RGB"); z = np.load(sys.argv[3]); d = z["d"].astype(np.float32); h, w = d.shape; d = d.reshape(h // 2, 2, w // 2, 2).mean((1, 3)); dem = d
np.savez_compressed(D + "/dem.npz", d=(np.maximum(d, 0) / 8).round().astype(np.int16), x0=z["x0"], y0=z["y0"])                                  # steps of 8 m
# India, full detail
(a, b), (c, d) = px(67.4, 37.8), px(98.2, 6.0); B = [int(a) // 2 * 2, int(b) // 2 * 2, int(c) // 2 * 2, int(d) // 2 * 2]; json.dump([(B[0] + X0) / 2, (B[1] + Y0) / 2, (B[2] + X0) / 2, (B[3] + Y0) / 2], open(D + "/crop.json", "w"))
s = np.asarray(S.crop(B)).astype(np.float32) / 255; l = s.mean(2, keepdims=True); s = np.clip(l + (s - l) * 1.28, 0, 1) ** .74 * np.array([1.10, 1.04, .94], np.float32); Image.fromarray((np.clip(s, 0, 1) * 255).astype(np.uint8)).save(D + "/ind.jpg", quality=90); del s, l
# border line for the 3D edge
M = Image.new("L", (B[2] - B[0], B[3] - B[1]), 0); dr = ImageDraw.Draw(M); r = shapefile.Reader(paths.NE + "ne_10m_admin_0_countries_ind"); i = [f[0] for f in r.fields[1:]].index("NAME"); g = next(shape(q.shape.__geo_interface__) for q in r.iterShapeRecords() if q.record[i] == "India")
for p in g.geoms:
    f = lambda R: [(u - B[0], v - B[1]) for u, v in (px(*q) for q in R.coords)]; dr.polygon(f(p.exterior), fill=255); [dr.polygon(f(h), fill=0) for h in p.interiors]
M.save(D + "/mask.png"); json.dump([[[round(u, 4), round(v, 4)] for u, v in p.exterior.coords] for p in g.geoms if p.area > .0008], open(D + "/india.json", "w"), separators=(",", ":"))
# neighbours and sea, half detail
S = Image.open(sys.argv[2]).convert("RGB"); s = np.asarray(S).astype(np.float32) / 255; h, w = s.shape[:2]; raw = cv2.resize(dem, (w, h)); l = s.mean(2, keepdims=True); o = (l * .55 + s * .45) ** .88 * np.array([.56, .63, .78], np.float32)
dp = np.clip(-raw / 4500, 0, 1)[..., None] ** .6; sea = np.array([.10, .42, .55], np.float32) * (1 - dp) + np.array([.022, .115, .27], np.float32) * dp; k = cv2.GaussianBlur(((raw <= 0) & (l[..., 0] < .17)).astype(np.float32), (0, 0), .8)[..., None]; o = o * (1 - k) + sea * k
Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8)).save(D + "/oth.jpg", quality=90)
