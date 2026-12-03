"""Narmada aur Tapi ULTI disha mein kyun? (Rivers Part 2). One story for both videos. Parvati voice.
Short (9:16): lines 1 2 3 5 7 8 11 12 15 16 19 · YouTube (16:9): lines 1–14, 17, 18.

Looks:
  · satellite map of India (NASA Blue Marble on NOAA ETOPO1 relief) — camera turns + zooms, rivers draw themselves
    with flowing chevrons: four big plateau rivers run EAST (cyan), Narmada + Tapi run WEST (orange)
  · real-elevation 3D terrain (terrain3d.py from the Himalayan rivers remake, height ×4) for the plateau slope,
    the Narmada valley between Vindhya and Satpura, the Tapi to Surat, and Godavari delta vs Narmada estuary
  · realistic Blender/Cycles geology (blender_geo.py): the rift valley forming, and the Himalaya rising while
    the plateau's northern part sinks — labelled "3D illustration"
  · real photos (Wikimedia Commons, CC BY-SA 4.0): Dhuandhar Falls, Marble Rocks, Sardar Sarovar Dam
Quiz answer (B Multai) is never shown or said before line 17 (long only)."""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import scenes as S
from scenes import *          # noqa: F401,F403
import mapkit as mk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "2026-12-02-himalayan-rivers-remake"))
import terrain3d as T3        # noqa: E402
import geo_cams as G          # noqa: E402

FULL_RW, FULL_RH = (1280, 720) if WIDE else (720, 1280)


def t3_size(rw, rh):
    T3.RW, T3.RH = rw, rh
    T3.F = rw / 2 / math.tan(math.radians(31))


t3_size(FULL_RW, FULL_RH)

# ── places (lon, lat) ─────────────────────────────────────────────────
AMARKANTAK = (81.75, 22.67)
MULTAI = (78.25, 21.77)
JABALPUR = (79.95, 23.17)
SURAT = (72.83, 21.17)
BHARUCH = (72.98, 21.70)
SARDAR_SAROVAR = (73.75, 21.83)
VINDHYA_LBL = (79.9, 23.55)
SATPURA_LBL = (79.7, 21.95)


def _course(prefix, source, extra_start=()):
    names = {n for n, _, _ in mk.RIVERS if n and n.startswith(prefix)}
    return mk.river_course(names, source, extra_start=extra_start)


EAST = {
    "godavari": _course("God", (73.53, 19.93)),
    "krishna": _course("Krishna", (73.66, 17.92)),
    "kaveri": _course("Cauvery", (75.55, 12.38)),
    "mahanadi": _course("Mahäna", (81.9, 20.2)),
}
WEST = {
    "narmada": _course("Narmada", AMARKANTAK, extra_start=[AMARKANTAK]),
    "tapi": _course("Tapi", MULTAI, extra_start=[MULTAI]),
}
COURSE = {**EAST, **WEST}
RCOL = {k: CYAN for k in EAST} | {"narmada": ORANGE, "tapi": YELLOW}
GHATS = [(73.55, 21.2), (73.65, 20.0), (73.6, 18.6), (73.75, 17.4), (74.0, 16.0), (74.35, 14.7), (74.9, 13.4),
         (75.55, 12.2), (76.2, 11.1), (76.9, 10.0), (77.25, 8.7)]
PLATEAU = [(72.9, 22.2), (74.5, 24.6), (78.0, 25.0), (82.0, 24.6), (86.5, 23.6), (85.6, 21.5), (83.2, 18.6), (80.6, 16.0),
           (79.8, 13.4), (78.5, 10.6), (77.3, 8.6), (76.4, 10.0), (75.2, 12.6), (74.1, 15.6), (73.4, 18.0), (72.9, 20.0)]

W3 = None


def world():
    global W3
    if W3 is None:
        W3 = T3.World(os.path.join(S.EP_DIR, "out", "cache"))
        for k, pts in COURSE.items():
            W3.add_river(k, pts, RCOL[k], core_w=4, glow_s=6)
    return W3


# ── time helpers ──────────────────────────────────────────────────────
def span_of(line):
    for sc, s0, s1 in S.SCENES:
        if sc["line"] == line:
            return max(s0, 0), min(s1, S.CUT.dur)
    return 0, S.CUT.dur


def tref(ref, s0, s1):
    if isinstance(ref, float):
        return s0 + (s1 - s0) * ref
    return S.T(ref)


def keyed(keys, t, s0, s1, logi=None):
    """keys: [(ref, value tuple or number)] → eased interpolation; refs not in the cut are skipped."""
    ks = sorted([(tt, v) for tt, v in ((tref(r, s0, s1), v) for r, v in keys) if tt is not None], key=lambda kv: kv[0])
    if not ks:
        return keys[0][1]
    if t <= ks[0][0] or len(ks) == 1:
        return ks[0][1]
    if t >= ks[-1][0]:
        return ks[-1][1]
    i = max(j for j in range(len(ks)) if ks[j][0] <= t)
    (ta, a), (tb, b) = ks[i], ks[i + 1]
    q = ease((t - ta) / max(tb - ta, 1e-6))
    if isinstance(a, tuple):
        out = []
        for j, (x, y) in enumerate(zip(a, b)):
            if logi is not None and j == logi:
                out.append(math.exp(lerp(math.log(x), math.log(y), q)))
            else:
                out.append(lerp(x, y, q))
        return tuple(out)
    return lerp(a, b, q)


def lin(keys, t, s0, s1):
    ks = [(tref(r, s0, s1), v) for r, v in keys]
    ks = sorted([(a, v) for a, v in ks if a is not None])
    if not ks:
        return 0.0
    return float(np.interp(t, [a for a, _ in ks], [v for _, v in ks]))


def P(w, t):
    return {"w": w, "t": t}


def pick(v):
    return v["w" if WIDE else "t"] if isinstance(v, dict) else v


