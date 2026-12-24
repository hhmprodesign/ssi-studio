"""BRICS explained — hook "Kya BRICS dollar ko khatam karna chahta hai? Sach suno!" Voice parvati_excited. 24 Dec 2026.
3D globe (studio/globe3d.py) + a dollar note (own drawing) that shatters in the hook and repairs itself at the answer.
Photos: PIB (New Delhi, 12–13 Sep 2026), unedited apart from crop / camera move. "Shanghai" is never shown before the reveal."""
import math, os
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scenes import *          # noqa: F401,F403
import scenes as S
import mapkit as mk
import globe3d
from script import EXAM_CARD, BASICS_CARD, N

HIGHLIGHT, BORDERS, ZOOMS = {}, [], []
END_CREDIT = "PIB · MEA · brics2026.gov.in · ndb.int · Photos: PIB · Map: Natural Earth (India's official view)"
GOLD, SAFF, AMBER, BLUE, AUG, GREY = (255, 184, 48), (255, 122, 24), (255, 160, 60), (72, 140, 255), (38, 214, 132), (120, 130, 150)
DELHI = (77.2, 28.6)
HT = 0.045
TW = (470, 860)               # 16:9: text column centre, max width
_G = None
# map name → (label, lon, lat, flag); first five = 2010 members, the rest joined later
M11 = {
    "Brazil": ("BRAZIL", -52, -10, "br"), "Russia": ("RUSSIA", 90, 62, "ru"), "India": ("INDIA", 79, 22, "in"),
    "China": ("CHINA", 103, 35, "cn"), "South Africa": ("SOUTH AFRICA", 24, -30, "za"),
    "Egypt": ("EGYPT", 30, 26.5, "eg"), "Ethiopia": ("ETHIOPIA", 39.5, 8.5, "et"), "Iran": ("IRAN", 54, 32.5, "ir"),
    "United Arab Emirates": ("UAE", 54.3, 23.6, "ae"), "Indonesia": ("INDONESIA", 114, -1, "id"),
    "Saudi Arabia": ("SAUDI ARABIA", 45, 24, "sa")}
P10 = {"Belarus": ("BELARUS", 28, 53.5, "by"), "Bolivia": ("BOLIVIA", -64.5, -16.7, "bo"), "Cuba": ("CUBA", -79, 22, "cu"),
       "Kazakhstan": ("KAZAKHSTAN", 67, 48, "kz"), "Malaysia": ("MALAYSIA", 102, 4, "my"), "Nigeria": ("NIGERIA", 8, 9.5, "ng"),
       "Thailand": ("THAILAND", 101, 15, "th"), "Uganda": ("UGANDA", 32.4, 1.3, "ug"), "Uzbekistan": ("UZBEKISTAN", 64, 41.5, "uz"),
       "Vietnam": ("VIETNAM", 107.5, 15, "vn")}
assert len(M11) == 11 and len(P10) == 10


def T(ref):
    """line NAME (script.N) → time: T("why"), T(("why", 1)) = 2nd spoken beat, T(("end", "why"))"""
    if isinstance(ref, str):
        ref = N[ref]
    elif isinstance(ref, tuple):
        ref = ("end", N[ref[1]]) if ref[0] == "end" else (N[ref[0]],) + tuple(ref[1:])
    return S.CUT.T(ref)


def globe():
    global _G
    if _G is None:
        _G = globe3d.Globe(os.path.join(S.EP_DIR, "out", "cache"))
    return _G


@lru_cache(1)
def space():
    """deep-blue space with soft nebula + stars"""
    rng = np.random.default_rng(4)
    a = np.zeros((H, W, 3), np.float32) + np.array([5, 11, 30], np.float32)
    n = cv2.resize(rng.random((9, 9)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    m = cv2.resize(rng.random((7, 7)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    a += np.clip(n - .45, 0, 1)[..., None] * np.array([34, 52, 120], np.float32) + np.clip(m - .55, 0, 1)[..., None] * np.array([70, 34, 96], np.float32)
    im = np.clip(a, 0, 255).astype(np.uint8)
    for _ in range(420):
        x, y = int(rng.uniform(0, W)), int(rng.uniform(0, H)); b = int(rng.uniform(70, 235))
        cv2.circle(im, (x, y), 1 if rng.random() < .9 else 2, (b, b, min(255, b + 20)), -1, cv2.LINE_AA)
    return im


def view(lon, lat, dist=3.0, tilt=0, c=0.0, w=(.66, .53), t=(.5, .585), yaw=0):
    cx, cy = w if WIDE else t
    return dict(lon=lon, lat=lat, dist=dist, tilt=tilt, c=c, cx=cx, cy=cy, yaw=yaw)


def cam_at(keys, t):
    """keys: [(ref, view, linear?)]; eased (or linear) blend, shortest way round in longitude"""
    ks = [(T(k[0]) if not isinstance(k[0], float) else k[0], k[1], len(k) > 2) for k in keys]
    ks = [k for k in ks if k[0] is not None]
    if t <= ks[0][0] or len(ks) == 1:
        return dict(ks[0][1])
    if t >= ks[-1][0]:
        return dict(ks[-1][1])
    i = max(j for j in range(len(ks)) if ks[j][0] <= t)
    (ta, a, _), (tb, b, li) = ks[i], ks[i + 1]
    q = (t - ta) / max(tb - ta, 1e-3); q = q if li else ease(q)
    out = {k: lerp(a[k], b[k], q) for k in a}
    dl = b["lon"] - a["lon"]
    if not li:
        dl = (dl + 180) % 360 - 180
    out["lon"] = a["lon"] + dl * q
    out["dist"] = math.exp(lerp(math.log(a["dist"]), math.log(b["dist"]), q))
    return out


def spring(q):
    if q <= 0:
        return 0.0
    if q >= 1:
        return 1.0
    return 1 - math.exp(-6 * q) * math.cos(9 * q)


def draw_globe(img, v, up, a=1.0):
    o = globe().render(v, up, W, H)
    bg = space()
    ia = (255 - o[..., 3])
    rgb = cv2.add(cv2.multiply(bg, cv2.merge([ia, ia, ia]), scale=1 / 255), o[..., :3])
    im = Image.fromarray(rgb).convert("RGBA")
    if a < 1:
        im.putalpha(int(255 * a))
    img.alpha_composite(im)
    img.alpha_composite(shade_band(True, 260 if WIDE else 620, 150))
    img.alpha_composite(shade_band(False, 160 if WIDE else 420, 150), (0, H - (160 if WIDE else 420)))


def gpos(v, lon, lat, h=HT):
    return globe().project(v, lon, lat, W, H, h)


def stroke(img, pts, col, width, a=1.0, glow=True):
    """anti-aliased polyline with a soft glow"""
    if len(pts) < 2 or a <= 0:
        return
    p = (np.array(pts, np.float64) * 16).round().astype(np.int32).reshape(-1, 1, 2)
    m = np.zeros((H, W), np.uint8); cv2.polylines(m, [p], False, 255, width, cv2.LINE_AA, 4)
    if glow:
        q = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        q = cv2.resize(cv2.GaussianBlur(q, (0, 0), 5), (W, H)); q = cv2.convertScaleAbs(q, alpha=1.5 * a)
        img.paste(Image.new("RGBA", (W, H), col + (255,)), (0, 0), Image.fromarray(q))
    lay = Image.new("RGBA", (W, H), tuple(min(255, c + 60) for c in col) + (255,))
    img.paste(lay, (0, 0), Image.fromarray(cv2.convertScaleAbs(m, alpha=a)))


def gc_pt(p0, p1, q, alt):
    a, b = globe3d.unit(*p0), globe3d.unit(*p1)
    w = math.acos(max(-1, min(1, float(a @ b)))); s = math.sin(w)
    p = (math.sin((1 - q) * w) * a + math.sin(q * w) * b) / s
    return math.degrees(math.atan2(p[1], p[0])), math.degrees(math.asin(p[2])), HT + alt * 4 * q * (1 - q)


def arc(img, v, p0, p1, q0, q1, col, width=7, alt=.16, a=1.0):
    seg = []
    for i in range(61):
        q = lerp(q0, q1, i / 60)
        lo, la, h = gc_pt(p0, p1, q, alt)
        x, y, ok = gpos(v, lo, la, h)
        if ok:
            seg.append((x, y))
        elif seg:
            stroke(img, seg, col, width, a); seg = []
    stroke(img, seg, col, width, a)


def pulse(img, v, p0, p1, q, col, r=13, alt=.16, txt=None):
    lo, la, h = gc_pt(p0, p1, q % 1.0, alt)
    x, y, ok = gpos(v, lo, la, h)
    if ok:
        put(img, orb(col, r), x, y)
        if txt:
            ImageDraw.Draw(img).text((x, y), txt, font=mk.MONT(int(r * 1.25), 900), anchor="mm", fill=NAVY)


@lru_cache(32)
def orb(col, r):
    """glossy sphere with a glow"""
    n = r * 6; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); c = n / 2
    d = np.hypot(xx - c, yy - c); o = np.zeros((n, n, 4), np.float32)
    lum = np.clip(1.25 - np.hypot(xx - c + r * .35, yy - c + r * .4) / (r * 1.55), .25, 1.3)
    spec = np.exp(-((xx - c + r * .35) ** 2 + (yy - c + r * .42) ** 2) / (r * r * .06))
    body = np.clip(r - d + .5, 0, 1)
    gl = np.exp(-np.clip(d - r, 0, None) / (r * .5)) * .6
    for k in range(3):
        o[..., k] = np.where(body > 0, np.clip(col[k] * lum + 230 * spec, 0, 255), col[k])
    o[..., 3] = np.clip(np.maximum(body, gl), 0, 1) * 255
    e = np.clip((c - d) / (r * .6), 0, 1); o[..., 3] *= e
    return Image.fromarray(o.astype(np.uint8), "RGBA")


def pin(img, v, lon, lat, name, col, t, a, h=HT, dy=-118, size=None):
    x, y, ok = gpos(v, lon, lat, h)
    k = ramp(t, a - .1, a + .12)
    if ok and k > 0:
        radar(img, x, y, t, col, 1.1, 90); mk.put_pin(img, x, y, k, col, t, a)
        if name:
            pill_xy(img, name, size or (32 if WIDE else 38), col if col != RED else WHITE, x, y + dy, k, pop(t, a))


@lru_cache(64)
def big_num(n, col):
    f = "y" if col == YELLOW else "c" if col == CYAN else "g"
    return rich_sprite("{%s}%s" % (f, n), 230 if WIDE else 220, 950, 16)


def counter(img, n, t, t_last, y=None, col=YELLOW, k=1.0, x=None):
    put(img, big_num(n, col), x or (TW[0] if WIDE else W / 2), y or (520 if WIDE else 505), k, pop(t, t_last, .22, .22))


def photo_shot(name, w, h, p0, p1, z=(1.0, 1.06), dur=3.0, cred=True, label=None):
    """big moving photo: 16:9 full-bleed; 9:16 a tall band (h px) over its own blurred copy. p0→p1 = pan (0..1 centre)"""
    def fn(img, t, k, a, t1=None):
        im = S.photo(name); q = min(1.0, max(0.0, (t - a) / dur))
        bw, bh = (W, H) if WIDE else (W, h)
        px, py = lerp(p0[0], p1[0], q), lerp(p0[1], p1[1], q)
        sc = max(bw / im.width, bh / im.height) * lerp(z[0], z[1], q)
        cw, ch = bw / sc, bh / sc
        x0 = min(max(px * im.width - cw / 2, 0), im.width - cw); y0 = min(max(py * im.height - ch / 2, 0), im.height - ch)
        pic = im.resize((bw, bh), Image.LANCZOS if sc < 1 else Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)).convert("RGBA")
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 255)) if bh >= H else S.blurred_bg(name, .45).copy()
        top = 0 if bh >= H else (H - bh) // 2 + 40
        lay.alpha_composite(pic, (0, top))
        if bh < H:
            d = ImageDraw.Draw(lay)
            d.rectangle((0, top - 5, W, top), fill=ORANGE); d.rectangle((0, top + bh, W, top + bh + 5), fill=ORANGE)
        lay.alpha_composite(shade_band(True, 330 if WIDE else 620, 190))
        lay.alpha_composite(shade_band(False, 260 if WIDE else 420, 190), (0, H - (260 if WIDE else 420)))
        if k < 1:
            lay.putalpha(int(255 * k))
        img.alpha_composite(lay)
        flash(img, t, a, .28, 170)
        if cred:
            sp = rich_sprite("REAL PHOTO · New Delhi, 12–13 Sep 2026 · Photo: PIB", 20 if WIDE else 24, 750, 4)
            put(img, sp, W - sp.width / 2 if WIDE else W / 2, H - 28 if WIDE else 1700, .92 * k)
    return fn


