"""The world's strangest border — Dahala Khagrabari (India–Bangladesh enclaves). Voice parvati_excited. 25 Dec 2026.
3D: studio/fields3d.py — realistic farmland cut into nested slabs (illustration, not to scale). Maps: official Indian boundary.
Dots on the maps are illustrative positions (111 + 51), said so on screen. The amendment number is never shown before the answer."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Point
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk
import fields3d as F
from script import EXAM_CARD, N

HIGHLIGHT, BORDERS = {"Bangladesh": (70, 200, 120)}, ["Bangladesh"]
ZOOMS = [(48.0, 116.0, -20.0, 54.0), (83.5, 94.0, 22.0, 29.5), (87.2, 91.0, 25.0, 27.4)]
END_CREDIT = "MEA (Land Boundary Agreement) · 3D: illustration, not to scale · Map: Natural Earth (India's official view)"
IND, BAN = (255, 132, 30), (40, 205, 110)
RO, RG = (1.0, .40, .05), (.05, .80, .36)               # border glow: India / Bangladesh
ILL = "3D illustration, not to scale"
MEA = "Source: MEA, Land Boundary Agreement"
MAPSRC = "Map: Natural Earth (India's official view)"
DOTS = "Dots: illustrative positions"
LOC, DAHA = (88.762, 26.150), (88.95, 26.305)
CX = W / 2


def T(ref):
    if isinstance(ref, str):
        ref = N[ref]
    elif isinstance(ref, tuple):
        ref = ("end", N[ref[1]]) if ref[0] == "end" else (N[ref[0]],) + tuple(ref[1:])
    return S.CUT.T(ref)


def beat(name, i, frac):
    """start of the i-th spoken group; if the pause was too short to detect: a fraction of the line"""
    a, b = T(name), T(("end", name)); bs = S.CUT.beats[N[name]]
    return bs[i] if len(bs) > i and abs((bs[i] - a) / (b - a) - frac) < .16 else min(bs[1:] + [lerp(a, b, frac)], key=lambda v: abs(v - lerp(a, b, frac))) \
        if any(abs((v - a) / (b - a) - frac) < .12 for v in bs[1:]) else lerp(a, b, frac)


def spring(q):
    return 0.0 if q <= 0 else 1.0 if q >= 1 else 1 - math.exp(-6 * q) * math.cos(8 * q)


# ── 3D worlds ───────────────────────────────────────────────────────────
Z1, Z2 = F.blob(300, 11, .13), F.blob(178, 5, .15)
Z3 = np.array([[-70, -52], [2, -62], [74, -48], [78, 8], [70, 58], [4, 64], [-66, 56], [-76, 4]], float)
HOME = (-122, -64)
MAIN = np.array([[-399, -399], [60, -399], [74, -300], [52, -200], [66, -110], [58, -20], [70, 70], [54, 170], [72, 280], [62, 399], [-399, 399]], float)
DAH = F.blob(128, 21, .12, cx=-120, cy=0)


def chess(X, Y, alb, d, n2, n3):
    q = 16.0; R = 4 * q; b = (np.abs(X) < R) & (np.abs(Y) < R); e = (np.abs(X) < R + 6) & (np.abs(Y) < R + 6)
    c = (np.floor(X / q) + np.floor(Y / q)) % 2 == 0
    wood = (.9 + .16 * np.sin(X * 1.1 + 3 * n2 + Y * .05) + .10 * (n3 - .5))[..., None]
    alb[e] = (np.array([96, 54, 26], np.float32) * wood)[e]; d[e] = 1.6
    alb[b] = (np.where(c[..., None], np.array([232, 206, 158], np.float32), np.array([128, 74, 40], np.float32)) * wood)[b]; d[b] = 1.4

    def piece(i, j, kind, col):
        x, y = (i - 3.5) * q, (j - 3.5) * q; r = np.hypot(X - x, Y - y); a = np.arctan2(Y - y, X - x)
        prof = {"p": ((6, 3), (4.6, 5), (3.6, 9), (3.4, 12)), "r": ((6.4, 3), (5.4, 5), (4.6, 16)), "k": ((6.6, 3), (5.4, 6), (4.6, 12), (3.6, 17)), "h": ((6.4, 3), (5, 6), (4.2, 14))}[kind]
        z = np.zeros_like(X)
        for rr, h in prof:
            z = np.maximum(z, np.where(r < rr, h - np.clip(r - rr + .6, 0, .6) * 1.6, 0))
        if kind == "p":
            z = np.maximum(z, np.where(r < 3.3, 11 + np.sqrt(np.clip(3.3 ** 2 - r ** 2, 0, None)), 0))
        if kind == "r":
            z = np.where((r > 2.6) & (r < 5) & (np.sin(a * 4) > -.2), 19, z)
        if kind == "k":
            z = np.where(((np.abs(X - x) < .8) & (r < 2.6)) | ((np.abs(Y - y) < .8) & (r < 2.6)), 21, z)
        m = r < 6.7; z = z + 1.4 * (z > 0)
        alb[:] = np.where((m & (z > 1.5))[..., None], np.array(col, np.float32) * (.9 + .12 * n2)[..., None], alb); d[:] = np.where(m & (z > d), np.clip(z, 0, 21), d)
    iv, eb = (238, 224, 196), (74, 46, 40)
    for i, j, k, c_ in ((3, 7, "k", iv), (0, 7, "r", iv), (6, 7, "r", iv), (2, 5, "p", iv), (4, 4, "p", iv), (6, 5, "p", iv), (1, 6, "p", iv),
                        (4, 0, "k", eb), (1, 0, "r", eb), (7, 0, "r", eb), (3, 2, "p", eb), (5, 3, "p", eb), (0, 2, "p", eb), (6, 1, "p", eb)):
        piece(i, j, k, c_)
    roof = [(182, 84, 56), (170, 180, 190), (96, 130, 164)]       # the stake: small villages on some squares
    for n, (i, j) in enumerate(((2, 3), (5, 5), (1, 4), (6, 3))):
        for k, (ox, oy) in enumerate(((-3.4, -3), (3.4, -2), (0, 4))):
            x, y = (i - 3.5) * q + ox, (j - 3.5) * q + oy; u, v = np.abs(X - x), np.abs(Y - y); m = (u < 2.7) & (v < 1.9)
            alb[m] = np.array(roof[(n + k) % 3], np.float32); d[m] = (4.2 + 2.2 * (1 - v / 1.9))[m]
        sq = (np.abs(X - (i - 3.5) * q) < 7.6) & (np.abs(Y - (j - 3.5) * q) < 7.6) & (d < 2)
        alb[sq] = alb[sq] * .25 + np.array([96, 146, 62], np.float32) * .75


@lru_cache(3)
def world(name):
    c = os.path.join(S.EP_DIR, "out", "cache")
    if name == "enclave":
        return F.build(c, name, [Z1, Z2, Z3], hero=3, villages=[(-215, 60, 13, 26), (170, -170, 12, 26), (-120, -72, 9, 17), (112, 100, 9, 15), (330, 240, 12, 25), (-330, -250, 12, 25), (300, -330, 9, 22)],
                       roads=[([(-400, 150), (-270, 112), (-190, 40), (-140, -20), (-122, -50)], 5), ([(-112, -58), (-96, -36), (-78, -20)], 3), ([(400, -120), (260, -130), (160, -40), (122, 80)], 5)],
                       ponds=[(-20, 118, 17), (230, 40, 20), (-240, -60, 16)])
    if name == "chess":
        return F.build(c, name, [], seed=9, board=chess)
    return F.build(c, name, [MAIN, DAH], seed=17, villages=[(-150, -40, 13, 26), (-90, 60, 10, 20), (190, -90, 13, 28), (230, 130, 12, 28), (-60, -260, 9, 24)],
                   roads=[([(-190, 20), (-110, 4), (0, 0), (90, 2), (200, 20), (400, 40)], 7), ([(28, -400), (24, -200), (30, 0), (22, 200), (30, 400)], 6)], ponds=[(-170, 60, 15), (150, 60, 18)])


TI, TB, TB0 = RO + (.26,), RG + (.20,), RG + (.12,)


def shot(img, name, c, h=(0, 0, 0, 0), tint=None, rim=None, a=1.0, bandsz=True):
    tint = tint or (TB0, TI, TB, RO + (.10,)); rim = rim or (RO + (1,), RG + (1,), RO + (1,))
    im = Image.fromarray(world(name).render(c, W, H, h, tint, rim)).convert("RGBA")
    if a < 1:
        im.putalpha(int(255 * a))
    img.alpha_composite(im)
    if bandsz and a > .5:
        img.alpha_composite(S.shade_band(True, 330 if WIDE else 700, 175)); img.alpha_composite(S.shade_band(False, 210 if WIDE else 470, 160), (0, H - (210 if WIDE else 470)))


def kcam(keys, t, cy=None):
    """keys [(sec, (tx, ty, tz, dist, pitch, yaw))] — dist is given for 9:16; 16:9 uses the same (fov = shorter side)"""
    keys = [k for k in keys if k[0] is not None]
    if t <= keys[0][0]:
        v = keys[0][1]
    elif t >= keys[-1][0]:
        v = keys[-1][1]
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= t); (ta, a), (tb, b) = keys[i], keys[i + 1]; q = ease((t - ta) / max(tb - ta, .01))
        v = [lerp(x, y, q) for x, y in zip(a, b)]; v[3] = math.exp(lerp(math.log(a[3]), math.log(b[3]), q))
    return F.cam(*v[:3], v[3] * (lerp(.86, 1.26, ramp(v[3], 380, 720)) if WIDE else 1), v[4], v[5], W, H, cy=cy or (.55 if WIDE else .53))


# ── labels ──────────────────────────────────────────────────────────────
@lru_cache(8)
def flag(c, w):
    h = w * 3 // 5 if c == "bd" else w * 2 // 3
    if c == "bd":
        s = 4; f = Image.new("RGB", (w * s, h * s), (0, 106, 78)); r = h * s / 3; x = w * s * .45
        ImageDraw.Draw(f).ellipse((x - r, h * s / 2 - r, x + r, h * s / 2 + r), fill=(244, 42, 65)); f = f.resize((w, h), Image.LANCZOS)
    else:
        f = Image.open(os.path.join(S.EP_DIR, "assets", "in.png")).convert("RGB").resize((w, h), Image.LANCZOS)
    o = Image.new("RGBA", (w + 6, h + 6), (255, 255, 255, 255)); o.paste(f, (3, 3)); return o


@lru_cache(64)
def country_pill(c, text, size):
    f = mk.MONT(size, 900); fl = flag(c, int(size * 1.7)); tw = f.getlength(text); h = int(size * 1.75); w = int(fl.width + tw + size * 1.5)
    s = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((12, 18, 12 + w, 18 + h), h // 2, fill=(0, 0, 0, 170))
    s = s.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 10, 12 + w, 10 + h), h // 2, fill=(255, 255, 255), outline=IND if c == "in" else BAN, width=max(4, size // 9))
    s.alpha_composite(fl, (12 + int(size * .5), 10 + (h - fl.height) // 2))
    d.text((12 + size * .5 + fl.width + size * .32, 10 + h / 2), text, font=f, anchor="lm", fill=NAVY)
    return s


SZ = 40 if WIDE else 46


def ctag(img, cam, c, text, x, y, z, t, t0, size=None, until=None, lift=70):
    """flag label on a thin pole standing on the terrain"""
    k = ramp(t, t0, t0 + .15) * (1 - ramp(t, until - .2, until) if until else 1)
    if k <= 0:
        return
    sx, sy, w = F.project(cam, x, y, z)
    sp = country_pill(c, text, size or SZ)
    if w < 0 or not (-200 < sx < W + 200 and -200 < sy < H + 400):
        return
    half = sp.width / 2 + (20 if WIDE else 70); lx = min(max(sx, half), W - half)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line((sx, sy, lx, sy - lift), fill=(255, 255, 255, int(235 * k)), width=5); d.ellipse((sx - 9, sy - 9, sx + 9, sy + 9), fill=(IND if c == "in" else BAN) + (int(255 * k),), outline=(255, 255, 255, int(255 * k)), width=3)
    img.alpha_composite(lay); put(img, sp, lx, sy - lift, k, pop(t, t0))


def head(img, markup, t, t0, y=None, size=None, k=1.0, until=None, x=None, mw=None):
    k *= ramp(t, t0 - .02, t0 + .14) * (1 - ramp(t, until - .18, until) if until else 1)
    if k <= 0:
        return
    sp = rich_sprite(markup, size or (84 if WIDE else 92), 950, 13)
    put(img, sp, x or CX, y or (125 if WIDE else 390), k, pop(t, t0, .32, .22) * min(1.0, (mw or (1500 if WIDE else 890)) / max(1, sp.width - 60)))


def sub(img, text, t, t0, y=None, bg=WHITE, size=None, until=None, x=None):
    k = ramp(t, t0, t0 + .15) * (1 - ramp(t, until - .18, until) if until else 1)
    if k <= 0:
        return
    sp = pill_sprite(text, size or (44 if WIDE else 50), bg, NAVY)
    put(img, sp, x or CX, y or (950 if WIDE else 1540), k, pop(t, t0) * min(1.0, 900 / sp.width if not WIDE else 1400 / sp.width))


def stroke3(img, cam, pts, col, width, a=1.0, z=1.0, close=False):
    p = [F.project(cam, *(q if len(q) == 3 else (q[0], q[1], z))) for q in pts]
    p = [(x, y) for x, y, w in p if w > 0]
    if len(p) < 2 or a <= 0:
        return
    m = np.zeros((H, W), np.uint8); q = (np.array(p) * 16).round().astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(m, [q], close, 255, width, cv2.LINE_AA, 4)
    g = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4), (W, H))
    img.paste(Image.new("RGBA", (W, H), (4, 10, 30, 255)), (0, 0), Image.fromarray(cv2.convertScaleAbs(g, alpha=.7 * a)))
    img.paste(Image.new("RGBA", (W, H), col + (255,)), (0, 0), Image.fromarray(cv2.convertScaleAbs(m, alpha=a)))


# ── 2D map with the enclave dots ────────────────────────────────────────
def _pts(n, inside, box, maxd, seed, gap):
    g = np.random.default_rng(seed); geo = mk.BYNAME[inside]; line_ = mk.BYNAME["India"].boundary; out = []
    from shapely.prepared import prep
    clip = geo.intersection(__import__("shapely.geometry", fromlist=["box"]).box(*box)); pg = prep(clip); ln = line_.intersection(__import__("shapely.geometry", fromlist=["box"]).box(box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1))
    k = 0
    while len(out) < n:
        k += 1; p = (g.uniform(box[0], box[2]), g.uniform(box[1], box[3])); q = Point(p)
        if k > 40000:
            gap *= .85; k = 0
        if pg.contains(q) and .02 < ln.distance(q) < maxd and all(math.hypot(p[0] - a, p[1] - b) > gap for a, b in out):
            out.append(p)
    return sorted(out)


@lru_cache(1)
def dots():
    return _pts(111, "Bangladesh", (88.42, 25.72, 89.88, 26.62), .24, 4, .052), _pts(51, "India", (88.86, 25.98, 89.86, 26.48), .20, 8, .058)


def V2(lon, lat, wide, tall, pitch=80, yaw=0):
    return (lon, lat, wide if WIDE else tall, pitch, yaw)


INDIA_V = V2(82, 22.5, 42, 31, 84)
AREA = V2(89.05, 26.10, 4.3, 2.35, 74)


def mapv(img, t, keys, night=0.0, border=1.0):
    keys = [(a, v) for a, v in keys if a is not None]
    if t <= keys[0][0]:
        a = b = keys[0][1]; q = 0
    elif t >= keys[-1][0]:
        a = b = keys[-1][1]; q = 0
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= t); (ta, a), (tb, b) = keys[i], keys[i + 1]; q = ease((t - ta) / (tb - ta))
    qp = 1 - (1 - q) ** 3 if b[2] < a[2] * .5 else q          # long zooms: get over the target first, then dive
    gc = (lerp(a[0], b[0], qp), lerp(a[1], b[1], qp), math.exp(lerp(math.log(S.view_dist(a[2])), math.log(S.view_dist(b[2])), q)), lerp(a[3], b[3], q), lerp(a[4], b[4], q))
    g, cam, lv = S.ground_for(gc); g = g.convert("RGBA")
    if night > 0:
        g.alpha_composite(Image.new("RGBA", (W, H), (4, 10, 38, int(190 * night))))
    if border > 0:
        segs = [[(x * 2, y * 2) for x, y, z in (cam.screen((u, 0.0, v)) for u, v in (S.to_tex(lv, *p) for p in ln)) if z > 1] for ln in S.GEO["borders"]["Bangladesh"]]
        S.flush_strokes(g, [([sg], YELLOW, 5, border) for sg in segs if len(sg) > 1])
    g.alpha_composite(S.vignette()); S.bands(g); img.paste(g, (0, 0))
    return lambda lo, la: S.gscreen(cam, lv, lo, la)


@lru_cache(8)
def orb(col, r):
    n = r * 6; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) + .5; d = np.hypot(xx - n / 2, yy - n / 2); o = np.zeros((n, n, 4), np.float32)
    lum = np.clip(1.25 - np.hypot(xx - n / 2 + r * .35, yy - n / 2 + r * .4) / (r * 1.7), .35, 1.3)
    for k in range(3):
        o[..., k] = np.where(d < r - 2, np.clip(col[k] * lum, 0, 255), np.where(d < r + .5, 255, col[k]))
    o[..., 3] = np.clip(np.maximum(np.clip(r + .5 - d, 0, 1), np.exp(-np.clip(d - r, 0, None) / (r * .5)) * .55) * np.clip((n / 2 - d) / r, 0, 1), 0, 1) * 255
    return Image.fromarray(o.astype(np.uint8), "RGBA")


def draw_dots(img, scr, t, appear=None, flip=None, k=1.0):
    """111 orange dots in Bangladesh, 51 green dots in India; flip = (t0, t1): each one changes nationality in that window"""
    A, B = dots(); r = 13 if WIDE else 14; done = 0
    allp = [(p, IND, BAN) for p in A] + [(p, BAN, IND) for p in B]; order = np.random.default_rng(2).permutation(len(allp))
    for i, (p, c0, c1) in enumerate(allp):
        if appear:
            ta = lerp(appear[0], appear[1], order[i] / len(allp))
            if t < ta:
                continue
            s = pop(t, ta, .25, .5)
        else:
            s = 1.0
        c = c0
        if flip:
            tf = lerp(flip[0], flip[1], order[i] / len(allp))
            if t >= tf:
                c = c1; done += 1; s *= 1 + .8 * max(0, 1 - (t - tf) / .3)
        x, y, z = scr(*p)
        if z > 0 and -30 < x < W + 30 and -30 < y < H + 30:
            put(img, orb(c, r), x, y, k, s)
    return done


def names(img, scr, k=1.0):
    for c, tx, lo, la in (("in", "INDIA", 89.62 if not WIDE else 90.2, 26.62), ("bd", "BANGLADESH", 89.2, 25.52)):
        x, y, z = scr(lo, la)
        put(img, country_pill(c, tx, 34 if WIDE else 38), min(max(x, 210), W - 210), y, k)


# ════════════════════════════════════════════════════════════════════════
#  scenes
# ════════════════════════════════════════════════════════════════════════
def hook(img, t, k, a):
    b1, b2 = beat("hook", 1, .40) - .05, beat("hook", 2, .72) - .05
    e = T(("end", "hook")) + .5
    a3, a2, a1 = 26 + 14 * ease(ramp(t, 0, 1.2)), 42 * spring((t - b1) / .7), 42 * spring((t - b2) / .7)
    h = (0, a1, a1 + a2, a1 + a2 + a3)
    c = kcam([(0.0, (0, 4, 30, 265, 50, -16)), (b1 - .1, (0, 0, 30, 330, 50, -4)), (b1 + .75, (0, 6, 40, 570, 50, 8)), (b2, (0, 6, 50, 600, 50, 12)), (b2 + .8, (0, 14, 60, 860, 49, 24)), (e, (0, 14, 60, 890, 48, 30))], t)
    shot(img, "enclave", c, h)
    head(img, "{y}DUNIYA KA|SABSE AJEEB BORDER!" if not WIDE else "{y}DUNIYA KA SABSE AJEEB BORDER!", t, -.3)
    ctag(img, c, "in", "INDIA", 0, 0, h[3] + 3, t, -.2, 54 if not WIDE else 46, lift=90)
    ctag(img, c, "bd", "BANGLADESH", 30, 128, h[2] + 3, t, .75, lift=60)
    ctag(img, c, "in", "INDIA", -90, 236, h[1] + 3, t, b1 + .12, lift=60)
    ctag(img, c, "bd", "BANGLADESH", 120, 372, 3, t, b2 + .15, lift=50)
    for tb in (b1, b2):
        flash(img, t, tb, .22, 80)


def pitch_lines(img, c, t, t0, z=4.0):
    x0, x1, y0, y1 = -58, 58, -38, 42; my = (y0 + y1) / 2
    L = [[(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], [(0, y0), (0, y1)], [(11 * math.cos(v / 20 * math.pi), my + 11 * math.sin(v / 20 * math.pi)) for v in range(41)],
         [(x0, my - 20), (x0 + 18, my - 20), (x0 + 18, my + 20), (x0, my + 20)], [(x1, my - 20), (x1 - 18, my - 20), (x1 - 18, my + 20), (x1, my + 20)]]
    for i, p in enumerate(L):
        q = ease(ramp(t, t0 + i * .09, t0 + .6 + i * .09))
        if q <= 0:
            continue
        p = np.array(p, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); u = np.linspace(0, s[-1] * q, 60)
        stroke3(img, c, [(np.interp(v, s, p[:, 0]), np.interp(v, s, p[:, 1])) for v in u], (255, 255, 255), 7, 1.0, z)


def name_(img, t, k, a):
    b = beat("name", 2, .62) - .15; e = T(("end", "name"))
    scr = mapv(img, t, [(a - .2, INDIA_V), (a + .35, INDIA_V), (b - .15, V2(*LOC, 1.3, .85, 70))], border=ramp(t, a + .6, a + 1.2))
    x, y, z = scr(*LOC)
    if t < b + .1:
        S.radar(img, x, y, t, IND, 1.0, 130); mk.put_pin(img, x, y, 1, RED, t, a + .1)
    if t > b - .25:
        q = ramp(t, b - .25, b + .1)
        c = kcam([(b - .3, (0, 0, 0, 620, 72, -10)), (b + .55, (0, 2, 0, 250, 56, 6)), (e + .6, (0, 2, 0, 232, 54, 14))], t)
        shot(img, "enclave", c, (0, 0, 0, 0), a=q)
        pitch_lines(img, c, t, b + .35)
    head(img, "{o}DAHALA|KHAGRABARI" if not WIDE else "{o}DAHALA KHAGRABARI", t, a + .75)
    sub(img, "India ka khet, Bangladesh ke beech", t, a + 1.0, until=b)
    sub(img, "Size: ek FOOTBALL FIELD jitna!", t, b + .3, bg=YELLOW)


def enclave(img, t, k, a):
    b = beat("enclave", 2, .66)
    h = 46 * spring((t - a - .15) / .8); g = .75 + .45 * math.sin(t * 7)
    c = kcam([(a - .2, (0, 10, 20, 930, 52, -20)), (T(("end", "enclave")) + .4, (0, 10, 20, 880, 50, -6))], t)
    shot(img, "enclave", c, (0, h, h, h), (TB0, TI, TI, TI), (RO + (g,), RO + (0,), RO + (0,)))
    ctag(img, c, "in", "INDIA", 0, 0, h + 4, t, a + .3, 52, lift=80)
    for x, y, s in ((-250, 300, .5), (285, 285, .62), (90, -385, .74)):
        ctag(img, c, "bd", "BANGLADESH", x, y, 3, t, a + s, 32, lift=40)
    head(img, "Doosre desh se|{y}POORI GHIRI{/} zameen" if not WIDE else "Doosre desh se {y}POORI GHIRI{/} zameen", t, a, until=b)
    head(img, "= {o}ENCLAVE", t, b, size=130 if WIDE else 150); flash(img, t, b, .25, 90)


def only(img, t, k, a):
    r = [a + .25, beat("only", 1, .36), beat("only", 2, .56)]; b = beat("only", 3, .74); e = T(("end", "only"))
    l1, l2, l3 = (52 * spring((t - x + .05) / .6) for x in r); h = (0, l1, l1 + l2, l1 + l2 + l3)
    c = kcam([(a - .2, (0, 8, 40, 760, 46, -14)), (b, (0, 4, 80, 690, 42, 12)), (e + .5, (0, 4, 84, 640, 40, 26))], t)
    shot(img, "enclave", c, h)
    n = sum(t >= x - .05 for x in r)
    pos = ((-70, 262, h[1], "in"), (96, 118, h[2], "bd"), (0, 0, h[3], "in"))
    for i in range(3):
        ctag(img, c, pos[i][3], f"ENCLAVE {i + 1}", pos[i][0], pos[i][1], pos[i][2] + 3, t, r[i], 44 if not WIDE else 38, lift=64)
    head(img, "Enclave ke andar|{y}ENCLAVE{/} ke andar…" if not WIDE else "Enclave ke andar {y}ENCLAVE{/} ke andar…", t, a, until=b)
    head(img, "{y}DUNIYA MEIN|IKLAUTA!" if not WIDE else "{y}DUNIYA MEIN IKLAUTA!", t, b, size=104); flash(img, t, b, .25, 110)
    sub(img, "World's only third-order enclave (2015 tak)", t, b + .25, size=38 if WIDE else 40)


def zoom(img, t, k, a):
    r = [beat("zoom", 1, .20), beat("zoom", 2, .40), beat("zoom", 3, .60), beat("zoom", 4, .82)]; e = T(("end", "zoom"))
    scr = None
    if t < r[0]:
        scr = mapv(img, t, [(a - .2, AREA), (r[0], V2(*LOC, .9, .6, 70))])
        names(img, scr, 1 - ramp(t, a + .7, a + 1.0)); x, y, _ = scr(*LOC); S.radar(img, x, y, t, IND, 1.0, 120)
    if t > r[0] - .3:
        h = (0, 34, 68, 100)
        c = kcam([(r[0] - .3, (0, 20, 20, 1000, 62, -20)), (r[1], (-60, 40, 30, 760, 52, -10)), (r[2], (10, 30, 60, 520, 48, 6)), (r[3], (0, 4, 96, 300, 46, 18)), (e + .5, (0, 4, 98, 250, 44, 28))], t)
        shot(img, "enclave", c, h, a=ramp(t, r[0] - .3, r[0]))
        ctag(img, c, "bd", "BANGLADESH", 60, 366, 3, t, r[0], until=r[2] + .2)
        ctag(img, c, "in", "INDIA KA GAON", -215, 60, h[1] + 9, t, r[1], until=r[3])
        ctag(img, c, "bd", "BANGLADESH KA GAON", -110, -70, h[2] + 9, t, r[2], until=r[3] + .3)
        ctag(img, c, "in", "INDIA KA KHET", 0, 0, h[3] + 3, t, r[3], 50, lift=90)
    for i, (x, m) in enumerate(zip([a] + r, ("Map ko {y}ZOOM{/} karo…", "Sabse bahar: {g}BANGLADESH", "Uske andar: {o}INDIA", "Uske andar: {g}BANGLADESH", "Beech mein: {o}INDIA KA KHET!"))):
        head(img, m, t, x, until=(r + [None])[i])


def owner(img, t, k, a):
    b = beat("owner", 1, .5); e = T(("end", "owner"))
    c = kcam([(a - .2, (-105, -50, 4, 250, 46, -34)), (b, (-70, -30, 4, 270, 46, -20)), (e + .4, (-20, -6, 6, 262, 46, -2))], t)
    h3 = 5 * spring((t - b) / .5)
    shot(img, "enclave", c, (0, 0, 0, h3))
    P_ = [(-118, -56), (-108, -50), (-96, -36), (-78, -22), (-54, -12), (-26, -4), (4, 2)]
    P_ = [tuple(p) for p in S.chaikin(P_, 3)[0]]; q = ease(ramp(t, a + .9, e - .1)); s = S.chaikin(P_, 1); m = q * s[1][-1]
    pt = lambda v: (float(np.interp(v, s[1], s[0][:, 0])), float(np.interp(v, s[1], s[0][:, 1])))     # noqa: E731
    if m > 1:
        stroke3(img, c, [pt(v) for v in np.linspace(0, m, 50)], YELLOW, 9, 1.0, 4)
    ctag(img, c, "bd", "GHAR", *HOME, 10, t, a + .15, 50, lift=110)
    ctag(img, c, "in", "KHET", 46, -34, h3 + 3, t, b, 50, lift=100)
    x, y = pt(m); sx, sy, w = F.project(c, x, y, 4 + (h3 if x > -74 else 0))
    if w > 0 and m > 0:
        put(img, person(), sx, sy - 46, 1, 1 + .03 * math.sin(t * 16))
    tc = next((v for v in np.arange(a + .9, e, .03) if pt(ease(ramp(v, a + .9, e - .1)) * s[1][-1])[0] > -75), None)
    if tc and t > tc:
        sub(img, "Ghar se khet = BORDER CROSS!", t, tc, bg=YELLOW); S.shockwave(img, sx, sy, t, tc, YELLOW, 260)
    head(img, "Maalik: {g}BANGLADESH", t, a, until=b); head(img, "Khet: {o}INDIA!", t, b, size=110)


@lru_cache(1)
def person():
    s = 4; im = Image.new("RGBA", (90 * s, 130 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); e = lambda *v: [x * s for x in v]      # noqa: E731
    d.ellipse(e(22, 110, 68, 126), fill=(0, 0, 0, 110))
    for w, o in ((5, 1), (0, 0)):
        f = lambda c: (255, 255, 255, 255) if o else c                                                                           # noqa: E731
        d.rounded_rectangle(e(33 - w, 78 - w, 43 + w, 118 + w), 5 * s, fill=f((60, 66, 96))); d.rounded_rectangle(e(47 - w, 78 - w, 57 + w, 118 + w), 5 * s, fill=f((60, 66, 96)))
        d.rounded_rectangle(e(27 - w, 40 - w, 63 + w, 86 + w), 13 * s, fill=f(RED)); d.ellipse(e(32 - w, 10 - w, 58 + w, 36 + w), fill=f((150, 98, 62)))
    d.pieslice(e(30, 4, 60, 34), 180, 360, fill=(240, 206, 110)); d.rounded_rectangle(e(22, 17, 68, 23), 3 * s, fill=(240, 206, 110))
    return im.resize((90, 130), Image.LANCZOS)


def legend(img, t, k, a):
    b, d_ = beat("legend", 2, .28), beat("legend", 4, .74); e = T(("end", "legend"))
    c = kcam([(a - .2, (0, 0, 4, 235, 40, -38)), (d_, (0, 2, 4, 178, 34, 6)), (e + .5, (0, 2, 4, 170, 34, 18))], t)
    shot(img, "chess", c, tint=((0, 0, 0, 0),) * 4, rim=((0, 0, 0, 0),) * 3)
    head(img, "Ye enclaves {y}bane kaise?", t, a, until=b); head(img, "Kahani: {y}do raja{/}, shatranj… aur {o}GAON daav par!", t, b, until=d_, size=76)
    if t > d_:
        head(img, "Sirf {y}kahani{/} hai", t, d_)
        put(img, S.x_stamp("PAKKA SABOOT NAHI"), CX, 930 if WIDE else 1540, ramp(t, d_ + .2, d_ + .3), lerp(1.8, 1, ease_out((t - d_ - .2) / .2)))


def history(img, t, k, a):
    b = beat("history", 1, .3)
    scr = mapv(img, t, [(a - .2, V2(88.9, 25.6, 9.5, 6, 80)), (T(("end", "history")) + .3, V2(89.0, 25.9, 7, 4.6, 76))], border=0)
    for (lo, la), tx, col, r in (((89.45, 26.55), "COOCH BEHAR", IND, b), ((88.95, 25.45), "MUGHAL", (190, 140, 255), b + .7)):
        x, y, z = scr(lo, la)
        if t > r:
            S.radar(img, x, y, t, col, 1.4, 170); pill_xy(img, tx, 50, col, x, y, ramp(t, r, r + .2), pop(t, r))
    head(img, "Historians: purane {y}SAMJHAUTE", t, a); sub(img, "Mughal-Cooch Behar treaty · 1700s", t, b + 1.4)


def partition(img, t, k, a):
    b = beat("partition", 1, .55)
    scr = mapv(img, t, [(a - .2, V2(89.0, 25.9, 7, 4.6, 76)), (b, AREA)], border=ease(ramp(t, a + .5, a + 1.3)))
    draw_dots(img, scr, t, (b - .5, b + .9)); names(img, scr, ramp(t, a + .9, a + 1.2))
    head(img, "{y}1947{/} · naya border", t, a, size=100, until=b); head(img, "Ye {o}TUKDE{/} wahin reh gaye!", t, b)


@lru_cache(4)
def icon(kind, s=150):
    q = 4; n = s * q; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = n / 100; r = lambda *v: [x * u for x in v]     # noqa: E731
    d.ellipse(r(2, 2, 98, 98), fill=(255, 255, 255)); c = NAVY
    if kind == "b":
        d.polygon(r(56, 14, 28, 56, 48, 56, 42, 86, 74, 42, 53, 42), fill=(255, 176, 20))
    elif kind == "s":
        d.polygon(r(50, 20, 88, 40, 50, 60, 12, 40), fill=c); d.polygon(r(28, 52, 50, 64, 72, 52, 72, 68, 50, 79, 28, 68), fill=(60, 96, 190)); d.line(r(82, 43, 82, 66), fill=c, width=int(3 * u))
    else:
        d.rounded_rectangle(r(42, 20, 58, 80), 3 * u, fill=RED); d.rounded_rectangle(r(20, 42, 80, 58), 3 * u, fill=RED)
    d.line(r(18, 82, 82, 18), fill=(255, 255, 255), width=int(13 * u)); d.line(r(18, 82, 82, 18), fill=RED, width=int(7 * u)); d.ellipse(r(3, 3, 97, 97), outline=RED, width=int(5 * u))
    return im.resize((s, s), Image.LANCZOS)


def people(img, t, k, a):
    b = beat("people", 2, .68); e = T(("end", "people")); c0 = beat("people", 1, .22)
    scr = mapv(img, t, [(a - .2, AREA), (e + .4, V2(89.05, 26.10, 3.9, 2.15, 72))])
    draw_dots(img, scr, t, (a - .1, a + 1.0)); names(img, scr, 1 - ramp(t, b - .3, b) if WIDE else 1)
    head(img, "Aise enclaves mein…", t, a, until=c0)
    if t > c0:
        v = 51549 * ease_out((t - c0) / .9); v = 51000 if t > c0 + .85 else v
        head(img, "{y}%s{/}|LOG REHTE THE" % f"{int(v):,}+" if not WIDE else "{y}%s{/} LOG REHTE THE" % f"{int(v):,}+", t, c0, size=106)
    for i, (kd, tx) in enumerate((("b", "BIJLI"), ("s", "SCHOOL"), ("h", "HOSPITAL"))):
        r = b + i * .32; x = CX + (i - 1) * (300 if not WIDE else 340); y = 1500 if not WIDE else 860; q = ramp(t, r, r + .12)
        if q > 0:
            put(img, icon(kd, 170), x, y, q, pop(t, r)); pill_xy(img, tx, 36, WHITE, x, y + 118, q)
    sub(img, "in sab ki KAMI", t, b + .9, y=1700 if not WIDE else 1040, size=34, bg=YELLOW)


def lba(img, t, k, a):
    b = beat("lba", 2, .66); m = beat("lba", 1, .28)
    img.alpha_composite(bgmap()); dust(img, t)
    y = 560 if WIDE else 880; x0, x1 = (480, 1440) if WIDE else (300, 780)
    put(img, S.date_card("AGREEMENT", "1974", "16 MAY", ORANGE), x0, y, 1, .92 * pop(t, a + .1))
    head(img, "Land Boundary Agreement", t, m - .1)
    if t > b:
        q = ease(ramp(t, b, b + .7)); put(img, S.date_card("POORA HUA", "2015", "31 JULY", BAN), x1, y, ramp(t, b + .5, b + .7), .92 * pop(t, b + .5))
        sub(img, f"{int(round(41 * q))} SAAL LAGE!", t, b, y=900 if WIDE else 1330, bg=YELLOW, size=80)


@lru_cache(1)
def bgmap():
    im = Image.new("RGBA", (W, H)); mapv(im, 0, [(0, AREA)], .75, .6); return im.filter(ImageFilter.GaussianBlur(9))


@lru_cache(1)
def book():
    s = Image.new("RGBA", (560, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((44, 50, 540, 690), 20, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(12)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((36, 26, 520, 664), 16, fill=(236, 226, 200)); d.rounded_rectangle((20, 20, 500, 650), 20, fill=(120, 24, 34)); d.rectangle((20, 20, 62, 650), fill=(92, 16, 26))
    for o in (0, 10):
        d.rounded_rectangle((90 + o, 50 + o, 474 - o, 620 - o), 10, outline=(236, 190, 92), width=4)
    for i, l in enumerate(("THE", "CONSTITUTION", "OF INDIA")):
        d.text((282, 250 + i * 62), l, font=mk.MONT(40 if i != 1 else 42, 900), anchor="mm", fill=(244, 206, 116))
    return s.rotate(-4, resample=Image.BICUBIC, expand=True)


def why(img, t, k, a):
    b = beat("why", 1, .5); img.alpha_composite(bgmap()); dust(img, t)
    put(img, book(), CX, 590 if WIDE else 960, 1, (1.0 if WIDE else 1.15) * pop(t, a + .1) * (1 + .02 * ramp(t, a, a + 4)))
    head(img, "India ki zameen dene ke liye…", t, a, until=b); head(img, "{y}CONSTITUTION BADALNA{/} zaroori!", t, b)
    if t > b:
        put(img, S.stamp_sprite("AMENDMENT", YELLOW, 620, 170), CX, 640 if WIDE else 1080, ramp(t, b, b + .1), lerp(1.9, 1, ease_out((t - b) / .22)))


def moon_clock(img, t, b, x, y, r):
    s = 2; im = Image.new("RGBA", (r * 2 * s + 20, r * 2 * s + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = r * s + 10
    d.ellipse((10, 10, c * 2 - 10, c * 2 - 10), fill=(250, 251, 255), outline=YELLOW, width=9 * s)
    for i in range(12):
        an = math.radians(i * 30); d.line([(c + math.sin(an) * r * s * k_, c - math.cos(an) * r * s * k_) for k_ in (.74, .86)], fill=NAVY, width=5 * s)
    q = min(0.0, t - b)
    for an, L, w, col in ((q * 9, .46, 10, NAVY), (q * 108, .70, 7, RED)):
        an = math.radians(an); d.line((c, c, c + math.sin(an) * r * s * L, c - math.cos(an) * r * s * L), fill=col, width=w * s)
    d.ellipse((c - 10 * s, c - 10 * s, c + 10 * s, c + 10 * s), fill=NAVY); put(img, im.resize((r * 2 + 10, r * 2 + 10), Image.LANCZOS), x, y)


def midnight(img, t, k, a):
    b = beat("midnight", 1, .56) - .05; e = T(("end", "midnight"))
    scr = mapv(img, t, [(a - .2, AREA), (e + .4, V2(89.05, 26.10, 3.9, 2.15, 72))], night=.9 * ramp(t, a - .1, a + .5) * (1 - .45 * ramp(t, b, b + .8)))
    n = draw_dots(img, scr, t, None, (b, e - .15)); names(img, scr)
    head(img, "{y}31 JULY 2015|{c}AADHI RAAT" if not WIDE else "{y}31 JULY 2015{/} · {c}AADHI RAAT", t, a, until=b)
    if t < b + .15:
        moon_clock(img, t, b, CX if not WIDE else 1640, 1500 if not WIDE else 800, 150)
    else:
        sub(img, f"{n} / 162 ENCLAVES", t, b + .1, bg=YELLOW, size=68)
    head(img, "162 enclaves ne|{y}DESH BADAL LIYA!" if not WIDE else "162 enclaves ne {y}DESH BADAL LIYA!", t, b, size=100); flash(img, t, b, .35, 190)


@lru_cache(4)
def swap_card(n, c, name):
    w, h = 440, 420; s = Image.new("RGBA", (w + 40, h + 50), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((20, 34, 20 + w, 34 + h), 40, fill=(0, 0, 0, 180)); s = s.filter(ImageFilter.GaussianBlur(9)); d = ImageDraw.Draw(s)
    col = IND if c == "in" else BAN; d.rounded_rectangle((20, 20, 20 + w, 20 + h), 40, fill=(252, 253, 255), outline=col, width=9)
    f = flag(c, 130); s.alpha_composite(f, (20 + w // 2 - f.width // 2, 48)); d.text((20 + w / 2, 235), str(n), font=mk.MONT(168, 900), anchor="mm", fill=col); d.text((20 + w / 2, 350), name, font=mk.MONT(42, 900), anchor="mm", fill=NAVY); d.text((20 + w / 2, 398), "ko mile", font=mk.MONT(28, 750), anchor="mm", fill=(90, 100, 130))
    return s


def count_(img, t, k, a):
    b = beat("count", 1, .62)
    scr = mapv(img, t, [(a - .2, V2(89.05, 26.10, 3.9, 2.15, 72))], night=.45); draw_dots(img, scr, t, None, (a - 9, a - 8), .85)
    y = 560 if WIDE else 960; dx = 330 if WIDE else 245
    put(img, swap_card(111, "bd", "BANGLADESH"), CX - dx, y, ramp(t, a, a + .15), pop(t, a + .05)); put(img, swap_card(51, "in", "INDIA"), CX + dx, y, ramp(t, b, b + .15), pop(t, b))
    head(img, "Kisko {y}KITNE{/} mile?", t, a - .1); sub(img, "Total: 111 + 51 = 162", t, b + .5, bg=YELLOW)


def choice(img, t, k, a):
    b, c2, d_ = beat("choice", 1, .22), beat("choice", 2, .44), beat("choice", 4, .72)
    scr = mapv(img, t, [(a - .2, V2(89.05, 26.10, 3.9, 2.15, 72)), (d_ + 1, V2(89.2, 26.15, 3.4, 1.9, 70))], night=.35); draw_dots(img, scr, t, None, (a - 9, a - 8), .8)
    head(img, "Logon ko {y}CHOICE{/} mili", t, a, until=d_)
    for i, (r, tx, col) in enumerate(((b, "1. Jahan ho, wahin raho", WHITE), (c2, "2. Apna desh chuno", YELLOW))):
        sub(img, tx, t, r, y=(480 + i * 150) if WIDE else (880 + i * 170), bg=col, size=58, until=d_)
    if t > d_:
        for i in range(9):
            q = ((t - d_) * .55 + i / 9) % 1; x0, y0, _ = scr(89.15 + .06 * (i % 4), 25.88 + .03 * (i % 3)); x1, y1, _ = scr(89.35 + .05 * (i % 3), 26.42)
            put(img, person(), lerp(x0, x1, q), lerp(y0, y1, q), math.sin(math.pi * q) ** .5 * ramp(t, d_, d_ + .2), .62)
        names(img, scr); head(img, "Lagbhag {y}1,000 LOG{/} India aaye", t, d_)


def loss(img, t, k, a):
    b, c2 = beat("loss", 1, .33), beat("loss", 2, .66); e = T(("end", "loss"))
    h = 40 * spring((t - a) / .7); g = 1 - .75 * ramp(t, b, b + .5)
    c = kcam([(a - .2, (0, 10, 10, 820, 50, 30)), (e + .4, (0, 10, 10, 760, 46, 50))], t)
    shot(img, "enclave", c, (0, h, h, h), (TB0, RO + (.26 * g,), RO + (.26 * g,), RO + (.26 * g,)), (RO + (g,), RO + (0,), RO + (0,)))
    ctag(img, c, "in", "SIRF KAAGAZ PAR", 0, 0, h + 4, t, b, 46, lift=80)
    head(img, "Kya India ne {r}ZAMEEN KHO DI?", t, a, until=b); head(img, "Sarkar: ye sirf {y}KAAGAZ PAR{/} tha", t, b, until=c2); head(img, "Wahan {r}PAHUNCH{/} thi hi nahi", t, c2)


def remains(img, t, k, a):
    b = beat("remains", 1, .55)
    scr = mapv(img, t, [(a - .2, AREA), (b + .5, V2(*DAHA, 1.5, .95, 66))]); x, y, _ = scr(*DAHA)
    names(img, scr, 1 - ramp(t, a + .8, a + 1.2)); S.radar(img, x, y, t, BAN, 1.0, 130); mk.put_pin(img, x, y, 1, BAN, t, a + .2)
    head(img, "Ek enclave {y}AAJ BHI{/} baaki hai!", t, a, until=b); head(img, "{g}DAHAGRAM–ANGARPOTA", t, b); sub(img, "Bangladesh ka hissa, India se ghira", t, b + .4)


def tinbigha(img, t, k, a):
    b, d_ = beat("tinbigha", 1, .25), beat("tinbigha", 2, .5); e = T(("end", "tinbigha"))
    c = kcam([(a - .2, (-20, 0, 0, 560, 58, -26)), (d_, (10, 0, 4, 400, 48, -8)), (e + .4, (26, 0, 4, 330, 44, 10))], t)
    shot(img, "tinbigha", c, (0, 0, 0, 0), (TB0, TI, TB, TB), (RO + (1,), RG + (1,), RG + (0,)))
    q = ease(ramp(t, b, b + .8)); g = .8 + .2 * math.sin(t * 7)
    if q > 0:
        x0, x1 = 2, 2 + 58 * q
        stroke3(img, c, [(x0, -17), (x1, -17), (x1, 17), (x0, 17)], CYAN, 10, g, 3, True)
        for i in range(3):
            v = ((t - b) * .22 + i / 3) % 1; sx, sy, w = F.project(c, lerp(-110, 190, v), lerp(4, 18, max(0, v - .6)), 3)
            put(img, person(), sx, sy - 40, math.sin(math.pi * v) ** .4, .75)
        sx, sy, w = F.project(c, 31, 18, 3); pill_xy(img, "TIN BIGHA · 178 × 85 m", 38, CYAN, sx, sy + 60, ramp(t, b + .5, b + .7), pop(t, b + .5))
    ctag(img, c, "bd", "DAHAGRAM", -130, -30, 9, t, a + .1); ctag(img, c, "bd", "BANGLADESH", 190, -90, 9, t, a + .3); ctag(img, c, "in", "INDIA", 28, 128, 4, t, a + .5)
    head(img, "Raasta: {c}TIN BIGHA CORRIDOR", t, a, until=d_); head(img, "{o}INDIA{/} ki zameen, {y}hamesha ki LEASE", t, d_)


def quiz_bg(img, t, k, a):
    scr = mapv(img, t, [(a - .2, AREA), (a + 14, V2(89.05, 26.10, 3.6, 2.0, 70))], night=.55); draw_dots(img, scr, t, None, (a - 9, a - 8), .7)


def exam_card(n):
    w, rh = (1400, 104) if WIDE else (960, 158); h = 130 + rh * len(EXAM_CARD) + 24
    s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200))
    s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE)
    d.text((80, 105), "ENCLAVES EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (p, q) in enumerate(EXAM_CARD[:n]):
        y = 182 + i * rh
        if i % 2 == 0:
            d.rectangle((40, y, 40 + w, y + rh), fill=(238, 243, 252))
        f = mk.MONT(42, 900)
        while f.getlength(q) > w - 640:
            f = mk.MONT(f.size - 2, 900)
        d.text((84, y + rh / 2), p, font=mk.MONT(36, 700), anchor="lm", fill=(84, 96, 130)); d.text((w, y + rh / 2), q, font=f, anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


def exam(img, t, k, a):
    if a is None:                                          # Short: only the end card is on top of this
        return quiz_bg(img, t, k, T("follow"))
    img.alpha_composite(bgmap()); dust(img, t); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .16)); put(img, exam_card(n), CX, H / 2 + 30, 1)
    left = T(("end", "card")) + 10.3
    if t > T(("end", "card")) + .2 and t < left:
        sub(img, "Screenshot le sakte ho!", t, T(("end", "card")) + .3, y=1010, size=34, bg=YELLOW)


def one(name, fn, src=""):
    def f(img, t, k, a):
        r = T(name); fn(img, t, 1.0, r if name != "hook" else 0.0)
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Enclave exchange kis", "Constitutional Amendment se hua?", ("99th", "100th", "101st", "119th"), 1)
SCENES = sorted([
    one("hook", hook, ILL), one("name", name_, MAPSRC + " · " + ILL), one("enclave", enclave, ILL), one("only", only, ILL), one("zoom", zoom, ILL),
    one("owner", owner, ILL), one("legend", legend, "Popular legend, not a historical record · Illustration"), one("history", history, MAPSRC + " · Areas approximate"),
    one("partition", partition, MAPSRC + " · " + DOTS), one("people", people, MEA + " (2011 count) · " + DOTS), one("lba", lba, MEA), one("why", why, MEA + " · Book: illustration"),
    one("midnight", midnight, MEA + " · " + DOTS), one("count", count_, MEA), one("choice", choice, "Source: MEA (989 log), via Migration Policy Institute · " + DOTS), one("loss", loss, MEA + " · " + ILL),
    one("remains", remains, MAPSRC), one("tinbigha", tinbigha, MEA + " · " + ILL),
    scene(N["quiz"], ("color",), [custom(0.0, quiz_bg), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="100th (2015)!"), quiz(N["quiz_s"], *Q)]),
    one("card", exam),
    scene(999, "map", cam=[(0.0, AREA)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
