"""Cheetahs in India after Kuno — Project Cheetah, Africa → MP arrows, 66 count, India-born share, 3 homes. Parvati voice.
Short (9:16): lines 1 2 3 4 6 7 8 9 12 13 16 · YouTube (16:9): lines 1–11, 14, 15.
Quiz answer (B 4 Dec) is never shown or said before line 14 (long only)."""
import math
from PIL import Image, ImageDraw, ImageEnhance
import mapkit as mk
from mapkit import ease, ramp, lerp
import scenes as S
from scenes import *          # noqa: F401,F403

KUNO, GANDHI, VDTR = (77.40, 25.75), (75.55, 24.65), (79.30, 23.55)
NAMIBIA, SAFRICA, BOTSWANA = (16.65, -20.45), (26.5, -28.0), (24.5, -22.3)
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(-25.0, 135.0, -45.0, 45.0), (72.5, 82.5, 21.0, 28.5)]
END_CREDIT = ("PIB · MoEFCC · NTCA · Map: Natural Earth (India's official view) · Photos: Wikimedia Commons")


def arc(a, b, bend=0.22, n=48):
    """Curved flight line a → b (lon, lat), bowed to the left of travel."""
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    cx, cy = mx - dy * bend, my + dx * bend
    return [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * cx + u * u * x1,
             (1 - u) ** 2 * y0 + 2 * (1 - u) * u * cy + u * u * y1) for u in (i / (n - 1) for i in range(n))]


def P(w, t):
    return {"w": w, "t": t}


INDIA = P(V(80.0, 22.0, 40, 88, 0), V(80.0, 22.5, 30, 88, 0))
INDIA_TILT = P(V(79.0, 20.5, 34, 62, -12), V(79.0, 21.0, 26, 62, -12))
WORLD = P(V(46.0, -5.0, 140, 88, 0), V(48.0, -2.0, 74, 88, 0))
MP = P(V(77.6, 24.6, 8.5, 62, -8), V(77.6, 24.8, 6.5, 62, -8))
KUNO_V = P(V(77.4, 25.4, 5.0, 60, 8), V(77.4, 25.5, 4.0, 60, 8))


def blur_bg(name, dark=0.55, gray=False):
    def fn(img, t, k, t0):
        bg = S.blurred_bg(name, dark)
        if gray:
            bg = ImageEnhance.Color(bg.convert("RGB")).enhance(0.0).convert("RGBA")
        if k < 1:
            bg = bg.copy(); bg.putalpha(int(255 * k))
        img.alpha_composite(bg)
    return fn


def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5, dur=6.0, credit=None, gray=False):
    def fn(img, t, k, t0):
        im = S.photo(name)
        q = min(1.0, max(0.0, (t - t0) / dur))
        z = lerp(z0, z1, q)
        sc = max(W / im.width, H / im.height) * z
        cw, ch = W / sc, H / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        if gray:
            pic = ImageEnhance.Color(pic.convert("RGB")).enhance(0.0).convert("RGBA")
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


def hook_run(gray):
    """Running cheetah. Wide: full frame. Vertical: big card over a blurred copy, sliding right like it is running."""
    if WIDE:
        return full_photo("running.jpg", 1.04 if gray else 1.18, 1.12 if gray else 1.30, 0.6, 0.5, 2.5,
                          None if gray else "REAL PHOTO · Cheetah", gray=gray)

    def fn(img, t, k, t0):
        bg = S.blurred_bg("running.jpg", 0.5)
        card = S.photo_card("running.jpg", 980, 584, 1.0 + 0.08 * min(1, (t - t0) / 3))
        if gray:
            bg = ImageEnhance.Color(bg.convert("RGB")).enhance(0.0).convert("RGBA")
            card = Image.merge("RGBA", (*ImageEnhance.Color(card.convert("RGB")).enhance(0.0).split(), card.split()[3]))
        if k < 1:
            bg = bg.copy(); bg.putalpha(int(255 * k))
        img.alpha_composite(bg)
        dx = lerp(-70, 50, ease(min(1, max(0, (t - t0) / 3.0))))
        put(img, card, W / 2 + dx, 960, k)
        img.alpha_composite(S.vignette())
        if not gray:
            pill_xy(img, "REAL PHOTO · Cheetah", 32, WHITE, W / 2, 1640, k)
            sp = rich_sprite(S.cred_text("running.jpg"), 18, 650, 4)
            put(img, sp, W / 2, 1688, 0.9 * k, min(1, (W - 120) / sp.width))
    return fn


