"""Tropic of Cancer through India — realistic NASA globe (hook, angle, sun overhead, drift, both tropics) + map scenes
(2 halves, 8 states lighting up west → east, IST meridian, Mahi quiz). Parvati voice at 1.1×.
Short (9:16): lines 1–7, 11, 12, 15 · YouTube (16:9): lines 1–10, 13, 14.
Quiz answer (B Mahi) is never shown or said before line 13 (long only)."""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
from mapkit import ease, ramp, lerp
import scenes as S
from scenes import *          # noqa: F401,F403

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import globe as G             # noqa: E402

TROPIC = 23.436
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(66.0, 97.0, 17.0, 30.0), (70.0, 82.0, 18.5, 28.5)]
END_CREDIT = ("NCERT · Globe: NASA Blue Marble · Map: Natural Earth (India's official view)")
TRO_PTS = [(lo, TROPIC) for lo in (64.0, 70.0, 76.0, 82.0, 88.0, 94.0, 98.0)]
IST_PTS = [(82.5, 17.22), (82.5, 22.0), (82.5, 27.67)]
PINK = (255, 120, 170)


def P(w, t):
    return {"w": w, "t": t}


def ref_t(r, default=None):
    v = S.T(r)
    return default if v is None else v


INDIA = P(V(81.0, 22.5, 40, 88, 0), V(81.0, 22.5, 30, 88, 0))
BAND = P(V(80.5, 23.0, 32, 88, 0), V(81.0, 22.0, 30, 88, 0))
WEST = P(V(75.5, 23.6, 22, 88, -3), V(75.0, 22.4, 19, 88, -3))
CENTRAL = P(V(80.0, 23.6, 22, 88, 0), V(80.0, 22.4, 19, 88, 0))
EAST = P(V(85.0, 23.6, 22, 88, 2), V(85.5, 22.4, 19, 88, 2))
NE = P(V(87.5, 23.6, 22, 88, 3), V(88.5, 22.4, 19, 88, 3))
MAHI_V = P(V(77.0, 23.2, 9.5, 88, 0), V(76.5, 23.3, 9, 88, 0))


def mahi_pts():
    import shapefile
    from shapely.geometry import shape
    r = shapefile.Reader(os.path.join(S.HERE, ".cache", "naturalearth", "ne_10m_rivers_lake_centerlines"))
    i = [f[0] for f in r.fields[1:]].index("name")
    g = next(shape(s.shape.__geo_interface__) for s in r.iterShapeRecords() if s.record[i] == "Mahi")
    return list(g.simplify(0.01).coords)          # source (MP) → mouth (Gulf of Khambhat)


MAHI = mahi_pts()

# ── globe scenes ──────────────────────────────────────────────────────
GCX, GCY, GR = (W / 2, 620, 400) if WIDE else (W / 2, 1000, 440)


def globe_item(view_fn):
    """custom item: view_fn(t, t0) -> globe view (+ 'labels': [(lon, lat, text, col, size, k)])."""
    def fn(img, t, k, t0):
        v = view_fn(t, t0)
        g = G.render(W, H, v)
        if k < 1:
            g.putalpha(Image.eval(g.getchannel("A"), lambda a: int(a * k)))
        img.alpha_composite(g)
        img.alpha_composite(S.shade_band(True, 300 if WIDE else 640, 140))
        for lo, la, txt, col, size, kk in v.get("labels", []):
            if kk <= 0:
                continue
            x, y, vis = G.screen(v, lo, la)
            if vis:
                x = min(max(x, 40 + mk.MONT(size, 900).getlength(txt) / 2), W - 40 - mk.MONT(size, 900).getlength(txt) / 2)
                pill_xy(img, txt, size, col, x, y, kk * k)
    return fn


