"""Aravalli — "India ka sabse purana pahad kaunsa? Zyadatar log bolte hain Himalaya… GALAT!"
Pure geography (no court angle). Scenes:
  peaks (1): 3D-shaded snowy Himalaya at dusk, camera pushes in, "HIMALAYA?" → red GALAT! stamp with shake
  map (2): India map → zoom to NW India, the Aravalli chain draws itself as a glowing line + rising 3D hills
  age (3): split view — worn, rounded Aravalli hills vs sharp young Himalaya; age bars ARABON vs kuch CRORE saal
  map (4–7): 692 km count + Gujarat → Rajasthan → Haryana → Delhi pills; zoom to Guru Shikhar (1,722 m count-up);
             Thar sand blowing east and stopping at the glowing wall; rivers Luni / Banas / Sabarmati traced from the
             range; Khetri (copper) and Zawar (zinc) mine badges
  quiz (8) over the faded map · end card (9)
Range line, rivers drawn by hand (approximate). Facts: MoEFCC/PIB (692 km, 4 states), NCERT, Indian Bureau of Mines.
Voice: Indic Parler-TTS "rudra" (falls back to Kokoro male_deep). Usage: python render.py [preview t1 t2 …]"""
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
TH2 = S[6] + 1.75          # Thar photo → back to the map (sand hits the wall)
SCENES = [("peaks", -9, S[2] - WH), ("answer", S[2] - WH, S[3] - WH), ("age", S[3] - WH, S[4] - WH),
          ("map", S[4] - WH, S[6] - WH), ("thar", S[6] - WH, TH2), ("map", TH2, DUR + 9)]
RS, RD = S[4] + 0.15, 2.0  # range draws itself while "692 km" is spoken
# moments inside line 1 (question · "zyadatar log kehte hain Himalaya" · GALAT!) and line 7 (rivers · minerals)
HIM = S[1] + L[1] * 0.42
GALAT = S[1] + L[1] * 0.80
MIN7 = S[7] + L[7] * 0.56
COPPER = (214, 128, 66); ZINC = (190, 205, 220); SAND = (236, 196, 128)

# ── geography (approximate, hand-drawn) ─────────────────────────────────
RANGE = [(73.05, 23.55), (72.95, 24.05), (72.78, 24.65), (73.25, 24.95), (73.58, 25.15), (74.05, 25.75),
         (74.45, 26.2), (74.64, 26.45), (75.2, 26.75), (75.8, 27.0), (75.85, 27.55), (75.8, 28.0),
         (76.4, 28.15), (76.75, 28.3), (77.03, 28.45), (77.18, 28.65)]
RPATH = mk.make_path(RANGE)
ABU = (72.78, 24.65)
RIV = {"luni": [(74.55, 26.5), (74.1, 26.3), (73.6, 26.1), (73.0, 25.95), (72.3, 25.82), (71.85, 25.4),
                (71.55, 24.9), (71.35, 24.45), (71.05, 24.2)],
       "banas": [(73.6, 25.12), (74.0, 25.25), (74.5, 25.4), (74.95, 25.55), (75.4, 25.85), (75.8, 26.12),
                 (76.25, 25.98), (76.6, 25.95), (76.95, 25.92)],
       "sabarmati": [(73.42, 24.28), (73.2, 24.0), (72.95, 23.6), (72.75, 23.3), (72.58, 23.03), (72.45, 22.7),
                     (72.35, 22.3)]}
CHAMBAL = [(76.95, 25.92), (77.4, 26.25), (78.0, 26.5), (78.6, 26.55)]
RPATHS = {k: mk.make_path(v) for k, v in RIV.items()}
RCOL = {"luni": CYAN, "banas": (90, 170, 255), "sabarmati": (120, 235, 255)}
RT = {"luni": (S[7] + 0.2, S[7] + 2.0), "banas": (S[7] + 0.6, S[7] + 2.4), "sabarmati": (S[7] + 1.0, S[7] + 2.6)}
MINES = {"Khetri": ((75.79, 28.0), COPPER, "COPPER"), "Zawar": ((73.72, 24.35), ZINC, "ZINC")}

LEVELS = [mk.Level("W", 55, 105, 0, 42, 18), mk.Level("A", 62, 88, 16, 34, 90), mk.Level("C", 69, 80, 20, 31, 400)]
HL = {"India": (mk.BYNAME["India"], (255, 214, 150), 0.18)}