@lru_cache(32)
def flag_tile(c, w=214):
    h = w * 3 // 4; n = 3
    f = Image.open(os.path.join(S.EP_DIR, "assets", "flags", c + ".png")).convert("RGB").resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w * n, h * n), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * n - 1, h * n - 1), 16 * n, fill=255)
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((26, 36, 34 + w, 44 + h), 20, fill=(0, 0, 0, 210))
    s = s.filter(ImageFilter.GaussianBlur(9)); ImageDraw.Draw(s).rounded_rectangle((26, 26, 33 + w, 33 + h), 20, fill=(255, 255, 255, 255))
    s.paste(f, (30, 30), m.resize((w, h), Image.LANCZOS))
    return s


def crop_shot(name, cx, cy, cw):
    """full-screen crop, cw source pixels wide, centred on (cx, cy)"""
    im = S.photo(name); ch = cw * H / W
    if ch > im.height:
        ch = im.height; cw = ch * W / H
    x0 = min(max(cx - cw / 2, 0), im.width - cw); y0 = min(max(cy - ch / 2, 0), im.height - ch)
    r = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    a = np.asarray(r); b = cv2.GaussianBlur(a, (0, 0), 3)
    return Image.fromarray(cv2.addWeighted(a, 1.55, b, -.55, 0)).convert("RGBA")


def donut(img, x, y, r, f, col, big, small, t, t0):
    pts = lambda f1: [(x + r * math.sin(2 * math.pi * f1 * i / 120), y - r * math.cos(2 * math.pi * f1 * i / 120)) for i in range(121)]
    k = ramp(t, t0, t0 + .2)
    if k <= 0:
        return
    q = ease_out(ramp(t, t0, t0 + 1.2)); stroke(img, pts(1), (64, 84, 136), 46, .7 * k, False); stroke(img, pts(max(.01, f * q)), col, 50, k)
    put(img, rich_sprite(big, 120, 950, 14), x, y - 6, k, pop(t, t0)); put(img, rich_sprite(small, 62, 900, 10), x, y + r + 95, k)


def hold(fn, ref, until=None):
    """custom background drawn from the very start of the scene (no fade)"""
    def f(img, t, k, a):
        r = T(ref) if ref is not None else 0
        fn(img, t, min(1.0, ramp(t, r - .15, r + .05)) if r else 1.0, r)
    return custom(-0.0 if False else 0.0, f, until)


TX = TW[0] if WIDE else W / 2


def col_of(n, i=0):
    return SAFF if n == "India" else ((GOLD if i % 2 else AMBER) if i < 5 else AUG)


def members(h=HT, n=11):
    return {m: (h, col_of(m, i), 1) for i, m in enumerate(M11) if i < n}


def head(img, markup, y, size, t, a, k=1.0, x=None, mw=None):
    """pop-in headline; y / size = (16:9, 9:16)"""
    n = 0 if WIDE else 1
    sp = rich_sprite(markup, size[n], 950, 14)
    if k > 0:
        lim = (mw or (TW[1] if WIDE else 960)) / max(1, sp.width - 60)
        put(img, sp, x or TX, y[n], k, min(pop(t, a), lim * 1.03) if lim < 1.2 else pop(t, a))


def badge(img, text, y, t, a, bg=WHITE, size=(42, 48), x=None):
    n = 0 if WIDE else 1
    pill_xy(img, text, size[n], bg, x or TX, y[n], ramp(t, a, a + .15), pop(t, a))


def label(img, v, n, d, t, r, h=HT, dy=-10, size=None, col=None):
    lab, lo, la, _ = d[n]; x, y, ok = gpos(v, lo, la, h * 1.1)
    if ok and (980 < x < 1890 if WIDE else 60 < x < 1020):
        pill_xy(img, lab, size or (27 if WIDE else 32), col or (ORANGE if n == "India" else WHITE), x, y + dy, ramp(t, r, r + .12), pop(t, r, .25, .25))


def dim(img, a):
    img.alpha_composite(Image.new("RGBA", (W, H), (4, 10, 30, int(255 * a))))


# ── the dollar note (own illustration, not a copy of a real note) ───────
NW, NH = 860, 400


@lru_cache(1)
def note_face():
    s = 2; w, h = NW * s, NH * s
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.zeros((h, w, 3), np.float32)
    g = .5 + .5 * np.sin(np.hypot(xx - w / 2, (yy - h / 2) * 1.6) / 9) * .16
    g += .06 * np.sin(xx / 23 + 3 * np.sin(yy / 61)) + .05 * np.sin(yy / 13 + 3 * np.sin(xx / 97))
    lo, hi = np.array([92, 146, 104], np.float32), np.array([226, 240, 212], np.float32)
    a[:] = lo + (hi - lo) * np.clip(g + .18, 0, 1)[..., None]
    a *= (1.08 - .22 * (yy / h))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im); D = (18, 74, 44)
    d.rounded_rectangle((22, 22, w - 22, h - 22), 26, outline=D, width=16); d.rounded_rectangle((52, 52, w - 52, h - 52), 18, outline=D, width=5)
    d.ellipse((w / 2 - 270, h / 2 - 270, w / 2 + 270, h / 2 + 270), fill=(34, 104, 64), outline=(236, 246, 226), width=14)
    d.ellipse((w / 2 - 236, h / 2 - 236, w / 2 + 236, h / 2 + 236), outline=(236, 246, 226), width=4)
    d.text((w / 2, h / 2 + 2), "$", font=mk.MONT(410, 900), anchor="mm", fill=(244, 250, 236))
    for x, y in ((165, 150), (w - 165, 150), (165, h - 150), (w - 165, h - 150)):
        d.text((x, y), "$", font=mk.MONT(150, 900), anchor="mm", fill=D)
    for x in (365, w - 365):
        d.text((x, h / 2), "DOLLAR", font=mk.MONT(58, 900), anchor="mm", fill=D)
    im = im.resize((NW, NH), Image.LANCZOS)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=255); im.putalpha(m.resize((NW, NH), Image.LANCZOS))
    return im


