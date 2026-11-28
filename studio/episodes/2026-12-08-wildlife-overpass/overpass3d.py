"""Wildlife overpasses (Ranthambore stretch, Delhi–Mumbai Expressway) — realistic 3D, numpy ray marching.
Label on screen: "3D illustration".

World (metres): x across the road, y along the road (towards Mumbai), z up, ground level 0.
  "trench": 8-lane expressway in a cut 9 m deep (vertical concrete walls, median barrier, 2 m sound barriers on top),
            five 500 m land bridges (overpasses) covered in soil and dry-deciduous forest, traffic moving below.
  "viaduct": the road on a long elevated deck over a forested valley (the 1.2 km wildlife underpass).
Terrain = gentle hills + a tree-canopy layer (precomputed, tiled). Vehicles + concrete parts = analytic boxes.
render(cam, t, w, h, world) → RGB uint8 · Cam(pos, target, fov) · project() for labels.
"""
import math
import numpy as np
from PIL import Image, ImageFilter

ROAD_Z = -9.0          # road surface in the cut
CUT = 25.0             # half width of the cut (walls at |x| = CUT)
DECK_BOT = -2.4        # underside of a land bridge (6.6 m clearance)
DECKS = [(-250.0 + i * 700.0, -250.0 + i * 700.0 + 500.0) for i in range(5)]   # y ranges: 5 × 500 m, 200 m gaps
DECK_HALF = 34.0       # half width of a land bridge (x)
VIA_Z = 10.0           # viaduct road level (world "viaduct")
SUN = np.array([0.45, -0.55, 0.62]); SUN = SUN / np.linalg.norm(SUN)
SKY_TOP = np.array([70, 125, 200], np.float32); SKY_HOR = np.array([205, 216, 226], np.float32)
SUN_COL = np.array([255, 244, 222], np.float32) / 255.0

_rng = np.random.default_rng(4)


# ── textures: value noise + canopy height/colour (tiled 256 m) ────────
def _vnoise(n, freqs, seed):
    r = np.random.default_rng(seed)
    out = np.zeros((n, n), np.float32); amp = 1.0; tot = 0
    for f in freqs:
        g = r.random((f + 1, f + 1)).astype(np.float32); g[-1] = g[0]; g[:, -1] = g[:, 0]
        out += amp * np.asarray(Image.fromarray(g).resize((n, n), Image.BICUBIC), np.float32); tot += amp; amp *= 0.55
    out /= tot
    return (out - out.mean()) / (out.std() + 1e-6)


NT = _vnoise(256, (4, 8, 16, 32, 64), 7)
TILE = 256.0                 # canopy tile size (m)
CN = 1024                    # canopy texture resolution (0.25 m / px)


