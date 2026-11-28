"""Chenab Bridge — India's (and the world's) highest railway bridge. ~35 s. Version 2: moving cameras.
Scenes: height comparison (hook tilt-up, line 4) · J&K map (line 2; line 6 camera rides the train) ·
side view of the gorge (line 3 follow-train + dive to river; line 5 wide push-in) with parallax, clouds, tunnels.
Whip-pan transitions between scenes. Facts: PIB / PMO (June 2025).
Usage: python render.py preview t1 t2 …  |  python render.py"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
from mapkit import W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, to_screen
from mapkit import (keycam, draw_layer, sky, ridge_layer, cloud, put_cloud, train_side, put_train_at,
                    count_pill, whip, world_to_screen as S)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
N = len(T)
s1, s2, s3, s4, s5, s6, s7, s8 = (T[i][0] for i in range(1, N + 1))
DUR = round(T[N][1] + 1.6, 2)

STEEL = (176, 190, 206)
CONCRETE = (150, 156, 166)

WH = 0.15     # half-length of a whip transition
SCENES = [("cmp", -9, s2 - WH), ("photo1", s2 - WH, s3 - WH), ("side", s3 - WH, s4 - WH),
          ("cmp", s4 - WH, s5 - WH), ("side", s5 - WH, s6 - WH), ("map", s6 - WH, s7 - WH), ("photo3", s7 - WH, DUR + 9)]

# Real photos: Ministry of Railways (@RailMinIndia, 13 Sep 2022, bridge under construction).
# Government material, reproduced accurately with the source credited on screen.
PHOTO_CREDIT = "Photo: Ministry of Railways (2022, during construction)"


# ── 2D camera for drawn scenes ──────────────────────────────────────────


# ── train (side view) with spinning wheels and headlight ───────────────


# ── SIDE VIEW (world: deck y 900, river y 2450) ─────────────────────────
DECK = 900
RIVER = 2450
ARCH_L, ARCH_R, ARCH_TOP, ARCH_FOOT = 340, 1460, 990, 1990
PORTAL_L, PORTAL_R = 110, 1690


@lru_cache(1)
def side_layers():
    far = ridge_layer(3, 4200, 4200, 700, 90, (58, 88, 128), snow=True)
    mid = ridge_layer(5, 3600, 4000, 820, 70, (44, 70, 104))
    ox, oy = -600, 0
    cl = Image.new("RGBA", (3000, 3400), (0, 0, 0, 0)); d = ImageDraw.Draw(cl)
    def P(pts): return [(x - ox, y - oy) for x, y in pts]
    rock, rock2 = (116, 94, 72), (96, 78, 60)
    left = [(-600, DECK + 30), (300, DECK + 30), (330, ARCH_FOOT - 60), (400, ARCH_FOOT + 60), (720, RIVER - 10), (740, 3400), (-600, 3400)]
    right = [(2400, DECK + 30), (1500, DECK + 30), (1470, ARCH_FOOT - 60), (1400, ARCH_FOOT + 60), (1080, RIVER - 10), (1060, 3400), (2400, 3400)]
    d.polygon(P(left), fill=rock); d.polygon(P(right), fill=rock)
    rng = np.random.default_rng(9)
    for _ in range(700):
        x, y = rng.uniform(-600, 2400), rng.uniform(DECK + 40, 3400)
        d.line(P([(x, y), (x + rng.uniform(-40, 40), y + rng.uniform(15, 60))]), fill=rock2, width=4)
    mask = Image.new("L", cl.size, 0); dm = ImageDraw.Draw(mask)
    dm.polygon(P(left), fill=255); dm.polygon(P(right), fill=255)
    cl.putalpha(Image.fromarray(np.minimum(np.asarray(cl.getchannel("A")), np.asarray(mask))))
    d = ImageDraw.Draw(cl)
    d.line(P([(-600, DECK + 32), (300, DECK + 32)]), fill=(84, 130, 70), width=16)
    d.line(P([(2400, DECK + 32), (1500, DECK + 32)]), fill=(84, 130, 70), width=16)
    d.polygon(P([(720, RIVER - 10), (1080, RIVER - 10), (1060, 3400), (740, 3400)]), fill=(36, 150, 200))
    # tunnel hills on a front layer (the train goes behind them)
    hills = Image.new("RGBA", (3000, 3400), (0, 0, 0, 0)); dh = ImageDraw.Draw(hills)
    hl = [(-600, 380), (-200, 470), (0, 600), (PORTAL_L, DECK - 170), (PORTAL_L, DECK + 34), (-600, DECK + 34)]
    hr = [(2400, 380), (2000, 470), (1800, 600), (PORTAL_R, DECK - 170), (PORTAL_R, DECK + 34), (2400, DECK + 34)]
    for poly in (hl, hr):
        dh.polygon(P(poly), fill=(78, 110, 72))
    for px, side in ((PORTAL_L, -1), (PORTAL_R, 1)):        # concrete portal frame + dark opening edge
        xa, xb = (px - 18, px) if side < 0 else (px, px + 18)
        dh.rectangle(P([(xa, DECK - 130), (xb, DECK + 32)]), fill=(176, 178, 184))
        dh.rectangle(P([(xa - 26 * side * 0 - (22 if side < 0 else -18), DECK - 112), (xa if side < 0 else xb + 22, DECK + 30)]), fill=(26, 28, 34))
    return far, mid, cl, hills, (ox, oy)


def arch_pt(u):
    x = lerp(ARCH_L, ARCH_R, u)
    return x, ARCH_FOOT - (ARCH_FOOT - ARCH_TOP) * (1 - (2 * u - 1) ** 2)


CLOUDS = [(1, 200, 1500, 1.0, 22, 0.75, "back"), (2, 1300, 1700, 1.2, -18, 0.7, "back"), (3, 700, 1250, 0.9, 30, 0.6, "back"),
          (4, 1600, 1350, 1.1, 25, 0.55, "front"), (5, 400, 1900, 1.4, -26, 0.6, "front"), (6, 1100, 2150, 1.2, 20, 0.5, "back")]


def side_cam(t):
    if t < s4:   # line 3: follow the train, dive to the river, pull back out
        return keycam([(s3 - 0.2, 260, 820, 1.35), (s3 + 1.2, 640, 830, 1.35), (s3 + 2.5, 980, 2120, 1.0),
                       (s3 + 3.3, 980, 2120, 1.0), (s4 - 0.1, 900, 1420, 0.62)], t)
    return keycam([(s5 - 0.2, 900, 1360, 0.64), (s6, 900, 1250, 0.74)], t)


def train_nose(t):
    if t < s4:
        return PORTAL_L + 330 * (t - (s3 - 0.45))
    return PORTAL_L + 420 * (t - (s5 - 0.6))


def side_scene(t):
    cam = side_cam(t); cx, cy, z = cam
    img = sky().copy()
    far, mid, cl, hills, (ox, oy) = side_layers()
    draw_layer(img, far, -1500, -200, cam, 0.25)
    draw_layer(img, mid, -1200, 0, cam, 0.5)
    for seed, x, y, sc, sp, a, layer in CLOUDS:
        if layer == "back":
            put_cloud(img, seed, *S(cam, (x + sp * t + 600) % 3000 - 600, y, 0.85), z, a, sc)
    draw_layer(img, cl, ox, oy, cam, 1.0)
    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sp_ = lambda x, y: tuple(v * ss for v in S(cam, x, y))
    for x in [180, 240] + [lerp(ARCH_L, ARCH_R, u) for u in np.linspace(0.07, 0.93, 13)] + [1560, 1620]:
        yb = arch_pt((x - ARCH_L) / (ARCH_R - ARCH_L))[1] if ARCH_L < x < ARCH_R else DECK + 40
        d.line([sp_(x, DECK), sp_(x, yb)], fill=CONCRETE + (255,), width=max(2, int(10 * z * ss)))
    for off in (0, 30):
        pts = [sp_(p[0], p[1] + off) for p in (arch_pt(u) for u in np.linspace(0, 1, 70))]
        d.line(pts, fill=(56, 66, 82, 255), width=max(3, int(24 * z * ss)), joint="curve")
        d.line(pts, fill=STEEL + (255,), width=max(2, int(17 * z * ss)), joint="curve")
    for u in np.linspace(0.04, 0.96, 20):
        x, y = arch_pt(u)
        d.line([sp_(x, y), sp_(x, y + 30)], fill=(90, 100, 116, 255), width=max(1, int(4 * z * ss)))
    x0, y0 = sp_(PORTAL_L, DECK - 6); x1, y1 = sp_(PORTAL_R, DECK + 24)
    d.rectangle((x0, y0, x1, y1), fill=(70, 78, 92, 255))
    d.rectangle((x0, sp_(0, DECK - 13)[1], x1, y0), fill=(214, 220, 230, 255))
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    dd = ImageDraw.Draw(img)
    for i in range(7):                       # river shimmer
        xw = 760 + ((t * 70 + i * 41) % 260)
        dd.line([S(cam, xw, RIVER + 40 + i * 50), S(cam, xw + 40, RIVER + 40 + i * 50)], fill=(200, 240, 255, 160), width=max(1, int(3 * z)))
    nx, ny = S(cam, train_nose(t), DECK - 13)
    put_train_at(img, nx, ny, z, t)
    draw_layer(img, hills, ox, oy, cam, 1.0)
    for seed, x, y, sc, sp, a, layer in CLOUDS:
        if layer == "front":
            put_cloud(img, seed, *S(cam, (x + sp * t + 600) % 3000 - 600, y, 1.15), z * 1.1, a, sc)

    a3 = vis(t, s3 + 1.15, s4 - 0.1, 0.2, 0.2) if t < s4 else 0     # ruler drops with the camera
    if a3 > 0:
        g = ease((t - s3 - 1.2) / 1.3)
        rx = 1180
        p0 = S(cam, rx, DECK); p1 = S(cam, rx, lerp(DECK, RIVER, g))
        d2 = ImageDraw.Draw(img)
        d2.line([p0, p1], fill=mk.YELLOW + (int(255 * a3),), width=7)
        for p in (p0, p1):
            d2.line([(p[0] - 24, p[1]), (p[0] + 24, p[1])], fill=mk.YELLOW + (int(255 * a3),), width=7)
        py = min(max((p0[1] + p1[1]) / 2, 700), 1650)
        put(img, count_pill(359, lambda v: f"{int(round(v))} m", t, s3 + 1.2, 1.3, 50), p1[0] - 150, py, a3)
    a5 = vis(t, s5 + 0.2, s6 - 0.1, 0.2, 0.2) if t >= s4 else 0      # length arrow + counter
    if a5 > 0:
        g = ease_out((t - s5 - 0.25) / 1.2)
        y = DECK - 190
        pa = S(cam, PORTAL_L, y); pb = S(cam, lerp(PORTAL_L, PORTAL_R, g), y)
        d2 = ImageDraw.Draw(img)
        d2.line([pa, pb], fill=mk.YELLOW + (int(255 * a5),), width=6)
        d2.polygon([pa, (pa[0] + 26, pa[1] - 14), (pa[0] + 26, pa[1] + 14)], fill=mk.YELLOW + (int(255 * a5),))
        if g > 0.97:
            d2.polygon([pb, (pb[0] - 26, pb[1] - 14), (pb[0] - 26, pb[1] + 14)], fill=mk.YELLOW + (int(255 * a5),))
        put(img, count_pill(1315, lambda v: f"{int(round(v)):,} m", t, s5 + 0.25, 1.2, 50), W / 2, pa[1] - 70, a5)
        put(img, rich_sprite("{w}steel arch", 36, 800, 6), *S(cam, 900, (ARCH_TOP + ARCH_FOOT) / 2 + 120), a5 * ramp(t, s5 + 1.2, s5 + 1.5))
    img.alpha_composite(mk.vertical_shade())
    return img


# ── HEIGHT COMPARISON (world: ground y 0, up is negative) ──────────────
PXM = 2.6
CA = (540, -700)   # comparison-scene anchor


@lru_cache(1)
def eiffel():
    h = int(324 * PXM); w = int(h * 0.42); k = 2
    im = Image.new("RGBA", (w * k, (h + 10) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = w * k / 2
    def wy(f): return (h - f * h) * k
    def half(f): return (w / 2) * (1 - f) ** 2.1 * k + 3 * k
    outline = [(cx - half(f), wy(f)) for f in np.linspace(0, 0.97, 40)] + [(cx, wy(1.0))] + [(cx + half(f), wy(f)) for f in np.linspace(0.97, 0, 40)]
    d.polygon(outline, fill=(34, 44, 66))
    aw = half(0.0) * 0.62
    d.pieslice((cx - aw, wy(0.13), cx + aw, wy(0.13) + 2 * (wy(0) - wy(0.13))), 180, 360, fill=(0, 0, 0, 0))
    d.rectangle((cx - aw, wy(0.13) + (wy(0) - wy(0.13)), cx + aw, wy(0) + 5 * k), fill=(0, 0, 0, 0))
    for f in np.linspace(0.02, 0.9, 26):
        d.line([(cx - half(f), wy(f)), (cx + half(f + 0.035), wy(f + 0.035))], fill=(90, 110, 140), width=k)
        d.line([(cx + half(f), wy(f)), (cx - half(f + 0.035), wy(f + 0.035))], fill=(90, 110, 140), width=k)
    for f in (0.18, 0.36, 0.86):
        d.rectangle((cx - half(f) - 6 * k, wy(f) - 3 * k, cx + half(f) + 6 * k, wy(f) + 3 * k), fill=(180, 196, 220))
    return im.resize((w, h + 10), Image.LANCZOS)


@lru_cache(1)
def qutub():
    h = int(72.5 * PXM); w = int(h * 0.2); k = 3
    im = Image.new("RGBA", (w * k + 20 * k, (h + 6) * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = im.width / 2
    def half(f): return (w / 2) * (1 - 0.55 * f) * k
    d.polygon([(cx - half(0), h * k), (cx - half(1), 4 * k), (cx + half(1), 4 * k), (cx + half(0), h * k)], fill=(190, 110, 80))
    for f in (0.3, 0.52, 0.72, 0.88):
        y = (h - f * h) * k
        d.rectangle((cx - half(f) - 5 * k, y - 3 * k, cx + half(f) + 5 * k, y + 3 * k), fill=(232, 196, 160))
    d.polygon([(cx - half(1), 4 * k), (cx, 0), (cx + half(1), 4 * k)], fill=(150, 90, 66))
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


@lru_cache(1)
def cmp_layers():
    far = ridge_layer(21, 4000, 3200, 1300, 60, (40, 70, 110), snow=True)
    ground = Image.new("RGBA", (5000, 1600), (70, 96, 70, 255))
    ImageDraw.Draw(ground).rectangle((0, 0, 5000, 10), fill=(110, 150, 100, 255))
    return far, ground


def cmp_cam(t):
    if t < s3:   # hook: look up the Eiffel Tower, keep tilting up to the train, settle wide
        return keycam([(0, 380, -280, 1.75), (0.6, 380, -320, 1.75), (2.2, 420, -800, 1.55), (2.9, 640, -980, 1.3),
                       (3.7, 570, -720, 0.98), (s2, 570, -710, 0.96)], t)
    return keycam([(s4 - 0.2, 860, -1000, 1.6), (s4 + 0.8, 560, -700, 0.98), (s5, 545, -690, 0.95)], t)


def cmp_scene(t):
    cam = cmp_cam(t); z = cam[2]
    A = lambda x, y, p=1.0: S(cam, x, y, p, anchor=CA)
    img = sky().copy()
    far, ground = cmp_layers()
    draw_layer(img, far, -1600, -2600, cam, 0.35, anchor=CA)
    for seed, x, y, sc, sp in ((7, 100, -560, 1.0, 18), (8, 900, -1150, 1.3, -14), (2, 1500, -400, 0.9, 22)):
        put_cloud(img, seed, *A((x + sp * t + 800) % 2600 - 800, y, 0.9), z, 0.55, sc)
    draw_layer(img, ground, -2000, 0, cam, 1.0, anchor=CA)
    hook = t < s3
    xq, xe, xb = (None, 380, 780) if hook else (210, 520, 860)
    deck = -359 * PXM
    def place(sprite, x):
        sp = sprite.resize((max(2, int(sprite.width * z)), max(2, int(sprite.height * z))), Image.BILINEAR)
        bx, by = A(x, 0)
        img.alpha_composite(sp, (int(bx - sp.width / 2), int(by - sp.height)))
    if not hook:
        place(qutub(), xq)
    place(eiffel(), xe)
    d = ImageDraw.Draw(img)
    p0 = A(xb - 22, deck); p1 = A(xb + 22, 0)
    d.rectangle((p0[0], p0[1], p1[0], p1[1]), fill=CONCRETE)
    q0 = A(xb - 1200, deck - 14); q1 = A(xb + 900, deck + 12)
    d.rectangle((q0[0], q0[1], q1[0], q1[1]), fill=(70, 78, 92))
    r0 = A(xb - 1200, deck - 20)
    d.rectangle((r0[0], r0[1], q1[0], q0[1]), fill=(214, 220, 230))
    tstart = 2.3 if hook else s4 + 0.2
    if t > tstart:
        nx, ny = A(xb - 200 + 430 * (t - tstart), deck - 20)
        put_train_at(img, nx, ny, z, t)
    for txt, x, a in (("Qutub Minar", xq, 0 if hook else 1.0), ("Eiffel Tower", xe, 1.0), ("Chenab Bridge", xb, ramp(t, 2.0, 2.3) if hook else 1.0)):
        if x is not None and a > 0:
            bx, by = A(x, 0)
            put(img, rich_sprite(txt, 30, 800, 5), bx, by + 40, a)
    ta = 2.2 if hook else s4 + 0.3
    a = ramp(t, ta, ta + 0.25)
    if a > 0:
        bx, by = A(xb, deck)
        put(img, count_pill(359, lambda v: f"{int(round(v))} m", t, ta, 0.9, 42), bx, by + 100, a)
    if not hook:
        a = ramp(t, s4 + 1.0, s4 + 1.2)
        if a > 0:
            e_top = -324 * PXM; x = xe + 110
            pa, pb = A(x, e_top), A(x, deck)
            d = ImageDraw.Draw(img)
            for yy in (pa[1], pb[1]):
                d.line([(A(xe + 20, 0)[0], yy), (pa[0] + 18, yy)], fill=mk.YELLOW + (int(255 * a),), width=4)
            d.line([pa, pb], fill=mk.YELLOW + (int(255 * a),), width=5)
            put(img, pill_sprite("+35 m", 34), pa[0] + 20, (pa[1] + pb[1]) / 2 + 70, a, pop(t, s4 + 1.0, 0.35, 0.35))
    img.alpha_composite(mk.vertical_shade())
    return img


# ── MAP ─────────────────────────────────────────────────────────────────
BRIDGE = (74.88, 33.15)
STATIONS = [("Udhampur", 75.14, 32.93, 1), ("Banihal", 75.19, 33.43, 0), ("Srinagar", 74.80, 34.08, 1), ("Baramulla", 74.34, 34.20, 1)]
ROUTE = mk.make_path([(75.14, 32.93), (75.03, 32.97), (74.93, 32.99), (74.86, 33.06), (74.88, 33.15), (75.05, 33.24),
                      (75.21, 33.29), (75.19, 33.43), (75.16, 33.59), (75.15, 33.73), (74.97, 33.92), (74.80, 34.08),
                      (74.72, 34.02), (74.55, 34.12), (74.34, 34.20)])
CHENAB = mk.make_path(mk.river_course({"Chenab"}, (77.4, 33.3)))
LEVELS = [mk.Level("W", 40, 120, -10, 55, 14), mk.Level("A", 64, 86, 24, 40, 110), mk.Level("B", 71, 79, 30, 38.5, 260)]
HL = {"India": (mk.BYNAME["India"], (255, 214, 150), 0.22)}
CAM1 = [(s2 - 0.3, 79, 24, 30), (s2 + 0.2, 78.5, 26, 26), (s2 + 2.4, BRIDGE[0], BRIDGE[1], 5.6), (s3, BRIDGE[0], BRIDGE[1], 5.2)]
_ready = False


def setup():
    global _ready
    if not _ready:
        mk.build_levels(LEVELS, HL, OUT + "cache"); _ready = True


def route_prog(t):
    return ramp(t, s6 + 0.2, s6 + 3.7)


def map_cam(t):
    if t < s6 - 0.5:
        cx, cy, vw = mk.camera(CAM1, t)
    else:   # ride along with the train, then pull out for the quiz
        x, y = mk.path_upto(ROUTE, max(0.0, route_prog(t) - 0.03))[-1]
        k = ramp(t, s6 + 3.5, s7 + 0.6)
        cx, cy, vw = lerp(x, 74.8, k), lerp(y, mk.merc(33.55), k), lerp(3.1, 4.6, k)
    return cx, cy + 0.12 * vw * H / W, vw


@lru_cache(1)
def train_icon():
    k = 3; im = Image.new("RGBA", (60 * k, 30 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2 * k, 4 * k, 58 * k, 26 * k), 8 * k, fill=mk.WHITE, outline=mk.NAVY, width=3 * k)
    d.rectangle((8 * k, 9 * k, 52 * k, 15 * k), fill=mk.NAVY)
    d.rectangle((4 * k, 18 * k, 56 * k, 21 * k), fill=mk.ORANGE)
    return im.resize((60, 30), Image.LANCZOS)


def map_scene(t):
    cam = map_cam(t); vw = cam[2]
    img = mk.map_frame(LEVELS, cam, {"India": 0.85})
    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    width = max(3.0, min(6.0, 1080 / vw * 0.02))
    mk.glow_line(d, mk.screen_pts(mk.path_upto(CHENAB, 1.0), cam, ss), mk.CYAN, width, 0.75 * ramp(t, s2 + 0.6, s2 + 1.4), ss)
    prog = route_prog(t) if t > s6 - 0.3 else 0
    if prog > 0:
        pts = mk.screen_pts(mk.path_upto(ROUTE, prog), cam, ss)
        mk.glow_line(d, pts, mk.ORANGE, 7, 1.0, ss)
        for k in range(0, len(pts) - 1, 2):
            d.line([pts[k], pts[k + 1]], fill=(255, 255, 255, 230), width=3 * ss)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    if prog > 0:
        x, y = mk.path_upto(ROUTE, prog)[-1]
        sx, sy = mk.screen_pts([(x, y)], cam)[0]
        put(img, mk.radial(mk.ORANGE, 70, 1.6), sx, sy, 0.95)
        put(img, train_icon(), sx, sy, 1.0, 1.25)
        for name, lon, lat, big in STATIONS:
            i = min(range(len(ROUTE[0])), key=lambda i: abs(ROUTE[0][i][0] - lon) + abs(ROUTE[0][i][1] - mk.merc(lat)))
            ts = s6 + 0.2 + ROUTE[1][i] / ROUTE[1][-1] * 3.5
            a = ramp(t, ts, ts + 0.2)
            if a > 0:
                px, py = to_screen(lon, lat, cam)
                put(img, mk.radial((255, 255, 255), 18, 1.0), px, py, a)
                put(img, rich_sprite(("{y}" if big else "{w}") + name, 36 if big else 28, 850, 6),
                    px + (120 if lon > 74.6 else -120), py + (34 if name == "Udhampur" else 0), a, pop(t, ts, 0.3, 0.3))
    img.alpha_composite(mk.vertical_shade())
    a = vis(t, s2 + 1.6, DUR + 1, 0.3, 0.1)
    if a > 0:
        x, y = to_screen(*BRIDGE, cam)
        mk.put_pin(img, x, y, a, mk.RED, t, s2 + 1.6)
        put(img, pill_sprite("Chenab Bridge", 36, mk.WHITE, mk.NAVY), x - 175, y - 30, a, pop(t, s2 + 1.8))
    la = vis(t, s2 + 0.8, DUR + 1, 0.4, 0.1)
    for txt, lon, lat, sz in (("Chenab", 75.9, 33.05, 30), ("PAKISTAN", 73.0, 33.0, 26)):
        x, y = to_screen(lon, lat, cam)
        put(img, rich_sprite(("{c}" if txt == "Chenab" else "{w}") + txt, sz, 800, 5), x, y, la * 0.9)
    return img




# ── real photos (shown as a card on a blurred copy of itself; they are only 1024 px wide) ──
@lru_cache(4)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


@lru_cache(4)
def photo_bg(name):
    im = photo(name)
    sc = H / im.height
    big = im.resize((int(im.width * sc), H), Image.BILINEAR)
    x0 = (big.width - W) // 2
    bg = big.crop((x0, 0, x0 + W, H)).filter(ImageFilter.GaussianBlur(28))
    bg = Image.blend(bg, Image.new("RGB", (W, H), mk.NAVY), 0.45)
    return bg.convert("RGBA")


@lru_cache(4)
def card_frame(w, h):
    k = 2
    m = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * k - 1, h * k - 1), 34 * k, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def photo_card_scene(name, t, t0, dur, cy=1060, card_w=mk.SAFE_W + 30, label=True):
    img = photo_bg(name).copy()
    im = photo(name)
    k = ease((t - t0) / dur)
    zoom = lerp(1.0, 1.14, k)                         # slow Ken Burns push-in, drifting right
    cw, ch = card_w, int(card_w * im.height / im.width)
    vw, vh = im.width / zoom, im.height / zoom
    x0 = lerp(0, im.width - vw, 0.35 + 0.3 * k); y0 = (im.height - vh) * 0.5
    crop = im.resize((cw, ch), Image.LANCZOS, box=(x0, y0, x0 + vw, y0 + vh)).convert("RGBA")
    shadow = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((40, 52, cw + 40, ch + 52), 34, fill=(0, 0, 0, 150))
    put(img, shadow.filter(ImageFilter.GaussianBlur(18)), W / 2, cy + 6)
    crop.putalpha(card_frame(cw, ch))
    border = Image.new("RGBA", (cw + 12, ch + 12), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle((0, 0, cw + 11, ch + 11), 40, fill=(255, 255, 255, 235))
    put(img, border, W / 2, cy)
    put(img, crop, W / 2, cy)
    if label:
        put(img, pill_sprite("REAL PHOTO", 30, mk.RED, mk.WHITE), W / 2 - cw / 2 + 120, cy - ch / 2 - 6, ramp(t, t0 + 0.3, t0 + 0.6))
        put(img, rich_sprite(PHOTO_CREDIT, 24, 650, 4), W / 2, cy + ch / 2 + 44, 0.9)
    img.alpha_composite(mk.vertical_shade())
    return img


def photo_full_bg(name, t, t0):
    """Blurred full-screen photo (quiz background)."""
    img = photo_bg(name).copy()
    z = lerp(1.0, 1.08, ramp(t, t0, t0 + 8))
    if z > 1.001:
        w2, h2 = int(W * z), int(H * z)
        img = img.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
    return img


# ── whip-pan transition ─────────────────────────────────────────────────


# ── full-screen photos with camera moves (AI-upscaled 4x copies, *_x4.jpg) ──
@lru_cache(4)
def photo_big(name):
    from PIL import ImageEnhance
    im = Image.open(os.path.join(HERE, "assets", name)).convert("RGB")
    return ImageEnhance.Sharpness(im).enhance(1.35)


GRAIN = None


def photo_full_scene(name, t, keys, credit=True):
    """keys: [(time, centre x 0..1, centre y 0..1, zoom >= 1), ...]; zoom 1 = full photo height."""
    global GRAIN
    im = photo_big(name)
    cx, cy, z = keycam(keys, t)
    h = im.height / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w)
    y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    img = im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")
    if GRAIN is None:   # light film grain hides upscaling softness
        g = np.random.default_rng(1).normal(0, 6, (H // 2, W // 2)).astype(np.float32)
        GRAIN = Image.fromarray(np.clip(128 + g, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    from PIL import ImageChops
    img = Image.merge("RGBA", [ImageChops.add(c, GRAIN, 1, -128) for c in img.split()[:3]] + [img.getchannel("A")])
    img.alpha_composite(mk.vertical_shade())
    if credit:
        put(img, pill_sprite("REAL PHOTO", 30, mk.RED, mk.WHITE), W / 2, 1640, 1.0)
        put(img, rich_sprite(PHOTO_CREDIT, 24, 650, 4), W / 2, 1712, 0.95)
    return img


def scene_img(name, t):
    if name == "photo1":   # pan along the bridge above the clouds, slowly pushing in on the arch
        return photo_full_scene("photo1_x4.jpg", t, [(s2 - WH, 0.22, 0.5, 1.0), (s3 - 0.1, 0.56, 0.52, 1.22)])
    if name == "photo3":   # sunrise over the clouds, slow pan towards the arch (quiz background)
        return photo_full_scene("photo3_x4.jpg", t, [(s7 - WH, 0.6, 0.5, 1.0), (DUR, 0.8, 0.52, 1.18)], credit=False)
    if name == "side" and s4 - 1.25 <= t < s4:      # drawing → real photo at the end of the dive scene
        a = ease((t - (s4 - 1.25)) / 0.6)
        side = side_scene(t)
        if a <= 0:
            return side
        real = photo_full_scene("photo2_x4.jpg" if os.path.exists(os.path.join(HERE, "assets", "photo2_x4.jpg")) else "photo2_clouds_wide2.png",
                                t, [(s4 - 1.25, 0.44, 0.46, 1.35), (s4, 0.42, 0.48, 1.12)])
        return Image.blend(side, real, a)
    return {"map": map_scene, "side": side_scene, "cmp": cmp_scene}[name](t)


def frame(t):
    setup()
    img = mk.scene_frame(SCENES, t, scene_img, WH)

    k = vis(t, 0.05, s2 - 0.1, 0.15, 0.2)
    if k > 0:
        sp = rich_sprite("{w}Eiffel Tower{/} se bhi|{y}OONCHI...", 70)
        put(img, sp, W / 2, 330, k, pop(t, 0.05, 0.3) * mk.fit(sp))
        sp = rich_sprite("aur us par {c}TRAIN{/} chalti hai!", 60, 900, 8)
        put(img, sp, W / 2, 520, k * ramp(t, 1.9, 2.1), pop(t, 1.9, 0.35, 0.25) * mk.fit(sp))
    mk.caption(img, t, "{o}CHENAB BRIDGE|{w}Duniya ka {y}SABSE OONCHA{/} railway bridge", s2, s3 - 0.05, 60)
    mk.caption(img, t, "Reasi, J&K|Chenab nadi se {y}359 m{/} upar", s3, s4 - 0.05)
    mk.caption(img, t, "Eiffel Tower se|{y}35 m{/} oonchi!", s4, s5 - 0.05, 70)
    mk.caption(img, t, "{y}1,315 m{/} lamba|steel arch bridge", s5, s6 - 0.05)
    mk.caption(img, t, "Kashmir ko {o}train{/} se|poore India se jodta hai", s6, s7 - 0.05, 62)
    put(img, rich_sprite("Udhampur–Srinagar–Baramulla Rail Link (USBRL)", 26, 700, 4), W / 2, 520, vis(t, s6 + 0.4, s7 - 0.05) * 0.9)
    put(img, rich_sprite("Source: PIB", 26, 600, 4), W / 2, 1830, vis(t, s3, s7 - 0.05) * 0.8 * (0 if (s2 <= t < s3 or s4 - 0.9 <= t < s4) else 1))

    mk.quiz_overlay(img, t, s7, s8, "Anji Khad Bridge India ka pehla", "kaunsa rail bridge hai?",
                    ("Arch", "Cable-stayed", "Suspension", "Cantilever"))
    put(img, rich_sprite(PHOTO_CREDIT, 24, 650, 4), W / 2, 1830, vis(t, s7, s8, 0.3, 0.2) * 0.9)
    ke = ramp(t, s8 - 0.2, s8 + 0.25)
    if ke > 0:
        put(img, mk.end_card("Facts: PIB · Photos: Ministry of Railways · Map: Natural Earth (official Indian boundary)"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "chenab_bridge.mp4")
