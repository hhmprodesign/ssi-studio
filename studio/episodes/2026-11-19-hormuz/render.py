"""Strait of Hormuz trial reel — drawn map, ships, ruler, captions, quiz, end card.
Usage: python render.py preview t1 t2 ...   |   python render.py  (full render)"""
import json, math, os, sys, subprocess, wave
from functools import lru_cache
import numpy as np
import shapefile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from shapely.geometry import shape, box, Polygon, MultiPolygon

Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import paths
H_DIR = os.path.dirname(os.path.abspath(__file__)) + "/"
OUT = H_DIR + "out/"
os.makedirs(OUT + "prev", exist_ok=True)
FONT_DIR = paths.FONTS
LOGO_DIR = paths.LOGOS
W, H, FPS = 1080, 1920, 30
TIMING = json.load(open(H_DIR + "timing.json"))
T = {x["i"]: (x["start"], x["end"]) for x in TIMING}
DUR = round(T[9][1] + 1.6, 2)

# ── palette (brand navy + orange, plus eye-catching accents) ─────────────
NAVY = (14, 27, 64)
ORANGE = (255, 122, 26)
YELLOW = (255, 208, 46)
CYAN = (40, 220, 255)
RED = (255, 59, 59)
WHITE = (255, 255, 255)
SEA_DEEP = np.array([12, 36, 82], np.float32)
SEA_SHALLOW = np.array([30, 120, 170], np.float32)
LAND_TONES = [(222, 205, 168), (206, 196, 160), (214, 189, 158), (196, 200, 165),
              (226, 214, 180), (210, 186, 150), (200, 190, 170), (218, 198, 160)]

# ── projection: X = lon, Y = mercator latitude in "degrees" ─────────────
def merc(lat):
    lat = max(min(lat, 84.0), -84.0)
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def inv_merc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


# ── data ────────────────────────────────────────────────────────────────
_r = shapefile.Reader(paths.NE + "ne_10m_admin_0_countries_ind")
_fields = [f[0] for f in _r.fields[1:]]
COUNTRIES = []
for sr in _r.iterShapeRecords():
    d = dict(zip(_fields, sr.record))
    COUNTRIES.append((d["NAME"], int(d.get("MAPCOLOR8") or 1), shape(sr.shape.__geo_interface__)))
BYNAME = {n: g for n, _, g in COUNTRIES}


def polys(g):
    return list(g.geoms) if isinstance(g, MultiPolygon) else ([g] if isinstance(g, Polygon) else [])


# ── map levels (pre-rendered) ───────────────────────────────────────────
class Level:
    def __init__(self, name, lon0, lon1, lat0, lat1, ppd):
        self.name, self.ppd = name, ppd
        self.X0, self.X1 = lon0, lon1
        self.Y0, self.Y1 = merc(lat0), merc(lat1)   # Y1 = top
        self.w = int((lon1 - lon0) * ppd)
        self.h = int((self.Y1 - self.Y0) * ppd)
        self.base = None
        self.hl = {}   # name -> (RGBA image, px x0, px y0)

    def px(self, lon, lat):
        return (lon - self.X0) * self.ppd, (self.Y1 - merc(lat)) * self.ppd


RELIEF = None


def relief_crop(lv, x0, y0, x1, y1, w, h):
    """Hillshade luminance for a pixel window of a level (from NASA shaded relief, public domain)."""
    global RELIEF
    if RELIEF is None:
        im = Image.open(paths.nasa_image("shadedrelief.jpg")).convert("L")
        RELIEF = np.asarray(im)
    rh, rw = RELIEF.shape
    lons = lv.X0 + (np.arange(w) + 0.5) / w * (x1 - x0) / lv.ppd + x0 / lv.ppd
    ys = lv.Y1 - (y0 + (np.arange(h) + 0.5) / h * (y1 - y0)) / lv.ppd
    lats = np.degrees(2 * np.arctan(np.exp(np.radians(ys))) - np.pi / 2)
    cols = np.clip(((lons + 180) / 360 * rw), 0, rw - 1)
    rows = np.clip(((90 - lats) / 180 * rh), 0, rh - 1)
    # bilinear
    c0 = np.floor(cols).astype(int); r0 = np.floor(rows).astype(int)
    c1 = np.minimum(c0 + 1, rw - 1); r1 = np.minimum(r0 + 1, rh - 1)
    fc = (cols - c0)[None, :]; fr = (rows - r0)[:, None]
    a = RELIEF[r0][:, c0] * (1 - fc) + RELIEF[r0][:, c1] * fc
    b = RELIEF[r1][:, c0] * (1 - fc) + RELIEF[r1][:, c1] * fc
    return (a * (1 - fr) + b * fr).astype(np.float32) / 255.0


def draw_geoms(draw, lv, geoms, ox, oy, ss, fill=None, outline=None, width=1):
    for g in geoms:
        for p in polys(g):
            ext = [(((x - lv.X0) * lv.ppd - ox) * ss, ((lv.Y1 - merc(y)) * lv.ppd - oy) * ss) for x, y in p.exterior.coords]
            if len(ext) < 3:
                continue
            if fill is not None:
                draw.polygon(ext, fill=fill)
                for r in p.interiors:
                    draw.polygon([(((x - lv.X0) * lv.ppd - ox) * ss, ((lv.Y1 - merc(y)) * lv.ppd - oy) * ss) for x, y in r.coords], fill=0 if isinstance(fill, int) else (0, 0, 0, 0))
            if outline is not None:
                draw.line(ext + [ext[0]], fill=outline, width=width, joint="curve")


