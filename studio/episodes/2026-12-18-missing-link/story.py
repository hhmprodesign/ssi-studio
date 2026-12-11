"""Mumbai–Pune Expressway "Missing Link" (11 Dec 2026): world's widest road tunnel (Guinness, 22.33 m) under the
Lonavala Lake plateau + India's tallest road cable-stayed bridge over Tiger Valley. Parvati voice at 1.1×.
3D = Blender/Cycles shots (blender_missinglink.py, cameras + geometry in ml_cams.py), rendered on GitHub, labelled
"3D illustration". Map: India → Maharashtra → the ghat; old ghat road vs the new link (schematic)."""
import math
from PIL import Image, ImageDraw, ImageFilter
import scenes as S
from scenes import *          # noqa: F401,F403
import ml_cams as G

HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(71.0, 77.0, 16.0, 21.5), (72.6, 74.2, 18.2, 19.4)]
MUMBAI, PUNE = (72.88, 19.08), (73.86, 18.52)
KHOPOLI, KHANDALA, LONAVALA, KUSGAON = (73.330, 18.790), (73.375, 18.762), (73.407, 18.752), (73.435, 18.742)
LAKE = (73.392, 18.768)
EXPRESSWAY = [MUMBAI, (73.05, 19.02), (73.12, 18.98), (73.22, 18.88), (73.28, 18.83), KHOPOLI]
EXPRESSWAY_E = [KUSGAON, (73.52, 18.70), (73.62, 18.67), (73.73, 18.65), PUNE]
OLD_GHAT = [KHOPOLI, (73.345, 18.775), (73.358, 18.778), (73.368, 18.766), KHANDALA, (73.39, 18.757), LONAVALA, KUSGAON]
NEW_LINK = [KHOPOLI, (73.36, 18.785), (73.385, 18.772), (73.405, 18.762), (73.42, 18.752), KUSGAON]
END_CREDIT = ("MSRDC · Guinness World Records · Map: Natural Earth (India's official view), route schematic · "
              "3D illustration · Photos: Wikimedia Commons (DesiBoy101, CC BY 4.0; Gayatri Priyadarshini, CC BY-SA 4.0)")
MAP_SRC = "Map: India's official boundary (Natural Earth) · route: schematic"
V3D = "3D illustration · tunnel 22.33 m wide: Guinness World Records"
LEAD = 0.25


def P(w, t):
    return {"w": w, "t": t}


def _st(line, t):
    a = S.T(line)
    return None if a is None else t - a + LEAD


def _pin(shot, line, t, P3):
    tt = _st(line, t)
    if tt is None:
        return None
    return G.project(shot, max(0.0, min(tt, G.SHOTS[shot][0])), P3, W, H)


def _clampx(x, m=300):
    return min(max(x, m), W - m)


def label3d(shot, line, ref, P3, text, col, dy=-60, size=None, until_t=None):
    def fn(img, t, k, t0):
        r = S.T(ref)
        if r is None:
            return
        kk = ramp(t, r, r + 0.35)
        if until_t is not None:
            kk *= 1 - ramp(_st(line, t) or 0, until_t, until_t + 0.4)
        pr = _pin(shot, line, t, P3)
        if kk > 0 and pr and -50 < pr[1] < H + 50:
            yy = max(pr[1] + dy, 240 if WIDE else 560)
            pill_xy(img, text, size or (40 if WIDE else 44), col, _clampx(pr[0]), yy, kk)
    return fn


def real_card(photo, ref, until, tag, pos_w, pos_t, size_w, size_t, slide=1):
    """a REAL PHOTO card (Wikimedia, credited) that slides in over the 3D / map and out again"""
    def fn(img, t, k, t0):
        a, b = S.T(ref), S.T(until)
        if a is None:
            return
        b = b if b is not None else a + 99
        kin = ease_out(ramp(t, a, a + 0.4)); kout = 1 - ramp(t, b - 0.3, b)
        kk = kin * kout
        if kk <= 0:
            return
        cw, ch = size_w if WIDE else size_t
        x, y = pos_w if WIDE else pos_t
        z = 1.0 + 0.05 * min(1.0, (t - a) / 4.0)
        x += slide * (1 - kin) * (W * 0.6)
        put(img, S.photo_card(photo, cw, ch, z), x, y, kk)
        sp_t = rich_sprite(tag, 26, 800, 4)
        pill_xy(img, tag, 26, YELLOW, x - cw / 2 + min(cw / 2, sp_t.width / 2 + 30), y - ch / 2 + 6, kk)
        cr = S.cred_text(photo)
        if cr:
            sp = rich_sprite(cr, 15, 650, 4)
            put(img, sp, x, y + ch / 2 + 24, 0.9 * kk, min(1, (cw + 20) / sp.width))
    return fn