# ── cameras / views ───────────────────────────────────────────────────
def look(tlon, tlat, heading, dist, pitch, yoff=3.0):
    w3 = world()
    hz = float(w3.height_at(tlon, tlat))
    hd, p = math.radians(heading), math.radians(pitch)
    back = dist * math.cos(p)
    lat = tlat - back * math.cos(hd) / 110.57
    lon = tlon - back * math.sin(hd) / (111.32 * math.cos(math.radians(tlat)))
    return T3.Cam(lon, lat, hz + dist * math.sin(p), heading, pitch - yoff)


class View:
    def __init__(self, is3d, cam):
        self.is3d, self.cam = is3d, cam

    def pt(self, lon, lat, lift=0.0):
        if self.is3d:
            e = float(world().height_at(lon, lat)) + lift
            p = T3.project(world(), self.cam, lon, lat, e)
            return p[:2] if p else None
        return self.cam.project(lon, lat, lift)

    def pts(self, ll):
        if self.is3d:
            out = []
            for lon, lat in ll:
                p = self.pt(lon, lat, 0.4)
                out.append(p)
            return out
        x, y, ok = self.cam.project_many([p[0] for p in ll], [p[1] for p in ll])
        return [(a, b) if o else None for a, b, o in zip(x, y, ok)]


def river_upto(key, frac):
    pts = COURSE[key]
    seg = np.hypot(*np.diff(np.array(pts), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); cum /= cum[-1]
    frac = min(max(frac, 0.0), 1.0)
    i = int(np.searchsorted(cum, frac))
    out = pts[:i]
    if 0 < i < len(pts):
        q = (frac - cum[i - 1]) / max(cum[i] - cum[i - 1], 1e-9)
        out = out + [(pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * q, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * q)]
    return out, cum


def river_at(key, frac):
    pts = COURSE[key]
    seg = np.hypot(*np.diff(np.array(pts), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); cum /= cum[-1]
    return float(np.interp(frac, cum, [p[0] for p in pts])), float(np.interp(frac, cum, [p[1] for p in pts]))


def chevron(img, p, q, col, a, s=16):
    """small arrow head at p pointing along p→q"""
    if p is None or q is None or a <= 0:
        return
    dx, dy = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dy)
    if n < 1e-3:
        return
    dx, dy = dx / n, dy / n
    tip = (p[0] + dx * s, p[1] + dy * s)
    l = (p[0] - dx * s * 0.6 - dy * s * 0.75, p[1] - dy * s * 0.6 + dx * s * 0.75)
    r = (p[0] - dx * s * 0.6 + dy * s * 0.75, p[1] - dy * s * 0.6 - dx * s * 0.75)
    d = ImageDraw.Draw(img)
    d.polygon([tip, l, (p[0] - dx * s * 0.15, p[1] - dy * s * 0.15), r], fill=(255, 255, 255, int(235 * a)))
    d.line([l, tip, r], fill=col + (int(255 * a),), width=3)


def arrow(img, pa, pb, col, a, width=9, head=34):
    """white line pa→pb with a coloured head at pb"""
    if pa is None or pb is None or a <= 0:
        return
    dx, dy = pb[0] - pa[0], pb[1] - pa[1]; n = math.hypot(dx, dy)
    if n < 1:
        return
    ux, uy = dx / n, dy / n
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    end = (pb[0] - ux * head * 0.8, pb[1] - uy * head * 0.8)
    d.line([pa, end], fill=(255, 255, 255, int(235 * a)), width=width)
    tri = [(pb[0], pb[1]), (end[0] - uy * head * 0.7, end[1] + ux * head * 0.7), (end[0] + uy * head * 0.7, end[1] - ux * head * 0.7)]
    d.polygon(tri, fill=col + (int(255 * a),), outline=(255, 255, 255, int(255 * a)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4))); img.alpha_composite(lay)


def flow_chevrons(img, v, key, prog, t, a, n=5, speed=0.07, s=15):
    if prog <= 0.05 or a <= 0:
        return
    for i in range(n):
        f = ((i / n) + t * speed) % 1.0
        f *= prog
        lift = 0.5 if v.is3d else 0.0
        p = v.pt(*river_at(key, f), lift)
        q = v.pt(*river_at(key, min(1, f + 0.01)), lift)
        if p is None or q is None:
            continue
        fade = min(1.0, (prog - f) / 0.05) * min(1.0, f / 0.04)
        chevron(img, p, q, RCOL[key], a * fade, s)


def draw_river_plane(img, v, key, prog, a, width=7):
    if prog <= 0 or a <= 0:
        return
    pts, _ = river_upto(key, prog)
    if len(pts) < 2:
        return
    sp = [p for p in v.pts(pts) if p is not None]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mk.glow_line(ImageDraw.Draw(lay), sp, RCOL[key], width, a, 1.0)
    img.alpha_composite(lay)
    if prog < 0.995 and len(sp) >= 2:
        put(img, mk.radial((255, 255, 255), 30, 1.6), sp[-1][0], sp[-1][1], a)
        chevron(img, sp[-2], sp[-1], RCOL[key], a, 20)


def label(img, v, txt, lon, lat, a, size=36, col="{w}", lift=6.0, stem=True, dy=0):
    if a <= 0:
        return
    p = v.pt(lon, lat)
    if not p or not (-200 < p[0] < W + 200 and -100 < p[1] < H + 100):
        return
    sp = rich_sprite(col + txt, size, 880, 6, True, 2)
    if v.is3d and stem:
        q = v.pt(lon, lat, lift)
        if q:
            top = q[1] - 26 + dy
            ImageDraw.Draw(img).line([p, (q[0], top)], fill=(255, 255, 255, int(210 * a)), width=3)
            put(img, mk.radial((255, 255, 255), 14, 1.3), p[0], p[1], a)
            put(img, sp, q[0], top - sp.height / 2 + 28, a, mk.fit(sp, 760))
            return
    put(img, sp, p[0], p[1] + dy, a, mk.fit(sp, 760))


