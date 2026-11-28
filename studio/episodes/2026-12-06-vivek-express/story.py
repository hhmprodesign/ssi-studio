"""Vivek Express — one story for both videos (first episode made with the scene library).
Short (9:16): lines 1 2 3 4 5 14 19 22 · YouTube (16:9): lines 1–21.
Build: python ../../build.py 2026-12-06-vivek-express --cut short|long [--sheet]"""
from functools import lru_cache
from PIL import Image, ImageDraw
from scenes import *          # noqa: F401,F403

ROCK, CAPE, TEA = "rock_memorial_01.jpg", "kanyakumari_08.jpg", "dibrugarh_tea_02.jpg"
# Route schematic through the main stations (timetable order, 22504 Dibrugarh → Kanniyakumari)
ROUTE = [("Dibrugarh", 94.91, 27.48), ("Mariani", 94.32, 26.66), ("Dimapur", 93.73, 25.91), ("Lumding", 93.17, 25.75),
         ("Guwahati", 91.75, 26.18), ("New Bongaigaon", 90.56, 26.48), ("New Cooch Behar", 89.45, 26.32),
         ("New Jalpaiguri", 88.43, 26.68), ("Kishanganj", 87.95, 26.10), ("Malda Town", 88.14, 25.00),
         ("Rampurhat", 87.78, 24.17), ("Barddhaman", 87.86, 23.25), ("Kharagpur", 87.33, 22.34), ("Balasore", 86.93, 21.49),
         ("Bhubaneswar", 85.82, 20.27), ("Brahmapur", 84.79, 19.31), ("Vizianagaram", 83.40, 18.11),
         ("Rajahmundry", 81.79, 17.00), ("Vijayawada", 80.62, 16.52), ("Nellore", 79.99, 14.44), ("Renigunta", 79.51, 13.64),
         ("Katpadi", 79.14, 12.97), ("Salem", 78.15, 11.66), ("Erode", 77.72, 11.34), ("Coimbatore", 76.96, 11.00),
         ("Palakkad", 76.65, 10.78), ("Thrissur", 76.21, 10.52), ("Ernakulam", 76.29, 9.98), ("Kollam", 76.60, 8.89),
         ("Thiruvananthapuram", 76.95, 8.49), ("Nagercoil", 77.43, 8.18), ("Kanyakumari", 77.54, 8.08)]
HIGHLIGHT = {"Nepal": VIOLET, "Bangladesh": (90, 200, 140), "Bhutan": (255, 170, 90)}
BORDERS = []
ZOOMS = [(86.0, 91.5, 24.5, 28.5)]                       # Siliguri Corridor close-up
END_CREDIT = "Indian Railways timetable · Northeast Frontier Railway · Map: Natural Earth (India's official view) · Photos: Wikimedia Commons"
MAP_SRC = "Route schematic · Indian Railways timetable (22504) · Map: India's official boundary (Natural Earth) · train: 3D animation"
STATES9 = [("Assam", (255, 150, 60)), ("Nagaland", (255, 110, 150)), ("West Bengal", (120, 230, 150)), ("Bihar", (255, 210, 80)),
           ("Jharkhand", (170, 130, 255)), ("Odisha", (90, 200, 255)), ("Andhra Pradesh", (255, 120, 90)),
           ("Tamil Nadu", (120, 220, 220)), ("Kerala", (150, 230, 100))]
STATE_LABEL = {"Andhra Pradesh": "Andhra", "West Bengal": "W. Bengal", "Tamil Nadu": "Tamil Nadu"}


def P(w, t):
    return {"w": w, "t": t}


def ST(name):
    return next((lo, la) for n, lo, la in ROUTE if n == name)


def state_refs(line, n):
    """n refs spread evenly over a line (the 9 state names are read in one breath)."""
    a, b = CUT.start.get(line), CUT.end.get(line)
    if a is None:
        return [line] * n
    return [(line, 0, (b - a) * (0.04 + 0.92 * k / n)) for k in range(n)]


def bars(img, t, k, t0):
    """#1 vs #2 — distance bars."""
    rows = [("VIVEK EXPRESS", "Dibrugarh → Kanyakumari", 4155, YELLOW), ("ARONAI EXPRESS", "Silchar → Thiruvananthapuram", 3915, CYAN)]
    x0, y0, wmax, gap = (260, 420, 1300, 230) if WIDE else (90, 760, 820, 300)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, (nm, sub, km, col) in enumerate(rows):
        ts = t0 + i * 0.6
        q = ease_out(max(0.0, min(1.0, (t - ts) / 0.9)))
        if q <= 0:
            continue
        y = y0 + i * gap
        d.text((x0, y - 70), f"#{i + 1}  {nm}", font=mk.MONT(44, 900), anchor="ls", fill=col)
        d.text((x0, y - 28), sub, font=mk.MONT(30, 750), anchor="ls", fill=(200, 210, 235))
        w = wmax * km / 4155 * q
        d.rounded_rectangle((x0, y, x0 + max(w, 30), y + 70), 35, fill=col)
        d.text((x0 + max(w, 30) - 24, y + 35), f"{int(km * q):,} km", font=mk.MONT(40, 900), anchor="rm", fill=NAVY)
    img.alpha_composite(lay)


