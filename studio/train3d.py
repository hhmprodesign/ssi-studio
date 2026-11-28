"""Tiny 3D for the Saryu-Kamala episode (painter's algorithm, flat-shaded polygons, haze) — same approach as the
Pamban scene3d. Two uses:
  1. track_scene(cam, t, head_x)  → golden-hour countryside: fields, ballast, rails, sleepers, OHE masts, LHB-style rake.
  2. Map3D: a tilted 3D map. The flat map texture lies on the ground plane (y = 0, x = texture px, z = texture px);
     a real perspective camera looks down at it (no squeezing — far parts are simply further away), and the train
     is built from 3D boxes that follow the route, coach by coach, round the curves.
World y is up. Draws at 2× and downsamples."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import os as _os
W, H, SS = (1920, 1080, 2) if _os.environ.get("STUDIO_ASPECT") == "16:9" else (1080, 1920, 2)
SUN = np.array([-0.5, 0.62, 0.6]); SUN /= np.linalg.norm(SUN)

# LHB-style livery (illustrative, not the actual rake colours)
BODY = (196, 52, 42); ROOF = (150, 150, 156); BAND = (34, 38, 52); STRIPE = (236, 220, 180); UNDER = (40, 42, 50)
LOCO = (236, 236, 230)


class Cam:
    def __init__(self, pos, target, fov=52):
        self.p = np.array(pos, float); tg = np.array(target, float)
        f = tg - self.p; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 1, 0]); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fpx = (H * SS / 2) / math.tan(math.radians(fov) / 2)

    def proj(self, pts):
        d = np.atleast_2d(pts) - self.p
        xc, yc, zc = d @ self.r, d @ self.u, d @ self.f
        zs = np.maximum(zc, 0.05)
        return np.stack([W * SS / 2 + self.fpx * xc / zs, H * SS / 2 - self.fpx * yc / zs], 1), zc

    def screen(self, p):
        s, z = self.proj(np.array(p, float))
        return s[0, 0] / SS, s[0, 1] / SS, z[0]

    def ray_ground(self, sx, sy):
        """World point on y=0 seen at screen pixel (sx, sy) (1× pixels)."""
        x = (sx * SS - W * SS / 2) / self.fpx; y = -(sy * SS - H * SS / 2) / self.fpx
        d = self.f + self.r * x + self.u * y
        if d[1] >= -1e-4:
            d = d.copy(); d[1] = -1e-4
        k = -self.p[1] / d[1]
        return self.p + d * k


# ── geometry ────────────────────────────────────────────────────────────
def _quad(a, b, c, d, col, n, faces, bias=0.0):
    faces.append((np.array([a, b, c, d], float), col, np.array(n, float), bias))


def obox(cx, cz, yaw, L, Wd, y0, y1, col, faces, top=None, off=0.0, skip_ends=False, bias=0.0, sides_only=False):
    """Box of length L (along yaw), width Wd, from y0 to y1, centred at (cx, cz) + off along its side axis."""
    ax = np.array([math.cos(yaw), 0, math.sin(yaw)]); sd = np.array([-math.sin(yaw), 0, math.cos(yaw)])
    c = np.array([cx, 0, cz]) + sd * off
    hl, hw = L / 2, Wd / 2
    def P(u, v, y):
        return c + ax * u + sd * v + np.array([0, y, 0])
    if not sides_only:
        _quad(P(-hl, -hw, y1), P(hl, -hw, y1), P(hl, hw, y1), P(-hl, hw, y1), top or col, (0, 1, 0), faces, bias)
    _quad(P(-hl, hw, y0), P(hl, hw, y0), P(hl, hw, y1), P(-hl, hw, y1), col, sd, faces, bias)
    _quad(P(hl, -hw, y0), P(-hl, -hw, y0), P(-hl, -hw, y1), P(hl, -hw, y1), col, -sd, faces, bias)
    if not skip_ends:
        _quad(P(hl, hw, y0), P(hl, -hw, y0), P(hl, -hw, y1), P(hl, hw, y1), col, ax, faces, bias)
        _quad(P(-hl, -hw, y0), P(-hl, hw, y0), P(-hl, hw, y1), P(-hl, -hw, y1), col, -ax, faces, bias)


def coach(cx, cz, yaw, s, faces, loco=False, lead=False):
    """One LHB-style coach (or the loco) centred at (cx, cz), heading yaw; s = metres → world units."""
    L, Wd = 23.5 * s, 3.2 * s
    obox(cx, cz, yaw, L * 0.9, Wd * 0.8, 0.0, 1.0 * s, UNDER, faces)                       # bogies / underframe
    body = LOCO if loco else BODY
    obox(cx, cz, yaw, L, Wd, 1.0 * s, 4.1 * s, body, faces, top=ROOF)
    obox(cx, cz, yaw, L * 0.96, Wd * 1.01, 2.55 * s, 3.25 * s, BAND, faces, skip_ends=True, bias=3.0 * s, sides_only=True)  # window band
    obox(cx, cz, yaw, L * 0.98, Wd * 1.02, 1.55 * s, 1.85 * s, STRIPE if not loco else (210, 50, 40), faces, skip_ends=True, bias=3.0 * s, sides_only=True)
    if lead:                                                                                # sloped cab nose
        ax = np.array([math.cos(yaw), 0, math.sin(yaw)]); sd = np.array([-math.sin(yaw), 0, math.cos(yaw)])
        c = np.array([cx, 0, cz]) + ax * (L / 2)
        hw = Wd / 2
        a1, a2 = c + sd * hw + [0, 4.1 * s, 0], c - sd * hw + [0, 4.1 * s, 0]
        b1, b2 = c + ax * 1.6 * s + sd * hw * 0.9 + [0, 2.6 * s, 0], c + ax * 1.6 * s - sd * hw * 0.9 + [0, 2.6 * s, 0]
        g1, g2 = c + ax * 1.8 * s + sd * hw * 0.9 + [0, 1.0 * s, 0], c + ax * 1.8 * s - sd * hw * 0.9 + [0, 1.0 * s, 0]
        nrm = ax * 0.8 + np.array([0, 0.6, 0])
        _quad(a2, a1, b1, b2, (30, 40, 70), nrm / np.linalg.norm(nrm), faces, 2.0 * s)              # windscreen
        _quad(b2, b1, g1, g2, (210, 50, 40), ax, faces)
        _quad(a1, c + sd * hw + [0, 1.0 * s, 0], g1, b1, LOCO, sd, faces)
        _quad(c - sd * hw + [0, 1.0 * s, 0], a2, b2, g2, LOCO, -sd, faces)


def shade(col, n, centre, cam, haze=(214, 190, 170), fog_d=2600.0, amb=0.42):
    c = np.array(col, float)
    lam = max(0.0, float(n @ SUN))
    v = cam.p - centre; dist = np.linalg.norm(v); v /= dist
    hv = SUN + v; hv /= np.linalg.norm(hv)
    spec = max(0.0, float(n @ hv)) ** 24 * 0.4
    sky = 0.5 + 0.5 * n[1]
    out = c * (amb + 0.15 * sky + 0.6 * lam) + np.array([255, 236, 200]) * spec
    fog = 1 - math.exp(-dist / fog_d)
    out = out * (1 - fog) + np.array(haze, float) * fog
    return tuple(int(x) for x in np.clip(out, 0, 255))


def draw_faces(faces, cam, shade_kw=None, cull=True):
    lay = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    items = []
    for pts, col, n, *rest in faces:
        bias = rest[0] if rest else 0.0
        cen = pts.mean(0)
        if cull and n @ (cam.p - cen) <= 0:
            continue
        sc, zc = cam.proj(pts)
        if zc.min() < 0.3:
            continue
        if sc[:, 0].max() < -300 or sc[:, 0].min() > W * SS + 300 or sc[:, 1].max() < -300 or sc[:, 1].min() > H * SS + 300:
            continue
        items.append((float(np.linalg.norm(cen - cam.p)) - bias, [tuple(p) for p in sc], shade(col, n, cen, cam, **(shade_kw or {}))))
    items.sort(key=lambda it: -it[0])
    for _, poly, c in items:
        d.polygon(poly, fill=c + (255,))
    return lay.resize((W, H), Image.LANCZOS)


# ── 1. golden-hour track scene (world units = metres, track along +x at z = 0) ──
SKY_TOP, SKY_HOR = np.array((40, 52, 120), float), np.array((255, 190, 120), float)
FIELD_FAR, FIELD_NEAR = np.array((196, 170, 120), float), np.array((70, 110, 50), float)


def _ground_backdrop(cam, t):
    hy = cam.screen(cam.p + np.array([cam.f[0], 0, cam.f[2]]) / np.hypot(cam.f[0], cam.f[2]) * 1e5 - [0, cam.p[1], 0])[1]
    rows = np.arange(H, dtype=np.float32)
    k = np.clip(rows / max(hy, 1), 0, 1)[:, None]
    sky = SKY_TOP * (1 - k ** 0.9) + SKY_HOR * k ** 0.9
    q = np.clip((rows - hy) / max(H - hy, 1), 0, 1)[:, None] ** 0.5
    gnd = FIELD_FAR * (1 - q) + FIELD_NEAR * q
    img = Image.fromarray(np.repeat(np.where((rows < hy)[:, None], sky, gnd)[:, None, :], W, 1).astype(np.uint8)).convert("RGBA")
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sun)
    sd.ellipse((W * 0.62 - 90, hy - 300, W * 0.62 + 90, hy - 120), fill=(255, 236, 190, 255))
    img.alpha_composite(sun.filter(ImageFilter.GaussianBlur(4)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W * 0.62 - 520, hy - 640, W * 0.62 + 520, hy + 200), fill=(255, 200, 130, 120))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120)))
    # far tree line
    tl = Image.new("RGBA", (W, 90), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
    rng = np.random.default_rng(2)
    for x in range(-30, W + 30, 18):
        r = rng.uniform(10, 26); td.ellipse((x - r, 70 - r * 1.6, x + r, 90), fill=(70, 70, 60, 210))
    img.alpha_composite(tl.filter(ImageFilter.GaussianBlur(1.5)), (0, int(hy) - 78))
    return img, hy


def _field_rows(img, cam, hy):
    """Crop rows: stripes on the ground that converge to the horizon (give depth + speed)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for z in list(range(-400, -12, 14)) + list(range(16, 400, 14)):
        a = cam.screen((cam.p[0] - 50, 0, z)); b = cam.screen((cam.p[0] + 3000, 0, z))
        if a[2] > 0.5 and b[2] > 0.5:
            d.line((a[0], a[1], b[0], b[1]), fill=(40, 70, 30, 60), width=2)
    img.alpha_composite(lay)


