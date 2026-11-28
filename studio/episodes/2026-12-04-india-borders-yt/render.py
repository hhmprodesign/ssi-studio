"""India's land borders — FULL YouTube video, 16:9 (1920×1080).  Long cut of the 2026-11-30 Short.
One continuous map: hook (as in the Short) → total + all seven borders → each neighbour from longest to shortest
(camera flies to it, border draws as a neon tube, its states fill in with name chips, guard force pill) → exam-trap
recap → exam question with 5-second timer and answer (Sikkim lights up with its three borders) → subscribe card.
Right side: a leaderboard that fills in rank by rank. Map = Natural Earth India point of view (official boundary);
J&K and Ladakh get labels only (no state fills).  Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
os.environ["STUDIO_ASPECT"] = "16:9"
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

assert (W, H) == (1920, 1080)
OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: a for i, (a, b) in T.items()}; E = {i: b for i, (a, b) in T.items()}
DUR = round(E[28] + 3.0, 2)
DEEP = (6, 18, 46)
VIOLET = (170, 120, 255); TEAL = (40, 200, 170)

LEN = {"Bangladesh": 4096.7, "China": 3488, "Pakistan": 3323, "Nepal": 1751, "Myanmar": 1643, "Bhutan": 699, "Afghanistan": 106}
COL = {"Bangladesh": GREEN, "China": RED, "Pakistan": TEAL, "Nepal": VIOLET, "Myanmar": YELLOW, "Bhutan": ORANGE, "Afghanistan": CYAN}
ORDER = ["Bangladesh", "China", "Pakistan", "Nepal", "Myanmar", "Bhutan", "Afghanistan"]
HINDI = {"Bangladesh": "BANGLADESH", "China": "CHINA", "Pakistan": "PAKISTAN", "Nepal": "NEPAL", "Myanmar": "MYANMAR",
         "Bhutan": "BHUTAN", "Afghanistan": "AFGHANISTAN"}
# MHA lists. Ladakh / J&K: label only (Natural Earth state shapes there are not the official boundary).
STATES = {"Bangladesh": ["West Bengal", "Assam", "Meghalaya", "Tripura", "Mizoram"],
          "China": ["Ladakh", "Himachal Pradesh", "Uttarakhand", "Sikkim", "Arunachal Pradesh"],
          "Pakistan": ["Gujarat", "Rajasthan", "Punjab", "Jammu and Kashmir", "Ladakh"],
          "Nepal": ["Uttarakhand", "Uttar Pradesh", "Bihar", "West Bengal", "Sikkim"],
          "Myanmar": ["Arunachal Pradesh", "Nagaland", "Manipur", "Mizoram"],
          "Bhutan": ["Sikkim", "West Bengal", "Assam", "Arunachal Pradesh"],
          "Afghanistan": ["Ladakh"]}
LABEL_ONLY = {"Ladakh", "Jammu and Kashmir"}
SHORT = {"Himachal Pradesh": "Himachal", "Arunachal Pradesh": "Arunachal", "Uttar Pradesh": "UP", "Jammu and Kashmir": "J&K"}
# where the label sits for label-only regions (lon, lat) — inside the Indian-administered area
LABEL_AT = {"Ladakh": (77.6, 34.2), "Jammu and Kashmir": (75.0, 33.4)}
GUARD = {"Bangladesh": "Guard: BSF", "China": "Guard: ITBP", "Pakistan": "International Border: BSF", "Nepal": "Guard: SSB",
         "Myanmar": "Guard: Assam Rifles", "Bhutan": "Guard: SSB", "Afghanistan": "Ladakh (UT) · MHA"}
SCOL = [(255, 150, 60), (120, 200, 255), (190, 140, 255), (255, 120, 160), (120, 230, 150)]

# per country: (title line, details line, region centre lon, lat, view width in degrees)
SCN = {"Bangladesh": (10, 11, 90.0, 24.9, 16), "China": (13, 14, 86.0, 31.0, 34), "Pakistan": (15, 16, 74.5, 29.8, 30),
       "Nepal": (17, 18, 84.2, 27.9, 15), "Myanmar": (19, 20, 94.8, 24.6, 15), "Bhutan": (21, 22, 90.4, 27.2, 9.5),
       "Afghanistan": (23, 24, 74.4, 36.9, 6.5)}
LAST = {"Bangladesh": 12, "China": 14, "Pakistan": 16, "Nepal": 18, "Myanmar": 20, "Bhutan": 22, "Afghanistan": 24}
AF_NO, AF_YES = 1.7, 2.65         # line 23 (Parvati): "…बॉर्डर?" | "भूटान नहीं," | "अफ़ग़ानिस्तान!" — from the clip's pauses
MAP_CX = 660                       # centre of the map area (the leaderboard takes the right ~600 px)
OVER = (82.5, 22.8, 64)            # whole India


def shifted(lon, lat, vw, panel=True):
    return (lon + (W / 2 - MAP_CX) / W * vw if panel else lon, lat, vw)


LEVELS = [mk.Level("W", 50, 132, -4, 50, 32), mk.Level("M", 62, 112, 14, 42, 120),
          mk.Level("E", 83, 100, 20, 31.5, 250), mk.Level("N", 69, 83, 30.5, 39.5, 230)]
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
    want = {s for v in STATES.values() for s in v} - LABEL_ONLY
    r = shapefile.Reader(os.path.join(HERE, "..", "..", ".cache", "naturalearth", "ne_10m_admin_1_states_provinces"))
    names = [f[0] for f in r.fields[1:]]
    ia, inn = names.index("adm0_a3"), names.index("name")
    for sr in r.iterShapeRecords():
        if sr.record[ia] == "IND" and sr.record[inn] in want:
            STATE_GEO[sr.record[inn]] = shape(sr.shape.__geo_interface__).simplify(0.01)
    mk.build_levels(LEVELS, {}, OUT + "cache")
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


def spts(lonlat, cam, ss=1):
    """(lon, lat) → screen. mk.screen_pts wants Mercator Y, so convert latitude first."""
    return mk.screen_pts([(x, mk.merc(y)) for x, y in lonlat], cam, ss)


def poly_rings(geom):
    gs = geom.geoms if hasattr(geom, "geoms") else [geom]
    return [list(g.exterior.coords) for g in gs if g.area > 0.002]


# ── camera ──────────────────────────────────────────────────────────────
def cam_keys():
    k = [(-0.5, *OVER), (S[7] - 0.6, *OVER), (S[7] + 0.6, *shifted(*OVER)), (S[10] - 1.1, *shifted(*OVER))]
    for n in ORDER:
        a, b, lon, lat, vw = SCN[n]
        k += [(S[a] - 0.1, *shifted(lon, lat, vw)), (E[LAST[n]] + 0.15, *shifted(lon, lat, vw * 0.92))]
    k += [(S[25] + 0.8, *shifted(*OVER)), (S[26] - 0.2, *shifted(*OVER)),
          (S[26] + 0.8, *shifted(87.5, 26.5, 22)), (S[27] - 0.1, *shifted(87.5, 26.5, 21)),
          (S[27] + 0.8, *shifted(88.5, 27.6, 7.5)), (DUR + 1, *shifted(88.5, 27.6, 7.0))]
    return k


KEYS = None


def cam_at(t):
    global KEYS
    if KEYS is None:
        KEYS = cam_keys()
    cx, cy, vw = mk.camera(KEYS, t)
    for t0, amt in ((S[6], 0.07),) + tuple((S[SCN[n][0]] + 0.5, 0.04) for n in ORDER):
        q = (t - t0) / 0.5
        if 0 < q < 1:
            vw *= 1 - amt * math.sin(math.pi * q) * (1 - q)
    return (cx, cy, vw)


# ── map with raised India ───────────────────────────────────────────────
def base_map(t, cam, fills=()):
    img = mk.map_frame(LEVELS, cam, {})
    land = img.copy()
    img.alpha_composite(Image.new("RGBA", (W, H), DEEP + (95,)))
    mask = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mask)
    for ring in poly_rings(mk.BYNAME["India"]):
        pts = spts(ring, cam, 1)
        if len(pts) > 2:
            md.polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.7))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(mask.point(lambda v: int(v * 0.75)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (10, 16))
    land.putalpha(mask)
    img.alpha_composite(land)
    tint = Image.new("RGBA", (W, H), (255, 196, 110, 0)); tint.putalpha(mask.point(lambda v: int(v * 0.22)))
    img.alpha_composite(tint)
    edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.2))
    rim = Image.new("RGBA", (W, H), (255, 236, 200, 0)); rim.putalpha(edge.point(lambda v: min(255, v * 3)))
    img.alpha_composite(rim)
    if fills:
        ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for geom, col, a in fills:
            for ring in poly_rings(geom):
                pts = spts(ring, cam, 2)
                if len(pts) > 2:
                    d.polygon(pts, fill=col + (int(165 * a),), outline=WHITE + (int(230 * a),), width=4)
        img.alpha_composite(ov.resize((W, H), Image.BILINEAR))
    return img


def neon(img, cam, n, t, col, fr=1.0, a=1.0, width=6, pulses=False):
    """Border as a neon tube (glow drawn at half size for speed) with optional running light pulses."""
    if a <= 0 or fr <= 0:
        return
    gl = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(core)
    all_pts = []
    for ln in BORDER[n]:
        pts = spts(path_frac(ln, fr), cam, 1)
        if len(pts) < 2:
            continue
        all_pts.append(pts)
        dg.line([(x / 2, y / 2) for x, y in pts], fill=col + (int(210 * a),), width=width * 2, joint="curve")
        dc.line(pts, fill=col + (int(255 * a),), width=width, joint="curve")
        dc.line(pts, fill=(255, 255, 255, int(230 * a)), width=max(2, width // 3), joint="curve")
    glow = gl.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
    img.alpha_composite(glow); img.alpha_composite(glow)
    img.alpha_composite(core)
    if pulses and all_pts:
        pl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
        for pts in all_pts:
            P = np.array(pts)
            segl = np.hypot(*np.diff(P, axis=0).T); cum = np.concatenate([[0], np.cumsum(segl)]); L = cum[-1]
            if L < 30:
                continue
            for k in range(3):
                pos = ((t * 300 + k * L / 3) % L)
                i = max(0, min(np.searchsorted(cum, pos) - 1, len(segl) - 1))
                q = (pos - cum[i]) / max(segl[i], 1e-6)
                x, y = P[i] + (P[i + 1] - P[i]) * q
                r = width * 1.3
                pd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, int(255 * a)))
        img.alpha_composite(pl.filter(ImageFilter.GaussianBlur(2.5)))


def border_mid(n, cam):
    ln = max(BORDER[n], key=len)
    lo, la = path_frac(ln, 0.5)[-1]
    return mk.to_screen(lo, la, cam)


# ── effects ─────────────────────────────────────────────────────────────
@lru_cache(1)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W * 0.6), (yy - H / 2) / (H * 0.62))
    a = np.clip((r - 0.6) / 0.6, 0, 1) ** 1.6 * 190
    lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (2, 6, 20); lay[..., 3] = a.astype(np.uint8)
    return Image.fromarray(lay, "RGBA")


def flash(img, t, t0, dur=0.35, peak=200):
    q = (t - t0) / dur
    if 0 <= q < 1:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(peak * (1 - q) ** 2))))


def shockwave(img, x, y, t, t0, col, rmax=420, dur=0.8):
    q = (t - t0) / dur
    if not 0 < q < 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for off in (0, 0.18):
        qq = q - off
        if qq > 0:
            r = 30 + rmax * ease_out(qq)
            d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(230 * (1 - qq)),), width=int(12 * (1 - qq)) + 2)
    img.alpha_composite(lay)


def radar(img, x, y, t, col, period=1.0, rmax=140):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(3):
        q = ((t / period) + k / 3) % 1
        r = 20 + rmax * q
        d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(220 * (1 - q)),), width=5)
    img.alpha_composite(lay)


def confetti(img, x, y, t, t0, cols, n=80, seed=8):
    q = t - t0
    if not 0 < q < 1.6:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        ang = rng.uniform(-math.pi, 0); v = rng.uniform(300, 900)
        px = x + math.cos(ang) * v * q; py = y + math.sin(ang) * v * q + 900 * q * q
        s = rng.uniform(6, 12); rot = q * rng.uniform(4, 10)
        pts = [(px + s * math.cos(rot + k * math.pi / 2), py + s * 0.5 * math.sin(rot + k * math.pi / 2)) for k in range(4)]
        d.polygon(pts, fill=cols[i % len(cols)] + (int(255 * max(0, 1 - q / 1.6)),))
    img.alpha_composite(lay)


@lru_cache(4)
def cross_sprite(col=RED, s=130):
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = s // 4
    d.line((w, w, 2 * s - w, 2 * s - w), fill=col + (255,), width=w)
    d.line((2 * s - w, w, w, 2 * s - w), fill=col + (255,), width=w)
    g = im.filter(ImageFilter.GaussianBlur(10)); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(g); out.alpha_composite(im)
    return out.resize((s, s), Image.LANCZOS)


@lru_cache(4)
def stamp_sprite(txt, col, w=560):
    s = Image.new("RGBA", (w, 210), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, 198), 34, outline=col + (255,), width=14, fill=(20, 8, 8, 120))
    f = mk.MONT(120, 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, 105), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(80, 0, 0))
    return s.rotate(-8, expand=True, resample=Image.BICUBIC)


def big(img, markup, size, x, y, k=1.0, sc=1.0, stroke=12):
    sp = rich_sprite(markup, size, 950, stroke)
    maxw = 1500 if x == W / 2 else 1180           # centred: clear of the logo · map area: clear of the leaderboard
    put(img, sp, x, y, k, sc * min(1.0, maxw / max(1, sp.width - 60)))


def pill_at(img, text, size, bg, x, y, k, sc=1.0, xmax=1250):
    sp = pill_sprite(text, size, bg, NAVY)
    half = sp.width * sc / 2 + 20
    put(img, sp, min(max(x, half), xmax - half), y, k, sc)


# ── leaderboard (right panel) ───────────────────────────────────────────
PX0, PY0, PW, RH = 1320, 150, 560, 96


def reveal_t(n):
    return S[SCN[n][0]] + (AF_YES if n == "Afghanistan" else 0.15)


@lru_cache(1)
def panel_bg():
    p = Image.new("RGBA", (PW + 40, 7 * RH + 150), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rounded_rectangle((20, 20, PW + 20, 7 * RH + 130), 30, fill=(8, 18, 48, 215), outline=(120, 160, 230, 120), width=3)
    d.text((PW / 2 + 20, 66), "INDIA KE 7 PADOSI · LAND BORDER", font=mk.MONT(28, 900), anchor="mm", fill=YELLOW)
    return p


def panel(img, t, k, highlight=None):
    if k <= 0:
        return
    slide = (1 - ease_out(k)) * 120
    put(img, panel_bg(), PX0 + PW / 2 + slide, PY0 + (7 * RH + 150) / 2 - 20, k)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, n in enumerate(ORDER):
        y = PY0 + 110 + i * RH + slide * 0
        x = PX0 + 40 + slide
        on = t >= reveal_t(n)
        q = ease_out((t - reveal_t(n)) / 0.8) if on else 0
        col = COL[n] if on else (70, 85, 120)
        hi = highlight == n
        if hi:
            d.rounded_rectangle((x - 18, y - 6, x + PW - 42, y + RH - 14), 22, fill=col + (55,), outline=col + (255,), width=4)
        d.ellipse((x, y + 10, x + 58, y + 68), fill=col + (int(255 * k),))
        d.text((x + 29, y + 39), str(i + 1), font=mk.MONT(32, 900), anchor="mm", fill=NAVY + (int(255 * k),))
        d.text((x + 80, y + 22), HINDI[n] if on else "? ? ?", font=mk.MONT(30, 900), anchor="lm",
               fill=(255, 255, 255, int(255 * k)) if on else (150, 165, 200, int(255 * k)))
        bw = 300 * LEN[n] / LEN["Bangladesh"] * q
        d.rounded_rectangle((x + 80, y + 48, x + 80 + 300, y + 66), 9, fill=(40, 55, 90, int(200 * k)))
        if bw > 2:
            d.rounded_rectangle((x + 80, y + 48, x + 80 + max(18, bw), y + 66), 9, fill=col + (int(255 * k),))
        if on:
            d.text((x + PW - 60, y + 57), f"{fmt(LEN[n])} km" if q >= 0.999 else f"{int(LEN[n] * q):,} km",
                   font=mk.MONT(28, 850), anchor="rm", fill=(255, 255, 255, int(255 * k)))
    img.alpha_composite(lay)


# ── scene pieces ────────────────────────────────────────────────────────
def current_country(t):
    cur = None
    for n in ORDER:
        if t >= S[SCN[n][0]] - 0.3:
            cur = n
    return cur if cur and t < S[25] - 0.2 else None


def state_fills(t):
    out = []
    n = current_country(t)
    if n is None:
        return out
    a, b = SCN[n][0], SCN[n][1]
    sts = [s for s in STATES[n] if s not in LABEL_ONLY]
    step = max(0.35, (E[b] - S[b] - 1.0) / max(1, len(STATES[n])))
    for i, s in enumerate(STATES[n]):
        t0 = S[b] + 0.1 + STATES[n].index(s) * step
        if s in sts and t > t0:
            k = ramp(t, t0, t0 + 0.3)
            if n == "Bangladesh" and s == "West Bengal" and t > S[12]:
                k = 1.0 + 0.0
            out.append((STATE_GEO[s], SCOL[i % len(SCOL)], k))
    return out


def chips(img, t, cam):
    n = current_country(t)
    if n is None:
        return
    b = SCN[n][1]
    step = max(0.35, (E[b] - S[b] - 1.0) / max(1, len(STATES[n])))
    for i, s in enumerate(STATES[n]):
        t0 = S[b] + 0.1 + i * step
        if t <= t0:
            continue
        if s in LABEL_ONLY:
            lon, lat = LABEL_AT[s]
        else:
            c = STATE_GEO[s].representative_point(); lon, lat = c.x, c.y
        x, y = mk.to_screen(lon, lat, cam)
        if not (-100 < x < 1300 and -50 < y < H + 50):
            continue
        name = SHORT.get(s, s)
        extra = ""
        if n == "Bangladesh" and s == "West Bengal" and t > S[12]:
            extra = " 2,216.7 km"
        sc = pop(t, t0) * ((1.12 + 0.05 * math.sin(t * 7)) if extra else 1)
        pill_at(img, name + extra, 34 if extra else 28, SCOL[i % len(SCOL)], x, y, ramp(t, t0, t0 + 0.2), sc)


def title_card(img, t):
    n = current_country(t)
    if n is None:
        return
    a, b = SCN[n][0], SCN[n][1]
    rank = ORDER.index(n) + 1
    k = ramp(t, S[a] - 0.1, S[a] + 0.15) * (1 - ramp(t, E[LAST[n]] + 0.1, E[LAST[n]] + 0.35))
    if n == "Afghanistan":
        if t < S[a] + AF_YES:          # "Bhutan nahi…"
            big(img, "Sabse {o}CHHOTA{/} border?", 72, MAP_CX, 110, k, pop(t, S[a] - 0.1))
            if t > S[a] + AF_NO:
                put(img, pill_sprite("BHUTAN? NAHI!", 50, RED, WHITE), MAP_CX, 230, ramp(t, S[a] + AF_NO, S[a] + AF_NO + 0.15), pop(t, S[a] + AF_NO))
        else:
            big(img, "#7 {c}AFGHANISTAN!", 88, MAP_CX, 110, k, pop(t, S[a] + AF_YES, 0.4, 0.3))
    else:
        big(img, f"{{y}}#{rank}{{/}} {HINDI[n]}", 92, MAP_CX, 110, k, pop(t, S[a] - 0.1, 0.35, 0.25))
    q = ease_out((t - S[a] - 0.2) / 1.1) if t > S[a] + 0.2 else 0
    if q > 0 and (n != "Afghanistan" or t > S[a] + AF_YES):
        v = LEN[n] * q
        txt = f"{fmt(LEN[n])} km" if q >= 0.999 else f"{int(v):,} km"
        put(img, pill_sprite(txt, 56, COL[n], NAVY), MAP_CX, 215, k, pop(t, S[a] + 0.2))
    tg = S[b] + max(1.2, (E[b] - S[b]) * 0.55)
    if n == "Bangladesh":
        tg = S[12] + 1.6
    if n == "Afghanistan":
        tg = S[b] + 0.1
    if t > tg:
        txt = GUARD[n]
        put(img, pill_sprite(txt, 40, WHITE, NAVY), MAP_CX, H - 110, k * ramp(t, tg, tg + 0.25), pop(t, tg))
    if n == "Nepal" and t > S[b] + (E[b] - S[b]) * 0.42:
        t1 = S[b] + (E[b] - S[b]) * 0.42
        put(img, pill_sprite("OPEN BORDER · visa nahi", 40, YELLOW, NAVY), MAP_CX, H - 190, k * ramp(t, t1, t1 + 0.25), pop(t, t1))


# ── hook (lines 1–6) ────────────────────────────────────────────────────
SUSP0 = E[5] + 0.1


def hook_overlay(img, t, cam):
    Q2, CW_, PW_, NW, BW = S[2], S[3], S[4], S[5], S[6]
    ks = vis(t, SUSP0, BW, 0.15, 0.05)
    if ks > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(120 * ks))))
        put(img, rich_sprite("{y}?", 260, 400, 16), W / 2, H / 2, ks, 1 + 0.06 * max(0, math.sin((t - SUSP0) * 14)))
    for n, t0 in (("China", CW_), ("Pakistan", PW_)):
        if t0 - 0.1 < t < SUSP0 + 0.15:
            x, y = border_mid(n, cam)
            k = ramp(t, t0 - 0.1, t0 + 0.1) * (1 - ramp(t, SUSP0, SUSP0 + 0.15))
            if t > NW - 0.05:
                put(img, cross_sprite(), x, y - 40, k, pop(t, NW - 0.05, 0.3, 0.5))
    if t < BW - 0.05:
        if t < Q2 - 0.05:
            big(img, "Kya aap {y}jaante hain?", 110, W / 2, H / 2, ramp(t, 0, 0.1), pop(t, 0.0, 0.35, 0.35))
        else:
            big(img, "Bharat ka {o}SABSE LAMBA{/} border|kiske saath hai?", 64, W / 2, 150, ramp(t, Q2 - 0.1, Q2 + 0.1), pop(t, Q2 - 0.1))
        if CW_ - 0.05 < t < PW_ - 0.05:
            big(img, "{r}CHINA?", 150, W / 2, H - 200, 1.0, pop(t, CW_, 0.35, 0.35))
        if PW_ - 0.05 < t < NW - 0.05:
            big(img, "{c}PAKISTAN?", 140, W / 2, H - 200, 1.0, pop(t, PW_, 0.35, 0.35))
        if NW - 0.05 < t < SUSP0 + 0.1:
            put(img, stamp_sprite("NAHI!", RED), W / 2, H - 220, 1.0, lerp(2.2, 1.0, ease_out((t - NW + 0.05) / 0.2)))
    elif t < S[7] + 0.2:
        x, y = border_mid("Bangladesh", cam)
        shockwave(img, x, y, t, BW, GREEN, 520)
        confetti(img, x, y - 40, t, BW + 0.05, [GREEN, (255, 255, 255), YELLOW, (40, 160, 90)], 90)
        big(img, "{g}BANGLADESH!", 130, W / 2, 130, 1 - ramp(t, S[7] - 0.2, S[7] + 0.2), pop(t, BW, 0.35, 0.35))
    flash(img, t, BW - 0.02, 0.4, 230)


# ── big picture (lines 7–9) ─────────────────────────────────────────────
def total_overlay(img, t, cam):
    if not S[7] - 0.2 < t < S[10] - 0.1:
        return
    k = ramp(t, S[7] - 0.2, S[7] + 0.2) * (1 - ramp(t, S[10] - 0.4, S[10] - 0.1))
    q = ease_out((t - S[7]) / 1.6)
    v = 15106.7 * q
    txt = "15,106.7 km" if q >= 0.999 else f"{int(v):,} km"
    big(img, "Kul zameeni seema", 56, MAP_CX, 90, k)
    put(img, pill_sprite(txt, 84, YELLOW, NAVY), MAP_CX, 200, k, pop(t, S[7]) * (1 + 0.03 * math.sin(t * 8) if q >= 0.999 else 1))
    if t > S[7] + 2.2:
        put(img, pill_sprite("7 padosi desh", 44, WHITE, NAVY), MAP_CX, 310, k * ramp(t, S[7] + 2.2, S[7] + 2.5), pop(t, S[7] + 2.2))
    if t > S[8] - 0.1:
        kk = k * ramp(t, S[8] - 0.1, S[8] + 0.2)
        put(img, pill_sprite("Border par 16 rajya + 2 UT", 46, ORANGE, NAVY), MAP_CX, H - 120, kk, pop(t, S[8] - 0.1))
    if t > S[9] - 0.1:
        big(img, "{y}#1{/} se {y}#7{/} tak…", 70, MAP_CX, H - 230, k * ramp(t, S[9] - 0.1, S[9] + 0.15), pop(t, S[9] - 0.1))


def total_fills(t):
    """Line 8: every border state lights up quickly (no J&K / Ladakh fills)."""
    if not S[8] - 0.1 < t < S[10] - 0.1:
        return []
    allst = []
    for n in ORDER:
        for s in STATES[n]:
            if s not in LABEL_ONLY and s not in allst:
                allst.append(s)
    out = []
    k_out = 1 - ramp(t, S[10] - 0.5, S[10] - 0.1)
    for i, s in enumerate(allst):
        t0 = S[8] + 0.1 + i * 0.12
        if t > t0:
            out.append((STATE_GEO[s], ORANGE, 0.55 * ramp(t, t0, t0 + 0.2) * k_out))
    return out


# ── recap (line 25) ─────────────────────────────────────────────────────
@lru_cache(2)
def recap_card(kind):
    w, h = 560, 330
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    col = GREEN if kind == "long" else CYAN
    d.rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=(255, 255, 255, 245), outline=col, width=8)
    d.rounded_rectangle((w / 2 - 190, -1, w / 2 + 190, 64), 30, fill=col)
    d.text((w / 2, 32), "SABSE LAMBA" if kind == "long" else "SABSE CHHOTA", font=mk.MONT(34, 900), anchor="mm", fill=NAVY)
    name = "BANGLADESH" if kind == "long" else "AFGHANISTAN"
    f = mk.MONT(48, 900); tw = f.getlength(name)
    d.text((w / 2 - 24, 130), name, font=f, anchor="mm", fill=NAVY)
    tick(d, w / 2 + tw / 2 + 6, 130, 22, (40, 190, 110))
    d.text((w / 2, 190), "4,096.7 km" if kind == "long" else "106 km", font=mk.MONT(38, 800), anchor="mm", fill=(60, 72, 110))
    wrong = ["China", "Pakistan"] if kind == "long" else ["Bhutan (699 km = 2nd)"]
    fw = mk.MONT(34, 850); ws = [fw.getlength(x) + 50 for x in wrong]; x = w / 2 - (sum(ws) + 30 * (len(ws) - 1)) / 2
    for txt, ww in zip(wrong, ws):
        cross(d, x + 14, 262, 13, RED); d.text((x + 40, 262), txt, font=fw, anchor="lm", fill=RED); x += ww + 30
    return c


def tick(d, x, y, r, col):
    d.line([(x - r, y), (x - r * 0.3, y + r * 0.7), (x + r, y - r * 0.8)], fill=col, width=max(4, int(r / 2.5)), joint="curve")


def cross(d, x, y, r, col):
    w = max(4, int(r / 2.2))
    d.line([(x - r, y - r), (x + r, y + r)], fill=col, width=w); d.line([(x - r, y + r), (x + r, y - r)], fill=col, width=w)


def recap_overlay(img, t):
    k = ramp(t, S[25] - 0.1, S[25] + 0.3) * (1 - ramp(t, S[26] - 0.4, S[26] - 0.1))
    if k <= 0:
        return
    img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(130 * k),)))
    put(img, rich_sprite("{r}EXAM TRAP!", 92, 950, 12), MAP_CX, 150, k, pop(t, S[25] - 0.1, 0.4, 0.3))
    put(img, recap_card("long"), MAP_CX - 300, 520, k, pop(t, S[25] + 0.2))
    put(img, recap_card("short"), MAP_CX + 300, 520, k * ramp(t, S[25] + 3.0, S[25] + 3.3), pop(t, S[25] + 3.0))


# ── quiz (lines 26–27) ──────────────────────────────────────────────────
OPTS = ("Arunachal Pradesh", "Sikkim", "Uttarakhand", "West Bengal")
ANS = 1


@lru_cache(4)
def quiz_card(reveal):
    cw, ch = 900, 640
    c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 44, fill=(255, 255, 255, 250))
    d.rounded_rectangle((cw // 2 - 190, 30, cw // 2 + 190, 96), 33, fill=ORANGE)
    d.text((cw // 2, 63), "EXAM QUESTION", font=mk.MONT(34, 900), anchor="mm", fill=WHITE)
    for y, q in ((150, "Kaunsa rajya Nepal, Bhutan aur China"), (205, "— teeno se border share karta hai?")):
        f = mk.MONT(42, 850)
        while f.getlength(q) > cw - 70:
            f = mk.MONT(f.size - 2, 850)
        d.text((cw // 2, y), q, font=f, anchor="mm", fill=NAVY)
    for i, o in enumerate(OPTS):
        y = 265 + i * 88
        good = reveal and i == ANS
        fill = (220, 250, 232) if good else ((242, 244, 248) if reveal else (236, 241, 250))
        d.rounded_rectangle((44, y, cw - 44, y + 72), 36, fill=fill, outline=(40, 190, 110) if good else (205, 215, 235),
                            width=6 if good else 3)
        d.ellipse((56, y + 8, 112, y + 64), fill=(40, 190, 110) if good else ((170, 178, 195) if reveal else NAVY))
        d.text((84, y + 36), "ABCD"[i], font=mk.MONT(34, 900), anchor="mm", fill=WHITE)
        d.text((136, y + 36), o, font=mk.MONT(38, 800), anchor="lm", fill=NAVY if (good or not reveal) else (150, 158, 175))
        if good:
            tick(d, 136 + mk.MONT(38, 800).getlength(o) + 40, y + 36, 18, (40, 190, 110))
    return c


def timer_sprite(frac, n):
    s = 220
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((10, 10, s - 10, s - 10), fill=(255, 255, 255, 245))
    d.arc((22, 22, s - 22, s - 22), -90, -90 + 360 * frac, fill=ORANGE if n > 2 else RED, width=18)
    d.text((s / 2, s / 2), str(n), font=mk.MONT(96, 900), anchor="mm", fill=NAVY)
    return im


def quiz_overlay(img, t, cam):
    a, b = S[26], S[27]
    k = ramp(t, a - 0.1, a + 0.35) * (1 - ramp(t, S[28] - 0.3, S[28]))
    if k <= 0:
        return
    reveal = t >= b - 0.05
    if not reveal:
        img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(110 * k),)))
    cx = 1400
    put(img, quiz_card(reveal), cx, 360 + (1 - k) * 80, k, 0.86 if not reveal else 0.78)
    tq0 = E[26] + 0.1
    if tq0 < t < b - 0.05:
        left = b - 0.05 - t
        n = max(1, math.ceil(left))
        put(img, timer_sprite(left / (b - 0.05 - tq0), n), cx, 900, 1.0, pop(t, tq0 + (b - 0.05 - tq0) - n, 0.25, 0.15))
        put(img, rich_sprite("Aapka jawab?", 44, 850, 6), cx - 300, 900, ramp(t, tq0, tq0 + 0.3))
        put(img, pill_sprite("Comment your answer!", 40, YELLOW, NAVY), cx, 760, ramp(t, tq0 + 0.3, tq0 + 0.6))
    if reveal:
        put(img, rich_sprite("{g}SIKKIM!", 120, 950, 12), MAP_CX, 130, ramp(t, b - 0.05, b + 0.2), pop(t, b - 0.05, 0.4, 0.3))
        flash(img, t, b - 0.05, 0.3, 150)


def sikkim_fx(img, t, cam):
    b = S[27]
    if t < b - 0.05:
        return
    for n in ("Nepal", "China", "Bhutan"):
        neon(img, cam, n, t, COL[n], 1.0, ramp(t, b, b + 0.4), 6, pulses=True)
    for n, (lon, lat) in (("NEPAL", (87.6, 27.6)), ("CHINA", (88.6, 28.45)), ("BHUTAN", (89.65, 27.35))):
        x, y = mk.to_screen(lon, lat, cam)
        put(img, pill_sprite(n, 34, COL[n.title()], NAVY), x, y, ramp(t, b + 0.6, b + 0.9), pop(t, b + 0.6))


# ── frame ───────────────────────────────────────────────────────────────
def frame(t):
    cam = cam_at(t)
    fills = total_fills(t) + state_fills(t)
    if t >= S[27] - 0.05:
        fills = [(STATE_GEO["Sikkim"], (255, 150, 60), ramp(t, S[27] - 0.05, S[27] + 0.3))]
    img = base_map(t, cam, fills)

    # borders
    if t < S[7]:                                         # hook: roulette, China?, Pakistan?, Bangladesh!
        Q2, CW_, PW_, NW, BW = S[2], S[3], S[4], S[5], S[6]
        if Q2 < t < CW_ - 0.12:
            spin = ORDER[::-1] * 3
            k = int((t - Q2) * lerp(10, 4, (t - Q2) / max(CW_ - Q2, 0.1)))
            neon(img, cam, spin[k % len(spin)], t, (230, 240, 255), 1.0, 0.85, 8)
        for n, t0 in (("China", CW_), ("Pakistan", PW_)):
            if t > t0 - 0.12:
                a = 1.0 if t < NW + 0.2 else lerp(1.0, 0.2, ramp(t, NW + 0.2, NW + 0.5))
                neon(img, cam, n, t, COL[n], ramp(t, t0 - 0.12, t0 + 0.3), a, 8)
        if t > BW - 0.1:
            neon(img, cam, "Bangladesh", t, GREEN, ramp(t, BW - 0.1, BW + 0.35), 1.0, 9)
    elif t < S[10] - 0.1:                                # all seven light up in turn
        for i, n in enumerate(ORDER):
            t0 = S[7] + 0.3 + i * 0.3
            if t > t0:
                neon(img, cam, n, t, COL[n], ramp(t, t0, t0 + 0.5), 0.9, 6)
    elif t < S[25] - 0.2:                                # one neighbour at a time; the earlier ones stay faint
        cur = current_country(t)
        for n in ORDER:
            if n == cur:
                a0 = S[SCN[n][0]]
                neon(img, cam, n, t, COL[n], ramp(t, a0 - 0.1, a0 + 1.0), 1.0, 8, pulses=True)
            elif t > reveal_t(n):
                neon(img, cam, n, t, COL[n], 1.0, 0.35, 4)
    elif t < S[26] - 0.1:                                # recap: all seven
        for n in ORDER:
            neon(img, cam, n, t, COL[n], 1.0, 0.8 if n in ("Bangladesh", "Afghanistan") else 0.3, 6)
    else:
        sikkim_fx(img, t, cam)

    # map labels
    cur = current_country(t)
    if cur:
        x, y = border_mid(cur, cam)
        a0 = S[SCN[cur][0]]
        shockwave(img, x, y, t, a0 + 0.2, COL[cur], 300, 0.7)
        if cur == "Afghanistan":
            if t > a0 + AF_YES:
                radar(img, x, y, t, CYAN)
            bx, by = border_mid("Bhutan", cam)
    chips(img, t, cam)
    if S[7] - 0.1 < t < S[10] - 0.1:                     # name tags on all seven
        for i, n in enumerate(ORDER):
            t0 = S[7] + 0.3 + i * 0.3
            if t > t0:
                x, y = border_mid(n, cam)
                pill_at(img, n, 24, COL[n], x, y + 30, ramp(t, t0, t0 + 0.2) * (1 - ramp(t, S[10] - 0.5, S[10] - 0.1)))

    img.alpha_composite(vignette())
    # overlays
    if t < S[7] + 0.3:
        hook_overlay(img, t, cam)
    total_overlay(img, t, cam)
    title_card(img, t)
    hl = cur if cur else None
    kp = ramp(t, S[7] + 0.3, S[7] + 0.9) * (1 - ramp(t, S[26] - 0.4, S[26] - 0.1))
    panel(img, t, kp, hl)
    recap_overlay(img, t)
    quiz_overlay(img, t, cam)
    ke = ramp(t, S[28] - 0.2, S[28] + 0.25)
    if ke > 0:
        put(img, mk.end_card_wide("Border lengths & states: Ministry of Home Affairs · Map: Natural Earth (India's official view)"),
            W / 2, H / 2 + (1 - ke) * 40, ke)
    else:
        cr = rich_sprite("Source: Ministry of Home Affairs (MHA) · Map: India's official boundary", 20, 650, 4)
        put(img, cr, cr.width / 2 - 10, H - 26, 0.8)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:06.2f}.jpg", quality=86)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "india-borders-yt.mp4")