def hook_view(t, t0):
    t1 = ref_t(("end", 1), t0 + 4.0) + 0.3
    u = min(1.0, max(0.0, (t - t0) / max(t1 - t0, 0.5)))
    q = ease(min(1.0, u / 0.72))
    lon0, lat0 = lerp(-15.0, 80.0, q), lerp(8.0, 22.0, q)
    z = lerp(1.0, 1.9, ease(max(0.0, (u - 0.7) / 0.3)))
    return dict(cx=GCX, cy=lerp(GCY, H * 0.55, ease(max(0.0, (u - 0.7) / 0.3))), R=GR * z, lon0=lon0, lat0=lat0,
                sun=(lon0 - 30.0, 18.0), india=ramp(u, 0.55, 0.75),
                lines=[dict(lat=TROPIC, col=YELLOW, width=7, start=-110.0, draw=ease(ramp(u, 0.05, 0.75)))])


def angle_view(t, t0):
    u = min(1.0, max(0.0, (t - t0) / 6.0))
    lon0 = lerp(70.0, 80.0, u)
    tr1, tr2, tr3 = ref_t((2, 1), t0), ref_t((2, 2), t0), ref_t((2, 3), t0)
    arc_l = lon0 + 22.0
    k3 = ramp(t, tr3 - 0.1, tr3 + 0.4)
    labels = [(lon0 - 14, TROPIC + 3.5, "KARKA REKHA · 23°26′ N", YELLOW, 34 if WIDE else 36, ramp(t, tr1, tr1 + 0.2)),
              (lon0 - 14, -3.5, "BHOOMADHYA REKHA · 0°", WHITE, 32 if WIDE else 34, ramp(t, tr2, tr2 + 0.2)),
              (arc_l + 3, TROPIC / 2, "~23½°", CYAN, 46 if WIDE else 50, k3)]
    return dict(cx=GCX, cy=GCY, R=GR, lon0=lon0, lat0=10.0, sun=None, india=0.8,
                lines=[dict(lat=TROPIC, col=YELLOW, width=7),
                       dict(lat=0.0, col=WHITE, width=5, dash=True, a=ramp(t, tr2 - 0.1, tr2 + 0.3)),
                       dict(pts=[(arc_l, la) for la in [x * 0.5 for x in range(0, 48)]], col=CYAN, width=6,
                            draw=ease(ramp(t, tr3 - 0.1, tr3 + 0.7)), a=k3)],
                labels=labels)


SUN_CX = (W * 0.32, 600, 360) if WIDE else (W / 2, 900, 400)


def sun_view(t, t0):
    u = min(1.0, max(0.0, (t - t0) / 6.0))
    cx, cy, R = SUN_CX
    return dict(cx=cx, cy=cy, R=R, lon0=lerp(74.0, 84.0, u), lat0=16.0, sun=(80.0, TROPIC), india=0.7,
                glow=[dict(lon=80.0, lat=TROPIC, col=(255, 236, 190), r=6.0, a=0.55 + 0.15 * math.sin(t * 4))],
                lines=[dict(lat=TROPIC, col=YELLOW, width=6)])


def sun_beam(img, t, k, t0):
    v = sun_view(t, t0)
    x, y, vis = G.screen(v, 80.0, TROPIC)
    if not vis:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    top = (x + (0 if not WIDE else 60), 0)
    d.polygon([(top[0] - 160, 0), (top[0] + 160, 0), (x + 16, y), (x - 16, y)], fill=(255, 230, 160, int(70 * k)))
    d.ellipse((top[0] - 70, -70, top[0] + 70, 70), fill=(255, 240, 200, int(230 * k)))
    lay = lay.filter(ImageFilter.GaussianBlur(18))
    img.alpha_composite(lay)


