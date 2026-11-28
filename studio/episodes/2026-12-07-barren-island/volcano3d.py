"""Barren Island — realistic 3D (v2, 28 Nov 2026). Label on screen: "3D illustration".

Terrain: the real island seen by Sentinel-2 (25 Feb 2019, Copernicus / Sentinel Hub, CC BY 2.0) — the plume and its
shadow painted out — draped over a height field modelled from that image (coast, caldera open to the west, central
cone 354 m) and steep flanks falling to ~2,250 m below the sea (assets/island_tex.jpg + assets/island_h.png).
Ray-marched in numpy. Sea: Fresnel sky reflection, sun glitter, shallow-water colour, surf at the coast.
Plume: lit, billowing puffs (steam/ash, white-grey in daylight) + an optional explosive burst with glowing bombs.

render(cam, t, w, h, mood, under=False, glow=0) → RGB uint8 · plume(img, cam, t, steam, burst, mood, t_burst)
Coordinates in km: x east, y north, z up, origin = the vent at sea level.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
VE = 1.5                                    # vertical exaggeration (1 = true scale)
SUMMIT = 0.354 * VE
BASE = -2.25 * VE
PX = 0.005                                  # km per texture pixel
VX, VY = 448, 362                           # vent in the texture
CRATER = np.array([0.0, 0.0, SUMMIT - 0.03 * VE])

MOODS = {
    "day":  dict(sun=(0.55, -0.45, 0.70), top=(64, 118, 196), hor=(196, 214, 232), sun_col=(255, 246, 228),
                 light=1.0, amb=(0.42, 0.46, 0.52), sea=(10, 46, 78), smoke_lit=(246, 244, 240), smoke_dark=(132, 138, 150)),
    "dusk": dict(sun=(-0.75, -0.35, 0.18), top=(36, 52, 98), hor=(250, 160, 110), sun_col=(255, 196, 140),
                 light=0.75, amb=(0.30, 0.30, 0.40), sea=(12, 30, 60), smoke_lit=(236, 196, 168), smoke_dark=(70, 66, 78)),
}

# ── data ──────────────────────────────────────────────────────────────
_TEX = _HF = None


def _load():
    global _TEX, _HF
    if _TEX is None:
        _TEX = np.asarray(Image.open(os.path.join(HERE, "assets", "island_tex.jpg")).convert("RGB"), np.float32)
        hp = np.asarray(Image.open(os.path.join(HERE, "assets", "island_h.png")), np.float32)
        _HF = (hp / 10.0 - 2500.0) / 1000.0 * VE              # km, exaggerated
    return _TEX, _HF


def _tile_uv(x, y):
    return x / PX + VX, VY - y / PX


def _bil(G, u, v):
    n0, n1 = G.shape[0] - 1, G.shape[1] - 1
    u = np.clip(u, 0, n1 - 1.001); v = np.clip(v, 0, n0 - 1.001)
    i = u.astype(np.int32); j = v.astype(np.int32); fu = u - i; fv = v - j
    if G.ndim == 3:
        fu = fu[..., None]; fv = fv[..., None]
    return (G[j, i] * (1 - fu) + G[j, i + 1] * fu) * (1 - fv) + (G[j + 1, i] * (1 - fu) + G[j + 1, i + 1] * fu) * fv


_CX, _CY = (450 - VX) * PX, (VY - 470) * PX        # island centre (km)


def height(x, y):
    tex, hf = _load()
    u, v = _tile_uv(x, y)
    inside = (u > 1) & (u < hf.shape[1] - 2) & (v > 1) & (v < hf.shape[0] - 2)
    rc = np.hypot(x - _CX, y - _CY)
    out = -2.25 * VE * np.clip((np.maximum(rc - 1.75, 0) + 0.02) / 8.8, 0, 1) ** 0.62
    if inside.any():
        out = np.where(inside, _bil(hf, u, v), out)
    return out


def color(x, y):
    tex, _ = _load()
    u, v = _tile_uv(x, y)
    return _bil(tex, u, v)


def normal(x, y, e=0.008):
    hx = (height(x + e, y) - height(x - e, y)) / (2 * e)
    hy = (height(x, y + e) - height(x, y - e)) / (2 * e)
    n = np.stack([-hx, -hy, np.ones_like(hx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


# ── noise (water ripples) ─────────────────────────────────────────────
_rng = np.random.default_rng(7)


def _noise_tex(n=256, octaves=5):
    out = np.zeros((n, n), np.float32); amp = 1.0
    for o in range(octaves):
        f = 4 * 2 ** o
        g = _rng.random((f + 1, f + 1)).astype(np.float32); g[-1] = g[0]; g[:, -1] = g[:, 0]
        out += amp * np.asarray(Image.fromarray(g).resize((n, n), Image.BICUBIC), np.float32); amp *= 0.5
    return (out - out.mean()) / out.std()


NT = _noise_tex()


def noise(x, y, s=1.0):
    u = (x * s * 64.0) % 256; v = (y * s * 64.0) % 256
    i0 = u.astype(np.int32); j0 = v.astype(np.int32); fu = u - i0; fv = v - j0
    i1 = (i0 + 1) % 256; j1 = (j0 + 1) % 256
    return (NT[j0, i0] * (1 - fu) + NT[j0, i1] * fu) * (1 - fv) + (NT[j1, i0] * (1 - fu) + NT[j1, i1] * fu) * fv


# ── camera ────────────────────────────────────────────────────────────
class Cam:
    def __init__(self, pos, target, fov=50.0):
        self.p = np.array(pos, float); tg = np.array(target, float)
        f = tg - self.p; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 0, 1.0]); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f); self.fov = fov

    def _s(self, w, h):
        s = math.tan(math.radians(self.fov) / 2); asp = w / h
        return s * (asp if asp >= 1 else 1), s * (1 if asp >= 1 else 1 / asp)

    def rays(self, w, h):
        sx, sy = self._s(w, h)
        xs = ((np.arange(w) + 0.5) / w * 2 - 1) * sx; ys = (1 - (np.arange(h) + 0.5) / h * 2) * sy
        X, Y = np.meshgrid(xs, ys)
        d = self.f[None, None] + X[..., None] * self.r + Y[..., None] * self.u
        return d / np.linalg.norm(d, axis=-1, keepdims=True)

    def project(self, P, w, h):
        v = np.asarray(P, float) - self.p
        z = v @ self.f
        if z <= 0.01:
            return None
        sx, sy = self._s(w, h)
        return ((v @ self.r) / z / sx + 1) / 2 * w, (1 - (v @ self.u) / z / sy) / 2 * h, z


# ── sky ───────────────────────────────────────────────────────────────
def _sun(m):
    s = np.array(m["sun"], float)
    return s / np.linalg.norm(s)


def sky(d, m):
    up = np.clip(d[..., 2], 0, 1)
    k = np.power(up, 0.5)[..., None]
    c = np.array(m["hor"], np.float32) * (1 - k) + np.array(m["top"], np.float32) * k
    sd = np.clip((d * _sun(m)).sum(-1), 0, 1)
    c = c + np.power(sd, 400)[..., None] * np.array(m["sun_col"]) * 2 + np.power(sd, 8)[..., None] * np.array(m["sun_col"]) * 0.25
    return c


# ── ray march ─────────────────────────────────────────────────────────
def march(o, d, under, tmax=50.0, steps=140):
    n = d.shape[0]
    t = np.full(n, 0.01); hit = np.zeros(n, bool); alive = np.ones(n, bool)
    floor = (BASE - 0.4) if under else -0.03
    for _ in range(steps):
        idx = np.nonzero(alive)[0]
        if not len(idx):
            break
        p = o + d[idx] * t[idx, None]
        gap = p[:, 2] - height(p[:, 0], p[:, 1])
        nh = gap < 0.0015 + 0.0008 * t[idx]
        hit[idx[nh]] = True
        dead = nh | (t[idx] > tmax) | (p[:, 2] < floor) | ((p[:, 2] > SUMMIT + 0.2) & (d[idx, 2] >= 0))
        alive[idx[dead]] = False
        go = idx[~dead]
        t[go] += np.maximum(gap[~dead] * 0.5, 0.002 + 0.002 * t[go])
    lo = np.maximum(t - (0.002 + 0.002 * t) * 2.5, 0.0); hi = t.copy()
    for _ in range(6):
        mid = (lo + hi) / 2
        p = o + d * mid[:, None]
        ins = p[:, 2] < height(p[:, 0], p[:, 1])
        hi = np.where(hit & ins, mid, hi); lo = np.where(hit & ~ins, mid, lo)
    return np.where(hit, hi, np.inf)


def shade_land(P, m, glow):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    n = normal(x, y)
    sun = _sun(m)
    lam = np.clip((n * sun).sum(-1), 0, 1)
    sh = np.ones_like(lam)
    for s in (0.04, 0.1, 0.22, 0.4, 0.7):                     # soft shadow toward the sun
        q = P + sun * s
        sh = np.minimum(sh, np.clip((q[:, 2] - height(q[:, 0], q[:, 1])) / (0.01 + s * 0.04) + 1, 0.25, 1))
    alb = color(x, y) / 255.0
    alb = np.clip((alb - np.array([0.13, 0.14, 0.16])) / 0.80, 0, 1)            # remove satellite haze
    gm = alb.mean(-1, keepdims=True)
    alb = np.clip(gm + (alb - gm) * 1.35, 0, 1) ** 1.1
    sub = np.clip(-z / 0.03, 0, 1)[:, None]                                    # below the sea: bare dark rock
    alb = alb * (1 - sub) + np.array([0.36, 0.34, 0.31]) * (1 + 0.15 * noise(x, y, 1.5)[:, None]) * sub
    amb = np.array(m["amb"]) * (0.55 + 0.45 * n[:, 2:3])
    lit = amb * 1.1 + m["light"] * 0.95 * (lam * sh)[:, None] * (np.array(m["sun_col"]) / 255.0)
    col = alb * lit * 255
    wet = np.clip((0.006 - z) / 0.01, 0, 1)[:, None]                            # wet rock at the waterline
    col = col * (1 - 0.35 * wet)
    if glow > 0:                                                               # vent light on the cone
        vd = np.linalg.norm(P - CRATER, axis=1)
        col = col + (glow * 160 * np.exp(-vd / 0.07))[:, None] * np.array([1.0, 0.42, 0.12])
    return col


def render(cam, t, w=540, h=960, mood="day", under=False, glow=0.0, want_mask=False):
    m = MOODS[mood]
    d = cam.rays(w, h).reshape(-1, 3)
    o = cam.p
    tt = march(o, d, under)
    out = sky(d, m)
    with np.errstate(divide="ignore", invalid="ignore"):
        ts = np.where(np.abs(d[:, 2]) > 1e-6, (0.0 - o[2]) / d[:, 2], np.inf)
    ts = np.where(ts > 0, ts, np.inf)
    hitT = np.isfinite(tt)
    hazec = np.array(m["hor"], np.float32)
    if hitT.any():
        P = o + d[hitT] * tt[hitT][:, None]
        c = shade_land(P, m, glow)
        fog = (1 - np.exp(-tt[hitT] / 22.0))[:, None] * 0.85
        out[hitT] = c * (1 - fog) + hazec * fog
    above = o[2] > 0.0005
    seaS = (ts < tt) & above
    if seaS.any():
        P = o + d[seaS] * ts[seaS][:, None]
        x, y = P[:, 0], P[:, 1]
        ux = noise(x * 1.0 + t * 0.03, y, 4.0) * 0.05 + noise(x, y - t * 0.05, 14.0) * 0.025 + noise(x + t * 0.08, y, 40.0) * 0.012
        uy = noise(y + 3.1, x - t * 0.03, 4.0) * 0.05 + noise(y, x + t * 0.05, 14.0) * 0.025 + noise(y - t * 0.08, x, 40.0) * 0.012
        fade = np.exp(-ts[seaS] / 7.0)
        ux = ux * (0.25 + 0.75 * fade); uy = uy * (0.25 + 0.75 * fade)
        nrm = np.stack([ux, uy, np.ones_like(ux)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
        dd = d[seaS]
        rd = dd - 2 * (dd * nrm).sum(-1, keepdims=True) * nrm
        rd[:, 2] = np.abs(rd[:, 2])
        cosv = np.clip(-(dd * nrm).sum(-1), 0, 1)
        fres = (0.02 + 0.98 * np.power(1 - cosv, 5))[:, None]
        refl = sky(rd, m)
        hz = height(x, y)
        depth = np.clip(-hz / VE, 0, 1)
        shallow = np.array([40, 140, 150], np.float32); deep = np.array(m["sea"], np.float32)
        kd = np.exp(-depth * 18)[:, None]
        body = shallow * kd + deep * (1 - kd)
        sun = _sun(m)
        body = body * (0.75 + 0.35 * np.clip((nrm * sun).sum(-1), 0, 1))[:, None]
        c = body * (1 - fres) + refl * fres
        c = c + np.power(np.clip((rd * sun).sum(-1), 0, 1), 900)[:, None] * np.array(m["sun_col"]) * 3.0
        surf = np.exp(-np.clip(-hz, 0, 9) / 0.012) * (0.55 + 0.45 * noise(x * 2 + t * 0.15, y * 2, 6.0).clip(-1, 1))
        c = c * (1 - surf[:, None] * 0.6) + surf[:, None] * np.array([232, 238, 240]) * 0.6
        if glow > 0:
            vd = np.hypot(x, y)
            c = c + (glow * 60 * np.exp(-vd / 1.0))[:, None] * fres * np.array([1, 0.45, 0.15])
        fog = (1 - np.exp(-ts[seaS] / 30.0))[:, None] * 0.9
        out[seaS] = c * (1 - fog) + hazec * fog
    if under:                                    # cutaway: everything below the sea in blue haze
        P = o + d * np.where(hitT, tt, 30.0)[:, None]
        below = (P[:, 2] < 0.0) & (d[:, 2] < 0.02)
        depthm = np.clip(-P[:, 2] / VE, 0, 3)
        dist = np.where(hitT, tt, 30.0)
        rock = out * np.array([0.5, 0.8, 1.0])
        haze = np.stack([14 + 0 * depthm, 92 - 18 * depthm, 140 - 28 * depthm], -1).clip(6, 255)
        k = ((1 - np.exp(-dist / 9.0)) * 0.6 + 0.15)[:, None]
        col = (rock * (1 - k) + haze * k) * np.exp(-depthm * 0.3)[:, None]
        sx = np.tile(np.arange(w), h) / w
        rays = (0.5 + 0.5 * np.sin(sx * 38 + t * 0.5 + np.sin(sx * 11) * 2)) * np.exp(-depthm * 2.0)
        col = col + rays[:, None] * np.array([20, 50, 60])
        out = np.where(below[:, None], col, out)
        hor = np.abs(d[:, 2]) < 0.004                     # the water surface seen edge-on
        out[hor] = out[hor] * 0.4 + np.array([200, 230, 240]) * 0.6
    img = np.clip(out, 0, 255).reshape(h, w, 3).astype(np.uint8)
    if want_mask:
        skym = (~hitT) & ~((ts < np.inf) & above) & (d[:, 2] > -0.001)
        return img, skym.reshape(h, w)
    return img


# ── distant clouds (billboards behind everything) ─────────────────────
_CLOUDS = {}
CLOUD_POS = [(-26, 18, 1.6, 9.0, 1), (14, 30, 2.2, 12.0, 2), (30, 4, 1.4, 8.0, 3), (-8, 36, 2.6, 14.0, 4),
             (-34, -6, 1.8, 10.0, 5), (6, -32, 1.5, 9.0, 6), (34, -22, 2.0, 11.0, 7), (-20, -30, 2.4, 12.0, 8)]


def clouds(img, cam, mask, mood):
    import sys
    sys.path.insert(0, os.path.join(HERE, "..", ".."))
    import vfx3d
    W, H = img.size
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    look = "white" if mood == "day" else "sunset"
    items = []
    for x, y, z, wkm, seed in CLOUD_POS:
        pr = cam.project((x, y, z), W, H)
        if pr is None:
            continue
        items.append((pr[2], pr, wkm, seed))
    for z, (px, py, _), wkm, seed in sorted(items, key=lambda i: -i[0]):
        key = (seed, look)
        if key not in _CLOUDS:
            _CLOUDS[key] = vfx3d.cloud_tex(seed, 640, 300, look)
        tex = _CLOUDS[key]
        cw = int(wkm / z * W / (2 * math.tan(math.radians(cam.fov) / 2)) * (1 if W < H else H / W) * 1.0)
        cw = max(8, min(cw, W * 2))
        ch = max(4, int(cw * 300 / 640))
        sp = tex.resize((cw, ch), Image.BILINEAR)
        a = sp.getchannel("A").point(lambda v: int(v * 0.85))
        sp.putalpha(a)
        lay.alpha_composite(sp, (int(px - cw / 2), int(py - ch * 0.75)))
    m = Image.fromarray((mask * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
    img.alpha_composite(lay)


# ── plume ─────────────────────────────────────────────────────────────
_PUFFS = None


def _make_puffs(n=12, size=160):
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size * 2 - 1
    out = []
    for i in range(n):
        nz = np.zeros((size, size), np.float32)
        for f, a in ((6, 1.0), (12, 0.5), (24, 0.25), (48, 0.12)):
            g = rng.random((f, f)).astype(np.float32)
            nz += a * np.asarray(Image.fromarray(g).resize((size, size), Image.BICUBIC), np.float32)
        nz = (nz - nz.mean()) / nz.std()
        rr = np.sqrt(xx ** 2 + yy ** 2) + nz * 0.16
        dens = np.clip(1 - rr, 0, 1) ** 0.65
        zz = np.sqrt(np.clip(1 - xx ** 2 - yy ** 2, 0, 1))
        h8 = Image.fromarray(np.clip((dens + nz * 0.12 * dens) * 180 + 20, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
        hgt = (np.asarray(h8, np.float32) - 20) / 180
        gy, gx = np.gradient(hgt)
        out.append((dens, gx * size * 0.15, gy * size * 0.15, zz, nz))
    return out


def plume(img, cam, t, steam=1.0, burst=0.0, mood="day", t_burst=None, wind=(0.55, 0.12), scale=1.0):
    """steam: 0..1 steady white-grey column · burst: 0..1 dark explosive ash column + bombs (from t_burst)."""
    global _PUFFS
    if steam <= 0.01 and burst <= 0.01:
        return
    if _PUFFS is None:
        _PUFFS = _make_puffs()
    m = MOODS[mood]
    W, H = img.size
    sun = _sun(m)
    sxv = float(sun @ cam.r); syv = -float(sun @ cam.u); nn = math.hypot(sxv, syv) + 1e-6; sxv /= nn; syv /= nn
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    parts = []
    rng = np.random.default_rng(11)
    LIFE = 11.0
    for i in range(int(170 * min(1.0, steam + 0.2))):
        off = rng.uniform(0, LIFE); jx, jy, jz = rng.normal(0, 1, 3); var = int(rng.integers(0, len(_PUFFS)))
        age = (t + off) % LIFE; life = age / LIFE
        rise = (0.02 + 1.15 * (1 - math.exp(-age * 0.33))) * VE * 0.75 * (0.8 + 0.2 * steam)
        spread = 0.05 + 0.42 * life ** 0.75
        P = CRATER + np.array([wind[0] * age * 0.09 + jx * spread * 0.4, wind[1] * age * 0.09 + jy * spread * 0.4, rise + jz * spread * 0.15])
        a = steam * (1 - life) ** 1.3 * min(1.0, age * 2.5) * 0.55
        parts.append((P, spread, a, var, 0.0, life))
    if burst > 0.01 and t_burst is not None:
        rb = np.random.default_rng(21)
        for i in range(140):
            off = rb.uniform(0, 3.0); jx, jy, jz = rb.normal(0, 1, 3); var = int(rb.integers(0, len(_PUFFS)))
            age = t - t_burst - off * 0.5
            if age <= 0:
                continue
            v0 = rb.uniform(0.6, 1.1)
            rise = v0 * (1 - math.exp(-age * 1.1)) * VE * 1.1
            spread = 0.05 + 0.35 * min(1, age / 3.5) ** 0.8
            P = CRATER + np.array([jx * spread * 0.45 + wind[0] * age * 0.05, jy * spread * 0.45, rise + jz * spread * 0.2])
            a = burst * min(1.0, age * 4) * max(0.0, 1 - age / 9.0) * 0.9
            parts.append((P, spread, a, var, 1.0, min(1, age / 9)))
    proj = []
    for P, spread, a, var, dark, life in parts:
        pr = cam.project(P, W, H)
        if pr is None or a <= 0.01:
            continue
        proj.append((pr[2], pr, spread, a, var, dark, life))
    lit_c = np.array(m["smoke_lit"], np.float32); dk_c = np.array(m["smoke_dark"], np.float32)
    ash_l = np.array([118, 108, 100], np.float32); ash_d = np.array([40, 36, 36], np.float32)
    for z, (x, y, _), spread, a, var, dark, life in sorted(proj, key=lambda p: -p[0]):
        rad = min((0.05 + spread) / z * W * 0.58 * scale, W * 0.6)
        if rad < 2:
            continue
        dens, gx, gy, zz, nz = _PUFFS[var]
        l = np.clip(0.55 - 0.9 * (gx * sxv + gy * syv) + 0.25 * zz + nz * 0.06, 0, 1)
        cl = lit_c * (1 - dark) + ash_l * dark; cd = dk_c * (1 - dark) + ash_d * dark
        col = cd[None, None] * (1 - l[..., None]) + cl[None, None] * l[..., None]
        if dark > 0 and life < 0.5:                   # fresh ash is lit orange from below
            hot = (1 - life * 2) * (np.linspace(0, 1, dens.shape[0])[:, None] ** 2)
            col = col + hot[..., None] * np.array([180, 70, 12]) * 0.22
        rgba = np.dstack([np.clip(col, 0, 255), np.clip(dens * 255 * a, 0, 255)]).astype(np.uint8)
        s = max(4, int(rad * 2))
        sp = Image.fromarray(rgba, "RGBA").resize((s, s), Image.BILINEAR)
        lay.alpha_composite(sp, (int(x - s / 2), int(y - s / 2)))
    if burst > 0.01 and t_burst is not None and t > t_burst:
        d = ImageDraw.Draw(img)
        rb = np.random.default_rng(31)
        for i in range(70):
            t0 = t_burst + rb.uniform(0, 4.0)
            ph = (t - t0)
            ang = rb.uniform(0, 2 * math.pi); sp_ = rb.uniform(0.05, 0.25); vz = rb.uniform(0.35, 0.8)
            if ph < 0 or ph > 2.2:
                continue
            P = CRATER + np.array([math.cos(ang) * sp_ * ph, math.sin(ang) * sp_ * ph, (vz * ph - 0.25 * ph * ph) * VE])
            if P[2] < height(np.array([P[0]]), np.array([P[1]]))[0]:
                continue
            pr = cam.project(P, W, H)
            if pr is None:
                continue
            x, y, z = pr
            rr = max(1.2, 0.006 / z * W * scale)
            P2 = P - np.array([math.cos(ang) * sp_, math.sin(ang) * sp_, (vz - 0.5 * ph) * VE]) * 0.06
            pr2 = cam.project(P2, W, H)
            al = int(255 * burst * max(0, 1 - ph / 2.2))
            if pr2:
                d.line((pr2[0], pr2[1], x, y), fill=(255, 150, 60, al // 2), width=max(1, int(rr)))
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 220, 150, al))
        pr = cam.project(CRATER, W, H)
        if pr:
            g = int(min(0.05 / pr[2] * W, W * 0.2)) + 4
            gl = Image.new("L", (g * 6, g * 6), 0); ImageDraw.Draw(gl).ellipse((2 * g, 2 * g, 4 * g, 4 * g), fill=255)
            gl = gl.filter(ImageFilter.GaussianBlur(float(g) * 0.9))
            c = Image.new("RGBA", gl.size, (255, 140, 60, 0)); c.putalpha(gl.point(lambda v: int(v * 0.7 * burst)))
            img.alpha_composite(c, (int(pr[0] - 3 * g), int(pr[1] - 3 * g)))
    img.alpha_composite(lay)


def frame(cam, t, W, H, ss=0.5, mood="day", under=False, steam=1.0, burst=0.0, t_burst=None, glow=0.0):
    arr, mask = render(cam, t, int(W * ss), int(H * ss), mood, under, glow, want_mask=True)
    im = Image.fromarray(arr).resize((W, H), Image.BICUBIC).filter(ImageFilter.UnsharpMask(1.2, 40, 2)).convert("RGBA")
    plume(im, cam, t, steam, burst, mood, t_burst)
    return im


if __name__ == "__main__":
    import sys, time
    W, H = (1080, 1920) if "tall" in sys.argv else (1920, 1080)
    t0 = time.time()
    frame(Cam((-2.9, -2.4, 0.75), (0, -0.4, 0.2), 52), 3.0, W, H).convert("RGB").save("/tmp/v_day.jpg", quality=88)
    print("day", time.time() - t0); t0 = time.time()
    frame(Cam((-3.0, 3.4, 0.9), (0, 0, 0.3), 48), 3.0, W, H, mood="dusk", steam=0.4, burst=1.0, t_burst=1.5, glow=1.0).convert("RGB").save("/tmp/v_dusk.jpg", quality=88)
    print("dusk", time.time() - t0); t0 = time.time()
    frame(Cam((-7.0, -2.0, 0.0), (0, 0, -1.6), 70), 3.0, W, H, under=True, steam=0.8).convert("RGB").save("/tmp/v_under.jpg", quality=88)
    print("under", time.time() - t0)
