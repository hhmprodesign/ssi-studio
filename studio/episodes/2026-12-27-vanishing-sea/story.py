"""The beach where the sea disappears — Chandipur, Odisha. Voice parvati_excited. 27 Dec 2026.
3D: studio/sea3d.py (beach, cut-away seabed, Earth–Moon) — illustration, not to scale. Maps: official Indian boundary.
Every piece of text goes through tput(), which logs its box in TXT, so tools can prove that no words overlap (see check_text.py).
The Reel never shows or says the answer (Chandipur is only one of the four options); no map in the Reel."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk, paths
import sea3d as D
from script import EXAM_CARD, N

HIGHLIGHT, BORDERS = {}, []
ZOOMS = [(48.0, 116.0, -20.0, 54.0), (80.0, 94.0, 15.0, 27.5), (84.6, 89.6, 19.0, 23.2), (67.5, 77.0, 17.5, 25.5)]
NO_END_CARD = ("short",)
END_CREDIT = "Balasore district · NOAA · WTI · DRDO · 3D: illustration, not to scale · Map: Natural Earth (India's official view)"
ILL = "3D illustration, not to scale"
MAPSRC = "Map: Natural Earth (India's official view)"
CHAND, KALAM, KHAM = (87.02, 21.47), (87.09, 20.757), (72.45, 21.75)
CX = W / 2
G1 = {}                   # small per-process cache
TXT = []                  # [(name, x0, y0, x1, y1, alpha)] of the frame being drawn


# ── time ────────────────────────────────────────────────────────────────
def T(ref):
    if isinstance(ref, str):
        ref = N[ref]
    elif isinstance(ref, tuple):
        ref = ("end", N[ref[1]]) if ref[0] == "end" else (N[ref[0]],) + tuple(ref[1:])
    return S.CUT.T(ref)


def beat(name, frac):
    """a spoken group that starts near `frac` of the line (snaps to a real pause when there is one)"""
    a, b = T(name), T(("end", name)); v = lerp(a, b, frac); bs = [x for x in S.CUT.beats[N[name]][1:] if abs(x - v) < .13 * (b - a) + .1]
    return min(bs, key=lambda x: abs(x - v)) if bs else v


def spring(q):
    return 0.0 if q <= 0 else 1.0 if q >= 1 else 1 - math.exp(-6 * q) * math.cos(8 * q)


def keyed(keys, t, f=ease):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            q = f((t - a) / max(b - a, .01)); return tuple(lerp(u, v, q) for u, v in zip(x, y)) if isinstance(x, tuple) else lerp(x, y, q)
    return keys[-1][1]


# ── text: one door for everything that must not collide ─────────────────
@lru_cache(512)
def _ink(key):
    return key.sp.getchannel("A").point(lambda v: 255 if v > 150 else 0).getbbox() or (0, 0, *key.sp.size)


class _K:
    def __init__(self, sp): self.sp = sp
    def __hash__(self): return id(self.sp)
    def __eq__(self, o): return self.sp is o.sp


def tput(img, sp, x, y, k=1.0, sc=1.0, name="", full=None):
    """draw a text sprite and log its ink box; `full` = its scale at rest (so a pop-in does not matter)"""
    if k <= .003:
        return
    f = full if full is not None else sc; b = _ink(_K(sp)); m = 34 if WIDE else 44
    x0, x1 = x - sp.width * f / 2 + b[0] * f, x - sp.width * f / 2 + b[2] * f
    x += max(0, m - x0) - max(0, x1 - (W - m))
    sc = min(sc, max(f, (W - 2 * m) / max(1, b[2] - b[0])))     # the pop-in never touches the screen edge
    put(img, sp, x, y, k, sc)
    TXT.append((name, x - sp.width * sc / 2 + b[0] * sc, y - sp.height * sc / 2 + b[1] * sc, x - sp.width * sc / 2 + b[2] * sc, y - sp.height * sc / 2 + b[3] * sc, k))


def fade(t, t0, until=None, d=.15):
    return ramp(t, t0, t0 + d) * (1 - ramp(t, until - .16, until - .02) if until else 1)


HY, SY = (125, 948) if WIDE else (392, 1545)


def head(img, markup, t, t0, until=None, y=None, size=None, x=None, mw=None):
    k = fade(t, t0, until)
    sp = rich_sprite(markup, size or (84 if WIDE else 94), 950, 13); f = min(1.0, (mw or (1480 if WIDE else 900)) / max(1, sp.width - 60))
    cap = (mw or 1480) if WIDE else 990                              # wide: the pop-in stays clear of the logo
    tput(img, sp, x or CX, y or HY, k, min(pop(t, t0, .32, .2) * f, max(f, cap / max(1, sp.width - 60))), "head:" + markup, f)


def sub(img, text, t, t0, until=None, y=None, bg=WHITE, size=None, x=None, mw=None, fg=NAVY):
    k = fade(t, t0, until)
    sp = pill_sprite(text, size or (44 if WIDE else 50), bg, fg); f = min(1.0, (mw or (1400 if WIDE else 920)) / sp.width)
    tput(img, sp, x or CX, y or SY, k, pop(t, t0) * f, "sub:" + text, f)


def label(img, text, x, y, t, t0, until=None, bg=WHITE, size=None, fg=NAVY):
    k = fade(t, t0, until)
    tput(img, pill_sprite(text, size or (34 if WIDE else 40), bg, fg), x, y, k, pop(t, t0), "label:" + text, 1.0)


def pole(img, cam, text, X, Y, Z, t, t0, until=None, bg=WHITE, lift=80, size=None):
    x, y, w = D.project(cam, X, Y, Z); k = fade(t, t0, until)
    if w < 0 or k <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.line((x, y, x, y - lift), fill=(255, 255, 255, int(235 * k)), width=5); d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=bg + (int(255 * k),), outline=(255, 255, 255, int(255 * k)), width=3)
    img.alpha_composite(lay); label(img, text, x, y - lift, t, t0, until, bg, size)


# ── 3D ──────────────────────────────────────────────────────────────────
@lru_cache(1)
def sea():
    tx = cv2.resize(cv2.imread(paths.nasa_image("bmng.jpg")), (4096, 2048), interpolation=cv2.INTER_AREA)[..., ::-1].copy()
    return D.Sea(os.path.join(S.EP_DIR, "out", "cache"), tx)


_X = np.arange(256) / 255.0
CURVE = np.clip((_X + .085 * np.sin((_X - .5) * 2 * np.pi) - .012) * 255, 0, 255).astype(np.uint8)


def paste(img, a, k=1.0, band=(150, 120), grade=True):
    if grade:                                                   # a little contrast + colour, like a camera profile
        a = cv2.LUT(a, CURVE); g = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); a = cv2.addWeighted(a, 1.20, g, -.20, 0)
    im = Image.fromarray(a).convert("RGBA")
    if k < 1:
        im.putalpha(int(255 * k))
    img.alpha_composite(im)
    if band and k > .5:
        h0, h1 = (300, 230) if WIDE else (660, 520)
        img.alpha_composite(S.shade_band(True, h0, band[0])); img.alpha_composite(S.shade_band(False, h1, band[1]), (0, H - h1))


def beach(img, cam, k=1.0, band=(150, 120), **kw):
    paste(img, sea().beach(cam, W, H, **kw), k, band)


def look(pos, tgt, fov, cx=.5, cy=.5, roll=0):
    return D.look(pos, tgt, W, H, fov, cx, cy, roll)


def bob(t):
    return .07 * math.sin(t * 1.7) + .04 * math.sin(t * 2.9 + 1)


SL = .02


def boat_at(t, L, y=14.0, x=0.0, yaw=28):
    """floats on level L, or lies tilted on the sand once the water is gone"""
    zf, zg = L - .48 + bob(t), -SL * y - .10; g = ramp(zg - zf, -.05, .35)
    return D.obj("boat", x, y, max(zf, zg), yaw=yaw, roll=lerp(3 * math.sin(t * 1.5), 10, ease(g)), pitch=lerp(2.2 * math.sin(t * 1.9 + 1), 0, g), a=t)


SHIRT = [(.72, .08, .06), (.92, .62, .05), (.04, .30, .62), (.85, .84, .80), (.10, .42, .16), (.60, .10, .35)]


def walkers(t, n, y0, dy=3.2, sp=1.25, spread=2.4, seed=1, slope=SL, x0=0.0):
    g = np.random.default_rng(seed); o = []
    for i in range(n):
        x, y = x0 + g.uniform(-spread, spread) * (1 + i * .25), y0 + i * dy + g.uniform(-1, 1) + sp * t; o.append(D.obj("person", x, y, -slope * y - .04, yaw=90 + g.uniform(-9, 9), a=t * 5.2 + i * 1.7, c1=SHIRT[i % 6], c2=(.05, .06, .13), scale=1 + g.uniform(-.06, .05)))
    return o


def stroke(img, pts, col, width, a=1.0, glow=True):
    if len(pts) < 2 or a <= 0:
        return
    m = np.zeros((H, W), np.uint8); cv2.polylines(m, [(np.clip(np.array(pts, float), -9000, 9000) * 16).round().astype(np.int32).reshape(-1, 1, 2)], False, 255, max(1, int(width)), cv2.LINE_AA, 4)
    if glow:
        g = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4), (W, H)); img.paste(Image.new("RGBA", (W, H), (4, 10, 30, 255)), (0, 0), Image.fromarray(cv2.convertScaleAbs(g, alpha=.7 * a)))
    img.paste(Image.new("RGBA", (W, H), col + (255,)), (0, 0), Image.fromarray(cv2.convertScaleAbs(m, alpha=a)))


def arrow(img, x0, y0, x1, y1, col, w=10, a=1.0):
    if a <= 0 or math.hypot(x1 - x0, y1 - y0) < 12:
        return
    an = math.atan2(y1 - y0, x1 - x0); h = w * 2.6; stroke(img, [(x0, y0), (x1, y1)], col, w, a)
    for s in (2.5, -2.5):
        stroke(img, [(x1, y1), (x1 + h * math.cos(an + s), y1 + h * math.sin(an + s))], col, w, a, False)


# ════════════════════════════════════════════════════════════════════════
#  Reel + opening
# ════════════════════════════════════════════════════════════════════════
def hook(img, t, a):
    b = beat("hook", .56) - .05; e = T(("end", "hook")) + .4
    L = keyed([(0.0, 1.55), (.45, 1.5), (1.15, .2), (2.6, -6.0), (e, -9.0)], t, lambda q: q)
    c = keyed([(0.0, (5.0, 2.0, 3.05, 0, 15.5, 1.5, 54)), (.5, (4.9, 2.2, 3.0, 0, 15.5, 1.4, 54)), (2.2, (4.3, 3.6, 2.5, .1, 15, .7, 50)), (e, (3.4, 5.0, 2.1, -1.9, 24, .9, 56))], t)
    cam = look(c[:3], c[3:6], c[6] * (1.06 if WIDE else 1.0), cy=.56 if WIDE else .585, roll=2.2 * math.sin(t * 1.3) * (1 - ramp(t, .6, 1.4)))
    beach(img, cam, level=L, slope=SL, wave=1.15, t=t * (1 + .6 * ramp(t, .3, 1.2)) + 2, wet=1.6, foam=1.15, objs=[boat_at(t, L)])
    head(img, "{y}SAMUNDAR|GAAYAB!" if not WIDE else "{y}SAMUNDAR GAAYAB!", t, -.3, b, size=112 if not WIDE else 96)
    head(img, "UPSC ne poocha:|{y}ye jagah kaunsi hai?" if not WIDE else "UPSC ne poocha: {y}ye jagah kaunsi hai?", t, b)
    sub(img, "UPSC Prelims 2017", t, b + .25, bg=YELLOW)


def sand(img, t, a):
    b = beat("sand", .52) - .08; e = T(("end", "sand")) + .3
    q = ease_out(ramp(t, b - .15, e - .75)); far = 14 + 4986 * q ** 1.7; s = .002
    L = keyed([(a - .3, .42), (b - .15, .30), (b, -.03)], t) if t < b else -s * far
    c = keyed([(a - .3, (-10, -26, 11, 0, 40, 0, 50)), (b, (-9, -20, 13, 0, 70, 0, 50)), (e, (-6, 34, 46, 0, 330, 0, 46))], t); cam = look(c[:3], c[3:6], c[6], cy=.50 if WIDE else .47)
    ppl = walkers(t - a, 5, 58, 9, 1.3, 9, 3, s, 6)
    beach(img, cam, level=L, slope=s, wave=.8, t=t + 5, wet=.5, haze=9000, objs=ppl if t > b + .3 else [])
    if t > b:
        ys = np.concatenate([np.linspace(12, 200, 30), np.geomspace(201, max(202, far), 30)]); ys = ys[ys <= max(far, 13)]
        p = [D.project(cam, 0, y, -s * y + .1) for y in ys]; p = [(x, y) for x, y, w in p if w > 1]; stroke(img, p, YELLOW, 9, ramp(t, b, b + .2))
        if p:
            S.radar(img, *p[-1], t, YELLOW, .8, 46)
        tput(img, pill_sprite(f"{far / 1000:.1f} KM", 84 if not WIDE else 72, YELLOW, NAVY), CX, SY - 5, ramp(t, b, b + .15), pop(t, b), "count", 1.0)
    head(img, "Kuch ghante pehle:|{c}LEHREIN" if not WIDE else "Kuch ghante pehle: {c}LEHREIN", t, a, b); head(img, "Ab 5 km tak|{y}SIRF RET!" if not WIDE else "Ab 5 km tak {y}SIRF RET!", t, b, size=104 if not WIDE else 90)


def where(img, t, a):
    e = T(("end", "where")) + .3; c = keyed([(a - .2, (1.6, 1.0, 1.35, 0, 20, 1.3, 50)), (e, (1.1, 3.6, 1.45, 0, 20, 1.45, 44))], t)
    p = D.obj("person", .15, 8.2, -SL * 8.2 - .04, yaw=90, a=.25, c1=SHIRT[0], c2=(.05, .06, .13)); cam = look(c[:3], c[3:6], c[6], cy=.6)
    beach(img, cam, level=-14, slope=SL, t=t, wet=2, sun=(-.35, .85, .24), clouds=.75, objs=[p])
    head(img, "Itna PAANI|{y}jaata KAHAN hai?" if not WIDE else "Itna PAANI {y}jaata KAHAN hai?", t, a, size=104 if not WIDE else 92)


def space(img, cam, sp, shell=None, sun=(-.5, -1, .5), t=0.0):
    paste(img, sea().space(cam, W, H, sp, shell, sun, t), 1.0, (120, 110), False)


MO = (3.35, .9, .55) if WIDE else (.75, .9, 3.0)              # where the Moon stands on screen: right (16:9) or above (9:16)


def earth_moon(img, t, grow, rot, zoom=0.0, both=True):
    d = 7.0 if WIDE else 9.4; tg = (1.45, 0, .2) if WIDE else (.25, 0, 1.0)
    cam = look((tg[0] - .8 + .5 * zoom, -d + zoom, tg[2] + .7), tg, 46 if WIDE else 41, cy=.53 if WIDE else .52)
    space(img, cam, [D.sph("earth", 0, 0, 0, 1, rot=rot, tilt=16), D.sph("moon", *MO, .36, rot=40, glow=(.05, .06, .09))], (lerp(1.05, 1.46, grow), lerp(1.05, 1.06, grow), 1.0, D.unit(MO)), t=t)
    return cam


def pull(img, cam, t, k):
    """gravity: dashes running from the Earth's water to the Moon"""
    u = D.unit(MO); n = float(np.linalg.norm(MO))
    for i in range(7):
        q = (t * .55 + i / 7) % 1; p0, p1 = u * lerp(1.55, n - .5, q), u * lerp(1.55, n - .5, min(1, q + .07)); a = D.project(cam, *p0); b = D.project(cam, *p1); stroke(img, [a[:2], b[:2]], CYAN, 8, k * math.sin(math.pi * q), False)