@lru_cache(1)
def shards():
    """[(sprite, cx, cy, dx, dy, rot, z)] — Voronoi pieces, small near the hit point"""
    rng = np.random.default_rng(9); hx, hy = NW * .53, NH * .46; pts = []
    for r, n in ((60, 6), (150, 9), (290, 12), (440, 10)):
        for i in range(n):
            th = 2 * math.pi * (i + rng.uniform(-.3, .3)) / n; rr = r * rng.uniform(.8, 1.2)
            x, y = hx + rr * math.cos(th), hy + rr * math.sin(th) * .75
            if -20 < x < NW + 20 and -20 < y < NH + 20:
                pts.append((x, y))
    P = np.array(pts, np.float32); yy, xx = np.mgrid[0:NH, 0:NW].astype(np.float32)
    jx = xx + 6 * np.sin(yy / 17); jy = yy + 6 * np.sin(xx / 19)
    lab = np.argmin((jx[..., None] - P[:, 0]) ** 2 + (jy[..., None] - P[:, 1]) ** 2, -1)
    face = np.asarray(note_face()); out = []
    for i in range(len(P)):
        m = (lab == i).astype(np.uint8) * 255
        ys, xs = np.nonzero(m)
        if len(ys) < 60:
            continue
        y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
        c = face[y0:y1, x0:x1].copy(); mm = cv2.GaussianBlur(m[y0:y1, x0:x1], (3, 3), 0)
        e = cv2.erode(m[y0:y1, x0:x1], np.ones((5, 5), np.uint8)); rim = (e == 0)
        c2 = c.copy(); c2[rim, :3] = np.clip(c2[rim, :3].astype(int) + 70, 0, 255)
        fa = np.minimum(face[y0:y1, x0:x1, 3], mm)
        c2[..., 3] = fa; c[..., 3] = np.minimum(face[y0:y1, x0:x1, 3], m[y0:y1, x0:x1])
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; ux, uy = cx - hx, cy - hy; n = math.hypot(ux, uy) + 1
        s = rng.uniform(.6, 1.4)
        out.append((Image.fromarray(c), Image.fromarray(c2), cx, cy, ux / n * (70 + .42 * n) * s, uy / n * (90 + .62 * n) * s, rng.uniform(-70, 70), rng.uniform(-.25, .6)))
    return out


CV = (1300, 900)