CAM = [(S[4] - 0.6, 79.0, 19.5, 20), (S[4] - 0.1, 79.0, 19.5, 20), (S[4] + 1.7, 74.9, 25.9, 11.5),
       (S[5] - 0.2, 74.9, 25.6, 11.0),
       (S[5] + 1.2, 72.8, 23.55, 3.2), (S[6] - 0.3, 72.8, 23.6, 2.9),
       (S[6] + 0.6, 73.2, 25.8, 13.0), (S[7] - 0.2, 73.4, 25.8, 12.6),
       (S[7] + 0.8, 74.2, 25.4, 11.2), (MIN7, 74.3, 25.6, 11.0), (S[8], 74.4, 25.8, 11.5), (DUR, 74.4, 25.8, 12.5)]

CREDIT = {
    "kangchenjunga_gangtok.jpg": "Kangchenjunga, Himalaya · Photo: Johannes Bahrdt (2016) · Wikimedia Commons, CC BY-SA 4.0",
    "aravalli_kotra.jpg": "Aravalli, Kotra (Udaipur) · Photo: Deccantrap (2019) · Wikimedia Commons, CC BY-SA 4.0",
    "age": "Photos: CorrectKnowledge (2012), CC BY-SA 3.0 · Istiakuddin Ahmed (2025), CC BY 4.0 · Wikimedia Commons",
    "guru_shikhar.jpg": "Guru Shikhar, Mount Abu · Photo: ShubhamPaul&9 (2015) · Wikimedia Commons, CC BY-SA 4.0",
    "thar_dunes.jpg": "Thar desert · Photo: Clément Bardot (2016) · Wikimedia Commons, CC BY-SA 4.0",
}

_ready = False


def setup():
    global _ready
    if not _ready:
        mk.build_levels(LEVELS, HL, OUT + "cache")
        _ready = True


# ── 3D-shaded mountains (front view): Lambert-lit height field, snow, atmospheric depth ──
def _profile(w, seed, kind):
    rng = np.random.default_rng(seed)
    x = np.arange(w, dtype=np.float32)
    p = np.zeros(w, np.float32)
    if kind == "sharp":
        for _ in range(max(3, int(w / 80))):
            cx, hgt, sl = rng.uniform(-80, w + 80), rng.uniform(0.35, 1.0), rng.uniform(0.8, 1.5)
            p = np.maximum(p, hgt - np.abs(x - cx) / w * sl * 3.0)
        n = vx.fbm(1, w, seed + 7, base=24, octaves=5)[0]
        p += (n - 0.5) * 0.08
    elif kind == "mound":   # one worn hill (map badges)
        p = 0.85 * np.exp(-((x - w / 2) / (w * 0.26)) ** 2)
        p += 0.25 * np.exp(-((x - w * 0.3) / (w * 0.14)) ** 2) + 0.2 * np.exp(-((x - w * 0.68) / (w * 0.12)) ** 2)
        p += (vx.fbm(1, w, seed + 7, base=20, octaves=4)[0] - 0.5) * 0.06
    else:   # worn, rounded old hills
        for _ in range(max(2, int(w / 200))):
            cx, hgt, sg = rng.uniform(-100, w + 100), rng.uniform(0.4, 0.8), rng.uniform(70, 160)
            p = np.maximum(p, hgt * np.exp(-((x - cx) / sg) ** 2))
        n = vx.fbm(1, w, seed + 7, base=50, octaves=4)[0]
        p += (n - 0.5) * 0.06 + 0.06
    return np.clip(p, 0, 1)


