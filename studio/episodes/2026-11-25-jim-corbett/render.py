"""Jim Corbett National Park — "Ek SHIKAARI ke naam par India ka pehla National Park!"
Scenes: real tiger photo (hook) · map zoom to Corbett + Ramganga trace · real elephants-in-Ramganga photo card ·
drawn hunter silhouette → rakshak (binoculars) · forest-gate name board Hailey → Ramganga → Jim Corbett ·
real tigress photo + count to 260 + reserve bar race · PROJECT TIGER stamp over Dhikala grassland · quiz · end card.
Voice: male_energetic (M3). Photos: Wikimedia Commons (credits on screen, see assets/CREDITS.txt).
Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, to_screen, MONT,
                    keycam, ridge_layer, NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
s1, s2, s3, s4, s5, s6, s7, s8, s9 = (T[i][0] for i in range(1, 10))
DUR = round(T[9][1] + 1.6, 2)
WH = 0.15
SCENES = [("hook", -9, s2 - WH), ("map", s2 - WH, s3 - WH), ("elephants", s3 - WH, s4 - WH), ("hunter", s4 - WH, s5 - WH),
          ("names", s5 - WH, s6 - WH), ("tigers", s6 - WH, s7 - WH), ("ptiger", s7 - WH, DUR + 9)]

CREDIT = {
    "tiger_mist_road.jpg": "Photo: Rito1987, Corbett (2013) · Wikimedia Commons, CC BY-SA 4.0",
    "elephants_ramganga.jpg": "Photo: A. J. T. Johnsingh, WWF-India & NCF — Ramganga, Corbett (2017) · CC BY-SA 3.0",
    "tiger_walk.jpg": "Photo: Sumeet Moghe, Corbett (2013) · Wikimedia Commons, CC BY-SA 3.0",
    "dhikala_mist.jpg": "Photo: Timothy Gonsalves, Dhikala (2019) · Wikimedia Commons, CC BY-SA 4.0",
}
CORBETT = (78.935, 29.549)
# Ramganga (west) — hand-traced: source in the Kumaon hills → through Corbett → Kalagarh → Moradabad → Bareilly → Ganga
RAMGANGA = [(79.25, 30.05), (79.15, 29.92), (79.05, 29.78), (78.98, 29.65), (78.93, 29.57), (78.85, 29.55), (78.77, 29.52),
            (78.72, 29.46), (78.70, 29.35), (78.75, 29.15), (78.78, 28.85), (78.95, 28.65), (79.2, 28.48), (79.42, 28.36),
            (79.6, 28.1), (79.75, 27.75), (79.9, 27.35), (79.98, 27.08)]
GANGA_BIT = [(78.17, 29.95), (78.1, 29.6), (78.15, 29.2), (78.3, 28.8), (78.6, 28.35), (79.1, 27.85), (79.6, 27.35), (79.98, 27.08), (80.4, 26.7)]


# ── photos ──────────────────────────────────────────────────────────────
@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


@lru_cache(8)
def blurred_bg(name):
    im = photo(name); h = H; w = int(im.width * h / im.height)
    b = im.resize((w, h), Image.BILINEAR).crop(((w - W) // 2, 0, (w - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(28))
    return Image.blend(b, Image.new("RGB", (W, H), (8, 16, 40)), 0.35).convert("RGBA")


def full_photo(name, t, a, b, k0, k1):
    """Full-screen photo with a camera move. k = (cx, cy, zoom) in image fractions."""
    im = photo(name)
    q = ease(min(max((t - a) / max(b - a, 0.1), 0), 1))
    cx, cy, z = (lerp(u, v, q) for u, v in zip(k0, k1))
    h = min(im.height, im.width * H / W) / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w); y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")


def photo_card(name, t, a, b, cy=1180, cw=1000, z0=1.0, z1=1.12, pan=(0.5, 0.5, 0.5, 0.5)):
    """Landscape photo as a big card over a blurred full-bleed copy (keeps it sharp in 9:16)."""
    img = blurred_bg(name).copy()
    im = photo(name)
    q = ease(min(max((t - a) / max(b - a, 0.1), 0), 1))
    z = lerp(z0, z1, q); px = lerp(pan[0], pan[2], q); py = lerp(pan[1], pan[3], q)
    ch = int(cw * 0.72)
    sw = min(im.width, im.height * cw / ch) / z; sh = sw * ch / cw
    x0 = min(max(px * im.width - sw / 2, 0), im.width - sw); y0 = min(max(py * im.height - sh / 2, 0), im.height - sh)
    pic = im.resize((cw, ch), Image.BILINEAR, box=(x0, y0, x0 + sw, y0 + sh)).convert("RGBA")
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), 34, fill=255); pic.putalpha(m)
    sh_ = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh_).rounded_rectangle((40, 52, 40 + cw, 52 + ch), 34, fill=(0, 0, 0, 160))
    put(img, sh_.filter(ImageFilter.GaussianBlur(16)), W / 2, cy)
    put(img, pic, W / 2, cy)
    return img


def photo_tags(img, t, name, a, y_tag=1600, y_cred=1665):
    put(img, pill_sprite("REAL PHOTO", 30, RED, WHITE), W / 2, y_tag, ramp(t, a, a + 0.3))
    sp = rich_sprite(CREDIT[name], 21, 650, 4)
    put(img, sp, W / 2, y_cred, ramp(t, a, a + 0.3) * 0.95, mk.fit(sp))


# ── 1. hook: tiger on a misty forest road ──────────────────────────────
def hook_scene(t):
    img = full_photo("tiger_mist_road.jpg", t, 0, s2, (0.43, 0.55, 1.0), (0.37, 0.58, 1.18))
    img.alpha_composite(mk.vertical_shade())
    photo_tags(img, t, "tiger_mist_road.jpg", 0.4, 1690, 1760)
    return img


# ── 2. map: zoom to Corbett, trace the Ramganga ─────────────────────────
LEVELS = [mk.Level("W", 40, 120, -10, 55, 14), mk.Level("A", 62, 100, 4, 40, 60), mk.Level("C", 76, 82.5, 25.5, 32.5, 420)]
HL = {"India": (mk.BYNAME["India"], (255, 214, 150), 0.22)}
PATH_R = mk.make_path(RAMGANGA)
PATH_G = mk.make_path(GANGA_BIT)
_ready = False


def setup():
    global _ready
    if not _ready:
        mk.build_levels(LEVELS, HL, OUT + "cache"); _ready = True


def map_cam(t):
    cx, cy, vw = mk.camera([(s2 - 0.2, 80, 23, 30), (s2 + 0.3, 80, 25, 26), (s2 + 2.3, CORBETT[0], CORBETT[1], 3.2),
                            (s2 + 3.0, CORBETT[0], CORBETT[1], 3.1), (s3 + 0.2, 79.3, 28.7, 3.9)], t)
    return cx, cy + 0.12 * vw * H / W, vw


def map_scene(t):
    setup()
    cam = map_cam(t)
    img = mk.map_frame(LEVELS, cam, {"India": 0.85})
    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    mk.glow_line(d, mk.screen_pts(mk.path_upto(PATH_G, 1.0), cam, ss), (120, 190, 255), 5, 0.55 * ramp(t, s2 + 2.2, s2 + 2.8), ss)
    t0 = s2 + 2.8
    frac = ease((t - t0) / 1.8) if t > t0 else 0
    if frac > 0:
        mk.glow_line(d, mk.screen_pts(mk.path_upto(PATH_R, frac), cam, ss), CYAN, 8, 1.0, ss)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    img.alpha_composite(mk.vertical_shade())
    put(img, rich_sprite("INDIA", 44, 800, 6, spacing=8), *to_screen(79, 22.5, cam), vis(t, s2, s3, 0.3, 0.3) * (1 - ramp(t, s2 + 1.2, s2 + 1.8)))
    a = ramp(t, s2 + 1.9, s2 + 2.2)
    if a > 0:
        x, y = to_screen(*CORBETT, cam)
        mk.put_pin(img, x, y - 10, a, RED, t, s2 + 1.9)
        put(img, pill_sprite("Jim Corbett NP", 38, WHITE, NAVY), x - 40, y - 150, a, pop(t, s2 + 2.0))
        put(img, pill_sprite("1936", 40), x + 230, y - 150, ramp(t, s2 + 2.6, s2 + 2.9), pop(t, s2 + 2.6, 0.35, 0.3))
        put(img, rich_sprite("UTTARAKHAND", 34, 800, 6, spacing=6), *to_screen(79.75, 30.25, cam), a * 0.9)
    if frac > 0.6:
        put(img, rich_sprite("{c}Ramganga", 40, 850, 6), *to_screen(79.35, 28.75, cam), ramp(frac, 0.6, 0.9))
        put(img, rich_sprite("{w}Ganga", 30, 750, 5), *to_screen(78.2, 28.95, cam), ramp(frac, 0.7, 1.0) * 0.8)
    return img


# ── 3. elephants crossing the Ramganga ─────────────────────────────────
def elephants_scene(t):
    img = photo_card("elephants_ramganga.jpg", t, s3 - WH, s4, cy=1150, z0=1.0, z1=1.15, pan=(0.5, 0.55, 0.6, 0.6))
    img.alpha_composite(mk.vertical_shade())
    put(img, pill_sprite("Ramganga nadi · Corbett", 34, CYAN, NAVY), W / 2, 760, ramp(t, s3 + 0.3, s3 + 0.6), pop(t, s3 + 0.3))
    photo_tags(img, t, "elephants_ramganga.jpg", s3 + 0.2)
    return img


# ── 4. hunter → rakshak (drawn silhouette, not a portrait) ─────────────
HUNT_SWITCH = s4 + 2.9      # "...jo baad mein jungle ke rakshak bane"


@lru_cache(1)
def forest_bg():
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array((255, 150, 70), np.float32), np.array((80, 40, 70), np.float32)
    g = top + (bot - top) * y ** 0.8
    img = Image.fromarray(np.broadcast_to(g, (H, W, 3)).astype(np.uint8)).convert("RGBA")
    put(img, mk.radial((255, 220, 140), 420, 1.4), W / 2, 980, 0.8)
    return img


@lru_cache(4)
def hills(seed, col, y0, amp):
    return ridge_layer(seed, W + 400, H, y0, amp, col, False)


def tree(d, x, base, h, col):
    d.rectangle((x - 8, base - h * 0.35, x + 8, base), fill=col)
    for i in range(4):
        w = h * (0.42 - i * 0.08); yy = base - h * 0.3 - i * h * 0.17
        d.polygon([(x - w, yy), (x + w, yy), (x, yy - h * 0.32)], fill=col)


def hunter(d, x, base, h, pose, col=(18, 14, 28)):
    """Generic early-1900s hunter silhouette (brimmed hat). pose 0 = rifle on shoulder, 1 = binoculars."""
    P = lambda u, v: (x + u * h, base - v * h)
    d.polygon([P(-0.07, 0), P(-0.02, 0), P(0.0, 0.42), P(0.02, 0), P(0.07, 0), P(0.06, 0.48), P(-0.06, 0.48)], fill=col)  # legs
    d.polygon([P(-0.11, 0.46), P(0.11, 0.46), P(0.09, 0.80), P(-0.09, 0.80)], fill=col)                                    # coat
    d.ellipse((*P(-0.06, 0.93), *P(0.06, 0.80)), fill=col)                                                                # head
    d.ellipse((*P(-0.16, 0.92), *P(0.16, 0.87)), fill=col)                                                                # brim
    d.polygon([P(-0.06, 0.90), P(0.06, 0.90), P(0.045, 0.99), P(-0.045, 0.99)], fill=col)                                 # crown
    if pose == 0:   # rifle over the shoulder, arm holding it
        d.line([P(-0.08, 0.76), P(0.30, 1.05)], fill=col, width=int(h * 0.025))
        d.line([P(0.08, 0.76), P(0.13, 0.66), P(0.06, 0.62)], fill=col, width=int(h * 0.05), joint="curve")
        d.line([P(-0.08, 0.76), P(-0.12, 0.60)], fill=col, width=int(h * 0.05))
    else:           # both hands raising binoculars to the eyes
        d.line([P(-0.09, 0.76), P(-0.12, 0.70), P(-0.02, 0.86)], fill=col, width=int(h * 0.05), joint="curve")
        d.line([P(0.09, 0.76), P(0.12, 0.70), P(0.04, 0.86)], fill=col, width=int(h * 0.05), joint="curve")
        d.rounded_rectangle((*P(-0.06, 0.90), *P(0.09, 0.84)), int(h * 0.015), fill=col)


def hunter_scene(t):
    img = forest_bg().copy()
    drift = (t - s4) * 18
    for seed, col, y0, amp, par in ((41, (150, 70, 80), 980, 90, 0.3), (43, (96, 44, 66), 1120, 80, 0.6)):
        img.alpha_composite(hills(seed, col, y0, amp).crop((int(200 + drift * par), 0, int(200 + drift * par) + W, H)))
    d = ImageDraw.Draw(img)
    base = 1560
    d.rectangle((0, base - 10, W, H), fill=(30, 20, 36))
    for i, x in enumerate((60, 190, 880, 1010)):
        tree(d, x - drift * 0.9, base, 380 + (i % 2) * 120, (30, 20, 36))
    k = ramp(t, HUNT_SWITCH - 0.15, HUNT_SWITCH + 0.15)
    hx = 520 - drift * 0.9
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hunter(ImageDraw.Draw(lay), hx, base, 640, 0)
    lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hunter(ImageDraw.Draw(lay2), hx, base, 640, 1)
    img.alpha_composite(Image.blend(lay, lay2, k) if 0 < k < 1 else (lay2 if k >= 1 else lay))
    a1 = ramp(t, s4 + 0.6, s4 + 0.9) * (1 - k)
    put(img, pill_sprite("SHIKAARI", 50, RED, WHITE), W / 2, 640, a1, pop(t, s4 + 0.6, 0.35, 0.3))
    put(img, rich_sprite("aadamkhor baaghon ka", 36, 800, 6), W / 2, 725, a1)
    put(img, pill_sprite("JUNGLE KA RAKSHAK", 50, GREEN, NAVY), W / 2, 640, k, pop(t, HUNT_SWITCH, 0.4, 0.3))
    put(img, rich_sprite("conservation ke liye kaam kiya", 34, 800, 6), W / 2, 725, ramp(t, HUNT_SWITCH + 0.3, HUNT_SWITCH + 0.6))
    put(img, rich_sprite("Illustration", 22, 650, 4), W / 2, 1765, 0.7)
    return img



# ── 5. forest-gate name board: Hailey → Ramganga → Jim Corbett ─────────
NAMES = [("HAILEY", s5 + 0.0, "1936"), ("RAMGANGA", s5 + 1.15, "aazadi ke baad"), ("JIM CORBETT", s5 + 2.3, "aaj tak")]


@lru_cache(4)
def board(name, sub):
    w, h = 900, 300
    c = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    shd = Image.new("RGBA", c.size, (0, 0, 0, 0)); ImageDraw.Draw(shd).rounded_rectangle((30, 44, 30 + w, 44 + h), 30, fill=(0, 0, 0, 160))
    c.alpha_composite(shd.filter(ImageFilter.GaussianBlur(14)))
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 30, fill=(112, 70, 40), outline=(70, 42, 24), width=10)
    for i in range(5):
        d.line([(50, 70 + i * 55), (10 + w, 66 + i * 55)], fill=(98, 60, 34), width=4)
    f = 92 if len(name) < 10 else 78
    d.text((30 + w / 2, 30 + 115), name, font=MONT(f, 900), anchor="mm", fill=(255, 236, 190))
    d.text((30 + w / 2, 30 + 200), "NATIONAL PARK", font=MONT(42, 850), anchor="mm", fill=(255, 208, 120))
    d.text((30 + w / 2, 30 + 262), sub, font=MONT(30, 750), anchor="mm", fill=(240, 220, 190))
    return c


def names_scene(t):
    img = blurred_bg("dhikala_mist.jpg").copy()
    d = ImageDraw.Draw(img)
    for x in (W / 2 - 400, W / 2 + 400):            # posts
        d.rounded_rectangle((x - 24, 900, x + 24, 1700), 12, fill=(70, 42, 24))
    idx = max(i for i, (_, ts, _) in enumerate(NAMES) if t >= ts - 0.12) if t >= NAMES[0][1] - 0.12 else 0
    name, ts, sub = NAMES[idx]
    fl = 1.0
    if idx > 0 and t < ts + 0.12:                    # flip: squash out old, squash in new
        q = (t - (ts - 0.12)) / 0.24
        fl = abs(math.cos(q * math.pi))
        if q < 0.5:
            name, _, sub = NAMES[idx - 1]
    b = board(name, sub)
    b = b.resize((b.width, max(2, int(b.height * fl))), Image.BILINEAR)
    put(img, b, W / 2, 1130, ramp(t, s5 - WH, s5 + 0.2))
    for i in range(3):                               # step dots 1-2-3
        on = idx >= i
        x = W / 2 + (i - 1) * 150
        d.ellipse((x - 34, 1380 - 34, x + 34, 1380 + 34), fill=(ORANGE if on else (255, 255, 255, 90)))
        d.text((x, 1380), str(i + 1), font=MONT(36, 900), anchor="mm", fill=WHITE if on else NAVY)
    if idx == 2:
        put(img, pill_sprite("Jim Corbett ki yaad mein", 34, GREEN, NAVY), W / 2, 1500, ramp(t, NAMES[2][1] + 0.3, NAMES[2][1] + 0.6))
    return img


# ── 6. tigress photo + count 260 + bar race ─────────────────────────────
BARS = [("Corbett", 260, ORANGE), ("Bandipur", 150, (190, 200, 220)), ("Nagarhole", 141, (190, 200, 220))]


def tigers_scene(t):
    img = full_photo("tiger_walk.jpg", t, s6 - WH, s7, (0.5, 0.42, 1.0), (0.5, 0.36, 1.12))
    img.alpha_composite(mk.vertical_shade())
    c0 = s6 + 1.6
    put(img, mk.count_pill(260, lambda v: f"{v:.0f}", t, c0, 1.4, 120),
        W / 2, 640, ramp(t, c0 - 0.2, c0), pop(t, c0, 0.35, 0.2))
    put(img, rich_sprite("{w}baagh · sabse zyada", 40, 850, 6), W / 2, 750, ramp(t, c0, c0 + 0.3))
    # mini bar race card
    a = ramp(t, s6 + 0.4, s6 + 0.7)
    if a > 0:
        card = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
        x0, y0, w = 150, 1330, 780
        d.rounded_rectangle((x0, y0, x0 + w, y0 + 290), 30, fill=(10, 20, 50, 200))
        d.text((x0 + 30, y0 + 38), "Tiger Reserves · 2022 ginti", font=MONT(30, 850), anchor="lm", fill=YELLOW)
        g = ease((t - (s6 + 0.6)) / 1.6)
        for i, (nm, v, col) in enumerate(BARS):
            y = y0 + 100 + i * 66
            d.text((x0 + 30, y), nm, font=MONT(32, 850), anchor="lm", fill=WHITE)
            bw = (w - 330) * v / 260 * g
            d.rounded_rectangle((x0 + 230, y - 20, x0 + 230 + max(bw, 6), y + 20), 12, fill=col)
            d.text((x0 + 240 + bw, y), f"{v * g:.0f}", font=MONT(30, 900), anchor="lm", fill=WHITE)
        card.putalpha(card.getchannel("A").point(lambda p: int(p * a)))
        img.alpha_composite(card)
    put(img, pill_sprite("REAL PHOTO", 30, RED, WHITE), W / 2, 1690, ramp(t, s6, s6 + 0.3))
    sp = rich_sprite(CREDIT["tiger_walk.jpg"] + "|Data: All India Tiger Estimation 2022 (NTCA · WII)", 21, 650, 4)
    put(img, sp, W / 2, 1765, ramp(t, s6, s6 + 0.3) * 0.95, mk.fit(sp))
    return img


# ── 7. PROJECT TIGER stamp over Dhikala grassland (+ quiz background) ───
@lru_cache(1)
def stamp():
    w, h = 760, 300
    c = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 30, outline=ORANGE, width=14)
    d.rounded_rectangle((44, 44, w - 4, h - 4), 20, outline=ORANGE, width=4)
    d.text((20 + w / 2, 20 + 115), "PROJECT", font=MONT(96, 900), anchor="mm", fill=ORANGE)
    d.text((20 + w / 2, 20 + 215), "TIGER", font=MONT(110, 900), anchor="mm", fill=ORANGE)
    return c.rotate(-8, Image.BICUBIC, expand=True)


def ptiger_scene(t):
    img = photo_card("dhikala_mist.jpg", t, s7 - WH, s8 + 4, cy=1150, z0=1.0, z1=1.18, pan=(0.45, 0.6, 0.55, 0.62))
    img.alpha_composite(mk.vertical_shade())
    ts = s7 + 0.9
    if t >= ts - 0.15:
        k = ease_out((t - (ts - 0.15)) / 0.15)
        shake = math.sin((t - ts) * 60) * 10 * (1 - ramp(t, ts, ts + 0.35)) if t >= ts else 0
        put(img, stamp(), W / 2 + shake, 1110, min(1, k), lerp(1.8, 1.0, k))
    fade = 1 - ramp(t, s8 - 0.25, s8 + 0.1)          # clear the overlays before the quiz card
    put(img, pill_sprite("Shuruaat: YAHIN se!", 40, GREEN, NAVY), W / 2, 1420, ramp(t, s7 + 1.6, s7 + 1.9) * fade, pop(t, s7 + 1.6, 0.35, 0.3))
    if fade > 0:
        photo_tags(img, t, "dhikala_mist.jpg", s7, 1600, 1665)
    return img


def scene_img(name, t):
    return {"hook": hook_scene, "map": map_scene, "elephants": elephants_scene, "hunter": hunter_scene,
            "names": names_scene, "tigers": tigers_scene, "ptiger": ptiger_scene}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, scene_img, WH)
    mk.caption(img, t, "Ek {o}SHIKAARI{/} ke naam par|India ka {y}pehla National Park!", 0.1, s2 - 0.05)
    mk.caption(img, t, "{y}JIM CORBETT{/} National Park|Uttarakhand · 1936", s2, s3 - 0.05)
    mk.caption(img, t, "{c}Ramganga{/} nadi|park ki {g}jeevan-rekha", s3, s4 - 0.05)
    mk.caption(img, t, "Jim Corbett: pehle {r}shikaari|{w}baad mein {g}jungle ka rakshak", s4, s5 - 0.05)
    mk.caption(img, t, "{y}3 naam{/} badle|Hailey → Ramganga → {o}Jim Corbett", s5, s6 - 0.05)
    mk.caption(img, t, "Sabse zyada baagh|{o}260{/} · 2022 ginti", s6, s7 - 0.05)
    mk.caption(img, t, "{o}Project Tiger{/} ki shuruaat|{y}YAHIN se!", s7, s8 - 0.05)
    mk.quiz_overlay(img, t, s8, s9, "Project Tiger kis saal", "shuru hua?", ("1972", "1973", "1982", "1992"))
    ke = ramp(t, s9 - 0.2, s9 + 0.25)
    if ke > 0:
        put(img, mk.end_card("Facts: Govt of Uttarakhand (Nainital) · PIB / NTCA Tiger Estimation 2022 · Photos: Wikimedia Commons (CC BY-SA)"),
            W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "jim_corbett.mp4")