def pin(img, v, lon, lat, a, color, t, t0, name=None, dy=-90, size=34):
    p = v.pt(lon, lat)
    if p and a > 0:
        mk.put_pin(img, p[0], p[1], a, color, t, t0)
        if name:
            pill_xy(img, name, size, color, p[0], p[1] + dy, a, 1.0, NAVY if color != NAVY else WHITE)
    return p


def dashed_poly(img, v, ll, col, a, width=4, dash=14, closed=True, fillc=None):
    pts = [p for p in v.pts(list(ll) + ([ll[0]] if closed else [])) if p is not None]
    if len(pts) < 2 or a <= 0:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if fillc:
        d.polygon(pts, fill=fillc + (int(fillc_a(a)),))
    acc = 0.0
    for p, q in zip(pts, pts[1:]):
        n = math.hypot(q[0] - p[0], q[1] - p[1]); k = 0.0
        while k < n:
            seg = min(dash, n - k)
            if int((acc + k) // dash) % 2 == 0:
                a0 = (p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n)
                a1 = (p[0] + (q[0] - p[0]) * (k + seg) / n, p[1] + (q[1] - p[1]) * (k + seg) / n)
                d.line([a0, a1], fill=col + (int(255 * a),), width=width)
            k += seg
        acc += n
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))


def fillc_a(a):
    return 60 * a


# ── terrain backgrounds ───────────────────────────────────────────────
def terra(line, cam3=None, camp=None, w3d=None, rivers=None, ralpha=None, over=None, plane_rivers=True):
    """Full-frame background for one scene. cam3/camp: [(ref, P(w,t) or tuple)] keyframes for the 3D terrain camera
    (tlon, tlat, heading, dist km, pitch) and the flat map camera (lon, lat, heading, dist km, pitch);
    w3d: [(ref, 0..1)] cross-fade weight map → 3D; rivers: [(key, [(ref, progress)])]; over(img, view, t, s0, s1)."""
    def fn(img, t, k, t0):
        s0, s1 = span_of(line)
        w = lin(w3d, t, s0, s1) if w3d else (1.0 if cam3 else 0.0)
        prog = {key: lin(ks, t, s0, s1) for key, ks in (rivers or [])}
        ra = {key: lin(ks, t, s0, s1) for key, ks in (ralpha or [])}
        base = None
        vm = v3 = None
        if w < 0.999:
            pv = keyed([(r, pick(v)) for r, v in camp], t, s0, s1, logi=3)
            pc = T3.PCam(pv[0], pv[1], pv[2], pv[3], pv[4])
            base = T3.to_full(T3.render_plane(world(), pc)).convert("RGBA")
            vm = View(False, pc)
            if plane_rivers:
                for key in COURSE:
                    if prog.get(key, 0) > 0:
                        draw_river_plane(base, vm, key, prog[key], ra.get(key, 1.0) * (1 - w))
        if w > 0.001:
            cv = keyed([(r, pick(v)) for r, v in cam3], t, s0, s1, logi=3)
            c3 = look(*cv)
            pr3 = {key: prog.get(key, 0) for key in COURSE}
            im3 = T3.to_full(T3.render(world(), c3, t, pr3, {key: ra.get(key, 1.0) for key in COURSE})).convert("RGBA")
            v3 = View(True, c3)
            base = im3 if base is None else Image.blend(base, im3, w)
        img.paste(base, (0, 0))
        v = v3 if w >= 0.5 else vm
        img.alpha_composite(S.vignette())
        if over:
            over(img, v, t, s0, s1, prog)
    return fn


MAP_SRC = "Map: NASA Blue Marble · NOAA ETOPO1 relief · India's official boundary (Natural Earth) · Source: NCERT"
TERRAIN_SRC = "3D terrain: NOAA ETOPO1 (height ×4) + NASA Blue Marble · Source: NCERT"
GEO_SRC = "3D illustration (not to scale) · Source: NCERT, Class 11 — Drainage System"
END_CREDIT = ("Source: NCERT · Terrain: NOAA ETOPO1, NASA Blue Marble · Map: Natural Earth (India's official view) · "
              "Photos: Kojagiri, Anshikasjv12, Rupeshsarkar · Wikimedia Commons · CC BY-SA 4.0")


# ══════════════════════════════════════════════════════════════════════
#  1–2  hook: the plateau's big rivers run EAST… these two run WEST
# ══════════════════════════════════════════════════════════════════════
M_IN = P((79.5, 16.8, -18.0, 3300, 90), (79.6, 18.6, -18.0, 2350, 90))
M_IND = P((79.5, 16.8, 0.0, 2850, 90), (79.6, 17.8, 0.0, 1850, 90))
M_CEN = P((77.6, 21.2, 0.0, 2000, 90), (77.2, 20.6, 0.0, 1300, 90))


def hook_over(img, v, t, s0, s1, prog):
    k1 = ramp(t, S.T(1) + 0.1, S.T(1) + 0.5)
    k2 = S.T(2)
    dim = ramp(t, k2 - 0.1, k2 + 0.3) if k2 is not None else 0
    dashed_poly(img, v, PLATEAU, (255, 226, 150), k1 * (1 - 0.6 * dim), 3, 12)
    label(img, v, "PENINSULAR PLATEAU|{y}(Pathaar)", 77.3, 15.0, k1 * (1 - dim), 40)
    for key in EAST:
        flow_chevrons(img, v, key, prog.get(key, 0), t, (1 - 0.65 * dim), 4, 0.08, 14)
    label(img, v, "BAY OF BENGAL", 85.0, 16.0, ramp(t, S.T((1, 1)) or 0, (S.T((1, 1)) or 0) + 0.3) * (1 - dim), 32, "{c}")
    if k2 is not None:
        for key in WEST:
            flow_chevrons(img, v, key, prog.get(key, 0), t, dim, 4, 0.09, 18)
        label(img, v, "NARMADA", 76.6, 22.75, ramp(t, k2 + 0.5, k2 + 0.8), 34, "{o}")
        label(img, v, "TAPI", 75.6, 21.0, ramp(t, k2 + 0.7, k2 + 1.0), 34, "{y}")
        label(img, v, "ARABIAN SEA", 71.0, 17.8, ramp(t, k2 + 0.6, k2 + 0.9), 32, "{c}")