def shadow_card(img, t, k, t0):
    """Illustration: noon sun climbs to the zenith, the stick's shadow shrinks to (almost) nothing."""
    cw, ch = (620, 420) if WIDE else (820, 380)
    cx, cy = (W * 0.75, 640) if WIDE else (W / 2, 1520)
    t_end = ref_t((6, 3), t0 + 4.0)
    q = ease(min(1.0, max(0.0, (t - t0 - 0.3) / max(t_end - t0 - 0.3, 0.5))))
    elev = lerp(35.0, 89.5, q)
    c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    for yy in range(ch):                                   # sky gradient
        f = yy / ch
        d.line([(0, yy), (cw, yy)], fill=(int(lerp(70, 170, f)), int(lerp(140, 205, f)), int(lerp(235, 240, f)), 255))
    gy = int(ch * 0.74)
    d.rectangle((0, gy, cw, ch), fill=(196, 160, 104, 255))
    d.rectangle((0, gy, cw, gy + 6), fill=(160, 124, 76, 255))
    sx = cw / 2 + math.cos(math.radians(elev)) * cw * 0.42
    sy = gy - math.sin(math.radians(elev)) * (gy - 50)
    for rr, a in ((70, 50), (50, 90), (32, 255)):
        d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=(255, 226, 120, a))
    stick_h = 120
    L = min(cw * 0.45, stick_h / math.tan(math.radians(elev)))
    bx = cw / 2
    d.polygon([(bx - 4, gy + 2), (bx - 4 - L, gy + 10), (bx - L, gy + 2)], fill=(60, 40, 20, 150))
    d.ellipse((bx - 10 - L * 0.1, gy - 4, bx + 10, gy + 8), fill=(60, 40, 20, 110))
    d.rectangle((bx - 6, gy - stick_h, bx + 6, gy + 2), fill=(70, 46, 26, 255))
    d.rectangle((bx - 6, gy - stick_h, bx - 1, gy + 2), fill=(120, 84, 50, 255))
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), 34, fill=255)
    c.putalpha(m)
    fr = Image.new("RGBA", (cw + 12, ch + 12), (0, 0, 0, 0))
    ImageDraw.Draw(fr).rounded_rectangle((0, 0, cw + 11, ch + 11), 40, fill=(255, 255, 255, 235))
    fr.alpha_composite(c, (6, 6))
    put(img, fr, cx, cy + (1 - k) * 40, k)
    pill_xy(img, "Illustration · dopahar 12 baje", 26, WHITE, cx, cy - ch / 2 + 34, k)
    pill_xy(img, f"Parchhai: {'lagbhag 0' if elev > 87 else 'chhoti ho rahi'}", 34, YELLOW, cx, cy + ch / 2 + 44, k)


def drift_view(t, t0):
    t1, t3 = ref_t((7, 1), t0 + 1.0), ref_t((7, 3), t0 + 3.4)
    q = ease(ramp(t, t1, t3 + 0.4))
    off = 1.6                                             # exaggerated (not to scale)
    cy = 1000 if not WIDE else 640
    R = 1050 if not WIDE else 900
    la = TROPIC + off * (1 - q)
    return dict(cx=W / 2, cy=cy, R=R, lon0=81.0, lat0=22.5, sun=(70.0, 30.0), india=0.9,
                lines=[dict(lat=TROPIC + off, col=WHITE, width=4, dash=True, a=0.75),
                       dict(lat=la, col=YELLOW, width=8)],
                labels=[(70.5, TROPIC + off + 1.2, "PEHLE", WHITE, 32, 1.0),
                        (93.0, la - 1.3, "AB", YELLOW, 34, ramp(t, t1, t1 + 0.3))])


def tropics_view(t, t0):
    u = min(1.0, max(0.0, (t - t0) / 6.0))
    tr2, tr3 = ref_t((9, 1), t0), ref_t((9, 3), t0 + 2)
    lon0 = lerp(60.0, 85.0, u)
    return dict(cx=GCX, cy=GCY + (20 if WIDE else 60), R=GR * 0.98, lon0=lon0, lat0=0.0, sun=None, india=0.6,
                lines=[dict(lat=TROPIC, col=YELLOW, width=6), dict(lat=0.0, col=WHITE, width=4, dash=True, a=0.8),
                       dict(lat=-TROPIC, col=CYAN, width=6, start=-120.0, draw=ease(ramp(t, tr2, tr2 + 1.2)))],
                labels=[(lon0 - 30, TROPIC + 4, "KARKA · 23°26′ N", YELLOW, 30, 1.0),
                        (lon0 - 30, 4, "BHOOMADHYA · 0°", WHITE, 28, 1.0),
                        (lon0 - 30, -TROPIC - 4, "MAKAR · 23°26′ S", CYAN, 32, ramp(t, tr3, tr3 + 0.3))])


