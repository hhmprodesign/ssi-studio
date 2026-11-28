"""Tiny 3D renderer for the Pamban Bridge episode (painter's algorithm, flat-shaded polygons, haze, water
reflection). World units = metres. x along the bridge (towards Rameswaram), y up (sea level = 0), z towards the
viewer side. Draws at 2× and downsamples for smooth edges.

Main entry: render(cam, state) → RGBA 1080×1920 (sky + sea + reflection + bridge + train + ship).
state = dict(lift=0..17 m, train_x=None|x, ship_z=None|z, old=False|angle_deg, t=seconds)."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import vfx3d as vx

W, H = 1080, 1920
SS = 2
SUN = np.array([0.45, 0.75, 0.48]); SUN /= np.linalg.norm(SUN)
HAZE = np.array([206, 226, 240], float)
SKY_TOP, SKY_HOR = np.array((36, 104, 196), float), np.array((206, 228, 244), float)
SEA_FAR, SEA_NEAR = np.array((120, 186, 205), float), np.array((14, 92, 128), float)

STEEL = (236, 239, 244); STEEL_DK = (150, 160, 176); CONC = (182, 184, 186); GIRDER = (96, 108, 124)
ORANGE = (250, 150, 40); BLUE = (40, 96, 178)


# ── camera ──────────────────────────────────────────────────────────────
class Cam:
    def __init__(self, pos, target, fov=52):
        self.p = np.array(pos, float); tg = np.array(target, float)
        f = tg - self.p; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 1, 0]); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fpx = (H * SS / 2) / math.tan(math.radians(fov) / 2)

    def proj(self, pts):
        d = pts - self.p
        xc, yc, zc = d @ self.r, d @ self.u, d @ self.f
        zc_safe = np.maximum(zc, 0.05)
        return np.stack([W * SS / 2 + self.fpx * xc / zc_safe, H * SS / 2 - self.fpx * yc / zc_safe], 1), zc

    def horizon_y(self):
        fl = np.array([self.f[0], 0, self.f[2]]); fl /= np.linalg.norm(fl)
        pt = self.p + fl * 20000; pt[1] = 0
        sc, _ = self.proj(pt[None])
        return sc[0, 1] / SS


# ── geometry helpers (faces = (points Nx3, colour, outward normal or None)) ──
def box(x0, x1, y0, y1, z0, z1, col, faces, top=None, skip=()):
    P = np.array
    quads = {
        "+y": (P([[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]]), (0, 1, 0)),
        "-y": (P([[x0, y0, z1], [x1, y0, z1], [x1, y0, z0], [x0, y0, z0]]), (0, -1, 0)),
        "+x": (P([[x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0]]), (1, 0, 0)),
        "-x": (P([[x0, y0, z1], [x0, y0, z0], [x0, y1, z0], [x0, y1, z1]]), (-1, 0, 0)),
        "+z": (P([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]), (0, 0, 1)),
        "-z": (P([[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]]), (0, 0, -1)),
    }
    for k, (q, n) in quads.items():
        if k in skip:
            continue
        faces.append((q.astype(float), top if (k == "+y" and top) else col, np.array(n, float)))


def beam(a, b, th, col, faces):
    """Square beam from a to b (thickness th)."""
    a, b = np.array(a, float), np.array(b, float)
    ax = b - a; L = np.linalg.norm(ax)
    if L < 1e-6:
        return
    ax /= L
    ref = np.array([0, 1, 0]) if abs(ax[1]) < 0.9 else np.array([1, 0, 0])
    s1 = np.cross(ax, ref); s1 /= np.linalg.norm(s1); s2 = np.cross(ax, s1)
    h = th / 2
    c = [(-h, -h), (h, -h), (h, h), (-h, h)]
    ring_a = [a + s1 * u + s2 * v for u, v in c]; ring_b = [b + s1 * u + s2 * v for u, v in c]
    for i in range(4):
        j = (i + 1) % 4
        q = np.array([ring_a[i], ring_a[j], ring_b[j], ring_b[i]])
        mid = (s1 * (c[i][0] + c[j][0]) + s2 * (c[i][1] + c[j][1])) / 2
        faces.append((q, col, mid / np.linalg.norm(mid)))


def prism(poly_xz, y0, y1, col, faces, top=None):
    """Vertical extrusion of a convex polygon in the x-z plane (counter-clockwise seen from above)."""
    pts = [np.array(p, float) for p in poly_xz]; n = len(pts)
    cen = np.mean(pts, 0)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        q = np.array([[a[0], y0, a[1]], [b[0], y0, b[1]], [b[0], y1, b[1]], [a[0], y1, a[1]]])
        e = b - a; nrm = np.array([e[1], 0, -e[0]]); nrm /= np.linalg.norm(nrm)
        if np.dot(nrm[[0, 2]], (a + b) / 2 - cen) < 0:
            nrm = -nrm
        faces.append((q, col, nrm))
    faces.append((np.array([[p[0], y1, p[1]] for p in pts]), top or col, np.array([0, 1., 0])))


# ── the new bridge ──────────────────────────────────────────────────────
SPAN_HALF = 36.25; TOWER_X = SPAN_HALF + 3.2; DECK_Y = 8.0; GIRDER_D = 2.6


@lru_cache(4)
def approach(n=22):
    f = []
    for side in (-1, 1):
        x = side * (TOWER_X + 3.0)
        for k in range(n):
            x2 = x + side * 18.3
            a, b = sorted((x, x2))
            box(a, b, DECK_Y - GIRDER_D, DECK_Y, -3.3, 3.3, CONC, f, top=(120, 112, 104))
            box(a, b, DECK_Y, DECK_Y + 0.9, 3.0, 3.3, CONC, f)                  # parapets
            box(a, b, DECK_Y, DECK_Y + 0.9, -3.3, -3.0, CONC, f)
            box(a, b, DECK_Y - 0.35, DECK_Y - 0.05, 3.3, 3.45, ORANGE, f)       # orange edge line
            px = x2
            box(px - 1.1, px + 1.1, 0, DECK_Y - GIRDER_D, -2.4, 2.4, (170, 172, 174), f)
            box(px - 1.4, px + 1.4, DECK_Y - GIRDER_D - 0.8, DECK_Y - GIRDER_D, -3.3, 3.3, (176, 178, 180), f)
            x = x2
    return f


def tower(cx, lift, f):
    for z in (-4.6, 4.6):
        box(cx - 1.6, cx + 1.6, 0, 37, z - 1.2, z + 1.2, STEEL, f)
        cw_y = 31 - lift                                                     # counterweight drops as span rises
        box(cx - 1.4, cx + 1.4, cw_y, cw_y + 5, z + (1.25 if z > 0 else -3.25), z + (3.25 if z > 0 else -1.25), (70, 78, 92), f)
    for y in (12, 24):
        box(cx - 0.8, cx + 0.8, y, y + 1.2, -3.4, 3.4, STEEL, f)
    box(cx - 4.2, cx + 4.2, 37, 43, -6.6, 6.6, (244, 246, 250), f)          # machine room
    box(cx - 4.25, cx + 4.25, 39.2, 40.4, -6.65, 6.65, BLUE, f)
    box(cx - 1.4, cx + 1.4, 0, 3, -6.2, 6.2, (170, 172, 174), f)            # foundation


def lift_span(h, f):
    y0 = DECK_Y - GIRDER_D + h; yd = DECK_Y + h
    box(-SPAN_HALF, SPAN_HALF, y0, yd, -3.4, 3.4, GIRDER, f, top=(110, 104, 98))
    box(-SPAN_HALF, SPAN_HALF, yd - 0.35, yd - 0.05, 3.4, 3.55, ORANGE, f)
    box(-SPAN_HALF, SPAN_HALF, yd - 0.35, yd - 0.05, -3.55, -3.4, ORANGE, f)
    n = 10
    xs = np.linspace(-SPAN_HALF, SPAN_HALF, n + 1)
    top = lambda x: yd + 2.5 + 9.5 * math.cos(math.pi * x / (2 * SPAN_HALF)) ** 0.9
    for z in (-3.4, 3.4):
        for i in range(n):
            beam((xs[i], top(xs[i]), z), (xs[i + 1], top(xs[i + 1]), z), 0.95, STEEL, f)
        for i in range(n + 1):
            beam((xs[i], yd, z), (xs[i], top(xs[i]), z), 0.55, STEEL, f)
        for i in range(n):
            a, b = (xs[i], yd, z), (xs[i + 1], top(xs[i + 1]), z)
            if i >= n / 2:
                a, b = (xs[i + 1], yd, z), (xs[i], top(xs[i]), z)
            beam(a, b, 0.42, STEEL_DK, f)
    for i in range(1, n):
        beam((xs[i], top(xs[i]), -3.4), (xs[i], top(xs[i]), 3.4), 0.45, STEEL_DK, f)


def train(x0, f, n=5):
    for k in range(n):
        a = x0 - k * 22.5; b = a - 21.5
        box(b, a, DECK_Y + 0.6, DECK_Y + 4.4, -1.6, 1.6, (30, 70, 150), f, top=(170, 176, 186))
        box(b + 0.5, a - 0.5, DECK_Y + 2.6, DECK_Y + 3.4, -1.65, 1.65, (20, 28, 44), f)    # windows band
        box(b, a, DECK_Y + 1.3, DECK_Y + 1.8, -1.62, 1.62, (250, 160, 40), f)              # livery stripe
        if k == 0:   # nose
            prism([(a, -1.6), (a + 3.5, -0.9), (a + 3.5, 0.9), (a, 1.6)], DECK_Y + 0.6, DECK_Y + 3.6, (30, 70, 150), f)


def ship(zc, f):
    """Patrol ship sailing along +z (towards the viewer) through the channel at x≈0. Bow at larger z."""
    L, B = 46, 8.6
    z0 = zc - L / 2
    hull = [(-B / 2, z0), (B / 2, z0), (B / 2, z0 + L * 0.7), (0, z0 + L), (-B / 2, z0 + L * 0.7)]
    hull_ccw = hull[::-1]
    prism(hull_ccw, -0.5, 1.2, (190, 40, 40), f)
    prism(hull_ccw, 1.2, 5.2, (244, 246, 250), f, top=(150, 156, 160))
    box(-3.2, 3.2, 5.2, 9.0, z0 + 10, z0 + 28, (240, 242, 246), f)
    box(-3.25, 3.25, 7.4, 8.4, z0 + 10.5, z0 + 27.5, (36, 52, 78), f)                         # windows
    box(-2.6, 2.6, 9.0, 11.8, z0 + 18, z0 + 27, (236, 240, 244), f)
    box(-2.65, 2.65, 10.6, 11.4, z0 + 18.5, z0 + 26.5, (36, 52, 78), f)
    beam((0, 11.8, z0 + 22), (0, 17.5, z0 + 22), 0.4, (210, 214, 220), f)
    beam((-2.2, 16, z0 + 22), (2.2, 16, z0 + 22), 0.25, (210, 214, 220), f)
    box(-1.0, 1.0, 5.2, 6.4, z0 + 34, z0 + 36, (90, 96, 104), f)                               # bow gun mount


# ── the old (1914) Scherzer bridge ──────────────────────────────────────
OLD_DECK = 6.0


def old_bridge(angle, f):
    """Two leaves, each 32 m, rolling up about their outer ends (approximated by rotation)."""
    for side in (-1, 1):
        x = side * 34.5
        for k in range(14):
            x2 = x + side * 12.2
            a, b = sorted((x, x2))
            box(a, b, OLD_DECK - 1.6, OLD_DECK, -2.4, 2.4, (120, 124, 128), f, top=(96, 90, 84))
            box(x2 - 0.7, x2 + 0.7, 0, OLD_DECK - 1.6, -2.0, 2.0, (150, 146, 140), f)
            x = x2
        px = side * 34.5
        box(px - 3, px + 3, 0, OLD_DECK - 1.6, -3, 3, (150, 146, 140), f)
        th = math.radians(angle)
        # leaf as rotated beams (simpler than rotating boxes)
        L = 32.5
        tip = np.array([px - side * L * math.cos(th), OLD_DECK + L * math.sin(th)])
        base = np.array([px, OLD_DECK])
        d = (tip - base) / L; nrm = np.array([-d[1], d[0]]) * (-side)
        if nrm[1] < 0:
            nrm = -nrm
        for z in (-2.2, 2.2):
            p = lambda u, v: (base[0] + d[0] * u + nrm[0] * v, base[1] + d[1] * u + nrm[1] * v, z)
            beam(p(0, 0), p(L, 0), 0.9, (198, 202, 208), f)
            beam(p(0, 4.5), p(L - 4, 1.2), 0.8, (198, 202, 208), f)
            for u in np.linspace(2, L - 4, 7):
                hh = 4.5 - 3.3 * (u / (L - 4))
                beam(p(u, 0), p(u, hh), 0.45, (170, 176, 184), f)
                beam(p(u, 0), p(min(u + 4, L - 4), 4.5 - 3.3 * (min(u + 4, L - 4) / (L - 4))), 0.35, (160, 166, 174), f)
        for u in np.linspace(0, L, 6):
            p0 = (base[0] + d[0] * u, base[1] + d[1] * u, -2.2); p1 = (p0[0], p0[1], 2.2)
            beam(p0, p1, 0.4, (160, 166, 174), f)
        # counterweight above the rolling segment
        cb = (px + side * 4, OLD_DECK + 2)
        box(cb[0] - 2.5, cb[0] + 2.5, cb[1] + 4 * math.sin(th) * 0.4, cb[1] + 5 + 4 * math.sin(th) * 0.4, -2.6, 2.6, (88, 92, 98), f)


# ── rendering ───────────────────────────────────────────────────────────
def shade(col, n, centre, cam):
    c = np.array(col, float)
    lam = max(0.0, float(n @ SUN))
    v = cam.p - centre; dist = np.linalg.norm(v); v /= dist
    hv = SUN + v; hv /= np.linalg.norm(hv)
    spec = max(0.0, float(n @ hv)) ** 28 * 0.35
    sky = 0.5 + 0.5 * n[1]
    out = c * (0.38 + 0.18 * sky + 0.62 * lam) + 255 * spec
    fog = 1 - math.exp(-dist / 900)
    out = out * (1 - fog) + HAZE * fog
    return tuple(int(x) for x in np.clip(out, 0, 255))


def draw_faces(faces, cam, cull=True, mirror=False):
    lay = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    items = []
    for pts, col, n in faces:
        if mirror:
            pts = pts * np.array([1, -1, 1]); n = n * np.array([1, -1, 1])
        cen = pts.mean(0)
        if cull and n @ (cam.p - cen) <= 0:
            continue
        sc, zc = cam.proj(pts)
        if zc.min() < 0.5 or zc.max() > 4000:
            continue
        if sc[:, 0].max() < -200 or sc[:, 0].min() > W * SS + 200 or sc[:, 1].max() < -200 or sc[:, 1].min() > H * SS + 200:
            continue
        items.append((zc.mean(), [tuple(p) for p in sc], shade(col, n, cen, cam)))
    items.sort(key=lambda it: -it[0])
    for _, poly, c in items:
        d.polygon(poly, fill=c + (255,))
    return lay


@lru_cache(4)
def clouds_tex(seed):
    return vx.cloud_tex(seed, 1100, 360, "white", 0.85)


def backdrop(cam, t):
    hy = cam.horizon_y()
    k = np.clip(np.arange(H, dtype=np.float32) / max(hy, 1), 0, 1)[:, None]
    sky = SKY_TOP * (1 - k ** 0.8) + SKY_HOR * k ** 0.8
    q = np.clip((np.arange(H, dtype=np.float32) - hy) / max(H - hy, 1), 0, 1)[:, None] ** 0.6
    sea = SEA_FAR * (1 - q) + SEA_NEAR * q
    rows = np.where((np.arange(H) < hy)[:, None], sky, sea)
    img = Image.fromarray(np.repeat(rows[:, None, :], W, 1).astype(np.uint8)).convert("RGBA")
    yaw = math.degrees(math.atan2(cam.f[0], cam.f[2]))
    for seed, ang, dy, sc in ((3, -175, -420, 1.0), (4, -150, -300, 0.8), (5, -125, -470, 1.1), (6, -100, -340, 0.9), (7, -200, -360, 0.9)):
        x = W / 2 + (((ang - yaw + 180) % 360) - 180) * 26 - t * 6
        cl = clouds_tex(seed)
        cw = cl.resize((int(cl.width * sc), int(cl.height * sc)), Image.BILINEAR)
        ca = np.asarray(cw).copy(); ca[..., 3] = (ca[..., 3] * 0.55).astype(np.uint8)
        ca[..., :3] = np.clip(ca[..., :3].astype(np.int16) + 30, 0, 255).astype(np.uint8)
        img.alpha_composite(Image.fromarray(ca, "RGBA"), (int(x - cw.width / 2), int(hy + dy - 120 - cw.height / 2)))
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sun).ellipse((760, hy - 1000, 1240, hy - 520), fill=(255, 248, 225, 150))
    img.alpha_composite(sun.filter(ImageFilter.GaussianBlur(90)))
    # distant shore haze line
    shore = Image.new("RGBA", (W, 60), (0, 0, 0, 0)); sd = ImageDraw.Draw(shore)
    rng = np.random.default_rng(int(yaw) % 7)
    for x in range(-20, W + 20, 16):
        sd.ellipse((x - 14, 30 - rng.uniform(4, 18), x + 26, 60), fill=(120, 156, 150, 120))
    img.alpha_composite(shore.filter(ImageFilter.GaussianBlur(3)), (0, int(hy) - 52))
    return img, hy


def waves(img, hy, t, cam):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(9)
    for i in range(260):
        z = rng.uniform(0, 1) ** 1.7
        y = hy + 4 + z * (H - hy)
        x = (rng.uniform(-200, W + 200) - t * (10 + 40 * z) + cam.p[0] * 3 * z) % (W + 400) - 200
        ln = 8 + 90 * z * rng.uniform(0.4, 1.2)
        tw = 0.5 + 0.5 * math.sin(t * rng.uniform(2, 5) + i)
        d.line((x, y, x + ln, y), fill=(255, 255, 255, int(110 * tw * (0.3 + z))), width=max(1, int(1 + 3 * z)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))


def foam(img, cam, pts, t, strength=1.0):
    lay = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if not pts:
        return
    sc, zc = cam.proj(np.array(pts, float))
    for (x, y), z in zip(sc, zc):
        if z < 1:
            continue
        r = 2.2 * cam.fpx / z
        a = int(140 * strength * (0.7 + 0.3 * math.sin(t * 4 + x)))
        d.ellipse((x - r * 1.6, y - r * 0.35, x + r * 1.6, y + r * 0.35), fill=(255, 255, 255, a))
    img.alpha_composite(lay.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2)))


def wake(cam, zc, f):
    """Flat white V behind the ship (stern at zc-23), slightly above the water."""
    s = zc - 23
    f.append((np.array([[-4.3, 0.05, s + 2], [4.3, 0.05, s + 2], [14, 0.05, s - 60], [-14, 0.05, s - 60]]), (240, 246, 248), np.array([0, 1., 0])))


def render(cam, st):
    t = st.get("t", 0)
    img, hy = backdrop(cam, t)
    faces = []
    if st.get("old") is not None:
        old_bridge(st["old"], faces)
    else:
        faces += approach()
        tower(-TOWER_X, st.get("lift", 0), faces); tower(TOWER_X, st.get("lift", 0), faces)
        lift_span(st.get("lift", 0), faces)
        if st.get("train_x") is not None:
            train(st["train_x"], faces)
    wake_faces = []
    if st.get("ship_z") is not None:
        ship(st["ship_z"], faces); wake(cam, st["ship_z"], wake_faces)
    # reflection (mirrored scene, blurred, faded)
    refl = draw_faces(faces, cam, cull=False, mirror=True).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    ra = np.asarray(refl).copy()
    ra[..., 3] = (ra[..., 3] * 0.42).astype(np.uint8); ra[..., :3] = (ra[..., :3] * 0.85).astype(np.uint8)
    rr = Image.fromarray(ra, "RGBA")
    off = (np.sin(np.arange(H) / 7 + t * 5) * 5).astype(int)
    ra2 = np.asarray(rr).copy()
    for r in range(int(hy), H):
        ra2[r] = np.roll(ra2[r], off[r], axis=0)
    ra2[: int(hy)] = 0
    img.alpha_composite(Image.fromarray(ra2, "RGBA"))
    waves(img, hy, t, cam)
    if wake_faces:
        wl = draw_faces(wake_faces, cam, cull=False).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        wa = np.asarray(wl).copy(); wa[..., 3] = (wa[..., 3] * 0.55).astype(np.uint8)
        img.alpha_composite(Image.fromarray(wa, "RGBA"))
    piers = [(TOWER_X * s, 0, z) for s in (-1, 1) for z in (-4.6, 4.6)] if st.get("old") is None else []
    if st.get("ship_z") is not None:
        piers += [(0, 0, st["ship_z"] + 21)]
    foam(img, cam, piers, t, 0.8)
    img.alpha_composite(draw_faces(faces, cam).resize((W, H), Image.LANCZOS))
    return img
