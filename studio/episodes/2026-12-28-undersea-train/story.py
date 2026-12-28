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


HY, SY = (125, 948) if WIDE else (392, 1545)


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


@lru_cache(1)
def hk():
    return Hook(1080, 1920, 800, 890, (500, 1350), 400, 840)


def cam(img, a, z, cx, cy, sy=None):
    """camera push into a finished picture: (cx, cy) goes to the middle as z grows"""
    sy = cy if sy is None else sy; M = np.float32([[z, 0, min(0, max(W - z * W, cx - z * cx))], [0, z, min(0, max(H - z * H, sy - z * cy))]])
    paste(img, cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR), 1.0, (110, 90), False)


# ── scenes ──────────────────────────────────────────────────────────────
@lru_cache(1)
def dr():
    return DR.Drone(W, H)


def hook(img, t, a):
    """one drone take: chase in front of the train → out of the tunnel → up through the sea → out of the water to the flamingos"""
    b, c = beat("hook", .52), beat("hook", .74); D = dr(); sw = 1 - ramp(t, b - .1, b + .3); PY = 950 + 240 + DR.DEEP
    q = smooth(ramp(t, b - .55, b + .45)); sm = 60.0 if q < .02 else math.exp(lerp(math.log(7), 0, q)); vx = lerp(36, 156, q) + 16 * math.sin(t * 1.7) * sw; vy = lerp(575, 1420, smooth(ramp(t, b - .55, b + .38))) + 20 * math.sin(t * 2.3 + 1) * sw; zoom = 1.0
    z = keyed([(0, .62), (.75, 1.42), (b - .1, 1.78)], t, lambda v: 1 - (1 - v) ** 2) if t < b - .1 else 1.78 + 4.2 * (t - b + .1) ** 1.5
    if t > b + .2:                                               # the climb: the camera looks at height cy of the world
        u = smooth(ramp(t, b + .2, c + .85)); e = smooth(ramp(t, c - .15, c + 1.25)); cy = lerp(PY - 460, 346, u); z1 = math.exp(lerp(0, math.log(2.15), e)); z2 = 960 / (cy + 330)          # z2 keeps the top of the birds' photo above the frame
        zoom = (z1 ** 10 + z2 ** 10) ** .1 * (1 + .04 * ramp(t, c + .6, c + 2.6)); vy = 960 + zoom * (PY - cy); cx = lerp(540, 562, e); vx = 540 + zoom * (156 - cx) + (1 - ramp(t, b + .2, b + .45)) * (vx - 156)
    paste(img, D.world(t, vx, vy, sm, min(z, 9), lerp(24 + 4 * math.sin(t * 1.3), 0, q), zoom)[..., ::-1].copy(), 1.0, (110, 90), False)
    head(img, "BULLET TRAIN", t, -1, b, y=243, size=88); head(img, "{y}SAMUNDAR ke NEECHE{/} se?!", t, -1, b, y=340, size=80)
    head(img, "{c}BRIDGE{/} kyun nahi?", t, b, c, y=290, size=112)
    head(img, "Badi wajah… ye {y}PAKSHI!{/}", t, c, y=290, size=100)
    label(img, "Under construction", CX, 1650, t, .25, b - .45, (16, 28, 66), 36, WHITE)


def one(name, fn, src=ILL):
    def f(img, t, k, a):
        fn(img, t, 0.0 if name == "hook" else T(name))
    return scene(N[name], ("color",), [custom(0.0, f)], src)


SCENES = sorted([one("hook", hook, "Photo illustration, not to scale · Photos: Gzzz, Draceane, R. Kasambe, US Navy (K. Melvin)")], key=lambda s: s["line"])
