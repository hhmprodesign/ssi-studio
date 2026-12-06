"""India's highest dam (Tehri) and longest dam (Hirakud) — map + real photos + drawn comparisons. Parvati voice.
Short (9:16): lines 1 2 3 4 6 7 8 9 12 13 16 · YouTube (16:9): lines 1–11, 14, 15.
Quiz answer (B Sambalpur) is never shown or said before line 14 (long only); Sambalpur is not marked on the map earlier."""
import math
from PIL import Image, ImageDraw
import mapkit as mk
from mapkit import ease, ramp, lerp
import scenes as S
from scenes import *          # noqa: F401,F403

TEHRI, HIRAKUD, SAMBALPUR = (78.48, 30.38), (83.87, 21.53), (83.97, 21.47)
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(76.8, 80.2, 29.3, 31.6), (81.5, 86.8, 19.6, 22.9), (38.0, 124.0, -14.0, 60.0)]   # last: wide level so the vertical India view has no empty bands
END_CREDIT = ("Central Water Commission · NRSC (ISRO) · THDC India · Map: Natural Earth (India's official view) · "
              "Photos: Wikimedia Commons — Dr Vikramjit Kakati, Vaibhav78545, Bndas, Nitun007, Snehrashmi (CC BY-SA 4.0), "
              "G. J. Lingaraj (CC BY 2.0), Quarterbacker (CC BY 3.0)")

# Bhagirathi (Gaumukh → Uttarkashi → Tehri → Devprayag, hand points) then the Ganga (Natural Earth) to the sea
_G = mk.river_course(["Ganges"], (79.07, 30.93))
BHAGIRATHI = [(79.08, 30.92), (78.90, 30.95), (78.66, 30.80), (78.44, 30.73), (78.42, 30.55), TEHRI, (78.55, 30.25),
              (78.60, 30.16)]
GANGA = BHAGIRATHI + _G[64:]
MAHANADI = mk.river_course(["Mahäna Nadï"], (81.9, 20.1))


def P(w, t):
    return {"w": w, "t": t}


INDIA = P(V(81.5, 22.0, 44, 88, 0), V(80.5, 22.5, 31, 88, 0))
INDIA_TILT = P(V(81.0, 21.0, 38, 62, -10), V(80.5, 21.5, 28, 62, -10))
TEHRI_V = P(V(78.55, 30.35, 2.6, 60, -12), V(78.55, 30.35, 1.9, 60, -12))
HIRA_V = P(V(84.2, 21.2, 4.2, 60, 10), V(84.0, 21.3, 3.0, 60, 10))


def blur_bg(name, dark=0.55):
    def fn(img, t, k, t0):
        bg = S.blurred_bg(name, dark)
        if k < 1:
            bg = bg.copy(); bg.putalpha(int(255 * k))
        img.alpha_composite(bg)
    return fn


def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5, dur=6.0, credit=None):
    def fn(img, t, k, t0):
        im = S.photo(name)
        q = min(1.0, max(0.0, (t - t0) / dur))
        z = lerp(z0, z1, q)
        sc = max(W / im.width, H / im.height) * z
        cw, ch = W / sc, H / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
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


def height_bars(img, t, k, t0):
    """Tehri 260.5 m vs Statue of Unity 182 m: two bars grow from a common ground line, to scale"""
    q1 = ease(min(1, max(0, (t - t0) / 1.2)))
    q2 = ease(min(1, max(0, (t - t0 - 0.9) / 1.0)))
    gy = (H * 0.84) if WIDE else 1500
    hmax = (H * 0.56) if WIDE else 860
    bw = 170 if WIDE else 220
    cx1, cx2 = (W * 0.40, W * 0.62) if WIDE else (W * 0.33, W * 0.70)
    d = ImageDraw.Draw(img)
    d.line((cx1 - bw * 1.2, gy, cx2 + bw * 1.2, gy), fill=(255, 255, 255, int(200 * k)), width=5)
    for cx, val, q, col, name in ((cx1, 260.5, q1, CYAN, "TEHRI DAM"), (cx2, 182.0, q2, ORANGE, "STATUE OF UNITY")):
        h = hmax * val / 260.5 * q
        if h > 2:
            d.rounded_rectangle((cx - bw / 2, gy - h, cx + bw / 2, gy), 18, fill=col + (int(235 * k),))
        if q > 0.6:
            kk = k * min(1, (q - 0.6) / 0.4)
            pill_xy(img, f"{val:,.1f} m".replace(".0 m", " m"), 44 if WIDE else 50, col, cx, gy - h - 50, kk)
            pill_xy(img, name, 26 if WIDE else 30, WHITE, cx, gy + 48, kk)
    if q2 >= 1:
        # dashed line at the statue's height across the Tehri bar
        y = gy - hmax * 182 / 260.5
        for x in range(int(cx1 - bw / 2), int(cx2 + bw / 2), 34):
            d.line((x, y, x + 18, y), fill=(255, 255, 255, int(220 * k)), width=4)


