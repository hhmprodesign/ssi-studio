"""Geminids + 3200 Phaethon. Voice parvati_excited (1.1×, baked into voice/*.wav). 17 Dec 2026.
3D = Blender/Cycles (blender_geminids.py, cameras + geometry in gem_cams.py), rendered on GitHub, labelled
"3D illustration". Orbits are to scale (Phaethon perihelion 0.14 AU vs Mercury 0.39 AU); Sun, planets and the rock are
enlarged. Earth = NASA Blue Marble (public domain). No people, no logos.
Quiz answer (B) IRAS is never said or shown before the reveal."""
from scenes import *          # noqa: F401,F403
import scenes as S
import gem_cams as G

HIGHLIGHT = {}
BORDERS = []
ZOOMS = []
END_CREDIT = ("NASA (Watch the Skies, Dec 2026) · ESA · JAXA · 3D illustration (sizes not to scale; orbits to scale) · "
              "Earth: NASA Blue Marble")
V3D = "3D illustration · source: NASA"
LEAD = 0.25
QUIZ = ("Hubble Telescope", "IRAS satellite", "Voyager 1", "SOHO")
CYANS = (120, 220, 255)


def P(w, t):
    return {"w": w, "t": t}


# ── helpers ─────────────────────────────────────────────────────────────
def bloom(img, t, k, t0):
    """soft glow around bright things (meteors, Sun, trail) — quarter-size blur of the highlights"""
    w4, h4 = W // 4, H // 4
    sm = np.asarray(img.convert("RGB").resize((w4, h4), Image.BILINEAR)).astype(np.float32)
    lum = sm.max(axis=2)
    m = np.clip((lum - 150.0) / 105.0, 0, 1)[..., None]
    hi = Image.fromarray((sm * m).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7))
    hi2 = hi.filter(ImageFilter.GaussianBlur(18))
    g = (np.asarray(hi).astype(np.float32) * 0.9 + np.asarray(hi2).astype(np.float32) * 0.8)
    g = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    base = np.asarray(img).astype(np.int16)
    out = base.copy()
    out[..., :3] = np.clip(base[..., :3] + np.asarray(g).astype(np.int16), 0, 255)
    img.paste(Image.fromarray(out.astype(np.uint8), "RGBA"))


def shot_t(anchor, sec, t):
    a = S.T(anchor)
    return None if a is None else t - a + sec


def lab(shot, anchor, sec, p3, text, col, dy=-46, size=None, ref=None, until=None, clamp=True):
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
            x = min(max(pr[0], 230), W - 230) if clamp else pr[0]
            pill_xy(img, text, size or (32 if WIDE else 38), col, x, pr[1] + dy, kk)
    return custom(ref if ref is not None else 0.0, fn)


def peri_ruler(anchor, sec, ref, until):
    """line 5: Sun → Phaethon's closest point (0.14 AU) vs Sun → Mercury's orbit (0.39 AU), to scale"""
    peri = G.ph_pos_au(E=0.0)
    n = math.hypot(peri[0], peri[1])
    u = (peri[0] / n, peri[1] / n)
    pP = (peri[0] * G.AU, peri[1] * G.AU, 0.0)
    pM = (u[0] * 0.387 * G.AU, u[1] * 0.387 * G.AU, 0.0)

    def fn(img, t, k, t0):
        a, b = S.T(ref), S.T(until)
        tt = shot_t(anchor, sec, t)
        if a is None or tt is None:
            return
        kk = ramp(t, a, a + 0.4) * (1 - ramp(t, b - 0.3, b) if b is not None else 1)
        if kk <= 0:
            return
        tt = min(tt, G.SHOTS["gm_orbit"][0])
        s0 = G.project("gm_orbit", tt, (0, 0, 0), W, H)
        s1 = G.project("gm_orbit", tt, pP, W, H)
        s2 = G.project("gm_orbit", tt, pM, W, H)
        if not (s0 and s1 and s2):
            return
        d = ImageDraw.Draw(img)
        q1 = ease_out(ramp(t, a, a + 0.6)); q2 = ease_out(ramp(t, a + 0.7, a + 1.3))
        e1 = (s0[0] + (s1[0] - s0[0]) * q1, s0[1] + (s1[1] - s0[1]) * q1)
        d.line((s0, e1), fill=YELLOW + (int(255 * kk),), width=7 if WIDE else 8)
        if q2 > 0:
            e2 = (s0[0] + (s2[0] - s0[0]) * q2, s0[1] + (s2[1] - s0[1]) * q2)
            d.line((s1, e2) if q2 > (math.hypot(s1[0] - s0[0], s1[1] - s0[1]) / max(1, math.hypot(s2[0] - s0[0], s2[1] - s0[1])))
                   else (s0, s0), fill=CYANS + (int(230 * kk),), width=5)
            for x, y in (s1, s2):
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=WHITE + (int(255 * kk),))
        pill_xy(img, "0.14 AU", 30 if WIDE else 36, YELLOW, s1[0], s1[1] + (48 if WIDE else 56), kk * q1)
        pill_xy(img, "Mercury 0.39 AU", 28 if WIDE else 34, CYANS, s2[0], s2[1] - (46 if WIDE else 54), kk * q2)
    return fn


