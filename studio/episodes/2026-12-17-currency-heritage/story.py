"""Monuments on Indian currency notes — a drawn note (plain outline, not a copy of the RBI design) flips over into a
real photo of the monument on its back, with a mini India map pin for the state. Parvati voice at 1.1×.
Short (9:16): lines 1 2 3 5 7 9 10 11 14 15 18 · YouTube (16:9): lines 1–13, 16, 17.
Quiz answer (B Saraswati) is never shown or said before line 16 (long only)."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter, ImageChops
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


# ── real notes: RBI's own published SPECIMEN images (reverse side, assets/notes/<d>.png) ─────────────
import numpy as np
from pathlib import Path
NOTES = Path(__file__).parent / "assets" / "notes"
MOTIF = {10: (0.66, 0.50), 20: (0.64, 0.52), 50: (0.67, 0.50), 100: (0.66, 0.50), 200: (0.66, 0.52),
         500: (0.62, 0.50), 2000: (0.66, 0.50)}          # centre of the monument on each note (fraction)


@lru_cache(16)
def note_img(d):
    return Image.open(NOTES / f"{d}.png").convert("RGBA")


@lru_cache(32)
def note_scaled(d, w):
    im = note_img(d)
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def _coeffs(dst, src):
    A = []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y]); A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    return np.linalg.solve(np.array(A, float), np.array(src, float).reshape(8)).tolist()


def persp_note(d, w, ry=0.0, rx=0.0, rz=0.0, sheen=None):
    """Note of width w, tilted in 3D (degrees), with a soft drop shadow and an optional light sweep (0..1)."""
    src = note_scaled(d, w); h = src.height
    pts = []
    cy_, sy_ = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cx_, sx_ = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cz_, sz_ = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    f = 2.4 * w
    for X, Y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x, y, z = X * cy_, Y, -X * sy_                      # yaw
        y, z = y * cx_ - z * sx_, y * sx_ + z * cx_         # pitch
        x, y = x * cz_ - y * sz_, x * sz_ + y * cz_         # roll
        k = f / (f + z); pts.append((x * k, y * k))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    m = 60
    ox, oy = min(xs) - m, min(ys) - m
    W_, H_ = int(max(xs) - ox + m), int(max(ys) - oy + m)
    dst = [(x - ox, y - oy) for x, y in pts]
    face = src
    if sheen is not None and 0 < sheen < 1:              # diagonal light sweep across the paper
        face = src.copy(); g = Image.new("L", src.size, 0); gd = ImageDraw.Draw(g)
        cxs = lerp(-0.3, 1.3, sheen) * w
        for i in range(-90, 91, 6):
            gd.line([(cxs + i - h * 0.4, 0), (cxs + i + h * 0.4, h)], fill=int(70 * (1 - abs(i) / 90)), width=7)
        g = g.filter(ImageFilter.GaussianBlur(10))
        wl = Image.new("RGBA", src.size, (255, 250, 235, 0)); wl.putalpha(ImageChops.multiply(g, src.getchannel("A")))
        face.alpha_composite(wl)
    out = face.transform((W_, H_), Image.PERSPECTIVE, _coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)
    sh = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 10, y + 26) for x, y in dst], fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(22)); sh.alpha_composite(out)
    return sh, (-ox, -oy)          # sprite + where the note centre sits inside it


def put_note(img, d, w, cx, cy, alpha=1.0, **kw):
    sp, (ax, ay) = persp_note(d, w, **kw)
    put(img, sp, cx + sp.width / 2 - ax, cy + sp.height / 2 - ay, alpha)


def note_push(img, d, cx, cy, w, fx, fy, alpha=1.0):
    """Flat note drawn with point (fx, fy) of the note at screen (cx, cy) and width w px — crops before resizing."""
    src = note_img(d); sw, shh = src.size; h = w * shh / sw
    x0, y0 = cx - fx * w, cy - fy * h                      # note's top-left on screen
    vx0, vy0, vx1, vy1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if vx1 <= vx0 or vy1 <= vy0:
        return
    k = sw / w
    crop = src.crop((int((vx0 - x0) * k), int((vy0 - y0) * k), int(math.ceil((vx1 - x0) * k)), int(math.ceil((vy1 - y0) * k))))
    crop = crop.resize((int(vx1 - vx0), int(vy1 - vy0)), Image.BICUBIC)
    if alpha < 1:
        crop.putalpha(crop.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(crop, (int(vx0), int(vy0)))


@lru_cache(4)
def spotlight():
    g = Image.new("RGBA", (W, H), (5, 12, 34, 255)); d = ImageDraw.Draw(g)
    cx, cy = (W * 0.42, H * 0.5) if WIDE else (W / 2, H * 0.5)
    R = max(W, H) * 0.7
    for i in range(40, 0, -1):
        r = R * i / 40; c = int(lerp(52, 5, i / 40))
        d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=(c // 2 + 4, c // 2 + 10, c + 24, 255))
    return g.filter(ImageFilter.GaussianBlur(40))


def gold_dust(img, t, n=46, seed=3):
    rnd = np.random.default_rng(seed)
    xs, ys, sp, sz = rnd.random(n), rnd.random(n), 0.02 + 0.05 * rnd.random(n), 2 + 4 * rnd.random(n)
    d = ImageDraw.Draw(img)
    for x, y, v, r in zip(xs, ys, sp, sz):
        yy = ((y - v * t) % 1.0) * H; xx = (x + 0.02 * math.sin(t * 0.7 + x * 9)) * W
        a = int(90 + 90 * math.sin(t * 2 + x * 20))
        d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 214, 120, max(0, a)))


def classy_bg(img, t, k, t0):
    img.alpha_composite(spotlight()); gold_dust(img, t)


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
    flip = (line, 0, 0.78)

    def bg(img, t, k, t0):
        tf = S.T(flip)
        classy_bg(img, t, k, t0)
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
        wn = 980 if WIDE else 940
        hn = wn * note_img(d).height / note_img(d).width
        fx, fy = MOTIF[d]
        tp = max(t0 + 0.6, tf - 0.55)                   # push-in starts
        if t < tp:                                       # glide in, tilted in 3D, light sweep, gentle float
            u = ease_out(ramp(t, t0 - 0.05, min(t0 + 0.75, tp - 0.1)))
            v = ease(ramp(t, t0 + 0.5, tp))
            ry = lerp(lerp(40, 12, u), 0, v); rx = lerp(lerp(14, 5, u), 0, v); rz = lerp(lerp(-9, -3, u), 0, v)
            fl = 8 * math.sin((t - t0) * 2.2) * (1 - v)
            put_note(img, d, wn, lerp(x + (520 if WIDE else 380), x, u), y + lerp(260, 0, u) + fl, min(1, u * 1.6) * k,
                     ry=ry, rx=rx, rz=rz, sheen=ramp(t, t0 + 0.3, t0 + 1.2))
        nk = 1 - ramp(t, tf - 0.1, tf + 0.25)
        if t >= tp and nk > 0:                           # push into the monument on the note
            e = ease(ramp(t, tp, tf + 0.25))
            mx, my = x + (fx - 0.5) * wn, y + (fy - 0.5) * hn
            note_push(img, d, lerp(mx, x, e), lerp(my, y, e), wn * lerp(1, 2.6, e), fx, fy, nk)
        q = ramp(t, tf - 0.15, tf + 0.4)
        if q > 0:                                        # real photo dissolves out of the note's motif
            z = lerp(1.35, 1.0, ease_out(q)) + 0.06 * min(1, max(0, t - tf) / 6)
            put(img, S.photo_card(photo, cw, ch, z), x, y, q, lerp(1.12, 1.0, ease_out(q)))
        if t > tf + 0.3:
            ka = ramp(t, tf + 0.3, tf + 0.65)
            put_note(img, d, 280, x - cw / 2 + 110, y - ch / 2 + 20, ka, ry=-16, rz=-6)   # real note as a badge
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
        if t < tf - 0.1:
            big_text(img, f"{{o}}{rs(d)}{{/}} ke peeche…", 80 if WIDE else 88, TITLE[0], TITLE[1] + lerp(30, 0, ease_out(ramp(t, t0, t0 + 0.5))), k * ramp(t, t0, t0 + 0.4))
        else:
            kk = ramp(t, tf - 0.1, tf + 0.2)
            big_text(img, f"{{y}}{rs(d)}{{/}} · {title}", 70 if WIDE else 64, *TITLE, kk, pop(t, tf - 0.1), MAXW)
    return bg, card, head


def note_scene(d, photo, title, state, ll, sub, line, extra=None):
    bg, card, head = note_parts(d, photo, title, state, ll, sub, line)
    items = [custom(line, bg), custom(line, card), custom(line, head)]
    return scene(line, ("color",), items=items + list(extra or []), src="Source: RBI (note motifs) · UNESCO years: Ministry of Culture / UNESCO")


# ── hook: six notes fan out, each with a "?" ───────────────────────────
def hook_fan(img, t, k, t0):
    classy_bg(img, t, k, t0)
    ds = [10, 20, 50, 100, 200, 500]
    cx, cy = (W / 2, 640) if WIDE else (W / 2 + 20, 1060)
    nw = 640 if WIDE else 600
    rad = 460 if WIDE else 340
    for i, d in enumerate(ds):
        u = ease_out(ramp(t, t0 + 0.1 * i, t0 + 0.1 * i + 0.8))
        ang = (i - 2.5) * 10
        dx = math.sin(math.radians(ang)) * rad
        dy = (1 - math.cos(math.radians(ang))) * rad
        put_note(img, d, nw, cx + dx, cy + dy + lerp(-900, 0, u), k * min(1, u * 1.5),
                 ry=lerp(55, 6, u), rx=lerp(25, 8, u), rz=ang + lerp(25, 0, u),
                 sheen=ramp(t, t0 + 0.9 + 0.08 * i, t0 + 1.8 + 0.08 * i))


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
        pill((1, 1), "Aapko kitni pata hain?", "bottom", 54, YELLOW),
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