def note(img, x, y, e, scale=1.0, yaw=0.0, pitch=0.0, glow=None):
    """e = 0 whole … 1 fully shattered; yaw / pitch (rad) tilt the sheet in 3D"""
    lay = Image.new("RGBA", CV, (0, 0, 0, 0)); ox, oy = (CV[0] - NW) / 2, (CV[1] - NH) / 2
    if e <= 0:
        lay.alpha_composite(note_face(), (int(ox), int(oy)))
    else:
        for c, c2, cx, cy, dx, dy, rot, z in sorted(shards(), key=lambda s: s[7]):
            sp = c2.rotate(rot * e, resample=Image.BICUBIC, expand=True); q = 1 + z * e
            if abs(q - 1) > .01:
                sp = sp.resize((max(1, int(sp.width * q)), max(1, int(sp.height * q))), Image.BILINEAR)
            px, py = int(ox + cx + dx * e - sp.width / 2), int(oy + cy + dy * e - sp.height / 2)
            big_ = Image.new("RGBA", CV, (0, 0, 0, 0)) if px < 0 or py < 0 else None
            if big_ is not None:
                big_.paste(sp, (px, py)); lay.alpha_composite(big_)
            else:
                lay.alpha_composite(sp, (px, py))
    a = np.asarray(lay).astype(np.float32); al = a[..., 3:] / 255; a[..., :3] *= al
    a = np.clip(a, 0, 255).astype(np.uint8)
    f = 1700.0; cw, ch = CV; pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        X, Y, Z = sx * cw / 2, sy * ch / 2, 0
        X, Z = X * math.cos(yaw), X * math.sin(yaw); Y, Z = Y * math.cos(pitch) - Z * math.sin(pitch), Y * math.sin(pitch) + Z * math.cos(pitch)
        q = f / (f + Z) * scale; pts.append((x + X * q, y + Y * q))
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (cw, 0), (cw, ch), (0, ch)]), np.float32(pts))
    o = cv2.warpPerspective(a, M, (W, H), flags=cv2.INTER_LINEAR)
    A = o[..., 3]; sh = cv2.warpAffine(cv2.resize(cv2.GaussianBlur(cv2.resize(A, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 6), (W, H)), np.float32([[1, 0, 14], [0, 1, 34]]), (W, H))
    img.paste((0, 0, 0, 255), (0, 0), Image.fromarray(cv2.convertScaleAbs(sh, alpha=.6)))
    if glow:
        g = cv2.resize(cv2.GaussianBlur(cv2.resize(A, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H))
        img.paste(glow + (255,), (0, 0), Image.fromarray(cv2.convertScaleAbs(g, alpha=.8)))
    b = np.asarray(img)[..., :3]; ia = 255 - A
    rgb = cv2.add(cv2.multiply(b, cv2.merge([ia, ia, ia]), scale=1 / 255), o[..., :3])
    img.paste(Image.fromarray(rgb), (0, 0))


def cracks(img, x, y, scale, q):
    """white-hot crack lines from the hit point just before the break"""
    rng = np.random.default_rng(3)
    for i in range(9):
        th = 2 * math.pi * i / 9 + rng.uniform(-.2, .2); p = [(x + 26 * scale, y - 16 * scale)]
        for j in range(5):
            r = rng.uniform(45, 95) * scale; th += rng.uniform(-.5, .5); p.append((p[-1][0] + r * math.cos(th), p[-1][1] + r * .6 * math.sin(th)))
        n = max(2, int(math.ceil(q * 6)))
        ImageDraw.Draw(img).line([(int(a), int(b)) for a, b in p[:n]], fill=(12, 40, 26, 255), width=5, joint="curve")


def flag_ring(img, t, cx, cy, rx, ry, front, k=1.0, speed=.55, size=1.0):
    """the 11 flags orbiting; front=False draws the far half"""
    it = []
    for i, (n, d) in enumerate(M11.items()):
        th = 2 * math.pi * i / 11 + t * speed; z = math.sin(th)
        if (z > 0) == front:
            it.append((z, d[3], cx + rx * math.cos(th), cy + ry * z))
    for z, c, x, y in sorted(it):
        put(img, flag_tile(c, 200), x, y, k * lerp(.72, 1, (z + 1) / 2), size * lerp(.55, 1.0, (z + 1) / 2))


# ════════════════════════════════════════════════════════════════════════
#  scenes
# ════════════════════════════════════════════════════════════════════════
def hook(img, t, k, a):
    d, b, c = T(("hook", 1)), T(("hook", 1, .95)), T(("hook", 3)) - .05
    v = view(55 + 9 * t, 16, 2.75, w=(.70, .53), t=(.5, .54))
    draw_globe(img, v, members()); dim(img, .34)
    cx, cy = (.70 * W, .54 * H) if WIDE else (W / 2, 1035); sc = .94 if WIDE else .97
    e = 0 if t < b else ease_out((t - b) / .55) * .82 + .05 * (t - b)
    hold_ = ramp(t, c, c + .3)
    rx, ry = (560, 330) if WIDE else (400, 385)
    flag_ring(img, t, cx, cy, rx, ry, False)
    sh = 9 * math.sin(t * 70) * ramp(t, d, b) * (t < b)
    note(img, cx + sh, cy, e, sc * (1 + .05 * math.sin(t * 2)), .42 * math.sin(t * 1.5 - .5), .16 * math.sin(t * 1.9 + .6), (255, 60, 40) if t > d else (60, 220, 130))
    if d - .05 < t < b:
        cracks(img, cx + sh, cy, sc, ramp(t, d - .05, b))
    flag_ring(img, t, cx, cy, rx, ry, True)
    if t >= b:
        shockwave(img, cx, cy, t, b, RED, 760, .7); flash(img, t, b, .3, 190)
    if t < c:
        head(img, "Kya {y}BRICS{/}, {g}DOLLAR{/} ko|{r}KHATAM{/} karega?", (400, 385), (92, 108), t, -.1 if t < b else b)
    else:
        head(img, "{y}SACH{/} suno!", (400, 385), (170, 178), t, c); flash(img, t, c, .22, 120)
        put(img, rich_sprite("{o}?", 420, 950, 22), cx, cy, 1, pop(t, c, .4, .35) + .04 * math.sin(t * 9))


# 2 — BRIC: four 3D blocks flip from letter to flag
@lru_cache(64)
def block(ch, col, w=216, h=264, flag=None):
    dp = 26; s = Image.new("RGBA", (w + dp + 60, h + dp + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    dk = tuple(int(c * .45) for c in col)
    for i in range(dp, 0, -1):
        d.rounded_rectangle((20 + i, 20 + i, 20 + i + w, 20 + i + h), 30, fill=dk if i > 2 else tuple(int(c * .6) for c in col))
    if flag:
        m = Image.new("L", (w + 1, h + 1), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), 30, fill=255)
        f = Image.open(os.path.join(S.EP_DIR, "assets", "flags", flag + ".png")).convert("RGB")
        d.rounded_rectangle((20, 20, 20 + w, 20 + h), 30, fill=(250, 251, 255)); fw = w - 26; fh = fw * 3 // 4
        s.paste(f.resize((fw, fh), Image.LANCZOS), (33, 34)); d.rectangle((33, 34, 32 + fw, 33 + fh), outline=(190, 200, 215), width=2)
        ft = mk.MONT(44, 900)
        while ft.getlength(ch) > w - 24:
            ft = mk.MONT(ft.size - 2, 900)
        d.text((20 + w / 2, 34 + fh + (h - fh - 14) / 2), ch, font=ft, anchor="mm", fill=NAVY)
    else:
        g = Image.new("L", (1, h + 1)); g.putdata([int(255 - 90 * i / h) for i in range(h + 1)])
        m = Image.new("L", (w + 1, h + 1), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w, h), 30, fill=255)
        hi = Image.new("RGB", (w + 1, h + 1), tuple(min(255, int(c * 1.12) + 14) for c in col)); lo = Image.new("RGB", hi.size, tuple(int(c * .74) for c in col))
        s.paste(Image.composite(hi, lo, g.resize(hi.size)), (20, 20), m)
        d.rounded_rectangle((24, 24, 16 + w, 16 + h), 27, outline=tuple(min(255, c + 70) for c in col), width=4)
        d.text((20 + w / 2 + 5, 20 + h / 2 + 7), ch, font=mk.MONT(210, 900), anchor="mm", fill=dk); d.text((20 + w / 2, 20 + h / 2), ch, font=mk.MONT(210, 900), anchor="mm", fill=WHITE)
    return s


LCOL = {"B": (30, 168, 92), "R": (52, 96, 214), "I": (240, 128, 34), "C": (216, 44, 52), "S": (232, 172, 24)}


def put_block(img, l, x, y, t, land, flip=None, name=None, fl=None, sc=1.0, drop=700):
    q = ramp(t, land, land + .34)
    if q <= 0:
        return
    yy = y - drop * (1 - ease_out(q)) ** 2 + (14 * math.sin((t - land - .34) * 26) * math.exp(-(t - land - .34) * 9) if q >= 1 else 0)
    ph = ease(ramp(t, flip - .12, flip + .28)) * math.pi if flip is not None else 0
    sp = block(l, LCOL[l]) if ph < math.pi / 2 else block(name, LCOL[l], flag=fl)
    ws = max(.04, abs(math.cos(ph))); zz = sc * (1 + .14 * math.sin(ph))
    r = sp.resize((max(2, int(sp.width * ws * zz)), max(2, int(sp.height * zz))), Image.LANCZOS)
    put(img, r, x, yy, min(1, q * 4))


@lru_cache(1)
def report():
    w, h = 470, 600; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((44, 56, 44 + w, 56 + h), 14, fill=(0, 0, 0, 190))
    s = s.filter(ImageFilter.GaussianBlur(16)); d = ImageDraw.Draw(s); d.rounded_rectangle((40, 40, 40 + w, 40 + h), 14, fill=(252, 251, 246)); d.rectangle((40, 40, 40 + w, 112), fill=NAVY)
    d.text((40 + w / 2, 76), "GOLDMAN SACHS · 2001", font=mk.MONT(30, 850), anchor="mm", fill=WHITE)
    for i, l in enumerate(("Building Better", "Global Economic")):
        d.text((74, 168 + i * 48), l, font=mk.MONT(42, 800), anchor="lm", fill=NAVY)
    d.text((74, 292), "BRICs", font=mk.MONT(104, 900), anchor="lm", fill=(220, 90, 20)); d.text((74, 374), "Jim O'Neill", font=mk.MONT(38, 850), anchor="lm", fill=(80, 92, 124))
    for i in range(5):
        d.rounded_rectangle((74, 430 + i * 36, 74 + (400 if i % 3 != 2 else 260), 442 + i * 36), 6, fill=(208, 212, 222))
    return s.rotate(5, expand=True, resample=Image.BICUBIC)


BR4 = [("B", "BRAZIL", "br"), ("R", "RUSSIA", "ru"), ("I", "INDIA", "in"), ("C", "CHINA", "cn")]


def bric(img, t, k, a):
    v = cam_at([(a - .2, view(-60, 10, 2.9, w=(.68, .95), t=(.5, .93))), (T(("end", "bric")), view(108, 24, 2.9, w=(.68, .95), t=(.5, .93)), 1)], t)
    bt = [T(("bric", i)) for i in (2, 3, 4, 5)]
    u = {n: (HT * 1.5 * spring((t - r) / .5), col_of(n, i), min(1, max(0, (t - r) * 4))) for i, (n, r) in enumerate(zip(M11, bt)) if t > r}
    draw_globe(img, v, u); dust(img, t, 40)
    q = ease_out(ramp(t, a - .05, a + .4)); rp = report()
    if WIDE:
        put(img, rp, lerp(-300, 400, q), 610, q, 1.05)
        head(img, "{o}2001{/}: naam mila", (125, 0), (92, 0), t, a, k, x=640)
        xs, y, sc = [900 + i * 268 for i in range(4)], 470, 1.08
    else:
        head(img, "{o}2001{/} mein|naam mila…", (0, 400), (0, 104), t, a, k)
        put(img, rp, W / 2, lerp(2100, 860, q), q, .98)
        up = ease(ramp(t, a + 1.45, a + 1.9)); xs, y, sc = [W / 2 + (i - 1.5) * 254 - 4 for i in range(4)], 1410, 1.0
    for i, (l, n, f) in enumerate(BR4):
        put_block(img, l, xs[i], y, t, a + 1.25 + i * .13, bt[i], n, f, sc)
    b = T(("bric", 1)); shockwave(img, xs[1] + 130, y, t, b, YELLOW, 560, .5)


# 3 — what: ring = share of the world's people
def what(img, t, k, a):
    c = T(("what", 2)) - .35; v = view(52 + 14 * (t - a), 18, 3.3, t=(.5, .56)); q0 = ramp(t, a, a + .8)
    draw_globe(img, v, {n: (h * spring(q0) if q0 < 1 else h, cc, 1) for n, (h, cc, m) in members().items()})
    R = 1.25 * min(W, H) / math.sqrt(3.3 ** 2 - 1) + 52; x, y = v["cx"] * W, v["cy"] * H; q = ease_out(ramp(t, c, c + 1.2)); f = .495 * q
    P = lambda f0, f1: [(x + R * math.sin(2 * math.pi * lerp(f0, f1, i / 120)), y - R * math.cos(2 * math.pi * lerp(f0, f1, i / 120))) for i in range(121)]
    stroke(img, P(0, 1), (70, 90, 140), 22, .55, False)
    if f > .01:
        stroke(img, P(0, f), ORANGE, 26, 1)
    head(img, "{y}UBHARTI{/} (emerging)|economies ka group", (270, 385), (72, 86), t, a, k)
    if t > c:
        put(img, rich_sprite("{o}%.1f%%" % (49.5 * q), 200 if WIDE else 190, 950, 16), TX, 560 if WIDE else 1590, 1, pop(t, c)); head(img, "duniya ki aabadi", (730, 1725), (70, 72), t, c + .2, ramp(t, c + .2, c + .4))


# 4 — why: the scale of world decisions levels out
@lru_cache(1)
def pan_sprite():
    w, h = 340, 110; n = 2; s = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.chord((0, -h * n + 40, w * n - 1, h * n - 10), 0, 180, fill=(196, 134, 40)); d.chord((26, -h * n + 60, w * n - 60, h * n - 40), 20, 160, fill=(236, 178, 70))
    d.ellipse((0, 0, w * n - 1, 76), fill=(255, 214, 110), outline=(150, 96, 20), width=5); d.ellipse((34, 14, w * n - 35, 62), fill=(206, 146, 48))
    return s.resize((w, h), Image.LANCZOS)


@lru_cache(4)
def weight(txt, w=290, h=170):
    s = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    for i in range(24, 0, -1):
        d.rounded_rectangle((6 + i, 6 + i, 6 + i + w - 12, 6 + i + h - 12), 26, fill=(36, 56, 110))
    d.rounded_rectangle((6, 6, w - 6, h - 6), 26, fill=(88, 128, 220), outline=(160, 190, 255), width=4)
    for i, l in enumerate(txt.split("|")):
        d.text((w / 2, h / 2 + (i - .5) * 48), l, font=mk.MONT(36, 900), anchor="mm", fill=WHITE)
    return s


def why(img, t, k, a):
    b, c = T(("why", 1)), T(("why", 2)); img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 60)
    cx, cy = (1330, 330) if WIDE else (W / 2, 760); L = 330 if WIDE else 345; drop = [b + .35 + i * .28 for i in range(5)]
    n = sum(ease_out(ramp(t, r + .22, r + .55)) for r in drop) / 5
    th = math.radians(15) * (1 - n) + math.radians(2.2) * math.sin((t - c) * 5) * math.exp(-max(0, t - c) * 1.6) * (t > drop[-1] + .4)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); base = cy + 700 if WIDE else cy + 740
    for i in range(24):                                                    # brass column + foot
        q = i / 23; cc = tuple(int(lerp(120, 255, math.sin(math.pi * (.12 + .76 * q))) * m) for m in (1, .74, .3))
        d.line((cx - 15 + i * 1.3, cy, cx - 15 + i * 1.3, base - 40), fill=cc, width=2)
    d.ellipse((cx - 170, base - 66, cx + 170, base + 14), fill=(150, 98, 26)); d.ellipse((cx - 160, base - 78, cx + 160, base - 10), fill=(240, 186, 84))
    e = [(cx - L * math.cos(th), cy + L * math.sin(th)), (cx + L * math.cos(th), cy - L * math.sin(th))]
    d.line(e, fill=(140, 92, 24), width=34); d.line([(p[0], p[1] - 6) for p in e], fill=(255, 206, 104), width=16)
    hang = 400
    for x, y in e:
        for s in (-1, 1):
            d.line((x, y, x + s * 158, y + hang), fill=(236, 204, 140), width=5)
    img.alpha_composite(lay)
    for x, y in e + [(cx, cy)]:
        put(img, orb(GOLD, 26), x, y)
    ps = pan_sprite()
    put(img, weight("DEVELOPED|ECONOMIES"), e[0][0] + 10, e[0][1] + hang - 70); put(img, ps, e[0][0], e[0][1] + hang + 38)
    x, y = e[1]
    for i, (r, f) in enumerate(zip(drop, ("br", "ru", "in", "cn", "za"))):
        q = ramp(t, r, r + .3)
        if q > 0:
            ox, oy = ((-84, 0), (84, 0), (0, -26), (-50, -106), (52, -106))[i]
            put(img, flag_tile(f, 150), x + ox, y + hang - 46 + oy - 620 * (1 - q) ** 2 * (1 - q * .3), min(1, q * 3))
    put(img, ps, x, y + hang + 38)
    if t < c:
        head(img, "BRICS {y}kyun bana?", (300, 385), (92, 112), t, a, k)
        badge(img, "Duniya ke bade faisle", (470, 545), t, b, WHITE, (44, 50))
    else:
        head(img, "In deshon ki bhi|{y}AAWAAZ{/} ho!", (380, 420), (92, 108), t, c); shockwave(img, cx, cy, t, c, YELLOW, 500, .6)