def moon_s(img, t, a):
    g = spring((t - a - .7) / .9); cam = earth_moon(img, t, g, -182 + 9 * (t - a), .5 * ramp(t, a, a + 3)); pull(img, cam, t, ramp(t, a + .5, a + .8))
    head(img, "{y}CHAAND{/} ki|GRAVITY!" if not WIDE else "{y}CHAAND{/} ki GRAVITY!", t, a, size=104 if not WIDE else 92); sub(img, "Samundar upar-neeche hota hai", t, a + 1.3, bg=CYAN)


BD = 13.0


def two_beaches(img, t, t0, t1, lab, move=1.0):
    """same small fall of the sea: a steep beach and a flat one, one above the other (cut-away)"""
    fall = 1.0 * ease(ramp(t, t0, t1)); s1, s2 = .46, .074; zA, zB = (5.0, -3.0) if not WIDE else (2.9, -2.5); yaw = lerp(-.5, .5, ramp(t, lab - 1, lab + 6)) * move
    cam = look((19 if not WIDE else 21, 1.2 + 5 * yaw, 7.6), (0, BD / 2 + (.2 if not WIDE else 0), .1 if not WIDE else -.5), 47 if not WIDE else 34, cy=.50 if not WIDE else .52)
    a = sea().blocks(cam, W, H, [(-2.4, 2.4, BD, s1, zA, zA - 5.4 if not WIDE else zA - 4.0, zA - .05 - fall), (-2.4, 2.4, BD, s2, zB, zB - (3.2 if not WIDE else 1.9), zB - .02 - fall * .93)], t); paste(img, a, 1.0, (120, 110), False)
    for z, s, l0, tx, col in ((zA, s1, .05, "NORMAL BEACH", WHITE), (zB, s2, .02, "YE BEACH", YELLOW)):
        y0, y1 = l0 / s, min(BD, (l0 + fall) / s); p0, p1 = D.project(cam, 2.45, y0, z - s * y0 + .35), D.project(cam, 2.45, y1, z - s * y1 + .35)
        arrow(img, p0[0], p0[1], p1[0], p1[1], RED if col == WHITE else YELLOW, 10, ramp(t, t0 + .15, t0 + .4))
        c = D.project(cam, 2.4, BD * .5, z - (3.2 if not WIDE else 1.9)) if s == s2 else D.project(cam, 0, BD * .5, z); label(img, tx, c[0], c[1] + ((-95 if not WIDE else -78) if s == s1 else (70 if not WIDE else 52)), t, lab, bg=col)


