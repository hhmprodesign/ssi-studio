"""Saryu-Kamala Express — one story for both videos (pipeline test, 26 Nov 2026).
Short (9:16): lines 1 2 3 8 13 15 24 27 · YouTube (16:9): lines 1–26. Same scenes as the hand-made render.py.
Build: python ../../build.py 2026-12-05-saryu-kamala-yt --cut short|long"""
from functools import lru_cache
from PIL import Image, ImageDraw
from scenes import *          # noqa: F401,F403  (story building blocks)

AYO, JNK, JNK_NIGHT, LHB = "ayodhya_ghat_05.jpg", "janaki_mandir_05.jpg", "janaki_mandir_07.jpg", "lhb_train_07.jpg"
ROUTE = [("Ayodhya", 82.145, 26.775), ("Ayodhya Dham", 82.205, 26.795), ("Mankapur", 82.23, 27.05), ("Basti", 82.73, 26.80),
         ("Gorakhpur", 83.37, 26.76), ("Narkatiaganj", 84.47, 27.10), ("Raxaul", 84.85, 26.98), ("Sitamarhi", 85.48, 26.59),
         ("Shisho", 85.87, 26.20), ("Madhubani", 86.07, 26.35), ("Jaynagar", 86.14, 26.59), ("Inarwa", 86.105, 26.64),
         ("Janakpur", 85.925, 26.73)]
HIGHLIGHT = {"Nepal": VIOLET}
BORDERS = ["Nepal"]
ZOOMS = [(84.0, 88.8, 25.2, 28.5)]
JAY, INARWA, JANAKPUR, KURTHA = (86.14, 26.59), (86.105, 26.64), (85.925, 26.73), (85.870, 26.775)
BIJALPURA, BARDIBAS = (85.86, 26.90), (85.895, 26.985)
END_CREDIT = "Ministry of Railways (PIB) · Embassy of India, Kathmandu · MHA · Map: Natural Earth (India's official view) · Photos: Wikimedia Commons"
MAP_SRC = "Route schematic · Indian Railways · Map: India's official boundary (Natural Earth) · train: 3D animation"


def P(w, t):                       # position per aspect: 16:9, 9:16
    return {"w": w, "t": t}


# ── episode-specific drawings ───────────────────────────────────────────
@lru_cache(2)
def id_card(kind):
    if kind == "passport":
        w, h = 300, 420
        s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
        d.rounded_rectangle((30, 30, 30 + w, 30 + h), 26, fill=(22, 40, 92), outline=(200, 170, 90), width=5)
        cx = 30 + w / 2
        d.ellipse((cx - 70, 150, cx + 70, 290), outline=(214, 182, 100), width=6)
        d.line((cx - 70, 220, cx + 70, 220), fill=(214, 182, 100), width=4)
        d.ellipse((cx - 30, 150, cx + 30, 290), outline=(214, 182, 100), width=4)
        d.text((cx, 95), "PASSPORT", font=mk.MONT(40, 900), anchor="mm", fill=(230, 200, 120))
        d.text((cx, 360), "INDIAN", font=mk.MONT(30, 800), anchor="mm", fill=(230, 200, 120))
        return s
    w, h = 460, 290
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 24, fill=(246, 244, 236))
    d.rounded_rectangle((30, 30, 30 + w, 96), 24, fill=(70, 90, 160)); d.rectangle((30, 70, 30 + w, 96), fill=(70, 90, 160))
    d.text((30 + w / 2, 63), "VOTER ID", font=mk.MONT(40, 900), anchor="mm", fill=WHITE)
    d.rounded_rectangle((60, 120, 190, 280), 14, fill=(200, 205, 220))
    d.ellipse((95, 140, 155, 200), fill=(150, 158, 180)); d.rounded_rectangle((80, 205, 170, 280), 30, fill=(150, 158, 180))
    for i, ww in enumerate((230, 200, 240, 160)):
        d.rounded_rectangle((215, 135 + i * 36, 215 + ww, 151 + i * 36), 8, fill=(205, 208, 218))
    return s


