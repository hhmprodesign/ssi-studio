"""Mission Sudarshan Chakra. Voice parvati_excited. 1 Jan 2027.
3D: blender_shield.py → assets/v. Every text goes through tput() → check_text.py."""
import glob, math, os, subprocess
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk, paths
from script import EXAM_CARD, N, _LONG, _R

HIGHLIGHT, BORDERS = {}, []
ZOOMS = [(58.0, 124.0, -18.0, 38.0), (88.0, 101.0, 1.0, 12.0), (67.0, 81.0, 4.0, 14.0)]
NO_END_CARD = ("short",)
SOFT_CUTS, TEXT_K = True, 1.0         # calm fades between scenes (feedback 28 Dec: pictures changed too fast)
END_CREDIT = "PIB · Ministry of Defence · DRDO · 3D: made in Blender for illustration"
ILL = "3D animation: sirf samjhane ke liye"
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
    i = max([j for j, (s, _) in enumerate(items) if t >= s] or [0]); k = smooth(ramp(t, items[i][0], items[i][0] + d)) if i else 1.0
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


@lru_cache(12)
def _dep(name):
    """inverse depth 0–1 at quarter size; near things grow a little, so their edges stay whole"""
    d = cv2.imread(os.path.join(A, "depth", name + ".png"), 0); d = cv2.dilate(d, np.ones((5, 5), np.uint8)); return cv2.GaussianBlur(d, (0, 0), 1.6).astype(np.float32) / 255