def render_base(lv, strip=1400, ss=2):
    """Sea with shallow-water glow, pastel countries with hillshade, soft borders. Rendered in strips at 2x."""
    out = Image.new("RGB", (lv.w, lv.h))
    lonlat_box = lambda y0, y1: box(lv.X0 - 1, inv_merc(lv.Y1 - y1 / lv.ppd) - 1, lv.X1 + 1, inv_merc(lv.Y1 - y0 / lv.ppd) + 1)
    glow_px = max(2, lv.ppd * 0.18)          # shallow-water band ~0.18°
    pad = int(glow_px * 3) + 4
    for y0 in range(0, lv.h, strip):
        y1 = min(lv.h, y0 + strip)
        py0, py1 = max(0, y0 - pad), min(lv.h, y1 + pad)
        Wp, Hp = lv.w * ss, (py1 - py0) * ss
        bb = lonlat_box(py0, py1)
        here = [(n, c, g.intersection(bb)) for n, c, g in COUNTRIES if g.intersects(bb)]
        land = Image.new("L", (Wp, Hp), 0)
        col = Image.new("RGB", (Wp, Hp), (0, 0, 0))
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
        shade = 0.62 + 0.55 * rel
        land_rgb = np.clip(col_s / np.maximum(m, 1e-3) * shade, 0, 255)
        img = sea * (1 - m) + land_rgb * m
        tile = Image.fromarray(img.astype(np.uint8))
        # borders + coast
        bl = Image.new("RGBA", (Wp, Hp), (0, 0, 0, 0)); db = ImageDraw.Draw(bl)
        for n, c, g in here:
            draw_geoms(db, lv, [g], 0, py0, ss, outline=(255, 255, 255, 150), width=max(2, int(1.3 * ss)))
        bl = bl.resize((lv.w, py1 - py0), Image.LANCZOS)
        tile = Image.alpha_composite(tile.convert("RGBA"), bl).convert("RGB")
        out.paste(tile.crop((0, y0 - py0, lv.w, y0 - py0 + (y1 - y0))), (0, y0))
    lv.base = out


def render_highlight(lv, name, color, ss=2):
    g = BYNAME[name]
    view = box(lv.X0, inv_merc(lv.Y0), lv.X1, inv_merc(lv.Y1))
    g = g.intersection(view)
    if g.is_empty:
        return
    lon0, lat0, lon1, lat1 = g.bounds
    gpx = max(4, lv.ppd * 0.12)
    x0, y1p = lv.px(lon0, lat0); x1, y0p = lv.px(lon1, lat1)
    pad = int(gpx * 3) + 6
    ox, oy = int(x0) - pad, int(y0p) - pad
    w, h = int(x1 - x0) + 2 * pad, int(y1p - y0p) + 2 * pad
    m = Image.new("L", (w * ss, h * ss), 0)
    draw_geoms(ImageDraw.Draw(m), lv, [g], ox, oy, ss, fill=255)
    line = Image.new("L", (w * ss, h * ss), 0)
    draw_geoms(ImageDraw.Draw(line), lv, [g], ox, oy, ss, outline=255, width=max(3, int(2.2 * ss)))
    m = m.resize((w, h), Image.LANCZOS); line = line.resize((w, h), Image.LANCZOS)
    rel = relief_crop(lv, ox, oy, ox + w, oy + h, w, h)
    mm = np.asarray(m).astype(np.float32) / 255
    rgb = np.array(color, np.float32)[None, None, :] * (0.72 + 0.45 * rel[..., None])
    glow = np.asarray(line.filter(ImageFilter.GaussianBlur(gpx))).astype(np.float32) / 255
    ln = np.asarray(line).astype(np.float32) / 255
    a_fill = mm * 0.9
    out = np.zeros((h, w, 4), np.float32)
    # glow (outside) in the highlight colour, lightened
    gcol = np.array(color, np.float32) * 0.5 + 127
    ga = np.clip(glow * 2.2, 0, 1) * 0.85
    out[..., :3] = gcol; out[..., 3] = ga
    # fill over glow
    a = a_fill + ga * (1 - a_fill)
    out[..., :3] = (rgb * a_fill[..., None] + out[..., :3] * (ga * (1 - a_fill))[..., None]) / np.maximum(a, 1e-4)[..., None]
    out[..., 3] = a
    # white outline on top
    a2 = ln + a * (1 - ln)
    out[..., :3] = (255 * ln[..., None] + out[..., :3] * (a * (1 - ln))[..., None]) / np.maximum(a2, 1e-4)[..., None]
    out[..., 3] = a2
    out[..., 3] *= 255
    lv.hl[name] = (Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"), ox, oy)


LEVELS = [Level("W", -40, 160, -55, 72, 14), Level("A", 20, 100, -15, 50, 70),
          Level("B", 44, 68, 8, 42, 230), Level("C", 54.4, 58.6, 24.2, 29.2, 560)]
HL = {"Iran": ORANGE, "Oman": (24, 205, 180), "India": YELLOW}
CACHE = OUT + "cache/"


def build_levels():
    os.makedirs(CACHE, exist_ok=True)
    for lv in LEVELS:
        f = CACHE + f"{lv.name}_base.png"
        if os.path.exists(f):
            lv.base = Image.open(f).convert("RGB")
        else:
            print("rendering level", lv.name, lv.w, lv.h, flush=True)
            render_base(lv); lv.base.save(f)
        for n, c in HL.items():
            if n == "India" and lv.name in ("B", "C"):
                continue
            f = CACHE + f"{lv.name}_{n}.png"; fm = f + ".json"
            if os.path.exists(f):
                lv.hl[n] = (Image.open(f).convert("RGBA"), *json.load(open(fm)))
            else:
                render_highlight(lv, n, c)
                if n in lv.hl:
                    im, ox, oy = lv.hl[n]; im.save(f); json.dump([ox, oy], open(fm, "w"))


# ── camera ──────────────────────────────────────────────────────────────
def ease(x):
    x = max(0.0, min(1.0, x))
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a, b, k):
    return a + (b - a) * k