@lru_cache(16)
def mountain(seed, w, h, kind, rock_lit, rock_shd, snow=0.0, haze=(0, 0, 0), haze_k=0.0, base_fade=0.0):
    """RGBA mountain range sprite (w x h), lit from the left: faces turned to the light are bright, the others in
    shadow (slope of the ridge), broken up by vertical gullies and rock noise; snow on the upper lit faces."""
    hw, hh = w // 2, h // 2
    prof = _profile(hw, seed, kind)
    top = (1 - prof) * hh * 0.92 + hh * 0.04
    yy = np.arange(hh, dtype=np.float32)[:, None]
    depth = np.clip((yy - top[None, :]) / hh, 0, 1)
    slope = np.gradient(np.convolve(prof, np.ones(3) / 3, "same")) * hw
    k = 0.22 if kind == "sharp" else 0.5
    face = np.clip(0.55 + slope * k, 0.08, 1.0)[None, :]
    gully = vx.fbm(hh, hw, seed + 3, base=14, octaves=4)
    gully = np.asarray(Image.fromarray((gully * 255).astype(np.uint8)).resize((hw, hh * 2), Image.BICUBIC)
                       .crop((0, 0, hw, hh)), np.float32) / 255
    rock = vx.fbm(hh, hw, seed + 5, base=10, octaves=4)
    sh = face + (gully - 0.5) * (0.35 if kind == "sharp" else 0.2) + (rock - 0.5) * 0.25 - depth * 0.35
    sh = np.clip(sh, 0, 1)
    lit, shd = np.array(rock_lit, np.float32), np.array(rock_shd, np.float32)
    rgb = shd + (lit - shd) * sh[..., None]
    if kind != "sharp":    # scrub: patchy green on the slopes
        g = vx.fbm(hh, hw, seed + 11, base=12, octaves=4)
        gm = np.clip((g - 0.5) * 4, 0, 1) * np.clip(depth * 4, 0, 1) * 0.6
        rgb = rgb * (1 - gm[..., None]) + np.array([86, 118, 64], np.float32) * (0.55 + 0.6 * sh[..., None]) * gm[..., None]
    if snow > 0:
        sn = vx.fbm(hh, hw, seed + 9, base=12, octaves=4)
        line = top[None, :] + hh * snow * (0.5 + 0.9 * sn) * (0.3 + prof[None, :])
        sm = np.clip((line - yy) / 4, 0, 1) * np.clip(0.35 + face * 0.9 + (gully - 0.5) * 0.6, 0, 1)
        snow_c = np.array([150, 168, 205], np.float32) + np.array([105, 86, 50], np.float32) * np.clip(face + (rock - 0.5) * 0.3, 0, 1)[..., None]
        rgb = rgb * (1 - sm[..., None]) + snow_c * sm[..., None]
    fade = np.clip(depth * 1.2, 0, 1)[..., None] * 0.3 + haze_k
    rgb = rgb * (1 - fade) + np.array(haze, np.float32) * fade
    a = np.clip((yy - top[None, :] + 1.0), 0, 1)
    if base_fade > 0:
        a = a * np.clip((1 - yy / hh) / base_fade, 0, 1)
    arr = np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").resize((w, h), Image.BICUBIC)


@lru_cache(4)
def sky_grad(top, bot):
    k = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = np.array(top, np.float32) * (1 - k) + np.array(bot, np.float32) * k
    return Image.fromarray(np.repeat(a, W, 1).astype(np.uint8)).convert("RGBA")


@lru_cache(1)
def stamp_sprite():
    s = Image.new("RGBA", (760, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((14, 14, 746, 286), 40, outline=RED + (255,), width=16)
    d.text((380, 150), "GALAT!", font=mk.MONT(170, 900), anchor="mm", fill=RED, stroke_width=4, stroke_fill=(120, 0, 0))
    return s.rotate(-8, expand=True, resample=Image.BICUBIC)


# ── photos + moving layers ──────────────────────────────────────────────
@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


def full_photo(name, t, a, b, k0, k1):
    """Full-screen photo with a camera move. k = (cx, cy, zoom) in image fractions."""
    im = photo(name)
    q = ease(min(max((t - a) / max(b - a, 0.1), 0), 1))
    cx, cy, z = (lerp(u, v, q) for u, v in zip(k0, k1))
    h = min(im.height, im.width * H / W) / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w); y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")


def card(name, cw, ch, z, px, py, radius=34):
    """Rounded photo card with a soft drop shadow (returns sprite incl. shadow margin)."""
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


def credit(img, t, key, a, y_tag=1640, y_cred=1700, tag=True):
    k = ramp(t, a, a + 0.3)
    if k <= 0:
        return
    if tag:
        put(img, pill_sprite("REAL PHOTO", 28, RED, WHITE), W / 2, y_tag, k)
    sp = rich_sprite(CREDIT[key], 21, 650, 4)
    put(img, sp, W / 2, y_cred, k * 0.95, mk.fit(sp))


def particles(img, t, seed, n, kind, a=1.0):
    """Moving particles over a photo: 'snow' falls and drifts, 'dust' floats up in warm light, 'sand' streaks right."""
    if a <= 0:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        x0, y0, z = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.3, 1.0)
        ph = rng.uniform(0, 100)
        if kind == "snow":
            x = (x0 + t * 60 * z + math.sin(t * 1.3 + ph) * 30) % W; y = (y0 + t * 220 * z) % H
            r = 2 + 5 * z; col = (255, 255, 255, int(200 * z * a))
            d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        elif kind == "dust":
            x = (x0 + math.sin(t * 0.7 + ph) * 40 + t * 25 * z) % W; y = (y0 - t * 40 * z) % H
            r = 1.5 + 3.5 * z; col = (255, 226, 160, int(170 * z * a * (0.6 + 0.4 * math.sin(t * 3 + ph))))
            d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        else:   # sand
            x = (x0 + t * 900 * z) % (W + 300) - 150; y = y0 + math.sin(t * 2 + ph) * 12
            ln = 40 + 140 * z; col = (250, 214, 150, int(150 * z * a))
            d.line((x - ln, y, x, y), fill=col, width=max(1, int(4 * z)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.6)))