# first summit
def first(img, t, k, a):
    c = a + 2.75; ek = (60.6, 56.84)
    v = cam_at([(a - .2, view(20, 24, 3.0)), (c - .2, view(44, 40, 2.6)), (c + 1.0, view(60, 48, 1.45, 30, 1.0, w=(.67, .6))), (c + 4, view(62, 49, 1.35, 32, 1.0, w=(.67, .6)))], t)
    u = members(n=4); u["Russia"] = (HT * (1 + .4 * ease(ramp(t, c, c + .5))), SAFF if t > c else GOLD, 1); u["India"] = (HT, SAFF, 1)
    draw_globe(img, v, u)
    if t < c:
        head(img, "{o}2006", (330, 0), (210, 0), t, a, k); badge(img, "BRIC: official group bana", (540, 0), t, a + 1.0)
    else:
        head(img, "{o}2009", (300, 0), (210, 0), t, c); head(img, "{y}PEHLI SUMMIT", (510, 0), (94, 0), t, c + .7, ramp(t, c + .7, c + .85)); badge(img, "Yekaterinburg, Russia", (660, 0), t, c + 1.0)
        pin(img, v, *ek, "Yekaterinburg", RED, t, c + .5, HT * 1.4); flash(img, t, c, .2, 90)


def trade(img, t, k, a):
    img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 60); b = T(("trade", 1)) - .55
    head(img, "{y}11 members{/} ka hissa", (150, 0), (92, 0), t, a, k, x=W / 2)
    donut(img, 560, 560, 230, .40, ORANGE, "40%", "duniya ki {o}GDP", t, a + .35); donut(img, 1360, 560, 230, .26, CYAN, "26%", "duniya ka {c}TRADE", t, b)


# three pillars rise and carry the roof
def pillars(img, t, k, a):
    img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 60)
    ts = [T(("pillars", 1)) + .1, T(("pillars", 3)) - .1, T(("pillars", 4)) - .1]
    head(img, "BRICS ke {y}3 PILLARS", (120, 0), (100, 0), t, a, k, x=W / 2)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); y1 = 960; rf = ease_out(ramp(t, ts[2] + .5, ts[2] + 1.0))
    d.polygon([(200, y1), (1720, y1), (1790, y1 + 70), (130, y1 + 70)], fill=(70, 88, 150))
    for i, (r, col) in enumerate(zip(ts, (YELLOW, CYAN, GREEN))):
        g = ease_out(ramp(t, r, r + .5)); x = 460 + i * 500; hh = 560 * g
        if g <= 0:
            continue
        for j in range(170):
            q = j / 169; f = (.42 + .7 * math.sin(math.pi * (.1 + .75 * (1 - q)))) * (1 - .16 * (math.sin(q * math.pi * 7) ** 2)); d.line((x - 85 + j, y1 - hh + 30, x - 85 + j, y1 - 26), fill=tuple(min(255, int(c * f)) for c in col))
        for yy in (y1 - hh, y1 - 30):
            d.rounded_rectangle((x - 112, yy, x + 112, yy + 32), 8, fill=tuple(min(255, int(c * 1.05)) for c in col))
    if rf > 0:
        o = -260 * (1 - rf); d.polygon([(250, 398 + o), (1670, 398 + o), (W / 2, 210 + o)], fill=(255, 176, 60, int(255 * rf))); d.rectangle((250, 368 + o, 1670, 400 + o), fill=(230, 140, 34, int(255 * rf)))
    img.alpha_composite(lay)
    if rf > .5:
        put(img, rich_sprite("BRICS", 84, 950, 12), W / 2, 312, ramp(t, ts[2] + .8, ts[2] + 1.0))
    for i, (r, l1) in enumerate(zip(ts, ("Politics &|Security", "Economy &|Finance", "People to|People"))):
        q = ramp(t, r + .15, r + .35)
        if q > 0:
            put(img, info(l1, (YELLOW, CYAN, GREEN)[i]), 460 + i * 500, 690, q, pop(t, r + .15, .3, .25))


@lru_cache(8)
def info(txt, col):
    s = Image.new("RGBA", (420, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((6, 6, 413, 213), 34, fill=(252, 253, 255, 252), outline=col, width=9)
    for i, l in enumerate(txt.split("|")):
        d.text((210, 72 + i * 76), l, font=mk.MONT(62, 900), anchor="mm", fill=NAVY)
    return s


# 5 — the S arrives
def sa(img, t, k, a):
    b = T(("sa", 2)); v = cam_at([(a - .3, view(50, 12, 2.7, t=(.5, .62))), (a + .9, view(25, -20, 1.45, 28, 1.0, w=(.67, .60), t=(.5, .66))), (a + 3.5, view(26, -23, 1.3, 32, 1.0, w=(.67, .60), t=(.5, .66)))], t)
    u = members(n=4); q = (t - a - .35) / .6
    if q > 0:
        u["South Africa"] = (HT * 1.6 * spring(q), SAFF, min(1, q * 3))
    draw_globe(img, v, u)
    x, y, ok = gpos(v, 24, -29, HT * 1.6)
    if ok and t > a + .4:
        radar(img, x, y, t, YELLOW, 1.0, 130); put(img, flag_tile("za", 200), x, y - 130, ramp(t, a + .5, a + .65), pop(t, a + .5)); pill_xy(img, "SOUTH AFRICA", 34 if WIDE else 42, WHITE, x, y - 10, ramp(t, a + .5, a + .65), pop(t, a + .5))
    sc = .62 if WIDE else .82; st = 164 if WIDE else 202; x0 = (470 if WIDE else W / 2) - 2 * st; yb = 330 if WIDE else 560
    sh = ease_out(ramp(t, b - .1, b + .1))
    for i, l in enumerate("BRIC"):
        put_block(img, l, x0 + (i + .5 * (1 - sh)) * st, yb, t, a - .6, sc=sc)
    put_block(img, "S", x0 + 4 * st, yb, t, b - .1, sc=sc, drop=1100)
    if t > b + .2:
        shockwave(img, x0 + 4 * st, yb, t, b + .2, YELLOW, 420, .6); flash(img, t, b + .2, .22, 120)
    head(img, "{o}2010", (560, 350), (150, 150), t, a + .1, ramp(t, a + .1, a + .25))
    if t > b + .3:
        head(img, "BRIC + S = {y}BRICS!", (740, 1660), (84, 108), t, b + .3)


# 6 — the New Development Bank
@lru_cache(1)
def bank_sprite():
    n, w, h = 2, 640, 470; s = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0)); d = ImageDraw.Draw(s); R = lambda x0, y0, x1, y1, f: d.rectangle((x0 * n, y0 * n, x1 * n, y1 * n), fill=f)
    d.polygon([(320 * n, 6 * n), (620 * n, 134 * n), (20 * n, 134 * n)], fill=(244, 238, 222)); d.polygon([(320 * n, 36 * n), (540 * n, 122 * n), (100 * n, 122 * n)], fill=(206, 196, 170))
    d.ellipse((288 * n, 58 * n, 352 * n, 122 * n), fill=GOLD, outline=(150, 96, 20), width=6)
    R(20, 134, 620, 176, (250, 245, 232)); R(20, 168, 620, 178, (190, 180, 154)); R(44, 178, 596, 400, (54, 70, 116))
    d.text((320 * n, 154 * n), "NEW DEVELOPMENT BANK", font=mk.MONT(34 * n, 900), anchor="mm", fill=NAVY)
    for i in range(6):
        x = 62 + i * 92
        for j in range(56 * n):
            q = j / (56 * n); f = .62 + .38 * math.sin(math.pi * (.15 + .7 * (1 - q))) - .06 * (math.sin(q * math.pi * 6) ** 2); d.line((x * n + j, 192 * n, x * n + j, 388 * n), fill=(int(252 * f), int(246 * f), int(230 * f)))
        R(x - 8, 178, x + 64, 194, (250, 245, 232)); R(x - 8, 386, x + 64, 402, (236, 228, 208))
    for i, x in enumerate((36, 18, 0)):
        R(x, 402 + i * 22, w - x, 424 + i * 22, tuple(c - i * 18 for c in (240, 233, 214)))
    return s.resize((w, h), Image.LANCZOS)


@lru_cache(4)
def infra(kind, col):
    w, h, n = 300, 320, 2; s = Image.new("RGBA", (w * n, h * n), (0, 0, 0, 0)); d = ImageDraw.Draw(s); L = lambda *p: [v * n for v in p]
    d.rounded_rectangle(L(0, 0, w - 1, h - 1), 38 * n, fill=(250, 251, 255, 252)); d.rounded_rectangle(L(0, 240, w - 1, h - 1), 38 * n, fill=col); d.rectangle(L(0, 240, w - 1, 275), fill=col)
    d.text((w * n / 2, 280 * n), kind, font=mk.MONT(46 * n, 900), anchor="mm", fill=NAVY)
    if kind == "ROAD":
        d.polygon(L(122, 40, 178, 40, 262, 222, 38, 222), fill=(58, 66, 90))
        for y0, y1, z in ((50, 78, 3), (98, 136, 5), (160, 210, 8)):
            d.polygon(L(150 - z, y0, 150 + z, y0, 150 + z + 2, y1, 150 - z - 2, y1), fill=YELLOW)
    elif kind == "METRO":
        d.rounded_rectangle(L(82, 34, 218, 196), 34 * n, fill=(60, 120, 230)); d.rounded_rectangle(L(100, 62, 200, 122), 14 * n, fill=(206, 232, 255)); d.rectangle(L(82, 140, 218, 150), fill=WHITE)
        for x in (112, 188):
            d.ellipse(L(x - 13, 158, x + 13, 184), fill=YELLOW)
        d.line(L(100, 198, 66, 226), fill=NAVY, width=9 * n); d.line(L(200, 198, 234, 226), fill=NAVY, width=9 * n)
    else:
        for p in ((150, 28, 96, 224), (150, 28, 204, 224), (120, 136, 192, 180), (180, 136, 108, 180), (84, 76, 216, 76), (96, 116, 204, 116), (136, 76, 178, 126), (164, 76, 122, 126)):
            d.line(L(*p), fill=NAVY, width=8 * n)
        d.polygon(L(238, 110, 212, 164, 234, 164, 222, 210, 264, 148, 240, 148), fill=ORANGE)
    return s.resize((w, h), Image.LANCZOS)