QX, QY = np.meshgrid((np.arange(0, W // 4 + 1, dtype=np.float32) * 4 - W / 2), (np.arange(0, H // 4 + 1, dtype=np.float32) * 4 - H / 2))


def fly(img, name, q, a, b, k=1.0, band=(150, 110), sat=1.10, water=0.0, t=0.0, lift=1.0, dep=None, raw=False, src=None):
    """real photo, real parallax: the camera moves from pose a to pose b. pose = (fx, fy, zoom, tx, ty, tz): the point of the photo in the middle, zoom, and how far the camera has gone right / down / forward"""
    src = _photo(name, 2800) if src is None else src; d = _dep(dep or name); h, w = src.shape[:2]; dh, dw = d.shape; fx, fy, z, tx, ty, tz = (lerp(u, v, q) for u, v in zip(a, b)); tz = lerp(a[5], b[5], 1 - (1 - q) ** 1.35); s = max(W / w, H / h) * z
    vw, vh = W / s, H / s; cx, cy = min(max(fx * w, vw / 2), w - vw / 2), min(max(fy * h, vh / 2), h - vh / 2); u, v = QX / s, QY / s; x, y = u, v; R = w
    for _ in range(7):                                         # which photo point lands on this screen point?
        g = cv2.remap(d, (x + cx) * dw / w, (y + cy) * dh / h, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); x, y = u * (1 - tz * g) + tx * R * g, v * (1 - tz * g) + ty * R * g
    x, y = x + cx, y + cy
    if water: g = cv2.remap(d, x * dw / w, y * dh / h, cv2.INTER_LINEAR); x = x + water * np.sin(y * .05 + t * 2.2) * (g < .5)
    n = (W // 4 * 4 + 4, H // 4 * 4 + 4); mx, my = cv2.resize(x, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR), cv2.resize(y, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
    M = np.float32([[1, 0, -1.5], [0, 1, -1.5]]); o = cv2.remap(src, mx[:H + 3, :W + 3], my[:H + 3, :W + 3], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if raw: return o
    if lift != 1: o = cv2.LUT(o, np.clip((np.arange(256) / 255.0) ** lift * 255, 0, 255).astype(np.uint8))
    g = cv2.cvtColor(cv2.cvtColor(o, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); o = cv2.addWeighted(o, sat, g, 1 - sat, 0); paste(img, o, k, band, False)


RED_, GREEN_, CYAN_ = (255, 58, 48), (60, 205, 120), (70, 215, 255)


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


def credit(img, text, t, t0, until=None):
    """small truth tag"""
    x, y = (W - 230, 1000) if WIDE else (CX, 1585); tput(img, pill_sprite(text, 28 if WIDE else 38, (16, 28, 66), WHITE), x, y, fade(t, t0, until), 1.0, "tag")


@lru_cache(64)
def chip(text, font, size, bg=WHITE, fg=NAVY):
    f = ImageFont.truetype(os.path.join(A, "fonts", font + ".ttf"), size) if font else mk.MONT(size, 850); x0, y0, x1, y1 = f.getbbox(text); w, h = int(x1 - x0 + size * 1.2), int(size * 1.85); s = Image.new("RGBA", (w + 24, h + 28), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((12, 16, 12 + w, 16 + h), h // 2, fill=(0, 0, 0, 150)); s = s.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(s); d.rounded_rectangle((12, 8, 12 + w, 8 + h), h // 2, fill=bg + (255,)); d.text((12 + w / 2 - (x0 + x1) / 2, 8 + h / 2 - (y0 + y1) / 2), text, font=f, fill=fg); return s


def pin(img, x, y, t, t0, col=RED_, r=16):
    k = ramp(t, t0, t0 + .2)
    if k <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); q = ((t - t0) * .8) % 1; R = r + 60 * q; d.ellipse((x - R, y - R, x + R, y + R), outline=col + (int(200 * (1 - q) * k),), width=6); d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * k),), outline=(255, 255, 255, int(255 * k)), width=5); img.alpha_composite(lay)



# ── 3D shots (blender_canyon.py → assets/v) ─────────────────────────────
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "frames"); V3 = "w" if WIDE else "t"


def _extract():
    for f in sorted(glob.glob(os.path.join(A, "v", V3 + "_*.mp4"))):
        d = os.path.join(CACHE, os.path.basename(f)[:-4])
        if os.path.exists(d + "/ok"): continue
        os.makedirs(d, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-q:v", "2", d + "/%04d.jpg"], check=True); open(d + "/ok", "w").close()


_extract()


@lru_cache(8)
def _vn(shot): return len(glob.glob(os.path.join(CACHE, V3 + "_" + shot, "*.jpg")))


FULL = ("weap", "hit", "drone", "kusha", "return", "radar"); ROOM = {"open": (.76, .5), "kill": (.82, 1.0), "layers": (.88, .5), "hosp": (.86, 0.0)}      # shot → (scale, 0 left … 1 right)


CITY = ("open", "chakra", "return", "layers", "build", "kill", "inc"); _x = np.arange(256) / 255.0; _up = _x + (_x ** .60 - _x) * np.exp(-(_x / .33) ** 2); _up = np.maximum.accumulate(np.where(_up > .66, .66 + (_up - .66) * .85, _up)); UP = (_up * 255).astype(np.uint8)


def town(a, shot, f=999):
    """city shots: walls, roofs and streets come up out of the dark and the lamps stay back; the sky keeps its depth"""
    h, w = a.shape[:2]
    if WIDE and shot in ("layers", "build", "open") and (shot != "open" or f > 92):                     # the low sun's mirror image in the river: calmer
        y0, x1 = int(h * .74), int(w * .34); c = a[y0:, :x1]; m = cv2.erode((c.max(2) > 120).astype(np.float32), np.ones((9, 9))); m = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((31, 31))), (0, 0), 9), 0, 1)[..., None]; a = a.copy(); a[y0:, :x1] = (c * (1 - m) + np.minimum(c, 150) * .36 * m).astype(np.uint8)
    k = np.clip((np.arange(h) / h - .34) / .26, 0, 1)[:, None, None]; k = (k * k * (3 - 2 * k) * 256).astype(np.uint16); return ((a * (256 - k) + cv2.LUT(a, UP) * k) >> 8).astype(np.uint8)


def room(a, WSC=.80, side=.5):
    """wide night shots: the picture a little smaller and lower, so the headline has empty sky above it"""
    w, h = int(W * WSC), int(H * WSC); x0, y0 = int((W - w) * side), H - h; t_ = 130; k_ = np.arange(W) - x0; tri = lambda q: np.where(q % (2 * t_) < t_, q % (2 * t_), 2 * t_ - 1 - q % (2 * t_)); ix = np.where(k_ < 0, tri(-k_ - 1), np.where(k_ >= w, w - 1 - tri(k_ - w), k_)); b = cv2.copyMakeBorder(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)[:, ix], y0, 0, 0, 0, cv2.BORDER_REFLECT_101); c = b[y0:y0 + 12].reshape(-1, 3); c = np.median(c, 0) * .8
    k = np.clip((y0 + 70 - np.arange(y0 + 70)) / 130, 0, 1)[:, None, None]; k = k * k * (3 - 2 * k); b[:y0 + 70] = (b[:y0 + 70] * (1 - k) + c * k).astype(np.uint8); return b


