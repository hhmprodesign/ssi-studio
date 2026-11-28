"""National Parks of India — hook: the world's only floating national park (Keibul Lamjao, Loktak Lake, Manipur).
Scenes: lake with drifting phumdis (hook) · map zoom to Loktak · phumdi cross-section · Sangai on a phumdi ·
map tour (Corbett → Hemis → Gir + Kaziranga) · quiz · end card. Voice: female_energetic (F3).
Facts: MoEF protected-area database (Feb 2025) + Manipur/Loktak references. Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, to_screen,
                    keycam, draw_layer, sky, ridge_layer, put_cloud, count_pill, world_to_screen as S)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
s1, s2, s3, s4, s5, s6, s7, s8, s9 = (T[i][0] for i in range(1, 10))
DUR = round(T[9][1] + 1.6, 2)
WH = 0.15
SCENES = [("lake", -9, s2 - WH), ("map", s2 - WH, s3 - WH), ("section", s3 - WH, s4 - WH),
          ("sangai", s4 - WH, s5 - WH), ("map", s5 - WH, DUR + 9)]

# Real photos: Wikimedia Commons, all CC BY-SA 4.0 (credit shown on screen)
SANGAI_CREDIT = "Photo: G Devadarshan Sharma, Keibul Lamjao (2014) · Wikimedia Commons, CC BY-SA 4.0"
BADGE_CREDIT = "Photos: T. R. Shankar Raman · Rohit Sharma · Tisha Mukherjee|Wikimedia Commons, CC BY-SA 4.0"
BADGES = {"hemis": ("snow_leopard.jpg", 0.325, 0.38, 0.30), "gir": ("lion.jpg", 0.48, 0.45, 0.8),
          "kaziranga": ("rhino.jpg", 0.34, 0.60, 0.5)}

GRASS, GRASS_D, SOIL = (96, 150, 70), (62, 108, 52), (110, 82, 56)
WATER_T, WATER_B = (52, 128, 168), (18, 62, 104)


# ── LAKE (top-ish view with perspective rows of drifting phumdis) ───────
LAKE_TOP = 980          # horizon line in world y
ANCH = (540, 1200)


@lru_cache(1)
def lake_layers():
    hills = ridge_layer(31, 4000, 1600, 260, 70, (60, 96, 120))
    hills2 = ridge_layer(33, 4000, 1600, 330, 55, (46, 84, 74))
    # water: gradient lighter near the horizon
    wh = 3200
    y = np.linspace(0, 1, wh)[:, None, None]
    a, b = np.array((120, 176, 204), np.float32), np.array(WATER_B, np.float32)
    g = a + (b - a) * np.clip(y ** 0.6, 0, 1)
    water = Image.fromarray(np.broadcast_to(g, (wh, 4000, 3)).astype(np.uint8)).convert("RGBA")
    return hills, hills2, water


@lru_cache(64)
def phumdi_sprite(seed, w, ring):
    """Top view of a floating island (some are rings, like the fishermen's athaphum)."""
    rng = np.random.default_rng(seed)
    h = int(w * 0.36); k = 2
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = []
    for i in range(36):
        a = i / 36 * 2 * math.pi
        r = 1 + rng.uniform(-0.08, 0.08)
        pts.append((w * k / 2 + math.cos(a) * w * k / 2 * 0.96 * r, h * k / 2 + math.sin(a) * h * k / 2 * 0.92 * r))
    d.polygon(pts, fill=GRASS_D)
    inner = [(w * k / 2 + (x - w * k / 2) * 0.9, h * k / 2 + (y - h * k / 2) * 0.86 - 2 * k) for x, y in pts]
    d.polygon(inner, fill=GRASS)
    for _ in range(int(w / 3)):                     # grass texture dots
        x, y = rng.uniform(0.1, 0.9) * w * k, rng.uniform(0.15, 0.85) * h * k
        d.ellipse((x - 2 * k, y - 1 * k, x + 2 * k, y + 1 * k), fill=(130, 186, 96))
    if ring:
        d.ellipse((w * k * 0.3, h * k * 0.3, w * k * 0.7, h * k * 0.7), fill=(0, 0, 0, 0))
        d.ellipse((w * k * 0.3, h * k * 0.3, w * k * 0.7, h * k * 0.7), outline=GRASS_D, width=3 * k)
    return im.resize((w, h), Image.LANCZOS)


PHUMDIS = [(i, x, y, sz, rng_ring) for i, (x, y, sz, rng_ring) in enumerate([
    (120, 1040, 140, 0), (460, 1030, 170, 1), (800, 1045, 120, 0), (1080, 1035, 160, 0), (-150, 1060, 150, 1),
    (300, 1110, 260, 0), (700, 1120, 220, 1), (1050, 1100, 240, 0), (-60, 1180, 300, 0), (500, 1230, 380, 0),
    (950, 1260, 340, 1), (150, 1420, 520, 0), (820, 1500, 560, 0), (420, 1780, 760, 1)])]


def deer_world(t):
    seed, bx, by = 11, 820, 1500
    drift = math.sin(t * 0.6 + seed) * 8 + t * (6 + seed % 3 * 3)
    bob = math.sin(t * 2.0 + seed * 1.7) * 3
    return bx + drift - 40 + (t - s4) * 14, by + bob - 95


def lake_cam(t):
    if t < s3:   # hook: sweep down from the sky onto the lake
        return keycam([(0, 540, 300, 0.95), (0.4, 540, 340, 0.95), (2.8, 540, 1180, 1.0), (s2, 560, 1230, 1.06)], t)
    dx, dy = deer_world(t)
    z = lerp(1.5, 1.68, ease((t - s4) / (s5 - s4)))
    return dx - 20, dy + 20, z   # camera follows the Sangai


def lake_scene(t):
    cam = lake_cam(t); z = cam[2]
    img = sky().copy()
    hills, hills2, water = lake_layers()
    for seed, x, y, sc, sp in ((7, 100, 520, 1.1, 14), (8, 800, 380, 1.3, -10), (2, 1300, 650, 0.9, 18)):
        put_cloud(img, seed, *S(cam, (x + sp * t + 800) % 2600 - 800, y, 0.3, ANCH), z, 0.7, sc)
    draw_layer(img, hills, -1500, LAKE_TOP - 560, cam, 0.45, ANCH)
    draw_layer(img, hills2, -1500, LAKE_TOP - 520, cam, 0.7, ANCH)
    draw_layer(img, water, -1500, LAKE_TOP, cam, 1.0, ANCH)
    d = ImageDraw.Draw(img)
    for i in range(26):                              # water glints
        wy = LAKE_TOP + 20 + (i * 97) % 1100
        wx = (i * 211 + t * (20 + wy * 0.03)) % 1600 - 300
        p0, p1 = S(cam, wx, wy, 1.0, ANCH), S(cam, wx + 30 + wy * 0.03, wy, 1.0, ANCH)
        d.line([p0, p1], fill=(220, 245, 255, 150), width=max(1, int(2 * z)))
    for seed, x, y, sz, ring in sorted(PHUMDIS, key=lambda p: p[2]):    # far first
        drift = math.sin(t * 0.6 + seed) * 8 + t * (6 + seed % 3 * 3)
        bob = math.sin(t * 2.0 + seed * 1.7) * 3
        sp = phumdi_sprite(seed, max(8, int(sz * z)), ring)
        px, py = S(cam, x + drift, y + bob, 1.0, ANCH)
        put(img, sp, px, py)
    if t >= s3:
        deer_on_lake(img, t, cam)
    img.alpha_composite(mk.vertical_shade())
    return img


@lru_cache(4)
def deer_sprite(h=260, flip=False):
    """Stylised Sangai (brow-antlered deer), side view, facing right."""
    k = 3; w = int(h * 1.05)
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    S_ = lambda x, y: (x * w * k, y * h * k)
    body, dark, light = (158, 92, 54), (110, 62, 38), (214, 170, 128)
    lw = int(0.045 * h * k)
    for x0, x1 in ((0.30, 0.27), (0.38, 0.40), (0.66, 0.64), (0.74, 0.78)):   # legs
        d.line([S_(x0, 0.62), S_(x1, 0.97)], fill=dark if x0 in (0.38, 0.74) else body, width=lw)
    d.ellipse((*S_(0.22, 0.40), *S_(0.82, 0.70)), fill=body)                  # body
    d.ellipse((*S_(0.30, 0.56), *S_(0.74, 0.70)), fill=light)                 # belly
    d.polygon([S_(0.70, 0.50), S_(0.80, 0.22), S_(0.88, 0.22), S_(0.84, 0.56)], fill=body)   # neck
    d.ellipse((*S_(0.78, 0.14), *S_(0.99, 0.30)), fill=body)                  # head
    d.ellipse((*S_(0.95, 0.22), *S_(1.0, 0.27)), fill=(40, 30, 26))           # nose
    d.ellipse((*S_(0.88, 0.17), *S_(0.91, 0.20)), fill=(30, 22, 18))          # eye
    d.polygon([S_(0.80, 0.16), S_(0.74, 0.08), S_(0.82, 0.13)], fill=dark)    # ear
    # brow antler: sweeps forward from the brow, then back in a long curve (the Sangai's signature)
    ant = [S_(0.86, 0.15), S_(0.93, 0.08), S_(0.98, 0.06)]
    d.line(ant, fill=(90, 66, 44), width=int(lw * 0.5), joint="curve")
    back = [S_(0.86, 0.15), S_(0.80, 0.04), S_(0.70, 0.0), S_(0.62, 0.02)]
    d.line(back, fill=(90, 66, 44), width=int(lw * 0.5), joint="curve")
    d.ellipse((*S_(0.18, 0.40), *S_(0.25, 0.48)), fill=light)                 # tail
    im = im.resize((w, h), Image.LANCZOS)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def deer_on_lake(img, t, cam):
    z = cam[2]
    px, py = S(cam, *deer_world(t), 1.0, ANCH)   # deer on a solid phumdi (seed 11), walking a few steps
    dh = int(230 * z)
    sp = deer_sprite(260).resize((int(260 * 1.05 * dh / 260), dh), Image.BILINEAR)
    sh = Image.new("RGBA", (sp.width, sp.height // 5), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((0, 0, sh.width, sh.height), fill=(20, 40, 20, 120))
    put(img, sh.filter(ImageFilter.GaussianBlur(6)), px, py + dh * 0.48)
    put(img, sp, px, py, ramp(t, s4, s4 + 0.4))


# ── REAL PHOTOS ─────────────────────────────────────────────────────────
@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


def sangai_scene(t):
    """Real Sangai photographed in Keibul Lamjao — slow push-in towards the deer."""
    im = photo("sangai_klnp.jpg")
    cx, cy, z = keycam([(s4 - WH, 0.5, 0.52, 1.0), (s5, 0.6, 0.42, 1.2)], t)
    h = im.height / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w)
    y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    img = im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")
    img.alpha_composite(mk.vertical_shade())
    put(img, pill_sprite("REAL PHOTO", 30, mk.RED, mk.WHITE), W / 2, 1700, 1.0)
    put(img, rich_sprite(SANGAI_CREDIT, 21, 650, 4), W / 2, 1765, 0.95, mk.fit(rich_sprite(SANGAI_CREDIT, 21, 650, 4)))
    return img


@lru_cache(8)
def badge_sprite(name, cx, cy, fr, d=230):
    """Round photo badge with a white ring and soft shadow."""
    im = photo(name); s = int(min(im.size) * fr)
    x, y = int(cx * im.width) - s // 2, int(cy * im.height) - s // 2
    pic = im.crop((x, y, x + s, y + s)).resize((d * 2, d * 2), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (d * 2, d * 2), 0); ImageDraw.Draw(m).ellipse((0, 0, d * 2 - 1, d * 2 - 1), fill=255)
    pic.putalpha(m)
    r = 8; out = Image.new("RGBA", (d * 2 + 4 * r + 20, d * 2 + 4 * r + 20), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((10, 18, out.width - 10, out.height - 2), fill=(0, 0, 0, 130))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(out).ellipse((10, 10, out.width - 10, out.height - 10), fill=mk.WHITE)
    out.alpha_composite(pic, (10 + 2 * r, 10 + 2 * r))
    return out.resize((out.width // 2, out.height // 2), Image.LANCZOS)


# ── PHUMDI CROSS-SECTION ────────────────────────────────────────────────
SURF = 1000


def section_scene(t):
    k = ease((t - s3) / 3.6)
    cam = (540, lerp(1150, 1190, k), lerp(1.0, 1.12, k))
    A = lambda x, y: S(cam, x, y, 1.0, (540, 1150))
    img = sky().copy()
    hills, hills2, _ = lake_layers()
    draw_layer(img, hills2, -1500, SURF - 600, cam, 0.6, (540, 1150))
    d = ImageDraw.Draw(img)
    # water body
    top = A(0, SURF)[1]
    wat = np.linspace(0, 1, max(1, H - int(top)))[:, None, None]
    a, b = np.array(WATER_T, np.float32), np.array(WATER_B, np.float32)
    g = (a + (b - a) * wat).astype(np.uint8)
    if H - int(top) > 0:
        img.alpha_composite(Image.fromarray(np.broadcast_to(g, (H - int(top), W, 3)).copy()).convert("RGBA"), (0, int(top)))
    bob = math.sin(t * 2.2) * 6
    ss = 2
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
    P = lambda x, y: tuple(v * ss for v in A(x, y + bob))
    x0, x1 = 90, 990
    # roots hanging into the water
    rng = np.random.default_rng(4)
    for i in range(40):
        rx = rng.uniform(x0 + 30, x1 - 30); rl = rng.uniform(60, 190)
        pts = [P(rx + math.sin(j * 0.9 + i) * 6, SURF + 60 + j * rl / 6) for j in range(7)]
        o.line(pts, fill=(150, 120, 86, 230), width=3 * ss, joint="curve")
    # soil / roots mat (most of it below the waterline — it floats)
    mat = [P(x0, SURF - 20), P(x0 + 40, SURF + 70), P(x1 - 40, SURF + 75), P(x1, SURF - 20)]
    o.polygon(mat, fill=SOIL + (255,))
    for i in range(60):
        xx = rng.uniform(x0 + 20, x1 - 20); yy = rng.uniform(SURF, SURF + 60)
        o.line([P(xx, yy), P(xx + rng.uniform(-20, 20), yy + rng.uniform(-6, 6))], fill=(80, 58, 40, 255), width=2 * ss)
    # grass layer on top
    o.polygon([P(x0, SURF - 20), P(x0 + 10, SURF - 48), P(x1 - 10, SURF - 48), P(x1, SURF - 20)], fill=GRASS + (255,))
    for i in range(140):
        gx = x0 + 10 + i * (x1 - x0 - 20) / 140
        sway = math.sin(t * 2.5 + i * 0.7) * 6
        o.line([P(gx, SURF - 46), P(gx + sway, SURF - 46 - rng.uniform(25, 70))], fill=(120, 182, 84, 255), width=3 * ss)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    for i in range(10):                              # water shimmer
        yy = top + 6 + i * 3
        xx = (i * 137 + t * 40) % 1100 - 20
        d.line([(xx, yy), (xx + 40, yy)], fill=(220, 245, 255, 140), width=2)
    # labels with leader lines
    for txt, (lx, ly), (tx, ty), tt in (("Ghaas", (700, SURF - 80), (870, SURF - 220), s3 + 0.6),
                                        ("Mitti + jadein", (360, SURF + 40), (300, SURF + 260), s3 + 1.2),
                                        ("Paani", (800, SURF + 300), (820, SURF + 470), s3 + 1.8)):
        a = ramp(t, tt, tt + 0.3)
        if a > 0:
            p0, p1 = A(lx, ly + bob), A(tx, ty)
            d.line([p0, p1], fill=(255, 255, 255, int(230 * a)), width=4)
            d.ellipse((p0[0] - 7, p0[1] - 7, p0[0] + 7, p0[1] + 7), fill=(255, 255, 255, int(255 * a)))
            put(img, pill_sprite(txt, 34, mk.WHITE, mk.NAVY), p1[0], p1[1], a, pop(t, tt, 0.3, 0.3))
    a = ramp(t, s3 + 2.3, s3 + 2.7)
    if a > 0:
        put(img, rich_sprite("{y}TAIRTA HAI!", 64, 900, 8), W / 2, A(540, SURF - 330)[1], a, pop(t, s3 + 2.3, 0.35, 0.3))
    img.alpha_composite(mk.vertical_shade())
    return img


# ── MAP ─────────────────────────────────────────────────────────────────
LOKTAK = (93.82, 24.53)
LOKTAK_POLY = mk.Polygon([(LOKTAK[0] + 0.11 * math.cos(a) * (1 + 0.15 * math.sin(3 * a)), LOKTAK[1] + 0.13 * math.sin(a) * (1 + 0.1 * math.cos(2 * a)))
                          for a in np.linspace(0, 2 * math.pi, 40)]) if hasattr(mk, "Polygon") else None
PARKS = {"corbett": (78.8, 29.55), "hemis": (77.4, 33.95), "gir": (70.8, 21.15), "kaziranga": (93.4, 26.65)}
LEVELS = [mk.Level("W", 40, 120, -10, 55, 14), mk.Level("A", 62, 100, 4, 40, 60), mk.Level("B", 90, 97, 21, 28.5, 320)]
HL = {"India": (mk.BYNAME["India"], (255, 214, 150), 0.22)}
_ready = False
BADGE_OFF = {"hemis": (0, -340), "gir": (290, 200), "kaziranga": (-60, -250)}


def setup():
    global _ready
    if not _ready:
        mk.build_levels(LEVELS, HL, OUT + "cache"); _ready = True


def map_cam(t):
    if t < s3:
        cx, cy, vw = mk.camera([(s2 - 0.2, 80, 23, 30), (s2 + 0.3, 82, 24, 27), (s2 + 2.4, LOKTAK[0], LOKTAK[1], 2.6), (s3, LOKTAK[0], LOKTAK[1], 2.4)], t)
    else:
        cx, cy, vw = mk.camera([(s5 - 0.2, 84, 25, 26), (s5 + 1.1, *PARKS["corbett"], 7.5), (s6 - 0.2, *PARKS["corbett"], 7.0),
                                (s6 + 1.0, *PARKS["hemis"], 7.5), (s7 - 0.2, *PARKS["hemis"], 7.0),
                                (s7 + 1.0, 82.5, 24, 33), (DUR, 82.5, 24, 32)], t)
    return cx, cy + 0.12 * vw * H / W, vw


def map_scene(t):
    cam = map_cam(t)
    img = mk.map_frame(LEVELS, cam, {"India": 0.85})
    d = ImageDraw.Draw(img)
    pts = [to_screen(x, y, cam) for x, y in LOKTAK_POLY.exterior.coords]
    d.polygon(pts, fill=(46, 140, 200, 255), outline=(255, 255, 255, 200))
    img.alpha_composite(mk.vertical_shade())
    if t < s3:
        a = ramp(t, s2 + 1.6, s2 + 1.9)
        if a > 0:
            x, y = to_screen(*LOKTAK, cam)
            mk.put_pin(img, x, y - 20, a, mk.RED, t, s2 + 1.6)
            put(img, pill_sprite("Keibul Lamjao NP", 36, mk.WHITE, mk.NAVY), x, y + 70, a, pop(t, s2 + 1.8))
            put(img, rich_sprite("{c}Loktak Lake", 32, 850, 6), x, y + 140, a)
            put(img, rich_sprite("MANIPUR", 34, 800, 6, spacing=6), x - 230, y - 160, a * 0.9)
        put(img, rich_sprite("INDIA", 44, 800, 6, spacing=8), *to_screen(79, 22.5, cam), vis(t, s2, s3, 0.3, 0.3) * (1 - ramp(t, s2 + 1.2, s2 + 1.8)))
        return img
    # park tour
    def park(key, name, state, animal, t0, col=mk.RED):
        a = ramp(t, t0, t0 + 0.3)
        if a <= 0:
            return
        x, y = to_screen(*PARKS[key], cam)
        mk.put_pin(img, x, y, a, col, t, t0)
        lo, hi = (W - mk.SAFE_W) / 2, (W + mk.SAFE_W) / 2      # keep labels inside the phone safe area
        cl = lambda sp: min(max(x, lo + sp.width / 2), hi - sp.width / 2)
        sp = pill_sprite(name, 34, mk.WHITE, mk.NAVY); put(img, sp, cl(sp), y + 56, a, pop(t, t0 + 0.1))
        sec = 1 - ramp(t, s7 + 0.2, s7 + 0.5) if key in ("corbett", "hemis") else 1   # declutter the wide view
        sp = rich_sprite("{w}" + state, 28, 800, 5); put(img, sp, cl(sp), y + 112, a * 0.95 * sec)
        if animal:
            sp = pill_sprite(animal, 28, mk.YELLOW, mk.NAVY)
            put(img, sp, cl(sp), y + 162, ramp(t, t0 + 0.5, t0 + 0.8) * sec, pop(t, t0 + 0.5))
        if key in BADGES:
            sp = badge_sprite(*BADGES[key])
            ba = ramp(t, t0 + 0.4, t0 + 0.7) * (1 - ramp(t, s7 + 0.2, s7 + 0.5) if key == "hemis" else 1)
            put(img, sp, cl(sp) if key != "gir" else x + BADGE_OFF[key][0], y + BADGE_OFF[key][1], ba, pop(t, t0 + 0.4, 0.35, 0.25))
    park("corbett", "Jim Corbett", "Uttarakhand", None, s5 + 0.9)
    a = ramp(t, s5 + 1.3, s5 + 1.6)
    if a > 0 and t < s7 + 0.3:
        x, y = to_screen(*PARKS["corbett"], cam)
        put(img, pill_sprite("1936", 46), x, y - 120, a * (1 - ramp(t, s6, s6 + 0.3)), pop(t, s5 + 1.3, 0.35, 0.3))
    park("hemis", "Hemis", "Ladakh", "Snow Leopard", s6 + 0.8)
    a = ramp(t, s6 + 1.1, s6 + 1.4) * (1 - ramp(t, s7 + 0.2, s7 + 0.5))
    if a > 0:
        x, y = to_screen(*PARKS["hemis"], cam)
        put(img, count_pill(3350, lambda v: f"{int(round(v)):,} sq km", t, s6 + 1.1, 1.0, 44), x, y - 120, a)
    park("gir", "Gir", "Gujarat", "Asiatic Lion", s7 + 0.9, mk.ORANGE)
    park("kaziranga", "Kaziranga", "Assam", "One-horned Rhino", s7 + 2.4, mk.ORANGE)
    put(img, rich_sprite("Source: MoEF Protected Area Database", 24, 600, 4), W / 2, 1830, vis(t, s5, s8, 0.3, 0.2) * 0.8)
    put(img, rich_sprite(BADGE_CREDIT, 20, 600, 4), W / 2, 1765, vis(t, s6 + 1.2, s8, 0.3, 0.2) * 0.8)
    return img


def scene_img(name, t):
    return {"lake": lake_scene, "map": map_scene, "section": section_scene, "sangai": sangai_scene}[name](t)


def frame(t):
    setup()
    img = mk.scene_frame(SCENES, t, scene_img, WH)
    k = vis(t, 0.05, s2 - 0.1, 0.15, 0.2)
    if k > 0:
        sp = rich_sprite("Duniya ka {y}EKMATRA", 66)
        put(img, sp, W / 2, 330, k, pop(t, 0.05, 0.3) * mk.fit(sp))
        sp = rich_sprite("{c}TAIRTA HUA{/} National Park", 70, 900, 9)
        put(img, sp, W / 2, 440, k * ramp(t, 0.9, 1.1), pop(t, 0.9, 0.35, 0.3) * mk.fit(sp))
        sp = rich_sprite("...India mein hai!", 60)
        put(img, sp, W / 2, 550, k * ramp(t, 2.6, 2.8), pop(t, 2.6, 0.3))
    mk.caption(img, t, "{o}KEIBUL LAMJAO{/} NP|Loktak Lake, Manipur", s2, s3 - 0.05)
    mk.caption(img, t, "{g}Phumdi{/} = ghaas aur mitti|ke tairte tapu", s3, s4 - 0.05)
    mk.caption(img, t, "{o}Sangai{/} hiran|Manipur ka {y}State Animal", s4, s5 - 0.05, y=1500)   # low: deer's head is at the top
    mk.caption(img, t, "Pehla National Park|{y}Jim Corbett{/} · 1936", s5, s6 - 0.05)
    mk.caption(img, t, "Sabse bada: {y}Hemis{/}|Ladakh · 3,350 sq km", s6, s7 - 0.05)
    mk.caption(img, t, "Asiatic sher: sirf {o}Gir{/}|Gainda: {o}Kaziranga", s7, s8 - 0.05)
    mk.quiz_overlay(img, t, s8, s9, "India ka pehla National Park 1936", "mein kis naam se shuru hua?",
                    ("Hailey National Park", "Ramganga National Park", "Kanha National Park", "Ranthambore National Park"))
    ke = ramp(t, s9 - 0.2, s9 + 0.25)
    if ke > 0:
        put(img, mk.end_card("Facts: MoEF Protected Area Database · Map: Natural Earth (official Indian boundary)"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "national_parks.mp4")
