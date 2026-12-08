"""REMAKE (Short only, 7 Dec 2026) of 2026-12-08-wildlife-overpass: realistic 3D (ovp2_* shots: real sky, scanned
ground + trees, few vehicles) and more facts (12 km stretch, 1.2 km underpass, WII, July 2026 tube on screen).
3D = Blender/Cycles shots (blender_overpass.py, cameras in ovp_cams.py), rendered on GitHub, labelled "3D illustration"."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scenes as S
from scenes import *          # noqa: F401,F403
import ovp_cams as G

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
LEAD = 0.25          # seconds into a Blender shot when its line starts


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


def B(line, shot):
    return ("blender", shot, line, LEAD)


def _st(line, t):
    a = S.T(line)
    return None if a is None else t - a + LEAD


def _pin(shot, line, t, P3):
    tt = _st(line, t)
    if tt is None:
        return None
    return G.project(shot, max(0.0, min(tt, G.SHOTS[shot][0])), P3, W, H)


def labels_portal(img, t, k, a):
    """"UPAR: JUNGLE" on the land bridge, "NEECHE: 8-LANE" on the road (line 2 beats)."""
    for ref, P3, txt, col, dy in (((2, 1), (-250, 0, 6.0), "UPAR: JUNGLE", GREEN, -60),
                                 ((2, 2), (-262, 6, -9.0), "NEECHE: 8-LANE EXPRESSWAY", YELLOW, 170)):
        r = S.T(ref)
        if r is None:
            continue
        kk = ramp(t, r, r + 0.4)
        pr = _pin("ovp2_portal", 2, t, P3)
        if kk > 0 and pr:
            pill_xy(img, txt, 44 if not WIDE else 40, col, min(max(pr[0], 330), W - 330), pr[1] + dy, kk)


def labels_sound(img, t, k, a):
    r = S.T(12)
    if r is None:
        return
    kk = ramp(t, r + 0.6, r + 1.0)
    pr = _pin("ovp_sound", 12, t, (-300, 25.3, 2.0))
    if kk > 0 and pr:
        pill_xy(img, "SOUND BARRIER", 40, CYAN, min(max(pr[0], 240), W - 240), pr[1] - 70, kk)


def five_count(img, t, k, a):
    r = S.T((4, 0, 0.15))
    if r is None:
        return
    for i, (ya, yb) in enumerate(G.DECKS):
        ti = r + i * 0.5
        kk = ramp(t, ti, ti + 0.3)
        pr = _pin("ovp2_fly", 4, t, ((ya + yb) / 2, 0, 8))
        if pr:                                  # the fly clip was cropped (sky strip at the top): x 56–1024, y 200–1920
            pr = ((pr[0] - 56) * 1080 / 968, (pr[1] - 200) * 1920 / 1720)
        if kk > 0 and pr and 0 < pr[0] < W and 0 < pr[1] < H:
            pill_xy(img, str(i + 1), 56, ORANGE, pr[0], pr[1] - 50, kk)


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


INDIA = P(V(80.0, 22.0, 34, 88, 0), V(80.0, 22.0, 24, 88, 0))
RAJ = P(V(75.6, 25.4, 9.0, 70, -10), V(75.6, 25.2, 6.5, 70, -10))
RANTH = P(V(76.2, 25.8, 3.2, 62, -16), V(76.2, 25.7, 2.4, 62, -16))
KOTA_V = P(V(75.9, 25.0, 2.8, 60, -12), V(75.9, 24.95, 2.1, 60, -12))

SCENES = [
    # 1 — hook: realistic aerial, forest flowing over a land bridge, the road vanishing beneath it (3 vehicles only)
    scene(1, ("blender", "ovp2_hook", 1, LEAD), items=[
        big(1, "Ye bridge {o}INSAANO{/} ke liye", "top", 78),
        stamp((1, 0, 0.45), "NAHI BANA!", RED, "top2", 760, 160),
    ], src="3D illustration · Delhi–Mumbai Expressway, Ranthambore stretch"),
    # 2 — road level: upar jungle, neeche 8-lane expressway
    scene(2, ("blender", "ovp2_portal", 2, LEAD), items=[
        custom(2, labels_portal),
        big(2, "Ye {g}JAANWARON{/} ke liye hai!", "top", 76),
    ], src="3D illustration"),
    # 3 — map: India → Rajasthan → Ranthambore, the expressway draws itself; 12 km stretch
    scene(3, "map", cam=[(3, INDIA), ((3, 0, 0.6), RAJ), (("end", 3), RANTH)], items=[
        line(3, EXPRESSWAY, YELLOW, 7, 1.6),
        dot((3, 0, 0.5), "RANTHAMBORE TIGER RESERVE", *RANTHAMBORE, GREEN, 60, 34, ring=True),
        big(3, "{o}Rajasthan{/} · Ranthambore ke paas", "top", 66),
        pill((3, 2), "12 km ka stretch", "top2", 54, YELLOW),
    ], src=MAP_SRC + " · 12 km stretch: NHAI"),
    # 4–5 — five overpasses, 500 m each (count 1→5), then soil, grass, trees on top (one continuous fly shot)
    scene(4, ("blender", "ovp2_fly", 4, LEAD), items=[
        custom(4, five_count),
        big(4, "{o}5 OVERPASS", "top", 92, until=5),
        pill((4, 1), "har ek 500 m", "top2", 54, YELLOW, until=5),
        big(5, "Upar {g}mitti · ghaas · ped", "top", 70),
        pill((5, 0, 2.0), "taaki lage — jungle hi hai", "top2", 46, WHITE),
    ], src=V3D),
    # 6 — 1.2 km underpass (road on a long viaduct, forest continues below)
    scene(6, ("blender", "ovp2_via", 6, LEAD), items=[
        big(6, "{c}1.2 km UNDERPASS", "top", 84),
        pill((6, 2), "janwaron ke liye India ka SABSE LAMBA", "top2", 46, WHITE),
    ], src="3D illustration · 1.2 km wildlife underpass: NHAI"),
    # 7 — designed with the Wildlife Institute of India (low over a land bridge's forest)
    scene(7, ("blender", "ovp2_deck", 7, LEAD), items=[
        big(7, "Design: {g}WILDLIFE INSTITUTE", "top", 70),
        pill(7, "of India (WII) ke saath", "top2", 50, YELLOW),
    ], src="3D illustration · design: NHAI with the Wildlife Institute of India"),
    # 8 — tigers and bears seen using them (real photos of Ranthambore animals)
    scene(8, ("color",), items=[
        custom(0.0, full_photo(TIGER, 1.0, 1.10, 0.5, 0.42)),
        big(8, "Camera mein dikhe: {o}TIGER", "top", 72),
        photo_item([(8, 1)], BEAR, P((1500, 700), (540, 1240)), P((560, 380), (640, 430)), label="+ BHALU", label_col=YELLOW),
        custom(8, real_tag("REAL PHOTOS · Ranthambore animals (not on the overpass)")),
    ], src="Photos: Prasanna Subramanian (2016), Giles Laurent (2023) · Wikimedia Commons · CC BY-SA 4.0"),
    # 9 — Mukundra: map near Kota, the reserve's sign, then the drive into the tunnel; July 2026 on screen only
    scene(9, "map", cam=[(9, RAJ), ((9, 0, 0.5), KOTA_V), (10, KOTA_V)], items=[
        line(9, EXPRESSWAY, YELLOW, 7, 0.01),
        dot(9, "KOTA", *KOTA, WHITE, -50, 30, until=(9, 2)),
        dot((9, 0, 0.3), "MUKUNDRA HILLS TIGER RESERVE", *MUKUNDRA, GREEN, 60, 32, ring=True, until=(9, 2)),
        photo_item([(9, 1)], SIGN, P((1560, 560), (820, 1250)), P((330, 440), (300, 400)), label="REAL PHOTO", label_col=WHITE),
        big(9, "Tiger Reserve ke {c}NEECHE", "top", 74),
        custom((9, 2), tunnel),
        big((9, 2), "{y}4.9 km · 8-LANE TUNNEL", "top", 74),
        pill((9, 2, 0.4), "2 tubes × 4 lanes", "top2", 46, WHITE),
        pill((9, 2, 0.6), "July 2026: pehli tube khuli", P((960, 900), (540, 1500)), 50, GREEN, until=10),
    ], src="Map: Natural Earth · tunnel: IANS / NHAI (first tube opened 27 Jul 2026) · Photo: Varnika Trivedi, CC BY 4.0"),
    # 10–12 — exam question (no answer in the Short) + end card
    scene(10, "map", cam=[(0.0, RAJ), (1.0, RAJ)], items=[
        dot(10, "Ranthambore", *RANTHAMBORE, GREEN, 50, 30),
        dot(10, "Mukundra Hills", *MUKUNDRA, GREEN, 50, 30),
        quiz(10, "Mukundra Hills, Rajasthan ka", "kaunsa TIGER RESERVE hai?", ("Pehla", "Doosra", "Teesra", "Chautha"), 2),
    ], src="Map: Natural Earth (India's official view) · Source: NTCA"),
]