def born_grid(img, t, k, t0):
    """66 cheetah dots: 19 founders/arrivals (white) then 47 India-born light up orange one after another."""
    cols = 11 if WIDE else 8
    rows = math.ceil(66 / cols)
    r = 26 if WIDE else 32
    gap = 70 if WIDE else 92
    gw, gh = (cols - 1) * gap, (rows - 1) * gap
    cx, cy = W / 2, (H * 0.56) if WIDE else 1080
    d = ImageDraw.Draw(img)
    n_on = int(47 * ease(min(1, max(0, (t - t0 - 0.4) / 2.2))))
    for i in range(66):
        x = cx - gw / 2 + (i % cols) * gap
        y = cy - gh / 2 + (i // cols) * gap
        a = int(255 * k * ramp(t, t0 + i * 0.012, t0 + 0.25 + i * 0.012))
        if i >= 19 and i - 19 < n_on:
            col = ORANGE
        else:
            col = (230, 235, 245)
        d.ellipse((x - r, y - r, x + r, y + r), fill=col + (a,))
        d.ellipse((x - r * 0.35, y - r * 0.55, x - r * 0.05, y - r * 0.25), fill=(14, 27, 64, int(a * 0.5)))
        d.ellipse((x + r * 0.05, y - r * 0.55, x + r * 0.35, y - r * 0.25), fill=(14, 27, 64, int(a * 0.5)))
    if n_on > 0:
        yb = cy + gh / 2 + (90 if WIDE else 120)
        pill_xy(img, f"INDIA mein paida: {n_on}", 46 if WIDE else 52, ORANGE, cx, yb, k)
        if n_on >= 47:
            pill_xy(img, "~70%", 40 if WIDE else 46, YELLOW, cx, yb + (80 if WIDE else 96), k)


def target_bar(img, t, k, t0):
    """Scale 0–80: target band 60–70 (by 2032), live counter climbing to 66 inside it."""
    x0 = 160 if WIDE else 90
    x1 = W - x0
    y = (H * 0.60) if WIDE else 1120
    hh = 54 if WIDE else 64

    def X(v):
        return x0 + (x1 - x0) * v / 80.0
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y - hh / 2, x1, y + hh / 2), 22, fill=(255, 255, 255, int(60 * k)))
    d.rounded_rectangle((X(60), y - hh / 2 - 14, X(70), y + hh / 2 + 14), 14, fill=GREEN + (int(150 * k),))
    pill_xy(img, "TARGET 2032: 60–70", 34 if WIDE else 38, GREEN, X(65), y - hh - 50, k)
    q = ease(min(1, max(0, (t - t0 - 0.6) / 1.8)))
    v = 66 * q
    if v > 0.5:
        d.rounded_rectangle((x0, y - hh / 2, X(v), y + hh / 2), 22, fill=ORANGE + (int(240 * k),))
    pill_xy(img, f"ABHI: {int(round(v))}", 50 if WIDE else 56, ORANGE, X(max(v, 8)), y + hh + 60, k)
    for v0 in (0, 20, 40, 60, 80):
        pill_xy(img, str(v0), 24 if WIDE else 26, WHITE, X(v0), y + hh / 2 + 26, 0.7 * k)


