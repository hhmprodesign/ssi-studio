"""Major Rivers of India — Part 1: Himalayan rivers (REMAKE v2, 25 Nov 2026). Parvati voice.
Harsh's v1 feedback: map must be clearly visible; camera must not move while a river draws (looked shaky).
So: a clear map most of the time (India highlighted, official boundary, labels), camera HOLDS still while each
river route draws itself, and at three moments the map zooms + tilts into real 3D terrain (terrain3d.py, NOAA
ETOPO1 + NASA Blue Marble): Mansarovar + Mt Kailash, Gaumukh (Gangotri glacier), the Ganga–Brahmaputra delta.
Quiz answer B Devprayag — never shown or said. Facts: NCERT. Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..")); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
import vfx3d as vx
import terrain3d as T3
from mapkit import W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, CYAN, GREEN, VIOLET, ORANGE, YELLOW, WHITE, NAVY

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
TM = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: TM[i][0] for i in TM}
DUR = round(TM[9][1] + 1.6, 2)

# ── rivers (Natural Earth centre-lines, extended by hand to their Tibetan sources) ──
SRC = {"indus": (81.67, 31.25), "satluj": (81.25, 30.72), "brahma": (82.05, 30.33), "ganga": (79.08, 30.93)}
SEA_E = [(90.55, 22.75), (90.75, 22.2)]
COURSE = {
    "indus": mk.river_course({"Indus"}, SRC["indus"], extra_start=[SRC["indus"], (81.35, 31.45), (80.95, 31.75), (80.55, 32.05), (80.15, 32.45), (79.95, 32.5)]),
    "satluj": mk.river_course({"Sutlej"}, SRC["satluj"]),
    "brahma": mk.river_course({"Yarlung", "Dihang", "Brahmaputra"}, SRC["brahma"],
                              extra_start=[SRC["brahma"], (83.0, 29.9), (84.2, 29.5), (85.5, 29.3), (86.8, 29.25)], extra_end=SEA_E),
}
_g = mk.river_course({"Ganges"}, (79.84, 30.89), extra_end=SEA_E)
_dev = (78.6, 30.15)
_i = min(range(len(_g)), key=lambda i: math.hypot(_g[i][0] - _dev[0], _g[i][1] - _dev[1]))
COURSE["ganga"] = [SRC["ganga"], (78.94, 30.99), (78.75, 30.85), (78.44, 30.73), (78.48, 30.38), _dev] + _g[_i + 1:]
COL = {"indus": CYAN, "satluj": GREEN, "brahma": VIOLET, "ganga": ORANGE}

W3 = None


def setup():
    global W3
    if W3 is None:
        W3 = T3.World(OUT + "cache")
        for k, pts in COURSE.items():
            W3.add_river(k, pts, COL[k])
    return W3


def frac_near(key, lon, lat):
    pts = COURSE[key]
    i = min(range(len(pts)), key=lambda j: math.hypot(pts[j][0] - lon, pts[j][1] - lat))
    seg = [0] + [math.hypot(b[0] - a[0], (b[1] - a[1])) for a, b in zip(pts, pts[1:])]
    cum = np.cumsum(seg); return cum[i] / cum[-1]


F_SIANG = frac_near("brahma", 95.2, 29.0)       # Tsangpo turns south into Arunachal
F_ASSAM = frac_near("brahma", 95.3, 27.85)      # Siang reaches the Assam plain
F_GANGA_PLAINS = frac_near("ganga", 80.5, 27.0)

# voice landmarks (seconds into each clip, from the clip's pauses)
SINDHU_W, INDUS_W, INDIA_W, TIBET_W, MANS_W = S[2] + 0.3, S[2] + 1.0, S[2] + 2.35, S[2] + 3.2, S[2] + 4.8
SAT_W, SHIPKI_W, BRAH_W = S[4] + 3.2, S[4] + 4.3, S[4] + 6.2
NADI_W, TSANG_W, SIANG_W, ASSAM_W = S[5] + 0.3, S[5] + 1.95, S[5] + 3.25, S[5] + 4.6
GANGA_W, GAUMUKH_W, KM_W = S[6] + 0.25, S[6] + 1.9, S[6] + 4.1
DELTA_W = S[7] + 2.15


def keyed(keys, t):
    """piecewise eased value from [(t, v), …]"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return lerp(a, b, ease((t - t0) / max(t1 - t0, 1e-6)))
    return keys[-1][1]