@lru_cache(8)
def coin(txt, r=34, col=GOLD):
    s = orb(col, r).copy(); d = ImageDraw.Draw(s); c = s.width / 2; d.ellipse((c - r + 5, c - r + 5, c + r - 5, c + r - 5), outline=tuple(int(v * .6) for v in col), width=3)
    f = mk.MONT(int(r * 1.15), 900)
    while f.getlength(txt) > r * 1.5:
        f = mk.MONT(f.size - 1, 900)
    d.text((c, c), txt, font=f, anchor="mm", fill=NAVY)
    return s


def bank(img, t, k, a):
    b, c = T(("bank", 1)) - .05, T(("bank", 2)) + .1
    draw_globe(img, view(40 + 5 * (t - a), 14, 2.2, w=(.5, 1.18), t=(.5, 1.12)), members()); dust(img, t, 40)
    if WIDE:
        bx, by, bs = 1330, 330, .92; T3 = [(1000 + i * 330, 800) for i in range(3)]
    else:
        bx, by, bs = W / 2, 830, 1.28; T3 = [(W / 2 + (i - 1) * 326, 1430) for i in range(3)]
    q = ramp(t, a + .1, a + .55)
    ws = [(T3[i], c + i * .5) for i in range(3)]
    for i, ((x, y), r) in enumerate(ws):
        g = ease(ramp(t, r - .3, r + .15))
        if g > 0:
            y0 = by + 235 * bs; pth = [(lerp(bx, x, ease(j / 40)), lerp(y0, y - 150, j / 40)) for j in range(41)]
            stroke(img, pth[:max(2, int(41 * g))], YELLOW, 9)
            if g >= 1:
                for j in range(2):
                    z = ((t * .9 + i * .3 + j * .5) % 1); X, Y = pth[int(40 * z)]; put(img, coin("$", 24), X, Y)
    put(img, bank_sprite(), bx, by + 500 * (1 - ease_out(q)), q, bs)
    for i, ((x, y), r) in enumerate(ws):
        put(img, infra(("ROAD", "METRO", "POWER")[i], (YELLOW, CYAN, GREEN)[i]), x, y, ramp(t, r, r + .12), pop(t, r, .3, .3) * (.95 if WIDE else 1))
    if t < b:
        head(img, "Apna {y}BANK{/} bhi!", (300, 385), (100, 124), t, a, k)
    else:
        head(img, "{y}NDB", (270, 360), (190, 170), t, b); head(img, "New Development Bank", (440, 490), (62, 66), t, b + .2, ramp(t, b + .2, b + .35))
    badge(img, "Infrastructure ke liye LOAN", (570, 1660), t, c, WHITE, (44, 50)); badge(img, "HQ kahan? Quiz mein batao!", (690, 1745), t, c + 1.2, YELLOW, (38, 40))


# emergency reserve
def reserve(img, t, k, a):
    img.paste(Image.fromarray(space()), (0, 0)); dust(img, t, 60); b = T(("reserve", 1)); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, (x, m) in enumerate(((1060, 7), (1240, 12), (1420, 17), (1600, 13), (1770, 8))):
        for j in range(m):
            q = ramp(t, b - .2 + j * .06 + i * .05, b + j * .06 + i * .05)
            if q <= 0:
                continue
            y = 930 - j * 38 - 500 * (1 - ease_out(q)); al = int(255 * min(1, q * 3)); d.ellipse((x - 84, y - 4, x + 84, y + 50), fill=(170, 108, 20, al)); d.rectangle((x - 84, y - 6, x + 84, y + 23), fill=(214, 148, 34, al))
            for z in range(-80, 84, 14):
                d.line((x + z, y + 4, x + z, y + 40 - abs(z) * .16), fill=(178, 116, 24, al), width=3)
            d.ellipse((x - 84, y - 32, x + 84, y + 22), fill=(255, 210, 96, al), outline=(196, 130, 26, al), width=4); d.text((x, y - 5), "$", font=mk.MONT(38, 900), anchor="mm", fill=(166, 104, 16, al))
    img.alpha_composite(lay); q = ease_out(ramp(t, b, b + 1.2))
    head(img, "Mushkil waqt ke liye", (230, 0), (72, 0), t, a, k)
    if t > b:
        head(img, "{o}$%d BILLION" % round(100 * q), (440, 0), (130, 0), t, b); head(img, "{y}EMERGENCY RESERVE", (610, 0), (78, 0), t, b + .9, ramp(t, b + .9, b + 1.1)); badge(img, "Contingent Reserve Arrangement", (740, 0), t, b + 1.3, WHITE, (38, 0))


# 7 — five become eleven
def eleven(img, t, k, a):
    e = T(("eleven", 1)); names = list(M11); r = lambda i: a + .35 + (i - 5) * (e - a - .3) / 6
    v = cam_at([(a - .2, view(20, 14, 2.9)), (a + .45, view(43, 16, 1.55, 18, .9, w=(.68, .56), t=(.5, .6))), (e - .75, view(47, 17, 1.55, 18, .9, w=(.68, .56), t=(.5, .6))), (e + .25, view(76, 14, 2.3, 8, .6, t=(.5, .6)))], t)
    u = members(n=5); n, last = 5, a
    for i, nm in enumerate(names[5:], 5):
        q = (t - r(i)) / .5
        if q > 0:
            n += 1; last = r(i); u[nm] = (HT * 1.3 * spring(q), AUG, min(1, q * 3))
    draw_globe(img, v, u)
    for i, nm in enumerate(names[5:], 5):
        if t > r(i):
            label(img, v, nm, M11, t, r(i), dy={"United Arab Emirates": 34, "Egypt": -34, "Saudi Arabia": 24}.get(nm, -14))
    head(img, "MEMBERS", (270, 350), (84, 92), t, a, k); counter(img, n, t, last, 480 if WIDE else 520, GREEN if n == 11 else YELLOW, k)
    if t > e:
        head(img, "{y}5{/}  >  {g}11", (700, 1590), (96, 124), t, e); shockwave(img, v["cx"] * W, v["cy"] * H, t, e, GREEN, 760, .8); flash(img, t, e, .22, 100)
    badge(img, "Official list", (840, 1710), t, e + .3, WHITE, (40, 46))


