"""Studio scene library + cut engine (26 Nov 2026) — one story, two videos: the 9:16 Short and the 16:9 YouTube cut.

An episode needs only:
  script.py — PARLER (voice lines), LINES (on-screen text, for the record), GAPS, CUTS = {"short": [...], "long": [...]}
  story.py  — ROUTE / HIGHLIGHT / ZOOMS and SCENES: each scene = background + timed items, all written once;
              positions are named slots ("top", "left", "rightpanel" …) that resolve per aspect.
Run:  python build.py EPISODE --cut short|long [preview t1 t2 …]  (see build.py).

Times inside a story are references, never seconds, so they work in both cuts:
  3        → start of line 3            (3, 2) → 3rd word group of line 3 (from pauses in the voice clip)
  ("end", 3) → end of line 3            0.0–1.0 (camera keys only) → fraction of the scene
An item whose line is not in the cut is skipped; a scene is kept if any of its lines is in the cut.
Must be imported AFTER os.environ["STUDIO_ASPECT"] is set (build.py does that)."""
import os, json, math, re
from functools import lru_cache
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import shape
from shapely.ops import linemerge
import mapkit as mk
import train3d as t3
from mapkit import (W, H, WIDE, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, VIOLET, WHITE)

HERE = os.path.dirname(os.path.abspath(__file__))
ASPECT = "16:9" if WIDE else "9:16"
DEEP = (6, 18, 46)
TEAL = (40, 200, 170)
WH = 0.15                      # half-length of the whip between scenes
B3D_ASSETS = os.path.join(HERE, "assets", "b3d")

# ── named positions per aspect ──────────────────────────────────────────
SLOTS = {
    True: dict(top=(960, 120), top2=(960, 240), top3=(960, 350), center=(960, 540), bottom=(960, 950), bottom2=(960, 840),
               left=(500, 540), right=(1420, 540), lefttop=(440, 300), leftmid=(440, 420), leftbot=(480, 950),
               rightbot=(1440, 950), rightpanel=(1640, 520)),
    False: dict(top=(540, 380), top2=(540, 510), top3=(540, 620), center=(540, 960), bottom=(540, 1500), bottom2=(540, 1380),
                left=(540, 820), right=(540, 1250), lefttop=(540, 520), leftmid=(540, 640), leftbot=(540, 1500),
                rightbot=(540, 1620), rightpanel=(540, 1330)),
}[WIDE]
MAXW = 1600 if WIDE else 860


def at(slot):
    if isinstance(slot, dict):
        return slot["w" if WIDE else "t"]
    return SLOTS[slot] if isinstance(slot, str) else slot


# ════════════════════════════════════════════════════════════════════════
#  CUT: timing from the voice clips (both cuts share the same clips)
# ════════════════════════════════════════════════════════════════════════
def pause_beats(a, sr, min_gap=0.12):
    """Offsets (s) where a new word group starts after a pause — beat 0 is the line start."""
    hop = int(sr * 0.01)
    e = np.array([np.sqrt((a[k:k + hop] ** 2).mean()) for k in range(0, len(a) - hop, hop)])
    quiet = e < e.max() * 0.06
    out, k = [0.0], 0
    while k < len(quiet):
        if quiet[k]:
            j = k
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - k) >= min_gap * 100 and k > 5 and j < len(quiet) - 5:
                out.append(j * 0.01)
            k = j
        else:
            k += 1
    return out


class Cut:
    def __init__(self, ep, script, name, out):
        self.name, self.ep = name, ep
        self.lines = list(script.CUTS[name])
        gaps = dict(getattr(script, "GAPS", {}))
        gaps.update(getattr(script, "GAPS_" + name.upper(), {}))
        self.start, self.end, self.beats = {}, {}, {}
        parts, sr, t = [], None, 0.3
        for n, i in enumerate(self.lines):
            a, sr = sf.read(os.path.join(ep, "voice", f"{i:02d}.wav"), dtype="float32")
            a = a if a.ndim == 1 else a.mean(1)
            if not parts:
                parts.append(np.zeros(int(0.3 * sr), np.float32))
            self.start[i], self.end[i] = t, t + len(a) / sr
            self.beats[i] = [t + o for o in pause_beats(a, sr)]
            g = gaps.get(i, 0.25) if n < len(self.lines) - 1 else 0.0
            parts += [a, np.zeros(int(g * sr), np.float32)]
            t = self.end[i] + g
        # script.TAIL_SHORT / TAIL_LONG: seconds after the last word (default 3 = room for the end card)
        self.dur = round(self.end[self.lines[-1]] + getattr(script, "TAIL_" + name.upper(), 3.0), 2)
        os.makedirs(out, exist_ok=True)
        v = np.concatenate(parts)
        v = np.concatenate([v, np.zeros(max(0, int(self.dur * sr) - len(v)), np.float32)])
        self.audio = os.path.join(out, "voice.wav")
        sf.write(self.audio, v / max(1.0, np.abs(v).max() / 0.95), sr)

    def has(self, ref):
        return self.T(ref) is not None

    def T(self, ref):
        """Reference → seconds in this cut (None if its line is not in the cut)."""
        if ref is None:
            return None
        if isinstance(ref, list):                      # first reference whose line is in the cut
            for r in ref:
                v = self.T(r)
                if v is not None:
                    return v
            return None
        if isinstance(ref, tuple) and ref and ref[0] == "end":
            return self.end.get(ref[1])
        if isinstance(ref, tuple):
            b = self.beats.get(ref[0])
            return None if b is None else b[min(ref[1], len(b) - 1)] + (ref[2] if len(ref) > 2 else 0.0)
        if isinstance(ref, int):
            return self.start.get(ref)
        return None


CUT = None          # set by build.py


def T(ref):
    return CUT.T(ref)


# ════════════════════════════════════════════════════════════════════════
#  drawing helpers
# ════════════════════════════════════════════════════════════════════════
@lru_cache(1)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W * 0.6), (yy - H / 2) / (H * 0.62))
    a = np.clip((r - 0.6) / 0.6, 0, 1) ** 1.6 * 190
    lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (2, 6, 20); lay[..., 3] = a.astype(np.uint8)
    return Image.fromarray(lay, "RGBA")


@lru_cache(4)
def shade_band(top=True, h=300, a=170):
    k = np.clip(1 - np.arange(h) / h, 0, 1) ** 1.4
    lay = np.zeros((h, W, 4), np.uint8); lay[..., :3] = (4, 10, 30); lay[..., 3] = (k * a).astype(np.uint8)[:, None]
    im = Image.fromarray(lay, "RGBA")
    return im if top else im.transpose(Image.FLIP_TOP_BOTTOM)


def bands(img):
    img.alpha_composite(shade_band(True, 300 if WIDE else 760))
    b = shade_band(False, 240 if WIDE else 520, 150); img.alpha_composite(b, (0, H - b.height))


