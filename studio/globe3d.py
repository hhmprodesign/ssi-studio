"""3D globe with countries that rise out of the surface (22 Dec 2026, first used in the G20 episode).

  import globe3d as G
  g = G.Globe(cache_dir)                       # builds cube maps once (~1 min), then cached
  img = g.render(view, {"India": (0.05, (255,170,40), 1.0)}, W, H)      # height, colour, colour mix
  x, y, vis = g.project(view, lon, lat, h)     # same camera, for labels / arcs
view = dict(lon, lat, dist, tilt, yaw, c, cx, cy, f) — see `cam()`. Borders: Natural Earth, India's official view."""
import ctypes, fcntl, math, os, subprocess, hashlib
import cv2
import numpy as np
from PIL import Image, ImageDraw
import mapkit as mk, paths

HERE = os.path.dirname(os.path.abspath(__file__))
N, TN, GN = 3400, 1700, 220


def _lib(cache):
    src = os.path.join(HERE, "globe3d.c")
    tag = hashlib.sha1(open(src, "rb").read()).hexdigest()[:10]
    so = os.path.join(cache, f"globe3d_{tag}.so")
    if not os.path.exists(so):
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", so, src, "-lm"], check=True)
    return ctypes.CDLL(so)


def unit(lon, lat):
    a, b = math.radians(lon), math.radians(lat)
    return np.array([math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)])


def _face_dirs(n):
    g = (np.arange(n, dtype=np.float32) + .5) / n * 2 - 1
    u, v = np.meshgrid(g, g); o = np.ones_like(u)
    for d in ((o, u, v), (-o, u, v), (u, o, v), (u, -o, v), (u, v, o), (u, v, -o)):
        r = np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
        yield np.degrees(np.arctan2(d[1], d[0])), np.degrees(np.arcsin(d[2] / r))