def flat_s(img, t, a):
    b = beat("flat_s", .52); two_beaches(img, t, b - .25, b + 1.1, a + .1)
    head(img, "Zameen itni|{y}FLAT!" if not WIDE else "Zameen itni {y}FLAT!", t, a, b, size=104 if not WIDE else 92); head(img, "Paani {y}DOOR|bhaag jaata hai!" if not WIDE else "Paani {y}DOOR{/} bhaag jaata hai!", t, b)


def twice(img, t, a):
    b = beat("twice", .55); e = T(("end", "twice")) + .25; q = ramp(t, a - .15, e); L = lerp(-2.2, 1.35, .5 + .5 * math.cos(q * 4 * math.pi + .2)); an = math.pi * lerp(.12, .88, (q * 2) % 1)
    sun = (-math.cos(an), .55, .12 + .8 * math.sin(an)); cam = look((5, 1.2, 2.95), (0, 15, 1.5), 55, cy=.57)
    beach(img, cam, level=L, slope=SL, wave=.8, t=t * 2.5, wet=1.4, sun=sun, clouds=.8, objs=[boat_at(t, L)])
    head(img, "Din mein {y}2 BAAR|GAAYAB" if not WIDE else "Din mein {y}2 BAAR{/} gaayab", t, a, b, size=100 if not WIDE else 90); head(img, "Aur {c}2 BAAR|WAPAS!" if not WIDE else "Aur {c}2 BAAR{/} wapas!", t, b, size=100 if not WIDE else 90)


