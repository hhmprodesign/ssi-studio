"""Delimitation / Constitution (132nd Amendment) Bill — one story for both videos.
Short (9:16): lines 1 3 5 11 14 16 20 24 27 28 31 · YouTube (16:9): lines 1–30 (long ones).
Build: python ../../build.py 2026-12-09-delimitation-bill --cut short|long [--sheet]
New look (not like earlier map reels): a Lok Sabha seat hemicycle of dots that grows 543 → 816 and lights up the
women's seats, then the India map for the ×1.5, then vote bars for the April defeat. No photos of people, no party names."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
from scenes import *          # noqa: F401,F403

ROUTE, HIGHLIGHT, BORDERS, ZOOMS = [], {}, [], []
END_CREDIT = ("Photos: PIB (2023) · Sources: PRS Legislative Research · AIR · DD News · Indian Express · Lok Sabha (17 Apr 2026) · "
              "Map: Natural Earth (India's official view)")
SRC_BILL = "Source: AIR / DD News (Nov 2026) · PRS Legislative Research"
SRC_MAP = "Seats: Union Govt proposal (via Indian Express, PRS) · Map: India's official boundary (Natural Earth)"
SRC_WOMEN = "Source: Constitution (106th Amendment) Act, 2023 · 18th Lok Sabha: PRS"
SRC_VOTE = "Source: Lok Sabha division, 17 Apr 2026 (AIR / PIB)"


def P(w, t):
    return {"w": w, "t": t}


# ── Lok Sabha hemicycle (dots) ──────────────────────────────────────────
HC = (960, 900, 560) if WIDE else (540, 1330, 450)        # centre x, centre y, outer radius


@lru_cache(4)
def seats(n):
    """n seat positions in a half circle, sorted left → right (by angle)."""
    cx, cy, ro = HC
    rows = 11 if n < 600 else 14
    ri = ro * 0.38
    radii = [ri + (ro - ri) * k / (rows - 1) for k in range(rows)]
    per = [round(n * r / sum(radii)) for r in radii]
    per[-1] += n - sum(per)
    pts = []
    for r, m in zip(radii, per):
        for j in range(m):
            a = math.pi * (1 - (j + 0.5) / m)
            pts.append((a, cx + r * math.cos(a), cy - r * math.sin(a)))
    pts.sort(key=lambda p: -p[0])
    dot = (ro - ri) / (rows - 1) * 0.36
    return [(x, y) for _, x, y in pts], dot


def spread(n, m):
    """m indices spread evenly over n seats."""
    return {int((k + 0.5) * n / m) for k in range(m)}


def hemi(n, women=0, label=None, sub=None, grow=1.2, dim=1.0):
    on = spread(n, women) if women else set()

    def fn(img, t, k, t0):
        pts, r = seats(n)
        q = ease_out(max(0.0, min(1.0, (t - t0) / grow)))
        qw = ease_out(max(0.0, min(1.0, (t - t0 - grow * 0.6) / 0.9)))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        upto = int(len(pts) * q)
        for i, (x, y) in enumerate(pts[:upto]):
            col = ORANGE if (i in on and qw > (i / len(pts))) else (225, 232, 248)
            d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * k * dim),))
        cx, cy, ro = HC
        if label:
            d.text((cx, cy - 40), label, font=mk.MONT(120 if WIDE else 110, 900), anchor="ms",
                   fill=(YELLOW if not women else ORANGE) + (int(255 * k),), stroke_width=6, stroke_fill=NAVY)
        if sub:
            d.text((cx, cy + 40), sub, font=mk.MONT(44, 800), anchor="mt", fill=(235, 240, 255, int(255 * k)),
                   stroke_width=4, stroke_fill=NAVY)
        img.alpha_composite(lay)
    return fn


# ── real PIB photos of the Lok Sabha (album 141835, 27 May 2023), always moving (slow zoom + pan) ──
PH_TOP, PH_FRONT, PH_SIDE, PH_AIR = "pib_ls_132695.jpg", "pib_ls_132689.jpg", "pib_ls_132687.jpg", "pib_ls_132672.jpg"
PIB = "Photo: PIB (2023)"


def _crop(im, cw, ch, z, px, py):
    sw = min(im.width, im.height * cw / ch) / max(z, 1.0); sh = sw * ch / cw
    x0 = min(max(px * im.width - sw / 2, 0), im.width - sw); y0 = min(max(py * im.height - sh / 2, 0), im.height - sh)
    return im.resize((cw, ch), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh))


def kb(file, z=(1.04, 1.22), px=(0.45, 0.55), py=(0.5, 0.5), dark=140, dur=7.0, card=None):
    """Ken Burns photo: full-bleed (default), or in 9:16 `card=(cx, cy, w, h)` = blurred copy + moving photo card."""
    def fn(img, t, k, t0):
        q = ease(max(0.0, min(1.0, (t - t0 + 0.3) / dur)))
        zz, xx, yy = lerp(z[0], z[1], q), lerp(px[0], px[1], q), lerp(py[0], py[1], q)
        im = photo(file)
        if card and not WIDE:
            bg = blurred_bg(file, 0.55).copy(); bg.putalpha(int(255 * k)); img.alpha_composite(bg)
            cx, cy, cw, ch = card
            put(img, photo_card(file, cw, ch, zz, xx, yy), cx, cy + (1 - k) * 40, k)
            return
        pic = _crop(im, W, H, zz, xx, yy).convert("RGBA"); pic.putalpha(int(255 * k)); img.alpha_composite(pic)
        img.alpha_composite(Image.new("RGBA", (W, H), DEEP + (int(dark * k),)))
    return fn


def votes(img, t, k, t0):
    """April 2026 division: 298 ayes, 230 noes, needed 352 (2/3 of 528)."""
    x0, y0, wmax, gap = (300, 420, 1250, 200) if WIDE else (110, 900, 820, 240)
    full = 400
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rows = [("PAKSH (Ayes)", 298, GREEN), ("VIPAKSH (Noes)", 230, RED)]
    for i, (nm, v, col) in enumerate(rows):
        q = ease_out(max(0.0, min(1.0, (t - t0 - i * 0.4) / 0.9)))
        if q <= 0:
            continue
        y = y0 + i * gap
        d.text((x0, y - 22), nm, font=mk.MONT(42, 900), anchor="ls", fill=col + (int(255 * k),))
        w = wmax * v / full * q
        d.rounded_rectangle((x0, y, x0 + max(w, 30), y + 80), 40, fill=col + (int(255 * k),))
        d.text((x0 + max(w, 30) - 24, y + 40), f"{int(v * q)}", font=mk.MONT(48, 900), anchor="rm", fill=NAVY)
    qn = ramp(t, t0 + 1.3, t0 + 1.8)
    if qn > 0:
        xn = x0 + wmax * 352 / full
        d.line((xn, y0 - 70, xn, y0 + gap + 110), fill=YELLOW + (int(255 * qn * k),), width=8)
        d.text((xn - 10, y0 + gap + 130), "ZAROORI: 352 (2/3)", font=mk.MONT(40, 900), anchor="rt",
               fill=YELLOW + (int(255 * qn * k),), stroke_width=4, stroke_fill=NAVY)
    img.alpha_composite(lay)


QV = P(V(80.5, 19.5, 44, 52, 0), V(81.5, 21.0, 25, 62, 0))          # whole India, tilted
QV2 = P(V(81.0, 19.5, 41, 56, 4), V(81.5, 20.5, 23, 66, 4))
BIG_STATES = [("Uttar Pradesh", ORANGE), ("Maharashtra", CYAN), ("West Bengal", GREEN), ("Bihar", YELLOW),
              ("Tamil Nadu", VIOLET), ("Madhya Pradesh", (255, 120, 150)), ("Karnataka", (120, 220, 220)),
              ("Gujarat", (255, 170, 90)), ("Rajasthan", (170, 130, 255)), ("Andhra Pradesh", (255, 120, 90)),
              ("Odisha", (90, 200, 255)), ("Kerala", (150, 230, 100)), ("Telangana", (255, 210, 80)),
              ("Assam", (120, 230, 150)), ("Jharkhand", (200, 160, 255)), ("Punjab", (255, 150, 60))]

SCENES = [
    # 1 — hook: today's 543 seats
    scene(1, ("color",), items=[
        custom(0.0, kb(PH_AIR, (1.0, 1.4), (0.5, 0.5), (0.45, 0.5), 165, 3.6)),
        big((1, 0, -0.3), "{y}AAJ{/} Lok Sabha mein pesh hone wala…", "top", 70),
        big((1, 0, -0.3), "{o}SABSE BADA BILL!", "top2", 100),
        custom((1, 0, 0.3), hemi(543, label="543", sub="Lok Sabha · aaj")),
        pill((1, 0, 1.6), "543 → 816?", P((1600, 430), (540, 1540)), 64, YELLOW),
    ], src="Lok Sabha: 543 elected seats · " + PIB),
    # 2–4 — the bill
    scene(2, ("color",), items=[
        custom(0.0, kb(PH_TOP, (1.0, 1.25), (0.5, 0.5), (0.5, 0.62), 150, 7.0, card=(540, 1450, 960, 540))),
        stamp((2, 1), "SPECIAL SESSION", YELLOW, "top", 900, 180),
        date((2, 1, 0.4), "SANSAD", "30 NOV", "– 3 DEC 2026", ORANGE, P((620, 640), (540, 690)), 1.0),
        tag(2, "CONSTITUTION AMENDMENT BILL", "132nd", "2026", CYAN, P((1300, 640), (540, 985))),
        pill((2, 1, 1.4), "Abhi sirf PESH hoga — kanoon nahi", P((960, 980), (540, 1110)), 46, WHITE),
    ], src=SRC_BILL + " · " + PIB),
    # 5–7 — every state ×1.5 on the map
    scene(5, "map", cam=[(0.0, QV), (1.0, QV2)], items=[
        *[fill((5, 0, 0.12 * i), s, c) for i, (s, c) in enumerate(BIG_STATES)],
        stamp((5, 0, 0.3), "HAR STATE ×1.5", YELLOW, "top", 860, 170),
        pill([6, (5, 0, 1.4)], "543 → ~816 seats", P((1500, 720), (540, 1560)), 64, YELLOW),
        pill((6, 1), "Max limit: 550 → 850", P((1500, 830), (540, 1680)), 48, WHITE),
        fill([7, (5, 0, 2.0)], "Uttar Pradesh", ORANGE, "UP 80→120"),
        fill([(7, 1), (5, 0, 2.4)], "Bihar", YELLOW, "Bihar 40→60"),
        fill([(7, 2), (5, 0, 2.8)], "Kerala", (150, 230, 100), "Kerala 20→30"),
    ], src=SRC_MAP),
    # 8 — State Assemblies (long)
    scene(8, ("color",), items=[
        stamp(8, "VIDHAN SABHA", CYAN, "top", 820, 170),
        count((8, 1), 650, "max {:,.0f} seats", "center", 96, YELLOW),
        pill((8, 1, 0.8), "Abhi limit: 500 · Article 170", "bottom2", 52, WHITE),
    ], src="Source: DD News · Insights (132nd Amendment Bill, Art. 170)"),
    # 9–11 — the real reason: women's reservation
    scene(9, ("color",), items=[
        custom(0.0, kb(PH_FRONT, (1.08, 1.3), (0.38, 0.62), (0.55, 0.5), 160, 8.0)),
        stamp([9, 11], "MAHILA AARAKSHAN", ORANGE, "top", 940, 190),
        big([10, (11, 1)], "{y}Nari Shakti Vandan Adhiniyam", "top2", 64),
        tag([(10, 1), (11, 1, 0.6)], "CONSTITUTION AMENDMENT", "106th", "2023", VIOLET, P((960, 380), (540, 700))),
        count([(10, 1, 0.6), (11, 1, 1.0)], 33, "{:,.0f}% seats", P((960, 640), (540, 960)), 120, ORANGE),
        pill([(10, 1, 1.2), (11, 1, 1.6)], "Lok Sabha + Vidhan Sabha", "bottom2", 56, WHITE),
    ], src=SRC_WOMEN + " · " + PIB),
    # 12–17 — 1 in 3 seats; today only 74
    scene(12, ("color",), items=[
        big([12, 14], "Har {o}3 mein se 1{/} seat — mahila", "top", 72, until=[15, 16]),
        custom([12, 14], hemi(816, women=272, label="~273", sub="mahila seats (816 mein se)"), until=[15, 16]),
        big([15, 16], "Aaj: sirf {o}74{/} mahila MP", "top", 76),
        custom([15, 16], hemi(543, women=74, label="74", sub="~14% · 18th Lok Sabha")),
        pill(17, "SC/ST seats ke andar bhi 1/3 mahila", "top2", 52, WHITE),
    ], src=SRC_WOMEN),
    # 18–22 — rules + timeline
    scene(18, ("color",), items=[
        stamp(18, "ROTATION", CYAN, P((560, 300), (540, 420)), 560, 160, until=[19, 20]),
        pill((18, 1), "15 saal ke liye", P((1360, 300), (540, 580)), 60, YELLOW, until=[19, 20]),
        pill([19, 20], "Lok Sabha + Vidhan Sabha: HAAN", P((960, 380), (540, 700)), 52, GREEN, until=21),
        xstamp([(19, 0, 0.5), (20, 0, 0.5)], "RAJYA SABHA", P((960, 560), (540, 930)), until=21),
        pill([(19, 1), (20, 0, 1.2)], "Rajya Sabha & Vidhan Parishad: lagu NAHI", P((960, 720), (540, 1150)), 48, WHITE, until=21),
        date(21, "LAGU", "16 APR", "2026", GREEN, P((620, 580), (540, 760)), 1.0, until=22),
        date((21, 1), "TARGET", "2029", "LS chunav", ORANGE, P((1300, 580), (540, 1180)), 1.0, until=22),
        stamp(22, "SEAT SHARE FREEZE", CYAN, "center", 900, 180),
        pill((22, 1), "2051 tak", "bottom2", 70, YELLOW),
    ], src="Source: 106th Amendment Act, 2023 · LiveLaw · Insights (132nd Amendment Bill)"),
    # 23–25 — April 2026 defeat; still only a proposal
    scene(23, ("color",), items=[
        custom(0.0, kb(PH_SIDE, (1.0, 1.2), (0.6, 0.4), (0.6, 0.55), 175, 8.0)),
        big([23, 24], "{y}APRIL 2026{/} — aisa bill FAIL", "top", 70),
        custom([(23, 0, 0.3), (24, 0, 0.3)], votes),
        stamp([(23, 1), (24, 0, 1.6)], "54 VOTE KAM", RED, P((960, 900), (540, 1500)), 620, 160),
        pill([25, (24, 4)], "Abhi sirf PRASTAV — 2/3 majority chahiye", P((960, 1010), (540, 1700)), 46, WHITE),
    ], src=SRC_VOTE + " · " + PIB),
    # 26–29 — exam question (+ answer in the long cut) and the end card
    scene(26, "map", dim=90, cam=[(0.0, QV), (1.0, QV2)], items=[
        quiz([26, 27], "Lok Sabha seats ka freeze 2026 tak", "kis Amendment ne badhaya?",
             ("42nd", "84th", "91st", "106th"), 1, reveal=29, answer_text="B) 84th (2001)"),
    ], src="Source: PRS Legislative Research · Map: Natural Earth (India's official view)"),
]