def cross_section(img, t, k, t0):
    """Tehri's cross-section to scale: 20 m crest, 1,128 m base, 260.5 m high (it draws itself)"""
    q = ease(min(1, max(0, (t - t0) / 1.4)))
    base = (W * 0.78) if WIDE else 980
    sc = base / 1128.0
    hgt, top = 260.5 * sc, max(20 * sc, 8)
    cx = W / 2
    gy = (H * 0.78) if WIDE else 1260
    pts = [(cx - base / 2, gy), (cx - top / 2, gy - hgt), (cx + top / 2, gy - hgt), (cx + base / 2, gy)]
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # reservoir water on the upstream (left) side, filling with q
    wl = gy - hgt * 0.92 * q
    d.polygon([(0, gy), (0, wl), (cx - base / 2 + (gy - wl) / hgt * (base - top) / 2, wl), (cx - base / 2, gy)],
              fill=(40, 130, 220, int(150 * k)))
    d.polygon(pts, fill=(150, 130, 105, int(255 * k)), outline=(240, 225, 200, int(255 * k)))
    d.line((0, gy, W, gy), fill=(90, 70, 50, int(255 * k)), width=6)
    img.alpha_composite(lay)
    if q > 0.5:
        kk = k * min(1, (q - 0.5) / 0.5)
        pill_xy(img, "upar 20 m", 34 if WIDE else 40, YELLOW, cx, gy - hgt - 60, kk)
        pill_xy(img, "neeche 1,128 m", 40 if WIDE else 46, CYAN, cx, gy + 62, kk)
        pill_xy(img, "260.5 m", 32 if WIDE else 38, WHITE, cx + base * 0.22, gy - hgt * 0.55, kk)


def length_bar(img, t, k, t0):
    """Hirakud: main dam 4.8 km, then the dykes stretch it to 25.8 km (to scale)"""
    q1 = ease(min(1, max(0, (t - t0) / 0.9)))
    q2 = ease(min(1, max(0, (t - t0 - 2.2) / 1.6)))
    x0 = 80 if WIDE else 60
    full = W - 2 * x0
    y = (H * 0.64) if WIDE else 1180
    hh = 46 if WIDE else 56
    d = ImageDraw.Draw(img)
    main = full * 4.8 / 25.8
    # earthen dykes on both sides of the main dam (total to scale; split shown evenly, illustrative)
    side = (full - main) / 2
    left = right = side * q2
    mx = x0 + side
    if q2 > 0:
        d.rounded_rectangle((mx - left, y - hh / 2, mx, y + hh / 2), 16, fill=GREEN + (int(230 * k),))
        d.rounded_rectangle((mx + main, y - hh / 2, mx + main + right, y + hh / 2), 16, fill=GREEN + (int(230 * k),))
    if q1 > 0:
        d.rounded_rectangle((mx, y - hh / 2 - 8, mx + main * q1, y + hh / 2 + 8), 14, fill=CYAN + (int(255 * k),))
    if q1 > 0.7:
        pill_xy(img, "MAIN DAM 4.8 km", 34 if WIDE else 38, CYAN, mx + main / 2, y - 90, k)
    if q2 > 0.6:
        kk = k * min(1, (q2 - 0.6) / 0.4)
        pill_xy(img, "dykes ke saath: 25.8 km", 46 if WIDE else 50, GREEN, W / 2, y + 100, kk)


def multi(img, t, k, t0):
    x = W / 2
    ys = (H * 0.45, H * 0.58, H * 0.71) if WIDE else (1000, 1140, 1280)
    for i, (txt, col) in enumerate((("SINCHAI (irrigation)", GREEN), ("BIJLI (hydropower)", YELLOW), ("BAADH SE BACHAV", CYAN))):
        kk = k * ramp(t, t0 + 0.9 + i * 0.7, t0 + 1.2 + i * 0.7)
        pill_xy(img, txt, 46 if WIDE else 50, col, x, ys[i], kk)


