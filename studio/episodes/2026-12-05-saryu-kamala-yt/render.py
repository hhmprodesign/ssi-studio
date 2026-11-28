"""Saryu-Kamala Express — FULL YouTube video, 16:9 (1920×1080), ~2 min 45 s. Long cut of 2026-12-03-saryu-kamala-remake.
Same look as the Short: map first (India → tilt into India–Nepal), the Blender train on the map and in two cut-ins,
real photos where they help. Harsh's rules: map clearly visible, camera steady (no shake while routes draw),
one topic, no politicians' names/photos, no official logos.
Scenes (line numbers from script.py):
  1 map hook · 2 Blender cut-in "ab seedhi TRAIN!" · 3 Blender tracking shot + title · 4–5 launch / regular-service cards
  6–7 two photo cards (Ayodhya · Janakpur) · 8–12 3D map: route + train + 10 stops panel + Jaynagar
  13 Blender border pillar · 14 visa · 15–16 exam point map (Jaynagar–Kurtha) · 17 narrow vs broad gauge
  18–20 project phases map (Kurtha–Bijalpura, Bardibas next) · 21 coaches · 22 timetable · 23 recap
  24–25 exam question + 5-second timer + answer (the 5 states light up) · 26 subscribe card
Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math, re
from functools import lru_cache
os.environ["STUDIO_ASPECT"] = "16:9"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import numpy as np
import shapefile
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import shape
from shapely.ops import linemerge
import mapkit as mk
import train3d as t3
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE)

assert (W, H) == (1920, 1080) and (t3.W, t3.H) == (W, H)
OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
os.makedirs(OUT + "cache", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: a for i, (a, b) in T.items()}; E = {i: b for i, (a, b) in T.items()}
DUR = round(E[26] + 3.0, 2)
WH = 0.15
DEEP = (6, 18, 46)
VIOLET = (170, 120, 255); TEAL = (40, 200, 170)

# word beats (from pauses in the Parvati clips)
INDIA_W, NEPAL_W, FLIGHT_W, BUS_W = S[1] + 0.05, S[1] + 0.75, 1.77, 2.57
AAJ_W, KAHANI_W, EXAMP_W = 7.21, 8.05, 9.03
PM_W, MILKAR_W, JHANDI_W = 12.67, 14.6, 16.81
TRNO_W, NO1_W, NO2_W = 21.92, 22.84, 25.15
SARYU_W, KAMALA_W = 28.77, 30.39
RAM_W, SITA_W = 32.66, 34.94
KM_W, HRS_W = 39.65, 41.27
UP_W, BIHAR_W, NEPAL9_W, STOPS_W = S[9] + 0.05, 45.39, 46.24, 47.29
STOP_BEATS = [49.1, 50.47, 51.36, 52.04, 52.97, 54.41, 55.15, 55.85, 56.56, 57.21]
JAY_W, MADH_W = 60.34, 60.96
BORDER_W, STATION_W, INARWA_W = 64.42, 65.96, 67.23
NAHI_W, KAAFI_W, TREATY_W = 69.63, 70.62, 73.27
LINE_W, KM35_W, FIRST_W = 78.94, 80.36, 84.78
BROAD_W = 92.65
P2_W, KM17_W, JUL_W = 96.21, 97.57, 99.44
PROJ_W, KM68_W, INDIA_PAYS_W = 103.4, 106.2, 108.91
AC_W = 117.33
TUE_W, NTIME_W, WAPSI_W, SAT_W = 123.17, 126.68, 128.2, 128.91
RECAP_BEATS = [131.47, 132.96, 135.32, 136.9]
STATE_BEATS = [151.9, 152.6, 153.64, 154.37, 155.5]

SCENES = [("map1", -9, S[2] - WH), ("hook", S[2] - WH, S[3] - WH), ("name", S[3] - WH, S[4] - WH),
          ("dates", S[4] - WH, S[6] - WH), ("photos", S[6] - WH, S[8] - WH), ("route", S[8] - WH, S[13] - WH),
          ("border", S[13] - WH, S[14] - WH), ("visa", S[14] - WH, S[15] - WH), ("line", S[15] - WH, S[17] - WH),
          ("gauge", S[17] - WH, S[18] - WH), ("phases", S[18] - WH, S[21] - WH), ("coaches", S[21] - WH, S[22] - WH),
          ("timetable", S[22] - WH, S[23] - WH), ("recap", S[23] - WH, S[24] - WH), ("quiz", S[24] - WH, DUR + 9)]
SHOT0 = {"hook": S[2] - WH - 0.05, "name": S[3] - WH, "border": STATION_W - 3.25}

# ── photos (Wikimedia Commons, credited on screen) ──────────────────────
CRED = {c["file"]: c for c in json.load(open(os.path.join(HERE, "assets", "credits.json")))}
AYO_PH, JNK_PH, JNK_NIGHT, LHB_PH = "ayodhya_ghat_05.jpg", "janaki_mandir_05.jpg", "janaki_mandir_07.jpg", "lhb_train_07.jpg"


def cred_text(f):
    c = CRED[f]
    m = re.search(r"(19|20)\d\d", c.get("date") or ""); yr = m.group(0) if m else ""
    return f"Photo: {c['artist']} · Wikimedia Commons · {c['license']}" + (f" · {yr}" if yr else "")


@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


@lru_cache(6)
def blurred_bg(name, dark=0.55):
    im = photo(name)
    sc = max(W / im.width, H / im.height)
    b = im.resize((int(im.width * sc) + 2, int(im.height * sc) + 2), Image.BICUBIC)
    b = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
    return Image.blend(b.filter(ImageFilter.GaussianBlur(26)), Image.new("RGB", (W, H), DEEP), dark).convert("RGBA")


def card(name, cw, ch, z=1.0, px=0.5, py=0.5, radius=30):
    im = photo(name); z = max(z, 1.0)
    sw = min(im.width, im.height * cw / ch) / z; sh = sw * ch / cw
    x0 = min(max(px * im.width - sw / 2, 0), im.width - sw); y0 = min(max(py * im.height - sh / 2, 0), im.height - sh)
    pic = im.resize((cw, ch), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh)).convert("RGBA")
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, fill=255)
    pic.putalpha(m)
    out = Image.new("RGBA", (cw + 100, ch + 100), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle((50, 64, 50 + cw, 64 + ch), radius, fill=(0, 0, 0, 170))
    out = out.filter(ImageFilter.GaussianBlur(18))
    ring = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, outline=(255, 255, 255, 210), width=5)
    out.alpha_composite(pic, (50, 50)); out.alpha_composite(ring, (50, 50))
    return out


# ── shared effects / text ───────────────────────────────────────────────
@lru_cache(1)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W * 0.6), (yy - H / 2) / (H * 0.62))
    a = np.clip((r - 0.6) / 0.6, 0, 1) ** 1.6 * 190
    lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (2, 6, 20); lay[..., 3] = a.astype(np.uint8)
    return Image.fromarray(lay, "RGBA")


@lru_cache(2)
def shade_band(top=True, h=300, a=170):
    k = np.clip(1 - np.arange(h) / h, 0, 1) ** 1.4
    lay = np.zeros((h, W, 4), np.uint8); lay[..., :3] = (4, 10, 30); lay[..., 3] = (k * a).astype(np.uint8)[:, None]
    im = Image.fromarray(lay, "RGBA")
    return im if top else im.transpose(Image.FLIP_TOP_BOTTOM)


def bands(img, top=True, bottom=True):
    if top:
        img.alpha_composite(shade_band(True))
    if bottom:
        b = shade_band(False, 240, 150); img.alpha_composite(b, (0, H - b.height))


def dust(img, t, n=40, seed=5):
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        x = (rng.uniform(0, W) + t * rng.uniform(-14, 14)) % W
        y = (rng.uniform(0, H) - t * rng.uniform(10, 40)) % H
        r = rng.uniform(1, 3); tw = 0.5 + 0.5 * math.sin(t * rng.uniform(1, 3) + i)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 210, int(90 * tw)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))


def finish(img, t, dusty=True):
    if dusty:
        dust(img, t)
    img.alpha_composite(vignette())


def flash(img, t, t0, dur=0.35, peak=200):
    q = (t - t0) / dur
    if 0 <= q < 1:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(peak * (1 - q) ** 2))))


def shockwave(img, x, y, t, t0, col, rmax=420, dur=0.8):
    q = (t - t0) / dur
    if not 0 < q < 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for off in (0, 0.18):
        qq = q - off
        if qq > 0:
            r = 30 + rmax * ease_out(qq)
            d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(230 * (1 - qq)),), width=int(12 * (1 - qq)) + 2)
    img.alpha_composite(lay)


def radar(img, x, y, t, col, period=1.0, rmax=110):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(3):
        q = ((t / period) + k / 3) % 1
        r = 16 + rmax * q
        d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(220 * (1 - q)),), width=4)
    img.alpha_composite(lay)


def big(img, markup, size, x, y, k=1.0, sc=1.0, stroke=12, maxw=1500):
    if k <= 0:
        return
    sp = rich_sprite(markup, size, 950, stroke)
    put(img, sp, x, y, k, sc * min(1.0, maxw / max(1, sp.width - 60)))


def pill_at(img, text, size, bg, x, y, k, sc=1.0, fg=NAVY, x0=0, x1=W):
    if k <= 0:
        return
    sp = pill_sprite(text, size, bg, fg)
    half = sp.width * sc / 2 + 20
    put(img, sp, min(max(x, x0 + half), x1 - half), y, k, sc)


def source(img, txt):
    sp = rich_sprite(txt, 19, 650, 4)
    put(img, sp, sp.width / 2 + 6, H - 24, 0.8)


@lru_cache(8)
def stamp_sprite(txt, col, w=620, h=200):
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, h - 12), 34, outline=col + (255,), width=13, fill=(14, 8, 30, 150))
    f = mk.MONT(int(h * 0.56), 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, h / 2), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(30, 0, 60))
    return s.rotate(-5, expand=True, resample=Image.BICUBIC)


def stamp(img, txt, col, x, y, t, t0, w=620, h=200):
    if t > t0 - 0.05:
        put(img, stamp_sprite(txt, col, w, h), x, y, 1.0, lerp(1.9, 1.0, ease_out((t - t0 + 0.05) / 0.22)))


@lru_cache(2)
def tick(ok, s=140):
    im = Image.new("RGBA", (140, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((6, 6, 134, 134), fill=(40, 180, 90) if ok else (220, 40, 40), outline=WHITE, width=6)
    if ok:
        d.line((38, 72, 62, 98, 104, 46), fill=WHITE, width=14, joint="curve")
    else:
        d.line((44, 44, 96, 96), fill=WHITE, width=14); d.line((44, 96, 96, 44), fill=WHITE, width=14)
    return im if s == 140 else im.resize((s, s), Image.LANCZOS)


@lru_cache(4)
def x_stamp(txt):
    """'na FLIGHT' pill with a red ✗ badge on its left."""
    pl = pill_sprite(txt, 60, WHITE, NAVY)
    bd = tick(False, 104)
    s = Image.new("RGBA", (pl.width + 86, max(pl.height, 104) + 10), (0, 0, 0, 0))
    s.alpha_composite(pl, (86, (s.height - pl.height) // 2)); s.alpha_composite(bd, (0, (s.height - 104) // 2))
    return s


@lru_cache(8)
def panel_box(w, h, title=None, col=YELLOW):
    p = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rounded_rectangle((20, 20, w + 20, h + 20), 30, fill=(8, 18, 48, 220), outline=(120, 160, 230, 120), width=3)
    if title:
        d.text((w / 2 + 20, 62), title, font=mk.MONT(28, 900), anchor="mm", fill=col)
    return p


# ── Blender frames ──────────────────────────────────────────────────────
B3D = os.path.join(OUT, "b3d")


@lru_cache(12)
def _bimg(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2))
    return im


def bframe(shot, t):
    """Blender frame of a shot at video time t (nearest rendered frame; holds the first/last)."""
    d = os.path.join(B3D, shot)
    i = int(round((t - SHOT0[shot]) * 30)) + 1
    for k in [0, -1, 1, -2, 2, -3, 3]:
        j = min(max(i + k, 1), 999)
        f = os.path.join(d, f"{j:04d}.png")
        if os.path.exists(f):
            return _bimg(f).convert("RGBA")
    fs = sorted(x for x in os.listdir(d) if x.endswith(".png")) if os.path.isdir(d) else []
    if fs:
        last = fs[-1] if i > int(fs[-1][:4]) else fs[0]
        return _bimg(os.path.join(d, last)).convert("RGBA")
    return Image.new("RGBA", (W, H), DEEP + (255,))


# ── 3D map: textures, geo camera, route, train sprites ─────────────────
LV_I = mk.Level("I", 62.0, 103.0, 5.0, 37.5, 120)            # all of India (wider for 16:9)
LV_W = mk.Level("C2", 72.0, 96.0, 19.0, 33.5, 330)           # India–Nepal (large, so its edges never show)
LV_Z = mk.Level("Z4", 84.0, 88.8, 25.2, 28.5, 1300)          # Jaynagar · border · Janakpur · Kurtha · Bardibas
STOPS = [("Ayodhya", 82.145, 26.775), ("Ayodhya Dham", 82.205, 26.795), ("Mankapur", 82.23, 27.05), ("Basti", 82.73, 26.80),
         ("Gorakhpur", 83.37, 26.76), ("Narkatiaganj", 84.47, 27.10), ("Raxaul", 84.85, 26.98), ("Sitamarhi", 85.48, 26.59),
         ("Shisho", 85.87, 26.20), ("Madhubani", 86.07, 26.35), ("Jaynagar", 86.14, 26.59), ("Inarwa", 86.105, 26.64),
         ("Janakpur", 85.925, 26.73)]
STOP_NAMES = ["Ayodhya Dham", "Mankapur", "Basti", "Gorakhpur", "Narkatiaganj", "Raxaul", "Sitamarhi", "Shisho", "Madhubani", "Jaynagar"]
JAYNAGAR, INARWA, JANAKPUR = (86.14, 26.59), (86.105, 26.64), (85.925, 26.73)
KURTHA = (85.870, 26.775)
BIJALPURA = (85.86, 26.90)          # schematic positions (shown as "line schematic")
BARDIBAS = (85.895, 26.985)
GEO = {}
STATE_GEO = {}
QSTATES = ["Uttarakhand", "Uttar Pradesh", "Bihar", "West Bengal", "Sikkim"]
QSHORT = {"Uttar Pradesh": "UP"}
SPR_PPM = 512 / 30
_ready = False


def gxy(lon, lat):
    return lon, mk.merc(lat)


def to_tex(lv, gx, gy):
    return (gx - lv.X0) * lv.ppd, (lv.Y1 - gy) * lv.ppd


def chaikin_path(pts, passes=4):
    p = np.array(pts, float)
    for _ in range(passes):
        q = 0.75 * p[:-1] + 0.25 * p[1:]; r = 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.vstack([p[:1], np.column_stack([q, r]).reshape(-1, 2), p[-1:]])
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return p, cum


def make_tex(lv, fname, nepal_a=0.42):
    f = OUT + "cache/" + fname
    if os.path.exists(f):
        return Image.open(f).convert("RGB")
    india, nepal = mk.BYNAME["India"], mk.BYNAME["Nepal"]
    base = lv.base.convert("RGBA"); land = base.copy()
    tex = base.copy(); tex.alpha_composite(Image.new("RGBA", base.size, DEEP + (110,)))
    for geom, tint, ta in ((india, (255, 196, 110), 0.22), (nepal, (190, 150, 255), nepal_a)):
        m = Image.new("L", base.size, 0); md = ImageDraw.Draw(m)
        for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
            pts = [lv.px(x, y) for x, y in g.exterior.coords]
            if len(pts) > 2:
                md.polygon(pts, fill=255)
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); sh.putalpha(m.point(lambda v: int(v * 0.6)))
        tex.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (10, 16))
        l2 = land.copy(); l2.putalpha(m); tex.alpha_composite(l2)
        tl = Image.new("RGBA", base.size, tint + (0,)); tl.putalpha(m.point(lambda v: int(v * ta))); tex.alpha_composite(tl)
        edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.5))
        rim = Image.new("RGBA", base.size, (255, 240, 215, 0)); rim.putalpha(edge.point(lambda v: min(255, v * 3)))
        tex.alpha_composite(rim)
    tex = tex.convert("RGB"); tex.save(f)
    return tex


def setup():
    global _ready
    if _ready:
        return
    mk.build_levels([LV_I, LV_W, LV_Z], {}, OUT + "cache")
    GEO["tex"] = {"I": t3.Map3D(make_tex(LV_I, "tex3d_i.png", 0.45)), "C": t3.Map3D(make_tex(LV_W, "tex3d_c2.png")),
                  "Z": t3.Map3D(make_tex(LV_Z, "tex3d_z4.png", 0.38))}
    india, nepal = mk.BYNAME["India"], mk.BYNAME["Nepal"]
    g = india.boundary.intersection(nepal.buffer(0.02))
    g = linemerge(g) if g.geom_type == "MultiLineString" else g
    GEO["border"] = [[gxy(x, y) for x, y in l.simplify(0.004).coords] for l in (g.geoms if hasattr(g, "geoms") else [g]) if l.length > 0.01]
    GEO["path"], GEO["cum"] = chaikin_path([gxy(lo, la) for _, lo, la in STOPS])
    p = GEO["path"]

    def s_of(lo, la):
        q = np.array(gxy(lo, la)); return float(GEO["cum"][int(np.argmin(np.hypot(*(p - q).T)))])
    GEO["s"] = {n: s_of(lo, la) for n, lo, la in STOPS}
    GEO["kurtha"], _ = chaikin_path([gxy(*q) for q in (JAYNAGAR, INARWA, JANAKPUR, KURTHA)], 3)
    GEO["phase2"], _ = chaikin_path([gxy(*q) for q in (KURTHA, (85.86, 26.84), BIJALPURA)], 3)
    GEO["phase3"], _ = chaikin_path([gxy(*q) for q in (BIJALPURA, (85.875, 26.95), BARDIBAS)], 3)
    r = shapefile.Reader(os.path.join(HERE, "..", "..", ".cache", "naturalearth", "ne_10m_admin_1_states_provinces"))
    names = [f[0] for f in r.fields[1:]]
    ia, inn = names.index("adm0_a3"), names.index("name")
    for sr in r.iterShapeRecords():
        if sr.record[ia] == "IND" and sr.record[inn] in QSTATES:
            STATE_GEO[sr.record[inn]] = shape(sr.shape.__geo_interface__).simplify(0.01)
    assert set(STATE_GEO) == set(QSTATES), STATE_GEO.keys()
    _ready = True


def path_at(s, key="path"):
    p = GEO[key]
    cum = GEO["cum"] if key == "path" else np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    s = min(max(s, 0), cum[-1])
    i = max(0, min(int(np.searchsorted(cum, s)) - 1, len(cum) - 2))
    q = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-12)
    v = p[i] + (p[i + 1] - p[i]) * q
    return float(v[0]), float(v[1])


def geo_cam_keys(keys, t):
    if t <= keys[0][0]:
        k0 = k1 = keys[0]; q = 0
    elif t >= keys[-1][0]:
        k0 = k1 = keys[-1]; q = 0
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= t)
        k0, k1 = keys[i], keys[i + 1]; q = ease((t - k0[0]) / (k1[0] - k0[0]))
    lon, lat = lerp(k0[1], k1[1], q), lerp(k0[2], k1[2], q)
    dist = math.exp(lerp(math.log(k0[3]), math.log(k1[3]), q))
    return lon, lat, dist, lerp(k0[4], k1[4], q), lerp(k0[5], k1[5], q)


def tex_cam(lv, gc, fov=50):
    lon, lat, dist, pitch, yaw = gc
    tx, tz = lv.px(lon, lat)
    d = dist * lv.ppd
    p, y = math.radians(pitch), math.radians(yaw)
    pos = (tx + math.sin(y) * math.cos(p) * d, math.sin(p) * d, tz + math.cos(y) * math.cos(p) * d)
    return t3.Cam(pos, (tx, 0, tz), fov)


def ground_for(gc):
    dist = gc[2]

    def g(name, lv):
        return GEO["tex"][name].ground(tex_cam(lv, gc), sky=DEEP), tex_cam(lv, gc), lv
    if dist > 9:
        return g("I", LV_I)
    if dist > 7:
        a, b = g("I", LV_I), g("C", LV_W)
        return Image.blend(a[0], b[0], (9 - dist) / 2), b[1], b[2]
    if dist > 2.2:
        return g("C", LV_W)
    if dist > 1.8:
        a, b = g("C", LV_W), g("Z", LV_Z)
        return Image.blend(a[0], b[0], (2.2 - dist) / 0.4), b[1], b[2]
    return g("Z", LV_Z)


def map_poly(img, cam, pts2d, col, width, a=1.0, dash=None):
    sc = [cam.screen((x, 0.0, z)) for x, z in pts2d]
    sc = [(x * 2, y * 2) for x, y, zz in sc if zz > 1]
    if len(sc) < 2 or a <= 0:
        return
    segs = [sc]
    if dash:                                                  # split into dashes of `dash` px (at 2×)
        P = np.array(sc); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        segs = []
        for s0 in np.arange(0, L[-1], dash * 2):
            ss = np.linspace(s0, min(s0 + dash, L[-1]), 6)
            segs.append([tuple(np.array([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])])) for s in ss])
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for sg in segs:
        d.line(sg, fill=col + (int(190 * a),), width=width * 6, joint="curve")
    img.alpha_composite(lay.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10)))
    c = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
    for sg in segs:
        dc.line(sg, fill=col + (int(255 * a),), width=width * 2, joint="curve")
        dc.line(sg, fill=(255, 255, 255, int(220 * a)), width=max(2, width // 2 * 2), joint="curve")
    img.alpha_composite(c.resize((W, H), Image.LANCZOS))


def gpoly(img, cam, lv, gpts, col, width, a=1.0, dash=None):
    map_poly(img, cam, [to_tex(lv, *p) for p in gpts], col, width, a, dash)


def gscreen(cam, lv, lon, lat):
    x, z = lv.px(lon, lat)
    return cam.screen((x, 0.0, z))


def gfill(img, cam, lv, geom, col, a):
    """Fill a lon/lat polygon on the tilted map."""
    if a <= 0:
        return
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        if g.area < 0.002:
            continue
        pts = [gscreen(cam, lv, x, y) for x, y in g.exterior.coords]
        pts = [(x * 2, y * 2) for x, y, z in pts if z > 1]
        if len(pts) > 2:
            d.polygon(pts, fill=col + (int(170 * a),), outline=WHITE + (int(235 * a),), width=5)
    img.alpha_composite(lay.resize((W, H), Image.LANCZOS))


@lru_cache(128)
def sprite(kind, i):
    f = os.path.join(B3D, "sprites", f"{kind}_{i:02d}.png")
    return Image.open(f).convert("RGBA") if os.path.exists(f) else None


def _warp_sprite(sp, M, cx, cy):
    w, h = sp.size
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ M.T
    x0, y0 = np.floor(corners.min(0)); x1, y1 = np.ceil(corners.max(0))
    ow, oh = int(x1 - x0) + 2, int(y1 - y0) + 2
    if ow < 2 or oh < 2 or ow > 3000 or oh > 3000:
        return None
    Mi = np.linalg.inv(M)
    off = Mi @ np.array([x0, y0]) + np.array([w / 2, h / 2])
    out = sp.transform((ow, oh), Image.AFFINE, (Mi[0, 0], Mi[0, 1], off[0], Mi[1, 0], Mi[1, 1], off[1]), Image.BICUBIC)
    return out, int(round(cx + x0)), int(round(cy + y0))


def map_train_on(img, cam, path_fn, hs, s_scale, n=5, pitch=math.radians(27), yaw_off=0.0):
    """Blender loco + coaches warped so both ends of every coach sit on the path (rake stays coupled)."""
    items = []
    for i in range(n):
        Lm = 20.6 if i == 0 else 23.54
        Lc = Lm * s_scale
        front = hs - (0 if i == 0 else (20.6 + 0.9) * s_scale + (i - 1) * (23.54 + 0.9) * s_scale)
        back = front - Lc
        if back < 0:
            break
        (fx, fz), (bx, bz) = path_fn(front), path_fn(back)
        x, z = (fx + bx) / 2, (fz + bz) / 2; yaw = math.atan2(fz - bz, fx - bx)
        k = int(round(((-(yaw + yaw_off)) % (2 * math.pi)) / (2 * math.pi / 48))) % 48
        sp = sprite("loco" if i == 0 else "coach", k)
        if sp is None:
            continue
        hgt = 2.0 * s_scale
        sx, sy, zc = cam.screen((x, hgt, z))
        if zc < 1:
            continue
        ks = s_scale * cam.fpx / (2 * zc) / SPR_PPM
        phi = 2 * math.pi * k / 48
        half = Lm / 2 * SPR_PPM
        vs = np.array([math.cos(phi) * half, -math.sin(phi) * half * math.sin(pitch)])
        f2 = cam.screen((fx, hgt, fz)); b2 = cam.screen((bx, hgt, bz))
        vt = np.array([(f2[0] - b2[0]) / 2, (f2[1] - b2[1]) / 2])
        if np.linalg.norm(vs) < 25 or np.linalg.norm(vt) < 4:
            M = np.eye(2) * ks
        else:
            ns = np.array([-vs[1], vs[0]]) / np.linalg.norm(vs)
            nt = np.array([-vt[1], vt[0]]) / np.linalg.norm(vt) * ks
            M = np.column_stack([vt, nt]) @ np.linalg.inv(np.column_stack([vs, ns]))
        r = _warp_sprite(sp, M, sx, sy)
        if r:
            items.append((sy, r))
    for _, (im, ox, oy) in sorted(items, key=lambda it: it[0]):
        l, t_ = max(0, -ox), max(0, -oy)
        r_, b = min(im.width, W - ox), min(im.height, H - oy)
        if r_ > l and b > t_:
            img.alpha_composite(im.crop((l, t_, r_, b)), (ox + l, oy + t_))


def train_on_map(img, gc, cam, lv, hs, n=6, frac=0.30):
    """Train on the main route with its nose at arc length hs (geo units); size follows the zoom."""
    s_tex = gc[2] * lv.ppd * frac * 0.42 / 142.0 * 1.6
    s_geo = s_tex / lv.ppd
    map_train_on(img, cam, lambda s_: to_tex(lv, *path_at(s_ / lv.ppd)), max(hs, n * 24.4 * s_geo) * lv.ppd, s_tex, n=n,
                 yaw_off=math.radians(gc[4]))


def nepal_border(img, cam, lv, a=1.0, t=0.0):
    for ln in GEO["border"]:
        gpoly(img, cam, lv, ln, VIOLET, 5, a * (0.8 + 0.2 * math.sin(t * 6)))


def dot_label(img, cam, lv, lonlat, name, col, k, t0, t, dy=60, size=32, fg=NAVY):
    x, y, z = gscreen(cam, lv, *lonlat)
    if z <= 0 or k <= 0:
        return None
    d = ImageDraw.Draw(img)
    d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=col, outline=NAVY, width=3)
    pill_at(img, name, size, col, x, y + dy, k, pop(t, t0), fg)
    return x, y


# ── 1. map hook ─────────────────────────────────────────────────────────
HOOK_KEYS = [(-0.3, 82.5, 22.0, 36.0, 89.0, 0.0), (S[2] - WH, 84.4, 26.6, 13.0, 58.0, -16.0)]


def map1(t):
    gc = geo_cam_keys(HOOK_KEYS, t)
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    nepal_border(img, cam, lv, 0.55 + 0.45 * ramp(t, NEPAL_W, NEPAL_W + 0.3), t)
    finish(img, t); bands(img)
    ix, iy, _ = gscreen(cam, lv, 79.0, 23.5); nx, ny, _ = gscreen(cam, lv, 84.0, 28.4)
    pill_at(img, "INDIA", 64, ORANGE, ix, min(iy, 700), ramp(t, INDIA_W - 0.1, INDIA_W + 0.1), pop(t, INDIA_W - 0.1))
    pill_at(img, "NEPAL", 54, VIOLET, nx, max(ny, 260), ramp(t, NEPAL_W - 0.1, NEPAL_W + 0.1), pop(t, NEPAL_W - 0.1), WHITE)
    big(img, "{o}INDIA{/} se {v}NEPAL{/}…", 92, W / 2, 140, ramp(t, 0.0, 0.2), pop(t, 0.0))
    for t0, txt, x in ((FLIGHT_W, "na FLIGHT", W / 2 - 330), (BUS_W, "na BUS", W / 2 + 330)):
        if t > t0 - 0.05:
            put(img, x_stamp(txt), x, H - 120, 1.0, lerp(1.8, 1.0, ease_out((t - t0 + 0.05) / 0.2)))
            shockwave(img, x, H - 120, t, t0, RED, 240, 0.5)
    source(img, "Map: India's official boundary (Natural Earth)")
    return img


# ── 2. Blender cut-in ───────────────────────────────────────────────────
def hook(t):
    img = bframe("hook", t)
    img.alpha_composite(shade_band(True, 420, 150))
    finish(img, t, False)
    sp = rich_sprite("ab {y}SEEDHI TRAIN!", 150, 980, 14)
    put(img, sp, W / 2, 190, ramp(t, S[2] - 0.05, S[2] + 0.08), pop(t, S[2] - 0.05, 0.35, 0.35) * min(1, 1600 / sp.width))
    flash(img, t, S[2] - WH - 0.02, 0.35, 220)
    source(img, "3D animation (illustrative livery)")
    return img


# ── 3. Blender tracking shot + title ────────────────────────────────────
def name(t):
    img = bframe("name", t)
    img.alpha_composite(shade_band(True, 440, 170))
    b = shade_band(False, 300, 160); img.alpha_composite(b, (0, H - b.height))
    finish(img, t, False)
    k0 = ramp(t, S[3] + 0.2, S[3] + 0.45)
    put(img, stamp_sprite("SARYU-KAMALA", ORANGE, 900, 190), W / 2, 150, k0, pop(t, S[3] + 0.2, 0.35, 0.3))
    big(img, "{y}EXPRESS", 92, W / 2, 300, k0, pop(t, S[3] + 0.3))
    if t > KAHANI_W - 0.1:
        pill_at(img, "Poori kahani", 56, WHITE, W / 2 - 230, H - 140, ramp(t, KAHANI_W - 0.1, KAHANI_W + 0.1), pop(t, KAHANI_W - 0.1))
    if t > EXAMP_W - 0.1:
        pill_at(img, "+ EXAM POINTS", 56, YELLOW, W / 2 + 250, H - 140, ramp(t, EXAMP_W - 0.1, EXAMP_W + 0.1), pop(t, EXAMP_W - 0.1))
    source(img, "3D animation (illustrative livery)")
    return img


# ── 4–5. launch & regular service ──────────────────────────────────────
@lru_cache(4)
def date_card(head, day, month, col):
    w, h = 420, 440
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 34, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 34, fill=(255, 255, 255, 250))
    d.rounded_rectangle((30, 30, 30 + w, 130), 34, fill=col); d.rectangle((30, 100, 30 + w, 130), fill=col)
    for x in (130, 350):
        d.rounded_rectangle((30 + x - 30 - 10, 12, 30 + x - 30 + 10, 60), 8, fill=(60, 70, 100))
    d.text((30 + w / 2, 82), head, font=mk.MONT(40, 900), anchor="mm", fill=NAVY if col == YELLOW else WHITE)
    d.text((30 + w / 2, 270), day, font=mk.MONT(190, 900), anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 420), month, font=mk.MONT(52, 850), anchor="mm", fill=(80, 92, 130))
    return s


@lru_cache(4)
def train_no_card(no, route, col):
    w, h = 660, 150
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(8, 18, 48, 235), outline=col, width=5)
    d.text((34, h / 2 - 22), "TRAIN", font=mk.MONT(26, 800), anchor="lm", fill=(170, 185, 220))
    d.text((34, h / 2 + 20), no, font=mk.MONT(58, 900), anchor="lm", fill=col)
    d.text((w - 30, h / 2), route, font=mk.MONT(28, 850), anchor="rm", fill=WHITE)
    return s


def dates(t):
    img = blurred_bg(LHB_PH, 0.62).copy()
    finish(img, t)
    k4 = ramp(t, S[4] - 0.1, S[4] + 0.25)
    big(img, "{y}LAUNCH{/} — 23 Nov 2026", 72, W / 2, 120, k4 * (1 - ramp(t, S[5] - 0.3, S[5])), pop(t, S[4] - 0.1))
    big(img, "{g}REGULAR SERVICE{/} — 28 Nov se", 72, W / 2, 120, ramp(t, S[5] - 0.1, S[5] + 0.2), pop(t, S[5] - 0.1))
    xl = 480 if t < S[5] - 0.2 else lerp(480, 330, ease((t - S[5] + 0.2) / 0.6))
    put(img, date_card("LAUNCH", "23", "NOV 2026", ORANGE), xl, 560, k4, pop(t, S[4] - 0.05, 0.4, 0.2))
    if t > PM_W - 0.1 and t < S[5] - 0.2:
        k = ramp(t, PM_W - 0.1, PM_W + 0.15) * (1 - ramp(t, S[5] - 0.5, S[5] - 0.2))
        pill_at(img, "INDIA + NEPAL", 64, WHITE, 1300, 400, k, pop(t, PM_W - 0.1))
        pill_at(img, "dono Pradhan Mantri, milkar", 44, YELLOW, 1300, 520, k * ramp(t, PM_W + 0.3, PM_W + 0.5), pop(t, PM_W + 0.3))
        if t > MILKAR_W - 0.1:
            pill_at(img, "VIRTUALLY", 44, CYAN, 1300, 630, k * ramp(t, MILKAR_W - 0.1, MILKAR_W + 0.1), pop(t, MILKAR_W - 0.1))
        if t > JHANDI_W - 0.1:
            pill_at(img, "Hari jhandi!", 64, GREEN, 1300, 780, k * ramp(t, JHANDI_W - 0.1, JHANDI_W + 0.1), pop(t, JHANDI_W - 0.1, 0.35, 0.3), WHITE)
            shockwave(img, 1300, 780, t, JHANDI_W, GREEN, 300)
    if t > S[5] - 0.2:
        k5 = ramp(t, S[5] - 0.2, S[5] + 0.2)
        put(img, date_card("REGULAR", "28", "NOV 2026", GREEN), 830, 560, k5, pop(t, S[5] - 0.2, 0.4, 0.2))
        if t > TRNO_W - 0.1:
            big(img, "Train number", 48, 1480, 330, ramp(t, TRNO_W - 0.1, TRNO_W + 0.1), maxw=600)
        if t > NO1_W - 0.1:
            put(img, train_no_card("15596", "Ayodhya → Janakpur", ORANGE), 1460, 470, ramp(t, NO1_W - 0.1, NO1_W + 0.1), pop(t, NO1_W - 0.1))
        if t > NO2_W - 0.1:
            put(img, train_no_card("15595", "Janakpur → Ayodhya", VIOLET), 1460, 650, ramp(t, NO2_W - 0.1, NO2_W + 0.1), pop(t, NO2_W - 0.1))
    source(img, "Source: Ministry of Railways / Indian Railways · background: " + cred_text(LHB_PH))
    return img


# ── 6–7. two photo cards ────────────────────────────────────────────────
def photos(t):
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    bg = blurred_bg(JNK_PH, 0.7); img.alpha_composite(bg)
    finish(img, t)
    q = (t - S[6]) / (S[8] - S[6])
    kl = ramp(t, S[6] - 0.1, S[6] + 0.3); kr = ramp(t, S[6] + 0.2, S[6] + 0.6)
    put(img, card(AYO_PH, 780, 520, lerp(1.0, 1.1, q)), 500 - (1 - kl) * 120, 530, kl)
    put(img, card(JNK_PH, 780, 520, lerp(1.1, 1.0, q)), 1420 + (1 - kr) * 120, 530, kr)
    if t < S[7] - 0.15:
        big(img, "Naam = {y}2 NADIYAN", 76, W / 2, 110, ramp(t, S[6] - 0.1, S[6] + 0.2), pop(t, S[6] - 0.1))
        if t > SARYU_W - 0.1:
            pill_at(img, "SARYU · Ayodhya", 50, ORANGE, 500, 860, ramp(t, SARYU_W - 0.1, SARYU_W + 0.1), pop(t, SARYU_W - 0.1))
        if t > KAMALA_W - 0.1:
            pill_at(img, "KAMALA · Janakpur", 50, VIOLET, 1420, 860, ramp(t, KAMALA_W - 0.1, KAMALA_W + 0.1), pop(t, KAMALA_W - 0.1), WHITE)
        if t > KAMALA_W + 0.4:
            big(img, "{o}SARYU{/} + {v}KAMALA", 60, W / 2, 210, ramp(t, KAMALA_W + 0.4, KAMALA_W + 0.6), pop(t, KAMALA_W + 0.4))
    else:
        big(img, "Ayodhya · Janakpur", 76, W / 2, 110, ramp(t, S[7] - 0.15, S[7] + 0.1), pop(t, S[7] - 0.15))
        pill_at(img, "AYODHYA (India)", 44, ORANGE, 500, 860, 1.0)
        pill_at(img, "JANAKPUR DHAM (Nepal)", 44, VIOLET, 1420, 860, 1.0, 1.0, WHITE)
        if t > RAM_W - 0.1:
            pill_at(img, "Shri Ram ki janmabhoomi", 46, WHITE, 500, 950, ramp(t, RAM_W - 0.1, RAM_W + 0.1), pop(t, RAM_W - 0.1))
        if t > SITA_W - 0.1:
            pill_at(img, "Mata Sita ki janmabhoomi", 46, WHITE, 1420, 950, ramp(t, SITA_W - 0.1, SITA_W + 0.1), pop(t, SITA_W - 0.1))
    for x, f in ((500, AYO_PH), (1420, JNK_PH)):
        sp = rich_sprite(cred_text(f), 17, 650, 4)
        put(img, sp, x, 812, 0.85 * (kl if f == AYO_PH else kr))
    return img


# ── 8–12. the route on the 3D map ───────────────────────────────────────
ROUTE_KEYS = [(S[8] - WH, 84.0, 26.5, 9.0, 55.0, -10.0), (S[10] - 0.3, 84.6, 26.6, 7.6, 52.0, -4.0),
              (S[12] - 0.2, 85.0, 26.6, 6.6, 52.0, 0.0), (S[12] + 1.6, 86.4, 26.55, 2.2, 56.0, 4.0),
              (S[13], 86.5, 26.55, 2.0, 57.0, 6.0)]
PX0, PW = 1450, 420


def route_hs(t):
    s_jay = GEO["s"]["Jaynagar"]
    return lerp(0.0, s_jay, ease((t - S[8]) / (STOP_BEATS[-1] + 0.6 - S[8])))


def stops_panel(img, t, k):
    if k <= 0:
        return
    n = len(STOP_NAMES); rh = 62; ph = n * rh + 100
    put(img, panel_box(PW, ph, "10 STOPS", YELLOW), PX0 + PW / 2 + (1 - k) * 120, 140 + ph / 2, k)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, nm in enumerate(STOP_NAMES):
        on = t > STOP_BEATS[i] - 0.1
        y = 230 + i * rh; x = PX0 + 40 + (1 - k) * 120
        col = (YELLOW if nm == "Jaynagar" else ORANGE) if on else (70, 85, 120)
        d.ellipse((x, y - 18, x + 36, y + 18), fill=col + (int(255 * k),))
        d.text((x + 18, y), str(i + 1), font=mk.MONT(20, 900), anchor="mm", fill=NAVY + (int(255 * k),))
        if i < n - 1:
            d.line((x + 18, y + 20, x + 18, y + rh - 20), fill=(90, 110, 160, int(200 * k)), width=4)
        d.text((x + 56, y), nm if on else "· · ·", font=mk.MONT(30, 850 if on else 600), anchor="lm",
               fill=(255, 255, 255, int(255 * k)) if on else (130, 145, 180, int(255 * k)))
    img.alpha_composite(lay)


def route(t):
    gc = geo_cam_keys(ROUTE_KEYS, t)
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    nepal_border(img, cam, lv, 0.9, t)
    hs = route_hs(t)
    n = int(np.searchsorted(GEO["cum"], hs))
    gpoly(img, cam, lv, [tuple(v) for v in GEO["path"][:n]] + [path_at(hs)], ORANGE, 6)
    # pins: Ayodhya + Janakpur from line 8, stops as they are named
    for t0, (lo, la), nm, col in ((S[8] + 0.2, (82.145, 26.775), "AYODHYA CANTT", ORANGE), (S[8] + 1.2, JANAKPUR, "JANAKPUR DHAM", VIOLET)):
        x, y, z = gscreen(cam, lv, lo, la)
        if z > 0 and t > t0 and t < S[10] - 0.2:
            mk.put_pin(img, x, y, ramp(t, t0, t0 + 0.2), col, t, t0)
            pill_at(img, nm, 30, col, x, y - 105, ramp(t, t0, t0 + 0.2), 1.0, WHITE if col == VIOLET else NAVY)
    for i, nm in enumerate(STOP_NAMES):
        t0 = STOP_BEATS[i] - 0.1
        if t > t0:
            lo, la = next((a, b) for n_, a, b in STOPS if n_ == nm)
            x, y, z = gscreen(cam, lv, lo, la)
            if z > 0:
                hot = nm == "Jaynagar" and t > S[12] - 0.2
                d = ImageDraw.Draw(img); r = 11 if hot else 8
                d.ellipse((x - r, y - r, x + r, y + r), fill=YELLOW if hot else WHITE, outline=NAVY, width=3)
                if t < S[12] - 0.2:
                    pill_at(img, nm, 24, WHITE, x, y + (34 if i % 2 else -34), ramp(t, t0, t0 + 0.2), pop(t, t0), NAVY, 0, PX0 - 20)
    train_on_map(img, gc, cam, lv, hs, n=3, frac=0.85)
    finish(img, t); bands(img, True, False)
    # line 8
    if t < S[9] - 0.1:
        k = ramp(t, S[8] - 0.1, S[8] + 0.2)
        big(img, "{o}AYODHYA CANTT{/} → {v}JANAKPUR DHAM", 64, W / 2, 110, k, pop(t, S[8] - 0.1))
        if t > KM_W - 0.1:
            q = ease_out((t - KM_W + 0.1) / 0.9)
            put(img, pill_sprite("604 km" if q >= 0.999 else f"{int(604 * q)} km", 84, YELLOW, NAVY), W / 2 - 220, H - 130, 1.0, pop(t, KM_W - 0.1, 0.3))
        if t > HRS_W - 0.1:
            pill_at(img, "~19 ghante", 64, WHITE, W / 2 + 230, H - 130, ramp(t, HRS_W - 0.1, HRS_W + 0.1), pop(t, HRS_W - 0.1))
    elif t < S[10] - 0.1:                                       # line 9
        for i, (t0, txt, col) in enumerate(((UP_W, "UTTAR PRADESH", ORANGE), (BIHAR_W, "→ BIHAR", YELLOW), (NEPAL9_W, "→ NEPAL", VIOLET))):
            if t > t0 - 0.1:
                pill_at(img, txt, 54, col, 420 + i * 470, 110, ramp(t, t0 - 0.1, t0 + 0.1), pop(t, t0 - 0.1), WHITE if col == VIOLET else NAVY)
        if t > STOPS_W - 0.1:
            put(img, stamp_sprite("10 STOPS", YELLOW, 520, 170), W / 2, H - 150, 1.0, lerp(1.8, 1.0, ease_out((t - STOPS_W + 0.1) / 0.22)))
    elif t < S[12] - 0.2:                                      # lines 10–11
        stops_panel(img, t, ramp(t, S[10] - 0.1, S[10] + 0.3))
        big(img, "Raaste ke {y}10 STOPS", 60, (PX0 - 20) / 2, 110, ramp(t, S[10] - 0.1, S[10] + 0.2), maxw=1200)
    else:                                                      # line 12: Jaynagar
        stops_panel(img, t, 1 - ramp(t, S[12] - 0.2, S[12] + 0.2))
        x, y, z = gscreen(cam, lv, *JAYNAGAR)
        if z > 0:
            radar(img, x, y, t, YELLOW)
            if t > JAY_W - 0.1:
                pill_at(img, "JAYNAGAR", 50, YELLOW, x, y + 80, ramp(t, JAY_W - 0.1, JAY_W + 0.1), pop(t, JAY_W - 0.1))
            if t > MADH_W - 0.1:
                pill_at(img, "Madhubani, Bihar", 34, WHITE, x, y + 150, ramp(t, MADH_W - 0.1, MADH_W + 0.1), pop(t, MADH_W - 0.1))
        big(img, "India ka {y}AAKHRI{/} station", 76, W / 2, 110, ramp(t, S[12] - 0.1, S[12] + 0.15), pop(t, S[12] - 0.1))
    source(img, "Route schematic · Indian Railways · Map: India's official boundary (Natural Earth) · train: 3D animation")
    return img


# ── 13. border pillar (Blender) ─────────────────────────────────────────
def border(t):
    img = bframe("border", t)
    img.alpha_composite(shade_band(True, 420, 150))
    finish(img, t, False)
    if t < STATION_W - 0.05:
        k = ramp(t, S[13] + 0.05, S[13] + 0.25)
        big(img, "India ke {o}JAYNAGAR{/} se sirf", 64, W / 2, 110, k, pop(t, S[13] + 0.05))
        if t > BORDER_W - 0.1:
            put(img, pill_sprite("3 km → BORDER", 80, YELLOW, NAVY), W / 2, 240, ramp(t, BORDER_W - 0.1, BORDER_W + 0.1), pop(t, BORDER_W - 0.1, 0.3))
    else:
        stamp(img, "NEPAL!", VIOLET, W / 2, 170, t, STATION_W, 560, 190)
        flash(img, t, STATION_W - 0.05, 0.3, 160)
    if t > INARWA_W - 0.15:
        pill_at(img, "Nepal ka pehla station: INARWA", 50, VIOLET, W / 2, H - 120, ramp(t, INARWA_W - 0.15, INARWA_W + 0.05),
                pop(t, INARWA_W - 0.15), WHITE)
    source(img, "3D animation · boundary pillar illustrative")
    return img


# ── 14. visa ────────────────────────────────────────────────────────────
@lru_cache(2)
def id_card(kind):
    if kind == "passport":
        w, h = 300, 420
        s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
        sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 26, fill=(0, 0, 0, 170))
        s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
        d = ImageDraw.Draw(s)
        d.rounded_rectangle((30, 30, 30 + w, 30 + h), 26, fill=(22, 40, 92), outline=(200, 170, 90), width=5)
        cx = 30 + w / 2
        d.ellipse((cx - 70, 150, cx + 70, 290), outline=(214, 182, 100), width=6)
        d.line((cx - 70, 220, cx + 70, 220), fill=(214, 182, 100), width=4)
        d.ellipse((cx - 30, 150, cx + 30, 290), outline=(214, 182, 100), width=4)
        d.text((cx, 95), "PASSPORT", font=mk.MONT(40, 900), anchor="mm", fill=(230, 200, 120))
        d.text((cx, 360), "INDIAN", font=mk.MONT(30, 800), anchor="mm", fill=(230, 200, 120))
        return s
    w, h = 460, 290
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 24, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 24, fill=(246, 244, 236))
    d.rounded_rectangle((30, 30, 30 + w, 96), 24, fill=(70, 90, 160)); d.rectangle((30, 70, 30 + w, 96), fill=(70, 90, 160))
    d.text((30 + w / 2, 63), "VOTER ID", font=mk.MONT(40, 900), anchor="mm", fill=WHITE)
    d.rounded_rectangle((60, 120, 190, 280), 14, fill=(200, 205, 220))
    d.ellipse((95, 140, 155, 200), fill=(150, 158, 180)); d.rounded_rectangle((80, 205, 170, 280), 30, fill=(150, 158, 180))
    for i, ww in enumerate((230, 200, 240, 160)):
        d.rounded_rectangle((215, 135 + i * 36, 215 + ww, 151 + i * 36), 8, fill=(205, 208, 218))
    return s


@lru_cache(1)
def scroll_card():
    w, h = 700, 300
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 30, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 30, fill=(250, 240, 214), outline=(190, 150, 80), width=6)
    for y in (48, 30 + h - 18):
        d.rounded_rectangle((16, y - 14, 44 + w, y + 14), 14, fill=(214, 180, 110))
    d.text((30 + w / 2, 130), "1950", font=mk.MONT(110, 900), anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 225), "India–Nepal Treaty of", font=mk.MONT(38, 800), anchor="mm", fill=(90, 60, 20))
    d.text((30 + w / 2, 272), "Peace & Friendship", font=mk.MONT(38, 800), anchor="mm", fill=(90, 60, 20))
    return s


def visa(t):
    img = blurred_bg(JNK_NIGHT, 0.6).copy()
    finish(img, t)
    a = S[14]
    big(img, "Aur {y}VISA?", 100, W / 2, 110, ramp(t, a - 0.1, a + 0.1), pop(t, a - 0.1))
    kc = ramp(t, a + 0.1, a + 0.5)
    put(img, id_card("passport"), 400 - (1 - kc) * 300, 540, kc)
    put(img, id_card("voter"), 830 - (1 - kc) * 300, 560, kc)
    if t > NAHI_W - 0.1:
        put(img, tick(True), 400 + 120, 700, 1.0, pop(t, NAHI_W, 0.3))
        put(img, tick(True), 830 + 190, 660, 1.0, pop(t, NAHI_W + 0.15, 0.3))
        stamp(img, "NO VISA", RED, 620, 330, t, NAHI_W, 560, 170)
        flash(img, t, NAHI_W - 0.1, 0.25, 120)
    if t > KAAFI_W - 0.1:
        pill_at(img, "Passport ya Voter ID kaafi", 44, GREEN, 620, 880, ramp(t, KAAFI_W - 0.1, KAAFI_W + 0.1), pop(t, KAAFI_W - 0.1), WHITE)
    if t > TREATY_W - 0.1:
        put(img, scroll_card(), 1450, 540, ramp(t, TREATY_W - 0.1, TREATY_W + 0.2), pop(t, TREATY_W - 0.1, 0.35, 0.1))
        shockwave(img, 1450, 540, t, TREATY_W + 0.1, YELLOW, 460)
        pill_at(img, "isi sandhi ki wajah se", 40, YELLOW, 1450, 780, ramp(t, TREATY_W + 0.5, TREATY_W + 0.7), pop(t, TREATY_W + 0.5))
    source(img, "Generic illustration of ID documents · Source: Embassy of India, Kathmandu · background: " + cred_text(JNK_NIGHT))
    return img


# ── 15–16. exam point: Jaynagar–Kurtha ──────────────────────────────────
LINE_KEYS = [(S[15] - WH, 86.05, 26.66, 1.35, 56.0, 6.0), (S[17], 85.98, 26.69, 1.15, 60.0, 10.0)]


def line_scene(t):
    gc = geo_cam_keys(LINE_KEYS, t)
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    nepal_border(img, cam, lv, 0.9, t)
    gpoly(img, cam, lv, [tuple(v) for v in GEO["path"]], ORANGE, 4, 0.45)
    fr = ramp(t, LINE_W, LINE_W + 1.4)
    kl = GEO["kurtha"]; m = max(2, int(len(kl) * fr))
    if t > LINE_W:
        gpoly(img, cam, lv, [tuple(v) for v in kl[:m]], YELLOW, 8)
    L = GEO["cum"][-1]; s_jay = GEO["s"]["Jaynagar"]
    hs = lerp(s_jay - 0.06, L, ease((t - S[15] - 0.3) / (E[16] - S[15])))
    train_on_map(img, gc, cam, lv, hs, n=3, frac=0.45)
    for lonlat, nm, col, dy, t0 in ((JAYNAGAR, "JAYNAGAR (India)", WHITE, 60, LINE_W - 0.2), (INARWA, "Inarwa", VIOLET, -52, LINE_W + 0.3),
                                     (JANAKPUR, "Janakpur", VIOLET, 56, LINE_W + 0.7), (KURTHA, "KURTHA (Nepal)", VIOLET, -60, LINE_W + 1.2)):
        if t > t0:
            dot_label(img, cam, lv, lonlat, nm, col, ramp(t, t0, t0 + 0.2), t0, t, dy, 30, WHITE if col == VIOLET else NAVY)
    finish(img, t); bands(img)
    stamp(img, "EXAM POINT", YELLOW, W / 2, 130, t, S[15], 620, 170)
    if t > LINE_W:
        pill_at(img, "Jaynagar–Kurtha line", 48, YELLOW, 380, 300, ramp(t, LINE_W, LINE_W + 0.2), pop(t, LINE_W))
    if t > KM35_W - 0.1:
        q = ease_out((t - KM35_W + 0.1) / 0.8)
        put(img, pill_sprite("34.9 km" if q >= 0.999 else f"{34.9 * q:.1f} km", 72, WHITE, NAVY), 380, 420, 1.0, pop(t, KM35_W - 0.1, 0.3))
    if t > FIRST_W - 0.1 and t < S[16] - 0.1:
        k1 = ramp(t, FIRST_W - 0.1, FIRST_W + 0.1)
        shockwave(img, W / 2, H - 150, t, FIRST_W, YELLOW, 460)
        big(img, "India–Nepal ka {y}PEHLA BROAD GAUGE{/} passenger rail link", 58, W / 2, H - 150, k1, pop(t, FIRST_W - 0.1), maxw=1700)
    if t > S[16] - 0.1:
        put(img, date_card("SHURU", "2", "APRIL 2022", YELLOW), 1600, 620, ramp(t, S[16] - 0.1, S[16] + 0.2), 0.72 * pop(t, S[16] - 0.1, 0.4, 0.2))
        big(img, "India–Nepal ka {y}PEHLA BROAD GAUGE{/} passenger rail link", 58, W / 2, H - 150, 1.0, maxw=1700)
    source(img, "Source: Ministry of Railways (PIB) · Railway Gazette · line schematic · Map: Natural Earth (India's official view)")
    return img


# ── 17. narrow → broad gauge ────────────────────────────────────────────
@lru_cache(2)
def track_sprite(gauge_px, label, mm, col):
    w, h = 620, 560
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=(8, 18, 48, 225), outline=col, width=5)
    d.text((w / 2, 60), label, font=mk.MONT(46, 900), anchor="mm", fill=col)
    cx, y0, y1 = w / 2, 120, 440
    for k in range(7):                                   # sleepers
        yy = y0 + 20 + k * (y1 - y0 - 40) / 6
        d.rounded_rectangle((cx - gauge_px / 2 - 60, yy - 12, cx + gauge_px / 2 + 60, yy + 12), 6, fill=(150, 115, 80))
    for xr in (cx - gauge_px / 2, cx + gauge_px / 2):    # rails
        d.rectangle((xr - 9, y0, xr + 9, y1), fill=(200, 205, 215)); d.rectangle((xr - 4, y0, xr + 4, y1), fill=(240, 244, 250))
    ya = 480                                              # dimension arrow
    xa, xb = cx - gauge_px / 2, cx + gauge_px / 2
    d.line((xa, ya, xb, ya), fill=WHITE, width=4)
    for x, sgn in ((xa, 1), (xb, -1)):
        d.polygon([(x, ya), (x + 18 * sgn, ya - 10), (x + 18 * sgn, ya + 10)], fill=WHITE)
    d.text((w / 2, 525), mm, font=mk.MONT(40, 900), anchor="mm", fill=WHITE)
    return s


def gauge(t):
    img = Image.new("RGBA", (W, H), DEEP + (255,))
    g = blurred_bg(LHB_PH, 0.78); img.alpha_composite(g)
    finish(img, t)
    a = S[17]
    big(img, "{c}NARROW{/} gauge → {y}BROAD{/} gauge", 76, W / 2, 110, ramp(t, a - 0.1, a + 0.15), pop(t, a - 0.1))
    kl = ramp(t, a, a + 0.35)
    put(img, track_sprite(170, "PEHLE: NARROW", "762 mm", CYAN), 540, 560, kl, pop(t, a))
    if t > BROAD_W - 0.1:
        put(img, rich_sprite("{y}→", 140, 950, 10), W / 2, 560, ramp(t, BROAD_W - 0.3, BROAD_W - 0.1))
        put(img, track_sprite(380, "AB: BROAD", "1,676 mm", YELLOW), 1380, 560, ramp(t, BROAD_W - 0.1, BROAD_W + 0.15), pop(t, BROAD_W - 0.1, 0.35, 0.25))
        shockwave(img, 1380, 560, t, BROAD_W, YELLOW, 380)
    pill_at(img, "Gauge = dono patriyon ke beech ki doori", 38, WHITE, W / 2, H - 110, ramp(t, a + 1.0, a + 1.3))
    source(img, "Gauge conversion of the Jaynagar–Janakpur line · illustration not to scale")
    return img


# ── 18–20. project phases ───────────────────────────────────────────────
PH_KEYS = [(S[18] - WH, 85.98, 26.72, 1.25, 58.0, 8.0), (S[19] + 0.3, 85.98, 26.80, 1.6, 60.0, 4.0),
           (S[20] - 0.2, 85.96, 26.80, 1.7, 60.0, 0.0), (S[21], 85.93, 26.90, 1.3, 62.0, -4.0)]
PHASES = [("PHASE 1", "Jaynagar–Kurtha", "34.9 km · 2022", YELLOW), ("PHASE 2", "Kurtha–Bijalpura", "17.3 km · 2023", GREEN),
          ("PHASE 3", "Bijalpura–Bardibas", "agla phase", CYAN)]


def phase_panel(img, t, k):
    if k <= 0:
        return
    pw, ph = 560, 420
    x0 = W - pw - 60 + (1 - k) * 120; y0 = 230
    put(img, panel_box(pw, ph, "JAYNAGAR–BIJALPURA–BARDIBAS", YELLOW), x0 + pw / 2, y0 + ph / 2, k)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    shown = [True, t > P2_W - 0.1, t > PROJ_W - 0.1]
    for i, (a_, b_, c_, col) in enumerate(PHASES):
        if not shown[i]:
            continue
        y = y0 + 110 + i * 110
        d.rounded_rectangle((x0 + 40, y, x0 + 210, y + 46), 23, fill=col + (int(255 * k),))
        d.text((x0 + 125, y + 23), a_, font=mk.MONT(24, 900), anchor="mm", fill=NAVY + (int(255 * k),))
        d.text((x0 + 230, y + 4), b_, font=mk.MONT(30, 900), anchor="lt", fill=(255, 255, 255, int(255 * k)))
        d.text((x0 + 230, y + 46), c_, font=mk.MONT(26, 750), anchor="lt", fill=(190, 205, 235, int(255 * k)))
    img.alpha_composite(lay)


def phases(t):
    gc = geo_cam_keys(PH_KEYS, t)
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    nepal_border(img, cam, lv, 0.85, t)
    gpoly(img, cam, lv, [tuple(v) for v in GEO["kurtha"]], YELLOW, 7)
    p2 = GEO["phase2"]
    if t > P2_W - 0.1:
        m = max(2, int(len(p2) * ramp(t, P2_W - 0.1, P2_W + 1.2)))
        gpoly(img, cam, lv, [tuple(v) for v in p2[:m]], GREEN, 7)
    if t > PROJ_W - 0.1:
        p3 = GEO["phase3"]; m = max(2, int(len(p3) * ramp(t, PROJ_W - 0.1, PROJ_W + 1.0)))
        pul = 0.75 + 0.25 * math.sin(t * 6) if t > S[20] else 1.0
        gpoly(img, cam, lv, [tuple(v) for v in p3[:m]], CYAN, 6, pul, dash=26)
    for lonlat, nm, col, dy, t0 in ((JAYNAGAR, "Jaynagar (India)", WHITE, 56, S[18] - 0.2), (KURTHA, "Kurtha", YELLOW, 52, S[18]),
                                     (BIJALPURA, "BIJALPURA", GREEN, 56, KM17_W - 0.6), (BARDIBAS, "BARDIBAS", CYAN, -56, PROJ_W + 0.4)):
        if t > t0:
            dot_label(img, cam, lv, lonlat, nm, col, ramp(t, t0, t0 + 0.2), t0, t, dy, 30)
    if t > S[20] - 0.1:
        x, y, z = gscreen(cam, lv, *BARDIBAS)
        if z > 0:
            radar(img, x, y, t, CYAN)
    finish(img, t); bands(img)
    phase_panel(img, t, ramp(t, S[18], S[18] + 0.35))
    MX = 640
    if t < S[19] - 0.1:
        big(img, "{g}PHASE 2{/}: Kurtha → Bijalpura", 64, MX, 110, ramp(t, S[18] - 0.1, S[18] + 0.15), pop(t, S[18] - 0.1), maxw=1150)
        if t > KM17_W - 0.1:
            pill_at(img, "17.3 km", 64, GREEN, MX - 160, H - 140, ramp(t, KM17_W - 0.1, KM17_W + 0.1), pop(t, KM17_W - 0.1), WHITE)
        if t > JUL_W - 0.1:
            pill_at(img, "July 2023", 64, WHITE, MX + 170, H - 140, ramp(t, JUL_W - 0.1, JUL_W + 0.1), pop(t, JUL_W - 0.1))
    elif t < S[20] - 0.1:
        big(img, "Poora project", 64, MX, 110, ramp(t, S[19] - 0.1, S[19] + 0.15), pop(t, S[19] - 0.1), maxw=1150)
        if t > KM68_W - 0.1:
            q = ease_out((t - KM68_W + 0.1) / 0.9)
            put(img, pill_sprite("68.72 km" if q >= 0.999 else f"{68.72 * q:.2f} km", 76, YELLOW, NAVY), MX, 230, 1.0, pop(t, KM68_W - 0.1, 0.3))
        if t > INDIA_PAYS_W - 0.1:
            pill_at(img, "Poora kharcha: BHARAT SARKAR", 52, ORANGE, MX, H - 140, ramp(t, INDIA_PAYS_W - 0.1, INDIA_PAYS_W + 0.1),
                    pop(t, INDIA_PAYS_W - 0.1, 0.35, 0.25))
            shockwave(img, MX, H - 140, t, INDIA_PAYS_W + 0.9, ORANGE, 380)
    else:
        big(img, "Agla phase: {c}BARDIBAS", 70, MX, 110, ramp(t, S[20] - 0.1, S[20] + 0.15), pop(t, S[20] - 0.1), maxw=1150)
    source(img, "Source: PIB · Embassy of India, Kathmandu · line schematic, positions approximate · Map: Natural Earth (India's official view)")
    return img


# ── 21. coaches ─────────────────────────────────────────────────────────
def coaches(t):
    img = blurred_bg(LHB_PH, 0.7).copy()
    finish(img, t)
    a = S[21]
    q = (t - a) / (S[22] - a)
    kc = ramp(t, a - 0.1, a + 0.3)
    put(img, card(LHB_PH, 720, 470, lerp(1.0, 1.08, q)), 470, 500, kc)
    sp = rich_sprite("LHB coaches (representative photo) · " + cred_text(LHB_PH), 17, 650, 4)
    put(img, sp, 470, 770, 0.85 * kc, min(1, 700 / sp.width))
    big(img, "{y}17{/} LHB COACHES", 80, 1350, 200, ramp(t, a - 0.1, a + 0.15), pop(t, a - 0.1), maxw=900)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cols = [CYAN] * 8 + [ORANGE] * 7 + [(120, 130, 160)] * 2
    for i, col in enumerate(cols):
        t0 = a + 0.3 + i * 0.09
        if t < t0:
            continue
        k = ramp(t, t0, t0 + 0.15)
        r, c = divmod(i, 6)
        x = 1050 + c * 100; y = 330 + r * 80
        d.rounded_rectangle((x, y, x + 86, y + 56), 12, fill=col + (int(255 * k),), outline=(255, 255, 255, int(200 * k)), width=3)
        for wx in range(3):
            d.rectangle((x + 12 + wx * 24, y + 14, x + 26 + wx * 24, y + 30), fill=(10, 24, 60, int(200 * k)))
    img.alpha_composite(lay)
    if t > AC_W - 0.1:
        pill_at(img, "8 AC", 56, CYAN, 1130, 650, ramp(t, AC_W - 0.1, AC_W + 0.1), pop(t, AC_W - 0.1))
        pill_at(img, "7 SLEEPER", 56, ORANGE, 1460, 650, ramp(t, AC_W + 0.5, AC_W + 0.7), pop(t, AC_W + 0.5))
        pill_at(img, "+ 2 power / luggage cars", 34, WHITE, 1350, 750, ramp(t, AC_W + 1.0, AC_W + 1.2))
    source(img, "Source: Indian Railways (rake composition)")
    return img


# ── 22. timetable ───────────────────────────────────────────────────────
@lru_cache(16)
def day_tile(lab, hot, col=ORANGE):
    w, h = 170, 220
    s = Image.new("RGBA", (w + 30, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 28, 15 + w, 28 + h), 26, fill=(0, 0, 0, 150))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d.rounded_rectangle((15, 15, 15 + w, 15 + h), 26, fill=col if hot else (34, 52, 100), outline=WHITE if hot else (80, 100, 150), width=5)
    d.rectangle((15, 15, 15 + w, 70), fill=NAVY if hot else (24, 36, 74))
    d.text((15 + w / 2, 43), "DAY", font=mk.MONT(24, 800), anchor="mm", fill=(200, 210, 235))
    d.text((15 + w / 2, 150), lab, font=mk.MONT(56, 900), anchor="mm", fill=WHITE if hot else (170, 185, 220))
    return s


def timetable(t):
    img = blurred_bg(JNK_NIGHT, 0.66).copy()
    finish(img, t)
    a = S[22]
    big(img, "Har hafte — {y}WEEKLY{/} train", 70, W / 2, 110, ramp(t, a - 0.1, a + 0.15), pop(t, a - 0.1))
    k1 = ramp(t, a, a + 0.3)
    put(img, day_tile("MON", True), 330, 430, k1, 1.2 * pop(t, a))
    pill_at(img, "5:50 PM · Ayodhya Cantt", 40, WHITE, 330, 610, k1)
    if t > TUE_W - 0.4:
        put(img, rich_sprite("{y}→", 120, 950, 10), 700, 430, ramp(t, TUE_W - 0.4, TUE_W - 0.1))
    if t > TUE_W - 0.1:
        put(img, day_tile("TUE", True, VIOLET), 1060, 430, ramp(t, TUE_W - 0.1, TUE_W + 0.15), 1.2 * pop(t, TUE_W - 0.1))
        pill_at(img, "12:40 PM · Janakpur Dham", 40, WHITE, 1060, 610, ramp(t, TUE_W, TUE_W + 0.2))
    if t > NTIME_W - 0.1:
        pill_at(img, "Nepal time", 34, VIOLET, 1060, 690, ramp(t, NTIME_W - 0.1, NTIME_W + 0.1), pop(t, NTIME_W - 0.1), WHITE)
    if t > WAPSI_W - 0.1:
        put(img, day_tile("SAT", True, GREEN), 1580, 430, ramp(t, WAPSI_W - 0.1, WAPSI_W + 0.15), 1.2 * pop(t, WAPSI_W - 0.1))
        pill_at(img, "WAPSI: Janakpur → Ayodhya", 38, GREEN, 1580, 610, ramp(t, SAT_W - 0.1, SAT_W + 0.1), pop(t, SAT_W - 0.1), NAVY)
    source(img, "Source: Indian Railways timetable (15596 / 15595) · background: " + cred_text(JNK_NIGHT))
    return img


# ── 23. recap ───────────────────────────────────────────────────────────
RECAP = [("604 km", "Ayodhya Cantt → Janakpur Dham", ORANGE), ("Jaynagar–Kurtha", "2022 · 1st broad gauge link", YELLOW),
         ("INARWA", "Nepal ka pehla station", VIOLET), ("1950", "Peace & Friendship Treaty", GREEN)]


@lru_cache(4)
def recap_card(i):
    big_, small, col = RECAP[i]
    w, h = 400, 280
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(255, 255, 255, 246), outline=col, width=8)
    d.ellipse((w / 2 - 30, 18, w / 2 + 30, 78), fill=col)
    d.text((w / 2, 48), str(i + 1), font=mk.MONT(34, 900), anchor="mm", fill=NAVY)
    f = mk.MONT(54, 900)
    while f.getlength(big_) > w - 40:
        f = mk.MONT(f.size - 2, 900)
    d.text((w / 2, 140), big_, font=f, anchor="mm", fill=NAVY)
    f2 = mk.MONT(26, 750)
    while f2.getlength(small) > w - 30:
        f2 = mk.MONT(f2.size - 1, 750)
    d.text((w / 2, 215), small, font=f2, anchor="mm", fill=(70, 82, 120))
    return c


QUIZ_KEYS = [(S[23] - WH, 84.0, 26.6, 13.0, 62.0, -10.0), (S[25] - 0.1, 86.6, 26.4, 12.5, 62.0, 4.0),
             (S[25] + 1.5, 87.0, 26.2, 13.0, 60.0, 6.0), (DUR + 1, 87.0, 26.2, 12.8, 60.0, 9.0)]


def quiz_map(t, fills=()):
    gc = geo_cam_keys(QUIZ_KEYS, t)
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    for geom, col, a in fills:
        gfill(img, cam, lv, geom, col, a)
    nepal_border(img, cam, lv, 0.85, t)
    return img, cam, lv


def recap(t):
    img, cam, lv = quiz_map(t)
    finish(img, t)
    img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (120,)))
    a = S[23]
    big(img, "{y}YAAD RAKHO!", 96, W / 2, 140, ramp(t, a - 0.1, a + 0.15), pop(t, a - 0.1, 0.4, 0.3))
    for i, t0 in enumerate(RECAP_BEATS):
        if t > t0 - 0.15:
            put(img, recap_card(i), 270 + i * 460, 560, ramp(t, t0 - 0.15, t0 + 0.1), pop(t, t0 - 0.15, 0.35, 0.22))
    source(img, "Sources: Ministry of Railways (PIB) · Embassy of India, Kathmandu · Map: Natural Earth (India's official view)")
    return img


# ── 24–25. exam question ────────────────────────────────────────────────
OPTS = ("4", "5", "6", "7"); ANS = 1
SCOL = [(255, 150, 60), (120, 200, 255), (255, 210, 80), (120, 230, 150), (255, 120, 160)]


@lru_cache(4)
def quiz_card(reveal):
    cw, ch = 820, 640
    c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 44, fill=(255, 255, 255, 250))
    d.rounded_rectangle((cw // 2 - 190, 30, cw // 2 + 190, 96), 33, fill=ORANGE)
    d.text((cw // 2, 63), "EXAM QUESTION", font=mk.MONT(34, 900), anchor="mm", fill=WHITE)
    for y, q in ((152, "Nepal ki seema India ke"), (207, "kitne rajyon se lagti hai?")):
        f = mk.MONT(44, 850)
        while f.getlength(q) > cw - 70:
            f = mk.MONT(f.size - 2, 850)
        d.text((cw // 2, y), q, font=f, anchor="mm", fill=NAVY)
    for i, o in enumerate(OPTS):
        y = 262 + i * 88
        good = reveal and i == ANS
        fill = (220, 250, 232) if good else ((242, 244, 248) if reveal else (236, 241, 250))
        d.rounded_rectangle((44, y, cw - 44, y + 72), 36, fill=fill, outline=(40, 190, 110) if good else (205, 215, 235), width=6 if good else 3)
        d.ellipse((56, y + 8, 112, y + 64), fill=(40, 190, 110) if good else ((170, 178, 195) if reveal else NAVY))
        d.text((84, y + 36), "ABCD"[i], font=mk.MONT(34, 900), anchor="mm", fill=WHITE)
        d.text((136, y + 36), o, font=mk.MONT(40, 850), anchor="lm", fill=NAVY if (good or not reveal) else (150, 158, 175))
        if good:
            fo = mk.MONT(40, 850); x = 136 + fo.getlength(o) + 40
            d.line([(x - 18, y + 36), (x - 5, y + 50), (x + 18, y + 22)], fill=(40, 190, 110), width=8, joint="curve")
    return c


def timer_sprite(frac, n):
    s = 200
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((10, 10, s - 10, s - 10), fill=(255, 255, 255, 245))
    d.arc((22, 22, s - 22, s - 22), -90, -90 + 360 * frac, fill=ORANGE if n > 2 else RED, width=16)
    d.text((s / 2, s / 2), str(n), font=mk.MONT(88, 900), anchor="mm", fill=NAVY)
    return im


def quiz(t):
    b = S[25]
    fills = []
    if t > b - 0.05:
        for i, s in enumerate(QSTATES):
            t0 = STATE_BEATS[i] - 0.1
            if t > t0:
                fills.append((STATE_GEO[s], SCOL[i], ramp(t, t0, t0 + 0.25)))
    img, cam, lv = quiz_map(t, fills)
    finish(img, t)
    reveal = t >= b - 0.05
    k = ramp(t, S[24] - 0.1, S[24] + 0.35)
    if not reveal:
        img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(110 * k),)))
    cx = 1440 if not reveal else lerp(1440, 1560, ease((t - b) / 0.5))
    put(img, quiz_card(reveal), cx, 400 + (1 - k) * 80, k, 0.9 if not reveal else lerp(0.9, 0.72, ease((t - b) / 0.5)))
    tq0 = E[24] + 0.1
    if tq0 < t < b - 0.05:
        left = b - 0.05 - t
        n = max(1, math.ceil(left))
        put(img, timer_sprite(left / (b - 0.05 - tq0), n), cx, 890, 1.0, pop(t, tq0 + (b - 0.05 - tq0) - n, 0.25, 0.15))
        put(img, pill_sprite("Comment your answer!", 40, YELLOW, NAVY), 560, H - 140, ramp(t, tq0 + 0.3, tq0 + 0.6))
    if reveal:
        put(img, rich_sprite("{g}B) 5 RAJYA!", 96, 950, 12), 640, 120, ramp(t, b - 0.05, b + 0.2), pop(t, b - 0.05, 0.4, 0.3))
        flash(img, t, b - 0.05, 0.3, 150)
        for i, s in enumerate(QSTATES):
            t0 = STATE_BEATS[i] - 0.1
            if t > t0:
                c = STATE_GEO[s].representative_point()
                if s == "Uttar Pradesh":
                    c = type(c)(80.6, 27.0)
                x, y, z = gscreen(cam, lv, c.x, c.y)
                if z > 0:
                    pill_at(img, QSHORT.get(s, s), 30, SCOL[i], x, y, ramp(t, t0, t0 + 0.2), pop(t, t0), NAVY, 0, 1240)
        pill_at(img, "Uttarakhand · UP · Bihar · West Bengal · Sikkim", 30, WHITE, 1560, 760, ramp(t, STATE_BEATS[-1], STATE_BEATS[-1] + 0.3), 1.0, NAVY, 1000, W)
    ke = ramp(t, S[26] - 0.2, S[26] + 0.25)
    if ke <= 0:
        source(img, "Map: Natural Earth (India's official view) · states bordering Nepal: MHA")
    return img


# ── frame ───────────────────────────────────────────────────────────────
RENDER = {"map1": map1, "hook": hook, "name": name, "dates": dates, "photos": photos, "route": route, "border": border,
          "visa": visa, "line": line_scene, "gauge": gauge, "phases": phases, "coaches": coaches, "timetable": timetable,
          "recap": recap, "quiz": quiz}


def frame(t):
    img = mk.scene_frame(SCENES, t, lambda n, tt: RENDER[n](tt), WH)
    ke = ramp(t, S[26] - 0.2, S[26] + 0.25)
    if ke > 0:
        put(img, mk.end_card_wide("Ministry of Railways (PIB) · Embassy of India, Kathmandu · MHA · Map: Natural Earth (India's official view) · Photos: Wikimedia Commons"),
            W / 2, H / 2 + (1 - ke) * 40, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:06.2f}.jpg", quality=86)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "saryu-kamala-yt.mp4")