def track_scene(cam, t, head_x, n_cars=10, speed=0.0):
    img, hy = _ground_backdrop(cam, t)
    _field_rows(img, cam, hy)
    flat = []
    x0, x1 = cam.p[0] - 400, cam.p[0] + 2500
    _quad((x0, 0.02, -3.2), (x1, 0.02, -3.2), (x1, 0.02, 3.2), (x0, 0.02, 3.2), (130, 118, 104), (0, 1, 0), flat)   # ballast
    s0 = math.floor(x0 / 0.7) * 0.7
    xs = np.arange(s0, min(x1, s0 + 2400 * 0.7), 0.7)
    xs = xs[np.abs(xs - cam.p[0]) < 260]
    for x in xs:                                                                                                       # sleepers (near only)
        _quad((x, 0.08, -1.3), (x + 0.26, 0.08, -1.3), (x + 0.26, 0.08, 1.3), (x, 0.08, 1.3), (96, 92, 88), (0, 1, 0), flat)
    img.alpha_composite(draw_faces(flat, cam, cull=False))
    faces = []
    for zr in (-0.75, 0.75):                                                                                           # rails
        obox((x0 + x1) / 2, zr, 0, x1 - x0, 0.09, 0.08, 0.26, (200, 204, 212), faces, skip_ends=True)
    for k in range(-4, 40):                                                                                           # OHE masts
        mx = math.floor(cam.p[0] / 55) * 55 + k * 55
        obox(mx, -5.0, 0, 0.35, 0.35, 0, 8.5, (90, 96, 108), faces)
        obox(mx, -3.2, 0, 0.25, 3.8, 7.6, 7.9, (90, 96, 108), faces)
    for i in range(n_cars):
        cx = head_x - 11.75 - i * 24.3
        if cx < cam.p[0] - 300 or cx > cam.p[0] + 2600:
            continue
        coach(cx, 0, 0, 1.0, faces, loco=(i == 0), lead=(i == 0))
    img.alpha_composite(draw_faces(faces, cam))
    # contact wire
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = cam.screen((cam.p[0] - 100, 7.2, 0)); b = cam.screen((cam.p[0] + 2500, 7.2, 0))
    if a[2] > 0 and b[2] > 0:
        d.line((a[0], a[1], b[0], b[1]), fill=(40, 40, 50, 200), width=2)
    img.alpha_composite(lay)
    # headlight
    hx, hy2, hz = cam.screen((head_x + 1.8, 2.0, 0))
    if hz > 0.5:
        r = float(max(14, min(110, 2600 / hz)))
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        for dz in (-1.0, 1.0):
            lx, ly, lz = cam.screen((head_x + 1.85, 1.6, dz))
            gd.ellipse((lx - r, ly - r, lx + r, ly + r), fill=(255, 246, 215, 150))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(float(r / 2))))
        g2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd2 = ImageDraw.Draw(g2)
        for dz in (-1.0, 1.0):
            lx, ly, lz = cam.screen((head_x + 1.85, 1.6, dz)); rr = r * 0.18
            gd2.ellipse((lx - rr, ly - rr, lx + rr, ly + rr), fill=(255, 255, 240, 255))
        img.alpha_composite(g2)
    if speed > 0:                                                                                                      # motion streaks
        rng = np.random.default_rng(int(t * 30))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for _ in range(int(26 * speed)):
            y = rng.uniform(hy + 40, H); x = rng.uniform(0, W); L = rng.uniform(60, 260) * speed
            d.line((x, y, x - L, y), fill=(255, 245, 225, 70), width=2)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))
    return img