def hook_v2(img, t, k, t0):
    """'Statue of Unity se bhi OONCHA… ye India ka DAM hai!'
    beat A: the real Statue of Unity photo with a 182 m height line; beat B: a glowing wall bar rises past it to 260.5 m;
    beat C (on 'DAM'): flash + the real Tehri Dam photo slams in with a DAM! stamp"""
    tc = T((1, 1)) - 0.1                       # beat 2 'ye India ka DAM hai!'
    tb = t0 + 0.45 * (tc - t0)
    if t < tc:
        im = S.photo("statue.jpg")
        crop = im.crop((0, 0, im.width, int(im.height * 0.80)))          # no visitors in the frame
        z = 1.0 + 0.06 * min(1, (t - t0) / 3.0)
        if WIDE:
            ph = int(H * 0.86 * z); pw = int(crop.width * ph / crop.height); px, py = int(W * 0.30 - pw / 2), int(H * 0.97 - ph)
            img.alpha_composite(S.blurred_bg("tehri_aerial.jpg", 0.5))
        else:
            pw = int(W * 0.60 * z); ph = int(crop.height * pw / crop.width); px, py = int(W * 0.06), int(H * 0.93 - ph)
            img.alpha_composite(S.blurred_bg("tehri_aerial.jpg", 0.5))
        img.alpha_composite(crop.resize((pw, ph), Image.LANCZOS).convert("RGBA"), (px, py))
        # statue: feet at ~97% of the crop, head at ~7% → 182 m
        foot = py + ph * (2246 / 2304); head = py + ph * (158 / 2304)
        mpp = (foot - head) / 182.0
        d = ImageDraw.Draw(img)
        bx = W * (0.74 if WIDE else 0.80); bw = 150 if WIDE else 170
        # 182 m reference line
        for x in range(int(px + pw * 0.25), int(bx + bw / 2), 30):
            d.line((x, head, x + 16, head), fill=(255, 255, 255, 230), width=4)
        pill_xy(img, "Statue of Unity 182 m", 30 if WIDE else 34, ORANGE, px + pw * 0.5, head - 40, 1.0)
        q = ease(min(1, max(0, (t - tb) / 0.9)))
        if q > 0:
            top = foot - 260.5 * mpp * q
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
            g.rounded_rectangle((bx - bw / 2 - 18, top - 18, bx + bw / 2 + 18, foot), 30, fill=CYAN + (110,))
            from PIL import ImageFilter
            img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(16)))
            d.rounded_rectangle((bx - bw / 2, top, bx + bw / 2, foot), 22, fill=CYAN + (245,))
            pill_xy(img, f"{260.5 * q:,.1f} m", 46 if WIDE else 52, CYAN, bx, top - 52, 1.0)
            if q >= 1:
                pill_xy(img, "+78.5 m", 34 if WIDE else 40, YELLOW, bx, head + (top - head) / 2 + 6, 1.0)
        return
    # beat C — the dam itself
    kq = min(1, (t - tc) / 0.12)
    full_photo("tehri_aerial.jpg", 1.25, 1.05, 0.5, 0.5, 0.6)(img, t, 1.0, tc)
    if kq < 1:
        img.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, int(255 * (1 - kq)))))
    put(img, S.stamp_sprite("DAM!", YELLOW, 520, 190), W / 2, H * (0.56 if WIDE else 0.62), min(1, (t - tc) / 0.2),
        1.25 - 0.25 * min(1, (t - tc) / 0.2))