def dust(img, t, n=40, seed=5):
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        x = (rng.uniform(0, W) + t * rng.uniform(-14, 14)) % W
        y = (rng.uniform(0, H) - t * rng.uniform(10, 40)) % H
        r = rng.uniform(1, 3); tw = 0.5 + 0.5 * math.sin(t * rng.uniform(1, 3) + i)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 210, int(90 * tw)))
    img.alpha_composite(lay)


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


def radar(img, x, y, t, col, period=1.0, rmax=110):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(3):
        q = ((t / period) + k / 3) % 1
        r = 16 + rmax * q
        d.ellipse((x - r, y - r, x + r, y + r), outline=col + (int(220 * (1 - q)),), width=4)
    img.alpha_composite(lay)


def big_text(img, markup, size, x, y, k=1.0, sc=1.0, maxw=None):
    if k <= 0:
        return
    sp = rich_sprite(markup, size, 950, 12)
    put(img, sp, x, y, k, sc * min(1.0, (maxw or MAXW) / max(1, sp.width - 60)))


def pill_xy(img, text, size, bg, x, y, k, sc=1.0, fg=NAVY, x0=0, x1=None):
    if k <= 0:
        return
    sp = pill_sprite(text, size, bg, fg)
    sc = sc * min(1.0, MAXW / max(1, sp.width))
    half = sp.width * sc / 2 + 20
    put(img, sp, min(max(x, x0 + half), (x1 or W) - half), y, k, sc)


@lru_cache(8)
def stamp_sprite(txt, col, w=620, h=200):
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, h - 12), 34, outline=col + (255,), width=13, fill=(14, 8, 30, 150))
    f = mk.MONT(int(h * 0.56), 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, h / 2), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(30, 0, 60))
    return s.rotate(-5, expand=True, resample=Image.BICUBIC)


@lru_cache(4)
def tick(ok, s=140):
    im = Image.new("RGBA", (140, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((6, 6, 134, 134), fill=(40, 180, 90) if ok else (220, 40, 40), outline=WHITE, width=6)
    if ok:
        d.line((38, 72, 62, 98, 104, 46), fill=WHITE, width=14, joint="curve")
    else:
        d.line((44, 44, 96, 96), fill=WHITE, width=14); d.line((44, 96, 96, 44), fill=WHITE, width=14)
    return im if s == 140 else im.resize((s, s), Image.LANCZOS)


@lru_cache(8)
def panel_box(w, h, title=None, col=YELLOW):
    p = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rounded_rectangle((20, 20, w + 20, h + 20), 30, fill=(8, 18, 48, 220), outline=(120, 160, 230, 120), width=3)
    if title:
        d.text((w / 2 + 20, 62), title, font=mk.MONT(28, 900), anchor="mm", fill=col)
    return p


def source_line(img, txt):
    sp = rich_sprite(txt, 19, 650, 4)
    if WIDE:
        put(img, sp, sp.width / 2 + 6, H - 24, 0.8)
    else:
        put(img, sp, W / 2, 1790, 0.85, mk.fit(sp))


# ── photos ──────────────────────────────────────────────────────────────
EP_DIR = None
_CRED = None


def credits():
    global _CRED
    if _CRED is None:
        f = os.path.join(EP_DIR, "assets", "credits.json")
        _CRED = {c["file"]: c for c in json.load(open(f))} if os.path.exists(f) else {}
    return _CRED


def cred_text(f):
    c = credits().get(f)
    if not c:
        return ""
    m = re.search(r"(19|20)\d\d", c.get("date") or ""); yr = m.group(0) if m else ""
    if (c.get("license") or "").startswith(("PIB", "Govt")):          # government photo (PIB etc.)
        return f"Photo: {c['artist']}" + (f" · {yr}" if yr else "")
    return f"Photo: {c['artist']} · Wikimedia Commons · {c['license']}" + (f" · {yr}" if yr else "")


@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(EP_DIR, "assets", name)).convert("RGB")


@lru_cache(6)
def blurred_bg(name, dark=0.6):
    im = photo(name)
    sc = max(W / im.width, H / im.height)
    b = im.resize((int(im.width * sc) + 2, int(im.height * sc) + 2), Image.BICUBIC)
    b = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
    return Image.blend(b.filter(ImageFilter.GaussianBlur(26)), Image.new("RGB", (W, H), DEEP), dark).convert("RGBA")


def photo_card(name, cw, ch, z=1.0, px=0.5, py=0.5, radius=30):
    im = photo(name); z = max(z, 1.0)
    sw = min(im.width, im.height * cw / ch) / z; sh = sw * ch / cw
    sw, sh = min(sw, im.width), min(sh, im.height)
    x0 = max(0, min(max(px * im.width - sw / 2, 0), im.width - sw)); y0 = max(0, min(max(py * im.height - sh / 2, 0), im.height - sh))
    pic = im.resize((cw, ch), Image.BICUBIC, box=(x0, y0, x0 + sw, y0 + sh)).convert("RGBA")
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, fill=255)
    pic.putalpha(m)
    out = Image.new("RGBA", (cw + 100, ch + 100), (0, 0, 0, 0))
    ImageDraw.Draw(out).rounded_rectangle((50, 64, 50 + cw, 64 + ch), radius, fill=(0, 0, 0, 170))
    out = out.filter(ImageFilter.GaussianBlur(18))
    ring = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, outline=(255, 255, 255, 210), width=5)
    out.alpha_composite(pic, (50, 50)); out.alpha_composite(ring, (50, 50))
    return out


# ════════════════════════════════════════════════════════════════════════
#  3D MAP: levels, camera, route, train sprites
# ════════════════════════════════════════════════════════════════════════
LEVELS = []          # [(name, Level, Map3D)] fine → coarse
GEO = {}
STORY = None


def gxy(lon, lat):
    return lon, mk.merc(lat)


def to_tex(lv, gx, gy):
    return (gx - lv.X0) * lv.ppd, (lv.Y1 - gy) * lv.ppd


def chaikin(pts, passes=4):
    p = np.array(pts, float)
    for _ in range(passes):
        q = 0.75 * p[:-1] + 0.25 * p[1:]; r = 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.vstack([p[:1], np.column_stack([q, r]).reshape(-1, 2), p[-1:]])
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return p, cum


def make_tex(lv, out_dir):
    f = os.path.join(out_dir, f"tex_{lv.name}.png")
    if os.path.exists(f):
        return Image.open(f).convert("RGB")
    base = lv.base.convert("RGBA"); land = base.copy()
    tex = base.copy(); tex.alpha_composite(Image.new("RGBA", base.size, DEEP + (110,)))
    hl = [("India", (255, 196, 110), 0.22)] + [(c, col, 0.42) for c, col in getattr(STORY, "HIGHLIGHT", {}).items()]
    for cname, tint, ta in hl:
        geom = mk.BYNAME[cname]
        m = Image.new("L", base.size, 0); md = ImageDraw.Draw(m)
        for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
            pts = [lv.px(x, y) for x, y in g.exterior.coords]
            if len(pts) > 2:
                md.polygon(pts, fill=255)
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); sh.putalpha(m.point(lambda v: int(v * 0.6)))
        tex.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (10, 16))
        l2 = land.copy(); l2.putalpha(m); tex.alpha_composite(l2)
        tl = Image.new("RGBA", base.size, tint + (0,)); tl.putalpha(m.point(lambda v: int(v * ta))); tex.alpha_composite(tl)
        edge = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.5))
        rim = Image.new("RGBA", base.size, (255, 240, 215, 0)); rim.putalpha(edge.point(lambda v: min(255, v * 3)))
        tex.alpha_composite(rim)
    tex = tex.convert("RGB"); tex.save(f)
    return tex