STRAIT = (56.45, 26.52)
RULER = ((56.34, 26.82), (56.37, 26.39))   # Larak Is. (Iran) ↔ Musandam tip (Oman)
s1, s2, s3, s4, s5, s6, s7, s8, s9 = (T[i][0] for i in range(1, 10))
# (time, lon, lat, view width in degrees)
CAM = [(0.0, 60, 24, 90), (0.9, 59, 24, 82), (3.0, 55.6, 26.3, 13.5), (s2, 55.6, 26.3, 13.5),
       (s3 - 0.3, 54.8, 26.2, 12.5), (s3 + 0.5, 55.6, 25.2, 15.5), (s4 - 0.2, 55.6, 25.2, 15.0),
       (s4 + 1.0, 56.42, 26.62, 2.3), (s5 - 0.4, 56.4, 26.6, 2.0), (s5 + 0.6, 53.8, 26.6, 12.5),
       (s6 - 0.2, 54.2, 26.4, 12.0), (s6 + 1.0, 63.5, 23.0, 30), (s7 - 0.2, 63.8, 23.0, 29),
       (s7 + 0.8, 56.4, 26.3, 4.6), (s8, 56.4, 26.3, 4.2), (DUR, 56.4, 26.3, 3.9)]


def camera(t):
    for (t0, *a), (t1, *b) in zip(CAM, CAM[1:]):
        if t <= t1:
            k = ease((t - t0) / (t1 - t0)) if t1 > t0 else 1
            x = lerp(a[0], b[0], k); y = lerp(merc(a[1]), merc(b[1]), k)
            vw = math.exp(lerp(math.log(a[2]), math.log(b[2]), k))
            return x, y, vw
    lon, lat, vw = CAM[-1][1:]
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
    """Map an image placed at level px (ox,oy) into the screen for view box vb (level px). Returns (sprite, dest) or None."""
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
        a = sp.getchannel("A").point(lambda v: int(v * alpha)); sp.putalpha(a)
    return sp, (int(round((ix0 - x0) * sx)), int(round((iy0 - y0) * sx)))


def map_frame(cam, hl_alpha):
    """Blend the two best levels for the current zoom and add country highlights."""
    need = W / cam[2]
    cands = [lv for lv in LEVELS if contains(lv, cam)]
    hi = [lv for lv in cands if lv.ppd >= need]
    lo = [lv for lv in cands if lv.ppd < need]
    pick = []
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
        pick = [(max(cands, key=lambda l: l.ppd) if cands else LEVELS[0], 1.0)]
    frames = []
    for lv, wgt in pick:
        if wgt <= 0.001:
            continue
        vb = view_px(lv, cam)
        img = lv.base.resize((W, H), Image.BILINEAR, box=vb).convert("RGBA")
        for n, a in hl_alpha.items():
            if a > 0.001 and n in lv.hl:
                r = crop_layer(*lv.hl[n], vb, a)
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


# ── text sprites ────────────────────────────────────────────────────────
@lru_cache(None)
def font(name, size, weight):
    f = ImageFont.truetype(FONT_DIR + name, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def MONT(size, weight=850):
    return font("Montserrat.ttf", size, weight)


@lru_cache(512)
def rich_sprite(markup, size, weight=850, stroke=8, shadow=True, maxw=980, align="center", lh=1.18, spacing=0):
    """markup: lines split by '|', colour tags {y}{o}{r}{c}{n}{w} ... {/}. Returns RGBA sprite."""
    cmap = {"y": YELLOW, "o": ORANGE, "r": RED, "c": CYAN, "w": WHITE, "n": NAVY, "g": (120, 255, 160)}
    f = MONT(size, weight)
    lines = []
    for raw in markup.split("|"):
        segs, col, buf, i = [], WHITE, "", 0
        while i < len(raw):
            if raw[i] == "{":
                j = raw.index("}", i)
                if buf:
                    segs.append((buf, col)); buf = ""
                tag = raw[i + 1:j]
                col = WHITE if tag == "/" else cmap[tag]
                i = j + 1
            else:
                buf += raw[i]; i += 1
        if buf:
            segs.append((buf, col))
        lines.append(segs)
    widths = [sum(f.getlength(s) + spacing * len(s) for s, _ in ln) for ln in lines]
    lhpx = int(size * lh)
    pad = stroke + 24
    sw, sh = int(max(widths)) + 2 * pad, lhpx * len(lines) + 2 * pad
    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    if shadow:
        sh_img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh_img)
    d = ImageDraw.Draw(img)
    for li, (ln, wd) in enumerate(zip(lines, widths)):
        x = pad + ((max(widths) - wd) / 2 if align == "center" else 0)
        y = pad + li * lhpx + lhpx / 2
        for s, c in ln:
            if spacing:
                for ch in s:
                    if shadow:
                        ds.text((x + 3, y + 7), ch, font=f, anchor="lm", fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
                    d.text((x, y), ch, font=f, anchor="lm", fill=c, stroke_width=stroke, stroke_fill=(8, 14, 34))
                    x += f.getlength(ch) + spacing
            else:
                if shadow:
                    ds.text((x + 3, y + 7), s, font=f, anchor="lm", fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
                d.text((x, y), s, font=f, anchor="lm", fill=c, stroke_width=stroke, stroke_fill=(8, 14, 34))
                x += f.getlength(s)
    if shadow:
        sh_img = sh_img.filter(ImageFilter.GaussianBlur(7))
        sh_img.alpha_composite(img); img = sh_img
    return img


def put(img, sprite, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.003:
        return
    sp = sprite
    if abs(scale - 1) > 0.01:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.BILINEAR)
    if alpha < 0.997:
        sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))


def pop(t, a, dur=0.35, amt=0.18):
    """scale for a pop-in starting at a"""
    k = (t - a) / dur
    if k < 0:
        return 1 - amt
    if k > 1:
        return 1.0
    return 1 + amt * math.sin(k * math.pi) * (1 - k) * 2.2 - amt * (1 - k) ** 3


def vis(t, a, b, fi=0.22, fo=0.22):
    return min(ramp(t, a, a + fi), 1 - ramp(t, b - fo, b))


