"""EPFO withdrawal reforms (240th CBT, 19 Nov 2026) — drawn explainer, no map.
Scenes: phone with monthly "PF credited" notifications (hook) · EPFO + 3 badlaav cards · PF vault paying out in instalments ·
minimum-balance jar 25% → 10% · calendar 12 → 2 months · APPROVED stamp + NOTIFICATION PENDING tag · quiz · end card.
Voice: male_hype (M3). Usage: python render.py [preview t1 t2 …]"""
import os, sys, json, math
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import mapkit as mk
from mapkit import (W, H, put, rich_sprite, pill_sprite, ramp, vis, pop, lerp, ease, ease_out, MONT,
                    NAVY, ORANGE, YELLOW, CYAN, RED, GREEN, WHITE, VIOLET)

OUT = os.path.join(HERE, "out") + "/"
os.makedirs(OUT + "prev", exist_ok=True)
T = {x["i"]: (x["start"], x["end"]) for x in json.load(open(os.path.join(HERE, "timing.json")))}
s1, s2, s3, s4, s5, s6, s7, s8 = (T[i][0] for i in range(1, 9))
DUR = round(T[8][1] + 1.6, 2)
WH = 0.15
SCENES = [("hook", -9, s2 - WH), ("cards", s2 - WH, s3 - WH), ("swp", s3 - WH, s4 - WH), ("jar", s4 - WH, s5 - WH),
          ("cal", s5 - WH, s6 - WH), ("stamp", s6 - WH, s7 - WH), ("quiz", s7 - WH, DUR + 9)]
GOLD, GOLD_D = (255, 196, 60), (214, 140, 20)
SOURCE = "Source: EPFO 240th CBT meeting · 19 Nov 2026"


# ── background: navy gradient, coloured glow, drifting coins ────────────
@lru_cache(8)
def bg_base(glow):
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array((10, 20, 52), np.float32), np.array((22, 44, 104), np.float32)
    g = top + (bot - top) * y
    img = Image.fromarray(np.broadcast_to(g, (H, W, 3)).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for i in range(0, W, 90):                        # faint grid
        d.line([(i, 0), (i, H)], fill=(255, 255, 255, 10))
    for j in range(0, H, 90):
        d.line([(0, j), (W, j)], fill=(255, 255, 255, 10))
    put(img, mk.radial(glow, 520, 1.6), W / 2, 1150, 0.55)
    return img


@lru_cache(16)
def coin(r=40, face=True):
    k = 3; s = r * 2 * k
    im = Image.new("RGBA", (s + 8 * k, s + 8 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((4 * k, 6 * k, s + 4 * k, s + 6 * k), fill=GOLD_D)
    d.ellipse((4 * k, 2 * k, s + 4 * k, s + 2 * k), fill=GOLD)
    d.ellipse((4 * k + s * 0.12, 2 * k + s * 0.12, s * 0.88 + 4 * k, s * 0.88 + 2 * k), outline=(255, 226, 140), width=2 * k)
    if face:
        d.text((s / 2 + 4 * k, s / 2 + 2 * k), "₹", font=MONT(int(r * 1.1 * k), 900), anchor="mm", fill=GOLD_D)
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


def bg(t, glow=ORANGE):
    img = bg_base(glow).copy()
    for i in range(14):                              # drifting background coins
        x = (i * 173 + 40) % W
        y = (H + 200) - ((t * (30 + i % 4 * 12) + i * 260) % (H + 400))
        put(img, coin(18 + i % 3 * 8), x + math.sin(t + i) * 20, y, 0.16)
    return img


def zoomcam(img, t, a, b, z0=1.0, z1=1.06, dx=0, dy=0):
    """Slow push-in over the scene (a..b)."""
    k = ease(min(max((t - a) / max(b - a, 0.1), 0), 1))
    z = lerp(z0, z1, k)
    w, h = W / z, H / z
    cx = min(max(W / 2 + dx * k, w / 2), W - w / 2)
    cy = min(max(H / 2 + dy * k, h / 2), H - h / 2)
    return img.resize((W, H), Image.BILINEAR, box=(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))


def card(w, h, fill=(255, 255, 255), r=34, border=None, bw=6, shadow=True):
    c = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((30, 40, 30 + w, 40 + h), r, fill=(0, 0, 0, 150))
        c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    ImageDraw.Draw(c).rounded_rectangle((30, 30, 30 + w, 30 + h), r, fill=fill, outline=border, width=bw if border else 0)
    return c


def tick(d, cx, cy, r, col=GREEN):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    d.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)], fill=WHITE, width=max(3, int(r * 0.22)), joint="curve")


