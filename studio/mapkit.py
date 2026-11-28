"""Shared toolkit for studio episodes: drawn map levels, highlights, rivers, text, cards, sound, encoding.

An episode's render.py imports this, defines its camera / overlays / captions in a frame(t) function,
and calls mapkit.encode(...). See episodes/2026-11-20-himalayan-rivers/render.py for an example.
(The Hormuz episode predates this file and keeps its own copy of the code.)"""
import json, math, os, subprocess
from functools import lru_cache
import numpy as np
import shapefile
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import shape, box, Polygon, MultiPolygon, LineString, MultiLineString
from shapely.ops import linemerge, unary_union
import paths

Image.MAX_IMAGE_PIXELS = None
# 9:16 Shorts/Reels by default. A 16:9 YouTube video sets os.environ["STUDIO_ASPECT"] = "16:9" BEFORE importing mapkit.
WIDE = os.getenv("STUDIO_ASPECT") == "16:9"
W, H, FPS = (1920, 1080, 30) if WIDE else (1080, 1920, 30)

# ── brand palette ───────────────────────────────────────────────────────
NAVY = (14, 27, 64)
ORANGE = (255, 122, 26)
YELLOW = (255, 208, 46)
CYAN = (40, 220, 255)
RED = (255, 59, 59)
GREEN = (60, 230, 120)
VIOLET = (176, 120, 255)
WHITE = (255, 255, 255)
SEA_DEEP = np.array([12, 36, 82], np.float32)
SEA_SHALLOW = np.array([30, 120, 170], np.float32)
LAND_TONES = [(222, 205, 168), (206, 196, 160), (214, 189, 158), (196, 200, 165),
              (226, 214, 180), (210, 186, 150), (200, 190, 170), (218, 198, 160)]
RIVER_FAINT = (70, 140, 200)


# ── projection: X = lon, Y = mercator latitude in "degrees" ─────────────
def merc(lat):
    lat = max(min(lat, 84.0), -84.0)
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def inv_merc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


# ── data ────────────────────────────────────────────────────────────────
def _read(name):
    r = shapefile.Reader(paths.NE + name)
    fields = [f[0] for f in r.fields[1:]]
    for sr in r.iterShapeRecords():
        yield dict(zip(fields, sr.record)), shape(sr.shape.__geo_interface__)


COUNTRIES = [(d["NAME"], int(d.get("MAPCOLOR8") or 1), g) for d, g in _read("ne_10m_admin_0_countries_ind")]
BYNAME = {n: g for n, _, g in COUNTRIES}
LAKES = [(d.get("name") or "", g) for d, g in _read("ne_10m_lakes")]
RIVERS = [(d.get("name") or "", int(d.get("scalerank") or 9), g) for d, g in _read("ne_10m_rivers_lake_centerlines")]


def polys(g):
    return list(g.geoms) if isinstance(g, MultiPolygon) else ([g] if isinstance(g, Polygon) else [])


def lines(g):
    return list(g.geoms) if isinstance(g, MultiLineString) else ([g] if isinstance(g, LineString) else [])


def river_course(names, source, extra_start=(), extra_end=(), min_pts=20):
    """One ordered polyline (lon,lat) from source to mouth, from Natural Earth river parts.
    names: river names to join; source: (lon,lat) near the start; extra_*: hand points to extend."""
    parts = []
    for n, _, g in RIVERS:
        if n in names:
            parts += [l for l in lines(g) if len(l.coords) >= 2]
    merged = linemerge(parts)
    segs = sorted(lines(merged), key=lambda l: -l.length)
    pts = list(segs[0].coords)
    # greedily attach other long pieces at either end
    rest = [s for s in segs[1:] if len(s.coords) >= min_pts]
    changed = True
    while changed and rest:
        changed = False
        for s in list(rest):
            c = list(s.coords)
            for cand, where in ((c, "end"), (c[::-1], "end"), (c, "start"), (c[::-1], "start")):
                a, b = (pts[-1], cand[0]) if where == "end" else (cand[-1], pts[0])
                if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.35:
                    pts = pts + cand if where == "end" else cand + pts
                    rest.remove(s); changed = True
                    break
            if changed:
                break
    if math.hypot(pts[-1][0] - source[0], pts[-1][1] - source[1]) < math.hypot(pts[0][0] - source[0], pts[0][1] - source[1]):
        pts = pts[::-1]
    return list(extra_start) + pts + list(extra_end)


# ── map levels ──────────────────────────────────────────────────────────
class Level:
    def __init__(self, name, lon0, lon1, lat0, lat1, ppd):
        self.name, self.ppd = name, ppd
        self.X0, self.X1 = lon0, lon1
        self.Y0, self.Y1 = merc(lat0), merc(lat1)
        self.w = int((lon1 - lon0) * ppd)
        self.h = int((self.Y1 - self.Y0) * ppd)
        self.base = None
        self.hl = {}

    def px(self, lon, lat):
        return (lon - self.X0) * self.ppd, (self.Y1 - merc(lat)) * self.ppd


_RELIEF = None


