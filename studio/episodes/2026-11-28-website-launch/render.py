# Website launch reel (9:16): real screens of thesmartstudyindia.com inside a phone, synced to the Parvati voice.
# Screens: assets/site/ (captured from a local build with capture.mjs; progress/revise use demo progress from seed.json).
# Run:  python render.py            -> out/website_launch.mp4
#       python render.py preview 2 9 15   -> out/prev/*.png
# Standalone (no mapkit import, so it needs no map data) — only the Montserrat font from studio/setup.sh.
import json, os, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.dirname(STUDIO)
sys.path.insert(0, HERE)
from script import GAPS, SCREEN  # noqa: E402

W, H, FPS = 1080, 1920, 30
NAVY, ORANGE, YELLOW, GREEN, WHITE = (14, 27, 64), (255, 122, 26), (255, 208, 46), (60, 230, 120), (255, 255, 255)
SITE = os.path.join(HERE, "assets", "site")
OUT = os.path.join(HERE, "out")
META = json.load(open(os.path.join(SITE, "meta.json")))
DSF = 2  # screenshots are 390x844 CSS px at 2x

# ── timeline from the voice clips ───────────────────────────────────────
LEAD, BASEGAP, TAIL = 0.35, 0.25, 1.6
DUR = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      os.path.join(HERE, "voice", f"{i:02d}.wav")])) for i in range(1, 10)]
L, t = {}, LEAD
for i, d in enumerate(DUR, 1):
    L[i] = (t, t + d)
    t += d + BASEGAP + GAPS.get(i, 0)
TOTAL = L[9][1] + TAIL


def ease(x):
    x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / max(1e-6, b - a))


def lerp(a, b, k):
    return a + (b - a) * k


