"""Bill → Kanoon (Constitution 132nd Amendment Bill) — one story for both videos.
Short (9:16): lines 1 3 11 14 17 18 20 22 23 26 · YouTube (16:9): lines 1–25 (long ones).
Build: python ../../build.py 2026-12-10-bill-to-law --cut short|long [--sheet]
Look (different from the delimitation reel's hemicycle opening): a bill document that gets a PAAS stamp and a
KANOON ✗, live vote bars with the 2/3 line, three "reading" cards, then a journey track
Lok Sabha → Rajya Sabha → Aadhe Rajya → Rashtrapati → Kanoon with the bill sliding along it.
Process + numbers only: no photos of people, no party or politician names."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
from scenes import *          # noqa: F401,F403

ROUTE, HIGHLIGHT, BORDERS, ZOOMS = [], {}, [], []
END_CREDIT = ("Photos: PIB (2023) · Sources: AIR (newsonair, 1 Dec 2026) · Constitution of India, Art. 108 & 368 · "
              "Lok Sabha Secretariat · PRS Legislative Research")
SRC_VOTE = "Source: Lok Sabha division, 1 Dec 2026 (AIR)"
SRC_PROC = "Source: Lok Sabha Secretariat — How a Bill becomes an Act · PRS"
SRC_368 = "Source: Constitution of India, Art. 368 & 108"


def P(w, t):
    return {"w": w, "t": t}


# ── real PIB photos of the Lok Sabha (album 141835, 27 May 2023), always moving ──
PH_TOP, PH_FRONT, PH_SIDE, PH_AIR = "pib_ls_132695.jpg", "pib_ls_132689.jpg", "pib_ls_132687.jpg", "pib_ls_132672.jpg"
PIB = "Photo: PIB (2023)"


def _crop(im, cw, ch, z, px, py):
    sw = min(im.width, im.height * cw / ch) / max(z, 1.0); sh = sw * ch / cw
    x0 = min(max(px * im.width - sw / 2, 0), im.width - sw); y0 = min(max(py * im.height - sh / 2, 0), im.height - sh)
    return im.resize((cw, ch), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh))


def kb(file, z=(1.04, 1.22), px=(0.45, 0.55), py=(0.5, 0.5), dark=150, dur=7.0):
    """Ken Burns photo, full-bleed, darkened so the graphics on top stay readable."""
    def fn(img, t, k, t0):
        q = ease(max(0.0, min(1.0, (t - t0 + 0.3) / dur)))
        pic = _crop(photo(file), W, H, lerp(z[0], z[1], q), lerp(px[0], px[1], q), lerp(py[0], py[1], q)).convert("RGBA")
        pic.putalpha(int(255 * k)); img.alpha_composite(pic)
        img.alpha_composite(Image.new("RGBA", (W, H), DEEP + (int(dark * k),)))
    return fn


# ── the bill document (paper sprite with shadow) ────────────────────────
@lru_cache(4)
def doc_sprite(w=470):
    h = int(w * 1.32)
    s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((52, 60, 52 + w, 60 + h), 26, fill=(0, 0, 0, 190))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(s)
    x0, y0 = 40, 40
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 26, fill=(250, 248, 240, 255), outline=(200, 196, 180), width=3)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + int(h * 0.2)), 26, fill=NAVY + (255,))
    d.rectangle((x0, y0 + int(h * 0.12), x0 + w, y0 + int(h * 0.2)), fill=NAVY + (255,))
    d.text((x0 + w / 2, y0 + h * 0.1), "BILL", font=mk.MONT(int(w * 0.17), 900), anchor="mm", fill=ORANGE)
    d.text((x0 + w / 2, y0 + h * 0.29), "Constitution", font=mk.MONT(int(w * 0.085), 900), anchor="mm", fill=NAVY)
    d.text((x0 + w / 2, y0 + h * 0.37), "(132nd Amendment)", font=mk.MONT(int(w * 0.07), 800), anchor="mm", fill=NAVY)
    d.text((x0 + w / 2, y0 + h * 0.44), "Bill, 2026", font=mk.MONT(int(w * 0.07), 800), anchor="mm", fill=NAVY)
    for i in range(7):
        yy = y0 + h * (0.54 + i * 0.058)
        d.rounded_rectangle((x0 + w * 0.12, yy, x0 + w * (0.88 if i % 3 else 0.62), yy + 9), 4, fill=(190, 190, 200))
    return s


def doc(x, y, w=470, tilt=(-4, 2), bob=10):
    """Bill paper that drops in, tilts slowly and floats."""
    def fn(img, t, k, t0):
        q = ease_out(max(0.0, min(1.0, (t - t0) / 0.6)))
        ang = lerp(tilt[0], tilt[1], 0.5 + 0.5 * math.sin((t - t0) * 0.9))
        sp = doc_sprite(w).rotate(ang, expand=True, resample=Image.BICUBIC)
        xx, yy = at(x) if not isinstance(x, (int, float)) else (x, y)
        put(img, sp, xx, yy - (1 - q) * 120 + math.sin((t - t0) * 2.2) * bob, k * q, lerp(1.25, 1.0, q))
    return fn


# ── live vote bars with the 2/3 line ────────────────────────────────────
def votes(ayes, noes, need, need_txt, title=None, title_col=YELLOW):
    def fn(img, t, k, t0):
        x0, y0, wmax, gap = (330, 430, 1200, 210) if WIDE else (110, 920, 820, 250)
        full = 400
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if title:
            d.text((x0, y0 - 140), title, font=mk.MONT(52, 900), anchor="ls", fill=title_col + (int(255 * k),),
                   stroke_width=4, stroke_fill=NAVY)
        for i, (nm, v, col) in enumerate([("PAKSH (Ayes)", ayes, GREEN), ("VIPAKSH (Noes)", noes, RED)]):
            q = ease_out(max(0.0, min(1.0, (t - t0 - i * 0.45) / 1.0)))
            if q <= 0:
                continue
            y = y0 + i * gap
            d.text((x0, y - 22), nm, font=mk.MONT(44, 900), anchor="ls", fill=col + (int(255 * k),),
                   stroke_width=3, stroke_fill=NAVY)
            w = max(wmax * v / full * q, 40)
            d.rounded_rectangle((x0, y, x0 + w, y + 90), 45, fill=col + (int(255 * k),))
            d.rounded_rectangle((x0 + 10, y + 8, x0 + w - 10, y + 34), 13, fill=(255, 255, 255, int(60 * k)))  # shine
            d.text((x0 + w - 26, y + 45), f"{int(round(v * q))}", font=mk.MONT(54, 900), anchor="rm", fill=NAVY)
        qn = ramp(t, t0 + 1.2, t0 + 1.7)
        if qn > 0:
            xn = x0 + wmax * need / full
            d.line((xn, y0 - 80, xn, y0 + gap + 120), fill=YELLOW + (int(255 * qn * k),), width=8)
            d.text((xn + 10, y0 + gap + 140), need_txt, font=mk.MONT(42, 900), anchor="rt",
                   fill=YELLOW + (int(255 * qn * k),), stroke_width=4, stroke_fill=NAVY)
        img.alpha_composite(lay)
    return fn


# ── journey track: Lok Sabha → Rajya Sabha → Aadhe Rajya → Rashtrapati → Kanoon ──
STATIONS = [("LOK SABHA", "3 vachan · 2/3"), ("RAJYA SABHA", "3 vachan · 2/3"), ("AADHE RAJYA", "Vidhan Sabha"),
            ("RASHTRAPATI", "Assent"), ("KANOON", "Gazette")]


def st_xy(i):
    if WIDE:
        return 260 + i * 350, 560
    return 330, 640 + i * 190


def journey(moves, today=None):
    """moves: [(ref, station_pos)] — the bill slides to each position at its ref (refs missing in the cut are skipped).
    today: ref from which an 'AAJ YAHAN' marker sits on Rajya Sabha and later stations read 'BAAKI'."""
    def fn(img, t, k, t0):
        pos, last = 0.0, None
        for ref, p in moves:
            tt = T(ref) if not isinstance(ref, list) else T(ref)
            if tt is None or t < tt:
                continue
            q = ease(max(0.0, min(1.0, (t - tt) / 0.9)))
            pos = lerp(last if last is not None else p, p, q); last = p
        t_today = T(today) if today is not None else None
        now = t_today is not None and t >= t_today
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        a = int(255 * k)
        for i in range(len(STATIONS) - 1):                      # rails
            (xa, ya), (xb, yb) = st_xy(i), st_xy(i + 1)
            d.line((xa, ya, xb, yb), fill=(90, 110, 160, a), width=14)
            f = max(0.0, min(1.0, pos - i))
            if f > 0:
                d.line((xa, ya, lerp(xa, xb, f), lerp(ya, yb, f)), fill=GREEN + (a,), width=14)
        for i, (nm, sub) in enumerate(STATIONS):
            x, y = st_xy(i)
            done = i == 0 and pos >= 0.999                      # only Lok Sabha is really done (1 Dec 2026)
            seen = pos >= i - 0.001 and not done                  # stations the bill previews on its way
            cur = abs(pos - i) < 0.5
            col = GREEN if done else (YELLOW if cur else (CYAN if seen and not now else (120, 135, 175)))
            r = 46 if cur else 38
            if cur:
                rr = r + 12 + 8 * math.sin(t * 6)
                d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=YELLOW + (int(a * 0.6),), width=6)
            d.ellipse((x - r, y - r, x + r, y + r), fill=col + (a,), outline=(255, 255, 255, a), width=5)
            d.text((x, y), str(i + 1), font=mk.MONT(40, 900), anchor="mm", fill=NAVY + (a,))
            if WIDE:
                lx, ly, an = x, y + 80, "mt"
            else:
                lx, ly, an = x + 90, y - 30, "lm"
            d.text((lx, ly), nm, font=mk.MONT(46 if not WIDE else 40, 900), anchor=an,
                   fill=(col if (done or cur) else (215, 222, 240)) + (a,), stroke_width=4, stroke_fill=NAVY)
            sy = ly + (52 if WIDE else 50)
            d.text((lx, sy), sub, font=mk.MONT(32, 700), anchor=an, fill=(220, 228, 245, a), stroke_width=3, stroke_fill=NAVY)
            if now and i >= 1 and not done:
                lab, bc, bw = ("AAJ YAHAN", YELLOW, 110) if i == 1 else ("BAAKI", RED, 75)
                bx, by = (x, sy + 70) if WIDE else (880 if i > 1 else 850, ly)
                d.rounded_rectangle((bx - bw, by - 26, bx + bw, by + 26), 26, fill=bc + (a,))
                d.text((bx, by), lab, font=mk.MONT(30, 900), anchor="mm", fill=(NAVY if i == 1 else WHITE) + (a,))
        img.alpha_composite(lay)
        for i in range(len(STATIONS)):                         # drawn ticks on finished stations
            if i == 0 and pos >= 0.999:
                x, y = st_xy(i)
                put(img, tick(True, 70), x + (48 if WIDE else -2), y - (48 if WIDE else 52), k)
        # the bill riding the track
        i0 = min(int(pos), len(STATIONS) - 2); f = pos - i0
        (xa, ya), (xb, yb) = st_xy(i0), st_xy(i0 + 1)
        bx, by = lerp(xa, xb, f), lerp(ya, yb, f)
        sp = doc_sprite(150)
        if WIDE:
            put(img, sp, bx, by - 150 + math.sin(t * 3) * 5, k)
        else:
            put(img, sp, bx - 115, by + math.sin(t * 3) * 4, k, 0.55)
    return fn


# ── 2/3 of the House: 529 present & voting, 353 needed (lit seats) ──────
HC = (960, 860, 520) if WIDE else (540, 1360, 440)


@lru_cache(2)
def seats(n):
    cx, cy, ro = HC
    rows = 11; ri = ro * 0.38
    radii = [ri + (ro - ri) * k / (rows - 1) for k in range(rows)]
    per = [round(n * r / sum(radii)) for r in radii]; per[-1] += n - sum(per)
    pts = []
    for r, m in zip(radii, per):
        for j in range(m):
            a = math.pi * (1 - (j + 0.5) / m)
            pts.append((a, cx + r * math.cos(a), cy - r * math.sin(a)))
    pts.sort(key=lambda p: -p[0])
    return [(x, y) for _, x, y in pts], (ro - ri) / (rows - 1) * 0.36


def twothirds(n=529, lit=353):
    def fn(img, t, k, t0):
        pts, r = seats(n)
        q = ease_out(max(0.0, min(1.0, (t - t0) / 1.4)))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        upto = int(len(pts) * min(1.0, (t - t0) / 0.6 + 0.0001))
        for i, (x, y) in enumerate(pts[:upto]):
            col = YELLOW if i < lit * q else (120, 135, 175)
            d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * k),))
        cx, cy, ro = HC
        d.text((cx, cy - 30), "2/3", font=mk.MONT(130, 900), anchor="ms", fill=YELLOW + (int(255 * k),),
               stroke_width=6, stroke_fill=NAVY)
        d.text((cx, cy + 30), "present & voting", font=mk.MONT(44, 800), anchor="mt", fill=(235, 240, 255, int(255 * k)),
               stroke_width=4, stroke_fill=NAVY)
        img.alpha_composite(lay)
    return fn


SCENES = [
    # 1 — hook: the bill gets PAAS… but KANOON ✗
    scene(1, ("color",), items=[
        custom(0.0, kb(PH_AIR, (1.15, 1.35), (0.55, 0.45), (0.5, 0.45), 200, 5.0)),
        big(1, "Lok Sabha ne bill {g}PAAS{/} kar diya…", "top", 72),
        big((1, 1), "par abhi ye {r}KANOON NAHI{/} bana!", "top2", 72),
        custom((1, 0, 0.1), doc(P((700, 640), (540, 1080)), None)),
        stamp((1, 0, 0.9), "PAAS", GREEN, P((1260, 520), (700, 1300)), 440, 180),
        xstamp((1, 1, 0.2), "KANOON", P((1260, 800), (540, 1640))),
    ], src="Lok Sabha · 1 Dec 2026 · " + PIB),
    # 2–6 — the vote
    scene(2, ("color",), items=[
        custom(0.0, kb(PH_SIDE, (1.0, 1.2), (0.6, 0.4), (0.6, 0.55), 185, 9.0)),
        tag([2, 3], "CONSTITUTION AMENDMENT BILL", "132nd", "2026", CYAN, P((960, 150), (540, 470)), until=[5, 6, 7, 11]),
        custom([3, 2], votes(363, 166, 353, "ZAROORI: 353 (2/3)", "LOK SABHA · 1 DEC 2026", GREEN), until=[5, 6, 7, 11]),
        stamp([(4, 1), (3, 1, 1.4)], "+10 PAAR!", GREEN, P((960, 960), (540, 1560)), 560, 170, until=[5, 6, 7, 11]),
        custom(5, votes(298, 230, 352, "ZAROORI: 352 (2/3)", "APRIL 2026 · PICHLA BILL", RED), until=6),
        stamp((5, 0, 1.4), "FAIL", RED, P((960, 960), (540, 1560)), 420, 170, until=6),
        stamp(6, "DHWANI MAT", CYAN, P((960, 420), (540, 820)), 680, 180),
        pill((6, 0, 0.6), "Delimitation (2nd) Bill — PAAS", P((960, 640), (540, 1080)), 52, WHITE),
        pill((6, 0, 1.0), "UT Laws (Amdt.) 2nd Bill — PAAS", P((960, 760), (540, 1200)), 52, WHITE),
    ], src=SRC_VOTE + " · " + PIB),
    # 7–11 — three readings in a House
    scene(7, ("color",), items=[
        custom(0.0, kb(PH_FRONT, (1.06, 1.28), (0.4, 0.6), (0.55, 0.5), 175, 10.0)),
        big(7, "Bill {o}→{/} Kanoon: poora {y}SAFAR", "top", 76),
        big((11, 0), "Lok Sabha mein {y}3 kadam", "top", 76),
        recap([8, (11, 0)], [
            ([8, (11, 0)], "PESH", "First Reading · 30 Nov", ORANGE),
            ([9, (11, 1)], "BAHAS", "Second Reading · dhara-dhara vote", CYAN),
            ([10, (11, 2)], "FINAL VOTE", "Third Reading · 1 Dec", GREEN),
        ]),
        stamp([(10, 0, 1.2), (11, 2, 1.0)], "LOK SABHA DONE!", GREEN, "bottom", 760, 170),
    ], src=SRC_PROC + " · " + PIB),
    # 12–13 — simple vs special majority (long)
    scene(12, ("color",), items=[
        pill(12, "Aam bill: SIMPLE majority", P((520, 260), (540, 520)), 52, WHITE, until=13),
        pill((12, 1), "Samvidhan sanshodhan: SPECIAL majority", P((1300, 260), (540, 640)), 52, YELLOW, until=13),
        tag(13, "ARTICLE", "368", "special majority", YELLOW, P((960, 170), (540, 470))),
        custom((13, 0, 0.2), twothirds()),
        pill((13, 0, 0.4), "Kul sadasyata ka bahumat", P((520, 1000), (540, 1600)), 46, WHITE),
        pill((13, 1), "+ present & voting ka 2/3", P((1400, 1000), (540, 1720)), 46, YELLOW),
    ], src=SRC_368),
    # 14–20 — the journey: Rajya Sabha → states → President → Kanoon
    scene(14, ("color",), items=[
        custom(0.0, kb(PH_TOP, (1.0, 1.15), (0.5, 0.5), (0.6, 0.5), 205, 14.0)),
        big(14, "Ab {y}RAJYA SABHA{/} ki baari", "top", 72, until=[15, 16, 17]),
        custom(14, journey([(14, 0.0), ((14, 0, 0.2), 1.0), ([16, 17], 2.0), (18, 3.0), ((18, 1), 4.0), (20, 1.0)],
                           today=20)),
        xstamp((15, 0, 0.3), "JOINT SITTING", P((1400, 860), (540, 1520)), until=16),
        pill((15, 0, 0.9), "Art. 108: Amendment Bill par NAHI", P((960, 980), (540, 1660)), 44, WHITE, until=16),
        big([16, 17], "Kam se kam {y}AADHE{/} rajyon ki Vidhan Sabha", "top", 64, until=18),
        pill((16, 1), "Kyunki: Sansad mein rajyon ka pratinidhitva badlega", P((960, 980), (540, 1560)), 40, WHITE, until=18),
        big(18, "Phir {o}RASHTRAPATI{/}… tab {g}KANOON!", "top", 70, until=19),
        pill(19, "Amendment Bill par mana NAHI kar sakte", P((960, 880), (540, 1560)), 44, YELLOW, until=20),
        pill((19, 1), "→ Gazette mein chhapta hai", P((960, 965), (540, 1660)), 40, WHITE, until=20),
        big(20, "Lok Sabha {g}PAAR{/}… baaki {r}3 PADAAV!", "top", 70),
    ], src=SRC_368 + " · " + PIB),
    # 21–24 — exam question (+ answer in the long cut) and the end card
    scene(21, ("color",), dim=120, items=[
        custom(0.0, kb(PH_SIDE, (1.1, 1.25), (0.4, 0.6), (0.5, 0.5), 200, 10.0)),
        quiz([21, 22], "Amendment Bill par President ki assent", "kis Amendment ne compulsory ki?",
             ("42nd", "24th", "44th", "86th"), 1, reveal=24, answer_text="B) 24th (1971)"),
    ], src="Source: Constitution (24th Amendment) Act, 1971 · Art. 368(2)"),
]