@lru_cache(1)
def scroll_card():
    w, h = 700, 300
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 30, fill=(250, 240, 214), outline=(190, 150, 80), width=6)
    for y in (48, 30 + h - 18):
        d.rounded_rectangle((16, y - 14, 44 + w, y + 14), 14, fill=(214, 180, 110))
    d.text((30 + w / 2, 130), "1950", font=mk.MONT(110, 900), anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 225), "India–Nepal Treaty of", font=mk.MONT(38, 800), anchor="mm", fill=(90, 60, 20))
    d.text((30 + w / 2, 272), "Peace & Friendship", font=mk.MONT(38, 800), anchor="mm", fill=(90, 60, 20))
    return s


def visa_cards(img, t, k, t0):
    px, vx, cy = (400, 830, 540) if WIDE else (300, 720, 820)
    put(img, id_card("passport"), px - (1 - k) * 300, cy, k)
    put(img, id_card("voter"), vx - (1 - k) * 300, cy + 20, k)
    tn = T((14, 1))
    if tn and t > tn - 0.1:
        put(img, tick(True), px + 120, cy + 160, 1.0, pop(t, tn, 0.3))
        put(img, tick(True), vx + 190, cy + 120, 1.0, pop(t, tn + 0.15, 0.3))
    tt = T((14, 5))
    if tt and t > tt - 0.1:
        sx, sy = (1450, 540) if WIDE else (540, 1250)
        put(img, scroll_card(), sx, sy, ramp(t, tt - 0.1, tt + 0.2), pop(t, tt - 0.1, 0.35, 0.1))
        shockwave(img, sx, sy, t, tt + 0.1, YELLOW, 460)


@lru_cache(2)
def track_sprite(gauge_px, label, mm, col):
    w, h = 620, 560
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=(8, 18, 48, 225), outline=col, width=5)
    d.text((w / 2, 60), label, font=mk.MONT(46, 900), anchor="mm", fill=col)
    cx, y0, y1 = w / 2, 120, 440
    for k in range(7):
        yy = y0 + 20 + k * (y1 - y0 - 40) / 6
        d.rounded_rectangle((cx - gauge_px / 2 - 60, yy - 12, cx + gauge_px / 2 + 60, yy + 12), 6, fill=(150, 115, 80))
    for xr in (cx - gauge_px / 2, cx + gauge_px / 2):
        d.rectangle((xr - 9, y0, xr + 9, y1), fill=(200, 205, 215)); d.rectangle((xr - 4, y0, xr + 4, y1), fill=(240, 244, 250))
    ya, xa, xb = 480, cx - gauge_px / 2, cx + gauge_px / 2
    d.line((xa, ya, xb, ya), fill=WHITE, width=4)
    for x, sg in ((xa, 1), (xb, -1)):
        d.polygon([(x, ya), (x + 18 * sg, ya - 10), (x + 18 * sg, ya + 10)], fill=WHITE)
    d.text((w / 2, 525), mm, font=mk.MONT(40, 900), anchor="mm", fill=WHITE)
    return s


def gauge(img, t, k, t0):
    (nx, ny), (bx, by) = ((540, 560), (1380, 560)) if WIDE else ((540, 760), (540, 1360))
    sc = 1.0 if WIDE else 0.95
    put(img, track_sprite(170, "PEHLE: NARROW", "762 mm", CYAN), nx, ny, k, sc * pop(t, t0))
    tb = T((17, 1))
    if tb and t > tb - 0.1:
        put(img, track_sprite(380, "AB: BROAD", "1,676 mm", YELLOW), bx, by, ramp(t, tb - 0.1, tb + 0.15), sc * pop(t, tb - 0.1, 0.35, 0.25))
        shockwave(img, bx, by, t, tb, YELLOW, 380)