def gemini(anchor, sec, ref):
    """line 8 (long): Gemini stick figure drawn around the radiant on the real 3D sky (stylised)"""
    # (d-azimuth, d-altitude) degrees from the radiant: Castor, Pollux and the twins' bodies
    stars = {"Castor": (-2.5, 3.5), "Pollux": (2.5, 2.6), "a": (-4.0, -2.0), "b": (-6.5, -8.5), "c": (0.8, -3.2),
             "d": (-0.8, -10.0), "e": (-9.0, -1.5), "f": (4.5, -6.0)}
    lines_ = [("Castor", "a"), ("a", "b"), ("a", "e"), ("Pollux", "c"), ("c", "d"), ("c", "f"), ("Castor", "Pollux")]

    def p3(name, tt):
        da, dl = stars[name]
        d = G.sky_dir(G.RAD_AZ + da / math.cos(math.radians(G.RAD_ALT)), G.RAD_ALT + dl)
        return tuple(c * G.SKY_R * 0.95 for c in d)

    def fn(img, t, k, t0):
        a = S.T(ref); tt = shot_t(anchor, sec, t)
        if a is None or tt is None:
            return
        kk = ramp(t, a + 0.2, a + 0.8)
        tt = min(tt, G.SHOTS["gm_sky"][0])
        pts = {n: G.project("gm_sky", tt, p3(n, tt), W, H) for n in stars}
        if any(v is None for v in pts.values()):
            return
        d = ImageDraw.Draw(img)
        for i, (u, v) in enumerate(lines_):
            q = ease_out(ramp(t, a + 0.2 + 0.18 * i, a + 0.6 + 0.18 * i))
            if q <= 0:
                continue
            p, r = pts[u], pts[v]
            d.line((p, (p[0] + (r[0] - p[0]) * q, p[1] + (r[1] - p[1]) * q)), fill=CYANS + (int(170 * kk),), width=3)
        for n, (x, y) in pts.items():
            rr = 9 if n in ("Castor", "Pollux") else 6
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=WHITE + (int(255 * kk),))
        rx, ry = G.project("gm_sky", tt, G.RADIANT, W, H)
        r_ = 30 + 8 * math.sin(t * 5)
        d.ellipse((rx - r_, ry - r_, rx + r_, ry + r_), outline=YELLOW + (int(220 * kk),), width=4)
        cx, cy = pts["d"]
        pill_xy(img, "GEMINI constellation", 34 if WIDE else 40, CYANS, min(max(cx, 260), W - 260), cy + 56, kk)
        pill_xy(img, "radiant", 26 if WIDE else 30, YELLOW, min(max(rx, 200), W - 200), ry + 62, kk)
    return fn