@lru_cache(2)
def options_card():
    w, h = 900, 720; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((30 + w / 2 - 250, 62, 30 + w / 2 + 250, 138), 38, fill=ORANGE); d.text((30 + w / 2, 100), "UPSC PRELIMS 2017", font=mk.MONT(42, 900), anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 204), "Ye jagah kaunsi hai?", font=mk.MONT(60, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(("Bhavnagar", "Bheemunipatnam", "Chandipur", "Nagapattinam")):
        y = 276 + i * 114; d.rounded_rectangle((78, y, w - 18, y + 94), 47, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 160, y + 82), fill=NAVY); d.text((125, y + 47), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((192, y + 47), o, font=mk.MONT(50, 850), anchor="lm", fill=NAVY)
    return s


def ask_s(img, t, a):
    L = keyed([(a - .2, -3.0), (S.CUT.dur - 1.3, -2.2), (S.CUT.dur, 1.55)], t); cam = look((5.0, 2.0, 3.05), (0, 15.5, 1.5), 54, cy=.585)
    beach(img, cam, level=L, slope=SL, wave=1.15, t=t + 2, wet=1.6, objs=[boat_at(t, L)], band=(180, 150))
    head(img, "To {y}JAWAB{/} kya hai?", t, a); tput(img, options_card(), CX, 960, ramp(t, a, a + .2), pop(t, a), "options", 1.0); sub(img, "Comment your answer!", t, beat("ask_s", .5), bg=YELLOW, size=56)


# ════════════════════════════════════════════════════════════════════════
#  YouTube
# ════════════════════════════════════════════════════════════════════════
def crab_shot(img, t, a, dist=2.5, sun=(-.55, .6, .42), extra=(), yaw0=-150, rate=16, hgt=1.15, band=(150, 120), cx=.5, night=0, tz=.10, scale=1.0, moving=True):
    an = math.radians(yaw0 + rate * (t - a)); cam = look((dist * math.sin(an), dist * math.cos(an) * -1, hgt), (0, 0, tz), 46 if WIDE else 52, cx=cx, cy=.56 if WIDE else .55)
    beach(img, cam, band=band, level=-9, slope=.01, t=t, wet=2, sun=sun, night=night, objs=[D.obj("crab", .06 * (t - a) if moving else 0, 0, -.03, yaw=0, a=t * 2.2, scale=scale)] + list(extra)); return cam


def tease1(img, t, a):
    b = beat("tease1", .34); c = beat("tease1", .72); crab_shot(img, t, a, 2.0, (-.7, .35, .16), hgt=.62, yaw0=120, rate=14)
    head(img, "Yahan ek {y}JAANWAR{/} milta hai…", t, a, b); head(img, "{y}DINOSAUR{/} se bhi purana!", t, b, c); head(img, "Aur khoon… {c}NEELA!", t, c, size=100 if WIDE else 110); sub(img, "Kaun hai ye? Video mein aage…", t, c + .5)


def pad(t):
    return D.obj("missile", 0, 0, 4.6, scale=2.45, c1=(.78, .08, .05), c2=(.95, .45, .05))


def tease2(img, t, a):
    b = beat("tease2", .50); c = beat("tease2", .60)
    q = ramp(t, a - .2, b); cam = look((8.5 - 3 * q, -13, 1.6), (0, 3, 5.0), 56, cy=.55)
    if t < b:
        beach(img, cam, level=-.2, slope=SL, wave=.8, t=t, wet=1, objs=[pad(t)])
    else:
        beach(img, look((1.4, 2 + .5 * (t - b), 1.5), (0, 20, 1.4), 50, cy=.6), level=-14, slope=SL, t=t, wet=2, sun=(-.35, .85, .24), objs=[])
    head(img, "Paas mein: {o}MISSILE TEST{/} ki jagah!", t, a, b); head(img, "Par pehle… samundar {y}JAATA KAHAN{/} hai?", t, b + .02)


def V2(lon, lat, wide, tall, pitch=80, yaw=0):
    return (lon, lat, wide if WIDE else tall, pitch, yaw)


INDIA_V = V2(82, 22.5, 42, 31, 84)


def mapv(img, t, keys):
    if t <= keys[0][0]:
        a = b = keys[0][1]; q = 0
    elif t >= keys[-1][0]:
        a = b = keys[-1][1]; q = 0
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= t); (ta, a), (tb, b) = keys[i], keys[i + 1]; q = ease((t - ta) / (tb - ta))
    qp = 1 - (1 - q) ** 3 if b[2] < a[2] * .5 else q
    gc = (lerp(a[0], b[0], qp), lerp(a[1], b[1], qp), math.exp(lerp(math.log(S.view_dist(a[2])), math.log(S.view_dist(b[2])), q)), lerp(a[3], b[3], q), lerp(a[4], b[4], q))
    g, cam, lv = S.ground_for(gc); g = g.convert("RGBA"); g.alpha_composite(S.vignette()); S.bands(g); img.paste(g, (0, 0)); return (lambda lo, la: S.gscreen(cam, lv, lo, la)), cam, lv


def place(img, t, a):
    b = beat("place", .30); e = T(("end", "place")) + .3
    scr, cam, lv = mapv(img, t, [(a - .2, INDIA_V), (a + .5, INDIA_V), (b + 1.3, V2(86.4, 21.0, 8.5, 5.5, 72)), (e, V2(86.7, 21.2, 7.4, 4.8, 70))])
    S.gfill(img, cam, lv, S.state_geom("Odisha"), ORANGE, .55 * ramp(t, b - .2, b + .2)); x, y, _ = scr(*CHAND); S.radar(img, x, y, t, RED, 1.0, 120); mk.put_pin(img, x, y, 1, RED, t, a + .1)
    label(img, "BALASORE, ODISHA", x, y + 74, t, b + .5, bg=ORANGE); x2, y2, _ = scr(88.6, 20.3); label(img, "BAY OF BENGAL", x2, y2, t, beat("place", .62), bg=(120, 200, 255)); head(img, "Ye hai {y}CHANDIPUR!", t, a, size=104)


def floor_(img, t, a):
    b = beat("floor", .56); e = T(("end", "floor")) + .3; c = keyed([(a - .2, (2.8, -3, 2.3, 0, 22, 1.2, 50)), (e, (1.2, 3, 1.55, 0, 22, 1.5, 46))], t)
    beach(img, look(c[:3], c[3:6], c[6], cy=.58), level=-16, slope=SL, t=t, wet=2, sun=(-.4, .8, .30), clouds=.75, objs=walkers(t - a, 6, 6.5, 3.4, 1.0, 2.6, 4))
    head(img, "Low tide: paani {y}5 km tak PEECHE", t, a, b); head(img, "Samundar ke {y}FLOOR{/} par chalo!", t, b)


def hide(img, t, a):
    e = T(("end", "hide")) + .5; q = (t - a) / (e - a); L = lerp(-1.6, 1.4, .5 + .5 * math.cos(q * 4 * math.pi)); cam = look((5, 1.2, 2.95), (0, 15, 1.5), 52, cy=.57)
    beach(img, cam, level=L, slope=SL, wave=.9, t=t * 2, wet=1.5, objs=[boat_at(t, L)]); head(img, "{y}HIDE & SEEK{/} BEACH!", t, beat("hide", .38), size=110)


def sky_(img, t, a):
    b = beat("sky", .38); c = beat("sky", .62); d = beat("sky", .86); q = ease(ramp(t, b, d + .1)); cam = look((5, -5, 2.0), (0, 12, 2 + 12.6 * q), lerp(56, 40, q), cy=.55)
    beach(img, cam, level=-.35, slope=SL, wave=.7, t=t, wet=2, night=ramp(t, a - .1, b), moon=(-.32, 1, .74, 5.2 + 2.0 * q), sun=(.2, -1, .55), objs=[boat_at(t, -2.5, 16, -3)])
    head(img, "Paani jaata {y}KAHAN{/} hai?", t, a, b); head(img, "Jawab zameen par nahi…", t, b, c); head(img, "{y}AASMAAN{/} mein hai!", t, c, d - .02); head(img, "{y}CHAAND!", t, d, size=130)


def bulge(img, t, a):
    b = beat("bulge", .52); g = .35 * spring((t - a - .4) / .8) + .65 * spring((t - b) / .9); cam = earth_moon(img, t, g, -182 + 8 * (t - a)); pull(img, cam, t, ramp(t, a + .3, a + .6)); u = D.unit(MO)
    m = D.project(cam, *MO); label(img, "CHAAND", m[0], m[1] + 118, t, a + .2, bg=YELLOW)
    for s, n_, dy in ((1, "BULGE 1", 118), (-1, "BULGE 2", 118)):
        p = D.project(cam, *(u * 1.40 * s)); label(img, n_, p[0] + (0 if s > 0 else -20), p[1] - 135, t, b + .3 + (.35 if s < 0 else 0), bg=CYAN)
    head(img, "Chaand ki gravity {c}KHEENCHTI{/} hai", t, a, b); head(img, "Paani ke {c}2 BULGE", t, b)


