"""Realistic aerial farmland that can be cut into nested slabs (25 Dec 2026, first used in the strangest-border episode).

  w = fields3d.build(cache, "enclave", polys, houses=(...), hero=3)     # terrain is generated once, then cached
  img = w.render(cam(...), h=(0, 40, 80, 120), tint=[...], rim=[...])   # H×W×3 uint8
  x, y, depth = project(c, X, Y, Z)                                      # same camera, for labels
Zones: 0 = outside, 1..3 = inside polys[0..2] (each inside the previous one). Units ≈ 0.55 m, but it is an illustration."""
import ctypes, fcntl, hashlib, math, os, subprocess
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
N, SN, TN, SIZE = 4096, 2048, 128, 800.0


class _W(ctypes.Structure):
    _fields_ = [("n", ctypes.c_int), ("sn", ctypes.c_int), ("tn", ctypes.c_int), ("nm", ctypes.c_int), ("size", ctypes.c_float),
                ("d", ctypes.c_void_p), ("ao", ctypes.c_void_p), ("alb", ctypes.c_void_p * 6), ("sdf", ctypes.c_void_p * 3),
                ("tmax", ctypes.c_void_p), ("tzone", ctypes.c_void_p)]


def _lib(cache):
    src = os.path.join(HERE, "fields3d.c"); tag = hashlib.sha1(open(src, "rb").read()).hexdigest()[:10]
    so = os.path.join(cache, f"fields3d_{tag}.so")
    if not os.path.exists(so):
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", so + ".tmp", src, "-lm"], check=True)
        os.replace(so + ".tmp", so)
    return ctypes.CDLL(so)


def blob(r, seed, amp=.16, n=90, sx=1.0, sy=1.0, cx=0, cy=0):
    """irregular closed outline (world units)"""
    g = np.random.default_rng(seed); a = np.linspace(0, 2 * math.pi, n, endpoint=False); k = np.ones(n)
    for f in (2, 3, 5, 8, 13):
        k += amp / f ** .75 * np.sin(f * a + g.uniform(0, 6.28)) * g.uniform(.5, 1.1)
    return np.column_stack([cx + r * k * np.cos(a) * sx, cy + r * k * np.sin(a) * sy])


def px(p, n=N):
    return (np.asarray(p, float) / SIZE + .5) * n


def _noise(n, cells, g):
    return cv2.resize(g.random((cells, cells), dtype=np.float32), (n, n), interpolation=cv2.INTER_CUBIC)


def _bsp(x0, y0, x1, y1, g, out, lo=34, hi=92):
    w, h = x1 - x0, y1 - y0
    if max(w, h) < lo * 1.3 or (max(w, h) < hi and g.random() < .55):
        out.append((x0, y0, x1, y1)); return
    q = g.uniform(.36, .64)
    if w * g.uniform(.75, 1.3) > h:
        m = x0 + w * q; _bsp(x0, y0, m, y1, g, out, lo, hi); _bsp(m, y0, x1, y1, g, out, lo, hi)
    else:
        m = y0 + h * q; _bsp(x0, y0, x1, m, g, out, lo, hi); _bsp(x0, m, x1, y1, g, out, lo, hi)


CROPS = np.array([[96, 134, 52], [82, 122, 44], [118, 148, 62], [134, 156, 74], [70, 110, 46], [176, 170, 78], [150, 128, 84],
                  [128, 104, 70], [104, 142, 60], [196, 176, 66], [88, 128, 70], [112, 138, 88]], np.float32)