def text(d, xy, s, size, col=NAVY, weight=850, anchor="mm"):
    d.text(xy, s, font=MONT(size, weight), anchor=anchor, fill=col)


# ── illustrations (flat style, drawn in code) ──────────────────────────
SKIN, SKIN_D = (236, 186, 146), (206, 150, 112)


def person(pose="retiree", t=0.0, h=420):
    """Flat-style person, facing the viewer. pose: 'retiree' (white hair, glasses, kurta, waving)
    or 'worker' (side-ish walking with a briefcase)."""
    k = 3; w = int(h * 0.62)
    im = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda x, y: (x * w * k, y * h * k)
    lw = int(0.05 * h * k)
    if pose == "retiree":
        body, pants, hair = (90, 150, 220), (60, 64, 84), (238, 238, 238)
        d.line([P(0.42, 0.66), P(0.40, 0.97)], fill=pants, width=lw + 6)            # legs
        d.line([P(0.58, 0.66), P(0.60, 0.97)], fill=pants, width=lw + 6)
        d.ellipse((*P(0.32, 0.94), *P(0.46, 1.0)), fill=(50, 40, 36)); d.ellipse((*P(0.54, 0.94), *P(0.68, 1.0)), fill=(50, 40, 36))
        d.rounded_rectangle((*P(0.26, 0.30), *P(0.74, 0.72)), int(0.12 * w * k), fill=body)   # kurta
        d.line([P(0.5, 0.32), P(0.5, 0.5)], fill=(70, 120, 190), width=int(lw * 0.4))
        wave = math.sin(t * 7) * 0.06                                                  # waving right arm
        d.line([P(0.72, 0.36), P(0.90, 0.24 + wave), P(0.92, 0.08 + wave)], fill=body, width=lw + 4, joint="curve")
        d.ellipse((*P(0.86, 0.02 + wave), *P(0.98, 0.10 + wave)), fill=SKIN)
        d.line([P(0.28, 0.36), P(0.16, 0.55), P(0.24, 0.66)], fill=body, width=lw + 4, joint="curve")
        d.ellipse((*P(0.19, 0.62), *P(0.30, 0.70)), fill=SKIN)
        d.ellipse((*P(0.33, 0.04), *P(0.67, 0.30)), fill=SKIN)                          # head
        d.chord((*P(0.31, 0.02), *P(0.69, 0.22)), 180, 360, fill=hair)                  # white hair
        d.ellipse((*P(0.29, 0.12), *P(0.35, 0.22)), fill=hair); d.ellipse((*P(0.65, 0.12), *P(0.71, 0.22)), fill=hair)
        d.arc((*P(0.40, 0.21), *P(0.60, 0.27)), 0, 180, fill=hair, width=int(lw * 0.7))  # moustache
        for cx in (0.43, 0.57):                                                        # glasses
            d.ellipse((*P(cx - 0.055, 0.135), *P(cx + 0.055, 0.185)), outline=(40, 40, 50), width=int(lw * 0.3))
            d.ellipse((*P(cx - 0.012, 0.152), *P(cx + 0.012, 0.168)), fill=(40, 30, 30))
        d.line([P(0.485, 0.16), P(0.515, 0.16)], fill=(40, 40, 50), width=int(lw * 0.3))
        d.arc((*P(0.44, 0.215), *P(0.56, 0.265)), 20, 160, fill=(150, 60, 60), width=int(lw * 0.35))   # smile
    else:  # worker walking with a briefcase (facing right)
        body, pants, hair = (240, 240, 245), (40, 52, 90), (40, 32, 30)
        sw = math.sin(t * 9) * 0.10
        d.line([P(0.48, 0.64), P(0.40 + sw, 0.97)], fill=pants, width=lw + 8)
        d.line([P(0.52, 0.64), P(0.60 - sw, 0.97)], fill=pants, width=lw + 8)
        d.ellipse((*P(0.32 + sw, 0.94), *P(0.48 + sw, 1.0)), fill=(30, 26, 24)); d.ellipse((*P(0.52 - sw, 0.94), *P(0.68 - sw, 1.0)), fill=(30, 26, 24))
        d.rounded_rectangle((*P(0.30, 0.30), *P(0.70, 0.68)), int(0.1 * w * k), fill=body)    # shirt
        d.polygon([P(0.47, 0.31), P(0.53, 0.31), P(0.55, 0.52), P(0.50, 0.58), P(0.45, 0.52)], fill=ORANGE)   # tie
        d.line([P(0.68, 0.36), P(0.74 - sw * 0.5, 0.60)], fill=body, width=lw + 4)
        d.rounded_rectangle((*P(0.66 - sw * 0.5, 0.60), *P(0.98 - sw * 0.5, 0.80)), int(0.03 * w * k), fill=(120, 72, 40))   # briefcase
        d.rounded_rectangle((*P(0.76 - sw * 0.5, 0.56), *P(0.88 - sw * 0.5, 0.61)), int(0.01 * w * k), outline=(90, 52, 30), width=int(lw * 0.4))
        d.line([P(0.32, 0.36), P(0.24 + sw * 0.5, 0.60)], fill=body, width=lw + 4)
        d.ellipse((*P(0.19 + sw * 0.5, 0.57), *P(0.29 + sw * 0.5, 0.65)), fill=SKIN)
        d.ellipse((*P(0.35, 0.04), *P(0.65, 0.29)), fill=SKIN)
        d.chord((*P(0.33, 0.02), *P(0.67, 0.20)), 160, 380, fill=hair)
        for cx in (0.45, 0.57):
            d.ellipse((*P(cx - 0.012, 0.15), *P(cx + 0.012, 0.17)), fill=(30, 22, 18))
        d.arc((*P(0.45, 0.20), *P(0.57, 0.25)), 20, 160, fill=(150, 60, 60), width=int(lw * 0.35))
    return im.resize((w, h), Image.LANCZOS)