def relief_crop(lv, x0, y0, x1, y1, w, h):
    global _RELIEF
    if _RELIEF is None:
        _RELIEF = np.asarray(Image.open(paths.nasa_image("shadedrelief.jpg")).convert("L"))
    rh, rw = _RELIEF.shape
    lons = lv.X0 + (x0 + (np.arange(w) + 0.5) / w * (x1 - x0)) / lv.ppd
    ys = lv.Y1 - (y0 + (np.arange(h) + 0.5) / h * (y1 - y0)) / lv.ppd
    lats = np.degrees(2 * np.arctan(np.exp(np.radians(ys))) - np.pi / 2)
    cols = np.clip((lons + 180) / 360 * rw, 0, rw - 1)
    rows = np.clip((90 - lats) / 180 * rh, 0, rh - 1)
    c0 = np.floor(cols).astype(int); r0 = np.floor(rows).astype(int)
    c1 = np.minimum(c0 + 1, rw - 1); r1 = np.minimum(r0 + 1, rh - 1)
    fc = (cols - c0)[None, :]; fr = (rows - r0)[:, None]
    a = _RELIEF[r0][:, c0] * (1 - fc) + _RELIEF[r0][:, c1] * fc
    b = _RELIEF[r1][:, c0] * (1 - fc) + _RELIEF[r1][:, c1] * fc
    return (a * (1 - fr) + b * fr).astype(np.float32) / 255.0


def _xy(lv, ox, oy, ss, coords):
    return [(((x - lv.X0) * lv.ppd - ox) * ss, ((lv.Y1 - merc(y)) * lv.ppd - oy) * ss) for x, y in coords]


def draw_geoms(draw, lv, geoms, ox, oy, ss, fill=None, outline=None, width=1):
    for g in geoms:
        for p in polys(g):
            ext = _xy(lv, ox, oy, ss, p.exterior.coords)
            if len(ext) < 3:
                continue
            if fill is not None:
                draw.polygon(ext, fill=fill)
                for r in p.interiors:
                    draw.polygon(_xy(lv, ox, oy, ss, r.coords), fill=0 if isinstance(fill, int) else (0, 0, 0, 0))
            if outline is not None:
                draw.line(ext + [ext[0]], fill=outline, width=width, joint="curve")


def render_base(lv, strip=1400, ss=2, river_rank=6):
    """Sea with shallow-water glow, pastel countries with NASA hillshade, lakes, faint rivers, soft borders."""
    out = Image.new("RGB", (lv.w, lv.h))
    glow_px = max(2, lv.ppd * 0.18)
    pad = int(glow_px * 3) + 4
    for y0 in range(0, lv.h, strip):
        y1 = min(lv.h, y0 + strip)
        py0, py1 = max(0, y0 - pad), min(lv.h, y1 + pad)
        Wp, Hp = lv.w * ss, (py1 - py0) * ss
        bb = box(lv.X0 - 1, inv_merc(lv.Y1 - py1 / lv.ppd) - 1, lv.X1 + 1, inv_merc(lv.Y1 - py0 / lv.ppd) + 1)
        here = [(n, c, g.intersection(bb)) for n, c, g in COUNTRIES if g.intersects(bb)]
        land = Image.new("L", (Wp, Hp), 0); col = Image.new("RGB", (Wp, Hp))
        dl, dc = ImageDraw.Draw(land), ImageDraw.Draw(col)
        for n, c, g in here:
            draw_geoms(dl, lv, [g], 0, py0, ss, fill=255)
            draw_geoms(dc, lv, [g], 0, py0, ss, fill=LAND_TONES[c % len(LAND_TONES)])
        land_s = land.resize((lv.w, py1 - py0), Image.LANCZOS)
        col_s = np.asarray(col.resize((lv.w, py1 - py0), Image.LANCZOS)).astype(np.float32)
        m = np.asarray(land_s).astype(np.float32)[..., None] / 255
        glow = np.asarray(land_s.filter(ImageFilter.GaussianBlur(glow_px))).astype(np.float32)[..., None] / 255
        glow2 = np.asarray(land_s.filter(ImageFilter.GaussianBlur(glow_px * 3))).astype(np.float32)[..., None] / 255
        sea = SEA_DEEP + (SEA_SHALLOW - SEA_DEEP) * np.clip(glow * 1.1 + glow2 * 0.35, 0, 1)
        rel = relief_crop(lv, 0, py0, lv.w, py1, lv.w, py1 - py0)[..., None]
        land_rgb = np.clip(col_s / np.maximum(m, 1e-3) * (0.62 + 0.55 * rel), 0, 255)
        tile = Image.fromarray((sea * (1 - m) + land_rgb * m).astype(np.uint8)).convert("RGBA")
        ov = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0)); do = ImageDraw.Draw(ov)
        rw = max(2, int(lv.ppd * 0.022 * ss))
        for n, rank, g in RIVERS:
            if rank <= river_rank and g.intersects(bb):
                for l in lines(g.intersection(bb)):
                    do.line(_xy(lv, 0, py0, ss, l.coords), fill=RIVER_FAINT + (200,), width=rw, joint="curve")
        for n, g in LAKES:
            if g.intersects(bb):
                draw_geoms(do, lv, [g.intersection(bb)], 0, py0, ss, fill=(46, 140, 200, 255))
        for n, c, g in here:
            draw_geoms(do, lv, [g], 0, py0, ss, outline=(255, 255, 255, 150), width=max(2, int(1.3 * ss)))
        tile = Image.alpha_composite(tile, ov.resize((lv.w, py1 - py0), Image.LANCZOS)).convert("RGB")
        out.paste(tile.crop((0, y0 - py0, lv.w, y1 - py0)), (0, y0))
    lv.base = out