SCENES = [
    # 1 — hook v2: real Statue of Unity photo → Tehri's height bar rises past it → slam to the real dam photo
    scene(1, ("color",), items=[
        custom(1, hook_v2),
        big(1, "Statue of Unity se bhi {c}OONCHA{/}…", "top", 70),
        big((1, 1, -0.1), "ye India ka {y}DAM{/} hai!", "top2", 76),
    ], src="Photos: Snehrashmi (Statue of Unity), Dr Vikramjit Kakati (Tehri Dam) · Wikimedia Commons · CC BY-SA 4.0 · heights to scale"),
    # 2 — Tehri: zoom in, the Bhagirathi draws, then a real photo
    scene(2, "map", cam=[(2, INDIA), ((2, 0, 0.45), TEHRI_V), (("end", 2), TEHRI_V)], items=[
        line((2, 0, 0.3), BHAGIRATHI, CYAN, 8, 1.2),
        dot((2, 0, 0.45), "TEHRI DAM", *TEHRI, CYAN, 56, 32, ring=True),
        big(2, "Sabse OONCHA: {c}TEHRI DAM", "top", 68),
        pill((2, 1), "Uttarakhand · Bhagirathi nadi", "top2", 46, WHITE),
        photo_item((2, 1, 0.3), "tehri_aerial.jpg", P((1460, 640), (540, 1330)), P((640, 408), (760, 484)),
                   label="REAL PHOTO · Tehri Dam", label_col=CYAN),
    ], src="Map: Natural Earth (India's official view) · Photo: Dr Vikramjit Kakati, Wikimedia Commons, CC BY-SA 4.0 (2022)"),
    # 3 — 260.5 m vs Statue of Unity 182 m, to scale
    scene(3, ("color",), items=[
        custom(3, blur_bg("tehri_tall.jpg", 0.5)),
        custom(3, height_bars),
        big(3, "{c}260.5 m{/} — Statue of Unity se bhi OONCHA!", "top", 62),
    ], src="Source: CWC (Tehri 260.5 m) · Statue of Unity 182 m · Drawn to scale"),
    # 4 — crest 20 m, base 1,128 m (cross-section to scale)
    scene(4, ("color",), items=[
        custom(4, blur_bg("tehri_face.jpg", 0.45)),
        custom(4, cross_section),
        big(4, "Upar {y}20 m{/} · neeche {c}1 km+{/}!", "top", 70),
    ], src="Tehri cross-section, drawn to scale (crest 20 m, base 1,128 m, height 260.5 m)"),
    # 5 — rock & earth-fill (long)
    scene(5, ("color",), items=[
        custom(5, full_photo("tehri_face.jpg", 1.0, 1.12, 0.5, 0.55, 6.0, "REAL PHOTO · Tehri Dam on the Bhagirathi")),
        big(5, "{y}Rock & earth-fill{/} dam", "top", 72),
        pill((5, 1), "chattan + mitti se bani deewar", "top2", 46, WHITE),
    ]),
    # 6 — 28 years: 1978 → 2006
    scene(6, ("color",), items=[
        custom(6, full_photo("tehri_aerial.jpg", 1.05, 1.18, 0.45, 0.55, 5.0, "REAL PHOTO · Tehri Dam")),
        big(6, "Banne mein {o}28 SAAL!", "top", 80),
        date((6, 1), "SHURU", "1978", "kaam shuru", ORANGE, P((420, 560), (300, 1120)), 0.85),
        date((6, 1, 0.5), "POORA", "2006", "dam taiyaar", GREEN, P((1500, 560), (780, 1120)), 0.85),
    ]),
    # 7 — Hirakud: map pans to Odisha, the Mahanadi draws, real photo
    scene(7, "map", cam=[(7, INDIA), ((7, 0, 0.45), HIRA_V), (("end", 7), HIRA_V)], items=[
        line((7, 0, 0.3), MAHANADI, GREEN, 8, 1.4),
        dot((7, 0, 0.45), "HIRAKUD DAM", *HIRAKUD, GREEN, -56, 32, ring=True),
        big(7, "Sabse LAMBA: {g}HIRAKUD DAM", "top", 68),
        pill((7, 1), "Odisha · Mahanadi", "top2", 46, WHITE),
        photo_item((7, 1, 0.3), "hirakud_gates.jpg", P((1460, 640), (540, 1340)), P((620, 465), (740, 555)),
                   label="REAL PHOTO · Hirakud Dam", label_col=GREEN),
    ], src="Map: Natural Earth (India's official view) · Photo: Bndas, Wikimedia Commons, CC BY-SA 4.0 (2014)"),
    # 8 — 4.8 km main dam → 25.8 km with dykes
    scene(8, ("color",), items=[
        custom(8, blur_bg("hirakud_dam.jpg", 0.5)),
        custom(8, length_bar),
        big(8, "Main dam {c}4.8 km{/} → total {g}25.8 km!", "top", 64),
    ], src="Hirakud: main dam 4.8 km, with dykes 25.8 km · total drawn to scale, dyke split illustrative"),
    # 9 — 55 km lake
    scene(9, ("color",), items=[
        custom(9, full_photo("hirakud_lake.jpg", 1.0, 1.14, 0.5, 0.5, 5.0, "REAL PHOTO · Hirakud reservoir")),
        big(9, "Peeche {c}55 km{/} lambi JHEEL!", "top", 76),
    ]),
    # 10 — one of the first big multipurpose projects (long)
    scene(10, ("color",), items=[
        custom(10, full_photo("hirakud_dam.jpg", 1.0, 1.1, 0.5, 0.5, 6.0, "REAL PHOTO · Hirakud Dam")),
        big(10, "Azaadi ke baad ke {y}pehle bade{/} projects mein se ek", "top", 60),
        custom(10, multi),
    ]),
    # 11–14 — exam question (answer only in the long cut, Sambalpur pin only at the reveal) + end card
    scene(11, "map", cam=[(0.0, HIRA_V), (1.0, HIRA_V)], items=[
        dot(14, "SAMBALPUR", *SAMBALPUR, YELLOW, 56, 32, ring=True),
        quiz(11, "Hirakud Dam kis", "SHAHAR ke paas hai?", ("Cuttack", "Sambalpur", "Rourkela", "Bhubaneswar"), 1,
             reveal=14, answer_text="B) SAMBALPUR"),
        quiz(12, "Hirakud Dam kis", "SHAHAR ke paas hai?", ("Cuttack", "Sambalpur", "Rourkela", "Bhubaneswar"), 1),
    ], src="Map: Natural Earth (India's official view)"),
]