QV = P(V(82.5, 21.5, 40, 66, -4), V(81.5, 19.0, 26, 64, -2))     # whole India, tilted
SCENES = [
    # 1 — hook: whole India
    scene(1, "map", cam=[(0.0, V(82.0, 22.0, 46, 89, 0)), (1.0, QV)], items=[
        big(1, "India ki {y}SABSE LAMBI{/} doori", "top", 84),
        big((1, 1), "tay karne wali train {o}kaunsi?", "top2", 72),
    ], src="Map: India's official boundary (Natural Earth)"),
    # 2 — Blender cut-in: answer
    scene(2, ("blender", "hook", 2, 0.2), items=[
        stamp((2, 0, 0.1), "VIVEK EXPRESS", YELLOW, "top", 900, 190),
        pill((2, 1), "India ka sabse LAMBA train route", "top2", 56, WHITE),
    ], src="3D animation (illustrative livery)"),
    # 3–5 — the whole route at once (the Short's map)
    scene(3, "map", cam=[(3, QV), (("end", 5), P(V(82.0, 18.5, 38, 62, 4), V(81.5, 17.5, 25, 62, 2)))], items=[
        route(), train(3, [("end", 4), ("end", 3)], "Dibrugarh", "Kanyakumari", n=3, size=0.9),
        dot(3, "DIBRUGARH (Assam)", *ST("Dibrugarh"), ORANGE, 0, 34, pin=True),
        dot((3, 1), "KANYAKUMARI (Tamil Nadu)", *ST("Kanyakumari"), YELLOW, 0, 34, pin=True),
        count(4, 4155, "{:,.0f} km", P((420, 560), (540, 1480)), 90),
        pill((4, 1), "~75 ghante", P((420, 690), (540, 1620)), 70),
        stamp(5, "#1 DISTANCE + TIME", YELLOW, "top", 900, 170),
    ], src=MAP_SRC),
    # 6 — Day 1: Dibrugarh (tea garden photo)
    scene(6, ("photo", TEA, 0.45), items=[
        big(6, "{y}DAY 1{/} · shaam 7 baje", "top", 80),
        photo_item(6, TEA, "center", P((900, 560), (900, 640)), label="DIBRUGARH — Tea City of India", label_col=ORANGE),
    ]),
    # 7–10 — the journey, day by day
    scene(7, "map", cam=[(7, P(V(91.0, 26.0, 9.0, 55, 0), V(91.0, 25.5, 6.5, 55, 0))),
                         (8, P(V(88.6, 26.2, 4.2, 58, 0), V(88.5, 26.0, 3.2, 58, 0))),
                         ((8, 1), P(V(88.6, 26.2, 4.2, 58, 0), V(88.5, 26.0, 3.2, 58, 0))),
                         (9, P(V(85.0, 20.8, 12.0, 55, 0), V(84.5, 20.0, 9.0, 55, 0))),
                         ((9, 1), P(V(81.5, 17.5, 10.0, 55, 0), V(81.5, 17.0, 8.0, 55, 0))),
                         ((10, 1), P(V(77.6, 10.4, 8.0, 55, 0), V(77.6, 10.2, 6.5, 55, 0))),
                         ((10, 3), P(V(77.3, 8.9, 5.5, 58, 0), V(77.3, 8.7, 4.5, 58, 0)))], items=[
        route(),
        train(7, (7, 1), "Dibrugarh", "Guwahati", n=3, size=0.8),
        train((7, 1), ("end", 7), "Guwahati", "New Jalpaiguri", n=3, size=0.8),
        train((8, 1), 9, "New Jalpaiguri", "Bhubaneswar", n=3, size=0.8),
        train(9, (9, 1), "Bhubaneswar", "Vijayawada", n=3, size=0.8),
        train((9, 1), (10, 1), "Vijayawada", "Coimbatore", n=3, size=0.8),
        train((10, 1), (10, 4), "Coimbatore", "Kanyakumari", n=3, size=0.8),
        dot(7, "GUWAHATI · 556 km", *ST("Guwahati"), WHITE, 56),
        dot((7, 1), "NEW JALPAIGURI · 995 km", *ST("New Jalpaiguri"), WHITE, -56),
        dot(8, "CHICKEN'S NECK", 88.25, 26.55, YELLOW, 70, 44, ring=True, marker=False),
        dot((8, 0, 0.6), "NEPAL", 87.4, 27.2, VIOLET, 0, 34, WHITE, marker=False),
        dot((8, 0, 0.9), "BANGLADESH", 89.2, 25.4, (90, 200, 140), 0, 34, marker=False),
        dot((8, 0, 1.2), "BHUTAN", 90.3, 27.3, (255, 170, 90), 0, 34, marker=False),
        dot(9, "BHUBANESWAR · 1,986 km", *ST("Bhubaneswar"), WHITE, 56),
        dot((9, 1), "VIJAYAWADA · 2,779 km", *ST("Vijayawada"), WHITE, 56),
        dot((10, 1), "COIMBATORE · 3,676 km", *ST("Coimbatore"), WHITE, -56),
        dot((10, 2), "THIRUVANANTHAPURAM", *ST("Thiruvananthapuram"), WHITE, -56),
        dot((10, 4), "KANYAKUMARI · 4,155 km", *ST("Kanyakumari"), YELLOW, 70, 40, ring=True),
        big(7, "{y}DAY 2{/} — Guwahati → New Jalpaiguri", "top", 64, until=8),
        big(8, "Siliguri Corridor = {y}CHICKEN'S NECK", "top", 64, until=9),
        big(9, "{y}DAY 3{/} — Bhubaneswar → Vijayawada", "top", 64, until=10),
        big(10, "{y}DAY 4{/} — Coimbatore → {o}KANYAKUMARI", "top", 64),
    ], src=MAP_SRC),
    # 11–12 — 9 states light up
    scene(11, "map", cam=[(0.0, QV), (1.0, P(V(83.0, 20.0, 39, 64, 4), V(82.0, 18.5, 25, 64, 2)))], items=[
        route(a=0.7),
        *[fill(r, s, c, STATE_LABEL.get(s, s)) for r, (s, c) in zip(state_refs(12, 9), STATES9)],
        stamp(11, "9 RAJYA", YELLOW, P((700, 130), (540, 380)), 520, 170),
        pill((11, 1), "57 halts", P((1220, 130), (540, 540)), 60, WHITE),
    ], src="Map: Natural Earth (India's official view) · states on the route: Indian Railways / NFR"),
    # 13 — runs daily, train numbers
    scene(13, ("blender", "name", 13, 0.2), items=[
        stamp(13, "ROZ CHALTI HAI", GREEN, "top", 820, 180),
        tag((13, 1), "TRAIN", "22504", "Dibrugarh → Kanyakumari", ORANGE, P((620, 900), (540, 1380))),
        tag((13, 1, 0.8), "TRAIN", "22503", "Kanyakumari → Dibrugarh", VIOLET, P((1300, 900), (540, 1560))),
    ], src="3D animation (illustrative livery) · Source: Indian Railways"),
    # 14–16 — the name (no portraits of real people), Rock Memorial
    scene(14, ("photo", CAPE, 0.55), items=[
        big(14, "Naam: {y}SWAMI VIVEKANANDA", "top", 76, until=16),
        date((14, 1), "150th JAYANTI", "2013", "Vivekananda", ORANGE, P((560, 580), (540, 820)), 1.0, until=16),
        date(15, "PEHLI RUN", "19", "NOV 2011", GREEN, P((1360, 580), (540, 1380)), 1.0, until=16),
        big(16, "Aur Kanyakumari mein hi hai…", "top", 64),
        photo_item((16, 0, 0.6), ROCK, "center", P((960, 600), (900, 680)), label="VIVEKANANDA ROCK MEMORIAL", label_col=YELLOW),
    ], src="Source: Indian Railways (Railway Budget 2011–12) · background: Photo: Wise Droid · Wikimedia Commons · CC BY-SA 4.0"),
    # 17 — #2
    scene(17, ("color",), items=[big(17, "{c}#2{/} kaun?", "top", 90), custom((17, 0, 0.6), bars)],
          src="Source: Indian Railways timetable (via Wikipedia list of longest train services)"),
    # 18 — recap
    scene(18, "map", dim=120, cam=[(0.0, QV), (1.0, QV)], items=[
        route(a=0.6),
        big(18, "{y}YAAD RAKHO!", "top", 96),
        recap(18, [((18, 1), "4,155 km", "Dibrugarh → Kanyakumari", ORANGE), ((18, 2), "~75 ghante", "distance + time #1", YELLOW),
                   ((18, 3), "9 rajya", "Assam se Kerala tak", VIOLET), ((18, 4), "Vivekananda", "150th jayanti · 2013", GREEN)]),
    ], src="Sources: Indian Railways · NFR · Map: Natural Earth (India's official view)"),
    # 19–22 — exam question (+ answer in the long cut) and the end card
    scene(19, "map", cam=[(0.0, P(V(88.5, 24.5, 22, 60, -6), V(88.5, 23.0, 12, 60, -4))),
                          (1.0, P(V(90.5, 25.5, 16, 60, 6), V(90.0, 24.5, 9, 60, 4)))], items=[
        route(a=0.8),
        dot((20, 1), "HQ: MALIGAON (Guwahati)", *ST("Guwahati"), YELLOW, 70, 40, ring=True),
        quiz(19, "Vivek Express kaunsa", "railway zone chalata hai?", ("Northern", "Northeast Frontier", "Southern", "East Coast"), 1,
             reveal=20, answer_text="B) NORTHEAST FRONTIER"),
    ], src="Source: Indian Railways · Map: Natural Earth (India's official view)"),
]