@lru_cache(1)
def gov_building():
    """Generic government office: steps, pillars, pediment with 'EPFO' text (no emblem, no logo)."""
    w, h = 620, 300
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    stone, shade = (236, 228, 212), (196, 186, 166)
    d.polygon([(40, 92), (w / 2, 10), (w - 40, 92)], fill=stone, outline=shade)
    text(d, (w / 2, 66), "EPFO", 34, NAVY, 900)
    d.rectangle((50, 92, w - 50, 112), fill=shade)
    for i in range(7):
        x = 80 + i * (w - 160) / 6
        d.rectangle((x - 16, 112, x + 16, 240), fill=stone)
        d.rectangle((x - 16, 112, x - 8, 240), fill=(250, 246, 236))
    d.rectangle((40, 240, w - 40, 256), fill=shade)
    d.rectangle((20, 256, w - 20, 274), fill=stone); d.rectangle((0, 274, w, 296), fill=shade)
    return c


CONF_COLS = [ORANGE, YELLOW, CYAN, GREEN, VIOLET, (255, 110, 170)]


def confetti(img, t, t0, cx, cy, n=46, dur=1.8, spread=520):
    """Burst of confetti pieces from (cx, cy) at t0."""
    if not (t0 <= t < t0 + dur):
        return
    p = (t - t0) / dur
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(int(t0 * 100))
    for i in range(n):
        ang = rng.uniform(-math.pi, 0); sp = rng.uniform(0.4, 1.0) * spread
        x = cx + math.cos(ang) * sp * ease_out(p) + math.sin(t * 6 + i) * 10
        y = cy + math.sin(ang) * sp * ease_out(p) + 900 * p * p
        s = rng.uniform(8, 16); a = int(255 * (1 - ramp(p, 0.7, 1.0)))
        rot = t * rng.uniform(4, 10) + i
        pts = [(x + math.cos(rot + q * math.pi / 2) * s * (1 if q % 2 else 0.45), y + math.sin(rot + q * math.pi / 2) * s * (1 if q % 2 else 0.45)) for q in range(4)]
        d.polygon(pts, fill=CONF_COLS[i % len(CONF_COLS)] + (a,))