def rate_bars(img, t, k, t0):
    """line 11 (long): meteors per hour then vs now"""
    rows = [("1800s (pehli baar)", 20, "10–20 / ghanta", (150, 165, 190), 0.3),
            ("Aaj (andhera aasman)*", 120, "120 tak / ghanta*", YELLOW, 1.6)]
    x0 = W * 0.16 if WIDE else 90
    full = (W * 0.6) if WIDE else 720
    y = H * 0.46 if WIDE else 1000
    d = ImageDraw.Draw(img)
    for i, (name, v, txt, col, dt) in enumerate(rows):
        kk = k * ease_out(ramp(t, t0 + dt, t0 + dt + 0.9))
        if kk <= 0:
            continue
        yy = y + i * (150 if WIDE else 180)
        w = full * v / 120 * kk
        sp = rich_sprite(name, 32 if WIDE else 36, 800, 5)
        put(img, sp, x0 + sp.width / 2, yy - 42, kk)
        d.rounded_rectangle((x0, yy, x0 + max(w, 30), yy + 52), 26, fill=col + (255,))
        put(img, rich_sprite(txt, 30 if WIDE else 34, 900, 5), x0 + max(w, 30) + (150 if WIDE else 0),
            yy + 26 + (0 if WIDE else 70), kk)


SKY = ("blender", "gm_sky", 1, LEAD)
SUN = (0.0, 0.0, 0.0)

