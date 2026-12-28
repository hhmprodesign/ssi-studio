"""Realistic tidal beach, cut-away seabed blocks and Earth–Moon tides (27 Dec 2026, first used in the vanishing-sea episode).

  R = sea3d.Sea(cache)
  c = sea3d.look(pos, target, W, H, fov=50)                       # x along the shore, y out to sea, z up (metres)
  img = R.beach(c, W, H, level=0, slope=.02, wave=1, t=3, objs=[sea3d.obj("boat", x, y, z, …)])
  img = R.blocks(c, W, H, [(x0, x1, depth, slope, top, bottom, level), …])
  img = R.space(c, W, H, [sph…], shell=(long, short, opacity, dir))
  x, y, w = sea3d.project(c, X, Y, Z)                              # same camera, for labels
All of it is an illustration, not to scale."""
import ctypes, fcntl, hashlib, math, os, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
F = ctypes.c_float
TYPES = {"boat": 1, "person": 2, "crab": 3, "missile": 4, "glass": 5, "plate": 6}


class _P(ctypes.Structure):
    _fields_ = [("cam", F * 15), ("level", F), ("slope", F), ("wave", F), ("time", F), ("wet", F), ("foam", F), ("night", F), ("haze", F),
                ("sun", F * 3), ("moon", F * 4), ("pools", F), ("clouds", F), ("land", F), ("nobj", ctypes.c_int), ("spp", ctypes.c_int)]


class _O(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int)] + [(k, F) for k in "x y z yaw pitch roll scale a b".split()] + [("c1", F * 3), ("c2", F * 3)]


class _B(ctypes.Structure):
    _fields_ = [(k, F) for k in "x0 x1 D slope top zb level".split()]


class _S(ctypes.Structure):
    _fields_ = [(k, F) for k in "x y z r rot tilt".split()] + [("kind", ctypes.c_int), ("glow", F * 3)]


def obj(kind, x, y, z, yaw=0, pitch=0, roll=0, scale=1, a=0, b=0, c1=(.03, .20, .52), c2=(.75, .10, .05)):
    return _O(TYPES[kind], x, y, z, math.radians(yaw), math.radians(pitch), math.radians(roll), scale, a, b, (F * 3)(*c1), (F * 3)(*c2))


def sph(kind, x, y, z, r, rot=0, tilt=0, glow=(0, 0, 0)):
    return _S(x, y, z, r, math.radians(rot), math.radians(tilt), {"earth": 0, "moon": 1, "sun": 2}[kind], (F * 3)(*glow))


def unit(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def look(pos, tgt, W, H, fov=50, cx=.5, cy=.5, roll=0):
    pos, tgt = np.asarray(pos, float), np.asarray(tgt, float); f = unit(tgt - pos); r = unit(np.cross(f, (0, 0, 1))); u = np.cross(r, f)
    if roll:
        a = math.radians(roll); r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
    return np.concatenate([pos, f, r, u, [min(W, H) / 2 / math.tan(math.radians(fov / 2)), cx * W, cy * H]]).astype(np.float32)


def project(c, x, y, z):
    v = np.array([x, y, z]) - c[:3]; w = float(v @ c[3:6])
    if w < .05:
        return -9999, -9999, -1
    return float(c[13] + c[12] * (v @ c[6:9]) / w), float(c[14] - c[12] * (v @ c[9:12]) / w), w


class Sea:
    def __init__(self, cache, earth=None):
        os.makedirs(cache, exist_ok=True)
        with open(os.path.join(cache, "sea.lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            src = os.path.join(HERE, "sea3d.c"); so = os.path.join(cache, f"sea3d_{hashlib.sha1(open(src, 'rb').read()).hexdigest()[:10]}.so")
            if not os.path.exists(so):
                subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", so + ".tmp", src, "-lm"], check=True); os.replace(so + ".tmp", so)
        self.lib = ctypes.CDLL(so); self.lib.init(); self.tex = earth

    def _p(self, c, level, slope, wave, t, wet, foam, night, haze, sun, moon, pools, clouds, land, n, spp):
        m = (0, 0, 1, 0) if moon is None else (*unit(moon[:3]), math.radians(moon[3]))
        return _P((F * 15)(*map(float, c)), level, slope, wave, t, level if wet is None else wet, foam, night, haze, (F * 3)(*unit(sun)), (F * 4)(*m), pools, clouds, land, n, spp)

    def beach(self, c, W, H, level=0, slope=.02, wave=1, t=0, wet=None, foam=1, night=0, haze=5200, sun=(-.45, .55, .55), moon=None, pools=1, clouds=.6, land=-1e5, objs=(), spp=2):
        p = self._p(c, level, slope, wave, t, wet, foam, night, haze, sun, moon, pools, clouds, land, len(objs), spp); out = np.empty((H, W, 3), np.uint8)
        self.lib.render(ctypes.byref(p), (_O * max(1, len(objs)))(*objs), W, H, out.ctypes.data_as(ctypes.c_void_p)); return out

    def blocks(self, c, W, H, bl, t=0, sun=(-.5, -.45, .75), spp=2):
        p = self._p(c, 0, .02, 1, t, None, 1, 0, 5000, sun, None, 1, .4, -1e5, 0, spp); out = np.empty((H, W, 3), np.uint8)
        self.lib.blocks(ctypes.byref(p), (_B * len(bl))(*[_B(*b) for b in bl]), len(bl), W, H, out.ctypes.data_as(ctypes.c_void_p)); return out

    def space(self, c, W, H, sp, shell=None, sun=(-1, -.5, .4), t=0, spp=2):
        s = (F * 8)(*((1, shell[0], shell[1], shell[2], *shell[3], t) if shell else (0,) * 8)); out = np.empty((H, W, 3), np.uint8); tx = self.tex
        self.lib.space((F * 15)(*map(float, c)), (_S * len(sp))(*sp), len(sp), s, tx.ctypes.data_as(ctypes.c_void_p), tx.shape[1], tx.shape[0], (F * 3)(*sun), spp, W, H, out.ctypes.data_as(ctypes.c_void_p)); return out
