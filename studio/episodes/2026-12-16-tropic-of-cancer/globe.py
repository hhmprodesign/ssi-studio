"""Realistic lit Earth globe (NASA Blue Marble, public domain) for the Tropic of Cancer episode.

render(W, H, view) -> RGBA frame. view = dict(cx, cy, R, lon0, lat0, sun=(lon, lat) or None, lines=[...], glow=[...])
  lines: dict(lat=… or pts=[(lon, lat), …], col, width, draw=0–1, start=lon, dash=False, a=1)
  glow:  dict(lon, lat, col, r, a)  — soft light spot on the surface (sun overhead)
screen(view, lon, lat) -> (x, y, visible)
Orthographic view: x east, y north, camera above (lon0, lat0)."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import paths


@lru_cache(1)
def tex():
    im = Image.open(paths.nasa_image("bmng.jpg")).convert("RGB")
    a = np.asarray(im, np.float32) / 255.0
    ocean = np.clip((a[..., 2] - a[..., 0] - 0.04) * 6, 0, 1)          # blue-ish = sea (for the sun glint)
    return a, ocean


def unit(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def basis(lon0, lat0):
    lo, la = math.radians(lon0), math.radians(lat0)
    c = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    e = np.array([-math.sin(lo), math.cos(lo), 0.0])
    n = np.cross(c, e)
    return c, e, n


def screen(v, lon, lat):
    c, e, n = basis(v["lon0"], v["lat0"])
    p = unit(lon, lat)
    return v["cx"] + v["R"] * float(p @ e), v["cy"] - v["R"] * float(p @ n), float(p @ c) > 0.02


@lru_cache(2)
def stars(W, H):
    rng = np.random.default_rng(3)
    im = Image.new("RGBA", (W, H), (4, 8, 22, 255)); d = ImageDraw.Draw(im)
    for _ in range(int(W * H / 5000)):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([0.7, 1.0, 1.4], p=[0.6, 0.3, 0.1]); b = int(rng.uniform(90, 230))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(b, b, min(255, b + 20), 255))
    return im


def _sample(a, lon, lat):
    h, w = a.shape[:2]
    fx = (lon + 180.0) / 360.0 * w - 0.5
    fy = (90.0 - lat) / 180.0 * h - 0.5
    x0 = np.floor(fx).astype(int); y0 = np.clip(np.floor(fy).astype(int), 0, h - 2)
    dx = (fx - x0)[..., None] if a.ndim == 3 else fx - x0
    dy = (fy - y0)[..., None] if a.ndim == 3 else fy - y0
    x0 %= w; x1 = (x0 + 1) % w
    return (a[y0, x0] * (1 - dx) * (1 - dy) + a[y0, x1] * dx * (1 - dy) +
            a[y0 + 1, x0] * (1 - dx) * dy + a[y0 + 1, x1] * dx * dy)


def render(W, H, v):
    cx, cy, R = v["cx"], v["cy"], v["R"]
    img = stars(W, H).copy()
    # atmosphere halo
    if R < max(W, H):
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(halo)
        for k in range(14, 0, -1):
            rr = R * (1 + 0.012 * k)
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(70, 150, 255, int(10 + 4 * (14 - k))))
        img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(R * 0.03)))
    x0, x1 = max(0, int(cx - R) - 1), min(W, int(cx + R) + 2)
    y0, y1 = max(0, int(cy - R) - 1), min(H, int(cy + R) + 2)
    if x1 > x0 and y1 > y0:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        sx, sy = (xx + 0.5 - cx) / R, -(yy + 0.5 - cy) / R
        r2 = sx * sx + sy * sy
        inside = r2 < 1.0
        sz = np.sqrt(np.clip(1 - r2, 0, 1))
        c, e, n = basis(v["lon0"], v["lat0"])
        wv = sx[..., None] * e + sy[..., None] * n + sz[..., None] * c
        lon = np.degrees(np.arctan2(wv[..., 1], wv[..., 0])); lat = np.degrees(np.arcsin(np.clip(wv[..., 2], -1, 1)))
        a, ocean = tex()
        col = _sample(a, lon, lat)
        oc = _sample(ocean, lon, lat)
        if v.get("sun"):
            s = unit(*v["sun"])
            lam = wv @ s
            day = np.clip((lam + 0.08) / 0.3, 0, 1)
            light = 0.10 + 1.0 * day * (0.55 + 0.45 * np.clip(lam, 0, 1))
            hv = s + c; hv /= np.linalg.norm(hv)
            spec = np.clip(wv @ hv, 0, 1) ** 60 * oc * day * 0.9
        else:
            s = np.array(c) + 0.5 * np.array(n) - 0.35 * np.array(e); s /= np.linalg.norm(s)
            lam = wv @ s
            light = 0.45 + 0.7 * np.clip(lam, 0, 1)
            hv = s + c; hv /= np.linalg.norm(hv)
            spec = np.clip(wv @ hv, 0, 1) ** 60 * oc * 0.45
        col = col * light[..., None] * (0.72 + 0.28 * sz[..., None]) + spec[..., None] * np.array([1.0, 0.95, 0.85])
        rim = (1 - sz) ** 3
        col = col * (1 - 0.5 * rim[..., None]) + rim[..., None] * np.array([0.35, 0.6, 1.0]) * 0.75
        for g in v.get("glow", []):
            gp = unit(g["lon"], g["lat"])
            dd = np.arccos(np.clip(wv @ gp, -1, 1))
            w_ = np.exp(-(dd / math.radians(g["r"])) ** 2) * g.get("a", 1.0)
            col = col + w_[..., None] * (np.array(g["col"]) / 255.0) * 0.9
        col = np.clip(col, 0, 1)
        edge = np.clip((1 - np.sqrt(r2)) * R * 1.5, 0, 1) * inside
        rgba = np.dstack([col * 255, edge * 255]).astype(np.uint8)
        img.alpha_composite(Image.fromarray(rgba, "RGBA"), (x0, y0))
    if v.get("india", 0) > 0:
        india_outline(img, v, v["india"])
    for ln in v.get("lines", []):
        draw_line(img, v, ln)
    return img


@lru_cache(1)
def _india_rings():
    import mapkit as mk                      # India's official boundary (Natural Earth, India's point of view)
    g = mk.BYNAME["India"]
    out = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.area > 0.05:
            out.append(list(p.simplify(0.03).exterior.coords))
    return out


def india_outline(img, v, a):
    W, H = img.size
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for ring in _india_rings():
        pts = [screen(v, lo, la)[:2] for lo, la in ring]
        d.polygon(pts, fill=(255, 190, 90, int(38 * a)))
        d.line(pts + [pts[0]], fill=(255, 225, 170, int(230 * a)), width=3, joint="curve")
    glow = lay.filter(ImageFilter.GaussianBlur(5))
    img.alpha_composite(glow); img.alpha_composite(lay)


def _line_pts(ln):
    if "pts" in ln:
        return ln["pts"]
    st = ln.get("start", -180.0)
    return [(st + d, ln["lat"]) for d in np.arange(0, 360.01, 0.5)]


def draw_line(img, v, ln):
    pts = _line_pts(ln)
    m = max(2, int(len(pts) * min(1.0, max(0.0, ln.get("draw", 1.0)))))
    if ln.get("draw", 1.0) <= 0:
        return
    W, H = img.size
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    col = tuple(ln["col"]); a = ln.get("a", 1.0); wd = ln.get("width", 6)
    seg, segs = [], []
    for i, (lo, la) in enumerate(pts[:m]):
        x, y, vis = screen(v, lo, la)
        if vis:
            seg.append((x, y))
        elif seg:
            segs.append(seg); seg = []
    if seg:
        segs.append(seg)
    for s in segs:
        if len(s) < 2:
            continue
        if ln.get("dash"):
            for j in range(0, len(s) - 1, 4):
                d.line(s[j:j + 3], fill=col + (int(255 * a),), width=wd)
        else:
            d.line(s, fill=col + (int(255 * a),), width=wd, joint="curve")
    glow = lay.filter(ImageFilter.GaussianBlur(wd * 1.6))
    img.alpha_composite(glow); img.alpha_composite(glow); img.alpha_composite(lay)