def _canopy():
    r = np.random.default_rng(9)
    hmap = np.zeros((CN, CN), np.float32)
    cmap = np.zeros((CN, CN, 3), np.float32)
    dens = _vnoise(CN, (3, 6, 12), 3)
    yy, xx = np.mgrid[0:CN, 0:CN].astype(np.float32)
    trees = []
    cell = 7.5 / TILE * CN
    nc = int(CN / cell)
    for j in range(nc):
        for i in range(nc):
            cx = (i + r.uniform(0.15, 0.85)) * cell; cy = (j + r.uniform(0.15, 0.85)) * cell
            dv = dens[int(cy) % CN, int(cx) % CN]
            if r.random() > 0.55 + 0.25 * dv:          # gaps: dry open forest
                continue
            rad = r.uniform(2.4, 5.0) / TILE * CN; hgt = r.uniform(4.0, 7.5)
            tone = r.uniform(-1, 1)
            trees.append((cx, cy, rad, hgt, tone))
    base = np.array([150, 128, 92], np.float32)                     # dry soil / grass (Ranthambore)
    g = _vnoise(CN, (8, 32, 128), 5)
    cmap[:] = base + g[..., None] * np.array([14, 12, 8])
    grass = _vnoise(CN, (16, 64), 6)
    cmap += (grass > 0.3)[..., None] * np.array([-30, -14, -20])
    for cx, cy, rad, hgt, tone in trees:
        x0, x1 = int(cx - rad - 2), int(cx + rad + 3); y0, y1 = int(cy - rad - 2), int(cy + rad + 3)
        xs = np.arange(x0, x1); ys = np.arange(y0, y1)
        X, Y = np.meshgrid(xs, ys)
        d = np.hypot(X - cx, Y - cy) / rad
        crown = np.clip(1 - d ** 2, 0, 1)
        lump = NT[(Y * 5 + int(cx)) % 256, (X * 5 + int(cy)) % 256]
        bump = (hgt * 0.55 + hgt * 0.45 * crown ** 0.6) * (0.85 + 0.15 * lump.clip(-1.5, 1.5)) * (crown > 0.0)
        Xi = X % CN; Yi = Y % CN
        cur = hmap[Yi, Xi]
        upd = bump > cur
        hmap[Yi, Xi] = np.where(upd, bump, cur)
        leaf = np.array([78, 98, 46]) + tone * np.array([16, 18, 8]) + (np.array([22, 18, 6]) if tone > 0.6 else 0)
        shade = (0.62 + 0.38 * crown ** 0.5 + 0.10 * lump.clip(-1, 1))[..., None]
        cmap[Yi, Xi] = np.where(upd[..., None], leaf * shade, cmap[Yi, Xi])
    hmap = (hmap * 4 + np.roll(hmap, 1, 0) + np.roll(hmap, -1, 0) + np.roll(hmap, 1, 1) + np.roll(hmap, -1, 1)) / 8.0
    return hmap, cmap


_CAN = None


def _rot(x, y):
    m = noise(x, y, 0.006) > 0.0
    xr = np.where(m, x, 0.799 * x - 0.602 * y + 91.0); yr = np.where(m, y, 0.602 * x + 0.799 * y + 37.0)
    return xr, yr


def canopy(x, y):
    global _CAN
    if _CAN is None:
        _CAN = _canopy()
    hmap, cmap = _CAN
    x, y = _rot(x, y)
    u = (x / TILE * CN) % CN; v = (y / TILE * CN) % CN
    i = u.astype(np.int32); j = v.astype(np.int32); fu = u - i; fv = v - j
    i1 = (i + 1) % CN; j1 = (j + 1) % CN
    h = (hmap[j, i] * (1 - fu) + hmap[j, i1] * fu) * (1 - fv) + (hmap[j1, i] * (1 - fu) + hmap[j1, i1] * fu) * fv
    return h


def canopy_col(x, y):
    hmap, cmap = _CAN
    x, y = _rot(x, y)
    u = ((x / TILE * CN) % CN).astype(np.int32); v = ((y / TILE * CN) % CN).astype(np.int32)
    return cmap[v, u]


def noise(x, y, s):
    u = (x * s) % 256; v = (y * s) % 256
    i0 = u.astype(np.int32); j0 = v.astype(np.int32); fu = u - i0; fv = v - j0
    i1 = (i0 + 1) % 256; j1 = (j0 + 1) % 256
    return (NT[j0, i0] * (1 - fu) + NT[j0, i1] * fu) * (1 - fv) + (NT[j1, i0] * (1 - fu) + NT[j1, i1] * fu) * fv