# ── 2. 3D map ───────────────────────────────────────────────────────────
def _homography(src, dst):
    """Coefficients for PIL PERSPECTIVE mapping dst (output) points → src (input) points."""
    A, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    return np.linalg.solve(np.array(A, float), np.array(b, float))


class Map3D:
    def __init__(self, tex):
        self.tex = tex.convert("RGB")

    def ground(self, cam, sky=(10, 22, 56)):
        corners = [(0, 0), (W, 0), (W, H), (0, H)]
        src = [(p[0], p[2]) for p in (cam.ray_ground(*c) for c in corners)]
        coef = _homography(src, corners)
        img = self.tex.transform((W, H), Image.PERSPECTIVE, tuple(coef), Image.BILINEAR, fillcolor=sky).convert("RGBA")
        # depth haze towards the top
        hy = cam.screen(cam.p + np.array([cam.f[0], 0, cam.f[2]]) / max(np.hypot(cam.f[0], cam.f[2]), 1e-6) * 1e6 - [0, cam.p[1], 0])[1]
        rows = np.arange(H, dtype=np.float32)
        k = np.clip(1 - (rows - hy) / (H * 0.45), 0, 1) ** 1.6          # haze thickens towards the horizon
        lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (22, 36, 84); lay[..., 3] = (k * 170).astype(np.uint8)[:, None]
        sky = rows < hy
        lay[sky, :, :3] = (np.array((10, 22, 56)) + (np.array((60, 90, 160)) - (10, 22, 56)) * np.clip(rows[sky] / max(hy, 1), 0, 1)[:, None] ** 2)[:, None, :].astype(np.uint8)
        lay[sky, :, 3] = 255
        img.alpha_composite(Image.fromarray(lay, "RGBA"))
        return img

    @staticmethod
    def train_faces(path_fn, head_s, yaw_fn, s, n=8):
        """Coaches placed along a path: path_fn(arc) → (x, z); yaw_fn(arc) → heading; head_s = arc length of the nose."""
        faces = []
        L = 24.3 * s
        for i in range(n):
            a = head_s - L / 2 - i * L
            if a < 0:
                break
            x, z = path_fn(a)
            coach(x, z, yaw_fn(a), s, faces, loco=(i == 0), lead=(i == 0))
        return faces
