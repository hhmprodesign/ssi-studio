"""Saryu-Kamala Express — Ayodhya Cantt ↔ Janakpur Dham (Nepal).  (v2, 24 Nov 2026)
v2 after Harsh's notes: approved hook "Ram ji ki Ayodhya se, Sita ji ke Janakpur tak… ab seedhi train!", no rivers,
approval (14 Nov, Ministry of Railways) + launch (23 Nov), India–Nepal ties line, 3D train animation, 3D train moving
on a tilted 3D map, real photos (Wikimedia Commons, CC BY-SA, credited on screen).
Scenes (voice = Indic Parler-TTS "parvati", 8 lines):
  hook (1): Ram ki Paidi photo → Janaki Mandir photo → 3D LHB-style train rushes at the camera, "ab SEEDHI TRAIN!"
  name (2): 3D tracking shot alongside the train; SARYU-KAMALA EXPRESS stamp; Ayodhya Cantt ↔ Janakpur Dham
  dates (3): calendar pages 14 NOV (manzoori · Rail Mantralaya) → 23 NOV (launch · India + Nepal) over the 3D train
  route (4): tilted 3D map, 3D train runs the route through the 10 stops; 604 km / ~19 ghante / 10 stops;
             India–Nepal border lights up after Jaynagar — NEPAL!
  weekly (5): week strip (MONDAY) + LHB photo card + coach mix pills (8 AC · 7 SL · 1 SLR · 1 power car)
  bond (6): Ayodhya + Janakpur photos joined by a glowing rail, "sadiyon purana rishta… aur bhi MAZBOOT"
  quiz (7) · end card (8)
Quiz answer: B Madhesh — never shown before the quiz card. No politician names or photos.
Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math, re
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.ops import linemerge
import mapkit as mk
import train3d as t3
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE, VIOLET)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: T[i][0] for i in T}; E = {i: T[i][1] for i in T}
DUR = round(E[8] + 1.6, 2)
WH = 0.15
SCENES = [("hook", -9, S[2] - WH), ("name", S[2] - WH, S[3] - WH), ("dates", S[3] - WH, S[4] - WH),
          ("route", S[4] - WH, S[5] - WH), ("weekly", S[5] - WH, S[6] - WH), ("bond", S[6] - WH, DUR + 9)]
DEEP = (6, 18, 46)

# word beats (from the pauses in the Parler clips; offsets inside each line)
AYO_W, JNK_W, SEEDHI = S[1] + 0.2, S[1] + 1.85, S[1] + 3.5
TITLE_W, ENDS_W = S[2] + 0.85, S[2] + 2.4
D14, D23 = S[3] + 0.2, S[3] + 2.2
KM_W, HR_W, STOP_W, NEPAL_W = S[4] + 0.25, S[4] + 1.6, S[4] + 3.2, S[4] + 4.95
MON_W, REG_W = S[5] + 1.9, S[5] + 4.05
RISHTA_W, MAZ_W = S[6] + 1.4, S[6] + 2.9
SHOT0_T = {"hook": SEEDHI - 0.12, "name": S[2] - WH, "dates": S[3] - WH}

# ── photos (Wikimedia Commons, credited on screen) ──────────────────────
CRED = {c["file"]: c for c in json.load(open(os.path.join(HERE, "assets", "credits.json")))}
AYO_PH, JNK_PH, JNK_NIGHT, LHB_PH = "ayodhya_ghat_05.jpg", "janaki_mandir_05.jpg", "janaki_mandir_07.jpg", "lhb_train_07.jpg"
PLACE = {AYO_PH: "Ram ki Paidi, Ayodhya", JNK_PH: "Janaki Mandir, Janakpur Dham", JNK_NIGHT: "Janaki Mandir, Janakpur Dham",
         LHB_PH: "LHB coaches (representative photo)"}


def cred_text(f):
    c = CRED[f]
    m = re.search(r"(19|20)\d\d", c.get("date") or ""); yr = m.group(0) if m else ""
    return f"Photo: {c['artist']} · Wikimedia Commons · {c['license']}" + (f" · {yr}" if yr else "")


@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


def full_photo(name, q, k0, k1):
    """Full-screen crop with a slow camera move from k0 to k1 = (cx, cy, zoom) in photo fractions."""
    im = photo(name)
    cx, cy, z = (lerp(u, v, ease(q)) for u, v in zip(k0, k1))
    h = min(im.height, im.width * H / W) / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w); y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")


@lru_cache(6)
def blurred_bg(name, dark=0.5):
    im = photo(name)
    sc = max(W / im.width, H / im.height)
    b = im.resize((int(im.width * sc) + 2, int(im.height * sc) + 2), Image.BICUBIC)
    b = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
    return Image.blend(b.filter(ImageFilter.GaussianBlur(28)), Image.new("RGB", (W, H), DEEP), dark).convert("RGBA")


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


def credit(img, f, k=1.0, y=1760, tag=True):
    if k <= 0:
        return
    if tag:
        put(img, pill_sprite(PLACE[f], 30, WHITE, NAVY), W / 2, y - 64, k)
    sp = rich_sprite(cred_text(f), 20, 650, 4)
    put(img, sp, W / 2, y, k * 0.95, mk.fit(sp))


# ── shared effects ──────────────────────────────────────────────────────
@lru_cache(1)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W * 0.62), (yy - H / 2) / (H * 0.6))
    a = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6 * 200
    lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (2, 6, 20); lay[..., 3] = a.astype(np.uint8)
    return Image.fromarray(lay, "RGBA")


def dust(img, t, n=50, seed=5):
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        x = (rng.uniform(0, W) + t * rng.uniform(-14, 14)) % W
        y = (rng.uniform(0, H) - t * rng.uniform(10, 40)) % H
        r = rng.uniform(1, 3); tw = 0.5 + 0.5 * math.sin(t * rng.uniform(1, 3) + i)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 210, int(90 * tw)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))


def flash(img, t, t0, dur=0.35, peak=200):
    q = (t - t0) / dur
    if 0 <= q < 1:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(peak * (1 - q) ** 2))))


def shockwave(img, x, y, t, t0, col, rmax=520, dur=0.8):
    q = (t - t0) / dur
    if not 0 < q < 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for off in (0, 0.18):
        qq = q - off
        if qq <= 0:
            continue
        r = 30 + rmax * ease_out(qq)
        d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(230 * (1 - qq)),), width=int(14 * (1 - qq)) + 2)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))


def top_shade(img, h=760, a=170):
    k = np.clip(1 - np.arange(h) / h, 0, 1) ** 1.4
    lay = np.zeros((h, W, 4), np.uint8); lay[..., :3] = (4, 10, 30); lay[..., 3] = (k * a).astype(np.uint8)[:, None]
    img.alpha_composite(Image.fromarray(lay, "RGBA"))


def finish(img, t, dusty=True):
    if dusty:
        dust(img, t)
    img.alpha_composite(vignette())
    img.alpha_composite(mk.vertical_shade())


def pill_at(img, text, size, bg, x, y, k, sc=1.0, fg=NAVY):
    sp = pill_sprite(text, size, bg, fg)
    half = sp.width * sc / 2 + 30
    put(img, sp, min(max(x, half), W - half), y, k, sc)


def shadow_text(img, markup, size, y, k, sc=1.0, width=10):
    sp = rich_sprite(markup, size, 900, width)
    put(img, sp, W / 2, y, k, sc * mk.fit(sp))


def big_center(img, markup, size, t, t0, y=960, k=1.0):
    sp = rich_sprite(markup, size, 980, 14)
    put(img, sp, W / 2, y, k * ramp(t, t0 - 0.05, t0 + 0.08), pop(t, t0 - 0.05, 0.35, 0.35) * mk.fit(sp))


def source(img, txt, y=1790):
    sp = rich_sprite(txt, 20, 650, 4)
    put(img, sp, W / 2, y, 0.85, mk.fit(sp))


@lru_cache(6)
def stamp_sprite(txt, col, w=620):
    s = Image.new("RGBA", (w, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, 218), 34, outline=col + (255,), width=14, fill=(14, 8, 30, 150))
    f = mk.MONT(130, 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, 115), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(30, 0, 60))
    return s.rotate(-6, expand=True, resample=Image.BICUBIC)


# ── realistic 3D train: frames rendered in Blender (blender_train.py) ──
B3D = os.path.join(OUT, "b3d")
SHOT0 = {}                                                   # shot name → video time of its first frame (set below)


SHOT0.update(SHOT0_T)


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
    fs = sorted(os.listdir(d)) if os.path.isdir(d) else []
    if fs:
        last = fs[-1] if i > int(fs[-1][:4]) else fs[0]
        return _bimg(os.path.join(d, last)).convert("RGBA")
    return Image.new("RGBA", (W, H), DEEP + (255,))


# ── 1. hook ─────────────────────────────────────────────────────────────
def hook(t):
    if t < JNK_W - 0.12:                                       # "Ram ji ki Ayodhya se" — Ram ki Paidi at sunset
        q = (t + 0.3) / (JNK_W + 0.3)
        img = full_photo(AYO_PH, q, (0.45, 0.55, 1.05), (0.55, 0.5, 1.25))
        top_shade(img); finish(img, t, False)
        credit(img, AYO_PH, ramp(t, 0.2, 0.5))
        shadow_text(img, "Ram ji ki", 80, 360, ramp(t, 0.0, 0.2), pop(t, 0.0))
        big_center(img, "{o}AYODHYA{/} se", 120, t, AYO_W, 480)
    elif t < SEEDHI - 0.12:                                    # "Sita ji ke Janakpur tak" — Janaki Mandir
        q = (t - JNK_W) / (SEEDHI - JNK_W)
        img = full_photo(JNK_PH, q, (0.5, 0.45, 1.05), (0.5, 0.42, 1.3))
        top_shade(img); finish(img, t, False)
        credit(img, JNK_PH, 1.0)
        shadow_text(img, "Sita ji ke", 80, 360, 1.0, pop(t, JNK_W - 0.1))
        big_center(img, "{v}JANAKPUR{/} tak…", 120, t, JNK_W, 480)
        flash(img, t, JNK_W - 0.12, 0.25, 160)
    else:                                                      # "ab seedhi train!" — 3D train rushes at the camera
        img = bframe("hook", t)
        top_shade(img, 700, 140)
        finish(img, t, False)
        big_center(img, "ab {y}SEEDHI|TRAIN!", 150, t, SEEDHI, 470)
        flash(img, t, SEEDHI - 0.12, 0.35, 220)
    return img


# ── 2. name: tracking shot ──────────────────────────────────────────────
def name(t):
    img = bframe("name", t)
    top_shade(img, 500, 120)
    finish(img, t, False)
    k0 = ramp(t, TITLE_W - 0.05, TITLE_W + 0.15)
    shockwave(img, W / 2, 1230, t, TITLE_W, ORANGE, 520)
    put(img, stamp_sprite("SARYU-KAMALA", ORANGE, 900), W / 2, 1200, k0, pop(t, TITLE_W - 0.05, 0.35, 0.3))
    shadow_text(img, "{y}EXPRESS", 120, 1385, k0, pop(t, TITLE_W + 0.1))
    pill_at(img, "Ayodhya Cantt (UP)", 40, ORANGE, W / 2, 1520, ramp(t, ENDS_W, ENDS_W + 0.2), pop(t, ENDS_W))
    put(img, rich_sprite("{y}↕", 56, 900, 6), W / 2, 1590, ramp(t, ENDS_W + 0.4, ENDS_W + 0.6))
    pill_at(img, "Janakpur Dham (Nepal)", 40, VIOLET, W / 2, 1660, ramp(t, ENDS_W + 0.9, ENDS_W + 1.1), pop(t, ENDS_W + 0.9), WHITE)
    source(img, "3D animation (illustrative livery) · Source: Ministry of Railways (PIB)")
    return img


# ── 3. dates ────────────────────────────────────────────────────────────
@lru_cache(4)
def cal_page(day, mon, top_col):
    w, h = 300, 330
    s = Image.new("RGBA", (w + 40, h + 50), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 34, 20 + w, 34 + h), 30, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 30, fill=WHITE)
    d.rounded_rectangle((20, 20, 20 + w, 110), 30, fill=top_col); d.rectangle((20, 80, 20 + w, 110), fill=top_col)
    for x in (90, 250):
        d.ellipse((x - 12, 8, x + 12, 32), fill=(60, 66, 90))
    d.text((20 + w / 2, 66), f"{mon} 2026", font=mk.MONT(40, 900), anchor="mm", fill=WHITE)
    d.text((20 + w / 2, 225), day, font=mk.MONT(170, 900), anchor="mm", fill=NAVY)
    return s


def dates(t):
    a = S[3]
    img = bframe("dates", t)
    img.alpha_composite(Image.new("RGBA", (W, H), DEEP + (120,)))
    finish(img, t, False)
    for t0, day, lab1, lab2, col, x in ((D14, "14", "MANZOORI", "Rail Mantralaya", ORANGE, W / 2 - 205),
                                        (D23, "23", "LAUNCH", "India + Nepal (virtual)", VIOLET, W / 2 + 205)):
        if t < t0 - 0.1:
            continue
        flip = ease_out((t - t0 + 0.1) / 0.45)
        pg = cal_page(day, "NOV", col)
        sq = pg.resize((pg.width, max(2, int(pg.height * max(0.02, flip)))), Image.BILINEAR)
        put(img, sq, x, 820, 1.0, pop(t, t0 + 0.3, 0.35, 0.12))
        shockwave(img, x, 820, t, t0 + 0.2, col, 260)
        pill_at(img, lab1, 46, col, x, 1080, ramp(t, t0 + 0.25, t0 + 0.45), pop(t, t0 + 0.25), NAVY if col == ORANGE else WHITE)
        sp = rich_sprite(lab2, 34, 800, 6)
        put(img, sp, x, 1160, ramp(t, t0 + 0.4, t0 + 0.6), 0.9 * min(1.0, 400 / max(1, sp.width - 60)))
    shadow_text(img, "Kab hua {y}faisla?", 84, 400, ramp(t, a, a + 0.2), pop(t, a))
    if t > D23 + 0.8:
        put(img, rich_sprite("{y}→", 90, 900, 8), W / 2, 820, ramp(t, D23 + 0.8, D23 + 1.0))
    source(img, "Source: Ministry of Railways (PIB, 14 Nov 2026) · launch 23 Nov 2026")
    return img


# ── 4. route on the 3D map ──────────────────────────────────────────────
STOPS = [("Ayodhya Cantt", 82.145, 26.775, True), ("Ayodhya Dham", 82.205, 26.795, False),
         ("Mankapur", 82.23, 27.05, False), ("Basti", 82.73, 26.80, False), ("Gorakhpur", 83.37, 26.76, True),
         ("Narkatiaganj", 84.47, 27.10, False), ("Raxaul", 84.85, 26.98, True), ("Sitamarhi", 85.48, 26.59, True),
         ("Shisho", 85.87, 26.20, False), ("Madhubani", 86.07, 26.35, False), ("Jaynagar", 86.14, 26.59, True),
         ("Janakpur Dham", 85.92, 26.73, True)]
LV = mk.Level("C", 80.0, 88.5, 23.0, 30.5, 400)               # same level as the map cache (texture source)
GEO = {}
_ready = False


def tpx(lon, lat):
    return LV.px(lon, lat)


def g3(lon, lat):
    x, z = tpx(lon, lat)
    return (x, 0.0, z)


def catmull(pts, n=10):
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, P[i - 1:i + 3])
        for k in range(n):
            u = k / n
            out.append(0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    out.append(np.array(pts[-1]))
    return np.array(out)


def setup():
    global _ready
    if _ready:
        return
    india, nepal = mk.BYNAME["India"], mk.BYNAME["Nepal"]
    mk.build_levels([LV], {}, OUT + "cache")
    f = OUT + "cache/tex3d.png"
    if os.path.exists(f):
        tex = Image.open(f).convert("RGB")
    else:
        base = LV.base.convert("RGBA")
        land = base.copy()
        tex = base.copy(); tex.alpha_composite(Image.new("RGBA", base.size, DEEP + (110,)))
        for geom, tint, ta in ((india, (255, 196, 110), 0.22), (nepal, (190, 150, 255), 0.42)):
            m = Image.new("L", base.size, 0); md = ImageDraw.Draw(m)
            for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
                pts = [tpx(x, y) for x, y in g.exterior.coords]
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
    GEO["map"] = t3.Map3D(tex)
    g = india.boundary.intersection(nepal.buffer(0.02))
    g = linemerge(g) if g.geom_type == "MultiLineString" else g
    GEO["border"] = [[tpx(x, y) for x, y in l.simplify(0.01).coords] for l in (g.geoms if hasattr(g, "geoms") else [g]) if l.length > 0.02]
    ctrl = [tpx(lo, la) for _, lo, la, _ in STOPS]
    path = catmull(ctrl, 12)
    for _ in range(4):                    # Chaikin passes: round the tight turn at Jaynagar so the rake stays coupled
        q = 0.75 * path[:-1] + 0.25 * path[1:]; r = 0.25 * path[:-1] + 0.75 * path[1:]
        path = np.vstack([path[:1], np.column_stack([q, r]).reshape(-1, 2), path[-1:]])
    seg = np.hypot(*np.diff(path, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    GEO["path"], GEO["cum"] = path, cum
    GEO["stop_s"] = [float(cum[int(np.argmin(np.hypot(*(path - np.array(c)).T)))]) for c in ctrl]
    _ready = True


def path_at(s):
    path, cum = GEO["path"], GEO["cum"]
    s = min(max(s, 0), cum[-1])
    i = max(0, min(int(np.searchsorted(cum, s)) - 1, len(cum) - 2))
    q = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-9)
    p = path[i] + (path[i + 1] - path[i]) * q
    return float(p[0]), float(p[1])


def yaw_at(s):
    a, b = path_at(s - 6), path_at(s + 6)
    return math.atan2(b[1] - a[1], b[0] - a[0])


def map_poly(img, cam, pts2d, col, width, a=1.0):
    sc = [cam.screen((x, 0.0, z)) for x, z in pts2d]
    sc = [(x * 2, y * 2) for x, y, zz in sc if zz > 1]
    if len(sc) < 2 or a <= 0:
        return
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line(sc, fill=col + (int(190 * a),), width=width * 6, joint="curve")
    img.alpha_composite(lay.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10)))
    c = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
    dc.line(sc, fill=col + (int(255 * a),), width=width * 2, joint="curve")
    dc.line(sc, fill=(255, 255, 255, int(220 * a)), width=max(2, width // 2 * 2), joint="curve")
    img.alpha_composite(c.resize((W, H), Image.LANCZOS))


SPR_S = 4.0                       # metres → map texture px (exaggerated so the train reads on the map)
SPR_PPM = 512 / 30                # sprite pixels per metre (ortho scale 30 m over 512 px)


@lru_cache(128)
def sprite(kind, i):
    f = os.path.join(B3D, "sprites", f"{kind}_{i:02d}.png")
    return Image.open(f).convert("RGBA") if os.path.exists(f) else None


def _warp_sprite(sp, M, cx, cy):
    """Place sprite with 2×2 matrix M (sprite px → screen px) so that the sprite centre lands at (cx, cy)."""
    w, h = sp.size
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ M.T
    x0, y0 = np.floor(corners.min(0)); x1, y1 = np.ceil(corners.max(0))
    ow, oh = int(x1 - x0) + 2, int(y1 - y0) + 2
    if ow < 2 or oh < 2 or ow > 3000 or oh > 3000:
        return None
    Mi = np.linalg.inv(M)
    # output (u, v) → sprite: s = Mi @ ([u, v] + [x0, y0]) + [w/2, h/2]
    off = Mi @ np.array([x0, y0]) + np.array([w / 2, h / 2])
    out = sp.transform((ow, oh), Image.AFFINE, (Mi[0, 0], Mi[0, 1], off[0], Mi[1, 0], Mi[1, 1], off[1]), Image.BICUBIC)
    return out, int(round(cx + x0)), int(round(cy + y0))


def map_train(img, cam, hs, n=5, pitch=math.radians(27)):
    """Loco + coaches rendered in Blender (same camera pitch), each warped so that its two ends sit exactly on the
    route — the rake stays coupled even round the tight turn at Jaynagar."""
    items = []
    for i in range(n):
        Lm = 20.6 if i == 0 else 23.54
        Lc = Lm * SPR_S
        front = hs - (0 if i == 0 else (20.6 + 0.9) * SPR_S + (i - 1) * (23.54 + 0.9) * SPR_S)
        back = front - Lc
        if back < 0:
            break
        (fx, fz), (bx, bz) = path_at(front), path_at(back)
        x, z = (fx + bx) / 2, (fz + bz) / 2; yaw = math.atan2(fz - bz, fx - bx)
        k = int(round(((-yaw) % (2 * math.pi)) / (2 * math.pi / 48))) % 48
        sp = sprite("loco" if i == 0 else "coach", k)
        if sp is None:
            continue
        hgt = 2.0 * SPR_S
        sx, sy, zc = cam.screen((x, hgt, z))
        if zc < 1:
            continue
        ks = SPR_S * cam.fpx / (2 * zc) / SPR_PPM                       # uniform perspective scale
        phi = 2 * math.pi * k / 48
        half = Lm / 2 * SPR_PPM * (Lc / max(math.hypot(fx - bx, fz - bz), 1e-6)) ** 0     # sprite half-length (px)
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
        r, b = min(im.width, W - ox), min(im.height, H - oy)
        if r > l and b > t_:
            img.alpha_composite(im.crop((l, t_, r, b)), (ox + l, oy + t_))


def route(t):
    a = S[4]
    L = GEO["cum"][-1]
    run0, run1 = a + 0.1, NEPAL_W - 0.25
    hs = lerp(0, L, ease((t - run0) / (run1 - run0))) if t > run0 else 0
    hs = max(hs, 30)
    hx, hz = path_at(hs)
    # camera from the south (north up), following the train; closes in on Jaynagar/Janakpur at the end
    k_end = ramp(t, NEPAL_W - 1.0, NEPAL_W + 0.3)
    back, height = lerp(1100, 820, k_end), lerp(560, 440, k_end)
    tx = lerp(hx, tpx(86.0, 26.66)[0], k_end * 0.6)
    tz = hz - 120
    cam = t3.Cam((tx, height, tz + back), (tx, 0, tz - 60), fov=52)
    img = GEO["map"].ground(cam)
    if t > NEPAL_W - 0.3:
        for ln in GEO["border"]:
            map_poly(img, cam, ln, VIOLET, 5, ramp(t, NEPAL_W - 0.3, NEPAL_W) * (0.75 + 0.25 * math.sin(t * 6)))
    n = int(np.searchsorted(GEO["cum"], hs))
    pts = [tuple(p) for p in GEO["path"][:n]] + [path_at(hs)]
    map_poly(img, cam, pts, ORANGE, 7)
    labels = []
    for (nm, lo, la, lab), ss in zip(STOPS, GEO["stop_s"]):
        x, y, z = cam.screen(g3(lo, la))
        if z < 1 or hs < ss - 1:
            continue
        ts = run0 + (run1 - run0) * (ss / L)
        col = VIOLET if nm.startswith("Janakpur") else (ORANGE if nm.startswith("Ayodhya") else WHITE)
        put(img, mk.radial(col, 22, 1.4), x, y, 0.9)
        ImageDraw.Draw(img).ellipse((x - 8, y - 8, x + 8, y + 8), fill=col, outline=NAVY, width=3)
        shockwave(img, x, y, t, ts, col, 80, 0.5)
        if lab and -60 < x < W + 60:
            labels.append((nm, col, x, y))
    # 3D train on the map (boxes that follow the route coach by coach)
    map_train(img, cam, hs)
    hxs, hys, _ = cam.screen((hx, 2.0, hz))
    if t < run1:
        put(img, mk.radial((255, 236, 170), 60, 1.6), hxs, hys, 0.6)
    finish(img, t)
    for nm, col, x, y in labels:
        if nm in ("Jaynagar", "Janakpur Dham") and t < NEPAL_W - 0.1:
            continue
        lab = {"Ayodhya Cantt": "Ayodhya", "Janakpur Dham": "JANAKPUR DHAM", "Jaynagar": "Jaynagar (India)"}.get(nm, nm)
        dy = -48 if nm in ("Ayodhya Cantt", "Raxaul", "Janakpur Dham") else 48
        pill_at(img, lab, 30, col, x, y + dy, 1.0, fg=WHITE if col == VIOLET else NAVY)
    if t > NEPAL_W - 0.05:
        put(img, stamp_sprite("NEPAL!", VIOLET), W / 2, 1560, 1.0, lerp(2.0, 1.0, ease_out((t - NEPAL_W + 0.05) / 0.2)))
        flash(img, t, NEPAL_W - 0.02, 0.3, 140)
    q = ease_out((t - KM_W) / 1.1)
    km = "604 km" if q >= 0.999 else f"{int(604 * max(q, 0))} km"
    put(img, pill_sprite(km, 84, ORANGE, NAVY), W / 2, 370, ramp(t, KM_W - 0.1, KM_W + 0.05), pop(t, KM_W - 0.1, 0.3))
    pill_at(img, "~19 ghante", 46, YELLOW, W / 2 - 190, 490, ramp(t, HR_W, HR_W + 0.15), pop(t, HR_W))
    pill_at(img, "10 stops", 46, CYAN, W / 2 + 190, 490, ramp(t, STOP_W, STOP_W + 0.15), pop(t, STOP_W))
    source(img, "Route schematic · stops: Ministry of Railways (PIB) · Map: India's official boundary (Natural Earth)")
    return img


# ── 5. weekly + coaches ─────────────────────────────────────────────────
@lru_cache(16)
def day_tile(lab, hot):
    w, h = 108, 150
    s = Image.new("RGBA", (w + 24, h + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((12, 22, 12 + w, 22 + h), 20, fill=(0, 0, 0, 150))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d.rounded_rectangle((12, 12, 12 + w, 12 + h), 20, fill=ORANGE if hot else (34, 52, 100), outline=WHITE if hot else (80, 100, 150), width=4)
    d.rectangle((12, 12, 12 + w, 50), fill=NAVY if hot else (24, 36, 74))
    d.text((12 + w / 2, 31), "DAY", font=mk.MONT(18, 800), anchor="mm", fill=(200, 210, 235))
    d.text((12 + w / 2, 105), lab, font=mk.MONT(40, 900), anchor="mm", fill=WHITE if hot else (170, 185, 220))
    return s


def weekly(t):
    a = S[5]
    img = blurred_bg(LHB_PH, 0.55).copy()
    z = lerp(1.0, 1.15, ease((t - a) / (E[5] - a)))
    put(img, card(LHB_PH, 880, 520, z, 0.55, 0.5), W / 2, 1290, ramp(t, a + 0.1, a + 0.4), pop(t, a + 0.1, 0.35, 0.08))
    days = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    x0 = W / 2 - 3 * 122
    for i, dn in enumerate(days):
        t0 = a + 0.04 * i
        hot = dn == "MON" and t > MON_W
        sc = pop(t, t0) * ((1.22 + 0.04 * math.sin(t * 8)) if hot else 1)
        put(img, day_tile(dn, hot), x0 + i * 122, 620, ramp(t, t0, t0 + 0.2) * (1 if hot or t < MON_W else 0.55), sc)
    if t > MON_W:
        shockwave(img, x0, 620, t, MON_W, ORANGE, 280)
    finish(img, t)
    shadow_text(img, "Hafte mein {y}SIRF 1 BAAR", 80, 370, ramp(t, a, a + 0.2), pop(t, a))
    if t > MON_W:
        pill_at(img, "Har MONDAY 5:50 PM · Ayodhya Cantt", 38, ORANGE, W / 2, 800, ramp(t, MON_W, MON_W + 0.2), pop(t, MON_W))
        pill_at(img, "Wapsi: SATURDAY 1:10 PM · Janakpur", 32, VIOLET, W / 2, 880, ramp(t, MON_W + 0.4, MON_W + 0.6), fg=WHITE)
    if t > REG_W:
        pill_at(img, "Regular service: 28 Nov 2026 se", 40, YELLOW, W / 2, 970, ramp(t, REG_W, REG_W + 0.2), pop(t, REG_W))
    for i, (txt, col) in enumerate((("17 coach LHB", WHITE), ("8 AC", CYAN), ("7 Sleeper", ORANGE),
                                    ("1 Luggage/Divyang", YELLOW), ("1 Power car", (170, 176, 190)))):
        ti = a + 0.8 + 0.15 * i
        x = W / 2 if i == 0 else W / 2 - 210 + ((i - 1) % 2) * 420
        y = 1100 if i == 0 else 1430 + ((i - 1) // 2) * 80
        pill_at(img, txt, 40 if i == 0 else 32, col, x, y, ramp(t, ti, ti + 0.15), pop(t, ti))
    put(img, pill_sprite("Representative photo", 24, WHITE, NAVY), W / 2, 1700, ramp(t, a + 0.3, a + 0.6))
    credit(img, LHB_PH, ramp(t, a + 0.3, a + 0.6), 1760, tag=False)
    return img


# ── 6. bond ─────────────────────────────────────────────────────────────
def bond(t):
    a = S[6]
    img = blurred_bg(JNK_NIGHT, 0.5).copy()
    z = lerp(1.0, 1.12, ease((t - a) / (E[6] - a + 1)))
    k1, k2 = ramp(t, a, a + 0.3), ramp(t, a + 0.35, a + 0.65)
    put(img, card(AYO_PH, 820, 470, z, 0.5, 0.5), W / 2 - (1 - k1) * 300, 760, k1)
    put(img, card(JNK_NIGHT, 820, 470, z, 0.5, 0.45), W / 2 + (1 - k2) * 300, 1330, k2)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fr = ramp(t, a + 0.7, RISHTA_W + 0.3)
    y0, y1 = 1000, 1090
    if fr > 0:
        ym = lerp(y0, y1, fr)
        for k in range(int((ym - y0) / 22) + 1):
            d.line((W / 2 - 80, y0 + k * 22, W / 2 + 80, y0 + k * 22), fill=(255, 200, 140, 220), width=6)
        for xo in (-60, 60):
            d.line((W / 2 + xo, y0, W / 2 + xo, ym), fill=ORANGE + (255,), width=10)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10))); img.alpha_composite(lay)
    if t > MAZ_W:
        put(img, mk.radial((255, 220, 150), 260, 1.6), W / 2, 1045, 0.5 + 0.2 * math.sin(t * 6))
        shockwave(img, W / 2, 1045, t, MAZ_W, YELLOW, 600)
    finish(img, t)
    pill_at(img, "AYODHYA", 34, ORANGE, W / 2, 560, k1, pop(t, a))
    pill_at(img, "JANAKPUR DHAM · NEPAL", 34, VIOLET, W / 2, 1560, k2, pop(t, a + 0.35), WHITE)
    shadow_text(img, "Sadiyon purana {o}RISHTA{/}…", 74, 330, ramp(t, RISHTA_W - 0.2, RISHTA_W), pop(t, RISHTA_W - 0.2))
    if t > MAZ_W:
        big_center(img, "ab rail se aur bhi|{y}MAZBOOT!", 92, t, MAZ_W, 1045)
    sp = rich_sprite(f"Photos: {CRED[AYO_PH]['artist']}, {CRED[JNK_NIGHT]['artist']} · Wikimedia Commons · CC BY-SA", 20, 650, 4)
    put(img, sp, W / 2, 1760, 0.9, mk.fit(sp))
    return img


def render(name_, t):
    return {"hook": hook, "name": name, "dates": dates, "route": route, "weekly": weekly, "bond": bond}[name_](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, render, WH)
    mk.quiz_overlay(img, t, S[7], S[8], "Janakpur Dham Nepal ke", "kis Province mein hai?", ("Bagmati", "Madhesh", "Lumbini", "Koshi"))
    ke = ramp(t, S[8] - 0.2, S[8] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Ministry of Railways (PIB) · Photos: Wikimedia Commons (CC BY-SA) · Map: Natural Earth"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "saryu_kamala.mp4")
