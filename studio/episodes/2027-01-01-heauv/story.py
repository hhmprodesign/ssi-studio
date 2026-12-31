"""DRDO HEAUV underwater robot. Voice parvati_excited. v2, 31 Dec 2026.
3D: blender_sub.py → assets/v (robot modelled from the PIB photo). Every text goes through tput() → check_text.py."""
import glob, math, os, subprocess
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk, paths
from script import EXAM_CARD, N

HIGHLIGHT, BORDERS = {}, []
ZOOMS = [(58.0, 124.0, -18.0, 38.0), (88.0, 101.0, 1.0, 12.0), (67.0, 81.0, 4.0, 14.0)]
NO_END_CARD = ("short",)
SOFT_CUTS, TEXT_K = True, 1.0         # calm fades between scenes (feedback 28 Dec: pictures changed too fast)
END_CREDIT = "PIB · DRDO · Naval News · NOAA · Photo: PIB / DRDO · 3D: made in Blender for illustration (credits in the description)"
ILL = "3D illustration, based on the PIB photo (DRDO)"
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
    x, y = (W - 230, 1000) if WIDE else (CX, 1690); tput(img, pill_sprite(text, 28 if WIDE else 32, (16, 28, 66), WHITE), x, y, fade(t, t0, until), 1.0, "tag")


@lru_cache(64)
def chip(text, font, size, bg=WHITE, fg=NAVY):
    f = ImageFont.truetype(os.path.join(A, "fonts", font + ".ttf"), size) if font else mk.MONT(size, 850); x0, y0, x1, y1 = f.getbbox(text); w, h = int(x1 - x0 + size * 1.2), int(size * 1.85); s = Image.new("RGBA", (w + 24, h + 28), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((12, 16, 12 + w, 16 + h), h // 2, fill=(0, 0, 0, 150)); s = s.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(s); d.rounded_rectangle((12, 8, 12 + w, 8 + h), h // 2, fill=bg + (255,)); d.text((12 + w / 2 - (x0 + x1) / 2, 8 + h / 2 - (y0 + y1) / 2), text, font=f, fill=fg); return s


def pin(img, x, y, t, t0, col=RED_, r=16):
    k = ramp(t, t0, t0 + .2)
    if k <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); q = ((t - t0) * .8) % 1; R = r + 60 * q; d.ellipse((x - R, y - R, x + R, y + R), outline=col + (int(200 * (1 - q) * k),), width=6); d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * k),), outline=(255, 255, 255, int(255 * k)), width=5); img.alpha_composite(lay)