def _level(name, lon0, lon1, lat0, lat1, max_mp):
    w, h = lon1 - lon0, mk.merc(lat1) - mk.merc(lat0)
    ppd = int(min(2000, math.sqrt(max_mp * 1e6 / (w * h))))
    return mk.Level(name, lon0, lon1, lat0, lat1, ppd)


def setup_map(out_dir):
    """Levels: whole India + the route region (+ the story's ZOOMS), each as a tilted 3D-map texture."""
    if LEVELS:
        return
    cache = os.path.join(out_dir, "cache"); os.makedirs(cache, exist_ok=True)
    lvs = [mk.Level("I", 60.0, 105.0, 3.0, 38.5, 110)]
    route = getattr(STORY, "ROUTE", [])
    if route:
        lo = [p[1] for p in route]; la = [p[2] for p in route]
        lvs.append(_level("R", min(lo) - 7, max(lo) + 7, min(la) - 5, max(la) + 6, 40))
    for k, (a, b, c, d) in enumerate(getattr(STORY, "ZOOMS", [])):
        lvs.append(_level(f"Z{k}", a, b, c, d, 30))
    mk.build_levels(lvs, {}, cache)
    tex = [(lv.name, lv, t3.Map3D(make_tex(lv, cache))) for lv in lvs]
    LEVELS[:] = sorted(tex, key=lambda x: -x[1].ppd)
    for cname in getattr(STORY, "BORDERS", []):
        india = mk.BYNAME["India"]
        g = india.boundary.intersection(mk.BYNAME[cname].buffer(0.02))
        g = linemerge(g) if g.geom_type == "MultiLineString" else g
        GEO.setdefault("borders", {})[cname] = [[gxy(x, y) for x, y in l.simplify(0.004).coords]
                                                for l in (g.geoms if hasattr(g, "geoms") else [g]) if l.length > 0.01]
    if route:
        GEO["path"], GEO["cum"] = chaikin([gxy(lo, la) for _, lo, la in route])
        p = GEO["path"]
        GEO["s"] = {n: float(GEO["cum"][int(np.argmin(np.hypot(*(p - np.array(gxy(lo, la))).T)))]) for n, lo, la in route}


_STATES = {}


def state_geom(name):
    if not _STATES:
        import shapefile
        r = shapefile.Reader(os.path.join(HERE, ".cache", "naturalearth", "ne_10m_admin_1_states_provinces"))
        names = [f[0] for f in r.fields[1:]]
        ia, inn = names.index("adm0_a3"), names.index("name")
        for sr in r.iterShapeRecords():
            if sr.record[ia] == "IND":
                _STATES[sr.record[inn]] = sr
    return shape(_STATES[name].shape.__geo_interface__).simplify(0.01)


def path_at(s, p=None, cum=None):
    p = GEO["path"] if p is None else p
    cum = GEO["cum"] if cum is None else cum
    s = min(max(s, 0), cum[-1])
    i = max(0, min(int(np.searchsorted(cum, s)) - 1, len(cum) - 2))
    q = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-12)
    v = p[i] + (p[i + 1] - p[i]) * q
    return float(v[0]), float(v[1])


FOV = 50


def view_dist(span):
    """Camera distance (deg) so that `span` degrees of width fit the frame in this aspect."""
    return span / (2 * math.tan(math.radians(FOV / 2)) * (W / H)) * 1.05


def tex_cam(lv, gc):
    lon, lat, dist, pitch, yaw = gc
    tx, tz = lv.px(lon, lat)
    d = dist * lv.ppd
    p, y = math.radians(pitch), math.radians(yaw)
    pos = (tx + math.sin(y) * math.cos(p) * d, math.sin(p) * d, tz + math.cos(y) * math.cos(p) * d)
    return t3.Cam(pos, (tx, 0, tz), FOV)


def _covers(lv, lon, lat, dist):
    """How comfortably a level covers the (tilted) view; < 0 = not at all, ≥ 1 = fully."""
    vw = dist * 2.0 * (W / H) * 0.62
    lon0, lon1 = lon - vw, lon + vw
    lat0, lat1 = lat - dist * 0.55, lat + dist * 1.15
    m = min(lon0 - lv.X0, lv.X1 - lon1, mk.merc(lat0) - lv.Y0, lv.Y1 - mk.merc(lat1))
    return m / max(dist * 0.25, 1e-6)


def ground_for(gc):
    lon, lat, dist = gc[0], gc[1], gc[2]
    for i, (name, lv, m3) in enumerate(LEVELS):
        c = _covers(lv, lon, lat, dist)
        if c > 0 or i == len(LEVELS) - 1:
            cam = tex_cam(lv, gc)
            img = m3.ground(cam, sky=DEEP)
            if c < 1 and i < len(LEVELS) - 1:               # cross-fade towards the next coarser level near the edge
                _, lv2, m2 = LEVELS[i + 1]
                img = Image.blend(m2.ground(tex_cam(lv2, gc), sky=DEEP), img, max(0.0, c))
            return img, cam, lv
    raise RuntimeError("no map level")


_STROKES = None      # when a list: map_poly() queues strokes and flush_strokes() draws them all in one pass


def map_poly(img, cam, pts2d, col, width, a=1.0, dash=None):
    sc = [cam.screen((x, 0.0, z)) for x, z in pts2d]
    sc = [(x * 2, y * 2) for x, y, zz in sc if zz > 1]
    if len(sc) < 2 or a <= 0:
        return
    segs = [sc]
    if dash:
        P = np.array(sc); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        segs = [[(float(np.interp(s, L, P[:, 0])), float(np.interp(s, L, P[:, 1]))) for s in np.linspace(s0, min(s0 + dash, L[-1]), 6)]
                for s0 in np.arange(0, L[-1], dash * 2)]
    if _STROKES is not None:
        _STROKES.append((segs, col, width, a))
        return
    flush_strokes(img, [(segs, col, width, a)])