SC_HOOK = scene(1, ("color",), items=[
    custom(0.0, terra(1, camp=[(1, M_IN), ((1, 1), M_IND), (2, M_IND), ((2, 1), M_CEN)],
                      rivers=[("godavari", [((1, 0, 0.2), 0), ((1, 1, 0.3), 1)]), ("krishna", [((1, 0, 0.5), 0), ((1, 1, 0.6), 1)]),
                              ("kaveri", [((1, 0, 0.8), 0), ((1, 2), 1)]), ("mahanadi", [((1, 1), 0), ((1, 2, 0.4), 1)]),
                              ("narmada", [(2, 0), ((2, 0, 1.0), 1)]), ("tapi", [((2, 0, 0.2), 0), ((2, 0, 1.2), 1)])],
                      ralpha=[(k, [(2, 1.0), ((2, 0, 0.3), 0.35)]) for k in EAST],
                      over=hook_over)),
    big(1, "Pathaar ki badi nadiyan → {c}POORAB", "top", 66 if WIDE else 64, until=2),
    pill((1, 1), "Godavari · Krishna · Kaveri · Mahanadi", "top2", 40 if WIDE else 38, CYAN, until=2),
    big(2, "Par ye do… {o}ULTI{/} disha mein {y}KYUN?", "top", 70),
    stamp((2, 1), "PASCHIM!", ORANGE, "top2", 560, 150),
], src=MAP_SRC)


# ══════════════════════════════════════════════════════════════════════
#  3–4  the plateau is high in the west and slopes east (real terrain + real cross-section)
# ══════════════════════════════════════════════════════════════════════
SLOPE_A = P((76.6, 15.6, 2.0, 820, 21), (75.9, 15.2, 2.0, 820, 22))
SLOPE_B = P((76.4, 15.9, 6.0, 720, 20), (75.8, 15.5, 6.0, 740, 21))
PROFILE_LAT = 17.2


def profile_data():
    w3 = world()
    lons = np.linspace(72.9, 82.5, 300)
    z = np.array([w3.zraw[int((T3.LAT1 - PROFILE_LAT) * w3.dem_ppd), int((lo - T3.LON0) * w3.dem_ppd)] for lo in lons], float)
    from scipy.ndimage import gaussian_filter1d
    return lons, gaussian_filter1d(z, 2.0)


def profile_card(img, t, a, t0):
    """Real cross-section of the plateau along 17.2°N (ETOPO1): high in the west, sloping to the Bay of Bengal."""
    if a <= 0:
        return
    lons, z = profile_data()
    cw, ch = (780, 300) if WIDE else (940, 360)
    cx, cy = ((W - cw / 2 - 60), H - ch / 2 - 90) if WIDE else (W / 2, 1440)
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 30, fill=(8, 18, 44, 225), outline=(255, 255, 255, 120), width=3)
    d.text((cw / 2, 34), "PATHAAR KA CROSS-SECTION (17°N)", font=mk.MONT(26, 900), anchor="mm", fill=YELLOW)
    x0, x1, yb, ytop = 50, cw - 50, ch - 58, 80
    zmax = 1400.0
    rev = ease((t - t0) / 1.2)
    n = max(2, int(len(lons) * rev))
    xs = x0 + (x1 - x0) * (lons - lons[0]) / (lons[-1] - lons[0])
    ys = yb - np.clip(z, 0, None) / zmax * (yb - ytop)
    sea = z <= 0
    d.rectangle((x0, yb - 6, x1, yb + 4), fill=(30, 110, 170, 255))
    poly = [(xs[0], yb)] + [(xs[i], ys[i]) for i in range(n)] + [(xs[n - 1], yb)]
    d.polygon(poly, fill=(120, 96, 62, 255))
    d.line([(xs[i], ys[i]) for i in range(n)], fill=(150, 205, 90, 255), width=5)
    d.text((x0 + 4, yb + 26), "PASCHIM", font=mk.MONT(24, 900), anchor="lm", fill=(255, 255, 255))
    d.text((x1 - 4, yb + 26), "POORAB · Bay of Bengal", font=mk.MONT(24, 900), anchor="rm", fill=CYAN)
    i_top = int(np.argmax(z[:80]))
    if rev > 0.9:
        d.text((xs[i_top] + 12, ys[i_top] - 22), "Western Ghats", font=mk.MONT(24, 850), anchor="lm", fill=(255, 226, 150))
        # a drop of water runs down the slope to the east
        q = ((t - t0 - 1.2) * 0.42) % 1.0
        j = int(i_top + q * (len(lons) - 1 - i_top))
        j = min(j, len(lons) - 1)
        yy = min(ys[j], yb) - 12
        d.ellipse((xs[j] - 11, yy - 11, xs[j] + 11, yy + 11), fill=(60, 190, 255), outline=(255, 255, 255), width=3)
        ax = xs[i_top] + (x1 - xs[i_top]) * 0.5
        d.line([(ax - 90, ytop + 10), (ax + 90, ytop + 10)], fill=(255, 255, 255, 220), width=5)
        d.polygon([(ax + 90, ytop - 2), (ax + 112, ytop + 10), (ax + 90, ytop + 22)], fill=(255, 255, 255, 220))
        d.text((ax, ytop + 34), "DHALAAN", font=mk.MONT(22, 900), anchor="mm", fill=(255, 255, 255))
    d.text((cw - 16, 34), "height ×", font=mk.MONT(16, 600), anchor="rm", fill=(170, 180, 200))
    put(img, card, cx, cy + (1 - a) * 40, a)


