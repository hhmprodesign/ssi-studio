"""Barren Island — India's only active volcano. One story for both videos.
Short (9:16): lines 1 2 5 6 8 9 15 16 19 · YouTube (16:9): lines 1–15, 17, 18.
Build: python ../../build.py 2026-12-07-barren-island --cut short|long [--sheet | preview t1 t2 …]
3D volcano = ray-marched height field (volcano3d.py), labelled "3D illustration"."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scenes as S
from scenes import *          # noqa: F401,F403
import volcano3d as v3

BARREN, PORT_BLAIR, NARCONDAM = (93.858, 12.278), (92.73, 11.62), (93.43, 13.43)
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(90.0, 97.0, 9.0, 15.5), (87.0, 104.0, -7.0, 23.0), (-10.0, 180.0, -50.0, 60.0)]
AERIAL, FROM_SEA, NASA, GSI = "aerial_2025.jpg", "from_sea.jpg", "nasa_1995.jpg", "gsi_1885.jpg"
END_CREDIT = ("GSI · Smithsonian GVP · USGS · PTI · Sentinel-2 (Copernicus / Sentinel Hub, CC BY 2.0) · Map: Natural Earth (India's official view) · "
              "Photos: JayantYadav1, Rohitjahnavi (Wikimedia Commons, CC BY-SA) · NASA · GSI 1885")
MAP_SRC = "Map: India's official boundary (Natural Earth) · distance: GSI / Current Science (~135 km)"
V3D = "3D illustration (height exaggerated) · heights: Smithsonian GVP (354 m above sea, base ~2,250 m below)"
SS = 0.5                                  # 3D terrain is ray-marched at 40 % size, then upscaled


def P(w, t):
    return {"w": w, "t": t}


# ── 3D volcano backgrounds ───────────────────────────────────────────
def _keys(keys, t, s0, s1):
    ks = []
    for ref, val in keys:
        tt = (s0 + (s1 - s0) * ref) if isinstance(ref, float) else S.T(ref)
        if tt is not None:
            ks.append((tt, val))
    ks.sort(key=lambda kv: kv[0])
    if not ks:
        return None
    if t <= ks[0][0] or len(ks) == 1:
        return ks[0][1]
    if t >= ks[-1][0]:
        return ks[-1][1]
    i = max(j for j in range(len(ks)) if ks[j][0] <= t)
    (ta, a), (tb, b) = ks[i], ks[i + 1]
    q = ease((t - ta) / max(tb - ta, 1e-6))
    if isinstance(a, tuple):
        return tuple(np.array(x) * (1 - q) + np.array(y) * q if not isinstance(x, (int, float)) else x * (1 - q) + y * q
                     for x, y in zip(a, b))
    return a * (1 - q) + b * q


def _scene_span(line):
    for sc, s0, s1 in S.SCENES:
        if sc["line"] == line:
            return max(s0, 0), min(s1, S.CUT.dur)
    return 0, S.CUT.dur


def volcano(line, cam_keys, steam_keys=((0.0, 1.0),), burst_at=None, mood="day", under=False, after=None, glow_keys=None):
    """Full-frame realistic 3D background (volcano3d v2) for the scene that starts at `line`."""
    def fn(img, t, k, t0):
        s0, s1 = _scene_span(line)
        pos, tgt, fov = _keys(cam_keys, t, s0, s1)
        st = _keys(list(steam_keys), t, s0, s1)
        tb = S.T(burst_at) if burst_at is not None else None
        gl = _keys(glow_keys, t, s0, s1) if glow_keys else 0.0
        if tb is not None and t > tb:
            gl = max(gl, 0.9 * min(1, (t - tb) * 4))
        cam = v3.Cam(tuple(pos), tuple(tgt), float(fov))
        fr = v3.render(cam, t, int(W * SS), int(H * SS), mood, under, gl)
        im = Image.fromarray(fr).resize((W, H), Image.BICUBIC).filter(ImageFilter.UnsharpMask(1.2, 40, 2)).convert("RGBA")
        v3.plume(im, cam, t, st, 1.0 if tb is not None else 0.0, mood, tb)
        if after:
            after(im, cam, t, s0, s1)
        img.paste(im, (0, 0))
        img.alpha_composite(S.vignette())
        img.alpha_composite(S.shade_band(True, 300 if WIDE else 640, 120))
    return fn


def gauges(im, cam, t, s0, s1):
    """Cutaway rulers: 354 m above the sea, ~2,250 m below (same scale both sides)."""
    top = cam.project((0, 0, v3.SUMMIT), W, H); sea = cam.project((0, 0, 0.0), W, H); bot = cam.project((0, 0, v3.BASE * 0.97), W, H)
    if not (top and sea and bot):
        return
    d = ImageDraw.Draw(im)
    gx = top[0] + (330 if WIDE else 300)
    # water surface line
    a5, a6 = S.T(6), S.T((7, 1)) or S.T(7)
    k5 = ramp(t, a5 or 0, (a5 or 0) + 0.6) if a5 is not None else 0
    if k5 > 0:
        y0, y1 = sea[1], lerp(sea[1], top[1], ease_out(k5))
        d.line((gx, y0, gx, y1), fill=(255, 208, 46, 255), width=8)
        for yy in (y0, y1):
            d.line((gx - 26, yy, gx + 26, yy), fill=(255, 208, 46, 255), width=8)
        pill_xy(im, f"{int(354 * min(1, k5 * 1.2))} m", 54 if WIDE else 58, YELLOW, gx + (130 if WIDE else 0), (y0 + y1) / 2 - (0 if WIDE else 90), min(1, k5 * 2))
    if a6 is not None:
        k6 = ramp(t, a6, a6 + 1.6)
        if k6 > 0:
            y0, y1 = sea[1], lerp(sea[1], bot[1], ease_out(k6))
            d.line((gx, y0, gx, y1), fill=(40, 220, 255, 255), width=8)
            d.line((gx - 26, y1, gx + 26, y1), fill=(40, 220, 255, 255), width=8)
            v = int(round(2250 * ease_out(k6) / 10) * 10)
            pill_xy(im, f"~{v:,} m NEECHE", 54 if WIDE else 58, CYAN, gx + (190 if WIDE else 0) - (0 if WIDE else 60), (y0 + y1) / 2 + 40, min(1, k6 * 3))
    # sea level label
    if k5 > 0:
        pill_xy(im, "SAMUDRA TAL", 30, WHITE, (140 if WIDE else 150), sea[1] - 34, k5)


def dim_line(im, cam, t, s0, s1):
    a = S.T(14)
    if a is None:
        return
    k = ramp(t, a, a + 0.8)
    p0 = cam.project((-1.62, 0.0, 0.05), W, H); p1 = cam.project((1.62, 0.0, 0.05), W, H)
    if not (p0 and p1) or k <= 0:
        return
    d = ImageDraw.Draw(im)
    x1 = lerp(p0[0], p1[0], ease_out(k)); y1 = lerp(p0[1], p1[1], ease_out(k))
    d.line((p0[0], p0[1], x1, y1), fill=YELLOW + (255,), width=8)
    for x, y in ((p0[0], p0[1]), (x1, y1)):
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=YELLOW + (255,), outline=NAVY, width=3)
    pill_xy(im, "~3 km", 60, YELLOW, (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + 80, k)


# ── full-screen photo with a slow push-in ────────────────────────────
def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5, dark=0.0):
    def fn(img, t, k, t0):
        im = S.photo(name)
        s0, s1 = t0, t0 + 6.0
        q = min(1.0, max(0.0, (t - s0) / (s1 - s0)))
        z = lerp(z0, z1, q)
        sc = max(W / im.width, H / im.height) * z
        cw, ch = W / sc, H / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        if dark:
            pic.alpha_composite(Image.new("RGBA", (W, H), (6, 18, 46, int(255 * dark))))
        img.paste(pic, (0, 0))
        img.alpha_composite(S.shade_band(True, 300 if WIDE else 700, 150))
        img.alpha_composite(S.vignette())
    return fn


def real_tag(text):
    def fn(img, t, k, t0):
        x, y = (300, H - 120) if WIDE else (W / 2, 1650)
        pill_xy(img, text, 30 if WIDE else 34, WHITE, x, y, k)
    return fn


# ── plates cross-section (long cut) ──────────────────────────────────
def plates(img, t, k, t0):
    a = t0
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sy = H * (0.36 if WIDE else 0.40)                       # sea level
    d.rectangle((0, sy - 6, W, sy + 90), fill=(30, 110, 170, 230))
    # Burma plate (right, over) and Indian plate (left, diving under)
    slide = ((t - a) * 18) % 60
    x_tr = W * 0.42
    poly_in = [(0, sy + 90), (x_tr, sy + 90), (W * 0.95, H * 0.95), (W * 0.75, H * 0.98), (x_tr - 40, sy + 210), (0, sy + 210)]
    d.polygon(poly_in, fill=(70, 110, 160, 255))
    poly_bu = [(x_tr, sy + 90), (W, sy + 90), (W, H), (W * 0.95, H), (W * 0.95, H * 0.95), (x_tr + 10, sy + 100)]
    d.polygon(poly_bu, fill=(150, 105, 70, 255))
    for j in range(5):                                       # motion stripes on the Indian plate
        u = (j * 60 + slide) / 300.0
        xa = lerp(0, x_tr, min(u, 1)) if u < 1 else lerp(x_tr, W * 0.85, u - 1)
        ya = sy + 150 if u < 1 else lerp(sy + 150, H * 0.9, (u - 1) * 0.9)
        d.ellipse((xa - 10, ya - 10, xa + 10, ya + 10), fill=(220, 235, 255, 200))
    # volcano on the Burma side + magma rising
    vx = W * 0.66
    d.polygon([(vx - 120, sy + 2), (vx - 22, sy - 120), (vx + 22, sy - 120), (vx + 120, sy + 2)], fill=(60, 52, 50, 255))
    q = ease_out(ramp(t, a + 0.8, a + 2.6))
    ytop = lerp(H * 0.78, sy - 115, q)
    d.line((vx + 40, H * 0.78, vx + 10, (H * 0.78 + ytop) / 2, vx, ytop), fill=(255, 110, 30, 255), width=24, joint="curve")
    d.ellipse((vx - 70, H * 0.74, vx + 130, H * 0.84), fill=(255, 90, 20, 230))
    glow = lay.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(glow); img.alpha_composite(lay)
    lab = [("INDIAN PLATE", (W * 0.18, sy + 150), WHITE), ("BURMA PLATE", (W * 0.86, sy + 160), YELLOW),
           ("MAGMA", (vx + 40, H * 0.86), ORANGE), ("BARREN ISLAND", (vx, sy - 170), WHITE)]
    for j, (txt, (x, y), col) in enumerate(lab):
        pill_xy(img, txt, 36 if WIDE else 40, col, x, y, ramp(t, a + 0.2 + j * 0.4, a + 0.5 + j * 0.4))
    # arrow under the Indian plate
    ka = ramp(t, a + 0.3, a + 0.8)
    if ka > 0:
        ImageDraw.Draw(img).line((W * 0.08, sy + 250, W * 0.32, sy + 250), fill=CYAN + (int(255 * ka),), width=10)
        ImageDraw.Draw(img).polygon([(W * 0.34, sy + 250), (W * 0.31, sy + 232), (W * 0.31, sy + 268)], fill=CYAN + (int(255 * ka),))


# ── camera keys (3D, km) ─────────────────────────────────────────────
def C(pos, tgt, fov):
    return (np.array(pos, float), np.array(tgt, float), float(fov))


HOOK = [(0.0, C((-4.6, -4.4, 0.18), (0, -0.2, 0.32), 50)), (1.0, C((-2.3, -2.6, 0.42), (0, -0.1, 0.36), 54))]
CUTAWAY = [(6, C((-3.0, -1.6, 0.001), (0, -0.2, 0.22), 42)), ((6, 1), C((-3.3, -1.8, 0.001), (0, -0.2, 0.15), 44)),
           ((7, 1), C((-9.5, -5.0, 0.001), (0, -0.4, -1.6), 70)), (("end", 7), C((-10.5, -5.5, 0.001), (0, -0.4, -1.7), 72))]
WAKE = [(0.0, C((-3.2, 2.8, 0.9), (0, -0.3, 0.22), 48)), (1.0, C((-2.6, 2.2, 0.75), (0, -0.2, 0.3), 50))]
TOPVIEW = [(0.0, C((-0.6, -4.4, 3.6), (0, -0.5, 0), 46)), (1.0, C((0.5, -4.0, 3.3), (0, -0.5, 0), 46))]

ANDAMAN = P(V(93.0, 12.2, 5.5, 58, -14), V(93.1, 12.0, 4.0, 58, -14))
INDIA = P(V(82.0, 21.5, 44, 88, 0), V(82.0, 21.5, 30, 88, 0))
MID = P(V(88.0, 16.0, 24, 72, -8), V(89.0, 15.0, 16, 70, -8))
WORLD = P(V(85.0, 12.0, 150, 80, 0), V(88.0, 14.0, 95, 80, 0))

SCENES = [
    # 1 — hook: drone shot low over the sea, the volcano blasts ash
    scene(1, ("color",), items=[
        custom(0.0, volcano(1, HOOK, [(0.0, 0.8)], burst_at=(1, 0, 0.35))),
        big(1, "India ka {o}EKMATRA{/}", "top", 84 if not WIDE else 80),
        big((1, 0, 0.5), "{y}ZINDA JWALAMUKHI", "top2", 96 if not WIDE else 88),
        pill((1, 1), "…samundar ke beech!", P((960, 960), (540, 1480)), 56, WHITE),
    ], src="3D illustration · terrain: Sentinel-2 image 2019 (Copernicus / Sentinel Hub, CC BY 2.0)"),
    # 2 — map: India → rotate → zoom into the Andaman Sea
    scene(2, "map", cam=[(2, INDIA), ((2, 0, 0.9), MID), (("end", 2), ANDAMAN)], items=[
        dot(2, "BARREN ISLAND", *BARREN, ORANGE, 0, 38, pin=True, ring=True),
        big((2, 0, 0.3), "{o}BARREN ISLAND", "top", 92),
        pill((2, 1), "Andaman Sagar · Andaman & Nicobar", "top2", 46, WHITE),
        photo_item([(2, 1, 0.25)], AERIAL, P((1500, 560), (540, 1320)), P((420, 620), (520, 560)),
                   label="REAL PHOTO · 2025", label_col=YELLOW),
    ], src=MAP_SRC),
    # 3 — the world: ~1,350 active volcanoes… India: just one
    scene(3, "map", cam=[(3, ANDAMAN), ((3, 0, 0.8), WORLD), (("end", 3), WORLD)], items=[
        dot(3, "", *BARREN, ORANGE, 0, 30, pin=True, ring=True),
        big(3, "Duniya mein", "top", 70),
        count((3, 0, 0.3), 1350, "~{:,.0f} ACTIVE VOLCANO", P((960, 240), (540, 520)), 72),
        stamp((3, 1), "INDIA MEIN SIRF 1!", ORANGE, P((960, 930), (540, 1460)), 820, 170),
    ], src="Source: USGS (~1,350 potentially active volcanoes worldwide) · Map: Natural Earth (India's official view)"),
    # 4–5 — distance + South Asia (long)
    scene(4, "map", cam=[(4, ANDAMAN), (5, ANDAMAN), ((5, 1), P(V(86.0, 18.0, 34, 74, -4), V(87.0, 17.0, 22, 72, -4)))], items=[
        dot(4, "BARREN ISLAND", *BARREN, ORANGE, 0, 38, pin=True, ring=True),
        dot(4, "SRI VIJAYA PURAM (Port Blair)", *PORT_BLAIR, WHITE, -60, 30),
        line(4, [PORT_BLAIR, BARREN], YELLOW, 7, 1.0, dash=16),
        count((4, 1), 135, "~{:,.0f} km", P((560, 560), (540, 1500)), 80, until=5),
        big(5, "Sirf India nahi — poore {y}SOUTH ASIA{/} ka", "top", 64),
        stamp((5, 1), "EKMATRA ACTIVE VOLCANO", ORANGE, "top2", 900, 150),
    ], src=MAP_SRC),
    # 6–7 — cutaway: 354 m above the sea, the real mountain starts ~2,250 m below
    scene(6, ("color",), items=[
        custom(0.0, volcano(6, CUTAWAY, [(0.0, 0.7)], under=True, after=gauges)),
        big(6, "Samundar ke upar: sirf {y}354 m", "top", 72, until=7),
        big(7, "Asli pahad: paani ke {c}NEECHE{/} se!", "top", 70),
    ], src=V3D),
    # 8 — why here: plates (long)
    scene(8, ("color",), items=[
        custom(0.0, plates),
        big(8, "{c}Indian Plate{/} → {y}Burma Plate{/} ke neeche", "top", 60),
    ], src="Illustration (not to scale) · Andaman subduction zone"),
    # 9 — first recorded eruption 1787 (1885 GSI map)
    scene(9, ("photo", GSI, 0.55), items=[
        photo_item(9, GSI, "center", P((560, 700), (660, 830)), label="GSI MAP · 1885", label_col=WHITE),
        date((9, 0, 0.4), "PEHLA RECORDED", "1787", "ERUPTION", ORANGE, P((1420, 560), (540, 1500)), 1.0),
    ], src="Map: Geological Survey of India, 1885 (public domain) · Source: Smithsonian GVP"),
    # 10 — ~150 years quiet… 1991 it woke up (dusk, explosive burst)
    scene(10, ("color",), items=[
        custom(0.0, volcano(10, WAKE, [(0.0, 0.12)], burst_at=(10, 1, 0.2), mood="dusk")),
        big(10, "~150 saal {c}SHAANT…", "top", 80, until=(10, 1)),
        stamp((10, 1, 0.2), "1991: JAAG UTHA!", ORANGE, "top", 860, 190),
        custom((10, 1, 0.2), lambda img, t, k, a: S.flash(img, t, a, 0.35, 150)),
    ], src="3D illustration · eruption years: Smithsonian GVP"),
    # 11 — still active: Sept 2025 (real photo, long)
    scene(11, ("color",), items=[
        custom(0.0, full_photo(AERIAL, 1.0, 1.12, 0.55, 0.45) if not WIDE else full_photo(NASA, 1.0, 1.1, 0.62, 0.6)),
        big(11, "{y}SEPT 2025:{/} 2 chhote eruptions", "top", 66),
        custom(11, real_tag("REAL PHOTO · " + ("Barren Island 2025 · JayantYadav1 · CC BY-SA 4.0" if not WIDE
                                                else "ash plume from space · NASA · 1995"))),
    ], src="Source: PTI (13 & 20 Sept 2025)"),
    # 12 — nobody lives here, landing not allowed (real photo from the sea)
    scene(12, ("photo", FROM_SEA, 0.5), items=[
        photo_item(12, FROM_SEA, "center", P((1500, 690), (980, 450)), label="REAL PHOTO · samundar se · 2020", label_col=WHITE),
        big(12, "Koi insaan {r}NAHI{/} rehta", "top", 76),
        xstamp((12, 1), "UTARNA MANA", P((1560, 960), (540, 1460))),
    ], src="Photo: Rohitjahnavi · Wikimedia Commons · CC BY-SA 3.0 · 2020"),
    # 13 — the only active one on the Sumatra–Myanmar chain (long)
    scene(13, "map", cam=[(0.0, P(V(94.5, 12.0, 26, 70, -6), V(94.5, 11.5, 18, 70, -6))),
                          (1.0, P(V(94.0, 12.5, 22, 66, -10), V(94.0, 12.0, 15, 66, -10)))], items=[
        line(13, [(97.5, 2.5), (95.3, 6.0), (94.4, 9.0), (93.86, 12.28), (93.6, 14.5), (94.3, 17.5), (95.2, 20.9)],
             (255, 140, 60), 8, 1.6, dash=18),
        dot(13, "SUMATRA", 97.5, 2.6, WHITE, 0, 32, marker=False),
        dot((13, 0, 0.5), "MYANMAR", 95.6, 18.8, WHITE, 0, 32, marker=False),
        dot((13, 1), "BARREN · EKMATRA ACTIVE", *BARREN, ORANGE, 70, 36, pin=True, ring=True),
        big(13, "Volcano chain: {y}Sumatra → Myanmar", "top", 62),
    ], src="Volcanic arc (schematic) · Smithsonian GVP · Map: Natural Earth"),
    # 14 — tiny island, ~3 km across (long)
    scene(14, ("color",), items=[
        custom(0.0, volcano(14, TOPVIEW, [(0.0, 0.7)], after=dim_line)),
        big(14, "Chhota sa island: {y}~3 km{/} chauda", "top", 68),
    ], src="3D illustration · terrain: Sentinel-2 2019 (CC BY 2.0) · size ~3 km across"),
    # 15 — recap (long)
    scene(15, "map", dim=120, cam=[(0.0, ANDAMAN), (1.0, ANDAMAN)], items=[
        dot(15, "", *BARREN, ORANGE, 0, 30, pin=True),
        big(15, "{y}YAAD RAKHO!", "top", 96),
        recap(15, [((15, 1), "Barren Island", "Andaman Sagar", ORANGE), ((15, 2), "Ekmatra", "active volcano · India", YELLOW),
                   ((15, 3), "1787", "pehla recorded eruption", VIOLET), ((15, 3, 0.8), "354 m", "upar · ~2,250 m neeche", CYAN)]),
    ], src="Sources: GSI · Smithsonian GVP · PTI"),
    # 16–20 — exam question (answer only in the long cut) + end card
    scene(16, "map", cam=[(0.0, P(V(93.4, 12.6, 6.5, 58, -10), V(93.4, 12.3, 4.6, 58, -10))),
                          (1.0, P(V(93.5, 12.8, 5.8, 58, -6), V(93.5, 12.6, 4.2, 58, -6)))], items=[
        dot(16, "", *BARREN, ORANGE, 0, 30, pin=True),
        dot(18, "NARCONDAM · dormant", *NARCONDAM, GREEN, 60, 36, ring=True),
        quiz(16, "Andaman Sagar mein India ka", "DORMANT volcanic island?", ("Barren", "Narcondam", "Havelock", "Baratang"), 1,
             reveal=18, answer_text="B) NARCONDAM"),
    ], src="Map: Natural Earth (India's official view) · Source: GSI"),
]