AF_NAM, AF_SA, AF_BOT = arc(NAMIBIA, KUNO), arc(SAFRICA, KUNO), arc(BOTSWANA, KUNO, 0.18)

SCENES = [
    # 1 — hook: grey, empty-feeling running cheetah ("70 saal gaayab") → flash to full colour + PROJECT CHEETAH stamp
    scene(1, ("color",), items=[
        custom(1, hook_run(True)),
        big(1, "{r}70 SAAL{/} GAAYAB…", "top", 88),
        custom((1, 1), hook_run(False)),
        custom((1, 1), lambda img, t, k, t0: S.flash(img, t, t0, 0.4, 230)),
        stamp((1, 2), "PROJECT CHEETAH", ORANGE, "center" if WIDE else "bottom", 820, 210),
    ], src="Officially extinct 1952 · Project Cheetah 2022 (PIB)"),
    # 2 — extinct: grey photo, 1947 / 1952
    scene(2, ("color",), items=[
        custom(2, full_photo("portrait.jpg", 1.0, 1.1, 0.5, 0.45, 7.0, gray=True)),
        big(2, "{r}1952{/}: India mein cheetah EXTINCT", "top", 66),
        date((2, 5), "AAKHRI 3", "1947", "jungli cheetah maare gaye", RED, P((420, 600), (300, 1180)), 0.85),
        xstamp((2, 0, 0.6), "EXTINCT", "bottom"),
    ], src="Source: PIB (officially extinct 1952; last wild cheetahs killed Dec 1947)"),
    # 3 — Project Cheetah: world map, the first arrow leaves Africa
    scene(3, "map", cam=[(3, WORLD), (("end", 3), WORLD)], items=[
        dot(3, "INDIA", *KUNO, ORANGE, 56, 30),
        dot((3, 1), "NAMIBIA", *NAMIBIA, YELLOW, 56, 30),
        line((3, 1, 0.3), AF_NAM, YELLOW, 7, 2.4),
        big(3, "{o}PROJECT CHEETAH{/} shuru", "top", 74),
        pill(3, "17 Sep 2022", "top2", 48, YELLOW),
        pill((3, 1), "Duniya mein PEHLI BAAR: ek mahadweep se doosre!", "bottom", 40, WHITE, shock=True),
    ], src="Source: PIB — world's first inter-continental translocation of a large carnivore · Map: Natural Earth"),
    # 4 — Namibia 8 → Kuno: zoom into MP
    scene(4, "map", cam=[(4, WORLD), ((4, 0, 0.6), WORLD), ((4, 1), KUNO_V), (("end", 4), KUNO_V)], items=[
        line(4, AF_NAM, YELLOW, 7, 0.01),
        dot((4, 1), "KUNO NATIONAL PARK", *KUNO, ORANGE, 56, 32, ring=True),
        count(4, 8, "Namibia se {:,.0f} cheetah", "top", 56, YELLOW),
        pill((4, 1), "Madhya Pradesh", "top2", 46, WHITE),
        photo_item((4, 1, 0.8), "kuno.jpg", P((460, 700), (540, 1340)), P((620, 420), (740, 500)),
                   label="REAL PHOTO · Kuno", label_col=ORANGE),
    ], src="Map: Natural Earth (India's official view)"),
    # 5 — NTCA (long)
    scene(5, ("color",), items=[
        custom(5, full_photo("grassland.jpg", 1.0, 1.1, 0.5, 0.5, 6.0, "REAL PHOTO · Cheetah")),
        big(5, "Project Cheetah chalati hai: {c}NTCA", "top", 70),
        pill((5, 1), "National Tiger Conservation Authority · MoEFCC", "top2", 40, WHITE),
    ], src="Source: PIB"),
    # 6 — South Africa 12, Botswana 9
    scene(6, "map", cam=[(6, WORLD), (("end", 6), WORLD)], items=[
        line(6, AF_NAM, YELLOW, 5, 0.01, a=0.5),
        dot(6, "SOUTH AFRICA", *SAFRICA, CYAN, 56, 30),
        line(6, AF_SA, CYAN, 7, 1.6),
        dot((6, 1), "BOTSWANA", *BOTSWANA, GREEN, -56, 30),
        line((6, 1), AF_BOT, GREEN, 7, 1.6),
        dot(6, "KUNO", *KUNO, ORANGE, 56, 30),
        pill(6, "Feb 2023: South Africa se 12", "top", 48, CYAN),
        pill((6, 1), "Feb 2026: Botswana se 9", "top2", 48, GREEN),
        count((6, 1, 1.0), 29, "Kul {:,.0f} cheetah aaye", "bottom", None, YELLOW),
    ], src="Source: PIB · Map: Natural Earth"),
    # 7 — 47 of 66 born in India
    scene(7, ("color",), items=[
        custom(7, blur_bg("cubs.jpg", 0.6)),
        big(7, "{y}66{/} mein se {o}47{/} INDIA mein paida!", "top", 66),
        custom(7, born_grid),
    ], src="Source: Union Environment Ministry, 4 Dec 2026"),
    # 8 — wild birth, 20 Nov
    scene(8, ("color",), items=[
        custom(8, full_photo("cubs.jpg", 1.0, 1.14, 0.5, 0.5, 6.0, "REAL PHOTO · Cheetah with cubs (not Kuno)")),
        big(8, "{g}KHULE JUNGLE{/} mein 4 cubs!", "top", 72),
        pill((8, 1), "20 Nov 2026 · Botswana ki cheetah", "top2", 44, WHITE),
    ], src="Source: PIB — first Botswana female to give birth in India"),
    # 9 — three homes in MP
    scene(9, "map", cam=[(9, INDIA), ((9, 0, 1.2), MP), (("end", 9), MP)], items=[
        dot((9, 1), "KUNO NP", *KUNO, ORANGE, 56, 32, ring=True),
        dot((9, 2), "GANDHI SAGAR", *GANDHI, YELLOW, -56, 30, ring=True),
        dot((9, 3), "VEERANGANA DURGAVATI TR", *VDTR, GREEN, 56, 30, ring=True),
        big(9, "Ab {o}3 GHAR{/}!", "top", 80),
        pill(9, "sab Madhya Pradesh mein", "top2", 44, WHITE),
    ], src="Source: PIB · Map: Natural Earth (India's official view)"),
    # 10 — target vs now (long)
    scene(10, ("color",), items=[
        custom(10, blur_bg("running.jpg", 0.55)),
        big(10, "Target {g}2032{/} tak · abhi hi {o}66!", "top", 66),
        custom(10, target_bar),
    ], src="Source: PIB (target 60–70 by 2032, Kuno–Gandhi Sagar landscape)"),
    # 11–14 — exam question (answer only in the long cut) + end card
    scene(11, ("color",), items=[
        custom(11, blur_bg("portrait.jpg", 0.6)),
        quiz(11, "International Cheetah Day", "kab manaya jaata hai?", ("17 Sep", "4 Dec", "29 Jul", "3 Mar"), 1,
             reveal=14, answer_text="B) 4 DECEMBER"),
        quiz(12, "International Cheetah Day", "kab manaya jaata hai?", ("17 Sep", "4 Dec", "29 Jul", "3 Mar"), 1),
    ]),
    # 17 — Short-only version of line 2 (no 1947 part)
    scene(17, ("color",), items=[
        custom(17, full_photo("portrait.jpg", 1.0, 1.1, 0.5, 0.45, 5.0, gray=True)),
        big(17, "{r}1952{/}: India mein cheetah EXTINCT", "top", 66),
        xstamp((17, 0, 0.6), "EXTINCT", "bottom"),
    ], src="Source: PIB (officially extinct 1952)"),
]