def slope_over(img, v, t, s0, s1, prog):
    a = ramp(t, S.T(3) + 0.2, S.T(3) + 0.6)
    label(img, v, "WESTERN GHATS", 74.1, 15.0, a, 38, "{y}", 30)
    
    label(img, v, "ARABIAN SEA", 72.6, 17.4, a, 32, "{c}", 10)
    dhal = ramp(t, S.T(3) + 0.8, S.T(3) + 1.2)
    pa, pb = (v.pt(74.9, 16.6, 4.0), v.pt(77.6, 16.6, 4.0)) if WIDE else (v.pt(75.0, 14.8, 4.0), v.pt(78.2, 14.8, 4.0))
    if pa and pb and dhal > 0:
        arrow(img, pa, pb, CYAN, dhal)
        pill_xy(img, "DHALAAN → POORAB", 34, CYAN, (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 - 60, dhal)
    t4 = S.T(4)
    if t4 is not None:
        k = ramp(t, t4 + 0.2, t4 + 1.0)
        if k > 0:
            pts = [p for p in v.pts([g for g in GHATS if g[1] >= 14.6]) if p is not None]
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            mk.glow_line(ImageDraw.Draw(lay), pts, (255, 226, 150), 6, k, 1.0)
            img.alpha_composite(lay)
        for key in EAST:
            flow_chevrons(img, v, key, prog.get(key, 0), t, ramp(t, t4 + 1.5, t4 + 2.0), 4, 0.06, 14)
    profile_card(img, t, ramp(t, S.T((3, 0, 0.3)), S.T((3, 0, 0.6))), S.T((3, 0, 0.3)))


SC_SLOPE = scene(3, ("color",), items=[
    custom(0.0, terra(3, cam3=[(3, SLOPE_A), (("end", 3), SLOPE_B), (4, SLOPE_B), (("end", 4), SLOPE_A)],
                      rivers=[(k, [(3, 1.0)]) for k in EAST],
                      over=slope_over)),
    big(3, "Pathaar: {y}PASCHIM{/} oonchaa → {c}POORAB{/} neecha", "top", 58 if WIDE else 56, until=4),
    big(4, "{y}Western Ghats{/} = mukhya jal-vibhajak", "top", 60 if WIDE else 56),
    pill((4, 2), "Godavari · Krishna · Kaveri → Bay of Bengal", "top2", 40 if WIDE else 36, CYAN),
], src=TERRAIN_SRC)



# ══════════════════════════════════════════════════════════════════════
#  5–6  rift valley forms (Blender)
# ══════════════════════════════════════════════════════════════════════
def _bt(line, t):
    a = S.T(line)
    return None if a is None else t - a


def rift_over(img, t, k, t0):
    tt = _bt(5, t)
    if tt is None:
        return
    proj = lambda P3: G.project("nt_rift", min(max(tt, 0), G.SHOTS["nt_rift"][0]), P3, W, H)
    # cracks glow along the two faults just before the strip sinks
    kc = G.ramp(tt, *G.R_T_CRACK) * (1 - G.ramp(tt, 2.4, 3.2))
    if kc > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for s in (1, -1):
            pts = [proj((x, s * G.R_G, 0.75)) for x in np.linspace(G.R_X0 + 1, G.R_X1, 24)]
            pts = [p for p in pts if p]
            if len(pts) > 1:
                d.line(pts, fill=(255, 150, 40, int(230 * kc)), width=6)
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2))); img.alpha_composite(lay)
    # dust rising from the faults while the strip sinks
    kd = math.sin(math.pi * min(1, max(0, (tt - G.R_T_SINK[0]) / (G.R_T_SINK[1] - G.R_T_SINK[0] + 0.8))))
    if kd > 0:
        rng = np.random.default_rng(3)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i in range(70):
            s = 1 if i % 2 else -1
            x = rng.uniform(G.R_X0 + 4, G.R_X1)
            ph = rng.uniform(0, 1)
            age = ((tt * 0.8 + ph) % 1.0)
            p = proj((x, s * G.R_G + rng.uniform(-0.6, 0.6), 0.4 + age * 3.0))
            if p:
                r = 10 + age * 50
                d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=(205, 180, 150, int(70 * kd * (1 - age))))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
    # labels
    ka = G.ramp(tt, 2.6, 3.0)
    for txt, P3, col in (("VINDHYA", (-10, 9.5, 1.2), GREEN), ("SATPURA", (2, -9.5, 1.3), GREEN)):
        p = proj(P3)
        if p and ka > 0:
            pill_xy(img, txt, 38 if WIDE else 40, col, p[0], p[1] - 40, ka, pop(t, S.T(5) + 2.6))
    kw = G.ramp(tt, 3.2, 3.6)
    p1, p2 = proj((G.R_X1 - 6, 0, 0.3)), proj((G.R_X1 - 22, 0, 0.3))
    if p1 and p2 and kw > 0:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        arrow(img, p1, p2, ORANGE, kw)
        pill_xy(img, "← PASCHIM ki ore", 34 if WIDE else 36, ORANGE, mx + (0 if WIDE else 40), my - 70, kw)
    t6 = S.T(6)
    if t6 is not None:
        for j, (txt, P3, col) in enumerate((("DARAR (Fault)", (G.R_X1, G.R_G, -2.0), YELLOW),
                                             ("DARAR (Fault)", (G.R_X1, -G.R_G, -2.5), YELLOW),
                                             ("DHANSI GHAATI", (G.R_X1 - 1.0, 0.0, -4.2), CYAN))):
            kk = ramp(t, t6 + 0.3 + j * 0.35, t6 + 0.6 + j * 0.35)
            p = proj(P3)
            if p and kk > 0:
                put(img, mk.radial((255, 255, 255), 16, 1.3), p[0], p[1], kk)
                ox = 150 if j != 1 else -150
                ImageDraw.Draw(img).line([p, (p[0] + ox * 0.7, p[1] + 60)], fill=(255, 255, 255, int(220 * kk)), width=3)
                pill_xy(img, txt, 32 if WIDE else 34, col, p[0] + ox, p[1] + 80, kk)


SC_RIFT = scene(5, ("blender", "nt_rift", 5, 0.0), items=[
    custom(5, rift_over),
    big(5, "Narmada + Tapi → {o}RIFT VALLEY", "top", 72, until=6),
    big(6, "Rift Valley = {y}darar{/} + {c}dhansi ghaati", "top", 64),
], src=GEO_SRC)