def flush_strokes(img, strokes):
    """Glow (drawn at 1×, blurred) + crisp core (drawn at 2×) for all strokes at once."""
    if not strokes:
        return
    glow = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); dg = ImageDraw.Draw(glow)
    core = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); dc = ImageDraw.Draw(core)
    for segs, col, width, a in strokes:
        for sg in segs:
            dg.line([(x / 4, y / 4) for x, y in sg], fill=col + (int(190 * a),), width=max(2, width * 3 // 2), joint="curve")
    for segs, col, width, a in strokes:
        for sg in segs:
            dc.line(sg, fill=col + (int(255 * a),), width=width * 2, joint="curve")
            dc.line(sg, fill=(255, 255, 255, int(220 * a)), width=max(2, width // 2 * 2), joint="curve")
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR))
    img.alpha_composite(core.resize((W, H), Image.BILINEAR))


def gpoly(img, cam, lv, gpts, col, width, a=1.0, dash=None):
    map_poly(img, cam, [to_tex(lv, *p) for p in gpts], col, width, a, dash)


def gscreen(cam, lv, lon, lat):
    x, z = lv.px(lon, lat)
    return cam.screen((x, 0.0, z))


def gfill(img, cam, lv, geom, col, a):
    if a <= 0:
        return
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        if g.area < 0.002:
            continue
        pts = [gscreen(cam, lv, x, y) for x, y in g.exterior.coords]
        pts = [(x * 2, y * 2) for x, y, z in pts if z > 1]
        if len(pts) > 2:
            d.polygon(pts, fill=col + (int(170 * a),), outline=WHITE + (int(235 * a),), width=5)
    img.alpha_composite(lay.resize((W, H), Image.LANCZOS))


SPR_PPM = 512 / 30


@lru_cache(128)
def sprite(kind, i):
    f = os.path.join(B3D_ASSETS, "sprites", f"{kind}_{i:02d}.png")
    return Image.open(f).convert("RGBA") if os.path.exists(f) else None


def _warp_sprite(sp, M, cx, cy):
    w, h = sp.size
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ M.T
    x0, y0 = np.floor(corners.min(0)); x1, y1 = np.ceil(corners.max(0))
    ow, oh = int(x1 - x0) + 2, int(y1 - y0) + 2
    if ow < 2 or oh < 2 or ow > 3000 or oh > 3000:
        return None
    Mi = np.linalg.inv(M)
    off = Mi @ np.array([x0, y0]) + np.array([w / 2, h / 2])
    out = sp.transform((ow, oh), Image.AFFINE, (Mi[0, 0], Mi[0, 1], off[0], Mi[1, 0], Mi[1, 1], off[1]), Image.BICUBIC)
    return out, int(round(cx + x0)), int(round(cy + y0))


def map_train_on(img, cam, path_fn, hs, s_scale, n=3, pitch=math.radians(27), yaw_off=0.0):
    """Blender loco + coaches warped so both ends of every coach sit on the path."""
    items = []
    for i in range(n):
        Lm = 20.6 if i == 0 else 23.54
        front = hs - (0 if i == 0 else (20.6 + 0.9) * s_scale + (i - 1) * (23.54 + 0.9) * s_scale)
        back = front - Lm * s_scale
        if back < 0:
            break
        (fx, fz), (bx, bz) = path_fn(front), path_fn(back)
        x, z = (fx + bx) / 2, (fz + bz) / 2; yaw = math.atan2(fz - bz, fx - bx)
        k = int(round(((-(yaw + yaw_off)) % (2 * math.pi)) / (2 * math.pi / 48))) % 48
        sp = sprite("loco" if i == 0 else "coach", k)
        if sp is None:
            continue
        hgt = 2.0 * s_scale
        sx, sy, zc = cam.screen((x, hgt, z))
        if zc < 1:
            continue
        ks = s_scale * cam.fpx / (2 * zc) / SPR_PPM
        phi = 2 * math.pi * k / 48
        half = Lm / 2 * SPR_PPM
        vs = np.array([math.cos(phi) * half, -math.sin(phi) * half * math.sin(pitch)])
        f2 = cam.screen((fx, hgt, fz)); b2 = cam.screen((bx, hgt, bz))
        vt = np.array([(f2[0] - b2[0]) / 2, (f2[1] - b2[1]) / 2])
        if np.linalg.norm(vs) < 25 or np.linalg.norm(vt) < 4:
            M = np.eye(2) * ks
        else:
            ns = np.array([-vs[1], vs[0]]) / np.linalg.norm(vs)
            nt = np.array([-vt[1], vt[0]]) / np.linalg.norm(vt) * ks
            M = np.column_stack([vt, nt]) @ np.linalg.inv(np.column_stack([vs, ns]))
        r = _warp_sprite(sp, M, sx, sy)
        if r:
            items.append((sy, r))
    for _, (im, ox, oy) in sorted(items, key=lambda it: it[0]):
        l, t_ = max(0, -ox), max(0, -oy)
        r_, b = min(im.width, W - ox), min(im.height, H - oy)
        if r_ > l and b > t_:
            img.alpha_composite(im.crop((l, t_, r_, b)), (ox + l, oy + t_))


# ════════════════════════════════════════════════════════════════════════
#  STORY building blocks (used in episode story.py)
# ════════════════════════════════════════════════════════════════════════
def V(lon, lat, span, pitch=55.0, yaw=0.0):
    """Camera view: centre, `span` = degrees of width that must be visible (fits either aspect), tilt, turn."""
    return (lon, lat, span, pitch, yaw)


def scene(line, bg, items=(), src=None, **kw):
    """bg: "map" | ("blender", shot, anchor_ref, sec_into_shot_at_anchor) | ("photo", file) | ("color",)."""
    return dict(line=line, bg=bg, items=list(items), src=src, **kw)


def _item(kind, ref, until=None, **kw):
    return dict(kind=kind, ref=ref, until=until, **kw)


def big(ref, markup, slot="top", size=None, until=None, pulse=False):
    return _item("big", ref, until, markup=markup, slot=slot, size=size, pulse=pulse)


def pill(ref, text, slot="bottom", size=None, bg=WHITE, fg=NAVY, until=None, shock=False):
    return _item("pill", ref, until, text=text, slot=slot, size=size, bg=bg, fg=fg, shock=shock)


def stamp(ref, text, col=YELLOW, slot="top", w=620, h=200, until=None):
    return _item("stamp", ref, until, text=text, col=col, slot=slot, w=w, h=h)


def xstamp(ref, text, slot="bottom", until=None):
    return _item("xstamp", ref, until, text=text, slot=slot)


def count(ref, value, fmt="{:,.0f} km", slot="bottom", size=None, bg=YELLOW, until=None):
    return _item("count", ref, until, value=value, fmt=fmt, slot=slot, size=size, bg=bg)


def date(ref, head, day, month, col=ORANGE, slot="left", scale=1.0, until=None):
    return _item("date", ref, until, head=head, day=day, month=month, col=col, slot=slot, scale=scale)


def tag(ref, small, bigtxt, right, col=ORANGE, slot="right", until=None):
    return _item("tag", ref, until, small=small, big=bigtxt, right=right, col=col, slot=slot)


def photo_item(ref, file, slot="center", size=(780, 520), label=None, label_col=WHITE, label_fg=NAVY, sub=None, until=None):
    return _item("photo", ref, until, file=file, slot=slot, size=size, label=label, label_col=label_col, label_fg=label_fg, sub=sub)


def panel(ref, title, rows, slot="rightpanel", width=420, until=None):
    """rows: [(ref, text, colour)] — each row lights up at its ref."""
    return _item("panel", ref, until, title=title, rows=rows, slot=slot, width=width)


def recap(ref, cards, until=None):
    """cards: [(ref, big, small, colour)] — a row of cards (16:9) or a 2×2 grid (9:16)."""
    return _item("recap", ref, until, cards=cards)


def quiz(ref, q1, q2, opts, ans, reveal=None, answer_text=None, fills=(), until=None):
    """Exam question. If the `reveal` line is in the cut: 5-second timer, then the answer (+ fills on the map).
    Otherwise (Short): card + 'Comment your answer!' and the answer stays hidden."""
    return _item("quiz", ref, until, q1=q1, q2=q2, opts=opts, ans=ans, reveal=reveal, answer_text=answer_text, fills=list(fills))


def custom(ref, fn, until=None):
    """fn(img, t, k, t0) — anything episode-specific."""
    return _item("custom", ref, until, fn=fn)


# map-only items (drawn on the ground, before text)
def train(ref0, ref1, stop0, stop1, n=3, size=0.85):
    return dict(kind="train", ref=ref0, ref1=ref1, stop0=stop0, stop1=stop1, n=n, size=size)


def route(ref=0, upto_train=True, col=ORANGE, width=6, a=1.0):
    return dict(kind="route", ref=ref, upto_train=upto_train, col=col, width=width, a=a)


def line(ref, pts, col=YELLOW, width=8, draw=1.4, dash=None, a=1.0, until=None):
    return dict(kind="line", ref=ref, until=until, pts=pts, col=col, width=width, draw=draw, dash=dash, a=a)


def dot(ref, name, lon, lat, col=WHITE, dy=56, size=30, fg=NAVY, pin=False, ring=False, marker=True, until=None):
    return dict(kind="dot", ref=ref, until=until, name=name, lon=lon, lat=lat, col=col, dy=dy, size=size, fg=fg, pin=pin,
                ring=ring, marker=marker)


def fill(ref, state, col, label=None, until=None):
    return dict(kind="fill", ref=ref, until=until, state=state, col=col, label=label)


def stops(ref, names, col=WHITE, until=None):
    """Label route stops one by one as the train reaches them."""
    return dict(kind="stops", ref=ref, until=until, names=names, col=col)


GROUND = {"train", "route", "line", "dot", "fill", "stops"}


# ════════════════════════════════════════════════════════════════════════
#  rendering of one scene
# ════════════════════════════════════════════════════════════════════════
def _k(it, t, s0, s1, fi=0.2):
    a = T(it["ref"]) if not isinstance(it["ref"], float) else lerp(s0, s1, it["ref"])
    if a is None or t < a - 0.12:
        return 0.0, a
    b = T(it["until"]) if it.get("until") is not None else None
    k = ramp(t, a - 0.12, a + fi - 0.12)
    if b is not None:
        k = min(k, 1 - ramp(t, b - 0.3, b))
    return k, a


def scene_cam(sc, t, s0, s1):
    keys = []
    for ref, v in sc["cam"]:
        v = v["w" if WIDE else "t"] if isinstance(v, dict) else v
        tt = lerp(s0, s1, ref) if isinstance(ref, float) else T(ref)
        if tt is not None:
            keys.append((tt, v))
    keys.sort(key=lambda kv: kv[0])
    if t <= keys[0][0] or len(keys) == 1:
        a = b = keys[0][1]; q = 0
    elif t >= keys[-1][0]:
        a = b = keys[-1][1]; q = 0
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= t)
        (ta, a), (tb, b) = keys[i], keys[i + 1]; q = ease((t - ta) / (tb - ta))
    lon, lat = lerp(a[0], b[0], q), lerp(a[1], b[1], q)
    da, db = view_dist(a[2]), view_dist(b[2])
    return lon, lat, math.exp(lerp(math.log(da), math.log(db), q)), lerp(a[3], b[3], q), lerp(a[4], b[4], q)


def _train_hs(it, t, s0, s1):
    a = lerp(s0, s1, it["ref"]) if isinstance(it["ref"], float) else T(it["ref"])
    b = lerp(s0, s1, it["ref1"]) if isinstance(it["ref1"], float) else T(it["ref1"])
    if a is None or b is None:
        return None
    return lerp(GEO["s"][it["stop0"]], GEO["s"][it["stop1"]], ease((t - a) / max(b - a, 0.1)))


def draw_ground(img, sc, t, s0, s1, cam, lv, gc):
    global _STROKES
    _STROKES = []
    try:
        return _draw_ground(img, sc, t, s0, s1, cam, lv, gc)
    finally:
        _STROKES = None


def _draw_ground(img, sc, t, s0, s1, cam, lv, gc):
    hs = None
    legs = []                                   # several train items = legs; the latest one that has started drives
    for it in sc["items"]:
        if it["kind"] == "train":
            a_ = lerp(s0, s1, it["ref"]) if isinstance(it["ref"], float) else T(it["ref"])
            if a_ is not None and _train_hs(it, t, s0, s1) is not None:
                legs.append((a_, it))
    if legs:
        started = [lg for lg in legs if lg[0] <= t]
        tr = max(started, key=lambda lg: lg[0])[1] if started else min(legs, key=lambda lg: lg[0])[1]
        hs = _train_hs(tr, t, s0, s1)
    for cname, lines in GEO.get("borders", {}).items():
        for ln in lines:
            gpoly(img, cam, lv, ln, getattr(STORY, "HIGHLIGHT", {}).get(cname, VIOLET), 5, 0.8 + 0.2 * math.sin(t * 6))
    for it in sc["items"]:
        kd = it["kind"]
        if kd not in GROUND or kd == "train":
            continue
        k, a = _k(it, t, s0, s1) if kd != "route" else (1.0, s0)
        if k <= 0:
            continue
        if kd == "route":
            if it["upto_train"] and hs is not None:
                n = int(np.searchsorted(GEO["cum"], hs))
                gpoly(img, cam, lv, [tuple(v) for v in GEO["path"][:n]] + [path_at(hs)], it["col"], it["width"], it["a"])
            else:
                gpoly(img, cam, lv, [tuple(v) for v in GEO["path"]], it["col"], it["width"], it["a"])
        elif kd == "line":
            p, _ = chaikin([gxy(*q) for q in it["pts"]], 3)
            m = max(2, int(len(p) * ramp(t, a, a + it["draw"]))) if it["draw"] else len(p)
            gpoly(img, cam, lv, [tuple(v) for v in p[:m]], it["col"], it["width"], it["a"] * k, it["dash"])
        elif kd == "fill":
            gfill(img, cam, lv, state_geom(it["state"]), it["col"], k)
    flush_strokes(img, _STROKES); _STROKES.clear()
    if hs is not None:
        s_tex = gc[2] * lv.ppd * tr["size"] * 0.42 / 142.0 * 1.6
        s_geo = s_tex / lv.ppd
        map_train_on(img, cam, lambda s_: to_tex(lv, *path_at(s_ / lv.ppd)), max(hs, tr["n"] * 24.4 * s_geo) * lv.ppd, s_tex,
                     n=tr["n"], yaw_off=math.radians(gc[4]))
    return hs


def draw_ground_labels(img, sc, t, s0, s1, cam, lv, hs):
    for it in sc["items"]:
        kd = it["kind"]
        if kd == "dot":
            k, a = _k(it, t, s0, s1)
            if k <= 0:
                continue
            x, y, z = gscreen(cam, lv, it["lon"], it["lat"])
            if z <= 0:
                continue
            if it["pin"]:
                mk.put_pin(img, x, y, k, it["col"], t, a)
            elif it["marker"]:
                ImageDraw.Draw(img).ellipse((x - 10, y - 10, x + 10, y + 10), fill=it["col"], outline=NAVY, width=3)
            if it["ring"]:
                radar(img, x, y, t, it["col"])
            if it["name"]:
                pill_xy(img, it["name"], it["size"], it["col"], x, y + it["dy"] - (60 if it["pin"] else 0), k, pop(t, a), it["fg"])
        elif kd == "fill" and it.get("label"):
            k, a = _k(it, t, s0, s1)
            if k > 0:
                c = state_geom(it["state"]).representative_point()
                x, y, z = gscreen(cam, lv, c.x, c.y)
                if z > 0:
                    pill_xy(img, it["label"], 30, it["col"], x, y, k, pop(t, a))
        elif kd == "stops" and hs is not None:
            k, a = _k(it, t, s0, s1)
            if k <= 0:
                continue
            for j, nm in enumerate(it["names"]):
                if GEO["s"][nm] > hs + 1e-6:
                    continue
                lo, la = next((p[1], p[2]) for p in STORY.ROUTE if p[0] == nm)
                x, y, z = gscreen(cam, lv, lo, la)
                if z > 0:
                    ImageDraw.Draw(img).ellipse((x - 8, y - 8, x + 8, y + 8), fill=WHITE, outline=NAVY, width=3)
                    pill_xy(img, nm, 24, it["col"], x, y + (34 if j % 2 else -34), k)


# ── background ──────────────────────────────────────────────────────────
@lru_cache(12)
def _bimg(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2))
    return im