SCENES = [
    # 1–3 — hook: meteors over the hills, camera tilts up to Gemini
    scene(1, SKY, items=[
        custom(0.0, bloom),
        big(1, "Is hafte aasman se|{y}120 TAARE{/} ek ghante mein toote…", "top", 74 if WIDE else 80, until=(1, 2)),
        big((1, 2), "{y}DEKHA AAPNE?", "top", 96, until=2),
        pill((1, 1), "*andhere aasman mein, peak par (NASA)", "bottom2", 30, WHITE, until=2),
        big(2, "{y}GEMINID{/} METEOR SHOWER", "top", 76, until=[3, 4]),
        date(2, "PEAK", "13–14", "DECEMBER", ORANGE, P((330, 620), (540, 1180)), 0.8, until=[3, 4]),
        pill((2, 1), "17 Dec tak jaari (NASA)", "bottom", 40, YELLOW, until=[3, 4]),
        stamp(3, "ASLI TAARE NAHI!", RED, "center", 760, 150, until=(3, 1)),
        big((3, 1), "Ek {y}ASTEROID{/} ke TUKDE!", "top", 84),
    ], src=V3D),
    # 4–5 — inner solar system: Phaethon's long ellipse dives inside Mercury's orbit
    scene(4, ("blender", "gm_orbit", 4, LEAD), items=[
        custom(0.0, bloom),
        big(4, "Zyadatar showers = {c}COMET", "top", 72, until=(4, 1)),
        big((4, 1), "Geminids = {y}ASTEROID!", "top", 84, until=5),
        lab("gm_orbit", 4, LEAD, SUN, "SURAJ", YELLOW, -70, ref=4, until=5),
        lab("gm_orbit", 4, LEAD, G.ph_pos, "3200 PHAETHON", ORANGE, -52, ref=(4, 1), until=5),
        big(5, "{c}MERCURY{/} ki {y}AADHI{/} doori|se bhi kam!", "top", 76),
        custom(5, peri_ruler(4, LEAD, (5, 0, 0.3), ("end", 5))),
        pill(("end", 5), "orbits to scale · Sun/planets bade dikhaye", "bottom", 28, WHITE),
    ], src="3D illustration · NASA · ESA (Phaethon perihelion ~0.14 AU)"),
    # 6 — the rock beside the Sun: chips and dust break off into a trail
    scene(6, ("blender", "gm_rock", 6, LEAD), items=[
        custom(0.0, bloom),
        big(6, "Tez {o}GARMI{/} →|tukde toot kar…", "top", 80, until=(6, 2)),
        big((6, 2), "…peeche ek {y}DUST TRAIL!", "top", 84),
        pill((6, 0, 0.3), "*scientists maante hain", "bottom2", 32, WHITE),
        lab("gm_rock", 6, LEAD, (0.0, 0.0, 1.1), "PHAETHON", ORANGE, -40, ref=(6, 0, 0.2)),
        lab("gm_rock", 6, LEAD, lambda tt: tuple(c * 4.2 for c in G.TRAIL_DIR), "DUST TRAIL", YELLOW, -30, ref=(6, 2)),
    ], src=V3D),
    # 7 — Earth through the dust stream → meteors burn up at the limb
    scene(7, ("blender", "gm_earth", 7, LEAD), items=[
        custom(0.0, bloom),
        big(7, "Har {y}DECEMBER{/} Earth|is trail se guzarti hai", "top", 72, until=(7, 2)),
        lab("gm_earth", 7, LEAD, (0.0, 0.0, 0.0), "EARTH", CYANS, 0, ref=(7, 0, 0.3), until=(7, 2)),
        stamp((7, 2), "1 LAKH+ km/h", ORANGE, "bottom", 640, 150),
        big((7, 2), "Atmosphere mein {y}JAL UTHTE HAIN!", "top", 76),
    ], src="3D illustration · Earth: NASA Blue Marble · speed: up to ~1.26 lakh km/h"),
    # 8 (long) — the radiant: Gemini
    scene(8, ("blender", "gm_sky", 8, 9.2), items=[
        custom(0.0, bloom),
        big(8, "Naam: {c}GEMINI{/} constellation", "top", 74),
        custom(8, gemini(8, 9.2, 8)),
        pill((8, 1), "Meteor yahin se aate dikhte hain", "bottom", 40, YELLOW),
    ], src="3D illustration (stylised constellation) · NASA"),
    # 9 (long) — the myth
    scene(9, ("blender", "gm_rock", 9, 0.2), items=[
        custom(0.0, bloom),
        big(9, "PHAETHON = {o}Sun God ka beta", "top", 72),
        pill((9, 1), "Greek kahani: aag ka RATH aasman mein", "bottom", 40, ORANGE),
    ], src="Greek mythology · NASA"),
    # 10 (long) — the orbit: 524 days, out past Mars; comet-like tail = 'rock comet'
    scene(10, ("blender", "gm_orbit", 10, 12.4), items=[
        custom(0.0, bloom),
        big(10, "{y}524 DIN{/} mein Suraj ka 1 chakkar", "top", 72, until=(10, 2)),
        lab("gm_orbit", 10, 12.4, (G.PLANETS[3][1] * G.AU * math.cos(2.4), G.PLANETS[3][1] * G.AU * math.sin(2.4), 0),
            "MARS orbit", (255, 150, 110), -30, ref=(10, 0, 1.0), until=(10, 2)),
        lab("gm_orbit", 10, 12.4, G.ph_pos, "PHAETHON", ORANGE, -46, ref=10),
        big((10, 2), "Comet jaisi TAIL bhi! = {o}ROCK COMET", "top", 80),
    ], src="NASA · ESA SOHO / NASA STEREO (tail seen near the Sun) · 3D illustration"),
    # 11 (long) — then vs now
    scene(11, ("blender", "gm_sky", 11, 1.5), items=[
        big(11, "Pehli baar dikhe: {y}1800s", "top", 80),
        custom((11, 0, 0.3), rate_bars),
        pill(("end", 11), "*perfect andhere aasman mein (NASA)", "bottom", 30, WHITE),
    ], src="NASA · Royal Observatory Greenwich (first recorded 1862)"),
    # 12 (long) — the mission
    scene(12, ("blender", "gm_orbit", 12, 13.5), items=[
        custom(0.0, bloom),
        big(12, "{c}JAPAN{/} jaa raha hai Phaethon ke paas!", "top", 70),
        panel((12, 1), "DESTINY+ (JAXA)", [((12, 1), "Launch: 2028 (planned)", YELLOW),
                                           ((12, 2), "Phaethon flyby", ORANGE)], P((1500, 620), (540, 1380)), 520),
    ], src="JAXA / ISAS (launch planned in Japan's FY2028)"),
    # 13/14 — exam question (answer only in the long video)
    scene(13 if WIDE else 14, ("color",), items=[
        quiz(13, "3200 Phaethon ko 1983 mein", "kisne khoja tha?", QUIZ, 1, reveal=16, answer_text="B) IRAS satellite"),
        quiz(14, "3200 Phaethon ko 1983 mein", "kisne khoja tha?", QUIZ, 1),
    ], src="Source: NASA · ESA"),
]