def spin(img, t, a):
    """seen from above the North Pole: a red pin rides with the Earth in and out of the two bulges"""
    b, c = beat("spin", .24), beat("spin", .62); e = T(("end", "spin")) + .3; u = (1, 0, 0)
    ph = keyed([(a - .2, 75.0), (b, 28.0), (b + .5, 4.0), (c - .15, -8.0), (c + .45, -86.0), (e, -98.0)], t); ph = -ph                        # degrees from the Moon's direction
    cam = look((.55, -2.4, 6.6), (.55, 0, 0), 40 if WIDE else 58, cy=.55); space(img, cam, [D.sph("earth", 0, 0, 0, 1, rot=ph - 87 + 180, tilt=0), D.sph("moon", 3.1, 0, 0, .30, rot=40)] , (1.44, 1.05, 1.0, u), (-.3, -1, 1.2), t)
    r = math.radians(ph); hgt = lerp(1.05, 1.42, math.cos(r) ** 2); p0, p1 = D.project(cam, .93 * math.cos(r), .93 * math.sin(r), .36), D.project(cam, (hgt + .16) * math.cos(r), (hgt + .16) * math.sin(r), .36)
    stroke(img, [p0[:2], p1[:2]], RED, 9); ImageDraw.Draw(img).ellipse((p1[0] - 17, p1[1] - 17, p1[0] + 17, p1[1] + 17), fill=RED, outline=WHITE, width=5)
    m = D.project(cam, 3.1, 0, 0); label(img, "CHAAND", m[0], m[1] + 105, t, a, bg=YELLOW)
    head(img, "{y}EARTH{/} ghoomti hai…", t, a, b); head(img, "Bulge mein: {c}HIGH TIDE", t, b, c); head(img, "Bulge ke bahar: {y}LOW TIDE", t, c); sub(img, "Red pin = beach", t, a + .3)


@lru_cache(1)
def clock_face():
    n = 1040; s = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.ellipse((26, 40, n - 14, n), fill=(0, 0, 0, 150)); s = s.filter(ImageFilter.GaussianBlur(12)); d = ImageDraw.Draw(s); d.ellipse((20, 20, n - 20, n - 20), fill=(252, 253, 255), outline=ORANGE, width=34)
    for i in range(60):
        an = math.radians(i * 6); r0 = 392 if i % 5 == 0 else 420; d.line([(n / 2 + math.sin(an) * r, n / 2 - math.cos(an) * r) for r in (r0, 446)], fill=NAVY, width=14 if i % 5 == 0 else 5)
    for i in range(1, 13):
        an = math.radians(i * 30); d.text((n / 2 + math.sin(an) * 338, n / 2 - math.cos(an) * 338), str(i), font=mk.MONT(74, 900), anchor="mm", fill=NAVY)
    return s


def clock(img, hours, x, y, size, k=1.0, arc=None):
    s = clock_face().copy(); d = ImageDraw.Draw(s); c = 520
    if arc and arc[1] > arc[0]:
        lay = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).pieslice((c - 296, c - 296, c + 296, c + 296), arc[0] * 30 - 90, arc[1] * 30 - 90, fill=(90, 190, 255, 130)); s.alpha_composite(lay); d = ImageDraw.Draw(s)
    for an, L, w_, col in ((hours * 30, 220, 26, NAVY), (hours * 360, 320, 16, RED)):
        an = math.radians(an); d.line((c, c, c + math.sin(an) * L, c - math.cos(an) * L), fill=col, width=w_)
    d.ellipse((c - 24, c - 24, c + 24, c + 24), fill=NAVY); tput(img, s, x, y, k, size / 1040, "clock")


def six(img, t, a):
    e = T(("end", "six")); q = ease(ramp(t, a + .1, e - .5)); L = lerp(1.35, -1.6, q); cam = look((5, 1.2, 2.95), (0 if WIDE else 0, 15, 1.5), 54, cx=.30 if WIDE else .5, cy=.57 if WIDE else .74)
    beach(img, cam, level=L, slope=SL, wave=.9, t=t * 1.6, wet=1.5, objs=[boat_at(t, L)]); h = 6.208 * q; x, y = (1420, 540) if WIDE else (CX, 850); clock(img, 12 + h, x, y, 560 if WIDE else 600, ramp(t, a - .1, a + .1), (0, h))
    head(img, "{c}HIGH{/} se {y}LOW TIDE", t, a, x=640 if WIDE else None, mw=800); m = int(round(h * 60)); sub(img, f"{m // 60} ghante {m % 60:02d} minute", t, a + .3, bg=YELLOW, x=560 if WIDE else None)


def late(img, t, a):
    b = beat("late", .52); c = beat("late", .66); cam = look((4, -4, 3.4), (0, 14, 1.0), 54, cy=.55); beach(img, cam, level=-.1, slope=SL, wave=.8, t=t, wet=1, objs=[boat_at(t, -.1, 18, -4)], band=(190, 170))
    for i, (dn, tm) in enumerate((("AAJ", "6:00 AM"), ("KAL", "6:50 AM"), ("PARSO", "7:40 AM"))):
        r = a + .35 + i * .55; k = fade(t, r); x, y = (CX + (i - 1) * 520, 560) if WIDE else (CX, 760 + i * 250); tput(img, day_card(dn, tm), x, y, k, pop(t, r), "day" + dn, 1.0)
    head(img, "High tide roz {y}50 MINUTE LATE!", t, b, size=80 if WIDE else 88); head(img, "Tide ka time {y}ROZ BADALTA{/} hai", t, a, b); sub(img, "Kyunki Chaand bhi aage badh jaata hai", t, c + .35, y=880 if WIDE else 1545)


@lru_cache(4)
def day_card(a, b):
    w, h = 440, 210; s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((20, 26, 20 + w, 26 + h), 36, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(9)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 14, 20 + w, 14 + h), 36, fill=(252, 253, 255), outline=ORANGE, width=8); d.text((20 + w / 2, 66), a, font=mk.MONT(42, 900), anchor="mm", fill=(214, 96, 10)); d.text((20 + w / 2, 152), b, font=mk.MONT(82, 900), anchor="mm", fill=NAVY); return s


def why(img, t, a):
    c = keyed([(a - .2, (-14, -10, 7, 6, 30, 0, 52)), (a + 2.6, (-8, -8, 5.5, 4, 30, 0, 50))], t); beach(img, look(c[:3], c[3:6], c[6], cy=.52), level=.0, slope=.07, wave=1.3, t=t, wet=.4, foam=1.3, objs=[]); head(img, "Har beach par aisa|{y}KYUN NAHI{/} hota?" if not WIDE else "Har beach par aisa {y}KYUN NAHI{/} hota?", t, a, size=96)


def dishes(img, t, gl, pl, zoom=0.0, look_at=0.0):
    x = look_at; cam = look((x * .8, -5.5 + zoom, 2.55), (x, 0, .42), 44 if WIDE else 58, cy=.55)
    beach(img, cam, level=-12, slope=.01, t=t, wet=-50, objs=[D.obj("glass", -1.25 if WIDE else -1.0, 0, -.02, a=gl), D.obj("plate", 1.45 if WIDE else 1.0, .15, -.02, a=pl, scale=1.0 if WIDE else .72)], pools=0); return cam


def glass(img, t, a):
    b = beat("glass", .52); q = ease(ramp(t, b + .1, b + 1.3)); cam = dishes(img, t, lerp(1.25, 1.02, q), lerp(.30, .235, q), .5 * ramp(t, a, a + 4)); s = 1.0 if WIDE else .72
    pole(img, cam, "GLASS", -1.25 if WIDE else -1.0, 0, 1.52, t, a + .1, lift=62); pole(img, cam, "PLATE", 1.45 if WIDE else 1.0, .15, .40 * s, t, a + .45, bg=YELLOW, lift=150 if WIDE else 190)
    head(img, "Ek {c}GLASS{/}, ek {y}PLATE", t, a, b); head(img, "Dono se thoda {c}PAANI{/} nikalo", t, b)