def fog(img, t, seed, y, col, strength, speed, alpha):
    f = vx.fog_tex(seed, 2400, 460, col, strength)
    put(img, f, W / 2 + ((t * speed) % 1200) - 600, y, alpha)


def grade(img, sat=1.0, tint=None, k=0.0):
    rgb = img.convert("RGB")
    if sat != 1.0:
        g = rgb.convert("L").convert("RGB"); rgb = Image.blend(g, rgb, sat)
    if tint is not None and k > 0:
        rgb = Image.blend(rgb, Image.new("RGB", rgb.size, tint), k)
    return rgb.convert("RGBA")


# ── 1. hook: golden Kangchenjunga (real photo) → "HIMALAYA?" → GALAT! ──
def peaks_scene(t):
    shake = (math.sin(t * 90) * 16 * (1 - ramp(t, GALAT, GALAT + 0.4))) if t > GALAT else 0
    img = full_photo("kangchenjunga_gangtok.jpg", t, 0, S[2], (0.40, 0.56, 1.0), (0.36, 0.50, 1.22))
    if shake:
        img = img.transform(img.size, Image.AFFINE, (1, 0, -shake, 0, 1, shake * 0.4), Image.BILINEAR)
    put(img, mk.radial((255, 200, 140), 620, 1.5), 430, 760, 0.35 + 0.1 * math.sin(t * 2))
    img.alpha_composite(vx.god_rays(W, H, 430, 700, n=12, strength=34))
    fog(img, t, 11, 1500, (255, 214, 190), 0.5, 26, 0.75)
    fog(img, t, 12, 1760, (230, 190, 190), 0.55, 48, 0.85)
    particles(img, t, 5, 140, "snow", 0.9)
    if t > GALAT - 0.05:   # the answer is wrong: colour drains, red flash
        k = ramp(t, GALAT - 0.05, GALAT + 0.25)
        img = grade(img, 1 - 0.75 * k, (110, 10, 10), 0.18 * k)
        put(img, Image.new("RGBA", (W, H), (200, 0, 0, int(90 * (1 - ramp(t, GALAT, GALAT + 0.45))))), W / 2, H / 2)
    img.alpha_composite(mk.vertical_shade())
    k = vis(t, 0.05, HIM + 0.1, 0.15, 0.2)
    if k > 0:
        sp = rich_sprite("India ka|sabse {y}PURANA{/} pahad?", 86, 900, 9)
        put(img, sp, W / 2, 380, k, pop(t, 0.05, 0.3) * mk.fit(sp))
    kh = vis(t, HIM, S[2] + 0.2, 0.2, 0.2)
    if kh > 0:
        put(img, rich_sprite("{c}HIMALAYA?", 116, 900, 10, spacing=4), W / 2 + shake, 400, kh, pop(t, HIM, 0.35, 0.25))
        put(img, rich_sprite("zyadatar log kehte hain...", 46, 700, 6), W / 2, 525, kh * (1 - ramp(t, GALAT, GALAT + 0.2)))
    if t > GALAT - 0.05:
        k2 = ramp(t, GALAT - 0.05, GALAT + 0.08)
        put(img, stamp_sprite(), W / 2 + shake, 1000, k2, lerp(2.0, 1.0, ease_out((t - GALAT + 0.05) / 0.22)) * 0.95)
    credit(img, t, "kangchenjunga_gangtok.jpg", 0.3, tag=False)
    return img