@lru_cache(2)
def note_sprite(w=150):
    h = int(w * 0.5)
    c = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((4, 4, w + 4, h + 4), 10, fill=(120, 200, 140), outline=(60, 140, 80), width=3)
    d.ellipse((w / 2 - h * 0.3 + 4, h * 0.2 + 4, w / 2 + h * 0.3 + 4, h * 0.8 + 4), outline=(60, 140, 80), width=3)
    text(d, (w / 2 + 4, h / 2 + 4), "₹", int(h * 0.42), (40, 110, 60), 900)
    return c


# ── 1. HOOK: phone with monthly PF notifications ────────────────────────
@lru_cache(1)
def phone_body():
    w, h = 560, 1040
    c = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 56, 40 + w, 56 + h), 70, fill=(0, 0, 0, 170))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((40, 40, 40 + w, 40 + h), 70, fill=(24, 26, 34))
    d.rounded_rectangle((58, 58, 22 + w, 22 + h), 56, fill=(236, 241, 250))
    d.rounded_rectangle((40 + w / 2 - 70, 70, 40 + w / 2 + 70, 98), 14, fill=(24, 26, 34))      # notch
    text(d, (40 + w / 2, 150), "9:41", 40, NAVY, 800)
    return c


@lru_cache(8)
def notif(month):
    c = card(470, 132, WHITE, 26, shadow=True)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((52, 52, 128, 128), 18, fill=NAVY)
    text(d, (90, 90), "PF", 30, WHITE, 900)
    text(d, (148, 72), "PF payout credited", 28, NAVY, 850, "lm")
    text(d, (148, 110), f"{month} · retirement income", 22, (90, 100, 130), 650, "lm")
    tick(d, 466, 90, 20)
    return c


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May"]


def hook_scene(t):
    img = bg(t, ORANGE)
    ph = phone_body().copy()
    times = [0.5 + i * 0.7 for i in range(len(MONTHS))]
    n_vis = [tt for tt in times if t >= tt]
    for j, tt in enumerate(n_vis):                   # newest on top, older pushed down
        rank = len(n_vis) - 1 - j
        k = ease_out((t - tt) / 0.35)
        y = 250 + rank * 165 - (1 - k) * 120
        if y < 950:
            put(ph, notif(MONTHS[j]), ph.width / 2, y, k, 1.0 + (1 - k) * 0.1)
    tilt = math.sin(t * 1.3) * 3
    ph = ph.rotate(tilt, Image.BICUBIC, expand=True)
    put(img, mk.radial(GOLD, 300, 1.8), 420, 1260, 0.35 + 0.15 * math.sin(t * 5))
    put(img, ph, 420, 1270 + (1 - ease_out(t / 0.6)) * 300, ramp(t, 0, 0.3), 0.8)
    ka = ease_out((t - 0.3) / 0.5)
    put(img, person("retiree", t, 400), 800 + (1 - ka) * 250, 1440, min(1, ka * 1.4))
    for tt in times:                                 # a coin pops up over the uncle on each payout
        if tt <= t < tt + 0.8:
            q = (t - tt) / 0.8
            put(img, coin(34), 830, 1180 - q * 140, 1 - ramp(q, 0.6, 1.0), 0.8 + 0.3 * q)
    return zoomcam(img, t, 0, s2, 1.0, 1.06, 0, 60)


# ── 2. EPFO + 3 badlaav ─────────────────────────────────────────────────
CARDS = [("1", "Monthly payout (SWP)", ORANGE), ("2", "Min. balance 25% → 10%", CYAN), ("3", "PF settlement: 2 mahine", GREEN)]


@lru_cache(4)
def change_card(i):
    num, label, col = CARDS[i]
    c = card(800, 140, WHITE, 30)
    d = ImageDraw.Draw(c)
    d.ellipse((52, 52, 148, 148), fill=col)
    text(d, (100, 100), num, 52, WHITE if col != CYAN else NAVY, 900)
    text(d, (178, 100), label, 40, NAVY, 850, "lm")
    return c