# ── state roll-call (lines 4–5) ───────────────────────────────────────
STATES = [("Gujarat", (4, 1, 0.0), ORANGE), ("Rajasthan", (4, 1, 0.46), YELLOW), ("Madhya Pradesh", (4, 1, 0.92), GREEN),
          ("Chhattisgarh", (4, 2, 0.0), CYAN), ("Jharkhand", (5, 0, 0.3), VIOLET), ("West Bengal", (5, 0, 1.0), PINK),
          ("Tripura", (5, 2, 0.0), ORANGE), ("Mizoram", (5, 3, 0.25), YELLOW)]


def state_counter(img, t, k, t0):
    n = sum(1 for _, r, _ in STATES if S.T(r) is not None and t >= S.T(r) - 0.05)
    if n == 0:
        return
    last = max(S.T(r) for _, r, _ in STATES[:n])
    x, y = at("bottom")
    pill_xy(img, f"{n} / 8 STATES", 60 if WIDE else 66, YELLOW if n < 8 else GREEN, x, y, k, pop(t, last, 0.25, 0.18))
    if n == 8:
        S.shockwave(img, x, y, t, last, GREEN, 380)


SCENES = [
    # 1 — hook: real Earth turns, the Tropic of Cancer draws itself round the globe and lands on India, camera pushes in
    scene(1, ("color",), items=[
        custom(1, globe_item(hook_view)),
        big(1, "{y}8 STATES{/}, {o}1 LINE{/}…", "top", 96),
        pill((1, 2), "Exam mein BAAR-BAAR poochha jaata hai!", "bottom", 46 if WIDE else 48, YELLOW, shock=True),
    ], src="Globe: NASA Blue Marble · India's official boundary"),
    # 2 — what it is: the line + equator + 23½° angle on the globe
    scene(2, ("color",), items=[
        custom(2, globe_item(angle_view)),
        big(2, "{y}TROPIC OF CANCER{/}", "top", 84),
        pill((2, 1), "= KARKA REKHA", "top2", 48, YELLOW),
    ], src="Exact latitude now ~23°26′ N (changes slowly) · Globe: NASA Blue Marble"),
    # 3 — two halves on the India map
    scene(3, "map", cam=[(3, INDIA), (("end", 3), INDIA)], items=[
        line(3, TRO_PTS, YELLOW, 8, 1.0),
        dot((3, 1), "UTTARI HISSA", 80.0, 27.0, WHITE, 0, 34, marker=False),
        dot((3, 1), "DAKSHINI HISSA", 78.0, 17.0, WHITE, 0, 34, marker=False),
        big(3, "Lagbhag {y}2 BARABAR{/} hisse", "top", 76),
    ], src="Source: NCERT Class 9 (Contemporary India, ch. 1) · Map: Natural Earth (India's official view)"),
    # 4–5 — the 8 states light up west → east (fills on the map + numbered list), camera travels along the line
    scene(4, "map", cam=[(4, BAND), ((4, 1, -0.3), WEST), ((4, 2, 0.2), CENTRAL), ((5, 0, 0.8), EAST),
                         ((5, 2, 0.0), NE), (("end", 5), BAND)], items=[
        line(4, TRO_PTS, YELLOW, 7, 0.01),
        *[fill(r, nm, col) for nm, r, col in STATES],
        dot((5, 1), "BANGLADESH", 90.2, TROPIC, (190, 198, 215), 50, 28),
        big(4, "{o}PASHCHIM{/} se shuru…", "top", 80, until=5),
        big(5, "…{o}POORAB{/} tak!", "top", 80),
        panel((4, 1, -0.2), "KARKA REKHA KE 8 STATES", [(r, nm, col) for nm, r, col in STATES],
              P((1600, 560), (540, 1420)), 440),
    ], src="Source: NCERT · Map: Natural Earth (India's official view)"),
    # 6 — noon sun overhead around 21 June
    scene(6, ("color",), items=[
        custom(6, globe_item(sun_view)),
        custom(6, sun_beam),
        big(6, "~{y}21 JUNE{/}: suraj THEEK UPAR", "top", 70),
        custom((6, 1), shadow_card),
        pill((6, 3), "Parchhai lagbhag GAAYAB!", "top2", 46, YELLOW, shock=True),
    ], src="June solstice: noon sun overhead at the Tropic of Cancer · Globe: NASA Blue Marble"),
    # 7 — the line drifts south ~15 m a year
    scene(7, ("color",), items=[
        custom(7, globe_item(drift_view)),
        big(7, "Har saal {y}DAKSHIN{/} ki taraf!", "top", 76),
        count((7, 1), 15, "~{:,.0f} m / SAAL", "bottom", 76 if WIDE else 80, YELLOW),
        pill((7, 1), "dikhane ke liye badha kar (scale nahi)", "bottom2", 28, (205, 214, 232)),
        pill((7, 3), "Prithvi ka jhukaav ghat raha hai", "top2", 40, WHITE),
    ], src="Earth's axial tilt is slowly falling (~0.47″ a year) · Globe: NASA Blue Marble"),
    # 8 — IST meridian crosses the line in Chhattisgarh (long)
    scene(8, "map", cam=[(8, INDIA), ((8, 2), P(V(82.0, 23.0, 26, 88, 0), V(82.0, 23.0, 18, 88, 0))), (("end", 8), P(V(82.0, 23.0, 24, 88, 0), V(82.0, 23.0, 17, 88, 0)))], items=[
        line(8, TRO_PTS, YELLOW, 7, 0.01),
        line(8, IST_PTS, CYAN, 7, 1.2),
        fill((8, 2), "Chhattisgarh", CYAN),
        dot((8, 2), "CHHATTISGARH", 82.5, TROPIC, CYAN, 60, 32, ring=True),
        big(8, "IST {c}82°30′ E{/} × Karka Rekha", "top", 66),
        pill((8, 1), "Indian Standard Time ki line", "top2", 42, CYAN),
    ], src="IST meridian 82°30′ E · Map: Natural Earth (India's official view)"),
    # 9 — the twin line in the south (long)
    scene(9, ("color",), items=[
        custom(9, globe_item(tropics_view)),
        big(9, "Dakshin mein: {c}MAKAR REKHA{/}", "top", 72),
        pill((9, 3), "Tropic of Capricorn · 23°26′ S", "top2", 42, CYAN),
    ], src="Globe: NASA Blue Marble"),
    # 10–13 — exam question; long cut reveals Mahi crossing the line twice
    scene(10, "map", cam=[(0.0, MAHI_V), (1.0, MAHI_V)], items=[
        line([10, 11], TRO_PTS, YELLOW, 7, 0.01),
        quiz(10, "Kaunsi nadi Tropic of Cancer ko", "2 BAAR kaat-ti hai?", ("Narmada", "Mahi", "Sabarmati", "Tapi"), 1,
             reveal=13, answer_text="B) MAHI"),
        quiz(11, "Kaunsi nadi Tropic of Cancer ko", "2 BAAR kaat-ti hai?", ("Narmada", "Mahi", "Sabarmati", "Tapi"), 1),
        line((13, 1), MAHI, CYAN, 9, 4.2),
        dot((13, 3), "1", 74.59, TROPIC, CYAN, -50, 34, ring=True),
        dot((13, 6), "2", 74.0, TROPIC, CYAN, -50, 34, ring=True),
        dot((13, 1), "MAHI", 73.3, 22.5, CYAN, 50, 34, marker=False),
    ], src="Map: Natural Earth (India's official view)"),
]
