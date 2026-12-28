"""India's first AI police station (being built), Hyderabad. Voice parvati_excited. 28 Dec 2026.
Real photos (assets/credits.json); the 3D head is rendered by studio/blender_head.py and is nobody in particular. Every text goes through tput() → check_text.py."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk, paths
from script import EXAM_CARD, N

HIGHLIGHT, BORDERS = {}, []
ZOOMS = [(48.0, 116.0, -20.0, 54.0), (72.0, 84.0, 14.0, 23.0)]
NO_END_CARD = ("short",)
SOFT_CUTS, TEXT_K = True, 1.0         # calm fades between scenes (feedback 28 Dec: pictures changed too fast)
END_CREDIT = "ANI · NewsMeter · Deccan Chronicle · Photos: Wikimedia Commons (credits in the description)"
ILL = "AI scene: 3D illustration"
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
    for tag in ():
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




# ── the 3D head ─────────────────────────────────────────────────────────
HD = os.environ.get("HEAD_DIR", os.path.join(CACHE, "head")); RED_, CYAN_ = (255, 58, 48), (70, 215, 255)
_LIN = (np.arange(256) / 255.0) ** 2.2


@lru_cache(10)
def _hl(name, layer):
    if "|" in name:                                             # between two half-degree frames
        x, y, f = name.split("|"); return cv2.addWeighted(cv2.imread(f"{HD}/{x}_{layer}.jpg"), 1 - float(f), cv2.imread(f"{HD}/{y}_{layer}.jpg"), float(f), 0)
    return cv2.imread(f"{HD}/{name}_{layer}.jpg")


def _hname(deg):
    deg = (deg + 180) % 360 - 180
    if abs(deg) < 19.5: i = math.floor(deg * 2); return "f%+04d|f%+04d|%.2f" % (i * 5, i * 5 + 5, deg * 2 - i)
    return "f%+04d" % (round(deg * 2) * 5) if abs(deg) <= 20 else "a%03d" % ((round(deg / 3) * 3) % 360)


def headpic(deg, key=.9, rim=1.0, red=0.0, blue=0.0, wire=0.0, scan=None, solid=1.0, wcol=(70, 215, 255)):
    """premultiplied RGB + alpha of the head; scan = 0…1 height of the scan line (above it the head is solid, below it wire)"""
    n = _hname(deg); L = lambda l: _hl(n, l); acc = np.zeros((1350, 1080, 3), np.float32)
    for l, v in (("key", key), ("rim", rim), ("red", red), ("blue", blue)):
        if v > .01: acc += cv2.LUT(L(l), (_LIN * v).astype(np.float32))
    w = L("wire"); al = w[..., 1].astype(np.float32) / 255; wi = w[..., 0].astype(np.float32) / 255; y = np.arange(1350, dtype=np.float32)[:, None] / 1350; m = np.full((1350, 1), solid, np.float32); wk = np.full((1350, 1), wire, np.float32)
    if scan is not None:
        up = np.clip((scan - y) / .02 + .5, 0, 1); m = up * solid + (1 - up) * .16; wk = np.clip(1 - np.abs(y - scan) / .22, 0, 1) * (y < scan) + (1 - up) * .9
    acc = acc * m[..., None] + wi[..., None] * wk[..., None] * (np.array(wcol[::-1]) / 255.0) ** 2.2 * 1.5
    if scan is not None: acc += np.exp(-((y - scan) / .006) ** 2)[..., None] * al[..., None] * np.array([1, .85, .45]) * 1.3
    f = np.clip((.965 - y) / .16, 0, 1); f = (f * f * (3 - 2 * f)); o = np.clip(acc, 0, 1) ** (1 / 2.2) * 255 * f[..., None]
    return o[..., ::-1], al * f


def put_head(a, deg, X, Y, s, **kw):
    """draw the head into frame `a` (uint8 RGB): (X, Y) = middle of the face"""
    o, al = headpic(deg, **kw); M = np.float32([[s, 0, X - 540 * s], [0, s, Y - 560 * s]]); o4 = cv2.warpAffine(np.dstack([o, al * 255]).clip(0, 255).astype(np.uint8), M, (W, H), flags=cv2.INTER_AREA if s < .9 else cv2.INTER_LINEAR)
    return cv2.add(cv2.multiply(a, cv2.merge([cv2.bitwise_not(o4[..., 3])] * 3), scale=1 / 255), o4[..., :3])


@lru_cache(4)
def _studio(red=False):
    """dark room behind the head, with soft light spots from the street photo"""
    a = _photo("street", 1500); s = max(W / a.shape[1], H / a.shape[0]) / 8; b = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(b, (0, 0), 6); y, x = (b.shape[0] - H // 8) // 2, (b.shape[1] - W // 8) // 2; b = cv2.resize(b[y:y + H // 8, x:x + W // 8], (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32); g = b.mean(2, keepdims=True) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((xx - CX) / (W * .62), (yy - H * .5) / (H * .52)); o = (np.array([10, 22, 46.]) + g * np.array([34, 70, 112.])) * np.clip(1.25 - r * .85, .16, 1)[..., None]; return np.clip(o, 0, 255).astype(np.uint8)


# ── camera overlay (HUD) ────────────────────────────────────────────────
def hud(img, t, col=CYAN_, k=1.0, cam="CAM 07"):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = col + (int(235 * k),); m, L = (54, 90) if WIDE else (56, 110); y0, y1 = (54, H - 54) if WIDE else (420, 1500)
    for x, y, sx, sy in ((m, y0, 1, 1), (W - m, y0, -1, 1), (m, y1, 1, -1), (W - m, y1, -1, -1)): d.line(((x, y + sy * L), (x, y), (x + sx * L, y)), fill=c, width=7, joint="curve")
    img.alpha_composite(lay)


def box(img, x0, y0, x1, y1, col, k=1.0, w=6, tag=None, size=30):
    """a detection box with cut corners"""
    if k <= .01: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = tuple(col) + (int(255 * k),); L = min(x1 - x0, y1 - y0) * .28
    d.rectangle((x0, y0, x1, y1), outline=tuple(col) + (int(90 * k),), width=max(2, w // 3))
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)): d.line(((x, y + sy * L), (x, y), (x + sx * L, y)), fill=c, width=w, joint="curve")
    img.alpha_composite(lay)


# people and things in the street photo (0–1 of the picture): detection boxes stay neutral, nobody real is ever marked as a suspect
SEEN = [(.318, .672, .508, .985), (.468, .700, .545, .925), (.522, .690, .590, .840), (.612, .610, .905, .975), (.335, .680, .385, .765), (.905, .690, .998, .930)]


def street(img, t, zoom, fx, fy, mosaic=0.0):
    a = _photo("street", 2400); h, w = a.shape[:2]; s = max(W / w, H / h) * zoom; vw, vh = W / s, H / s; cx = min(max(fx * w, vw / 2), w - vw / 2); cy = min(max(fy * h, vh / 2), h - vh / 2); M = np.float32([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]]); o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR if s > .8 else cv2.INTER_AREA)
    o = cv2.convertScaleAbs(o, alpha=1.0)
    if mosaic > .02:
        n = int(lerp(6, 64, mosaic)); q = cv2.resize(cv2.resize(o, (W // n, H // n), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST); o = cv2.addWeighted(o, 1 - min(1, mosaic * 3), q, min(1, mosaic * 3), 0)
    paste(img, o, 1.0, (150, 120), False); return lambda x, y: (M[0, 2] + x * w * s, M[1, 2] + y * h * s)


# ════════════════════════════════════════════════════════════════════════
#  Opening: CCTV street → the AI locks on → a 3D head turns to YOU → match → police lights
# ════════════════════════════════════════════════════════════════════════
def hook(img, t, a):
    b, c = beat("hook", .30), beat("hook", .62); e = T(("end", "hook")); t1 = b - .25; HX, HYY, HS = (CX, 610, .80) if WIDE else (CX, 985, 1.18)      # t1: the picture turns into the head
    if t < t1 + .30:
        q = ramp(t, 0, t1 + .25); z = math.exp(lerp(math.log(1.04), math.log(5.2 if not WIDE else 4.2), q ** 2.6)); u = ease(ramp(t, .15, t1 + .1)); scr = street(img, t, z, lerp(.50, .402, u), lerp(.56, .725, u), ramp(t, t1 - .15, t1 + .28))
        hk = 1 - ramp(t, t1 - .1, t1 + .15)
        for i, (x0, y0, x1, y1) in enumerate(SEEN):
            p, r = scr(x0, y0), scr(x1, y1); k = ramp(t, -.2 + i * .07, i * .07) * (1 if i == 0 else 1 - ramp(t, t1 - .45, t1 - .25)); box(img, *p, *r, CYAN_ if i else WHITE, k * hk, 6 if i else 8)
        hud(img, t)
    label(img, "CCTV CAMERA", CX, 985 if WIDE else 1585, t, -1, t1, WHITE)
    k = ease(ramp(t, t1, t1 + .30))
    if k > 0:
        turn = keyed([(t1, 162.0), (b + .95, 9.0), (e + .4, -9.0)], t, lambda v: 1 - (1 - v) ** 2.4) if t < b + .95 else lerp(9.0, -9.0, smooth(ramp(t, b + .95, e + .9)))
        sc = lerp(-.02, 1.02, ramp(t, t1 + .05, b + .95)); lock = ramp(t, b + .85, b + 1.05); po = smooth(ramp(t, c - .15, c + .35)); w1 = .5 + .5 * math.sin((t - c) * 5.2 - .6); w2 = 1 - w1
        bg = _studio().copy()
        if po > 0:                                             # police lights: slow, soft swings (no flicker)
            xx = np.linspace(0, 1, W)[None, :, None]; gl = (np.array([255, 30, 24.]) * w1 * np.clip(1 - xx * 1.7, 0, 1) + np.array([24, 70, 255.]) * w2 * np.clip(xx * 1.7 - .7, 0, 1)) * .42 * po; bg = cv2.add(bg, np.broadcast_to(gl, (H, W, 3)).astype(np.uint8))
        f = put_head(bg, turn, HX, HYY, HS * (1 + .05 * ramp(t, t1, e + .5)), key=lerp(.95, .22, po), rim=lerp(1.0, .6, po), red=1.5 * po * w1, blue=1.7 * po * w2, wire=.42 * lock * (1 - .55 * po), wcol=RED_, scan=None) if sc >= 1 else put_head(bg, turn, HX, HYY, HS * (1 + .05 * ramp(t, t1, e + .5)), key=.95, rim=1.0, scan=sc)
        paste(img, f, k, (140, 120), False); hud(img, t, tuple(int(lerp(u, v, lock)) for u, v in zip(CYAN_, RED_)), k)
        g = lerp(1.35, 1.0, ease(ramp(t, b + .55, b + 1.0))); bw, bh = 330 * HS * g, 400 * HS * g; box(img, HX - bw, HYY - bh, HX + bw, HYY + bh * .82, tuple(int(lerp(u, v, lock)) for u, v in zip(CYAN_, RED_)), ramp(t, b + .45, b + .65), 10)
    head(img, "{c}AI{/} ne galti se…", t, -1, b - .1, y=150 if WIDE else 290, size=104)
    head(img, "AAPKO {r}CHOR{/} bol diya?!", t, b - .1, c, y=150 if WIDE else 290, size=92)
    head(img, "Kya {y}POLICE{/} pakad legi?", t, c, y=150 if WIDE else 290, size=92)
    if t > b + .8: label(img, "MATCH: 98%", HX, HYY + 400 * HS * .82 + (20 if WIDE else 74), t, b + .95, None, RED_, 40 if WIDE else 56, WHITE)


def one(name, fn, src=ILL):
    def f(img, t, k, a):
        fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


SCENES = sorted([one("hook", hook, "Dramatised · 3D illustration · Photo: Daniyal2404 (CC BY-SA 4.0)")], key=lambda s: s["line"])