def xray_line(img, t, k, t0):
    """the bore drawn as a glowing dashed line from the portal back under the lake ("x-ray"), during the hook"""
    tt = _st(1, t)
    if tt is None:
        return
    a = ramp(tt, 0.5, 1.2) * (1 - ramp(tt, 3.3, 3.8))
    if a <= 0:
        return
    shot_t = min(tt, G.SHOTS["ml_hook"][0])
    grow = ease(ramp(tt, 0.5, 1.8))
    xs = [G.PORTAL_X - i * 12.0 for i in range(int(780 * grow / 12.0) + 1)]
    pts = [G.project("ml_hook", shot_t, (x, 0.0, 6.0), W, H) for x in xs]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        if p and q and i % 2 == 0:
            d.line((p[0], p[1], q[0], q[1]), fill=YELLOW + (int(235 * a),), width=10)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(lay)


def width_arrow(img, t, k, t0):
    """22.33 m dimension line drawn across the bore, 70 m ahead of the camera"""
    r = S.T((4, 0, 0.3))
    if r is None:
        return
    kk = ramp(t, r, r + 0.4)
    if kk <= 0:
        return
    tt = _st(4, t)
    pos, _ = G.cam_at("ml_inside", min(tt, G.SHOTS["ml_inside"][0]))
    xa = pos[0] + 70
    a = G.project("ml_inside", min(tt, G.SHOTS["ml_inside"][0]), (xa, -G.TUN_HALF, 7.0), W, H)
    b = G.project("ml_inside", min(tt, G.SHOTS["ml_inside"][0]), (xa, G.TUN_HALF, 7.0), W, H)
    if not a or not b:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    grow = ease(ramp(t, r, r + 0.6))
    cx = (a[0] + b[0]) / 2
    ax, bx = cx + (a[0] - cx) * grow, cx + (b[0] - cx) * grow
    y = (a[1] + b[1]) / 2
    col = YELLOW + (int(255 * kk),)
    d.line((ax, y, bx, y), fill=col, width=8)
    for x_, s in ((ax, 1), (bx, -1)):
        d.polygon([(x_, y), (x_ + 28 * s, y - 16), (x_ + 28 * s, y + 16)], fill=col)
        d.line((x_, y - 40, x_, y + 40), fill=col, width=6)
    img.alpha_composite(lay)
    pill_xy(img, "22.33 m", 58 if not WIDE else 52, YELLOW, cx, y + 70, kk)


INDIA = P(V(79.0, 21.5, 30, 70, 0), V(79.0, 21.5, 22, 70, 0))
MAHA = P(V(75.5, 19.2, 9.0, 62, -8), V(74.2, 19.0, 6.0, 62, -8))
GHAT = P(V(73.40, 18.80, 1.3, 55, -10), V(73.38, 18.78, 0.9, 55, -10))
CLOSE = P(V(73.39, 18.775, 0.75, 55, -10), V(73.39, 18.775, 0.62, 55, -10))

