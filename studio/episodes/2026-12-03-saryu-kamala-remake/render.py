"""Saryu-Kamala Express — REMAKE v2 (25 Nov 2026), map-led.
Harsh's notes: map view always gets better reach → start on the India map, rotate the camera while zooming into the
India–Nepal region, and run the 3D train on the map. Weekly line and "Ram ji / Sita ji" removed; lines 2 and 4 reworded.
Voice: Parler "parvati" (7 lines, approved). One smooth map camera (geo keyframes) drives three map textures
(India · India–Nepal · Jaynagar close-up) with cross-fades, so the zoom is seamless.
Scenes:
  map (1–3): India map top-down → camera rotates/tilts into India–Nepal; "na FLIGHT ✗ / na BUS ✗";
             [cut-in: Blender train rushing at camera on "ab seedhi TRAIN!"]; back on the map the 3D train runs
             Ayodhya → Gorakhpur → Raxaul → Sitamarhi → Jaynagar (604 km, ~19 ghante); zoom into Jaynagar–Kurtha:
             EXAM POINT, 1st broad-gauge passenger rail link India–Nepal (2 Apr 2022), train crosses into Nepal
  border (4): Blender: train passes the boundary pillar — 3 km → BORDER, NEPAL!, first station INARWA
  visa (5): generic ID cards, NO VISA, 1950 Treaty of Peace & Friendship
  quiz (6) over a slowly orbiting India–Nepal map (no state names) · end card (7)
Quiz: Nepal ki seema India ke kitne rajyon se lagti hai? → B 5 — no Indian state named or labelled before it.
Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math, re
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.ops import linemerge
import mapkit as mk
import train3d as t3
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE, VIOLET)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: T[i][0] for i in T}; E = {i: T[i][1] for i in T}
DUR = round(E[7] + 1.6, 2)
WH = 0.15
DEEP = (6, 18, 46)

# word beats (pauses in the Parler clips)
INDIA_W, FLIGHT_W, BUS_W, TRAIN_W = S[1] + 0.26, S[1] + 1.42, S[1] + 2.16, S[1] + 2.88
CUT_BACK = S[2] - WH                                       # back to the map after the train cut-in
AYO_W, JNK_W, KM_W, HRS_W = S[2] + 0.26, S[2] + 2.0, S[2] + 3.9, S[2] + 5.5
EXAM_W, LINE_W, FIRST_W = S[3] + 0.24, S[3] + 1.32, S[3] + 4.6
BORDER_W, STATION_W, INARWA_W = S[4] + 1.8, S[4] + 3.26, S[4] + 5.06
VISA_W, NAHI_W, TREATY_W = S[5] + 0.24, S[5] + 1.1, S[5] + 2.26
SCENES = [("map", -9, S[4] - WH), ("border", S[4] - WH, S[5] - WH), ("visa", S[5] - WH, S[6] - WH), ("quizbg", S[6] - WH, DUR + 9)]
SHOT0_T = {"hook": TRAIN_W - 0.12, "border": STATION_W - 3.25}

# ── photos (Wikimedia Commons, credited on screen) ──────────────────────
CRED = {c["file"]: c for c in json.load(open(os.path.join(HERE, "assets", "credits.json")))}
AYO_PH, JNK_PH, JNK_NIGHT, LHB_PH = "ayodhya_ghat_05.jpg", "janaki_mandir_05.jpg", "janaki_mandir_07.jpg", "lhb_train_07.jpg"
PLACE = {AYO_PH: "Ram ki Paidi, Ayodhya", JNK_PH: "Janaki Mandir, Janakpur Dham", JNK_NIGHT: "Janaki Mandir, Janakpur Dham",
         LHB_PH: "LHB coaches (representative photo)"}


def cred_text(f):
    c = CRED[f]
    m = re.search(r"(19|20)\d\d", c.get("date") or ""); yr = m.group(0) if m else ""
    return f"Photo: {c['artist']} · Wikimedia Commons · {c['license']}" + (f" · {yr}" if yr else "")


@lru_cache(8)
def photo(name):
    return Image.open(os.path.join(HERE, "assets", name)).convert("RGB")


def full_photo(name, q, k0, k1):
    """Full-screen crop with a slow camera move from k0 to k1 = (cx, cy, zoom) in photo fractions."""
    im = photo(name)
    cx, cy, z = (lerp(u, v, ease(q)) for u, v in zip(k0, k1))
    h = min(im.height, im.width * H / W) / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w); y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")


@lru_cache(6)
def blurred_bg(name, dark=0.5):
    im = photo(name)
    sc = max(W / im.width, H / im.height)
    b = im.resize((int(im.width * sc) + 2, int(im.height * sc) + 2), Image.BICUBIC)
    b = b.crop(((b.width - W) // 2, (b.height - H) // 2, (b.width - W) // 2 + W, (b.height - H) // 2 + H))
    return Image.blend(b.filter(ImageFilter.GaussianBlur(28)), Image.new("RGB", (W, H), DEEP), dark).convert("RGBA")


def card(name, cw, ch, z=1.0, px=0.5, py=0.5, radius=30):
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
    ImageDraw.Draw(ring).rounded_rectangle((0, 0, cw - 1, ch - 1), radius, outline=(255, 255, 255, 210), width=5)
    out.alpha_composite(pic, (50, 50)); out.alpha_composite(ring, (50, 50))
    return out


def credit(img, f, k=1.0, y=1760, tag=True):
    if k <= 0:
        return
    if tag:
        put(img, pill_sprite(PLACE[f], 30, WHITE, NAVY), W / 2, y - 64, k)
    sp = rich_sprite(cred_text(f), 20, 650, 4)
    put(img, sp, W / 2, y, k * 0.95, mk.fit(sp))


# ── shared effects ──────────────────────────────────────────────────────
@lru_cache(1)
def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / (W * 0.62), (yy - H / 2) / (H * 0.6))
    a = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6 * 200
    lay = np.zeros((H, W, 4), np.uint8); lay[..., :3] = (2, 6, 20); lay[..., 3] = a.astype(np.uint8)
    return Image.fromarray(lay, "RGBA")


def dust(img, t, n=50, seed=5):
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


def top_shade(img, h=760, a=170):
    k = np.clip(1 - np.arange(h) / h, 0, 1) ** 1.4
    lay = np.zeros((h, W, 4), np.uint8); lay[..., :3] = (4, 10, 30); lay[..., 3] = (k * a).astype(np.uint8)[:, None]
    img.alpha_composite(Image.fromarray(lay, "RGBA"))


def finish(img, t, dusty=True):
    if dusty:
        dust(img, t)
    img.alpha_composite(vignette())
    img.alpha_composite(mk.vertical_shade())


def pill_at(img, text, size, bg, x, y, k, sc=1.0, fg=NAVY):
    sp = pill_sprite(text, size, bg, fg)
    half = sp.width * sc / 2 + 30
    put(img, sp, min(max(x, half), W - half), y, k, sc)


def shadow_text(img, markup, size, y, k, sc=1.0, width=10):
    sp = rich_sprite(markup, size, 900, width)
    put(img, sp, W / 2, y, k, sc * mk.fit(sp))


def big_center(img, markup, size, t, t0, y=960, k=1.0):
    sp = rich_sprite(markup, size, 980, 14)
    put(img, sp, W / 2, y, k * ramp(t, t0 - 0.05, t0 + 0.08), pop(t, t0 - 0.05, 0.35, 0.35) * mk.fit(sp))


def source(img, txt, y=1790):
    sp = rich_sprite(txt, 20, 650, 4)
    put(img, sp, W / 2, y, 0.85, mk.fit(sp))


@lru_cache(6)
def stamp_sprite(txt, col, w=620):
    s = Image.new("RGBA", (w, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, 218), 34, outline=col + (255,), width=14, fill=(14, 8, 30, 150))
    f = mk.MONT(130, 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, 115), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(30, 0, 60))
    return s.rotate(-6, expand=True, resample=Image.BICUBIC)


# ── realistic 3D train: frames rendered in Blender (blender_train.py) ──
B3D = os.path.join(OUT, "b3d")
SHOT0 = {}                                                   # shot name → video time of its first frame (set below)


SHOT0.update(SHOT0_T)


@lru_cache(12)
def _bimg(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2))
    return im


def bframe(shot, t):
    """Blender frame of a shot at video time t (nearest rendered frame; holds the first/last)."""
    d = os.path.join(B3D, shot)
    i = int(round((t - SHOT0[shot]) * 30)) + 1
    for k in [0, -1, 1, -2, 2, -3, 3]:
        j = min(max(i + k, 1), 999)
        f = os.path.join(d, f"{j:04d}.png")
        if os.path.exists(f):
            return _bimg(f).convert("RGBA")
    fs = sorted(os.listdir(d)) if os.path.isdir(d) else []
    if fs:
        last = fs[-1] if i > int(fs[-1][:4]) else fs[0]
        return _bimg(os.path.join(d, last)).convert("RGBA")
    return Image.new("RGBA", (W, H), DEEP + (255,))


@lru_cache(16)
def day_tile(lab, hot):
    w, h = 108, 150
    s = Image.new("RGBA", (w + 24, h + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((12, 22, 12 + w, 22 + h), 20, fill=(0, 0, 0, 150))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d.rounded_rectangle((12, 12, 12 + w, 12 + h), 20, fill=ORANGE if hot else (34, 52, 100), outline=WHITE if hot else (80, 100, 150), width=4)
    d.rectangle((12, 12, 12 + w, 50), fill=NAVY if hot else (24, 36, 74))
    d.text((12 + w / 2, 31), "DAY", font=mk.MONT(18, 800), anchor="mm", fill=(200, 210, 235))
    d.text((12 + w / 2, 105), lab, font=mk.MONT(40, 900), anchor="mm", fill=WHITE if hot else (170, 185, 220))
    return s


def map_poly(img, cam, pts2d, col, width, a=1.0):
    sc = [cam.screen((x, 0.0, z)) for x, z in pts2d]
    sc = [(x * 2, y * 2) for x, y, zz in sc if zz > 1]
    if len(sc) < 2 or a <= 0:
        return
    lay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.line(sc, fill=col + (int(190 * a),), width=width * 6, joint="curve")
    img.alpha_composite(lay.resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10)))
    c = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
    dc.line(sc, fill=col + (int(255 * a),), width=width * 2, joint="curve")
    dc.line(sc, fill=(255, 255, 255, int(220 * a)), width=max(2, width // 2 * 2), joint="curve")
    img.alpha_composite(c.resize((W, H), Image.LANCZOS))


SPR_S = 4.0                       # metres → map texture px (exaggerated so the train reads on the map)
SPR_PPM = 512 / 30                # sprite pixels per metre (ortho scale 30 m over 512 px)


@lru_cache(128)
def sprite(kind, i):
    f = os.path.join(B3D, "sprites", f"{kind}_{i:02d}.png")
    return Image.open(f).convert("RGBA") if os.path.exists(f) else None


def _warp_sprite(sp, M, cx, cy):
    """Place sprite with 2×2 matrix M (sprite px → screen px) so that the sprite centre lands at (cx, cy)."""
    w, h = sp.size
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]) @ M.T
    x0, y0 = np.floor(corners.min(0)); x1, y1 = np.ceil(corners.max(0))
    ow, oh = int(x1 - x0) + 2, int(y1 - y0) + 2
    if ow < 2 or oh < 2 or ow > 3000 or oh > 3000:
        return None
    Mi = np.linalg.inv(M)
    # output (u, v) → sprite: s = Mi @ ([u, v] + [x0, y0]) + [w/2, h/2]
    off = Mi @ np.array([x0, y0]) + np.array([w / 2, h / 2])
    out = sp.transform((ow, oh), Image.AFFINE, (Mi[0, 0], Mi[0, 1], off[0], Mi[1, 0], Mi[1, 1], off[1]), Image.BICUBIC)
    return out, int(round(cx + x0)), int(round(cy + y0))





def make_tex(lv, fname, nepal_a=0.42):
    f = OUT + "cache/" + fname
    if os.path.exists(f):
        return Image.open(f).convert("RGB")
    india, nepal = mk.BYNAME["India"], mk.BYNAME["Nepal"]
    base = lv.base.convert("RGBA"); land = base.copy()
    tex = base.copy(); tex.alpha_composite(Image.new("RGBA", base.size, DEEP + (110,)))
    for geom, tint, ta in ((india, (255, 196, 110), 0.22), (nepal, (190, 150, 255), nepal_a)):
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


def border_lines(lv):
    india, nepal = mk.BYNAME["India"], mk.BYNAME["Nepal"]
    g = india.boundary.intersection(nepal.buffer(0.02))
    g = linemerge(g) if g.geom_type == "MultiLineString" else g
    return [[lv.px(x, y) for x, y in l.simplify(0.003).coords] for l in (g.geoms if hasattr(g, "geoms") else [g]) if l.length > 0.01]



def map_train_on(img, cam, path_fn, hs, s_scale, n=5, pitch=math.radians(27), yaw_off=0.0):
    """Blender loco + coaches warped so both ends of every coach sit on the path (rake stays coupled)."""
    items = []
    for i in range(n):
        Lm = 20.6 if i == 0 else 23.54
        Lc = Lm * s_scale
        front = hs - (0 if i == 0 else (20.6 + 0.9) * s_scale + (i - 1) * (23.54 + 0.9) * s_scale)
        back = front - Lc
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



@lru_cache(4)
def x_stamp(txt):
    """'na FLIGHT' pill with a red ✗ badge on its left (text stays readable)."""
    pl = pill_sprite(txt, 64, WHITE, NAVY)
    bd = tick(False).resize((110, 110), Image.LANCZOS)
    s = Image.new("RGBA", (pl.width + 90, max(pl.height, 110) + 10), (0, 0, 0, 0))
    s.alpha_composite(pl, (90, (s.height - pl.height) // 2)); s.alpha_composite(bd, (0, (s.height - 110) // 2))
    return s



# ── 5. visa: generic ID cards, VISA ✗, 1950 treaty ─────────────────────
@lru_cache(2)
def id_card(kind):
    if kind == "passport":
        w, h = 300, 420
        s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
        sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 26, fill=(0, 0, 0, 170))
        s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
        d = ImageDraw.Draw(s)
        d.rounded_rectangle((30, 30, 30 + w, 30 + h), 26, fill=(22, 40, 92), outline=(200, 170, 90), width=5)
        cx = 30 + w / 2
        d.ellipse((cx - 70, 150, cx + 70, 290), outline=(214, 182, 100), width=6)            # generic globe
        d.line((cx - 70, 220, cx + 70, 220), fill=(214, 182, 100), width=4)
        d.ellipse((cx - 30, 150, cx + 30, 290), outline=(214, 182, 100), width=4)
        d.text((cx, 95), "PASSPORT", font=mk.MONT(40, 900), anchor="mm", fill=(230, 200, 120))
        d.text((cx, 360), "INDIAN", font=mk.MONT(30, 800), anchor="mm", fill=(230, 200, 120))
        return s
    w, h = 460, 290
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 24, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 24, fill=(246, 244, 236))
    d.rounded_rectangle((30, 30, 30 + w, 96), 24, fill=(70, 90, 160)); d.rectangle((30, 70, 30 + w, 96), fill=(70, 90, 160))
    d.text((30 + w / 2, 63), "VOTER ID", font=mk.MONT(40, 900), anchor="mm", fill=WHITE)
    d.rounded_rectangle((60, 120, 190, 280), 14, fill=(200, 205, 220))                    # photo placeholder
    d.ellipse((95, 140, 155, 200), fill=(150, 158, 180)); d.rounded_rectangle((80, 205, 170, 280), 30, fill=(150, 158, 180))
    for i, ww in enumerate((230, 200, 240, 160)):
        d.rounded_rectangle((215, 135 + i * 36, 215 + ww, 151 + i * 36), 8, fill=(205, 208, 218))
    return s


@lru_cache(2)
def tick(ok):
    s = Image.new("RGBA", (140, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.ellipse((6, 6, 134, 134), fill=(40, 180, 90) if ok else (220, 40, 40), outline=WHITE, width=6)
    if ok:
        d.line((38, 72, 62, 98, 104, 46), fill=WHITE, width=14, joint="curve")
    else:
        d.line((44, 44, 96, 96), fill=WHITE, width=14); d.line((44, 96, 96, 44), fill=WHITE, width=14)
    return s


@lru_cache(1)
def scroll_card():
    w, h = 820, 300
    s = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((34, 44, 34 + w, 44 + h), 30, fill=(0, 0, 0, 170))
    s.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(s)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 30, fill=(250, 240, 214), outline=(190, 150, 80), width=6)
    for y in (48, 30 + h - 18):
        d.rounded_rectangle((16, y - 14, 44 + w, y + 14), 14, fill=(214, 180, 110))
    d.text((30 + w / 2, 130), "1950", font=mk.MONT(110, 900), anchor="mm", fill=NAVY)
    d.text((30 + w / 2, 225), "India–Nepal Treaty of", font=mk.MONT(40, 800), anchor="mm", fill=(90, 60, 20))
    d.text((30 + w / 2, 272), "Peace & Friendship", font=mk.MONT(40, 800), anchor="mm", fill=(90, 60, 20))
    return s


def visa(t):
    a = S[5]
    img = blurred_bg(JNK_NIGHT, 0.6).copy()
    finish(img, t)
    shadow_text(img, "Aur {y}VISA?", 110, 380, ramp(t, VISA_W - 0.1, VISA_W + 0.1), pop(t, VISA_W - 0.1))
    kc = ramp(t, a + 0.1, a + 0.5)
    put(img, id_card("passport"), W / 2 - 230 - (1 - kc) * 400, 800, kc)
    put(img, id_card("voter"), W / 2 + 210 + (1 - kc) * 400, 820, kc)
    if t > NAHI_W - 0.1:
        put(img, tick(True), W / 2 - 230 + 120, 960, 1.0, pop(t, NAHI_W, 0.3))
        put(img, tick(True), W / 2 + 210 + 190, 920, 1.0, pop(t, NAHI_W + 0.15, 0.3))
        put(img, stamp_sprite("NO VISA", RED, 640), W / 2, 560, 1.0, lerp(2.2, 1.0, ease_out((t - NAHI_W + 0.1) / 0.22)))
        flash(img, t, NAHI_W - 0.1, 0.25, 120)
        pill_at(img, "Passport ya Voter ID kaafi", 40, GREEN, W / 2, 1060, ramp(t, NAHI_W + 0.3, NAHI_W + 0.5), pop(t, NAHI_W + 0.3), WHITE)
    if t > TREATY_W - 0.1:
        put(img, scroll_card(), W / 2, 1360, ramp(t, TREATY_W - 0.1, TREATY_W + 0.2), pop(t, TREATY_W - 0.1, 0.35, 0.1))
        shockwave(img, W / 2, 1360, t, TREATY_W + 0.1, YELLOW, 560)
    source(img, "Generic illustration of ID documents · Source: Embassy of India, Kathmandu (valid travel documents)")
    return img




# ── map textures & one geo camera ───────────────────────────────────────
LV_I = mk.Level("I", 66.0, 99.0, 5.0, 37.5, 120)             # all of India
LV_W = mk.Level("C", 80.0, 88.5, 23.0, 30.5, 400)            # India–Nepal
LV_Z = mk.Level("Z2", 85.25, 86.75, 25.95, 27.15, 2000)       # Jaynagar · border · Janakpur · Kurtha
STOPS = [("Ayodhya", 82.145, 26.775), ("Ayodhya Dham", 82.205, 26.795), ("Mankapur", 82.23, 27.05), ("Basti", 82.73, 26.80),
         ("Gorakhpur", 83.37, 26.76), ("Narkatiaganj", 84.47, 27.10), ("Raxaul", 84.85, 26.98), ("Sitamarhi", 85.48, 26.59),
         ("Shisho", 85.87, 26.20), ("Madhubani", 86.07, 26.35), ("Jaynagar", 86.14, 26.59), ("Inarwa", 86.105, 26.64),
         ("Janakpur", 85.925, 26.73)]
KURTHA = (85.870, 26.775)
GEO = {}
_ready = False


def gxy(lon, lat):                                          # planar geo coords (deg, mercator-y deg), y up
    return lon, mk.merc(lat)


def to_tex(lv, gx, gy):
    return (gx - lv.X0) * lv.ppd, (lv.Y1 - gy) * lv.ppd


def chaikin_path(pts, passes=4):
    p = np.array(pts, float)
    for _ in range(passes):
        q = 0.75 * p[:-1] + 0.25 * p[1:]; r = 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.vstack([p[:1], np.column_stack([q, r]).reshape(-1, 2), p[-1:]])
    cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    return p, cum


def setup():
    global _ready
    if _ready:
        return
    mk.build_levels([LV_I, LV_W, LV_Z], {}, OUT + "cache")
    GEO["tex"] = {"I": t3.Map3D(make_tex(LV_I, "tex3d_i.png", 0.45)), "C": t3.Map3D(make_tex(LV_W, "tex3d.png")),
                  "Z": t3.Map3D(make_tex(LV_Z, "tex3d_z2.png", 0.38))}
    india, nepal = mk.BYNAME["India"], mk.BYNAME["Nepal"]
    g = india.boundary.intersection(nepal.buffer(0.02))
    g = linemerge(g) if g.geom_type == "MultiLineString" else g
    GEO["border"] = [[gxy(x, y) for x, y in l.simplify(0.004).coords] for l in (g.geoms if hasattr(g, "geoms") else [g]) if l.length > 0.01]
    GEO["path"], GEO["cum"] = chaikin_path([gxy(lo, la) for _, lo, la in STOPS])
    p = GEO["path"]
    def s_of(lo, la):
        q = np.array(gxy(lo, la)); return float(GEO["cum"][int(np.argmin(np.hypot(*(p - q).T)))])
    GEO["s"] = {n: s_of(lo, la) for n, lo, la in STOPS}
    GEO["kurtha_line"], _ = chaikin_path([gxy(*PTS) for PTS in ((86.14, 26.59), (86.105, 26.64), (85.925, 26.73), KURTHA)], 3)
    _ready = True


def path_at(s):
    p, cum = GEO["path"], GEO["cum"]
    s = min(max(s, 0), cum[-1])
    i = max(0, min(int(np.searchsorted(cum, s)) - 1, len(cum) - 2))
    q = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-12)
    v = p[i] + (p[i + 1] - p[i]) * q
    return float(v[0]), float(v[1])


# camera keyframes: (t, lon, lat, dist in degrees, pitch°, yaw°) — smooth (eased) between keys, never shaky
CAM_KEYS = [(-0.3, 80.5, 22.0, 50.0, 89.0, 0.0),
            (TRAIN_W - 0.12, 84.6, 26.9, 15.0, 56.0, -20.0),
            (CUT_BACK, 83.6, 26.8, 8.5, 50.0, -12.0),
            (S[2] + 4.0, 84.6, 26.75, 6.5, 48.0, -4.0),
            (S[3] - 0.1, 85.6, 26.7, 3.6, 50.0, 0.0),
            (S[3] + 2.2, 86.0, 26.68, 1.25, 58.0, 6.0),
            (S[4], 86.02, 26.68, 1.1, 60.0, 10.0)]


def geo_cam(t):
    ks = CAM_KEYS
    if t <= ks[0][0]:
        k0 = k1 = ks[0]; q = 0
    elif t >= ks[-1][0]:
        k0 = k1 = ks[-1]; q = 0
    else:
        i = max(j for j in range(len(ks)) if ks[j][0] <= t)
        k0, k1 = ks[i], ks[i + 1]; q = ease((t - k0[0]) / (k1[0] - k0[0]))
    lon, lat = lerp(k0[1], k1[1], q), lerp(k0[2], k1[2], q)
    dist = math.exp(lerp(math.log(k0[3]), math.log(k1[3]), q))
    return lon, lat, dist, lerp(k0[4], k1[4], q), lerp(k0[5], k1[5], q)


def tex_cam(lv, gc, fov=52):
    lon, lat, dist, pitch, yaw = gc
    tx, tz = lv.px(lon, lat)
    d = dist * lv.ppd
    p, y = math.radians(pitch), math.radians(yaw)
    pos = (tx + math.sin(y) * math.cos(p) * d, math.sin(p) * d, tz + math.cos(y) * math.cos(p) * d)
    return t3.Cam(pos, (tx, 0, tz), fov)


def ground_for(gc):
    """Ground image for a geo camera, picking (and cross-fading) the sharpest texture that covers the view."""
    dist = gc[2]
    def g(name, lv):
        return GEO["tex"][name].ground(tex_cam(lv, gc), sky=DEEP), tex_cam(lv, gc), lv
    if dist > 14:
        return g("I", LV_I)
    if dist > 11:
        a, b = g("I", LV_I), g("C", LV_W)
        return Image.blend(a[0], b[0], (14 - dist) / 3), b[1], b[2]
    if dist > 1.9:
        return g("C", LV_W)
    if dist > 1.5:
        a, b = g("C", LV_W), g("Z", LV_Z)
        return Image.blend(a[0], b[0], (1.9 - dist) / 0.4), b[1], b[2]
    return g("Z", LV_Z)


def gpoly(img, cam, lv, gpts, col, width, a=1.0):
    map_poly(img, cam, [to_tex(lv, *p) for p in gpts], col, width, a)


def gscreen(cam, lv, lon, lat):
    x, z = lv.px(lon, lat)
    return cam.screen((x, 0.0, z))


# ── the map scene (lines 1–3) ───────────────────────────────────────────
S_JAY = None


def map_scene(t):
    if TRAIN_W - 0.12 <= t < CUT_BACK:                       # cut-in: realistic train rushes at the camera
        img = bframe("hook", t)
        top_shade(img, 700, 140)
        finish(img, t, False)
        big_center(img, "ab {y}SEEDHI|TRAIN!", 150, t, TRAIN_W, 470)
        flash(img, t, TRAIN_W - 0.12, 0.35, 220)
        source(img, "3D animation (illustrative livery)")
        return img
    gc = geo_cam(t)
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    # India–Nepal border
    ba = 0.55 + 0.45 * ramp(t, INDIA_W, INDIA_W + 0.3)
    for ln in GEO["border"]:
        gpoly(img, cam, lv, ln, VIOLET, 5, ba * (0.8 + 0.2 * math.sin(t * 6)))
    # route + 3D train (from line 2)
    L = GEO["cum"][-1]; s_jay = GEO["s"]["Jaynagar"]
    if t >= CUT_BACK:
        if t < S[3]:
            hs = lerp(0.0, s_jay, ease((t - CUT_BACK - 0.2) / (E[2] - CUT_BACK - 0.1)))
        else:
            hs = lerp(s_jay, L, ease((t - LINE_W) / (E[3] - LINE_W + 0.3)))
        n = int(np.searchsorted(GEO["cum"], hs))
        rpts = [tuple(v) for v in GEO["path"][:n]] + [path_at(hs)]
        gpoly(img, cam, lv, rpts, ORANGE, 6)
        if t > LINE_W:                                        # the exam line Jaynagar–Kurtha
            fr = ramp(t, LINE_W, LINE_W + 1.4)
            kl = GEO["kurtha_line"]; m = max(2, int(len(kl) * fr))
            gpoly(img, cam, lv, [tuple(v) for v in kl[:m]], YELLOW, 8)
        # train: size follows the zoom so it always reads (≈30 % of the view width)
        s_tex = gc[2] * lv.ppd * 0.555 * 0.42 / 142.0            # texture px per metre
        s_geo = s_tex / lv.ppd
        map_train_on(img, cam, lambda s_: to_tex(lv, *path_at(s_ / lv.ppd)), max(hs, 6 * 24.4 * s_geo) * lv.ppd, s_tex, n=6,
                     yaw_off=math.radians(gc[4]))
    finish(img, t)
    # labels
    if t < TRAIN_W:
        ix, iy, _ = gscreen(cam, lv, 81.0, 24.6); nx, ny, _ = gscreen(cam, lv, 84.0, 28.3)
        iy = min(iy, 1300)
        pill_at(img, "INDIA", 76, ORANGE, ix, iy, ramp(t, INDIA_W - 0.1, INDIA_W + 0.1), pop(t, INDIA_W - 0.1))
        pill_at(img, "NEPAL", 64, VIOLET, nx, ny, ramp(t, INDIA_W + 0.4, INDIA_W + 0.6), pop(t, INDIA_W + 0.4), WHITE)
        for t0, txt, y in ((FLIGHT_W, "na FLIGHT", 1500), (BUS_W, "na BUS", 1660)):
            if t > t0 - 0.05:
                put(img, x_stamp(txt), W / 2, y, 1.0, lerp(1.8, 1.0, ease_out((t - t0 + 0.05) / 0.2)))
                shockwave(img, W / 2, y, t, t0, RED, 260, 0.5)
        shadow_text(img, "{o}INDIA{/} se {v}NEPAL{/}…", 88, 380, ramp(t, 0.0, 0.2), pop(t, 0.0))
        source(img, "Map: India's official boundary (Natural Earth)")
        return img
    if t < S[3] - WH:                                          # line 2
        ax, ay, az = gscreen(cam, lv, 82.145, 26.775); jx, jy, jz = gscreen(cam, lv, 85.925, 26.73)
        if az > 0:
            mk.put_pin(img, ax, ay, ramp(t, AYO_W - 0.2, AYO_W), ORANGE, t, AYO_W - 0.2)
            pill_at(img, "AYODHYA (India)", 36, ORANGE, ax, ay + 70, ramp(t, AYO_W, AYO_W + 0.2), pop(t, AYO_W))
        if t > JNK_W - 0.2 and jz > 0:
            mk.put_pin(img, jx, jy, ramp(t, JNK_W - 0.2, JNK_W), VIOLET, t, JNK_W - 0.2)
            pill_at(img, "JANAKPUR DHAM (Nepal)", 36, VIOLET, jx, jy - 120, ramp(t, JNK_W, JNK_W + 0.2), pop(t, JNK_W), WHITE)
        k0 = ramp(t, CUT_BACK, CUT_BACK + 0.25)
        put(img, stamp_sprite("SARYU-KAMALA", ORANGE, 860), W / 2, 330, k0, pop(t, CUT_BACK, 0.35, 0.3))
        shadow_text(img, "{y}EXPRESS", 100, 490, k0, pop(t, CUT_BACK + 0.1))
        if t > KM_W - 0.1:
            q = ease_out((t - KM_W + 0.1) / 0.9)
            km = "604 km" if q >= 0.999 else f"{int(604 * q)} km"
            put(img, pill_sprite(km, 90, YELLOW, NAVY), W / 2, 1480, 1.0, pop(t, KM_W - 0.1, 0.3))
        if t > HRS_W - 0.1:
            pill_at(img, "~19 ghante ka safar", 48, WHITE, W / 2, 1610, ramp(t, HRS_W - 0.1, HRS_W + 0.1), pop(t, HRS_W - 0.1))
        source(img, "Route schematic · Ministry of Railways (PIB) · Map: India's official boundary (Natural Earth)")
        return img
    # line 3: exam point
    for nm_, lo, la, col, dy in (("JAYNAGAR (India)", 86.14, 26.59, WHITE, 70), ("KURTHA (Nepal)", *KURTHA, VIOLET, -70),
                                 ("Janakpur", 85.925, 26.73, VIOLET, 60)):
        x, y, z = gscreen(cam, lv, lo, la)
        if z > 0 and t > LINE_W - 0.2:
            ImageDraw.Draw(img).ellipse((x - 10, y - 10, x + 10, y + 10), fill=col, outline=NAVY, width=3)
            pill_at(img, nm_, 34, col, x, y + dy, ramp(t, LINE_W - 0.2, LINE_W), pop(t, LINE_W - 0.2), WHITE if col == VIOLET else NAVY)
    put(img, stamp_sprite("EXAM POINT", YELLOW, 720), W / 2, 330, ramp(t, EXAM_W - 0.1, EXAM_W + 0.05),
        lerp(1.8, 1.0, ease_out((t - EXAM_W + 0.1) / 0.25)))
    if t > LINE_W:
        pill_at(img, "Jaynagar–Kurtha line · 34.9 km", 42, YELLOW, W / 2, 510, ramp(t, LINE_W, LINE_W + 0.2), pop(t, LINE_W))
    if t > FIRST_W - 0.1:
        k1 = ramp(t, FIRST_W - 0.1, FIRST_W + 0.1)
        shockwave(img, W / 2, 1440, t, FIRST_W, YELLOW, 520)
        shadow_text(img, "India–Nepal ka {y}PEHLA{/}|BROAD GAUGE passenger rail link", 66, 1440, k1, pop(t, FIRST_W - 0.1))
        pill_at(img, "Shuru: 2 April 2022", 42, YELLOW, W / 2, 1620, ramp(t, FIRST_W + 0.4, FIRST_W + 0.6), pop(t, FIRST_W + 0.4))
    source(img, "Source: Ministry of Railways (PIB) · line schematic · Map: India's official boundary (Natural Earth)")
    return img


# ── 4. border pillar (Blender) ──────────────────────────────────────────
def border(t):
    img = bframe("border", t)
    top_shade(img, 600, 130)
    finish(img, t, False)
    if t > S[4] + 0.1:
        k = ramp(t, S[4] + 0.1, S[4] + 0.3) * (1 - ramp(t, STATION_W - 0.2, STATION_W))
        shadow_text(img, "India ke {o}JAYNAGAR{/} se sirf", 64, 360, k, pop(t, S[4] + 0.1))
        put(img, pill_sprite("3 km → BORDER", 84, YELLOW, NAVY), W / 2, 480, k * ramp(t, BORDER_W - 0.1, BORDER_W + 0.1), pop(t, BORDER_W - 0.1, 0.3))
    if t > STATION_W - 0.05:
        put(img, stamp_sprite("NEPAL!", VIOLET), W / 2, 420, 1.0, lerp(2.0, 1.0, ease_out((t - STATION_W + 0.05) / 0.2)))
        flash(img, t, STATION_W - 0.05, 0.3, 160)
    if t > INARWA_W - 0.15:
        pill_at(img, "Pehla station: INARWA", 50, VIOLET, W / 2, 1400, ramp(t, INARWA_W - 0.15, INARWA_W + 0.05), pop(t, INARWA_W - 0.15), WHITE)
    source(img, "3D animation · boundary pillar illustrative")
    return img


# ── quiz background: slowly orbiting India–Nepal map (no state names) ───
def quizbg(t):
    q = (t - S[6]) / (DUR - S[6])
    gc = (84.0, 27.4, 13.0, 62.0, lerp(-12, 12, q))
    img, cam, lv = ground_for(gc)
    img = img.convert("RGBA")
    for ln in GEO["border"]:
        gpoly(img, cam, lv, ln, VIOLET, 5, 0.85)
    finish(img, t)
    return img


def render(name_, t):
    return {"map": map_scene, "border": border, "visa": visa, "quizbg": quizbg}[name_](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, render, WH)
    mk.quiz_overlay(img, t, S[6], S[7], "Nepal ki seema India ke", "kitne rajyon se lagti hai?", ("4", "5", "6", "7"))
    ke = ramp(t, S[7] - 0.2, S[7] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Ministry of Railways (PIB) · Embassy of India, Kathmandu · Map: Natural Earth"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    setup()
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only, no sound effects
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "saryu_kamala_remake.mp4")
