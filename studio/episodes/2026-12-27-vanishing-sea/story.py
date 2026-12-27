"""The beach where the sea disappears — Chandipur, Odisha. Voice parvati_excited. 27 Dec 2026.
v2 (27 Dec): real photos, footage and Sentinel-2 satellite pictures (assets/credits.json), realistic Cycles shots
(blender_sea.py), Earth–Moon from studio/sea3d.py. Maps: official Indian boundary.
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


def look(pos, tgt, fov, cx=.5, cy=.5, roll=0):
    return D.look(pos, tgt, W, H, fov, cx, cy, roll)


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



# ── real pictures and footage ───────────────────────────────────────────
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ASP = "16x9" if WIDE else "9x16"
B3 = os.path.join(paths.STUDIO if hasattr(paths, "STUDIO") else os.path.dirname(os.path.abspath(S.__file__)), "assets", "b3d", ASP)
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "frames")


def _extract():
    """clips → JPEG frames once, before the render workers start"""
    import subprocess, glob
    for tag, f in [("waves", 0), ("tide_cc0", 0), ("moonrot", 0), ("porto", 0)] + [(n, 1) for n in ("vs_hook", "vs_plate", "vs_vial")]:
        src = os.path.join(B3 if f else os.path.join(A, "v"), tag + ".mp4"); d = os.path.join(CACHE, (ASP + "_" if f else "") + tag)
        if os.path.exists(src) and not glob.glob(d + "/*.jpg"):
            os.makedirs(d, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-q:v", "2", d + "/%04d.jpg"], check=True)
        NF[tag] = (d, len(glob.glob(d + "/*.jpg")))


NF = {}
_extract()


@lru_cache(6)
def _fr(d, i):
    return cv2.imread(f"{d}/{i:04d}.jpg")[..., ::-1].copy()


def vframe(tag, sec, blend=False):
    d, n = NF[tag]; f = min(max(sec * 30, 0), n - 1); i = int(f + 1e-3)
    if not n:
        return np.zeros((H, W, 3), np.uint8)
    a = _fr(d, i + 1)
    return cv2.addWeighted(a, 1 - (f - i), _fr(d, i + 2), f - i, 0) if blend and i + 1 < n and f - i > .03 else a


@lru_cache(24)
def _photo(name, side):
    a = cv2.imread(os.path.join(A, name + ".jpg"))[..., ::-1]; k = side / max(a.shape[:2]); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    return cv2.addWeighted(a, 1.35, cv2.GaussianBlur(a, (0, 0), 2.2), -.35, 0) if k > 1 else a.copy()


def fit(img, a, zoom=1.0, fx=.5, fy=.5, rot=0.0, dx=0.0, dy=0.0, k=1.0, band=(150, 110), sat=1.12):
    """cover the frame with picture `a`; (fx, fy) = the point of the picture kept in the middle"""
    h, w = a.shape[:2]; s = max(W / w, H / h) * zoom; vw, vh = W / s, H / s; cx = min(max(fx * w, vw / 2), w - vw / 2); cy = min(max(fy * h, vh / 2), h - vh / 2)
    M = cv2.getRotationMatrix2D((cx, cy), rot, s); M[0, 2] += W / 2 - cx + dx; M[1, 2] += H / 2 - cy + dy
    o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if sat != 1:
        g = cv2.cvtColor(cv2.cvtColor(o, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); o = cv2.addWeighted(cv2.LUT(o, CURVE), sat, g, 1 - sat, 0)
    paste(img, o, k, band, False)


def photo(img, name, t, t0, t1, z=(1.0, 1.12), fx=.5, fy=.5, rot=(0, 0), shake=0.0, to=None, **kw):
    """a real photo with a camera move: fast push on the cut, then a slow drift; optional shake and pan"""
    q = ramp(t, t0, t1); zoom = lerp(z[0], z[1], q) * (1 + .10 * math.exp(-max(0, t - t0) * 7)); x, y = (lerp(fx, to[0], ease(q)), lerp(fy, to[1], ease(q))) if to else (fx, fy)
    dx = shake * (math.sin(t * 61) + .6 * math.sin(t * 97 + 1)); dy = shake * (math.sin(t * 73 + 2) + .6 * math.sin(t * 113)); src = _photo(name, 2400 if max(W, H) else 0)
    fit(img, src, zoom * (1.04 if shake or rot != (0, 0) else 1), x, y, lerp(rot[0], rot[1], q), dx, dy, **kw)


def live(name, t, hz, amp=2.4):
    """a real photo whose water moves gently below the horizon `hz` (0–1)"""
    a = _photo(name, 2400); h, w = a.shape[:2]; y = np.arange(h, dtype=np.float32)[:, None]; x = np.arange(w, dtype=np.float32)[None]; d = np.clip((y / h - hz) / (1 - hz), 0, 1); f = 1 / (6 + 60 * d)
    ox = amp * 2.2 * d * np.sin(y * f + t * 2.6) + amp * d * np.sin(x * .012 + y * f * .7 - t * 1.7); oy = amp * d * np.sin(x * .010 + y * f * 1.3 + t * 2.1)
    return cv2.remap(a, (x + ox).astype(np.float32), (y + oy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def shots(img, t, items):
    """fast cuts: [(start, draw)] — the newest one is drawn, with a short white flash on each cut"""
    i = max([j for j, (s, _) in enumerate(items) if t >= s] or [0]); items[i][1]()
    if i:
        k = .55 * (1 - ramp(t, items[i][0], items[i][0] + .13)); k > .01 and img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * k))))


SATS = ("s31", "s27", "s22", "s06", "s05", "s03", "s01", "s00")          # real days, from sea in to sea out
SDAY = ("29 Mar 2025", "4 Mar 2026", "17 Feb 2026", "18 Apr 2024", "28 Feb 2023", "12 Feb 2026", "7 Feb 2025", "20 Dec 2023")


@lru_cache(8)
def _sat(i):
    a = cv2.imread(os.path.join(A, "sat", SATS[i] + ".jpg"))[..., ::-1]; a = cv2.resize(a, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC); return cv2.addWeighted(a, 1.6, cv2.GaussianBlur(a, (0, 0), 2.4), -.6, 0)


@lru_cache(1)
def _clouds():
    g = np.random.default_rng(4); n = sum(cv2.resize(g.random((k, k)).astype(np.float32), (900, 900), interpolation=cv2.INTER_CUBIC) / p for k, p in ((5, 1), (11, 2), (23, 4), (47, 8), (95, 16))); n = (n - n.min()) / np.ptp(n); return np.clip((n - .60) / .28, 0, 1) ** 1.3


def satellite(img, t, q, zoom=1.0, rot=0.0, at=(.47, .52), cloud=.8, band=(170, 120)):
    """real Sentinel-2 pictures of the coast; q 0 = sea in … 1 = sea out. Land at the bottom, sea at the top."""
    f = min(max(q, 0), 1) * (len(SATS) - 1); i = int(f); a = _sat(i)
    if f - i > .01:
        a = cv2.addWeighted(a, 1 - (f - i), _sat(i + 1), f - i, 0)
    h, w = a.shape[:2]; s = (W / 700 if not WIDE else W / 1230) / 1.6 * zoom; ang = (-142 if WIDE else 133) + rot; M = cv2.getRotationMatrix2D((at[0] * w, at[1] * h), ang, s); M[0, 2] += W / 2 - at[0] * w; M[1, 2] += H * .54 - at[1] * h
    o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR if s > .8 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT); g = cv2.cvtColor(cv2.cvtColor(o, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); o = cv2.addWeighted(cv2.LUT(o, CURVE), 1.18, g, -.18, 10)
    if cloud > 0:                                               # thin clouds between the camera and the ground, for depth
        c = _clouds(); m = cv2.warpAffine(c, np.float32([[2.6 * zoom, 0, -260 - t * 55], [0, 2.6 * zoom, -200 + t * 14]]), (W, H), borderMode=cv2.BORDER_REFLECT) * cloud * .75; o = (o * (1 - m[..., None]) + 250 * m[..., None]).astype(np.uint8)
    paste(img, o, 1, band, False)


def sat_labels(img, t, q, t0, y=None):
    i = int(round(min(max(q, 0), 1) * (len(SATS) - 1))); y = y or (850 if WIDE else 1440); txt, bg = ("SAMUNDAR ANDAR", CYAN) if q < .33 else ("SAMUNDAR BAHAR", YELLOW)
    tput(img, pill_sprite(f"{txt} · {SDAY[i]}", 38 if WIDE else 44, bg, NAVY), CX, y, fade(t, t0), 1.0, "satlabel")


RP = "REAL PHOTO"


def tag(img, text, t, t0, until=None):
    """small truth tag under the logo line: REAL PHOTO / REAL SATELLITE / REAL TIME-LAPSE"""
    x, y = (W - 190, 1000) if WIDE else (CX, 1690); k = fade(t, t0, until); tput(img, pill_sprite(text, 28 if WIDE else 32, (16, 28, 66), WHITE), x, y, k, 1.0, "tag")


def raaz(img, t, n, t0):
    tput(img, pill_sprite(f"RAAZ {n} / 3", 27, (120, 30, 160), WHITE), W - 118, 36, fade(t, t0), 1.0, "raaz", 1.0)


def hero(img, sec, band=(150, 110), z=1.0, blur=0):
    a = vframe("vs_hook", sec, True)
    if blur:
        a = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), blur), (W, H))
    fit(img, a, z, band=band, sat=1.10)


def timelapse(img, q, z=1.0, fx=.5, band=(150, 110)):
    """real tide time-lapse; q 0 = sea in … 1 = sea out (the clip played backwards)"""
    fit(img, vframe("tide_cc0", lerp(3.9, .35, min(max(q, 0), 1)), True), z, fx, .5, band=band, sat=1.15)


def moon(img, x, y, r, t, phase=0.0, k=1.0, glow=.5):
    """real Moon (NASA LRO). phase 0 = full … 1 = new"""
    a = vframe("moonrot", .2 + .10 * t); n = max(8, int(2 * r)); a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA if n < 900 else cv2.INTER_CUBIC); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / (n / 2) - 1; rr = np.hypot(xx, yy); zz = np.sqrt(np.clip(1 - rr * rr, 0, 1)); al = np.clip((.985 - rr) * n / 5, 0, 1)
    an = math.pi * phase; sh = np.clip((zz * math.cos(an) - xx * math.sin(an)) * 3.2 + .1, 0, 1) if phase > 0 else np.ones_like(zz); o = np.clip(a * (sh * 1.25 + .07)[..., None] * np.array([1.0, .97, .90]), 0, 255)
    if glow and phase < .5:
        gl = Image.new("L", (W // 8, H // 8)); ImageDraw.Draw(gl).ellipse([v / 8 for v in (x - r * 1.05, y - r * 1.05, x + r * 1.05, y + r * 1.05)], fill=int(150 * glow * k)); gl = gl.filter(ImageFilter.GaussianBlur(max(2, r / 26))).resize((W, H)); img.paste(Image.new("RGBA", (W, H), (205, 220, 255, 255)), (0, 0), gl)
    im = Image.fromarray(np.dstack([o, al * 255 * k]).astype(np.uint8), "RGBA"); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.paste(im, (int(x - n / 2), int(y - n / 2))); img.alpha_composite(lay)


def framed(img, name, x, y, w, h, t, t0, fx=.5, fy=.5, rot=0.0, z=1.0):
    """a photo print that drops in"""
    k = ramp(t, t0, t0 + .15)
    if k <= 0:
        return
    a = _photo(name, 2400); ah, aw = a.shape[:2]; s = max(w / aw, h / ah) * z * (1 + .05 * ramp(t, t0, t0 + 5)); vw, vh = w / s, h / s; cx = min(max(fx * aw, vw / 2), aw - vw / 2); cy = min(max(fy * ah, vh / 2), ah - vh / 2)
    c = cv2.warpAffine(a, np.float32([[s, 0, w / 2 - cx * s], [0, s, h / 2 - cy * s]]), (w, h), flags=cv2.INTER_AREA if s < .7 else cv2.INTER_LINEAR); p = Image.new("RGBA", (w + 100, h + 100), (0, 0, 0, 0)); ImageDraw.Draw(p).rectangle((44, 52, w + 68, h + 76), fill=(0, 0, 0, 150)); p = p.filter(ImageFilter.GaussianBlur(12)); ImageDraw.Draw(p).rectangle((38, 38, w + 62, h + 62), fill=(255, 255, 255, 255)); p.paste(Image.fromarray(c).convert("RGBA"), (50, 50))
    put(img, p.rotate(rot, Image.BICUBIC, expand=True), x, y, k, pop(t, t0, .4, .25))


@lru_cache(2)
def options_card():
    w, h = 900, 720; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((30 + w / 2 - 250, 62, 30 + w / 2 + 250, 138), 38, fill=ORANGE); d.text((30 + w / 2, 100), "UPSC PRELIMS 2017", font=mk.MONT(42, 900), anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 204), "Ye jagah kaunsi hai?", font=mk.MONT(60, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(("Bhavnagar", "Bheemunipatnam", "Chandipur", "Nagapattinam")):
        y = 276 + i * 114; d.rounded_rectangle((78, y, w - 18, y + 94), 47, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 160, y + 82), fill=NAVY); d.text((125, y + 47), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((192, y + 47), o, font=mk.MONT(50, 850), anchor="lm", fill=NAVY)
    return s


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


# ════════════════════════════════════════════════════════════════════════
#  Reel + opening
# ════════════════════════════════════════════════════════════════════════
def hook(img, t, a):
    b = beat("hook", .56) - .05; c = beat("hook", .78) - .05; e = T(("end", "hook")) + .4; m = c + (e - c) * .5
    shots(img, t, [(-1, lambda: hero(img, t if t < 3.4 else 3.4 + .75 * (1 - math.exp(-(t - 3.4) / .75)))), (c, lambda: photo(img, "sunset", t, c, m, (1.0, 1.16), .5, .40)), (m, lambda: fit(img, live("hightide", t, .30, 3.2), lerp(1.18, 1.02, ease_out(ramp(t, m, e))), .45, .45))]); tag(img, "REAL PHOTO, ISI BEACH KI", t, c + .05)
    head(img, "{y}SAMUNDAR|GAAYAB!" if not WIDE else "{y}SAMUNDAR GAAYAB!", t, -.3, b, size=118 if not WIDE else 100)
    head(img, "UPSC ne poocha:|{y}ye jagah kaunsi hai?" if not WIDE else "UPSC ne poocha: {y}ye jagah kaunsi hai?", t, b); sub(img, "UPSC Prelims 2017", t, b + .25, bg=YELLOW)


def sand(img, t, a):
    b = beat("sand", .52) - .08; e = T(("end", "sand")) + .4; m = b + (e - b) * .52
    shots(img, t, [(a - 1, lambda: fit(img, vframe("waves", t - a + .3), lerp(1.0, 1.18, ramp(t, a - .2, b)), .5, .62, sat=1.15)), (b, lambda: fit(img, live("flats", t, .5), lerp(1.12, 1.0, ease_out(ramp(t, b, m))), .5, .5, sat=1.25)), (m, lambda: photo(img, "walkers", t, m, e, (1.15, 1.32), .40, .60, to=(.62, .60)))])
    head(img, "Kuch ghante pehle:|{c}LEHREIN!" if not WIDE else "Kuch ghante pehle: {c}LEHREIN!", t, a, b); head(img, "Ab 5 km tak|{y}SIRF RET!" if not WIDE else "Ab 5 km tak {y}SIRF RET!", t, b, size=110 if not WIDE else 94); tag(img, "REAL PHOTO, ISI BEACH KI", t, b + .1)


def where(img, t, a):
    e = T(("end", "where")) + .35; q = ease(ramp(t, a + .15, e - .35)); satellite(img, t, q, lerp(1.0, 1.16, ramp(t, a, e)), lerp(-3, 2, ramp(t, a, e)), cloud=.5)
    head(img, "Itna PAANI|{y}jaata KAHAN hai?" if not WIDE else "Itna PAANI {y}jaata KAHAN hai?", t, a, size=104 if not WIDE else 92); sat_labels(img, t, q, a); tag(img, "REAL SATELLITE PHOTO", t, a + .1)


def moon_over_sea(img, t, a, e, r0=.30, r1=.40):
    photo(img, "dusk", t, a, e, (1.0, 1.10), .35, .55); img.alpha_composite(Image.new("RGBA", (W, H), (4, 12, 48, 150))); q = ramp(t, a, e); x, y = (W * .5, H * .50) if WIDE else (CX, H * .50); moon(img, x, y - 30 * q, min(W, H) * lerp(r0, r1, ease_out(q)), t)


def moon_s(img, t, a):
    b = beat("moon_s", .48); e = T(("end", "moon_s"))
    if t < b:
        moon_over_sea(img, t, a - .2, b, .36, .46)
    else:
        g = spring((t - b - .1) / .9); cam = earth_moon(img, t, g, -182 + 9 * (t - a), .5 * ramp(t, b, b + 3)); pull(img, cam, t, ramp(t, b, b + .3))
    head(img, "Ye {y}CHAAND{/} ka|KAAM hai!" if not WIDE else "Ye {y}CHAAND{/} ka kaam hai!", t, a, b, size=108 if not WIDE else 96); head(img, "{y}CHAAND{/} ki|GRAVITY!" if not WIDE else "{y}CHAAND{/} ki GRAVITY!", t, b, size=108 if not WIDE else 96); sub(img, "Samundar upar-neeche hota hai", t, b + .3, bg=CYAN)


def flat_s(img, t, a):
    b = beat("flat_s", .52); e = T(("end", "flat_s")) + .3; timelapse(img, ease(ramp(t, a + .3, e - .3)), lerp(1.0, 1.12, ramp(t, a, e)), .56)
    head(img, "Zameen itni|{y}FLAT!" if not WIDE else "Zameen itni {y}FLAT!", t, a, b, size=108 if not WIDE else 92); head(img, "Paani {y}DOOR|bhaag jaata hai!" if not WIDE else "Paani {y}DOOR{/} bhaag jaata hai!", t, b); tag(img, "REAL TIME-LAPSE: YAGRY, RUSSIA", t, a + .1)


def tides(img, t, a, e, n):
    """the hero shot run out and back `n` times"""
    q = (t - a) / (e - a) * n % 1; hero(img, lerp(.25, 2.5, .5 - .5 * math.cos(q * 2 * math.pi)))


def twice(img, t, a):
    b = beat("twice", .55); e = T(("end", "twice")) + .25; tides(img, t, a - .15, e, 2)
    head(img, "Din mein {y}2 BAAR|GAAYAB" if not WIDE else "Din mein {y}2 BAAR{/} gaayab", t, a, b, size=104 if not WIDE else 90); head(img, "Aur {c}2 BAAR|WAPAS!" if not WIDE else "Aur {c}2 BAAR{/} wapas!", t, b, size=104 if not WIDE else 90)


def ask_s(img, t, a):
    e = S.CUT.dur; hero(img, keyed([(a - .2, 4.6), (e - 1.25, 3.6), (e, .05)], t), (190, 150), blur=5 * (1 - ramp(t, e - 1.1, e - .5))); o = 1 - ramp(t, e - .55, e - .2)
    head(img, "To {y}JAWAB{/} kya hai?", t, a, e - .3); tput(img, options_card(), CX, 960, ramp(t, a, a + .2) * o, pop(t, a), "options", 1.0); sub(img, "Comment your answer!", t, beat("ask_s", .5), e - .3, bg=YELLOW, size=56)


# ════════════════════════════════════════════════════════════════════════
#  YouTube
# ════════════════════════════════════════════════════════════════════════
def tease1(img, t, a):
    b = beat("tease1", .40); c = beat("tease1", .72); e = T(("end", "tease1")) + .3
    shots(img, t, [(a - 1, lambda: photo(img, "crab_eye", t, a - .2, b, (1.75, 1.25), .42, .36, (4, 0))), (b, lambda: photo(img, "dino", t, b, c, (1.0, 1.16), .42, .52, (-2, 1), shake=3 * (1 - ramp(t, b, b + .5)))), (c, lambda: photo(img, "crab_under", t, c, e, (1.25, 1.0), .5, .5, (3, 0)))])
    if t > c:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 60, 200, int(70 * ramp(t, c, c + .5)))))
    head(img, "Ye {y}AANKH{/} kis jaanwar ki hai?", t, a, b); head(img, "{y}DINOSAUR{/} se bhi PURANA!", t, b, c, size=94); head(img, "Aur khoon… {c}NEELA!", t, c, size=104); tag(img, RP, t, a + .1)


def tease2(img, t, a):
    b = beat("tease2", .50); c = beat("tease2", .60); m = lerp(a, b, .5); e = T(("end", "tease2")) + .5
    shots(img, t, [(a - 1, lambda: photo(img, "launch_truck", t, a - .2, m, (1.0, 1.0), .5, .62, to=(.5, .29), shake=5)), (m, lambda: photo(img, "agni", t, m, b, (1.12, 1.0), .5, .33, shake=6)), (b, lambda: satellite(img, t, ease(ramp(t, b + .3, e - .4)), lerp(1.0, 1.15, ramp(t, b, e)), lerp(3, -2, ramp(t, b, e)), cloud=.6))])
    head(img, "Paas mein: {o}MISSILE TEST{/} ki jagah!", t, a, b); head(img, "Par ye samundar {y}JAATA KAHAN{/} hai?", t, b + .02); tag(img, RP, t, a + .1, b); tag(img, "REAL SATELLITE PHOTO", t, b + .05)


def floor_(img, t, a):
    b = beat("floor", .56); m = lerp(a, b, .5); e = T(("end", "floor")) + .3
    shots(img, t, [(a - 1, lambda: satellite(img, t, ease(ramp(t, a - .1, m)), 1.05 + .06 * ramp(t, a, m), 1, cloud=.4)), (m, lambda: fit(img, live("flats", t, .5), lerp(1.0, 1.12, ramp(t, m, b)), .5, .5, sat=1.25)), (b, lambda: photo(img, "walkers", t, b, e, (1.1, 1.45), .30, .62, to=(.68, .62)))])
    raaz(img, t, 1, a + .1); head(img, "Low tide: paani {y}5 km tak PEECHE", t, a, b); head(img, "Samundar ke {y}FLOOR{/} par chalo!", t, b, size=94); tag(img, "REAL: CHANDIPUR", t, a + .1)


def hide(img, t, a):
    tides(img, t, a - .1, T(("end", "hide")) + .5, 2); raaz(img, t, 1, a - 1); head(img, "{y}HIDE & SEEK{/} BEACH!", t, beat("hide", .38), size=112)


def sky_(img, t, a):
    b = beat("sky", .38); c = beat("sky", .62); d = beat("sky", .86); e = T(("end", "sky")) + .3
    if t < b:
        photo(img, "sunset", t, a - .2, b, (1.0, 1.10), .5, .40)
    else:
        q = ease(ramp(t, b, d + .1)); starbg(img, t); lay = Image.new("RGBA", (W, H)); photo(lay, "sunset", t, a - .2, b, (1.0, 1.10), .5, .40); mv = Image.new("RGBA", (W, H), (0, 0, 0, 0)); mv.paste(lay, (0, int(H * 1.3 * q))); mv.putalpha(mv.getchannel("A").point(lambda v: int(v * (1 - q)))); moon(img, CX, lerp(-H * .5, H * .60, q), H * lerp(.22, .33, ramp(t, b, e)), t); img.alpha_composite(mv)
    raaz(img, t, 1, a - 1); head(img, "Paani jaata {y}KAHAN{/} hai?", t, a, b); head(img, "Jawab zameen par nahi…", t, b, c); head(img, "{y}AASMAAN{/} mein hai!", t, c, d - .02); head(img, "{y}CHAAND!", t, d, size=124)


def bulge(img, t, a):
    b = beat("bulge", .52); g = .35 * spring((t - a - .4) / .8) + .65 * spring((t - b) / .9); cam = earth_moon(img, t, g, -182 + 8 * (t - a)); pull(img, cam, t, ramp(t, a + .3, a + .6)); u = D.unit(MO)
    m = D.project(cam, *MO); label(img, "CHAAND", m[0], m[1] + 118, t, a + .2, bg=YELLOW)
    for s, n_, dy in ((1, "BULGE 1", 118), (-1, "BULGE 2", 118)):
        p = D.project(cam, *(u * 1.40 * s)); label(img, n_, p[0] + (0 if s > 0 else -20), p[1] - 135, t, b + .3 + (.35 if s < 0 else 0), bg=CYAN)
    head(img, "Chaand ki gravity {c}KHEENCHTI{/} hai", t, a, b); head(img, "Paani ke {c}2 BULGE", t, b)


def spin(img, t, a):
    """a red pin rides with the Earth: into the bulge (high tide), then out of it (low tide)"""
    b, c = beat("spin", .24), beat("spin", .62); e = T(("end", "spin")) + .3; u = (-1, 0, 0); ph = keyed([(a - .2, 118.0), (b, 160.0), (b + .5, 180.0), (c - .15, 190.0), (c + .45, 266.0), (e, 274.0)], t)
    cam = look((-.55, -6.4, 3.4), (-.75, 0, .10), 36 if WIDE else 50, cy=.55); space(img, cam, [D.sph("earth", 0, 0, 0, 1, rot=ph - 87 + 180, tilt=0), D.sph("moon", -3.3, 0, 0, .34, rot=40, glow=(.05, .06, .09))], (1.44, 1.05, 1.0, u), (.3, -1, .6), t)
    r = math.radians(ph); cl = math.cos(math.radians(21)); hg = lerp(1.05, 1.42, math.cos(r) ** 2) + .16; p0, p1 = D.project(cam, .97 * cl * math.cos(r), .97 * cl * math.sin(r), .36), D.project(cam, hg * math.cos(r) * cl, hg * math.sin(r) * cl, .36 + .12)
    stroke(img, [p0[:2], p1[:2]], RED, 9); ImageDraw.Draw(img).ellipse((p1[0] - 18, p1[1] - 18, p1[0] + 18, p1[1] + 18), fill=RED, outline=WHITE, width=5); m = D.project(cam, -3.3, 0, 0); label(img, "CHAAND", m[0], m[1] + 118, t, a, bg=YELLOW)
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
    e = T(("end", "six")); q = ease(ramp(t, a + .1, e - .5)); timelapse(img, q, 1.10, .40); h = 6.208 * q; clock(img, 12 + h, 1420, 560, 560, ramp(t, a - .1, a + .1), (0, h))
    head(img, "{c}HIGH{/} se {y}LOW TIDE", t, a, x=640, mw=800); m = int(round(h * 60)); sub(img, f"{m // 60} ghante {m % 60:02d} minute", t, a + .3, bg=YELLOW, x=560); tag(img, "REAL TIME-LAPSE: YAGRY, RUSSIA", t, a + .1)


def late(img, t, a):
    b = beat("late", .52); c = beat("late", .66); e = T(("end", "late")) + .6; fit(img, live("hightide", t, .30, 3.2), lerp(1.0, 1.10, ramp(t, a, e)), .5, .45, band=(200, 170))
    for i, (dn, tm) in enumerate((("AAJ", "6:00 AM"), ("KAL", "6:50 AM"), ("PARSO", "7:40 AM"))):
        r = a + .35 + i * .55; tput(img, day_card(dn, tm), CX + (i - 1) * 520, 560, fade(t, r), pop(t, r), "day" + dn, 1.0)
    head(img, "High tide roz {y}50 MINUTE LATE!", t, b, size=80); head(img, "Tide ka time {y}ROZ BADALTA{/} hai", t, a, b); sub(img, "Kyunki Chaand bhi aage badh jaata hai", t, c + .35, y=880); tag(img, "REAL PHOTO: CHANDIPUR", t, a + .1)


@lru_cache(4)
def day_card(a, b):
    w, h = 440, 210; s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((20, 26, 20 + w, 26 + h), 36, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(9)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 14, 20 + w, 14 + h), 36, fill=(252, 253, 255), outline=ORANGE, width=8); d.text((20 + w / 2, 66), a, font=mk.MONT(42, 900), anchor="mm", fill=(214, 96, 10)); d.text((20 + w / 2, 152), b, font=mk.MONT(82, 900), anchor="mm", fill=NAVY); return s


def why(img, t, a):
    fit(img, vframe("porto", t - a + .3), lerp(1.0, 1.1, ramp(t, a, a + 2.6)), .5, .5, sat=1.15); head(img, "Har beach par aisa {y}KYUN NAHI{/} hota?", t, a, size=96); tag(img, "REAL FOOTAGE: PORTOBELLO, UK", t, a + .1)


def table(img, t, sec, z=1.0, fx=.5, fy=.5):
    fit(img, vframe("vs_plate", sec, True), z, fx, fy, band=(170, 100), sat=1.15)


def glass(img, t, a):
    b = beat("glass", .52); table(img, t, keyed([(a - .2, 0), (b, .15), (b + 1.7, 1.9)], t, lambda q: q)); head(img, "Ek {c}GLASS{/}, ek {y}PLATE", t, a, b, size=96); head(img, "Dono se thoda {c}PAANI{/} nikalo", t, b)


def plate(img, t, a):
    b = beat("plate", .42); m = ease(ramp(t, b - .25, b + .5)); table(img, t, keyed([(a - .2, 1.7), (b, 2.3), (b + 1.7, 4.3)], t, lambda q: q), lerp(1.0, 1.42, m), lerp(.40, .68, m), lerp(.50, .74, m)); head(img, "Glass: paani bas {c}NEECHE{/} jaata hai", t, a, b); head(img, "Plate: {y}KINARA SOOKH{/} jaata hai!", t, b, size=94)


def flat(img, t, a):
    b = beat("flat", .34); c = beat("flat", .72); e = T(("end", "flat")) + .7; q = .15 + .85 * ease(ramp(t, b, c + .9))
    shots(img, t, [(a - 1, lambda: fit(img, live("flats", t, .5), lerp(1.0, 1.12, ramp(t, a, b)), .5, .5, sat=1.25)), (b, lambda: satellite(img, t, q, lerp(1.0, 1.22, ramp(t, b, e)), lerp(-4, 3, ramp(t, b, e)), cloud=.4))])
    head(img, "Chandipur wahi {y}PLATE{/} hai!", t, a, b, size=94); head(img, "Paani thoda {c}NEECHE{/}…", t, b, c); head(img, "Samundar {y}KILOMETRE DOOR!", t, c, size=94); tag(img, "REAL PHOTO: CHANDIPUR", t, a + .1, b); tag(img, "REAL SATELLITE PHOTO", t, b + .05)
    if t > b:
        sat_labels(img, t, q, b)


def starbg(img, t, y=9.0):
    space(img, look((0, -8, 1), (0, 0, 1.0), 50), [], None, t=t)


def when(img, t, a):
    b = beat("when", .56); c = beat("when", .80); starbg(img, t); q = ramp(t, a, b)
    if t < b:
        moon(img, CX, 560, 300, t, abs(1 - (q * 2.0) % 2) if q < 1 else 0)
    else:
        m = ease(ramp(t, b, b + .35)); moon(img, lerp(CX, 560, m), 540, lerp(300, 235, m), t); label(img, "PURNIMA · Full Moon", 560, 845, t, b + .2, bg=YELLOW)
        k = ramp(t, c - .1, c + .1); moon(img, 1360, 540, 235, t, 1.0, k, 0); ImageDraw.Draw(img).ellipse((1127, 307, 1593, 773), outline=(150, 165, 205, int(200 * k)), width=3); label(img, "AMAVASYA · New Moon", 1360, 845, t, c, bg=(190, 200, 225))
    head(img, "Sabse {y}BADI TIDE{/} kab aati hai?", t, a, size=92)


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


def fundy(img, t, a):
    b = beat("fundy", .45); c = beat("fundy", .72); e = T(("end", "fundy")) + .7; w0 = b - .1; q = ease(ramp(t, w0, w0 + 1.3)); z = lerp(1.0, 1.06, ramp(t, a, e)); fit(img, _photo("fundy_in", 2400), z, .5, .62, sat=1.15)
    if q > 0:                                                   # same harbour, a few hours apart: the wipe follows a bright line
        lay = Image.new("RGBA", (W, H)); fit(lay, _photo("fundy_out", 2400), z, .5, .62, sat=1.15); x = int(W * q); img.paste(lay.crop((0, 0, x, H)), (0, 0)); q < 1 and ImageDraw.Draw(img).rectangle((x - 5, 0, x + 5, H), fill=WHITE)
    label(img, "HIGH TIDE", 1560 if q < 1 else 1560, 880, t, a + .1, w0 + .15, bg=CYAN, size=44); label(img, "LOW TIDE: wahi jagah!", 420, 880, t, w0 + .9, bg=YELLOW, size=44)
    head(img, "Duniya mein: {y}BAY OF FUNDY{/}, Canada", t, a, c, size=80); head(img, "16 METRE = {y}5 FLOOR{/} ki building!", t, c, size=96); tag(img, RP, t, a + .1)


def crab(img, t, a):
    b = beat("crab", .58); e = T(("end", "crab")) + .3; shots(img, t, [(a - 1, lambda: photo(img, "crab_eye", t, a - .2, b, (1.3, 1.6), .42, .36, (0, 3))), (b, lambda: photo(img, "crab_top", t, b, e, (1.30, 1.05), .58, .58, (-5, 0), shake=3 * (1 - ramp(t, b, b + .4))))])
    raaz(img, t, 2, a + .1); head(img, "Wo {y}AANKH{/} yaad hai?", t, a, b, size=96); head(img, "{y}HORSESHOE CRAB!", t, b, size=116); tag(img, RP, t, a + .1)


def old(img, t, a):
    b, c = beat("old", .32), beat("old", .68); e = T(("end", "old")) + .4
    shots(img, t, [(a - 1, lambda: photo(img, "crab_red", t, a - .2, b, (1.0, 1.12), .5, .32, (0, 3), band=(150, 200))), (b, lambda: photo(img, "dino", t, b, c, (1.05, 1.2), .42, .46, (2, -1), band=(150, 200))), (c, lambda: photo(img, "crab_top", t, c, e, (1.15, 1.32), .58, .66, (0, 4), band=(150, 200)))])
    x0, x1 = 260, 1660; X = lambda ma: lerp(x1, x0, ma / 450); y1, y2 = 790, 915; lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); d.rounded_rectangle((x0 - 60, y1 - 78, x1 + 60, y2 + 60), 36, fill=(8, 18, 48, 205))          # noqa: E731
    q = ease(ramp(t, a + .2, b + .2)); d.rounded_rectangle((x0, y1 - 2, x0 + (x1 - x0) * q + 4, y1 + 34), 18, fill=ORANGE); r = ease(ramp(t, b, b + .8)); r and d.rounded_rectangle((X(230), y2 - 2, lerp(X(230), X(66), r) + 4, y2 + 34), 18, fill=(120, 210, 140)); img.alpha_composite(lay)
    tput(img, rich_sprite("{o}HORSESHOE CRAB{/} · 45 crore saal", 30, 850, 5), 960, y1 - 36, ramp(t, a, a + .2), 1.0, "bar1"); tput(img, rich_sprite("{g}DINOSAURS", 30, 850, 5), X(148), y2 - 32, ramp(t, b, b + .2), 1.0, "bar2")
    if t > c:
        S.radar(img, x1, y1 + 16, t, YELLOW, .8, 60)
    raaz(img, t, 2, a - 1); head(img, "{y}45 CRORE{/} saal purana!", t, a, b, size=108); head(img, "Dinosaurs aaye… {r}KHATAM!", t, b, c, size=94); head(img, "Ye {y}AAJ BHI ZINDA{/} hai!", t, c, size=108); tag(img, RP, t, a + .1)


def blood(img, t, a):
    b = beat("blood", .30); e = T(("end", "blood")) + .3; shots(img, t, [(a - 1, lambda: photo(img, "crab_under", t, a - .2, b, (1.0, 1.2), .5, .5, (0, 3))), (b, lambda: fit(img, vframe("vs_vial", (t - b) * 3.6 / max(e - b, 1), True), 1.0, sat=1.15))])
    raaz(img, t, 2, a - 1); head(img, "Iska {c}NEELA KHOON", t, a, b, size=108); head(img, "Vaccine aur injection ka {y}SAFETY TEST", t, b, size=82); tag(img, RP, t, a + .1, b)


def species(img, t, a):
    b, c = beat("species", .34), beat("species", .70); e = T(("end", "species")) + .7; fit(img, live("flats", t, .5), lerp(1.0, 1.08, ramp(t, a, e)), .5, .5, band=(170, 120), sat=1.2)
    framed(img, "crab_top", 520, 520, 720, 500, t, a + .1, .55, .60, 2.5); framed(img, "crab_mangrove", 1400, 520, 720, 500, t, a + .55, .5, .5, -2.5); label(img, "COASTAL", 520, 838, t, a + .3, bg=WHITE, size=40); label(img, "MANGROVE", 1400, 838, t, a + .75, bg=YELLOW, size=40)
    raaz(img, t, 2, a - 1); head(img, "India mein {y}2 SPECIES", t, a, b); head(img, "Dono {o}ODISHA{/} mein!", t, b, c, size=94); head(img, "Par sankhya {r}GHAT RAHI{/} hai", t, c, size=94); sub(img, "Schedule II, Wild Life (Protection) Act", t, c + .3)


def itr(img, t, a):
    b = beat("itr", .42); e = T(("end", "itr")) + .3; shots(img, t, [(a - 1, lambda: photo(img, "launch_truck", t, a - .2, b, (1.0, 1.0), .5, .62, to=(.5, .29), shake=6)), (b, lambda: photo(img, "smart", t, b, e, (1.0, 1.0), .5, .46, to=(.5, .235), shake=5))])
    raaz(img, t, 3, a + .1); head(img, "Chandipur mein hi: {o}DRDO", t, a, b); head(img, "{y}INTEGRATED TEST RANGE", t, b, size=96); tag(img, RP, t, a + .1)


def kalam(img, t, a):
    b, c = beat("kalam", .28), beat("kalam", .66); e = T(("end", "kalam")) + .3; scr, cam, lv = mapv(img, t, [(a - .2, V2(86.9, 21.2, 5.6, 3.6, 72)), (b + .6, V2(87.0, 21.0, 3.6, 2.4, 68)), (e, V2(87.0, 21.0, 3.4, 2.3, 66))])
    for (lo, la), col, t0 in ((CHAND, ORANGE, a), (KALAM, RED, b)):
        x, y, _ = scr(lo, la)
        if t > t0 - .1:
            S.radar(img, x, y, t, col, 1.0, 90); mk.put_pin(img, x, y, 1, col, t, t0)
    x, y, _ = scr(*CHAND); label(img, "CHANDIPUR", x, y + 62, t, a, bg=ORANGE); x, y, _ = scr(*KALAM); label(img, "ABDUL KALAM ISLAND", x, y + 62, t, b, bg=YELLOW); label(img, "Purana naam: WHEELER ISLAND", x, y + (142 if WIDE else 152), t, c, bg=WHITE); head(img, "Range ka {y}DOOSRA HISSA", t, a, b); head(img, "{y}ABDUL KALAM ISLAND", t, b); raaz(img, t, 3, a - 1)


def shakti(img, t, a):
    b, c = beat("shakti", .28), beat("shakti", .74); e = T(("end", "shakti")) + .7; shots(img, t, [(a - 1, lambda: photo(img, "asat", t, a - .2, c, (1.12, 1.0), .5, .74, to=(.5, .295), shake=6)), (c, lambda: photo(img, "agni", t, c, e, (1.0, 1.12), .5, .33, shake=7))])
    raaz(img, t, 3, a - 1); head(img, "{y}2019{/} · MISSION SHAKTI", t, a, c, size=96); head(img, "Isi island se {y}LAUNCH!", t, c, size=108); sub(img, "Anti-satellite missile", t, b + .5, c, bg=YELLOW, x=460); tag(img, "REAL PHOTO: DRDO", t, a + .1, c); tag(img, "PHOTO: AGNI-IV, 2012", t, c + .05)


def quiz_bg(img, t, a):
    photo(img, "crab_top", t, a - .3, a + 17, (1.12, 1.40), .80, .60, (0, 4))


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
    im = Image.new("RGBA", (W, H)); fit(im, _photo("flats", 2400), 1.05); im = im.filter(ImageFilter.GaussianBlur(14)); im.alpha_composite(Image.new("RGBA", (W, H), (4, 12, 38, 130))); return im


def card(img, t, a):
    img.alpha_composite(blur_bg()); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 + 20, 1, 1, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008 if WIDE else 1600, bg=YELLOW, size=32 if WIDE else 44)


def back(img, t, a):
    b, c = beat("back", .36), beat("back", .72)
    if t < b:
        photo(img, "sunset", t, a - .3, b, (1.0, 1.10), .5, .40)
    else:
        hero(img, keyed([(b, 4.6), (c - .2, 3.0), (c + .9, .2), (c + 3, 0.0)], t))
    head(img, "Kabhi {y}CHANDIPUR{/} jao?", t, a, b, size=96); head(img, "{y}TIDE KA TIME{/} zaroor poochna!", t, b, c); head(img, "Samundar {c}WAPAS{/} aata hai!", t, c, size=104)


def one(name, fn, src=ILL):
    def f(img, t, k, a):
        fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Horseshoe crab ka khoon neela", "kis metal ki wajah se hota hai?", ("Iron", "Copper", "Zinc", "Magnesium"), 1)
NOAA = "Source: NOAA · " + ILL
NOAA = "Source: NOAA · " + ILL
WAVE = "Waves footage: Wikimedia (CC BY 3.0)"
CH = "Photos: Amritachattopadhyay10, Sayantani10 (CC BY-SA 4.0)"
SATC = "Contains modified Copernicus Sentinel-2 data"
SCENES = sorted([
    one("hook", hook, "3D illustration · Photos: Nihar.race, sarthakm71 (CC BY-SA 4.0)"), one("sand", sand, "Photos: Amritachattopadhyay10, Sayantani10 (CC BY-SA)"), one("where", where, SATC), one("moon_s", moon_s, "Moon: NASA · Photo: B.Sunita M (CC BY-SA) · Not to scale"), one("flat_s", flat_s, "Time-lapse: Wikimedia (CC0)"), one("twice", twice), one("ask_s", ask_s),
    one("tease1", tease1, "Photos: Pascal Abel (CC BY-SA 4.0), Dudva (CC0), Doreen (CC BY 4.0)"), one("tease2", tease2, "Photos: Sniperz11 (CC BY 2.5), Ministry of Defence (GODL) · " + SATC), one("place", place, MAPSRC), one("floor", floor_, "Balasore district, Govt of Odisha · " + SATC + " · " + CH), one("hide", hide),
    one("sky", sky_, "Moon: NASA · Photo: Nihar.race (CC BY-SA 4.0)"), one("bulge", bulge, NOAA), one("spin", spin, NOAA), one("six", six, "Source: NOAA · Time-lapse: Wikimedia (CC0)"), one("late", late, "Source: NOAA · Times: example · Photo: sarthakm71 (CC BY-SA 4.0)"), one("why", why, "Footage: Portobello Beach, Wikimedia (CC BY-SA 4.0)"), one("glass", glass), one("plate", plate), one("flat", flat, SATC + " · Photo: Amritachattopadhyay10 (CC BY-SA 4.0)"),
    one("when", when, "Source: NOAA · Moon: NASA"), one("spring", spring_, NOAA), one("trap", trap, NOAA), one("neap", neap, NOAA), one("khambhat", khambhat, MAPSRC), one("fundy", fundy, "Canadian Hydrographic Service · Photos: Dylan Kereluk (CC BY 2.0)"),
    one("crab", crab, "Photos: Pascal Abel (CC BY-SA 4.0), Shubham Chatterjee (CC BY-SA 3.0)"), one("old", old, "WTI, Mongabay India · Timeline approximate · Photos: A. Hosper (CC BY), Dudva (CC0), S. Chatterjee (CC BY-SA)"), one("blood", blood, "LAL test · Source: WTI · Photo: Doreen (CC BY 4.0) · Vials: 3D illustration"), one("species", species, "Mongabay India · Photos: Shubham Chatterjee (CC BY-SA 3.0), Amada44 (CC BY 3.0)"),
    one("itr", itr, "Photos: Sniperz11 (CC BY 2.5), Ministry of Defence (GODL-India)"), one("kalam", kalam, MAPSRC), one("shakti", shakti, "Photos: Ministry of Defence (GODL-India)"),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="COPPER!")], "Photo: Shubham Chatterjee (CC BY-SA 3.0)"),
    one("card", card, None), one("back", back, "Photo: Nihar.race (CC BY-SA 4.0) · 3D illustration"),
    scene(999, "map", cam=[(0.0, INDIA_V)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