# ── 2. answer: real Aravalli ridges in evening light ──
def answer_scene(t):
    a = S[2]
    img = full_photo("aravalli_kotra.jpg", t, a - 0.3, S[3], (0.22, 0.62, 1.05), (0.30, 0.56, 1.25))
    put(img, mk.radial((255, 210, 140), 700, 1.4), 250, 650, 0.45)
    img.alpha_composite(vx.god_rays(W, H, 200, 560, n=10, strength=30, seed=4))
    fog(img, t, 17, 1250, (240, 210, 170), 0.4, 30, 0.55)
    particles(img, t, 8, 90, "dust", ramp(t, a, a + 0.5))
    img.alpha_composite(mk.vertical_shade())
    kk = ramp(t, a + 0.05, a + 0.3)
    put(img, rich_sprite("Jawab:", 64, 850, 8), W / 2, 330, kk, pop(t, a + 0.05))
    big = rich_sprite("{o}ARAVALLI", 150, 900, 12, spacing=6)
    put(img, big, W / 2, 470, ramp(t, a + 0.25, a + 0.45), lerp(1.6, 1.0, ease_out((t - a - 0.25) / 0.3)) * mk.fit(big))
    sub = rich_sprite("India ke {y}sabse purane{/} fold mountains", 46, 800, 6)
    put(img, sub, W / 2, 600, vis(t, a + 0.9, S[3] + 0.2, 0.3, 0.2), mk.fit(sub))
    credit(img, t, "aravalli_kotra.jpg", a + 0.4)
    return img


# ── 3. age: two real photo cards — worn Aravalli vs sharp young Himalaya ──
def age_scene(t):
    a = S[3]
    img = sky_grad((10, 20, 52), (22, 44, 96)).copy()
    put(img, mk.radial((80, 140, 255), 700, 1.6), W / 2, 1080, 0.35)
    tt = t - a
    hm_t = a + L[3] * 0.45                      # voice reaches "Himalaya"
    cw, ch = 960, 520
    # top: Aravalli (slides in from left), bottom: Himalaya (from right)
    q1 = ease_out((t - a + 0.05) / 0.45)
    top = card("arbuda_hills.jpg", cw, ch, 1.0 + tt * 0.03, 0.55, 0.5)
    put(img, top, W / 2 - (1 - q1) * 1100, 780, min(1, q1 * 1.5))
    q2 = ease_out((t - hm_t + 0.25) / 0.45)
    bot = card("kangchenjunga_sharp.jpg", cw, ch, 1.0 + tt * 0.03, 0.52, 0.42)
    put(img, bot, W / 2 + (1 - q2) * 1100, 1340, min(1, q2 * 1.5))
    # labels on the cards
    put(img, rich_sprite("{o}ARAVALLI", 58, 900, 8, spacing=2), W / 2 - 250, 925, ramp(t, a + 0.3, a + 0.6))
    put(img, rich_sprite("ghis-ghis kar {o}GOL", 34, 800, 5), W / 2 - 250, 982, ramp(t, a + 0.5, a + 0.8))
    put(img, pill_sprite("ARABON saal", 50, ORANGE, WHITE), W / 2 + 250, 600, ramp(t, a + 0.7, a + 0.9), pop(t, a + 0.7, 0.4, 0.3))
    put(img, rich_sprite("{c}HIMALAYA", 58, 900, 8, spacing=2), W / 2 - 250, 1485, ramp(t, hm_t, hm_t + 0.3))
    put(img, rich_sprite("{y}young{/} fold mountains", 34, 800, 5), W / 2 - 250, 1542, ramp(t, hm_t + 0.2, hm_t + 0.5))
    put(img, pill_sprite("kuch CRORE saal", 46, CYAN, NAVY), W / 2 + 250, 1160, ramp(t, hm_t + 0.3, hm_t + 0.5),
        pop(t, hm_t + 0.3, 0.4, 0.3))
    img.alpha_composite(mk.vertical_shade())
    mk.caption(img, t, "Kaun {y}zyada purana?", a, S[4] - 0.05, 72, 360)
    sp = rich_sprite(CREDIT["age"], 20, 650, 4)
    put(img, sp, W / 2, 1700, ramp(t, a + 0.4, a + 0.7) * 0.9, mk.fit(sp))
    return img


