"""UPSC ne poocha #1: Gandikota canyon and the Pennar river. Voice parvati_excited at normal speed. 29 Dec 2026.
Real photos (assets/credits.json) that move like a drone shot: every photo has a depth picture (assets/depth), see fly(). Every text goes through tput() → check_text.py."""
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
ZOOMS = [(48.0, 116.0, -20.0, 54.0), (72.6, 84.6, 9.5, 20.6)]
NO_END_CARD = ("short",)
SOFT_CUTS, TEXT_K = True, 1.0         # calm fades between scenes (feedback 28 Dec: pictures changed too fast)
END_CREDIT = "UPSC · CWC · ASI · Photos: Wikimedia Commons (credits in the description)"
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
    src = _photo(name, 2800) if src is None else src; d = _dep(dep or name); h, w = src.shape[:2]; dh, dw = d.shape; fx, fy, z, tx, ty, tz = (lerp(u, v, q) for u, v in zip(a, b)); s = max(W / w, H / h) * z
    vw, vh = W / s, H / s; cx, cy = min(max(fx * w, vw / 2), w - vw / 2), min(max(fy * h, vh / 2), h - vh / 2); u, v = QX / s, QY / s; x, y = u, v; R = w
    for _ in range(7):                                         # which photo point lands on this screen point?
        g = cv2.remap(d, (x + cx) * dw / w, (y + cy) * dh / h, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); x, y = u * (1 - tz * g) + tx * R * g, v * (1 - tz * g) + ty * R * g
    x, y = x + cx, y + cy
    if water: g = cv2.remap(d, x * dw / w, y * dh / h, cv2.INTER_LINEAR); x = x + water * np.sin(y * .05 + t * 2.2) * (g < .5)
    n = (W // 4 * 4 + 4, H // 4 * 4 + 4); mx, my = cv2.resize(x, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR), cv2.resize(y, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
    M = np.float32([[1, 0, -1.5], [0, 1, -1.5]]); o = cv2.remap(src, mx[:H + 3, :W + 3], my[:H + 3, :W + 3], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if raw: return o
    if lift != 1: o = cv2.LUT(o, np.clip((np.arange(256) / 255.0) ** lift * 255, 0, 255).astype(np.uint8))
    g = cv2.cvtColor(cv2.cvtColor(o, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); o = cv2.addWeighted(o, sat, g, 1 - sat, 0); paste(img, o, k, band, False)


@lru_cache(2)
def _front(name):
    m = cv2.imread(os.path.join(A, name + "_front.png"), 0); a = _photo(name, 2800); return np.dstack([a, cv2.resize(m, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)])


def fly2(img, name, q, a, b, k=1.0, band=(150, 110), sat=1.10, water=0.0, t=0.0, lift=1.0):
    """fly() with the nearest things on their own layer, so nothing stretches when the camera passes them"""
    o = fly(None, name + "_back", q, a, b, water=water, t=t, raw=True); f = fly(None, name, q, a, b, dep=name + "_frontd", raw=True, src=_front(name)); m = cv2.merge([f[..., 3]] * 3); o = cv2.add(cv2.multiply(o, 255 - m, scale=1 / 255), cv2.multiply(f[..., :3], m, scale=1 / 255))
    o = cv2.LUT(o, np.clip((np.arange(256) / 255.0) ** lift * 255, 0, 255).astype(np.uint8)); g = cv2.cvtColor(cv2.cvtColor(o, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); paste(img, cv2.addWeighted(o, sat, g, 1 - sat, 0), k, band, False)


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


def usa(img, t, t0, cutt, until):
    """'Grand Canyon, USA?' gets crossed out"""
    k = fade(t, t0, until, .16); sp = pill_sprite("GRAND CANYON, USA?", 54 if WIDE else 58, WHITE, NAVY); X, Y = CX, 330 if WIDE else 560; tput(img, sp, X, Y, k, pop(t, t0, .3, .08), "usa", 1.0); q = ease(ramp(t, cutt, cutt + .16)); w = sp.width / 2 - 10
    if q > 0 and k > .02: stroke(img, [(X - w, Y + 26), (X - w + 2 * w * q, Y + 26 - 52 * q)], RED_, 17, k)


def hook(img, t, a):
    b = beat("hook", .52); e = T(("end", "hook")); u = T("hook2"); c = beat("hook2", .60); end = T(("end", "hook2")) + .4
    # 1 · a drone lifts off behind the rocks and flies out over the canyon
    def one_():
        q = ramp(t, 0, u + .5); q = lerp(q, ease(q), .35); fly2(img, "canyon", q, (.50, .62, 1.12, -.010, -.004, .02) if WIDE else (.52, .5, 1.10, -.02, -.003, .02), (.56, .44, 1.32, .012, -.085, .34) if WIDE else (.60, .5, 1.36, .012, -.080, .36), lift=.86, water=1.2, t=t)
    def two(): q = ramp(t, u - .2, end); fly(img, "sunrise", q, (.40, .5, 1.22, -.035, .02, -.02) if WIDE else (.50, .5, 1.16, -.040, .01, 0), (.52, .46, 1.08, .030, -.01, .16) if WIDE else (.56, .5, 1.06, .030, -.01, .15), lift=.92, water=1.0, t=t)
    shots(img, t, [(0, one_), (u - .12, two)], .34)
    head(img, "Ye {r}AMERICA{/} nahi hai…", t, -1, b, size=100 if WIDE else 96); usa(img, t, .22, b - .42, b + .02)
    head(img, "Ye {y}INDIA{/} hai!", t, b, u - .05, size=150 if WIDE else 146, y=190 if WIDE else 330)
    k = ramp(t, u + .02, u + .16)
    if u <= t: sc = lerp(1.7, 1.0, ease(k)); tput(img, stamp(92 if WIDE else 88).rotate(4, Image.BICUBIC, expand=True), CX, 250 if WIDE else 420, k * (1 - ramp(t, end, end + .1)), sc, "stamp", 1.0)
    sub(img, "Kya aap jawab jaante hain?", t, c, y=930 if WIDE else 1500, bg=YELLOW, size=54 if WIDE else 58)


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
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((84, 105), "GANDIKOTA EXAM CARD", font=mk.MONT(56, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (k, v) in enumerate(EXAM_CARD[:n]):
        y = 190 + i * rh
        if i % 2 == 0: d.rounded_rectangle((60, y, 20 + w, y + rh - 8), 18, fill=(238, 243, 252))
        d.text((92, y + rh / 2 - 4), k, font=mk.MONT(38, 700), anchor="lm", fill=(70, 84, 120)); d.text((w - 12, y + rh / 2 - 4), v, font=mk.MONT(40, 900), anchor="rm", fill=NAVY)
    return s


exam_card = lru_cache(8)(exam_card)


# ── rivers ──────────────────────────────────────────────────────────────
def _river(names, src, **kw): return [tuple(c[:2]) for c in mk.river_course(names, src, min_pts=10, **kw)]


KAV, TUN, PEN = _river(("Cauvery",), (75.66, 12.34)), _river(("Tungabhadra",), (75.32, 13.23)), _river(("Penner",), (77.6, 13.4))
GOD, KRI = _river(("Godävari",), (73.65, 20.0)), _river(("Krishna",), (73.8, 18.0))
_m = np.array([(75.45, 18.73), (75.80, 18.66), (76.20, 18.62), (76.60, 18.42), (76.92, 18.12), (77.22, 17.98), (77.55, 17.88), (77.90, 17.76), (78.12, 17.80), (78.24, 18.00), (78.10, 18.14), (77.93, 18.22), (77.80, 18.42), (77.78, 18.62), (77.87, 18.82)])      # Manjira, by hand: Balaghat range → Medak → Nizam Sagar → Godavari
_u = np.linspace(0, len(_m) - 1, 160); MAN = list(zip(cv2.GaussianBlur(np.interp(_u, range(len(_m)), _m[:, 0]).reshape(1, -1), (0, 0), 3)[0], cv2.GaussianBlur(np.interp(_u, range(len(_m)), _m[:, 1]).reshape(1, -1), (0, 0), 3)[0]))
C_KAV, C_MAN, C_TUN, C_PEN, C_BIG = (60, 150, 255), (255, 140, 30), (235, 60, 150), (30, 170, 90), (70, 120, 190); GKT, SEA = (78.286, 14.813), (80.2, 14.55)
SOUTH = V2(78.4, 15.1, 16.5, 9.6, 82)


def river(img, scr, pts, q, col, w=9, a=1.0):
    if q > 0: stroke(img, part([scr(lo, la)[:2] for lo, la in pts], q), col, w, a)


def at(scr, lo, la): x, y, _ = scr(lo, la); return x, y


def ap(img, cam, lv, k):
    if k > 0: S.gfill(img, cam, lv, S.state_geom("Andhra Pradesh"), (255, 205, 60), .60 * k)


OPT = (("A", "Cauvery"), ("B", "Manjira"), ("C", "Pennar"), ("D", "Tungabhadra"))


@lru_cache(16)
def optpill(i, state=0):
    """answer option · state 0 plain, 1 right, 2 wrong"""
    w, h = (560, 116) if WIDE else (470, 128); bg, fg, dot = ((255, 255, 255), NAVY, NAVY) if state == 0 else (GREEN_, WHITE, (20, 110, 60)) if state == 1 else ((205, 210, 220), (110, 118, 135), (140, 148, 165)); s = Image.new("RGBA", (w + 40, h + 44), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((20, 28, 20 + w, 28 + h), h // 2, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(9)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((20, 18, 20 + w, 18 + h), h // 2, fill=bg); r = h / 2 - 12; cx, cy = 20 + h / 2, 18 + h / 2; d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=dot); d.text((cx, cy), OPT[i][0], font=mk.MONT(50, 900), fill=WHITE, anchor="mm"); f = mk.MONT(56 if WIDE else 50, 850)
    while f.getlength(OPT[i][1]) > w - h - 40: f = mk.MONT(f.size - 2, 850)
    d.text((20 + h + 8, cy), OPT[i][1], font=f, fill=fg, anchor="lm"); return s


def opt_xy(i): return ((CX + (-310, 310)[i % 2], 560 + i // 2 * 160) if WIDE else (CX + (-245, 245)[i % 2], 1000 + i // 2 * 165))


@lru_cache(4)
def digit(n):
    s = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.ellipse((50, 50, 250, 250), fill=(255, 205, 60), outline=WHITE, width=10); d.text((150, 148), str(n), font=mk.MONT(130, 900), fill=NAVY, anchor="mm"); return s


# ── shared scenes ───────────────────────────────────────────────────────
def ask(img, t, a):
    e = T(("end", "ask")); nx = T("clue") if "clue" in CUTN() else T("tease"); q = ramp(t, a - .3, nx + .4)
    fly(img, "pillar", q, (.62, .5, 1.10, -.05, .0, .02) if WIDE else (.62, .5, 1.12, -.045, .0, .0), (.58, .5, 1.12, .05, -.01, .10) if WIDE else (.64, .5, 1.12, .045, -.01, .10), water=1.0, t=t, band=(170, 150)); L = lambda f: lerp(a, e, f)
    head(img, "Kis {y}NADI{/} ne banaya?", t, a, None, size=110 if WIDE else 100)
    for i, f in enumerate((.50, .63, .75, .87)): k = ramp(t, L(f), L(f) + .2); x, y = opt_xy(i); tput(img, optpill(i), x, y, k, pop(t, L(f), .28, .03), "opt%d" % i, 1.0)
    if nx - e > 1.8:                                            # 3-2-1
        for n in (3, 2, 1):
            t0 = e + .15 + (3 - n) * .78
            if t0 <= t < t0 + .78: tput(img, digit(n), CX, 760, ramp(t, t0, t0 + .1) * (1 - ramp(t, t0 + .66, t0 + .77)), pop(t, t0, .3, .2), "digit", 1.0)


def CUTN(): return CN


def clue(img, t, a):
    b = beat("clue", .52); e = T(("end", "clue")) + .4; scr, cam, lv = mapv(img, t, [(a - .3, V2(77.6, 16.4, 13, 7.6, 82)), (b - .3, V2(77.6, 17.3, 12, 7.0, 82)), (b + .7, V2(77.2, 15.5, 12, 7.0, 82)), (e, V2(77.2, 15.5, 11.7, 6.8, 82))])
    river(img, scr, GOD, 1, C_BIG, 8); river(img, scr, KRI, 1, C_BIG, 8); river(img, scr, MAN, ease(ramp(t, a + .1, a + 1.5)), C_MAN, 14); river(img, scr, TUN, ease(ramp(t, b + .1, b + 1.5)), C_TUN, 14)
    head(img, "{y}MANJIRA{/} → Godavari", t, a, b, size=92); head(img, "{y}TUNGABHADRA{/} → Krishna", t, b, size=84)
    x, y = at(scr, 76.7, 17.6); label(img, "Manjira", x, y, t, a + .5, b - .05, C_MAN, 44, WHITE); x, y = at(scr, 78.6, 19.0); label(img, "Godavari", x, y - 62, t, a + 1.1, b - .05, WHITE, 42); x, y = at(scr, 77.35, 14.35); label(img, "Tungabhadra", x, y, t, b + .5, None, C_TUN, 44, WHITE); x, y = at(scr, 76.1, 16.4); label(img, "Krishna", x, y - 62, t, b + 1.0, None, WHITE, 42)
    x, y = at(scr, 76.46, 15.335); pin(img, x, y, t, b + 1.4, ORANGE, 13); label(img, "Hampi", x - 130, y - 40, t, b + 1.5, None, ORANGE, 42, NAVY)


def ans(img, t, a):
    b = beat("ans", .55); e = T(("end", "ans")) + .5; q = ramp(t, a - .3, e); fly(img, "dusk", q, (.45, .5, 1.10, -.02, .02, .0) if WIDE else (.50, .5, 1.12, -.02, .01, .0), (.50, .45, 1.16, .02, -.03, .20), lift=.80, water=1.2, t=t)
    head(img, "Sahi jawab…", t, a, b); k = ramp(t, b, b + .2); tput(img, optpill(2, 1), CX, 470 if WIDE else 800, k, 1.5 * pop(t, b, .4, .22), "right", 1.5)
    head(img, "{y}PENNAR{/} nadi!", t, b, None, size=130 if WIDE else 120)


def place(img, t, a):
    b = beat("place", .50); e = T(("end", "place")) + .4
    def m():
        scr, cam, lv = mapv(img, t, [(a - .3, INDIA_V), (b - .15, V2(78.6, 15.1, 6.4, 4.4, 80))]); ap(img, cam, lv, fade(t, a)); river(img, scr, PEN, ease(ramp(t, a + .3, b)), C_PEN, 12); x, y = at(scr, *GKT); pin(img, x, y, t, a + .5, RED_, 17); label(img, "GANDIKOTA", x, y - 76, t, a + .6, b - .1, YELLOW, 50 if not WIDE else 44)
    shots(img, t, [(a - .3, m), (b - .2, lambda: fly(img, "gorge", ramp(t, b - .3, e), (.62, .5, 1.06, -.05, .0, .0) if WIDE else (.60, .5, 1.08, -.05, .0, .0), (.58, .5, 1.12, .04, -.02, .14), water=.8, t=t))], .5)
    head(img, "Andhra Pradesh ka {y}GANDIKOTA", t, a, b - .05, size=80 if not WIDE else None); head(img, "India ka {y}GRAND CANYON!", t, b, None, size=92 if not WIDE else 104)


def carve(img, t, a):
    b, c = beat("carve", .30), beat("carve", .62); e = T(("end", "carve")) + .4
    shots(img, t, [(a - .3, lambda: fly(img, "blue", ramp(t, a - .3, c + .4), (.45, .5, 1.10, -.03, .02, .0) if WIDE else (.62, .5, 1.10, -.04, .01, .0), (.52, .48, 1.16, .02, -.03, .20) if WIDE else (.58, .5, 1.16, .03, -.02, .18), sat=.72, water=1.0, t=t)), (c - .2, lambda: fly(img, "layers", ramp(t, c - .3, e), (.42, .42, 1.10, -.03, .01, .0) if WIDE else (.36, .45, 1.10, -.03, .01, .0), (.50, .46, 1.20, .03, -.02, .16) if WIDE else (.44, .46, 1.18, .03, -.02, .16), band=(170, 130)))], .5)
    head(img, "{y}PENNAR{/} ne pahad kaata!", t, a, b, size=86 if not WIDE else None); head(img, "{y}LAKHON SAAL{/} tak…", t, b, c); head(img, "itni {r}MAZBOOT{/} chattan ko!", t, c, None, size=86 if not WIDE else None); label(img, "Chattan: QUARTZITE", CX, 900 if WIDE else 1500, t, c + .2, None, WHITE, 46 if WIDE else 54)


def name(img, t, a):
    b, c = beat("name", .42), beat("name", .66); e = T(("end", "name")) + .4
    shots(img, t, [(a - .3, lambda: fly(img, "morning", ramp(t, a - .3, c + .4), (.42, .55, 1.12, -.035, .02, .0), (.46, .5, 1.12, .03, -.03, .10), lift=.9, water=.8, t=t)), (c - .15, lambda: fly(img, "wall", ramp(t, c - .2, e), (.55, .5, 1.10, .035, .01, .0) if WIDE else (.70, .5, 1.10, .03, .01, .0), (.50, .5, 1.12, -.03, -.015, .10) if WIDE else (.62, .5, 1.12, -.03, -.015, .10)))], .5)
    head(img, "{y}GANDI{/} = gehri khai", t, a + .5, b); head(img, "{y}KOTA{/} = kila", t, b, c); head(img, "Yahan sach mein {y}KILA{/} hai!", t, c, None, size=84 if not WIDE else None); sub(img, "Telugu naam ka raaz", t, a, c, y=930 if WIDE else 1500)


@lru_cache(2)
def options_card():
    w, h = 920, 790; s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((30, 44, 30 + w, 44 + h), 46, fill=(0, 0, 0, 170)); s = s.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(s); m = 30 + w / 2
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 46, fill=(255, 255, 255, 250)); d.rounded_rectangle((m - 240, 62, m + 240, 138), 38, fill=ORANGE); d.text((m, 100), "EXAM QUESTION", font=mk.MONT(44, 900), anchor="mm", fill=WHITE)
    d.text((m, 200), "Pennar nadi", font=mk.MONT(50, 900), anchor="mm", fill=NAVY); d.text((m, 264), "kahan se nikalti hai?", font=mk.MONT(50, 900), anchor="mm", fill=NAVY)
    for i, o in enumerate(("Nandi Hills", "Brahmagiri", "Balaghat Range", "Mahabaleshwar")):
        y = 332 + i * 116; d.rounded_rectangle((78, y, w - 18, y + 96), 48, fill=(236, 241, 250), outline=(200, 212, 235), width=4); d.ellipse((90, y + 12, 162, y + 84), fill=NAVY); d.text((126, y + 48), "ABCD"[i], font=mk.MONT(42, 900), anchor="mm", fill=WHITE); d.text((196, y + 48), o, font=mk.MONT(52, 850), anchor="lm", fill=NAVY)
    return s


def ask_s(img, t, a):
    c = beat("ask_s", .76); fly(img, "sunrise", ramp(t, a - .3, S.CUT.dur), (.50, .5, 1.10, .03, .0, .0), (.46, .5, 1.12, -.03, -.01, .08), lift=.92, water=1.0, t=t, band=(170, 150)); head(img, "Ab {y}AAPKI{/} baari!", t, a, None, size=104); q = ease(ramp(t, a + .35, a + .85))
    if q > 0: tput(img, options_card(), CX, 860 + (1 - q) * 160, q, 1, "options")
    sub(img, "Comment your answer!", t, c, y=1400, bg=YELLOW, size=58)


# ── YouTube ─────────────────────────────────────────────────────────────
ALL4 = ((KAV, C_KAV, "Cauvery", 78.0, 11.45, -170, 4), (MAN, C_MAN, "Manjira", 76.6, 18.42, -20, 56), (TUN, C_TUN, "Tungabhadra", 75.9, 15.0, -150, 30), (PEN, C_PEN, "Pennar", 78.9, 14.7, 40, -58))


def tease(img, t, a):
    b, c = beat("tease", .28), beat("tease", .74); e = T(("end", "tease")) + .6; scr, cam, lv = mapv(img, t, [(a - .3, INDIA_V), (b - .2, INDIA_V), (b + 1.2, V2(78.4, 15.6, 20.0, 9, 82)), (e, V2(78.4, 15.6, 19.4, 9, 82))])
    for i, (p, col, n, lo, la, dx, dy) in enumerate(ALL4): t0 = b + .5 + i * .35; river(img, scr, p, ease(ramp(t, t0, t0 + 1.2)), col, 12); x, y = at(scr, lo, la); label(img, n, x + dx, y + dy, t, t0 + .7, None, col, 34, WHITE)
    head(img, "Jawab {y}SOCH LO!", t, a, b); head(img, "4 nadiyan, {y}1 MAP", t, b, c); head(img, "Ek bhi {r}MISS{/} mat karna!", t, c)


def one_river(img, t, a, nm, pts, col, view, pic, note, big=(), pfx=.5, pfy=.5, px=1500, py=500, w=600, h=400):
    """map on the left, a real photo print on the right"""
    e = T(("end", nm)) + .5; scr, cam, lv = mapv(img, t, [(a - .3, SOUTH), (a, SOUTH), (a + 1.3, view), (e, (view[0], view[1], view[2] * .97, view[3], view[4]))])
    for p in big: river(img, scr, p, 1, C_BIG, 8)
    river(img, scr, pts, ease(ramp(t, a + .5, a + 2.6)), col, 14); framed(img, pic, px, py, w, h, t, beat(nm, note[1]), pfx, pfy, 2.0); label(img, note[0], px, py + h / 2 + 62, t, beat(nm, note[1]) + .15, None, WHITE, 34); return scr


def kav(img, t, a):
    b = beat("kav", .30); scr = one_river(img, t, a, "kav", KAV, C_KAV, V2(78.6, 11.9, 8.6, 5, 82), "tala", ("Talakaveri, Brahmagiri hills", .42)); x, y = at(scr, 75.66, 12.34); pin(img, x, y, t, b, RED_, 14); label(img, "TALAKAVERI", x + 60, y - 64, t, b + .1, None, RED_, 36, WHITE); x, y = at(scr, 77.9, 11.2); label(img, "Cauvery", x - 20, y + 60, t, a + 1.6, None, C_KAV, 38, WHITE); head(img, "1. {y}CAUVERY", t, a, b); head(img, "Karnataka se {y}SHURU", t, b)


def manj(img, t, a):
    b, c = beat("manj", .28), beat("manj", .68); scr = one_river(img, t, a, "manj", MAN, C_MAN, V2(78.7, 18.2, 8.6, 5, 82), "nizam", ("Nizam Sagar Dam, Manjira par", .45), (GOD,)); x, y = at(scr, 75.45, 18.73); pin(img, x, y, t, b, RED_, 14); label(img, "BALAGHAT RANGE", x + 60, y + 70, t, b + .1, None, RED_, 34, WHITE); x, y = at(scr, 77.0, 19.2); label(img, "Godavari", x - 60, y - 40, t, c, None, C_BIG, 38, WHITE); x, y = at(scr, 77.3, 17.95); label(img, "Manjira", x, y + 58, t, a + 1.6, None, C_MAN, 38, WHITE); head(img, "2. {y}MANJIRA", t, a, b); head(img, "Maharashtra se {y}SHURU", t, b, c); head(img, "Milti hai {y}GODAVARI{/} mein", t, c)


def tung(img, t, a):
    b, c, d = beat("tung", .22), beat("tung", .52), beat("tung", .76); scr = one_river(img, t, a, "tung", TUN, C_TUN, V2(78.2, 15.0, 8.8, 5, 82), "hampi", ("Hampi, Karnataka", .50), (KRI,), .45, .55); x, y = at(scr, 75.66, 14.0); pin(img, x, y, t, b + .3, RED_, 13); label(img, "Tunga + Bhadra", x + 190, y + 6, t, b + .4, None, RED_, 34, WHITE); x, y = at(scr, 76.46, 15.335); pin(img, x, y, t, c, ORANGE, 14); label(img, "HAMPI", x + 20, y + 62, t, c + .1, None, ORANGE, 38, NAVY); x, y = at(scr, 76.2, 16.4); label(img, "Krishna", x, y + 58, t, d, None, C_BIG, 38, WHITE)
    head(img, "3. {y}TUNGABHADRA", t, a, b); head(img, "{y}TUNGA{/} + {y}BHADRA", t, b, c); head(img, "Isi ke kinaare {y}HAMPI", t, c, d); head(img, "Milti hai {y}KRISHNA{/} mein", t, d)


def penn(img, t, a):
    b, c, d = beat("penn", .22), beat("penn", .50), beat("penn", .76); e = T(("end", "penn")) + .7; v = V2(79.3, 14.3, 8.0, 5, 82); scr, cam, lv = mapv(img, t, [(a - .3, SOUTH), (a, SOUTH), (a + 1.3, v), (e, V2(79.3, 14.3, 7.7, 5, 82))]); ap(img, cam, lv, .7 * fade(t, a + .8)); river(img, scr, PEN, ease(ramp(t, b + .2, d + .6)), C_PEN, 15)
    framed(img, "nandi", 1510, 470, 560, 370, t, b + .1, .45, .5, 2.0); label(img, "Nandi Hills, Karnataka", 1510, 712, t, b + .25, None, WHITE, 34); x, y = at(scr, 77.62, 13.42); pin(img, x, y, t, b, RED_, 14); label(img, "NANDI HILLS", x - 40, y + 66, t, b + .1, None, RED_, 36, WHITE); x, y = at(scr, *GKT); pin(img, x, y, t, c + .5, ORANGE, 14); label(img, "GANDIKOTA", x - 40, y - 62, t, c + .6, None, ORANGE, 36, NAVY); x, y = at(scr, *SEA); pin(img, x, y, t, d + .5, (40, 140, 255), 14); label(img, "Bay of Bengal", 1480, 860, t, d + .5, None, (40, 140, 255), 36, WHITE)
    head(img, "4. {y}PENNAR", t, a, b); head(img, "{y}NANDI HILLS{/} se shuru", t, b, c); head(img, "Lagbhag {y}600 km{/} ka safar", t, c, d); head(img, "Seedhe {y}BAY OF BENGAL", t, d)


def dry(img, t, a):
    b, c = beat("dry", .20), beat("dry", .56); e = T(("end", "dry")) + .5; q = ramp(t, a - .3, e); fly(img, "dry", q, (.45, .55, 1.12, -.03, .01, .0), (.55, .55, 1.12, .03, -.01, .10)); head(img, "Par {y}KAMAAL{/} dekho!", t, a, b); head(img, "Yahan BARISH bahut {r}KAM!", t, b, c); head(img, "Garmi mein bahut {r}KAM PAANI", t, c); sub(img, "Rain shadow area · Penna nadi", t, b + .4)


def how(img, t, a):
    b, c = beat("how", .36), beat("how", .56); e = T(("end", "how")) + .5; shots(img, t, [(a - .3, lambda: fly(img, "gorge", ramp(t, a - .3, c + .4), (.40, .45, 1.14, .03, .0, .0), (.46, .45, 1.14, -.03, -.01, .10), water=.8, t=t)), (c - .1, lambda: fly(img, "layers", ramp(t, c - .2, e), (.40, .40, 1.16, -.03, .01, .0), (.48, .46, 1.22, .03, -.02, .16)))], .6)
    head(img, "Itna bada PAHAD {r}KAISE{/} kaata?", t, a, b); head(img, "Jawab: {y}SAMAY!", t, b, c, size=120); head(img, "{y}LAKHON SAAL{/} ki ghisaai", t, c)
    for i, w in enumerate(("Paani", "Ret", "Patthar")): label(img, w, CX + (i - 1) * 300, 900, t, c + .1 + i * .35, None, ((40, 140, 255), YELLOW, WHITE)[i], 46, (WHITE, NAVY, NAVY)[i])


def trap(img, t, a):
    b, c = beat("trap", .24), beat("trap", .66); e = T(("end", "trap")) + .5; fly(img, "pillar", ramp(t, a - .3, e), (.70, .5, 1.25, .04, .01, .0), (.68, .5, 1.30, -.04, -.01, .10)); head(img, "Exam ka {r}TRAP!", t, a, b); head(img, "Kai websites: {r}GRANITE", t, b, c); head(img, "Research: {y}QUARTZITE!", t, c, None, size=110); label(img, "GRANITE", 560, 560, t, b + .3, None, WHITE, 64)
    q = ease(ramp(t, c - .1, c + .1))
    if q > 0: stroke(img, [(400, 595), (400 + 320 * q, 595 - 70 * q)], RED_, 16)
    label(img, "QUARTZITE", 1240, 560, t, c + .1, None, GREEN_, 70, WHITE); sub(img, "Gandikota Quartzite, Cuddapah Supergroup", t, c + .4, size=40)


def fort(img, t, a):
    b = beat("fort", .36); e = T(("end", "fort")) + .5; fly(img, "wall", ramp(t, a - .3, e), (.45, .5, 1.12, -.035, .01, .0), (.52, .5, 1.14, .035, -.015, .12)); head(img, "Aur ye {y}KILA?", t, a, b); head(img, "Deewar: lagbhag {y}8 KM{/} lambi!", t, b)


def inside(img, t, a):
    b, c = beat("inside", .36), beat("inside", .62); e = T(("end", "inside")) + .5
    def minar(): fit(img, _bgd("wall"), 1.0, band=(150, 110)); framed(img, "minar", CX, 600, 600, 790, t, c - .1, .5, .5, 1.06)
    shots(img, t, [(a - .3, lambda: fly(img, "temple", ramp(t, a - .3, b + .5), (.5, .5, 1.08, -.025, .0, .0), (.5, .5, 1.10, .025, -.01, .08))), (b - .15, lambda: fly(img, "mosque", ramp(t, b - .2, c + .5), (.5, .5, 1.06, .02, .0, .0), (.5, .5, 1.10, -.02, -.01, .08))), (c - .15, minar)], .45)
    head(img, "2 {y}MANDIR", t, a, b); head(img, "1 {y}MASJID", t, b, c); head(img, "Aur ek mini {y}CHARMINAR!", t, c); sub(img, "Sab ek hi kile ke andar", t, a + .3, c)


def money(img, t, a):
    b, c = beat("money", .22), beat("money", .62); e = T(("end", "money")) + .6; fly(img, "blue", ramp(t, a - .3, e), (.45, .5, 1.10, -.03, .02, .0), (.55, .48, 1.16, .03, -.03, .18), sat=.72, water=1.0, t=t); head(img, "{y}CURRENT AFFAIRS", t, a, b); head(img, "{y}SASCI{/} scheme se TOURISM", t, b, c); head(img, "{y}₹77.91 CRORE!", t, c, None, size=130); sub(img, "Special Assistance to States for Capital Investment", t, b + .2, size=38)


def quiz_bg(img, t, a): fly(img, "sunrise", ramp(t, a - .3, a + 17), (.42, .5, 1.08, -.03, .0, .0), (.50, .5, 1.12, .03, -.01, .10), lift=.92, water=1.0, t=t, band=(150, 130))


def card(img, t, a):
    fly(img, "dusk", ramp(t, a - .3, T("back") + .3), (.45, .5, 1.12, -.02, .0, .0), (.55, .5, 1.12, .02, .0, .04), lift=1.1, water=1.0, t=t, band=(200, 200)); n = min(len(EXAM_CARD), 1 + int(max(0, t - a - .1) / .18)); tput(img, exam_card(n), CX, H / 2 + 20, smooth(ramp(t, a + .1, a + .9)), 1, "examcard"); sub(img, "Take a screenshot, for exam pointers!", t, T(("end", "card")) + .2, y=1008, bg=YELLOW, size=32)


def back(img, t, a):
    e = T(("end", "back")) + .5; b = beat("back", .30); fly2(img, "canyon", ramp(t, a - .3, e), (.50, .62, 1.12, -.010, -.004, .02), (.54, .5, 1.20, .010, -.05, .20), lift=.86, water=1.2, t=t); head(img, "Toh batao…", t, a, b); head(img, "Agla kaunsa {y}UPSC{/} sawaal?", t, b); sub(img, "UPSC ne poocha! #1", t, b + .3)


def one(name, fn, src=ILL):
    def f(img, t, k, a): fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


Q = ("Pennar nadi", "kahan se nikalti hai?", ("Nandi Hills", "Brahmagiri", "Balaghat Range", "Mahabaleshwar"), 0)
CN = [k for k in N if N[k] in S.CUT.lines]
P4, P3 = " (CC BY-SA 4.0)", " (CC BY-SA 3.0)"; Ph = "Photo: "
SCENES = sorted([
    one("hook", hook, "Photos: Kartik Kumar S, Azim Khan Ronnie" + P4), one("ask", ask, Ph + "MeherMukteswar" + P4), one("clue", clue, MAPSRC), one("ans", ans, Ph + "Azim Khan Ronnie" + P4), one("place", place, Ph + "Abhijithhopz" + P4 + " · " + MAPSRC), one("carve", carve, "Photos: Eyeofshahvali" + P4 + ", Harish Aluru" + P3), one("name", name, "Photos: Shyamal L., Obulreddytavva" + P4), one("ask_s", ask_s, Ph + "Azim Khan Ronnie" + P4),
    one("tease", tease, MAPSRC), one("kav", kav, "Source: CWC · Photo: Keshavsp" + P4 + " · " + MAPSRC), one("manj", manj, "Photo: Batthini Vinay Kumar Goud" + P4 + " · " + MAPSRC), one("tung", tung, "Photo: Vyacheslav Argenberg (CC BY 4.0) · " + MAPSRC), one("penn", penn, "Source: CWC · Photo: Yasmeen syeda" + P4 + " · " + MAPSRC), one("dry", dry, Ph + "TejaYantrapalli (CC BY 4.0)"), one("how", how, "Photos: Abhijithhopz" + P4 + ", Harish Aluru" + P3), one("trap", trap, "Source: Precambrian Research · Photo: MeherMukteswar" + P4), one("fort", fort, "Source: ASI · Photo: Obulreddytavva" + P4), one("inside", inside, "Source: ASI · Photos: Dhirendra Singh S, Praveenchaks, Venkygrams" + P4), one("money", money, "Source: NewsMeter, 11 Oct 2026 · Photo: Eyeofshahvali" + P4),
    scene(N["quiz"], ("color",), [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, T("quiz"))), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="NANDI HILLS!")], Ph + "Azim Khan Ronnie" + P4),
    one("card", card, None), one("back", back, Ph + "Kartik Kumar S" + P4),
    scene(999, "map", cam=[(0.0, INDIA_V)]),                  # never shown: makes build.py prepare the map levels
], key=lambda s: s["line"])