# ── text ────────────────────────────────────────────────────────────────
@lru_cache(None)
def MONT(size, weight=850):
    f = ImageFont.truetype(os.path.join(STUDIO, ".cache", "fonts", "Montserrat.ttf"), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


CMAP = {"y": YELLOW, "o": ORANGE, "g": GREEN, "w": WHITE}


@lru_cache(None)
def rich(markup, size=70, stroke=8):
    f = MONT(size)
    rows = []
    for raw in markup.split("|"):
        segs, col, buf, i = [], WHITE, "", 0
        while i < len(raw):
            if raw[i] == "{":
                j = raw.index("}", i)
                if buf: segs.append((buf, col)); buf = ""
                tag = raw[i + 1:j]; col = WHITE if tag == "/" else CMAP[tag]; i = j + 1
            else:
                buf += raw[i]; i += 1
        if buf: segs.append((buf, col))
        rows.append(segs)
    ws = [sum(f.getlength(s) for s, _ in r) for r in rows]
    lh, pad = int(size * 1.2), stroke + 24
    img = Image.new("RGBA", (int(max(ws)) + 2 * pad, lh * len(rows) + 2 * pad), (0, 0, 0, 0))
    shd = img.copy(); d, ds = ImageDraw.Draw(img), ImageDraw.Draw(shd)
    for k, (r, w) in enumerate(zip(rows, ws)):
        x, y = pad + (max(ws) - w) / 2, pad + k * lh + lh / 2
        for s, c in r:
            ds.text((x + 3, y + 7), s, font=f, anchor="lm", fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
            d.text((x, y), s, font=f, anchor="lm", fill=c, stroke_width=stroke, stroke_fill=(8, 14, 34))
            x += f.getlength(s)
    shd = shd.filter(ImageFilter.GaussianBlur(7)); shd.alpha_composite(img)
    return shd


def put(img, sp, cx, cy, alpha=1.0, scale=1.0, angle=0):
    if alpha <= 0.01: return
    if abs(scale - 1) > 0.01:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.BILINEAR)
    if angle:
        sp = sp.rotate(angle, Image.BICUBIC, expand=True)
    if alpha < 0.99:
        sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(sp, (int(cx - sp.width / 2), int(cy - sp.height / 2)))


def pop(t, a, dur=0.3, amt=0.14):
    k = (t - a) / dur
    if k < 0: return 1 - amt
    if k > 1: return 1.0
    return 1 - amt + amt * (1 + np.sin(k * np.pi) * 0.6) if k < 0.5 else 1 + amt * 0.6 * np.sin(k * np.pi)


def caption(img, t, markup, a, b, y=330, size=70):
    k = min(ramp(t, a, a + 0.18), 1 - ramp(t, b - 0.18, b))
    if k <= 0: return
    sp = rich(markup, size)
    sc = min(1.0, 880 / (sp.width - 64))
    put(img, sp, W / 2, y + (1 - ramp(t, a, a + 0.25)) * 24, k, pop(t, a) * sc)


@lru_cache(None)
def pill(txt, size=46, bg=YELLOW, fg=NAVY):
    f = MONT(size, 900); tw = int(f.getlength(txt)); bw, bh = tw + size * 1.2, int(size * 1.6)
    c = Image.new("RGBA", (int(bw) + 40, bh + 40), (0, 0, 0, 0))
    sh = c.copy(); ImageDraw.Draw(sh).rounded_rectangle((20, 28, 20 + bw, 28 + bh), bh // 2, fill=(0, 0, 0, 150))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(c); d.rounded_rectangle((20, 20, 20 + bw, 20 + bh), bh // 2, fill=bg)
    d.text((20 + bw / 2, 20 + bh / 2), txt, font=MONT(size, 900), anchor="mm", fill=fg)
    return c


# ── background, logo ────────────────────────────────────────────────────
@lru_cache(1)
def background():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.zeros((H, W, 3), np.float32) + np.array([10, 20, 52], np.float32)
    r1 = np.exp(-(((x - 540) / 700) ** 2 + ((y - 1150) / 800) ** 2))
    r2 = np.exp(-(((x - 900) / 500) ** 2 + ((y - 380) / 420) ** 2))
    g += r1[..., None] * np.array([22, 52, 120]) + r2[..., None] * np.array([90, 40, 0]) * 0.55
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGBA")


@lru_cache(1)
def logo_small():
    return Image.open(os.path.join(REPO, "assets", "logo.png")).convert("RGBA").resize((86, 79), Image.LANCZOS)


# ── screens ─────────────────────────────────────────────────────────────
@lru_cache(None)
def shot(name):
    return Image.open(os.path.join(SITE, name + ".png")).convert("RGB")


SW, SH, HEAD, NAV = 780, 1688, 130, 130
CH, STAT, BOT = 1528, 118, 42       # iPhone screen = status bar (118) + page (1528) + home-indicator strip (42)


def scroll(name, y):
    """Page `name` scrolled by y screen px: header and bottom bar stay, content moves (like a real phone)."""
    full, vp = shot(name + "_full"), shot(name + "_vp")
    y = int(max(0, min(y, full.height - CH)))
    s = vp.copy()
    s.paste(full.crop((0, y + HEAD, SW, y + CH - NAV)), (0, HEAD))
    return s


def browser_typing(t, a, b):
    """Empty browser tab, address bar typing the domain."""
    s = Image.new("RGB", (SW, CH), (246, 247, 250)); d = ImageDraw.Draw(s)
    d.rectangle((0, 0, SW, 150), fill=(232, 235, 241))
    d.rounded_rectangle((30, 40, SW - 30, 118), 39, fill=WHITE, outline=(200, 205, 215), width=2)
    url = "thesmartstudyindia.com"; n = int(len(url) * ramp(t, a, b) + 0.001)
    f = MONT(34, 600)
    d.text((70, 79), url[:n], font=f, anchor="lm", fill=(30, 35, 50))
    if int(t * 3) % 2 == 0 or n < len(url):
        cx = 70 + f.getlength(url[:n]) + 3; d.line((cx, 58, cx, 100), fill=(40, 90, 220), width=3)
    lg = Image.open(os.path.join(REPO, "assets", "logo.png")).convert("RGBA").resize((200, 184), Image.LANCZOS)
    s.paste(lg, (SW // 2 - 100, 580), lg)
    return s


def compose(page):
    """Page screenshot -> full iPhone screen: status bar (time, signal, wifi, battery) on top, home indicator below."""
    s = Image.new("RGB", (SW, SH), WHITE); s.paste(page, (0, STAT)); d = ImageDraw.Draw(s)
    ink = (10, 12, 20); cy = 62
    d.text((118, cy), "9:41", font=MONT(34, 700), anchor="mm", fill=ink)
    x = 560
    for i, h in enumerate((10, 15, 20, 25)):                       # signal
        d.rounded_rectangle((x + i * 11, cy + 12 - h, x + i * 11 + 7, cy + 12), 2, fill=ink)
    wx, wy = 628, cy + 12                                          # wifi
    for r in (26, 17, 8):
        d.pieslice((wx - r, wy - r, wx + r, wy + r), 225, 315, fill=ink)
        if r > 8: d.pieslice((wx - r + 5, wy - r + 5, wx + r - 5, wy + r - 5), 225, 315, fill=WHITE)
    bx = 664                                                       # battery
    d.rounded_rectangle((bx, cy - 12, bx + 50, cy + 12), 7, outline=(120, 122, 130), width=3)
    d.rounded_rectangle((bx + 5, cy - 7, bx + 40, cy + 7), 3, fill=ink)
    d.rounded_rectangle((bx + 53, cy - 5, bx + 57, cy + 5), 2, fill=(120, 122, 130))
    d.rounded_rectangle((SW / 2 - 134, SH - 22, SW / 2 + 134, SH - 12), 5, fill=ink)
    return s


def dim(img, k):
    return Image.blend(img, Image.new("RGB", img.size, (6, 12, 30)), k)


# ── phone ───────────────────────────────────────────────────────────────
S0, CX0, CY0 = 0.8, 540, 1235


def draw_phone(img, screen, z=1.0, focal=(SW / 2, SH / 2), target=(CX0, CY0), lift=0.0, angle=0.0):
    s = S0 * z
    sw, sh = int(SW * s), int(SH * s)
    x0 = target[0] - focal[0] * s; y0 = target[1] - focal[1] * s + lift
    bez = int(18 * s); rad = int(112 * s); side = int(8 * s)
    ph = Image.new("RGBA", (sw + 2 * bez + 2 * side, sh + 2 * bez), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    for (x, y, h) in ((0, 230, 70), (0, 350, 120), (0, 500, 120), (1, 400, 190)):   # action, volume, side button
        yy = y * s; xx = 0 if x == 0 else ph.width - side - 2
        d.rounded_rectangle((xx, yy, xx + side + 2, yy + h * s), 3, fill=(92, 96, 108))
    d.rounded_rectangle((side, 0, ph.width - 1 - side, ph.height - 1), rad + bez, fill=(10, 11, 16), outline=(128, 132, 145), width=max(3, int(6 * s)))
    d.rounded_rectangle((side + int(5 * s), int(5 * s), ph.width - 1 - side - int(5 * s), ph.height - 1 - int(5 * s)), rad + bez - int(5 * s), outline=(48, 52, 62), width=max(1, int(2 * s)))
    scr = screen.resize((sw, sh), Image.BILINEAR).convert("RGBA")
    m = Image.new("L", (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, sh - 1), rad, fill=255)
    ph.paste(scr, (bez + side, bez), m)
    d.rounded_rectangle((ph.width / 2 - 125 * s, bez + 22 * s, ph.width / 2 + 125 * s, bez + 96 * s), 37 * s, fill=(0, 0, 0))   # Dynamic Island
    shadow = Image.new("RGBA", (ph.width + 160, ph.height + 160), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((80, 110, 80 + ph.width, 110 + ph.height), rad + bez, fill=(0, 0, 0, 160))
    shadow = shadow.resize((shadow.width // 4, shadow.height // 4)).filter(ImageFilter.GaussianBlur(9)).resize(shadow.size)
    if angle:
        ph = ph.rotate(angle, Image.BICUBIC, expand=True); shadow = shadow.rotate(angle, Image.BICUBIC, expand=True)
    cx, cy = x0 - bez - side + ph.width / 2, y0 - bez + ph.height / 2
    img.alpha_composite(shadow, (int(cx - shadow.width / 2), int(cy - shadow.height / 2 + 20)))
    img.alpha_composite(ph, (int(cx - ph.width / 2), int(cy - ph.height / 2)))
    return s, x0, y0


@lru_cache(8)
def _band():
    m = np.clip((560 - np.arange(600)) / 130, 0, 1)
    return m


def top_band(k):
    band = background().crop((0, 0, W, 600)).copy()
    a = (_band()[:, None] * 255 * k).astype(np.uint8).repeat(W, 1)
    band.putalpha(Image.fromarray(a))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(band)
    return out


def to_video(pt, cam):
    s, x0, y0 = cam
    return x0 + pt[0] * s, y0 + pt[1] * s


def ring(img, box, cam, k, color=ORANGE, pad=10):
    """Glowing rounded outline around a screen box (screen px)."""
    if k <= 0: return
    (x1, y1), (x2, y2) = to_video((box[0] - pad, box[1] - pad), cam), to_video((box[0] + box[2] + pad, box[1] + box[3] + pad), cam)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    r = (y2 - y1) / 2.6
    d.rounded_rectangle((x1, y1, x2, y2), r, outline=color + (int(255 * k),), width=9)
    glow = lay.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(glow); img.alpha_composite(lay)


def finger(img, pos, t, t_tap):
    """Tap marker: a soft white dot that presses, then a ripple."""
    k_in = ramp(t, t_tap - 0.45, t_tap - 0.1); k_out = 1 - ramp(t, t_tap + 0.45, t_tap + 0.7)
    a = min(k_in, k_out)
    if a <= 0: return
    x, y = pos[0] + (1 - k_in) * 120, pos[1] + (1 - k_in) * 160
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    press = 1 - 0.25 * (1 - abs((t - t_tap) / 0.12)) if abs(t - t_tap) < 0.12 else 1
    r = 44 * press
    d.ellipse((x - r - 6, y - r - 6, x + r + 6, y + r + 6), outline=(14, 27, 64, int(120 * a)), width=6)
    d.ellipse((x - r, y - r, x + r, y + r), fill=(40, 50, 80, int(120 * a)), outline=(255, 255, 255, int(240 * a)), width=5)
    if t > t_tap:
        rk = ramp(t, t_tap, t_tap + 0.5); rr = 44 + 90 * rk
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(255, 122, 26, int(230 * (1 - rk) * a)), width=8)
    img.alpha_composite(lay)


def flame_pill(txt):
    return pill(txt, 50, ORANGE, WHITE)


@lru_cache(None)
def stamp(txt, size, bg, fg=WHITE):
    return pill(txt, size, bg, fg)


@lru_cache(1)
def bubble():
    w, h = 820, 250
    c = Image.new("RGBA", (w + 60, h + 120), (0, 0, 0, 0))
    sh = c.copy(); ImageDraw.Draw(sh).rounded_rectangle((30, 42, 30 + w, 42 + h), 60, fill=(0, 0, 0, 150))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 60, fill=WHITE)
    d.polygon([(130, 30 + h - 4), (200, 30 + h - 4), (120, 30 + h + 70)], fill=WHITE)
    # chat icon
    d.rounded_rectangle((80, 90, 200, 180), 26, fill=ORANGE)
    d.polygon([(105, 176), (140, 176), (100, 210)], fill=ORANGE)
    for i in range(3):
        d.ellipse((110 + i * 32 - 9, 135 - 9, 110 + i * 32 + 9, 135 + 9), fill=WHITE)
    d.text((240, 112), "Comment", font=MONT(64, 900), anchor="lm", fill=NAVY)
    d.text((240, 190), "your suggestion", font=MONT(52, 800), anchor="lm", fill=ORANGE)
    return c


@lru_cache(1)
def end_card():
    a = np.zeros((H, W, 3), np.uint8)
    tint = np.clip((np.arange(H)[:, None] / H - 0.55) / 0.45, 0, 1)
    a[..., 0] = (255 - tint * 20).astype(np.uint8); a[..., 1] = (255 - tint * 14).astype(np.uint8); a[..., 2] = 255
    c = Image.fromarray(a).convert("RGBA")
    logo = Image.open(os.path.join(REPO, "assets", "logo_full.png")).convert("RGBA")
    lw = 760; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    c.alpha_composite(logo, ((W - lw) // 2, 860 - logo.height))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((W / 2 - 400, 930, W / 2 + 400, 1040), 30, fill=(236, 240, 250), outline=(205, 212, 230), width=3)
    d.text((W / 2, 985), "thesmartstudyindia.com", font=MONT(50, 850), anchor="mm", fill=NAVY)
    d.text((W / 2, 1110), "Link in bio", font=MONT(46, 800), anchor="mm", fill=(60, 72, 110))
    d.rounded_rectangle((W / 2 - 300, 1180, W / 2 + 300, 1280), 50, fill=ORANGE)
    d.text((W / 2, 1230), "FOLLOW", font=MONT(52, 900), anchor="mm", fill=WHITE)
    d.text((W / 2, 1345), "@thesmartstudyindia", font=MONT(40, 800), anchor="mm", fill=NAVY)
    return c


# ── key positions (screen px) ───────────────────────────────────────────
SRC = [v * DSF for v in META["src"]]            # "Official source: PIB" label on the day page (page coords)
OPT_B = [v * DSF for v in META["optB"]]         # "Patna" option on the quiz
STREAK = [v * DSF for v in META["streak"]]      # streak tile on progress
TIMER = (508, 418 + STAT, 112, 62)              # mock-test timer pill (screen px, from mock_t*.png)
REV = (30, 300 + STAT, 720, 90)                 # "Revision · 31 questions" bar
OPT_B[1] += STAT; STREAK[1] += STAT
DAY_SCROLL = SRC[1] - 700                       # scroll so the source label sits in the upper middle


def frame(t):
    img = background().copy()
    s1, s2, s3, s4, s5, s6, s7, s8, s9 = (L[i][0] for i in range(1, 10))
    cam = None

    if t < s9 - 0.05:
        z, focal, target, lift, ang, dk = 1.0, (SW / 2, SH / 2), (CX0, CY0), 0.0, 0.0, 0.0
        # ---- choose the screen
        if t < s2:                                  # 1 hook: phone rises, screen asleep
            scr = shot("home").filter(ImageFilter.GaussianBlur(14)); dk = 0.72
            lift = (1 - ramp(t, 0.0, 0.7)) * 1300; ang = (1 - ramp(t, 0.0, 0.8)) * -8
        elif t < s3:                                # 2 typing the address, then the home page appears
            tl = s2 + 0.25; tr = tl + 1.5
            scr = browser_typing(t, tl, tr)
            if t > tr + 0.25:
                k = ramp(t, tr + 0.25, tr + 0.55)
                scr = Image.blend(scr, shot("home"), k)
        elif t < s4:                                # 3 today's questions, scroll down to a source label, zoom in
            a, b = s3 + 0.1, s3 + 0.6 * (s4 - s3)
            y = DAY_SCROLL * ease((t - a) / (b - a))
            scr = scroll("day", y)
            k = ramp(t, b - 0.15, b + 0.55)
            lab = (SRC[0] + SRC[2] / 2, SRC[1] - DAY_SCROLL + SRC[3] / 2 + STAT)
            z = lerp(1.0, 1.75, k); focal = (lerp(SW / 2, lab[0] + 120, k), lerp(SH / 2, lab[1], k)); target = (CX0, lerp(CY0, 1180, k))
        elif t < s5:                                # 4 quiz tap, then the mock test timer
            mid = s4 + 0.52 * (s5 - s4)
            if t < mid:
                tap = s4 + 0.75
                scr = shot("quiz1") if t >= tap + 0.05 else shot("quiz0")
            else:
                i = min(3, int((t - mid) / 0.42))
                scr = shot(f"mock_t{i}")
                k = ramp(t, mid + 0.25, mid + 0.8)
                tc = (TIMER[0] + TIMER[2] / 2, TIMER[1] + TIMER[3] / 2)
                z = lerp(1.0, 1.6, k); focal = (lerp(SW / 2, tc[0] - 180, k), lerp(SH / 2, tc[1] + 220, k)); target = (CX0, lerp(CY0, 1180, k))
        elif t < s6:                                # 5 revise wrong answers, then the streak
            mid = s5 + 0.45 * (s6 - s5)
            if t < mid:
                scr = shot("revise")
            else:
                scr = shot("progress")
                k = ramp(t, mid + 0.2, mid + 0.75)
                sc = (STREAK[0] + 300, STREAK[1] + STREAK[3] / 2 + 60)
                z = lerp(1.0, 1.55, k); focal = (lerp(SW / 2, sc[0], k), lerp(SH / 2, sc[1], k)); target = (CX0, lerp(CY0, 1100, k))
        elif t < s7:                                # 6 important days (scroll), then who is who
            mid = s6 + 0.55 * (s7 - s6)
            if t < mid:
                scr = scroll("days", 1500 * ease((t - s6) / (mid - s6)) ** 1.2)
            else:
                scr = Image.blend(scroll("days", 1500), shot("who"), ramp(t, mid, mid + 0.2))
        elif t < s8:                                # 7 free, no login
            scr = shot("home"); z = lerp(1.0, 0.92, ramp(t, s7, s7 + 0.4))
        else:                                       # 8 comment your suggestion
            scr = shot("home"); dk = 0.45 * ramp(t, s8, s8 + 0.4); z = 0.92
        full = compose(scr)
        cam = draw_phone(img, dim(full, dk) if dk > 0 else full, z, focal, target, lift, ang)
        if z > 1.01:                                # zoomed phone slides under a clean caption band
            img.alpha_composite(top_band(min(1.0, (z - 1) / 0.35)))

        # ---- overlays on the phone
        if s3 <= t < s4:
            b = s3 + 0.6 * (s4 - s3)
            box = (SRC[0], SRC[1] - DAY_SCROLL + STAT, SRC[2], SRC[3])
            ring(img, box, cam, ramp(t, b + 0.3, b + 0.55), GREEN)
        if s4 <= t < s5:
            mid = s4 + 0.52 * (s5 - s4)
            if t < mid:
                tap = s4 + 0.75
                finger(img, to_video((OPT_B[0] + OPT_B[2] * 0.4, OPT_B[1] + OPT_B[3] / 2), cam), t, tap)
            else:
                ring(img, TIMER, cam, ramp(t, mid + 0.6, mid + 0.85), ORANGE)
        if s5 <= t < s6:
            mid = s5 + 0.45 * (s6 - s5)
            if t < mid:
                ring(img, REV, cam, ramp(t, s5 + 0.3, s5 + 0.55), ORANGE)
            else:
                ring(img, STREAK, cam, ramp(t, mid + 0.6, mid + 0.85), ORANGE)
                k = ramp(t, mid + 0.7, mid + 0.95)
                if k > 0:
                    x, y = to_video((STREAK[0] + STREAK[2] / 2, STREAK[1] + STREAK[3] + 40), cam)
                    put(img, flame_pill("10-DAY STREAK"), x + 120, y + 60, k, pop(t, mid + 0.7))
        if s7 <= t < s8:
            put(img, stamp("NO LOGIN", 54, NAVY), 330, 820, ramp(t, s7 + 0.05, s7 + 0.2), pop(t, s7 + 0.05), -6)
            put(img, stamp("NO FEES", 54, NAVY), 760, 960, ramp(t, s7 + 0.55, s7 + 0.7), pop(t, s7 + 0.55), 5)
            put(img, stamp("100% FREE", 92, GREEN, NAVY), 540, 1300, ramp(t, s7 + 1.15, s7 + 1.3), pop(t, s7 + 1.15, 0.35, 0.3), -4)
        if s8 <= t < s9:
            k = ramp(t, s8 + 0.15, s8 + 0.4)
            ka = ramp(t, s8 + 0.5 * (s9 - s8) - 0.3, s8 + 0.5 * (s9 - s8))
            put(img, bubble(), 540, 1150, ka, pop(t, s8 + 0.5 * (s9 - s8) - 0.3, 0.35, 0.25))
    else:                                           # 9 end card
        k = ramp(t, s9 - 0.05, s9 + 0.25)
        img = Image.blend(img, end_card(), k) if k < 1 else end_card().copy()

    # ---- captions (above the phone) + logo
    if t < s9:
        put(img, logo_small(), W / 2, 150)
        s = [L[i][0] for i in range(1, 10)]
        caption(img, t, "Reel dekh li…|now where to {o}PRACTICE{/}?", 0.05, s[1] - 0.05, y=340, size=84)
        caption(img, t, "{o}LAUNCHING…{/}|The Smart Study India {y}website!{/}", s[1], s[2] - 0.05)
        caption(img, t, "Daily current affairs {y}MCQs{/}…|har question ke saath uska {g}source{/}", s[2], s[3] - 0.05)
        caption(img, t, "Practice {y}one by one{/}…|ya take a timed {o}mock test{/}", s[3], s[4] - 0.05)
        caption(img, t, "Wrong answers ka {o}revision{/}…|plus your daily {y}streak{/}", s[4], s[5] - 0.05)
        caption(img, t, "Plus {y}Important Days{/}|aur {o}Who is Who{/} bhi", s[5], s[6] - 0.05)
        caption(img, t, "No login, no fees —|bilkul {g}FREE{/}", s[6], s[7] - 0.05)
        caption(img, t, "Website abhi {y}new{/} hai…|what should we {o}add?{/}", s[7], s[8] - 0.05)
    return img.convert("RGB")


def build_audio(path):
    args, fl, k = [], "", 0
    args += ["-f", "lavfi", "-t", f"{LEAD}", "-i", "anullsrc=r=44100:cl=mono"]; fl += f"[{k}:a]"; k += 1
    for i in range(1, 10):
        g = BASEGAP + GAPS.get(i, 0) if i < 9 else TAIL
        args += ["-i", os.path.join(HERE, "voice", f"{i:02d}.wav"), "-f", "lavfi", "-t", f"{g:.3f}", "-i", "anullsrc=r=44100:cl=mono"]
        fl += f"[{k}:a][{k + 1}:a]"; k += 2
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", f"{fl}concat=n={k}:v=0:a=1[o]", "-map", "[o]", path], check=True)


def _render(i):
    return frame(i / FPS).tobytes()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        os.makedirs(os.path.join(OUT, "prev"), exist_ok=True)
        for a in sys.argv[2:]:
            frame(float(a)).save(os.path.join(OUT, "prev", f"t{float(a):05.2f}.png"))
        print({i: round(v[0], 2) for i, v in L.items()}, "total", round(TOTAL, 2))
        sys.exit()
    wav = os.path.join(OUT, "voice.wav"); build_audio(wav)
    mp4 = os.path.join(OUT, "website_launch.mp4")
    from multiprocessing import Pool
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    n = int(TOTAL * FPS)
    with Pool(os.cpu_count() or 2) as pool:
        for i, b in enumerate(pool.imap(_render, range(n), chunksize=6)):
            p.stdin.write(b)
            if i % 150 == 0: print("frame", i, "/", n, flush=True)
    p.stdin.close(); p.wait(); print("done", mp4)
