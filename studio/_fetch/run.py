"""India and its neighbours: real heights (AWS Terrain Tiles) and real colours (NASA Blue Marble Next Generation, public domain), both in web Mercator."""
import io, math, os, time, urllib.request, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "numpy", "pillow"])
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"); os.makedirs(out, exist_ok=True)
def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 ssi-studio"}), timeout=60).read()
        except Exception as e: err = e; time.sleep(2 + 3 * k)
    raise err
def rng(z, lo0, lo1, la0, la1):
    n = 2 ** z; X = lambda lo: int((lo + 180) / 360 * n); Y = lambda la: int((1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n); return range(X(lo0), X(lo1) + 1), range(Y(la1), Y(la0) + 1)
def mosaic(z, url, conv, dtype, ch):
    xs, ys = rng(z, 52, 110, -4, 45); M = np.zeros((len(ys) * 256, len(xs) * 256) + ch, dtype)
    def one(a): x, y = a; i, j = (y - ys[0]) * 256, (x - xs[0]) * 256; M[i:i + 256, j:j + 256] = conv(np.array(Image.open(io.BytesIO(get(url(z, x, y)))).convert("RGB")))
    with ThreadPoolExecutor(12) as p: list(p.map(one, [(x, y) for x in xs for y in ys]))
    print(z, xs, ys, M.shape, M.min(), M.max(), flush=True); return M, xs, ys
D, xs, ys = mosaic(7, lambda z, x, y: f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png", lambda a: (a[..., 0].astype(np.float32) * 256 + a[..., 1] + a[..., 2] / 256 - 32768).round().astype(np.int16), np.int16, ())
np.savez_compressed(out + "/dem.npz", d=D, x0=xs[0], y0=ys[0], z=7)
C, xs, ys = mosaic(8, lambda z, x, y: f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg", lambda a: a, np.uint8, (3,))
Image.fromarray(C).save(out + "/sat.jpg", quality=90); open(out + "/sat.txt", "w").write(f"{xs[0]} {ys[0]} 8 {C.shape}")
for f in os.listdir(out): print(f, os.path.getsize(os.path.join(out, f)) // 1000, "KB")