# ── 6a. Thar dunes (real photo) with blowing sand ──
def thar_scene(t):
    a = S[6]
    img = full_photo("thar_dunes.jpg", t, a - 0.3, TH2, (0.42, 0.55, 1.0), (0.52, 0.58, 1.18))
    fog(img, t, 23, 1350, (246, 214, 160), 0.5, 160, 0.6)
    fog(img, t, 24, 1650, (236, 196, 140), 0.55, 260, 0.7)
    particles(img, t, 9, 160, "sand", 1.0)
    img.alpha_composite(mk.vertical_shade())
    put(img, rich_sprite("{y}THAR", 120, 900, 10, spacing=8), W / 2, 820, ramp(t, a + 0.1, a + 0.35), pop(t, a + 0.1, 0.35, 0.25))
    put(img, rich_sprite("registan", 48, 800, 6), W / 2, 920, ramp(t, a + 0.3, a + 0.55))
    put(img, rich_sprite("poorab ki taraf {o}→", 44, 800, 6), W / 2 + 40 * math.sin(t * 5), 1000, ramp(t, a + 0.6, a + 0.9))
    credit(img, t, "thar_dunes.jpg", a + 0.2)
    return img


# ── map scene ──
def label(img, cam, txt, lon, lat, a, size=34, col="{w}", spacing=3, weight=800, dx=0, dy=0, scale=1.0):
    if a > 0:
        x, y = to_screen(lon, lat, cam)
        put(img, rich_sprite(col + txt, size, weight, 6, True, spacing), x + dx, y + dy, a, scale)


@lru_cache(8)
def hill_sprite(seed):
    return mountain(60 + seed, 240, 150, "mound", (222, 172, 118), (84, 58, 44), 0.0, (0, 0, 0), 0.0, 0.35)


def range_lon_at(lat):
    pts = sorted(RANGE, key=lambda p: p[1])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if y0 <= lat <= y1:
            return lerp(x0, x1, (lat - y0) / max(y1 - y0, 1e-6))
    return pts[0][0] if lat < pts[0][1] else pts[-1][0]