def plate(img, t, a):
    b = beat("plate", .42); q = ease(ramp(t, a, a + 1.0)); q2 = ease(ramp(t, b, b + 1.5)); m = ease(ramp(t, b - .3, b + .5)); cam = dishes(img, t, lerp(1.02, .80, q), lerp(.235, .115, q2), .5 + 1.0 * m, .55 * m)
    head(img, "Glass: paani bas {c}NEECHE{/} jaata hai", t, a, b); head(img, "Plate: {y}KINARA SOOKH{/} jaata hai!", t, b)


def flat(img, t, a):
    b = beat("flat", .34); c = beat("flat", .72); two_beaches(img, t, b + .1, c + .5, a + .15); head(img, "Chandipur wahi {y}PLATE{/} hai", t, a, b); head(img, "Paani thoda {c}NEECHE{/}…", t, b, c); head(img, "Samundar {y}KILOMETRE DOOR!", t, c)


@lru_cache(2)
def moon_disc(full):
    n = 560; cam = D.look((0, -10, 0), (0, 0, 0), n, n, 13.2); a = sea().space(cam, n, n, [D.sph("moon", 0, 0, 0, 1, rot=40)], None, (0, -1, .1) if full else (.35, 1, .12), 0, 3); y, x = np.mgrid[0:n, 0:n] - n / 2; r = np.hypot(x, y) / (n / 2)
    R = 1 / (10 * math.tan(math.radians(6.6))); m = np.clip((R + .004 - r) / .010, 0, 1); return Image.fromarray(np.dstack([a, (m * 255).astype(np.uint8)]).astype(np.uint8), "RGBA")


def starbg(img, t, y=9.0):
    space(img, look((0, -8, 1), (0, 0, 1.0), 50), [], None, t=t)


def when(img, t, a):
    b = beat("when", .56); c = beat("when", .80); starbg(img, t); r = 1.0 if WIDE else .86
    for i, (f, n_, x, y, t0) in enumerate(((True, "PURNIMA · Full Moon", 560 if WIDE else CX, 520 if WIDE else 800, b), (False, "AMAVASYA · New Moon", 1360 if WIDE else CX, 520 if WIDE else 1330, c))):
        k = fade(t, t0 if i else a - .1); d = ImageDraw.Draw(img); q = pop(t, t0) * .82 * r
        if not f:
            d.ellipse((x - 158 * r, y - 158 * r, x + 158 * r, y + 158 * r), outline=(120, 135, 175, int(200 * k)), width=3)
        put(img, moon_disc(f), x, y, k, q); label(img, n_, x, y + 290 * r, t, t0, bg=YELLOW if f else (190, 200, 225))
    head(img, "Sabse {y}BADI TIDE{/} kab?", t, a)


def row(img, t, quad, k_short=1.0):
    """Sun – Earth – Moon: in one line (spring tide) or at 90° (neap tide)"""
    tall = not WIDE; ax = (0, 0, 1) if tall else (1, 0, 0); s = -4.5 if WIDE else -4.3; mo = 3.1; q = ease(quad)
    an = q * math.pi / 2; M = (mo * math.cos(an), 0, mo * .72 * math.sin(an)) if not tall else (mo * .62 * math.sin(an), 0, mo * math.cos(an)); Sx = tuple(v * s for v in ax)
    cam = look((-.7 if WIDE else 0, -13.5 if WIDE else -15, .55 if WIDE else -.6), (-.7 if WIDE else 0, 0, .35 if WIDE else -.6), 34 if WIDE else 35, cy=.55 if WIDE else .53)
    space(img, cam, [D.sph("earth", 0, 0, 0, .86, rot=-182 + t * 5, tilt=16), D.sph("moon", *M, .30, rot=40, glow=(.05, .06, .09)), D.sph("sun", *Sx, 1.15, glow=(1.1, .55, .12))], (lerp(1.42, 1.13, q), lerp(.93, .97, q), 1.0, ax if q < .5 else D.unit(M)), tuple(np.array(Sx) + (0, -2.6, .5)), t); return cam, M, Sx


def tags3(img, cam, M, Sx, t, t0):
    for n_, p, dy, bg in (("SUN", Sx, 205 if WIDE else 178, YELLOW), ("EARTH", (0, 0, 0), 225 if WIDE else 0, CYAN), ("MOON", M, 92 if WIDE else 86, WHITE)):
        x, y, _ = D.project(cam, *p); x, y = (x + 250, y) if n_ == "EARTH" and not WIDE else (x, y + dy); label(img, n_, x, y, t, t0, bg=bg)


def spring_(img, t, a):
    b = beat("spring", .64); cam, M, Sx = row(img, t, 0.0); k = ramp(t, a + .3, a + .9); p0, p1 = D.project(cam, *Sx), D.project(cam, *M); stroke(img, [p0[:2], (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k))], YELLOW, 6, .55 * min(1, k * 4)); tags3(img, cam, M, Sx, t, a + .2)
    head(img, "Teeno {y}EK LINE{/} mein!", t, a, b); head(img, "= {y}SPRING TIDE", t, b, size=112)


def trap(img, t, a):
    b = beat("trap", .72); row(img, t, 0.0); img.alpha_composite(Image.new("RGBA", (W, H), (4, 10, 32, 150)))
    tput(img, S.x_stamp("Spring season"), CX, 540 if WIDE else 900, fade(t, a + .7), pop(t, a + .7) * 1.25, "x", 1.25); head(img, "Naam {y}SPRING{/}… par season se link nahi", t, a, b, size=80); head(img, "Exam ka favourite {r}TRAP!", t, b, size=100)


def neap(img, t, a):
    b = beat("neap", .70); cam, M, Sx = row(img, t, ramp(t, a, a + 1.1)); o = D.project(cam, 0, 0, 0); p0, p1 = D.project(cam, *Sx), D.project(cam, *M); k = ramp(t, a + 1.0, a + 1.3)
    stroke(img, [p0[:2], o[:2]], YELLOW, 6, .5 * k); stroke(img, [o[:2], p1[:2]], WHITE, 6, .5 * k); tags3(img, cam, M, Sx, t, a - .3); x, y = (o[0] - 265, o[1] - 190) if WIDE else (o[0] + 262, o[1] + 215); label(img, "90°", x, y, t, a + 1.1, bg=YELLOW, size=52)
    head(img, "Sun aur Moon: {y}90 DEGREE", t, a, b); head(img, "= {c}NEAP TIDE{/} (sabse kamzor)", t, b)


def khambhat(img, t, a):
    b = beat("khambhat", .55); e = T(("end", "khambhat")) + .3; scr, cam, lv = mapv(img, t, [(a - .2, INDIA_V), (a + .2, INDIA_V), (b + .7, V2(72.3, 21.4, 7.6, 4.8, 72)), (e, V2(72.3, 21.5, 6.8, 4.4, 70))]); x, y, _ = scr(*KHAM)
    S.radar(img, x, y, t, CYAN, .9, 150); mk.put_pin(img, x, y, 1, RED, t, a + .2); label(img, "GULF OF KHAMBHAT, GUJARAT", x, y + 84, t, b, bg=CYAN); head(img, "India ki {y}SABSE OONCHI{/} tides", t, a)