# 14 — the full list, one by one
def lst(img, t, k, a):
    txt = ["ब्राज़ील,", "रशिया,", "इंडिया,", "चाइना,", "साउथ अफ़्रीका,", "इजिप्ट,", "इथियोपिया,", "ईरान,", "यूएई,", "इंडोनेशिया…"]; tot = sum(map(len, txt)); last = T(("list", 6)); at_ = []; s = 0
    for w in txt:
        at_.append(a + (last - a - .1) * s / tot); s += len(w)
    at_.append(last); names = list(M11); keys = [(a - .2, view(-75, 5, 2.6, w=(.74, .53)))]
    for nm, r in zip(names, at_):
        _, lo, la, _ = M11[nm]; keys.append((r + .12, view(lo, la * .6, 2.8 if nm in ("Russia", "Brazil", "China") else 2.4, w=(.74, .53))))
    v = cam_at(keys, t); u = {}
    for i, (nm, r) in enumerate(zip(names, at_)):
        q = (t - r) / .45; cur = q > 0 and (i == 10 or t < at_[i + 1])
        u[nm] = (HT * (.35 + (1.3 if cur else .75) * spring(q)) if q > 0 else HT * .35, SAFF if cur else (GOLD if q > 0 else (96, 108, 140)), 1)
    draw_globe(img, v, u); head(img, "{y}11 MEMBERS{/} (official list)", (92, 0), (56, 0), t, a, k, x=610, mw=900)
    for i, (nm, r) in enumerate(zip(names, at_)):
        c, w_ = (i % 2, i // 2); x, y = 285 + c * 440, 215 + w_ * 143; q = ramp(t, r - .05, r + .12)
        if q > 0:
            cur = i == 10 or t < at_[i + 1]; put(img, name_row(M11[nm][0], M11[nm][3], cur), x + (220 if i == 10 else 0) * 0, y, q, pop(t, r, .25, .16))


@lru_cache(32)
def name_row(lab, f, cur):
    s = Image.new("RGBA", (424, 126), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((2, 2, 421, 123), 28, fill=(255, 255, 255, 252) if cur else (16, 32, 76, 240), outline=ORANGE if cur else (84, 116, 190), width=5)
    s.paste(Image.open(os.path.join(S.EP_DIR, "assets", "flags", f + ".png")).convert("RGB").resize((116, 87), Image.LANCZOS), (22, 20)); ft = mk.MONT(42, 900)
    while ft.getlength(lab) > 252:
        ft = mk.MONT(ft.size - 2, 900)
    d.text((156, 63), lab, font=ft, anchor="lm", fill=NAVY if cur else WHITE)
    return s


# 15 — Saudi Arabia: listed, not confirmed by itself
def saudi(img, t, k, a):
    b, c = T(("saudi", 2)) - .05, T(("saudi", 3)); v = cam_at([(a - .3, view(50, 16, 2.4)), (b + .5, view(45, 21, 1.2, 28, 1.0, w=(.68, .58))), (b + 5, view(47, 22, 1.05, 32, 1.0, w=(.68, .58)))], t)
    u = members(); fl = .5 + .5 * math.sin(t * 7); q = ramp(t, b, b + .3); gc = (92, 100, 122)
    u["Saudi Arabia"] = (HT * (1 + .5 * q), tuple(int(lerp(AUG[j], lerp(gc[j], YELLOW[j], fl), q)) for j in range(3)), 1); draw_globe(img, v, u)
    if t < b:
        head(img, "Par ek {y}TWIST{/}…", (400, 0), (120, 0), t, a, k); return
    head(img, "{y}SAUDI ARABIA", (250, 0), (98, 0), t, b); badge(img, "Official list mein: HAAN", (410, 0), t, b + .5, GREEN)
    x, y, ok = gpos(v, 45, 24, HT * 1.6)
    if ok:
        put(img, flag_tile("sa", 190), x, y - 90, ramp(t, b + .3, b + .45), pop(t, b + .3)); put(img, rich_sprite("{y}?", 150, 950, 14), x + 150, y - 120, ramp(t, c, c + .1), 1 + .08 * math.sin(t * 9))
    if t > c + .4:
        sp = S.x_stamp("KHUD CONFIRM NAHI KIYA"); put(img, sp, TX, 580, ramp(t, c + .4, c + .5), lerp(1.7, 1, ease_out((t - c - .4) / .2)) * min(1, 840 / sp.width))


def partners(img, t, k, a):
    b = T(("partners", 1)); v = cam_at([(a - .2, view(30, 18, 2.9)), (a + 3, view(78, 18, 2.6))], t); u = members(HT * .5); names = list(P10)
    for i, n in enumerate(names):
        q = (t - a - .35 - i * .09) / .5
        if q > 0:
            u[n] = (HT * 1.4 * spring(q), BLUE, min(1, q * 3))
    draw_globe(img, v, u); m = sum(t > a + .35 + i * .09 for i in range(10))
    head(img, "{c}PARTNER DESH", (180, 0), (88, 0), t, a, k); counter(img, m, t, a + .35 + .09 * max(0, m - 1), 370, CYAN, k)
    for i, n in enumerate(names):
        r = a + .5 + i * .09; x, y = 150 + (i % 5) * 160, 620 + (i // 5) * 190; put(img, flag_tile(P10[n][3], 124), x, y, ramp(t, r, r + .1), pop(t, r)); put(img, rich_sprite(P10[n][0].title(), 22, 800, 5), x, y + 72, ramp(t, r, r + .1))


# 8 — New Delhi, 12–13 September 2026 (PIB photos)
BH = 1240
MAND = photo_shot("pib_mandapam.jpg", W, BH, (.49, .55), (.49, .62), (1.0, 1.75), 1.9)
LEAD = photo_shot("pib_leaders.jpg", W, BH, (.36, .5), (.62, .5) if not WIDE else (.5, .5), (1.0, 1.0) if not WIDE else (1.0, 1.06), 2.6)
HANDS = photo_shot("pib_hands.jpg", W, BH, (.5, .42), (.5, .44), (1.0, 1.08), 3.2)
PMT = photo_shot("pib_pm_flags_tall.jpg", W, H, (.45, .42), (.45, .42), (1.0, 1.07), 3.0)
PMW = photo_shot("pib_pm_flags_wide.jpg", W, BH, (.5, .4), (.46, .4), (1.0, 1.08), 5.5)


def delhi(img, t, k, a):
    t1 = a + (1.6 if WIDE else 1.3); t2 = T(("delhi", 1)) - .05
    if t < t1:
        MAND(img, t, k, a)
    elif t < t2 or WIDE:
        LEAD(img, t, 1.0, t1)
    else:
        PMT(img, t, 1.0, t2); img.alpha_composite(shade_band(False, 700, 200), (0, H - 700))
        credit(img)
    if WIDE:
        img.alpha_composite(shade_band(False, 420, 210), (0, H - 420)); credit(img)
        put(img, rich_sprite("{y}18th BRICS SUMMIT{/} · 2026" if t < t2 else "{o}BHARAT{/} · {y}NEW DELHI", 96, 950, 14), W / 2, 880, k, pop(t, a if t < t2 else t2)); badge(img, "Bharat Mandapam · 12–13 September 2026", (980, 0), t, a + .5, WHITE, (36, 0), x=W / 2)
    elif t < t2:
        head(img, "{y}18th{/} BRICS|SUMMIT", (0, 330), (0, 104), t, a, k); badge(img, "12–13 September 2026", (0, 1640), t, a + .4)
    else:
        head(img, "{o}BHARAT|{y}NEW DELHI", (0, 1500), (0, 128), t, t2)


def credit(img):
    sp = rich_sprite("REAL PHOTO · New Delhi, 12–13 Sep 2026 · Photo: PIB", 20 if WIDE else 24, 750, 4); put(img, sp, W - sp.width / 2 if WIDE else W / 2, H - 28 if WIDE else 1700, .92)


def chair(img, t, k, a):
    PMW(img, t, k, a); g = Image.linear_gradient("L").rotate(90).resize((W, H)); g = g.point(lambda p: int(max(0, p - 60) * 1.05)); img.paste((5, 12, 36, 255), (0, 0), g); credit(img)
    head(img, "India {y}4th TIME{/} CHAIR", (230, 0), (84, 0), t, a, k, x=1290, mw=1000); b = T(("chair", 1)); ts = [a + 1.75, T(("chair", 1)) + .1, T(("chair", 2)), T(("chair", 3))]
    for i, (y, r) in enumerate(zip(("2012", "2016", "2021", "2026"), ts)):
        put(img, year_card(y, i == 3), 1040 + (i % 2) * 480, 450 + (i // 2) * 270, ramp(t, r, r + .12), pop(t, r, .3, .3))
        if i == 3 and t > r:
            shockwave(img, 1520, 720, t, r, ORANGE, 420, .6)


@lru_cache(8)
def year_card(y, hot):
    s = Image.new("RGBA", (440, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((4, 4, 435, 225), 44, fill=ORANGE if hot else (252, 253, 255, 250), outline=WHITE if hot else ORANGE, width=8); d.text((220, 115), y, font=mk.MONT(136, 900), anchor="mm", fill=NAVY)
    return s


@lru_cache(1)
def doc():
    w, h = 560, 700; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((44, 56, 44 + w, 56 + h), 20, fill=(0, 0, 0, 190)); s = s.filter(ImageFilter.GaussianBlur(16)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 20, fill=(252, 250, 244)); d.rectangle((40, 40, 40 + w, 62), fill=ORANGE); d.text((40 + w / 2, 150), "NEW DELHI", font=mk.MONT(80, 900), anchor="mm", fill=NAVY); d.text((40 + w / 2, 236), "DECLARATION", font=mk.MONT(58, 900), anchor="mm", fill=NAVY); d.text((40 + w / 2, 300), "12 September 2026", font=mk.MONT(32, 750), anchor="mm", fill=(110, 118, 140))
    for i in range(9):
        d.rounded_rectangle((90, 360 + i * 38, 90 + (460 if i % 3 != 2 else 300), 372 + i * 38), 6, fill=(206, 210, 220))
    return s.rotate(4, expand=True, resample=Image.BICUBIC)


def decl(img, t, k, a):
    c = T(("decl", 2)) - .1
    if t < c:
        HANDS(img, t, k, a); img.alpha_composite(shade_band(False, 420, 215), (0, H - 420)); credit(img); put(img, rich_sprite("{y}NEW DELHI DECLARATION", 104, 950, 14), W / 2, 890, k, pop(t, a)); badge(img, "Sab ki sehmati se paas", (985, 0), t, a + .7, WHITE, (38, 0), x=W / 2); return
    img.alpha_composite(S.blurred_bg("pib_hands.jpg", .6)); dust(img, t); q = ease_out(ramp(t, c, c + .4)); put(img, doc(), 1400, lerp(1300, 540, q), q); flash(img, t, c, .2, 90)
    head(img, "Maang: {y}REFORM", (330, 0), (110, 0), t, c + .1); badge(img, "UN Security Council mein", (490, 0), t, c + .4, WHITE, (46, 0)); badge(img, "Kul 140 paragraphs", (620, 0), t, c + 1.1, YELLOW, (40, 0))


# 9 — the answer
COINS = [("₹", "India", (79, 22), ORANGE), ("¥", "China", (108, 34), (240, 90, 80)), ("₽", "Russia", (60, 57), (120, 170, 255)), ("R", "South Africa", (24, -29), GREEN), ("AED", "United Arab Emirates", (54.3, 23.6), YELLOW)]
ROUTES = [(0, 1), (0, 2), (1, 2), (0, 3), (0, 4), (3, 4), (1, 4)]


def truth(img, t, k, a):
    b, c = T(("truth", 1)), T(("truth", 2)) - .1; cx, cy = (.70 * W, .54 * H) if WIDE else (W / 2, 1035)
    if t < c:
        draw_globe(img, view(80 + 8 * (t - a), 16, 2.75, w=(.70, .53), t=(.5, .54)), members()); dim(img, .42)
        e = .85 * (1 - ease(ramp(t, a + .15, b + .1))); z = .94 if WIDE else .97
        note(img, cx, cy, e if e > .004 else 0, z * (1 + .06 * pop(t, b + .1, .3, .3) - .06), .36 * math.sin(t * 1.4), .12 * math.sin(t * 1.7), (60, 230, 130))
        if t < b:
            head(img, "Toh {g}DOLLAR{/} ka|{y}SACH?", (400, 385), (104, 122), t, a, k)
        else:
            shockwave(img, cx, cy, t, b + .1, GREEN, 700, .7); flash(img, t, b + .1, .22, 110); head(img, "{o}BHARAT{/} kehta hai:", (330, 385), (84, 108), t, b)
            r = b + .75; sp = S.x_stamp("DOLLAR HATANA"); put(img, sp, TX, 500 if WIDE else 1480, ramp(t, r, r + .1), lerp(1.3, 1, ease_out((t - r) / .2)) * 1.15); head(img, "agenda mein {r}NAHI!", (640, 1600), (80, 92), t, r + .5, ramp(t, r + .5, r + .62)); badge(img, "Source: Ministry of External Affairs", (760, 1710), t, r + .9, WHITE, (30, 34))
        return
    v = view(66 + 3 * (t - c), 20, 2.8, w=(.68, .56), t=(.5, .585)); draw_globe(img, v, members())
    for i, (p, q) in enumerate(ROUTES):
        P, Q = COINS[p], COINS[q]; g = ease(ramp(t, c + i * .1, c + .5 + i * .1))
        if g <= 0:
            continue
        arc(img, v, P[2], Q[2], 0, g, P[3], 6, .17, .9)
        if g >= 1:
            for s, (A, B) in enumerate(((P, Q), (Q, P))):
                lo, la, h = gc_pt(A[2], B[2], (t * .55 + i * .23 + s * .5) % 1, .17); x, y, ok = gpos(v, lo, la, h)
                if ok:
                    put(img, coin(A[0], 30 if WIDE else 36, A[3]), x, y)
    flash(img, t, c, .2, 100); head(img, "{y}LOCAL CURRENCY", (330, 370), (88, 104), t, c); r = T(("truth", 3)) - .15
    head(img, "mein {g}TRADE{/} badhana!", (480, 505), (72, 88), t, c + .35, ramp(t, c + .35, c + .5)); badge(img, "₹ · ¥ · ₽ · AED mein lenden", (650, 1640), t, r, WHITE, (44, 52))


def nocur(img, t, k, a):
    draw_globe(img, view(66 + 5 * (t - a), 16, 2.75, w=(.70, .53)), members()); dim(img, .4); q = ease(ramp(t, a + 1.0, a + 1.3)); x, y = .70 * W, .54 * H
    put(img, coin("BRICS", 190, GOLD if q < .5 else (120, 128, 150)), x, y, 1 - .3 * q, 1 + .03 * math.sin(t * 6)); head(img, "BRICS ki|{y}COMMON CURRENCY?", (380, 0), (82, 0), t, a, k)
    r = a + 1.25
    if t > r:
        stroke(img, [(x - 190, y - 190), (x + 190, y + 190)], RED, 34, ramp(t, r, r + .1)); stroke(img, [(x + 190, y - 190), (x - 190, y + 190)], RED, 34, ramp(t, r + .08, r + .18)); put(img, S.x_stamp("ABHI KOI NAHI"), TX, 640, ramp(t, r, r + .1), lerp(1.7, 1, ease_out((t - r) / .2)))


def china(img, t, k, a):
    r = a + 1.75; v = cam_at([(a - .3, view(78, 20, 2.6)), (r + .3, view(103, 32, 1.6, 20, .8, w=(.68, .56))), (r + 3, view(106, 33, 1.45, 22, .8, w=(.68, .56)))], t); u = members(HT * .7); q = (t - r) / .6
    if q > 0:
        u["China"] = (HT * (.7 + 1.1 * spring(q)), SAFF, 1)
    draw_globe(img, v, u); head(img, "{o}2027{/} ki CHAIR", (320, 0), (104, 0), t, a, k)
    if t > r:
        head(img, "{y}CHINA", (520, 0), (180, 0), t, r); x, y, ok = gpos(v, 103, 35, HT * 1.8); put(img, flag_tile("cn", 230), x, y - 40, ramp(t, r + .1, r + .25), pop(t, r + .1)); shockwave(img, x, y, t, r, ORANGE, 520, .7)


# quiz
SH = (121.47, 31.23)


def quiz_bg(img, t, k, a):
    rv = T("answer"); q0, q1 = view(70, 14, 3.0, w=(.29, .53), t=(.5, .5)), view(119, 27, 1.3, 30, 1.0, w=(.33, .62)); s = dict(q0); s["lon"] = 70 + 6 * ((t if rv is None else min(t, rv)) - a)
    v = s if rv is None or t < rv else cam_at([(rv, s), (rv + 1.0, q1)], t); draw_globe(img, v, members())
    if rv is not None and t >= rv:
        pin(img, v, *SH, "Shanghai, China", RED, t, rv + .8, HT); put(img, rich_sprite("{y}NDB HQ", 110, 950, 14), 620, 940, ramp(t, rv + 1.1, rv + 1.25), pop(t, rv + 1.1))


@lru_cache(16)
def exam_card(n, rows, title):
    w, rh = (1400, 104) if WIDE else (960, 158); h = 130 + rh * len(rows) + 24; s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rounded_rectangle((40, 56, 40 + w, 56 + h), 44, fill=(0, 0, 0, 200)); s = s.filter(ImageFilter.GaussianBlur(18)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 44, fill=(252, 253, 255)); d.rounded_rectangle((40, 40, 40 + w, 170), 44, fill=ORANGE); d.rectangle((40, 110, 40 + w, 170), fill=ORANGE); d.text((80, 105), title, font=mk.MONT(58, 900), anchor="lm", fill=NAVY); d.text((w, 105), "UPSC · SSC · RRB", font=mk.MONT(32, 850), anchor="rm", fill=NAVY)
    for i, (a, b) in enumerate(rows[:n]):
        y = 182 + i * rh
        if i % 2 == 0:
            d.rectangle((40, y, 40 + w, y + rh), fill=(238, 243, 252))
        ls = [b]
        if len(b) > 40:                                      # long value → two lines
            j = b.find(" ", len(b) // 2 - 4); ls = [b[:j], b[j + 1:]]
        room, sz = (w - 480, 44) if WIDE else (w - 60, 54); sz = sz if len(ls) == 1 else (34 if WIDE else 38); f = mk.MONT(sz, 900)
        while max(f.getlength(l) for l in ls) > room:
            f = mk.MONT(f.size - 1, 900)
        d.text((84, y + (rh / 2 if WIDE else 40 if len(ls) == 1 else 30)), a, font=mk.MONT(38 if WIDE else 36, 700), anchor="lm", fill=(84, 96, 130))
        for m, l in enumerate(ls):
            off = (m - (len(ls) - 1) / 2) * (f.size + 6); d.text((w, y + rh / 2 + off) if WIDE else (84, y + 104 + off), l, font=f, anchor="rm" if WIDE else "lm", fill=NAVY)
    return s


def exam(img, t, k, a):
    draw_globe(img, view(70 + 8 * (t - a), 16, 3.0, w=(.5, .53), t=(.5, .55)), members()); dim(img, .55); y = 580 if WIDE else 990; sw = a + 6.4; first_ = WIDE and t < sw; b = a if first_ or not WIDE else sw
    card = exam_card(min(6, 1 + int(max(0, t - b - .1) / .13)), tuple(BASICS_CARD if first_ else EXAM_CARD), "BRICS BASICS" if first_ else "BRICS 2026"); put(img, card, W / 2, y, k, .94 + .06 * ease_out((t - b) / .3))
    put(img, rich_sprite("Take a {y}SCREENSHOT{/} for exam pointers!" if WIDE else "Take a {y}SCREENSHOT|for exam pointers!", 58 if WIDE else 74, 950, 12), W / 2, 76 if WIDE else 322, k, 1 + .03 * math.sin(t * 7)); flash(img, t, a + 1.0, .3, 170)
    if WIDE:
        pill_xy(img, "Card 1/2" if first_ else "Card 2/2", 30, YELLOW, W - 130, 76, k); flash(img, t, sw, .25, 140)


BG = ("color",)
MAP = "3D map illustration · Natural Earth (India's official view)"
Q = ("New Development Bank ka", "headquarter kahan hai?", ("New Delhi", "Shanghai", "Johannesburg", "Moscow"), 1)


def one(name, fn, src=""):
    return scene(N[name], BG, [hold(fn, name)], src)


SCENES = sorted([
    one("hook", hook, "Dollar note: illustration · " + MAP), one("bric", bric, "Source: Goldman Sachs, 2001 · " + MAP), one("what", what, "Source: PIB · " + MAP), one("why", why, "Source: PIB / MEA · Illustration"),
    one("sa", sa, MAP), one("bank", bank, "Source: ndb.int · Illustration"), one("eleven", eleven, "Source: brics2026.gov.in · " + MAP), one("delhi", delhi), one("truth", truth, "MEA, July 2025 · Dollar note: illustration · " + MAP),
    one("first", first, "Source: PIB / MEA · " + MAP), one("trade", trade, "Source: PIB"), one("pillars", pillars, "Source: PIB"), one("reserve", reserve, "Source: BRICS Contingent Reserve Arrangement, 2014 · Illustration"),
    one("list", lst, "Source: brics2026.gov.in · " + MAP), one("saudi", saudi, "Source: brics2026.gov.in · " + MAP), one("partners", partners, "Source: brics2026.gov.in · " + MAP), one("chair", chair), one("decl", decl),
    one("nocur", nocur, MAP), one("china", china, "Source: New Delhi Declaration, 2026 · " + MAP),
    scene(N["quiz"], BG, [custom(0.0, lambda img, t, k, a: quiz_bg(img, t, 1, a)), quiz(N["quiz"], *Q, reveal=N["answer"], answer_text="SHANGHAI!"), quiz(N["quiz_s"], *Q)]),
    one("card", exam),
], key=lambda s: s["line"])