@lru_cache(1)
def epfo_badge():
    c = card(520, 170, NAVY, 40, ORANGE, 8)
    d = ImageDraw.Draw(c)
    text(d, (290, 115), "EPFO", 104, WHITE, 900)
    return c


def cards_scene(t):
    img = bg(t, CYAN)
    put(img, gov_building(), W / 2, 600 + (1 - ease_out((t - s2 + WH) / 0.5)) * 60, ramp(t, s2 - WH, s2 + 0.25), 0.82)
    put(img, epfo_badge(), W / 2, 790, ramp(t, s2 - WH, s2 + 0.2), pop(t, s2, 0.4, 0.25) * 0.85)
    put(img, pill_sprite("19 Nov 2026 · Board ka faisla", 36), W / 2, 920, ramp(t, s2 + 0.6, s2 + 0.9), pop(t, s2 + 0.6))
    for i in range(3):
        t0 = s2 + 1.6 + i * 0.45
        k = ease_out((t - t0) / 0.4)
        if k > 0:
            put(img, change_card(i), W / 2 + (1 - k) * 700, 1120 + i * 185, min(1, k * 1.5))
    confetti(img, t, s2 + 2.6, W / 2, 1050)
    return zoomcam(img, t, s2, s3, 1.0, 1.05)


# ── 3. SWP: PF vault paying out in instalments ──────────────────────────
VAULT = (300, 1240)
SLOTS = [("Har mahine", s3 + 3.0), ("Har 3 mahine", s3 + 3.9), ("Har 6 mahine", s3 + 4.5)]
SLOT_Y = [1010, 1210, 1410]
SLOT_X = 770


@lru_cache(1)
def vault_sprite():
    w, h = 340, 400
    c = card(w, h, (32, 58, 128), 46, GOLD, 8)
    d = ImageDraw.Draw(c)
    text(d, (30 + w / 2, 110), "PF", 92, WHITE, 900)
    text(d, (30 + w / 2, 180), "aapka corpus", 28, (190, 205, 240), 700)
    for row in range(4):                             # coin stacks inside
        for col in range(3):
            x = 30 + 70 + col * 100; y = 30 + h - 50 - row * 34
            c.alpha_composite(coin(34, False), (int(x - 42), int(y - 40)))
    return c


@lru_cache(4)
def slot_pill(label, active):
    bgc = YELLOW if active else (255, 255, 255)
    c = card(330, 120, bgc, 30, GOLD if active else None, 6)
    d = ImageDraw.Draw(c)
    text(d, (195, 90), label, 36, NAVY, 900)
    return c


def swp_scene(t):
    img = bg(t, ORANGE)
    put(img, vault_sprite(), *VAULT, ramp(t, s3 - WH, s3 + 0.2), pop(t, s3, 0.4, 0.2))
    put(img, pill_sprite("APNI MARZI SE", 34, CYAN, NAVY), VAULT[0], VAULT[1] - 290, ramp(t, s3 + 1.6, s3 + 1.9), pop(t, s3 + 1.6))
    active = max([i for i, (_, ta) in enumerate(SLOTS) if t >= ta], default=-1)
    for i, (label, ta) in enumerate(SLOTS):
        a = ramp(t, s3 + 2.6 + i * 0.15, s3 + 2.9 + i * 0.15)
        put(img, slot_pill(label, i == active), SLOT_X, SLOT_Y[i], a, 1.0 + 0.06 * (i == active) * (1 - ramp(t, ta, ta + 0.3)))
    # coins flying from the vault to the active slot (and keep flowing to all once shown)
    for j in range(18):
        tt = s3 + 3.0 + j * 0.22
        if t < tt:
            continue
        p = (t - tt) / 0.7
        if p >= 1:
            continue
        tgt = min(active, j % 3) if active >= 0 else 0
        x0, y0 = VAULT[0] + 120, VAULT[1] - 40
        x1, y1 = SLOT_X - 190, SLOT_Y[tgt]
        x = lerp(x0, x1, p); y = lerp(y0, y1, p) - math.sin(p * math.pi) * 160
        put(img, coin(30), x, y, 1 - ramp(p, 0.85, 1.0))
    # interest on the rest
    a = ramp(t, s3 + 5.6, s3 + 5.9)
    if a > 0:
        put(img, pill_sprite("+ EPF byaaj jaari (abhi 8.25%)", 32, GREEN, NAVY), W / 2, 1650, a, pop(t, s3 + 5.6))
        for i in range(6):                           # rising sparkles over the vault
            ph = (t * 0.9 + i / 6) % 1
            put(img, mk.radial(GOLD, 26, 2.0), VAULT[0] - 120 + i * 48, VAULT[1] - 200 - ph * 220, a * (1 - ph))
    return zoomcam(img, t, s3, s4, 1.0, 1.05, 0, 40)