B3D_FRAMES = None        # out/<cut>/b3d (frames extracted from the asset clips by build.py)


def bframe(shot, tt):
    d = os.path.join(B3D_FRAMES, shot)
    fs = sorted(x for x in os.listdir(d) if x.endswith(".jpg")) if os.path.isdir(d) else []
    if not fs:
        return Image.new("RGBA", (W, H), DEEP + (255,))
    # floor(+0.5+eps), not round(): when the anchor offset lands on x.5 frames, round() flips between neighbours
    # (float noise) → every other frame doubled / skipped = judder
    i = min(max(int(math.floor(tt * 30 + 0.5 + 1e-3)), 0), len(fs) - 1)
    return _bimg(os.path.join(d, fs[i])).convert("RGBA")


def render_bg(sc, t, s0, s1):
    bg = sc["bg"]
    if bg == "map":
        gc = scene_cam(sc, t, s0, s1)
        img, cam, lv = ground_for(gc)
        img = img.convert("RGBA")
        hs = draw_ground(img, sc, t, s0, s1, cam, lv, gc)
        dust(img, t); img.alpha_composite(vignette()); bands(img)
        draw_ground_labels(img, sc, t, s0, s1, cam, lv, hs)
        if sc.get("dim"):
            img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (sc["dim"],)))
        return img
    if bg[0] == "blender":
        shot, anchor, sec = bg[1], bg[2], bg[3]
        ta = T(anchor) if anchor is not None else s0
        img = bframe(shot, t - ta + sec)
        img.alpha_composite(shade_band(True, 420 if WIDE else 760, 150))
        img.alpha_composite(vignette())
        return img
    if bg[0] == "photo":
        img = blurred_bg(bg[1], bg[2] if len(bg) > 2 else 0.6).copy()
        dust(img, t); img.alpha_composite(vignette())
        return img
    img = Image.new("RGBA", (W, H), DEEP + (255,)); dust(img, t); img.alpha_composite(vignette())
    return img


