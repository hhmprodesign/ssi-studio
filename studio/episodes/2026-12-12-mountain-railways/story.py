"""Mountain Railways of India (UNESCO) — pahad par train kaise chadhti hai? 3 trains, 3 jugaad. Parvati voice.
Short (9:16): lines 1 3 4 7 8 9 11 12 17 18 21 · YouTube (16:9): lines 1–16, 19, 20.
3D = Blender/Cycles shots (blender_rail.py), rendered on GitHub, labelled "3D illustration".
Real photos: Wikimedia Commons (credits in assets/credits.json, on screen with each photo).
Quiz answer (B Matheran) is never shown or said before line 19 (long only)."""
import math
from PIL import Image
import scenes as S
from scenes import *          # noqa: F401,F403

DARJ, GHUM, NJP = (88.26, 27.04), (88.24, 27.01), (88.42, 26.68)
OOTY, METTU, COONOOR = (76.70, 11.41), (76.94, 11.30), (76.80, 11.35)
KALKA, SHIMLA = (76.94, 30.84), (77.17, 31.10)
MATHERAN = (73.27, 18.99)
HIGHLIGHT = {}
BORDERS = []
ZOOMS = [(86.0, 90.5, 25.0, 29.0), (75.0, 78.6, 9.8, 13.0), (75.6, 78.6, 29.6, 32.4)]
LEAD = 0.2
V3D = "3D illustration (not to scale)"
END_CREDIT = ("UNESCO World Heritage Centre · Indian Railways · Map: Natural Earth (India's official view) · Photos: Wikimedia "
              "Commons — Deb Anutosh (CC BY 2.0), Syed Sajidul Islam, Bernard Gagnon, Arpit Chhonker, Soorajkurup, "
              "Amitabha Gupta (CC BY-SA 4.0), Primejyothi (CC BY-SA 3.0), Hari K Patibanda (CC BY 2.0)")
ZIG = ("blender", "mr_zigzag", 4, 0.0)        # second shot inside line 4 (drawn by zig_shot below)


def P(w, t):
    return {"w": w, "t": t}


INDIA = P(V(80.5, 21.5, 34, 88, 0), V(80.5, 21.5, 24, 88, 0))
DARJ_V = P(V(88.25, 26.9, 3.4, 62, -8), V(88.25, 26.9, 2.5, 62, -8))
NILG_V = P(V(76.8, 11.35, 2.6, 62, 8), V(76.8, 11.35, 1.9, 62, 8))
SHIM_V = P(V(77.05, 30.97, 1.9, 62, -8), V(77.05, 30.97, 1.4, 62, -8))


def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5, dur=6.0):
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
        img.alpha_composite(S.shade_band(True, 300 if WIDE else 700, 150))
        img.alpha_composite(S.vignette())
    return fn


def real_tag(text, name):
    def fn(img, t, k, t0):
        x, y = (W / 2, H - 120) if WIDE else (W / 2, 1640)
        pill_xy(img, text, 30 if WIDE else 32, WHITE, x, y, k)
        sp = rich_sprite(S.cred_text(name), 18, 650, 4)
        put(img, sp, x, y + 48, 0.9 * k, min(1, (W - 120) / sp.width))
    return fn


def zig_shot(img, t, k, t0):
    """line 4, second half: the Z-reverse shot, full frame, with a REVERSE arrow tag when it backs up"""
    fr = S.bframe("mr_zigzag", t - t0 + 0.3)
    if k < 1:
        fr.putalpha(int(255 * k))
    img.alpha_composite(fr)
    img.alpha_composite(S.shade_band(True, 420 if WIDE else 760, 150))
    img.alpha_composite(S.vignette())
    kr = ramp(t, t0 + 2.6, t0 + 2.9)
    if kr > 0:
        x, y = (W * 0.72, H * 0.62) if WIDE else (W / 2, H * 0.66)
        put(img, S.stamp_sprite("REVERSE!", RED, 520, 150), x, y, kr, 0.9 + 0.1 * kr)