def coach_blocks(img, t, k, t0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cols = [CYAN] * 8 + [ORANGE] * 7 + [(120, 130, 160)] * 2
    x0, y0 = (1050, 330) if WIDE else (240, 1150)
    for i, col in enumerate(cols):
        tt = t0 + 0.3 + i * 0.09
        if t < tt:
            continue
        kk = ramp(t, tt, tt + 0.15)
        r, c = divmod(i, 6)
        x = x0 + c * 100; y = y0 + r * 80
        d.rounded_rectangle((x, y, x + 86, y + 56), 12, fill=col + (int(255 * kk),), outline=(255, 255, 255, int(200 * kk)), width=3)
        for wx in range(3):
            d.rectangle((x + 12 + wx * 24, y + 14, x + 26 + wx * 24, y + 30), fill=(10, 24, 60, int(200 * kk)))
    img.alpha_composite(lay)


@lru_cache(8)
def day_tile(lab, col):
    w, h = 170, 220
    s = Image.new("RGBA", (w + 30, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((15, 15, 15 + w, 15 + h), 26, fill=col, outline=WHITE, width=5)
    d.rectangle((15, 15, 15 + w, 70), fill=NAVY)
    d.text((15 + w / 2, 43), "DAY", font=mk.MONT(24, 800), anchor="mm", fill=(200, 210, 235))
    d.text((15 + w / 2, 150), lab, font=mk.MONT(56, 900), anchor="mm", fill=WHITE)
    return s


def timetable(img, t, k, t0):
    pos = [(330, 430), (1060, 430), (1580, 430)] if WIDE else [(540, 640), (540, 1040), (540, 1440)]
    rows = [(t0, "MON", ORANGE, "5:50 PM · Ayodhya Cantt"), (T((22, 1)), "TUE", VIOLET, "12:40 PM · Janakpur Dham"),
            (T((22, 4)), "SAT", GREEN, "WAPSI: Janakpur → Ayodhya")]
    for (x, y), (ts, lab, col, txt) in zip(pos, rows):
        if ts is None or t < ts - 0.1:
            continue
        kk = ramp(t, ts - 0.1, ts + 0.15)
        if WIDE:
            put(img, day_tile(lab, col), x, y, kk, 1.2 * pop(t, ts - 0.1))
            pill_xy(img, txt, 40, WHITE, x, y + 180, kk)
        else:
            put(img, day_tile(lab, col), x - 230, y, kk, pop(t, ts - 0.1))
            pill_xy(img, txt, 36, WHITE, x + 150, y, kk, 1.0, NAVY, 330, W)
    tn = T((22, 3))
    if tn and t > tn - 0.1:
        x, y = (1060, 690) if WIDE else (690, 1110)
        pill_xy(img, "Nepal time", 34, VIOLET, x, y, ramp(t, tn - 0.1, tn + 0.1), pop(t, tn - 0.1), WHITE)


QUIZ_VIEW = P(V(84.0, 26.6, 20.5, 62, -10), V(84.0, 24.4, 10.5, 62, -6))

SCENES = [
    # 1 — map hook
    scene(1, "map", cam=[(0.0, V(82.5, 22.0, 56, 89, 0)), (1.0, P(V(84.4, 26.6, 20.5, 58, -16), V(84.4, 26.8, 11, 58, -12)))], items=[
        big(1, "{o}INDIA{/} se {v}NEPAL{/}…", "top", 92),
        dot((1, 0, 0.05), "INDIA", 79.0, 23.5, ORANGE, 0, 64, marker=False),
        dot((1, 0, 0.75), "NEPAL", 84.0, 28.4, VIOLET, 0, 54, WHITE, marker=False),
        xstamp((1, 1), "na FLIGHT", P((630, 960), (540, 1450))),
        xstamp((1, 2), "na BUS", P((1290, 960), (540, 1600))),
    ], src="Map: India's official boundary (Natural Earth)"),
    # 2 — Blender cut-in
    scene(2, ("blender", "hook", 2, 0.2), items=[big(2, "ab {y}SEEDHI TRAIN!", "top", 150)],
          src="3D animation (illustrative livery)"),
    # 3 — tracking shot + title
    scene(3, ("blender", "name", 3, 0.15), items=[
        stamp((3, 0, 0.2), "SARYU-KAMALA", ORANGE, "top", 900, 190),
        big((3, 0, 0.3), "{y}EXPRESS", "top2", 92),
        pill((3, 3), "Poori kahani", P((680, 950), (540, 1480)), 56),
        pill((3, 4), "+ EXAM POINTS", P((1250, 950), (540, 1610)), 56, YELLOW),
    ], src="3D animation (illustrative livery)"),
    # 4–5 — launch & regular service
    scene(4, ("photo", LHB, 0.62), items=[
        big(4, "{y}LAUNCH{/} — 23 Nov 2026", "top", 72, until=5),
        big(5, "{g}REGULAR SERVICE{/} — 28 Nov se", "top", 72),
        date(4, "LAUNCH", "23", "NOV 2026", ORANGE, P((330, 560), (300, 760))),
        pill((4, 1), "INDIA + NEPAL", P((1300, 400), (540, 1150)), 64, until=5),
        pill((4, 1, 0.3), "dono Pradhan Mantri, milkar", P((1300, 520), (540, 1260)), 44, YELLOW, until=5),
        pill((4, 3), "VIRTUALLY", P((1300, 630), (540, 1370)), 44, CYAN, until=5),
        pill((4, 4), "Hari jhandi!", P((1300, 780), (540, 1500)), 64, GREEN, WHITE, until=5, shock=True),
        date((5, 0, -0.2), "REGULAR", "28", "NOV 2026", GREEN, P((800, 560), (780, 760))),
        big((5, 1), "Train number", P((1460, 330), (540, 1100)), 48),
        tag((5, 2), "TRAIN", "15596", "Ayodhya → Janakpur", ORANGE, P((1460, 470), (540, 1230))),
        tag((5, 5), "TRAIN", "15595", "Janakpur → Ayodhya", VIOLET, P((1460, 650), (540, 1410))),
    ], src="Source: Ministry of Railways / Indian Railways · background: " + "Photo: Pinakpani · Wikimedia Commons · CC BY-SA 4.0"),
    # 6–7 — two photo cards
    scene(6, ("photo", JNK, 0.7), items=[
        big(6, "Naam = {y}2 NADIYAN", "top", 76, until=7),
        big(7, "Ayodhya · Janakpur", "top", 76),
        photo_item(6, AYO, P((500, 530), (540, 700)), P((780, 520), (820, 420))),
        photo_item((6, 0, 0.3), JNK, P((1420, 530), (540, 1250)), P((780, 520), (820, 420))),
        pill((6, 1), "SARYU · Ayodhya", P((500, 880), (540, 960)), 50, ORANGE, until=7),
        pill((6, 3), "KAMALA · Janakpur", P((1420, 880), (540, 1510)), 50, VIOLET, WHITE, until=7),
        pill((7, 1), "Shri Ram ki janmabhoomi", P((500, 880), (540, 960)), 46),
        pill((7, 4), "Mata Sita ki janmabhoomi", P((1420, 880), (540, 1510)), 46),
    ]),
    # 8–12 — route on the 3D map
    scene(8, "map", cam=[(8, V(84.0, 26.5, 14.2, 55, -10)), (10, V(84.6, 26.6, 12.0, 52, -4)), (12, V(85.0, 26.6, 10.4, 52, 0)),
                         ((12, 0, 1.6), V(86.4, 26.55, 3.5, 56, 4)), (13, V(86.5, 26.55, 3.2, 57, 6))], items=[
        route(), train((8, 0, 0.1), [(11, 2, 0.6), ("end", 8)], "Ayodhya", "Jaynagar", n=3, size=0.85),
        dot((8, 0, 0.2), "AYODHYA CANTT", 82.145, 26.775, ORANGE, 0, 30, pin=True, until=10),
        dot((8, 0, 1.2), "JANAKPUR DHAM", 85.925, 26.73, VIOLET, 0, 30, WHITE, pin=True, until=10),
        stops(10, ["Mankapur", "Basti", "Gorakhpur", "Narkatiaganj", "Raxaul", "Sitamarhi", "Shisho", "Madhubani"], until=12),
        big(8, "{o}AYODHYA CANTT{/} → {v}JANAKPUR DHAM", "top", 64, until=9),
        count((8, 1), 604, "{:,.0f} km", P((740, 950), (540, 1480)), until=9),
        pill((8, 2), "~19 ghante", P((1190, 950), (540, 1620)), 64, until=9),
        pill(9, "UTTAR PRADESH", P((420, 110), (540, 380)), 54, ORANGE, until=10),
        pill((9, 1), "→ BIHAR", P((890, 110), (540, 500)), 54, YELLOW, until=10),
        pill((9, 2), "→ NEPAL", P((1360, 110), (540, 620)), 54, VIOLET, WHITE, until=10),
        stamp((9, 3), "10 STOPS", YELLOW, "bottom", 520, 170, until=10),
        big(10, "Raaste ke {y}10 STOPS", P((715, 110), (540, 380)), 60, until=12),
        panel(10, "10 STOPS", [((10, 0), "Ayodhya Dham", ORANGE), ((10, 1), "Mankapur", ORANGE), ((10, 2), "Basti", ORANGE),
                               ((10, 4), "Gorakhpur", ORANGE), ((10, 5), "Narkatiaganj", ORANGE), ((11, 0), "Raxaul", ORANGE),
                               ((11, 0, 0.74), "Sitamarhi", ORANGE), ((11, 0, 1.44), "Shisho", ORANGE),
                               ((11, 1), "Madhubani", ORANGE), ((11, 2), "Jaynagar", YELLOW)], until=12),
        big(12, "India ka {y}AAKHRI{/} station", "top", 76),
        dot((12, 1), "JAYNAGAR", *JAY, YELLOW, 80, 50, ring=True),
        dot((12, 2), "Madhubani, Bihar", *JAY, WHITE, 150, 34, marker=False),
    ], src=MAP_SRC),
    # 13 — border pillar (Blender)
    scene(13, ("blender", "border-NEPAL", (13, 2), 3.25), items=[
        big((13, 0, 0.05), "India ke {o}JAYNAGAR{/} se sirf", "top", 64, until=(13, 2)),
        pill((13, 1), "3 km → BORDER", "top2", 80, YELLOW, until=(13, 2)),
        stamp((13, 2), "NEPAL!", VIOLET, "top", 560, 190),
        pill((13, 3), "Nepal ka pehla station: INARWA", "bottom", 50, VIOLET, WHITE),
    ], src="3D animation · boundary pillar illustrative"),
    # 14 — visa
    scene(14, ("photo", JNK_NIGHT, 0.6), items=[
        big(14, "Aur {y}VISA?", "top", 100), custom((14, 0, 0.1), visa_cards),
        stamp((14, 1), "NO VISA", RED, P((620, 330), (540, 560)), 560, 170),
        pill((14, 3), "Passport ya Voter ID kaafi", P((620, 880), (540, 1060)), 44, GREEN, WHITE),
        pill((14, 5, 0.5), "isi sandhi ki wajah se", P((1450, 780), (540, 1480)), 40, YELLOW),
    ], src="Generic illustration of ID documents · Source: Embassy of India, Kathmandu"),
    # 15–16 — exam point
    scene(15, "map", cam=[(15, V(86.05, 26.66, 2.1, 56, 6)), (17, V(85.98, 26.69, 1.8, 60, 10))], items=[
        route(upto_train=False, a=0.45),
        line((15, 1), [JAY, INARWA, JANAKPUR, KURTHA], YELLOW, 8),
        train(15, [("end", 16), ("end", 15)], "Madhubani", "Janakpur", n=3, size=0.45),
        dot((15, 1, -0.2), "JAYNAGAR (India)", *JAY, WHITE, 60),
        dot((15, 1, 0.3), "Inarwa", *INARWA, VIOLET, -52, 30, WHITE),
        dot((15, 1, 0.7), "Janakpur", *JANAKPUR, VIOLET, 56, 30, WHITE),
        dot((15, 1, 1.2), "KURTHA (Nepal)", *KURTHA, VIOLET, -60, 30, WHITE),
        stamp(15, "EXAM POINT", YELLOW, "top", 620, 170),
        pill((15, 1), "Jaynagar–Kurtha line", P((380, 300), (540, 1380)), 48, YELLOW),
        count((15, 2), 34.9, "{:.1f} km", P((380, 420), (540, 1500)), 72, WHITE),
        big((15, 4), "India–Nepal ka {y}PEHLA BROAD GAUGE{/} passenger rail link", P((960, 950), (540, 520)), 58),
        date(16, "SHURU", "2", "APRIL 2022", YELLOW, P((1600, 620), (540, 1250)), 0.72),
    ], src="Source: Ministry of Railways (PIB) · Railway Gazette · line schematic · Map: Natural Earth (India's official view)"),
    # 17 — narrow → broad gauge
    scene(17, ("color",), items=[
        big(17, "{c}NARROW{/} gauge → {y}BROAD{/} gauge", "top", 76), custom(17, gauge),
        pill((17, 0, 1.0), "Gauge = dono patriyon ke beech ki doori", P((960, 970), (540, 1700)), 38),
    ], src="Gauge conversion of the Jaynagar–Janakpur line · illustration not to scale"),
    # 18–20 — project phases
    scene(18, "map", cam=[(18, V(85.98, 26.72, 2.0, 58, 8)), ((19, 0, 0.3), V(85.98, 26.80, 2.5, 60, 4)),
                          ((20, 0, -0.2), V(85.96, 26.80, 2.7, 60, 0)), (21, V(85.93, 26.90, 2.05, 62, -4))], items=[
        line(18, [JAY, INARWA, JANAKPUR, KURTHA], YELLOW, 7, draw=0),
        line((18, 1, -0.1), [KURTHA, (85.86, 26.84), BIJALPURA], GREEN, 7, draw=1.3),
        line((19, 1, -0.1), [BIJALPURA, (85.875, 26.95), BARDIBAS], CYAN, 6, draw=1.0, dash=26),
        dot((18, 0, -0.2), "Jaynagar (India)", *JAY, WHITE, 56),
        dot(18, "Kurtha", *KURTHA, YELLOW, 52),
        dot((18, 2, -0.6), "BIJALPURA", *BIJALPURA, GREEN, 56),
        dot((19, 1, 0.4), "BARDIBAS", *BARDIBAS, CYAN, -56),
        dot(20, "", *BARDIBAS, CYAN, ring=True, marker=False),
        panel(18, "JAYNAGAR–BIJALPURA–BARDIBAS", [(18, "Jaynagar–Kurtha · 2022", YELLOW), ((18, 1), "Kurtha–Bijalpura · 2023", GREEN),
                                                  ((19, 1), "Bijalpura–Bardibas · agla", CYAN)], width=600),
        big(18, "{g}PHASE 2{/}: Kurtha → Bijalpura", P((640, 110), (540, 380)), 64, until=19),
        pill((18, 2), "17.3 km", P((480, 950), (360, 1580)), 64, GREEN, WHITE, until=19),
        pill((18, 4), "July 2023", P((810, 950), (720, 1580)), 64, until=19),
        big(19, "Poora project", P((640, 110), (540, 380)), 64, until=20),
        count((19, 3), 68.72, "{:.2f} km", P((640, 230), (540, 510)), 76, until=20),
        pill((19, 7), "Poora kharcha: BHARAT SARKAR", P((640, 950), (540, 1580)), 52, ORANGE, until=20, shock=True),
        big(20, "Agla phase: {c}BARDIBAS", P((640, 110), (540, 380)), 70),
    ], src="Source: PIB · Embassy of India, Kathmandu · line schematic, positions approximate · Map: Natural Earth (India's official view)"),
    # 21 — coaches
    scene(21, ("photo", LHB, 0.7), items=[
        photo_item(21, LHB, P((470, 500), (540, 680)), P((720, 470), (860, 520))),
        big(21, "{y}17{/} LHB COACHES", P((1350, 200), (540, 380)), 80),
        custom((21, 0, 0.0), coach_blocks),
        pill((21, 1), "8 AC", P((1130, 650), (330, 1460)), 56, CYAN),
        pill((21, 1, 0.5), "7 SLEEPER", P((1460, 650), (720, 1460)), 56, ORANGE),
        pill((21, 1, 1.0), "+ 2 power / luggage cars", P((1350, 750), (540, 1570)), 34),
    ], src="Source: Indian Railways (rake composition) · Photo: Pinakpani · Wikimedia Commons · CC BY-SA 4.0"),
    # 22 — timetable
    scene(22, ("photo", JNK_NIGHT, 0.66), items=[big(22, "Har hafte — {y}WEEKLY{/} train", "top", 70), custom(22, timetable)],
          src="Source: Indian Railways timetable (15596 / 15595)"),
    # 23 — recap
    scene(23, "map", dim=120, cam=[(0.0, QUIZ_VIEW), (1.0, QUIZ_VIEW)], items=[
        big(23, "{y}YAAD RAKHO!", "top", 96),
        recap(23, [((23, 2), "604 km", "Ayodhya Cantt → Janakpur Dham", ORANGE), ((23, 3), "Jaynagar–Kurtha", "2022 · 1st broad gauge link", YELLOW),
                   ((23, 4), "INARWA", "Nepal ka pehla station", VIOLET), ((23, 5), "1950", "Peace & Friendship Treaty", GREEN)]),
    ], src="Sources: Ministry of Railways (PIB) · Embassy of India, Kathmandu · Map: Natural Earth (India's official view)"),
    # 24–27 — exam question (+ answer in the long cut) and the end card
    scene(24, "map", cam=[(0.0, QUIZ_VIEW), (25, P(V(86.6, 26.4, 19.7, 62, 4), V(84.0, 24.4, 10.5, 62, 0))),
                          ((25, 0, 1.5), P(V(87.0, 26.2, 20.5, 60, 6), V(84.3, 24.6, 11.5, 60, 4))),
                          (1.0, P(V(87.0, 26.2, 20.2, 60, 9), V(84.3, 24.6, 11.3, 60, 6)))], items=[
        fill((25, 1), "Uttarakhand", (255, 150, 60), "Uttarakhand"), fill((25, 2), "Uttar Pradesh", (120, 200, 255), "UP"),
        fill((25, 4), "Bihar", (255, 210, 80), "Bihar"), fill((25, 5), "West Bengal", (120, 230, 150), "West Bengal"),
        fill((25, 6, 0.45), "Sikkim", (255, 120, 160), "Sikkim"),
        quiz(24, "Nepal ki seema India ke", "kitne rajyon se lagti hai?", ("4", "5", "6", "7"), 1, reveal=25, answer_text="B) 5 RAJYA!"),
        pill((25, 6, 0.5), "Uttarakhand · UP · Bihar · West Bengal · Sikkim", P((1560, 760), (540, 1720)), 30),
    ], src="Map: Natural Earth (India's official view) · states bordering Nepal: MHA"),
]
