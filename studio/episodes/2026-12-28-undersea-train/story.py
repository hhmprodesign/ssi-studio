"""Bullet train under Thane Creek. Voice parvati_excited. 28 Dec 2026.
Real photos (assets/credits.json); the opening is a photo composite (hookshot.py). Every text goes through tput() → check_text.py."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk, paths
from script import EXAM_CARD, N
from hookshot import Hook
import drone as DR

HIGHLIGHT, BORDERS = {}, []
ZOOMS = [(48.0, 116.0, -20.0, 54.0), (67.0, 80.0, 16.0, 26.0)]
NO_END_CARD = ("short",)
SOFT_CUTS, TEXT_K = True, 1.0         # calm fades between scenes (feedback 28 Dec: pictures changed too fast)
END_CREDIT = "NHSRCL · PIB · Photos: Wikimedia Commons (credits in the description)"
ILL = "Photo illustration, not to scale"
MAPSRC = "Map: Natural Earth (India's official view)"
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


def smooth(x):
    return x * x * (3 - 2 * x)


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
    k *= TEXT_K
    if k <= .003:
        return
    f = full if full is not None else sc; b = _ink(_K(sp)); m = 34 if WIDE else 44
    x0, x1 = x - sp.width * f / 2 + b[0] * f, x - sp.width * f / 2 + b[2] * f
    x += max(0, m - x0) - max(0, x1 - (W - m))
    sc = min(sc, max(f, (W - 2 * m) / max(1, b[2] - b[0])))     # the pop-in never touches the screen edge
    put(img, sp, x, y, k, sc)
    TXT.append((name, x - sp.width * sc / 2 + b[0] * sc, y - sp.height * sc / 2 + b[1] * sc, x - sp.width * sc / 2 + b[2] * sc, y - sp.height * sc / 2 + b[3] * sc, k))


def fade(t, t0, until=None, d=.30):
    return ramp(t, t0, t0 + d) * (1 - ramp(t, until - .16, until - .02) if until else 1)


HY, SY = (125, 948) if WIDE else (290, 1560)


def head(img, markup, t, t0, until=None, y=None, size=None, x=None, mw=None):
    k = fade(t, t0, until)
    sp = rich_sprite(markup, size or (84 if WIDE else 94), 950, 13); f = min(1.0, (mw or (1480 if WIDE else 900)) / max(1, sp.width - 60))
    cap = (mw or 1480) if WIDE else 990                              # wide: the pop-in stays clear of the logo
    tput(img, sp, x or CX, y or HY, k, min(pop(t, t0, .32, .07) * f, max(f, cap / max(1, sp.width - 60))), "head:" + markup, f)


def sub(img, text, t, t0, until=None, y=None, bg=WHITE, size=None, x=None, mw=None, fg=NAVY):
    k = fade(t, t0, until)
    sp = pill_sprite(text, size or (44 if WIDE else 50), bg, fg); f = min(1.0, (mw or (1400 if WIDE else 920)) / sp.width)
    tput(img, sp, x or CX, y or SY, k, pop(t, t0) * f, "sub:" + text, f)


def label(img, text, x, y, t, t0, until=None, bg=WHITE, size=None, fg=NAVY):
    k = fade(t, t0, until)
    tput(img, pill_sprite(text, size or (34 if WIDE else 40), bg, fg), x, y, k, pop(t, t0), "label:" + text, 1.0)



# ── pictures ────────────────────────────────────────────────────────────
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


A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ASP = "16x9" if WIDE else "9x16"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "frames")


def _extract():
    """clips → JPEG frames once, before the render workers start"""
    import subprocess, glob
    for tag in ("e5", "metro"):
        src = os.path.join(A, "v", tag + ".mp4"); d = os.path.join(CACHE, tag)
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
    q = ramp(t, t0, t1); zoom = lerp(z[0], z[1], q); shake *= .25; x, y = (lerp(fx, to[0], ease(q)), lerp(fy, to[1], ease(q))) if to else (fx, fy)
    dx = shake * (math.sin(t * 61) + .6 * math.sin(t * 97 + 1)); dy = shake * (math.sin(t * 73 + 2) + .6 * math.sin(t * 113)); src = _photo(name, 2400 if max(W, H) else 0)
    fit(img, src, zoom * (1.04 if shake or rot != (0, 0) else 1), x, y, lerp(rot[0], rot[1], q), dx, dy, **kw)


def live(name, t, hz, amp=2.4):
    """a real photo whose water moves gently below the horizon `hz` (0–1)"""
    a = _photo(name, 2400); h, w = a.shape[:2]; y = np.arange(h, dtype=np.float32)[:, None]; x = np.arange(w, dtype=np.float32)[None]; d = np.clip((y / h - hz) / (1 - hz), 0, 1); f = 1 / (6 + 60 * d)
    ox = amp * 2.2 * d * np.sin(y * f + t * 2.6) + amp * d * np.sin(x * .012 + y * f * .7 - t * 1.7); oy = amp * d * np.sin(x * .010 + y * f * 1.3 + t * 2.1)
    return cv2.remap(a, (x + ox).astype(np.float32), (y + oy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def shots(img, t, items, d=.45):
    """calm picture changes: [(start, draw)] — the next picture fades in softly over the one before"""
    i = max([j for j, (s, _) in enumerate(items) if t >= s] or [0]); k = ease(ramp(t, items[i][0], items[i][0] + d)) if i else 1.0
    if k >= 1:
        items[i][1](); return
    items[i - 1][1](); old = img.copy(); items[i][1](); img.paste(Image.blend(old, img, k), (0, 0))


def framed(img, name, x, y, w, h, t, t0, fx=.5, fy=.5, rot=0.0, z=1.0):
    """a photo print that drops in"""
    k = ramp(t, t0, t0 + .15)
    if k <= 0:
        return
    a = _photo(name, 2400); ah, aw = a.shape[:2]; s = max(w / aw, h / ah) * z * (1 + .05 * ramp(t, t0, t0 + 5)); vw, vh = w / s, h / s; cx = min(max(fx * aw, vw / 2), aw - vw / 2); cy = min(max(fy * ah, vh / 2), ah - vh / 2)
    c = cv2.warpAffine(a, np.float32([[s, 0, w / 2 - cx * s], [0, s, h / 2 - cy * s]]), (w, h), flags=cv2.INTER_AREA if s < .7 else cv2.INTER_LINEAR); p = Image.new("RGBA", (w + 100, h + 100), (0, 0, 0, 0)); ImageDraw.Draw(p).rectangle((44, 52, w + 68, h + 76), fill=(0, 0, 0, 150)); p = p.filter(ImageFilter.GaussianBlur(12)); ImageDraw.Draw(p).rectangle((38, 38, w + 62, h + 62), fill=(255, 255, 255, 255)); p.paste(Image.fromarray(c).convert("RGBA"), (50, 50))
    put(img, p.rotate(rot, Image.BICUBIC, expand=True), x, y, k, pop(t, t0, .4, .25))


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



@lru_cache(1)
def dr():
    return DR.Drone(W, H)


SRC_HOOK = "Photo illustration, not to scale · Photos: Gzzz, Draceane, R. Kasambe, US Navy (K. Melvin)"
PY = 1190 + DR.DEEP                       # height of the tunnel's vanishing point in the drone's world
PV = dict(vx=(230, 1), vy=(235, 1), roll=4, z=1.9) if WIDE else dict(vx=(36, 1), vy=(575, 1), roll=24, z=1.42)


def show(img, a, band=(110, 90)):
    paste(img, a[..., ::-1].copy(), 1.0, band, False)


def climb(D, t, u, e, z, big):
    """camera over the drone's world: u 0 = sea bed and tunnel … 1 = the birds; e = how far it has moved in on the birds"""
    cy = lerp(PY - (120 if WIDE else 460), 498 if WIDE else 346, u); z1 = math.exp(lerp(math.log(1.32 if WIDE else 1.0), math.log(1.86 if WIDE else 2.15), max(e, u ** 2 if WIDE else 0))); z2 = (H / 2) / (cy + 330)
    zoom = (z1 ** 10 + z2 ** 10) ** .1 * big; return zoom, H / 2 + zoom * (PY - cy), CX + zoom * (156 - lerp(540, 562, e))