# ── prebuilt overlays ───────────────────────────────────────────────────
def vertical_shade():
    a = np.zeros((H, W), np.float32)
    y = np.arange(H)[:, None] / H
    a += np.clip((0.38 - y) / 0.38, 0, 1) ** 1.6 * 150       # top: caption readability
    a += np.clip((y - 0.80) / 0.20, 0, 1) ** 1.5 * 120       # bottom
    xx = (np.arange(W)[None, :] / W - 0.5) * 2
    a += (np.abs(xx) ** 3) * 50
    out = np.zeros((H, W, 4), np.uint8); out[..., :3] = (6, 14, 36)
    out[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


SHADE = None
LOGO_SMALL = None


def radial(rgb, r, power=2.0):
    s = 2 * r
    yy, xx = np.mgrid[0:s, 0:s]
    d = np.sqrt((xx - r + .5) ** 2 + (yy - r + .5) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** power * 255
    out = np.zeros((s, s, 4), np.uint8); out[..., :3] = rgb; out[..., 3] = a.astype(np.uint8)
    return Image.fromarray(out, "RGBA")


RED_GLOW = None


# ── ships ───────────────────────────────────────────────────────────────
GULF = [(55.0, 26.2), (55.8, 26.3), (56.2, 26.6), (56.6, 26.62), (56.95, 26.25), (57.3, 25.6),
        (57.9, 24.9), (58.9, 24.0), (60.5, 23.0)]
TO_JAM = [(63.0, 22.4), (66.0, 22.0), (68.4, 22.4), (69.3, 22.65)]
TO_BOM = [(64.5, 21.0), (68.5, 19.8), (72.4, 18.95)]
TO_SEA = [(61.5, 19.0), (62.5, 14.0)]
ORIGINS = {
    "kuwait": [(48.6, 29.3), (49.6, 28.6), (50.8, 27.6), (52.2, 26.9), (53.8, 26.5)],
    "rastanura": [(50.35, 26.75), (50.8, 27.0), (52.2, 26.9), (53.8, 26.5)],
    "raslaffan": [(51.75, 26.1), (52.6, 26.35), (53.8, 26.5)],
    "jebelali": [(54.9, 25.2), (55.3, 25.75)],
}


def make_path(pts):
    pts = [(x, merc(y)) for x, y in pts]
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    return pts, np.concatenate([[0], np.cumsum(seg)])


def path_at(path, d):
    pts, cum = path
    d = max(0.0, min(cum[-1], d))
    i = min(int(np.searchsorted(cum, d, side="right")) - 1, len(pts) - 2)
    k = (d - cum[i]) / max(cum[i + 1] - cum[i], 1e-9)
    x = lerp(pts[i][0], pts[i + 1][0], k); y = lerp(pts[i][1], pts[i + 1][1], k)
    return x, y, math.atan2(-(pts[i + 1][1] - pts[i][1]), pts[i + 1][0] - pts[i][0])


def chaikin(pts, n=3):
    for _ in range(n):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        out.append(pts[-1]); pts = out
    return pts


SHIPS = []
routes = [("kuwait", TO_JAM), ("rastanura", TO_BOM), ("raslaffan", TO_SEA), ("jebelali", TO_JAM),
          ("rastanura", TO_SEA), ("kuwait", TO_BOM), ("raslaffan", TO_JAM), ("jebelali", TO_BOM)]
rng = np.random.default_rng(7)
for i in range(44):
    o, tail = routes[i % len(routes)]
    pts = ORIGINS[o] + GULF[(1 if o == "jebelali" else 0):] + tail
    if o == "jebelali":
        pts = ORIGINS[o] + GULF[1:] + tail
    jitter = rng.uniform(-0.05, 0.05)
    pts = [(x, y + jitter * (0.4 if 55.6 < x < 57.2 else 1.0)) for x, y in pts]
    path = make_path(chaikin(pts))
    SHIPS.append({"path": path, "t0": 4.0 + i * 0.62 + rng.uniform(-.2, .2), "survivor": i in (35, 38),
                  "hull": [(170, 32, 40), (30, 60, 120), (40, 40, 48), (200, 90, 20)][i % 4]})
SPEED = 1.9   # merc-degrees per second of sim time


def sim_rate(t):
    r = 1.0
    if t > s7 - 0.4:
        r = lerp(1.0, 0.28, ramp(t, s7 - 0.4, s7 + 0.6))
    if t > s7 + 2.2:
        r = lerp(0.28, 0.0, ramp(t, s7 + 2.2, s7 + 3.6))
    return r


TAU = np.concatenate([[0], np.cumsum([sim_rate(i / FPS) / FPS for i in range(int(DUR * FPS) + 2)])])


def tau(t):
    return TAU[min(int(t * FPS), len(TAU) - 1)]


def ship_poly(x, y, ang, L):
    wdt = L * 0.26
    pts = [(L * 0.5, 0), (L * 0.32, -wdt / 2), (-L * 0.5, -wdt / 2), (-L * 0.5, wdt / 2), (L * 0.32, wdt / 2)]
    c, s = math.cos(ang), math.sin(ang)
    return [(x + px * c - py * s, y + px * s + py * c) for px, py in pts]


@lru_cache(16)
def ship_sprite(col):
    k = 4; Lp, Wp = 120 * k, 34 * k
    im = Image.new("RGBA", (Lp + 8 * k, Wp + 8 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ox, oy = 4 * k, 4 * k
    hull = [(ox + Lp, oy + Wp / 2), (ox + Lp * 0.84, oy), (ox + Lp * 0.06, oy), (ox, oy + Wp * 0.18), (ox, oy + Wp * 0.82), (ox + Lp * 0.06, oy + Wp), (ox + Lp * 0.84, oy + Wp)]
    d.polygon(hull, fill=(255, 255, 255))
    inner = [(ox + Lp - 6 * k, oy + Wp / 2), (ox + Lp * 0.83, oy + 4 * k), (ox + Lp * 0.07, oy + 4 * k), (ox + 4 * k, oy + Wp * 0.24), (ox + 4 * k, oy + Wp * 0.76), (ox + Lp * 0.07, oy + Wp - 4 * k), (ox + Lp * 0.83, oy + Wp - 4 * k)]
    d.polygon(inner, fill=col)
    dk = tuple(int(c * 0.65) for c in col)
    d.rectangle((ox + Lp * 0.24, oy + Wp * 0.42, ox + Lp * 0.86, oy + Wp * 0.58), fill=dk)       # pipeline
    for q in (0.34, 0.5, 0.66, 0.8):
        d.ellipse((ox + Lp * q - 4 * k, oy + Wp / 2 - 4 * k, ox + Lp * q + 4 * k, oy + Wp / 2 + 4 * k), fill=(235, 235, 235))
    d.rounded_rectangle((ox + Lp * 0.05, oy + Wp * 0.16, ox + Lp * 0.2, oy + Wp * 0.84), 3 * k, fill=(250, 250, 250))  # bridge
    d.rectangle((ox + Lp * 0.08, oy + Wp * 0.38, ox + Lp * 0.12, oy + Wp * 0.62), fill=(30, 30, 30))      # funnel
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


SHIP_GLOW = None


def draw_ships(draw, t, cam, ss, alpha, sprites):
    if alpha <= 0:
        return
    tt = tau(t)
    vw = cam[2]
    L = max(44, min(78, 1080 / vw * 0.62)) * ss
    stopped = ramp(t, s7 + 2.0, s7 + 3.4)
    for sh in SHIPS:
        d = (tt - sh["t0"]) * SPEED
        if d <= 0 or d >= sh["path"][1][-1]:
            continue
        a = alpha
        if not sh["survivor"]:
            a *= 1 - ramp(t, s7 + 1.6, s7 + 3.2)
        if a <= 0.01:
            continue
        x, y, ang = path_at(sh["path"], d)
        sx, sy = to_screen(x, inv_merc(y), cam)
        sx *= ss; sy *= ss
        if not (-200 < sx < W * ss + 200 and -200 < sy < H * ss + 200):
            continue
        # wake trail
        trail = []
        for k in range(14):
            dd = d - k * vw * 0.0065
            if dd < 0:
                break
            xx, yy, _ = path_at(sh["path"], dd)
            px, py = to_screen(xx, inv_merc(yy), cam)
            trail.append((px * ss, py * ss))
        wake = (1 - stopped) if not sh["survivor"] else (1 - stopped)
        for k in range(len(trail) - 1):
            f = 1 - k / len(trail)
            draw.line([trail[k], trail[k + 1]], fill=(215, 248, 255, int(190 * f * a * wake)), width=int(L * 0.22 * f + 2))
        col = sh["hull"] if (stopped < 0.5 or sh["survivor"]) else (110, 112, 122)
        sprites.append((sx / ss, sy / ss, ang, L / ss, col, a))


def glow_line(draw, pts, color, width, alpha, ss):
    if alpha <= 0 or len(pts) < 2:
        return
    for w_, a_ in ((width * 4, 0.14), (width * 2.2, 0.3), (width, 1.0)):
        draw.line(pts, fill=color + (int(255 * a_ * alpha),), width=int(w_ * ss), joint="curve")


def arrow_head(draw, tip, ang, size, color, alpha):
    c, s = math.cos(ang), math.sin(ang)
    p = [(tip[0] + size * c, tip[1] + size * s), (tip[0] - size * .6 * c + size * .55 * s, tip[1] - size * .6 * s - size * .55 * c),
         (tip[0] - size * .6 * c - size * .55 * s, tip[1] - size * .6 * s + size * .55 * c)]
    draw.polygon(p, fill=color + (int(255 * alpha),))


FLOW = chaikin([(50.2, 27.9), (52.2, 26.95), (54.4, 26.35), (55.8, 26.25), (56.3, 26.48), (56.6, 26.5), (57.0, 26.0), (57.6, 25.2), (58.7, 24.2), (60.2, 23.0), (61.5, 21.0)], 3)


# ── frame ───────────────────────────────────────────────────────────────
def frame(t):
    global SHADE, LOGO_SMALL, RED_GLOW
    if SHADE is None:
        SHADE = vertical_shade()
        LOGO_SMALL = Image.open(LOGO_DIR + "logo.png").convert("RGBA").resize((86, 79), Image.LANCZOS)
        RED_GLOW = radial((255, 40, 40), 220, 1.6)
    cam = camera(t)
    hl = {"Iran": ramp(t, s2 + 0.1, s2 + 0.5) * (1 - ramp(t, s5 - 0.2, s5 + 0.4)),
          "Oman": ramp(t, s2 + 0.5, s2 + 0.9) * (1 - ramp(t, s5 - 0.2, s5 + 0.4)),
          "India": ramp(t, s6 + 0.6, s6 + 1.1) * (1 - ramp(t, s7, s7 + 0.6))}
    img = map_frame(cam, hl)

    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    sc = lambda lon, lat: tuple(v * ss for v in to_screen(lon, lat, cam))

    # strait glow (hook + line 7)
    g1 = vis(t, 1.6, s2 + 0.3, 0.4, 0.5)
    g7 = ramp(t, s7 + 1.8, s7 + 2.4) * (1 - ramp(t, s8 - 0.1, s8 + 0.3))
    gl = max(g1, g7)
    if gl > 0:
        x, y = to_screen(*STRAIT, cam)
        pulse = 0.75 + 0.25 * math.sin(t * 7)
        r = (150 if t < s3 else 260) * pulse
        sp = RED_GLOW.resize((int(r * 2), int(r * 2)), Image.BILINEAR)
        put(img, sp, x, y, gl * pulse)

    # sea-route arrow (line 3)
    a3 = vis(t, s3 + 0.3, s4 + 0.2, 0.3, 0.4)
    if a3 > 0:
        prog = ease_out((t - s3 - 0.3) / 2.6)
        n = max(2, int(len(FLOW) * prog))
        pts = [sc(x, y) for x, y in FLOW[:n]]
        glow_line(d, pts, CYAN, 7, a3, ss)
        # moving dashes
        if n > 3:
            ang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
            arrow_head(d, pts[-1], ang, 26 * ss, CYAN, a3)

    # ruler (line 4)
    a4 = vis(t, s4 + 0.9, s5 + 0.1, 0.2, 0.4)
    if a4 > 0:
        p0 = sc(*RULER[0]); p1 = sc(*RULER[1])
        k = ease_out((t - s4 - 0.9) / 0.9)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        q0 = (lerp(mid[0], p0[0], k), lerp(mid[1], p0[1], k)); q1 = (lerp(mid[0], p1[0], k), lerp(mid[1], p1[1], k))
        glow_line(d, [q0, q1], YELLOW, 6, a4, ss)
        ang = math.atan2(q1[1] - q0[1], q1[0] - q0[0]); nx, ny = -math.sin(ang), math.cos(ang)
        for q in (q0, q1):
            d.line([(q[0] - nx * 26 * ss, q[1] - ny * 26 * ss), (q[0] + nx * 26 * ss, q[1] + ny * 26 * ss)], fill=YELLOW + (int(255 * a4),), width=7 * ss)
            d.ellipse([q[0] - 9 * ss, q[1] - 9 * ss, q[0] + 9 * ss, q[1] + 9 * ss], fill=WHITE + (int(255 * a4),))

    # ships
    sa = ramp(t, s5 - 0.1, s5 + 0.5) * (1 - ramp(t, s8 + 0.2, s8 + 0.8))
    ship_list = []
    draw_ships(d, t, cam, ss, sa, ship_list)

    # leader line for strait label (line 2)
    a2 = vis(t, s2 + 0.9, s3 - 0.1, 0.3, 0.3)
    if a2 > 0:
        x, y = sc(*STRAIT)
        d.line([(x, y), (x + 120 * ss, y - 150 * ss), (x + 200 * ss, y - 150 * ss)], fill=WHITE + (int(240 * a2),), width=4 * ss)
        d.ellipse([x - 10 * ss, y - 10 * ss, x + 10 * ss, y + 10 * ss], fill=RED + (int(255 * a2),), outline=WHITE + (int(255 * a2),), width=3 * ss)

    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    global SHIP_GLOW
    if SHIP_GLOW is None:
        SHIP_GLOW = radial((255, 214, 90), 64, 2.2)
    for x, y, ang, L, col, a in ship_list:
        g = SHIP_GLOW.resize((int(L * 1.5), int(L * 1.5)), Image.BILINEAR)
        put(img, g, x, y, a * 0.55)
        sp = ship_sprite(col)
        sp = sp.resize((int(L), max(4, int(L * sp.height / sp.width))), Image.LANCZOS)
        sp = sp.rotate(-math.degrees(ang), expand=True, resample=Image.BICUBIC)
        put(img, sp, x, y, a)
    img.alpha_composite(SHADE)

    # ── map labels ──
    def label(txt, lon, lat, a, size=40, col="{w}", spacing=4, weight=800, dy=0):
        if a > 0:
            x, y = to_screen(lon, lat, cam)
            put(img, rich_sprite(col + txt, size, weight, 6, True, spacing=spacing), x, y + dy, a)

    a_c = vis(t, s2 + 0.3, s5 - 0.1, 0.3, 0.3)
    label("IRAN", 56.2, 29.6, a_c * ramp(t, s2 + 0.3, s2 + 0.7), 58, spacing=8)
    label("OMAN", 57.2, 21.8, a_c * ramp(t, s2 + 0.6, s2 + 1.0), 50, spacing=8)
    small = vis(t, s3 - 0.5, s5 - 0.1, 0.3, 0.3)
    label("UAE", 54.2, 23.7, small * 0.9, 30)
    label("SAUDI ARABIA", 49.6, 23.4, small * 0.9, 30)
    label("QATAR", 51.2, 25.2, small * 0.9, 26)
    sea = vis(t, s3 + 0.2, s4 + 0.4, 0.3, 0.3)
    label("Persian Gulf", 51.7, 27.75, sea, 36, "{c}", 2, 700)
    label("Gulf of Oman", 58.6, 25.0, sea * ramp(t, s3 + 0.9, s3 + 1.2), 34, "{c}", 2, 700)
    label("Arabian Sea", 60.2, 20.2, sea * ramp(t, s3 + 1.6, s3 + 1.9), 38, "{c}", 2, 700)
    if a2 > 0:
        x, y = to_screen(*STRAIT, cam)
        put(img, rich_sprite("{y}STRAIT OF|{y}HORMUZ", 40, 900, 6, True), x + 290, y - 150, a2, pop(t, s2 + 0.9))
    a_close = vis(t, s4 + 0.8, s5 - 0.2, 0.3, 0.3)
    label("IRAN", 56.9, 27.15, a_close, 44, "{o}", 6)
    label("OMAN", 56.15, 25.95, a_close, 40, "{g}", 6)
    label("(Musandam)", 56.15, 25.82, a_close * 0.9, 24, "{w}", 1, 600)
    if a4 > 0:
        p0 = to_screen(*RULER[0], cam); p1 = to_screen(*RULER[1], cam)
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        put(img, pill_sprite("~33 km", 58), mx + 175, my, a4, pop(t, s4 + 1.5, 0.4, 0.3))
    a6 = vis(t, s6 + 0.7, s7 + 0.2, 0.3, 0.3)
    label("INDIA", 74.8, 20.6, a6, 60, "{y}", 8)
    label("PAKISTAN", 67.5, 28.0, a6 * 0.8, 26)

    # ── captions (top) ──
    CAP_Y = 360
    def cap(markup, a, b, size=66, y=CAP_Y, amt=0.12):
        k = vis(t, a, b, 0.18, 0.2)
        if k > 0:
            sp = rich_sprite(markup, size)
            put(img, sp, W / 2, y + (1 - ramp(t, a, a + 0.25)) * 26, k, pop(t, a, 0.3, amt) * min(1.0, 860 / max(1, sp.width - 64)))

    # hook
    k = vis(t, 0.05, s2 - 0.1, 0.15, 0.2)
    if k > 0:
        put(img, rich_sprite("Duniya ka sabse", 64), W / 2, 330, k, pop(t, 0.05, 0.3))
        put(img, rich_sprite("{r}KHATARNAK", 116, 900, 10), W / 2, 450, k, pop(t, 0.45, 0.35, 0.3))
        sp = rich_sprite("{n}33 km!", 96, 900, 0, False)
        kk = ramp(t, 1.0, 1.25) * k
        if kk > 0:
            bw, bh = sp.width - 10, sp.height - 30
            pill = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
            ImageDraw.Draw(pill).rounded_rectangle((0, 0, bw - 1, bh - 1), 34, fill=YELLOW)
            pill.alpha_composite(sp, ((bw - sp.width) // 2, (bh - sp.height) // 2))
            put(img, pill, W / 2, 590, kk, pop(t, 1.0, 0.35, 0.3))
    cap("{o}STRAIT OF HORMUZ|Iran aur Oman ke beech", s2, s3 - 0.05)
    cap("Persian Gulf ka|{c}iklauta{/} samudri raasta", s3, s4 - 0.05)
    cap("Sabse patli jagah|sirf {y}~33 km!", s4, s5 - 0.05)
    k = vis(t, s4 + 2.6, s5 - 0.05, 0.2, 0.2)
    if k > 0:
        put(img, rich_sprite("lagbhag {y}Delhi se Gurugram{/} jitni!", 46, 800, 6), W / 2, 1600, k, pop(t, s4 + 2.6))
    cap("Duniya ka {y}~20%{/} tel|yahin se guzarta tha", s5, s6 - 0.05)
    k = vis(t, s5 + 0.3, s6 - 0.05, 0.2, 0.2)
    if k > 0:
        put(img, rich_sprite("(2026 crisis se pehle · EIA)", 30, 600, 4), W / 2, 505, k * 0.9)
    cap("{y}India{/} ka crude oil + LPG|bhi isi raaste se", s6, s7 - 0.05)
    cap("Pehle roz {c}~85 jahaz{/}...|2026 mein {r}gine-chune!", s7, s8 - 0.05)
    # ship counter
    k = vis(t, s7 + 0.4, s8 - 0.05, 0.25, 0.2)
    if k > 0:
        n = int(round(lerp(85, 3, ease((t - s7 - 2.0) / 1.6))))
        colr = "{c}" if n > 40 else ("{y}" if n > 12 else "{r}")
        put(img, rich_sprite(f"{colr}{n}", 150, 900, 10), W / 2 - 40, 1420, k, pop(t, s7 + 0.4, 0.35, 0.25))
        put(img, rich_sprite("jahaz /|din", 40, 800, 6), W / 2 + 170, 1430, k)
        put(img, rich_sprite("Source: IMF PortWatch", 26, 600, 4), W / 2, 1560, k * 0.85)

    # quiz card
    kq = ramp(t, s8 - 0.05, s8 + 0.35) * (1 - ramp(t, s9 - 0.25, s9 + 0.1))
    if kq > 0:
        dim = Image.new("RGBA", (W, H), NAVY + (int(170 * kq),))
        img.alpha_composite(dim)
        card = quiz_card()
        put(img, card, W / 2, 960 + (1 - kq) * 140, kq, 860 / 940)
        chev = (math.sin(t * 8) + 1) * 8
        put(img, rich_sprite("{y}Comment your answer!", 50, 900, 7), W / 2, 1480 + chev * 0.3, kq * ramp(t, s8 + 1.0, s8 + 1.3))
        put(img, rich_sprite("Answer kal comments mein", 34, 700, 5), W / 2, 1560, kq * ramp(t, s8 + 1.4, s8 + 1.7))

    # end card
    ke = ramp(t, s9 - 0.2, s9 + 0.25)
    if ke > 0:
        put(img, end_card(), W / 2, H / 2 + (1 - ke) * 60, ke)

    # watermark
    put(img, LOGO_SMALL, W / 2, 150, 0.95 * (1 - ke))   # top centre: corners get cut on tall phones
    return img.convert("RGB")


@lru_cache(16)
def pill_sprite(txt, size, bg=YELLOW, fg=NAVY):
    f = MONT(size, 900)
    tw = int(f.getlength(txt)); bw, bh = tw + size, int(size * 1.45)
    c = Image.new("RGBA", (bw + 30, bh + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 21, 15 + bw, 21 + bh), bh // 2, fill=(0, 0, 0, 140))
    sh = sh.filter(ImageFilter.GaussianBlur(6)); c.alpha_composite(sh)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((15, 15, 15 + bw, 15 + bh), bh // 2, fill=bg)
    d.text((15 + bw / 2, 15 + bh / 2), txt, font=f, anchor="mm", fill=fg)
    return c


@lru_cache(1)
def quiz_card():
    cw, chh = 940, 760
    c = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, cw - 1, chh - 1), 44, fill=(255, 255, 255, 250))
    d.rounded_rectangle((cw // 2 - 190, 34, cw // 2 + 190, 104), 35, fill=ORANGE)
    f = MONT(36, 900)
    d.text((cw // 2, 70), "EXAM QUESTION", font=f, anchor="mm", fill=WHITE)
    fq = MONT(54, 850)
    d.text((cw // 2, 180), "Duniya ka SABSE BADA", font=fq, anchor="mm", fill=NAVY)
    d.text((cw // 2, 246), "oil chokepoint kaunsa?", font=fq, anchor="mm", fill=NAVY)
    opts = ["Strait of Hormuz", "Strait of Malacca", "Suez Canal", "Bab-el-Mandeb"]
    fo = MONT(42, 750); fl = MONT(40, 900)
    for i, o in enumerate(opts):
        y = 330 + i * 102
        d.rounded_rectangle((50, y, cw - 50, y + 82), 41, fill=(236, 241, 250), outline=(205, 215, 235), width=3)
        d.ellipse((62, y + 10, 124, y + 72), fill=NAVY)
        d.text((93, y + 41), "ABCD"[i], font=fl, anchor="mm", fill=WHITE)
        d.text((150, y + 41), o, font=fo, anchor="lm", fill=NAVY)
    return c


@lru_cache(1)
def end_card():
    c = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    a = np.zeros((H, W, 4), np.uint8); a[..., :3] = (255, 255, 255)
    y = np.arange(H)[:, None] / H
    tint = np.clip((y - 0.55) / 0.45, 0, 1)
    a[..., 0] = (255 - tint * 20).astype(np.uint8); a[..., 1] = (255 - tint * 14).astype(np.uint8); a[..., 2] = 255
    a[..., 3] = 255
    c = Image.fromarray(np.broadcast_to(a, (H, W, 4)).copy(), "RGBA")
    logo = Image.open(LOGO_DIR + "logo_full.png").convert("RGBA")
    lw = 760; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    c.alpha_composite(logo, ((W - lw) // 2, 940 - logo.height))
    d = ImageDraw.Draw(c)
    d.text((W / 2, 1060), "@thesmartstudyindia", font=MONT(48, 800), anchor="mm", fill=NAVY)
    d.rounded_rectangle((W / 2 - 300, 1140, W / 2 + 300, 1240), 50, fill=ORANGE)
    d.text((W / 2, 1190), "FOLLOW", font=MONT(52, 900), anchor="mm", fill=WHITE)
    d.text((W / 2, 1310), "Daily Map Facts + Current Affairs", font=MONT(38, 700), anchor="mm", fill=(60, 72, 110))
    d.text((W / 2, 1780), "Map: Natural Earth (official Indian boundary) · Relief: NASA", font=MONT(24, 600), anchor="mm", fill=(140, 150, 170))
    return c


# ── sound effects (synthesised) mixed under the voice-over ─────────────
def sfx_track(sr=24000):
    n = int(DUR * sr); out = np.zeros(n, np.float32)
    rng = np.random.default_rng(3)

    def add(sig, t0, g):
        s = int(t0 * sr); e = min(n, s + len(sig)); out[s:e] += sig[:e - s] * g

    def whoosh(dur=0.8):
        m = int(dur * sr); x = rng.standard_normal(m).astype(np.float32)
        env = np.sin(np.linspace(0, np.pi, m)) ** 2
        y = np.zeros(m, np.float32); acc = 0.0
        cut = 0.015 + 0.2 * env
        for i in range(m):
            acc += cut[i] * (x[i] - acc); y[i] = acc
        return y / (np.abs(y).max() + 1e-9) * env

    def boom():
        m = int(1.2 * sr); tt = np.arange(m) / sr
        return (np.sin(2 * np.pi * (55 * tt + 30 * (1 - np.exp(-tt * 8)) / 8)) * np.exp(-tt * 3.5)).astype(np.float32)

    def popf(f=880):
        m = int(0.16 * sr); tt = np.arange(m) / sr
        return (np.sin(2 * np.pi * f * tt * (1 + 2.5 * tt)) * np.exp(-tt * 30)).astype(np.float32)

    def horn():
        m = int(1.6 * sr); tt = np.arange(m) / sr
        env = np.clip(tt / 0.08, 0, 1) * np.clip((1.6 - tt) / 0.4, 0, 1)
        sig = sum(np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 for f in (98, 98.6, 147))
        y = np.zeros(m, np.float32); acc = 0.0
        for i in range(m):
            acc += 0.05 * (sig[i] - acc); y[i] = acc
        return y / (np.abs(y).max() + 1e-9) * env

    def tick():
        m = int(0.03 * sr); tt = np.arange(m) / sr
        return (np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 200)).astype(np.float32)

    add(boom(), 0.35, 0.55); add(whoosh(1.0), 0.6, 0.25)
    for tw in (s3 - 0.3, s4, s5 - 0.4, s6 - 0.2, s7 - 0.2):
        add(whoosh(0.9), tw, 0.22)
    for tp, f in ((0.05, 700), (0.45, 900), (1.0, 1100), (s2, 880), (s2 + 0.9, 990), (s3, 880), (s4 + 1.5, 1200),
                  (s5, 880), (s6, 880), (s6 + 0.7, 990), (s7, 880), (s8, 1100), (s9, 880)):
        add(popf(f), tp, 0.18)
    add(horn(), s5 + 0.4, 0.22)
    for i in range(24):
        add(tick(), s7 + 2.0 + i * 1.6 / 24, 0.12)
    add(boom(), s7 + 3.6, 0.35)
    return out


def mix_audio(path):
    import soundfile as sf
    vo, sr = sf.read(OUT + "voiceover.wav", dtype="float32")
    n = int(DUR * sr)
    v = np.zeros(n, np.float32); v[:min(n, len(vo))] = vo[:n]
    mix = v * 1.0   # voice only, no sound effects (sfx_track kept but unused)
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    sf.write(path, mix, sr)


def render_frame_bytes(i):
    return frame(i / FPS).tobytes()


if __name__ == "__main__":
    build_levels()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    from multiprocessing import Pool
    mix_audio(OUT + "mix.wav")
    out = OUT + "hormuz_reel.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", OUT + "mix.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                         stdin=subprocess.PIPE)
    N = int(DUR * FPS)
    with Pool(2) as pool:
        for i, b in enumerate(pool.imap(render_frame_bytes, range(N), chunksize=6)):
            p.stdin.write(b)
            if i % 150 == 0:
                print("frame", i, "/", N, flush=True)
    p.stdin.close(); p.wait(); print("done", out)