def render_highlight(lv, geom, color, ss=2, fill=0.9, glow_mult=1.0):
    view = box(lv.X0, inv_merc(lv.Y0), lv.X1, inv_merc(lv.Y1))
    g = geom.intersection(view)
    if g.is_empty:
        return None
    lon0, lat0, lon1, lat1 = g.bounds
    gpx = max(4, lv.ppd * 0.12) * glow_mult
    x0, y1p = lv.px(lon0, lat0); x1, y0p = lv.px(lon1, lat1)
    pad = int(gpx * 3) + 6
    ox, oy = int(x0) - pad, int(y0p) - pad
    w, h = int(x1 - x0) + 2 * pad, int(y1p - y0p) + 2 * pad
    m = Image.new("L", (w * ss, h * ss), 0); draw_geoms(ImageDraw.Draw(m), lv, [g], ox, oy, ss, fill=255)
    ln = Image.new("L", (w * ss, h * ss), 0); draw_geoms(ImageDraw.Draw(ln), lv, [g], ox, oy, ss, outline=255, width=max(3, int(2.2 * ss)))
    m = m.resize((w, h), Image.LANCZOS); ln = ln.resize((w, h), Image.LANCZOS)
    rel = relief_crop(lv, ox, oy, ox + w, oy + h, w, h)
    mm = np.asarray(m).astype(np.float32) / 255
    rgb = np.array(color, np.float32)[None, None, :] * (0.72 + 0.45 * rel[..., None])
    glow = np.asarray(ln.filter(ImageFilter.GaussianBlur(gpx))).astype(np.float32) / 255
    lnf = np.asarray(ln).astype(np.float32) / 255
    a_fill = mm * fill
    gcol = np.array(color, np.float32) * 0.5 + 127
    ga = np.clip(glow * 2.2, 0, 1) * 0.85
    out = np.zeros((h, w, 4), np.float32); out[..., :3] = gcol
    a = a_fill + ga * (1 - a_fill)
    out[..., :3] = (rgb * a_fill[..., None] + out[..., :3] * (ga * (1 - a_fill))[..., None]) / np.maximum(a, 1e-4)[..., None]
    a2 = lnf + a * (1 - lnf)
    out[..., :3] = (255 * lnf[..., None] + out[..., :3] * (a * (1 - lnf))[..., None]) / np.maximum(a2, 1e-4)[..., None]
    out[..., 3] = a2 * 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"), ox, oy


def build_levels(levels, highlights, cache_dir):
    """highlights: {key: (geometry, colour, fill)}. Cached as PNGs in cache_dir."""
    os.makedirs(cache_dir, exist_ok=True)
    for lv in levels:
        f = os.path.join(cache_dir, f"{lv.name}_base.png")
        if os.path.exists(f):
            lv.base = Image.open(f).convert("RGB")
        else:
            print("rendering level", lv.name, lv.w, lv.h, flush=True)
            render_base(lv); lv.base.save(f)
        for key, (geom, color, fill) in highlights.items():
            f = os.path.join(cache_dir, f"{lv.name}_{key}.png")
            if os.path.exists(f):
                lv.hl[key] = (Image.open(f).convert("RGBA"), *json.load(open(f + ".json")))
            else:
                r = render_highlight(lv, geom, color, fill=fill)
                if r:
                    lv.hl[key] = r; r[0].save(f); json.dump([r[1], r[2]], open(f + ".json", "w"))


# ── animation helpers ───────────────────────────────────────────────────
def ease(x):
    x = max(0.0, min(1.0, x))
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a, b, k):
    return a + (b - a) * k


def vis(t, a, b, fi=0.22, fo=0.22):
    return min(ramp(t, a, a + fi), 1 - ramp(t, b - fo, b))


def pop(t, a, dur=0.35, amt=0.18):
    k = (t - a) / dur
    if k < 0:
        return 1 - amt
    if k > 1:
        return 1.0
    return 1 + amt * math.sin(k * math.pi) * (1 - k) * 2.2 - amt * (1 - k) ** 3


