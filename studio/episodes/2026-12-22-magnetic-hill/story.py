"""Magnetic Hill, Ladakh — gravity hill myth-buster. Voice parvati_excited. 20 Dec 2026.
3D = Blender/Cycles (blender_magnetic.py, cameras + terrain in mh_cams.py), rendered on GitHub, labelled
"3D illustration" (slope exaggerated). Real photos: Wikimedia Commons (CC BY-SA), credited on screen.
Quiz answer (B) Sindhu is never said or shown before the reveal (no river in any shot or label)."""
import math
from PIL import Image, ImageDraw
from scenes import *          # noqa: F401,F403
import scenes as S
import mh_cams as G

MAGHILL, LEH = (77.33, 34.17), (77.58, 34.16)
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(72.0, 82.0, 30.5, 37.5)]
END_CREDIT = ("Incredible India (Ministry of Tourism) · Leh district administration · Bressan, Garlaschelli & Barracano, "
              "Psychological Science (2003) · Map: Natural Earth (India's official view) · Photos: Yuvraj Anand, "
              "Debashritaiitmandi, Fulvio Spada (Wikimedia Commons, CC BY-SA)")
V3D = "3D illustration (dhalaan bada karke dikhaya) · Incredible India: optical illusion"
LEAD = 0.25
QUIZ = ("Chenab", "Sindhu", "Jhelum", "Shyok")
CYANS = (120, 230, 255)


def P(w, t):
    return {"w": w, "t": t}


INDIA = P(V(80.0, 23.0, 40, 88, 0), V(80.0, 23.5, 30, 88, 0))
LADAKH = P(V(77.6, 34.0, 6.5, 62, 0), V(77.6, 34.0, 4.2, 62, 0))
CLOSE = P(V(77.45, 34.16, 1.6, 55, 0), V(77.45, 34.15, 1.0, 55, 0))


# ── helpers ─────────────────────────────────────────────────────────────
def shot_t(anchor, sec, t):
    a = S.T(anchor)
    return None if a is None else t - a + sec


def scr(shot, anchor, sec, t, P3):
    tt = shot_t(anchor, sec, t)
    if tt is None:
        return None
    tt = max(0.0, min(tt, G.SHOTS[shot][0]))
    return G.project(shot, tt, P3, W, H)


def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5, dur=6.0, credit=None, grade=0.0):
    def fn(img, t, k, t0):
        im = S.photo(name)
        q = min(1.0, max(0.0, (t - t0) / dur))
        z = lerp(z0, z1, q)
        sc = max(W / im.width, H / im.height) * z
        cw, ch = W / sc, H / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        if grade:
            g = pic.convert("L").convert("RGBA")
            pic = Image.blend(pic, g, grade)
        if k < 1:
            pic.putalpha(int(255 * k))
        img.alpha_composite(pic)
        img.alpha_composite(S.shade_band(True, 320 if WIDE else 720, 150))
        img.alpha_composite(S.vignette())
        if credit:
            x, y = (W / 2, H - 120) if WIDE else (W / 2, 1640)
            pill_xy(img, credit, 30 if WIDE else 32, WHITE, x, y, k)
            sp = rich_sprite(S.cred_text(name), 18, 650, 4)
            put(img, sp, x, y + 48, 0.9 * k, min(1, (W - 120) / sp.width))
    return fn


def lab3(shot, anchor, sec, p3, text, col, dy=-46, size=None, ref=None, until=None):
    """pill pinned to a 3D point (p3: tuple or fn(tt) → tuple) — follows the Blender camera"""
    def fn(img, t, k, t0):
        r = S.T(ref) if ref is not None else t0
        if r is None:
            return
        kk = ramp(t, r, r + 0.3)
        u = S.T(until) if until is not None else None
        if u is not None:
            kk *= 1 - ramp(t, u - 0.3, u)
        tt = shot_t(anchor, sec, t)
        if kk <= 0 or tt is None:
            return
        tt = max(0.0, min(tt, G.SHOTS[shot][0]))
        pt = p3(tt) if callable(p3) else p3
        pr = G.project(shot, tt, pt, W, H)
        if pr and -60 < pr[1] < H + 60 and -200 < pr[0] < W + 200:
            x = min(max(pr[0], 230), W - 230)
            pill_xy(img, text, size or (32 if WIDE else 38), col, x, pr[1] + dy, kk)
    return custom(ref if ref is not None else 0.0, fn)