def lin(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return lerp(a, b, (t - t0) / max(t1 - t0, 1e-6))
    return keys[-1][1]


# ── timeline: map most of the time; zoom + tilt into real 3D at three moments ──
M3D_A = (TIBET_W + 0.75, S[3] - 0.1)            # Mansarovar + Kailash
M3D_B = (GAUMUKH_W - 0.45, GAUMUKH_W + 1.75)    # Gaumukh, Gangotri glacier
M3D_C = (S[7] + 1.55, 99.0)                     # Ganga–Brahmaputra delta (stays 3D under the quiz)
XF = 0.45                                       # crossfade map ↔ 3D

MAPCAM = [  # (t, lon, lat, dist km, pitch)  — camera HOLDS while a river draws itself
    (0.0, 80.4, 24.6, 2500, 90), (S[2] - 0.3, 80.9, 27.2, 2050, 90), (TIBET_W, 81.25, 29.7, 1500, 90),
    (M3D_A[0] + XF, 81.42, 30.74, 430, 52),
    (M3D_A[1] - XF, 81.42, 30.74, 430, 52), (S[3] + 0.9, 74.6, 29.6, 1500, 90), (S[4] - 0.2, 74.6, 29.6, 1440, 90),
    (S[4] + 1.2, 80.4, 30.7, 1000, 90), (BRAH_W - 0.5, 80.4, 30.7, 960, 90), (BRAH_W + 1.0, 88.6, 28.6, 1460, 90),
    (S[6] - 0.1, 88.6, 28.6, 1400, 90), (M3D_B[0] + XF, 79.08, 30.92, 380, 52),
    (M3D_B[1] - XF, 79.08, 30.92, 380, 52), (M3D_B[1] + 0.9, 84.6, 26.4, 1850, 90), (S[7] + 0.2, 84.6, 26.4, 1800, 90),
    (M3D_C[0] + XF, 89.45, 23.4, 520, 52),
]


def mapcam(t):
    ks = MAPCAM
    if t <= ks[0][0]:
        v = ks[0][1:]
    else:
        v = ks[-1][1:]
        for (t0, *a), (t1, *b) in zip(ks, ks[1:]):
            if t <= t1:
                k = ease((t - t0) / max(t1 - t0, 1e-6))
                v = (lerp(a[0], b[0], k), lerp(a[1], b[1], k), math.exp(lerp(math.log(a[2]), math.log(b[2]), k)), lerp(a[3], b[3], k))
                break
    return T3.PCam(v[0], v[1], 0.0, v[2], v[3])


def cam3d(t):
    if t < M3D_B[0] - 1:
        k = ramp(t, *M3D_A)
        return look(81.42, lerp(30.70, 30.76, k), lerp(4, 16, k), lerp(300, 235, k), lerp(32, 30, k), yoff=3.0)
    if t < M3D_C[0] - 1:
        k = ramp(t, *M3D_B)
        return look(79.07, 30.93, lerp(338, 350, k), lerp(210, 170, k), lerp(30, 28, k), yoff=3.0)
    k = ramp(t, M3D_C[0], DUR)
    return look(lerp(89.45, 89.35, k), lerp(23.5, 23.3, k), lerp(0, 8, k), lerp(760, 640, k), lerp(36, 33, k), yoff=3.0)


def w3d(t):
    w = 0.0
    for a, b in (M3D_A, M3D_B, M3D_C):
        w = max(w, ramp(t, a, a + XF) * (1 - ramp(t, b - XF, b)))
    return w


def progress(t):
    return {
        "indus": keyed([(S[3] + 1.0, 0), (S[3] + 5.2, 1)], t),
        "satluj": keyed([(SAT_W - 0.1, 0), (SHIPKI_W + 1.6, 1)], t),
        "brahma": lin([(BRAH_W + 0.6, 0), (TSANG_W + 0.4, F_SIANG * 0.85), (SIANG_W + 0.3, F_SIANG + 0.02),
                       (ASSAM_W + 0.3, F_ASSAM + 0.04), (S[6] - 0.1, 0.80), (S[7] + 0.9, 1.0)], t),
        "ganga": keyed([(M3D_B[1] + 0.6, 0), (S[7] + 1.0, 1.0)], t),
    }


def look(tlon, tlat, heading, dist, pitch, yoff=0.0):
    hz = float(W3.height_at(tlon, tlat))
    hd, p = math.radians(heading), math.radians(pitch)
    back = dist * math.cos(p)
    lat = tlat - back * math.cos(hd) / 110.57
    lon = tlon - back * math.sin(hd) / (111.32 * math.cos(math.radians(tlat)))
    return T3.Cam(lon, lat, hz + dist * math.sin(p), heading, pitch - yoff)


class View:
    """one projection for overlays: the 3D terrain camera or the map camera, whichever dominates"""
    def __init__(self, t):
        self.w = w3d(t)
        self.is3d = self.w >= 0.5
        self.c3 = cam3d(t) if self.w > 0 else None
        self.cm = mapcam(t) if self.w < 1 else None

    def pt(self, lon, lat, lift=0.0):
        if self.is3d:
            e = float(W3.height_at(lon, lat)) + lift
            p = T3.project(W3, self.c3, lon, lat, e)
            return p[:2] if p else None
        return self.cm.project(lon, lat)


def label(img, v, txt, lon, lat, a, size=36, col="{w}", lift=6.0, weight=880, stem=True):
    if a <= 0:
        return
    p = v.pt(lon, lat)
    if not p or not (-200 < p[0] < W + 200 and 150 < p[1] < H + 100):
        return
    sp = rich_sprite(col + txt, size, weight, 6, True, 2)
    if v.is3d and stem:
        q = v.pt(lon, lat, lift)
        if q:
            ImageDraw.Draw(img).line([p, (q[0], q[1] - 18)], fill=(255, 255, 255, int(200 * a)), width=3)
            put(img, mk.radial((255, 255, 255), 14, 1.3), p[0], p[1], a)
            put(img, sp, q[0], q[1] - 18 - sp.height / 2 + 30, a, mk.fit(sp, 760))
            return
    put(img, sp, p[0], p[1], a, mk.fit(sp, 760))


def pin(img, v, lon, lat, a, color, t, t0):
    p = v.pt(lon, lat)
    if p and a > 0:
        mk.put_pin(img, p[0], p[1], a, color, t, t0)
    return p


@lru_cache(1)
def india_outline():
    g = mk.BYNAME["India"].simplify(0.03)
    return [np.array(p.exterior.coords) for p in mk.polys(g) if p.area > 0.3]


def map_lines(img, v, t, prog, a_all):
    """vector rivers + India's official boundary on the map (crisp at any zoom)"""
    if v.cm is None:
        return
    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for ring in india_outline():
        x, y, ok = v.cm.project_many(ring[:, 0], ring[:, 1])
        pts = [(xx * ss, yy * ss) for xx, yy, o in zip(x, y, ok) if o]
        if len(pts) > 2:
            d.line(pts + pts[:1], fill=(255, 214, 120, int(110 * a_all)), width=9 * ss // 2, joint="curve")
            d.line(pts + pts[:1], fill=(255, 236, 190, int(235 * a_all)), width=3 * ss // 2, joint="curve")
    heads = []
    for key in ("indus", "satluj", "brahma", "ganga"):
        pr = prog[key]
        if pr <= 0:
            continue
        rv = W3.rivers[key]
        n = int(np.searchsorted(rv["cum"], pr))
        lons = list(rv["lon"][:n]); lats = list(rv["lat"][:n])
        hl = W3.river_point(key, pr); lons.append(hl[0]); lats.append(hl[1])
        x, y, ok = v.cm.project_many(np.array(lons), np.array(lats))
        pts = [(xx * ss, yy * ss) for xx, yy, o in zip(x, y, ok) if o]
        width = 7.0 if v.cm.dist > 700 else 10.0
        mk.glow_line(d, pts, COL[key], width, a_all * RIV_A(key, t), ss)
        if pr < 0.998 and pts:
            heads.append((pts[-1][0] / ss, pts[-1][1] / ss, COL[key]))
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    for x, y, c in heads:
        put(img, mk.radial(c, 60, 1.8), x, y, 0.9 * a_all)
        put(img, mk.radial((255, 255, 255), 14, 1.2), x, y, a_all)


def RIV_A(key, t):
    if key == "ganga":
        return 1.0
    a = 1 - 0.6 * vis(t, S[6] - 0.3, S[7] + 0.3, 0.5, 0.6)
    if key in ("indus", "satluj"):
        a *= 1 - 0.75 * ramp(t, S[7] - 0.2, S[7] + 0.6)
    return a


# ── text ────────────────────────────────────────────────────────────────
def word_pill(txt, col):
    return pill_sprite(txt, 58, col, NAVY)


def name_chain(img, t):
    a = vis(t, SINDHU_W - 0.05, TIBET_W - 0.1, 0.2, 0.25)
    if a <= 0:
        return
    items = [("SINDHU", CYAN, SINDHU_W), ("INDUS", WHITE, INDUS_W), ("INDIA", YELLOW, INDIA_W)]
    xs = [W / 2 - 300, W / 2, W / 2 + 300]
    for (txt, col, t0), x in zip(items, xs):
        k = ramp(t, t0, t0 + 0.25)
        put(img, word_pill(txt, col), x, 400 + (1 - ease_out(k)) * 40, a * k, pop(t, t0, 0.3, 0.25) * 0.9)
    for i, t0 in enumerate((INDUS_W - 0.1, INDIA_W - 0.1)):
        k = ramp(t, t0, t0 + 0.25)
        put(img, rich_sprite("{y}›", 70, 900, 6), (xs[i] + xs[i + 1]) / 2, 396, a * k)


def counter(img, t, t0, total, y=530, t1=None):
    a = vis(t, t0, t1 or t0 + 4.8, 0.25, 0.2)
    if a > 0:
        v = int(total * ease_out(ramp(t, t0, t0 + 1.6)))
        put(img, pill_sprite(f"{v:,} km", 54), W / 2, y, a, pop(t, t0, 0.3, 0.15))


def captions(img, t):
    k = vis(t, 0.05, S[2] - 0.1, 0.15, 0.2)
    if k > 0:
        sp = rich_sprite("{w}India{/} ka naam jis|{c}nadi{/} se pada...", 64)
        put(img, sp, W / 2, 330, k, pop(t, 0.05, 0.3) * mk.fit(sp))
        sp = rich_sprite("wo India mein", 60)
        put(img, sp, W / 2, 485, k * ramp(t, 2.3, 2.5), pop(t, 2.3, 0.3))
        sp = rich_sprite("{y}SHURU HI NAHI HOTI!", 88, 900, 10)
        put(img, sp, W / 2, 575, k * ramp(t, 3.0, 3.2), pop(t, 3.0, 0.35, 0.3) * mk.fit(sp))
    name_chain(img, t)
    mk.caption(img, t, "{c}Mansarovar{/} ke paas · Tibet", TIBET_W - 0.1, S[3] - 0.05, 62, 400)
    mk.caption(img, t, "{c}SINDHU{/} · Ladakh se|{c}Arabian Sea{/} tak", S[3], S[4] - 0.05, 60, 380)
    counter(img, t, S[3] + 1.2, 2880, t1=S[4] - 0.05)
    mk.caption(img, t, "Isi ilaake se {y}2 aur!", S[4], SAT_W - 0.1, 66, 380)
    mk.caption(img, t, "{g}SATLUJ{/} · Shipki La se India", SAT_W - 0.1, BRAH_W - 0.1, 62, 380)
    mk.caption(img, t, "aur {v}BRAHMAPUTRA", BRAH_W - 0.1, S[5] - 0.05, 66, 380)
    mk.caption(img, t, "1 nadi, {y}3 naam!", S[5], S[6] - 0.05, 72, 370)
    a3 = vis(t, TSANG_W - 0.1, S[6] - 0.05, 0.2, 0.2)
    for i, (txt, t0) in enumerate((("Tsangpo · Tibet", TSANG_W), ("Siang · Arunachal", SIANG_W), ("Brahmaputra · Assam", ASSAM_W))):
        kk = ramp(t, t0 - 0.05, t0 + 0.2)
        put(img, pill_sprite(txt, 40, WHITE if i < 2 else VIOLET, NAVY), W / 2, 480 + i * 80, a3 * kk, pop(t, t0, 0.3, 0.2))
    mk.caption(img, t, "Aur {o}GANGA?", S[6], GAUMUKH_W - 0.15, 76, 380)
    mk.caption(img, t, "{o}GANGA{/} · Gaumukh (Gangotri)|{g}India mein hi shuru", GAUMUKH_W - 0.15, S[7] - 0.05, 58, 400)
    counter(img, t, KM_W, 2525, 590, t1=S[7] - 0.05)
    mk.caption(img, t, "{o}Ganga{/} + {v}Brahmaputra{/} =", S[7], DELTA_W - 0.1, 62, 370)
    mk.caption(img, t, "Duniya ka {g}SABSE BADA|{w}DELTA!", DELTA_W - 0.1, S[8] - 0.05, 72, 400)
    src = vis(t, S[3] + 0.3, S[8] - 0.05, 0.3, 0.2)
    put(img, rich_sprite("Source: NCERT", 26, 600, 4), W / 2, 1830, src * 0.8)


def overlays(img, v, t, prog):
    # Indus source: outside India's border (the hook)
    a_src = vis(t, 1.9, S[3] + 1.0, 0.3, 0.4)
    p = v.pt(*SRC["indus"], 0.5)
    if p and a_src > 0:
        pulse = 1 + 0.18 * math.sin(t * 6)
        put(img, mk.radial(CYAN, 90, 1.6), p[0], p[1], a_src, pulse * lerp(1.8, 1.0, ramp(t, 1.9, 2.9)))
        put(img, mk.radial((255, 255, 255), 16, 1.0), p[0], p[1], a_src)
    # countries (map)
    label(img, v, "INDIA", 79.0, 22.0, vis(t, 0.3, TIBET_W, 0.3, 0.4), 64, "{y}", stem=False)
    label(img, v, "TIBET (China)", 85.5, 32.4, vis(t, 1.2, S[3], 0.3, 0.3) * 0.9, 38, stem=False)
    label(img, v, "NEPAL", 84.0, 28.2, vis(t, 1.2, TIBET_W) * 0.8, 28, stem=False)
    label(img, v, "PAKISTAN", 69.8, 29.0, (vis(t, 1.2, TIBET_W) + vis(t, S[3] + 2.6, S[4])) * 0.85, 30, stem=False)
    # Mansarovar + Kailash
    a_m = vis(t, MANS_W - 0.6, S[3] + 0.4, 0.3, 0.3)
    p = pin(img, v, 81.47, 30.67, a_m, mk.RED, t, MANS_W - 0.6)
    if p and a_m > 0:
        put(img, rich_sprite("{c}Mansarovar", 42, 880, 6), p[0], p[1] + 50, a_m)
    label(img, v, "Mt Kailash", 81.31, 31.07, a_m * ramp(t, MANS_W, MANS_W + 0.3), 34, lift=14)
    # Indus
    label(img, v, "Ladakh", 77.4, 34.4, vis(t, S[3] + 2.0, S[4]) * 0.95, 34, stem=False)
    label(img, v, "Arabian Sea", 65.6, 21.8, vis(t, S[3] + 4.0, S[4] + 0.3), 38, "{c}", stem=False)
    # Satluj
    label(img, v, "Rakshastal", 81.0, 30.25, vis(t, SAT_W - 0.4, SHIPKI_W + 1.0) * 0.9, 30, stem=False)
    a_sk = vis(t, SHIPKI_W - 0.1, BRAH_W + 0.3, 0.3, 0.3)
    p = pin(img, v, 78.75, 31.82, a_sk, ORANGE, t, SHIPKI_W - 0.1)
    if p and a_sk > 0:
        put(img, pill_sprite("Shipki La", 36, WHITE, NAVY), p[0], p[1] + 54, a_sk, pop(t, SHIPKI_W, 0.3))
    label(img, v, "Punjab", 75.4, 30.6, vis(t, SHIPKI_W + 0.6, BRAH_W) * 0.8, 30, stem=False)
    # Brahmaputra
    label(img, v, "TIBET", 86.5, 31.4, vis(t, BRAH_W + 0.6, S[6]) * 0.85, 38, stem=False)
    label(img, v, "Tsangpo", 87.8, 30.0, vis(t, TSANG_W - 0.1, S[6]), 40, "{v}", stem=False)
    label(img, v, "Siang", 96.4, 28.5, vis(t, SIANG_W - 0.1, S[6]), 40, "{v}", stem=False)
    label(img, v, "Brahmaputra", 92.3, 25.9, vis(t, ASSAM_W - 0.1, S[6] + 0.3), 40, "{v}", stem=False)
    label(img, v, "Arunachal", 93.9, 28.0, vis(t, SIANG_W, S[6]) * 0.85, 28, stem=False)
    label(img, v, "Assam", 92.6, 26.95, vis(t, ASSAM_W, S[6]) * 0.85, 28, stem=False)
    # Ganga
    a_g = vis(t, GAUMUKH_W - 0.2, M3D_B[1] + 0.8, 0.3, 0.3)
    p = pin(img, v, *SRC["ganga"], a_g, ORANGE, t, GAUMUKH_W - 0.2)
    if p and a_g > 0:
        put(img, pill_sprite("Gaumukh · Gangotri glacier", 34, WHITE, NAVY), p[0], p[1] + 52, a_g * ramp(t, GAUMUKH_W, GAUMUKH_W + 0.3))
    label(img, v, "GANGA", 82.2, 25.4, vis(t, M3D_B[1] + 2.0, S[7] + 1.4), 44, "{o}", stem=False)
    label(img, v, "Bay of Bengal", 88.6, 19.6, vis(t, S[7] - 0.2, S[8]) * 0.9, 34, "{c}", stem=False)
    label(img, v, "BANGLADESH", 90.3, 24.3, vis(t, S[7] + 0.4, S[8]) * 0.8, 30, stem=False)
    # delta
    a_d = vis(t, DELTA_W - 0.2, S[8] + 0.2, 0.4, 0.3)
    p = v.pt(89.2, 22.0, 0.2)
    if p and a_d > 0:
        put(img, mk.radial((60, 255, 140), 260, 1.4), p[0], p[1], a_d * (0.7 + 0.3 * math.sin(t * 5)))
    label(img, v, "Sundarbans", 89.2, 21.9, a_d, 40, "{g}", lift=10)


def frame(t):
    setup()
    v = View(t)
    prog = progress(t)
    dim = 1 - 0.55 * ramp(t, S[8] - 0.2, S[8] + 0.4)
    img = None
    if v.w < 1:
        img = T3.to_full(T3.render_plane(W3, v.cm)).convert("RGBA")
        map_lines(img, v if not v.is3d else type("M", (), {"cm": v.cm})(), t, prog, (1 - v.w) * dim)
    if v.w > 0:
        ra = {k: dim * RIV_A(k, t) for k in COL}
        im3 = T3.to_full(T3.render(W3, v.c3, t, prog, ra)).convert("RGBA")
        img = im3 if img is None else Image.blend(img, im3, ease(v.w))
    overlays(img, v, t, prog)
    img.alpha_composite(mk.vertical_shade())
    captions(img, t)
    mk.quiz_overlay(img, t, S[8], S[9], "Bhagirathi + Alaknanda kahan", "milkar Ganga banti hain?",
                    ("Rudraprayag", "Devprayag", "Karnaprayag", "Vishnuprayag"))
    ke = ramp(t, S[9] - 0.2, S[9] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Elevation: NOAA ETOPO1 · Imagery: NASA Blue Marble · Map: Natural Earth (official Indian boundary) · Facts: NCERT"),
            W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "himalayan_rivers_3d.mp4")