SCENES = [
    # 1 — hook: the toy train runs under its own track, then the camera rises over the spiral loop
    scene(1, ("blender", "mr_loop", 1, 0.0), items=[
        big(1, "Pahad par {o}TRAIN{/} kaise chadhti hai?", "top", 70 if WIDE else 66),
        stamp((1, 1), "3 UNESCO TRAINS", YELLOW, "top2", 700, 150),
        pill((1, 2), "3 alag JUGAAD!", "bottom", 60, ORANGE, WHITE),
    ], src=V3D),
    # 2 — one World Heritage site, three railways (long)
    scene(2, "map", cam=[(2, INDIA), (("end", 2), INDIA)], items=[
        dot(2, "DARJEELING", *DARJ, CYAN, 56, 30, ring=True),
        dot((2, 0, 0.4), "NILGIRI", *OOTY, GREEN, -56, 30, ring=True),
        dot((2, 0, 0.8), "KALKA–SHIMLA", *SHIMLA, RED, 56, 30, ring=True),
        big(2, "{y}UNESCO{/} World Heritage", "top", 76),
        pill((2, 1), "Mountain Railways of India", "top2", 50, YELLOW),
    ], src="Map: Natural Earth (India's official view) · Source: UNESCO World Heritage Centre"),
    # 3 — Darjeeling Himalayan Railway, 1881 (map → real steam engine)
    scene(3, "map", cam=[(3, INDIA), ((3, 0, 0.5), DARJ_V), (("end", 3), DARJ_V)], items=[
        dot(3, "DARJEELING", *DARJ, CYAN, -56, 30, ring=True),
        dot((3, 0, 0.6), "NEW JALPAIGURI", *NJP, WHITE, 50, 26),
        line((3, 0, 0.6), [NJP, (88.35, 26.80), (88.28, 26.92), GHUM, DARJ], CYAN, 7, 1.0),
        big(3, "Jugaad 1: {c}DARJEELING{/} Himalayan Railway", "top", 60 if WIDE else 56),
        photo_item((3, 1), "dhr_steam.jpg", P((1480, 640), (540, 1330)), P((620, 413), (700, 466)),
                   label="REAL PHOTO · 1881 se chal rahi", label_col=CYAN),
    ], src="Map: Natural Earth (India's official view) · Photo: Syed Sajidul Islam, Wikimedia Commons, CC BY-SA 4.0 (2018)"),
    # 4 — LOOP (aerial over the spiral) → ZIG-ZAG (backs up the next leg)
    scene(4, ("blender", "mr_loop", 4, 6.2), items=[
        big(4, "{y}LOOP:{/} gol ghoom kar upar", "top", 70),
        custom((4, 1, -0.25), zig_shot),
        big((4, 1, -0.25), "{o}ZIG-ZAG:{/} peeche chal kar!", "top", 70),
    ], src=V3D + " · loops + zig-zag reverses: UNESCO"),
    # 5–6 — Ghum, India's highest railway station · 2 ft gauge = toy train (long, real photos)
    scene(5, ("color",), items=[
        custom(5, full_photo("ghum_sign.jpg", 1.0, 1.08, 0.5, 0.5, 5.0), until=6),
        custom(5, real_tag("REAL PHOTO · Ghum station sign", "ghum_sign.jpg"), until=6),
        big(5, "{c}GHUM:{/} 2,258 m", "top", 84, until=6),
        pill((5, 1), "India ka sabse ooncha railway station", "top2", 44, YELLOW, until=6),
        custom(6, full_photo("dhr_steam.jpg", 1.0, 1.12, 0.45, 0.55, 5.0)),
        custom(6, real_tag("REAL PHOTO · Darjeeling Himalayan Railway", "dhr_steam.jpg")),
        big(6, "Patri sirf {y}2 ft{/} (610 mm) chaudi", "top", 66),
        stamp((6, 1), "TOY TRAIN!", CYAN, "top2", 560, 150),
    ]),
    # 7 — Nilgiri Mountain Railway (map → real rack rail)
    scene(7, "map", cam=[(7, INDIA), ((7, 0, 0.5), NILG_V), (("end", 7), NILG_V)], items=[
        dot(7, "OOTY", *OOTY, GREEN, -56, 30, ring=True),
        dot((7, 0, 0.6), "METTUPALAYAM", *METTU, WHITE, 50, 26),
        line((7, 0, 0.6), [METTU, COONOOR, OOTY], GREEN, 7, 1.0),
        big(7, "Jugaad 2: {g}NILGIRI{/} Mountain Railway", "top", 60 if WIDE else 56),
        photo_item((7, 1), "nmr_rack.jpg", P((1480, 640), (540, 1330)), P((620, 413), (700, 466)),
                   label="REAL PHOTO · daanton wali patri", label_col=GREEN),
    ], src="Map: Natural Earth (India's official view) · Photo: Hari K Patibanda, Wikimedia Commons, CC BY 2.0 (2015)"),
    # 8–9 — rack and pinion (macro on the gear → the train on the slope) · India's only rack railway
    scene(8, ("blender", "mr_rack", 8, LEAD), items=[
        big(8, "{y}GEAR{/} daanton ko pakadta hai", "top", 70, until=9),
        pill((8, 1), "har 12.5 m mein 1 m upar (1 in 12.5)", "top2", 44, YELLOW, until=9),
        big(9, "India ki {o}EKMATRA{/} rack railway", "top", 68),
        pill((9, 1), "Mettupalayam → Ooty", "top2", 48, GREEN),
    ], src=V3D + " · Abt rack-and-pinion · gradient: Indian Railways"),
    # 10 — steam rack engines to Coonoor, diesel above (long, real photo)
    scene(10, ("color",), items=[
        custom(10, full_photo("nmr_steam.jpg", 1.0, 1.12, 0.5, 0.5, 6.0)),
        custom(10, real_tag("REAL PHOTO · Nilgiri steam rack engine", "nmr_steam.jpg")),
        big(10, "Mettupalayam → Coonoor: {o}STEAM", "top", 64),
        pill((10, 1), "Coonoor → Ooty: diesel", "top2", 48, WHITE),
    ]),
    # 11 — Kalka–Shimla Railway (map → real gallery bridge)
    scene(11, "map", cam=[(11, INDIA), ((11, 0, 0.45), SHIM_V), (("end", 11), SHIM_V)], items=[
        dot(11, "SHIMLA", *SHIMLA, RED, -56, 30, ring=True),
        dot((11, 0, 0.5), "KALKA", *KALKA, WHITE, 50, 26),
        line((11, 0, 0.5), [KALKA, (76.98, 30.90), (77.08, 30.92), (77.10, 31.02), SHIMLA], RED, 7, 1.0),
        big(11, "Jugaad 3: {r}KALKA–SHIMLA{/} Railway", "top", 62 if WIDE else 58),
        stamp((11, 1), "SURANGEIN!", YELLOW, "top2", 560, 150),
    ], src="Map: Natural Earth (India's official view)"),
    # 12–13 — multi-arch bridge → into the tunnel · 100+ tunnels · Barog (inside the tunnel, long)
    scene(12, ("blender", "mr_tunnel", 12, LEAD), items=[
        big(12, "96 km mein {y}100+ SURANGEIN", "top", 70, until=13),
        photo_item((12, 1), "barog.jpg", P((1500, 660), (540, 1350)), P((540, 360), (640, 426)),
                   label="REAL PHOTO · Barog Tunnel (No. 33)", label_col=YELLOW, until=13),
        big(13, "{y}BAROG:{/} 1,143 m · ~2.5 min", "top", 70),
        pill((13, 1), "Kalka–Shimla ki sabse lambi surang", "top2", 44, WHITE),
    ], src=V3D + " · Photo: Amitabha Gupta, Wikimedia Commons, CC BY-SA 4.0 (2025) · Source: UNESCO, Indian Railways"),
    # 14 — 1903, Kalka 656 m → Shimla 2,075 m (long, real bridge photo)
    scene(14, ("color",), items=[
        custom(14, full_photo("ksr_bridge.jpg", 1.0, 1.10, 0.5, 0.5, 7.0)),
        custom(14, real_tag("REAL PHOTO · Kalka–Shimla Railway bridge", "ksr_bridge.jpg")),
        date(14, "SHURU", "1903", "Kalka–Shimla", RED, P((330, 560), (300, 560)), 0.85),
        count((14, 1), 656, "Kalka {:,.0f} m", P((1360, 520), (700, 1220)), 56, WHITE),
        count((14, 2), 2075, "Shimla {:,.0f} m", P((1360, 650), (700, 1360)), 64, YELLOW),
    ]),
    # 15 — recap: UNESCO years (long)
    scene(15, "map", dim=120, cam=[(0.0, INDIA), (1.0, INDIA)], items=[
        big(15, "{y}UNESCO{/} list mein kab?", "top", 80),
        recap(15, [(15, "1999", "Darjeeling Himalayan", CYAN), ((15, 1), "2005", "Nilgiri Mountain", GREEN),
                   ((15, 2), "2008", "Kalka–Shimla", RED)]),
    ], src="Source: UNESCO World Heritage Centre (Mountain Railways of India, 944ter)"),
    # 16–19 — exam question (answer only in the long cut) + end card
    scene(16, "map", cam=[(0.0, INDIA), (1.0, INDIA)], items=[
        dot([16, 17], "Darjeeling", *DARJ, CYAN, 50, 26),
        dot([16, 17], "Nilgiri", *OOTY, GREEN, 50, 26),
        dot([16, 17], "Kalka–Shimla", *SHIMLA, RED, 46, 26),
        dot(19, "MATHERAN", *MATHERAN, YELLOW, 50, 30, ring=True),
        quiz(16, "Mountain Railways of India mein judne ke liye", "UNESCO TENTATIVE LIST par kaun?",
             ("Konkan", "Matheran", "Udhampur–Baramulla", "Lumding–Silchar"), 1, reveal=19, answer_text="B) MATHERAN"),
        quiz(17, "Mountain Railways of India mein judne ke liye", "UNESCO TENTATIVE LIST par kaun?",
             ("Konkan", "Matheran", "Udhampur–Baramulla", "Lumding–Silchar"), 1),
    ], src="Map: Natural Earth (India's official view) · Source: UNESCO World Heritage Centre (tentative list, 2014)"),
]