def engine_off(img, t, k, t0):
    """hook: dashboard badge — ENGINE OFF · GEAR N"""
    if k <= 0:
        return
    x, y = (W * 0.5, H - 150) if WIDE else (W / 2, 1560)
    blink = 0.65 + 0.35 * (math.sin(t * 9) > 0)
    w_, h_ = (560, 96) if WIDE else (620, 108)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x - w_ / 2, y - h_ / 2, x + w_ / 2, y + h_ / 2), 22, fill=(8, 12, 22, int(215 * k)),
                        outline=(255, 255, 255, int(120 * k)), width=3)
    r = 16
    cx = x - w_ / 2 + 40
    d.ellipse((cx - r, y - r, cx + r, y + r), fill=(255, 60, 50, int(255 * k * blink)))
    put(img, rich_sprite("{r}ENGINE OFF{/}  ·  GEAR {y}N", 40 if WIDE else 44, 800, 5), x + 34, y, k)


def chevrons(shot, anchor, sec, y0off, y1off, col=YELLOW, up=True):
    """animated arrows painted along the road ahead of the car (the way it looks like it's going)"""
    def fn(img, t, k, t0):
        tt = shot_t(anchor, sec, t)
        if tt is None or k <= 0:
            return
        tt = max(0.0, min(tt, G.SHOTS[shot][0]))
        cy = G.car_y(shot, tt)
        d = ImageDraw.Draw(img)
        ph = (t * 1.4) % 1.0
        for i in range(6):
            yy = cy + y0off + (i + ph) * (y1off - y0off) / 6
            a = G.project(shot, tt, G.road_pt(yy, G.CAR_LANE, 0.05), W, H)
            b = G.project(shot, tt, G.road_pt(yy + 2.2, G.CAR_LANE, 0.05), W, H)
            l_ = G.project(shot, tt, G.road_pt(yy, G.CAR_LANE - 1.2, 0.05), W, H)
            r_ = G.project(shot, tt, G.road_pt(yy, G.CAR_LANE + 1.2, 0.05), W, H)
            if not (a and b and l_ and r_):
                continue
            fade = k * min(1.0, (i + ph) / 1.2) * min(1.0, (6 - i - ph) / 1.5)
            d.line((l_, b, r_), fill=col + (int(235 * fade),), width=9, joint="curve")
    return fn


def slope_lines(anchor, sec, ref):
    """reveal: cyan = level line (car's start height), yellow = the road itself → it drops below the level"""
    def fn(img, t, k, t0):
        a = S.T(ref); tt = shot_t(anchor, sec, t)
        if a is None or tt is None:
            return
        tt = max(0.0, min(tt, G.SHOTS["mh_reveal"][0]))
        kk = ease_out(ramp(t, a, a + 0.9))
        if kk <= 0:
            return
        y_start = G.car_y("mh_reveal", 0.0)
        zl = G.road_z(y_start) + 1.0
        ys = [G.REVEAL_Y - 30 + 2 * i for i in range(31)]
        road = [G.project("mh_reveal", tt, G.road_pt(y, G.CAR_LANE, 1.0), W, H) for y in ys]
        road = [p for p in road if p]
        n = max(2, int(len(road) * kk))
        d = ImageDraw.Draw(img)
        if len(road) >= 2:
            d.line(road[:n], fill=YELLOW + (255,), width=9 if WIDE else 10, joint="curve")
            ex, ey = road[n - 1]
            d.polygon([(ex + 6, ey + 22), (ex - 16, ey - 6), (ex + 24, ey - 10)], fill=YELLOW + (255,))
        # the drop, measured at the right end
        yR = G.REVEAL_Y + 26
        pl = G.project("mh_reveal", tt, (G.road_x(yR), yR, zl), W, H)
        pr = G.project("mh_reveal", tt, G.road_pt(yR, G.CAR_LANE, 1.0), W, H)
        q = ramp(t, a + 0.9, a + 1.5)
        if pl and pr and q > 0:
            x = pl[0]
            d.line((x, pl[1], x, pl[1] + (pr[1] - pl[1]) * q), fill=WHITE + (230,), width=5)
            pill_xy(img, "NEECHE", 30 if WIDE else 36, YELLOW, min(x, W - 200), pr[1] + 52, q)
        if pl:
            pill_xy(img, "LEVEL (seedhi line)", 28 if WIDE else 32, CYANS, max(min(pl[0] - 260, W - 260), 260),
                    pl[1] - 46, kk)
    return fn