# ══════════════════════════════════════════════════════════════════════
#  7  the Himalaya rises; the plateau's northern part sinks (Blender)
# ══════════════════════════════════════════════════════════════════════
def him_over(img, t, k, t0):
    tt = _bt(7, t)
    if tt is None:
        return
    proj = lambda P3: G.project("nt_himalaya", min(max(tt, 0), G.SHOTS["nt_himalaya"][0]), P3, W, H)
    km = G.ramp(tt, 0.4, 0.8)
    p = proj((-4, 15.0, G.H_MTN_PEAK * G.him_rise(tt) * 0.9))
    if p and km > 0:
        pill_xy(img, "HIMALAYA ↑", 44 if WIDE else 46, WHITE, p[0], max(p[1] - 40, 230 if WIDE else 640), km, pop(t, S.T(7) + 0.4))
    kp = G.ramp(tt, 0.2, 0.6) * (1 - G.ramp(tt, 2.4, 2.8))
    pa, pb = proj((8, -16, 1.0)), proj((8, -8, 1.0))
    if pa and pb and kp > 0:
        arrow(img, pa, pb, YELLOW, kp, 11, 44)
        pill_xy(img, "Indian plate → uttar", 32 if WIDE else 34, YELLOW, pa[0], pa[1] + 50, kp)
    for name, y0, y1, col in (("NARMADA", 0.2, 3.4, ORANGE), ("TAPI", -7.6, -4.6, YELLOW)):
        st = [s for s in G.H_STRIPS if s[0] == name.lower()][0]
        ks = G.ramp(tt, st[4] + 0.3, st[4] + 0.7)
        c = (st[1] + st[2]) / 2
        p = proj((-22, c, G.him_sink(st, tt) + 0.4))
        if p and ks > 0:
            pill_xy(img, f"{name} · DHANSA ↓", 32 if WIDE else 34, col, p[0] + (60 if WIDE else 150), p[1] - 46, ks)
    kw = G.ramp(tt, 3.9, 4.3)
    pa, pb = proj((14, 1.8, -2.2)), proj((-2, 1.8, -2.2))
    if pa and pb and kw > 0:
        arrow(img, pa, pb, ORANGE, kw)
        pill_xy(img, "← PASCHIM", 36 if WIDE else 38, ORANGE, (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 + 70, kw)


SC_HIM = scene(7, ("blender", "nt_himalaya", 7, 0.0), items=[
    custom(7, him_over),
    big(7, "{w}Himalaya bana → pathaar ka uttari hissa {o}DHANSA", "top", 58 if WIDE else 58),
], src=GEO_SRC)


# ══════════════════════════════════════════════════════════════════════
#  8–10  the Narmada: Amarkantak, between Vindhya and Satpura → Arabian Sea (real terrain + photos)
# ══════════════════════════════════════════════════════════════════════
N_MAP = P((79.0, 22.3, 0.0, 1500, 90), (79.2, 22.3, 0.0, 1050, 90))
N_3D_A = P((79.6, 22.65, 262.0, 820, 24), (79.8, 22.6, 262.0, 900, 27))
N_3D_B = P((78.6, 22.6, 262.0, 760, 24), (78.8, 22.5, 262.0, 860, 27))
N_3D_C = P((75.6, 22.2, 262.0, 820, 24), (75.8, 22.1, 262.0, 900, 27))


def narmada_over(img, v, t, s0, s1, prog):
    t8 = S.T(8)
    if v is None or t8 is None:
        return
    pin(img, v, *AMARKANTAK, ramp(t, t8 + 0.1, t8 + 0.3), ORANGE, t, t8 + 0.1, "AMARKANTAK")
    if v.is3d:
        ka = ramp(t, (S.T((8, 1)) or t8 + 2) - 0.6, (S.T((8, 1)) or t8 + 2) - 0.2)
        label(img, v, "VINDHYA", *VINDHYA_LBL, ka, 40, "{g}", 30)
        label(img, v, "SATPURA", *SATPURA_LBL, ka, 40, "{g}", 30)
        flow_chevrons(img, v, "narmada", prog.get("narmada", 0), t, 1.0, 6, 0.05, 16)
    if S.CUT.name == "short":                      # Short: Dhuandhar flashes up while the river passes Jabalpur
        te = S.CUT.end.get(8)
        kk = ramp(t, te - 1.7, te - 1.4) * (1 - ramp(t, te + 0.1, te + 0.3))
        if kk > 0:
            cw, ch = (560, 315) if WIDE else (620, 349)
            x, y = (W - cw / 2 - 80, H - ch / 2 - 150) if WIDE else (W / 2, 1480)
            put(img, S.photo_card("dhuandhar.jpg", cw, ch, 1.04), x, y + (1 - kk) * 30, kk)
            pill_xy(img, "Dhuandhar Falls · Jabalpur", 30, WHITE, x, y + ch / 2 + 50, kk)
    t10 = S.T(10)
    if t10 is not None and t >= t10 - 0.2:
        pin(img, v, *SARDAR_SAROVAR, ramp(t, S.T((10, 6)) - 0.2, S.T((10, 6))), RED, t, S.T((10, 6)) - 0.2, "SARDAR SAROVAR", -90, 30)
        label(img, v, "ARABIAN SEA", 71.4, 21.0, ramp(t, t10 + 0.6, t10 + 1.0), 34, "{c}", 10)


def full_photo(name, z0=1.0, z1=1.12, px=0.5, py=0.5, dur=5.0):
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


def photo_tag(name, text):
    def fn(img, t, k, t0):
        x, y = (W / 2, H - 120) if WIDE else (W / 2, 1640)
        pill_xy(img, text, 32 if WIDE else 34, WHITE, x, y, k)
        sp = rich_sprite(S.cred_text(name), 18, 650, 4)
        put(img, sp, x, y + 50, 0.9 * k, min(1, (W - 120) / sp.width))
    return fn


SC_NARMADA = scene(8, ("color",), items=[
    custom(0.0, terra(8, camp=[(8, N_MAP), ((8, 0, 0.6), N_MAP)],
                      cam3=[(8, N_3D_A), (("end", 8), N_3D_B), (10, N_3D_B), ((10, 2), N_3D_C), (("end", 10), N_3D_C)],
                      w3d=[((8, 0, 0.35), 0.0), ((8, 0, 0.95), 1.0)],
                      rivers=[("narmada", [((8, 0, 0.9), 0.0), ((8, 2), 0.55), (10, 0.55), ((10, 2), 1.0)]),
                              ("tapi", [(8, 0.0)])],
                      over=narmada_over)),
    big(8, "{o}NARMADA{/} · Amarkantak se", "top", 70, until=[9, 10, 11]),
    pill((8, 1), "Vindhya ↑ · Satpura ↓ ke beech", "top2", 44 if WIDE else 44, GREEN, until=[9, 10, 11]),
    # 9 — Jabalpur: Marble Rocks + Dhuandhar (long)
    custom(9, full_photo("marble_rocks.jpg", 1.0, 1.10, 0.5, 0.55, 3.0), until=(9, 2)),
    custom(9, photo_tag("marble_rocks.jpg", "REAL PHOTO · Marble Rocks, Bhedaghat (Jabalpur)"), until=(9, 2)),
    custom((9, 2), full_photo("dhuandhar.jpg", 1.0, 1.10, 0.5, 0.5, 3.0), until=10),
    custom((9, 2), photo_tag("dhuandhar.jpg", "REAL PHOTO · Dhuandhar Falls, Jabalpur"), until=10),
    big(9, "Jabalpur: {w}Sangmarmar ki chattanein", "top", 64, until=(9, 2)),
    big((9, 2), "{c}DHUANDHAR{/} Jalprapat", "top", 72, until=10),
    # 10 — 1,312 km, longest west-flowing river of the Peninsula, Sardar Sarovar (long)
    big(10, "{o}NARMADA{/} · sabse lambi west-flowing nadi", "top", 58),
    count((10, 1), 1312, "{:,.0f} km", "top2", 72, ORANGE),
    photo_item((10, 7), "sardar_sarovar.jpg", P((1500, 640), (540, 1360)), P((560, 373), (640, 427)),
               label="REAL PHOTO · Sardar Sarovar Dam", label_col=WHITE),
], src=TERRAIN_SRC)


# ══════════════════════════════════════════════════════════════════════
#  11  the Tapi runs parallel to the Narmada → Surat, Arabian Sea
# ══════════════════════════════════════════════════════════════════════
T_3D_A = P((75.6, 21.6, 290.0, 640, 40), (75.8, 21.5, 290.0, 760, 42))
T_3D_B = P((74.9, 21.5, 290.0, 600, 38), (75.1, 21.4, 290.0, 700, 40))


def tapi_over(img, v, t, s0, s1, prog):
    t11 = S.T(11)
    flow_chevrons(img, v, "tapi", prog.get("tapi", 0), t, 1.0, 6, 0.05, 16)
    flow_chevrons(img, v, "narmada", prog.get("narmada", 0), t, 0.6, 5, 0.05, 13)
    label(img, v, "NARMADA", 76.6, 22.35, ramp(t, t11 + 0.3, t11 + 0.6), 32, "{o}", 24)
    label(img, v, "TAPI", 76.8, 21.25, ramp(t, t11 + 0.6, t11 + 0.9), 38, "{y}", 18)
    ks = ramp(t, S.T((11, 1)) - 0.5, S.T((11, 1)) - 0.2)
    pin(img, v, *SURAT, ks, YELLOW, t, S.T((11, 1)) - 0.5, "SURAT")
    label(img, v, "ARABIAN SEA", 71.3, 19.8, ks, 34, "{c}", 10)


SC_TAPI = scene(11, ("color",), items=[
    custom(0.0, terra(11, cam3=[(11, T_3D_A), (("end", 11), T_3D_B)],
                      rivers=[("narmada", [(11, 1.0)]), ("tapi", [(11, 0.0), ((11, 1), 1.0)])],
                      ralpha=[("narmada", [(11, 0.55)])], over=tapi_over)),
    big(11, "{y}TAPI{/} · Narmada ke {w}samaanantar", "top", 64),
    pill((11, 1), "724 km · Surat → Arabian Sea", "top2", 44, YELLOW),
], src=TERRAIN_SRC)


# ══════════════════════════════════════════════════════════════════════
#  12–13  delta vs estuary (real terrain, two views)
# ══════════════════════════════════════════════════════════════════════
DELTA_CAM = (82.0, 16.55, 18.0, 330, 34)
ESTU_CAM = (72.85, 21.62, 78.0, 230, 32)
DELTA_TRI = [(81.78, 17.00), (81.45, 16.30), (82.30, 16.72)]
ESTU_FUN = [(72.98, 21.70), (72.50, 21.45), (72.50, 21.90)]


def split(img, t, k, t0):
    """Two panels: Godavari DELTA (east coast) vs Narmada ESTUARY (west coast)."""
    if WIDE:
        pw, ph, boxes = 900, 640, [(60, 250), (960, 250)]
    else:
        pw, ph, boxes = 1000, 600, [(40, 560), (40, 1210)]
    rw, rh = int(pw / 1.5), int(ph / 1.5)
    img.paste(Image.new("RGBA", (W, H), DEEP + (255,)), (0, 0)); S.dust(img, t)
    t3_size(rw, rh)
    try:
        for i, (cam, key, title, shape, col, ok) in enumerate((
                (DELTA_CAM, "godavari", "GODAVARI", DELTA_TRI, CYAN, False),
                (ESTU_CAM, "narmada", "NARMADA", ESTU_FUN, ORANGE, True))):
            c3 = look(*cam)
            q = (t - t0) * 0.01
            c3 = look(cam[0], cam[1], cam[2] + q * 40 * (1 if i else -1), cam[3], cam[4])
            pr = {kk: (1.0 if kk == key else 0.0) for kk in COURSE}
            rgb = T3.render(world(), c3, t, pr)
            pim = Image.fromarray(rgb).resize((pw, ph), Image.BICUBIC).filter(ImageFilter.UnsharpMask(1.2, 60, 2)).convert("RGBA")
            v = View(True, c3)
            # shape outline (triangle of silt / open funnel)
            ka = ramp(t, t0 + 0.5 + i * 0.6, t0 + 0.9 + i * 0.6)
            if ka > 0:
                pts = [v.pt(*p, 0.2) for p in shape]
                if all(pts):
                    lay = Image.new("RGBA", (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
                    if not ok:      # delta: a fan of new land, the river splitting into branches
                        d.polygon(pts, fill=(150, 200, 90, int(95 * ka)), outline=(190, 240, 120, int(255 * ka)), width=5)
                        for j in range(5):
                            f = (j + 0.5) / 5
                            e = (pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)
                            m_ = ((pts[0][0] + e[0]) / 2 + (j - 2) * 6, (pts[0][1] + e[1]) / 2)
                            d.line([pts[0], m_, e], fill=(120, 220, 255, int(240 * ka)), width=3)
                    else:           # estuary: one wide, open water mouth
                        d.polygon(pts, fill=(40, 170, 255, int(150 * ka)), outline=(150, 230, 255, int(255 * ka)), width=4)
                        cx_ = sum(p[0] for p in pts) / 3; cy_ = sum(p[1] for p in pts) / 3
                        for j in range(3):
                            ph_ = ((t * 0.6) + j / 3) % 1
                            rr = 14 + ph_ * 60
                            d.arc((cx_ - rr, cy_ - rr * 0.5, cx_ + rr, cy_ + rr * 0.5), 200, 340,
                                  fill=(255, 255, 255, int(200 * ka * (1 - ph_))), width=3)
                    pim.alpha_composite(lay)
            m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), 34, fill=255)
            pim.putalpha(m)
            ring = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
            ImageDraw.Draw(ring).rounded_rectangle((0, 0, pw - 1, ph - 1), 34, outline=(255, 255, 255, 200), width=5)
            pim.alpha_composite(ring)
            kp = ramp(t, t0 + i * 0.35, t0 + 0.35 + i * 0.35)
            x, y = boxes[i]
            put(img, pim, x + pw / 2, y + ph / 2 + (1 - kp) * 40, kp)
            tag = (f"{title}: DELTA") if not ok else (f"{title}: ESTUARY")
            pill_xy(img, tag, 40, col, x + pw / 2, y + 46, kp)
            if not ok:
                ks = ramp(t, t0 + 0.9, t0 + 1.1)
                pill_xy(img, "mitti ka tribhuj (East coast)", 30, WHITE, x + pw / 2, y + ph - 46, ks)
            else:
                ks = ramp(t, t0 + 1.5, t0 + 1.7)
                pill_xy(img, "chauda, khula muhana (West coast)", 30, WHITE, x + pw / 2, y + ph - 46, ks)
    finally:
        t3_size(FULL_RW, FULL_RH)
    img.alpha_composite(S.vignette())


SC_MOUTH = scene(12, ("color",), items=[
    custom(12, split),
    big(12, "Narmada + Tapi: {r}DELTA NAHI{/} → {g}ESTUARY!", "top", 64 if WIDE else 58, until=13),
    big(13, "Estuary = {g}chauda, khula muhana", "top", 60 if WIDE else 56),
], src=TERRAIN_SRC + " · Godavari delta / Narmada estuary (Gulf of Khambhat)")


# ══════════════════════════════════════════════════════════════════════
#  14–17  exam question (answer only in the long cut)
# ══════════════════════════════════════════════════════════════════════
Q_MAP = P((80.6, 21.6, 0.0, 1500, 90), (77.0, 18.4, 0.0, 1350, 90))


def quiz_over(img, v, t, s0, s1, prog):
    q0 = S.T([14, 15])
    if q0 is None:
        return
    a = ramp(t, q0 - 0.3, q0)
    label(img, v, "NARMADA", 76.0, 22.75, a * 0.9, 30, "{o}")
    label(img, v, "TAPI", 75.6, 21.05, a, 34, "{y}")
    t17 = S.T(17)
    p = v.pt(*MULTAI)
    if p and (t17 is None or t < t17):
        put(img, rich_sprite("{y}?", 80, 950, 8), p[0], p[1] - 10, a, 1 + 0.08 * math.sin(t * 7))
    if t17 is not None and t >= t17 - 0.1:
        pin(img, v, *MULTAI, ramp(t, t17 - 0.1, t17 + 0.1), YELLOW, t, t17 - 0.1, "MULTAI (Betul, MP)", -90, 30)


SC_QUIZ = scene(14, ("color",), items=[
    custom(0.0, terra(14, camp=[(0.0, Q_MAP), (1.0, Q_MAP)],
                      rivers=[("narmada", [(0.0, 1.0)]), ("tapi", [(0.0, 1.0)])], ralpha=[("narmada", [(0.0, 0.6)])],
                      over=quiz_over)),
    quiz(14, "Tapi nadi kahan se", "nikalti hai?", ("Amarkantak", "Multai", "Mahabaleshwar", "Nashik"), 1,
         reveal=17, answer_text="B) MULTAI"),
    quiz(15, "Tapi nadi kahan se", "nikalti hai?", ("Amarkantak", "Multai", "Mahabaleshwar", "Nashik"), 1),
], src="Map: NASA Blue Marble · Natural Earth (India's official view) · Source: NCERT")


SCENES = [SC_HOOK, SC_SLOPE, SC_RIFT, SC_HIM, SC_NARMADA, SC_TAPI, SC_MOUTH, SC_QUIZ]

# Build the terrain once in the parent process, before build.py forks its render workers: building the texture
# peaks at ~5 GB, so two workers building it at the same time ran the GitHub runner out of memory.
if S.EP_DIR:
    world()