def chase(t, z, sway=1.0, run=4.6):
    vx = PV["vx"][0] + 16 * math.sin(t * 1.7) * sway; vy = PV["vy"][0] + 20 * math.sin(t * 2.3 + 1) * sway
    return dr().world(t, vx, vy, 60.0, z, PV["roll"] + (2 if WIDE else 4) * math.sin(t * 1.3) * sway, 1.0, run)


# ════════════════════════════════════════════════════════════════════════
#  Opening (both cuts)
# ════════════════════════════════════════════════════════════════════════
def hook(img, t, a):
    """one drone take: chase in front of the train → out of the tunnel → up through the sea → out of the water to the flamingos"""
    b, c = beat("hook", .52), beat("hook", .74); D = dr(); sw = 1 - ramp(t, b - .1, b + .3); z0, z1, z2 = (.62, 1.42, 1.78) if not WIDE else (.8, 1.75, 2.15)
    q = smooth(ramp(t, b - .55, b + .45)); sm = 60.0 if q < .02 else math.exp(lerp(math.log(7), 0, q)); Z0, V0, X0 = climb(D, t, 0, 0, 0, 1)
    vx = lerp(PV["vx"][0], X0, q) + 16 * math.sin(t * 1.7) * sw; vy = lerp(PV["vy"][0], V0, smooth(ramp(t, b - .55, b + .38))) + 20 * math.sin(t * 2.3 + 1) * sw; zoom = lerp(1.0, Z0, q)
    z = keyed([(0, z0), (.75, z1), (b - .1, z2)], t, lambda v: 1 - (1 - v) ** 2) if t < b - .1 else z2 + 4.2 * (t - b + .1) ** 1.5
    if t > b + .2:
        u = smooth(ramp(t, b + .2, c + .85)); e = smooth(ramp(t, c - .15, c + 1.25)); zoom, vy, x = climb(D, t, u, e, z, 1 + .04 * ramp(t, c + .6, c + 2.6)); vx = x + (1 - ramp(t, b + .2, b + .45)) * (vx - x)
    show(img, D.world(t, vx, vy, sm, min(z, 9), lerp(PV["roll"] + (2 if WIDE else 4) * math.sin(t * 1.3), 0, q), zoom))
    if WIDE:
        head(img, "BULLET TRAIN {y}SAMUNDAR ke NEECHE{/} se?!", t, -1, b, y=150, size=84)
    else:
        head(img, "BULLET TRAIN", t, -1, b, y=243, size=88); head(img, "{y}SAMUNDAR ke NEECHE{/} se?!", t, -1, b, y=340, size=80)
    head(img, "{c}BRIDGE{/} kyun nahi?", t, b, c, y=150 if WIDE else 290, size=112 if not WIDE else 100)
    head(img, "Badi wajah… ye {y}PAKSHI!{/}", t, c, y=150 if WIDE else 290, size=100)
    label(img, "Under construction", CX, 960 if WIDE else 1650, t, .25, b - .45, (16, 28, 66), 36, WHITE)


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


# ── satellite of Thane Creek ────────────────────────────────────────────
SB = (72.83, 18.98, 73.09, 19.24)
ROUTE_T = [(72.862, 19.063), (72.885, 19.078), (72.908, 19.094), (72.924, 19.103), (72.945, 19.109), (72.968, 19.115), (72.990, 19.121), (73.010, 19.129), (73.030, 19.139)]


@lru_cache(1)
def _satimg():
    a = cv2.imread(os.path.join(A, "sat.jpg")).astype(np.float32) / 255; a = np.clip((a - .05) * 1.55, 0, 1) ** .88; a = (a * 255).astype(np.uint8); g = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); return cv2.addWeighted(a, 1.25, g, -.25, 0)[..., ::-1].copy()


def satv(img, lon, lat, wdeg, rot=0.0):
    """satellite view centred on lon/lat, wdeg degrees across; returns lon/lat → screen"""
    a = _satimg(); h, w = a.shape[:2]; k = W / (wdeg / .26 * w); px = lambda lo, la: ((lo - SB[0]) / .26 * w, (SB[3] - la) / .26 * h); c = px(lon, lat); M = cv2.getRotationMatrix2D(c, rot, k); M[0, 2] += CX - c[0]; M[1, 2] += H * (.56 if WIDE else .53) - c[1]
    paste(img, cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA if k < .8 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), 1.0, (150, 110), False); return lambda lo, la: tuple(M @ np.array([*px(lo, la), 1.0]))


def part(P, q):
    """the first q (0–1) of a polyline"""
    P = np.array(P, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); s = q * L[-1]; i = int(np.searchsorted(L, s)); return [tuple(p) for p in P[:i]] + ([(float(np.interp(s, L, P[:, 0])), float(np.interp(s, L, P[:, 1])))] if q > 0 else [])


def creek_line(img, scr, t, t0, d=1.4):
    P = [scr(*p) for p in ROUTE_T]; stroke(img, P, (255, 255, 255), 7, .55 * ramp(t, t0 - .5, t0), False); Q = part(P[3:7], ease(ramp(t, t0, t0 + d)))
    if len(Q) > 1:
        stroke(img, Q, YELLOW, 20)
    return P


SATC = "Satellite: Copernicus Sentinel-2, 12 Dec 2026 · Route: approximate"


# ── pictures with room for text (9:16) ─────────────────────────────────
@lru_cache(12)
def _bgd(name):
    a = _photo(name, 2400); s = max(W / a.shape[1], H / a.shape[0]) * 1.1 / 8; a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 7); y, x = (a.shape[0] - H // 8) // 2, (a.shape[1] - W // 8) // 2; return cv2.convertScaleAbs(cv2.resize(a[y:y + H // 8, x:x + W // 8], (W, H), interpolation=cv2.INTER_CUBIC), alpha=.62)


def place_pic(img, a, bg, s, cx, cy, X, Y, feather=150):
    """picture `a` at scale s with its point (cx, cy) at (X, Y); top and bottom melt into the blurred copy"""
    h, w = a.shape[:2]; M = np.float32([[s, 0, X - cx * w * s], [0, s, Y - cy * h * s]]); o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA if s < .8 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); y0, y1 = M[1, 2], M[1, 2] + h * s; yy = np.arange(H, dtype=np.float32); k = np.clip((yy - y0) / feather, 0, 1) * np.clip((y1 - yy) / feather, 0, 1); k = k * k * (3 - 2 * k)
    x0, x1 = M[0, 2], M[0, 2] + w * s; xx = np.arange(W, dtype=np.float32); kx = np.clip((xx - x0) / feather, 0, 1) * np.clip((x1 - xx) / feather, 0, 1) if x0 > 0 or x1 < W else np.ones(W, np.float32); k = (k[:, None] * kx[None] * 255).astype(np.uint8); k3 = cv2.merge([k] * 3)
    paste(img, cv2.add(cv2.multiply(o, k3, scale=1 / 255), cv2.multiply(bg, cv2.bitwise_not(k3), scale=1 / 255)), 1.0, (130, 110), False); return lambda x, y: (M[0, 2] + x * w * s, M[1, 2] + y * h * s)


# ── the machine ─────────────────────────────────────────────────────────
MC, MR = (1010.0, 641.0), 583.0             # the cutter disc in the photo


@lru_cache(1)
def _mat():
    a = cv2.imread(os.path.join(A, "matilda.jpg"))[..., ::-1].copy(); h, w = a.shape[:2]; M = cv2.getRotationMatrix2D(MC, 180, 1.0); b = cv2.warpAffine(a, M, (w, h)); m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (1040, 1005), (1225, 1262), 255, -1); m = cv2.GaussianBlur(m, (0, 0), 5)[..., None] / 255.; c = (a * (1 - m) + b * m).astype(np.uint8)
    c[1215:1275, 1030:1235] = cv2.resize(a[1260:1330, 1030:1235], (205, 60)); c[1200:1290, 1020:1245] = cv2.GaussianBlur(c[1200:1290, 1020:1245], (0, 0), 1.5); return a, c