SCENES = [
    # 1 — hook: golden-hour drone from Tiger Valley: Lonavala Lake on the plateau, the portal below; x-ray line = the bore
    scene(1, ("blender", "ml_hook", 1, LEAD), items=[
        *([big(1, "Duniya ki sabse {y}CHAUDI SURANG", "top", 74),
           pill((1, 1), "LONAVALA LAKE ke NEECHE se!", "top2", 50, CYAN)] if WIDE else
          [big(1, "Duniya ki sabse", P((0, 0), (540, 360)), 70),
           big(1, "{y}CHAUDI SURANG!", P((0, 0), (540, 470)), 112),
           pill((1, 1), "LONAVALA LAKE ke NEECHE se!", P((0, 0), (540, 590)), 50, CYAN)]),
        custom(1, xray_line),
        custom(1, label3d("ml_hook", 1, 1, (-690, 0, G.LAKE_Z + 2), "LONAVALA LAKE", CYAN, -60, until_t=1.6)),
        custom((1, 1), label3d("ml_hook", 1, (1, 1), (G.PORTAL_X, 0, 22), "SURANG", YELLOW, -40)),
    ], src="3D illustration · Mumbai–Pune Expressway Missing Link"),
    # 2–3 — map: India → Maharashtra → the ghat; old ghat road (red) vs the new link (yellow)
    scene(2, "map", cam=[(2, INDIA), ((2, 0, 0.9), MAHA), ((2, 1, 0.3), GHAT), ((2, 1, 2.4), CLOSE)], items=[
        fill((2, 0, 0.3), "Maharashtra", ORANGE, "MAHARASHTRA", until=(2, 1, 0.3)),
        line(2, EXPRESSWAY, WHITE, 6, 0.8),
        line(2, EXPRESSWAY_E, WHITE, 6, 0.8),
        dot((2, 0, 0.8), "MUMBAI", *MUMBAI, WHITE, -50, 30, until=(2, 1, 1.4)),
        dot((2, 0, 0.8), "PUNE", *PUNE, WHITE, -50, 30, until=(2, 1, 1.4)),
        line((2, 1, 0.8), OLD_GHAT, RED, 8, 0.9, dash=14),
        dot((2, 1, 1.0), "Khandala Ghat (purana)", *KHANDALA, RED, 52, 28),
        line((2, 1, 2.0), NEW_LINK, YELLOW, 10, 1.0),
        dot((2, 1, 2.6), "MISSING LINK", 73.39, 18.778, YELLOW, -52, 30, marker=False),
        custom((2, 0, 0.15), real_card("khandala_ghat.jpg", (2, 0, 0.15), (2, 1, 0.5), "ASLI PHOTO · purana Khandala Ghat",
                                       (1480, 720), (540, 1330), (620, 465), (620, 465))),
        big(2, "Pahad ke upar nahi… {y}ANDAR se!", "top", 70),
        pill((2, 1, 2.6), "13.3 km · 8 lane · khula 1 May 2026", "top2", 40, YELLOW),
    ], src=MAP_SRC + " · MSRDC"),
    # 4–5 — inside the bore: 22.33 m
    scene(4, ("blender", "ml_inside", 4, LEAD), items=[
        custom(4, width_arrow),
        big(4, "{y}22.33 m{/} CHAUDI", "top", 84),
        stamp((4, 0, 0.55), "DUNIYA MEIN NO.1", RED, "top2", 720, 150),
        pill((4, 1), "Guinness World Record", "bottom", 46, YELLOW),
        pill(5, "Har surang: 4 lane + 1 emergency lane", "bottom", 42, WHITE),
    ], src=V3D),
    # 6 — cutaway wide: ~9 km bore under Lonavala Lake
    scene(6, ("blender", "ml_lake", 6, LEAD), items=[
        big(6, "~9 km lambi surang", "top", 76),
        custom(6, label3d("ml_lake", 6, 6, (-640, 0, G.LAKE_Z + 3), "LONAVALA LAKE", CYAN, -70)),
        custom((6, 1), label3d("ml_lake", 6, (6, 1), (-620, 0, 6), "SURANG · lake ke NEECHE", YELLOW, 90)),
        custom((6, 1, 0.6), real_card("lonavala_lake.jpg", (6, 1, 0.6), ("end", 6), "ASLI PHOTO · Lonavala Lake",
                                       (1590, 800), (310, 1500), (480, 360), (440, 330))),
    ], src="3D illustration · tunnel length ~9 km (sources: 8.87–8.92 km)"),
    # 7 — out of the portal onto the Tiger Valley bridge
    scene(7, ("blender", "ml_bridge", 7, LEAD), items=[
        big((7, 0, 0.3), "{c}TIGER VALLEY{/} BRIDGE", "top", 74),
        pill((7, 1), "650 m · cable-stayed", "top2", 46, WHITE),
        custom((7, 1, 0.8), real_card("tigervalley_real.jpg", (7, 1, 0.8), (7, 2, 1.2), "ASLI PHOTO · Tiger Valley, May 2026",
                                       (1570, 790), (300, 1170), (540, 405), (460, 345))),
        pill((7, 2), "Khambe 180 m+ ≈ 60 manzil ki building!", "bottom", 42, YELLOW),
        pill((7, 2, 0.5), "India ka SABSE OONCHA road cable-stayed bridge", "bottom2", 34, WHITE),
    ], src="3D illustration · 650 m, pylons 182 m, 240 cables: project data"),
    # 8 — cables (long only)
    scene(8, ("blender", "ml_cables", 8, LEAD), items=[
        big(8, "{y}240{/} CABLES", "top", 84),
        pill((8, 1), "240 km/h ki hawa bhi jhel sakta hai", "top2", 44, WHITE),
    ], src="3D illustration · designed for winds up to 240 km/h"),
    # 9 — benefit, on the map: 19 km of ghat → 13.3 km
    scene(9, "map", cam=[(9, CLOSE), (("end", 9), CLOSE)], items=[
        line(9, EXPRESSWAY, WHITE, 6, 0.01),
        line(9, EXPRESSWAY_E, WHITE, 6, 0.01),
        line(9, OLD_GHAT, RED, 8, 0.01, dash=14),
        line((9, 0, 0.6), NEW_LINK, YELLOW, 10, 1.0),
        dot(9, "Purana ghat", *KHANDALA, RED, 52, 28),
        dot((9, 0, 1.0), "Missing Link", 73.39, 18.778, YELLOW, -52, 28, marker=False),
        big(9, "{y}6 km{/} CHHOTA RAASTA", "top", 76),
        pill((9, 1), "25–30 minute ki bachat", "top2", 50, GREEN),
        pill(9, "Purana ghat ~19 km  →  Missing Link 13.3 km", "bottom", 36, WHITE),
    ], src=MAP_SRC + " · MSRDC"),
    # 10–13 — exam question (answer only in the long video)
    scene(10, "map", cam=[(0.0, CLOSE), (1.0, CLOSE)], items=[
        line(10, EXPRESSWAY, WHITE, 6, 0.01),
        line(10, EXPRESSWAY_E, WHITE, 6, 0.01),
        line(10, NEW_LINK, YELLOW, 10, 0.01),
        quiz(10, "Missing Link project", "kis sanstha ne banaya?", ("NHAI", "MSRDC", "MMRDA", "CIDCO"), 1,
             reveal=13, answer_text="B) MSRDC"),
        quiz(11, "Missing Link project", "kis sanstha ne banaya?", ("NHAI", "MSRDC", "MMRDA", "CIDCO"), 1),
    ], src="Source: MSRDC"),
]