def map_scene(t):
    setup()
    cx, cy, vw = mk.camera(CAM, t)
    cam = (cx, cy + 0.10 * vw * H / W, vw)
    img = mk.map_frame(LEVELS, cam, {"India": 0.35 + 0.35 * vis(t, S[4] - 0.3, S[4] + 1.4, 0.2, 0.5)})
    ss = 2
    pxdeg = W / vw
    endk = 1 - ramp(t, S[8] - 0.1, S[8] + 0.4) * 0.65

    # Thar sand blowing east, stopping at the range (line 6)
    a6 = vis(t, S[6] + 0.5, S[7] + 0.3, 0.4, 0.5)
    if a6 > 0:
        rng = np.random.default_rng(3)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        for i in range(220):
            lat = rng.uniform(24.2, 28.6); lon0 = rng.uniform(68.5, 71.5); sp = rng.uniform(1.4, 2.6)
            wall = range_lon_at(lat) - 0.25
            ph = ((t - S[6]) * 0.35 + rng.uniform(0, 1)) % 1
            lon = lon0 + ph * sp * 3
            fade = 1.0
            if lon > wall:
                over = lon - wall; lon = wall - over * 0.15; fade = max(0, 1 - over * 2.5)
            x, y = to_screen(lon, lat + math.sin(t * 2 + i) * 0.05, cam)
            r = rng.uniform(3, 8)
            dd.ellipse((x - r, y - r, x + r, y + r), fill=SAND + (int(210 * fade * a6),))
            dd.line((x - r * 5, y, x - r, y), fill=SAND + (int(90 * fade * a6),), width=int(r))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))
        x, y = to_screen(70.4, 26.9, cam)
        put(img, mk.radial(SAND, 380, 1.4), x, y, 0.35 * a6)

    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    # the range: draws itself on line 2, stays; pulses as a "wall" on line 6
    frac = ease((t - RS) / RD) if t > RS else 0
    if frac > 0:
        pts = mk.screen_pts(mk.path_upto(RPATH, frac), cam, ss)
        wall = vis(t, S[6] + 0.3, S[7], 0.3, 0.4)
        width = max(5.0, min(12.0, pxdeg * 0.06)) * (1 + 0.8 * wall * (0.75 + 0.25 * math.sin(t * 7)))
        mk.glow_line(d, pts, ORANGE, width, endk, ss)
    # rivers (line 7)
    for k, (a, b) in RT.items():
        fr = ease((t - a) / (b - a)) if t > a else 0
        if fr > 0:
            pts = mk.screen_pts(mk.path_upto(RPATHS[k], fr), cam, ss)
            mk.glow_line(d, pts, RCOL[k], max(4.0, pxdeg * 0.035), endk * vis(t, a, DUR + 5, 0.1, 0.1), ss)
    kc = ramp(t, RT["banas"][1] - 0.2, RT["banas"][1] + 0.4)
    if kc > 0:
        mk.glow_line(d, mk.screen_pts(mk.make_path(CHAMBAL)[0], cam, ss), (90, 170, 255), max(3.0, pxdeg * 0.025), 0.6 * kc * endk, ss, casing=False)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))

    # 3D hills rising along the drawn part of the range
    if frac > 0:
        hs = min(0.85, max(0.12, 0.42 * pxdeg / 100))
        pts_all, cum = RPATH
        step = cum[-1] / 26
        for j in range(27):
            dist = j * step
            if dist > frac * cum[-1]:
                break
            fj = dist / cum[-1]
            P = mk.path_upto(RPATH, fj)[-1]
            sx, sy = mk.screen_pts([P], cam)[0]
            born = RS + RD * fj
            rise = ease_out((t - born) / 0.5)
            sc = hs * (0.7 + 0.45 * ((j * 37) % 7) / 6) * (1.25 if abs(P[0] - ABU[0]) < 0.15 else 1.0)
            hsp = hill_sprite(j % 6)
            put(img, hsp, sx, sy - hsp.height * sc * 0.45 * rise, endk * min(1, rise * 1.5), sc * (0.4 + 0.6 * rise))
    img.alpha_composite(mk.vertical_shade())

    # labels
    a2 = vis(t, RS + 1.3, S[4] + 2.6, 0.3, 0.3)
    label(img, cam, "ARAVALLI", 76.6, 26.0, a2, 56, "{o}", 6, 900, scale=pop(t, RS + 1.3))
    st = [("GUJARAT", 72.3, 23.2, S[4] + 1.0), ("RAJASTHAN", 73.8, 27.0, S[4] + 1.6),
          ("HARYANA", 76.2, 28.9, S[4] + 2.2), ("DELHI", 77.6, 28.45, S[4] + 2.8)]
    for nm, lo, la, t0 in st:
        k = vis(t, t0, S[5] + 0.2, 0.2, 0.3) + vis(t, S[7] - 0.2, S[8], 0.3, 0.3) * 0.0
        if k > 0:
            x, y = to_screen(lo, la, cam)
            put(img, pill_sprite(nm, 30, WHITE, NAVY), x, y, k, pop(t, t0))
    a4 = vis(t, S[4] + 0.2, S[5] + 0.1, 0.3, 0.3)
    if a4 > 0:
        put(img, mk.count_pill(692, lambda v: f"{int(round(v))} km", t, S[4] + 0.3, 1.4, 64), W / 2, 1530, a4, pop(t, S[4] + 0.3))
    # Guru Shikhar (line 5)
    a5 = vis(t, S[5] + 0.9, S[6] + 0.3, 0.3, 0.3)
    if a5 > 0:
        x, y = to_screen(*ABU, cam)
        put(img, mk.radial(YELLOW, 130, 1.5), x, y - 40, a5 * (0.6 + 0.3 * math.sin(t * 6)))
        mk.put_pin(img, x, y - 30, a5, RED, t, S[5] + 0.9)
        put(img, mk.count_pill(1722, lambda v: f"{int(round(v)):,} m", t, S[5] + 1.2, 1.3, 58), x, y - 190, a5, pop(t, S[5] + 1.2))
        put(img, pill_sprite("Mount Abu", 34, WHITE, NAVY), x, y + 70, a5 * ramp(t, S[5] + 1.6, S[5] + 1.9))
    gk = vis(t, S[5] + 1.7, S[6] - 0.05, 0.4, 0.25)   # real photo card of the summit slides up
    if gk > 0:
        q = ease_out((t - S[5] - 1.7) / 0.5)
        put(img, card("guru_shikhar.jpg", 920, 600, 1.0 + (t - S[5] - 1.7) * 0.05, 0.42, 0.42), W / 2, 1290 + (1 - q) * 500, gk)
        credit(img, t, "guru_shikhar.jpg", S[5] + 1.9)
    a6l = vis(t, S[6] + 0.6, S[7] + 0.3, 0.3, 0.4)
    label(img, cam, "THAR", 70.2, 26.9, a6l, 70, "{y}", 10, 900, scale=pop(t, S[6] + 0.6))
    label(img, cam, "registan", 70.2, 26.1, a6l * 0.9, 34, "{w}", 2, 700)
    label(img, cam, "DEEWAR", range_lon_at(26.6) + 1.2, 26.6, vis(t, S[6] + 1.4, S[7], 0.3, 0.3), 44, "{o}", 4, 900,
          scale=pop(t, S[6] + 1.4))
    # rivers + mines (line 7)
    for nm, lo, la, key, dx in (("Luni", 72.0, 25.25, "luni", -70), ("Banas", 75.6, 25.65, "banas", 0),
                               ("Sabarmati", 72.3, 23.3, "sabarmati", -100)):
        label(img, cam, nm, lo, la, vis(t, RT[key][1] - 0.4, MIN7 + 0.6, 0.3, 0.3), 36, "{c}", 2, 900, dx=dx)
    label(img, cam, "Rann of Kachchh", 70.6, 23.85, vis(t, RT["luni"][1] - 0.3, MIN7 + 0.6, 0.3, 0.3) * 0.85, 26, "{w}", 1, 700)
    label(img, cam, "Chambal", 77.9, 26.85, vis(t, RT["banas"][1], MIN7 + 0.6, 0.3, 0.3) * 0.85, 26, "{w}", 1, 700)
    for i, (nm, ((lo, la), col, mineral)) in enumerate(MINES.items()):
        k = vis(t, MIN7 + 0.1 + i * 0.5, S[8] + 0.1, 0.25, 0.3)
        if k > 0:
            x, y = to_screen(lo, la, cam)
            put(img, mk.radial(col, 110, 1.4), x, y, k * (0.7 + 0.3 * math.sin(t * 6 + i)))
            put(img, vx.sphere(26, col), x, y, k, pop(t, MIN7 + 0.1 + i * 0.5, 0.35, 0.3))
            put(img, pill_sprite(f"{nm}: {mineral}", 32, col, NAVY), x + (0 if i else 0), y - 78, k, pop(t, MIN7 + 0.1 + i * 0.5))

    # captions
    mk.caption(img, t, "{y}692 km{/} lambi|Gujarat se {o}Delhi{/} tak", S[4], S[5] - 0.05)
    mk.caption(img, t, "Sabse oonchi choti|{o}GURU SHIKHAR", S[5], S[6] - 0.05)
    mk.caption(img, t, "{y}Thar{/} registan ko|poorab mein {o}ROKTI{/} hai", S[6], S[7] - 0.05)
    mk.caption(img, t, "Yahin se nikalti hain|{c}Luni · Banas · Sabarmati", S[7], MIN7 - 0.05)
    mk.caption(img, t, "Khanij ka {y}KHAZANA", MIN7, S[8] - 0.05)
    src = vis(t, S[4] + 0.3, S[8] - 0.05, 0.3, 0.2) * (1 - vis(t, S[5] + 1.6, S[6] + 0.1, 0.2, 0.2))
    put(img, rich_sprite("Source: MoEFCC · NCERT · Indian Bureau of Mines", 24, 600, 4), W / 2, 1720, src * 0.85)
    return img


def render(name, t):
    return {"peaks": peaks_scene, "answer": answer_scene, "map": map_scene, "age": age_scene, "thar": thar_scene}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, render, WH)
    mk.quiz_overlay(img, t, S[8], S[9], "Guru Shikhar kis zile", "mein hai?", ("Udaipur", "Sirohi", "Ajmer", "Alwar"))
    ke = ramp(t, S[9] - 0.2, S[9] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Map: Natural Earth (official Indian boundary) · Relief: NASA · Range & rivers approximate · Facts: MoEFCC, NCERT, IBM"),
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
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "aravalli.mp4")