def vid(img, shot, t, t0, band=(150, 110)):
    """the 3D shot, exactly one rendered picture per video frame (no skipped or repeated pictures); t0 = when it starts"""
    f = min(max(1 + int(round(t * 30)) - int(round(t0 * 30)), 1), _vn(shot)); a = cv2.imread(os.path.join(CACHE, V3 + "_" + shot, "%04d.jpg" % f))[..., ::-1]
    if shot == "radar": a = cv2.convertScaleAbs(a, alpha=1.45)
    if shot in CITY: a, band = town(a, shot, f), (band[0], 0)
    if WIDE and shot not in FULL: a, band = room(a, *ROOM.get(shot, (.80, .5))), (90, band[1])
    paste(img, cv2.LUT(a, LIFT3), 1.0, band, False)


LIFT3 = np.clip(((lambda x: np.maximum(x + .10 * np.sin(2 * np.pi * (x - .5)) * .9, 0))(np.arange(256) / 255.0)) ** .92 * 262, 0, 255).astype(np.uint8)


def wd(name, sec): return T(name) + sec                    # a spoken word: seconds after the line starts


def two(img, a, b, t, t0, t1, until=None, z=(84, 104)):
    """two lines of headline: a small one, then the big one"""
    y1, y2 = (96, 236) if WIDE else (300, 425); head(img, a, t, t0, until, size=z[0], y=y1); head(img, b, t, t1, until, size=z[1], y=y2)

def hook(img, t, a):
    vid(img, "open", t, 0, band=(110, 70)); k, c, e = wd("hook", 2.02), wd("hook", 3.98), T("night") + .1
    credit(img, ILL, t, .2)
    two(img, "Naam {y}SHRI KRISHNA{/}", "ke {y}CHAKRA{/} par…", t, -1, -1, k, (84, 112) if WIDE else (82, 112))
    two(img, "Kaam {y}MISSILE{/} ko", "{y}HAWA MEIN{/} ROKNA!", t, k, k + .30, c, (84, 112) if WIDE else (84, 88))
    two(img, "Kya hai ye", "{y}MISSION?", t, c, c + .2, e, (84, 128) if WIDE else (84, 118))


@lru_cache(12)
def _bgd(name):
    a = _photo(name, 2400); s = max(W / a.shape[1], H / a.shape[0]) * 1.1 / 8; a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 7); y, x = (a.shape[0] - H // 8) // 2, (a.shape[1] - W // 8) // 2; return cv2.convertScaleAbs(cv2.resize(a[y:y + H // 8, x:x + W // 8], (W, H), interpolation=cv2.INTER_CUBIC), alpha=.62)


def place_pic(img, a, bg, s, cx, cy, X, Y, feather=150):
    """picture `a` at scale s with its point (cx, cy) at (X, Y); top and bottom melt into the blurred copy"""
    h, w = a.shape[:2]; M = np.float32([[s, 0, X - cx * w * s], [0, s, Y - cy * h * s]]); o = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA if s < .8 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); y0, y1 = M[1, 2], M[1, 2] + h * s; yy = np.arange(H, dtype=np.float32); k = np.clip((yy - y0) / feather, 0, 1) * np.clip((y1 - yy) / feather, 0, 1); k = k * k * (3 - 2 * k)
    x0, x1 = M[0, 2], M[0, 2] + w * s; xx = np.arange(W, dtype=np.float32); kx = np.clip((xx - x0) / feather, 0, 1) * np.clip((x1 - xx) / feather, 0, 1) if x0 > 0 or x1 < W else np.ones(W, np.float32); k = (k[:, None] * kx[None] * 255).astype(np.uint8); k3 = cv2.merge([k] * 3)
    paste(img, cv2.add(cv2.multiply(o, k3, scale=1 / 255), cv2.multiply(bg, cv2.bitwise_not(k3), scale=1 / 255)), 1.0, (130, 110), False); return lambda x, y: (M[0, 2] + x * w * s, M[1, 2] + y * h * s)


