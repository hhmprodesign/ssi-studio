"""G20 explained (rework: what / why / what happens) — "Naam G20… par members 21! Kaise?" Voice parvati_excited. 22 Dec 2026.
3D globe (studio/globe3d.py): the 19 countries, then the EU, then the African Union rise out of the surface.
Photos: PIB (Miami, 14 Dec 2026), unedited apart from crop / camera move. "Washington" is never shown before the reveal."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk
import globe3d
from script import EXAM_CARD, BASICS_CARD, N


def T(ref):
    """line NAME (script.N) → time: T("why"), T(("why", 1)) = 2nd spoken beat, T(("end", "why"))"""
    if isinstance(ref, str):
        ref = N[ref]
    elif isinstance(ref, tuple):
        ref = ("end", N[ref[1]]) if ref[0] == "end" else (N[ref[0]],) + tuple(ref[1:])
    return S.CUT.T(ref)

HIGHLIGHT, BORDERS, ZOOMS = {}, [], []
END_CREDIT = "PIB · MEA (G20 brief) · Doral Declaration (Dec 2026) · Photos: PIB · Map: Natural Earth (India's official view)"
GOLD, SAFF, AMBER, BLUE, AUG, GREY = (255, 184, 48), (255, 122, 24), (255, 160, 60), (72, 140, 255), (38, 214, 132), (120, 130, 150)
MIAMI, DELHI, ADDIS = (-80.34, 25.82), (77.2, 28.6), (38.7, 9.0)

# map name → (label, lon, lat) in the order they rise (west → east, following the turning globe)
G19 = {
    "United States": ("USA", -98, 39), "Canada": ("CANADA", -105, 58), "Mexico": ("MEXICO", -102, 23.5),
    "Brazil": ("BRAZIL", -52, -10), "Argentina": ("ARGENTINA", -65, -35), "United Kingdom": ("UK", -1.5, 53),
    "France": ("FRANCE", 2.5, 46.8), "Germany": ("GERMANY", 10.3, 51), "Italy": ("ITALY", 12.6, 42.8),
    "South Africa": ("SOUTH AFRICA", 24, -30), "Turkey": ("TÜRKİYE", 35, 39), "Saudi Arabia": ("SAUDI ARABIA", 45, 24),
    "Russia": ("RUSSIA", 90, 62), "India": ("INDIA", 79, 22), "China": ("CHINA", 103, 35),
    "Indonesia": ("INDONESIA", 114, -1), "Republic of Korea": ("SOUTH KOREA", 128, 36), "Japan": ("JAPAN", 138, 37),
    "Australia": ("AUSTRALIA", 134, -25)}
ORDER = list(G19)
EU27 = ["Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany",
        "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland",
        "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"]
AFR = ["Algeria", "Angola", "Benin", "Botswana", "Burkina Faso", "Burundi", "Cabo Verde", "Cameroon", "Central African Rep.",
       "Chad", "Comoros", "Republic of the Congo", "Côte d'Ivoire", "Democratic Republic of the Congo", "Djibouti", "Egypt",
       "Eq. Guinea", "Eritrea", "Ethiopia", "Gabon", "Gambia", "Ghana", "Guinea", "Guinea-Bissau", "Kenya", "Lesotho",
       "Liberia", "Libya", "Madagascar", "Malawi", "Mali", "Mauritania", "Mauritius", "Morocco", "Mozambique", "Namibia",
       "Niger", "Nigeria", "Rwanda", "Sao Tome and Principe", "Senegal", "Seychelles", "Sierra Leone", "Somalia",
       "South Africa", "S. Sudan", "Sudan", "Tanzania", "Togo", "Tunisia", "Uganda", "Zambia", "Zimbabwe", "eSwatini"]
assert len(EU27) == 27 and len(G19) == 19
_LATS = {n: mk.BYNAME[n].representative_point().y for n in AFR}
HT = 0.04
_G = None


def globe():
    global _G
    if _G is None:
        _G = globe3d.Globe(os.path.join(S.EP_DIR, "out", "cache"))
    return _G


@lru_cache(1)
def space():
    """deep-blue space with soft nebula + stars"""
    rng = np.random.default_rng(4)
    a = np.zeros((H, W, 3), np.float32) + np.array([5, 11, 30], np.float32)
    n = cv2.resize(rng.random((9, 9)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    m = cv2.resize(rng.random((7, 7)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    a += np.clip(n - .45, 0, 1)[..., None] * np.array([34, 52, 120], np.float32) + np.clip(m - .55, 0, 1)[..., None] * np.array([70, 34, 96], np.float32)
    im = np.clip(a, 0, 255).astype(np.uint8)
    for _ in range(420):
        x, y = int(rng.uniform(0, W)), int(rng.uniform(0, H)); b = int(rng.uniform(70, 235))
        cv2.circle(im, (x, y), 1 if rng.random() < .9 else 2, (b, b, min(255, b + 20)), -1, cv2.LINE_AA)
    return im


# ── camera + globe states ───────────────────────────────────────────────
def view(lon, lat, dist=3.0, tilt=0, c=0.0, w=(.66, .53), t=(.5, .585), yaw=0):
    cx, cy = w if WIDE else t
    return dict(lon=lon, lat=lat, dist=dist, tilt=tilt, c=c, cx=cx, cy=cy, yaw=yaw)


def when(ref, s0=None, s1=None):
    return ref if isinstance(ref, float) else T(ref)


def cam_at(keys, t):
    """keys: [(ref, view, linear?)]; eased (or linear) blend, shortest way round in longitude"""
    ks = [(T(k[0]) if not isinstance(k[0], float) else k[0], k[1], len(k) > 2) for k in keys]
    ks = [k for k in ks if k[0] is not None]
    if t <= ks[0][0] or len(ks) == 1:
        return dict(ks[0][1])
    if t >= ks[-1][0]:
        return dict(ks[-1][1])
    i = max(j for j in range(len(ks)) if ks[j][0] <= t)
    (ta, a, _), (tb, b, li) = ks[i], ks[i + 1]
    q = (t - ta) / max(tb - ta, 1e-3); q = q if li else ease(q)
    out = {k: lerp(a[k], b[k], q) for k in a}
    dl = b["lon"] - a["lon"]
    if not li:
        dl = (dl + 180) % 360 - 180
    out["lon"] = a["lon"] + dl * q
    out["dist"] = math.exp(lerp(math.log(a["dist"]), math.log(b["dist"]), q))
    return out


def spring(q):
    if q <= 0:
        return 0.0
    if q >= 1:
        return 1.0
    return 1 - math.exp(-6 * q) * math.cos(9 * q)


def members(eu=1.0, au=1.0, base=1.0, h=HT):
    u = {n: (h * base, SAFF if n == "India" else (GOLD if i % 2 else AMBER), base) for i, n in enumerate(ORDER)}
    if eu > 0:
        for n in EU27:
            hh, c, m = u.get(n, (0, BLUE, 0))
            u[n] = (max(hh, h * eu), tuple(int(lerp(c[k], BLUE[k], eu)) for k in range(3)), max(m, eu))
    if au > 0:
        for n in AFR:
            hh, c, m = u.get(n, (0, AUG, 0))
            if n != "South Africa":
                u[n] = (max(hh, h * au), AUG, max(m, au))
    return u


def draw_globe(img, v, up, a=1.0):
    o = globe().render(v, up, W, H)
    bg = space()
    ia = (255 - o[..., 3])
    rgb = cv2.add(cv2.multiply(bg, cv2.merge([ia, ia, ia]), scale=1 / 255), o[..., :3])
    im = Image.fromarray(rgb).convert("RGBA")
    if a < 1:
        im.putalpha(int(255 * a))
    img.alpha_composite(im)
    img.alpha_composite(shade_band(True, 260 if WIDE else 620, 150))
    img.alpha_composite(shade_band(False, 160 if WIDE else 420, 150), (0, H - (160 if WIDE else 420)))


def gpos(v, lon, lat, h=HT):
    return globe().project(v, lon, lat, W, H, h)


def stroke(img, pts, col, width, a=1.0, glow=True):
    """anti-aliased polyline with a soft glow"""
    if len(pts) < 2 or a <= 0:
        return
    p = (np.array(pts, np.float64) * 16).round().astype(np.int32).reshape(-1, 1, 2)
    m = np.zeros((H, W), np.uint8); cv2.polylines(m, [p], False, 255, width, cv2.LINE_AA, 4)
    if glow:
        q = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        q = cv2.resize(cv2.GaussianBlur(q, (0, 0), 5), (W, H)); q = cv2.convertScaleAbs(q, alpha=1.5 * a)
        img.paste(Image.new("RGBA", (W, H), col + (255,)), (0, 0), Image.fromarray(q))
    lay = Image.new("RGBA", (W, H), tuple(min(255, c + 60) for c in col) + (255,))
    img.paste(lay, (0, 0), Image.fromarray(cv2.convertScaleAbs(m, alpha=a)))


def gc_pt(p0, p1, q, alt):
    a, b = globe3d.unit(*p0), globe3d.unit(*p1)
    w = math.acos(max(-1, min(1, float(a @ b)))); s = math.sin(w)
    p = (math.sin((1 - q) * w) * a + math.sin(q * w) * b) / s
    return math.degrees(math.atan2(p[1], p[0])), math.degrees(math.asin(p[2])), HT + alt * 4 * q * (1 - q)


def arc(img, v, p0, p1, q0, q1, col, width=7, alt=.16, a=1.0):
    seg = []
    for i in range(61):
        q = lerp(q0, q1, i / 60)
        lo, la, h = gc_pt(p0, p1, q, alt)
        x, y, ok = gpos(v, lo, la, h)
        if ok:
            seg.append((x, y))
        elif seg:
            stroke(img, seg, col, width, a); seg = []
    stroke(img, seg, col, width, a)


def pulse(img, v, p0, p1, q, col, r=13, alt=.16, txt=None):
    lo, la, h = gc_pt(p0, p1, q % 1.0, alt)
    x, y, ok = gpos(v, lo, la, h)
    if ok:
        put(img, orb(col, r), x, y)
        if txt:
            ImageDraw.Draw(img).text((x, y), txt, font=mk.MONT(int(r * 1.25), 900), anchor="mm", fill=NAVY)


@lru_cache(32)
def orb(col, r):
    """glossy sphere with a glow"""
    n = r * 6; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); c = n / 2
    d = np.hypot(xx - c, yy - c); o = np.zeros((n, n, 4), np.float32)
    lum = np.clip(1.25 - np.hypot(xx - c + r * .35, yy - c + r * .4) / (r * 1.55), .25, 1.3)
    spec = np.exp(-((xx - c + r * .35) ** 2 + (yy - c + r * .42) ** 2) / (r * r * .06))
    body = np.clip(r - d + .5, 0, 1)
    gl = np.exp(-np.clip(d - r, 0, None) / (r * .5)) * .6
    for k in range(3):
        o[..., k] = np.where(body > 0, np.clip(col[k] * lum + 230 * spec, 0, 255), col[k])
    o[..., 3] = np.clip(np.maximum(body, gl), 0, 1) * 255
    e = np.clip((c - d) / (r * .6), 0, 1); o[..., 3] *= e
    return Image.fromarray(o.astype(np.uint8), "RGBA")


@lru_cache(1)
def plane_big():
    s = Image.new("RGBA", (640, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    w, g = (246, 249, 255, 255), (196, 206, 224, 255)
    d.polygon([(330, 290), (180, 40), (230, 40), (430, 290)], fill=g); d.polygon([(330, 350), (180, 600), (230, 600), (430, 350)], fill=g)
    d.polygon([(90, 300), (30, 200), (70, 200), (170, 300)], fill=g); d.polygon([(90, 340), (30, 440), (70, 440), (170, 340)], fill=g)
    d.rounded_rectangle((60, 284, 600, 356), 36, fill=w); d.polygon([(560, 284), (628, 320), (560, 356)], fill=w)
    d.rectangle((60, 312, 560, 328), fill=(255, 140, 30, 255))
    return s


def plane(img, x, y, ang, size, k=1.0):
    sp = plane_big().rotate(-ang, resample=Image.BICUBIC).resize((size, size), Image.LANCZOS)
    sh = Image.new("RGBA", sp.size, (0, 0, 0, 0)); sh.putalpha(sp.getchannel("A").point(lambda a: int(a * .45)))
    put(img, sh.filter(ImageFilter.GaussianBlur(4)), x + 8, y + 16, k); put(img, sp, x, y, k)


def pin(img, v, lon, lat, name, col, t, a, h=HT, dy=-118, size=None):
    x, y, ok = gpos(v, lon, lat, h)
    k = ramp(t, a - .1, a + .12)
    if ok and k > 0:
        radar(img, x, y, t, col, 1.1, 90); mk.put_pin(img, x, y, k, col, t, a)
        if name:
            pill_xy(img, name, size or (32 if WIDE else 38), col if col != RED else WHITE, x, y + dy, k, pop(t, a))


# ── text helpers ────────────────────────────────────────────────────────
TW = (470, 860)               # 16:9: text column centre, max width


def txt(ref, markup, y=(330, 380), size=(88, 92), until=None, x=None, mw=None):
    """headline: 16:9 in the left column, 9:16 centred"""
    def fn(img, t, k, a):
        n = 0 if WIDE else 1
        sp = rich_sprite(markup, size[n], 950, 12)
        lim = (mw or TW[1]) if WIDE else 880
        put(img, sp, (x or TW[0]) if WIDE else W / 2, y[n], k, pop(t, a) * min(1.0, lim / max(1, sp.width - 60)))
    return custom(ref, fn, until)


def chip(ref, text, y=(620, 1560), size=(38, 44), bg=YELLOW, until=None, x=None):
    def fn(img, t, k, a):
        n = 0 if WIDE else 1
        sp = pill_sprite(text, size[n], bg, NAVY)
        put(img, sp, (x or TW[0]) if WIDE else W / 2, y[n], k, pop(t, a) * min(1.0, ((860 if WIDE else 900)) / sp.width))
    return custom(ref, fn, until)


def cross(ref, text, y=(640, 1540), size=1.0):
    def fn(img, t, k, a):
        sp = S.x_stamp(text); x_, y_ = (TW[0], y[0]) if WIDE else (W / 2, y[1])
        shockwave(img, x_, y_, t, a, RED, 260, .5)
        put(img, sp, x_, y_, k, lerp(1.8, 1.0, ease_out((t - a + .05) / .2)) * min(size, 880 / sp.width))
    return custom(ref, fn)


@lru_cache(64)
def big_num(n, col):
    f = "y" if col == YELLOW else "c" if col == CYAN else "g"
    return rich_sprite("{%s}%s" % (f, n), 230 if WIDE else 220, 950, 16)


def counter(img, n, t, t_last, y=None, col=YELLOW, k=1.0, x=None):
    put(img, big_num(n, col), x or (TW[0] if WIDE else W / 2), y or (520 if WIDE else 505), k, pop(t, t_last, .22, .22))


# ── photos ──────────────────────────────────────────────────────────────
def photo_shot(name, w, h, p0, p1, z=(1.0, 1.06), dur=3.0, cred=True, label=None):
    """big moving photo: 16:9 full-bleed; 9:16 a tall band (h px) over its own blurred copy. p0→p1 = pan (0..1 centre)"""
    def fn(img, t, k, a, t1=None):
        im = S.photo(name); q = min(1.0, max(0.0, (t - a) / dur))
        bw, bh = (W, H) if WIDE else (W, h)
        px, py = lerp(p0[0], p1[0], q), lerp(p0[1], p1[1], q)
        sc = max(bw / im.width, bh / im.height) * lerp(z[0], z[1], q)
        cw, ch = bw / sc, bh / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((bw, bh), Image.LANCZOS if sc < 1 else Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 255)) if bh >= H else S.blurred_bg(name, .45).copy()
        top = 0 if bh >= H else (H - bh) // 2 + 40
        lay.alpha_composite(pic, (0, top))
        if bh < H:
            d = ImageDraw.Draw(lay)
            d.rectangle((0, top - 5, W, top), fill=ORANGE); d.rectangle((0, top + bh, W, top + bh + 5), fill=ORANGE)
        lay.alpha_composite(shade_band(True, 330 if WIDE else 620, 190))
        lay.alpha_composite(shade_band(False, 260 if WIDE else 420, 190), (0, H - (260 if WIDE else 420)))
        if k < 1:
            lay.putalpha(int(255 * k))
        img.alpha_composite(lay)
        flash(img, t, a, .28, 170)
        if cred:
            sp = rich_sprite("REAL PHOTO · Miami, 14 Dec 2026 · Photo: PIB", 20 if WIDE else 24, 750, 4)
            put(img, sp, W - sp.width / 2 if WIDE else W / 2, H - 28 if WIDE else 1700, .92 * k)
    return fn


TABLE = photo_shot("pib_table.jpg", W, 1120, (.18, .5), (.80, .5) if not WIDE else (.55, .5), (1.04, 1.04) if not WIDE else (1.0, 1.10), 3.0)
LEAD_P = photo_shot("pib_leaders.jpg", W, 1240, (.36, .42), (.60, .42) if not WIDE else (.58, .40), (1.0, 1.08), 3.0)
PM = photo_shot("pib_pm.jpg", W, H, (.56, .42), (.52, .40), (1.0, 1.07), 4.0)


# ════════════════════════════════════════════════════════════════════════
#  scenes
# ════════════════════════════════════════════════════════════════════════
# 1 — hook: the whole club already standing out of the globe; "G20" → 21?!
def hook(img, t, k, a):
    v = cam_at([(0.0, view(62, 16, 2.75)), (T(("end", "hook")) + .7, view(108, 20, 3.05))], t)
    b = T(("hook", 1)); q = spring((t - b) / .7) if t > b else 0
    u = members(1, 1, h=HT + .022 * math.sin(math.pi * min(1, max(0, (t - b) / .6))))
    draw_globe(img, v, u)
    x = TW[0] if WIDE else W / 2
    put(img, rich_sprite("Naam: {y}G20", 150 if WIDE else 138, 950, 14), x, 250 if WIDE else 385, 1.0, pop(t, -.1) * (1 - .22 * q))
    if q > 0:
        put(img, rich_sprite("Members: {o}21?!", 106 if WIDE else 124, 950, 14), x, 480 if WIDE else 1560, min(1, q * 3), .6 + .4 * q)
        flash(img, t, b, .3, 130); shockwave(img, v["cx"] * W, v["cy"] * H, t, b, ORANGE, 760, .9)
    c = T(("hook", 3))
    if t > c:
        put(img, rich_sprite("{c}Kaise?", 100 if WIDE else 96, 950, 12), x, 660 if WIDE else 535, ramp(t, c, c + .12), pop(t, c, .3, .3))


# 1 (Short) — Harsh, 22 Dec 2026: show the G20 logo / flags / members in the hook.
# Real G20 logo on the Miami table (PIB photo) → pull back → members at the table → all 21 flags burst in on "21".
FLAG_ROWS = [["us", "gb", "fr", "de"], ["jp", "br", "ca", "it"], ["eu", "in", "african_union"],
             ["cn", "ru", "au"], ["sa", "kr", "tr", "mx"], ["id", "ar", "za"]]
assert sum(map(len, FLAG_ROWS)) == 21


@lru_cache(32)
def flag_tile(c, w=214):
    h = w * 3 // 4; n = 3
    f = Image.open(os.path.join(S.EP_DIR, "assets", "flags", c + ".png")).convert("RGB").resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w * n, h * n), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * n - 1, h * n - 1), 16 * n, fill=255)
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((26, 36, 34 + w, 44 + h), 20, fill=(0, 0, 0, 210))
    s = s.filter(ImageFilter.GaussianBlur(9)); ImageDraw.Draw(s).rounded_rectangle((26, 26, 33 + w, 33 + h), 20, fill=(255, 255, 255, 255))
    s.paste(f, (30, 30), m.resize((w, h), Image.LANCZOS))
    return s


def crop_shot(name, cx, cy, cw):
    """full-screen crop, cw source pixels wide, centred on (cx, cy)"""
    im = S.photo(name); ch = cw * H / W
    if ch > im.height:
        ch = im.height; cw = ch * W / H
    x0 = min(max(cx - cw / 2, 0), im.width - cw); y0 = min(max(cy - ch / 2, 0), im.height - ch)
    r = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    a = np.asarray(r); b = cv2.GaussianBlur(a, (0, 0), 3)
    return Image.fromarray(cv2.addWeighted(a, 1.55, b, -.55, 0)).convert("RGBA")


def hook_short(img, t, k, a):
    b, c = T(("hook", 1)) - .06, T(("hook", 3)) - .05
    cut = .78
    if t < b:
        if t < cut:
            q = ease(ramp(t, .10, cut))
            img.paste(crop_shot("pib_table.jpg", 1048, lerp(515, 533, q), math.exp(lerp(math.log(318), math.log(600), q))), (0, 0))
        else:
            img.paste(crop_shot("pib_leaders.jpg", lerp(850, 1300, ease(ramp(t, cut, b - .08))), 660, 753), (0, 0))
            flash(img, t, cut, .18, 150)
        img.alpha_composite(shade_band(True, 620, 215)); img.alpha_composite(shade_band(False, 420, 190), (0, H - 420))
        put(img, rich_sprite("Naam: {y}G20", 160, 950, 16), W / 2, 385 if t < cut else 1500, 1.0, 1 + .10 * max(0, 1 - t / .18))
        put(img, rich_sprite("REAL PHOTO · Miami, 14 Dec 2026 · Photo: PIB", 24, 750, 4), W / 2, 1700, .92)
        return
    img.alpha_composite(S.blurred_bg("pib_table.jpg", .58)); dust(img, t)
    ys = [545, 725, 905, 1240, 1420, 1600]; mid = (W / 2, 1072); i = 0
    shockwave(img, *mid, t, b, ORANGE, 900, .7)
    for r, (row, y) in enumerate(zip(FLAG_ROWS, ys)):
        for j, f in enumerate(row):
            x = W / 2 + (j - (len(row) - 1) / 2) * 236
            q = (t - b - i * .012) / .55; i += 1
            if q <= 0:
                continue
            e = spring(q); fl = 5 * math.sin(t * 2.4 + i * 1.7) * min(1, max(0, q - 1))
            put(img, flag_tile(f), lerp(mid[0], x, e), lerp(mid[1], y, e) + fl, 1.0, .25 + .75 * e)
    put(img, rich_sprite("Members: {o}21?!" if t < c else "{y}21{/} kaise?!", 122 if t < c else 142, 950, 17), *mid, 1.0, pop(t, b, .4, .28) if t < c else pop(t, c, .3, .22) + .025 * math.sin((t - c) * 14))
    put(img, rich_sprite("Naam: {y}G20", 118, 950, 14), W / 2, 385, 1.0)
    flash(img, t, b, .25, 190)


# 2–4 — counting: 19 countries, then the EU, then the African Union
def rise_t(i):
    a, b = T("count19") + .15, T(("end", "count19")) - .35
    return lerp(a, b, i / 18)


def counting(img, t, k, a0):
    t3, t4, t5 = T("eu"), T("au"), T("delhi")
    eu0, au0 = T(("eu", 1)) - .1, T(("au", 2)) - .1
    keys = [(rise_t(0) - .5, view(-118, 24, 3.0)), (rise_t(18) + .25, view(122, 12, 3.0), 1), (t3 + 1.0, view(18, 42, 2.1)),
            (eu0 + .25, view(14, 50, 1.25, 36, 1.0, w=(.66, .6), t=(.5, .62))), (t4 + .1, view(16, 47, 1.2, 36, 1.0, w=(.66, .6), t=(.5, .62))),
            (au0 + .2, view(20, 4, 2.0, 16, 1.0, w=(.66, .52), t=(.5, .6))), (t5, view(24, 6, 1.9, 18, 1.0, w=(.66, .52), t=(.5, .6)))]
    v = cam_at(keys, t)
    u, n, last = {}, 0, 0.0
    for i, nm in enumerate(ORDER):
        q = (t - rise_t(i)) / .5
        if q > 0:
            n += 1; last = rise_t(i)
            u[nm] = (HT * spring(q), SAFF if nm == "India" else (GOLD if i % 2 else AMBER), min(1, q * 2))
    for i, nm in enumerate(sorted(EU27, key=lambda c: mk.BYNAME[c].representative_point().x)):
        q = (t - eu0 - i * .022) / .5
        if q > 0:
            hh, c, m = u.get(nm, (0, BLUE, 0)); w = min(1, q * 2)
            u[nm] = (max(hh, HT * spring(q)), tuple(int(lerp(c[j], BLUE[j], w)) for j in range(3)), max(m, w))
    for nm in AFR:
        q = (t - au0 - (37 - _LATS[nm]) / 72 * .55) / .5
        if q > 0:
            hh, c, m = u.get(nm, (0, AUG, 0)); w = min(1, q * 2)
            u[nm] = (max(hh, HT * spring(q)), AUG if nm != "South Africa" else c, max(m, w))
    draw_globe(img, v, u)
    for i, nm in enumerate(ORDER):
        r = rise_t(i); kk = vis(t, r + .05, r + .85, .1, .25)
        if kk > 0:
            lab, lo, la = G19[nm]; x, y, ok = gpos(v, lo, la, HT * 1.1)
            if ok and (x < 1880 if WIDE else 60 < x < 1020):
                pill_xy(img, lab, 26 if WIDE else 32, WHITE if nm != "India" else ORANGE, x, y - 8, kk, pop(t, r + .05, .2, .25))
    x = TW[0] if WIDE else W / 2
    if t < eu0:
        put(img, rich_sprite("{y}DESH", 84 if WIDE else 80, 950, 12), x, 330 if WIDE else 350, 1)
        if n:
            counter(img, n, t, last if t < t3 else rise_t(18), 520 if WIDE else 500)
        if t > t3 + .15:
            sp = rich_sprite("20th = desh {r}NAHI!", 80 if WIDE else 78, 950, 12)
            put(img, sp, x, 740 if WIDE else 1570, ramp(t, t3 + .15, t3 + .35), pop(t, t3 + .15) * min(1, 860 / sp.width))
    elif t < T(("au", 2)) - .1:
        put(img, rich_sprite("{c}EUROPEAN UNION" if t < t4 + .5 else "Aur {g}21st?", 84 if WIDE else 88, 950, 12), x, 330 if WIDE else 350, 1, pop(t, eu0))
        counter(img, 20, t, eu0, 520 if WIDE else 500, CYAN)
        shockwave(img, v["cx"] * W, v["cy"] * H, t, eu0, CYAN, 620, .8)
        pill_xy(img, "27 desh = 1 member", 40 if WIDE else 46, WHITE, x, 740 if WIDE else 1570, ramp(t, eu0 + .3, eu0 + .5), pop(t, eu0 + .3))
    else:
        put(img, rich_sprite("{g}AFRICAN UNION", 84 if WIDE else 88, 950, 12), x, 330 if WIDE else 350, 1, pop(t, au0))
        counter(img, 21, t, au0, 520 if WIDE else 500, GREEN)
        shockwave(img, v["cx"] * W, v["cy"] * H, t, au0, GREEN, 760, .9)
        pill_xy(img, "55 members = 1 seat", 40 if WIDE else 46, WHITE, x, 740 if WIDE else 1570, ramp(t, au0 + .3, au0 + .5), pop(t, au0 + .3))


# 5 — the 21st seat was given in New Delhi
def delhi(img, t, k, a):
    b, c = T(("delhi", 1)), T(("delhi", 2))
    v = cam_at([(a - .2, view(26, 8, 1.9, 18, 1.0, t=(.5, .6))), (c, view(76, 23, .95, 40, 1.0, w=(.66, .62), t=(.5, .62))),
                (T(("end", "delhi")) + .3, view(80, 25, .85, 42, 1.0, w=(.66, .62), t=(.5, .62)))], t)
    u = members(1, 1); q = spring((t - b) / .7)
    u["India"] = (HT * (1 + .9 * q), SAFF, 1)
    draw_globe(img, v, u)
    hd = HT * (1 + .9 * q)
    p = ease(ramp(t, a + .1, b + .5))
    if p > 0:
        arc(img, v, ADDIS, DELHI, 0, p, YELLOW, 9, .14)
        if p < 1:
            pulse(img, v, ADDIS, DELHI, min(p, .999), GREEN, 26, .14)
    x = TW[0] if WIDE else W / 2
    if t < c - .05:
        put(img, rich_sprite("21st member ki|ENTRY hui…", 84 if WIDE else 88, 950, 12), x, 330 if WIDE else 390, k)
        if t > b:
            sp = rich_sprite("{o}BHARAT MEIN!", 118 if WIDE else 120, 950, 14)
            put(img, sp, x, 560 if WIDE else 1560, ramp(t, b, b + .12), pop(t, b, .35, .3) * min(1, 860 / sp.width))
            flash(img, t, b, .25, 100)
    else:
        put(img, rich_sprite("{y}NEW DELHI|SUMMIT", 104 if WIDE else 108, 950, 13), x, 350 if WIDE else 410, 1, pop(t, c))
        d = T(("delhi", 3))
        sp = rich_sprite("{o}2023", 170 if WIDE else 160, 950, 14)
        put(img, sp, x, 600 if WIDE else 1540, ramp(t, d - .1, d + .1), pop(t, d, .35, .3))
        pin(img, v, *DELHI, "New Delhi", RED, t, c, hd)


# 6 — flight New Delhi → Miami, then the real summit
def miami(img, t, k, a):
    p1 = T(("miami", 1)) - .15
    q = ease(ramp(t, a - .1, p1 - .25))
    lo, la, _ = gc_pt((78, 24), (-88, 24), q, 0)
    v = view(lo, la * .75, lerp(2.0, 1.35, ramp(q, .5, 1)) + .8 * math.sin(math.pi * q), 14, .6, t=(.5, .6))
    draw_globe(img, v, members(1, 1))
    arc(img, v, DELHI, MIAMI, 0, q, YELLOW, 8, .22)
    l0, b0, h0 = gc_pt(DELHI, MIAMI, max(0, q - .01), .22); l1, b1, h1 = gc_pt(DELHI, MIAMI, min(1, q + .01), .22)
    x0, y0, _ = gpos(v, l0, b0, h0); x1, y1, _ = gpos(v, l1, b1, h1)
    lp, bp, hp = gc_pt(DELHI, MIAMI, q, .22); x, y, ok = gpos(v, lp, bp, hp)
    if ok:
        plane(img, x, y, math.degrees(math.atan2(y1 - y0, x1 - x0)), 150 if WIDE else 170)
    cx = TW[0] if WIDE else W / 2
    put(img, rich_sprite("{y}DECEMBER 2026", 88 if WIDE else 92, 950, 12), cx, 330 if WIDE else 380, k, pop(t, a))


def miami_photos(img, t, k, a):
    LEAD_T = a + (1.75 if WIDE else 1.55)
    if t < LEAD_T:
        TABLE(img, t, k, a)
    else:
        LEAD_P(img, t, 1.0, LEAD_T)
    cx = W / 2
    put(img, rich_sprite("{y}MIAMI{/} · 21st SUMMIT", 92 if WIDE else 86, 950, 13), cx, 880 if WIDE else 330, k, pop(t, a))
    pill_xy(img, "14–15 December 2026", 42 if WIDE else 48, WHITE, cx, 982 if WIDE else 1600, ramp(t, a + .3, a + .5), pop(t, a + .3))


# 7–8 — one member was not invited
def southafrica(img, t, k, a):
    b = T(("sa", 1)) - .1; e = T("sa_still")
    v = cam_at([(a - .2, view(-40, 10, 2.9)), (a + 1.2, view(20, 6, 2.6)), (b + .1, view(24, -20, 1.35, 30, 1.0, w=(.66, .56), t=(.5, .58))),
                (b + 3, view(25, -24, 1.15, 34, 1.0, w=(.66, .56), t=(.5, .58)))], t)
    u = members(1, 1)
    q = ease(ramp(t, b, b + .5)); back = ease(ramp(t, e, e + .6)) if e is not None else 0
    flick = 1.0
    if t > a + .9 and t < b:                                   # suspense: which one?
        flick = .72 + .28 * math.sin(t * 22)
    lv = max(1 - q, back) * (flick if q == 0 else 1)
    col = tuple(int(lerp(GREY[j] * .5, GOLD[j], lv)) for j in range(3))
    u["South Africa"] = (HT * max(.02, lv), col, 1)
    draw_globe(img, v, u)
    x = TW[0] if WIDE else W / 2
    if t < b:
        put(img, rich_sprite("Par is baar…|{r}1 member{/} missing!", 70 if WIDE else 88, 950, 12), x, 350 if WIDE else 400, k, pop(t, a))
        if t > a + .9:
            put(img, rich_sprite("{y}?", 230 if WIDE else 200, 950, 14), x, 640 if WIDE else 1560, 1, 1 + .07 * math.sin(t * 9))
    else:
        put(img, rich_sprite("{y}SOUTH AFRICA", 92 if WIDE else 96, 950, 13), x, 330 if WIDE else 360, 1, pop(t, b))
        sx, sy, ok = gpos(v, 24, -30, HT)
        if ok:
            shockwave(img, sx, sy, t, b, RED if back == 0 else YELLOW, 420, .8)
        if back == 0 or e is None:
            sp = S.x_stamp("INVITE NAHI MILA"); y = 560 if WIDE else 500
            put(img, sp, x, y, ramp(t, b + .1, b + .2), lerp(1.8, 1, ease_out((t - b - .1) / .2)) * min(1, 840 / sp.width))
        else:
            flash(img, t, e, .25, 90)
            pill_xy(img, "Aaj bhi G20 MEMBER hai", 44, GREEN, x, 560, ramp(t, e + .1, e + .3), pop(t, e + .1))
            put(img, big_num(21, GREEN), x, 780, ramp(t, e + .6, e + .8), pop(t, e + .6))


# 9–10 — why it was formed
CRISIS = [("Mexico", "MEXICO", -102, 23.5), ("Thailand", "THAILAND", 101, 15), ("Indonesia", "INDONESIA", 114, -1),
          ("Republic of Korea", "SOUTH KOREA", 128, 36), ("Russia", "RUSSIA", 90, 60)]


def why(img, t, k, a):
    b, c = T(("why", 1)), T(("why", 2))
    v = cam_at([(a - .2, view(-20, 12, 3.0)), (c - .3, view(-92, 16, 2.6)), (T("ministers"), view(-255, 24, 2.7), 1)], t)
    u = {}
    for i, (n, lab, lo, la) in enumerate(CRISIS):
        r = c + (0 if i == 0 else .75 + .3 * i); q = (t - r) / .5
        if q > 0:
            u[n] = (.03 * spring(q), (235, 50, 46), min(1, q * 2) * (.8 + .2 * math.sin(t * 8)))
    draw_globe(img, v, u)
    for i, (n, lab, lo, la) in enumerate(CRISIS):
        r = c + (0 if i == 0 else .75 + .3 * i)
        x, y, ok = gpos(v, lo, la, .04)
        if ok and t > r:
            radar(img, x, y, t, RED, 1.0, 100); pill_xy(img, lab, 28, WHITE, x, y - 34, ramp(t, r, r + .15), pop(t, r))
    x = TW[0]
    put(img, rich_sprite("G20 {y}bana kyun?", 88, 950, 12), x, 250, k, pop(t, a))
    if t > b:
        put(img, rich_sprite("{o}1999", 230, 950, 16), x, 480, ramp(t, b, b + .12), pop(t, b, .35, .3))
    if t > c:
        pill_xy(img, "Economic crisis ke baad", 42, WHITE, x, 690, ramp(t, c, c + .2), pop(t, c))


def ministers(img, t, k, a):
    c = T(("ministers", 2)) or a + 2.9
    img.alpha_composite(S.blurred_bg("pib_table.jpg", .5)); dust(img, t)
    for i, (r, head, body, col) in enumerate(((a + .2, "PEHLE", "Sirf|Finance Ministers", YELLOW), (c, "BAAD MEIN", "Leaders ki|SUMMIT", ORANGE))):
        q = ramp(t, r, r + .25)
        if q <= 0:
            continue
        x = 520 + i * 880
        card = info_card(head, body, col)
        put(img, card, x, 560 + (1 - q) * 60, q, pop(t, r))
        if i == 1:
            stroke(img, [(912, 560), (1008, 560)], WHITE, 12, q, False); stroke(img, [(980, 528), (1010, 560), (980, 592)], WHITE, 12, q, False)


@lru_cache(16)
def info_card(head, body, col, w=700, h=420):
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    ImageDraw.Draw(s).rounded_rectangle((30, 42, 30 + w, 42 + h), 38, fill=(0, 0, 0, 180)); s = s.filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(s); d.rounded_rectangle((30, 30, 30 + w, 30 + h), 38, fill=(250, 251, 255, 250))
    d.rounded_rectangle((30, 30, 30 + w, 130), 38, fill=col); d.rectangle((30, 90, 30 + w, 130), fill=col)
    d.text((30 + w / 2, 80), head, font=mk.MONT(50, 900), anchor="mm", fill=NAVY)
    ls = body.split("|"); f = mk.MONT(68, 900)
    while max(f.getlength(l) for l in ls) > w - 70:
        f = mk.MONT(f.size - 2, 900)
    for i, l in enumerate(ls):
        d.text((30 + w / 2, 30 + (h + 100) / 2 + (i - (len(ls) - 1) / 2) * 92), l, font=f, anchor="mm", fill=NAVY)
    return s


# what it is — 85 % of the world's GDP: a ring fills around the globe
def economy(img, t, k, a):
    c = T(("what_s", 2)) + .15
    v = view(20 + 20 * (t - a), 18, 3.3, t=(.5, .54))
    draw_globe(img, v, members(1, 1))
    R = 1.25 * min(W, H) / math.sqrt(3.3 ** 2 - 1) + 52
    x, y = v["cx"] * W, v["cy"] * H; q = ease_out(ramp(t, c, c + 1.5)); f = .85 * q
    pts = lambda f0, f1: [(x + R * math.sin(2 * math.pi * lerp(f0, f1, i / 120)), y - R * math.cos(2 * math.pi * lerp(f0, f1, i / 120))) for i in range(121)]
    stroke(img, pts(0, 1), (70, 90, 140), 22, .55, False)
    if f > .01:
        stroke(img, pts(0, f), ORANGE, 24, 1)
    X = TW[0] if WIDE else W / 2
    put(img, rich_sprite("G20 = {y}BADI|{y}ECONOMIES{/} ka group", 74 if WIDE else 82, 950, 12), X, 270 if WIDE else 385, k, pop(t, a))
    if t > c:
        put(img, rich_sprite("{o}~%d%%" % round(85 * q), 220 if WIDE else 190, 950, 16), X, 560 if WIDE else 1590, 1, pop(t, c))
        put(img, rich_sprite("duniya ki GDP", 70, 900, 10), X, 740 if WIDE else 1715, ramp(t, c + .2, c + .5))


# 12 — no permanent secretariat: the "HQ?" pin keeps jumping
HOPS = [(77.2, 28.6), (2.35, 48.85), (-47.9, -15.8), (139.7, 35.7), (28.2, -25.7)]


def secretariat(img, t, k, a):
    c = T(("secretariat", 1)); n = (t - a) / .62; i = int(max(0, n)); q = ease(min(1, (n - i) * 1.6))
    p, r = HOPS[i % 5], HOPS[(i + 1) % 5]
    lo, la, h = gc_pt(p, r, q, .2)
    v = view(lerp(30, 95, ramp(t, a, a + 4)), 14, 2.9)
    draw_globe(img, v, members(1, 1))
    x, y, ok = gpos(v, lo, la, h)
    if ok:
        mk.put_pin(img, x, y, k, RED); pill_xy(img, "HQ?", 38, WHITE, x, y - 110, k)
    put(img, rich_sprite("{y}HQ kahan hai?", 96, 950, 13), TW[0], 330, k, pop(t, a))
    if t > c:
        sp = S.x_stamp("KOI PERMANENT SECRETARIAT NAHI")
        put(img, sp, TW[0], 560, ramp(t, c, c + .1), lerp(1.6, 1, ease_out((t - c) / .2)) * 840 / sp.width)


# 13 — troika: three hosts on one orbit
def troika(img, t, k, a):
    beats = [T(("troika", 2)), T(("troika", 3)) - .1, T(("troika", 3)) + .75]
    img.paste(Image.fromarray(space()), (0, 0))
    dust(img, t, 60)
    cx, cy, rx, ry = W / 2, 600, 560, 150
    full = [(cx + rx * math.cos(2 * math.pi * i / 120), cy + ry * math.sin(2 * math.pi * i / 120)) for i in range(121)]
    stroke(img, full, (90, 130, 220), 5, .8)
    d0 = T(("troika", 4)) or T(("end", "troika")); link = ramp(t, d0, d0 + .4)
    items = []
    for i, (lab, col) in enumerate((("PICHHLA HOST", CYAN), ("ABHI KA HOST", ORANGE), ("AGLA HOST", GREEN))):
        th = math.radians(180 - i * 90) + .10 * math.sin(t * 1.3 + i)
        x, y = cx + rx * math.cos(th), cy + ry * math.sin(th)
        items.append((y, x, lab, col, i))
    if link > 0:
        ps = [(x, y) for _, x, _, _, _ in items for y in ()]
        tri = [(items[j][1], items[j][0]) for j in (0, 1, 2, 0)]
        stroke(img, tri, YELLOW, 7, link)
    for y, x, lab, col, i in sorted(items):
        on = ramp(t, beats[i] - .05, beats[i] + .2)
        r = 104 if i == 1 else 84
        put(img, orb(col if on > .5 else (74, 88, 124), r), x, y, k, 1 + .12 * on * (pop(t, beats[i]) - .0))
        ImageDraw.Draw(img).text((x, y), str(i + 1), font=mk.MONT(92, 900), anchor="mm", fill=NAVY if on > .5 else (150, 162, 190))
        if on > 0:
            pill_xy(img, lab, 40, col, x, y + r + 62, on, pop(t, beats[i]))
    b = T(("troika", 1))
    if t > b:
        put(img, rich_sprite("{y}TROIKA", 150, 950, 15), cx, 210, ramp(t, b, b + .12), pop(t, b, .35, .25))
    else:
        put(img, rich_sprite("Kaam kaise chalta hai?", 90, 950, 12), cx, 210, k)
    if link > 0:
        put(img, rich_sprite("TEENO SAATH!", 74, 950, 12), cx, 960, link, pop(t, d0))


# 14 — Doral Declaration; Brazil did not back it
@lru_cache(1)
def doc_sprite():
    w, h = 560, 700
    s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((44, 56, 44 + w, 56 + h), 20, fill=(0, 0, 0, 190))
    s = s.filter(ImageFilter.GaussianBlur(16)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 20, fill=(252, 250, 244)); d.rectangle((40, 40, 40 + w, 62), fill=ORANGE)
    d.text((40 + w / 2, 150), "DORAL", font=mk.MONT(92, 900), anchor="mm", fill=NAVY)
    d.text((40 + w / 2, 236), "DECLARATION", font=mk.MONT(58, 900), anchor="mm", fill=NAVY)
    d.text((40 + w / 2, 300), "15 December 2026", font=mk.MONT(32, 750), anchor="mm", fill=(110, 118, 140))
    for i in range(9):
        d.rounded_rectangle((90, 360 + i * 38, 90 + (460 if i % 3 != 2 else 300), 372 + i * 38), 6, fill=(206, 210, 220))
    return s.rotate(4, expand=True, resample=Image.BICUBIC)


def doral(img, t, k, a):
    b = T(("doral", 1)) - .1
    if t < b:
        TABLE(img, t, k, a)
        q = ease_out(ramp(t, a + .7, a + 1.2))
        put(img, doc_sprite(), 1440, lerp(1300, 560, q), q)
        put(img, rich_sprite("{y}MIAMI{/} ka nateeja", 88, 950, 13), 520, 950, k, pop(t, a))
        return
    v = cam_at([(b, view(-35, 0, 2.7)), (b + 1.4, view(-52, -13, 1.5, 22, .9))], t)
    u = members(1, 1); q = ease(ramp(t, b + .3, b + .8))
    u["Brazil"] = (HT * (1 - .97 * q), tuple(int(lerp(GOLD[j], GREY[j] * .55, q)) for j in range(3)), 1)
    draw_globe(img, v, u); flash(img, t, b, .25, 120)
    put(img, rich_sprite("{y}BRAZIL", 120, 950, 14), TW[0], 340, 1, pop(t, b))
    sp = S.x_stamp("SUPPORT NAHI KIYA"); put(img, sp, TW[0], 560, ramp(t, b + .7, b + .8), lerp(1.7, 1, ease_out((t - b - .7) / .2)) * min(1, 840 / sp.width))


# 15–19 — India's three proposals
def props_intro(img, t, k, a):
    img.alpha_composite(S.blurred_bg("pib_table.jpg", .62)); dust(img, t)
    q = ease_out(ramp(t, a - .1, a + .45))
    put(img, S.photo_card("pib_pm.jpg", 860, 860, 1.0 + .03 * (t - a), .5, .4), lerp(2300, 1400, q), 540)
    sp = rich_sprite("REAL PHOTO · Miami, 14 Dec 2026 · Photo: PIB", 20, 750, 4); put(img, sp, 1400, 1002, .92 * q)
    put(img, rich_sprite("India ke|{y}3 PROPOSALS", 118, 950, 14), 480, 480, k, pop(t, a))


CAPS = [DELHI, (-47.9, -15.8), (2.35, 48.85), (139.7, 35.7), (28.2, -25.7), (106.8, -6.2), (46.7, 24.7)]


def deep(img, t, k, a):
    v = view(62 + 6 * (t - a), 16, 2.7)
    draw_globe(img, v, members(1, 1))
    g = T(("deep", 2))
    for i, c in enumerate(CAPS[1:]):
        q = ease(ramp(t, g + i * .12, g + .7 + i * .12))
        if q > 0:
            arc(img, v, DELHI, c, 0, q, CYAN, 5, .18, .9)
            if q >= 1:
                pulse(img, v, DELHI, c, t * .6 + i * .17, WHITE, 11, .18); pulse(img, v, c, DELHI, t * .6 + i * .31, YELLOW, 11, .18)
    prop_head(img, t, k, a, "1", "G20 DEEP", T(("deep", 1)), "Reforms ka experience|ek dusre se {y}SHARE", T(("deep", 3)) - 1.2)


def prop_head(img, t, k, a, n, name, tn, body, tb):
    put(img, orb(ORANGE, 62), 170, 300, k, pop(t, a)); ImageDraw.Draw(img).text((170, 300), n, font=mk.MONT(76, 900), anchor="mm", fill=NAVY)
    if t > tn - .1:
        sp = rich_sprite("{y}" + name, 112, 950, 14); put(img, sp, 270 + sp.width / 2 - 30, 300, ramp(t, tn - .1, tn + .05), pop(t, tn))
    if t > tb:
        sp = rich_sprite(body, 62, 900, 10); put(img, sp, TW[0], 520, ramp(t, tb, tb + .25), min(1, 860 / sp.width))


def fair(img, t, k, a):
    img.alpha_composite(S.blurred_bg("pib_pm.jpg", .62)); dust(img, t)
    c = T(("fair", 2)); r = T(("end", "fair")) - 1.5
    prop_head(img, t, k, a, "2", "G20 FAIR", T(("fair", 1)), "International|credit ratings", c)
    q = ease(ramp(t, r, r + .7)); x0, y0, w, h = 1120, 230, 660, 620
    d_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(d_)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 40, fill=(250, 251, 255, 250)); d.rounded_rectangle((x0, y0, x0 + w, y0 + 110), 40, fill=NAVY); d.rectangle((x0, y0 + 60, x0 + w, y0 + 110), fill=NAVY)
    d.text((x0 + w / 2, y0 + 56), "CREDIT RATING", font=mk.MONT(48, 900), anchor="mm", fill=YELLOW)
    d.text((x0 + w / 2, y0 + 170), "Kaise tay hui?", font=mk.MONT(42, 800), anchor="mm", fill=(90, 100, 130))
    for i, s in enumerate(("TRANSPARENT", "ACCOUNTABLE")):
        y = y0 + 310 + i * 160
        d.rounded_rectangle((x0 + 50, y - 60, x0 + w - 50, y + 60), 60, fill=(222, 248, 232), outline=(40, 190, 110), width=5)
        d.text((x0 + 170, y), s, font=mk.MONT(48, 900), anchor="lm", fill=NAVY)
        d.line([(x0 + 88, y), (x0 + 108, y + 22), (x0 + 142, y - 20)], fill=(40, 190, 110), width=12, joint="curve")
        cw = (w - 100) * (1 - ease(min(1, max(0, q * 1.5 - i * .5))))
        if cw > 60:
            d.rounded_rectangle((x0 + w - 50 - cw, y - 60, x0 + w - 50, y + 60), 60, fill=(26, 30, 44))
            if cw > w - 120:
                d.text((x0 + w / 2, y), "? ? ?", font=mk.MONT(54, 900), anchor="mm", fill=(120, 130, 160))
    if k < 1:
        d_.putalpha(d_.getchannel("A").point(lambda v_: int(v_ * k)))
    img.alpha_composite(d_)


def fast(img, t, k, a):
    v = view(48 + 5 * (t - a), 24, 2.6)
    draw_globe(img, v, members(1, 1)); g = T(("fast", 1))
    src = [(46.7, 24.7), (-0.1, 51.5), (139.7, 35.7), (28.2, -25.7), (106.8, -6.2)]
    for i, c in enumerate(src):
        q = ease(ramp(t, g + i * .08, g + .5 + i * .08))
        if q > 0:
            arc(img, v, c, DELHI, 0, q, GREEN, 5, .2, .9)
            for j in range(2):
                if q >= 1:
                    pulse(img, v, c, DELHI, t * .9 + i * .2 + j * .5, YELLOW, 20, .2, "₹" if False else "$")
    prop_head(img, t, k, a, "3", "G20 FAST", T(("fast", 0, .75)), "Videsh se paise bhejna", g)
    z = T(("fast", 2)) - 1.0
    for i, (s, col) in enumerate((("TEZ", YELLOW), ("SASTA", GREEN), ("SAFE", CYAN))):
        r = z + i * .75
        pill_xy(img, s, 54, col, 210 + i * 270, 690, ramp(t, r, r + .15), pop(t, r, .3, .3))


def only_props(img, t, k, a):
    img.alpha_composite(S.blurred_bg("pib_table.jpg", .5)); dust(img, t)
    for i, n in enumerate(("DEEP", "FAIR", "FAST")):
        pill_xy(img, "G20 " + n, 56, WHITE, 480 + i * 480, 330, ramp(t, a + i * .1, a + .2 + i * .1), pop(t, a + i * .1))
    b, c = T(("only", 1)), T(("only", 2)) - .1
    if t > b:
        put(img, stamp_sprite("SIRF PROPOSAL", YELLOW, 900, 210), W / 2, 580, ramp(t, b, b + .08), lerp(1.8, 1, ease_out((t - b) / .22)))
    if t > c:
        sp = S.x_stamp("ABHI LAAGU NAHI"); put(img, sp, W / 2, 830, ramp(t, c, c + .1), lerp(1.7, 1, ease_out((t - c) / .2)))


# 20 — India–US trade deal: not signed yet (seen from above the great circle, so both countries are in view)
TRADE_YAW = 36


def trade(img, t, k, a):
    b, c = T(("deal", 1)), T(("deal", 3)) - .1
    m = gc_pt(DELHI, (-98, 39), .5, 0)
    v = view(m[0], m[1], 3.3, w=(.70, .54), yaw=TRADE_YAW + 2.0 * (t - a))
    u = {"India": (HT * 1.4, SAFF, 1), "United States": (HT * 1.4, BLUE, 1)}
    draw_globe(img, v, u)
    q = ease(ramp(t, a + .2, a + 1.3)); arc(img, v, DELHI, (-98, 39), 0, q, YELLOW, 8, .3)
    if q >= 1:
        pulse(img, v, DELHI, (-98, 39), t * .5, WHITE, 14, .3); pulse(img, v, (-98, 39), DELHI, t * .5 + .4, WHITE, 14, .3)
    for lab, p, col in (("INDIA", DELHI, ORANGE), ("USA", (-98, 39), CYAN)):
        x, y, ok = gpos(v, *p, HT * 1.4)
        pill_xy(img, lab, 34, col, x, y + 64, ramp(t, a + .3, a + .5), pop(t, a + .3))
    put(img, rich_sprite("{o}INDIA{/} – {c}US|TRADE DEAL", 100, 950, 13), TW[0], 280, k, pop(t, a))
    if t > b:
        pill_xy(img, "Baatcheet: lagbhag poori", 42, GREEN, TW[0], 480, ramp(t, b, b + .2), pop(t, b))
    if t > c:
        q = ease_out(ramp(t, c, c + .35)); y = lerp(760, 720, q)
        d_ = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(d_)
        d.rounded_rectangle((110, y - 130, 830, y + 150), 34, fill=(252, 250, 244, int(250 * q)))
        d.text((150, y - 78), "SIGNATURE", font=mk.MONT(34, 850), anchor="lm", fill=(110, 118, 140, int(255 * q)))
        d.line((150, y + 60, 790, y + 60), fill=(60, 70, 100, int(255 * q)), width=5)
        img.alpha_composite(d_)
        put(img, stamp_sprite("PENDING", (225, 50, 50), 460, 130), 520, y + 26, ramp(t, c + .2, c + .3), lerp(1.7, 1, ease_out((t - c - .2) / .2)))


# 21 — next hosts
HOSTS = [("United Kingdom", "UK", "2027", (-1.5, 53)), ("Republic of Korea", "SOUTH KOREA", "2028", (128, 36)),
         ("Mexico", "MEXICO", "2029", (-102, 23.5)), ("Saudi Arabia", "SAUDI ARABIA", "2030", (45, 24))]


def hosts(img, t, k, a):
    ts = [T(("hosts", 1)), T(("hosts", 3)), T(("hosts", 4)), T(("hosts", 5))]
    keys = [(a - .2, view(-25, 30, 2.8, w=(.75, .53)))]
    for (n, lab, yr, (lo, la)), r in zip(HOSTS, ts):
        vw = view(lo, la * .7, 1.9 if n != "United Kingdom" else 1.7, 12, .5, w=(.75, .53))
        nx = next((x for x in ts if x > r), None)
        keys.append((r + .15, vw))
        if nx:
            keys.append((max(r + .16, nx - .5), dict(vw, lon=lo + 4)))
    v = cam_at(keys, t); u = members(1, 1, 1, HT * .5)
    for i, ((n, *_), r) in enumerate(zip(HOSTS, ts)):
        q = (t - r) / .5
        if q > 0:
            u[n] = (HT * (.5 + 1.3 * spring(q)), SAFF, 1)
    draw_globe(img, v, u)
    put(img, rich_sprite("{y}AGLE HOSTS", 100, 950, 13), TW[0], 200, k, pop(t, a))
    for i, ((n, lab, yr, (lo, la)), r) in enumerate(zip(HOSTS, ts)):
        q = ramp(t, r - .05, r + .15)
        if q <= 0:
            continue
        cur = i == 3 or t < ts[i + 1]
        put(img, host_row(yr, lab, cur), TW[0], 360 + i * 150, q, pop(t, r))
        x, y, ok = gpos(v, lo, la, HT * 1.8)
        if ok and cur:
            radar(img, x, y, t, YELLOW, 1.0, 100)


@lru_cache(16)
def host_row(yr, lab, cur):
    s = Image.new("RGBA", (760, 128), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, 759, 127), 34, fill=(255, 255, 255, 250) if cur else (18, 34, 78, 235), outline=ORANGE if cur else (90, 120, 190), width=5)
    d.rounded_rectangle((0, 0, 220, 127), 34, fill=ORANGE if cur else (50, 74, 140))
    d.text((110, 64), yr, font=mk.MONT(62, 900), anchor="mm", fill=NAVY if cur else WHITE)
    f = mk.MONT(56, 900)
    while f.getlength(lab) > 480:
        f = mk.MONT(f.size - 2, 900)
    d.text((255, 64), lab, font=f, anchor="lm", fill=NAVY if cur else WHITE)
    return s


# 22–25 — quiz
def quiz_bg(img, t, k, a):
    rv = T("answer")
    q0, q1 = view(15, 14, 3.0, w=(.29, .53), t=(.5, .5)), view(-77, 34, 1.3, 30, 1.0, w=(.33, .62), t=(.5, .5))
    if rv is None or t < rv:
        v = dict(q0); v["lon"] = 15 + 6 * (t - a)
        draw_globe(img, v, members(1, 1))
        return
    s = dict(q0); s["lon"] = 15 + 6 * (rv - a)
    v = cam_at([(rv, s), (rv + 1.0, q1)], t)
    draw_globe(img, v, members(1, 1))
    pin(img, v, -77.04, 38.9, "Washington DC", RED, t, rv + .8, HT)
    p = T(("answer", 1)) + 1.0
    if t > p:
        put(img, rich_sprite("{y}2008", 150, 950, 14), 620, 940, ramp(t, p, p + .12), pop(t, p))


# 26 — exam card (Harsh's table)
@lru_cache(8)
def exam_card(n, rows=tuple(EXAM_CARD), title="G20 EXAM CARD"):
    w, rh = (1400, 104) if WIDE else (960, 158); h = 130 + rh * len(rows) + 24
    s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200))
    s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE)
    d.text((80, 105), title, font=mk.MONT(58, 900), anchor="lm", fill=NAVY)
    d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (a, b) in enumerate(rows[:n]):
        y = 182 + i * rh
        if i % 2 == 0:
            d.rectangle((40, y, 40 + w, y + rh), fill=(238, 243, 252))
        if WIDE:
            d.text((84, y + rh / 2), a, font=mk.MONT(38, 700), anchor="lm", fill=(84, 96, 130))
            d.text((w, y + rh / 2), b, font=mk.MONT(44, 900), anchor="rm", fill=NAVY)
        else:
            d.text((84, y + 44), a, font=mk.MONT(36, 700), anchor="lm", fill=(84, 96, 130))
            d.text((84, y + 104), b, font=mk.MONT(54, 900), anchor="lm", fill=NAVY)
    return s


def exam(img, t, k, a):
    draw_globe(img, view(70 + 8 * (t - a), 16, 3.0, w=(.5, .53), t=(.5, .55)), members(1, 1))
    img.alpha_composite(Image.new("RGBA", (W, H), (6, 14, 40, 150)))
    y = 580 if WIDE else 990; sw = a + 6.4                 # YouTube: BASICS card first, then the exam card
    if WIDE and t < sw:
        card, b = exam_card(min(6, 1 + int(max(0, t - a - .1) / .13)), tuple(BASICS_CARD), "G20 BASICS"), a
    else:
        b = sw if WIDE else a
        card = exam_card(min(6, 1 + int(max(0, t - b - .1) / .13)))
    put(img, card, W / 2, y, k, .94 + .06 * ease_out((t - b) / .3))
    put(img, rich_sprite("Take a {y}SCREENSHOT{/} for exam pointers!" if WIDE else "Take a {y}SCREENSHOT|for exam pointers!", 58 if WIDE else 74, 950, 12), W / 2, 76 if WIDE else 322, k, 1 + .03 * math.sin(t * 7))
    flash(img, t, a + 1.0, .3, 170)
    if WIDE:
        pill_xy(img, "Card 1/2" if t < sw else "Card 2/2", 30, YELLOW, W - 130, 76, k); flash(img, t, sw, .25, 140)


# ════════════════════════════════════════════════════════════════════════
#  new in the rework (22 Dec 2026): what / why / what happens
# ════════════════════════════════════════════════════════════════════════
def photo_credit(img, k=1.0):
    sp = rich_sprite("REAL PHOTO · Miami, 14 Dec 2026 · Photo: PIB", 20, 750, 4); put(img, sp, W - sp.width / 2, H - 28, .92 * k)


def meaning(img, t, k, a):
    TABLE(img, t, k, a)
    b, c = T(("meaning", 1)), T(("meaning", 3))
    img.alpha_composite(shade_band(False, 520, 235), (0, H - 520)); photo_credit(img, k)
    put(img, rich_sprite("G20 = {y}GROUP OF TWENTY" if t > b else "G20 = {y}?", 118, 950, 14), W / 2, 800, k, pop(t, b if t > b else a))
    if t > c:
        put(img, rich_sprite("International Economic Cooperation ka {o}sabse bada manch", 58, 900, 10), W / 2, 930, ramp(t, c, c + .2), pop(t, c))


ASIA = [("Thailand", "THAILAND", 101, 15), ("Indonesia", "INDONESIA", 114, -1), ("Republic of Korea", "SOUTH KOREA", 128, 36)]


def why_short(img, t, k, a):
    b, c = a + .45, T(("why_s", 1)) - .1
    v = cam_at([(a - .2, view(60, 14, 2.9, t=(.5, .56))), (c, view(113, 15, 2.35, t=(.5, .585))), (c + 2.2, view(115, 15, 2.2, t=(.5, .585)))], t)
    u = {}
    for i, (n, *_) in enumerate(ASIA):
        q = (t - c - i * .22) / .5
        if q > 0:
            u[n] = (.045 * spring(q), (235, 50, 46), min(1, q * 2) * (.8 + .2 * math.sin(t * 9)))
    draw_globe(img, v, u)
    for i, (n, lab, lo, la) in enumerate(ASIA):
        r = c + i * .22; x, y, ok = gpos(v, lo, la, .045)
        if ok and t > r:
            radar(img, x, y, t, RED, 1.0, 130); pill_xy(img, lab, 34, WHITE, x, y - 44, ramp(t, r, r + .12), pop(t, r))
    put(img, rich_sprite("G20 {y}kyun bana?", 96, 950, 13), W / 2, 360, k, pop(t, a))
    put(img, rich_sprite("{o}1999", 200, 950, 16), W / 2, 540, ramp(t, b, b + .12), pop(t, b, .35, .3))
    if t > c:
        flash(img, t, c, .22, 100)
        put(img, rich_sprite("{r}ASIAN FINANCIAL|{r}CRISIS{/} ke baad", 84, 950, 13), W / 2, 1580, ramp(t, c, c + .12), pop(t, c))


@lru_cache(1)
def crash_pts():
    """market line: climbs, wobbles, then collapses (illustration, no scale)"""
    rng = np.random.default_rng(11); n = 220; x = np.linspace(0, 1, n)
    y = np.where(x < .52, .52 + .34 * (x / .52) ** 1.2, .86 - .78 * np.clip((x - .52) / .40, 0, 1) ** .8)
    y = y + np.convolve(rng.normal(0, .035, n + 6), np.ones(4) / 4, "same")[3:-3]
    return x, y


def crash(img, t, k, a, line):
    """2008 graph falls → leaders take over"""
    sw = T((line, 1 if line == "crisis_s" else 2)) - .1
    if t < sw:
        img.paste(Image.fromarray(space()), (0, 0))
        x0, x1, y0, y1 = (180, 1740, 330, 960) if WIDE else (70, 1010, 640, 1420)
        q = ramp(t, a + .1, sw - .35); x, y = crash_pts(); n = max(2, int(len(x) * q))
        shake = 10 * max(0, q - .55) * math.sin(t * 60)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i in range(6):
            yy = lerp(y0, y1, i / 5); d.line((x0, yy, x1, yy), fill=(90, 120, 190, 60), width=2)
        P = [(lerp(x0, x1, x[i]), lerp(y1, y0, y[i]) + shake) for i in range(n)]
        col = (60, 220, 130) if x[n - 1] < .54 else (255, 58, 52)
        d.polygon(P + [(P[-1][0], y1), (P[0][0], y1)], fill=col + (46,))
        img.alpha_composite(lay); stroke(img, P, col, 12)
        put(img, orb(col, 20), *P[-1])
        if q > .56:
            img.alpha_composite(Image.new("RGBA", (W, H), (190, 16, 16, int(46 + 26 * math.sin(t * 14)))))
        put(img, rich_sprite("{r}2008{/} KI MANDI", 130 if WIDE else 118, 950, 15), W / 2, 170 if WIDE else 420, k, pop(t, a))
        b = T((line, 1)) if line == "crisis" else None
        if b and t > b:
            put(img, S.x_stamp("BANK DOOBNE LAGE"), 1340, 420, ramp(t, b, b + .1), lerp(1.7, 1, ease_out((t - b) / .2)) * .9)
        return
    (LEAD_P if WIDE else TABLE)(img, t, 1.0, sw)
    if WIDE:
        img.alpha_composite(shade_band(False, 520, 235), (0, H - 520)); photo_credit(img)
        put(img, rich_sprite("Finance Ministers  >  {y}LEADERS", 104, 950, 13), W / 2, 830, 1, pop(t, sw)); put(img, rich_sprite("2008 se Leaders' Summit shuru", 56, 900, 10), W / 2, 950, ramp(t, sw + .4, sw + .6))
    else:
        put(img, rich_sprite("Ab {y}LEADERS|khud milne lage!", 100, 950, 14), W / 2, 335, 1, pop(t, sw))
        pill_xy(img, "Pehle: sirf Finance Ministers", 46, WHITE, W / 2, 1600, ramp(t, sw + .35, sw + .5), pop(t, sw + .35))


@lru_cache(8)
def topic_tile(kind, col):
    w, h, n = 420, 400, 2
    s = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0)); d = ImageDraw.Draw(s); L = lambda *p: [v * n for v in p]
    d.rounded_rectangle(L(0, 0, w - 1, h - 1), 44 * n, fill=(250, 251, 255, 252)); d.rounded_rectangle(L(0, 300, w - 1, h - 1), 44 * n, fill=col); d.rectangle(L(0, 300, w - 1, 350), fill=col)
    d.text((w * n / 2, 350 * n), kind, font=mk.MONT(58 * n, 900), anchor="mm", fill=NAVY); I = NAVY
    if kind == "TAX":
        d.ellipse(L(110, 50, 310, 250), fill=col, outline=I, width=9 * n); d.text((210 * n, 150 * n), "%", font=mk.MONT(130 * n, 900), anchor="mm", fill=I)
    elif kind == "TRADE":
        d.polygon(L(70, 185, 350, 185, 312, 250, 108, 250), fill=I)
        for i, c in enumerate((col, ORANGE, CYAN, YELLOW, col)):
            x, y = (112 + i * 66, 128) if i < 3 else (145 + (i - 3) * 66, 72); d.rectangle(L(x, y, x + 60, y + 50), fill=c, outline=I, width=5 * n)
        d.line(L(60, 270, 130, 262, 200, 272, 270, 262, 360, 270), fill=(70, 150, 240), width=9 * n, joint="curve")
    elif kind == "CLIMATE":
        d.ellipse(L(195, 45, 345, 195), fill=(255, 190, 40)); d.polygon(L(95, 250, 90, 160, 130, 95, 215, 70, 222, 150, 185, 220), fill=col, outline=I, width=7 * n); d.line(L(75, 272, 185, 118), fill=I, width=9 * n)
    else:
        d.polygon(L(235, 38, 120, 165, 200, 165, 172, 268, 300, 128, 218, 128), fill=(255, 196, 30), outline=I, width=9 * n)
    return s.resize((w, h), Image.LANCZOS)


def does(img, t, k, a):
    img.alpha_composite(S.blurred_bg("pib_table.jpg", .55)); dust(img, t)
    b, c, e = T(("does_s", 1)), T(("does_s", 2)), T(("does_s", 3)) - .1
    put(img, rich_sprite("Yahan {y}hota kya hai?" if t < e else "Desh milkar|{y}rasta nikaalte hain", 88 if t < e else 92, 950, 13), W / 2, 400, k, pop(t, a if t < e else e))
    for i, (kd, col, r) in enumerate((("TAX", YELLOW, a + .5), ("TRADE", CYAN, b), ("CLIMATE", GREEN, c + .05), ("ENERGY", ORANGE, c + .7))):
        q = ramp(t, r - .05, r + .15)
        if q > 0:
            x, y = W / 2 + (-225 if i % 2 == 0 else 225), 800 + (i // 2) * 440
            put(img, topic_tile(kd, col), x, y + 6 * math.sin(t * 2.6 + i), q, pop(t, r, .32, .3)); shockwave(img, x, y, t, r, col, 300, .45)
    if t > e:
        flash(img, t, e, .2, 80)


def count_short(img, t, k, a):
    """19 → EU → AU in one spoken line"""
    c1, c2 = T(("members_s", 1)), T(("members_s", 2))
    eu0, au0 = c1 + .85, c2 + .1; r = lambda i: lerp(a + .1, c1 + .45, i / 18)
    v = cam_at([(a - .2, view(10, 16, 2.95)), (eu0 - .1, view(48, 22, 2.8)), (eu0 + .55, view(15, 47, 1.55, 28, .9, t=(.5, .6))), (au0 - .05, view(16, 44, 1.5, 28, .9, t=(.5, .6))),
                (au0 + .55, view(20, 4, 2.0, 16, 1.0, t=(.5, .6)))], t)
    u, n, last = {}, 0, a
    for i, nm in enumerate(ORDER):
        q = (t - r(i)) / .45
        if q > 0:
            n += 1; last = r(i); u[nm] = (HT * spring(q), SAFF if nm == "India" else (GOLD if i % 2 else AMBER), min(1, q * 2))
    for names, t0, col, lag in ((EU27, eu0, BLUE, .012), (AFR, au0, AUG, .008)):
        for i, nm in enumerate(names):
            q = (t - t0 - i * lag) / .45
            if q > 0:
                hh, cc, m = u.get(nm, (0, col, 0)); w = min(1, q * 2)
                u[nm] = (max(hh, HT * spring(q)), cc if nm == "South Africa" else tuple(int(lerp(cc[j], col[j], w)) for j in range(3)), max(m, w))
    draw_globe(img, v, u)
    num, lab, col, t0 = (n, "{y}DESH", YELLOW, last) if t < eu0 else (20, "{c}EUROPEAN UNION", CYAN, eu0) if t < au0 else (21, "{g}AFRICAN UNION", GREEN, au0)
    put(img, rich_sprite(lab, 90, 950, 13), W / 2, 350, k, pop(t, a if t < eu0 else t0))
    if num:
        counter(img, num, t, t0, 510, col)
    if t > eu0:
        shockwave(img, v["cx"] * W, v["cy"] * H, t, t0, col, 760, .7)


def donut(img, x, y, r, f, col, big, small, t, t0):
    pts = lambda f1: [(x + r * math.sin(2 * math.pi * f1 * i / 120), y - r * math.cos(2 * math.pi * f1 * i / 120)) for i in range(121)]
    k = ramp(t, t0, t0 + .2)
    if k <= 0:
        return
    q = ease_out(ramp(t, t0, t0 + 1.2)); stroke(img, pts(1), (64, 84, 136), 46, .7 * k, False); stroke(img, pts(max(.01, f * q)), col, 50, k)
    put(img, rich_sprite(big, 120, 950, 14), x, y - 6, k, pop(t, t0)); put(img, rich_sprite(small, 62, 900, 10), x, y + r + 95, k)


def trade_pop(img, t, k, a):
    img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 60)
    e = T(("trade", 1))
    put(img, rich_sprite("G20 members ke paas", 84, 950, 12) if t < e else rich_sprite("Sirf {y}21 members!", 96, 950, 13), W / 2, 150, k, pop(t, a if t < e else e))
    donut(img, 560, 560, 230, .75, ORANGE, "75%+", "duniya ka {o}TRADE", t, a + .35); donut(img, 1360, 560, 230, .667, CYAN, "~2/3", "duniya ki {c}AABADI", t, a + 2.5)


# two tracks → summit → declaration (one diagram that keeps building over four lines)
def lane(y0):
    return [(lerp(330, 1400, i / 80), lerp(y0, 560, ease(max(0, (i / 80 - .74) / .26)))) for i in range(81)]


@lru_cache(4)
def decl_sprite():
    w, h = 300, 370; s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 16, fill=(252, 250, 244)); d.rectangle((20, 20, 20 + w, 40), fill=ORANGE)
    d.text((20 + w / 2, 90), "DECLARATION", font=mk.MONT(34, 900), anchor="mm", fill=NAVY)
    for i in range(8):
        d.rounded_rectangle((50, 134 + i * 28, 50 + (240 if i % 3 != 2 else 150), 144 + i * 28), 5, fill=(200, 205, 218))
    return s


def tracks(img, t, k, a):
    img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 60)
    b, f, s = T(("tracks", 2)), T(("tracks", 3)), T(("tracks", 4))
    fi, sh, yr = T("finance"), T("sherpa"), T("year"); su, de = T(("year", 1)) + .2, T(("year", 2))
    if t < b - .1:
        put(img, rich_sprite("Yahan {y}hota kya hai?", 150, 950, 16), W / 2, 540, k, pop(t, a))
        return
    head = "Kaam {y}2 TRACKS{/} mein" if t < yr else "Saal bhar {y}MEETINGS"
    put(img, rich_sprite(head, 92, 950, 13), W / 2, 130, 1, pop(t, b if t < yr else yr))
    for y0, t0, on0, on1, col, lab, sub in ((330, f, fi, sh, YELLOW, "FINANCE TRACK", ("Finance Ministers", "Central Bank Governors")),
                                            (790, s, sh, yr, CYAN, "SHERPA TRACK", ("Leaders ke khaas pratinidhi = SHERPA",))):
        q = ease(ramp(t, t0 - .1, t0 + .6))
        if q <= 0:
            continue
        p = lane(y0); hot = on0 <= t < on1 or t >= yr
        stroke(img, p[:max(2, int(81 * q))], col if hot or t < fi else (70, 90, 140), 18 if hot else 12, 1)
        pill_xy(img, lab, 46, col, 330 + 200, y0 - (74 if y0 < 500 else -74), ramp(t, t0, t0 + .15), pop(t, t0))
        x = 330
        for j, w in enumerate(sub):
            r = on0 + (.5 + j * 1.75)
            sp = pill_sprite(w, 33, WHITE, NAVY); x += sp.width / 2
            put(img, sp, x + 6, y0 + (74 if y0 < 500 else -74), ramp(t, r, r + .15), pop(t, r)); x += sp.width / 2 + 14
        if t >= yr:
            for j in range(4):
                z = ((t - yr) * .62 + j * .25) % 1.0; X, Y = p[int(80 * z)]; put(img, orb(WHITE, 13), X, Y)
    if t >= yr - .1:
        q = ramp(t, su, su + .15)
        put(img, orb(ORANGE if q > 0 else (74, 88, 124), 92), 1480, 560, 1, 1 + .12 * pop(t, su) * q); ImageDraw.Draw(img).text((1480, 560), "SUMMIT", font=mk.MONT(36, 900), anchor="mm", fill=NAVY if q else WHITE)
        if q:
            shockwave(img, 1480, 560, t, su, ORANGE, 360, .6)
        if t > de:
            put(img, decl_sprite(), 1735, 560, ramp(t, de, de + .15), pop(t, de))


def binding(img, t, k, a):
    img.alpha_composite(S.blurred_bg("pib_table.jpg", .5)); dust(img, t); b = T(("binding", 1)) + .4
    q = ease_out(ramp(t, a, a + .4)); sp = decl_sprite(); put(img, sp.resize((sp.width * 7 // 4, sp.height * 7 // 4), Image.LANCZOS), 1380, lerp(1300, 540, q), q)
    put(img, rich_sprite("{y}DHYAN RAHE!", 110, 950, 14), 560, 300, k, pop(t, a))
    if t > b:
        put(img, S.x_stamp("LEGALLY BINDING NAHI"), 600, 540, ramp(t, b, b + .1), lerp(1.7, 1, ease_out((t - b) / .2)) * .95)
        put(img, rich_sprite("Political commitment, kanoon nahi", 48, 850, 9), 600, 720, ramp(t, b + .5, b + .8))


def tax15(img, t, k, a):
    img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 50); b, c = T(("tax", 1)), T(("tax", 2))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)          # company towers growing
    for i, (x, w, h, col) in enumerate(((1040, 150, 420, (58, 92, 176)), (1210, 190, 640, (76, 118, 214)), (1420, 160, 520, (52, 84, 164)), (1600, 180, 720, (88, 132, 230)))):
        g = ease_out(ramp(t, b + i * .12, b + .7 + i * .12)); top = 960 - h * g
        if g <= 0:
            continue
        d.polygon([(x + w, top), (x + w + 34, top - 26), (x + w + 34, 934), (x + w, 960)], fill=tuple(int(v * .6) for v in col)); d.polygon([(x, top), (x + 34, top - 26), (x + w + 34, top - 26), (x + w, top)], fill=tuple(min(255, int(v * 1.25)) for v in col))
        d.rectangle((x, top, x + w, 960), fill=col)
        for yy in range(int(top) + 26, 940, 46):
            for xx in range(x + 18, x + w - 22, 40):
                d.rectangle((xx, yy, xx + 22, yy + 24), fill=(255, 224, 140) if (xx * 7 + yy * 3 + i) % 5 else (40, 60, 120))
        s = ease(ramp(t, c + .1, c + .7))                                          # 15 % slice of every tower
        if s > 0:
            d.rectangle((x, 960 - h * .15 * s, x + w, 960), fill=ORANGE)
    img.alpha_composite(lay)
    put(img, rich_sprite("Isse {y}mila kya?", 100, 950, 13), TW[0], 200, k, pop(t, a))
    if t > b:
        put(img, rich_sprite("{o}2021", 170, 950, 15), TW[0], 390, ramp(t, b, b + .12), pop(t, b)); pill_xy(img, "Badi multinational companies", 42, WHITE, TW[0], 540, ramp(t, b + 1.4, b + 1.6), pop(t, b + 1.4))
    if t > c:
        put(img, rich_sprite("Minimum {y}15% TAX", 92, 950, 13), TW[0], 680, ramp(t, c, c + .12), pop(t, c)); pill_xy(img, "G20 ne SUPPORT kiya", 42, GREEN, TW[0], 810, ramp(t, c + 1.5, c + 1.7), pop(t, c + 1.5))


def india23(img, t, k, a):
    v = cam_at([(a - .2, view(70, 18, 2.2, 10, .6)), (a + 1.6, view(79, 21, 1.15, 34, 1.0, w=(.68, .58))), (a + 6.2, view(83, 22, 1.0, 38, 1.0, w=(.68, .58)))], t)
    u = members(1, 1); u["India"] = (HT * 1.9, SAFF, 1); draw_globe(img, v, u); b, c = T(("india23", 1)), a + 3.6
    put(img, rich_sprite("{o}BHARAT 2023", 110, 950, 14), TW[0], 230, k, pop(t, a))
    if t > b:
        put(img, rich_sprite("{y}VASUDHAIVA|{y}KUTUMBAKAM", 92, 950, 13), TW[0], 440, ramp(t, b, b + .12), pop(t, b)); put(img, rich_sprite("One Earth · One Family · One Future", 40, 850, 8), TW[0], 590, ramp(t, b + .4, b + .6))
    if t > c:
        pill_xy(img, "Launch: GLOBAL BIOFUEL ALLIANCE", 42, GREEN, TW[0], 730, ramp(t, c, c + .15), pop(t, c, .35, .3))


def hold(fn, ref, until=None):
    """custom background drawn from the very start of the scene (no fade)"""
    def f(img, t, k, a):
        r = T(ref) if ref is not None else 0
        fn(img, t, min(1.0, ramp(t, r - .15, r + .05)) if r else 1.0, r)
    return custom(-0.0 if False else 0.0, f, until)


BG = ("color",)
MAP = "3D map illustration · Natural Earth (India's official view)"
MEA = "Source: MEA (G20 2026 brief)"
Q = ("G20 ki pehli Leaders'", "Summit kahan hui thi?", ("Berlin", "Washington DC", "London", "Pittsburgh"), 1)


def one(name, fn, src=""):
    return scene(N[name], BG, [hold(fn, name)], src)


SCENES = sorted([
    one("hook", hook if WIDE else hook_short, MAP if WIDE else ""),
    one("what_s", economy, MEA + " · " + MAP),
    one("why_s", why_short, MEA + " · " + MAP),
    one("crisis_s", lambda i, t, k, a: crash(i, t, k, a, "crisis_s")),
    one("does_s", does, MEA),
    one("members_s", count_short, MAP),
    one("meaning", meaning),
    one("count19", counting, MAP + " · Members: G20 / PMO"),
    one("delhi", delhi, MAP + " · PMO: 9–10 Sep 2023"),
    one("trade", trade_pop, MEA),
    one("why", why, MEA + " · " + MAP),
    one("ministers", ministers, MEA),
    one("crisis", lambda i, t, k, a: crash(i, t, k, a, "crisis")),
    one("tracks", tracks, MEA),
    one("binding", binding, "Source: BDI (G20 decisions not binding under international law)"),
    one("secretariat", secretariat, MEA + " · " + MAP),
    one("troika", troika, MEA),
    one("tax", tax15, MEA + " · Illustration"),
    one("india23", india23, MEA + " · " + MAP),
    scene(N["miami"], BG, [hold(miami, "miami"), custom((N["miami"], 1), miami_photos)]),
    one("sa", southafrica, MAP),
    one("doral", doral), one("props", props_intro),
    one("deep", deep, "Source: PIB, 15 Dec 2026 · " + MAP), one("fair", fair, "Source: PIB, 15 Dec 2026"), one("fast", fast, "Source: PIB, 15 Dec 2026 · " + MAP),
    one("only", only_props), one("deal", trade, MAP), one("hosts", hosts, "Source: Doral Declaration, Dec 2026 · " + MAP),
    scene(N["quiz"], BG, [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, 1, a)),
                          quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="WASHINGTON DC!"), quiz(N["quiz_s"], *Q)]),
    one("card", exam),
], key=lambda s: s["line"])
