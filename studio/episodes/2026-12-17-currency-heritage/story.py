"""Monuments on Indian currency notes — a drawn note (plain outline, not a copy of the RBI design) flips over into a
real photo of the monument on its back, with a mini India map pin for the state. Parvati voice at 1.1×.
Short (9:16): lines 1 2 3 5 7 9 10 11 14 15 18 · YouTube (16:9): lines 1–13, 16, 17.
Quiz answer (B Saraswati) is never shown or said before line 16 (long only)."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
from mapkit import ease, ease_out, ramp, lerp
import scenes as S
from scenes import *          # noqa: F401,F403

HIGHLIGHT = {}
BORDERS = []
ZOOMS = []
END_CREDIT = ("RBI · UNESCO / Ministry of Culture · Photos: Wikimedia Commons · Map: Natural Earth (India's official view)")


def P(w, t):
    return {"w": w, "t": t}


# base colours of the notes (RBI) — used only as a tint for a plain drawn outline
NOTE = {10: (150, 96, 62), 20: (196, 204, 88), 50: (70, 186, 222), 100: (172, 156, 222), 200: (250, 196, 50),
        500: (150, 152, 146), 2000: (206, 62, 150)}
SITES = [  # (denomination, photo, title, state for the pin, (lon, lat), sub line)
    (10, "konark.jpg", "SUN TEMPLE, KONARK", "Odisha", (86.09, 19.89), "Odisha · UNESCO 1984"),
    (20, "ellora.jpg", "ELLORA CAVES", "Maharashtra", (75.18, 20.03), "Maharashtra · UNESCO 1983"),
    (50, "hampi.jpg", "HAMPI STONE CHARIOT", "Karnataka", (76.47, 15.34), "Karnataka · UNESCO 1986"),
    (100, "ranikivav.jpg", "RANI KI VAV", "Gujarat", (72.10, 23.86), "Patan, Gujarat · UNESCO 2014"),
    (200, "sanchi.jpg", "SANCHI STUPA", "Madhya Pradesh", (77.74, 23.48), "Madhya Pradesh · UNESCO 1989"),
    (500, "redfort.jpg", "RED FORT", "Delhi", (77.24, 28.66), "Delhi · UNESCO 2007"),
]

# layout per aspect
CARD = (1000, 666) if WIDE else (960, 640)
CXY = (660, 610) if WIDE else (540, 1000)
TITLE = (960, 110) if WIDE else (540, 400)
XTRA = P((660, 222), (540, 515))
XTRA2 = P((660, 222), (540, 590))


def rs(d):
    return f"₹{d:,}"


# ── drawn note (outline only: colour band, waves, big numeral, "?" where the motif sits) ─────────────
@lru_cache(16)
def note_sprite(d, w, h, mark="?"):
    col = NOTE[d]
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(s)
    r = int(h * 0.06)
    base = tuple(int(lerp(c, 255, 0.55)) for c in col)
    dr.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=base + (255,))
    for k in range(18):                                   # soft wavy guilloche-like lines (generic)
        y0 = h * (0.1 + 0.8 * k / 17)
        pts = [(x, y0 + 10 * math.sin(x / w * 6 * math.pi + k * 0.7)) for x in range(0, w, 8)]
        dr.line(pts, fill=col + (90,), width=2)
    dr.rounded_rectangle((0, 0, w - 1, h - 1), r, outline=col + (255,), width=10)
    dr.rounded_rectangle((18, 18, w - 19, h - 19), r - 8, outline=(255, 255, 255, 160), width=3)
    f = mk.MONT(int(h * 0.2), 900)
    dr.text((40, 34), rs(d), font=f, anchor="la", fill=mk.NAVY)
    dr.text((w - 40, h - 34), rs(d), font=f, anchor="rd", fill=mk.NAVY)
    cx, cy, rr = w * 0.5, h * 0.55, h * 0.27                 # motif window
    dr.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(255, 255, 255, 200), outline=col + (255,), width=8)
    dr.text((cx, cy), mark, font=mk.MONT(int(rr * 1.3), 900), anchor="mm", fill=col)
    sh = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 54, 40 + w, 54 + h), r, fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(16)); sh.alpha_composite(s, (40, 40))
    return sh


def squash(sp, fx):
    """Horizontal flip squash (fx 0..1)."""
    w = max(2, int(sp.width * fx))
    return sp.resize((w, sp.height), Image.BICUBIC)


# ── mini India map with a pin ─────────────────────────────────────────
MW = 330 if WIDE else 300


@lru_cache(8)
def mini_map(state, lon, lat):
    lon0, lon1, la0, la1 = 67.5, 98.0, 6.0, 37.5
    y0, y1 = mk.merc(la0), mk.merc(la1)
    sc = MW / (lon1 - lon0); mh = int((y1 - y0) * sc)
    pad = 24
    im = Image.new("RGBA", (MW + 2 * pad, mh + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 28, fill=(8, 18, 48, 215), outline=(255, 255, 255, 120), width=3)

    def px(x, y):
        return pad + (x - lon0) * sc, pad + (y1 - mk.merc(y)) * sc

    def polys(g):
        return g.geoms if hasattr(g, "geoms") else [g]
    for g in polys(mk.BYNAME["India"]):
        d.polygon([px(x, y) for x, y in g.exterior.coords], fill=(255, 214, 150, 235), outline=(255, 245, 225, 255))
    try:
        for g in polys(S.state_geom(state)):
            d.polygon([px(x, y) for x, y in g.exterior.coords], fill=mk.ORANGE + (255,), outline=(255, 255, 255, 255))
    except Exception:
        pass
    x, y = px(lon, lat)
    d.ellipse((x - 13, y - 13, x + 13, y + 13), fill=mk.RED + (255,), outline=(255, 255, 255, 255), width=4)
    return im


def mini_xy():
    return (1590, 700) if WIDE else (W - 205, 1560)


# ── per-note scene: note → flip → photo card, title, pin ───────────────
def note_parts(d, photo, title, state, ll, sub, line, label=None):
    flip = (line, 0, 0.55)

    def bg(img, t, k, t0):
        tf = S.T(flip)
        q = ramp(t, tf + 0.1, tf + 0.6)
        if q > 0:
            b = S.blurred_bg(photo, 0.58)
            if q < 1:
                b = b.copy(); b.putalpha(int(255 * q))
            img.alpha_composite(b)

    def card(img, t, k, t0):
        tf = S.T(flip)
        cw, ch = CARD
        x, y = CXY
        if t < tf:                                        # note slides in
            u = ease_out((t - t0 + 0.1) / 0.4)
            put(img, note_sprite(d, cw, int(cw * 0.45)), lerp(x + (900 if WIDE else 700), x, u), y, k)
        elif t < tf + 0.36:                               # flip
            u = (t - tf) / 0.36
            if u < 0.5:
                put(img, squash(note_sprite(d, cw, int(cw * 0.45)), 1 - 2 * u), x, y, 1.0)
            else:
                put(img, squash(S.photo_card(photo, cw, ch), 2 * u - 1), x, y, 1.0)
        else:
            q = (t - tf) / 6.0
            put(img, S.photo_card(photo, cw, ch, lerp(1.0, 1.1, min(q, 1))), x, y, 1.0, pop(t, tf + 0.36, 0.25, 0.08))
            ka = ramp(t, tf + 0.4, tf + 0.7)
            # small note badge on the card corner
            nb = note_sprite(d, 300, 135, "")
            put(img, nb, x - cw / 2 + 120, y - ch / 2 + 40, ka, 0.85)
            cr = S.cred_text(photo)
            if cr:
                sp = rich_sprite(cr, 17, 650, 4)
                put(img, sp, x, y + ch / 2 + 48, 0.85 * ka, min(1, (cw + 40) / sp.width))
            if label:
                pill_xy(img, label, 30, WHITE, x + cw / 2 - 190, y + ch / 2 - 30, ka)
            if state:
                put(img, mini_map(state, *ll), *mini_xy(), ka, pop(t, tf + 0.5, 0.3, 0.12))
            if sub:
                bx, by = (1590, 1000) if WIDE else (380, 1580)
                pill_xy(img, sub, 36 if WIDE else 38, YELLOW, bx, by, ka, pop(t, tf + 0.5, 0.3, 0.12))

    def head(img, t, k, t0):
        tf = S.T(flip)
        if t < tf + 0.2:
            big_text(img, f"{{o}}{rs(d)}{{/}} ke peeche kya hai?", 80 if WIDE else 84, *TITLE, k)
        else:
            kk = ramp(t, tf + 0.2, tf + 0.45)
            big_text(img, f"{{y}}{rs(d)}{{/}} · {title}", 70 if WIDE else 64, *TITLE, kk, pop(t, tf + 0.2), MAXW)
    return bg, card, head


def note_scene(d, photo, title, state, ll, sub, line, extra=None):
    bg, card, head = note_parts(d, photo, title, state, ll, sub, line)
    items = [custom(line, bg), custom(line, card), custom(line, head)]
    return scene(line, ("color",), items=items + list(extra or []), src="Source: RBI (note motifs) · UNESCO years: Ministry of Culture / UNESCO")


# ── hook: six notes fan out, each with a "?" ───────────────────────────
def hook_fan(img, t, k, t0):
    ds = [10, 20, 50, 100, 200, 500]
    cx, cy = (W / 2, 600) if WIDE else (W / 2, 1050)
    nw = 560 if WIDE else 470
    for i, d in enumerate(ds):
        u = ease_out(ramp(t, t0 + 0.08 * i, t0 + 0.08 * i + 0.5))
        ang = lerp(0, (i - 2.5) * 11, u)
        sp = note_sprite(d, nw, int(nw * 0.45)).rotate(-ang, Image.BICUBIC, expand=True)
        rad = 380 if WIDE else 330
        dx = math.sin(math.radians(ang)) * rad
        dy = (1 - math.cos(math.radians(ang))) * rad
        put(img, sp, cx + dx, cy + dy + lerp(400, 0, u), k * min(1, u * 2))
    tq = S.T((1, 1))
    if tq is not None and t > tq:
        S.shockwave(img, cx, cy, t, tq, YELLOW, 520)


# ── recap grid (long, line 12) ────────────────────────────────────────
def recap_grid(img, t, k, t0):
    t1 = S.T(("end", 12)) or t0 + 8
    n = len(SITES)
    cw, ch = 470, 300
    for i, (d, ph, title, st, ll, sub) in enumerate(SITES):
        ti = lerp(t0 + 1.1, t1 - 0.6, i / (n - 1))
        if t < ti - 0.1:
            continue
        x, y = 360 + (i % 3) * 600, 330 + (i // 3) * 430
        put(img, S.photo_card(ph, cw, ch), x, y, ramp(t, ti - 0.1, ti + 0.15), pop(t, ti - 0.1, 0.3, 0.15))
        pill_xy(img, f"{rs(d)} · {title.split(',')[0].title() if d != 50 else 'Hampi Chariot'}", 34, NOTE[d] if d != 500 else WHITE,
                x, y + ch / 2 + 40, ramp(t, ti - 0.1, ti + 0.15))


def answer_note(img, t, k, t0):
    pill_xy(img, "Patan · Saraswati nadi ke kinare", 40, WHITE, 560, H - 140, k)


SCENES = [
    # 1 — hook: six notes fan out with "?"
    scene(1, ("color",), items=[
        custom(1, hook_fan),
        *([big(1, "Har note ke peeche… ek {y}UNESCO SITE!{/}", P((1010, 120), (540, 450)), 66)] if WIDE else
          [big(1, "Har note ke peeche…", P((1010, 120), (540, 420)), 84),
           big(1, "ek {y}UNESCO SITE!{/}", P((1010, 120), (540, 540)), 100)]),
        pill((1, 1), "Aapko kitni pata hain?", "bottom", 54, YELLOW, shock=True),
    ]),
    note_scene(*SITES[0], 2),
    note_scene(*SITES[1], 3, extra=[pill(4, "34 mandir + math · ek hi chattan kaat kar", XTRA, 38, WHITE)]),
    note_scene(*SITES[2], 5, extra=[pill(6, "Vijayanagara ki rajdhani · 1565 mein loot", XTRA, 38, WHITE)]),
    note_scene(*SITES[3], 7, extra=[pill((7, 2), "Mandir nahi · 11vi sadi ki BAAVDI (stepwell)", XTRA, 36, WHITE, until=8),
                                    pill(8, "Ek raja ki yaad mein · 7 manzil gehri", XTRA2, 36, YELLOW)]),
    note_scene(*SITES[4], 9),
    note_scene(*SITES[5], 10),
    # 11 — bonus: ₹2000 Mangalyaan, withdrawn
    scene(11, ("color",), items=[
        *[custom(11, f) for f in note_parts(2000, "mangalyaan.jpg", "MANGALYAAN", None, None, None, 11,
                                            label="Illustration (artist's concept)")[:2]],
        big(11, "{o}BONUS:{/} {y}₹2000{/} · MANGALYAAN", "top", 70 if WIDE else 64),
        xstamp((11, 2), "WAPAS LIYA GAYA", P((1560, 640), (540, 1530))),
        pill((11, 2), "RBI · May 2023", P((1560, 760), (540, 1650)), 34, WHITE),
    ], src="Source: RBI (₹2000 withdrawal announced May 2023)"),
    # 12 — recap (long)
    scene(12, ("color",), items=[
        custom(12, recap_grid),
        big(12, "{y}6 NOTES{/} · {o}6 HERITAGE{/}", "top", 72),
    ], src="Source: RBI · UNESCO"),
    # 13–16 — exam question on the stepwell photo
    scene(13, ("photo", "ranikivav_walls.jpg", 0.62), items=[
        quiz(13, "Rani ki Vav kis nadi", "ke kinare bani hai?", ("Sabarmati", "Saraswati", "Narmada", "Mahi"), 1,
             reveal=16, answer_text="B) SARASWATI"),
        quiz(14, "Rani ki Vav kis nadi", "ke kinare bani hai?", ("Sabarmati", "Saraswati", "Narmada", "Mahi"), 1),
        custom(16, answer_note),
    ]),
]
