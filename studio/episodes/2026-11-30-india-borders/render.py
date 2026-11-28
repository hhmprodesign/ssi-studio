"""India's land borders — longest (Bangladesh) and shortest (Afghanistan).  (v2)
v2 after Harsh's review (24 Nov 2026, 2.5/5): no tilted map (the top looked squeezed), many more effects, hook as a
question — "Kya aap jaante hain… kiske saath? China? Pakistan? Nahi! … Bangladesh!"
Look: flat full-screen map; India raised like a 3D slab (shadow + lit rim), neighbours dimmed; borders as neon
tubes with running light pulses and sparks; flash + punch-in + shockwave on reveals; radar pings; 3D bars with
shine and floor reflection; drifting dust; vignette. Map = Natural Earth India point of view (official boundary).
Scenes:
  hook (1): question → China glows "?" → Pakistan glows "?" → NAHI! (both ✕) → pause → BANGLADESH reveal
  seven (2): "4,096.7 km!" counter, then all 7 borders light up in turn with name tags
  states (3): zoom east — the 5 states fill one by one with their stretch; West Bengal pulses
  bars (4): 3D bars — Bangladesh 1st · China 2nd · Pakistan 3rd
  short (5): "Bhutan nahi" (✕) → zoom north — the 106 km stretch with radar pings (Ladakh UT · MHA)
  bottom2 (6): all 7 bars; the two shortest light up — Afghanistan 106 (1st), Bhutan 699 (2nd)
  quiz (7) · end card (8)
Quiz answer: the total land border (15,106.7 km) — never shown before the quiz card.
Voice: Indic Parler-TTS "parvati". Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
import shapefile
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import shape
from shapely.ops import linemerge
import mapkit as mk
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
HS = {i: T[i][0] for i in range(1, 7)}; HE = {i: T[i][1] for i in range(1, 7)}       # hook beats (lines 1–6)
S = {1: T[1][0]}; E = {1: T[6][1]}
for k in range(2, 9):                                                                 # old line k = new line k+5
    S[k], E[k] = T[k + 5]
DUR = round(E[8] + 1.6, 2)
WH = 0.15
WORDS = json.load(open(os.path.join(HERE, "words.json")))      # word times (from pauses in the clips)
Q2, CHINA_W, PAK_W, NAHI_W, BANGLA_W = HS[2], HS[3], HS[4], HS[5], HS[6]
SEVEN_W = WORDS["seven"]
BHUTAN_NAHI, AFGHAN, MHA = WORDS["bhutan_nahi"], WORDS["afghan"], WORDS["mha"]
SCENES = [("hook", -9, S[2] - WH), ("seven", S[2] - WH, S[3] - WH), ("states", S[3] - WH, S[4] - WH),
          ("bars", S[4] - WH, S[5] - WH), ("short", S[5] - WH, S[6] - WH), ("bottom2", S[6] - WH, DUR + 9)]
DEEP = (6, 18, 46)
VIOLET = (170, 120, 255); TEAL = (40, 200, 170)

LEN = {"Bangladesh": 4096.7, "China": 3488, "Pakistan": 3323, "Nepal": 1751, "Myanmar": 1643, "Bhutan": 699, "Afghanistan": 106}
COL = {"Bangladesh": GREEN, "China": RED, "Pakistan": TEAL, "Nepal": VIOLET, "Myanmar": YELLOW, "Bhutan": ORANGE, "Afghanistan": CYAN}
ORDER = ["Bangladesh", "China", "Pakistan", "Nepal", "Myanmar", "Bhutan", "Afghanistan"]
STATES = [("West Bengal", 2216.7, (255, 150, 60)), ("Tripura", 856, (120, 200, 255)), ("Meghalaya", 443, (190, 140, 255)),
          ("Mizoram", 318, (255, 120, 160)), ("Assam", 263, (120, 230, 150))]

LEVELS = [mk.Level("W", 55, 110, -12, 56, 60), mk.Level("E", 84, 97, 14, 34, 200), mk.Level("N", 69, 81.5, 26, 43, 220)]
_ready = False
BORDER = {}
STATE_GEO = {}


def fmt(v):
    return f"{v:,.1f}" if v % 1 else f"{int(v):,}"


def setup():
    global _ready
    if _ready:
        return
    india = mk.BYNAME["India"]
    for n in ORDER:
        g = india.boundary.intersection(mk.BYNAME[n].buffer(0.02))
        g = linemerge(g) if g.geom_type == "MultiLineString" else g
        lines = list(g.geoms) if hasattr(g, "geoms") else [g]
        BORDER[n] = [list(l.simplify(0.01).coords) for l in lines if l.length > 0.02]
    r = shapefile.Reader(os.path.join(HERE, "..", "..", ".cache", "naturalearth", "ne_10m_admin_1_states_provinces"))
    names = [f[0] for f in r.fields[1:]]
    ia, inn = names.index("adm0_a3"), names.index("name")
    for sr in r.iterShapeRecords():
        if sr.record[ia] == "IND" and sr.record[inn] in [s[0] for s in STATES]:
            STATE_GEO[sr.record[inn]] = shape(sr.shape.__geo_interface__).simplify(0.01)
    mk.build_levels(LEVELS, {"India": (india, (255, 214, 150), 0.0)}, OUT + "cache")
    _ready = True


def path_frac(ln, fr):
    if fr >= 1:
        return ln
    if fr <= 0:
        return ln[:1]
    seg = [math.dist(a, b) for a, b in zip(ln, ln[1:])]
    tot = sum(seg) * fr; out = [ln[0]]
    for (a, b), s in zip(zip(ln, ln[1:]), seg):
        if tot >= s:
            out.append(b); tot -= s
        else:
            q = tot / max(s, 1e-9); out.append((a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)); break
    return out


def poly_rings(geom):
    gs = geom.geoms if hasattr(geom, "geoms") else [geom]
    return [list(g.exterior.coords) for g in gs if g.area > 0.002]


# ── camera with punch-in and shake ──────────────────────────────────────
def cam_at(keys, t, punches=()):
    cx, cy, vw = mk.camera(keys, t)
    for t0, amt in punches:
        q = (t - t0) / 0.5
        if 0 < q < 1:
            vw *= 1 - amt * math.sin(math.pi * q) * (1 - q)
            sh = 0.012 * vw * (1 - q) * math.sin(q * 60)
            cx += sh; cy += sh * 0.6
    return (cx, cy, vw)


# ── map with raised India ───────────────────────────────────────────────
def base_map(t, cam, fills=()):
    img = mk.map_frame(LEVELS, cam, {})
    land = img.copy()
    img.alpha_composite(Image.new("RGBA", (W, H), DEEP + (95,)))                    # dim everything …
    mask = Image.new("L", (W * 2, H * 2), 0); md = ImageDraw.Draw(mask)
    for ring in poly_rings(mk.BYNAME["India"]):
        pts = mk.screen_pts(ring, cam, 2)
        if len(pts) > 2:
            md.polygon(pts, fill=255)
    mask = mask.resize((W, H), Image.LANCZOS)
    # … then lift India out of it: shadow, re-lit land, warm tint, lit rim
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(mask.point(lambda v: int(v * 0.75)))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    img.alpha_composite(sh, (12, 20))
    land.putalpha(mask)
    img.alpha_composite(land)
    tint = Image.new("RGBA", (W, H), (255, 196, 110, 0)); tint.putalpha(mask.point(lambda v: int(v * 0.22)))
    img.alpha_composite(tint)
    edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.5))
    rim = Image.new("RGBA", (W, H), (255, 236, 200, 0)); rim.putalpha(edge.point(lambda v: min(255, v * 3)))
    img.alpha_composite(rim)
    if fills:
        ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for geom, col, a in fills:
            for ring in poly_rings(geom):
                pts = mk.screen_pts(ring, cam, 2)
                if len(pts) > 2:
                    d.polygon(pts, fill=col + (int(175 * a),), outline=WHITE + (int(230 * a),), width=5)
        img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    return img


def neon(img, cam, n, t, col, fr=1.0, a=1.0, width=7, pulses=False, sparks=0):
    """Border as a neon tube: wide glow, bright core, light pulses running along it, sparks."""
    if a <= 0 or fr <= 0:
        return
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    core = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); dc = ImageDraw.Draw(core)
    all_pts = []
    for ln in BORDER[n]:
        pts = mk.screen_pts(path_frac(ln, fr), cam, 2)
        if len(pts) < 2:
            continue
        all_pts.append(pts)
        d.line(pts, fill=col + (int(200 * a),), width=width * 6, joint="curve")
        dc.line(pts, fill=col + (int(255 * a),), width=width * 2, joint="curve")
        dc.line(pts, fill=(255, 255, 255, int(230 * a)), width=max(2, width // 2 * 2), joint="curve")
    glow = lay.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(14))
    breathe = 0.75 + 0.25 * math.sin(t * 5)
    ga = np.asarray(glow).copy(); ga[..., 3] = (ga[..., 3] * breathe).astype(np.uint8); glow = Image.fromarray(ga, "RGBA")
    img.alpha_composite(glow); img.alpha_composite(glow)
    img.alpha_composite(core.resize((W, H), Image.LANCZOS))
    if pulses and all_pts:
        pl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
        for pts in all_pts:
            P = np.array(pts) / 2
            segl = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(segl)]); L = cum[-1]
            if L < 20:
                continue
            for k in range(3):
                pos = ((t * 260 + k * L / 3) % L)
                i = np.searchsorted(cum, pos) - 1; i = max(0, min(i, len(segl) - 1))
                q = (pos - cum[i]) / max(segl[i], 1e-6)
                x, y = P[i] + (P[i + 1] - P[i]) * q
                r = width * 2.2
                pd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * a)))
        img.alpha_composite(pl.filter(ImageFilter.GaussianBlur(3)))
        img.alpha_composite(pl.filter(ImageFilter.GaussianBlur(0.8)))
    if sparks and all_pts:
        rng = np.random.default_rng(len(n))
        sp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sp)
        flat = np.concatenate([np.array(p) / 2 for p in all_pts])
        for i in range(sparks):
            life = rng.uniform(0.5, 1.0); ph = (t / life + rng.uniform(0, 1)) % 1
            x0, y0 = flat[rng.integers(len(flat))]
            ang = rng.uniform(0, 2 * math.pi); sp_ = rng.uniform(30, 120)
            x, y = x0 + math.cos(ang) * sp_ * ph, y0 + math.sin(ang) * sp_ * ph - 40 * ph
            r = 2.5 * (1 - ph) + 0.8
            sd.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * a * (1 - ph)),))
        img.alpha_composite(sp)


def border_mid(n, cam):
    ln = max(BORDER[n], key=len)
    lo, la = path_frac(ln, 0.5)[-1]
    return mk.to_screen(lo, la, cam)


# ── effects ─────────────────────────────────────────────────────────────
@lru_cache(1)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W * 0.62), (yy - H / 2) / (H * 0.6))
    a = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6 * 200
    lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (2, 6, 20); lay[..., 3] = a.astype(np.uint8)
    return Image.fromarray(lay, "RGBA")


def dust(img, t, n=60, seed=5):
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        x = (rng.uniform(0, W) + t * rng.uniform(-14, 14)) % W
        y = (rng.uniform(0, H) - t * rng.uniform(10, 40)) % H
        r = rng.uniform(1, 3); tw = 0.5 + 0.5 * math.sin(t * rng.uniform(1, 3) + i)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 210, int(90 * tw)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))


def flash(img, t, t0, dur=0.35, peak=200):
    q = (t - t0) / dur
    if 0 <= q < 1:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(peak * (1 - q) ** 2))))


def shockwave(img, x, y, t, t0, col, rmax=520, dur=0.8):
    q = (t - t0) / dur
    if not 0 < q < 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for off in (0, 0.18):
        qq = q - off
        if qq <= 0:
            continue
        r = 30 + rmax * ease_out(qq)
        d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(230 * (1 - qq)),), width=int(14 * (1 - qq)) + 2)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))


def radar(img, x, y, t, col, period=1.0, rmax=160):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(3):
        q = ((t / period) + k / 3) % 1
        r = 20 + rmax * q
        d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(220 * (1 - q)),), width=5)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1)))


def confetti(img, x, y, t, t0, cols, n=70, seed=8):
    q = t - t0
    if not 0 < q < 1.6:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        ang = rng.uniform(-math.pi, 0); v = rng.uniform(300, 900)
        px = x + math.cos(ang) * v * q; py = y + math.sin(ang) * v * q + 900 * q * q
        s = rng.uniform(6, 12); rot = q * rng.uniform(4, 10)
        c = cols[i % len(cols)]
        pts = [(px + s * math.cos(rot + k * math.pi / 2), py + s * 0.5 * math.sin(rot + k * math.pi / 2)) for k in range(4)]
        d.polygon(pts, fill=c + (int(255 * max(0, 1 - q / 1.6)),))
    img.alpha_composite(lay)


@lru_cache(4)
def cross_sprite(col=RED, s=150):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = s // 4
    d.line((w, w, 2 * s - w, 2 * s - w), fill=col + (255,), width=w)
    d.line((2 * s - w, w, w, 2 * s - w), fill=col + (255,), width=w)
    g = im.filter(ImageFilter.GaussianBlur(10)); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(g); out.alpha_composite(im)
    return out.resize((s, s), Image.LANCZOS)


@lru_cache(4)
def qmark_sprite(col=YELLOW, s=150):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = mk.MONT(int(s * 1.7), 900)
    d.text((s, s), "?", font=f, anchor="mm", fill=col, stroke_width=10, stroke_fill=(40, 30, 0))
    g = im.filter(ImageFilter.GaussianBlur(14)); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(g); out.alpha_composite(im)
    return out.resize((s, s), Image.LANCZOS)


@lru_cache(4)
def stamp_sprite(txt, col, w=620):
    s = Image.new("RGBA", (w, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, 218), 34, outline=col + (255,), width=14, fill=(20, 8, 8, 120))
    f = mk.MONT(130, 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, 115), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(80, 0, 0))
    return s.rotate(-8, expand=True, resample=Image.BICUBIC)


def pill_at(img, text, size, bg, x, y, k, sc=1.0):
    sp = pill_sprite(text, size, bg, NAVY)
    half = sp.width * sc / 2 + 30
    put(img, sp, min(max(x, half), W - half), y, k, sc)


def shadow_text(img, markup, size, y, k, sc=1.0, width=10):
    sp = rich_sprite(markup, size, 900, width)
    put(img, sp, W / 2, y, k, sc * mk.fit(sp))


def sweep(img, t, t0, dur=1.2):
    """A soft diagonal light band passing over the map once."""
    q = (t - t0) / dur
    if not 0 < q < 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x = lerp(-700, W + 700, ease(q))
    d.polygon([(x - 140, 0), (x + 80, 0), (x - 420, H), (x - 640, H)], fill=(255, 245, 220, 60))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(50)))


def finish(img, t):
    dust(img, t)
    img.alpha_composite(vignette())
    img.alpha_composite(mk.vertical_shade())


# ── 1. hook: six voice beats, each with its own big centre text ───────
SUSP0 = HE[5] + 0.1                     # suspense beat between "NAHI!" and "BANGLADESH!"


def big_center(img, markup, size, t, t0, y=960, k=1.0):
    sp = rich_sprite(markup, size, 980, 14)
    put(img, sp, W / 2, y, k * ramp(t, t0 - 0.05, t0 + 0.08), pop(t, t0 - 0.05, 0.35, 0.35) * mk.fit(sp))


def hook(t):
    cam = cam_at([(-0.3, 82, 26.5, 37), (BANGLA_W - 0.4, 83, 25.5, 31), (S[2], 87.5, 25.0, 22)], t,
                 punches=((CHINA_W, 0.04), (PAK_W, 0.04), (NAHI_W, 0.07), (BANGLA_W, 0.12)))
    img = base_map(t, cam)
    sweep(img, t, 0.2, 1.4)
    if Q2 < t < CHINA_W - 0.12:                     # roulette: borders flash in turn while the question is asked
        spin = ORDER[::-1] * 3
        k = int((t - Q2) * lerp(10, 4, (t - Q2) / max(CHINA_W - Q2, 0.1)))
        neon(img, cam, spin[k % len(spin)], t, (230, 240, 255), 1.0, 0.85, 10)
    for n, t0 in (("China", CHINA_W), ("Pakistan", PAK_W)):
        if t > t0 - 0.12:
            a = 1.0 if t < NAHI_W + 0.2 else lerp(1.0, 0.2, ramp(t, NAHI_W + 0.2, NAHI_W + 0.5))
            neon(img, cam, n, t, COL[n], ramp(t, t0 - 0.12, t0 + 0.3), a, 11)
    if t > BANGLA_W - 0.1:
        neon(img, cam, "Bangladesh", t, GREEN, ramp(t, BANGLA_W - 0.1, BANGLA_W + 0.35), 1.0, 13)
    finish(img, t)
    # suspense: screen darkens, a heartbeat pulse on the whole frame
    ks = vis(t, SUSP0, BANGLA_W, 0.15, 0.05)
    if ks > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(120 * ks))))
        hb = 1 + 0.06 * max(0, math.sin((t - SUSP0) * 14))
        put(img, rich_sprite("{y}?", 300, 400, 16), W / 2, 960, ks, hb)
    for n, t0 in (("China", CHINA_W), ("Pakistan", PAK_W)):
        if t > t0 - 0.1:
            x, y = border_mid(n, cam)
            k = ramp(t, t0 - 0.1, t0 + 0.1) * (1 - ramp(t, SUSP0, SUSP0 + 0.15))
            if t > NAHI_W - 0.05:
                put(img, cross_sprite(), x, y - 40, k, pop(t, NAHI_W - 0.05, 0.3, 0.5))
    # top line: the question stays up until the reveal
    if t < BANGLA_W - 0.05:
        if t < Q2 - 0.05:
            big_center(img, "Kya aap|{y}jaante hain?", 110, t, 0.0, 900)
        else:
            shadow_text(img, "Bharat ka {o}SABSE LAMBA{/} border|kiske saath hai?", 66, 380, ramp(t, Q2 - 0.1, Q2 + 0.1), pop(t, Q2 - 0.1))
        if CHINA_W - 0.05 < t < PAK_W - 0.05:
            big_center(img, "{r}CHINA?", 150, t, CHINA_W, 1180)
        if PAK_W - 0.05 < t < NAHI_W - 0.05:
            big_center(img, "{c}PAKISTAN?", 140, t, PAK_W, 1180)
        if NAHI_W - 0.05 < t < SUSP0 + 0.1:
            put(img, stamp_sprite("NAHI!", RED), W / 2, 1180, 1.0, lerp(2.2, 1.0, ease_out((t - NAHI_W + 0.05) / 0.2)))
    else:
        x, y = border_mid("Bangladesh", cam)
        shockwave(img, x, y, t, BANGLA_W, GREEN, 620)
        confetti(img, x, y - 40, t, BANGLA_W + 0.05, [GREEN, (255, 255, 255), YELLOW, (40, 160, 90)], 90)
        big_center(img, "{g}BANGLADESH!", 130, t, BANGLA_W, 400)
    flash(img, t, BANGLA_W - 0.02, 0.4, 230)
    return img


# ── 2. 4,096.7 km + all seven ───────────────────────────────────────────
def seven(t):
    a = S[2]
    cam = cam_at([(a - 0.3, 87.5, 25.0, 22), (SEVEN_W - 0.2, 87.5, 25.0, 22), (SEVEN_W + 0.9, 83, 26.5, 34), (S[3], 84, 26.5, 33)], t)
    img = base_map(t, cam)
    step = 0.26
    starts = {n: SEVEN_W + 0.1 + i * step for i, n in enumerate(ORDER[::-1])}
    neon(img, cam, "Bangladesh", t, GREEN, 1.0, 1.0, 11, sparks=0)
    for n in ORDER[1:]:
        if t > starts[n]:
            neon(img, cam, n, t, COL[n], ramp(t, starts[n], starts[n] + 0.4), 0.95, 8)
            shockwave(img, *border_mid(n, cam), t, starts[n], COL[n], 120, 0.5)
    finish(img, t)
    for n in ORDER[::-1]:
        if t > starts[n] and n != "Bangladesh":
            x, y = border_mid(n, cam)
            pill_at(img, f"{n} {fmt(LEN[n])} km", 28, COL[n], x, y + 48, ramp(t, starts[n], starts[n] + 0.2), 0.95)
    q = ease_out((t - a) / 1.3)
    v = LEN["Bangladesh"] * q
    txt = f"{fmt(round(v, 1))} km" if q >= 0.999 else f"{int(v):,} km"
    pulse = 1 + 0.04 * math.sin(t * 9) if q >= 0.999 else 1
    put(img, pill_sprite(txt, 96, GREEN, NAVY), W / 2, 420, ramp(t, a, a + 0.15), pop(t, a, 0.3) * pulse)
    if t > SEVEN_W - 0.1:
        shadow_text(img, "{y}7 padosi desh{/} · sabse lamba", 52, 560, ramp(t, SEVEN_W - 0.1, SEVEN_W + 0.1))
    put(img, rich_sprite("Lengths: Ministry of Home Affairs · Map: India's official boundary (Natural Earth, India view)", 21, 700, 4),
        W / 2, 1790, 0.85)
    return img


# ── 3. the five states ──────────────────────────────────────────────────
def states(t):
    a = S[3]
    cam = cam_at([(a - 0.3, 84, 26.5, 33), (a + 0.9, 90.6, 24.0, 9.5), (S[4], 90.8, 24.2, 9.0)], t, punches=((a + 0.9, 0.05),))
    step = (E[3] - a - 2.0) / 5
    t_states = {nm: a + 1.0 + i * step for i, (nm, _, _) in enumerate(STATES)}
    fills = [(STATE_GEO[nm], col, ramp(t, t_states[nm], t_states[nm] + 0.25)) for nm, _, col in STATES if t > t_states[nm]]
    img = base_map(t, cam, fills)
    neon(img, cam, "Bangladesh", t, GREEN, 1.0, 1.0, 8, sparks=0)
    finish(img, t)
    for nm, km, col in STATES:
        t0 = t_states[nm]
        if t > t0:
            c = STATE_GEO[nm].representative_point()
            x, y = mk.to_screen(c.x, c.y, cam)
            big = nm == "West Bengal"
            sc = pop(t, t0) * ((1.1 + 0.06 * math.sin(t * 7)) if big and t > E[3] - 1.4 else 1)
            pill_at(img, f"{nm} {fmt(km)} km", 42 if big else 32, col, x, y + (40 if big else 0), ramp(t, t0, t0 + 0.2), sc)
            shockwave(img, x, y, t, t0, col, 160, 0.6)
    shadow_text(img, "Bangladesh border: {y}5 rajya", 70, 340, ramp(t, a, a + 0.2), pop(t, a))
    if t > E[3] - 1.6:
        shadow_text(img, "Sabse lamba hissa: {o}WEST BENGAL", 56, 450, ramp(t, E[3] - 1.6, E[3] - 1.4), pop(t, E[3] - 1.6))
    put(img, rich_sprite("Source: MHA · state boundaries: Natural Earth", 21, 650, 4), W / 2, 1790, 0.85)
    return img


# ── 3D bars ─────────────────────────────────────────────────────────────
@lru_cache(1)
def backdrop():
    k = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    top, mid = np.array((4, 10, 30), np.float32), np.array((14, 40, 92), np.float32)
    a = top * (1 - k) + mid * k
    img = Image.fromarray(np.repeat(a, W, 1).astype(np.uint8)).convert("RGBA")
    rng = np.random.default_rng(3); d = ImageDraw.Draw(img)
    for _ in range(140):
        x, y = rng.uniform(0, W), rng.uniform(0, 900); r = rng.uniform(0.6, 1.8)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(rng.uniform(60, 180))))
    put(img, mk.radial((80, 160, 255), 620, 1.6), W / 2, 1300, 0.35)
    return img


def bar3d(d, x, base_y, w, h, col, a=1.0):
    if h < 1 or a <= 0:
        return
    dx, dy = w * 0.38, -w * 0.24
    c = np.array(col, float)
    front = tuple(int(v) for v in c * 0.95); side = tuple(int(v) for v in c * 0.62); top = tuple(int(min(255, v * 1.25 + 30)) for v in c)
    X, Y, Wd, Hh, DX, DY = x * 2, base_y * 2, w * 2, h * 2, dx * 2, dy * 2
    d.polygon([(X, Y), (X + Wd, Y), (X + Wd, Y - Hh), (X, Y - Hh)], fill=front + (int(255 * a),))
    d.polygon([(X + Wd, Y), (X + Wd + DX, Y + DY), (X + Wd + DX, Y + DY - Hh), (X + Wd, Y - Hh)], fill=side + (int(255 * a),))
    d.polygon([(X, Y - Hh), (X + Wd, Y - Hh), (X + Wd + DX, Y + DY - Hh), (X + DX, Y + DY - Hh)], fill=top + (int(255 * a),))
    d.line([(X + 6, Y - 6), (X + 6, Y - Hh + 6)], fill=(255, 255, 255, int(90 * a)), width=6)


def draw_bars(img, t, bars_list, base_y=1460, shine_t0=None):
    """bars_list: (x, w, h, col, a). Draws bars, their floor reflection and an optional shine sweep."""
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, w, h, col, a in bars_list:
        bar3d(d, x, base_y, w, h, col, a)
    lay = lay.resize((W, H), Image.LANCZOS)
    refl = lay.crop((0, 2 * base_y - H, W, base_y)).transpose(Image.FLIP_TOP_BOTTOM)
    ra = np.asarray(refl).copy(); fade = np.linspace(0.35, 0, ra.shape[0])[:, None]
    ra[..., 3] = (ra[..., 3] * fade).astype(np.uint8)
    img.alpha_composite(Image.fromarray(ra, "RGBA").filter(ImageFilter.GaussianBlur(3)), (0, base_y))
    img.alpha_composite(lay)
    if shine_t0 is not None:
        q = (t - shine_t0) / 0.8
        if 0 < q < 1:
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
            x = lerp(-300, W + 300, q)
            sd.polygon([(x - 60, 300), (x + 40, 300), (x - 160, base_y), (x - 260, base_y)], fill=(255, 255, 255, 120))
            sh = sh.filter(ImageFilter.GaussianBlur(18))
            m = np.asarray(lay.split()[3])
            sh.putalpha(Image.fromarray(np.minimum(np.asarray(sh.split()[3]), m)))
            img.alpha_composite(sh)


def bars_bg(t):
    img = backdrop().copy()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    off = (t * 30) % 32
    for i in range(14):
        y = 1460 + i * 32 + off * (i / 14)
        d.line((0, y, W, y), fill=(120, 170, 255, 40), width=2)
    for i in range(-8, 9):
        d.line((W / 2 + i * 60, 1460, W / 2 + i * 180, H), fill=(120, 170, 255, 34), width=2)
    img.alpha_composite(lay)
    dust(img, t, 40, 9)
    return img


def bars(t):
    a = S[4]
    img = bars_bg(t)
    items = [("Bangladesh", a + 0.0), ("China", a + 0.3), ("Pakistan", WORDS["teesre"] - 0.1)]
    xs = [150, 450, 750]
    bl = []
    for (n, t0), x in zip(items, xs):
        q = ease_out((t - t0) / 0.8) if t > t0 else 0
        bl.append((x, 190, 880 * LEN[n] / LEN["Bangladesh"] * q, COL[n], ramp(t, t0, t0 + 0.15)))
    draw_bars(img, t, bl, shine_t0=a + 1.2)
    for (n, t0), (x, w, h, col, al) in zip(items, bl):
        if h > 0:
            q = ease_out((t - t0) / 0.8)
            put(img, pill_sprite(f"{fmt(LEN[n])} km" if q >= 0.999 else f"{int(LEN[n] * q):,} km", 38, WHITE, NAVY), x + 115, 1460 - h - 70, al)
            put(img, rich_sprite(n.upper(), 40, 600, 6), x + 110, 1540, al)
            rank = ["1st", "2nd", "3rd"][[i[0] for i in items].index(n)]
            put(img, pill_sprite(rank, 34, COL[n], NAVY), x + 110, 1610, ramp(t, t0 + 0.2, t0 + 0.4), pop(t, t0 + 0.2))
    img.alpha_composite(vignette())
    hl = t > WORDS["teesre"] - 0.1
    shadow_text(img, "{r}2nd CHINA{/}" + (" · {c}3rd PAKISTAN" if hl else ""), 64, 340, ramp(t, a, a + 0.2), pop(t, a))
    put(img, rich_sprite("Source: Ministry of Home Affairs", 21, 650, 4), W / 2, 1790, 0.85)
    return img


# ── 5. shortest ─────────────────────────────────────────────────────────
def short(t):
    a = S[5]
    keys = [(a - 0.3, 84, 26.5, 33), (BHUTAN_NAHI - 0.2, 89.5, 26.0, 13), (AFGHAN - 0.35, 89.5, 26.0, 13),
            (AFGHAN + 0.45, 74.9, 35.0, 9.0), (S[6], 74.8, 35.2, 8.2)]
    cam = cam_at(keys, t, punches=((AFGHAN + 0.45, 0.08),))
    img = base_map(t, cam)
    if t < AFGHAN + 0.2:
        kb = ramp(t, BHUTAN_NAHI - 0.3, BHUTAN_NAHI) * (1 - ramp(t, AFGHAN - 0.1, AFGHAN + 0.2))
        neon(img, cam, "Bhutan", t, ORANGE, 1.0, kb, 7, sparks=0)
    if t > AFGHAN - 0.1:
        neon(img, cam, "Afghanistan", t, CYAN, 1.0, 1.0, 10, sparks=0)
    finish(img, t)
    if BHUTAN_NAHI - 0.3 < t < AFGHAN + 0.2:
        x, y = border_mid("Bhutan", cam)
        kb = ramp(t, BHUTAN_NAHI - 0.3, BHUTAN_NAHI) * (1 - ramp(t, AFGHAN - 0.1, AFGHAN + 0.2))
        pill_at(img, "BHUTAN 699 km", 40, ORANGE, x, y + 80, kb)
        kx = ramp(t, BHUTAN_NAHI + 0.25, BHUTAN_NAHI + 0.45) * kb
        if kx > 0:
            put(img, cross_sprite(), x, y - 80, kx, pop(t, BHUTAN_NAHI + 0.25, 0.3, 0.5))
    if t > AFGHAN + 0.3:
        x, y = border_mid("Afghanistan", cam)
        radar(img, x, y, t, CYAN)
        pill_at(img, "AFGHANISTAN", 42, CYAN, x, y + 110, ramp(t, AFGHAN + 0.3, AFGHAN + 0.5), pop(t, AFGHAN + 0.3))
        km = ramp(t, MHA, MHA + 0.25)
        if km > 0:
            put(img, pill_sprite("sirf 106 km", 70, WHITE, NAVY), W / 2, 1460, km, pop(t, MHA, 0.4, 0.3))
            put(img, pill_sprite("Ladakh (UT) · MHA", 36, YELLOW, NAVY), W / 2, 1570, km)
    if t < AFGHAN - 0.05:
        shadow_text(img, "Sabse CHHOTA border?", 74, 340, ramp(t, a, a + 0.2), pop(t, a))
        if t > BHUTAN_NAHI:
            shadow_text(img, "{o}BHUTAN{/} nahi…", 66, 450, 1.0, pop(t, BHUTAN_NAHI))
    else:
        shadow_text(img, "{c}AFGHANISTAN!", 104, 370, 1.0, pop(t, AFGHAN - 0.05, 0.4, 0.3))
    flash(img, t, AFGHAN - 0.02, 0.3, 150)
    put(img, rich_sprite("Source: MHA (Border Management) · Map: India's official boundary", 21, 650, 4), W / 2, 1790, 0.85)
    return img


# ── 6. bottom two ───────────────────────────────────────────────────────
def bottom2(t):
    a = S[6]
    img = bars_bg(t)
    w = 104; gap = 22; x0 = (W - (7 * w + 6 * gap)) / 2 - 20
    bl = []
    for i, n in enumerate(ORDER):
        t0 = a + 0.05 * i
        q = ease_out((t - t0) / 0.6) if t > t0 else 0
        hi = n in ("Afghanistan", "Bhutan")
        bl.append((x0 + i * (w + gap), w, max(820 * LEN[n] / LEN["Bangladesh"] * q, 6 * q),
                   COL[n] if hi else (90, 110, 150), 1.0 if hi else 0.8))
    draw_bars(img, t, bl, shine_t0=a + 0.8)
    for (x, w_, h, col, al), n in zip(bl, ORDER):
        hi = n in ("Afghanistan", "Bhutan")
        put(img, rich_sprite(n[:3].upper(), 30, 300, 4), x + w / 2 + 10, 1520, ramp(t, a, a + 0.2) * (1 if hi else 0.7))
        if hi:
            put(img, pill_sprite(f"{fmt(LEN[n])} km", 34, COL[n], NAVY), x + w / 2 + 10, 1460 - h - 60, ramp(t, a + 0.5, a + 0.7))
            put(img, pill_sprite("1st" if n == "Afghanistan" else "2nd", 30, WHITE, NAVY), x + w / 2 + 10, 1590, ramp(t, a + 0.8, a + 1.0), pop(t, a + 0.8))
            radar(img, x + w / 2 + 10, 1460 - h, t, COL[n], 1.2, 80)
    img.alpha_composite(vignette())
    shadow_text(img, "{o}BHUTAN 699 km{/}|= 2nd sabse chhota", 64, 360, ramp(t, a, a + 0.2), pop(t, a))
    put(img, rich_sprite("Source: Ministry of Home Affairs", 21, 650, 4), W / 2, 1790, 0.85)
    return img


def render(name, t):
    return {"hook": hook, "seven": seven, "states": states, "bars": bars, "short": short, "bottom2": bottom2}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, render, WH)
    mk.quiz_overlay(img, t, S[7], S[8], "India ki kul zameeni seema", "kitni hai?", ("7,516.6 km", "15,106.7 km", "12,000 km", "4,096.7 km"))
    ke = ramp(t, S[8] - 0.2, S[8] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Lengths: Ministry of Home Affairs · Map: Natural Earth (India's official view)"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "borders.mp4")