def _terrain(f, seed, polys, villages, hero, roads, ponds, board):
    g = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); u = SIZE / N
    X = (xx + .5) * u - SIZE / 2; Y = (yy + .5) * u - SIZE / 2
    # parcels: BSP rectangles in a gently warped, rotated frame
    wx = (_noise(N, 7, g) - .5) * 46; wy = (_noise(N, 7, g) - .5) * 46; th = .22
    U = (X + wx) * math.cos(th) + (Y + wy) * math.sin(th); V = -(X + wx) * math.sin(th) + (Y + wy) * math.cos(th)
    rs = []; _bsp(-640, -640, 640, 640, g, rs)
    q = 3; lab = np.zeros((1280 * q, 1280 * q), np.int32)
    for i, r in enumerate(rs):
        a = [int((v + 640) * q) for v in r]; lab[a[1]:a[3], a[0]:a[2]] = i
    e = np.zeros(lab.shape, np.uint8); e[:, 1:] |= lab[:, 1:] != lab[:, :-1]; e[1:] |= lab[1:] != lab[:-1]
    bd = cv2.distanceTransform((1 - e).astype(np.uint8), cv2.DIST_L2, 5) / q
    mx, my = (U + 640) * q, (V + 640) * q
    L = cv2.remap(lab.astype(np.float32), mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT).astype(np.int32)
    B = cv2.remap(bd, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    n = len(rs); kind = g.integers(0, len(CROPS), n); col = CROPS[kind] * g.uniform(.86, 1.12, (n, 1)) + g.uniform(-7, 7, (n, 3))
    ang = np.where(g.random(n) < .5, 0, math.pi / 2) + g.normal(0, .03, n); fr = g.uniform(1.5, 2.6, n); am = g.uniform(0, .09, n) * (g.random(n) < .7)
    ch = g.uniform(.15, 1.5, n)
    s = np.sin((U * np.cos(ang)[L].astype(np.float32) + V * np.sin(ang)[L].astype(np.float32)) * fr[L].astype(np.float32))
    n1, n2, n3 = _noise(N, 60, g), _noise(N, 420, g), g.random((N, N), dtype=np.float32)
    alb = col.astype(np.float32)[L]
    alb *= (1 + am.astype(np.float32)[L] * s + .30 * (n1 - .5) + .22 * (n2 - .5) + .16 * (n3 - .5))[..., None]
    d = ch.astype(np.float32)[L] * (.75 + .25 * s + .4 * (n2 - .5)) + .25 * n3
    if hero is not None:                                    # the jute field: one tall, bright, neatly rowed crop
        m = np.zeros((N, N), np.uint8); cv2.fillPoly(m, [np.round(px(polys[hero - 1]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        a = np.radians(17); rw = np.sin((X * math.cos(a) + Y * math.sin(a)) * 1.55); k = (m / 255.0).astype(np.float32)
        hc = np.stack([98 + 26 * rw, 158 + 26 * rw, 48 + 10 * rw], -1) * (1 + .34 * (n1 - .5) + .3 * (n2 - .5) + .28 * (n3 - .5))[..., None]
        alb = alb * (1 - k[..., None]) + hc * k[..., None]; d = d * (1 - k) + (2.0 + .95 * rw + .8 * n3) * k; B = np.where(k > .5, 9, B)
    bund = np.clip(1.5 - B / .9, 0, 1); alb = alb * (1 - bund[..., None]) + np.array([150, 134, 92], np.float32) * (.8 + .4 * n2)[..., None] * bund[..., None]
    d = d * (1 - bund) + .7 * bund
    # dirt roads
    rm = np.zeros((N, N), np.uint8)
    for pts, w in roads:
        cv2.polylines(rm, [np.round(px(pts) * 16).astype(np.int32)], False, 255, int(w / u), cv2.LINE_AA, 4)
    k = cv2.GaussianBlur(rm, (0, 0), 4).astype(np.float32) / 255; alb = alb * (1 - k[..., None]) + np.array([188, 164, 122], np.float32) * (.84 + .3 * n2)[..., None] * k[..., None]; d *= 1 - k
    # ponds
    for cx, cy, r in ponds:
        pm = np.zeros((N, N), np.uint8); cv2.fillPoly(pm, [np.round(px(blob(r, int(abs(cx * 7 + cy)), .14, cx=cx, cy=cy)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        k = cv2.GaussianBlur(pm, (0, 0), 3).astype(np.float32) / 255; alb = alb * (1 - k[..., None]) + np.array([52, 92, 98], np.float32) * k[..., None]; d *= 1 - k; rm |= pm
    zb = np.zeros((N, N), np.uint8)
    for p in polys:
        cv2.polylines(zb, [np.round(px(p)).astype(np.int32)], True, 255, int(5 / u))
    free = (rm < 20) & (zb == 0)
    if hero is not None:
        free &= m < 20
    # houses with gabled tin roofs, in clusters
    roofs = [(176, 184, 192), (150, 160, 170), (164, 82, 58), (186, 104, 70), (92, 126, 158), (198, 200, 200)]
    done = []
    for cx, cy, cnt, sp in villages:
        for _ in range(cnt * 6):
            if cnt <= 0:
                break
            x, y = cx + g.normal(0, sp), cy + g.normal(0, sp); w, h = g.uniform(6, 8.5), g.uniform(4, 5.4); a = .22 + g.choice([0, math.pi / 2]) + g.normal(0, .12)
            i, j = int((x / SIZE + .5) * N), int((y / SIZE + .5) * N)
            if not (90 < i < N - 90 and 90 < j < N - 90) or not free[j, i] or any(math.hypot(x - p, y - r) < 17 for p, r in done):
                continue
            done.append((x, y)); cnt -= 1; R = 60; sl = np.s_[j - R:j + R, i - R:i + R]
            p = (X[sl] - x) * math.cos(a) + (Y[sl] - y) * math.sin(a); r = -(X[sl] - x) * math.sin(a) + (Y[sl] - y) * math.cos(a)
            yard = np.clip(1.25 - np.maximum(np.abs(p) / (w + 5), np.abs(r) / (h + 5)), 0, .25) * 4
            alb[sl] = alb[sl] * (1 - yard[..., None]) + np.array([176, 150, 112], np.float32) * yard[..., None]; d[sl] *= 1 - yard
            ins = (np.abs(p) < w) & (np.abs(r) < h); z = 5.2 + 3.0 * (1 - np.abs(r) / h); c = np.array(roofs[g.integers(len(roofs))], np.float32)
            d[sl] = np.where(ins, z, d[sl]); alb[sl] = np.where(ins[..., None], c * (.94 + .07 * np.sign(np.sin(p * 5)))[..., None], alb[sl])
            free[j - 40:j + 40, i - 40:i + 40] = False
    # trees: rounded canopies with leafy noise, along field edges and around houses
    cand = [(g.uniform(-396, 396), g.uniform(-396, 396)) for _ in range(9000)]; keep = []
    for x, y in cand:
        i, j = int((x / SIZE + .5) * N), int((y / SIZE + .5) * N)
        nh = min((math.hypot(x - p, y - r) for p, r in done), default=999)
        if free[j, i] and (B[j, i] < 1.6 and g.random() < .50 or nh < 26 and g.random() < .8):
            keep.append((x, y))
    for p, r in done:
        keep += [(p + g.normal(0, 14), r + g.normal(0, 14)) for _ in range(3)]
    for x, y in keep:
        i, j = int((x / SIZE + .5) * N), int((y / SIZE + .5) * N); r = g.uniform(2.6, 6.2); R = int(r / u) + 3
        if not (R < i < N - R and R < j < N - R) or not free[j, i]:
            continue
        sl = np.s_[j - R:j + R, i - R:i + R]; dx, dy = X[sl] - x, Y[sl] - y; aa = np.arctan2(dy, dx); rr = np.hypot(dx, dy) / (r * (1 + .10 * np.sin(aa * 5 + i) + .07 * np.sin(aa * 9 + j)))
        nz = n2[sl] * .6 + n3[sl] * .4; z = np.sqrt(np.clip(1 - rr * rr, 0, 1)) * r * .9 + r * .35 + (nz - .5) * 2.4
        ins = (rr < 1) & (z > d[sl]); c = np.array([[54, 92, 36], [66, 106, 40], [46, 80, 38], [84, 116, 46]][g.integers(4)], np.float32)
        d[sl] = np.where(ins, np.clip(z, 0, 21), d[sl]); alb[sl] = np.where(ins[..., None], c * (.62 + .75 * nz)[..., None], alb[sl])
    if board is not None:
        board(X, Y, alb, d, n2, n3)
    np.clip(alb, 0, 255, out=alb); d = np.clip(d, 0, 21)
    lo = cv2.resize(d, (1024, 1024), interpolation=cv2.INTER_AREA)
    ao = np.ones_like(lo)
    for sg in (2, 5, 11):
        ao -= np.clip(cv2.GaussianBlur(lo, (0, 0), sg) - lo, 0, 4) * .10
    ao = cv2.resize(np.clip(ao, .35, 1), (N, N)); ao *= np.clip(1 - np.clip(cv2.GaussianBlur(d, (0, 0), 4) - d, 0, 3) * .14, .5, 1)
    sd = []
    for p in list(polys) + [None] * (3 - len(polys)):
        if p is None:
            sd.append(np.full((SN, SN), 1e3, np.float32)); continue
        q = 2; mm = np.zeros((SN * q, SN * q), np.uint8); cv2.fillPoly(mm, [np.round(px(p, SN * q)).astype(np.int32)], 255)
        a = cv2.distanceTransform(mm, cv2.DIST_L2, 5); b = cv2.distanceTransform(255 - mm, cv2.DIST_L2, 5)
        s = cv2.resize(cv2.GaussianBlur(b - a, (0, 0), 2), (SN, SN), interpolation=cv2.INTER_AREA) * SIZE / (SN * q); sd.append(s.astype(np.float32))
    np.savez(f, d=(d * 12).astype(np.uint8), ao=(ao * 255).astype(np.uint8), alb=alb.astype(np.uint8), sd=np.stack(sd))


def cam(tx, ty, tz, dist, pitch, yaw, W, H, fov=42, cx=.5, cy=.5):
    """look at (tx, ty, tz) from `dist` away; pitch 90 = straight down, yaw turns round the target; fov = of the shorter side"""
    p, a = math.radians(pitch), math.radians(yaw)
    back = np.array([math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p)])
    fwd = -back; right = np.array([math.cos(a), -math.sin(a), 0.0]); up = np.cross(fwd, right); up = up if up[2] >= 0 or pitch > 89 else -up
    pos = np.array([tx, ty, tz]) + back * dist; f = min(W, H) / 2 / math.tan(math.radians(fov / 2))
    return np.concatenate([pos, fwd, right, up, [f, cx * W, cy * H]]).astype(np.float32)


def project(c, x, y, z):
    v = np.array([x, y, z]) - c[:3]; w = float(v @ c[3:6])
    if w < 1:
        return -9999, -9999, -1
    return float(c[13] + c[12] * (v @ c[6:9]) / w), float(c[14] - c[12] * (v @ c[9:12]) / w), w


DAY = (3.0, 2.55, 1.85, .38, .50, .72)


class Fields:
    def __init__(self, lib, z):
        self.lib = lib; self.d, self.ao, a, self.sd = z["d"], z["ao"], z["alb"], z["sd"]
        # albedo is stored as sqrt(linear)-like values, so mips average well enough in 8 bit
        self.mips = [np.ascontiguousarray(a)]
        while len(self.mips) < 6:
            self.mips.append(cv2.resize(self.mips[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        k = N // TN; self.base_alb = self.mips
        dp = np.pad(self.d, 1, mode="edge")
        self.tmax = np.stack([dp[1 + a:N + 1 + a, 1 + b:N + 1 + b].reshape(TN, k, TN, k).max((1, 3)) for a in (-1, 0, 1) for b in (-1, 0, 1)]).max(0)
        zn = np.where(self.sd[0] > 0, 0, np.where(self.sd[1] > 0, 1, np.where(self.sd[2] > 0, 2, 3))).astype(np.uint8); k = SN // TN
        bits = (1 << zn).astype(np.uint8); bp = np.pad(bits, 1, mode="edge"); tz = np.zeros((TN, TN), np.uint8)
        for a in (0, 1, 2):
            for b in (0, 1, 2):
                tz |= np.bitwise_or.reduce(np.bitwise_or.reduce(bp[a:SN + a, b:SN + b].reshape(TN, k, TN, k), axis=1), axis=2)
        self.tz = tz
        w = _W(N, SN, TN, 6, SIZE, self.d.ctypes.data, self.ao.ctypes.data)
        for i, m in enumerate(self.mips):
            w.alb[i] = m.ctypes.data
        for i in range(3):
            w.sdf[i] = self.sd[i].ctypes.data
        w.tmax, w.tzone = self.tmax.ctypes.data, tz.ctypes.data; self.w = w

    def render(self, c, W, H, h=(0, 0, 0, 0), tint=None, rim=None, sun=(-.52, .42, .74), light=DAY, spp=2):
        f = lambda a: np.ascontiguousarray(a, np.float32)            # noqa: E731
        s = np.array(sun, float); s /= np.linalg.norm(s); out = np.empty((H, W, 3), np.uint8)
        a = [f(h), f(np.zeros((4, 4)) if tint is None else tint), f(np.zeros((3, 4)) if rim is None else rim), f(c), f(s), f(light)]
        self.lib.render(ctypes.byref(self.w), *[v.ctypes.data_as(ctypes.c_void_p) for v in a], W, H, spp, out.ctypes.data_as(ctypes.c_void_p))
        return out


def build(cache, name, polys, seed=3, villages=(), hero=None, roads=(), ponds=(), board=None):
    os.makedirs(cache, exist_ok=True)
    lock = open(os.path.join(cache, "fields.lock"), "w"); fcntl.flock(lock, fcntl.LOCK_EX)
    lib = _lib(cache); f = os.path.join(cache, f"fields_{name}.npz")
    if not os.path.exists(f):
        _terrain(f + ".tmp.npz", seed, polys, villages, hero, roads, ponds, board); os.replace(f + ".tmp.npz", f)
    lock.close()
    return Fields(lib, np.load(f))