@lru_cache(1)
def building():
    w, fh = 420, 118; s = Image.new("RGBA", (w + 80, fh * 5 + 90), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rectangle((40, 60, 40 + w, 60 + fh * 5), fill=(222, 206, 178)); d.rectangle((40 + w - 60, 60, 40 + w, 60 + fh * 5), fill=(188, 170, 142)); d.rectangle((24, 38, 56 + w, 66), fill=(150, 78, 52))
    for i in range(5):
        y = 60 + i * fh; d.rectangle((40, y + fh - 8, 40 + w, y + fh), fill=(166, 146, 118))
        for j in range(3):
            x = 72 + j * 112; d.rectangle((x, y + 26, x + 74, y + 92), fill=(48, 82, 120), outline=(250, 246, 236), width=6); d.line((x + 37, y + 26, x + 37, y + 92), fill=(250, 246, 236), width=4); d.polygon(((x + 6, y + 32), (x + 28, y + 32), (x + 6, y + 60)), fill=(120, 168, 206))
    return s


def fundy(img, t, a):
    b = beat("fundy", .45); c = beat("fundy", .72); beach(img, look((0, -14, 3), (0, 20, 3), 50, cy=.62), level=-.2, slope=.03, wave=.8, t=t, wet=1, band=(170, 150))
    base, x, sc = (985, 1180, 1.06) if WIDE else (1440, 620, 1.22); bl = building(); h5 = 118 * 5 * sc; k = fade(t, a - .1); put(img, bl, x, base - bl.height * sc / 2 + 26 * sc, k, sc); m = 16 * ease(ramp(t, a + .5, c - .2)); wy = base - h5 * m / 16
    p = [(0, H)] + [(u, wy + 7 * math.sin(u * .018 + t * 3) + 4 * math.sin(u * .043 - t * 4)) for u in range(0, W + 12, 12)] + [(W, H)]; lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.polygon(p, fill=(18, 112, 170, 188)); d.line(p[1:-1], fill=(225, 246, 255, 255), width=7); img.alpha_composite(lay)
    gx = x - (330 if WIDE else 330) * (1 if WIDE else 1.0); d = ImageDraw.Draw(img); d.line((gx, base, gx, base - h5), fill=(255, 255, 255), width=8)
    for i in range(5):
        yy = base - h5 * i / 4; d.line((gx - 18, yy, gx + 18, yy), fill=(255, 255, 255), width=6)
    tput(img, pill_sprite(f"{m:.0f} m", 60 if WIDE else 58, YELLOW, NAVY), gx - 135 if WIDE else gx - 60, wy - 62, k, 1.0, "gauge"); head(img, "Duniya mein: {y}BAY OF FUNDY{/}, Canada", t, a, c, size=80); head(img, "= {y}5 FLOOR{/} ki building!", t, c, size=100)


def crab(img, t, a):
    b = beat("crab", .58); crab_shot(img, t, a, 2.3, yaw0=-165, rate=22); head(img, "Wo {y}JAANWAR{/} yaad hai?", t, a, b); head(img, "{y}HORSESHOE CRAB!", t, b, size=112)


def old(img, t, a):
    b, c = beat("old", .32), beat("old", .68); crab_shot(img, t, a, 2.6, yaw0=-120, rate=6, hgt=1.3, band=(200, 190), tz=.45 if WIDE else .30)
    x0, x1 = (260, 1660) if WIDE else (110, 970); X = lambda ma: lerp(x1, x0, ma / 450); y1, y2 = (720, 850) if WIDE else (1270, 1430); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.rounded_rectangle((x0 - 60, y1 - 86, x1 + 60, y2 + 76), 40, fill=(8, 18, 48, 215))          # noqa: E731
    q = ease(ramp(t, a + .2, b + .2)); d.rounded_rectangle((x0, y1 - 2, x0 + (x1 - x0) * q + 4, y1 + 38), 20, fill=ORANGE); r = ease(ramp(t, b, b + .8)); r and d.rounded_rectangle((X(230), y2 - 2, lerp(X(230), X(66), r) + 4, y2 + 38), 20, fill=(120, 210, 140)); img.alpha_composite(lay)
    f = 30 if WIDE else 34; tput(img, rich_sprite("{o}HORSESHOE CRAB{/} · 45 crore saal", f, 850, 5), (x0 + x1) / 2, y1 - 38, ramp(t, a, a + .2), 1.0, "bar1"); tput(img, rich_sprite("{g}DINOSAURS", f, 850, 5), X(148), y2 - 34, ramp(t, b, b + .2), 1.0, "bar2")
    if t > c:
        S.radar(img, x1, y1 + 18, t, YELLOW, .8, 60)
    head(img, "{y}45 CRORE{/} saal purana!", t, a, b, size=104); head(img, "Dinosaurs aaye… {r}KHATAM!", t, b, c); head(img, "Ye {y}AAJ BHI ZINDA{/} hai!", t, c, size=104)


def blood(img, t, a):
    b = beat("blood", .30); q = ease(ramp(t, a + .1, a + 1.4)); g = D.obj("glass", 1.22, .35, -.03, a=lerp(.06, 1.15, q), scale=.46); cam = crab_shot(img, t, a, 2.9, extra=[g], yaw0=-172, rate=5, hgt=1.05, moving=False, cx=.52); pole(img, cam, "NEELA KHOON", 1.22, .35, .71, t, a + .5, bg=CYAN, lift=70)
    head(img, "Iska {c}NEELA KHOON", t, a, b, size=104); head(img, "Vaccine aur injection ka {y}SAFETY TEST", t, b, size=80)


def species(img, t, a):
    b, c = beat("species", .34), beat("species", .70); cam = look((-.5 + .12 * (t - a), -4.0, 2.0), (0, .3, .15), 44 if WIDE else 56, cy=.55); s2 = .74
    beach(img, cam, level=-9, slope=.01, t=t, wet=2, sun=(-.5, .5, .5), objs=[D.obj("crab", -1.05 if WIDE else -.62, 0 if WIDE else 1.0, -.03, yaw=70, a=t * 2), D.obj("crab", 1.15 if WIDE else .55, 0 if WIDE else -.6, -.03, yaw=115, a=t * 2 + 1, scale=s2)])
    pole(img, cam, "COASTAL", -1.05 if WIDE else -.62, 0 if WIDE else 1.0, .42, t, a + .3, lift=95); pole(img, cam, "MANGROVE", 1.15 if WIDE else .55, 0 if WIDE else -.6, .32, t, a + .7, bg=YELLOW, lift=95)
    head(img, "India mein {y}2 SPECIES", t, a, b); head(img, "Dono {o}ODISHA{/} mein!", t, b, c); head(img, "Par sankhya {r}GHAT RAHI{/} hai", t, c); sub(img, "Schedule II, Wild Life (Protection) Act", t, c + .3)


def itr(img, t, a):
    b = beat("itr", .42); q = ramp(t, a - .2, a + 4); cam = look((-9 + 5 * q, -12, 1.4 + .8 * q), (0, 3, 5.0), 56, cy=.55); beach(img, cam, level=-.2, slope=SL, wave=.8, t=t, wet=1, sun=(-.5, .6, .35), objs=[pad(t)]); head(img, "Chandipur mein hi: {o}DRDO", t, a, b); head(img, "{y}INTEGRATED TEST RANGE", t, b)


def kalam(img, t, a):
    b, c = beat("kalam", .28), beat("kalam", .66); e = T(("end", "kalam")) + .3; scr, cam, lv = mapv(img, t, [(a - .2, V2(86.9, 21.2, 5.6, 3.6, 72)), (b + .6, V2(87.0, 21.0, 3.6, 2.4, 68)), (e, V2(87.0, 21.0, 3.4, 2.3, 66))])
    for (lo, la), col, t0 in ((CHAND, ORANGE, a), (KALAM, RED, b)):
        x, y, _ = scr(lo, la)
        if t > t0 - .1:
            S.radar(img, x, y, t, col, 1.0, 90); mk.put_pin(img, x, y, 1, col, t, t0)
    x, y, _ = scr(*CHAND); label(img, "CHANDIPUR", x, y + 62, t, a, bg=ORANGE); x, y, _ = scr(*KALAM); label(img, "ABDUL KALAM ISLAND", x, y + 62, t, b, bg=YELLOW); label(img, "Purana naam: WHEELER ISLAND", x, y + (142 if WIDE else 152), t, c, bg=WHITE); head(img, "Range ka {y}DOOSRA HISSA", t, a, b); head(img, "{y}ABDUL KALAM ISLAND", t, b)


@lru_cache(4)
def puff(k):
    n = 256; y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1; r = np.hypot(x, y); g = np.random.default_rng(k); ns = cv2.resize(g.random((9, 9)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); a = np.clip(1.15 - r * (1.05 + .5 * ns), 0, 1) ** 1.4; l = np.clip(.72 + .28 * (-x * .5 - y * .7) + .12 * ns, 0, 1); return Image.fromarray(np.dstack([l * 255, l * 250, l * 243, a * 235]).clip(0, 255).astype(np.uint8), "RGBA")


def shakti(img, t, a):
    b, c = beat("shakti", .28), beat("shakti", .74); t0 = b - .1; q = max(0.0, t - t0); z = 4.6 + 1.2 * q ** 2.1; cam = look((10, -19, 1.8), (0, 4, 6.0 + min(z - 4.6, 40) * .72), 58, cy=.56); m = D.obj("missile", 0, 0, z, scale=2.45, c1=(.78, .08, .05), c2=(.95, .45, .05), roll=0)
    beach(img, cam, level=-.2, slope=SL, wave=.8, t=t, wet=1, sun=(-.6, .5, .45), objs=[m])
    if q > 0:
        g = np.random.default_rng(6); nz = D.project(cam, 0, 0, z - 4.75)
        for i in range(90):
            tb = i * .034
            if tb > q:
                break
            age = q - tb; zb = 4.6 + 1.2 * tb ** 2.1 - 4.9; gx, gy = g.normal(0, 1, 2); gr = max(0, 1 - zb / 6); x, y, w = D.project(cam, gx * (.3 + 1.5 * age * (.35 + gr)), gy * .5, max(.2, zb + .3 * age * gr)); r = (1.0 + 2.1 * age ** .7) * cam[12] / max(w, 1)
            if w > 0 and r < 900:
                put(img, puff(i % 4), x, y, min(.95, 1.15 - age * .20), 2 * r / 256)
        if nz[2] > 0:
            f = .5 * cam[12] / nz[2] * (2.4 + .5 * math.sin(t * 55)); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            for s, col in ((1.0, (255, 120, 20, 210)), (.62, (255, 205, 80, 240)), (.32, (255, 252, 225, 255))):
                d.polygon([(nz[0] - f * .24 * s, nz[1]), (nz[0] + f * .24 * s, nz[1]), (nz[0], nz[1] + f * 1.5 * s)], fill=col)
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))
    head(img, "{y}2019{/} · MISSION SHAKTI", t, a, c); head(img, "Isi island se {y}LAUNCH!", t, c, size=104); sub(img, "Anti-satellite missile", t, b + .5, bg=YELLOW)