def _ss(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def hills(x, y):
    return 7.0 * noise(x, y, 0.004) + 2.5 * noise(x + 50, y, 0.015) + 18.0 * _ss(250, 900, np.abs(x)) * (0.6 + 0.4 * noise(x, y, 0.002))


def in_deck(y):
    m = np.zeros_like(y, bool)
    for a, b in DECKS:
        m |= (y >= a) & (y <= b)
    return m


# ── height field (z-dependent: land-bridge tops exist only above their underside) ──
def height(x, y, z, world):
    ax = np.abs(x)
    if world == "trench":
        g = hills(x, y) * _ss(CUT + 8, CUT + 60, ax)          # flat near the cut
        can = canopy(x, y) * _ss(CUT + 3, CUT + 8, ax)
        outside = g + can
        deck = in_deck(y) & (ax < DECK_HALF) & (z > DECK_BOT)
        deck_top = 0.6 + canopy(x, y) * _ss(2, 6, DECK_HALF - ax) * 0.95
        cut = np.where(ax < CUT, ROAD_Z, outside)
        return np.where(deck, np.maximum(deck_top, np.where(ax < CUT, -99, outside)), cut)
    # viaduct world: a valley, forest everywhere (the road is a box above it)
    g = -6.0 * np.exp(-(x / 120) ** 2) + hills(x, y) * 0.6
    return g + canopy(x, y)


# ── boxes ─────────────────────────────────────────────────────────────
def static_boxes(world):
    B = []                                   # (xmin,xmax,ymin,ymax,zmin,zmax, kind)
    if world == "trench":
        B.append((-0.4, 0.4, -3000, 4000, ROAD_Z, ROAD_Z + 1.0, "barrier"))
        for s in (-1, 1):
            B.append((s * CUT + (0 if s > 0 else -0.5), s * CUT + (0.5 if s > 0 else 0), -3000, 4000, 0.0, 2.2, "sound"))
        for a, b in DECKS:
            B.append((-DECK_HALF, DECK_HALF, a, b, DECK_BOT, 0.2, "deck"))
    else:
        B.append((-21, 21, -3000, 4000, VIA_Z - 2.2, VIA_Z, "via"))
        B.append((-0.4, 0.4, -3000, 4000, VIA_Z, VIA_Z + 1.0, "barrier"))
        for s in (-1, 1):
            B.append((s * 21 - (0.5 if s > 0 else 0), s * 21 + (0 if s > 0 else 0.5), -3000, 4000, VIA_Z, VIA_Z + 2.2, "sound"))
        for k in range(-40, 120):
            yy = k * 35.0
            for xc in (-12.0, 12.0):
                B.append((xc - 1.2, xc + 1.2, yy - 1.2, yy + 1.2, -20, VIA_Z - 2.2, "pier"))
    return B


LANES = [-19.25, -15.75, -12.25, -8.75, 8.75, 12.25, 15.75, 19.25]  # wait: 4 lanes each side of the median
LANES = [-14.0, -10.5, -7.0, -3.5, 3.5, 7.0, 10.5, 14.0]
CAR_COLS = [(200, 200, 205), (40, 44, 52), (150, 20, 24), (235, 235, 238), (60, 90, 140), (120, 120, 125), (210, 210, 200)]
TRUCK_COLS = [(214, 96, 34), (230, 170, 40), (40, 110, 60), (200, 60, 50), (60, 90, 160)]


def vehicles(t, world, n=150, y_span=(-600, 3200)):
    r = np.random.default_rng(12)
    zr = ROAD_Z if world == "trench" else VIA_Z
    B = []
    L = y_span[1] - y_span[0]
    for i in range(n):
        lane = LANES[i % 8]
        dirn = 1 if lane > 0 else -1                  # right carriageway → +y
        truck = r.random() < (0.45 if abs(lane) > 9 else 0.15)
        v = r.uniform(17, 22) if truck else r.uniform(24, 33)
        y = y_span[0] + ((r.uniform(0, L) + dirn * v * t) % L)
        if truck:
            col = TRUCK_COLS[i % len(TRUCK_COLS)]
            ln, wd = 10.0, 2.5
            y0, y1 = (y - ln / 2, y + ln / 2)
            cab = (y1 - 2.4, y1) if dirn > 0 else (y0, y0 + 2.4)
            body = (y0, y1 - 2.7) if dirn > 0 else (y0 + 2.7, y1)
            B.append((lane - wd / 2, lane + wd / 2, *body, zr + 0.9, zr + 3.9, ("truck", col)))
            B.append((lane - wd / 2, lane + wd / 2, *cab, zr + 0.6, zr + 3.2, ("cab", (230, 230, 225))))
        else:
            col = CAR_COLS[i % len(CAR_COLS)]
            ln, wd = 4.5, 1.85
            B.append((lane - wd / 2, lane + wd / 2, y - ln / 2, y + ln / 2, zr + 0.25, zr + 0.95, ("car", col)))
            B.append((lane - wd / 2 + 0.12, lane + wd / 2 - 0.12, y - ln / 2 + 1.0, y + ln / 2 - 1.2, zr + 0.95, zr + 1.45, ("glass", col)))
    return B


def _isect_boxes(o, d, boxes):
    """Exact ray/box: returns t, face normal, box index for every ray (inf where none)."""
    if not boxes:
        n = d.shape[0]
        return np.full(n, np.inf), np.zeros((n, 3)), np.full(n, -1)
    lo = np.array([[b[0], b[2], b[4]] for b in boxes], np.float32)
    hi = np.array([[b[1], b[3], b[5]] for b in boxes], np.float32)
    inv = 1.0 / np.where(np.abs(d) < 1e-9, 1e-9, d)
    O = np.broadcast_to(np.asarray(o, np.float32), d.shape)
    best = np.full(d.shape[0], np.inf); bidx = np.full(d.shape[0], -1); bax = np.zeros(d.shape[0], np.int32)
    CH = 24
    for k in range(0, len(boxes), CH):
        l = lo[k:k + CH]; h = hi[k:k + CH]
        t1 = (l[None] - O[:, None]) * inv[:, None]; t2 = (h[None] - O[:, None]) * inv[:, None]
        tmn = np.minimum(t1, t2); tmx = np.maximum(t1, t2)
        tn = tmn.max(-1); tf = tmx.min(-1)
        ok = (tf >= tn) & (tf > 0.05)
        tn = np.where(tn > 0.05, tn, np.inf)
        tn = np.where(ok, tn, np.inf)
        j = tn.argmin(1); tj = tn[np.arange(len(j)), j]
        better = tj < best
        best = np.where(better, tj, best); bidx = np.where(better, j + k, bidx)
        ax = tmn[np.arange(len(j)), j].argmax(-1)
        bax = np.where(better, ax, bax)
    nrm = np.zeros((d.shape[0], 3), np.float32)
    hit = np.isfinite(best)
    nrm[hit, bax[hit]] = -np.sign(d[hit, bax[hit]])
    return best, nrm, bidx


def _slab(O, D, b):
    lo = np.array([b[0], b[2], b[4]], np.float32); hi = np.array([b[1], b[3], b[5]], np.float32)
    inv = 1.0 / np.where(np.abs(D) < 1e-9, 1e-9, D)
    t1 = (lo - O) * inv; t2 = (hi - O) * inv
    tmn = np.minimum(t1, t2); tmx = np.maximum(t1, t2)
    tn = tmn.max(-1); tf = tmx.min(-1)
    ok = (tf >= tn) & (tf > 0.05) & (tn > 0.05)
    return np.where(ok, tn, np.inf), tmn.argmax(-1)


def isect_screen(cam, o, d, boxes, w, h):
    """Primary rays: test each box only on the pixels inside its projected screen rectangle."""
    n = d.shape[0]
    best = np.full(n, np.inf); bidx = np.full(n, -1); bax = np.zeros(n, np.int32)
    for k, b in enumerate(boxes):
        xs = (b[0], b[1]); ys = (b[2], b[3]); zs = (b[4], b[5])
        pts = [cam.project((x, y, z), w, h) for x in xs for y in ys for z in zs]
        if any(p is None for p in pts):
            # long boxes passing behind the camera: clamp y to the visible part and retry, else full screen
            x0, y0, x1, y1 = 0, 0, w, h
        else:
            px = [p[0] for p in pts]; py = [p[1] for p in pts]
            x0, x1 = int(max(0, min(px) - 1)), int(min(w, max(px) + 2)); y0, y1 = int(max(0, min(py) - 1)), int(min(h, max(py) + 2))
            if x0 >= x1 or y0 >= y1:
                continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        idx = (yy * w + xx).ravel()
        tn, ax = _slab(o, d[idx], b)
        better = tn < best[idx]
        sel = idx[better]
        best[sel] = tn[better]; bidx[sel] = k; bax[sel] = ax[better]
    nrm = np.zeros((n, 3), np.float32)
    hit = np.isfinite(best)
    nrm[hit, bax[hit]] = -np.sign(d[hit, bax[hit]])
    return best, nrm, bidx


def shadow_boxes(P, boxes):
    """1 where the sun ray from P hits a box (only points inside each box's shadow footprint are tested)."""
    out = np.zeros(P.shape[0], bool)
    for b in boxes:
        hgt = max(b[5] - P[:, 2].min(), 0.0) if len(P) else 0
        ex = SUN[:2] / max(SUN[2], 0.05) * (b[5] - ROAD_Z + 1)
        xa = min(b[0], b[0] - ex[0]); xb = max(b[1], b[1] - ex[0]); ya = min(b[2], b[2] - ex[1]); yb = max(b[3], b[3] - ex[1])
        m = (P[:, 0] > xa) & (P[:, 0] < xb) & (P[:, 1] > ya) & (P[:, 1] < yb) & (P[:, 2] < b[5])
        if not m.any():
            continue
        Q = P[m]
        tn, _ = _slab(Q + SUN * 0.06, np.broadcast_to(SUN, Q.shape), b)
        out[np.nonzero(m)[0][np.isfinite(tn)]] = True
    return out


# ── camera ────────────────────────────────────────────────────────────
class Cam:
    def __init__(self, pos, target, fov=55.0):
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
        if z <= 0.1:
            return None
        sx, sy = self._s(w, h)
        return ((v @ self.r) / z / sx + 1) / 2 * w, (1 - (v @ self.u) / z / sy) / 2 * h, z


def sky(d):
    up = np.clip(d[..., 2], 0, 1)
    k = np.power(up, 0.5)[..., None]
    c = SKY_HOR * (1 - k) + SKY_TOP * k
    sd = np.clip((d * SUN).sum(-1), 0, 1)
    return c + np.power(sd, 500)[..., None] * 500 + np.power(sd, 8)[..., None] * np.array([60, 50, 30])


def march(o, d, world, tmax=6000.0, steps=120):
    n = d.shape[0]
    t = np.full(n, 0.5); hit = np.zeros(n, bool); alive = np.ones(n, bool)
    top = 40.0
    for _ in range(steps):
        idx = np.nonzero(alive)[0]
        if not len(idx):
            break
        p = o + d[idx] * t[idx, None]
        gap = p[:, 2] - height(p[:, 0], p[:, 1], p[:, 2], world)
        nh = gap < 0.02 + 0.0015 * t[idx]
        hit[idx[nh]] = True
        dead = nh | (t[idx] > tmax) | ((p[:, 2] > top) & (d[idx, 2] >= 0)) | (p[:, 2] < -40)
        alive[idx[dead]] = False
        go = idx[~dead]
        t[go] += np.clip(gap[~dead] * 0.6, 0.06 + 0.006 * t[go], 80.0)
    lo = np.maximum(t - (0.05 + 0.004 * t) * 2.5, 0.0); hi = t.copy()
    for _ in range(7):
        mid = (lo + hi) / 2
        p = o + d * mid[:, None]
        ins = p[:, 2] < height(p[:, 0], p[:, 1], p[:, 2], world)
        hi = np.where(hit & ins, mid, hi); lo = np.where(hit & ~ins, mid, lo)
    return np.where(hit, hi, np.inf)


def _hnormal(P, world, e=0.12):
    x, y, z = P[:, 0], P[:, 1], P[:, 2] + 0.05
    hx = (height(x + e, y, z, world) - height(x - e, y, z, world)) / (2 * e)
    hy = (height(x, y + e, z, world) - height(x, y - e, z, world)) / (2 * e)
    n = np.stack([-hx, -hy, np.ones_like(hx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def _shadow(P, world, boxes):
    sh = np.ones(P.shape[0])
    for s in (1.0, 3.0, 7.0, 14.0, 26.0):
        q = P + SUN * s
        sh = np.minimum(sh, np.clip((q[:, 2] - height(q[:, 0], q[:, 1], q[:, 2], world)) / (0.4 + s * 0.08) + 1, 0.0, 1))
    if boxes:
        sh = np.where(shadow_boxes(P, boxes), 0.0, sh)
    return 0.25 + 0.75 * sh


def _cull(boxes, cam, far=1600.0):
    out = []
    for b in boxes:
        c = np.array([(b[0] + b[1]) / 2, np.clip(cam.p[1], b[2], b[3]) if b[3] - b[2] > 400 else (b[2] + b[3]) / 2, (b[4] + b[5]) / 2])
        v = c - cam.p
        dist = np.linalg.norm(v)
        if dist > far and (b[3] - b[2]) < 400:
            continue
        if (v @ cam.f) < -60 and (b[3] - b[2]) < 400:
            continue
        out.append(b)
    return out


def render(cam, t, w=540, h=960, world="trench", traffic=True, highlight=None):
    """highlight: (deck index, strength) → a warm glow on that land bridge's forest top."""
    d = cam.rays(w, h).reshape(-1, 3)
    o = cam.p
    boxes = static_boxes(world) + (vehicles(t, world) if traffic else [])
    boxes = _cull(boxes, cam)
    tt = march(o, d, world)
    tb, nb, ib = isect_screen(cam, o, d, boxes, w, h)
    out = sky(d)
    useB = tb < tt
    hitT = np.isfinite(tt) & ~useB
    if hitT.any():
        P = o + d[hitT] * tt[hitT][:, None]
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        n = _hnormal(P, world)
        ax = np.abs(x)
        alb = canopy_col(x, y) / 255.0
        if world == "trench":
            road = (ax < CUT) & (z < ROAD_Z + 0.2)
            wall = (ax < CUT + 1.0) & (z > ROAD_Z + 0.2) & (z < 0.7) & (np.abs(n[:, 2]) < 0.6)
            ondeck = in_deck(y) & (ax < DECK_HALF) & (z > DECK_BOT)
            asphalt = np.array([0.30, 0.30, 0.31]) * (1 + 0.06 * noise(x, y, 2.0))[:, None]
            # lane lines (dashed) + edge lines
            lx = np.abs(np.abs(x) - np.array(LANES)[:, None].T[:, :4].mean() * 0)  # placeholder kept simple
            mark = np.zeros_like(x)
            for b in (5.25, 8.75, 12.25):
                mark = np.maximum(mark, (np.abs(ax - b) < 0.09) * ((y % 12.0) < 4.5))
            for b in (1.6, 16.0):
                mark = np.maximum(mark, (np.abs(ax - b) < 0.12) * 1.0)
            asphalt = asphalt * (1 - mark[:, None]) + np.array([0.86, 0.86, 0.82]) * mark[:, None]
            alb = np.where(road[:, None], asphalt, alb)
            alb = np.where(wall[:, None], np.array([0.62, 0.60, 0.56]) * (1 + 0.05 * noise(y, z, 1.0))[:, None], alb)
            if highlight is not None:
                k, s = highlight
                a, b = DECKS[k]
                hl = ondeck & (y >= a) & (y <= b)
                alb = np.where(hl[:, None], alb * (1 + 0.35 * s) + np.array([0.10, 0.07, 0.0]) * s, alb)
        lam = np.clip((n * SUN).sum(-1), 0, 1)
        sh = _shadow(P + n * 0.05, world, boxes)
        amb = 0.38 + 0.12 * n[:, 2]
        if world == "trench":                                  # dark under the land bridges
            under = in_deck(y) & (np.abs(x) < DECK_HALF) & (z < DECK_BOT)
            amb = np.where(under, 0.16, amb)
        col = alb * (amb[:, None] + 1.05 * (lam * sh)[:, None] * SUN_COL) * 255
        fog = (1 - np.exp(-tt[hitT] / 2600.0))[:, None] * 0.9
        out[hitT] = col * (1 - fog) + SKY_HOR * fog
    if useB.any():
        idx = np.nonzero(useB)[0]
        P = o + d[idx] * tb[idx][:, None]
        n = nb[idx]
        kinds = [boxes[i][6] for i in ib[idx]]
        alb = np.zeros((len(idx), 3), np.float32)
        spec = np.zeros(len(idx), np.float32)
        for j, kd in enumerate(kinds):
            if isinstance(kd, tuple):
                typ, c = kd
                c = np.array(c, np.float32) / 255.0
                if typ == "glass":
                    alb[j] = c * 0.25 + 0.05; spec[j] = 0.8
                elif typ == "car":
                    alb[j] = c; spec[j] = 0.45
                elif typ == "cab":
                    alb[j] = c; spec[j] = 0.2
                else:
                    alb[j] = c * 0.9
            elif kd == "deck":
                alb[j] = (0.58, 0.56, 0.52)
            elif kd == "sound":
                alb[j] = (0.52, 0.56, 0.58)
            elif kd in ("via", "pier"):
                alb[j] = (0.64, 0.62, 0.58)
            else:
                alb[j] = (0.78, 0.78, 0.76)
        lam = np.clip((n * SUN).sum(-1), 0, 1)
        sh = _shadow(P + n * 0.05, world, [b for b in boxes if not isinstance(b[6], tuple)])
        y = P[:, 1]
        amb = 0.40 + 0.12 * n[:, 2]
        if world == "trench":
            under = in_deck(y) & (np.abs(P[:, 0]) < DECK_HALF) & (P[:, 2] < DECK_BOT - 0.01)
            amb = np.where(under, 0.15, amb)
        col = alb * (amb[:, None] + 1.0 * (lam * sh)[:, None] * SUN_COL) * 255
        rd = d[idx] - 2 * (d[idx] * n).sum(-1, keepdims=True) * n
        col = col + spec[:, None] * (np.power(np.clip((rd * SUN).sum(-1), 0, 1), 40)[:, None] * 220 + sky(rd) * 0.15)
        fog = (1 - np.exp(-tb[idx] / 2600.0))[:, None] * 0.9
        out[idx] = col * (1 - fog) + SKY_HOR * fog
    return np.clip(out, 0, 255).reshape(h, w, 3).astype(np.uint8)


def frame(cam, t, W, H, ss=0.5, **kw):
    arr = render(cam, t, int(W * ss), int(H * ss), **kw)
    return Image.fromarray(arr).resize((W, H), Image.BICUBIC).filter(ImageFilter.UnsharpMask(1.2, 40, 2)).convert("RGBA")


if __name__ == "__main__":
    import sys, time
    W, H = (1080, 1920) if "tall" in sys.argv else (1920, 1080)
    shots = {
        "aerial": (Cam((-120, 80, 140), (0, 320, -5), 55), "trench"),
        "portal": (Cam((9, -330, -4.5), (2, -240, -6.0), 62), "trench"),
        "five": (Cam((-260, -900, 520), (0, 1100, 0), 50), "trench"),
        "via": (Cam((-140, 40, 25), (0, 300, 0), 55), "viaduct"),
    }
    for name, (cam, world) in shots.items():
        t0 = time.time()
        frame(cam, 3.0, W, H, world=world).convert("RGB").save(f"/tmp/o_{name}.jpg", quality=88)
        print(name, round(time.time() - t0, 1))