def true_horizon(anchor, sec, ref, until=None):
    """horizon shot: the camera's own eye level = the real horizon line, drawn dashed across the mountains"""
    def fn(img, t, k, t0):
        a = S.T(ref); tt = shot_t(anchor, sec, t)
        if a is None or tt is None:
            return
        tt = max(0.0, min(tt, G.SHOTS["mh_horizon"][0]))
        kk = ease_out(ramp(t, a, a + 0.6))
        u = S.T(until) if until is not None else None
        if u is not None:
            kk *= 1 - ramp(t, u - 0.3, u)
        if kk <= 0:
            return
        pos, tgt = G.cam_at("mh_horizon", tt, not WIDE)
        f = [tgt[i] - pos[i] for i in range(3)]
        n = math.hypot(f[0], f[1]) or 1.0
        fx, fy = f[0] / n, f[1] / n
        far = 5000.0
        c = (pos[0] + fx * far, pos[1] + fy * far, pos[2])
        l_ = (c[0] - fy * far * 2, c[1] + fx * far * 2, pos[2])
        r_ = (c[0] + fy * far * 2, c[1] - fx * far * 2, pos[2])
        pl = G.project("mh_horizon", tt, l_, W, H) or (0, H / 2)
        pr = G.project("mh_horizon", tt, r_, W, H) or (W, H / 2)
        d = ImageDraw.Draw(img)
        x0, x1 = -40, W + 40
        def yat(x):
            return pl[1] + (pr[1] - pl[1]) * (x - pl[0]) / ((pr[0] - pl[0]) or 1)
        span = (x1 - x0) * kk
        x = x0
        while x < x0 + span:
            d.line((x, yat(x), min(x + 34, x0 + span), yat(min(x + 34, x0 + span))), fill=CYANS + (240,), width=6)
            x += 58
        pill_xy(img, "ASLI HORIZON (pahaadon ke peeche)", 30 if WIDE else 32, CYANS, W / 2, yat(W / 2) - 48, kk)
    return fn


def fake_slopes(anchor, sec, ref):
    """horizon shot (line 8): arrows along the hillsides that climb ahead — the eye takes them as 'level'"""
    def fn(img, t, k, t0):
        a = S.T(ref); tt = shot_t(anchor, sec, t)
        if a is None or tt is None:
            return
        tt = max(0.0, min(tt, G.SHOTS["mh_horizon"][0]))
        kk = ease_out(ramp(t, a, a + 0.8))
        if kk <= 0:
            return
        import numpy as np
        d = ImageDraw.Draw(img)
        cy = G.car_y("mh_horizon", tt)
        for side in (-1, 1):
            pts = []
            for i in range(14):
                y = cy - 40 + i * 16
                x = G.road_x(y) + side * 70
                z = float(G.terrain_h(np.array([x]), np.array([y]))[0]) + 2
                p = G.project("mh_horizon", tt, (x, y, z), W, H)
                if p:
                    pts.append(p)
            m = max(2, int(len(pts) * kk))
            if len(pts) >= 2:
                d.line(pts[:m], fill=ORANGE + (235,), width=8, joint="curve")
                ex, ey = pts[m - 1]; px_, py_ = pts[m - 2]
                ang = math.atan2(ey - py_, ex - px_)
                tip = [(ex + 24 * math.cos(ang), ey + 24 * math.sin(ang)),
                       (ex + 18 * math.cos(ang + 2.4), ey + 18 * math.sin(ang + 2.4)),
                       (ex + 18 * math.cos(ang - 2.4), ey + 18 * math.sin(ang - 2.4))]
                d.polygon(tip, fill=ORANGE + (255,))
    return fn


def lab_level(img, t, k, t0):
    """lab (line 10): 'dikhta hai' ↑ vs 'asli' ↓ — two arrows side by side"""
    q1 = ease_out(ramp(t, t0, t0 + 0.6)); q2 = ease_out(ramp(t, t0 + 0.9, t0 + 1.5))
    x, y = (W * 0.78, H * 0.62) if WIDE else (W / 2, 1320)
    for dx, q, txt, col, up in ((-120, q1, "DIKHTA HAI", ORANGE, True), (120, q2, "ASLI", CYANS, False)):
        if q <= 0:
            continue
        d = ImageDraw.Draw(img)
        cx = x + dx * (1.0 if WIDE else 1.3)
        L = 110
        a0, a1 = (y + L / 2, y - L / 2) if up else (y - L / 2, y + L / 2)
        d.line((cx, a0, cx, a0 + (a1 - a0) * q), fill=col + (255,), width=14)
        if q > 0.9:
            s = -1 if up else 1
            d.polygon([(cx, a1 + s * 26), (cx - 26, a1 - s * 4), (cx + 26, a1 - s * 4)], fill=col + (255,))
        pill_xy(img, txt, 28 if WIDE else 32, col, cx, y + L / 2 + 52, q)