def quiz_bg(img, t, a):
    crab_shot(img, t, a, 2.5, yaw0=-160, rate=3, cx=.30 if WIDE else .5, hgt=1.25, tz=-.1 if WIDE else .55, moving=False)


def exam_card(n):
    w, rh = (1460, 104) if WIDE else (960, 158); h = 130 + rh * len(EXAM_CARD) + 24; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200)); s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "TIDES EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (p, q) in enumerate(EXAM_CARD[:n]):
        y = 182 + i * rh
        if i % 2 == 0:
            d.rectangle((40, y, 40 + w, y + rh), fill=(238, 243, 252))
        f1, f = mk.MONT(36, 700), mk.MONT(42, 900)
        while f.getlength(q) > w - 44 - 60 - f1.getlength(p):
            f = mk.MONT(f.size - 2, 900)
        d.text((84, y + rh / 2), p, font=f1, anchor="lm", fill=(84, 96, 130)); d.text((w, y + rh / 2), q, font=f, anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


@lru_cache(1)
def blur_bg():
    im = Image.new("RGBA", (W, H)); beach(im, look((4, -4, 3.4), (0, 14, 1.0), 54), level=0, slope=SL, t=3, wet=1, objs=[]); im = im.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(Image.new("RGBA", (W, H), (4, 12, 38, 120))); return im


def card(img, t, a):
    img.alpha_composite(blur_bg()); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 + 20, 1, 1, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008 if WIDE else 1600, bg=YELLOW, size=32 if WIDE else 44)


def back(img, t, a):
    b, c = beat("back", .36), beat("back", .72); L = keyed([(a - .2, -4.5), (b + .4, -3.0), (c - .1, .1), (c + .7, 1.45), (c + 3, 1.55)], t, lambda q: q); k = keyed([(a - .2, (4.6, 3.6, 2.2, 0, 17, .7, 52)), (c + .5, (5.0, 2.0, 3.05, 0, 15.5, 1.5, 54))], t)
    beach(img, look(k[:3], k[3:6], k[6], cy=.56), level=L, slope=SL, wave=1.2, t=t * 1.5, wet=1.5, foam=1.2, objs=[boat_at(t, L)] + (walkers(t - a, 2, 7.0, 2.5, -1.2, 1.2, 8, SL, -3.4) if t < b + .5 else [])); head(img, "Kabhi {y}CHANDIPUR{/} jao?", t, a, b); head(img, "{y}TIDE KA TIME{/} zaroor poochna!", t, b, c); head(img, "Samundar {c}WAPAS{/} aata hai!", t, c, size=100)


def one(name, fn, src=ILL):
    def f(img, t, k, a):
        fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Horseshoe crab ka khoon neela", "kis metal ki wajah se hota hai?", ("Iron", "Copper", "Zinc", "Magnesium"), 1)
NOAA = "Source: NOAA · " + ILL
SCENES = sorted([
    one("hook", hook), one("sand", sand, "Up to 5 km: Balasore district, Odisha · " + ILL if WIDE else ILL), one("where", where), one("moon_s", moon_s), one("flat_s", flat_s), one("twice", twice), one("ask_s", ask_s),
    one("tease1", tease1), one("tease2", tease2), one("place", place, MAPSRC), one("floor", floor_, "Source: Balasore district, Govt of Odisha · " + ILL), one("hide", hide),
    one("sky", sky_), one("bulge", bulge, NOAA), one("spin", spin, NOAA), one("six", six, NOAA), one("late", late, NOAA + " · Times: example"), one("why", why), one("glass", glass), one("plate", plate), one("flat", flat),
    one("when", when, NOAA), one("spring", spring_, NOAA), one("trap", trap, NOAA), one("neap", neap, NOAA), one("khambhat", khambhat, MAPSRC), one("fundy", fundy, "Source: Canadian Hydrographic Service · Illustration"),
    one("crab", crab), one("old", old, "Sources: WTI, Mongabay India · Timeline approximate · " + ILL), one("blood", blood, "LAL test · Source: WTI · " + ILL), one("species", species, "Source: Mongabay India · " + ILL),
    one("itr", itr), one("kalam", kalam, MAPSRC), one("shakti", shakti),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="COPPER!")], ILL),
    one("card", card, None), one("back", back),
    scene(999, "map", cam=[(0.0, INDIA_V)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