# ── overlay items ───────────────────────────────────────────────────────
@lru_cache(8)
def date_card(head, day, month, col):
    w, h = 420, 440
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 34, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 34, fill=(255, 255, 255, 250))
    d.rounded_rectangle((30, 30, 30 + w, 130), 34, fill=col); d.rectangle((30, 100, 30 + w, 130), fill=col)
    for x in (130, 350):
        d.rounded_rectangle((x - 10, 12, x + 10, 60), 8, fill=(60, 70, 100))
    d.text((30 + w / 2, 82), head, font=mk.MONT(40, 900), anchor="mm", fill=NAVY if col == YELLOW else WHITE)
    f = mk.MONT(190, 900)
    while f.getlength(day) > w - 50:
        f = mk.MONT(f.size - 8, 900)
    d.text((30 + w / 2, 270), day, font=f, anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 420), month, font=mk.MONT(52, 850), anchor="mm", fill=(80, 92, 130))
    return s


@lru_cache(8)
def tag_card(small, bigtxt, right, col):
    w, h = 660, 150
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(8, 18, 48, 235), outline=col, width=5)
    d.text((34, h / 2 - 22), small, font=mk.MONT(26, 800), anchor="lm", fill=(170, 185, 220))
    d.text((34, h / 2 + 20), bigtxt, font=mk.MONT(58, 900), anchor="lm", fill=col)
    d.text((w - 30, h / 2), right, font=mk.MONT(28, 850), anchor="rm", fill=WHITE)
    return s