# ── 4. minimum balance jar 25% → 10% ────────────────────────────────────
JX, JY, JW, JH = 540, 1260, 330, 640           # centre x, centre y, width, height


def jar_scene(t):
    img = bg(t, CYAN)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = JX - JW / 2, JY - JH / 2, JX + JW / 2, JY + JH / 2
    k = ease((t - (s4 + 2.0)) / 1.2)               # lock line moves 25% → 10%
    lock = lerp(0.25, 0.10, k)
    ly = y1 - lock * JH
    d.rounded_rectangle((x0 - 10, y0 - 10, x1 + 10, y1 + 10), 46, fill=(255, 255, 255, 40), outline=(255, 255, 255, 200), width=6)
    free_a = ramp(t, s4 + 3.4, s4 + 3.8)
    top_col = tuple(int(lerp(c1, c2, free_a)) for c1, c2 in zip(GOLD, GREEN))
    d.rounded_rectangle((x0 + 6, y0 + 6, x1 - 6, ly), 38, fill=top_col)
    d.rounded_rectangle((x0 + 6, ly - 30, x1 - 6, y1 - 6), 38, fill=GOLD_D)
    d.rectangle((x0 + 6, ly - 2, x1 - 6, ly + 2), fill=GOLD_D)
    for i in range(24):                              # dashed lock line
        xx = x0 - 60 + i * 20
        if i % 2 == 0:
            d.line([(xx, ly), (xx + 12, ly)], fill=RED, width=6)
    # lock icon + labels
    lx = x1 + 40
    d.rounded_rectangle((lx, ly - 22, lx + 44, ly + 22), 8, fill=RED)
    d.arc((lx + 6, ly - 50, lx + 38, ly - 6), 180, 360, fill=RED, width=7)
    put(img, pill_sprite(f"{lock * 100:.0f}% rakhna zaroori", 34, RED if k < 1 else GREEN, WHITE), JX, y1 + 70, ramp(t, s4 + 0.5, s4 + 0.8))
    put(img, pill_sprite("25% → 10%", 46), JX, y0 - 80, ramp(t, s4 + 1.8, s4 + 2.1) * (1 - ramp(t, s4 + 3.2, s4 + 3.5)), pop(t, s4 + 1.8, 0.35, 0.3))
    for i in range(8):                               # cash notes flying out of the jar = withdrawal
        tt = s4 + 3.4 + i * 0.22
        if tt <= t < tt + 1.1:
            q = (t - tt) / 1.1; side = -1 if i % 2 else 1
            nx = JX + side * (60 + q * (220 + i * 12)); ny = y0 - 20 - math.sin(q * math.pi * 0.8) * 260 + q * 80
            put(img, note_sprite().rotate(side * q * 160, Image.BICUBIC, expand=True), nx, ny, 1 - ramp(q, 0.75, 1.0), 0.8)
    if free_a > 0:
        put(img, rich_sprite("{w}90%|tak nikaal|sakte!", 60, 900, 10), JX, (y0 + ly) / 2, free_a, pop(t, s4 + 3.4, 0.35, 0.3))
        put(img, rich_sprite("partial withdrawal · 55 se kam umar", 26, 700, 5), JX, y1 + 145, free_a * 0.9)
    return zoomcam(img, t, s4, s5, 1.0, 1.05, 0, -30)