def exam_card(n):
    w, rh = 1460, 104; h = 130 + rh * len(EXAM_CARD) + 24; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200)); s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "MISSION SUDARSHAN CHAKRA", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (k, v) in enumerate(EXAM_CARD[:n]):
        y = 190 + i * rh
        if i % 2 == 0: d.rounded_rectangle((60, y, 20 + w, y + rh - 8), 18, fill=(238, 243, 252))
        d.text((92, y + rh / 2 - 4), k, font=mk.MONT(38, 700), anchor="lm", fill=(70, 84, 120)); d.text((w - 12, y + rh / 2 - 4), v, font=mk.MONT(40, 900), anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


@lru_cache(2)
def options_card():
    w, h = 920, 790; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s); m = 30 + w / 2
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((m - 240, 62, m + 240, 138), 38, fill=ORANGE); d.text((m, 100), "EXAM QUESTION", font=mk.MONT(44, 900), anchor="mm", fill=WHITE)
    d.text((m, 200), "Mission Sudarshan Chakra", font=mk.MONT(46, 900), anchor="mm", fill=NAVY); d.text((m, 264), "ka elaan kab hua?", font=mk.MONT(46, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(CH4):
        y = 332 + i * 116; d.rounded_rectangle((78, y, w - 18, y + 96), 48, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 162, y + 84), fill=NAVY); d.text((126, y + 48), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((196, y + 48), o, font=mk.MONT(52, 850), anchor="lm", fill=NAVY)
    return s



CH4 = ("7 May 2025", "15 August 2025", "23 August 2025", "23 July 2026")
MOD = "Source: PIB, Ministry of Defence"; PHF = "Photo: Lucky181993, Ranjeet Chauhan (CC BY-SA 4.0) · Wikimedia Commons"; PHA = "Photo: Ank Kumar (CC BY-SA 4.0) · Wikimedia Commons"; REAL = "Asli photo: August 2025 ka test · PIB / DRDO"
SITES = [(74.80, 34.08), (74.98, 33.92), (74.86, 32.73), (75.65, 32.27), (74.87, 31.63), (75.38, 31.38), (75.58, 31.33), (75.72, 31.43), (75.86, 30.90), (74.95, 30.21), (76.78, 30.73), (73.20, 28.07), (72.36, 27.13), (71.48, 25.81), (69.67, 23.25)]
NAMED = ((0, "SRINAGAR", 1), (4, "AMRITSAR", -1), (10, "CHANDIGARH", 1), (12, "PHALODI", 1), (14, "BHUJ", 1))
V_N0 = V2(79, 23.5 if WIDE else 25, 40, 31, 84); V_N1 = V2(71.6 if WIDE else 74.5, 28.8 if WIDE else 30.6, 26.5, 16.5, 82)


def night(img, t, a):
    """the 15 places named in the ministry's release, one red dot each"""
    e = T("stop"); scr, cam, lv = mapv(img, t, [(a - .4, V_N0), (a + .5, V_N0), (a + 2.3, V_N1), (e + 1, V_N1)]); s0 = wd("night", 2.9)
    for i, p in enumerate(SITES): x, y, _ = scr(*p); pin(img, x, y, t, s0 + i * .13, RED_, 12)
    for i, nm, sd in NAMED: x, y, _ = scr(*SITES[i]); label(img, nm, x + sd * (150 if WIDE else 165), y - 6, t, s0 + .3 + i * .13, None, WHITE, 32 if WIDE else 34)
    m, h = s0 - .25, wd("night", 4.5); J = [("{y}MAY 2025", a, m, 84, 88), ("EK HI {y}RAAT!", wd("night", .95), m, 124, 130), ("India ke {y}15 SAINIK", m, h, 88, 82), ("{y}THIKAANE{/} nishaane par", m + .5, h, 84, 78), ("{r}DRONES{/} + {r}MISSILES{/} se", h, None, 84, 82), ("hamle ki {r}KOSHISH!", wd("night", 5.9), None, 92, 92)]
    for i, (tx, q0, q1, zw, zt) in enumerate(J): head(img, tx, t, q0, q1, size=zw if WIDE else zt, **(dict(x=500, mw=800, y=(400, 540)[i % 2]) if WIDE else dict(y=(300, 425)[i % 2])))


def stop(img, t, a):
    c = wd("stop", 2.3); shots(img, t, [(a - .4, lambda: vid(img, "launch", t, a - .4, band=(110, 80))), (c - .1, lambda: vid(img, "hosp", t, c - .15, band=(150, 90)))], .45); credit(img, ILL, t, a - .2)
    two(img, "India ke {y}AIR DEFENCE", "ne unhe {y}ROK DIYA!", t, a, wd("stop", 1.4), c, (88, 112) if WIDE else (78, 100)); head(img, "Par agla {y}KAVACH{/}…", t, c, None, size=88, y=96 if WIDE else 300); head(img, "{y}HOSPITAL{/} + {y}RAILWAY{/} bhi!", t, wd("stop", 3.3), None, size=96 if WIDE else 72, y=900 if WIDE else 425)


def name_(img, t, a):
    b, c, d = wd("name", 2.45), wd("name", 3.9), wd("name", 4.95); vid(img, "chakra", t, a - .35, band=(150, 90)); credit(img, ILL, t, a)
    two(img, "{y}MISSION", "{y}SUDARSHAN CHAKRA", t, wd("name", .5), wd("name", .9), b, (96, 112) if WIDE else (100, 84)); two(img, "Shri Krishna ke", "{y}CHAKRA{/} ki tarah", t, b, wd("name", 3.1), c, (84, 104)); head(img, "{y}SATEEK NISHAANA", t, c, d, size=124 if WIDE else 100); two(img, "Aur dushman ko", "{y}JAWAB!", t, d, d + .4, None, (84, 128) if WIDE else (88, 140))


def radar(img, t, a): vid(img, "radar", t, a - .35, band=(140, 90)); credit(img, ILL, t, a); two(img, "1. {y}RADAR{/} khatre ko", "{y}DOOR{/} se pakdega", t, a, wd("radar", .9), None, (88, 100))


def cmd(img, t, a): b = wd("cmd", 1.6); vid(img, "cmd", t, a - .35, band=(245, 110)); credit(img, ILL, t, a); two(img, "2. {y}COMMAND CENTRE", "tay karega…", t, a, wd("cmd", .7), b, (80, 104)); two(img, "Kaunsa {y}HATHIYAR", "chalega?", t, b, b + .35, None, (88, 124))


def gone(img, t, a): vid(img, "kill", t, a - .18, band=(120, 80)); credit(img, ILL, t, a); two(img, "3. Khatra", "{y}HAWA MEIN{/} KHATAM!", t, a, wd("gone", .5), None, (88, 76))


def real_t(img, t, a):
    """the ministry's own picture of the test, whole, as a print over its blurred copy"""
    paste(img, _bgd("iadws"), 1.0, (150, 120)); framed(img, "iadws", CX, 890, 960, 640, t, a - .4, z=1.0)


def proof(img, t, a):
    b, c, d = wd("proof", 2.2), wd("proof", 3.6), wd("proof", 4.4); z = a - .30; shots(img, t, [(a - .4, lambda: real_t(img, t, a)), (b - .25, lambda: vid(img, "weap", t, z, band=(140, 90))), (d - .08, lambda: vid(img, "hit", t, d - .1, band=(140, 90)))], .4); credit(img, REAL, t, a, b - .1); credit(img, ILL, t, b + .1)
    two(img, "{y}DRDO{/} iski jhalak", "{y}DIKHA CHUKA{/} hai!", t, a, wd("proof", 1.2), b, (88, 90)); head(img, "{y}2 TARAH{/} ki missile", t, b, c, size=92); head(img, "{y}1 LASER", t, c, d, size=150); two(img, "{y}3 TARGET", "EK SAATH {y}DHER!", t, d, wd("proof", 5.3), None, (124, 92))


def goal(img, t, a): b = wd("goal", 1.8); vid(img, "build", t, a - .35, band=(150, 90)); credit(img, ILL, t, a); two(img, "TARGET", "{y}2035", t, a, wd("goal", .7), b, (84, 160)); two(img, "{y}HOSPITAL{/} · {y}RAILWAY", "+ zaroori jagah", t, b, wd("goal", 3.5), None, (76, 84)); sub(img, "sab par suraksha kavach", t, wd("goal", 4.8), None, y=1330, bg=YELLOW, size=54)


def exs(img, t, a):
    global TEXT_K
    A0 = T("exam_s"); keep = TEXT_K; TEXT_K = 1.0 if t > A0 + 2 else TEXT_K                  # question and "comment" are one picture: nothing may fade between them
    photo(img, "bg_t", t, A0 - .5, S.CUT.dur, z=(1.0, 1.08), band=(190, 170)); u = wd("exam_s", 3.3); head(img, "{y}UPSC 2026{/} mein sawaal aaya!", t, A0, u, size=86); head(img, "Ab {y}AAP{/} batao!", t, u, None, size=112); q = smooth(ramp(t, u, u + .9))
    if q > 0: tput(img, options_card(), CX, 860 + (1 - q) * 60, q, 1, "options")
    sub(img, "Comment your answer!", t, T("comment"), y=1400, bg=YELLOW, size=58); TEXT_K = keep


# ── only in the YouTube video ─────────────────────────────────────────────
def fort(img, t, a): b, c = wd("fort", 1.4), wd("fort", 3.4); e = T(("end", "fort")) + .5; shots(img, t, [(a - .4, lambda: photo(img, "fort", t, a - .4, c + .6, z=(1.0, 1.10), fy=.45, band=(170, 120))), (c, lambda: photo(img, "fort2", t, c, e, z=(1.0, 1.08), fy=.40, band=(180, 120)))], .5); head(img, "{y}15 AUGUST 2025", t, a, b, size=124); two(img, "{y}LAL QILA", "Delhi", t, b, b + .3, c, (120, 84)); two(img, "Pradhan Mantri ne kiya", "MISSION ka {y}ELAAN", t, c, wd("fort", 5.0), None, (84, 112))


def krishna(img, t, a): b, c, d = wd("krishna", 1.4), wd("krishna", 3.3), wd("krishna", 4.6); vid(img, "return", t, a - .35, band=(150, 90)); credit(img, ILL, t, a); head(img, "Naam {y}MAHABHARAT{/} se aaya", t, a, b, size=100); two(img, "Shri Krishna ka", "{y}SUDARSHAN CHAKRA", t, b, wd("krishna", 2.3), c, (84, 104)); head(img, "{y}NISHAANA{/} lagakar…", t, c, d, size=108); head(img, "{y}WAPAS{/} laut aata tha!", t, d, None, size=108)


def two_(img, t, a): b, c = wd("two", 2.05), wd("two", 3.2); shots(img, t, [(a - .4, lambda: vid(img, "kill", t, b - 1.45, band=(140, 80))), (c, lambda: vid(img, "launch", t, c - .2, band=(120, 80)))], .35); credit(img, ILL, t, a); head(img, "Mission ke {y}2 KAAM", t, a, b, size=124); head(img, "1. Hamla {y}ROKNA", t, b, c, size=124); head(img, "2. Sateek {y}JAWAB{/} dena", t, c, None, size=116)


def how(img, t, a): vid(img, "inc", t, a - .35, band=(140, 90)); credit(img, ILL, t, a); two(img, "Par missile ko", "{y}HAWA MEIN{/} kaise rokte hain?", t, a, wd("how", .9), None, (84, 92))


def stepa(img, t, a): b = wd("stepa", 2.6); vid(img, "radar", t, a - .35, band=(140, 90)); credit(img, ILL, t, a); two(img, "STEP 1: {y}RADAR", "Aasman par nazar", t, a, wd("stepa", 1.3), b, (116, 88)); head(img, "Khatre ko {y}PAKADTA{/} hai", t, b, None, size=112)


def stepb(img, t, a): vid(img, "cmd", t, a - .35, band=(245, 110)); credit(img, ILL, t, a); two(img, "STEP 2: {y}COMMAND CENTRE", "Saari jaankari yahan", t, a, wd("stepb", .7), None, (92, 84))


def stepc(img, t, a):
    c = wd("stepc", 2.45); shots(img, t, [(a - .4, lambda: vid(img, "cmd", t, T("stepb") - .35, band=(245, 110))), (c - .25, lambda: vid(img, "kill", t, c - .30, band=(130, 80)))], .3); credit(img, ILL, t, a); two(img, "STEP 3:", "Sahi {y}HATHIYAR{/} chuno", t, a, wd("stepc", .75), c, (96, 104)); head(img, "{y}HAWA MEIN{/} khatam!", t, c, None, size=120)


def why(img, t, a): b, c, d = wd("why", 1.9), wd("why", 2.95), wd("why", 3.95); shots(img, t, [(a - .4, lambda: vid(img, "drone", t, a - .4, band=(140, 90))), (c - .15, lambda: vid(img, "inc", t, c - .15, band=(140, 90)))], .6); credit(img, ILL, t, a); two(img, "{y}EK HI{/} hathiyar", "kaafi kyun {y}NAHI?", t, a, wd("why", 1.1), b, (96, 112)); head(img, "Chhota {y}DRONE", t, b, c, size=128); head(img, "Tez {y}MISSILE", t, c, d, size=128); head(img, "Dono {y}ALAG{/} khatre hain", t, d, None, size=112)


def layer(img, t, a): b, c, d = wd("layer", 1.7), wd("layer", 3.55), wd("layer", 4.6); vid(img, "layers", t, a - .35, band=(140, 90)); credit(img, ILL, t, a); head(img, "Raksha Mantri ne bataya…", t, a, b, size=92); head(img, "Suraksha {y}3 LAYER{/} ki!", t, b, c, size=120); head(img, "Ek se bacha…", t, c, d, size=112); head(img, "{y}AGLI LAYER{/} taiyaar!", t, d, None, size=116)


ODI = (87.02, 21.44)


def real_w(img, t, d): paste(img, _bgd("iadws"), 1.0, (150, 120)); framed(img, "iadws", CX, 585, 1080, 720, t, d - .2)


def can(img, t, a):
    b, c, d = wd("can", 1.75), wd("can", 3.9), wd("can", 6.3); v0, v1 = V2(82, 22.5, 34, 26, 84), V2(85.5, 20.6, 13, 10, 82)
    def m(): scr, cam, lv = mapv(img, t, [(a - .4, v0), (b + .4, v0), (b + 2.4, v1), (a + 20, v1)]); x, y, _ = scr(*ODI); pin(img, x, y, t, wd("can", 4.6), RED_, 17); label(img, "ODISHA KA TAT", x - 250, y + 6, t, wd("can", 4.7), d - .1, RED_, 42, WHITE)
    shots(img, t, [(a - .4, m), (d, lambda: real_w(img, t, d))], .5); head(img, "Kya India ye {y}BANA{/} sakta hai?", t, a, b, size=104); head(img, "Elaan ke sirf {y}8 DIN{/} baad…", t, b, c, size=108); head(img, "{y}DRDO{/} ne kiya ek test", t, c, None, size=108); credit(img, REAL, t, d + .2)


def weap(img, t, a): b, c, d = wd("weap", 1.45), wd("weap", 2.95), wd("weap", 4.35); vid(img, "weap", t, a - .35, band=(140, 90)); credit(img, ILL, t, a); two(img, "{y}QRSAM", "Quick Reaction missile", t, a, a + .5, b, (110, 72)); two(img, "{y}VSHORADS", "bahut kam doori ki missile", t, b, b + .5, c, (110, 72)); two(img, "High power", "{y}LASER", t, c, c + .4, d, (84, 124)); two(img, "Teeno {y}EK HI", "{y}COMMAND CENTRE{/} se jude", t, d, wd("weap", 5.5), None, (100, 88))


def hit(img, t, a): b, c, d = wd("hit", .8), wd("hit", 1.6), wd("hit", 2.85); vid(img, "hit", t, a - .3, band=(140, 90)); credit(img, ILL, t, a); head(img, "{y}2 TEZ DRONE", t, b - .4, c, size=124); head(img, "+ {y}1 MULTI-COPTER", t, c, d, size=116); two(img, "Teeno", "{y}EK SAATH KHATAM!", t, d, wd("hit", 3.5), None, (88, 112))


def kph(img, t, t0, t1): z = 1.0 + .05 * ramp(t, t0, t1); place_pic(img, _photo("kusha", 2400), _bgd("kusha"), H / 2400 * 1.02 * z, .5, .5, W * .76, H / 2, 10)


def kusha(img, t, a):
    b, c, e, s = wd("kusha", 1.9), wd("kusha", 4.05), T(("end", "strong")) + .4, T("strong") - .1; X = dict(x=620, mw=1000); shots(img, t, [(a - .4, lambda: vid(img, "kusha", t, T("kusha") - .4, band=(140, 90))), (c, lambda: kph(img, t, c, e))], .5)
    credit(img, ILL, t, a, c); credit(img, "Asli photo: 23 July 2026 · PIB / DRDO", t, c + .2); head(img, "{y}JULY 2026", t, a, b, size=128); two(img, "Lambi doori ki missile", "{y}KUSHA", t, b, wd("kusha", 3.4), c, (84, 130))
    head(img, "Pehla test", t, c, s, y=400, size=112, **X); head(img, "{y}SAFAL!", t, c + .5, s, y=560, size=150, **X); head(img, "Aise hi hathiyar", t, s, None, y=360, size=100, **X); head(img, "kavach ko {y}MAZBOOT", t, wd("strong", 1.2), None, y=500, size=92, **X); head(img, "bana sakte hain", t, wd("strong", 2.3), None, y=635, size=92, **X)


def make(img, t, a): c = wd("make", 2.4); e = T(("end", "make")) + .5; shots(img, t, [(a - .4, lambda: photo(img, "drdo", t, a - .4, c + .5, z=(1.0, 1.08), band=(170, 120))), (c - .1, lambda: photo(img, "akash", t, c - .1, e, z=(1.0, 1.08), band=(170, 120)))], .5); two(img, "Research · Development", "{y}MANUFACTURING", t, a, wd("make", 1.7), c, (84, 112)); two(img, "Sab {y}INDIA{/} mein", "karne ka lakshya", t, c, wd("make", 3.5), None, (110, 92)); credit(img, "Asli photo: DRDO ki Akash missile", t, a + .2)


def still(img, t, a): b = wd("still", 2.65); vid(img, "build", t, a - .35, band=(150, 90)); credit(img, ILL, t, a); two(img, "Yaad rakhiye: kavach", "abhi {y}BAN RAHA{/} hai", t, a, wd("still", 1.7), b, (84, 108)); two(img, "TARGET", "{y}2035", t, b, wd("still", 3.4), None, (84, 130))


def quiz_bg(img, t, a):
    r = T("answer"); photo(img, "bg_w", t, a - .5, a + 20, z=(1.0, 1.08), band=(170, 150))
    if t > r + 1.0: o = img.copy(); photo(o, "fort", t, r + 1, r + 9, z=(1.0, 1.06), fy=.45, band=(190, 150)); img.paste(Image.blend(img.convert("RGB"), o.convert("RGB"), smooth(ramp(t, r + 1.0, r + 1.7))))


def card(img, t, a): photo(img, "bg_w", t, a - 12, a + 12, z=(1.08, 1.0), band=(210, 210)); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 - 28, smooth(ramp(t, a + .1, a + .9)), .90, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008, bg=YELLOW, size=32)


def one(name, fn, src=None):
    def f(img, t, k, a): fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Mission Sudarshan Chakra", "ka elaan kab hua?", CH4, 1)
SCENES = [one("hook", hook), one("night", night, MOD), one("stop", stop), one("name", name_), one("radar", radar), one("cmd", cmd), one("gone", gone), one("proof", proof), one("goal", goal), one("fort", fort, PHF), one("krishna", krishna), one("two", two_), one("how", how), one("stepa", stepa), one("stepb", stepb), one("stepc", stepc), one("why", why), one("layer", layer), one("can", can), one("weap", weap), one("hit", hit), one("kusha", kusha), one("make", make, PHA), one("still", still),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="15 AUGUST 2025!")], None), one("card", card), scene(999, "map", cam=[(0.0, INDIA_V)])]
if not WIDE: SCENES += [one("exam_s", exs), one("comment", exs)]
SCENES = sorted([x for x in SCENES if x["line"] == 999 or x["line"] in {N[k] for k in (_LONG if WIDE else _R)}], key=lambda s: s["line"])