def jet_overlay(img, t, k, t0):
    """line 4 (long): an airliner crossing high above the hill with a contrail, climbing (the story), '?' tag"""
    q = min(1.0, max(0.0, (t - t0) / 5.5))
    x = lerp(-160, W + 160, q)
    y = lerp(H * (0.30 if WIDE else 0.27), H * (0.20 if WIDE else 0.21), q)
    s = 1.0 if WIDE else 1.1
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ang = math.atan2(-(H * 0.10 if WIDE else H * 0.06), W)
    ca, sa = math.cos(ang), math.sin(ang)
    def R(px, py):
        return (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)
    # contrail behind (two fading lines)
    for off in (-14, 14):
        for i in range(40):
            a0 = 1 - i / 40
            p0, p1 = R(-70 - i * 16, off * 0.4), R(-70 - (i + 1) * 16, off * 0.4)
            d.line((p0, p1), fill=(255, 255, 255, int(200 * a0 * k)), width=max(2, int(7 * a0 * s)))
    body = [R(-70, -6), R(60, -7), R(82, 0), R(60, 7), R(-70, 6)]
    wing = [R(-5, 0), R(-28, -58), R(-40, -58), R(-25, 0), R(-40, 58), R(-28, 58)]
    tail = [R(-58, 0), R(-74, -24), R(-82, -24), R(-72, 0), R(-82, 24), R(-74, 24)]
    for poly, col in ((wing, (205, 212, 224)), (tail, (205, 212, 224)), (body, (238, 242, 248))):
        d.polygon(poly, fill=col + (int(255 * k),))
    img.alpha_composite(lay)
    pill_xy(img, "UPAR udte hain?", 30 if WIDE else 34, WHITE, min(max(x, 220), W - 220), y + 70, k * min(1, q * 4))


def world_list(img, t, k, t0):
    rows = [("USA", "Gravity Hill, Pennsylvania"), ("SCOTLAND", "Electric Brae"), ("ITALY", "Ariccia"),
            ("INDIA", "Magnetic Hill, Ladakh")]
    x0, y0 = (W * 0.62, H * 0.32) if WIDE else (W / 2, 760)
    for i, (a, b) in enumerate(rows):
        q = ease_out(ramp(t, t0 + 0.55 * i, t0 + 0.55 * i + 0.5))
        if q <= 0:
            continue
        col = YELLOW if a == "INDIA" else WHITE
        y = y0 + i * (110 if WIDE else 128)
        pill_xy(img, f"{a} · {b}", 34 if WIDE else 38, col, x0 if WIDE else W / 2, y, q)


HOOK = ("blender", "mh_hook", 1, LEAD)

