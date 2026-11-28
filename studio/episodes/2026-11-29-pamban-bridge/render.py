"""New Pamban Bridge — "Ye bridge khud UPAR uth jaata hai… train ke liye neeche, jahaaz ke liye upar!"  (v2)
v2 after Harsh's review (23 Nov 2026, rated 3/5): real 3D animation instead of circled photos, sharp map zoom,
no quiz teaser in the hook, no ring/circle highlights.
Scenes:
  hook (1): 3D (scene3d.py) — span rises, drops for a train that whooshes across, rises again, a ship comes
            through towards the camera; height counter
  intro (2): real dusk photo of the lift towers as a card, "INDIA KA PEHLA" stamp
  map (3): India → Tamil Nadu → Pamban Strait (sharp levels at every zoom), bridge line draws itself, 2.07 km
  lift (4): 3D close-up — 72.5 m dimension line, span rises with a live "N m UPAR" gauge and counterweights
            dropping, then a ship sails under, "+3 m OONCHA"
  old (5): real photo of the 1914 bridge → 3D old bridge whose two leaves open like scissors, hand-crank
  quiz (6) · end card (7)
Quiz answer (RVNL) must never appear on screen or in credits.
Voice: Indic Parler-TTS "rudra". Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon
import mapkit as mk
import scene3d as s3
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, to_screen,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
S = {i: T[i][0] for i in T}; E = {i: T[i][1] for i in T}
DUR = round(E[7] + 1.6, 2)
WH = 0.15
# word timings inside lines (pauses in the Parler clips)
UP1 = S[1] + 0.92          # "khud UPAR uth jaata hai"
TRAIN = S[1] + 2.18        # "train ke liye neeche"
JAH = S[1] + 3.36          # "jahaaz ke liye upar"
JOIN = S[3] + 2.36         # "ye mainland ko Rameswaram dweep se jodta hai"
LIFT0, LIFT1 = S[4] + 0.45, S[4] + 3.0
SHIP = S[4] + 3.72         # "taaki jahaaz neeche se nikal sakein"
KAINCHI = S[5] + 2.28      # "kainchi ki tarah khulta tha"
HAATH = S[5] + 3.82        # "wo bhi haath se"
SCENES = [("hook", -9, S[2] - WH), ("intro", S[2] - WH, S[3] - WH), ("map", S[3] - WH, S[4] - WH),
          ("lift", S[4] - WH, S[5] - WH),
          ("oldphoto", S[5] - WH, KAINCHI - WH), ("old3d", KAINCHI - WH, DUR + 9)]
DEEP = (8, 34, 78)

CREDIT = {
    "new_dusk.jpg": "New Pamban Bridge · Photo: Kiran Kumar Bharati (2025) · Wikimedia Commons, CC BY-SA 4.0",
    "old_open.jpg": "Old Pamban Bridge (1914) · Photo: Vensatry (2013) · Wikimedia Commons, CC BY-SA 3.0 (cropped)",
}


def seg(t, a, b):
    return ease(min(max((t - a) / max(b - a, 1e-6), 0), 1))


def cam_keys(keys, t):
    """keys: (t, pos3, target3, fov) — eased between keys."""
    if t <= keys[0][0]:
        k = keys[0]; return s3.Cam(k[1], k[2], k[3])
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            q = seg(t, a[0], b[0])
            lp = lambda u, v: [lerp(x, y, q) for x, y in zip(u, v)]
            return s3.Cam(lp(a[1], b[1]), lp(a[2], b[2]), lerp(a[3], b[3], q))
    k = keys[-1]; return s3.Cam(k[1], k[2], k[3])


def screen(cam, p):
    sc, z = cam.proj(np.array([p], float))
    return sc[0, 0] / s3.SS, sc[0, 1] / s3.SS


def shadow_text(img, markup, size, y, k, sc=1.0, width=10):
    sp = rich_sprite(markup, size, 900, width)
    put(img, sp, W / 2, y, k, sc * mk.fit(sp))


def top_shade(img, h=760, a=150):
    g = np.linspace(1, 0, h, dtype=np.float32) ** 1.4
    lay = np.zeros((h, W, 4), np.uint8); lay[..., :3] = DEEP; lay[..., 3] = (g * a)[:, None].astype(np.uint8)
    img.alpha_composite(Image.fromarray(lay, "RGBA"))


def streaks(img, t, a=1.0, seed=1):
    """Speed lines for the train pass."""
    if a <= 0:
        return
    rng = np.random.default_rng(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(26):
        y = rng.uniform(500, 1500); ln = rng.uniform(120, 380)
        x = (rng.uniform(0, W + ln) + t * 2600) % (W + ln * 2) - ln
        d.line((x, y, x + ln, y), fill=(255, 255, 255, int(rng.uniform(40, 110) * a)), width=int(rng.uniform(2, 5)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.5)))


# ── 1. hook: 3D, span up → down for a train → up for a ship ─────────────
def hook_state(t):
    up1 = seg(t, UP1 - 0.55, UP1 + 0.75)                 # rises while "khud UPAR uth jaata hai"
    down = seg(t, TRAIN - 0.35, TRAIN + 0.12)            # drops just before "train ke liye neeche"
    up2 = seg(t, JAH - 0.15, JAH + 0.7)                  # rises again on "jahaaz ke liye upar"
    lift = 17 * (up1 * (1 - down) + up2)
    tr = None
    if TRAIN - 0.05 < t < JAH + 0.2:
        tr = lerp(-30, 205, seg(t, TRAIN - 0.05, JAH - 0.2))
    sh = None
    if t > JAH - 0.1:
        sh = lerp(-120, 70, min(1, (t - JAH + 0.1) / 1.65))
    return dict(lift=lift, train_x=tr, ship_z=sh, t=t)


HOOK_CAM = [(-0.2, (118, 7, 134), (2, 19, 0), 60), (TRAIN - 0.3, (92, 13, 108), (2, 17, 0), 62),
            (JAH, (78, 11, 100), (2, 16, 0), 64), (S[2], (62, 8, 104), (0, 15, 12), 66)]


def hook(t):
    st = hook_state(t)
    cam = cam_keys(HOOK_CAM, t)
    img = s3.render(cam, st)
    if st["train_x"] is not None:
        streaks(img, t, vis(t, TRAIN, JAH - 0.25, 0.1, 0.2) * 0.8)
    top_shade(img)
    img.alpha_composite(mk.vertical_shade())
    kg = vis(t, UP1 - 0.4, S[2] - 0.1, 0.2, 0.2)           # live height gauge next to the right tower
    if kg > 0:
        x, y = screen(cam, (-s3.TOWER_X + 8, s3.DECK_Y + st["lift"] + 3, 7))
        put(img, pill_sprite(f"{int(round(st['lift'])):d} m", 46, CYAN, NAVY), min(max(x, 170), W - 170), y - 40, kg)
    if t < TRAIN - 0.05:
        shadow_text(img, "Ye bridge khud|{o}UPAR{/} uth jaata hai!", 96, 380, ramp(t, 0.0, 0.2), pop(t, 0.0, 0.3))
    elif t < JAH - 0.05:
        shadow_text(img, "TRAIN ke liye|{y}NEECHE", 104, 380, 1.0, pop(t, TRAIN - 0.05, 0.3, 0.2))
    else:
        shadow_text(img, "JAHAAZ ke liye|{o}UPAR!", 104, 380, 1.0, pop(t, JAH - 0.05, 0.3, 0.2))
    put(img, rich_sprite("3D illustration", 22, 650, 4), W / 2, 1765, 0.8)
    return img


# ── photos ──────────────────────────────────────────────────────────────
@lru_cache(8)
def photo(name):
    p = os.path.join(HERE, "assets", name.replace(".jpg", "_x2.jpg"))
    return Image.open(p if os.path.exists(p) else os.path.join(HERE, "assets", name)).convert("RGB")


def full_photo(name, t, a, b, k0, k1):
    im = photo(name)
    q = seg(t, a, b)
    cx, cy, z = (lerp(u, v, q) for u, v in zip(k0, k1))
    h = min(im.height, im.width * H / W) / z; w = h * W / H
    x0 = min(max(cx * im.width - w / 2, 0), im.width - w); y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)).convert("RGBA")


@lru_cache(4)
def blurred_bg(name, dark=0.45):
    im = photo(name)
    sc = max(W / im.width, H / im.height)
    b = im.resize((int(im.width * sc) + 2, int(im.height * sc) + 2), Image.BICUBIC)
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


def credit(img, t, key, a, y_tag=1640, y_cred=1700, k=1.0):
    k *= ramp(t, a, a + 0.3)
    if k <= 0:
        return
    put(img, pill_sprite("REAL PHOTO", 28, RED, WHITE), W / 2, y_tag, k)
    sp = rich_sprite(CREDIT[key], 21, 650, 4)
    put(img, sp, W / 2, y_cred, k * 0.95, mk.fit(sp))


@lru_cache(4)
def stamp_sprite(txt, col, w=760):
    s = Image.new("RGBA", (w, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((12, 12, w - 12, 218), 34, outline=col + (255,), width=14)
    f = mk.MONT(110, 900)
    while f.getlength(txt) > w - 90:
        f = mk.MONT(f.size - 4, 900)
    d.text((w / 2, 115), txt, font=f, anchor="mm", fill=col, stroke_width=3, stroke_fill=(110, 40, 0))
    return s.rotate(-7, expand=True, resample=Image.BICUBIC)


def light_sweep(img, t, a, dur=0.9):
    """A soft diagonal shine that passes over the frame once."""
    q = (t - a) / dur
    if not 0 < q < 1:
        return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x = lerp(-600, W + 600, q)
    d.polygon([(x - 120, 0), (x + 60, 0), (x - 340, H), (x - 520, H)], fill=(255, 255, 255, 46))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40)))


# ── 2. intro: real dusk photo card ──────────────────────────────────────
def intro(t):
    a = S[2]
    img = blurred_bg("new_dusk.jpg").copy()
    q = ease_out((t - a + 0.1) / 0.5)
    put(img, card("new_dusk.jpg", 980, 690, 1.0 + (t - a) * 0.035, 0.5, 0.55), W / 2, 960 + (1 - q) * 280, min(1, q * 1.4))
    light_sweep(img, t, a + 0.5)
    img.alpha_composite(mk.vertical_shade())
    shadow_text(img, "NEW PAMBAN|{o}BRIDGE", 104, 440, ramp(t, a, a + 0.25), pop(t, a))
    ks = ramp(t, a + 1.5, a + 1.75)
    if ks > 0:
        put(img, stamp_sprite("INDIA KA PEHLA!", ORANGE), W / 2, 1390, ks, lerp(1.9, 0.9, ease_out((t - a - 1.5) / 0.25)))
    sp = rich_sprite("{c}vertical-lift{/} railway SEA bridge", 50, 850, 6)
    put(img, sp, W / 2, 1530, ramp(t, a + 2.4, a + 2.7), mk.fit(sp))
    credit(img, t, "new_dusk.jpg", a + 0.3)
    return img


# ── 3. map (every zoom step has a level sharp enough for it) ────────────
LEVELS = [mk.Level("W", 62, 100, 2, 36, 72), mk.Level("T", 74, 84, 4, 16, 300),
          mk.Level("M", 78.0, 80.4, 8.2, 10.4, 1200), mk.Level("P", 78.8, 79.6, 8.85, 9.7, 3600),
          mk.Level("Z", 79.08, 79.33, 9.16, 9.40, 12000)]
MANDAPAM = (79.125, 9.278); RAMESWARAM = (79.312, 9.288); BR0 = (79.1937, 9.2797); BR1 = (79.2125, 9.2826)
BRIDGE = mk.make_path([BR0, BR1])
CAM = [(S[3] - 0.5, 80.0, 17.0, 16.5), (S[3] + 0.1, 80.0, 17.0, 16.5), (S[3] + 1.3, 79.0, 9.9, 3.2),
       (S[3] + 2.3, 79.20, 9.272, 0.40), (JOIN + 0.7, 79.205, 9.276, 0.36), (JOIN + 1.6, 79.203, 9.281, 0.10),
       (S[4], 79.203, 9.281, 0.095)]
BR_T0 = JOIN + 1.1
_ready = False


def setup():
    """The 1:10M Natural Earth coast joins Rameswaram island to the mainland — carve the ~2 km Pamban channel."""
    global _ready
    if _ready:
        return
    rng = np.random.default_rng(1)
    lats = np.linspace(9.20, 9.36, 40)
    west = [(79.1945 + 0.0012 * math.sin(la * 900) + rng.uniform(-0.0006, 0.0006), la) for la in lats]
    east = [(79.2115 + 0.0012 * math.sin(la * 700 + 1) + rng.uniform(-0.0006, 0.0006), la) for la in lats[::-1]]
    ch = Polygon(west + east)
    for i, (n, c, g) in enumerate(mk.COUNTRIES):
        if n == "India":
            g2 = g.difference(ch); mk.COUNTRIES[i] = (n, c, g2); mk.BYNAME["India"] = g2
    mk.build_levels(LEVELS[:2], {"India": (mk.BYNAME["India"], (255, 214, 150), 0.18)}, OUT + "cache")
    mk.build_levels(LEVELS[2:], {}, OUT + "cache")      # no glow at close zoom (its blur radius grows with ppd)
    _ready = True


def map_scene(t):
    setup()
    a = S[3]
    cx, cy, vw = mk.camera(CAM, t)
    cam = (cx, cy + 0.06 * vw * H / W, vw)
    img = mk.map_frame(LEVELS, cam, {"India": 0.35 * vis(t, a - 0.3, a + 1.6, 0.3, 0.4)})
    ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    fr = ease((t - BR_T0) / 1.1) if t > BR_T0 else 0
    if fr > 0:
        mk.glow_line(d, mk.screen_pts(mk.path_upto(BRIDGE, fr), cam, 2), ORANGE, 11, 1.0, 2)
    img.alpha_composite(ov.resize((W, H), Image.LANCZOS))
    if fr > 0:
        x, y = mk.screen_pts(mk.path_upto(BRIDGE, fr if t < BR_T0 + 1.2 else ((t - BR_T0 - 1.2) * 0.5) % 1), cam)[-1]
        put(img, mk.radial(YELLOW, 60, 1.4), x, y, 0.8)
    img.alpha_composite(mk.vertical_shade())
    for (lon, lat), nm, t0, col, dx, dy in ((MANDAPAM, "Mandapam (mainland)", a + 2.4, RED, -40, 90),
                                             (RAMESWARAM, "Rameswaram island", JOIN + 0.3, ORANGE, -60, 90)):
        k = ramp(t, t0, t0 + 0.3) * (1 - ramp(t, JOIN + 0.8, JOIN + 1.1))
        if k > 0:
            x, y = to_screen(lon, lat, cam)
            mk.put_pin(img, x, y, k, col, t, t0)
            put(img, pill_sprite(nm, 34, WHITE, NAVY), x + dx, y + dy, k, pop(t, t0))
    kt = vis(t, a + 0.9, a + 2.3, 0.25, 0.25)
    if kt > 0:
        x, y = to_screen(78.6, 10.9, cam)
        put(img, pill_sprite("TAMIL NADU", 40, WHITE, NAVY), x, y, kt, pop(t, a + 0.9))
    ke = ramp(t, BR_T0 + 0.2, BR_T0 + 0.5)
    if ke > 0:
        x, y = to_screen(*BR0, cam); put(img, pill_sprite("MAINLAND", 34, WHITE, NAVY), x - 60, y - 90, ke, pop(t, BR_T0 + 0.2))
        x, y = to_screen(*BR1, cam); put(img, pill_sprite("RAMESWARAM ISLAND", 34, WHITE, NAVY), x + 40, y - 90, ke, pop(t, BR_T0 + 0.4))
    kk = ramp(t, BR_T0 + 1.1, BR_T0 + 1.35)
    if kk > 0:
        x, y = to_screen((BR0[0] + BR1[0]) / 2, (BR0[1] + BR1[1]) / 2, cam)
        put(img, pill_sprite("2.07 km", 54, ORANGE, WHITE), x, y + 150, kk, pop(t, BR_T0 + 1.1, 0.4, 0.3))
    ks = ramp(t, a + 2.3, a + 2.6)
    if ks > 0:
        x, y = to_screen((BR0[0] + BR1[0]) / 2, 9.30, cam)
        put(img, rich_sprite("{c}PAMBAN STRAIT", 46, 900, 6), x, min(max(y, 560), 1250), ks)
    mk.caption(img, t, "Tamil Nadu · {c}Pamban Strait", a, JOIN - 0.05, 64)
    mk.caption(img, t, "Mainland + {o}Rameswaram{/} island|ko jodta hai", JOIN, S[4] - 0.05, 60)
    put(img, rich_sprite("Map: Natural Earth (coast simplified) · bridge line approximate", 22, 650, 4), W / 2, 1765,
        vis(t, a + 2.0, S[4], 0.3, 0.2) * 0.85)
    return img


# ── 4. 3D close-up of the lift, then the real photo ─────────────────────
LIFT_CAM = [(S[4] - 0.3, (72, 9, 92), (2, 12, 0), 62), (LIFT1, (66, 14, 88), (2, 17, 0), 64),
            (S[5], (40, 6, 96), (0, 15, 8), 60)]


def lift_scene(t):
    a = S[4]
    h = 17 * seg(t, LIFT0, LIFT1)
    cam = cam_keys(LIFT_CAM, t)
    sh = lerp(-150, 60, (t - SHIP + 0.9) / 2.6) if t > SHIP - 0.9 else None
    img = s3.render(cam, dict(lift=h, ship_z=sh, t=t))
    top_shade(img)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    kb = vis(t, a + 0.1, LIFT0 + 0.9, 0.3, 0.3)
    pm = None
    if kb > 0:   # 72.5 m dimension line along the front of the span
        y3 = s3.DECK_Y - s3.GIRDER_D - 1.2 + h
        p0 = screen(cam, (-s3.SPAN_HALF, y3, 3.6)); p1 = screen(cam, (s3.SPAN_HALF, y3, 3.6))
        q = seg(t, a + 0.1, a + 0.7)
        pm = (lerp(p0[0], p1[0], 0.5), lerp(p0[1], p1[1], 0.5))
        e0 = (lerp(pm[0], p0[0], q), lerp(pm[1], p0[1], q)); e1 = (lerp(pm[0], p1[0], q), lerp(pm[1], p1[1], q))
        c = YELLOW + (int(255 * kb),)
        d.line((e0, e1), fill=c, width=7)
        for e in (e0, e1):
            d.line((e[0], e[1] - 22, e[0], e[1] + 22), fill=c, width=7)
    km = ramp(t, LIFT0 - 0.1, LIFT0 + 0.2)
    if km > 0:   # height gauge: from the old deck level up to the moving span
        x0 = -s3.TOWER_X + 9
        pb = screen(cam, (x0, s3.DECK_Y, 5)); pt = screen(cam, (x0, s3.DECK_Y + h, 5))
        c = CYAN + (int(255 * km),)
        d.line((pb, pt), fill=c, width=8)
        for p in (pb, pt):
            d.line((p[0] - 30, p[1], p[0] + 30, p[1]), fill=c, width=8)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
    if pm is not None:
        put(img, pill_sprite("72.5 m", 46, YELLOW, NAVY), pm[0], pm[1] + 60, kb, pop(t, a + 0.4))
    if km > 0:
        pt = screen(cam, (-s3.TOWER_X + 9, s3.DECK_Y + h, 5))
        put(img, pill_sprite(f"{int(round(h))} m UPAR", 46, CYAN, NAVY), min(max(pt[0] + 60, 230), W - 230), pt[1] - 60, km)
    img.alpha_composite(mk.vertical_shade())
    if t < SHIP - 0.05:
        shadow_text(img, "Beech ka hissa|{o}LIFT{/} ki tarah {c}17 m{/} UPAR", 66, 400, ramp(t, a, a + 0.25), pop(t, a))
    else:
        shadow_text(img, "Jahaaz {c}NEECHE{/} se|nikal jaata hai", 76, 400, 1.0, pop(t, SHIP - 0.05, 0.3, 0.2))
    kc = vis(t, LIFT1 - 0.3, SHIP + 0.2, 0.25, 0.2)
    if kc > 0:
        put(img, rich_sprite("counterweights {y}NEECHE{/} jaate hain", 38, 900, 5), W / 2, 1560, kc * 0.95, pop(t, LIFT1 - 0.3))
    kh = ramp(t, SHIP + 0.5, SHIP + 0.75)
    if kh > 0:
        put(img, pill_sprite("+3 m OONCHA (purane se)", 46, YELLOW, NAVY), W / 2, 1560, kh, pop(t, SHIP + 0.5))
    put(img, rich_sprite("3D illustration · Facts: Ministry of Railways (PIB)", 22, 650, 4), W / 2, 1765, 0.85)
    return img


# ── 5. the 1914 bridge: photo, then 3D leaves opening like scissors ─────
def crank_icon(t):
    k = 2; r = 70
    s = Image.new("RGBA", (2 * r * k, 2 * r * k), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    c = r * k
    d.ellipse((8 * k, 8 * k, 2 * c - 8 * k, 2 * c - 8 * k), outline=WHITE, width=10 * k)
    for i in range(6):
        an = t * 3 + i * math.pi / 3
        d.line((c, c, c + (c - 14 * k) * math.cos(an), c + (c - 14 * k) * math.sin(an)), fill=WHITE, width=6 * k)
    an = t * 3
    hx, hy = c + (c - 14 * k) * math.cos(an), c + (c - 14 * k) * math.sin(an)
    d.ellipse((hx - 14 * k, hy - 14 * k, hx + 14 * k, hy + 14 * k), fill=YELLOW)
    d.ellipse((c - 12 * k, c - 12 * k, c + 12 * k, c + 12 * k), fill=YELLOW)
    return s.resize((2 * r, 2 * r), Image.LANCZOS)


def oldphoto(t):
    a = S[5]
    img = blurred_bg("old_open.jpg").copy()
    q = ease_out((t - a + 0.1) / 0.45)
    put(img, card("old_open.jpg", 980, 625, 1.0 + (t - a) * 0.06, 0.42, 0.6), W / 2, 1020 + (1 - q) * 240, min(1, q * 1.4))
    light_sweep(img, t, a + 0.4)
    img.alpha_composite(mk.vertical_shade())
    k = ramp(t, a + 0.05, a + 0.3)
    put(img, rich_sprite("{o}1914", 190, 900, 12, spacing=6), W / 2, 430, k, lerp(1.7, 1.0, ease_out((t - a - 0.05) / 0.3)))
    put(img, rich_sprite("ka PURANA bridge", 64, 900, 8), W / 2, 580, ramp(t, a + 0.5, a + 0.8), pop(t, a + 0.5))
    credit(img, t, "old_open.jpg", a + 0.3, 1440, 1500)
    return img


OLD_CAM = [(KAINCHI - 0.3, (84, 11, 104), (2, 11, 0), 62), (HAATH + 1.5, (72, 14, 94), (2, 13, 0), 64)]


def old3d(t):
    ang = 62 * seg(t, KAINCHI + 0.05, KAINCHI + 1.2) + (4 * math.sin((t - KAINCHI - 1.2) * 1.5) if t > KAINCHI + 1.2 else 0)
    cam = cam_keys(OLD_CAM, t)
    img = s3.render(cam, dict(old=ang, t=t))
    top_shade(img)
    img.alpha_composite(mk.vertical_shade())
    shadow_text(img, "{o}1914{/} ka purana bridge|{y}KAINCHI{/} ki tarah khulta tha", 62, 400, 1.0, pop(t, KAINCHI - WH, 0.3, 0.15))
    kh = ramp(t, HAATH, HAATH + 0.25)
    if kh > 0:
        put(img, crank_icon(t), W / 2 - 250, 1430, kh, pop(t, HAATH))
        put(img, rich_sprite("wo bhi {y}HAATH SE!", 60, 900, 7), W / 2 + 70, 1430, kh, pop(t, HAATH))
    put(img, rich_sprite("3D illustration (Scherzer rolling-lift span, simplified)", 22, 650, 4), W / 2, 1765, 0.85)
    return img


def render(name, t):
    return {"hook": hook, "intro": intro, "map": map_scene, "lift": lift_scene,
            "oldphoto": oldphoto, "old3d": old3d}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, render, WH)
    mk.quiz_overlay(img, t, S[6], S[7], "New Pamban Bridge", "kisne banaya?", ("IRCON", "RVNL", "L&T", "RITES"))
    ke = ramp(t, S[7] - 0.2, S[7] + 0.25)
    if ke > 0:
        put(img, mk.end_card("Photos: Wikimedia Commons (CC0, CC BY-SA) · Map: Natural Earth · Facts: Ministry of Railways (PIB)"),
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
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "pamban.mp4")