# ── 5. calendar 12 → 2 months ───────────────────────────────────────────
@lru_cache(16)
def cal_page(n, col):
    c = card(470, 520, WHITE, 36)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((30, 30, 500, 150), 36, fill=col)
    d.rectangle((30, 110, 500, 150), fill=col)
    for x in (130, 400):                              # rings
        d.rounded_rectangle((x - 14, 4, x + 14, 70), 12, fill=(60, 70, 96))
    text(d, (265, 95), "INTEZAAR", 40, WHITE, 900)
    text(d, (265, 330), str(n), 220, NAVY, 900)
    text(d, (265, 480), "mahine", 46, (90, 100, 130), 800)
    return c


def cal_scene(t):
    img = bg(t, GREEN)
    put(img, pill_sprite("NAUKRI CHHOOTI?", 40, ORANGE, WHITE), W / 2, 560, ramp(t, s5 - WH, s5 + 0.2), pop(t, s5, 0.35, 0.25))
    door_a = ramp(t, s5 - WH, s5 + 0.3) * (1 - ramp(t, s5 + 2.4, s5 + 2.8))
    if door_a > 0:                                   # office door + worker walking out with his briefcase
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((150, 650, 300, 920), 10, fill=(70, 90, 140, int(255 * door_a)))
        d.rectangle((168, 668, 282, 920), fill=(30, 40, 70, int(255 * door_a)))
        text(d, (225, 630), "OFFICE", 26, (200, 210, 235), 800)
        wx = lerp(225, 800, ease((t - s5) / 2.4))
        put(img, person("worker", t, 260), wx, 800, door_a)
    t0, t1 = s5 + 2.3, s5 + 3.9                       # countdown while the voice says "baarah se ghat kar"
    k = ease((t - t0) / (t1 - t0))
    n = round(lerp(12, 2, k))
    done = t >= t1
    col = GREEN if done else RED
    page = cal_page(n, col)
    flip = (k * 10) % 1 if 0 < k < 1 else 0             # page-flip squash
    sc = 1.0 - 0.08 * math.sin(flip * math.pi)
    put(img, page, W / 2, 1260, ramp(t, s5 + 0.3, s5 + 0.6), sc * (1 + 0.08 * pop(t, t1, 0.35, 0.3) - 0.08))
    if 0 < k < 1:                                       # flying torn pages
        for i in range(3):
            ph = (k * 10 + i / 3) % 1
            put(img, card(160, 90, (245, 245, 250), 12, shadow=False), W / 2 + 120 + ph * 420, 1080 - ph * 380, (1 - ph) * 0.8)
    if done:
        put(img, pill_sprite("SIRF 2 MAHINE!", 54, GREEN, NAVY), W / 2, 1620, 1.0, pop(t, t1, 0.4, 0.3))
        confetti(img, t, t1, W / 2, 1300, 40, 1.6, 460)
    a = ramp(t, s5 + 1.0, s5 + 1.3) * (1 - ramp(t, t1, t1 + 0.3))
    put(img, rich_sprite("{r}pehle: 12 mahine", 40, 850, 6), W / 2, 1620, a)
    return zoomcam(img, t, s5, s6, 1.0, 1.06)


# ── 6. APPROVED stamp + notification pending ───────────────────────────
@lru_cache(1)
def doc_sprite():
    c = card(600, 760, (250, 250, 252), 28)
    d = ImageDraw.Draw(c)
    text(d, (330, 120), "EPFO · CBT", 46, NAVY, 900)
    text(d, (330, 175), "240th meeting · 19 Nov 2026", 26, (100, 110, 140), 700)
    for i, wdt in enumerate((440, 400, 460, 380, 420, 300, 440, 360)):
        d.rounded_rectangle((110, 250 + i * 52, 110 + wdt, 266 + i * 52), 8, fill=(214, 220, 232))
    return c


@lru_cache(1)
def stamp_sprite():
    w, h = 520, 170
    c = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 26, outline=GREEN, width=12)
    text(d, (20 + w / 2, 20 + h / 2), "APPROVED", 86, GREEN, 900)
    return c.rotate(-12, Image.BICUBIC, expand=True)