SCENES = [
    # 1 — hook: engine off, the SUV rolls away "up" the road
    scene(1, HOOK, items=[
        big(1, "Is pahaad par gaadi|apne aap {y}UPAR{/} chadhti hai…", "top", 76 if WIDE else 82, until=(1, 1)),
        big((1, 1), "{o}ENGINE BAND{/} karke!", "top", 96),
        custom(0.0, engine_off),
        custom((1, 0, 0.6), chevrons("mh_hook", 1, LEAD, 8.0, 40.0)),
    ], src="3D illustration"),
    # 2 — where: India map → Ladakh, then the real road near Magnetic Hill
    scene(2, "map", cam=[(2, INDIA), ((2, 0, 0.9), LADAKH), ((2, 2), CLOSE), (("end", 2), CLOSE)], items=[
        big(2, "{y}MAGNETIC HILL{/}, Ladakh", "top", 80),
        dot((2, 0, 1.2), "Leh", *LEH, WHITE, size=30),
        dot((2, 0, 0.9), "Magnetic Hill", *MAGHILL, YELLOW, pin=True, size=32),
        line((2, 1), [LEH, (77.46, 34.19), MAGHILL], ORANGE, 7, dash=14),
        pill((2, 1), "Leh se ~30 km · Leh–Kargil highway", "bottom", 40, YELLOW),
        custom((2, 3), full_photo("mh_highway.jpg", 1.0, 1.1, 0.5, 0.62, 3.0,
                                  credit="REAL PHOTO · Magnetic Hill ke paas")),
    ], src="Map: India's official boundary · Leh district admin (~30 km) · location approx."),
    # 3–4 — the myth: a giant magnet in the hill pulls cars (and planes fly higher?)
    scene(3, ("blender", "mh_myth", 3, LEAD), items=[
        big(3, "Log kehte hain: pahaad mein|{r}CHUMBAK{/} hai!", "top", 80, until=4),
        lab3("mh_myth", 3, LEAD, lambda tt: G.car_pos("mh_myth", tt), "GAADI", WHITE, -40, ref=(3, 1)),
        stamp((3, 2), "MYTH?", RED, P((1520, 560), (540, 1380)), 460, 150, until=4),
        big(4, "Kahani: {c}HAWAI JAHAZ{/} bhi|upar udte hain?", "top", 74),
        custom((4, 0, 0.2), jet_overlay),
        pill((4, 2), "sirf ek kahani — sach aage!", "bottom", 38, WHITE),
    ], src="3D illustration (myth dikhaya gaya hai)"),
    # 5 — busted, on the real road
    scene(5, ("photo", "mh_road.jpg"), items=[
        custom(5, full_photo("mh_road.jpg", 1.02, 1.12, 0.5, 0.55, 3.0, credit="REAL PHOTO · Magnetic Hill, Ladakh",
                             grade=0.0)),
        big(5, "Sach: {r}KOI CHUMBAK NAHI!", "top", 88),
        stamp((5, 1), "MYTH BUSTED", RED, "center", 700, 170),
    ], src="Incredible India (Ministry of Tourism): optical illusion"),
    # 6 — reveal: side view, the road really goes DOWN
    scene(6, ("blender", "mh_reveal", 6, 0.1), items=[
        big(6, "Asli dhalaan: {y}NEECHE{/} ki taraf!", "top", 80, until=(6, 2)),
        custom((6, 0, 2.4), slope_lines(6, 0.1, (6, 0, 2.4))),
        big((6, 2), "Gaadi {y}NEECHE{/} hi ludhakti hai…|bas {o}UPAR{/} jaati dikhti hai!", "top", 70),
        pill(6, "3D illustration · dhalaan bada karke dikhaya", "bottom2", 28, WHITE),
    ], src=V3D),
    # 7–8 — why: the mountains hide the real horizon; the slopes around fool the eye
    scene(7, ("blender", "mh_horizon", 7, LEAD), items=[
        big(7, "Wajah: {c}HORIZON{/} chhup jaata hai!", "top", 78, until=8),
        custom((7, 0, 0.5), true_horizon(7, LEAD, (7, 0, 0.5), until=[8, ("end", 7)])),
        big(8, "Aas-paas ki dhalaanein =|aankhon ka {o}DHOKHA", "top", 76),
        custom((8, 1), fake_slopes(7, LEAD, (8, 1))),
        pill((8, 2), "halki utraai bhi chadhaai jaisi!", "bottom", 38, YELLOW),
    ], src="Psychological Science (2003): hidden / false horizon → slope misjudged · 3D illustration"),
    # 9–10 — the proof: lab models (2003, Padova & Pavia)
    scene(9, ("blender", "mh_lab", 10, 5.3), items=[      # anchored on line 10 (in both cuts): line 9 plays the first 5 s
        big(9, "{c}ITALY{/} ke scientists, lab mein!", "top", 78, until=10),
        panel((9, 1), "2003 STUDY", [((9, 1), "Univ. of Padova + Pavia", YELLOW),
                                     ((9, 2), "sadkon ke chhote MODEL", ORANGE)], P((1560, 600), (540, 1380)), 560,
              until=10),
        big(10, "Asli dhalaan = dikhne wali ki {y}ULTI!", "top", 76),
        custom((10, 0, 0.4), lab_level),
    ], src="Bressan, Garlaschelli & Barracano, Psychological Science (2003) · 3D illustration of a lab model"),
    # 11 (long) — gravity hills around the world
    scene(11, ("photo", "mh_valley.jpg"), items=[
        custom(11, full_photo("mh_valley.jpg", 1.0, 1.08, 0.5, 0.5, 7.5, credit="REAL PHOTO · Magnetic Hill, Ladakh")),
        big(11, "Duniya bhar mein {y}GRAVITY HILLS", "top", 76),
        custom((11, 1), world_list),
    ], src="Gravity hills are found in many countries · photo: Wikimedia Commons"),
    # 12/13 — exam question (answer only in the long video)
    scene(12 if WIDE else 13, ("color",), items=[
        quiz(12, "Leh shahar kis nadi ki", "ghaati mein basa hai?", QUIZ, 1, reveal=15, answer_text="B) Sindhu"),
        quiz(13, "Leh shahar kis nadi ki", "ghaati mein basa hai?", QUIZ, 1),
    ], src="Source: NCERT Geography · Survey of India"),
]