# ════════════════════════════════════════════════════════════════════════
@lru_cache(8)
def stamp(size, year="2022"):
    """red rubber stamp: a real past question"""
    f1, f2 = mk.MONT(size, 900), mk.MONT(int(size * .56), 850); a, b = "UPSC PRELIMS", f"{year} ka asli sawaal"; w = int(max(f1.getlength(a), f2.getlength(b)) + size * 1.1); h = int(size * 2.35); s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((20, 26, 20 + w, 26 + h), size // 3, fill=(0, 0, 0, 150)); s = s.filter(ImageFilter.GaussianBlur(9)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), size // 3, fill=(255, 252, 246), outline=(200, 24, 30), width=max(6, size // 11)); d.rounded_rectangle((20 + size * .2, 20 + size * .2, 20 + w - size * .2, 20 + h - size * .2), size // 4, outline=(200, 24, 30), width=max(2, size // 30)); d.text((20 + w / 2, 20 + h * .36), a, font=f1, fill=(200, 24, 30), anchor="mm"); d.text((20 + w / 2, 20 + h * .73), b, font=f2, fill=NAVY, anchor="mm"); return s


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


def vid(img, shot, t, t0, band=(150, 110)):
    """the 3D shot, exactly one rendered picture per video frame (no skipped or repeated pictures); t0 = when it starts"""
    f = min(max(1 + int(round(t * 30)) - int(round(t0 * 30)), 1), _vn(shot)); a = cv2.imread(os.path.join(CACHE, V3 + "_" + shot, "%04d.jpg" % f))[..., ::-1]; paste(img, cv2.LUT(a, LIFT3), 1.0, band, False)


LIFT3 = np.clip(((lambda x: np.maximum(x + .10 * np.sin(2 * np.pi * (x - .5)) * .9, 0))(np.arange(256) / 255.0)) ** .92 * 262, 0, 255).astype(np.uint8)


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
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "DRDO HEAUV EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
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
    d.text((m, 200), "Ise banane wali DRDO lab NSTL", font=mk.MONT(46, 900), anchor="mm", fill=NAVY); d.text((m, 264), "kis shehar mein hai?", font=mk.MONT(46, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(CH4):
        y = 332 + i * 116; d.rounded_rectangle((78, y, w - 18, y + 96), 48, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 162, y + 84), fill=NAVY); d.text((126, y + 48), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((196, y + 48), o, font=mk.MONT(52, 850), anchor="lm", fill=NAVY)
    return s


CH4 = ("Kochi", "Visakhapatnam", "Mumbai", "Chennai"); HOT = (255, 205, 60); KOC, VIZ = (76.27, 9.97), (83.30, 17.69)


SENS, SPD, HIS, NXT = (.84, 1.82, 3.52, 5.04), (1.44, 4.08), 3.56, 2.28        # seconds, from speech recognition


def wd(name, sec): return T(name) + sec                    # a spoken word: seconds after the line starts


def two(img, a, b, t, t0, t1, until=None, z=(84, 104)):
    """two lines of headline: a small one, then the big one"""
    y1, y2 = (96, 236) if WIDE else (300, 425); head(img, a, t, t0, until, size=z[0], y=y1); head(img, b, t, t1, until, size=z[1], y=y2)


def hook(img, t, a):
    vid(img, "open", t, 0, band=(110, 70)); k, w, c, e = wd("hook", 2.28), wd("hook", 3.05), wd("hook", 4.65), T("subm") + .1
    y1, y2 = (112, 226) if WIDE else (310, 430); head(img, "INDIA ko {y}6 TON{/} ka", t, -1, k, size=92 if WIDE else 96, y=y1); head(img, "{y}UNDERWATER ROBOT", t, -1, k, size=104 if WIDE else 90, y=y2)
    head(img, "{y}KYUN{/} CHAHIYE?", t, k, w, size=150 if WIDE else 128, y=160 if WIDE else 360); two(img, "Wajah samundar ke neeche", "{r}CHHUPI{/} hai!", t, w, c, e, (88, 118) if WIDE else (72, 122))


def subm(img, t, a):
    vid(img, "threat", t, a - .5, band=(120, 80)); b, c = wd("subm", 1.1), wd("subm", 2.2); y = 150 if WIDE else 350; head(img, "{r}KHATRA #1", t, a, b, size=150 if WIDE else 150, y=y); two(img, "Dushman ki", "{r}SUBMARINE!", t, b, wd("subm", 1.7), c, (92, 132) if WIDE else (96, 138)); two(img, "Paani ke neeche {y}RADAR", "bhi nahi dekh paata!", t, c, wd("subm", 4.0), None, (92, 92) if WIDE else (76, 82))


def mine_(img, t, a):
    vid(img, "mines", t, a - .5, band=(120, 80)); b, c, d = wd("mine", 1.1), wd("mine", 2.15), wd("mine", 3.0); y = 150 if WIDE else 350; head(img, "{r}KHATRA #2", t, a, b, size=150, y=y); head(img, "Samundri {r}MINES!", t, b, c, size=128 if WIDE else 104, y=y); head(img, "Ek {r}DHAMAKA…", t, c, d, size=136 if WIDE else 124, y=y); two(img, "Aur poora jahaaz", "{r}KHATRE{/} mein!", t, d, wd("mine", 3.9), None, (92, 124) if WIDE else (92, 128))


def guard(img, t, a): b, c = wd("guard", 1.7), wd("guard", 2.6); vid(img, "open", t, a - .5 - (6.6 if WIDE else 6.0), band=(120, 80)); two(img, "Isliye DRDO ne banaya", "{y}HEAUV", t, a, b, c, (84, 140) if WIDE else (78, 150)); two(img, "Samundar ka", "{y}PAHREDAAR!", t, c, wd("guard", 3.3), None, (92, 132) if WIDE else (96, 122))


def pib(img, t, t0, t1, z=(1.0, 1.10)):
    """the real photo: full screen in the Reel, at the right with a soft copy behind it on YouTube"""
    q = ramp(t, t0, t1)
    if WIDE: a = _photo("pib", 2400); s = H / a.shape[0] * 1.22 * lerp(1.0, 1.05, q); place_pic(img, a, _bgd("pib_bg"), s, .48, .50, 1400, H / 2 - 30)
    else: photo(img, "pib", t, t0, t1, z=z, fx=.47, fy=.52, band=(130, 90))


def full(img, t, a):
    pib(img, t, a - .4, T(("end", "full")) + .4); x, m = 560, 960; b, e = wd("full", 1.7), wd("full", 4.4); head(img, "{y}HEAUV{/} ka full form?", t, a, e, y=250, size=84, x=x, mw=m)
    for i, (w, s_) in enumerate((("{y}H{/}IGH {y}E{/}NDURANCE", 0), ("{y}A{/}UTONOMOUS", 1.0), ("{y}U{/}NDERWATER", 1.65), ("{y}V{/}EHICLE", 2.25))): head(img, w, t, b + s_, e, y=410 + 112 * i, size=88, x=x, mw=m)
    head(img, "AUTONOMOUS", t, e, None, y=430, size=104, x=x, mw=m); head(img, "matlab, jo {y}KHUD{/} chale!", t, e + .9, None, y=570, size=84, x=x, mw=m)


def gps(img, t, a):
    t0 = a - .5; f = int(round(t * 30)) - int(round(t0 * 30)); w0, w1 = 89, 101; b, e = wd("gps", 2.72), None
    if f < w0: vid(img, "gpsa", t, t0, band=(120, 60))
    elif f >= w1: vid(img, "gpsb", t, t0 + 88 / 30, band=(120, 80))
    else:                                                       # the camera goes under: the waterline climbs up the picture
        vid(img, "gpsa", t, t0, band=(120, 60)); o = img.copy(); vid(o, "gpsb", t, t0 + 88 / 30, band=(120, 80)); q = (f - w0 + .5) / (w1 - w0); x = np.arange(W); yl = H * (1.06 - 1.14 * q * q * (3 - 2 * q)) + H * .016 * np.sin(x / W * 7 + f * .5) + H * .007 * np.sin(x / W * 23 - f * .8); d = np.arange(H)[:, None] - yl[None]; k = np.clip(d / 5 + .5, 0, 1); A_, B_ = np.asarray(img.convert("RGB")).astype(np.float32), np.asarray(o.convert("RGB")).astype(np.float32); r = A_ * (1 - k[..., None]) + B_ * k[..., None]; r += (np.exp(-np.abs(d) / (H * .010)) * .55 + np.exp(-np.clip(d, 0, None) / (H * .06)) * (d > 0) * .22)[..., None] * (np.array([215, 240, 245]) - r); img.paste(Image.fromarray(np.clip(r, 0, 255).astype(np.uint8)))
    two(img, "Paani ke andar", "{r}GPS{/} kaam nahi karta!", t, a, wd("gps", 1.2), b, (84, 100) if WIDE else (88, 82)); two(img, "Satellite ka {y}SIGNAL", "paani mein {r}RUK{/} jaata hai", t, b, wd("gps", 4.15), e, (92, 92) if WIDE else (92, 76))


def move(img, t, a): vid(img, "side", t, a - .5, band=(120, 70)); two(img, "Aisi machines apni", "har {y}MOVEMENT{/} naapti hain", t, a, wd("move", 1.65), None, (76, 86) if WIDE else (84, 72)); sub(img, "Motion sensors", t, wd("move", 2.4), None, y=950 if WIDE else 1440, bg=YELLOW)


def sens(img, t, a):
    vid(img, "side", t, T("move") - .5, band=(120, 70)); J = [wd("sens", x) for x in SENS]; head(img, "Kitna {y}MUDE?", t, a, J[0], size=112); head(img, "Kitna {y}AAGE{/} badhe?", t, J[0], J[1], size=108); head(img, "Sab {y}SENSORS{/} note karte hain", t, J[1], J[2], size=92); head(img, "Phir {y}SOUND{/} neeche bhejkar…", t, J[2], J[3], size=92); head(img, "Seabed se {y}SPEED{/} naapi!", t, J[3], None, size=100); sub(img, "Naam: Doppler Velocity Log (DVL)", t, J[3] + .5, None, y=950, bg=YELLOW)


def sonar(img, t, a):
    vid(img, "sonar", t, a - .5 - (3.6 if WIDE else 0), band=(120, 80)); b, c, d = wd("sonar", 1.38), wd("sonar", 3.15), wd("sonar", 5.3); y = 150 if WIDE else 350; head(img, "Ye {y}SOUND{/} bhejta hai", t, a, b, size=112 if WIDE else 92, y=y); head(img, "{y}TAKRAKAR{/} laut-ti hai", t, b, c, size=112 if WIDE else 86, y=y); two(img, "Chhupi cheez ka", "{y}PATA{/} chal jaata hai!", t, c, wd("sonar", 4.4), d, (92, 112) if WIDE else (92, 84)); two(img, "Yahi hai", "{y}SONAR!", t, d, wd("sonar", 6.05), None, (76, 116) if WIDE else (92, 156))


def fast(img, t, a): vid(img, "role", t, a - .5, band=(130, 80)); two(img, "Paani mein sound, hawa se", "{y}4 GUNA{/} TEZ!", t, a, wd("fast", 1.65), None, (76, 104)); sub(img, "Samundar: lagbhag 1,500 m/s · Hawa: lagbhag 340 m/s", t, wd("fast", 2.0), None, y=950, bg=YELLOW)


V_IN = V2(78.5, 17.5 if WIDE else 15.5, 36, 26, 82); V_AR = V2(71.5, 14.8, 21, 20, 82)


def place_(img, scr, p, name, t, t0, until=None, dx=0, dy=0, bg=WHITE, fg=NAVY, size=None): x, y, _ = scr(*p); label(img, name, x + dx, y + dy, t, t0, until, bg, size, fg)


def amap(img, t, a, e): scr, cam, lv = mapv(img, t, [(a - .4, V_IN), (a, V_IN), (a + 1.6, V_AR), (e + 1, V_AR)]); place_(img, scr, (66.3, 14.6) if WIDE else (69.2, 13.6), "ARABIAN SEA", t, a + .7, None, 0, 0, YELLOW, NAVY, 56 if WIDE else 54)


def trial(img, t, a):
    m, b = wd("trial", 1.75), wd("trial", 3.2); e = T(("end", "trial")) + .4; shots(img, t, [(a - .4, lambda: amap(img, t, a, b)), (b - .15, lambda: pib(img, t, b - .3, e + .3))], .5); head(img, "{y}DECEMBER 2026", t, a, m, size=116 if WIDE else 108); head(img, "Sea {y}TRIALS{/} mein…", t, m, b - .1, size=116 if WIDE else 104)
    if WIDE: head(img, "Iske {y}SONAR{/} ne", t, b, None, y=400, size=108, x=560, mw=960); head(img, "{y}TARGETS{/} pakde!", t, b + .8, None, y=545, size=108, x=560, mw=960); label(img, "Asli photo: PIB", 560, 690, t, b + .9, None, WHITE, 38)
    else: two(img, "Iske {y}SONAR{/} ne", "{y}TARGETS{/} pakde!", t, b, b + .8, None, (104, 104)); sub(img, "Asli photo: PIB", t, b + .6, None, y=1440)


def smap(img, t, a): b = wd("map", 1.42); vid(img, "scan", t, a - .5, band=(150, 80)); head(img, "Itna hi {y}NAHI!", t, a, b, size=124); head(img, "Samundar ke tal ka {y}MAP{/} bhi!", t, b, None, size=104); sub(img, "Sonar banaya: NPOL, DRDO", t, b + .8, None, y=950)


def spec(img, t, a):
    b = wd("spec", 1.3); e = T(("end", "spec")); vid(img, "patrol" if WIDE else "dive", t, a - .5, band=(130, 90)); two(img, "Design: {y}15 DIN{/} tak", "paani ke neeche {y}NIGRAANI", t, a, wd("spec", 2.2), None, (88, 80) if WIDE else (104, 62)); n = 1 + int(14.99 * ramp(t, b, e - .5))
    if t > b: x, y = (300, 820) if WIDE else (CX, 1395); tput(img, pill_sprite(f"DIN {n}", 84, YELLOW, NAVY), x, y, ramp(t, b, b + .3), 1.0, "days", 1.0)
    sub(img, "Ye design figure hai (reported)", t, a + .7, None, y=960 if WIDE else 1520, size=36 if WIDE else 42)


def depth(img, t, a):
    b = wd("depth", .7); e = T(("end", "depth")); vid(img, "dive", t, a - .5, band=(130, 90)); two(img, "Aur gehrai?", "{y}300 METRE{/} tak!", t, a, b, None, (76, 98)); q = ramp(t, b, e - .4); n = int(300 * q * q * (3 - 2 * q)) // 5 * 5
    if t > b: tput(img, pill_sprite(f"{n} m", 92, YELLOW, NAVY), 400, 800, ramp(t, b, b + .3), 1.0, "depth", 1.0)
    sub(img, "Ye bhi design figure hai (reported)", t, a + .9, None, y=960, size=36)


def speed(img, t, a): b, c = wd("speed", SPD[0]), wd("speed", SPD[1]); vid(img, "cruise", t, a - .5, band=(130, 80)); head(img, "Iski normal {y}SPEED?", t, a, b, size=112); head(img, "Sirf {y}5.6 KM/H", t, b, c, size=136); head(img, "Tez {y}PAIDAL CHAAL{/} jitni!", t, c, None, size=108); sub(img, "Maximum: lagbhag 15 km/h (design)", t, c + .5, None, y=950)


def hist(img, t, a):
    b, c = wd("hist", 1.3), wd("hist", HIS); v = V2(80.5, 13.5, 27, 20, 82); scr, cam, lv = mapv(img, t, [(a - .4, v), (a + 12, v)]); x, y, _ = scr(*KOC); pin(img, x, y, t, a + .8, RED_, 17); label(img, "KOCHI", x - 130, y + 4, t, a + .9, None, RED_, 46, WHITE); head(img, "Safar kab {y}SHURU{/} hua?", t, a, b, size=100)
    head(img, "Kochi se {y}LAKE{/} tak", t, b, None, size=100); label(img, "March 2024: pehla surface run", 1390, 420, t, b + .4, None, WHITE, 46); label(img, "March 2025: lake trials", 1390, 540, t, c, None, WHITE, 46); label(img, "December 2026: Arabian Sea", 1390, 660, t, c + 1.6, None, YELLOW, 46)


def nxt(img, t, a): b = wd("next", NXT); pib(img, t, a - .4, T(("end", "next")) + .4); x, m = 560, 960; head(img, "Abhi NAVY mein", t, a, b, y=400, size=96, x=x, mw=m); head(img, "{r}SHAAMIL NAHI!", t, a + 1.0, b, y=540, size=108, x=x, mw=m); head(img, "Aage aur {y}GEHRE", t, b, None, y=400, size=104, x=x, mw=m); head(img, "trials honge!", t, b + .7, None, y=540, size=104, x=x, mw=m)


def exs(img, t, a):
    global TEXT_K
    A0 = T("exam_s"); keep = TEXT_K; TEXT_K = 1.0 if t > A0 + 2 else TEXT_K                  # question and "comment" are one picture: nothing may fade between them
    photo(img, "bg_t", t, A0 - .5, S.CUT.dur, z=(1.0, 1.10), band=(170, 150)); head(img, "Ab {y}AAPKI{/} baari!", t, A0, None, size=104); q = ease(ramp(t, A0 + .35, A0 + .85))
    if q > 0: tput(img, options_card(), CX, 860 + (1 - q) * 160, q, 1, "options")
    sub(img, "Comment your answer!", t, T("comment"), y=1400, bg=YELLOW, size=58); TEXT_K = keep


def quiz_bg(img, t, a):
    r = T("answer")
    if t > r + 1.0: viz(img, t, r); return
    photo(img, "bg_w", t, a - .5, a + 17, z=(1.0, 1.10), band=(150, 130))
    if t > r + .1: o = img.copy(); viz(o, t, r); img.paste(Image.blend(img.convert("RGB"), o.convert("RGB"), smooth(ramp(t, r + .1, r + 1.0))))


def viz(img, t, r): v = V2(90.5, 16.5, 27, 20, 82); scr, cam, lv = mapv(img, t, [(r - .5, v), (r + 9, v)]); x, y, _ = scr(*VIZ); pin(img, x, y, t, r + .5, RED_, 17); label(img, "NSTL, VISAKHAPATNAM", x - 60, y - 70, t, r + .6, None, RED_, 42, WHITE)


def card(img, t, a): photo(img, "bg_w", t, a - 12, T("back") + .5, z=(1.08, 1.0), band=(200, 200)); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 - 28, smooth(ramp(t, a + .1, a + .9)), .90, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008, bg=YELLOW, size=32)


def back(img, t, a): b = wd("back", 1.0); vid(img, "open", t, a - .5 - 9.0, band=(130, 80)); head(img, "Toh batao…", t, a, b, size=108); head(img, "Agla video kis {y}MACHINE{/} par?", t, b, None, size=100)


def one(name, fn, src=ILL):
    def f(img, t, k, a): fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


PB = "Photo: PIB / DRDO"; NN = ILL + " · design figures: Naval News"; Q = ("Ise banane wali DRDO lab NSTL", "kis shehar mein hai?", CH4, 1)
SCENES = [one("hook", hook), one("subm", subm, "3D illustration"), one("mine", mine_, "3D illustration"), one("guard", guard), one("full", full, PB), one("gps", gps, "3D illustration (not to scale)"), one("move", move), one("sens", sens), one("sonar", sonar), one("fast", fast, "3D illustration · Speed of sound: NOAA"), one("trial", trial, PB + " · " + MAPSRC), one("map", smap), one("spec", spec, NN), one("depth", depth, NN), one("speed", speed, NN), one("hist", hist, MAPSRC), one("next", nxt, PB),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="VISAKHAPATNAM!")], ILL), one("card", card, None), one("back", back), scene(999, "map", cam=[(0.0, INDIA_V)])]
if not WIDE: SCENES += [one("exam_s", exs), one("comment", exs)]
SCENES = sorted(SCENES, key=lambda s: s["line"])