def machine_pic(img, t, t0, t1, spin=0.0, k0=1.0, k1=1.07, Y=None):
    """the real cutter with two workers for scale (spin = 0), or turning (workers taken out)"""
    a, c = _mat(); src = a
    if spin:
        M = cv2.getRotationMatrix2D(MC, spin, 1.0); rr = cv2.warpAffine(c, M, (c.shape[1], c.shape[0]), flags=cv2.INTER_LINEAR); m = np.zeros(c.shape[:2], np.uint8); cv2.circle(m, (int(MC[0]), int(MC[1])), int(MR - 14), 255, -1, cv2.LINE_AA); m = cv2.merge([cv2.GaussianBlur(m, (0, 0), 3)] * 3); src = cv2.add(cv2.multiply(rr, m, scale=1 / 255), cv2.multiply(c, cv2.bitwise_not(m), scale=1 / 255))
    s = ((1.0 if spin else .72) if WIDE else .86) * lerp(k0, k1, ramp(t, t0, t1)); return place_pic(img, src, _bgd("matilda"), s, .493, .417, CX, Y or (H * (.60 if spin else .565) if WIDE else 950))


def floors(img, scr, t, t0):
    """a ruler with four floors beside the cutter"""
    x, y0 = scr(1600 / 2048, 58 / 1536); _, y1 = scr(0, 1226 / 1536); x = min(x + 26, W - 150); k = ramp(t, t0, t0 + .3); n = 4
    if k <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); dy = (y1 - y0) / n
    for i in range(n):
        q = ramp(t, t0 + i * .16, t0 + i * .16 + .25)
        if dy * q > 40:
            yb = y1 - i * dy; d.rounded_rectangle((x, yb - dy * q + 5, x + 108, yb - 5), 12, fill=(12, 26, 70, 235), outline=YELLOW + (255,), width=5)
            if q >= 1:
                d.text((x + 54, yb - dy / 2), str(i + 1), font=mk.MONT(64, 900), anchor="mm", fill=WHITE)
    img.alpha_composite(lay)


# ── side cut through the machine (drawn, over real textures) ───────────
@lru_cache(1)
def _soilw():
    a = cv2.rotate(cv2.imread(os.path.join(A, "soil.jpg")), cv2.ROTATE_90_CLOCKWISE)[..., ::-1]; a = cv2.resize(a, (1500, 2000), interpolation=cv2.INTER_AREA).astype(np.float32); g = a.mean(2); g = (g - cv2.GaussianBlur(g, (0, 0), 50)) / 60; a = np.concatenate([g, g[:, ::-1]], 1); y = np.linspace(0, 1, 2000)[:, None]; o = np.stack([np.interp(y, [0, .5, 1], v) for v in ((96, 92, 50), (74, 68, 36), (54, 48, 26))], 2); return np.clip(o * (1 + .34 * a)[..., None], 0, 255).astype(np.uint8)


@lru_cache(1)
def _mudtex():
    g = np.random.default_rng(3); o = np.zeros((600, 600), np.float32); k = 1.0
    for n in (6, 12, 24, 48, 96):
        c = g.random((n, n)).astype(np.float32); c = np.vstack([c, c[:1]]); c = np.hstack([c, c[:, :1]]); o += k * cv2.resize(c, (600, 600), interpolation=cv2.INTER_CUBIC); k *= .6
    o = (o - o.min()) / np.ptp(o); return np.stack([lerp(94, 188, o), lerp(60, 132, o), lerp(30, 76, o)], 2).astype(np.uint8)


@lru_cache(1)
def _seaw():
    a = cv2.imread(os.path.join(A, "sea.jpg"))[1000:2350, :, ::-1]; return cv2.resize(a, (W, int(W * a.shape[0] / a.shape[1])), interpolation=cv2.INTER_AREA)


def cyl(h, col, lo=.35, hi=1.25):
    y = np.linspace(-1, 1, h)[:, None]; l = np.clip(hi * np.sqrt(np.clip(1 - (y + .32) ** 2 / 1.75, 0, 1)), lo, 1.35) + .30 * np.exp(-((y + .45) / .10) ** 2); return np.clip(np.array(col, float)[None, None] * l[..., None], 0, 255)