@lru_cache(4)
def x_stamp(txt):
    pl = pill_sprite(txt, 60, WHITE, NAVY)
    bd = tick(False, 104)
    s = Image.new("RGBA", (pl.width + 86, max(pl.height, 104) + 10), (0, 0, 0, 0))
    s.alpha_composite(pl, (86, (s.height - pl.height) // 2)); s.alpha_composite(bd, (0, (s.height - 104) // 2))
    return s


@lru_cache(8)
def recap_card(bigtxt, small, col, num):
    w, h = 400, 280
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(255, 255, 255, 246), outline=col, width=8)
    d.ellipse((w / 2 - 30, 18, w / 2 + 30, 78), fill=col)
    d.text((w / 2, 48), str(num), font=mk.MONT(34, 900), anchor="mm", fill=NAVY)
    f = mk.MONT(54, 900)
    while f.getlength(bigtxt) > w - 40:
        f = mk.MONT(f.size - 2, 900)
    d.text((w / 2, 140), bigtxt, font=f, anchor="mm", fill=NAVY)
    f2 = mk.MONT(26, 750)
    while f2.getlength(small) > w - 30:
        f2 = mk.MONT(f2.size - 1, 750)
    d.text((w / 2, 215), small, font=f2, anchor="mm", fill=(70, 82, 120))
    return c


@lru_cache(4)
def quiz_card(q1, q2, opts, ans, reveal):
    cw, ch = 820, 640
    c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 44, fill=(255, 255, 255, 250))
    d.rounded_rectangle((cw // 2 - 190, 30, cw // 2 + 190, 96), 33, fill=ORANGE)
    d.text((cw // 2, 63), "EXAM QUESTION", font=mk.MONT(34, 900), anchor="mm", fill=WHITE)
    for y, q in ((152, q1), (207, q2)):
        f = mk.MONT(44, 850)
        while f.getlength(q) > cw - 70:
            f = mk.MONT(f.size - 2, 850)
        d.text((cw // 2, y), q, font=f, anchor="mm", fill=NAVY)
    for i, o in enumerate(opts):
        y = 262 + i * 88
        good = reveal and i == ans
        fill_ = (220, 250, 232) if good else ((242, 244, 248) if reveal else (236, 241, 250))
        d.rounded_rectangle((44, y, cw - 44, y + 72), 36, fill=fill_, outline=(40, 190, 110) if good else (205, 215, 235), width=6 if good else 3)
        d.ellipse((56, y + 8, 112, y + 64), fill=(40, 190, 110) if good else ((170, 178, 195) if reveal else NAVY))
        d.text((84, y + 36), "ABCD"[i], font=mk.MONT(34, 900), anchor="mm", fill=WHITE)
        fo = mk.MONT(40, 850)
        while fo.getlength(o) > cw - 200:
            fo = mk.MONT(fo.size - 2, 850)
        d.text((136, y + 36), o, font=fo, anchor="lm", fill=NAVY if (good or not reveal) else (150, 158, 175))
        if good:
            x = 136 + fo.getlength(o) + 40
            d.line([(x - 18, y + 36), (x - 5, y + 50), (x + 18, y + 22)], fill=(40, 190, 110), width=8, joint="curve")
    return c


def timer_sprite(frac, n):
    s = 200
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((10, 10, s - 10, s - 10), fill=(255, 255, 255, 245))
    d.arc((22, 22, s - 22, s - 22), -90, -90 + 360 * frac, fill=ORANGE if n > 2 else RED, width=16)
    d.text((s / 2, s / 2), str(n), font=mk.MONT(88, 900), anchor="mm", fill=NAVY)
    return im


def draw_item(img, it, t, s0, s1):
    kd = it["kind"]
    if kd in GROUND:
        return
    k, a = _k(it, t, s0, s1)
    if kd == "custom" and t < s0 + .3 and abs(a - s0) < .01 and getattr(STORY, "SOFT_CUTS", False):
        k = 1.0          # the incoming picture must be complete from the first frame of a fade (else: a dark blink)
    if k <= 0:
        return
    if kd == "big":
        x, y = at(it["slot"])
        sc = pop(t, a) * ((1 + 0.03 * math.sin(t * 8)) if it["pulse"] else 1)
        big_text(img, it["markup"], it["size"] or (76 if WIDE else 84), x, y, k, sc)
    elif kd == "pill":
        x, y = at(it["slot"])
        pill_xy(img, it["text"], it["size"] or (50 if WIDE else 52), it["bg"], x, y, k, pop(t, a), it["fg"])
        if it["shock"]:
            shockwave(img, x, y, t, a + 0.05, it["bg"], 360)
    elif kd == "stamp":
        x, y = at(it["slot"])
        put(img, stamp_sprite(it["text"], it["col"], it["w"], it["h"]), x, y, k, lerp(1.9, 1.0, ease_out((t - a + 0.05) / 0.22)))
    elif kd == "xstamp":
        x, y = at(it["slot"])
        put(img, x_stamp(it["text"]), x, y, k, lerp(1.8, 1.0, ease_out((t - a + 0.05) / 0.2)))
        shockwave(img, x, y, t, a, RED, 240, 0.5)
    elif kd == "count":
        x, y = at(it["slot"])
        q = ease_out((t - a + 0.1) / 0.9)
        v = it["value"] * (1 if q >= 0.999 else q)
        put(img, pill_sprite(it["fmt"].format(v), it["size"] or 84, it["bg"], NAVY), x, y, k, pop(t, a, 0.3))
    elif kd == "date":
        x, y = at(it["slot"])
        put(img, date_card(it["head"], it["day"], it["month"], it["col"]), x, y, k, it["scale"] * (1 if WIDE else 0.9) * pop(t, a, 0.4, 0.2))
    elif kd == "tag":
        x, y = at(it["slot"])
        put(img, tag_card(it["small"], it["big"], it["right"], it["col"]), x, y, k, pop(t, a))
    elif kd == "photo":
        x, y = at(it["slot"])
        sz = it["size"]
        cw, ch = (sz["w" if WIDE else "t"] if isinstance(sz, dict) else (sz if WIDE else (int(sz[0] * 1.08), int(sz[1] * 1.08))))
        q = (t - a) / max(s1 - a, 1)
        put(img, photo_card(it["file"], cw, ch, lerp(1.0, 1.08, q)), x, y + (1 - k) * 40, k)
        cy = y + ch / 2 + 30
        cr = cred_text(it["file"])
        if cr:
            sp = rich_sprite(cr, 17, 650, 4); put(img, sp, x, cy, 0.85 * k, min(1, (cw + 40) / sp.width))
        if it["label"]:
            pill_xy(img, it["label"], 44, it["label_col"], x, cy + 52, k, 1.0, it["label_fg"])
        if it["sub"]:
            sr, stext = it["sub"]
            ts = T(sr)
            if ts is not None and t > ts - 0.1:
                pill_xy(img, stext, 42, WHITE, x, cy + 130, ramp(t, ts - 0.1, ts + 0.1), pop(t, ts - 0.1))
    elif kd == "panel":
        rows = it["rows"]; rh = 62 if WIDE else 54
        pw = it["width"]; ph = len(rows) * rh + 100
        cx, cy = at(it["slot"])
        if not WIDE and len(rows) > 6:                       # 9:16: two columns
            pw = 900; ph = math.ceil(len(rows) / 2) * rh + 100
        cx = min(cx, W - pw / 2 - 30)
        put(img, panel_box(pw, ph, it["title"], YELLOW), cx, cy, k)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        ncol = 2 if (not WIDE and len(rows) > 6) else 1
        per = math.ceil(len(rows) / ncol)
        for i, (rr, txt, col) in enumerate(rows):
            tr = T(rr)
            on = tr is not None and t > tr - 0.1
            c_, r_ = divmod(i, per)
            x = cx - pw / 2 + 40 + c_ * (pw / ncol); y = cy - ph / 2 + 110 + r_ * rh
            cc = col if on else (70, 85, 120)
            d.ellipse((x, y - 18, x + 36, y + 18), fill=cc + (int(255 * k),))
            d.text((x + 18, y), str(i + 1), font=mk.MONT(20, 900), anchor="mm", fill=NAVY + (int(255 * k),))
            d.text((x + 56, y), txt if on else "· · ·", font=mk.MONT(30, 850 if on else 600), anchor="lm",
                   fill=(255, 255, 255, int(255 * k)) if on else (130, 145, 180, int(255 * k)))
        img.alpha_composite(lay)
    elif kd == "recap":
        for i, (rr, bt, st, col) in enumerate(it["cards"]):
            tr = T(rr)
            if tr is None or t < tr - 0.15:
                continue
            if WIDE:
                x, y = 270 + i * 460, 560
            else:
                x, y = (300 if i % 2 == 0 else 780), 760 + (i // 2) * 340
            put(img, recap_card(bt, st, col, i + 1), x, y, ramp(t, tr - 0.15, tr + 0.1), pop(t, tr - 0.15, 0.35, 0.22))
    elif kd == "quiz":
        tr = T(it["reveal"]) if it["reveal"] else None
        reveal = tr is not None and t >= tr - 0.05
        if not reveal:
            img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(110 * k),)))
        elif getattr(STORY, "SOFT_CUTS", False) and t < tr + .6:          # the dark veil lifts slowly, no flash
            img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(110 * (1 - ease((t - tr + .05) / .65))),)))
        if WIDE:
            cx = 1440 if not reveal else lerp(1440, 1560, ease((t - tr) / 0.5))
            cy, scl = 400, (0.9 if not reveal else lerp(0.9, 0.72, ease((t - tr) / 0.5)))
        else:
            cx, cy, scl = W / 2, 1150, (1.0 if not reveal else lerp(1.0, 0.78, ease((t - tr) / 0.5)))
            if reveal:
                cy = lerp(1150, 1420, ease((t - tr) / 0.5))
        put(img, quiz_card(it["q1"], it["q2"], tuple(it["opts"]), it["ans"], reveal), cx, cy + (1 - k) * 80, k, scl)
        te = CUT.end.get(it["ref"]) if isinstance(it["ref"], int) else None
        if tr is not None and te is not None and te + 0.1 < t < tr - 0.05:
            left = tr - 0.05 - t; n = max(1, math.ceil(left))
            tx, ty = (cx, 890) if WIDE else (W / 2, 1640)
            put(img, timer_sprite(left / (tr - 0.15 - te), n), tx, ty, 1.0, pop(t, tr - 0.05 - n, 0.25, 0.15))
        if not reveal:
            px, py = (560, H - 140) if WIDE else (W / 2, 1600)
            if tr is None or (te is not None and t > te + 0.3):
                pill_xy(img, "Comment your answer!", 40 if WIDE else 48, YELLOW, px, py, ramp(t, (te or a) + 0.3, (te or a) + 0.6))
        else:
            ax, ay = (640, 120) if WIDE else (W / 2, 380)
            sp = rich_sprite("{g}" + (it["answer_text"] or "SAHI JAWAB!"), 96, 950, 12)
            sc_ = min(1.0, ((cx - 330 * scl) * 2 - 60 if WIDE else W - 60) / sp.width)   # never under the card / off screen
            ax = max(ax, sp.width * sc_ / 2 + 20) if WIDE else ax
            put(img, sp, ax, ay, ramp(t, tr - 0.05, tr + 0.2), pop(t, tr - 0.05, 0.4, 0.3) * sc_)
            if not getattr(STORY, "SOFT_CUTS", False):
                flash(img, t, tr - 0.05, 0.3, 150)
    elif kd == "custom":
        it["fn"](img, t, k, a)


# ════════════════════════════════════════════════════════════════════════
#  frame
# ════════════════════════════════════════════════════════════════════════
SCENES = []          # [(scene, start, end)] for this cut


def plan_scenes(story):
    global WH
    WH = 0.24 if getattr(story, "SOFT_CUTS", False) else 0.15
    out = []
    lines = CUT.lines
    for n, sc in enumerate(story.SCENES):
        nxt = story.SCENES[n + 1]["line"] if n + 1 < len(story.SCENES) else 10 ** 6
        own = [i for i in lines if sc["line"] <= i < nxt]
        if own:
            out.append((sc, CUT.start[own[0]] - WH))
    out.sort(key=lambda x: x[1])      # a cut may play lines out of number order (e.g. a Short-only line 17 early)
    res = []
    for j, (sc, s0) in enumerate(out):
        s1 = out[j + 1][1] if j + 1 < len(out) else CUT.dur + 9
        res.append((sc, -9 if j == 0 else s0, s1))
    SCENES[:] = res


def render_scene(idx, t):
    sc, s0, s1 = SCENES[idx]
    s0c = max(s0, 0)
    img = render_bg(sc, t, s0c, min(s1, CUT.dur))
    for it in sc["items"]:
        draw_item(img, it, t, s0c, min(s1, CUT.dur))
    if sc.get("src"):
        source_line(img, sc["src"])
    return img


def join_scenes(i, j, t, q):
    """the change between two scenes: a whip, or (story.SOFT_CUTS = True) a calm fade where the old words leave
    before the new ones come (the story multiplies its text by STORY.TEXT_K)"""
    if not getattr(STORY, "SOFT_CUTS", False):
        return mk.whip(render_scene(i, t), render_scene(j, t), q)
    STORY.TEXT_K = max(0.0, 1 - 2.4 * q); a = render_scene(i, t)
    STORY.TEXT_K = max(0.0, 2.4 * q - 1.4); b = render_scene(j, t); STORY.TEXT_K = 1.0
    return Image.blend(a.convert("RGB"), b.convert("RGB"), ease(q)).convert(a.mode)


def frame(t):
    idx = max(i for i, (sc, a, b) in enumerate(SCENES) if a <= t or i == 0)
    sc, a, b = SCENES[idx]
    if idx > 0 and t - a < WH:
        img = join_scenes(idx - 1, idx, t, 0.5 + (t - a) / (2 * WH))
    elif idx + 1 < len(SCENES) and b - t < WH:
        img = join_scenes(idx, idx + 1, t, 0.5 - (b - t) / (2 * WH))
    else:
        img = render_scene(idx, t)
    last = CUT.lines[-1]
    ke = ramp(t, CUT.start[last] - 0.2, CUT.start[last] + 0.25)
    if CUT.name in getattr(STORY, "NO_END_CARD", ()):          # a looping Reel: no white card at the end
        ke = 0.0
    credit = getattr(STORY, "END_CREDIT", "")
    parts = credit.split(" · ")
    while len(parts) > 1 and mk.MONT(20, 600).getlength(" · ".join(parts)) > W - 80:
        parts.pop()                                   # 9:16: keep what fits (the full list is in captions.md)
    credit = " · ".join(parts)
    if ke > 0:
        card = mk.end_card_wide(credit) if WIDE else mk.end_card(credit)
        put(img, card, W / 2, H / 2 + (1 - ke) * 40, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")