class Globe:
    def __init__(self, cache):
        os.makedirs(cache, exist_ok=True)
        lock = open(os.path.join(cache, "globe.lock"), "w")
        fcntl.flock(lock, fcntl.LOCK_EX)             # several render workers may start at once — only one builds the cache
        self.lib = _lib(cache)
        self.names = sorted({n for n, _, _ in mk.COUNTRIES})
        assert len(self.names) < 255, len(self.names)
        self.idx = {n: i + 1 for i, n in enumerate(self.names)}
        f = os.path.join(cache, "globe_cube.npz")
        if not os.path.exists(f):
            self._build(f + ".tmp.npz"); os.replace(f + ".tmp.npz", f)
        lock.close()
        z = np.load(f); self.ids, self.tex = z["ids"], z["tex"]
        self.near = {}

    def _build(self, f):
        w, h = 14400, 7200
        im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
        for nm, _, g in sorted(mk.COUNTRIES, key=lambda c: -c[2].area):
            for p in mk.polys(g):
                d.polygon([((x + 180) / 360 * w, (90 - y) / 180 * h) for x, y in p.exterior.coords], fill=self.idx[nm])
        eq = np.asarray(im)
        for nm, g in mk.LAKES:
            pass
        bm = np.asarray(Image.open(paths.nasa_image("bmng.jpg")).convert("RGB").resize((5400, 2700), Image.LANCZOS)).astype(np.float32)
        land = cv2.resize((eq > 0).astype(np.uint8) * 255, (5400, 2700), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        lum = bm @ np.array([.3, .55, .15], np.float32)
        lum = np.clip(lum / 190, 0, 1) ** .62
        dry = lum[..., None] * np.array([92, 116, 150], np.float32) + np.array([26, 38, 62], np.float32)     # muted slate land
        dist = cv2.GaussianBlur(land[..., 0], (0, 0), 14)[..., None]
        sea = np.array([7, 24, 62], np.float32) + dist * np.array([14, 78, 120], np.float32) + bm * .12
        t = land * dry + (1 - land) * sea
        e = np.zeros(eq.shape, np.uint8); e[:, 1:] |= eq[:, 1:] != eq[:, :-1]; e[1:] |= eq[1:] != eq[:-1]
        e = cv2.resize(e * 255, (5400, 2700), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        t = np.clip(t + e * np.array([80, 115, 150], np.float32), 0, 255).astype(np.uint8)
        ids, tex = [], []
        for lon, lat in _face_dirs(N):
            ix = np.clip(((lon + 180) / 360 * w).astype(int), 0, w - 1); iy = np.clip(((90 - lat) / 180 * h).astype(int), 0, h - 1)
            ids.append(eq[iy, ix])
        for lon, lat in _face_dirs(TN):
            tex.append(cv2.remap(t, ((lon + 180) / 360 * 5400 - .5).astype(np.float32), ((90 - lat) / 180 * 2700 - .5).astype(np.float32),
                                 cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        np.savez(f, ids=np.stack(ids), tex=np.stack(tex))

    @staticmethod
    def cam(v, W, H):
        """Camera looks at a point on the axis centre→(lon,lat): c=1 the surface, c=0 the globe's centre."""
        n = unit(v["lon"], v["lat"])
        e = np.array([-math.sin(math.radians(v["lon"])), math.cos(math.radians(v["lon"])), 0.0])
        nn = np.cross(n, e)
        y = math.radians(v.get("yaw", 0)); ti = math.radians(v.get("tilt", 0))
        up0 = nn * math.cos(y) + e * math.sin(y); right = np.cross(up0, n)
        tgt = n * v.get("c", 0)
        pos = tgt + v["dist"] * (math.cos(ti) * n - math.sin(ti) * up0)
        fwd = (tgt - pos) / np.linalg.norm(tgt - pos); up = np.cross(right, fwd)
        return pos, right, up, fwd, v.get("f", 1.25) * min(W, H), v.get("cx", .5) * W, v.get("cy", .5) * H

    def render(self, v, up, W, H, ss=2, sun=(-.55, .62, .75)):
        pos, r, u, fw, f, cx, cy = self.cam(v, W, H)
        hh = np.zeros(256, np.float32); col = np.ones((256, 3), np.float32); mx = np.zeros(256, np.float32)
        on = []
        for nm, (h, c, m) in up.items():
            i = self.idx[nm]; hh[i] = max(0, h); col[i] = np.array(c) / 255; mx[i] = m
            if h > 1e-5:
                on.append(i)
        key = tuple(sorted(on))
        if key not in self.near:
            if len(self.near) > 80:
                self.near.clear()
            lut = np.zeros(256, np.uint8); lut[list(key)] = 1
            step = N / GN
            m = np.stack([cv2.dilate((cv2.resize(cv2.LUT(self.ids[k], lut) * 255, (GN, GN), interpolation=cv2.INTER_AREA) > 0).astype(np.uint8),
                                     np.ones((9, 9), np.uint8)) for k in range(6)])
            for k in range(6):                       # cube-face seams: keep a safe margin when anything is raised
                if m[k].any():
                    m[k][:6] = m[k][-6:] = 1; m[k][:, :6] = m[k][:, -6:] = 1
            self.near[key] = np.ascontiguousarray(m)
        s = sun[0] * r + sun[1] * u - sun[2] * fw; s = (s / np.linalg.norm(s)).astype(np.float32)
        cam = np.concatenate([pos, r, u, fw]).astype(np.float32)
        out = np.empty((H, W, 4), np.uint8)
        P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        F = ctypes.c_float
        self.lib.render(P(out), W, H, 0, H, P(cam), F(f), F(cx), F(cy), ss, P(self.ids), N, P(self.tex), TN, P(self.near[key]), GN,
                        P(hh), P(col), P(mx), P(s))
        return out

    def project(self, v, lon, lat, W, H, h=0.0):
        pos, r, u, fw, f, cx, cy = self.cam(v, W, H)
        p = unit(lon, lat) * (1 + h); d = p - pos; z = d @ fw
        if z <= 0.01:
            return 0, 0, False
        b = pos @ (d / np.linalg.norm(d)); disc = b * b - (pos @ pos - 1)
        hid = disc > 0 and (-b - math.sqrt(disc)) < np.linalg.norm(d) - 0.03
        return cx + f * (d @ r) / z, cy - f * (d @ u) / z, not hid
