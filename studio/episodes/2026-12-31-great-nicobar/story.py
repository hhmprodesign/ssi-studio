"""UPSC ne poocha #2: Great Nicobar. Voice parvati_excited at normal speed. 30 Dec 2026.
3D island: blender_island.py → assets/v (Sentinel-2 colours, Copernicus heights). Every text goes through tput() → check_text.py."""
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
END_CREDIT = "UPSC · DGLL · IDSA · Contains modified Copernicus data · Photos: Wikimedia Commons · 3D: Blender, Poly Haven (credits in the description)"
ILL = "Photos: Wikimedia Commons"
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


def hook(img, t, a):
    b = beat("hook", .42); end = T(("end", "hook")) + .35; vid(img, "open", t, 0, band=(60, 70))
    head(img, "UPSC ka ye {y}SAWAAL…", t, -1, b, size=104 if WIDE else 92, y=150 if WIDE else 330); head(img, "Bina {y}MAP{/} dekhe", t, b, end, size=92 if WIDE else 96, y=120 if WIDE else 310); head(img, "bata sakte ho?", t, b + .45, end, size=92 if WIDE else 96, y=236 if WIDE else 430)
    k = ramp(t, .25, .4)
    if .25 <= t: tput(img, stamp(92 if WIDE else 92, "2017").rotate(4, Image.BICUBIC, expand=True), CX, 900 if WIDE else 1430, k * (1 - ramp(t, b + .1, b + .35)), lerp(1.7, 1.0, ease(k)), "stamp", 1.0)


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
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "GREAT NICOBAR EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (k, v) in enumerate(EXAM_CARD[:n]):
        y = 190 + i * rh
        if i % 2 == 0: d.rounded_rectangle((60, y, 20 + w, y + rh - 8), 18, fill=(238, 243, 252))
        d.text((92, y + rh / 2 - 4), k, font=mk.MONT(38, 700), anchor="lm", fill=(70, 84, 120)); d.text((w - 12, y + rh / 2 - 4), v, font=mk.MONT(40, 900), anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


# ── map ─────────────────────────────────────────────────────────────────
GN, SUM, SRI, BOR, JAV, CHN, RON, MIN = (93.80, 6.80), (95.24, 5.57), (81.89, 7.02), (108.92, 1.16), (106.02, -5.89), (80.27, 13.08), (95.117, 6.075), (73.05, 8.28)
SEA_, HOT = (40, 150, 255), (255, 205, 60)


def at(scr, lo, la): x, y, _ = scr(lo, la); return x, y


def dist(img, scr, a, b, t, t0, km, col=HOT, until=None, dur=1.1, dx=0, dy=-64, size=None, f=.5):
    """a line that runs from a to b while the kilometres count up"""
    q = ease(ramp(t, t0, t0 + dur)); k = 1 if until is None else 1 - ramp(t, until - .25, until)
    if q <= 0 or k <= 0: return
    P = [at(scr, lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for u in np.linspace(0, 1, 40)]; stroke(img, part(P, q), (255, 255, 255), 16, k); stroke(img, part(P, q), col, 9, k, False)
    x, y = at(scr, lerp(a[0], b[0], f), lerp(a[1], b[1], f)); n = km if q >= 1 else int(round(km * q / 10.0)) * 10; tput(img, pill_sprite(f"{n:,} km", size or (56 if WIDE else 62), HOT, NAVY), x + dx, y + dy, min(1, q * 4) * k, pop(t, t0 + dur, .3, .12) if t > t0 + dur else 1, "km%d" % km, 1.0)


def here(img, scr, t, t0, until=None, dx=0, dy=-70, name="GREAT NICOBAR"):
    x, y = at(scr, *GN); r = (t * .8) % 1; stroke(img, [(x + math.cos(u) * (18 + 60 * r), y + math.sin(u) * (18 + 60 * r)) for u in np.linspace(0, 6.284, 40)], HOT, 5, (1 - r) * ramp(t, t0, t0 + .3), False); pin(img, x, y, t, t0, RED_, 15); label(img, name, x + dx, y + dy, t, t0 + .1, until, RED_, 38 if WIDE else 40, WHITE)


def place_(img, scr, p, name, t, t0, until=None, dx=0, dy=0, bg=WHITE, fg=NAVY, size=None): x, y = at(scr, *p); label(img, name, x + dx, y + dy, t, t0, until, bg, size, fg)


# ── question ────────────────────────────────────────────────────────────
OPT = (("A", "Sumatra"), ("B", "Borneo"), ("C", "Java"), ("D", "Sri Lanka")); CH4 = ("Six Degree", "Eight Degree", "Nine Degree", "Ten Degree")


@lru_cache(16)
def optpill(i, state=0):
    """answer option · state 0 plain, 1 right, 2 wrong"""
    w, h = (560, 116) if WIDE else (470, 128); bg, fg, dot = ((255, 255, 255), NAVY, NAVY) if state == 0 else (GREEN_, WHITE, (20, 110, 60)) if state == 1 else ((205, 210, 220), (110, 118, 135), (140, 148, 165)); s = Image.new("RGBA", (w + 40, h + 44), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((20, 28, 20 + w, 28 + h), h // 2, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(9)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 18, 20 + w, 18 + h), h // 2, fill=bg); r = h / 2 - 12; cx, cy = 20 + h / 2, 18 + h / 2; d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=dot); d.text((cx, cy), OPT[i][0], font=mk.MONT(50, 900), fill=WHITE, anchor="mm"); f = mk.MONT(56 if WIDE else 50, 850)
    while f.getlength(OPT[i][1]) > w - h - 40: f = mk.MONT(f.size - 2, 850)
    d.text((20 + h + 8, cy), OPT[i][1], font=f, fill=fg, anchor="lm"); return s


def opt_xy(i): return ((CX + (-310, 310)[i % 2], 800 + i // 2 * 140) if WIDE else (CX + (-245, 245)[i % 2], 1290 + i // 2 * 165))


@lru_cache(4)
def digit(n):
    s = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.ellipse((50, 50, 250, 250), fill=(255, 205, 60), outline=WHITE, width=10); d.text((150, 148), str(n), font=mk.MONT(130, 900), fill=NAVY, anchor="mm"); return s


def ask(img, t, a):
    vid(img, "open", t, 0, band=(110, 90)); b = beat("ask", .52); e = T("opts") + .05; y1, y2, z = (120, 236, 92) if WIDE else (310, 430, 92)
    head(img, "India ke {y}GREAT NICOBAR", t, a, b, size=z, y=y1); head(img, "ke sabse {y}PAAS…", t, a + .7, b, size=z, y=y2); head(img, "In chaaron mein se", t, b, e, size=z, y=y1); head(img, "kaunsa {y}ISLAND{/} hai?", t, b + .5, e, size=z, y=y2)


def opts(img, t, a):
    e = T(("end", "opts")); nx = T("sl") if "exam_s" in CN else T("tease"); vid(img, "open", t, 0, band=(110, 150)); L = lambda f: lerp(a, e, f)
    head(img, "Great Nicobar ke", t, a, None, size=76 if WIDE else 84, y=110 if WIDE else 300); head(img, "sabse {y}PAAS{/} kaun?", t, a, None, size=104 if WIDE else 104, y=226 if WIDE else 425)
    for i, f in enumerate((.02, .30, .54, .76)): x, y = opt_xy(i); tput(img, optpill(i), x, y, ramp(t, L(f), L(f) + .2), pop(t, L(f), .28, .03), "opt%d" % i, 1.0)
    if nx - e > 1.8:                                            # 3-2-1
        for n in (3, 2, 1):
            t0 = e + .12 + (3 - n) * .78
            if t0 <= t < t0 + .78: tput(img, digit(n), CX, 620, ramp(t, t0, t0 + .1) * (1 - ramp(t, t0 + .66, t0 + .77)), pop(t, t0, .3, .2), "digit", 1.0)


V_SL = V2(87.6, 8.4, 23, 19.5, 82); V_SU = V2(94.7, 6.35, 8.6, 5.4, 82); V_CH = V2(87.2, 9.8, 25, 20.5, 82)


def sl(img, t, a):
    b, e = beat("sl", .36), T(("end", "sl")) + .4; scr, cam, lv = mapv(img, t, [(a - .4, V_SL), (e, V_SL)]); here(img, scr, t, a, None, -10 if WIDE else -90, 74); place_(img, scr, (80.7, 7.6), "SRI LANKA", t, a + .1, None, -20 if WIDE else 20, -110); dist(img, scr, GN, SRI, t, b, 1300, until=None); head(img, "SRI LANKA?", t, a, b - .05, size=120); head(img, "{r}NAHI!{/} Itna door!", t, b)


def ans(img, t, a):
    b, e = beat("ans", .52), T(("end", "ans")) + .4; scr, cam, lv = mapv(img, t, [(a - .4, V_SL), (a - .1, V_SL), (a + 1.2, V_SU), (e, V_SU)]); here(img, scr, t, a, None, -40, -78); place_(img, scr, (96.4, 4.55), "SUMATRA (Indonesia)" if WIDE else "SUMATRA", t, a + .9, None, 0, 0, GREEN_, WHITE, 46); dist(img, scr, GN, SUM, t, b - .1, 200, GREEN_, dur=.9, dx=170, dy=-20); head(img, "Sahi jawab…", t, a, a + 1.0); head(img, "{y}SUMATRA!", t, a + 1.0, None, size=140 if WIDE else 130)


def chen(img, t, a):
    b, e = beat("chen", .45), T(("end", "chen")) + .4; scr, cam, lv = mapv(img, t, [(a - .4, V_SU), (a - .1, V_SU), (a + 1.3, V_CH), (e, V_CH)]); here(img, scr, t, a, None, -210 if WIDE else -150, 62 if WIDE else 74); place_(img, scr, CHN, "CHENNAI", t, a + 1.0, None, 30, -66, ORANGE, NAVY, 42); dist(img, scr, GN, SUM, t, a - 2, 200, GREEN_, dx=130 if WIDE else 30, dy=14 if WIDE else 130, size=42); dist(img, scr, GN, CHN, t, b, 1600, dx=60, dy=-60); head(img, "Aur hamara {y}CHENNAI?", t, a, b); head(img, "Poore {y}1,600 KM{/} door!", t, b, None, size=100 if WIDE else 88)


def south_xy(t, t0, pt):
    """where a grid point (px, py) of the island picture stands on screen in the south shot (same camera path as blender_island.py)"""
    g = lambda px, py: np.array([(px / 3395 - .5) * 509.25, (.5 - py / 4870) * 730.5, 0.0]); n = _vn("south"); f = min(max(int(round(t * 30)) - int(round(t0 * 30)), 0), n - 1); q = f / (n - 1); e = q * q * (3 - 2 * q); tip = g(1975.4, 4156.0); an = math.radians(lerp(-150, -95, q)); d = lerp(120, 62, e)
    c = tip + [math.cos(an) * d, math.sin(an) * d, lerp(46, 24, q)]; l = tip + [4, lerp(26, 12, q), 0]; z = l - c; z /= np.linalg.norm(z); r = np.cross(z, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, z); v = g(*pt) - c; k = H * (25 if WIDE else 26) / 24 / v.dot(z); return W / 2 + v.dot(r) * k, H / 2 - v.dot(u) * k


INDIRA, GALA = (1975.4, 4156.0), (2200, 3850)


def ip(img, t, a):
    b, e = beat("ip", .50), T(("end", "ip")) + .4
    shots(img, t, [(a - .4, lambda: vid(img, "south", t, a - .5)), (b + .35, lambda: fly(img, "light", ramp(t, b + .2, e), *LP[0], water=1.0, t=t))], .5); x, y = south_xy(t, a - .5, INDIRA)
    if t < b + .5: pin(img, x, y, t, a + .5, RED_, 16) if t < b + .35 else None; label(img, "INDIRA POINT", x + (30 if WIDE else -60), y + 74, t, a + .6, b + .3, RED_, 40, WHITE)
    head(img, "{y}INDIRA POINT", t, a + .5, b, size=120 if WIDE else 112); head(img, "India ka sabse", t, b, None, size=76 if WIDE else 84, y=110 if WIDE else 300); head(img, "{y}SOUTHERN{/} point!", t, b + .15, None, size=104 if WIDE else 104, y=226 if WIDE else 425)


LP = (((.50, .56, 1.35, -.02, .0, .0), (.50, .56, 1.45, .02, .0, .10)), ((.42, .57, 1.40, .02, .0, .0), (.42, .58, 1.55, -.02, .0, .10))) if WIDE else (((.50, .60, 1.35, -.02, .0, .0), (.50, .62, 1.45, .02, .0, .10)), ((.45, .59, 1.40, .02, .0, .0), (.455, .59, 1.52, -.01, .0, .10)))


def sink(img, t, a):
    b, c, e = beat("sink", .34), beat("sink", .60), T(("end", "sink")) + .4; p, q = LP[1]; k = ramp(t, a - .3, e); sh = max(0, 1 - abs(t - a - .9) / .9) * .0016; d = .030 * ease(ramp(t, c, c + 1.1))
    pp = tuple(lerp(u, v, k) for u, v in zip(p, q)); pp = (pp[0] + sh * math.sin(t * 46), pp[1] - d + sh * math.cos(t * 39)) + pp[2:]; fly(img, "light2", 0, pp, pp, water=1.2, t=t); head(img, "2004 ka {r}BHOOKAMP", t, a, b, size=100 if WIDE else 92); head(img, "Indira Point", t, b, None, size=76 if WIDE else 84, y=110 if WIDE else 300); head(img, "neeche {r}DHANS GAYA!", t, c, None, size=100 if WIDE else 92, y=226 if WIDE else 425)
    x, y = (1420, 520) if WIDE else (850, 800); w = ease(ramp(t, c, c + .9))
    if w > 0: stroke(img, [(x, y), (x, y + 230 * w)], RED_, 18); stroke(img, [(x - 44, y + 230 * w - 48), (x, y + 230 * w), (x + 44, y + 230 * w - 48)], RED_, 18)
    label(img, "4.25 metre", x, y - 56, t, c + .1, None, YELLOW, 54 if WIDE else 46)


@lru_cache(2)
def options_card():
    w, h = 920, 790; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s); m = 30 + w / 2
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((m - 240, 62, m + 240, 138), 38, fill=ORANGE); d.text((m, 100), "EXAM QUESTION", font=mk.MONT(44, 900), anchor="mm", fill=WHITE)
    d.text((m, 200), "Andaman aur Nicobar ko", font=mk.MONT(46, 900), anchor="mm", fill=NAVY); d.text((m, 264), "kaunsa channel alag karta hai?", font=mk.MONT(46, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(CH4):
        y = 332 + i * 116; d.rounded_rectangle((78, y, w - 18, y + 96), 48, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 162, y + 84), fill=NAVY); d.text((126, y + 48), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((196, y + 48), o, font=mk.MONT(52, 850), anchor="lm", fill=NAVY)
    return s


def ask_s(img, t, a):
    c = beat("exam_s", .76); q = ramp(t, a - .3, S.CUT.dur); fly(img, "atoll", q, (.42, .5, 1.12, .03, .0, .0), (.40, .5, 1.12, -.03, -.01, .08), water=1.0, t=t, band=(170, 150)); head(img, "Ab {y}AAPKI{/} baari!", t, a, None, size=104); q = ease(ramp(t, a + .35, a + .85))
    if q > 0: tput(img, options_card(), CX, 860 + (1 - q) * 160, q, 1, "options")
    sub(img, "Comment your answer!", t, c, y=1400, bg=YELLOW, size=58)


# ── YouTube ─────────────────────────────────────────────────────────────
V_ALL = V2(97.5, 2.6, 46, 20, 84)


def four(img, scr, t, t0, d=.4, skip=()):
    for i, (p, n) in enumerate((((104.5, 1.4), "Sumatra"), ((114.0, .3), "Borneo"), ((110.2, -7.3), "Java"), ((80.7, 7.6), "Sri Lanka"))):
        if n not in skip: place_(img, scr, p, n, t, t0 + i * d, None, 0, 0 if n != "Java" else 30)


def tease(img, t, a):
    b, e = beat("tease", .34), T(("end", "tease")) + .4; scr, cam, lv = mapv(img, t, [(a - .4, V_SU), (b - .2, V_SU), (b + 1.3, V_ALL), (e, V_ALL)]); here(img, scr, t, a, None, 0, -72); head(img, "Jawab {y}SOCH LO!", t, a, b); head(img, "Chaaron ki {y}DOORI{/} naapte hain", t, b); four(img, scr, t, b + 1.3, .3)


def java(img, t, a): scr, cam, lv = mapv(img, t, [(a - .4, V_ALL), (a + 9, V_ALL)]); b = beat("java", .45); here(img, scr, t, a - 1, None, 0, -72); four(img, scr, t, a - 3, 0); dist(img, scr, GN, JAV, t, b, 1950, dx=-160, dy=30, dur=1.5); head(img, "1. {y}JAVA", t, a, b); head(img, "JAVA: {y}1,950 KM", t, b)


def born(img, t, a): scr, cam, lv = mapv(img, t, [(a - .4, V_ALL), (a + 9, V_ALL)]); b = beat("born", .40); here(img, scr, t, a - 1, None, 0, -72); four(img, scr, t, a - 3, 0); dist(img, scr, GN, JAV, t, a - 3, 1950, (170, 185, 210), dx=-140, dy=30, size=42); dist(img, scr, GN, BOR, t, b, 1800, dx=60, dy=-50, dur=1.4); head(img, "2. {y}BORNEO", t, a, b); head(img, "BORNEO: {y}1,800 KM", t, b)


def trap(img, t, a):
    b, c = beat("trap", .24), beat("trap", .66); scr, cam, lv = mapv(img, t, [(a - .4, V_CH), (a - .1, V_CH), (a + 1.4, V_SU), (a + 20, V_SU)]); here(img, scr, t, a + .6, None, -40, -78); place_(img, scr, (96.4, 4.55), "SUMATRA", t, a + 1.0, None, 0, 0, WHITE, NAVY, 46); dist(img, scr, GN, SUM, t, c, 200, GREEN_, dur=1.0, dx=170, dy=-20); head(img, "Exam ka {r}TRAP!", t, a, b); head(img, "Kai websites: {r}1,192 KM", t, b, c); head(img, "Map par: sirf {y}200 KM!", t, c); label(img, "1,192 km", 420, 560, t, b + .3, None, WHITE, 72); q = ease(ramp(t, c, c + .25))
    if q > 0: stroke(img, [(250, 600), (250 + 340 * q, 600 - 80 * q)], RED_, 16)


V_RO = V2(94.5, 6.35, 5.4, 4, 82)


def rondo(img, t, a): b, c = beat("rondo", .42), beat("rondo", .60); scr, cam, lv = mapv(img, t, [(a - .4, V_SU), (a - .1, V_SU), (a + 1.2, V_RO), (a + 9, V_RO)]); here(img, scr, t, a, None, -60, -78); x, y = at(scr, *RON); pin(img, x, y, t, b, ORANGE, 15); label(img, "RONDO (Indonesia)", x + 190, y + 62, t, b + .1, None, ORANGE, 42); dist(img, scr, GN, RON, t, c, 160, dx=120, dy=-50, dur=.9); head(img, "Isse bhi {y}PAAS{/} kuch hai!", t, a, b); head(img, "Chhota island: {y}RONDO", t, b, c); head(img, "Sirf {y}160 KM!", t, c, None, size=130)


def light(img, t, a): b, e = beat("light", .50), T(("end", "light")) + .4; q = ramp(t, a - .3, e); fly(img, "tip", q, (.84, .72, 1.9, -.02, .0, .0), (.86, .74, 2.35, .02, .0, .10), water=1.2, t=t); head(img, "Lighthouse ka neeche ka hissa…", t, a, b); head(img, "{r}SAMUNDAR{/} ke andar!", t, b, None, size=110); sub(img, "Tower ka 4.25 m hissa paani mein (DGLL)", t, b + .3)


def deg(img, scr, la, x0, x1, t, t0, text, col, lx, dy=0, until=None):
    q = ease(ramp(t, t0, t0 + .8))
    if q <= 0: return
    P = [at(scr, lerp(x0, x1, u), la) for u in np.linspace(0, 1, 41)]
    for i in range(0, int(40 * q), 2): stroke(img, P[i:i + 2], col, 9, 1, False)
    x, y = at(scr, lx, la); label(img, text, x, y + dy, t, t0 + .4, until, col, 44, NAVY if col != SEA_ else WHITE)


def six(img, t, a): b, c = beat("six", .34), beat("six", .70); v = V2(94.6, 6.6, 9.4, 6, 82); scr, cam, lv = mapv(img, t, [(a - .4, v), (a + 9, v)]); here(img, scr, t, a, None, -40, -78); place_(img, scr, (96.4, 4.75), "SUMATRA", t, a + .3); deg(img, scr, 6.12, 90.3, 98.6, t, c - .1, "SIX DEGREE CHANNEL", HOT, 92.1, 0); head(img, "{y}CHANNELS{/} yaad kar lo!", t, a, b); head(img, "Great Nicobar aur Sumatra ke {y}BEECH", t, b, c); head(img, "{y}SIX DEGREE{/} Channel", t, c)


def nine(img, t, a): b, c = beat("nine", .30), beat("nine", .66); v = V2(73.4, 9.0, 8.4, 6, 82); scr, cam, lv = mapv(img, t, [(a - .4, V2(76, 9, 16, 9, 82)), (a + 1.0, v), (a + 9, v)]); x, y = at(scr, *MIN); pin(img, x, y, t, a + .5, RED_, 15); label(img, "MINICOY", x + 150, y + 2, t, a + .6, None, RED_, 40, WHITE); place_(img, scr, (71.4, 10.3), "LAKSHADWEEP", t, a + .7); place_(img, scr, (74.6, 7.05), "MALDIVES", t, a + .9); deg(img, scr, 9.0, 69.6, 76.0, t, b + .2, "NINE DEGREE", HOT, 70.6); deg(img, scr, 7.6, 69.6, 76.8, t, c, "EIGHT DEGREE", SEA_, 70.6); head(img, "{y}LAKSHADWEEP{/} ki taraf", t, a, b); head(img, "Upar {y}NINE{/} DEGREE", t, b, c); head(img, "Neeche {y}EIGHT{/} DEGREE", t, c)


def bird(img, t, a):
    b, c, d = beat("bird", .28), beat("bird", .52), beat("bird", .72); e = T(("end", "bird")) + .4; shots(img, t, [(a - .4, lambda: fly(img, "mega3", ramp(t, a - .3, c + .4), (.55, .30, 1.04, -.03, .0, .0), (.52, .32, 1.10, .03, .0, .10))), (c - .1, lambda: fly(img, "mega2", ramp(t, c - .2, e), (.5, .25, 1.03, .03, .0, .0), (.5, .28, 1.09, -.03, .0, .10)))], .6)
    head(img, "Yahan ek {y}ANOKHA{/} pakshi hai", t, a, b); head(img, "{y}NICOBAR MEGAPODE", t, b, c); head(img, "Andon par {r}BAITHTA NAHI!", t, c, d); head(img, "{y}MITTI{/} mein daba deta hai!", t, d)


def port(img, t, a):
    b, c = beat("port", .24), beat("port", .56); e = T(("end", "port")) + .4; shots(img, t, [(a - .4, lambda: vid(img, "south", t, a - .5)), (c + .3, lambda: fly(img, "ship", ramp(t, c + .1, e), (.45, .45, 1.08, .03, .0, .0), (.50, .45, 1.12, -.03, .0, .08)))], .6); x, y = south_xy(t, a - .5, GALA)
    if t < c + .5: pin(img, x, y, t, b, ORANGE, 16) if t < c + .3 else None; label(img, "GALATHEA BAY", x + 150, y + 74, t, b + .1, c + .25, ORANGE, 40)
    head(img, "{y}CURRENT AFFAIRS", t, a, b); head(img, "{y}GALATHEA BAY", t, b, c, size=120); head(img, "Bada {y}SHIPPING PORT{/} ka plan", t, c); label(img, "Udaharan: Vizhinjam port, Kerala", CX, 930, t, c + .9, None, WHITE, 38)


def cost(img, t, a): b = beat("cost", .36); e = T(("end", "cost")) + .4; fly(img, "ship2", ramp(t, a - .3, e), (.45, .5, 1.08, -.03, .0, .0), (.55, .5, 1.12, .03, .0, .08)); head(img, "Aur iska {y}KHARCHA?", t, a, b); head(img, "{y}₹1.06 LAKH CRORE+", t, b, None, size=130); sub(img, "Naya estimate, Parliament mein bataya (Dec 2026)", t, b + .3)


def port2(img, t, a): e = T(("end", "port2")) + .4; b = beat("port2", .30); fly(img, "view", ramp(t, a - .3, e), (.5, .45, 1.10, .03, .0, .0), (.5, .42, 1.14, -.03, -.01, .10)); head(img, "Plan: port kab shuru?", t, a, b); head(img, "Target: {y}JUNE 2033", t, b, None, size=120)


def turtle(img, t, a):
    b, c = beat("turtle", .22), beat("turtle", .56); e = T(("end", "turtle")) + .4; shots(img, t, [(a - .4, lambda: fly(img, "turtle", ramp(t, a - .3, c + .5), (.5, .55, 1.08, .03, .0, .0), (.48, .58, 1.12, -.03, .0, .10))), (c, lambda: fly(img, "turtle2", ramp(t, c - .1, e), (.5, .45, 1.06, -.02, .0, .0), (.5, .42, 1.12, .02, .0, .12)))], .6); head(img, "Par isi bay mein…", t, a, b); head(img, "{y}LEATHERBACK{/} ande deta hai", t, b, c); head(img, "Isliye project par {r}BAHAS", t, c); sub(img, "Leatherback: duniya ka sabse bada sea turtle", t, b + .3, c)


def quiz_bg(img, t, a):
    r = T("answer")
    if t > r + 1.0: ten(img, t, r); return
    fly(img, "atoll", ramp(t, a - .3, a + 17), (.42, .5, 1.10, -.03, .0, .0), (.46, .5, 1.12, .03, -.01, .10), water=1.0, t=t, band=(150, 130))
    if t > r + .1: o = img.copy(); ten(o, t, r); img.paste(Image.blend(img.convert("RGB"), o.convert("RGB"), smooth(ramp(t, r + .1, r + 1.0))))


def ten(img, t, r): v = V2(97.0, 9.9, 11.5, 9, 82); scr, cam, lv = mapv(img, t, [(r - .5, v), (r + 9, v)]); place_(img, scr, (92.8, 11.6), "ANDAMAN", t, r + .3, None, -150, 0); place_(img, scr, (93.3, 8.0), "NICOBAR", t, r + .4, None, -190, 0); deg(img, scr, 10.0, 88.0, 97.6, t, r + .4, "TEN DEGREE", HOT, 95.0)


def card(img, t, a):
    fly(img, "atoll", ramp(t, a - .3, T("back") + .3), (.60, .5, 1.14, -.02, .0, .0), (.62, .5, 1.12, .02, .0, .04), lift=1.1, water=1.0, t=t, band=(200, 200)); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 - 28, smooth(ramp(t, a + .1, a + .9)), .90, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008, bg=YELLOW, size=32)


def back(img, t, a): b = beat("back", .30); vid(img, "open", t, a - .5 - 6.0); head(img, "Toh batao…", t, a, b); head(img, "Agla kaunsa {y}UPSC{/} sawaal?", t, b); sub(img, "UPSC ne poocha! #2", t, b + .3)


def one(name, fn, src=ILL):
    def f(img, t, k, a): fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


D3 = "3D view: Copernicus Sentinel-2 + DEM (modified) · sky: Poly Haven"; PL = "Photo: Rama Narayanan H (CC BY 4.0)"; AT = "Photo: Arne Müseler / arne-mueseler.de (CC BY-SA 3.0)"; MM = "Distances: shore to shore · " + MAPSRC
CN = [k for k in N if N[k] in S.CUT.lines]; Q = ("Andaman aur Nicobar ko", "kaunsa channel alag karta hai?", CH4, 3)
SCENES = sorted([
    one("hook", hook, D3), one("ask", ask, D3), one("opts", opts, D3), one("sl", sl, MM), one("ans", ans, MM), one("chen", chen, MM), one("ip", ip, D3 + " · " + PL if WIDE else "3D: Copernicus data (modified) · " + PL), one("sink", sink, "Source: DGLL · " + PL), one("exam_s", ask_s, AT),
    one("tease", tease, MM), one("java", java, MM), one("born", born, MM), one("trap", trap, MM), one("rondo", rondo, "Source: IDSA · " + MM), one("light", light, "Source: DGLL · " + PL), one("six", six, MAPSRC), one("nine", nine, MAPSRC), one("bird", bird, "Photos: Vishnuthavara (CC BY 4.0), Dr jishnu (CC BY-SA 4.0)"), one("port", port, D3 + " · Photo: Giridharseeman (CC0)"), one("cost", cost, "Photo: Hobbywriterae (CC0), Vizhinjam"), one("port2", port2, "Photo: T.Harshavardan (CC BY-SA 4.0), Indira Point"), one("turtle", turtle, "Photos: Julien Renoult (CC BY 4.0), Rabon David / USFWS"),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="TEN DEGREE!")], AT),
    one("card", card, None), one("back", back, D3),
    scene(999, "map", cam=[(0.0, INDIA_V)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