def camera(cam_keys, t):
    """cam_keys: [(time, lon, lat, view width in degrees), ...] → (X, Y, vw), eased."""
    for (t0, *a), (t1, *b) in zip(cam_keys, cam_keys[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return (lerp(a[0], b[0], k), lerp(merc(a[1]), merc(b[1]), k),
                    math.exp(lerp(math.log(a[2]), math.log(b[2]), k)))
    lon, lat, vw = cam_keys[-1][1:]
    return lon, merc(lat), vw


def view_px(lv, cam):
    cx, cy, vw = cam
    vh = vw * H / W
    return ((cx - vw / 2 - lv.X0) * lv.ppd, (lv.Y1 - (cy + vh / 2)) * lv.ppd,
            (cx + vw / 2 - lv.X0) * lv.ppd, (lv.Y1 - (cy - vh / 2)) * lv.ppd)


def contains(lv, cam):
    x0, y0, x1, y1 = view_px(lv, cam)
    return x0 >= 0 and y0 >= 0 and x1 <= lv.w and y1 <= lv.h


def crop_layer(img, ox, oy, vb, alpha=1.0):
    x0, y0, x1, y1 = vb
    sx = W / (x1 - x0)
    ix0, iy0 = max(x0, ox), max(y0, oy)
    ix1, iy1 = min(x1, ox + img.width), min(y1, oy + img.height)
    if ix1 - ix0 < 1 or iy1 - iy0 < 1:
        return None
    dw, dh = int(round((ix1 - ix0) * sx)), int(round((iy1 - iy0) * sx))
    if dw < 1 or dh < 1:
        return None
    sp = img.resize((dw, dh), Image.BILINEAR, box=(ix0 - ox, iy0 - oy, ix1 - ox, iy1 - oy))
    if alpha < 0.999:
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    return sp, (int(round((ix0 - x0) * sx)), int(round((iy0 - y0) * sx)))


def map_frame(levels, cam, hl_alpha):
    need = W / cam[2]
    cands = [lv for lv in levels if contains(lv, cam)]
    hi = [lv for lv in cands if lv.ppd >= need]
    lo = [lv for lv in cands if lv.ppd < need]
    if hi:
        a = min(hi, key=lambda l: l.ppd)
        b = max(lo, key=lambda l: l.ppd) if lo else None
        if b is not None:
            k = (math.log(need) - math.log(b.ppd)) / (math.log(a.ppd) - math.log(b.ppd))
            k = max(0.0, min(1.0, (k - 0.35) / 0.4))
            pick = [(b, 1 - k), (a, k)] if k < 1 else [(a, 1.0)]
        else:
            pick = [(a, 1.0)]
    else:
        pick = [(max(cands, key=lambda l: l.ppd) if cands else levels[0], 1.0)]
    frames = []
    for lv, wgt in pick:
        if wgt <= 0.001:
            continue
        vb = view_px(lv, cam)
        img = lv.base.resize((W, H), Image.BILINEAR, box=vb).convert("RGBA")
        for key, a in hl_alpha.items():
            if a > 0.001 and key in lv.hl:
                r = crop_layer(*lv.hl[key], vb, a)
                if r:
                    img.alpha_composite(r[0], r[1])
        frames.append((img, wgt))
    if len(frames) == 1:
        return frames[0][0]
    return Image.blend(frames[0][0], frames[1][0], frames[1][1])


def to_screen(lon, lat, cam):
    cx, cy, vw = cam
    s = W / vw
    return (lon - (cx - vw / 2)) * s, ((cy + vw * H / W / 2) - merc(lat)) * s


# ── paths along lines (rivers, routes) ──────────────────────────────────
def make_path(pts_lonlat):
    pts = [(x, merc(y)) for x, y in pts_lonlat]
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    return pts, np.concatenate([[0], np.cumsum(seg)])


def path_upto(path, frac):
    """Points of the path from start up to fraction frac (0..1) of its length, in (X, Y)."""
    pts, cum = path
    d = max(0.0, min(1.0, frac)) * cum[-1]
    i = int(np.searchsorted(cum, d, side="right"))
    out = pts[:i]
    if i < len(pts) and i > 0:
        k = (d - cum[i - 1]) / max(cum[i] - cum[i - 1], 1e-9)
        out = out + [(lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k))]
    return out


def screen_pts(xy_pts, cam, ss=1):
    cx, cy, vw = cam
    s = W / vw
    top = cy + vw * H / W / 2
    return [((x - (cx - vw / 2)) * s * ss, (top - y) * s * ss) for x, y in xy_pts]


def glow_line(draw, pts, color, width, alpha, ss, casing=True):
    if alpha <= 0 or len(pts) < 2:
        return
    if casing:
        draw.line(pts, fill=NAVY + (int(200 * alpha),), width=int(width * 2.0 * ss), joint="curve")
    for w_, a_ in ((width * 3.6, 0.16), (width * 2.0, 0.35), (width, 1.0)):
        draw.line(pts, fill=color + (int(255 * a_ * alpha),), width=int(w_ * ss), joint="curve")


# ── text & sprites ──────────────────────────────────────────────────────
@lru_cache(None)
def font(name, size, weight):
    f = ImageFont.truetype(paths.FONTS + name, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def MONT(size, weight=850):
    return font("Montserrat.ttf", size, weight)


CMAP = {"y": YELLOW, "o": ORANGE, "r": RED, "c": CYAN, "w": WHITE, "n": NAVY, "g": GREEN, "v": VIOLET}


@lru_cache(1024)
def rich_sprite(markup, size, weight=850, stroke=8, shadow=True, spacing=0, lh=1.18):
    """markup: lines split by '|', colour tags {y}{o}{r}{c}{g}{v}{n}{w} … {/}."""
    f = MONT(size, weight)
    lines_ = []
    for raw in markup.split("|"):
        segs, col, buf, i = [], WHITE, "", 0
        while i < len(raw):
            if raw[i] == "{":
                j = raw.index("}", i)
                if buf:
                    segs.append((buf, col)); buf = ""
                tag = raw[i + 1:j]; col = WHITE if tag == "/" else CMAP[tag]; i = j + 1
            else:
                buf += raw[i]; i += 1
        if buf:
            segs.append((buf, col))
        lines_.append(segs)
    widths = [sum(f.getlength(s) + spacing * len(s) for s, _ in ln) for ln in lines_]
    lhpx = int(size * lh); pad = stroke + 24
    sw, sh = int(max(widths)) + 2 * pad, lhpx * len(lines_) + 2 * pad
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    shd = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); ds = ImageDraw.Draw(shd)
    for li, (ln, wd) in enumerate(zip(lines_, widths)):
        x = pad + (max(widths) - wd) / 2
        y = pad + li * lhpx + lhpx / 2
        for s, c in ln:
            chunks = list(s) if spacing else [s]
            for ch in chunks:
                if shadow:
                    ds.text((x + 3, y + 7), ch, font=f, anchor="lm", fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
                d.text((x, y), ch, font=f, anchor="lm", fill=c, stroke_width=stroke, stroke_fill=(8, 14, 34))
                x += f.getlength(ch) + (spacing if spacing else 0)
    if shadow:
        shd = shd.filter(ImageFilter.GaussianBlur(7)); shd.alpha_composite(img); img = shd
    return img


@lru_cache(64)
def pill_sprite(txt, size, bg=YELLOW, fg=NAVY):
    f = MONT(size, 900)
    tw = int(f.getlength(txt)); bw, bh = tw + size, int(size * 1.45)
    c = Image.new("RGBA", (bw + 30, bh + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 21, 15 + bw, 21 + bh), bh // 2, fill=(0, 0, 0, 140))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((15, 15, 15 + bw, 15 + bh), bh // 2, fill=bg)
    d.text((15 + bw / 2, 15 + bh / 2), txt, font=f, anchor="mm", fill=fg)
    return c


def put(img, sprite, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.003:
        return
    sp = sprite
    if abs(scale - 1) > 0.01:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.BILINEAR)
    if alpha < 0.997:
        sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))


@lru_cache(8)
def radial(rgb, r, power=2.0):
    s = 2 * r
    yy, xx = np.mgrid[0:s, 0:s]
    d = np.sqrt((xx - r + .5) ** 2 + (yy - r + .5) ** 2) / r
    out = np.zeros((s, s, 4), np.uint8); out[..., :3] = rgb
    out[..., 3] = (np.clip(1 - d, 0, 1) ** power * 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


@lru_cache(1)
def vertical_shade():
    a = np.zeros((H, W), np.float32)
    y = np.arange(H)[:, None] / H
    a += np.clip((0.38 - y) / 0.38, 0, 1) ** 1.6 * 150
    a += np.clip((y - 0.80) / 0.20, 0, 1) ** 1.5 * 120
    a += (np.abs((np.arange(W)[None, :] / W - 0.5) * 2) ** 3) * 50
    out = np.zeros((H, W, 4), np.uint8); out[..., :3] = (6, 14, 36)
    out[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


@lru_cache(1)
def logo_small():
    return Image.open(paths.LOGOS + "logo.png").convert("RGBA").resize((86, 79), Image.LANCZOS)


@lru_cache(4)
def pin_sprite(color=RED, size=46):
    k = 4; s = size * k
    im = Image.new("RGBA", (s, int(s * 1.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = s * 0.42
    d.ellipse((s / 2 - r, s * 0.08, s / 2 + r, s * 0.08 + 2 * r), fill=WHITE)
    d.polygon([(s / 2 - r * 0.72, s * 0.08 + r * 1.55), (s / 2 + r * 0.72, s * 0.08 + r * 1.55), (s / 2, s * 1.36)], fill=WHITE)
    r2 = r * 0.8
    d.ellipse((s / 2 - r2, s * 0.08 + r - r2, s / 2 + r2, s * 0.08 + r + r2), fill=color)
    d.polygon([(s / 2 - r2 * 0.7, s * 0.08 + r + r2 * 0.75), (s / 2 + r2 * 0.7, s * 0.08 + r + r2 * 0.75), (s / 2, s * 1.28)], fill=color)
    r3 = r * 0.32
    d.ellipse((s / 2 - r3, s * 0.08 + r - r3, s / 2 + r3, s * 0.08 + r + r3), fill=WHITE)
    return im.resize((size, int(size * 1.4)), Image.LANCZOS)


def put_pin(img, x, y, alpha, color=RED, t=None, t0=0.0):
    """Drop a map pin with its tip at (x, y)."""
    if alpha <= 0:
        return
    sp = pin_sprite(color)
    drop = 0 if t is None else (1 - ease_out((t - t0) / 0.35)) * 60
    put(img, radial((255, 255, 255), 40, 2.0), x, y, alpha * 0.6, 0.6)
    put(img, sp, x, y - sp.height / 2 + 2 - drop, alpha)


@lru_cache(16)
def quiz_card(q1, q2, opts):
    cw, chh = 940, 760
    c = Image.new("RGBA", (cw, chh), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, cw - 1, chh - 1), 44, fill=(255, 255, 255, 250))
    d.rounded_rectangle((cw // 2 - 190, 34, cw // 2 + 190, 104), 35, fill=ORANGE)
    d.text((cw // 2, 70), "EXAM QUESTION", font=MONT(36, 900), anchor="mm", fill=WHITE)
    for y, q in ((180, q1), (246, q2)):
        fq = MONT(54, 850)
        while fq.getlength(q) > cw - 80:
            fq = MONT(fq.size - 2, 850)
        d.text((cw // 2, y), q, font=fq, anchor="mm", fill=NAVY)
    fo, fl = MONT(42, 750), MONT(40, 900)
    for i, o in enumerate(opts):
        y = 330 + i * 102
        d.rounded_rectangle((50, y, cw - 50, y + 82), 41, fill=(236, 241, 250), outline=(205, 215, 235), width=3)
        d.ellipse((62, y + 10, 124, y + 72), fill=NAVY)
        d.text((93, y + 41), "ABCD"[i], font=fl, anchor="mm", fill=WHITE)
        d.text((150, y + 41), o, font=fo, anchor="lm", fill=NAVY)
    return c


@lru_cache(2)
def end_card_wide(credit, cta="SUBSCRIBE", line="Daily GK + Current Affairs"):
    """16:9 end card: logo left, handle + button right."""
    a = np.zeros((H, W, 4), np.uint8)
    tint = np.clip((np.arange(H)[:, None] / H - 0.55) / 0.45, 0, 1)
    a[..., 0] = (255 - tint * 20).astype(np.uint8); a[..., 1] = (255 - tint * 14).astype(np.uint8)
    a[..., 2] = 255; a[..., 3] = 255
    c = Image.fromarray(a, "RGBA")
    logo = Image.open(paths.LOGOS + "logo_full.png").convert("RGBA")
    lw = 760; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    c.alpha_composite(logo, (W // 2 - lw - 60, H // 2 - logo.height // 2 - 20))
    d = ImageDraw.Draw(c)
    x = W // 2 + 300
    d.text((x, H / 2 - 120), "@TheSmartStudyIndia", font=MONT(50, 800), anchor="mm", fill=NAVY)
    d.rounded_rectangle((x - 280, H / 2 - 50, x + 280, H / 2 + 50), 50, fill=RED)
    d.text((x, H / 2), cta, font=MONT(54, 900), anchor="mm", fill=WHITE)
    d.text((x, H / 2 + 110), line, font=MONT(38, 700), anchor="mm", fill=(60, 72, 110))
    d.text((W / 2, H - 50), credit, font=MONT(20, 600), anchor="mm", fill=(140, 150, 170))
    return c


@lru_cache(2)
def end_card(credit):
    a = np.zeros((H, W, 4), np.uint8)
    tint = np.clip((np.arange(H)[:, None] / H - 0.55) / 0.45, 0, 1)
    a[..., 0] = (255 - tint * 20).astype(np.uint8); a[..., 1] = (255 - tint * 14).astype(np.uint8)
    a[..., 2] = 255; a[..., 3] = 255
    c = Image.fromarray(a, "RGBA")
    logo = Image.open(paths.LOGOS + "logo_full.png").convert("RGBA")
    lw = 760; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    c.alpha_composite(logo, ((W - lw) // 2, 960 - 20 - logo.height))
    d = ImageDraw.Draw(c)
    d.text((W / 2, 1060), "@thesmartstudyindia", font=MONT(48, 800), anchor="mm", fill=NAVY)
    d.rounded_rectangle((W / 2 - 300, 1140, W / 2 + 300, 1240), 50, fill=ORANGE)
    d.text((W / 2, 1190), "FOLLOW", font=MONT(52, 900), anchor="mm", fill=WHITE)
    d.text((W / 2, 1310), "Daily GK + Current Affairs", font=MONT(38, 700), anchor="mm", fill=(60, 72, 110))
    d.text((W / 2, 1780), credit, font=MONT(19, 600), anchor="mm", fill=(140, 150, 170))
    return c


SAFE_W = 1640 if WIDE else 860   # 9:16: tall phones crop ~100 px off each side — keep text in the middle 860 px


def fit(sprite, maxw=SAFE_W, pad=32):
    """Scale factor so a text sprite's visible width fits the safe area."""
    return min(1.0, maxw / max(1, sprite.width - 2 * pad))


LOGO_POS = (90, 80) if WIDE else (W / 2, 150)   # 9:16: top centre (corners get cut on tall phones)


def caption(img, t, markup, a, b, size=66, y=360, amt=0.12):
    k = vis(t, a, b, 0.18, 0.2)
    if k > 0:
        sp = rich_sprite(markup, size)
        put(img, sp, W / 2, y + (1 - ramp(t, a, a + 0.25)) * 26, k, pop(t, a, 0.3, amt) * fit(sp))


def quiz_overlay(img, t, start, end, q1, q2, opts, cta="Comment your answer!"):
    kq = ramp(t, start - 0.05, start + 0.35) * (1 - ramp(t, end - 0.25, end + 0.1))
    if kq <= 0:
        return
    img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(170 * kq),)))
    if WIDE:      # card left of centre, call to action on the right
        put(img, quiz_card(q1, q2, tuple(opts)), W / 2 - 300, H / 2 + (1 - kq) * 100, kq, 0.95)
        put(img, rich_sprite("{y}" + cta, 50, 900, 7), W / 2 + 520, H / 2 + (math.sin(t * 8) + 1) * 2.4,
            kq * ramp(t, start + 1.0, start + 1.3))
        return
    put(img, quiz_card(q1, q2, tuple(opts)), W / 2, 960 + (1 - kq) * 140, kq, SAFE_W / 940)
    put(img, rich_sprite("{y}" + cta, 50, 900, 7), W / 2, 1480 + (math.sin(t * 8) + 1) * 2.4, kq * ramp(t, start + 1.0, start + 1.3))
    put(img, rich_sprite("Answer kal comments mein", 34, 700, 5), W / 2, 1560, kq * ramp(t, start + 1.4, start + 1.7))



# ── drawn scenes: 2D camera, parallax layers, clouds, train, counters, transitions ──
# A drawn scene has its own world coordinates. cam = (cx, cy, zoom): the world point at the screen centre.
# Layers move with parallax p (1 = with the world, <1 = further away) around an anchor point.
SKY_TOP, SKY_LOW = (10, 22, 56), (52, 112, 166)


def keycam(keys, t):
    for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return lerp(a[0], b[0], k), lerp(a[1], b[1], k), math.exp(lerp(math.log(a[2]), math.log(b[2]), k))
    return tuple(keys[-1][1:])


def world_to_screen(cam, x, y, p=1.0, anchor=(900, 1300)):
    cx, cy, z = cam
    cxl = anchor[0] + (cx - anchor[0]) * p; cyl = anchor[1] + (cy - anchor[1]) * p
    return (x - cxl) * z + W / 2, (y - cyl) * z + H / 2


def draw_layer(img, layer, ox, oy, cam, p=1.0, anchor=(900, 1300)):
    """Layer image placed at world (ox, oy) with parallax p."""
    cx, cy, z = cam
    cxl = anchor[0] + (cx - anchor[0]) * p; cyl = anchor[1] + (cy - anchor[1]) * p
    x0 = cxl - W / 2 / z - ox; y0 = cyl - H / 2 / z - oy
    r = crop_layer(layer, 0, 0, (x0, y0, x0 + W / z, y0 + H / z))   # handles boxes beyond the layer edges
    if r:
        img.alpha_composite(r[0], r[1])


@lru_cache(1)
def sky():
    y = np.linspace(0, 1, H)[:, None, None]
    top, low = np.array(SKY_TOP, np.float32), np.array(SKY_LOW, np.float32)
    g = top + (low - top) * np.clip(y * 1.25, 0, 1)
    return Image.fromarray(np.broadcast_to(g, (H, W, 3)).astype(np.uint8)).convert("RGBA")


def ridge_layer(seed, w, h, y0, amp, col, snow=False):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    xs = np.linspace(0, w, 60)
    ys = y0 + amp * np.sin(xs / 210 + rng.uniform(0, 6)) + amp * 0.5 * np.sin(xs / 77 + 1) + rng.uniform(-28, 28, 60)
    pts = list(zip(xs, ys))
    d.polygon(pts + [(w, h), (0, h)], fill=col)
    if snow:
        for i in range(1, len(pts) - 1):
            x, y = pts[i]
            if y < pts[i - 1][1] and y < pts[i + 1][1]:
                d.polygon([(x, y), (x - 34, y + 40), (x - 10, y + 30), (x + 8, y + 44), (x + 34, y + 40)], fill=(220, 232, 244))
    return im


@lru_cache(8)
def cloud(seed, w=520, h=200):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for _ in range(14):
        cx, cy = rng.uniform(0.2, 0.8) * w, rng.uniform(0.45, 0.65) * h
        r = rng.uniform(0.12, 0.22) * w
        d.ellipse((cx - r, cy - r * 0.55, cx + r, cy + r * 0.55), fill=(240, 246, 252, 200))
    return im.filter(ImageFilter.GaussianBlur(14))


def put_cloud(img, seed, x, y, z, alpha, scale=1.0):
    c = cloud(seed)
    sp = c.resize((max(2, int(c.width * z * scale)), max(2, int(c.height * z * scale))), Image.BILINEAR)
    put(img, sp, x, y, alpha)


@lru_cache(8)
def train_side(phase=0):
    k = 3; cars = 6; cl, ch, gap = 92, 30, 5
    Wd = cars * (cl + gap) + 22
    im = Image.new("RGBA", (Wd * k, (ch + 12) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(cars):
        x0 = (i * (cl + gap)) * k; x1 = x0 + cl * k
        if i == cars - 1:
            d.polygon([(x0, 2 * k), (x1 - 4 * k, 2 * k), (x1 + 18 * k, (ch - 4) * k), (x1 + 18 * k, ch * k), (x0, ch * k)], fill=WHITE)
            d.polygon([(x1 - 6 * k, 6 * k), (x1 + 9 * k, (ch - 10) * k), (x1 - 6 * k, (ch - 10) * k)], fill=NAVY)
        else:
            d.rounded_rectangle((x0, 2 * k, x1, ch * k), 5 * k, fill=WHITE)
        for wx in range(x0 + 8 * k, x1 - 12 * k, 14 * k):
            d.rectangle((wx, 8 * k, wx + 9 * k, 15 * k), fill=NAVY)
        d.rectangle((x0, 19 * k, x1 + (14 * k if i == cars - 1 else 0), 23 * k), fill=ORANGE)
        for wx in (x0 + 12 * k, x0 + 24 * k, x1 - 24 * k, x1 - 12 * k):
            cy = (ch + 3) * k; r = 5 * k
            d.ellipse((wx - r, cy - r, wx + r, cy + r), fill=(40, 44, 54))
            a = phase * math.pi / 4
            d.line([(wx - r * math.cos(a), cy - r * math.sin(a)), (wx + r * math.cos(a), cy + r * math.sin(a))], fill=(170, 175, 185), width=k)
    return im.resize((Wd, ch + 12), Image.LANCZOS)


def put_train_at(img, nx, ny, z, t):
    """Train whose nose is at screen (nx, ny) on the deck; headlight + speed lines."""
    tr = train_side(int(t * 24) % 4)
    tw, th = max(2, int(tr.width * z)), max(2, int(tr.height * z))
    sp = tr.resize((tw, th), Image.BILINEAR)
    x0, y0 = nx - tw, ny - th + 2 * z
    d = ImageDraw.Draw(img)
    for i in range(4):
        yy = y0 + th * (0.2 + i * 0.2)
        d.line([(x0 - (60 + 30 * i) * z, yy), (x0 - 12 * z, yy)], fill=(255, 255, 255, 110), width=max(1, int(2 * z)))
    img.alpha_composite(sp, (int(x0), int(y0)))
    put(img, radial((255, 240, 180), 70, 1.6), nx + 4 * z, ny - th * 0.45, 0.85, z)


def count_pill(val, fmt, t, a, dur=1.0, size=46):
    return pill_sprite(fmt(val * ease_out((t - a) / dur)), size)


def whip(prev, nxt, k):
    a = np.asarray(prev.convert("RGB")).astype(np.float32); b = np.asarray(nxt.convert("RGB")).astype(np.float32)
    e = ease(k); shift = int(e * W * 0.55)
    def blur_shift(arr, off):
        acc = np.zeros_like(arr)
        for j in range(6):
            acc += np.roll(arr, off + j * 14, axis=1)
        return acc / 6
    m = blur_shift(a, -shift) * (1 - e) + blur_shift(b, int(W * 0.55) - shift) * e
    return Image.fromarray(np.clip(m, 0, 255).astype(np.uint8)).convert("RGBA")



def scene_frame(scenes, t, render, wh=0.15):
    """scenes: [(name, start, end), ...] in order; render(name, t) -> RGBA image.
    Switches scenes with a whip-pan of length 2*wh centred on each boundary."""
    idx = max(i for i, (n, a, b) in enumerate(scenes) if a <= t or i == 0)
    n, a, b = scenes[idx]
    if idx > 0 and t - a < wh:
        return whip(render(scenes[idx - 1][0], t), render(n, t), 0.5 + (t - a) / (2 * wh))
    if idx + 1 < len(scenes) and b - t < wh:
        return whip(render(n, t), render(scenes[idx + 1][0], t), 0.5 - (b - t) / (2 * wh))
    return render(n, t)


# ── sound ───────────────────────────────────────────────────────────────
class Sfx:
    def __init__(self, dur, sr=24000, seed=3):
        self.sr, self.n = sr, int(dur * sr)
        self.out = np.zeros(self.n, np.float32); self.rng = np.random.default_rng(seed)

    def add(self, sig, t0, g):
        s = int(t0 * self.sr); e = min(self.n, s + len(sig))
        if s < self.n:
            self.out[s:e] += sig[:e - s] * g

    def _lp(self, x, cut):
        y = np.zeros_like(x); acc = 0.0
        for i in range(len(x)):
            acc += cut[i] * (x[i] - acc); y[i] = acc
        return y

    def whoosh(self, t0, g=0.22, dur=0.9):
        m = int(dur * self.sr); x = self.rng.standard_normal(m).astype(np.float32)
        env = np.sin(np.linspace(0, np.pi, m)) ** 2
        y = self._lp(x, 0.015 + 0.2 * env)
        self.add(y / (np.abs(y).max() + 1e-9) * env, t0, g)

    def boom(self, t0, g=0.5):
        m = int(1.2 * self.sr); tt = np.arange(m) / self.sr
        self.add((np.sin(2 * np.pi * (55 * tt + 30 * (1 - np.exp(-tt * 8)) / 8)) * np.exp(-tt * 3.5)).astype(np.float32), t0, g)

    def pop(self, t0, f=880, g=0.18):
        m = int(0.16 * self.sr); tt = np.arange(m) / self.sr
        self.add((np.sin(2 * np.pi * f * tt * (1 + 2.5 * tt)) * np.exp(-tt * 30)).astype(np.float32), t0, g)

    def shimmer(self, t0, dur=1.5, g=0.1):
        m = int(dur * self.sr); tt = np.arange(m) / self.sr
        env = np.clip(tt / 0.3, 0, 1) * np.clip((dur - tt) / 0.6, 0, 1)
        sig = sum(np.sin(2 * np.pi * f * tt) for f in (880, 1320, 1760)) / 3
        self.add((sig * env * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt))).astype(np.float32), t0, g)

    def water(self, t0, dur=2.5, g=0.12):
        m = int(dur * self.sr); x = self.rng.standard_normal(m).astype(np.float32)
        env = np.clip(np.arange(m) / (0.4 * self.sr), 0, 1) * np.clip((m - np.arange(m)) / (0.8 * self.sr), 0, 1)
        y = self._lp(x, np.full(m, 0.06, np.float32))
        y *= 0.7 + 0.3 * np.sin(2 * np.pi * 3.1 * np.arange(m) / self.sr)
        self.add(y / (np.abs(y).max() + 1e-9) * env, t0, g)


def mix(voice_wav, sfx, out_wav, dur=None):
    """Voice-over only by default (sfx=None) — Harsh prefers no sound effects. Music is added in Instagram/YouTube."""
    import soundfile as sf
    vo, sr = sf.read(voice_wav, dtype="float32")
    n = sfx.n if sfx is not None else int((dur or len(vo) / sr) * sr)
    v = np.zeros(n, np.float32); v[:min(n, len(vo))] = vo[:n]
    m = v + (sfx.out * 0.8 if sfx is not None else 0)
    m /= max(1.0, np.abs(m).max() / 0.95)
    sf.write(out_wav, m, sr)


# ── encoding ────────────────────────────────────────────────────────────
_FRAME_FN = None


def _render(i):
    return _FRAME_FN(i / FPS).tobytes()


def encode(frame_fn, dur, audio_wav, out_mp4, procs=None):
    global _FRAME_FN
    _FRAME_FN = frame_fn
    from multiprocessing import Pool
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", audio_wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_mp4],
                         stdin=subprocess.PIPE)
    n = int(dur * FPS)
    with Pool(procs or os.cpu_count() or 2) as pool:
        for i, b in enumerate(pool.imap(_render, range(n), chunksize=6)):
            p.stdin.write(b)
            if i % 300 == 0:
                print("frame", i, "/", n, flush=True)
    p.stdin.close(); p.wait()
    print("done", out_mp4)
