"""India's first AI police station (being built), Hyderabad. Voice parvati_excited. 28 Dec 2026.
Real photos (assets/credits.json); the 3D head is rendered by studio/blender_head.py and is nobody in particular. Every text goes through tput() → check_text.py."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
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
    for tag in [f[:-4] for f in sorted(os.listdir(os.path.join(A, "v"))) if f.endswith(("_wide.mp4", "_tall.mp4")[not WIDE])]:
        src = os.path.join(A, "v", tag + ".mp4"); d = os.path.join(CACHE, tag)
        if os.path.exists(src) and not glob.glob(d + "/*.jpg"):
            os.makedirs(d, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-q:v", "2", d + "/%04d.jpg"], check=True)
        NF[tag] = (d, len(glob.glob(d + "/*.jpg")))


NF = {}
_extract()


def _heads():
    """assets/head/<layer>.mp4 + names.json → the head pictures (once)"""
    import json, subprocess, glob
    d, src = os.path.join(CACHE, "head"), os.path.join(A, "head")
    if os.environ.get("HEAD_DIR") or glob.glob(d + "/*_wire.jpg") or not os.path.exists(src): return
    os.makedirs(d, exist_ok=True); names = json.load(open(src + "/names.json"))
    for l in ("key", "rim", "red", "blue", "wire"):
        subprocess.run(["ffmpeg", "-v", "error", "-i", f"{src}/{l}.mp4", "-q:v", "2", f"{d}/{l}-%04d.jpg"], check=True)
        for i, n in enumerate(names, 1): os.replace(f"{d}/{l}-{i:04d}.jpg", f"{d}/{n}_{l}.jpg")


_heads()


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
    """dark room behind the head: the same night city as the CCTV shot, far out of focus"""
    b = cv2.GaussianBlur(cv2.resize(vframe(CC, 0), (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 14); b = cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32); g = b.mean(2, keepdims=True) / 255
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


# ════════════════════════════════════════════════════════════════════════
#  Opening: a CCTV camera turns and looks at YOU → into its lens → a 3D head turns round → match → police lights
CC = "cctv_wide" if WIDE else "cctv_tall"; LENS = __import__("json").load(open(os.path.join(A, "v", CC + ".json")))      # lens circle (x, y, r) in every frame


def hook(img, t, a):
    b, c = beat("hook", .30), beat("hook", .62); e = T(("end", "hook")); t1 = b - .25; HX, HYY, HS = (CX, 610, .80) if WIDE else (CX, 985, 1.18); t2 = t1 + .12; RF = 1150 if WIDE else 1120      # t2: the lens fills the picture
    f = min(max(t, 0) / t2, 1) * (len(LENS) - 1); i = min(int(f), len(LENS) - 2); lx, ly, lr = (lerp(u, v, f - i) for u, v in zip(LENS[i], LENS[i + 1])); g = ramp(t, t2, t2 + .30); lr *= (RF / lr) ** (g * (2 - g)) if g else 1
    turn = keyed([(t1, 162.0), (b + .95, 9.0), (e + .4, -9.0)], t, lambda v: 1 - (1 - v) ** 2.4) if t < b + .95 else lerp(9.0, -9.0, smooth(ramp(t, b + .95, e + .9)))
    sc = lerp(-.02, 1.02, ramp(t, t1 + .05, b + .95)); lock = ramp(t, b + .85, b + 1.05); po = smooth(ramp(t, c - .15, c + .35)); w1 = .5 + .5 * math.sin((t - c) * 5.2 - .6); w2 = 1 - w1; k = ease(ramp(t, t1 - .32, t1 + .02))
    if k > 0:
        bg = _studio().copy(); m = min(1, lr / RF); X, Y, s = lerp(lx, HX, g), lerp(ly, HYY, g), HS * m * (1 + .05 * ramp(t, t1, e + .5))
        if po > 0:                                             # police lights: slow, soft swings (no flicker)
            xx = np.linspace(0, 1, W)[None, :, None]; gl = (np.array([255, 30, 24.]) * w1 * np.clip(1 - xx * 1.7, 0, 1) + np.array([24, 70, 255.]) * w2 * np.clip(xx * 1.7 - .7, 0, 1)) * .42 * po; bg = cv2.add(bg, np.broadcast_to(gl, (H, W, 3)).astype(np.uint8))
        o = put_head(bg, turn, X, Y, s, key=lerp(.95, .22, po), rim=lerp(1.0, .6, po), red=1.5 * po * w1, blue=1.7 * po * w2, wire=.42 * lock * (1 - .55 * po), wcol=RED_) if sc >= 1 else put_head(bg, turn, X, Y, s, key=.95, rim=1.0, scan=sc)
    if g < 1:                                                  # the camera, with the head inside its lens
        n = min(int(round(f)), len(LENS) - 1); x0, y0, r0 = LENS[n]; v = vframe(CC, n / 30 + 1e-4); z = lr / r0      # nearest frame, moved so its lens sits exactly where it should (no double image)
        v = cv2.warpAffine(v, np.float32([[z, 0, lx - z * x0], [0, z, ly - z * y0]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if k > 0:
            q = 4; mk_ = np.zeros((H // q, W // q), np.uint8); cv2.circle(mk_, (int(lx / q), int(ly / q)), int(lr * .97 / q), 255, -1, cv2.LINE_AA); mk_ = cv2.resize(cv2.GaussianBlur(mk_, (0, 0), max(1.0, lr * .05 / q)), (W, H)); al = cv2.merge([cv2.convertScaleAbs(mk_, alpha=k)] * 3)
            glass = cv2.multiply(cv2.multiply(v, al, scale=1 / 255), np.full_like(v, 255), scale=.55 * (1 - g) / 255); o = cv2.add(cv2.add(cv2.multiply(v, 255 - al, scale=1 / 255), cv2.multiply(o, al, scale=1 / 255)), glass)
        else: o = v
    paste(img, o, 1.0, (150, 120), False)
    col = tuple(int(lerp(u, v, lock)) for u, v in zip(CYAN_, RED_)); hk = ramp(t, t2 + .15, t2 + .4)
    if hk > 0: hud(img, t, col, hk)
    z = lerp(1.35, 1.0, ease(ramp(t, b + .55, b + 1.0))); bw, bh = 330 * HS * z, 400 * HS * z; box(img, HX - bw, HYY - bh, HX + bw, HYY + bh * .82, col, ramp(t, b + .45, b + .65), 10)
    head(img, "{c}AI{/} ne galti se…", t, -1, b - .1, y=150 if WIDE else 290, size=104)
    head(img, "AAPKO {r}CHOR{/} bol diya?!", t, b - .1, c, y=150 if WIDE else 290, size=92)
    head(img, "Kya {y}POLICE{/} pakad legi?", t, c, y=150 if WIDE else 290, size=92)
    if t > b + .8: label(img, "MATCH: 98%", HX, HYY + 400 * HS * .82 + (20 if WIDE else 74), t, b + .95, None, RED_, 40 if WIDE else 56, WHITE)


def stroke(img, pts, col, width, a=1.0, glow=True):
    if len(pts) < 2 or a <= 0:
        return
    m = np.zeros((H, W), np.uint8); cv2.polylines(m, [(np.clip(np.array(pts, float), -9000, 9000) * 16).round().astype(np.int32).reshape(-1, 1, 2)], False, 255, max(1, int(width)), cv2.LINE_AA, 4)
    if glow:
        g = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4), (W, H)); img.paste(Image.new("RGBA", (W, H), (4, 10, 30, 255)), (0, 0), Image.fromarray(cv2.convertScaleAbs(g, alpha=.7 * a)))
    img.paste(Image.new("RGBA", (W, H), col + (255,)), (0, 0), Image.fromarray(cv2.convertScaleAbs(m, alpha=a)))


def part(P, q):
    """the first q (0–1) of a polyline"""
    P = np.array(P, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); s = q * L[-1]; i = int(np.searchsorted(L, s)); return [tuple(p) for p in P[:i]] + ([(float(np.interp(s, L, P[:, 0])), float(np.interp(s, L, P[:, 1])))] if q > 0 else [])


def _bgd(name):
    a = _photo(name, 2400); s = max(W / a.shape[1], H / a.shape[0]) * 1.1 / 8; a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 7); y, x = (a.shape[0] - H // 8) // 2, (a.shape[1] - W // 8) // 2; return cv2.convertScaleAbs(cv2.resize(a[y:y + H // 8, x:x + W // 8], (W, H), interpolation=cv2.INTER_CUBIC), alpha=.62)


def place_pic(img, a, bg, s, cx, cy, X, Y, feather=150):
    """picture `a` at scale s with its point (cx, cy) at (X, Y); top and bottom melt into the blurred copy"""
    h, w = a.shape[:2]; M = np.float32([[s, 0, X - cx * w * s], [0, s, Y - cy * h * s]]); o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA if s < .8 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); y0, y1 = M[1, 2], M[1, 2] + h * s; yy = np.arange(H, dtype=np.float32); k = np.clip((yy - y0) / feather, 0, 1) * np.clip((y1 - yy) / feather, 0, 1); k = k * k * (3 - 2 * k)
    x0, x1 = M[0, 2], M[0, 2] + w * s; xx = np.arange(W, dtype=np.float32); kx = np.clip((xx - x0) / feather, 0, 1) * np.clip((x1 - xx) / feather, 0, 1) if x0 > 0 or x1 < W else np.ones(W, np.float32); k = (k[:, None] * kx[None] * 255).astype(np.uint8); k3 = cv2.merge([k] * 3)
    paste(img, cv2.add(cv2.multiply(o, k3, scale=1 / 255), cv2.multiply(bg, cv2.bitwise_not(k3), scale=1 / 255)), 1.0, (130, 110), False); return lambda x, y: (M[0, 2] + x * w * s, M[1, 2] + y * h * s)


def credit(img, text, t, t0, until=None):
    """small truth tag"""
    x, y = (W - 230, 1000) if WIDE else (CX, 1690); tput(img, pill_sprite(text, 28 if WIDE else 32, (16, 28, 66), WHITE), x, y, fade(t, t0, until), 1.0, "tag")


SFX = "_wide" if WIDE else "_tall"
GREEN_ = (60, 205, 120)


def clip(img, name, t, t0, t1, p0=0.0, p1=1.0, zoom=1.0, dx=0, dy=0, k=1.0, dim=1.0, band=(120, 100), f=lambda q: q, soft=0):
    """a 3D scene: plays from p0 to p1 of its length between t0 and t1"""
    d, n = NF[name + SFX]; a = vframe(name + SFX, lerp(p0, p1, f(ramp(t, t0, t1))) * (n - 1) / 30, True)
    if zoom != 1 or dx or dy: a = cv2.warpAffine(a, np.float32([[zoom, 0, W / 2 - zoom * W / 2 + dx], [0, zoom, H / 2 - zoom * H / 2 + dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if dim != 1: a = cv2.convertScaleAbs(a, alpha=dim)
    if soft:                                                   # the top melts away, so printed words never sit behind the headline
        q = np.clip((np.arange(H, dtype=np.float32) - soft * .72) / (soft * .5), 0, 1); m = cv2.merge([np.repeat((q * 255).astype(np.uint8)[:, None], W, 1)] * 3); b = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H)); a = cv2.add(cv2.multiply(a, m, scale=1 / 255), cv2.multiply(cv2.convertScaleAbs(b, alpha=.45), 255 - m, scale=1 / 255))
    paste(img, a, k, band, False)


@lru_cache(64)
def chip(text, font, size, bg=WHITE, fg=NAVY):
    f = ImageFont.truetype(os.path.join(A, "fonts", font + ".ttf"), size) if font else mk.MONT(size, 850); x0, y0, x1, y1 = f.getbbox(text); w, h = int(x1 - x0 + size * 1.2), int(size * 1.85); s = Image.new("RGBA", (w + 24, h + 28), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((12, 16, 12 + w, 16 + h), h // 2, fill=(0, 0, 0, 150)); s = s.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(s); d.rounded_rectangle((12, 8, 12 + w, 8 + h), h // 2, fill=bg + (255,)); d.text((12 + w / 2 - (x0 + x1) / 2, 8 + h / 2 - (y0 + y1) / 2), text, font=f, fill=fg); return s


@lru_cache(4)
def _station(side):
    a = _photo("station", side); v = np.arange(256) / 255.0; return cv2.LUT(a, np.clip((v ** .66) * 262 - 6, 0, 255).astype(np.uint8))      # lift the dark front


def station(img, t, t0, t1, z=(1.0, 1.5), to=(.66, .80)):
    q = ease(ramp(t, t0, t1)); fit(img, _station(2400), lerp(z[0], z[1], q), lerp(.5, to[0], q), lerp(.55, to[1], q), band=(150, 110))


def hyd_map(img, t, t0, t1):
    scr, cam, lv = mapv(img, t, [(t0, INDIA_V), (t0 + .25, INDIA_V), (t1, V2(78.4, 17.35, 5.2, 4.2, 74))]); x, y, _ = scr(78.45, 17.42); return x, y


def pin(img, x, y, t, t0, col=RED_, r=16):
    k = ramp(t, t0, t0 + .2)
    if k <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); q = ((t - t0) * .8) % 1; R = r + 60 * q; d.ellipse((x - R, y - R, x + R, y + R), outline=col + (int(200 * (1 - q) * k),), width=6); d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * k),), outline=(255, 255, 255, int(255 * k)), width=5); img.alpha_composite(lay)


# ════════════════════════════════════════════════════════════════════════
#  Reel
def first(img, t, a):
    c = beat("first", .50); e = T(("end", "first")) + .4
    def m():
        x, y = hyd_map(img, t, a - .2, c); pin(img, x, y, t, a + .5); label(img, "HYDERABAD", x, y - 78, t, a + .55, c + .2, ORANGE, 50)
    def s(): fit(img, _station(2400), lerp(1.0, 1.05, ramp(t, c - .3, e)), .652, .62, band=(150, 110))
    shots(img, t, [(a - .3, m), (c - .28, s)], .62)
    head(img, "{y}HYDERABAD{/} mein ban raha hai…", t, a, c); head(img, "India ka PEHLA {c}AI THANA!", t, c, size=88); sub(img, "Panjagutta Police Station", t, c + .3)


def kiosk_s(img, t, a):
    b = beat("kiosk_s", .45); clip(img, "kiosk", t, a - .3, T(("end", "kiosk_s")) + .3, 0, 1, f=lambda q: q ** .8); head(img, "Reception par {y}KIOSK", t, a, b); head(img, "Lagbhag {y}10 BHASHAON{/} mein!", t, b, size=88); sub(img, "Setu kiosk: AI translate karega", t, b + .2, y=1655, size=46)


def write_s(img, t, a):
    b = beat("write_s", .62); clip(img, "papers", t, a - .3, T(("end", "write_s")) + .4, soft=470); head(img, "{y}FIR{/} aur {y}CHARGESHEET", t, a, b); head(img, "{c}AI{/} madad karega!", t, b)


def heads_row(img, t, a, lock, wrong=None):
    """a wall of 3D heads; the scan stops on the middle one"""
    bg = _studio().copy(); L = ((-2, .40), (2, .40), (-1, .62), (1, .62), (0, 1.0)) if WIDE else ((-1, .52), (1, .52), (0, 1.0)); q = ramp(t, a - .3, a + 6)
    for i, s in L:
        X = CX + i * (400 if WIDE else 390) * (1 - .06 * q); S0 = (.78 if WIDE else 1.0) * s; Y = (620 if WIDE else 1010) - (1 - s) * (120 if WIDE else 330); lk = ramp(t, lock, lock + .2) if i == 0 else 0
        deg = {0: lerp(-58, 0, smooth(ramp(t, a - .2, lock + .1))) + 5 * math.sin(max(0, t - lock) * .9)}.get(i, i * 26 + 22 * math.sin(t * .8 + i * 1.7)); bg = put_head(bg, deg, X, Y, S0 * (1 + .04 * q), key=.95 if i == 0 else .42, rim=1.0 if i == 0 else .75, wire=(.55 * lk if wrong is None or t < wrong else .5) if i == 0 else .28, wcol=RED_ if i == 0 and wrong is not None and t >= wrong else CYAN_, solid=1 if i == 0 else .75)
    paste(img, bg, 1.0, (140, 120), False); col = RED_ if wrong is not None and t >= wrong else CYAN_; HS = .78 if WIDE else 1.0; Y = 620 if WIDE else 1010; g = lerp(1.5, 1.0, ease(ramp(t, lock - .3, lock + .1))); box(img, CX - 330 * HS * g, Y - 400 * HS * g, CX + 330 * HS * g, Y + 330 * HS * g, col, ramp(t, lock - .3, lock - .1), 10); return Y + 330 * HS


def face_s(img, t, a):
    b = beat("face_s", .62); c = beat("face_s", .84); y = heads_row(img, t, a, b - .7, b + .1); head(img, "Police ka {y}PLAN", t, a, a + 1.2); head(img, "CCTV se {c}CHEHRA{/} pehchaanna", t, a + 1.2, b, size=86); head(img, "Par match {r}GALAT{/} hua… toh?", t, b, size=86)
    label(img, "MATCH?", CX, y + 70, t, b - .55, b + .05, CYAN_, 56); label(img, "GALAT MATCH?", CX, y + 70, t, b + .15, None, RED_, 56, WHITE)


def steps(img, t, items, x, y, dy, size):
    for i, (txt, t0, col, fg) in enumerate(items):
        k = ease(ramp(t, t0, t0 + .3))
        if k > 0: tput(img, chip(txt, None, size, col, fg), x, y + i * dy + (1 - k) * 40, k, 1.0, "step%d" % i)
        if i and t > t0:
            stroke(img, [(x, y + (i - 1) * dy + size * 1.12), (x, y + (i - 1) * dy + size * 1.12 + (dy - size * 2.25) * k)], WHITE, 8, k, False)


def rule_s(img, t, a):
    b = beat("rule_s", .28); c = lerp(a, T(("end", "rule_s")), .68); bg = put_head(_studio().copy(), 6 * math.sin(t * .7), CX, 760, .80, key=.9, rim=1, wire=.45 * (1 - ramp(t, b + .4, b + .8)), wcol=CYAN_); paste(img, bg, 1, (140, 120), False)
    head(img, "RULE: pehle {y}INSAAN{/} check karega!", t, a, size=84); steps(img, t, (("1  AI ka match", a + .15, CYAN_, NAVY), ("2  INSAAN check karega", b, YELLOW, NAVY), ("3  Phir koi ACTION", c, GREEN_, WHITE)), CX, 1240, 150, 58); credit(img, "Hyderabad Police ka plan", t, a + .3)


@lru_cache(2)
def options_card():
    w, h = 920, 790; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s); m = 30 + w / 2
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((m - 240, 62, m + 240, 138), 38, fill=ORANGE); d.text((m, 100), "EXAM QUESTION", font=mk.MONT(44, 900), anchor="mm", fill=WHITE)
    d.text((m, 200), "Online FIR (e-FIR) ko", font=mk.MONT(48, 900), anchor="mm", fill=NAVY); d.text((m, 264), "kitne din mein sign karna hai?", font=mk.MONT(48, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(("1 din", "3 din", "7 din", "15 din")):
        y = 332 + i * 116; d.rounded_rectangle((78, y, w - 18, y + 96), 48, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 162, y + 84), fill=NAVY); d.text((126, y + 48), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((196, y + 48), o, font=mk.MONT(52, 850), anchor="lm", fill=NAVY)
    return s


def ask_s(img, t, a):
    b = beat("ask_s", .20); c = beat("ask_s", .80); clip(img, "phone", t, a - .3, S.CUT.dur, 0, 1, f=lambda q: q ** .7); q = ease(ramp(t, b + .45, b + .95)); head(img, "ONLINE FIR ko {y}SIGN{/} karna hai", t, a, None, size=84)
    if q > 0: tput(img, options_card(), CX, 1195 + (1 - q) * 160, q, 1, "options")
    sub(img, "Comment your answer!", t, c, y=1690, bg=YELLOW)


# ════════════════════════════════════════════════════════════════════════
#  YouTube
def tease(img, t, a):
    c = beat("tease", .60); e = T(("end", "tease")) + .4; b = beat("tease", .40)
    shots(img, t, [(a - .3, lambda: clip(img, "cuffs", t, a - .3, c + .3, .1, .85)), (c, lambda: clip(img, "kiosk", t, c, e, 0, .12, zoom=1.35 - .15 * ramp(t, c, e), dx=230, dy=40))], .6)
    head(img, "Ye {r}SACH{/} mein ho chuka hai!", t, a, b); head(img, "Wo kahani {y}AAGE{/} hai", t, b, c); head(img, "Chalo, is {y}THANE{/} ke andar!", t, c + .1)


def place(img, t, a):
    c = beat("place", .42); e = T(("end", "place")) + .4
    def m():
        x, y = hyd_map(img, t, a - .2, a + 1.9); pin(img, x, y, t, a + .7); label(img, "HYDERABAD", x, y - 72, t, a + .8, c + .2, ORANGE, 46)
    shots(img, t, [(a - .3, m), (c - .2, lambda: station(img, t, c - .2, e, (1.0, 1.45), (.66, .70)))], .5)
    head(img, "{y}PANJAGUTTA{/} Police Station", t, a + .5, c); head(img, "India ka PEHLA {c}AI THANA", t, c); sub(img, "Abhi ban raha hai · officials ka claim", t, c + .5)


def kiosk(img, t, a):
    b, c = beat("kiosk", .36), beat("kiosk", .66); clip(img, "kiosk", t, a - .3, c + .6, 0, .27, zoom=1.12, dy=84); head(img, "{y}SETU{/} KIOSK", t, a, b); head(img, "Apni BHASHA mein {y}SHIKAYAT", t, b, c); head(img, "{c}AI{/} karega TRANSLATE!", t, c)
    k = ease(ramp(t, b, b + .3)); tput(img, chip("मेरा फ़ोन चोरी हो गया", "devanagari", 50, WHITE), 372, 560 + 30 * (1 - k), k, 1, "say"); k = ease(ramp(t, c, c + .3)); tput(img, chip("నా ఫోన్ చోరీ అయింది", "telugu", 50, YELLOW), 1560, 560 + 30 * (1 - k), k, 1, "trans")
    label(img, "Aapki bhasha", 372, 450, t, b + .1, None, (16, 28, 66), 32, WHITE); label(img, "Local bhasha", 1560, 450, t, c + .1, None, (16, 28, 66), 32, WHITE); credit(img, "Kiosk design: illustration", t, a + .3)


WORDS = (("शिकायत", "devanagari"), ("ఫిర్యాదు", "telugu"), ("Complaint", None), ("شکایت", "arabic"), ("புகார்", "tamil"), ("অভিযোগ", "bengali"), ("ದೂರು", "kannada"), ("ફરિયાદ", "gujarati"))


def langs(img, t, a):
    b = beat("langs", .36); clip(img, "kiosk", t, a - .3, T(("end", "langs")) + .4, .27, .32, zoom=1.12, dy=84, dim=lerp(1, .8, ramp(t, a - .3, a + .5))); head(img, "Lagbhag {y}10 BHASHAEIN!", t, a, b); head(img, "Aapki BAAT {y}POLICE{/} tak pahunchegi", t, b)
    for i, (w, f) in enumerate(WORDS):
        t0 = a - .05 + i * .11; k = ease(ramp(t, t0, t0 + .3)); x = (330 if i % 2 == 0 else 1590) + (70 if i // 2 % 2 else -40) * (1 if i % 2 == 0 else -1); y = 330 + i // 2 * 160 + 5 * math.sin(t * 1.5 + i); tput(img, chip(w, f, 62, (YELLOW if i == 0 else WHITE)), x, y, k, 1, "w%d" % i)
    credit(img, "Bhashaein: examples", t, a + .4)


def write(img, t, a):
    b, c = beat("write", .22), beat("write", .56); clip(img, "papers", t, a - .3, T(("end", "write")) + .5, soft=250); head(img, "{y}FIR{/} · CASE DIARY · {y}CHARGESHEET", t, a, c); head(img, "Likhne mein {c}AI{/} ki MADAD", t, c)


def eyes(img, t, a):
    b = beat("eyes", .50); clip(img, "cams", t, a + .3, b + 1.5, .03, 1, zoom=1.10 + .16 * ramp(t, a - .3, T(("end", "eyes")) + .5), dy=30, f=lambda q: q ** 1.6); head(img, "ASLI kahani {y}AB{/} shuru!", t, a, b); head(img, "Police AI ko {r}AANKHEN{/} degi?", t, b); credit(img, "Plan hai, final decision baaki", t, b + .4)


def cctv(img, t, a):
    b = beat("cctv", .52); clip(img, "wall", t, a - .3, T(("end", "cctv")) + .4); head(img, "PLAN 1: {c}CCTV{/} mein SEARCH", t, a, b); head(img, "Ghanton ki footage, {y}KAAM KA{/} hissa", t, b); credit(img, "Control room: illustration", t, a + .3)


def crowd(img, t, a):
    b = beat("crowd", .55); e = T(("end", "crowd")) + .4; q = ramp(t, a - .3, e); src = _photo("crowd", 2400); photo(img, "crowd", t, a - .3, e, (1.10, 1.26), .42, .62, to=(.50, .66)); k = smooth(ramp(t, a + .5, b + .5))
    if k > 0:                                                  # heat map on the crowded platform
        h, w = src.shape[:2]; zz = lerp(1.10, 1.26, q); s = max(W / w, H / h) * zz; cx = min(max(lerp(.42, .50, ease(q)) * w, W / s / 2), w - W / s / 2); cy = min(max(lerp(.62, .66, ease(q)) * h, H / s / 2), h - H / s / 2); yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); u = ((xx * 4 - W / 2) / s + cx) / w; v = ((yy * 4 - H / 2) / s + cy) / h; f = np.zeros_like(u)
        for px, py, r, g in ((.10, .86, .13, .9), (.26, .74, .10, 1.0), (.40, .62, .07, .9), (.52, .50, .05, .8), (.86, .90, .12, 1.1), (.95, .72, .07, .7)): f += g * np.exp(-(((u - px) / r) ** 2 + ((v - py) / (r * .9)) ** 2)) * (1 + .10 * math.sin(t * 2 + px * 20))
        f = np.clip(f * (.55 + .6 * k), 0, 1); c = np.dstack([np.interp(f, (0, .35, .7, 1), v_) for v_ in ((20, 40, 255, 255), (120, 220, 190, 40), (255, 160, 30, 30))]); al = cv2.resize((f * 150 * k).astype(np.uint8), (W, H)); img.paste(Image.fromarray(cv2.resize(c.astype(np.uint8), (W, H))).convert("RGBA"), (0, 0), Image.fromarray(al)); S.bands(img) if False else None
    head(img, "PLAN 2: {y}BHEED{/} par nazar", t, a, b); head(img, "Bheed badhi, toh {r}ALERT!", t, b); label(img, "ALERT: bheed zyada", 1500, 250, t, b + .1, None, RED_, 42, WHITE); credit(img, "Photo: similar crowd", t, a + .3)


def face(img, t, a):
    b = beat("face", .42); y = heads_row(img, t, a, b + .35); head(img, "PLAN 3: sabse {y}POWERFUL", t, a, b); head(img, "{c}CHEHRA{/} dekhkar WANTED ko pehchaanna", t, b); label(img, "MATCH", CX, y + 46, t, b + .5, None, CYAN_, 40)


def but(img, t, a):
    bg = _studio().copy(); q = ease(ramp(t, a - .3, a + 2.2)); bg = put_head(bg, -5 + 8 * q, CX, 640, lerp(.95, 1.18, q), key=lerp(.9, .35, q), rim=.8, red=1.2 * q, wire=.35 * q, wcol=RED_); paste(img, bg, 1, (150, 120), False); head(img, "Par AI {r}GALAT{/} nikla… toh?", t, a, size=96)


def shop(img, t, a):
    b, c = beat("shop", .36), beat("shop", .72); e = T(("end", "shop")) + .4; shots(img, t, [(a - .3, lambda: photo(img, "detroit", t, a - .3, b + .4, (1.05, 1.20), .55, .50, to=(.62, .52))), (b - .1, lambda: clip(img, "watch", t, b - .1, e, 0, 1, f=smooth))], .5)
    head(img, "{y}DETROIT{/}, America", t, a, b); head(img, "Dukaan se {y}GHADIYAN{/} chori!", t, b + .1, c); head(img, "Camera mein {r}CHOR{/} dikha", t, c); sub(img, "Saal 2018", t, b + .3, size=40)


def mosaic(a, x0, y0, x1, y1, n):
    x0, y0, x1, y1 = (int(v) for v in (x0, y0, x1, y1)); r = a[y0:y1, x0:x1]; h, w = r.shape[:2]; a[y0:y1, x0:x1] = cv2.resize(cv2.resize(r, (w // n, h // n), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_NEAREST); return a


def match(img, t, a):
    b = beat("match", .50); bg = _studio().copy(); g = ramp(t, b + .5, b + .8); bg = put_head(bg, 38 + 3 * math.sin(t), 520, 590, .72, key=.55, rim=.7); bg = mosaic(bg, 280, 280, 760, 910, 21); bg = put_head(bg, -4 + 3 * math.sin(t * .8), 1400, 590, .72, key=.95, rim=1, wire=.45 * ramp(t, a + .6, a + 1.2), wcol=RED_ if g > .5 else CYAN_); paste(img, bg, 1, (140, 120), False); col = tuple(int(lerp(u, v, g)) for u, v in zip(CYAN_, RED_))
    box(img, 270, 270, 770, 860, WHITE, 1, 8); box(img, 1150, 270, 1650, 860, col, ramp(t, a + .5, a + .8), 8); stroke(img, part([(790, 565), (1130, 565)], ease(ramp(t, b - .3, b + .3))), col, 10); head(img, "AI ne MATCH kiya…", t, a, b); head(img, "ek {y}BEKASOOR{/} aadmi se!", t, b)
    label(img, "CCTV photo", 520, 920, t, a, None, WHITE, 38); label(img, "Licence photo", 1400, 920, t, a + .2, None, WHITE, 38); label(img, "MATCH", 960, 490, t, b + .1, b + .55, CYAN_, 44); label(img, "GALAT!", 960, 490, t, b + .6, None, RED_, 50, WHITE)


def arrest(img, t, a):
    b, c = beat("arrest", .24), beat("arrest", .68); clip(img, "cuffs", t, a - .3, T(("end", "arrest")) + .5, 1, 0); head(img, "Saal {y}2020", t, a, b); head(img, "Ghar ke bahar se {r}GIRAFTAR!", t, b, c); head(img, "Par CHOR wo tha hi {y}NAHI!", t, c)


def pay(img, t, a):
    b = beat("pay", .44); c = beat("pay", .62); clip(img, "gavel", t, a - .3, T(("end", "pay")) + .5); head(img, "Shehar ne diye {y}$300,000", t, a, b); head(img, "Naya RULE bana", t, b, c); head(img, "Sirf AI match par {r}ARREST NAHI!", t, c); sub(img, "3 lakh dollar · June 2024", t, a + .8, b, size=42)


def human(img, t, a):
    b, c = beat("human", .50), beat("human", .76); bg = put_head(_studio().copy(), 24 + 5 * math.sin(t * .7), 560, 620, .82, key=.95, rim=1, wire=.45 * (1 - ramp(t, b + .3, b + .7)), wcol=CYAN_); paste(img, bg, 1, (140, 120), False); head(img, "{y}HYDERABAD{/} ka rule bhi yahi", t, a, b); head(img, "Pehle {y}INSAAN{/} check karega!", t, b)
    steps(img, t, (("1  AI ka match", a + .5, CYAN_, NAVY), ("2  INSAAN check karega", b, YELLOW, NAVY), ("3  Phir koi ACTION", c, GREEN_, WHITE)), 1330, 380, 190, 56); credit(img, "Plan: Hyderabad Police", t, a + .3)


def trap(img, t, a):
    b, c, d = beat("trap", .16), beat("trap", .56), beat("trap", .84); e = T(("end", "trap")) + .4; scr, cam, lv = mapv(img, t, [(a - .2, INDIA_V), (c - .9, INDIA_V), (c + .5, V2(78.0, 18.6, 15, 9, 80)), (e, V2(78.0, 18.6, 14.2, 8.6, 79))]); S.gfill(img, cam, lv, S.state_geom("Telangana"), (255, 90, 80), .75 * fade(t, c - .9)); S.gfill(img, cam, lv, S.state_geom("Maharashtra"), (60, 205, 120), .85 * fade(t, c))
    head(img, "Exam ka {r}TRAP!", t, a, b); head(img, "Police ki {c}AI COMPANY{/}: pehla rajya?", t, b, c); head(img, "{y}MAHARASHTRA!", t, c, d); head(img, "Naam: {y}MARVEL", t, d); x, y, _ = scr(79.3, 17.9); label(img, "TELANGANA", x, y, t, c - .8, c - .05, WHITE, 38); label(img, "TELANGANA: nahi", x + 60, y, t, c + .05, None, RED_, 36, WHITE); x, y, _ = scr(75.6, 19.4); label(img, "MAHARASHTRA", x, y, t, c + .2, None, YELLOW, 44)


def efir(img, t, a):
    b, c = beat("efir", .30), beat("efir", .66); clip(img, "phone", t, a - .3, T(("end", "efir")) + .5, 0, .62, zoom=1.10, dy=54); head(img, "ONLINE {y}FIR", t, a, b); head(img, "{y}BNSS{/} Section 173", t, b, c); head(img, "{y}3 DIN{/} mein SIGN karo!", t, c)


CITY = ((77.2, 28.6, "Delhi"), (72.9, 19.1, "Mumbai"), (88.4, 22.6, "Kolkata"), (80.3, 13.1, "Chennai"), (75.8, 26.9, "Jaipur"))


def zero(img, t, a):
    b = beat("zero", .45); e = T(("end", "zero")) + .4; scr, cam, lv = mapv(img, t, [(a - .2, INDIA_V), (e, V2(81, 21.8, 38, 29, 83))]); x0, y0, _ = scr(78.45, 17.42); head(img, "{y}ZERO{/} FIR", t, a, b, size=100); head(img, "KISI BHI {y}THANE{/} mein likhwao!", t, b)
    for i, (lo, la, n) in enumerate(CITY):
        x, y, _ = scr(lo, la); q = ease(ramp(t, b + i * .12, b + .6 + i * .12)); P = [(lerp(x0, x, u) , lerp(y0, y, u) - 90 * math.sin(math.pi * u)) for u in np.linspace(0, 1, 30)]; stroke(img, part(P, q), YELLOW, 7, .95, False); pin(img, x, y, t, b + .5 + i * .12, (40, 140, 255), 13); label(img, "Thana: " + n, x + (150 if lo > 74 and n != "Jaipur" else -170), y, t, b + .6 + i * .12, None, WHITE, 30)
    pin(img, x0, y0, t, a + .5, RED_, 16); label(img, "Crime yahan", x0 - 170, y0 + 12, t, a + .6, None, RED_, 34, WHITE); credit(img, "Example", t, a + .4)


def free(img, t, a):
    b = beat("free", .55); clip(img, "phone", t, a - .3, T(("end", "free")) + .5, .30, .55, zoom=1.7, dx=-600, dy=376, soft=230); head(img, "FIR ki COPY…", t, a, b); head(img, "bilkul {y}FREE!", t, b, size=104)


def quiz_bg(img, t, a):
    clip(img, "book", t, a - .3, a + 17, 0, 1, dx=-60, band=(140, 110)); sub(img, "Police = rajya sarkar ka vishay", t, beat("answer", .45), T(("end", "answer")) + .3, y=930, x=640, size=42, bg=GREEN_, fg=WHITE)


def exam_card(n):
    w, rh = 1460, 104; h = 130 + rh * len(EXAM_CARD) + 24; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200)); s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "AI THANA EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (k, v) in enumerate(EXAM_CARD[:n]):
        y = 190 + i * rh
        if i % 2 == 0: d.rounded_rectangle((60, y, 20 + w, y + rh - 8), 18, fill=(238, 243, 252))
        d.text((92, y + rh / 2 - 4), k, font=mk.MONT(38, 700), anchor="lm", fill=(70, 84, 120)); d.text((w - 12, y + rh / 2 - 4), v, font=mk.MONT(40, 900), anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


def card(img, t, a):
    img.alpha_composite(Image.fromarray(_bgd("night")).convert("RGBA")); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 + 20, smooth(ramp(t, a + .1, a + .9)), 1, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008, bg=YELLOW, size=32)


def back(img, t, a):
    b = beat("back", .36); n = len(LENS) - 1; clip(img, "cctv", t, a - .3, b + .5, 0, .45, f=smooth); head(img, "Toh batao…", t, a, b); head(img, "AI thane par {y}BHAROSA{/} karoge?", t, b)


def one(name, fn, src=ILL):
    def f(img, t, k, a):
        fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Samvidhan mein POLICE", "kis list mein aati hai?", ("Union List", "State List", "Concurrent List", "Inmein se koi nahi"), 1)
D3 = "Dramatised · 3D illustration"; DCH = "Source: Deccan Chronicle · 3D illustration"; DET = "Source: ABC News, CBS News"
SCENES = sorted([
    one("hook", hook, D3), one("first", first, "Photo: Adbh266 (CC BY-SA 3.0) · Source: ANI"), one("kiosk_s", kiosk_s, "Source: NewsMeter · 3D illustration"), one("write_s", write_s, "Source: ANI · 3D illustration"), one("face_s", face_s, DCH), one("rule_s", rule_s, DCH), one("ask_s", ask_s, "3D illustration"),
    one("tease", tease, "3D illustration"), one("place", place, "Source: ANI · Photo: Adbh266 (CC BY-SA 3.0) · " + MAPSRC), one("kiosk", kiosk, "Source: NewsMeter · 3D illustration"), one("langs", langs, "Source: NewsMeter · 3D illustration"), one("write", write, "Source: ANI, NewsMeter · 3D illustration"),
    one("eyes", eyes, DCH), one("cctv", cctv, DCH), one("crowd", crowd, "Source: Deccan Chronicle · Photo: Projjalm (CC0), Dum Dum station"), one("face", face, DCH), one("but", but, D3),
    one("shop", shop, DET + " · Photo: Lrgjr72 (CC BY-SA 4.0) · 3D illustration"), one("match", match, DET + " · " + D3), one("arrest", arrest, DET + " · " + D3), one("pay", pay, DET + " · 3D illustration"), one("human", human, DCH),
    one("trap", trap, "Source: Government of Maharashtra · " + MAPSRC), one("efir", efir, "Source: BNSS 2023, Section 173 · 3D illustration"), one("zero", zero, "Source: BNSS 2023, Section 173 · " + MAPSRC), one("free", free, "Source: BNSS 2023, Section 173 · 3D illustration"),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="STATE LIST!")], "3D illustration"),
    one("card", card, None), one("back", back, D3),
    scene(999, "map", cam=[(0.0, INDIA_V)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
