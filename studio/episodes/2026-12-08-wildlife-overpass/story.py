"""Wildlife overpasses (Ranthambore, Delhi–Mumbai Expressway) + Mukundra tunnel. One story for both videos.
Short (9:16): lines 1 2 3 4 7 8 14 15 18 · YouTube (16:9): lines 1–14, 16, 17.
3D = ray-marched forest + cut + land bridges + traffic (overpass3d.py), labelled "3D illustration"."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scenes as S
from scenes import *          # noqa: F401,F403
import overpass3d as o3

DELHI, MUMBAI = (77.10, 28.45), (72.95, 19.10)
EXPRESSWAY = [DELHI, (77.05, 28.25), (76.95, 27.6), (76.55, 27.0), (76.35, 26.35), (76.25, 25.95), (75.95, 25.35),
         (75.85, 24.95), (75.45, 24.2), (75.05, 23.35), (74.2, 22.8), (73.2, 22.3), (72.85, 21.2), (72.95, 20.1), MUMBAI]
RANTHAMBORE, SARISKA, MUKUNDRA, KOTA = (76.40, 26.02), (76.43, 27.33), (75.88, 24.88), (75.83, 25.18)
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(72.0, 79.5, 22.0, 29.5), (74.5, 77.5, 24.3, 26.8)]
TIGER, BEAR, SIGN = "tiger.jpg", "bear.jpg", "mhtr_sign.jpg"
END_CREDIT = ("NHAI · Wildlife Institute of India · NTCA · IANS · Map: Natural Earth (India's official view) · "
              "Photos: Prasanna Subramanian, Giles Laurent (CC BY-SA 4.0), Varnika Trivedi (CC BY 4.0) · Wikimedia Commons")
MAP_SRC = "Map: India's official boundary (Natural Earth) · route: schematic"
V3D = "3D illustration · 5 overpasses × 500 m, 12 km stretch: NHAI"
SS = 0.38


def P(w, t):
    return {"w": w, "t": t}


def C(pos, tgt, fov):
    return (np.array(pos, float), np.array(tgt, float), float(fov))


def _keys(keys, t, s0, s1):
    ks = []
    for ref, val in keys:
        tt = (s0 + (s1 - s0) * ref) if isinstance(ref, float) else S.T(ref)
        if tt is not None:
            ks.append((tt, val))
    ks.sort(key=lambda kv: kv[0])
    if t <= ks[0][0] or len(ks) == 1:
        return ks[0][1]
    if t >= ks[-1][0]:
        return ks[-1][1]
    i = max(j for j in range(len(ks)) if ks[j][0] <= t)
    (ta, a), (tb, b) = ks[i], ks[i + 1]
    q = ease((t - ta) / max(tb - ta, 1e-6))
    if isinstance(a, tuple):
        return tuple(x * (1 - q) + y * q for x, y in zip(a, b))
    return a * (1 - q) + b * q


def _scene_span(line):
    for sc, s0, s1 in S.SCENES:
        if sc["line"] == line:
            return max(s0, 0), min(s1, S.CUT.dur)
    return 0, S.CUT.dur


def world3d(line, cam_keys, world="trench", hl_keys=None, after=None):
    """Full-frame 3D background for the scene that starts at `line`."""
    def fn(img, t, k, t0):
        s0, s1 = _scene_span(line)
        pos, tgt, fov = _keys(cam_keys, t, s0, s1)
        hl = _keys(hl_keys, t, s0, s1) if hl_keys else None
        cam = o3.Cam(tuple(pos), tuple(tgt), float(fov))
        fr = o3.render(cam, t, int(W * SS), int(H * SS), world=world,
                       highlight=(int(round(hl[0])), hl[1]) if hl is not None and hl[1] > 0.02 else None)
        im = Image.fromarray(fr).resize((W, H), Image.BICUBIC).filter(ImageFilter.UnsharpMask(1.2, 40, 2)).convert("RGBA")
        if after:
            after(im, cam, t, s0, s1)
        img.paste(im, (0, 0))
        img.alpha_composite(S.vignette())
        img.alpha_composite(S.shade_band(True, 300 if WIDE else 640, 120))
    return fn


def labels_portal(im, cam, t, s0, s1):
    """"UPAR: JUNGLE" on the land bridge, "NEECHE: 8-LANE" on the road (line 2 beats)."""
    a1, a2 = S.T((2, 1)), S.T((2, 2))
    for ref, P3, txt, col, dy in ((a1, (0, -250, 4.0), "UPAR: JUNGLE", GREEN, -40), (a2, (6, -255, -9.0), "NEECHE: 8-LANE EXPRESSWAY", YELLOW, 160)):
        if ref is None:
            continue
        k = ramp(t, ref, ref + 0.4)
        pr = cam.project(P3, W, H)
        if k > 0 and pr:
            pill_xy(im, txt, 44 if not WIDE else 40, col, min(max(pr[0], 300), W - 300), pr[1] + dy, k)


def labels_sound(im, cam, t, s0, s1):
    a = S.T(12)
    if a is None:
        return
    k = ramp(t, a + 0.6, a + 1.0)
    pr = cam.project((25.3, -300, 1.5), W, H)
    if k > 0 and pr:
        pill_xy(im, "SOUND BARRIER", 40, CYAN, min(pr[0], W - 260), pr[1] - 60, k)


def five_count(im, cam, t, s0, s1):
    a = S.T((4, 0, 0.15))
    if a is None:
        return
    for i, (ya, yb) in enumerate(o3.DECKS):
        ti = a + i * 0.55
        k = ramp(t, ti, ti + 0.3)
        pr = cam.project((0, (ya + yb) / 2, 14), W, H)
        if k > 0 and pr and 0 < pr[0] < W and 0 < pr[1] < H:
            pill_xy(im, str(i + 1), 54, ORANGE, pr[0], pr[1] - 40, k)


# ── Mukundra tunnel interior (2D perspective, moving lights) ─────────
def tunnel(img, t, k, t0):
    lay = Image.new("RGBA", (W, H), (8, 10, 14, 255)); d = ImageDraw.Draw(lay)
    cx, cy = W / 2, H * (0.50 if WIDE else 0.52)
    spd = 1.6
    for i in range(46, 0, -1):
        z = ((i - (t - t0) * spd * 6) % 46) + 0.6
        s = 1.0 / z
        hw = (W * 0.95 if WIDE else W * 1.25) * s * 3.2; hh = hw * 0.62
        a = int(255 * min(1, s * 5))
        shade = int(30 + 120 * min(1, s * 3))
        box = (cx - hw, cy - hh, cx + hw, cy + hh * 0.75)
        d.rounded_rectangle(box, radius=hw * 0.55, outline=(shade, shade, shade + 6, a), width=max(1, int(6 * s * 3)))
        ly = cy - hh * 0.92
        lw = hw * 0.18
        d.rectangle((cx - lw, ly - 2 - 8 * s, cx + lw, ly + 2 + 8 * s), fill=(255, 236, 190, a))
    # road + lane lines
    d.polygon([(cx - 6, cy + 8), (cx + 6, cy + 8), (W * 0.98, H), (W * 0.02, H)], fill=(36, 38, 42, 255))
    for lx in (-0.5, 0.0, 0.5):
        for j in range(12):
            z = ((j - (t - t0) * spd * 2.2) % 12) + 0.5
            s = 1.0 / z
            y0 = cy + 8 + (H - cy) * s * 2.2; y1 = cy + 8 + (H - cy) * (1.0 / (z + 0.45)) * 2.2
            x0 = cx + lx * W * 0.9 * s * 2.2; x1 = cx + lx * W * 0.9 * (1.0 / (z + 0.45)) * 2.2
            d.line((x0, min(y0, H), x1, min(y1, H)), fill=(230, 230, 220, 255), width=max(2, int(10 * s)))
    glow = lay.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(lay); img.alpha_composite(glow.point(lambda v: v // 3))
    img.alpha_composite(S.vignette())


# ── full-screen photo with a slow push-in ────────────────────────────
def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5):
    def fn(img, t, k, t0):
        im = S.photo(name)
        q = min(1.0, max(0.0, (t - t0) / 6.0))
        z = lerp(z0, z1, q)
        sc = max(W / im.width, H / im.height) * z
        cw, ch = W / sc, H / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        img.paste(pic, (0, 0))
        img.alpha_composite(S.shade_band(True, 300 if WIDE else 700, 150))
        img.alpha_composite(S.vignette())
    return fn


def real_tag(text, y=None):
    def fn(img, t, k, t0):
        x, yy = (420, H - 120) if WIDE else (W / 2, y or 1650)
        pill_xy(img, text, 28 if WIDE else 32, WHITE, x, yy, k)
    return fn


# ── 3D camera keys (metres) ───────────────────────────────────────────
HOOK = [(0.0, C((-60, -520, 150), (0, -300, -4), 50)), (1.0, C((-75, -470, 70), (0, -270, -6), 54))]
PORTAL = [(0.0, C((10, -360, -5.0), (2, -250, -5.5), 60)), (1.0, C((8, -320, -5.6), (2, -240, -6.0), 62))]
FLY = [((4, 0, 0.0), C((-140, -700, 230), (0, -150, -10), 55)), (("end", 4), C((-140, 2300, 230), (0, 2850, -10), 55))]
DECKTOP = [(0.0, C((-40, -120, 30), (0, -20, 2), 55)), (1.0, C((-30, -60, 22), (0, 30, 2), 55))]
VIA = [(0.0, C((-150, -60, 30), (0, 260, 6), 55)), (1.0, C((-120, 60, 22), (0, 360, 6), 56))]
SOUND = [(0.0, C((-5, -420, -5.5), (14, -300, -3.0), 60)), (1.0, C((-4, -380, -5.5), (14, -270, -3.0), 60))]

INDIA = P(V(80.0, 22.0, 34, 88, 0), V(80.0, 22.0, 24, 88, 0))
RAJ = P(V(75.6, 25.4, 9.0, 70, -10), V(75.6, 25.2, 6.5, 70, -10))
RANTH = P(V(76.2, 25.8, 3.2, 62, -16), V(76.2, 25.7, 2.4, 62, -16))
KOTA_V = P(V(75.9, 25.0, 2.8, 60, -12), V(75.9, 24.95, 2.1, 60, -12))
EXPRESSWAY_V = P(V(75.0, 24.0, 15.0, 80, 0), V(75.0, 24.0, 10.5, 80, 0))

SCENES = [
    # 1 — hook: aerial over the forest, a land bridge with traffic vanishing beneath it
    scene(1, ("color",), items=[
        custom(0.0, world3d(1, HOOK, hl_keys=[(0.0, (0, 0.0)), (1, (0, 0.0)), ((1, 0, 0.35), (0, 1.0))])),
        big(1, "Ye bridge {o}INSAANO{/} ke liye", "top", 78),
        stamp((1, 0, 0.45), "NAHI BANA!", RED, "top2", 760, 160),
    ], src="3D illustration · Delhi–Mumbai Expressway, Ranthambore stretch"),
    # 2 — road level: upar jungle, neeche 8-lane expressway
    scene(2, ("color",), items=[
        custom(0.0, world3d(2, PORTAL, after=labels_portal)),
        big(2, "Ye {g}JAANWARON{/} ke liye hai!", "top", 76),
    ], src="3D illustration"),
    # 3 — map: India → Rajasthan → Ranthambore, the expressway draws itself
    scene(3, "map", cam=[(3, INDIA), ((3, 0, 0.6), RAJ), (("end", 3), RANTH)], items=[
        line(3, EXPRESSWAY, YELLOW, 7, 1.6),
        dot((3, 0, 0.5), "RANTHAMBORE TIGER RESERVE", *RANTHAMBORE, GREEN, 60, 34, ring=True),
        big(3, "{o}Rajasthan{/} · Ranthambore ke paas", "top", 66),
    ], src=MAP_SRC),
    # 4 — five overpasses, 500 m each (fly along the road, count 1→5)
    scene(4, ("color",), items=[
        custom(0.0, world3d(4, FLY, hl_keys=[((4, 0, 0.15 + i * 0.12), (i, 1.0)) for i in range(5)], after=five_count)),
        big(4, "{o}5 OVERPASS", "top", 92),
        pill((4, 1), "har ek 500 m", "top2", 54, YELLOW),
    ], src=V3D),
    # 5 — soil, grass, trees on top (long)
    scene(5, ("color",), items=[
        custom(0.0, world3d(5, DECKTOP)),
        big(5, "Upar {g}mitti · ghaas · ped", "top", 70),
        pill((5, 1), "taaki lage — jungle hi hai", "top2", 46, WHITE),
    ], src="3D illustration"),
    # 6 — 1.2 km underpass (road on a long viaduct, forest continues below)
    scene(6, ("color",), items=[
        custom(0.0, world3d(6, VIA, world="viaduct")),
        big(6, "{c}1.2 km UNDERPASS", "top", 84),
        pill((6, 1), "janwaron ke liye India ka SABSE LAMBA", "top2", 46, WHITE),
    ], src="3D illustration · 1.2 km wildlife underpass: NHAI"),
    # 7 — tigers and bears seen using them (real photos of Ranthambore animals)
    scene(7, ("color",), items=[
        custom(0.0, full_photo(TIGER, 1.0, 1.10, 0.5, 0.42)),
        big(7, "Camera mein dikhe: {o}TIGER", "top", 72),
        photo_item([(7, 1)], BEAR, P((1500, 700), (540, 1240)), P((560, 380), (640, 430)), label="+ BHALU", label_col=YELLOW),
        custom(7, real_tag("REAL PHOTOS · Ranthambore animals (not on the overpass)")),
    ], src="Photos: Prasanna Subramanian (2016), Giles Laurent (2023) · Wikimedia Commons · CC BY-SA 4.0"),
    # 8–9 — Mukundra: map near Kota, the reserve's sign, then the drive into the tunnel
    scene(8, "map", cam=[(8, RAJ), ((8, 0, 0.5), KOTA_V), (9, KOTA_V)], items=[
        line(8, EXPRESSWAY, YELLOW, 7, 0.01),
        dot(8, "KOTA", *KOTA, WHITE, -50, 30, until=(8, 2)),
        dot((8, 0, 0.3), "MUKUNDRA HILLS TIGER RESERVE", *MUKUNDRA, GREEN, 60, 32, ring=True, until=(8, 2)),
        photo_item([(8, 1)], SIGN, P((1560, 560), (820, 1250)), P((330, 440), (300, 400)), label="REAL PHOTO", label_col=WHITE),
        big(8, "Tiger Reserve ke {c}NEECHE", "top", 74),
        custom((8, 2), tunnel),
        big((8, 2), "{y}4.9 km · 8-LANE TUNNEL", "top", 74),
        pill((8, 2, 0.4), "2 tubes × 4 lanes", "top2", 46, WHITE),
        pill((8, 2, 0.6), "July 2026: pehli tube khuli", P((960, 900), (540, 1500)), 44, GREEN, until=10),
        big(9, "{g}JULY 2026:{/} pehli tube traffic ke liye khuli", "top", 58),
    ], src="Map: Natural Earth · tunnel: IANS / NHAI (first tube opened 27 Jul 2026) · Photo: Varnika Trivedi, CC BY 4.0"),
    # 10–11 — the whole expressway (long)
    scene(10, "map", cam=[(10, EXPRESSWAY_V), (11, EXPRESSWAY_V)], items=[
        line(10, EXPRESSWAY, YELLOW, 8, 2.0),
        dot(10, "DELHI", *DELHI, WHITE, 0, 32),
        dot((10, 0, 0.6), "MUMBAI", *MUMBAI, WHITE, 0, 32),
        count((10, 0, 0.3), 1386, "~{:,.0f} km", P((560, 560), (540, 1500)), 84),
        big(11, "Haryana · Rajasthan · MP · Gujarat · Maharashtra", "top", 50),
    ], src=MAP_SRC + " · length: NHAI"),
    # 12 — walls and sound barriers (long)
    scene(12, ("color",), items=[
        custom(0.0, world3d(12, SOUND, after=labels_sound)),
        big(12, "Oonchi deewarein + {c}sound barrier", "top", 66),
    ], src="3D illustration"),
    # 13 — recap (long)
    scene(13, "map", dim=120, cam=[(0.0, RANTH), (1.0, RANTH)], items=[
        big(13, "{y}YAAD RAKHO!", "top", 96),
        recap(13, [((13, 1), "Ranthambore", "Delhi–Mumbai Expressway", GREEN), ((13, 2), "5 × 500 m", "wildlife overpass", ORANGE),
                   ((13, 2, 0.5), "1.2 km", "underpass · sabse lamba", CYAN), ((13, 3), "Mukundra", "8-lane tunnel · 4.9 km", YELLOW)]),
    ], src="Sources: NHAI · IANS"),
    # 14–18 — exam question (answer only in the long cut) + end card
    scene(14, "map", cam=[(0.0, RAJ), (1.0, RAJ)], items=[
        dot(14, "Ranthambore", *RANTHAMBORE, GREEN, 50, 30),
        dot(14, "Mukundra Hills", *MUKUNDRA, GREEN, 50, 30),
        dot(16, "Sariska", *SARISKA, GREEN, 50, 30),
        quiz(14, "Mukundra Hills, Rajasthan ka", "kaunsa TIGER RESERVE hai?", ("Pehla", "Doosra", "Teesra", "Chautha"), 2,
             reveal=16, answer_text="C) TEESRA (2013)"),
    ], src="Map: Natural Earth (India's official view) · Source: NTCA"),
]
