"""Cloud seeding — "Artificial Rain kaise hoti hai? 15 second mein samjho!"
All drawn (no photos). Scenes:
  sky (lines 1–5, one continuous world): storm cloud + lightning + stopwatch hook → 15 s countdown ring →
      plane flies into the cloud → flares (salt for warm / silver iodide for cold clouds) → zoom inside: droplets
      fly to the crystals, merge and grow → rain pours on the city, countdown hits 0 → "BAARISH!"
  clear (6): blue sky + sun, plane fires flares, nothing happens → NO CLOUD = NO RAIN stamp
  history (7): glowing timeline, 1946 USA → 1951 India cards with rolling year counter
  solapur (8): rain-gauge bars (normal vs seeded, +18%) + 56+ countries dot burst
  delhi (9): smoggy skyline, thin wisps, moisture meter stuck low, "IIT Kanpur trials" pill
  quiz (10) over drifting clouds · end card (11)
Voice: Indic Parler-TTS "rudra" (falls back to Kokoro male_deep). Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
import vfx3d as vx
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, MONT,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: T[i][0] for i in T}; E = {i: T[i][1] for i in T}
DUR = round(E[11] + 1.6, 2)
WH = 0.15
SCENES = [("sky", -9, S[6] - WH), ("clear", S[6] - WH, S[7] - WH), ("history", S[7] - WH, S[8] - WH),
          ("solapur", S[8] - WH, S[9] - WH), ("delhi", S[9] - WH, S[10] - WH), ("quizbg", S[10] - WH, DUR + 9)]
CD0, CD1 = S[2], E[5] + 0.2                       # 15 → 0 countdown runs over the four steps
GREY = (150, 160, 175)


# ── shared drawing ──────────────────────────────────────────────────────
def vgrad(top, bot, h=H, w=W):
    k = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a = np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
    return Image.fromarray(np.repeat(a, w, 1).astype(np.uint8)).convert("RGBA")


@lru_cache(4)
def sky_bg(kind):
    return vgrad(*{"storm": ((14, 22, 48), (58, 78, 112)), "blue": ((40, 120, 210), (150, 205, 245)),
                   "smog": ((120, 112, 100), (178, 160, 130)), "night": ((10, 18, 44), (36, 62, 110))}[kind])


def put_cloud(img, seed, x, y, w, h, look, a=1.0, drift=0.0, scale=1.0):
    put(img, vx.cloud_tex(seed, int(w) // 2 * 2, int(h) // 2 * 2, look), x + drift, y, a, scale)


STORM, WHITE_C, THIN = "storm", "white", "smog"


def fog_layers(img, t, color, a=1.0, speed=1.0, seeds=(1, 2, 3), y=1000, h=900):
    """Drifting fog bands at three depths (parallax) — gives the scene air and depth."""
    for i, sd in enumerate(seeds):
        z = 0.6 + i * 0.35
        f = vx.fog_tex(sd, 2400, h, color, 0.35 + 0.15 * i)
        x = W / 2 + ((t * 30 * z * speed + i * 500) % 1200) - 600
        put(img, f, x, y + i * 120, a)


@lru_cache(4)
def skyline(col, seed=4):
    rng = np.random.default_rng(seed)
    c = Image.new("RGBA", (W + 200, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    x = 0
    while x < W + 200:
        bw = int(rng.uniform(60, 140)); bh = int(rng.uniform(120, 430))
        d.rectangle((x, 520 - bh, x + bw, 520), fill=col)
        if rng.random() < 0.3:
            d.rectangle((x + bw * 0.4, 520 - bh - 40, x + bw * 0.55, 520 - bh), fill=col)
        for wy in range(520 - bh + 24, 505, 38):
            for wx in range(x + 12, x + bw - 14, 26):
                if rng.random() < 0.35:
                    d.rectangle((wx, wy, wx + 10, wy + 16), fill=(255, 214, 120, 170))
        x += bw + int(rng.uniform(4, 16))
    return c


def put_plane(img, x, y, t, a=1.0, scale=1.0, tilt=0.0, blur=6.0):
    """3D-shaded aircraft with spinning props, bank and motion blur; soft shadow below it."""
    p = vx.plane_frame(t, bank=tilt, blur=blur)
    sh = Image.new("RGBA", (int(420 * scale), int(60 * scale)), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((0, 0, sh.width, sh.height), fill=(0, 0, 20, 70))
    put(img, sh.filter(ImageFilter.GaussianBlur(14)), x - 20 * scale, y + 150 * scale, a)
    put(img, p, x, y, a, scale)


def rack(x, y, scale=1.0):
    """Screen position of the flare rack under the wing (sprite 620x300, rack at 279,238)."""
    return x + (279 - 310) * scale, y + (238 - 150) * scale


def flare_trail(img, x0, y0, t, t0, color, n=26, length=420, seed=1):
    """Glowing sparks streaming back (left) from a point, born from t0."""
    if t < t0:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        ph = ((t - t0) * 1.3 + i / n) % 1
        x = x0 - ph * length + rng.uniform(-10, 10); y = y0 + ph * rng.uniform(30, 140) + math.sin(t * 9 + i) * 6
        r = (1 - ph) * rng.uniform(6, 13); al = int(255 * (1 - ph) * min(1, (t - t0) / 0.3))
        d.ellipse((x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6), fill=color + (al // 3,))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, al))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(lay)


def crystal(d, x, y, r, col, w=4, rot=0.0):
    for k in range(3):
        a = rot + k * math.pi / 3
        dx, dy = math.cos(a) * r, math.sin(a) * r
        d.line((x - dx, y - dy, x + dx, y + dy), fill=col, width=w)
        for s in (-1, 1):
            bx, by = x + s * dx * 0.55, y + s * dy * 0.55
            for b in (-1, 1):
                ang = a + b * math.pi / 4
                d.line((bx, by, bx + s * math.cos(ang) * r * 0.32, by + s * math.sin(ang) * r * 0.32), fill=col, width=max(2, w - 1))


def drop_sprite():
    return vx.drop_3d(60)


def rain(img, t, t0, dens=1.0, col=(200, 225, 255), top=0, bot=H, seed=5):
    """Three depth layers: far (thin, slow, faint) → near (thick, fast, blurred)."""
    if t < t0:
        return
    k = min(1, (t - t0) / 0.6)
    for li, (n, wid, ln, sp0, al, bl) in enumerate(((120, 2, 34, 1500, 110, 0), (90, 3, 52, 2100, 170, 0), (36, 6, 110, 2900, 150, 3))):
        rng = np.random.default_rng(seed + li)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i in range(int(n * dens)):
            x0 = rng.uniform(-100, W + 60); sp = sp0 * rng.uniform(0.85, 1.15); ph = rng.uniform(0, 1)
            y = top + ((ph * (bot - top) + (t - t0) * sp) % (bot - top))
            if y > top + (t - t0) * sp:
                continue
            x = x0 + (y - top) * 0.12
            d.line((x, y, x - ln * 0.15, y - ln), fill=col + (int(al * k),), width=wid)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(bl)) if bl else lay)


def splashes(img, t, t0, y, seed=9):
    if t < t0 + 0.4:
        return
    rng = np.random.default_rng(seed); d = ImageDraw.Draw(img)
    for i in range(22):
        x = rng.uniform(40, W - 40); ph = ((t - t0) * rng.uniform(1.5, 2.6) + rng.uniform(0, 1)) % 1
        r = 8 + ph * 46
        d.ellipse((x - r, y - r * 0.28, x + r, y + r * 0.28), outline=(210, 235, 255, int(200 * (1 - ph))), width=3)


def countdown(img, t):
    """15 → 0 stopwatch ring (only during the four steps)."""
    a = vis(t, CD0 - 0.35, CD1 + 0.9, 0.3, 0.4)
    if a <= 0:
        return
    k = min(max((t - CD0) / (CD1 - CD0), 0), 1); n = max(0, math.ceil(15 * (1 - k) - 1e-6))
    done = t >= CD1
    c = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.ellipse((20, 20, 240, 240), fill=(8, 18, 46, 215), outline=(255, 255, 255, 60), width=6)
    col = GREEN if done else (ORANGE if n <= 5 else YELLOW)
    d.arc((26, 26, 234, 234), -90, -90 + 360 * (1 - k), fill=col, width=16)
    d.text((130, 122), "0" if done else str(n), font=MONT(104, 900), anchor="mm", fill=WHITE)
    d.text((130, 196), "SEC", font=MONT(28, 800), anchor="mm", fill=(190, 205, 230))
    tick = 1 + 0.08 * max(0, 1 - ((t - CD0) % (1 / 1.0)) * 6) if not done else pop(t, CD1, 0.4, 0.35)
    put(img, c, W / 2 + 300, 640, a, 0.78 * tick)


# ── scene: sky (lines 1–5) ──────────────────────────────────────────────
def lightning_flash(t):
    for tf in (0.6, 1.9, 3.1):
        if S[1] + tf <= t < S[1] + tf + 0.16:
            return 1 - (t - S[1] - tf) / 0.16
    return 0.0


def bolt(img, t, cx, fl):
    d = ImageDraw.Draw(img); rng = np.random.default_rng(int(t * 10))
    x, y = cx + rng.uniform(-220, 220), 1160; pts = [(x, y)]
    while y < 1640:
        x += rng.uniform(-60, 60); y += rng.uniform(50, 90); pts.append((x, y))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.line(pts, fill=(150, 190, 255, int(255 * fl)), width=26)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(12)))
    d.line(pts, fill=(255, 255, 255, int(255 * fl)), width=7)


def sky_scene(t):
    inside = ramp(t, S[4] - 0.35, S[4] + 0.35) * (1 - ramp(t, S[5] - 0.3, S[5] + 0.1))
    dark = ramp(t, S[2] - 0.3, S[2] + 0.6)
    img = Image.blend(sky_bg("storm"), sky_bg("night"), 0.65 * dark).convert("RGBA")
    fl = lightning_flash(t)
    push = 1 + 0.10 * ease(min(1, t / max(S[4], 1)))                       # slow camera push-in
    # far clouds (small, hazy, slow) → mid → the big cloud
    for i, (x, y, sc) in enumerate([(160, 760, 0.55), (860, 700, 0.5), (500, 610, 0.42), (1000, 880, 0.6)]):
        put_cloud(img, 10 + i, ((x + t * 9) % (W + 500)) - 250, y, 760 * sc, 380 * sc, "storm", 0.55)
    fog_layers(img, t, (60, 74, 104), 0.5, 0.6, (11, 12, 13), y=1150, h=700)
    cx = W / 2 + 40 * math.sin(t * 0.45)
    put(img, vx.lit_cloud(3, 1240, 620, "storm", fl), cx, 960, 1.0, push * (1 + 0.015 * math.sin(t * 1.3)))
    if fl:
        img.alpha_composite(Image.new("RGBA", (W, H), (190, 205, 255, int(70 * fl))))
        bolt(img, t, cx, fl)
    put(img, skyline((18, 26, 48, 255)), W / 2 + 60 - (t * 6) % 100, H - 260, 1.0)
    # hook stopwatch
    k = vis(t, S[1] + 0.8, S[2] + 0.1, 0.25, 0.3)
    if k > 0:
        sw = Image.new("RGBA", (300, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(sw)
        d.rounded_rectangle((120, 0, 180, 40), 10, fill=ORANGE); d.ellipse((10, 40, 290, 320), fill=WHITE)
        d.ellipse((30, 60, 270, 300), fill=NAVY)
        ang = (t - S[1]) * 4
        d.line((150, 180, 150 + 95 * math.sin(ang), 180 - 95 * math.cos(ang)), fill=ORANGE, width=10)
        d.text((150, 245), "15s", font=MONT(46, 900), anchor="mm", fill=WHITE)
        put(img, sw, W / 2, 1300, k, pop(t, S[1] + 0.8, 0.45, 0.4) * 0.9)
    # plane: comes in big from the bottom-left (close to camera), climbs and shrinks into the cloud (depth)
    if t >= S[2] - 0.25 and t < S[4] + 0.2:
        q = ease(min(1, (t - S[2] + 0.25) / (E[3] - S[2] + 0.5)))
        sc = lerp(1.25, 0.62, q)
        px = lerp(-260, W / 2 + 140, q); py = lerp(1500, 1040, q) + math.sin(t * 2.4) * 8
        a = 1 - ramp(t, S[4] - 0.3, S[4] + 0.1)
        put_plane(img, px, py, t, a, sc, lerp(9, 3, q), blur=lerp(14, 5, q))
        if a > 0:
            rx, ry = rack(px, py, sc)
            flare_trail(img, rx, ry, t, S[3] + 0.1, ORANGE, length=420 * sc, seed=1)
            flare_trail(img, rx - 20 * sc, ry - 8 * sc, t, S[3] + 1.0, CYAN, length=420 * sc, seed=2)
        # wisps of cloud passing in front of the plane once it is inside
        put(img, vx.fog_tex(21, 1800, 500, (150, 160, 182), 0.6), W / 2 + 300 - (t * 160) % 900, py + 40,
            ramp(t, E[3] - 1.2, E[3]) * a)
    # line 3 cards: warm vs cold
    for j, (txt, col, x) in enumerate((("GARAM baadal|{o}NAMAK", ORANGE, W / 2 - 215), ("THANDA baadal|{c}SILVER IODIDE", CYAN, W / 2 + 215))):
        kk = vis(t, S[3] + 0.3 + j * 0.9, S[4] - 0.2, 0.25, 0.25)
        if kk > 0:
            card = Image.new("RGBA", (410, 210), (0, 0, 0, 0)); dc = ImageDraw.Draw(card)
            dc.rounded_rectangle((5, 5, 405, 205), 30, fill=(8, 18, 46, 225), outline=col + (255,), width=6)
            l1, l2 = txt.split("|")
            dc.text((205, 62), l1, font=MONT(38, 850), anchor="mm", fill=WHITE)
            dc.text((205, 128), l2[3:], font=MONT(44 if j == 0 else 36, 900), anchor="mm", fill=col)
            dc.text((205, 178), "0°C se upar" if j == 0 else "0°C se neeche · barf jaisa crystal", font=MONT(22, 700), anchor="mm", fill=(190, 205, 230))
            put(img, card, x, 1600, kk, pop(t, S[3] + 0.3 + j * 0.9, 0.35, 0.25) * 0.98)
    # line 4: fly INTO the cloud — fog layers rush past, droplets fly to glowing crystals and swell into drops
    if inside > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (196, 206, 224, int(235 * inside))))
        for i in range(3):
            z = ((t - S[4]) * 0.45 + i / 3) % 1                                  # each layer comes towards camera
            put(img, vx.fog_tex(31 + i, 1600, 1100, (236, 242, 252), 0.7), W / 2 + (i - 1) * 140, 1000,
                inside * math.sin(z * math.pi), 0.8 + z * 1.6)
        q = min(1, max(0, (t - S[4]) / max(E[4] - S[4], 0.5)))
        rng = np.random.default_rng(3)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        centres = [(W / 2 - 230, 960), (W / 2 + 230, 1080), (W / 2, 1340)]
        for ci, (cx2, cy2) in enumerate(centres):
            crystal(d, cx2, cy2, 62, (80, 190, 255, int(255 * inside)), 8, t * 0.8 + ci)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(lay)
        for ci, (cx2, cy2) in enumerate(centres):
            for k2 in range(14):
                ang = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(190, 330); zz = rng.uniform(0.6, 1.3)
                rr = r0 * (1 - ease(min(1, q * 1.4 - k2 * 0.04 + 0.1)))
                if rr < 30:
                    continue
                put(img, vx.sphere(int(13 * zz)), cx2 + math.cos(ang + t * 0.6) * rr, cy2 + math.sin(ang + t * 0.6) * rr, inside)
            put(img, drop_sprite(), cx2, cy2 + 10, inside * ramp(t, S[4] + 0.6, S[4] + 1.0), 0.3 + 0.8 * ease_out(q))
        mw = 520; mx = W / 2 - mw / 2; my = 1580; d = ImageDraw.Draw(img)
        d.rounded_rectangle((mx, my, mx + mw, my + 44), 22, fill=(8, 18, 46, int(220 * inside)))
        d.rounded_rectangle((mx + 6, my + 6, mx + 6 + (mw - 12) * ease(q), my + 38), 16, fill=ORANGE + (int(255 * inside),))
        put(img, rich_sprite("{o}BHAARI", 46, 900, 6), W / 2, my + 100, inside * ramp(t, S[4] + 1.6, S[4] + 1.9), pop(t, S[4] + 1.6, 0.35, 0.3))
    # line 5: rain pours over the city
    rain(img, t, S[5] - 0.05, 1.2, top=1150)
    splashes(img, t, S[5] - 0.05, H - 40)
    kb = vis(t, E[5] - 0.2, S[6] + 0.2, 0.2, 0.2)
    if kb > 0:
        put(img, rich_sprite("{c}BAARISH!", 120, 900, 10), W / 2, 1300, kb, pop(t, E[5] - 0.2, 0.5, 0.5))
    countdown(img, t)
    return img


# ── scene: clear sky (line 6) ───────────────────────────────────────────
def clear_scene(t):
    img = sky_bg("blue").copy()
    a = S[6]
    img.alpha_composite(vx.god_rays(W, H, W // 2 + 260, 640, 16, (255, 240, 200), 70))
    sun = Image.new("RGBA", (520, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(sun)
    for r, al in ((250, 40), (190, 70), (120, 255)):
        d.ellipse((260 - r, 260 - r, 260 + r, 260 + r), fill=(255, 226, 110, al))
    put(img, sun.filter(ImageFilter.GaussianBlur(3)), W / 2 + 260, 640, 1, 1 + 0.03 * math.sin(t * 3))
    for i, (x, y, sc) in enumerate([(180, 880, 0.35), (900, 980, 0.3)]):
        put_cloud(img, 40 + i, x + t * 12, y, 760 * sc, 380 * sc, "white", 0.85)
    put(img, skyline((70, 110, 160, 255)), W / 2 + 60, H - 260, 1.0)
    q = ease(min(1, (t - a + 0.2) / 2.4))
    px = lerp(-280, W + 280, q); py = 1080 + math.sin(t * 2) * 10
    put_plane(img, px, py, t, 1, 0.95, 3, blur=10)
    rx, ry = rack(px, py, 0.95)
    flare_trail(img, rx, ry, t, a + 0.2, ORANGE, seed=4)
    ks = ramp(t, a + 1.6, a + 1.9)
    if ks > 0:
        sz = 360; c = Image.new("RGBA", (sz, sz), (0, 0, 0, 0)); dd = ImageDraw.Draw(c)
        dd.ellipse((10, 10, sz - 10, sz - 10), outline=RED, width=26)
        dd.line((80, 80, sz - 80, sz - 80), fill=RED, width=30); dd.line((sz - 80, 80, 80, sz - 80), fill=RED, width=30)
        put(img, c, W / 2, 1320, ks, lerp(1.7, 1.0, ease_out(min(1, (t - a - 1.6) / 0.25))))
        put(img, pill_sprite("NO CLOUD = NO RAIN", 46, RED, WHITE), W / 2, 1580, ramp(t, a + 2.1, a + 2.4), pop(t, a + 2.1, 0.35, 0.3))
    return img


# ── scene: history (line 7) ─────────────────────────────────────────────
def history_scene(t):
    img = sky_bg("night").copy()
    a, b = S[7], E[7]
    for i, (x, y, s) in enumerate([(200, 1500, 0.5), (900, 1420, 0.55), (560, 1700, 0.6)]):
        put_cloud(img, 30 + i, x + math.sin(t * 0.3 + i) * 30, y, 760 * s, 380 * s, "storm", 0.55)
    d = ImageDraw.Draw(img)
    y0 = 1000; x0, x1 = 140, W - 140
    k = ease(min(1, (t - a + 0.1) / 0.8))
    d.line((x0, y0, lerp(x0, x1, k), y0), fill=CYAN, width=8)
    mid = (a + b) / 2
    # rolling year counter
    yr = int(round(lerp(1946, 1951, ease(min(1, max(0, (t - mid + 0.4) / 0.8))))))
    put(img, rich_sprite("{y}" + str(yr), 150, 900, 10), W / 2, 740, ramp(t, a + 0.1, a + 0.4), pop(t, a + 0.1, 0.4, 0.3))
    for j, (tx, yy, l1, l2, col) in enumerate(((x0 + 130, a + 0.3, "1946 · USA", "Duniya mein PEHLI baar", YELLOW),
                                               (x1 - 130, mid, "1951 · INDIA", "Western Ghats", ORANGE))):
        kk = ramp(t, yy, yy + 0.3)
        if kk <= 0:
            continue
        r = 22 + 10 * max(0, 1 - (t - yy) * 3)
        d.ellipse((tx - r, y0 - r, tx + r, y0 + r), fill=col)
        card = Image.new("RGBA", (420, 230), (0, 0, 0, 0)); dc = ImageDraw.Draw(card)
        dc.rounded_rectangle((5, 5, 415, 225), 30, fill=(255, 255, 255, 245))
        dc.rounded_rectangle((5, 5, 415, 80), 30, fill=col)
        dc.rectangle((5, 50, 415, 80), fill=col)
        dc.text((210, 44), l1, font=MONT(44, 900), anchor="mm", fill=NAVY)
        f = MONT(38, 850)
        while f.getlength(l2) > 380:
            f = MONT(f.size - 2, 850)
        dc.text((210, 150), l2, font=f, anchor="mm", fill=NAVY)
        put(img, card, W / 2 + (j * 2 - 1) * 215, y0 + 220 + (1 - kk) * 60, kk, pop(t, yy, 0.35, 0.2) * 0.98)
    return img


# ── scene: Solapur (line 8) ─────────────────────────────────────────────
def solapur_scene(t):
    img = sky_bg("night").copy()
    a = S[8]; d = ImageDraw.Draw(img)
    base = 1520; bw = 230
    q = ease_out(min(1, max(0, (t - a - 0.3) / 1.2)))
    for j, (lab, hgt, col) in enumerate((("Normal", 520, GREY), ("Seeding ke baad", 520 * 1.18, CYAN))):
        x = W / 2 + (j * 2 - 1) * 190
        hh = hgt * q
        d.rounded_rectangle((x - bw / 2, base - hh, x + bw / 2, base), 24, fill=col)
        # water ripple on top
        for k in range(3):
            yy = base - hh + 18 + k * 22
            d.arc((x - bw / 2 + 20, yy - 8, x + bw / 2 - 20, yy + 8), 0, 180, fill=(255, 255, 255, 90), width=3)
        put(img, rich_sprite(lab, 36, 800, 5), x, base + 50, ramp(t, a + 0.2, a + 0.5))
    put(img, mk.count_pill(18, lambda v: f"+{v:.0f}% BAARISH", t, a + 0.6, 1.0, 54) if t >= a + 0.6 else pill_sprite("+0% BAARISH", 54),
        W / 2 + 190, base - 520 * 1.18 * q - 80, ramp(t, a + 0.6, a + 0.9), pop(t, a + 1.6, 0.35, 0.25))
    # 56+ countries: dots burst around a ring
    kd = ramp(t, E[8] - 1.6, E[8] - 1.2)
    if kd > 0:
        rng = np.random.default_rng(56)
        for i in range(56):
            ti = E[8] - 1.6 + i * 0.012
            if t < ti:
                continue
            ang = rng.uniform(0, 2 * math.pi); rr = rng.uniform(70, 160) * ease_out(min(1, (t - ti) / 0.3))
            x, y = W / 2 + math.cos(ang) * rr * 2.4, 640 + math.sin(ang) * rr * 0.8
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=YELLOW)
        put(img, pill_sprite("56+ DESH karte hain", 46, YELLOW, NAVY), W / 2, 640, kd, pop(t, E[8] - 1.6, 0.4, 0.3))
    return img


# ── scene: Delhi (line 9) ───────────────────────────────────────────────
def delhi_scene(t):
    a = S[9]
    img = sky_bg("smog").copy()
    for i, (x, y) in enumerate([(250, 760), (800, 820), (520, 700)]):
        put_cloud(img, 50 + i, x + math.sin(t * 0.4 + i) * 40, y, 560, 220, "smog", 0.6)
    put(img, skyline((88, 78, 70, 255), seed=7), W / 2 + 40, H - 300, 1.0)
    fog_layers(img, t, (196, 178, 150), 0.9, 0.8, (61, 62, 63), y=1350, h=900)
    haze = Image.new("RGBA", (W, H), (190, 170, 140, 50)); img.alpha_composite(haze)
    # moisture meter stuck low (wobbles, never fills)
    d = ImageDraw.Draw(img); mx, my, mw = W / 2 - 300, 1180, 600
    d.rounded_rectangle((mx, my, mx + mw, my + 60), 30, fill=(8, 18, 46, 230))
    lvl = 0.14 + 0.03 * math.sin(t * 5) if t > a + 0.4 else 0.14 * ramp(t, a, a + 0.4)
    d.rounded_rectangle((mx + 8, my + 8, mx + 8 + (mw - 16) * lvl, my + 52), 22, fill=RED)
    d.line((mx + mw * 0.6, my - 14, mx + mw * 0.6, my + 74), fill=GREEN, width=6)
    put(img, rich_sprite("NAMI", 38, 850, 5), mx + 70, my - 50, ramp(t, a + 0.2, a + 0.5))
    put(img, rich_sprite("{g}chahiye", 30, 800, 5), mx + mw * 0.6, my + 110, ramp(t, a + 0.6, a + 0.9))
    put(img, pill_sprite("IIT Kanpur trials", 42, ORANGE, WHITE), W / 2, 1460, ramp(t, a + 0.8, a + 1.1), pop(t, a + 0.8, 0.35, 0.25))
    return img


def quizbg_scene(t):
    img = sky_bg("storm").copy()
    for i, (x, y, s) in enumerate([(200, 700, 0.7), (850, 900, 0.8), (500, 1400, 0.9), (950, 1650, 0.6)]):
        put_cloud(img, 70 + i, (x + t * 25) % (W + 600) - 300, y, 760 * s, 380 * s, "storm", 0.85)
    return img


def scene_img(name, t):
    return {"sky": sky_scene, "clear": clear_scene, "history": history_scene, "solapur": solapur_scene,
            "delhi": delhi_scene, "quizbg": quizbg_scene}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, scene_img, WH)
    c = lambda i, m: mk.caption(img, t, m, S[i], S[i + 1] - 0.05)
    c(1, "{c}Artificial Rain{/} kaise hoti hai?|{y}15 second{/} mein samjho!")
    c(2, "{y}1){/} Plane baadal ke {o}ANDAR")
    c(3, "{y}2){/} Kan chhodo: {o}NAMAK{/} ya|{c}SILVER IODIDE")
    c(4, "{y}3){/} Boondein kan par judkar|{o}BHAARI")
    c(5, "{y}4){/} Neeche giri = {c}BAARISH!")
    c(6, "{r}SHART:{/} Baadal + nami|{y}pehle se{/} chahiye")
    c(7, "Cloud seeding ka {y}itihaas")
    c(8, "{c}Solapur{/} (Maharashtra)|~{y}18%{/} zyada baarish")
    c(9, "{o}Delhi:{/} sookhi sardi|= {r}MUSHKIL")
    mk.quiz_overlay(img, t, S[10], S[11], "CAIPEEX experiment", "kis sanstha ne kiya?",
                    ("ISRO", "IITM Pune", "DRDO", "NIDM"))
    ke = ramp(t, S[11] - 0.2, S[11] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Facts: IITM Pune & Ministry of Earth Sciences (CAIPEEX) · MoEFCC (Rajya Sabha) · All visuals drawn"),
            W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "cloud_seeding.mp4")
