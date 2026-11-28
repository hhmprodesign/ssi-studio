"""Electric hydrofoil boat — "Ye boat paani mein nahi… paani ke UPAR chalti hai!"
Scenes:
  hook (1): real photo of a Candela P-12 flying on its foils, camera pushes into the gap between hull and water,
            moving spray + shimmer, cyan "gap" bracket, NAHI → UPAR text
  map (2): India → Maharashtra coast, Mumbai pin, glossy 3D battery charging to 100%, TRIAL SAFAL stamp
  foil (3–4): 3D cutaway (half above / half under water): boat sits in the water, speeds up, rises ~1 m on its
              underwater wings (lift arrows, caustics, bubbles, spray); then drag arrows shrink + energy bars (80%*)
  dock (5): real photo card (docked, "100% electric power") + 3 stat tiles: 30 yatri · 46 km/h · ZERO dhuan
  lake (6): real photo — the same model flying across a lake, "2024 · DUNIYA KI PEHLI", ring on the boat
  map (7): zoom to Mumbai harbour, Gateway of India pin + real photo, planned route → Mandwa / Alibaug,
           11 boat icons, "service date: abhi TAY NAHI" stamp
  quiz (8) · end card (9)
Quiz answer (Sweden) must never appear: credits name no place, operator text on the photos is blurred.
Voice: Indic Parler-TTS "parvati" (V1, 47.2 s — Harsh's pick). Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
import vfx3d as vx
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, to_screen,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: T[i][0] for i in T}; E = {i: T[i][1] for i in T}
L = {i: E[i] - S[i] for i in T}
DUR = round(E[9] + 1.6, 2)
WH = 0.15
SCENES = [("hook", -9, S[2] - WH), ("map", S[2] - WH, S[3] - WH), ("foil", S[3] - WH, S[5] - WH),
          ("dock", S[5] - WH, S[6] - WH), ("lake", S[6] - WH, S[7] - WH), ("map", S[7] - WH, DUR + 9)]
NAHI = S[1] + L[1] * 0.42            # "...paani mein nahi" → "paani ke UPAR"
WINGS = S[3] + 0.15                  # "paani ke neeche lage wings"
LIFT0, LIFT1 = S[3] + L[3] * 0.42, S[3] + L[3] * 0.42 + 1.7   # "raftaar badhte hi ... upar utha dete hain"
BLUE = (30, 110, 230); DEEP = (8, 34, 78)

CREDIT = {
    "p12_foiling.jpg": "Candela P-12 · Photo: Bengt Oberger (2024) · Wikimedia Commons, CC BY-SA 4.0 (cropped, text blurred)",
    "p12_dock.jpg": "Candela P-12 · Photo: Sinikka Halme (2024) · Wikimedia Commons, CC BY-SA 4.0 (cropped, text blurred)",
    "p12_lake.jpg": "Candela P-12 · Photo: Boberger (2024) · Wikimedia Commons, CC BY-SA 4.0 (cropped)",
    "gateway_sea.jpg": "Gateway of India · Photo: Vasukrishnan57 (2012) · Wikimedia Commons, CC BY-SA 4.0",
}

# ── map ─────────────────────────────────────────────────────────────────
LEVELS = [mk.Level("W", 55, 105, 0, 42, 18), mk.Level("A", 64, 84, 10, 28, 110), mk.Level("M", 72.3, 73.4, 18.2, 19.4, 2000)]
HL = {"India": (mk.BYNAME["India"], (255, 214, 150), 0.18)}
GATEWAY = (72.8347, 18.9220); MANDWA = (72.8806, 18.8045); ALIBAUG = (72.8722, 18.6414); MUMBAI = (72.85, 19.03)
ROUTE = mk.make_path([GATEWAY, (72.845, 18.90), (72.862, 18.862), (72.876, 18.826), MANDWA])
ROAD = mk.make_path([MANDWA, (72.884, 18.76), (72.878, 18.70), ALIBAUG])
CAM = [(S[2] - 0.5, 79.0, 19.0, 20), (S[2] + 0.2, 79.0, 19.0, 20), (S[2] + 1.8, 74.6, 19.6, 9.5), (S[3] + 1, 74.4, 19.5, 8.8),
       (S[7] - 0.4, 73.6, 19.2, 3.2), (S[7] + 1.1, 72.87, 18.80, 0.46), (S[8], 72.87, 18.79, 0.44), (DUR, 72.87, 18.79, 0.48)]
RT0 = S[7] + 1.0                     # route draws itself

_ready = False


def setup():
    global _ready
    if not _ready:
        mk.build_levels(LEVELS, HL, OUT + "cache")
        _ready = True


# ── photos ──────────────────────────────────────────────────────────────
@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


def photo_view(name, t, a, b, k0, k1):
    im = photo(name)
    q = ease(min(max((t - a) / max(b - a, 0.1), 0), 1))
    cx, cy, z = (lerp(u, v, q) for u, v in zip(k0, k1))
    h = min(im.height, im.width * H / W) / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w); y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im, (x0, y0, w, h)


def full_photo(name, t, a, b, k0, k1):
    im, (x0, y0, w, h) = photo_view(name, t, a, b, k0, k1)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")


def img2screen(name, t, a, b, k0, k1, fx, fy):
    im, (x0, y0, w, h) = photo_view(name, t, a, b, k0, k1)
    return (fx * im.width - x0) / w * W, (fy * im.height - y0) / h * H


@lru_cache(4)
def blurred_bg(name, dark=0.45):
    im = photo(name)
    s = max(W / im.width, H / im.height)
    b = im.resize((int(im.width * s) + 2, int(im.height * s) + 2), Image.BICUBIC)
    b = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
    b = b.filter(ImageFilter.GaussianBlur(28))
    return Image.blend(b, Image.new("RGB", (W, H), DEEP), dark).convert("RGBA")


def card(name, cw, ch, z, px, py, radius=34):
    im = photo(name); z = max(z, 1.0)
    sw = min(im.width, im.height * cw / ch) / z; sh = sw * ch / cw
    x0 = min(max(px * im.width - sw / 2, 0), im.width - sw); y0 = min(max(py * im.height - sh / 2, 0), im.height - sh)
    pic = im.resize((cw, ch), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh)).convert("RGBA")
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, fill=255)
    pic.putalpha(m)
    out = Image.new("RGBA", (cw + 100, ch + 100), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle((50, 64, 50 + cw, 64 + ch), radius, fill=(0, 0, 0, 170))
    out = out.filter(ImageFilter.GaussianBlur(18))
    ring = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, outline=(255, 255, 255, 200), width=5)
    out.alpha_composite(pic, (50, 50)); out.alpha_composite(ring, (50, 50))
    return out


def credit(img, t, key, a, y_tag=1640, y_cred=1700, tag=True, k=1.0):
    k *= ramp(t, a, a + 0.3)
    if k <= 0:
        return
    if tag:
        put(img, pill_sprite("REAL PHOTO", 28, RED, WHITE), W / 2, y_tag, k)
    sp = rich_sprite(CREDIT[key], 21, 650, 4)
    put(img, sp, W / 2, y_cred, k * 0.95, mk.fit(sp))


def spray(img, t, pts, n, seed, a=1.0, size=1.0, wind=-1):
    """Water spray rising from points [(x, y), ...] and blowing back (wind < 0 = to the left)."""
    if a <= 0 or not pts:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        px, py = pts[i % len(pts)]
        life = rng.uniform(0.5, 1.0); ph = (t / life + rng.uniform(0, 1)) % 1
        vx_, vy = rng.uniform(140, 420) * wind, -rng.uniform(80, 260)
        x = px + vx_ * ph * life * size; y = py + (vy * ph + 380 * ph * ph) * life * size
        r = (2 + rng.uniform(0, 5) * (1 - ph)) * size
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(210 * (1 - ph) * a)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2)))


def shimmer(img, t, y0, y1, n, seed, speed, a=1.0):
    """Horizontal sun glints on water moving left (sense of speed)."""
    if a <= 0:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        y = rng.uniform(y0, y1); z = (y - y0) / max(y1 - y0, 1)
        x = (rng.uniform(0, W + 400) - t * speed * (0.4 + z)) % (W + 400) - 200
        ln = (20 + 90 * z) * rng.uniform(0.5, 1.2)
        tw = 0.5 + 0.5 * math.sin(t * rng.uniform(4, 9) + i)
        d.line((x, y, x + ln, y), fill=(255, 255, 255, int(160 * tw * a)), width=max(1, int(1 + 3 * z)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))


# ── 1. hook: real P-12 on its foils ─────────────────────────────────────
HK0, HK1 = (0.45, 0.58, 1.0), (0.47, 0.63, 1.2)
FOILS = [(0.198, 0.715), (0.27, 0.715), (0.48, 0.715), (0.578, 0.715)]


def hook_scene(t):
    a, b = 0.0, S[2]
    img = full_photo("p12_foiling.jpg", t, a, b, HK0, HK1)
    sx = lambda fx, fy: img2screen("p12_foiling.jpg", t, a, b, HK0, HK1, fx, fy)
    wy = sx(0.5, 0.722)[1]
    shimmer(img, t, wy + 20, H, 70, 3, 260, 0.8)
    spray(img, t, [sx(fx, fy) for fx, fy in FOILS], 120, 4, 0.9, 1.3)
    img.alpha_composite(mk.vertical_shade())
    # the gap: cyan glow + bracket between hull bottom (0.695) and water (0.722)
    kg = ramp(t, NAHI, NAHI + 0.35)
    if kg > 0:
        x0, ytop = sx(0.50, 0.697); x1, ybot = sx(0.56, 0.722)
        put(img, mk.radial(CYAN, 260, 1.6), (x0 + x1) / 2, (ytop + ybot) / 2, 0.45 * kg * (0.8 + 0.2 * math.sin(t * 9)))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        xm = (x0 + x1) / 2
        for y in (ytop, ybot):
            d.line((xm - 90, y, xm + 90, y), fill=YELLOW + (int(255 * kg),), width=6)
        d.line((xm, ytop, xm, ybot), fill=YELLOW + (int(255 * kg),), width=5)
        img.alpha_composite(lay)
        put(img, pill_sprite("PAANI SE UPAR!", 34, YELLOW, NAVY), xm, ybot + 80, kg, pop(t, NAHI + 0.1))
        # big up-arrow
        ay = 1000 - 40 * ease_out((t - NAHI) / 0.5) - 10 * math.sin(t * 6)
        put(img, arrow_sprite(CYAN), W / 2 + 330, ay, kg, pop(t, NAHI, 0.35, 0.25))
    k1 = vis(t, 0.05, NAHI + 0.12, 0.15, 0.15)
    if k1 > 0:
        sp = rich_sprite("Ye boat paani|{r}MEIN{/} nahi...", 92, 900, 9)
        put(img, sp, W / 2, 420, k1, pop(t, 0.05, 0.3) * mk.fit(sp))
    k2 = ramp(t, NAHI, NAHI + 0.2)
    if k2 > 0:
        sp = rich_sprite("paani ke|{o}UPAR{/} chalti hai!", 100, 900, 10)
        put(img, sp, W / 2, 420, k2, pop(t, NAHI, 0.35, 0.22) * mk.fit(sp))
    credit(img, t, "p12_foiling.jpg", 0.4)
    return img


@lru_cache(4)
def arrow_sprite(col, w=120, h=200):
    s = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.polygon([(w, 0), (2 * w, w), (w * 1.38, w), (w * 1.38, 2 * h), (w * 0.62, 2 * h), (w * 0.62, w), (0, w)], fill=col + (255,))
    g = s.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", s.size, (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(g); out.alpha_composite(s)
    hi = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(hi).polygon([(w, 14), (w * 1.6, w * 0.7), (w, w * 0.7)], fill=(255, 255, 255, 120))
    out.alpha_composite(hi)
    return out.resize((w, h), Image.LANCZOS)


# ── glossy 3D sprites ───────────────────────────────────────────────────
@lru_cache(64)
def battery_sprite(level_q):
    """Glossy 3D battery, fill 0..20 (twentieths)."""
    lvl = level_q / 20
    w, h, k = 300, 520, 2
    s = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((w * k * 0.32, 0, w * k * 0.68, 50 * k), 14 * k, fill=(200, 210, 225, 255))
    body = (0, 40 * k, w * k - 1, h * k - 1)
    d.rounded_rectangle(body, 46 * k, fill=(30, 44, 80, 255), outline=(235, 240, 250, 255), width=14 * k)
    inner = (24 * k, 64 * k, w * k - 24 * k, h * k - 24 * k)
    ih = inner[3] - inner[1]
    top = inner[3] - ih * lvl
    col = (60, 230, 120) if lvl > 0.6 else (255, 208, 46) if lvl > 0.3 else (255, 90, 60)
    if lvl > 0:
        fl = Image.new("RGBA", s.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
        fd.rounded_rectangle((inner[0], top, inner[2], inner[3]), 28 * k, fill=col + (255,))
        arr = np.asarray(fl).astype(np.float32)
        xx = np.linspace(0, 1, s.width)[None, :, None]
        shade = 0.7 + 0.55 * np.exp(-((xx - 0.32) / 0.18) ** 2) - 0.25 * xx
        arr[..., :3] = np.clip(arr[..., :3] * shade, 0, 255)
        s.alpha_composite(Image.fromarray(arr.astype(np.uint8), "RGBA"))
    gl = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(gl).rounded_rectangle((36 * k, 70 * k, 90 * k, h * k - 60 * k), 26 * k, fill=(255, 255, 255, 70))
    s.alpha_composite(gl.filter(ImageFilter.GaussianBlur(6 * k)))
    bolt = [(0.58, 0.22), (0.30, 0.58), (0.50, 0.58), (0.40, 0.86), (0.72, 0.46), (0.52, 0.46), (0.62, 0.22)]
    d2 = ImageDraw.Draw(s)
    d2.polygon([(x * w * k, (0.08 + y * 0.92) * h * k) for x, y in bolt], fill=(255, 255, 255, 235), outline=NAVY + (255,))
    out = Image.new("RGBA", (w * k + 80, h * k + 80), (0, 0, 0, 0))
    shd = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(shd).rounded_rectangle((40, 40 + 40 * k + 20, 40 + w * k, 40 + h * k + 20), 46 * k, fill=(0, 0, 0, 150))
    out.alpha_composite(shd.filter(ImageFilter.GaussianBlur(20))); out.alpha_composite(s, (40, 40))
    return out.resize((out.width // k, out.height // k), Image.LANCZOS)


@lru_cache(2)
def stamp_sprite(txt, col, w=720):
    s = Image.new("RGBA", (w, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, 218), 34, outline=col + (255,), width=14)
    f = mk.MONT(110, 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, 115), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(0, 60, 20) if col == GREEN else (110, 0, 0))
    return s.rotate(-7, expand=True, resample=Image.BICUBIC)


# ── 3. the 3D cutaway: boat on underwater wings ─────────────────────────
WL = 1210                                   # world y of the calm water surface (camera space ≈ screen at z=1)
BOAT_W, BOAT_H = 860, 300                   # sprite size (1 m ≈ 70 px)
M1 = 72


@lru_cache(1)
def boat_sprite():
    """Side view of a P-12-style electric ferry (no logos), facing right. Lit from top-left; hull base at y=BOAT_H-20."""
    k = 2; w, h = BOAT_W * k, BOAT_H * k
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    hull = P([(20, 205), (760, 205), (835, 200), (848, 186), (845, 172), (20, 172)])
    d.polygon(hull, fill=(36, 40, 50, 255))
    cabin = P([(30, 172), (30, 92), (60, 56), (130, 40), (640, 40), (700, 48), (790, 110), (845, 160), (845, 172)])
    d.polygon(cabin, fill=(244, 246, 250, 255))
    blue = P([(470, 40), (640, 40), (700, 48), (790, 110), (845, 160), (845, 172), (470, 172)])
    d.polygon(blue, fill=BLUE + (255,))
    d.polygon(P([(40, 160), (845, 160), (845, 172), (30, 172)]), fill=(20, 80, 190, 255))
    win = P([(75, 70), (640, 64), (700, 70), (770, 112), (90, 116)])
    d.polygon(win, fill=(28, 42, 66, 255))
    for x in (200, 330, 460, 590):
        d.line(P([(x, 66), (x, 116)]), fill=(200, 210, 225, 255), width=4 * k)
    d.polygon(P([(640, 52), (700, 58), (790, 112), (845, 158), (842, 140), (760, 82), (700, 50)]), fill=(40, 60, 90, 255))
    d.rectangle(P([(300, 22), (420, 40)]), fill=(225, 230, 238, 255))
    d.line(P([(340, 22), (340, 0)]), fill=(200, 205, 215, 255), width=4 * k)
    d.ellipse(P([(380, 10), (410, 24)]), fill=(235, 238, 244, 255))
    d.text((130 * k, 140 * k), "100% ELECTRIC", font=mk.MONT(24 * k, 850), anchor="lm", fill=(40, 70, 140, 255))
    arr = np.asarray(s).astype(np.float32)
    yy = np.linspace(0, 1, h)[:, None, None]
    xx = np.linspace(0, 1, w)[None, :, None]
    shade = 1.08 - 0.32 * yy + 0.06 * (1 - xx)
    shade += 0.20 * np.exp(-((yy - 0.17) / 0.04) ** 2)          # roof-edge highlight
    shade -= 0.25 * np.exp(-((yy - 0.66) / 0.05) ** 2)          # shadow under the window line
    arr[..., :3] = np.clip(arr[..., :3] * shade, 0, 255)
    s = Image.fromarray(arr.astype(np.uint8), "RGBA")
    g = Image.new("RGBA", s.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.polygon(P([(110, 72), (240, 70), (170, 112), (100, 114)]), fill=(255, 255, 255, 60))
    gd.polygon(P([(380, 68), (470, 67), (420, 112), (350, 113)]), fill=(255, 255, 255, 45))
    s.alpha_composite(g.filter(ImageFilter.GaussianBlur(3 * k)))
    return s.resize((BOAT_W, BOAT_H), Image.LANCZOS)


@lru_cache(1)
def foil_sprite():
    """Struts + wings under the hull (same frame as boat_sprite). Wings drawn as lit 3D plates with red tips."""
    k = 2; w, h = BOAT_W * k, 520 * k
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    for x, wl in ((170, 230), (620, 300)):
        d.rectangle((x * k - 7 * k, 200 * k, x * k + 7 * k, 345 * k), fill=(70, 76, 90, 255))
        cx, cy = x * k, 350 * k
        for i in range(10, 0, -1):
            q = i / 10
            c = (int(40 + 150 * (1 - q)), int(46 + 150 * (1 - q)), int(60 + 150 * (1 - q)), 255)
            d.ellipse((cx - wl * k / 2 * q, cy - 18 * k * q, cx + wl * k / 2 * q, cy + 18 * k * q), fill=c)
        d.ellipse((cx - wl * k / 2, cy - 7 * k, cx - wl * k / 2 + 28 * k, cy + 7 * k), fill=(230, 40, 40, 255))
        d.ellipse((cx + wl * k / 2 - 28 * k, cy - 7 * k, cx + wl * k / 2, cy + 7 * k), fill=(230, 40, 40, 255))
    d.rectangle((70 * k, 200 * k, 90 * k, 300 * k), fill=(60, 64, 76, 255))     # rudder / motor pod
    d.ellipse((50 * k, 290 * k, 120 * k, 318 * k), fill=(80, 86, 100, 255))
    return s.resize((BOAT_W, 520), Image.LANCZOS)


@lru_cache(1)
def sky_layer():
    k = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    top, hor = np.array((22, 70, 150), np.float32), np.array((255, 196, 150), np.float32)
    a = top * (1 - k ** 0.8) + hor * k ** 0.8
    img = Image.fromarray(np.repeat(a, W, 1).astype(np.uint8)).convert("RGBA")
    put(img, mk.radial((255, 230, 170), 520, 1.4), 820, 820, 0.9)
    put(img, mk.radial((255, 250, 230), 90, 1.2), 820, 820, 1.0)
    return img


@lru_cache(4)
def clouds(seed):
    return vx.cloud_tex(seed, 900, 300, "white", 0.9)


@lru_cache(1)
def skyline():
    """Distant city skyline silhouette in haze."""
    rng = np.random.default_rng(5)
    s = Image.new("RGBA", (2600, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    x = 0
    while x < 2600:
        bw = rng.integers(30, 90); bh = rng.integers(40, 230)
        d.rectangle((x, 260 - bh, x + bw, 260), fill=(70, 80, 120, 200))
        x += bw + rng.integers(0, 12)
    return s.filter(ImageFilter.GaussianBlur(1.5))


@lru_cache(1)
def under_base():
    yy = np.linspace(0, 1, 900, dtype=np.float32)[:, None, None]
    a = np.array((40, 150, 200), np.float32) * (1 - yy) + np.array(DEEP, np.float32) * yy
    return Image.fromarray(np.repeat(a, W, 1).astype(np.uint8)).convert("RGBA")


@lru_cache(6)
def caustic_tex(seed):
    n = vx.fbm(300, 600, seed, base=40, octaves=4)
    c = np.clip(1 - np.abs(n - 0.5) * 9, 0, 1) ** 2
    a = np.zeros((300, 600, 4), np.uint8); a[..., :3] = (210, 245, 255); a[..., 3] = (c * 140 * np.clip(1 - np.linspace(0, 1, 300)[:, None] ** 1.5, 0, 1)).astype(np.uint8)
    return Image.fromarray(a, "RGBA").resize((1200, 600), Image.BICUBIC)


def lift_k(t):
    return ease((t - LIFT0) / (LIFT1 - LIFT0))


def foil_scene(t):
    lk = lift_k(t)
    speed = lerp(120, 900, ease((t - S[3]) / (LIFT1 - S[3])))
    shift = (t - S[3]) * 600 + max(0, t - LIFT0) * 700      # world scroll (left) — integral-ish of speed
    # camera: start close on the front wing underwater, pull back as the boat rises; line 4 settles wider
    keys = [(S[3] - 0.3, 760, 1430, 1.55), (WINGS + 1.0, 720, 1400, 1.45), (LIFT0, 560, 1200, 1.0),
            (LIFT1, 540, 1150, 0.95), (S[4], 540, 1150, 0.95), (S[4] + 1.2, 540, 1280, 0.78), (S[5], 540, 1280, 0.76)]
    cx, cy, z = mk.keycam(keys, t)
    ws = lambda x, y: ((x - cx) * z + W / 2, (y - cy) * z + H / 2)
    wl_s = ws(0, WL)[1]
    img = sky_layer().copy()
    # clouds + skyline + far water (parallax), horizon just above the surface
    hor = wl_s - 150 * z
    for i, (seed, x0, y0, p) in enumerate(((3, 100, 300, 0.05), (4, 700, 520, 0.08), (5, 1300, 380, 0.06))):
        x = (x0 - shift * p) % 2000 - 500
        put(img, clouds(seed), x, hor - 560 + y0 * 0.5, 0.75, 0.9)
    sk = skyline()
    sxo = -(shift * 0.12) % 1300
    img.alpha_composite(sk.crop((int(sxo), 0, int(sxo) + W, 260)), (0, int(hor - 250)))
    far = Image.new("RGBA", (W, max(1, int(wl_s - hor) + 4)), (0, 0, 0, 0))
    fa = np.zeros((far.height, W, 4), np.uint8)
    q = np.linspace(0, 1, far.height)[:, None]
    fa[..., 0] = (190 * (1 - q) + 40 * q).astype(np.uint8); fa[..., 1] = (170 * (1 - q) + 120 * q).astype(np.uint8)
    fa[..., 2] = (170 * (1 - q) + 175 * q).astype(np.uint8); fa[..., 3] = 255
    img.alpha_composite(Image.fromarray(fa, "RGBA"), (0, int(hor)))
    shimmer(img, t, hor + 6, wl_s, 90, 7, speed)
    # underwater
    ub = under_base().resize((W, max(1, int(H - wl_s) + 2)))
    img.alpha_composite(ub, (0, int(wl_s)))
    cs = caustic_tex(1 + int(t * 6) % 3)
    cxo = int((shift * 0.5) % 600)
    img.alpha_composite(cs.crop((cxo, 0, cxo + W, 600)).resize((W, 600)), (0, int(wl_s) + 10))
    rays = vx.god_rays(W, int(H - wl_s) + 2, W * 0.75, -200, n=10, color=(210, 245, 255), strength=34, seed=3)
    img.alpha_composite(rays, (0, int(wl_s)))
    # boat + foils
    bob = (1 - lk) * 8 * math.sin(t * 3.1)
    pitch = (1 - lk) * 1.2 * math.sin(t * 2.3) - 2.5 * math.sin(math.pi * lk)   # nose lifts during take-off
    draft = 45 - (45 + M1) * lk                                      # hull base below (+) / above (−) the surface
    base_y = WL + draft + bob
    bx = 540
    bsp, fsp = boat_sprite(), foil_sprite()
    comp = Image.new("RGBA", (BOAT_W, 520), (0, 0, 0, 0))
    comp.alpha_composite(fsp); comp.alpha_composite(bsp)
    comp = comp.rotate(pitch, resample=Image.BICUBIC, center=(BOAT_W * 0.45, 205))
    sw, sh = int(BOAT_W * z), int(520 * z)
    comp = comp.resize((sw, sh), Image.BILINEAR)
    ox, oy = ws(bx - BOAT_W / 2, base_y - 205)
    img.alpha_composite(comp, (int(ox), int(oy)))
    # water surface overlay: tint everything under the surface, waves, bright meniscus line
    xs = np.arange(W)
    wave = (9 * np.sin(xs / 60 + t * 6 + shift * 0.01) + 5 * np.sin(xs / 23 - t * 9)) * z
    yy = np.arange(H)[:, None]
    surf = wl_s + wave[None, :]
    m = np.clip((yy - surf) / 3, 0, 1)
    tint = np.zeros((H, W, 4), np.uint8); tint[..., :3] = (25, 110, 170); tint[..., 3] = (m * 95).astype(np.uint8)
    img.alpha_composite(Image.fromarray(tint, "RGBA"))
    line = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(line)
    ld.line([(x, surf[0, x]) for x in range(0, W, 6)], fill=(235, 250, 255, 220), width=max(2, int(5 * z)))
    img.alpha_composite(line.filter(ImageFilter.GaussianBlur(1.5)))
    # bubbles
    rng = np.random.default_rng(9)
    bl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(bl)
    for i in range(70):
        x = (rng.uniform(0, W + 300) - (t * speed * rng.uniform(0.6, 1.2))) % (W + 300) - 150
        y = wl_s + 40 + rng.uniform(0, H - wl_s) + math.sin(t * 3 + i) * 10 - (t * 60 % 200)
        r = rng.uniform(2, 7) * z
        bd.ellipse((x - r, y - r, x + r, y + r), outline=(220, 245, 255, 150), width=2)
    img.alpha_composite(bl)
    # spray / foam where hull or struts meet the water
    hull_l, _ = ws(bx - BOAT_W / 2 + 30, 0); hull_r, _ = ws(bx + BOAT_W / 2 - 20, 0)
    if lk < 0.75:
        spray(img, t, [(hull_r - 20 * z, wl_s), (hull_r - 120 * z, wl_s)], 90, 11, (1 - lk / 0.75) * 0.9, z * 1.2)
        foam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(foam)
        fd.ellipse((hull_l - 140 * z, wl_s - 14 * z, hull_r + 30 * z, wl_s + 22 * z), fill=(255, 255, 255, int(150 * (1 - lk))))
        img.alpha_composite(foam.filter(ImageFilter.GaussianBlur(8)))
    if lk > 0.4:
        st = [ws(bx - BOAT_W / 2 + 170, WL)[0], ws(bx - BOAT_W / 2 + 620, WL)[0]]
        spray(img, t, [(x, wl_s) for x in st], 80, 12, ramp(lk, 0.4, 0.8) * 0.9, z)
        wk = Image.new("RGBA", (W, H), (0, 0, 0, 0)); wd = ImageDraw.Draw(wk)
        for x in st:
            wd.line((x - 380 * z, wl_s + 3, x, wl_s), fill=(255, 255, 255, int(120 * lk)), width=int(6 * z))
        img.alpha_composite(wk.filter(ImageFilter.GaussianBlur(3)))
    # speed lines above water (rise phase)
    ks = vis(t, LIFT0 - 0.6, S[4] + 0.4, 0.3, 0.3)
    if ks > 0:
        sl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
        for i in range(16):
            y = wl_s - 80 - i * 45
            x = (W - ((t * 1800 + i * 300) % (W + 600)))
            sd.line((x, y, x + 260, y), fill=(255, 255, 255, int(110 * ks)), width=3)
        img.alpha_composite(sl)
    # lift arrows on the wings
    ka = vis(t, LIFT0 - 0.4, S[4] + 0.3, 0.3, 0.4)
    for wx in (170, 620):
        if ka > 0:
            x, y = ws(bx - BOAT_W / 2 + wx, base_y - 205 + 350)
            put(img, arrow_sprite(CYAN, 70, 120), x, y - 120 * z - 18 * math.sin(t * 8 + wx), ka, z)
    # labels
    kw = vis(t, WINGS, LIFT0 + 0.2, 0.25, 0.3)
    if kw > 0:
        x, y = ws(bx - BOAT_W / 2 + 620, base_y - 205 + 350)
        put(img, mk.radial(YELLOW, 160, 1.5), x, y, 0.5 * kw)
        put(img, pill_sprite("WINGS (hydrofoil)", 40, YELLOW, NAVY), x, y + 120 * z, kw, pop(t, WINGS + 0.05))
        put(img, rich_sprite("paani ke {c}NEECHE", 54, 900, 7), x, y + 210 * z, kw * ramp(t, WINGS + 0.3, WINGS + 0.55))
    km = vis(t, LIFT1 - 0.4, S[4] + 0.2, 0.3, 0.3)
    if km > 0:
        x, yt = ws(bx - BOAT_W / 2 + 330, base_y - 205 + 205)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for y in (yt, wl_s):
            d.line((x - 50, y, x + 50, y), fill=YELLOW + (int(255 * km),), width=6)
        d.line((x, yt, x, wl_s), fill=YELLOW + (int(255 * km),), width=5)
        img.alpha_composite(lay)
        put(img, pill_sprite("~1 METRE", 44, YELLOW, NAVY), x + 190, (yt + wl_s) / 2, km, pop(t, LIFT1 - 0.4))
    # line 4: drag arrows + energy panel
    a4 = vis(t, S[4] - 0.1, S[5] + 0.4, 0.3, 0.3)
    if a4 > 0:
        energy_panel(img, t, a4)
    img.alpha_composite(mk.vertical_shade())
    mk.caption(img, t, "Paani ke neeche {y}WINGS", S[3], LIFT0 - 0.05)
    mk.caption(img, t, "Raftaar badhi →|boat {o}UPAR{/} uth gayi!", LIFT0, S[4] - 0.05)
    mk.caption(img, t, "Ragad {r}KAM{/} = energy {g}KAM", S[4], S[5] - 0.05)
    return img


def energy_panel(img, t, a):
    a0 = S[4]
    pw, ph = 900, 420
    p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), 36, fill=(10, 22, 56, 215), outline=(255, 255, 255, 90), width=3)
    rows = (("Normal boat", 1.0, RED, a0 + 0.5), ("Hydrofoil", 0.2, GREEN, a0 + 1.3))
    for i, (nm, v, col, t0) in enumerate(rows):
        y = 70 + i * 150
        d.text((40, y), nm, font=mk.MONT(40, 850), anchor="lm", fill=WHITE)
        d.rounded_rectangle((40, y + 40, pw - 40, y + 100), 30, fill=(255, 255, 255, 40))
        f = v * ease_out((t - t0) / 0.9)
        if f > 0.01:
            d.rounded_rectangle((40, y + 40, 40 + (pw - 80) * f, y + 100), 30, fill=col + (255,))
            d.rounded_rectangle((52, y + 46, 40 + (pw - 80) * f - 12, y + 62), 8, fill=(255, 255, 255, 70))
        d.text((pw - 60, y), f"{int(round(100 * f))}% energy", font=mk.MONT(34, 800), anchor="rm", fill=(220, 230, 250))
    put(img, p, W / 2, 1520, a, pop(t, a0, 0.35, 0.1))
    kb = ramp(t, a0 + 2.2, a0 + 2.5)
    if kb > 0:
        put(img, pill_sprite("80% tak KAM*", 58, GREEN, NAVY), W / 2, 1270, kb * a, pop(t, a0 + 2.2, 0.4, 0.3))
    put(img, rich_sprite("*Candela (company) ke mutabik", 26, 650, 4), W / 2, 1765, a * ramp(t, a0 + 2.2, a0 + 2.5) * 0.9)


# ── 2 + 7. map ───────────────────────────────────────────────────────────
def map_scene(t):
    setup()
    cx, cy, vw = mk.camera(CAM, t)
    cam = (cx, cy + 0.10 * vw * H / W, vw)
    img = mk.map_frame(LEVELS, cam, {"India": 0.35 + 0.35 * vis(t, S[2] - 0.3, S[3] + 0.2, 0.3, 0.3)})
    if t < S[5]:          # line 2
        a = S[2]
        x, y = to_screen(*MUMBAI, cam)
        k = ramp(t, a + 1.0, a + 1.3)
        put(img, mk.radial(YELLOW, 160, 1.5), x, y, k * (0.5 + 0.25 * math.sin(t * 7)))
        mk.put_pin(img, x, y, k, RED, t, a + 1.0)
        put(img, pill_sprite("MAHARASHTRA", 40, WHITE, NAVY), x + 40, y - 150, ramp(t, a + 1.3, a + 1.6), pop(t, a + 1.3))
        img.alpha_composite(mk.vertical_shade())
        mk.caption(img, t, "India ki {o}PEHLI|100% electric hydrofoil boat", a, S[3] - 0.05, 64)
        kb = vis(t, a + 1.6, S[3] + 0.3, 0.3, 0.3)
        if kb > 0:
            lvl = int(min(20, max(0, 20 * ease((t - a - 1.8) / 1.6))))
            put(img, battery_sprite(lvl), W / 2 + 230, 1180 + 8 * math.sin(t * 3), kb, 0.8 * pop(t, a + 1.6, 0.4, 0.2))
            put(img, pill_sprite(f"{lvl * 5}%", 46, GREEN if lvl > 12 else YELLOW, NAVY), W / 2 + 230, 1440, kb)
        ks = ramp(t, a + 3.6, a + 3.85)
        if ks > 0:
            sc = lerp(1.9, 0.92, ease_out((t - a - 3.6) / 0.25))
            put(img, stamp_sprite("TRIAL SAFAL!", GREEN), W / 2 - 60, 1560, ks, sc)
        put(img, rich_sprite("Nov 2026 · Maharashtra Maritime Board", 26, 650, 4), W / 2, 1735, vis(t, a + 0.5, S[3], 0.3, 0.2) * 0.85)
        return img
    # line 7: Mumbai harbour
    a = S[7]
    ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    fr = ease((t - RT0) / 1.6) if t > RT0 else 0
    endk = 1 - ramp(t, S[8] - 0.1, S[8] + 0.4) * 0.6
    if fr > 0:
        pts = mk.screen_pts(mk.path_upto(ROUTE, fr), cam, 2)
        mk.glow_line(d, pts, CYAN, 7, endk, 2)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    if fr > 0:   # little boat riding the route
        pts = mk.screen_pts(mk.path_upto(ROUTE, ((t - RT0) * 0.45) % 1 if t > RT0 + 1.6 else fr), cam)
        bx, by = pts[-1]
        put(img, mk.radial(CYAN, 70, 1.4), bx, by, 0.8 * endk)
        put(img, boat_icon(), bx, by - 12, endk, 0.9)
    img.alpha_composite(mk.vertical_shade())
    for (lon, lat), nm, t0, col, dx in ((GATEWAY, "Gateway of India", a + 0.5, RED, -40), (MANDWA, "Mandwa (Alibaug)", RT0 + 1.4, ORANGE, 200)):
        k = ramp(t, t0, t0 + 0.3) * endk
        if k > 0:
            x, y = to_screen(lon, lat, cam)
            mk.put_pin(img, x, y, k, col, t, t0)
            put(img, pill_sprite(nm, 34, WHITE, NAVY), x + dx, y + 50, k, pop(t, t0))
    kc = vis(t, a + 0.3, a + 2.0, 0.3, 0.3)
    if kc > 0:
        q = ease_out((t - a - 0.3) / 0.45)
        put(img, card("gateway_sea.jpg", 600, 380, 1.05 + (t - a) * 0.04, 0.45, 0.55), 330, 660 - (1 - q) * 200, kc)
        credit(img, t, "gateway_sea.jpg", a + 0.4, 1640, 1700, True, kc)
    kb = vis(t, a + 0.6, S[8] + 0.2, 0.3, 0.3)
    for i in range(11):
        t0 = a + 0.6 + i * 0.09
        k = ramp(t, t0, t0 + 0.2) * kb
        if k > 0:
            put(img, boat_icon(), W / 2 + (i - 5) * 78, 1440, k, 1.12 * pop(t, t0, 0.3, 0.35))
    put(img, rich_sprite("{c}11{/} boats ka order", 50, 900, 7), W / 2, 1530, kb * ramp(t, a + 1.4, a + 1.7))
    ks = ramp(t, a + 2.5, a + 2.75) * endk
    if ks > 0:
        put(img, stamp_sprite("DATE: TAY NAHI", RED), W / 2, 1270, ks, lerp(1.8, 0.85, ease_out((t - a - 2.5) / 0.25)))
    mk.caption(img, t, "Mumbai · {y}planned route", a, S[8] - 0.05, 64)
    put(img, rich_sprite("Route: planned (no service date yet) · route line approximate", 22, 650, 4), W / 2, 1765,
        vis(t, a + 2.0, S[8], 0.3, 0.2) * 0.85)
    return img


@lru_cache(1)
def boat_icon():
    k = 3; s = Image.new("RGBA", (66 * k, 40 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.polygon([(4 * k, 18 * k), (62 * k, 18 * k), (54 * k, 26 * k), (8 * k, 26 * k)], fill=(255, 255, 255, 255))
    d.polygon([(10 * k, 18 * k), (10 * k, 8 * k), (40 * k, 6 * k), (52 * k, 18 * k)], fill=BLUE + (255,))
    d.rectangle((14 * k, 10 * k, 40 * k, 14 * k), fill=(30, 40, 70, 255))
    d.line((20 * k, 26 * k, 20 * k, 36 * k), fill=(240, 240, 240, 255), width=2 * k)
    d.line((46 * k, 26 * k, 46 * k, 36 * k), fill=(240, 240, 240, 255), width=2 * k)
    d.line((12 * k, 36 * k, 54 * k, 36 * k), fill=CYAN + (255,), width=2 * k)
    return s.resize((66, 40), Image.LANCZOS)


# ── 5. stats on the real docked boat ─────────────────────────────────────
def icon(kind, t, t0):
    k = 3; s = Image.new("RGBA", (120 * k, 120 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    if kind == "people":
        for i, (x, sc) in enumerate(((30, 0.8), (90, 0.8), (60, 1.0))):
            r = 16 * sc * k; cx = x * k; cy = (38 if sc == 1 else 46) * k
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
            d.rounded_rectangle((cx - 28 * sc * k, cy + r + 4 * k, cx + 28 * sc * k, cy + r + 52 * sc * k), 22 * sc * k, fill=WHITE)
    elif kind == "speed":
        d.arc((10 * k, 20 * k, 110 * k, 120 * k), 160, 380, fill=WHITE, width=10 * k)
        ang = math.radians(160 + 220 * ease_out((t - t0) / 1.0) * 0.8)
        cx, cy = 60 * k, 70 * k
        d.line((cx, cy, cx + 40 * k * math.cos(ang), cy + 40 * k * math.sin(ang)), fill=YELLOW, width=8 * k)
        d.ellipse((cx - 9 * k, cy - 9 * k, cx + 9 * k, cy + 9 * k), fill=WHITE)
    else:
        for x, y, r in ((40, 66, 24), (64, 52, 28), (86, 70, 22), (60, 78, 24)):
            d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=(170, 175, 185))
        d.line((14 * k, 106 * k, 106 * k, 14 * k), fill=RED, width=12 * k)
    return s.resize((120, 120), Image.LANCZOS)


@lru_cache(4)
def tile_bg(col):
    w, h = 300, 330
    s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((20, 32, 20 + w, 32 + h), 36, fill=(0, 0, 0, 160))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 36, fill=col + (255,))
    arr = np.asarray(t).astype(np.float32)
    yy = np.linspace(0, 1, h)[:, None, None]
    arr[..., :3] = np.clip(arr[..., :3] * (1.25 - 0.5 * yy), 0, 255)
    t = Image.fromarray(arr.astype(np.uint8), "RGBA")
    ImageDraw.Draw(t).rounded_rectangle((14, 10, w - 14, 60), 24, fill=(255, 255, 255, 40))
    s.alpha_composite(t, (20, 20))
    return s


def dock_scene(t):
    a = S[5]
    img = blurred_bg("p12_dock.jpg").copy()
    q = ease_out((t - a + 0.1) / 0.5)
    put(img, card("p12_dock.jpg", 960, 600, 1.55 + (t - a) * 0.05, 0.72, 0.52), W / 2, 780 + (1 - q) * 300, min(1, q * 1.4))
    shimmer(img, t, 900, 1060, 40, 8, 60, 0.6)
    img.alpha_composite(mk.vertical_shade())
    stats = (("people", "30", "yatri", (30, 110, 230), a + 0.2),
             ("speed", None, "km/h", (255, 122, 26), a + 1.4),
             ("smoke", "ZERO", "dhuan", (40, 170, 90), a + 2.9))
    for i, (kind, val, lab, col, t0) in enumerate(stats):
        k = ramp(t, t0, t0 + 0.3)
        if k <= 0:
            continue
        tile = tile_bg(col).copy()
        tile.alpha_composite(icon(kind, t, t0), (130, 52))
        v = val if val else str(int(round(46 * ease_out((t - t0) / 1.0))))
        ImageDraw.Draw(tile).text((170, 232), v, font=mk.MONT(74 if len(v) < 4 else 64, 900), anchor="mm", fill=WHITE)
        ImageDraw.Draw(tile).text((170, 300), lab, font=mk.MONT(36, 800), anchor="mm", fill=(240, 244, 255))
        put(img, tile, W / 2 + (i - 1) * 280, 1360 - (1 - ease_out((t - t0) / 0.4)) * 120, k, 0.82 * pop(t, t0, 0.35, 0.25))
    mk.caption(img, t, "{y}30{/} yatri · {o}46{/} km/h · {g}ZERO{/} dhuan", a, S[6] - 0.05, 60)
    credit(img, t, "p12_dock.jpg", a + 0.3)
    return img


# ── 6. the same model in public service, 2024 ───────────────────────────
LK0, LK1 = (0.45, 0.62, 1.25), (0.45, 0.66, 1.5)


def lake_scene(t):
    a, b = S[6], S[7]
    img = full_photo("p12_lake.jpg", t, a - 0.3, b, LK0, LK1)
    sx = lambda fx, fy: img2screen("p12_lake.jpg", t, a - 0.3, b, LK0, LK1, fx, fy)
    shimmer(img, t, sx(0, 0.76)[1], H, 60, 12, 120, 0.7)
    spray(img, t, [sx(0.32, 0.74), sx(0.46, 0.74)], 60, 13, 0.7, 0.8)
    img.alpha_composite(mk.vertical_shade())
    kr = vis(t, a + 2.2, b + 0.3, 0.3, 0.2)
    if kr > 0:
        cxb, cyb = sx(0.445, 0.68)
        rr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rr)
        rw = 520 + 10 * math.sin(t * 6); rh = 230 + 6 * math.sin(t * 6)
        rd.ellipse((cxb - rw, cyb - rh, cxb + rw, cyb + rh), outline=YELLOW + (int(255 * kr),), width=8)
        img.alpha_composite(rr.filter(ImageFilter.GaussianBlur(1)))
        put(img, pill_sprite("YAHI MODEL!", 46, YELLOW, NAVY), cxb, cyb + rh + 70, kr, pop(t, a + 2.2))
    k = ramp(t, a + 0.05, a + 0.3)
    big = rich_sprite("{o}2024", 190, 900, 12, spacing=6)
    put(img, big, W / 2, 400, k, lerp(1.7, 1.0, ease_out((t - a - 0.05) / 0.3)))
    put(img, rich_sprite("DUNIYA KI {y}PEHLI", 72, 900, 9), W / 2, 560, ramp(t, a + 0.6, a + 0.9), pop(t, a + 0.6))
    sp = rich_sprite("public transport mein chalne wali|{c}electric hydrofoil ferry", 46, 800, 6)
    put(img, sp, W / 2, 680, ramp(t, a + 1.2, a + 1.5), mk.fit(sp))
    credit(img, t, "p12_lake.jpg", a + 0.4)
    return img


def render(name, t):
    return {"hook": hook_scene, "map": map_scene, "foil": foil_scene, "dock": dock_scene, "lake": lake_scene}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, render, WH)
    mk.quiz_overlay(img, t, S[8], S[9], "Ye boat kis desh mein", "bani hai?", ("Norway", "Sweden", "Japan", "Germany"))
    ke = ramp(t, S[9] - 0.2, S[9] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Photos: Wikimedia Commons (CC BY-SA 4.0) · Map: Natural Earth · Facts: Maharashtra Ports Dept · Candela"),
            W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "hydrofoil.mp4")