def sidecut(img, t, zoom=1.0, fx=.60, press=0.0, seal=0.0, ringq=1.0, v=70):
    """returns the key positions; fx = where the cutter face stands (0–1 of the width)"""
    a = np.zeros((H, W, 3), np.uint8); bed = int(H * (.36 if WIDE else .40)); yc = int(H * (.665 if WIDE else .585)); R = int(H * .205) if WIDE else 235; xf = int(W * fx); off = v * t
    so = _soilw(); x0 = int(off * 1.0) % 1500; a[:] = np.roll(so, -x0, 1)[:H, :W] if W <= 3000 else 0
    se = _seaw(); y0 = max(0, se.shape[0] - bed - 20 - (260 if WIDE else 300)); w_ = se[y0:y0 + bed + 20]; xx = np.arange(W, dtype=np.float32)[None]; yy = np.arange(w_.shape[0], dtype=np.float32)[:, None]; w_ = cv2.remap(w_, np.clip(xx + 5 * np.sin(yy * .03 - t * 2.4), 0, W - 1).astype(np.float32), np.repeat(yy + 0 * xx, 1, 0).astype(np.float32), cv2.INTER_LINEAR)
    ed = bed + 10 * np.sin((np.arange(W) + off) * .013) + 6 * np.sin((np.arange(W) + off) * .037 + 1); m = np.clip((ed[None] - np.arange(w_.shape[0])[:, None]) / 3 + .5, 0, 1)[..., None]; a[:w_.shape[0]] = (w_ * m + a[:w_.shape[0]] * (1 - m)).astype(np.uint8)
    # finished tunnel: concrete rings
    sh, xs = int(R * 1.45), xf - int(R * .80); xb = xs - sh; T = int(R * .13); lin = cyl(2 * R, (150, 154, 156), .30, 1.02); inner = cyl(2 * R - 2 * T, (96, 100, 106), .22, .82); xe = max(0, xb + int(R * .35)); seg = int(R * .62); ph = int(off) % seg
    a[yc - R:yc + R, :xe] = lin.astype(np.uint8); a[yc - R + T:yc + R - T, :xe] = inner.astype(np.uint8)
    jo = [x for x in range(xe - ph if ph else xe, -seg, -seg)]
    for x in jo:
        if 0 <= x < W: cv2.line(a, (x, yc - R), (x, yc - R + T), (40, 42, 46), 4); cv2.line(a, (x, yc + R - T), (x, yc + R), (40, 42, 46), 4); cv2.line(a, (x, yc - R + T), (x, yc + R - T), (58, 62, 68), 2, cv2.LINE_AA)
    # shield: steel tube, bulkhead, jacks
    st = cyl(2 * R + 12, (120, 128, 138), .34, 1.12); x0, x1 = max(0, xb), xs; a[yc - R - 6:yc + R + 6, x0:x1] = st.astype(np.uint8); ii = cyl(2 * R - 20, (62, 68, 78), .3, .9); a[yc - R + 10:yc + R - 10, x0:x1] = ii.astype(np.uint8)
    for f in (-.72, -.26, .26, .72):
        y = int(yc + f * R); L = int(R * (.52 + .10 * math.sin(t * 1.6))); cv2.rectangle(a, (max(0, xb + int(R * .10)), y - 9), (xs - int(R * .5), y + 9), (196, 202, 210), -1); cv2.rectangle(a, (xs - int(R * .5) - L // 2, y - 17), (xs - int(R * .16), y + 17), (232, 160, 40), -1); cv2.rectangle(a, (xs - int(R * .5) - L // 2, y - 17), (xs - int(R * .16), y - 11), (255, 205, 110), -1)
    cy_ = cyl(int(R * .56), (205, 170, 70), .4, 1.1).astype(np.uint8); a[yc - cy_.shape[0] // 2:yc - cy_.shape[0] // 2 + cy_.shape[0], xs - int(R * .62):xs] = cy_
    # chamber full of slurry, then the cutter wheel
    mt = _mudtex(); X, Y = np.meshgrid(np.arange(xs, xf + 1), np.arange(yc - R - 4, yc + R + 4)); sw = 22 * np.sin(Y * .02 + t * 3); a[yc - R - 4:yc + R + 4, xs:xf + 1] = mt[(Y + (t * 130 * np.sign(np.sin(X * .07))).astype(int)) % 600, (X * 2 + sw.astype(int)) % 600]
    cv2.rectangle(a, (xs - 9, yc - R), (xs + 9, yc + R), (218, 224, 232), -1); cw = int(R * .17); cv2.rectangle(a, (xf - cw, yc - R - 9), (xf, yc + R + 9), (222, 176, 24), -1)
    for i in range(9):
        y = int(yc + (R - 4) * math.sin(t * 1.5 + i * math.pi * 2 / 9)); fr = math.cos(t * 1.5 + i * math.pi * 2 / 9) > 0; cv2.rectangle(a, (xf - cw + 6, y - 9), (xf - 4, y + 9), (60, 44, 20) if fr else (150, 112, 18), -1)
        if fr: cv2.ellipse(a, (xf + 4, y), (12, 19), 0, 0, 360, (196, 204, 212), -1, cv2.LINE_AA)
    # the ground just in front, wet and cut
    fr_ = np.exp(-np.arange(90) / 34.)[None, :, None] * .55; x1 = min(W, xf + 14 + 90); reg = a[yc - R:yc + R, xf + 14:x1].astype(np.float32); f3 = fr_[:, :x1 - xf - 14]; a[yc - R:yc + R, xf + 14:x1] = (reg * (1 - f3) + np.array([150, 104, 60.]) * f3).astype(np.uint8)
    if zoom != 1.0:
        M = np.float32([[zoom, 0, xf * (1 - zoom)], [0, zoom, yc * (1 - zoom)]]); a = cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    paste(img, a, 1.0, (130, 100), False); X_ = lambda x: xf + (x - xf) * zoom; return dict(xf=xf, xs=X_(xs), xb=X_(xb), yc=yc, R=R * zoom, bed=bed, T=T, joints=jo, xe=xe)


def forces(img, g, t, t0, t1):
    """blue: water pushing; orange: slurry pushing back with the same force"""
    n = 4; p = .5 + .5 * math.sin(t * 5)
    for i in range(n):
        y = g["yc"] + (i - (n - 1) / 2) * g["R"] * .46; L = g["R"] * (.62 + .08 * p)
        if t > t0: arrow(img, g["xf"] + 40 + L, y, g["xf"] + 40, y, (70, 190, 255), 13, ramp(t, t0 + i * .08, t0 + i * .08 + .3))
        if t > t1: arrow(img, g["xs"] + g["R"] * .08, y + g["R"] * .10, g["xf"] - g["R"] * .20, y + g["R"] * .10, (255, 225, 60), 13, ramp(t, t1 + i * .08, t1 + i * .08 + .3))


def credit(img, text, t, t0, until=None):
    """small truth tag"""
    x, y = (W - 230, 1000) if WIDE else (CX, 1690); tput(img, pill_sprite(text, 28 if WIDE else 32, (16, 28, 66), WHITE), x, y, fade(t, t0, until), 1.0, "tag")


# ════════════════════════════════════════════════════════════════════════
#  Reel
# ════════════════════════════════════════════════════════════════════════
def creek(img, t, a):
    photo(img, "aerial", t, a - .3, T(("end", "creek")) + .4, (1.02, 1.14), .42, .55, to=(.60, .60), sat=1.45)
    b = beat("creek", .42); head(img, "MUMBAI ki {y}THANE CREEK", t, a + .1, b, size=84); head(img, "Hazaaron {y}FLAMINGO!", t, b, size=104)
    sub(img, "Exam question at the end!", t, a + .4, None, y=1600, bg=YELLOW, size=42)


def seven(img, t, a):
    b, c = beat("seven", .40), beat("seven", .72); q = ease(ramp(t, a - .1, b + .7)); scr = satv(img, lerp(72.965, 72.958, q), lerp(19.115, 19.110, q), lerp(.19, .105, q), lerp(0, -6, q)); P = creek_line(img, scr, t, b, 1.3)
    x, y = scr(72.945, 19.135); S.radar(img, x, y, t, (255, 130, 170), 1.2, 150); label(img, "FLAMINGO SANCTUARY", x, y - 110, t, a + .15, None, (255, 170, 200))
    if t > b + 1.2:
        m = P[5]; label(img, "7 KM", (P[3][0] + P[6][0]) / 2, m[1] + 100, t, b + 1.2, None, YELLOW, 64)
    head(img, "Upar {y}FLAMINGO{/}…", t, a, b, size=108); head(img, "neeche {y}7 KM{/} ki TUNNEL!", t, b, size=88); credit(img, "Reason: NHSRCL, bullet train company", t, b + .4)


def machine(img, t, a):
    b, c = beat("machine", .33), beat("machine", .62); scr = machine_pic(img, t, a - .3, T(("end", "machine")) + .4)
    floors(img, scr, t, c); head(img, "Khodne wali {y}MACHINE", t, a, b, size=88); head(img, "{y}3,200 TON!", t, b, c, size=140); head(img, "Munh = {y}4 FLOOR!", t, c, size=112)
    credit(img, "Photo: a similar machine", t, a + .3)


def mud(img, t, a):
    b, c = beat("mud", .42), beat("mud", .72); g = sidecut(img, t - a, lerp(1.0, 1.08, ramp(t, a, a + 5)), .64); forces(img, g, t, a + .35, b + .15)
    label(img, "PAANI", g["xf"] + 200, g["yc"] - g["R"] - 74, t, a + .4, None, (120, 200, 255), 46); label(img, "KEECHAD", (g["xs"] + g["xf"]) / 2 - 45, g["yc"] - g["R"] - 74, t, b + .15, None, ORANGE, 46)
    head(img, "Paani {c}ANDAR{/} kyun nahi?", t, a, b, size=88); head(img, "{y}KEECHAD{/} ka PRESSURE!", t, b, size=88); credit(img, "Simplified drawing", t, a + .3)


@lru_cache(2)
def options_card():
    w, h = 920, 790; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s); m = 30 + w / 2
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((m - 240, 62, m + 240, 138), 38, fill=ORANGE); d.text((m, 100), "EXAM QUESTION", font=mk.MONT(44, 900), anchor="mm", fill=WHITE)
    d.text((m, 200), "India ki pehli underwater metro", font=mk.MONT(48, 900), anchor="mm", fill=NAVY); d.text((m, 264), "kis nadi ke neeche hai?", font=mk.MONT(48, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(("Yamuna", "Hooghly", "Sabarmati", "Godavari")):
        y = 332 + i * 116; d.rounded_rectangle((78, y, w - 18, y + 96), 48, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 162, y + 84), fill=NAVY); d.text((126, y + 48), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((196, y + 48), o, font=mk.MONT(52, 850), anchor="lm", fill=NAVY)
    return s


def ask_s(img, t, a):
    show(img, chase(t, 0.0, .8, 3.0)); tput(img, options_card(), CX, 910, fade(t, a), pop(t, a, .4, .08), "options", 1.0)
    sub(img, "Comment your answer!", t, beat("ask_s", .80), y=1450, bg=YELLOW, size=58)


# ════════════════════════════════════════════════════════════════════════
#  YouTube
# ════════════════════════════════════════════════════════════════════════
def tease(img, t, a):
    b, c = beat("tease", .40), beat("tease", .68); e = T(("end", "tease")) + .7
    def dive():
        q = smooth(ramp(t, c - .3, e - .9)); s_ = smooth(ramp(t, e - 1.5, e + .2)); zoom, vy, vx = climb(dr(), t, .62 * (1 - q), 0, 0, 1); sm = math.exp(lerp(0, math.log(7), s_)) if s_ < .985 else 60.0
        show(img, dr().world(t, lerp(vx, CX - 200, s_), lerp(vy, 330, s_), sm, 0.0, 0, lerp(zoom, 1.0, s_), -2.2))
    def cut_():
        g = sidecut(img, t - b, 1.04, .62); forces(img, g, t, b + .2, 1e9)
    shots(img, t, [(a - 1, lambda: machine_pic(img, t, a - .3, b + .4, (t - a) * 16 + .01)), (b, cut_), (c - .1, dive)])
    head(img, "Tunnel {y}KHODTE{/} kaise hain?", t, a, b); head(img, "Paani {c}ANDAR{/} kyun nahi aata?", t, b, c); head(img, "Chalo… {y}NEECHE!", t, c, e - .2)


STN = [("Mumbai", 72.863, 19.06), ("Thane", 73.03, 19.17), ("Virar", 72.85, 19.46), ("Boisar", 72.79, 19.80), ("Vapi", 72.93, 20.37), ("Bilimora", 72.99, 20.77), ("Surat", 72.94, 21.19), ("Bharuch", 73.02, 21.69), ("Vadodara", 73.18, 22.31), ("Anand", 72.95, 22.58), ("Ahmedabad", 72.60, 23.02), ("Sabarmati", 72.58, 23.10)]


def stations(img, scr, t, t0, d=.09):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    for i, (n, lo, la) in enumerate(STN):
        k = ramp(t, t0 + i * d, t0 + i * d + .2)
        if k > 0:
            x, y, _ = scr(lo, la); r_ = 9 + 6 * k; dd.ellipse((x - r_, y - r_, x + r_, y + r_), fill=WHITE + (int(255 * k),), outline=ORANGE + (int(255 * k),), width=5)
    img.alpha_composite(lay)


def route(img, t, a):
    b, c = beat("route", .42), beat("route", .80); e = T(("end", "route")) + .3; vw = V2(74.6, 21.25, 12.6, 7, 80)
    scr, cam_, lv = mapv(img, t, [(a - .2, INDIA_V), (a + .7, INDIA_V), (b + .3, vw), (e, V2(vw[0], 21.25, 12.1, 7, 79))]); P = [scr(lo, la)[:2] for _, lo, la in STN]; stroke(img, part(P, ease(ramp(t, b - .1, b + 1.6))), YELLOW, 11); stations(img, scr, t, c)
    dx = 190 if WIDE else 170
    if t > b - .2: label(img, "MUMBAI", P[0][0] - dx, P[0][1], t, b - .2, bg=ORANGE, size=40); label(img, "AHMEDABAD", P[-1][0] - dx - 60, P[-1][1] - 6, t, b + 1.3, bg=ORANGE, size=40)
    head(img, "India ki {y}PEHLI{/} bullet train line", t, a, b); head(img, "{y}508 KM", t, b, c); head(img, "508 KM, {y}12 STATIONS", t, c)


def time(img, t, a):
    b = beat("time", .55); fit(img, vframe("e5", t - a + .2, True), 1.03, sat=1.12); head(img, "Speed: {y}320 KMPH", t, a, b); head(img, "Poora safar: {y}LAGBHAG 2 GHANTE", t, b); credit(img, "Footage: Shinkansen, Japan", t, a + .3)


def above(img, t, a):
    b, c = beat("above", .50), beat("above", .74); e = T(("end", "above")) + .8
    def dive():
        q = smooth(ramp(t, b - .1, e)); zoom, vy, vx = climb(dr(), t, lerp(1.0, .0, q), 1 - smooth(ramp(t, b, b + 1.2)), 0, 1); show(img, dr().world(t, vx, vy, 1.0, .55 + .35 * ramp(t, c, e), 0, zoom))
    shots(img, t, [(a - 1, lambda: photo(img, "viaduct", t, a - .3, b + .4, (1.05, 1.5), .45, .62, to=(.55, .55))), (b, dive)])
    head(img, "{y}90%{/} line zameen ke UPAR", t, a, b); head(img, "Mumbai ke paas… {y}NEECHE!", t, b)
    sub(img, "On pillars (viaduct)", t, a + .5, b)


def because(img, t, a):
    q = ease(ramp(t, a - .3, a + 2.4)); scr = satv(img, 72.965, 19.115, lerp(.26, .20, q)); x, y = scr(72.975, 19.09); S.radar(img, x, y, t, CYAN, 1.0, 130); label(img, "THANE CREEK", x + 260, y, t, a + .5, bg=(120, 200, 255), size=44); label(img, "MUMBAI", *scr(72.885, 19.12), t, a + .2, bg=ORANGE, size=40); label(img, "NAVI MUMBAI", *scr(73.045, 19.08), t, a + .3, bg=ORANGE, size=40)
    head(img, "Raaste mein {c}THANE CREEK!", t, a)


def ramsar(img, t, a):
    b = beat("ramsar", .52); photo(img, "aerial", t, a - .3, T(("end", "ramsar")) + .4, (1.05, 1.18), .40, .58, to=(.60, .62), sat=1.45); head(img, "{y}FLAMINGO{/} SANCTUARY", t, a, b); head(img, "{y}RAMSAR SITE{/} since 2022", t, b); sub(img, "Ramsar site = wetland of international importance", t, b + .4, size=38)


def kutch(img, t, a):
    b, c = beat("kutch", .40), beat("kutch", .66); e = T(("end", "kutch")) + .3; scr, cam_, lv = mapv(img, t, [(a - .2, V2(74.5, 23.6, 27, 12, 82)), (e, V2(74.5, 23.6, 25.6, 11, 82))]); m = scr(72.97, 19.1)[:2]
    for n, lo, la, t0, dx, dy in (("KUTCH", 70.0, 23.75, b - .2, 0, -70), ("SAMBHAR", 75.05, 26.9, c, 0, -66)):
        p = scr(lo, la)[:2]; mid = ((p[0] + m[0]) / 2 + (-90 if lo < 72 else 110), (p[1] + m[1]) / 2); Q = [((1 - s_) ** 2 * p[0] + 2 * s_ * (1 - s_) * mid[0] + s_ * s_ * m[0], (1 - s_) ** 2 * p[1] + 2 * s_ * (1 - s_) * mid[1] + s_ * s_ * m[1]) for s_ in np.linspace(0, .95, 30)]
        G = part(Q, ease(ramp(t, t0 + .2, t0 + 1.3)))
        if len(G) > 3: stroke(img, G[:-1], (255, 140, 175), 10); arrow(img, *G[-3], *G[-1], (255, 140, 175), 10)
        if t > t0: S.radar(img, *p, t, (255, 140, 175), 1.2, 70); label(img, n, p[0] + dx, p[1] + dy, t, t0, bg=(255, 170, 200), size=44)
    label(img, "THANE CREEK", m[0] - (230 if WIDE else 0), m[1] + (0 if WIDE else 70), t, a + .2, bg=(120, 200, 255), size=40); head(img, "Flamingo {y}KAHAN SE{/} aate hain?", t, a, b); head(img, "Gujarat aur Rajasthan se!", t, b)


def official(img, t, a):
    b, c = beat("official", .36), beat("official", .70); e = T(("end", "official")) + .4
    shots(img, t, [(a - 1, lambda: photo(img, "flock", t, a - .3, c + .5, (1.02, 1.14), .5, .62, to=(.52, .66))), (c, lambda: photo(img, "mang", t, c - .2, e, (1.05, 1.13), .5, .55))])
    head(img, "Bullet train company ({y}NHSRCL{/}) ne kaha:", t, a, b, size=70); head(img, "Pakshi aur mangroves {y}DISTURB NA HON", t, b, c, size=78); head(img, "Isliye… {y}TUNNEL!", t, c)


def total(img, t, a):
    b = beat("total", .52); q = ramp(t, a - .2, a + 4.5); scr = satv(img, 72.946, 19.103, lerp(.255, .222, ease(q))); P = [scr(*p) for p in ROUTE_T]; stroke(img, part(P, ease(ramp(t, a + .1, a + 1.4))), WHITE, 12)
    if t > b: stroke(img, part(P[3:7], ease(ramp(t, b, b + .9))), YELLOW, 22)
    label(img, "MUMBAI (BKC)", P[0][0] + 215, P[0][1] + 24, t, a + .2, bg=ORANGE); label(img, "SHILPHATA", P[-1][0] + 40, P[-1][1] - 62, t, a + 1.1, bg=ORANGE)
    if t > b: label(img, "7 KM", (P[3][0] + P[6][0]) / 2, (P[3][1] + P[6][1]) / 2 + 84, t, b + .4, bg=YELLOW, size=52)
    head(img, "Total tunnel: {y}21 KM", t, a, b); head(img, "Creek ke neeche: {y}7 KM", t, b)


def eighty(img, t, a):
    b = beat("eighty", .60); e = T(("end", "eighty")); show(img, chase(t, keyed([(a, 1.35), (a + 1, 1.7), (e, 1.95)], t), 1.0, 5.2)); q = ramp(t, a + .6, e - .5); w = 1100; x0, y0 = CX - w / 2, 900
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = fade(t, a + .3); d.rounded_rectangle((x0 - 20, y0 - 24, x0 + w + 20, y0 + 24), 24, fill=(8, 18, 50, int(215 * k))); d.rounded_rectangle((x0, y0 - 9, x0 + 12 + (w - 12) * q, y0 + 9), 9, fill=YELLOW + (int(255 * k),)); img.alpha_composite(lay)
    label(img, "0 km", x0 - 20 - 70, y0, t, a + .3); label(img, "7 km", x0 + w + 20 + 70, y0, t, a + .3)
    head(img, "7 KM… {y}320 KMPH{/} par", t, a, b); head(img, "sirf {y}80 SECOND!", t, b, size=110); sub(img, "Agar ek hi train ho; do trains par max 250 kmph", t, b + .2, y=990, size=32)


def deep(img, t, a):
    """profile: creek on the left, Parsik Hill on the right; the deepest point is under the hill"""
    b, c = beat("deep", .46), beat("deep", .74); sky = _photo("viaduct", 2400); sky = cv2.resize(sky[:int(sky.shape[0] * .46)], (W, int(H * .66)), interpolation=cv2.INTER_LINEAR); o = np.zeros((H, W, 3), np.uint8); o[:sky.shape[0]] = sky; so = _soilw(); x = np.arange(W, dtype=np.float32); y = np.arange(H, dtype=np.float32)[:, None]; g0 = 560.0
    top = g0 - 330 * np.exp(-((x - 1330) / 250) ** 2) - 120 * np.exp(-((x - 1640) / 170) ** 2) - 6 * np.sin(x * .05) - 5 * np.sin(x * .13) - 4 * np.sin(x * .31); cr = np.clip(np.minimum((x - 130) / 90, (760 - x) / 90), 0, 1); top = top + 85 * cr * cr * (3 - 2 * cr); m = np.clip((y - top[None]) / 2 + .5, 0, 1)[..., None]; s2 = so[:H, 300:300 + W].astype(np.float32) * 1.15
    gr = np.exp(-np.clip(y - top[None], 0, 999) / 16)[..., None] * (x > 780)[None, :, None]; s2 = s2 * (1 - gr) + np.array([54, 104, 40.]) * (.8 + .5 * (s2.mean(2, keepdims=True) / 110)) * gr; o = o * (1 - m) + s2 * m
    wa = ((y > g0 + 3 * np.sin(x * .03 + t * 3)[None]) & (y < top[None])).astype(np.float32)[..., None]; o = o * (1 - wa) + np.array([34, 112, 132.]) * wa; paste(img, np.clip(o, 0, 255).astype(np.uint8), 1.0, (130, 60), False)
    ty = lambda X: 745 + 25 * math.sin(X / 420); stroke(img, [(X, ty(X)) for X in range(-20, W + 40, 40)], (190, 198, 206), 46, 1, False); stroke(img, [(X, ty(X)) for X in range(-20, W + 40, 40)], (30, 34, 44), 32, 1, False); xs = -200 + (t - a) * 420
    stroke(img, [(X, ty(X)) for X in np.linspace(xs, xs + 260, 12)], (0, 168, 150), 20, 1, False)
    label(img, "THANE CREEK", 445, 480, t, a + .2, bg=(120, 200, 255), size=40)
    if t > b: label(img, "PARSIK HILL", 1330, 180 + 14, t, b + .1, bg=(150, 225, 130), size=40)
    if t > c - .2: k = ramp(t, c - .2, c + .4); arrow(img, 1330, 262, 1330, lerp(270, ty(1330) - 30, k), RED, 12); label(img, "114 METRE", 1330 + 200, 560, t, c, bg=RED, size=52, fg=WHITE)
    if t < b: head(img, "Sabse gehra point… {c}PAANI KE NEECHE?", t, a, b, y=100, size=74)
    head(img, "Nahi! {y}PAHAD KE NEECHE!", t, b, y=100 if t < b else 100, size=74, x=640, mw=900); credit(img, "Drawing, not to scale", t, a + .3)


def shaft(img, t, a):
    b, c = beat("shaft", .30), beat("shaft", .66); e = T(("end", "shaft")) + .4
    shots(img, t, [(a - 1, lambda: photo(img, "pit", t, a - .3, c + .5, (1.0, 1.10), .5, .30, to=(.5, .62))), (c, lambda: photo(img, "backup", t, c - .3, e, (1.02, 1.12), .4, .5, to=(.6, .5)))])
    if a + .2 < t < c + .3: k = ramp(t, b, b + .7) * (1 - ramp(t, c - .2, c)); arrow(img, 1560, 260, 1560, lerp(270, 860, ramp(t, b, b + .7)), YELLOW, 14, k); label(img, "39 METRE", 1700, 560, t, b + .3, c, YELLOW, 48)
    head(img, "Pehle {y}39 METRE{/} gehra gaddha", t, a, c); head(img, "Machine {y}PARTS{/} mein neeche utri", t, c); credit(img, "Photo: similar site, Copenhagen", t, a + .3)


def tbm(img, t, a):
    b, c = beat("tbm", .42), beat("tbm", .72); e = T(("end", "tbm")) + .4; photo(img, "shield", t, a - .3, e, (1.0, 1.14), .42, .55, to=(.55, .55)); head(img, "{y}T{/}unnel {y}B{/}oring {y}M{/}achine ({y}TBM{/})", t, a, b); head(img, "Wazan: {y}3,200 TON", t, b, c); head(img, "Lambai: {y}96 METRE", t, c); sub(img, "Lagbhag 4 railway coaches jitni lambi", t, c + .2); credit(img, "Photo: similar machine", t, a + .3, c)


def cutter(img, t, a):
    b = beat("cutter", .60); e = T(("end", "cutter")) + .4
    shots(img, t, [(a - 1, lambda: machine_pic(img, t, a - .3, b + .5, (t - a + .4) * 20, 1.0, 1.12)), (b, lambda: floors(img, machine_pic(img, t, b - .3, e, 0, 1.0, 1.03), t, b + .35))])
    head(img, "Gol {y}CUTTER{/} zameen kaat-ta hai", t, a, b); head(img, "4 FLOOR jitna {y}OONCHA!", t, b); credit(img, "Photo: similar machine", t, a + .3)


def slurry(img, t, a):
    b, c = beat("slurry", .22), beat("slurry", .64); g = sidecut(img, t - a, lerp(1.02, 1.22, ramp(t, a, a + 6)), .60); forces(img, g, t, a + .2, b + .4); y = g["yc"] - g["R"] - 50
    label(img, "PAANI + MITTI", g["xf"] + 260, y, t, a + .3, bg=(120, 200, 255), size=40); label(img, "SLURRY (keechad)", (g["xs"] + g["xf"]) / 2 - 60, y, t, b + .5, bg=ORANGE, size=40)
    head(img, "Aur {c}PAANI?", t, a, b); head(img, "{y}KEECHAD{/} bharo, PRESSURE ke saath", t, b, c); head(img, "Wahi paani ko {y}BAHAR{/} rokta hai!", t, c); credit(img, "Simplified drawing", t, a + .3)


def wall(img, t, a):
    b = beat("wall", .45); e = T(("end", "wall")) + .4
    shots(img, t, [(a - 1, lambda: photo(img, "segment", t, a - .3, b + .5, (1.04, 1.12), .5, .5)), (b, lambda: photo(img, "lining", t, b - .3, e, (1.02, 1.16), .5, .55))])
    head(img, "Machine khud {y}DEEWAR{/} lagati hai", t, a, b); head(img, "{y}CONCRETE{/} ki gol deewar", t, b); credit(img, "Photo: similar tunnels", t, a + .3)


def seal(img, t, a):
    q = ease(ramp(t, a - .2, a + 1.6)); g = sidecut(img, 1.0, 1.0, .95, v=0); z = lerp(1.0, 3.6, q); jx = [x for x in g["joints"] if 300 < x < W - 700] or [600]; X = min(jx, key=lambda x: abs(x - 800)); Y = g["yc"] - g["R"] + g["T"] / 2
    arr = np.asarray(img.convert("RGB")); sx, sy = lerp(X, CX, q), lerp(Y, 560, q); M = np.float32([[z, 0, sx - z * X], [0, z, sy - z * Y]]); img.paste(Image.fromarray(cv2.warpAffine(arr, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)).convert("RGBA"), (0, 0))
    k = ramp(t, a + 1.0, a + 1.5); h = g["T"] * z * .34
    for i, dy in enumerate((-.26, .26)):
        kk = ramp(t, a + 1.0 + i * .3, a + 1.4 + i * .3)
        if kk > 0: y = sy + dy * g["T"] * z; stroke(img, [(sx, y - h / 2 * kk), (sx, y + h / 2 * kk)], (25, 28, 36), 34, 1, False); stroke(img, [(sx, y - h / 2 * kk + 6), (sx, y + h / 2 * kk - 6)], (255, 120, 40), 14, 1, False)
    if k > 0:
        for i in range(3): x = sx + (i - 1) * 90; arrow(img, x, sy - g["T"] * z * .5 - 130 - 14 * math.sin(t * 5), x, sy - g["T"] * z * .5 - 18, (90, 200, 255), 12, k)
        label(img, "PAANI", sx + 230, sy - g["T"] * z * .5 - 80, t, a + 1.1, bg=(120, 200, 255), size=42); label(img, "RUBBER SEAL × 2", sx + 330, sy, t, a + 1.4, bg=ORANGE, size=42)
    head(img, "Har jod mein {y}DOUBLE RUBBER SEAL", t, a, size=78); credit(img, "Simplified drawing", t, a + .3)


def tube(img, t, a):
    b = beat("tube", .50); e = T(("end", "tube")) + .4
    def two():
        paste(img, _bgd("lining").copy(), 1.0, (130, 110), False); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for x in (CX - 330, CX + 330): d.ellipse((x - 230, 330, x + 230, 790), fill=(20, 26, 44, 255), outline=(200, 206, 214, 255), width=26); d.rectangle((x - 60, 700, x - 44, 716), fill=(210, 218, 226, 255)); d.rectangle((x + 44, 700, x + 60, 716), fill=(210, 218, 226, 255)); d.line((x - 150, 720, x + 150, 720), fill=(120, 128, 140, 255), width=8)
        img.alpha_composite(lay); label(img, "TRACK 1", CX - 330, 560, t, a + .2, None, WHITE, 40); label(img, "TRACK 2", CX + 330, 560, t, a + .4, None, WHITE, 40)
    def one_():
        q = ramp(t, b - .3, e); zoom, vy, vx = climb(dr(), t, 0, 0, 0, 1); zoom = lerp(1.32, 1.42, q); vx = CX - zoom * 344; vy = 560 - zoom * 160; show(img, dr().world(t, vx, vy, 1.0, lerp(.42, .80, ease(q)), 0, zoom, 3.0))
        label(img, "TRACK 1", vx + 200 * zoom, vy + 455 * zoom, t, b + .4, None, YELLOW, 38); label(img, "TRACK 2", vx + 500 * zoom, vy + 455 * zoom, t, b + .6, None, YELLOW, 38)
    shots(img, t, [(a - 1, two), (b, one_)]); head(img, "Metro: aksar {c}2 ALAG{/} tunnel", t, a, b); head(img, "Yahan {y}1 TUNNEL, 2 TRACK!", t, b)


def natm(img, t, a):
    b, c = beat("natm", .38), beat("natm", .80); photo(img, "natm", t, a - .3, T(("end", "natm")) + .5, (1.03, 1.22), .52, .55, to=(.60, .60)); head(img, "{y}5 KM{/} ka hissa alag tareeke se", t, a, b)
    head(img, "{y}N{/}ew {y}A{/}ustrian {y}T{/}unnelling {y}M{/}ethod", t, b, size=78); sub(img, "NATM · naam yaad rakhna!", t, c, y=860, bg=YELLOW, size=50); credit(img, "Photo: Gotthard tunnel, Switzerland", t, a + .3)


def trap(img, t, a):
    fit(img, vframe("metro", .85 * (t - a) + .1, True), 1.02, sat=1.1); b = beat("trap", .40); head(img, "Exam ka {y}TRAP!", t, a, b, size=110); head(img, "Kolkata Metro bhi {c}PAANI KE NEECHE?", t, b, size=80); credit(img, "Footage: Kolkata Metro", t, a + .3)


def hooghly(img, t, a):
    b = beat("hooghly", .52); e = T(("end", "hooghly")) + .4
    def cmp_():
        img.alpha_composite(Image.fromarray(_bgd("aerial")).convert("RGBA")); framed(img, "howrah", 500, 540, 700, 470, t, b - .2, .5, .5, -1.5); framed(img, "run", 1420, 540, 700, 470, t, b + .3, .62, .55, 1.5)
        label(img, "UNDERWATER (nadi)", 500, 850, t, b, None, (120, 200, 255), 42); label(img, "UNDERSEA (samundar)", 1420, 850, t, b + .5, None, YELLOW, 42); sub(img, "Kolkata Metro, Hooghly", t, b + .2, y=930, x=500, size=34); sub(img, "Bullet train, Thane Creek", t, b + .7, y=930, x=1420, size=34)
    shots(img, t, [(a - 1, lambda: fit(img, live("howrah", t, .56), lerp(1.04, 1.14, ramp(t, a - .3, b + .5)), .5, .5)), (b, cmp_)])
    head(img, "Haan! {y}HOOGHLY{/} nadi ke neeche", t, a, b); head(img, "India ki {y}PEHLI UNDERSEA{/} rail tunnel!", t, b, size=78)


def status(img, t, a):
    b, c = beat("status", .32), beat("status", .66); photo(img, "lining", t, a - .3, T(("end", "status")) + .4, (1.16, 1.02), .5, .55); head(img, "Kaam {y}KAHAN TAK{/} pahuncha?", t, a, b); x0, w = CX - 560, 1120; k = fade(t, b)
    if k > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); y = 830; d.rounded_rectangle((x0 - 24, y - 60, x0 + w + 24, y + 60), 40, fill=(8, 18, 50, int(225 * k))); d.rounded_rectangle((x0, y - 26, x0 + w, y + 26), 26, fill=(70, 84, 120, int(255 * k))); q = ease(ramp(t, b + .1, b + 1.0)); d.rounded_rectangle((x0, y - 26, x0 + max(52, w * 5 / 21 * q), y + 26), 26, fill=(60, 205, 120, int(255 * k))); img.alpha_composite(lay)
        label(img, "5 km khud chuka (NATM)", x0 + 230, 715, t, b + .4, None, (150, 235, 180), 38); label(img, "16 km: 2 TBM khod rahi hain", x0 + w - 236, 715, t, c, None, YELLOW, 38)
    head(img, "5 KM {y}KHUD CHUKA,{/} 16 KM baaki", t, b); credit(img, "Status: July 2026 · Photo: similar tunnel", t, a + .3)


def open_(img, t, a):
    b, c = beat("open", .40), beat("open", .68); e = T(("end", "open")) + .3; vw = V2(74.0, 21.0, 5.2, 4, 74); scr, cam_, lv = mapv(img, t, [(a - .2, V2(74.2, 21.15, 9.4, 5.4, 78)), (b + .3, vw), (e, V2(74.0, 21.0, 4.9, 4, 73))]); P = [scr(lo, la)[:2] for _, lo, la in STN]; stroke(img, P, WHITE, 8, .7, False); stroke(img, part(P[5:7][::-1], ease(ramp(t, a + .3, a + 1.2))), YELLOW, 18)
    label(img, "SURAT", P[6][0] - 150, P[6][1], t, a + .3, bg=ORANGE, size=46); label(img, "BILIMORA", P[5][0] - 180, P[5][1], t, a + .8, bg=ORANGE, size=46); head(img, "Sabse pehle: {y}SURAT se BILIMORA", t, a, c); head(img, "Target: {y}AUGUST 2027", t, c, size=104); framed(img, "run2", 1430, 620, 620, 420, t, a + .9, .70, .56, 1.5)


def cost(img, t, a):
    b, c = beat("cost", .30), beat("cost", .64); photo(img, "mang2", t, a - .3, T(("end", "cost")) + .4, (1.04, 1.18), .5, .55, sat=.85); head(img, "Par ek {y}SACH{/} ye bhi hai…", t, a, b); head(img, "Bombay High Court ne permission di:", t, b, c, size=72); head(img, "Lagbhag {y}22,000 MANGROVES{/} katenge", t, c, size=80); credit(img, "Order: December 2022, poori line ke liye", t, b)


def plant(img, t, a):
    photo(img, "mang", t, a - .3, T(("end", "plant")) + .9, (1.16, 1.04), .5, .55); head(img, "Shart: {y}1.1 LAKH{/} naye paudhe!", t, a, size=96); sub(img, "Mangroves lagane honge", t, a + .8)


def quiz_bg(img, t, a):
    photo(img, "pinkf", t, a - .3, a + 16, (1.42, 1.60), .70, .36); sub(img, "Algae aur shrimp se pink rang", t, beat("answer", .45), T(("end", "answer")) + .3, y=930, x=700, size=46, bg=(255, 170, 200))


def exam_card(n):
    w, rh = 1460, 104; h = 130 + rh * len(EXAM_CARD) + 24; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200)); s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "BULLET TRAIN EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (k, v) in enumerate(EXAM_CARD[:n]):
        y = 190 + i * rh
        if i % 2 == 0: d.rounded_rectangle((60, y, 20 + w, y + rh - 8), 18, fill=(238, 243, 252))
        d.text((92, y + rh / 2 - 4), k, font=mk.MONT(38, 700), anchor="lm", fill=(70, 84, 120)); f = mk.MONT(40, 900); d.text((w - 12, y + rh / 2 - 4), v, font=f, anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


def card(img, t, a):
    img.alpha_composite(Image.fromarray(_bgd("aerial")).convert("RGBA")); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 + 20, ease(ramp(t, a - .02, a + .4)), 1, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008, bg=YELLOW, size=32)


def back(img, t, a):
    """the opening again, from the birds down to the train"""
    b, c = beat("back", .36), beat("back", .72); q = smooth(ramp(t, b - .5, b + 1.5)); zoom, vy, vx = climb(dr(), t, 1 - q, 1 - smooth(ramp(t, b - .4, b + .6)), 0, 1); show(img, dr().world(t, vx, vy, 1.0, .40 + .55 * ease(ramp(t, b + .4, c + 2.5)), 0, zoom, 3.2))
    head(img, "Upar {y}FLAMINGO…", t, a, b, y=150); head(img, "neeche {y}BULLET TRAIN!", t, b, c, y=150); head(img, "Aap isme {y}BAITHOGE?", t, c, y=150)


def one(name, fn, src=ILL):
    def f(img, t, k, a):
        fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Flamingo ka PINK rang", "kis wajah se hota hai?", ("Dhoop (sunlight)", "Paani (water)", "Khana (food)", "Umar (age)"), 2)
PHO = "Photo illustration, not to scale · Photos: Wikimedia Commons"
SCENES = sorted([
    one("hook", hook, SRC_HOOK), one("creek", creek, "Photo: Santanujeetroy (CC BY-SA 4.0)"), one("seven", seven, SATC), one("machine", machine, "Photo: Erikt9 (CC BY-SA 3.0) · Facts: PIB, NHSRCL"), one("mud", mud, "Slurry TBM (Mixshield) · Simplified, not to scale"), one("ask_s", ask_s, "Photo illustration · Tunnel photo: Draceane (CC BY-SA 3.0)"),
    one("tease", tease, PHO), one("route", route, "Source: PIB, June 2026 · " + MAPSRC), one("time", time, "Source: PIB · Footage: Wikimedia Commons (CC BY 3.0)"), one("above", above, "Source: PIB · Photo: Wikimedia Commons (CC BY 4.0)"),
    one("because", because, SATC), one("ramsar", ramsar, "Photo: Santanujeetroy (CC BY-SA 4.0)"), one("kutch", kutch, MAPSRC), one("official", official, "Source: NHSRCL · Photos: Wander-earth, Dr. Raju Kasambe (CC BY-SA 4.0)"), one("total", total, "Source: PIB · " + SATC),
    one("eighty", eighty, "7 km at 320 kmph = 79 seconds (our calculation) · Photo illustration"), one("deep", deep, "Source: NHSRCL"), one("shaft", shaft, "Source: PIB · Photos: Leif Jørgensen (CC BY-SA 4.0)"), one("tbm", tbm, "Source: PIB · Photo: Leif Jørgensen (CC BY-SA 4.0)"), one("cutter", cutter, "Cutter: 13.6 m (PIB) · Photo: Erikt9 (CC BY-SA 3.0)"),
    one("slurry", slurry, "Slurry TBM (Mixshield) · Not to scale"), one("wall", wall, "Photos: Näringsdepartementet (CC BY 2.0), Yann Caradec (CC BY-SA 2.0)"), one("seal", seal, "Source: NHSRCL · Not to scale"), one("tube", tube, "One tube, 13.1 m (PIB) · " + ILL), one("natm", natm, "Source: PIB · Photo: Cooper.ch (CC BY-SA 2.5)"),
    one("trap", trap, "Footage: Kolkata Metro (CC0)"), one("hooghly", hooghly, "Photos: Ibrahim Husain Meraj (CC BY-SA 3.0), Cheng-en Cheng (CC BY-SA 2.0)"), one("status", status, "Source: PIB, NHSRCL · Photo: Yann Caradec (CC BY-SA 2.0)"), one("open", open_, "Photo: MaedaAkihiko (CC BY-SA 4.0) · " + MAPSRC), one("cost", cost, "Source: Bombay High Court · Photo: Dr. Raju Kasambe (CC BY-SA 4.0)"), one("plant", plant, "Photo: Dr. Raju Kasambe (CC BY-SA 4.0)"),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="KHANA!")], "Photo: Dr. Raju Kasambe (CC BY-SA 4.0)"),
    one("card", card, None), one("back", back, SRC_HOOK),
    scene(999, "map", cam=[(0.0, INDIA_V)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