def stamp_scene(t):
    img = bg(t, YELLOW)
    ts = s6 + 0.7
    shake = math.sin((t - ts) * 60) * 10 * (1 - ramp(t, ts, ts + 0.35)) if t >= ts else 0
    put(img, doc_sprite(), W / 2 + shake, 1180, ramp(t, s6 - WH, s6 + 0.2))
    if t >= ts - 0.15:
        k = ease_out((t - (ts - 0.15)) / 0.15)
        put(img, stamp_sprite(), W / 2 + shake, 1240, min(1, k), lerp(1.8, 1.0, k))
    a = ramp(t, s6 + 2.2, s6 + 2.5)
    if a > 0:
        swing = math.sin((t - (s6 + 2.2)) * 9) * 8 * (1 - ramp(t, s6 + 2.2, s6 + 3.4))
        tag = pill_sprite("NOTIFICATION PENDING", 44, YELLOW, NAVY).rotate(swing, Image.BICUBIC, expand=True)
        put(img, tag, W / 2, 1640, a, pop(t, s6 + 2.2, 0.35, 0.25))
        put(img, rich_sprite("Lagu: {y}notification ke baad", 36, 850, 6), W / 2, 1745, ramp(t, s6 + 2.8, s6 + 3.1))
    return zoomcam(img, t, s6, s7, 1.0, 1.05)


def quiz_scene(t):
    return bg(t, ORANGE)


def scene_img(name, t):
    return {"hook": hook_scene, "cards": cards_scene, "swp": swp_scene, "jar": jar_scene,
            "cal": cal_scene, "stamp": stamp_scene, "quiz": quiz_scene}[name](t)


def frame(t):
    img = mk.scene_frame(SCENES, t, scene_img, WH)
    img.alpha_composite(mk.vertical_shade())
    k = vis(t, 0.05, s2 - 0.1, 0.15, 0.2)
    if k > 0:
        sp = rich_sprite("Retirement ke baad PF se", 60)
        put(img, sp, W / 2, 320, k, pop(t, 0.05, 0.3) * mk.fit(sp))
        sp = rich_sprite("{y}SALARY{/} jaisi", 96, 900, 10)
        put(img, sp, W / 2, 430, k * ramp(t, 1.2, 1.4), pop(t, 1.2, 0.35, 0.3) * mk.fit(sp))
        sp = rich_sprite("{c}monthly income!", 66)
        put(img, sp, W / 2, 540, k * ramp(t, 2.0, 2.2), pop(t, 2.0, 0.3) * mk.fit(sp))
    mk.caption(img, t, "{o}EPFO{/} ka bada faisla|{y}3 BADLAAV!", s2, s3 - 0.05)
    mk.caption(img, t, "{y}1){/} Retirement par PF|{c}kishton mein!", s3, s4 - 0.05)
    mk.caption(img, t, "{y}2){/} Minimum balance|{r}25%{/} → {g}10%", s4, s5 - 0.05)
    mk.caption(img, t, "{y}3){/} Naukri chhooti?|Poora PF: {g}sirf 2 mahine", s5, s6 - 0.05)
    mk.caption(img, t, "{y}DHYAAN DEIN!|abhi sirf approval", s6, s7 - 0.05)
    put(img, rich_sprite(SOURCE, 24, 600, 4), W / 2, 1840, vis(t, s2, s7, 0.3, 0.2) * 0.8)
    mk.quiz_overlay(img, t, s7, s8, "EPFO kis Mantralaya ke", "antargat aata hai?",
                    ("Finance", "Labour & Employment", "Corporate Affairs", "Social Justice & Empowerment"))
    ke = ramp(t, s8 - 0.2, s8 + 0.25)
    if ke > 0:
        put(img, mk.end_card("Facts: EPFO Central Board of Trustees decision, 19 Nov 2026 · not yet notified"), W / 2, H / 2 + (1 - ke) * 60, ke)
    put(img, mk.logo_small(), *mk.LOGO_POS, 0.95 * (1 - ke))
    return img.convert("RGB")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for t in map(float, sys.argv[2:]):
            frame(t).save(OUT + f"prev/p_{t:05.2f}.jpg", quality=88)
        raise SystemExit
    mk.mix(OUT + "voiceover.wav", None, OUT + "mix.wav", DUR)   # voice only
    mk.encode(frame, DUR, OUT + "mix.wav", OUT + "epfo.mp4")
