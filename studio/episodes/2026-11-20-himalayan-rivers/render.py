"""Major Rivers of India — Part 1: Himalayan rivers (Indus, Satluj, Brahmaputra, Ganga).
Facts: NCERT Class 9 & 11 (Drainage). Usage: python render.py preview t1 t2 …  |  python render.py"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from PIL import Image, ImageDraw
import mapkit as mk
from mapkit import W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease_out, to_screen

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
s1, s2, s3, s4, s5, s6, s7, s8, s9 = (T[i][0] for i in range(1, 10))
DUR = round(T[9][1] + 1.6, 2)

# ── rivers (Natural Earth centre-lines, extended by hand to their Tibetan sources) ──
SRC = {"indus": (81.67, 31.25), "satluj": (81.25, 30.72), "brahma": (82.05, 30.33), "ganga": (79.08, 30.93)}
SEA_E = [(90.55, 22.75), (90.75, 22.2)]
COURSE = {
    "indus": mk.river_course({"Indus"}, SRC["indus"], extra_start=[SRC["indus"], (81.2, 31.55), (80.5, 32.0), (79.95, 32.4)]),
    "satluj": mk.river_course({"Sutlej"}, SRC["satluj"]),
    "brahma": mk.river_course({"Yarlung", "Dihang", "Brahmaputra"}, SRC["brahma"],
                              extra_start=[SRC["brahma"], (83.0, 29.9), (84.2, 29.5), (85.5, 29.3), (86.8, 29.25)], extra_end=SEA_E),
    "ganga": None,
}
# Ganga: Bhagirathi by hand from Gaumukh to Devprayag, then Natural Earth's Ganges from Devprayag on
_g = mk.river_course({"Ganges"}, (79.84, 30.89), extra_end=SEA_E)
_dev = (78.6, 30.15)
_i = min(range(len(_g)), key=lambda i: math.hypot(_g[i][0] - _dev[0], _g[i][1] - _dev[1]))
COURSE["ganga"] = [SRC["ganga"], (78.94, 30.99), (78.75, 30.85), (78.44, 30.73), (78.48, 30.38), _dev] + _g[_i + 1:]
PATHS = {k: mk.make_path(v) for k, v in COURSE.items()}
COL = {"indus": mk.CYAN, "satluj": mk.GREEN, "brahma": mk.VIOLET, "ganga": mk.ORANGE}
TRACE = {"indus": (s3 + 0.4, s3 + 6.6), "satluj": (s4 + 0.3, s4 + 3.4), "brahma": (s5 + 0.3, s5 + 6.8), "ganga": (s6 + 2.0, s6 + 6.6)}

LEVELS = [mk.Level("W", 30, 130, -30, 60, 14), mk.Level("A", 55, 105, 0, 50, 60), mk.Level("B", 70, 98, 12, 42, 200)]
HL = {"India": (mk.BYNAME["India"], (255, 214, 150), 0.22)}

CAM = [(0, 79, 22, 30), (2.0, 79, 23, 28), (s2 - 0.1, 81.8, 30.9, 9), (s2 + 1.2, 81.6, 30.8, 5.5),
       (s3 - 0.2, 81.6, 30.8, 5.4), (s3 + 1.4, 79.0, 32.0, 9), (s3 + 4.8, 73.5, 28.0, 18), (s4 - 0.3, 73.5, 28.0, 19),
       (s4 + 0.8, 78.5, 30.8, 9.5), (s5 - 0.3, 78.4, 30.8, 9.5),
       (s5 + 0.8, 84.5, 29.8, 10), (s5 + 4.2, 91.5, 28.0, 12), (s6 - 0.4, 91.0, 26.5, 13),
       (s6 + 0.8, 79.1, 30.6, 5.5), (s6 + 2.2, 79.3, 30.4, 6), (s6 + 6.0, 84.5, 26.0, 18), (s7 - 0.2, 84.5, 26.0, 18),
       (s7 + 0.6, 83, 25, 22), (s7 + 1.9, 83, 25, 22), (s7 + 3.4, 89.6, 23.2, 7.5), (s8, 89.6, 23.2, 7.0), (DUR, 89.6, 23.2, 6.6)]

_ready = False


def setup():
    global _ready
    if not _ready:
        mk.build_levels(LEVELS, HL, OUT + "cache")
        _ready = True


def label(img, cam, txt, lon, lat, a, size=34, col="{w}", spacing=3, weight=800, dx=0, dy=0, scale=1.0):
    if a > 0:
        x, y = to_screen(lon, lat, cam)
        put(img, rich_sprite(col + txt, size, weight, 6, True, spacing), x + dx, y + dy, a, scale)


def frame(t):
    setup()
    cx, cy, vw = mk.camera(CAM, t)
    cam = (cx, cy + 0.12 * vw * H / W, vw)    # focus point sits at ~62% height, below the captions
    img = mk.map_frame(LEVELS, cam, {"India": 0.85 * (1 - ramp(t, s8 - 0.2, s8 + 0.3))})

    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    river_alpha = 1 - ramp(t, s8 - 0.1, s8 + 0.4)
    heads = []
    for k in ("indus", "satluj", "brahma", "ganga"):
        a, b = TRACE[k]
        frac = mk.ease((t - a) / (b - a)) if t > a else 0
        if frac <= 0:
            continue
        pts = mk.screen_pts(mk.path_upto(PATHS[k], frac), cam, ss)
        width = max(4.0, min(8.0, 1080 / cam[2] * 0.06))
        # rivers not being talked about fade back a little
        active = (a - 0.3 <= t <= b + 1.2) or (s7 <= t)
        mk.glow_line(d, pts, COL[k], width, river_alpha * (1.0 if active else 0.7), ss)
        if frac < 0.999 and pts:
            heads.append((pts[-1][0] / ss, pts[-1][1] / ss, COL[k]))
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    for x, y, c in heads:
        put(img, mk.radial(c, 60, 1.8), x, y, 0.9)
        put(img, mk.radial((255, 255, 255), 14, 1.2), x, y, 1.0)

    # source dots (hook) — the three rivers start close together
    a_src = vis(t, 2.2, s3 + 0.6, 0.3, 0.4)
    if a_src > 0:
        starts = {"indus": 2.2, "satluj": s2 + 3.3, "brahma": s2 + 3.6}   # Indus first (hook), others on "do aur nadiyan"
        for i, k in enumerate(("indus", "satluj", "brahma")):
            kk = a_src * ramp(t, starts[k], starts[k] + 0.3)
            x, y = to_screen(*SRC[k], cam)
            pulse = (1 + 0.18 * math.sin(t * 6 + i)) * (lerp(1.0, 1.9, 1 - ramp(t, s2 + 0.5, s2 + 1.5)) if k == "indus" else 1.0)
            put(img, mk.radial(COL[k], 70, 1.6), x, y, kk, pulse)
            put(img, mk.radial((255, 255, 255), 12, 1.0), x, y, kk)

    # delta glow
    a_d = ramp(t, s7 + 2.6, s7 + 3.3) * (1 - ramp(t, s8 - 0.1, s8 + 0.3))
    if a_d > 0:
        x, y = to_screen(89.4, 22.3, cam)
        put(img, mk.radial((60, 255, 140), 260, 1.4), x, y, a_d * (0.75 + 0.25 * math.sin(t * 5)))

    img.alpha_composite(mk.vertical_shade())

    # ── map labels & pins ──
    reg = vis(t, 1.2, s8, 0.4, 0.3)
    label(img, cam, "TIBET", 86.0, 31.6, reg * 0.85, 30, spacing=6)
    label(img, cam, "NEPAL", 84.0, 28.3, reg * 0.8 * (1 - ramp(t, s2 - 0.3, s2)) + reg * 0.8 * ramp(t, s5, s5 + 0.4), 24)
    label(img, cam, "INDIA", 79.0, 22.5, reg * 0.9, 44, "{w}", 8)

    a_m = vis(t, s2 + 0.2, s3 + 1.2, 0.3, 0.4)
    if a_m > 0:
        x, y = to_screen(81.48, 30.68, cam); mk.put_pin(img, x, y, a_m, mk.RED, t, s2 + 0.2)
        put(img, rich_sprite("{c}Mansarovar", 40, 850, 6), x + 95, y + 62, a_m)
        x, y = to_screen(81.22, 30.73, cam); put(img, rich_sprite("Rakshastal", 26, 700, 5), x - 70, y + 34, a_m * ramp(t, s2 + 0.8, s2 + 1.1))
        x, y = to_screen(81.31, 31.07, cam)
        tri = [(x, y - 22), (x - 20, y + 12), (x + 20, y + 12)]
        ImageDraw.Draw(img).polygon(tri, fill=(255, 255, 255, int(235 * a_m * ramp(t, s2 + 1.0, s2 + 1.3))))
        put(img, rich_sprite("Mt Kailash", 26, 700, 5), x, y - 46, a_m * ramp(t, s2 + 1.0, s2 + 1.3))

    label(img, cam, "SINDHU", 77.3, 34.75, vis(t, s3 + 2.6, s4 + 0.2), 40, "{c}", 4, 900)
    label(img, cam, "Ladakh", 77.6, 33.6, vis(t, s3 + 1.6, s4 + 0.2) * 0.9, 28, "{w}", 2, 700)
    label(img, cam, "PAKISTAN", 69.6, 28.6, vis(t, s3 + 3.2, s4 + 0.2) * 0.85, 30, "{w}", 5)
    label(img, cam, "Arabian Sea", 66.0, 21.0, vis(t, s3 + 5.2, s4 + 0.2), 34, "{c}", 2, 700)

    label(img, cam, "SATLUJ", 77.0, 30.6, vis(t, s4 + 1.6, s5), 38, "{g}", 4, 900)
    a_sk = vis(t, s4 + 1.0, s5, 0.3, 0.3)
    if a_sk > 0:
        x, y = to_screen(78.75, 31.82, cam); mk.put_pin(img, x, y, a_sk, mk.ORANGE, t, s4 + 1.0)
        put(img, pill_sprite("Shipki La", 32, mk.WHITE, mk.NAVY), x + 120, y - 40, a_sk, pop(t, s4 + 1.2))

    label(img, cam, "Tsangpo", 86.6, 29.85, vis(t, s5 + 1.9, s6), 34, "{v}", 2, 850)
    label(img, cam, "Siang", 95.9, 28.6, vis(t, s5 + 3.9, s6), 34, "{v}", 2, 850)
    label(img, cam, "BRAHMAPUTRA", 92.0, 26.85, vis(t, s5 + 5.0, s6 + 0.2), 36, "{v}", 3, 900)
    label(img, cam, "BHUTAN", 90.4, 27.6, vis(t, s5 + 3.0, s6) * 0.8, 22)
    label(img, cam, "BANGLADESH", 90.2, 24.0, (vis(t, s5 + 5.0, s6) + vis(t, s7 + 2.6, s8)) * 0.8, 24)

    a_g = vis(t, s6 + 0.6, s7, 0.3, 0.3)
    if a_g > 0:
        x, y = to_screen(*SRC["ganga"], cam); mk.put_pin(img, x, y, a_g, mk.ORANGE, t, s6 + 0.6)
        put(img, pill_sprite("Gaumukh (Gangotri)", 32, mk.WHITE, mk.NAVY), x + 175, y - 30, a_g, pop(t, s6 + 0.8))
    label(img, cam, "GANGA", 81.6, 26.6, vis(t, s6 + 4.0, s7 + 2.0), 40, "{o}", 4, 900)

    a_s = vis(t, s7 + 3.0, s8, 0.3, 0.3)
    label(img, cam, "Sundarbans", 89.2, 21.75, a_s, 40, "{g}", 2, 900, scale=pop(t, s7 + 3.0))
    label(img, cam, "Bay of Bengal", 89.0, 20.6, a_s * 0.9, 32, "{c}", 2, 700)
    label(img, cam, "Ganga", 88.3, 24.4, a_s * 0.9, 28, "{o}", 2, 850)
    label(img, cam, "Brahmaputra", 90.0, 25.4, a_s * 0.9, 28, "{v}", 2, 850)

    # ── captions ──
    k = vis(t, 0.05, s2 - 0.1, 0.15, 0.2)
    if k > 0:
        sp = rich_sprite("{w}India{/} ka naam jis|{c}nadi{/} se pada...", 64)
        put(img, sp, W / 2, 330, k, pop(t, 0.05, 0.3) * mk.fit(sp))
        sp = rich_sprite("wo India mein", 60)
        put(img, sp, W / 2, 485, k * ramp(t, 2.3, 2.5), pop(t, 2.3, 0.3))
        sp = rich_sprite("{y}SHURU HI NAHI HOTI!", 88, 900, 10)
        put(img, sp, W / 2, 575, k * ramp(t, 3.2, 3.4), pop(t, 3.2, 0.35, 0.3) * mk.fit(sp))
    mk.caption(img, t, "{c}Mansarovar Lake{/}, Tibet|yahin se {y}3 badi nadiyan!", s2, s3 - 0.05)
    mk.caption(img, t, "{c}1. SINDHU{/} (Indus)|{y}2,880 km{/} · Arabian Sea tak", s3, s4 - 0.05)
    mk.caption(img, t, "{g}2. SATLUJ|{y}Shipki La{/} se India mein", s4, s5 - 0.05)
    mk.caption(img, t, "{v}3. BRAHMAPUTRA|Indus se bhi {y}thodi lambi!", s5, s6 - 0.05)
    mk.caption(img, t, "Aur {o}GANGA?|{w}Gaumukh se · {y}2,525 km", s6, s7 - 0.05)
    mk.caption(img, t, "Ganga + Brahmaputra =|Duniya ka {g}SABSE BADA{/} delta", s7, s8 - 0.05)
    src = vis(t, s3 + 0.3, s8 - 0.05, 0.3, 0.2)
    put(img, rich_sprite("Source: NCERT", 26, 600, 4), W / 2, 510, src * 0.85)

    mk.quiz_overlay(img, t, s8, s9, "Bhagirathi + Alaknanda kahan", "milkar Ganga banti hain?",
                    ("Rudraprayag", "Devprayag", "Karnaprayag", "Haridwar"))
    ke = ramp(t, s9 - 0.2, s9 + 0.25)
    if ke > 0:
        put(img, mk.end_card("Map: Natural Earth (official Indian boundary) · Relief: NASA · Facts: NCERT"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


def sound():
    s = mk.Sfx(DUR)
    s.boom(0.35, 0.5); s.whoosh(0.6, 0.25, 1.0); s.shimmer(s1 + 1.6, 1.4, 0.08)
    for tw in (s2, s3 + 0.2, s4, s5, s6, s7, s7 + 1.9):
        s.whoosh(tw, 0.2)
    for tp, f in ((0.05, 700), (0.9, 1100), (s2, 880), (s2 + 0.2, 990), (s3, 880), (s4, 880), (s4 + 1.0, 990), (s5, 880),
                  (s6, 880), (s6 + 0.6, 990), (s7, 880), (s7 + 3.0, 1200), (s8, 1100), (s9, 880)):
        s.pop(tp, f)
    for k, (a, b) in TRACE.items():
        s.water(a, b - a + 0.6, 0.1)
    s.shimmer(s7 + 2.8, 1.8, 0.1)
    return s


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "himalayan_rivers.mp4")
