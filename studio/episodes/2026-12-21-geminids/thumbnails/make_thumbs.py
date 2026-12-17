"""A/B thumbnails + Instagram cover (full-HD Blender stills, 3D illustration).
A = night sky with meteors (hook), B = Phaethon diving inside Mercury's orbit. Cover = tall night-sky still."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import thumbkit as tk
from thumbkit import *          # noqa
from PIL import Image, ImageDraw, ImageFilter


def bloom(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    m = np.clip((a.max(axis=2) - 150) / 105, 0, 1)[..., None]
    hi = Image.fromarray((a * m).astype(np.uint8))
    g = np.asarray(hi.filter(ImageFilter.GaussianBlur(10))).astype(np.float32) + np.asarray(hi.filter(ImageFilter.GaussianBlur(28))).astype(np.float32)
    return Image.fromarray(np.clip(a + g * 0.9, 0, 255).astype(np.uint8))


def meteors(im, rad, n, seed, scale=1.0):
    """2D meteor streaks radiating from the radiant (thumbnail only), with glow"""
    import random, math
    r = random.Random(seed)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(n):
        ang = r.uniform(0, 2 * math.pi); a0 = r.uniform(60, 420) * scale; L = r.uniform(120, 330) * scale
        x0, y0 = rad[0] + a0 * math.cos(ang), rad[1] + a0 * math.sin(ang)
        x1, y1 = x0 + L * math.cos(ang), y0 + L * math.sin(ang)
        steps = 30
        for k in range(steps):
            q = k / steps
            xa, ya = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            xb, yb = x0 + (x1 - x0) * (q + 1 / steps), y0 + (y1 - y0) * (q + 1 / steps)
            d.line((xa, ya, xb, yb), fill=(255, 240, 190, int(255 * q ** 1.5)), width=max(1, int((1 + 3 * q) * scale)))
    glow = lay.filter(ImageFilter.GaussianBlur(6 * scale))
    # only in the sky: hills / trees are near-black, the sky is not
    lum = np.asarray(im.convert("L")).astype(np.float32)
    sky = Image.fromarray((np.clip((lum - 9) / 6, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))
    for l in (glow, glow, lay):
        a = np.asarray(l.getchannel("A")).astype(np.float32) * np.asarray(sky).astype(np.float32) / 255
        l2 = l.copy(); l2.putalpha(Image.fromarray(a.astype(np.uint8))); im.alpha_composite(l2)


# A — meteors over the hills
img = grade(cover(bloom(Image.open(os.path.join(HERE, "bg_sky.png")))), 1.2, 1.15, 1.15).convert("RGBA")
meteors(img, (547, 10), 24, 3)
shade(img, "top", 300, 200)
d = ImageDraw.Draw(img)
text(d, (40, 26), "1 GHANTE MEIN", 84, WHT, 10)
text(d, (40, 122), "120 TAARE TOOTE!", 100, YEL, 12)
stamp(img, "ASTEROID ke TUKDE!", 860, 560, 58, RED, -5)
tag(img, "3D illustration", "ld")
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B — Phaethon inside Mercury's orbit
img = grade(cover(bloom(Image.open(os.path.join(HERE, "bg_orbit.png")))), 1.2, 1.1, 1.05).convert("RGBA")
shade(img, "top", 280, 210)
d = ImageDraw.Draw(img)
text(d, (40, 26), "Ye ASTEROID Suraj ke", 80, WHT, 10)
text(d, (40, 118), "MERCURY se bhi PAAS!", 96, YEL, 12)
pill(img, "3200 PHAETHON", 360, 470, 46, ORA)
tag(img, "3D illustration · orbits to scale", "ld")
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)

# Instagram cover 1080×1920 — text inside the centre safe area
tk.W, tk.H = 1080, 1920
img = grade(bloom(Image.open(os.path.join(HERE, "bg_cover.png")).convert("RGB")), 1.2, 1.15, 1.15).convert("RGBA")
img.alpha_composite(Image.new("RGBA", img.size, (6, 18, 46, 60)))
meteors(img, (441, 668), 26, 5, 1.5)
d = ImageDraw.Draw(img)
for y, s, sz, col in ((620, "Is hafte aasman se", 84, WHT), (740, "120 TAARE", 165, YEL), (940, "ek ghante mein toote!", 80, WHT)):
    text(d, (540, y), s, sz, col, 12, "ma")
stamp(img, "ASLI TAARE NAHI!", 540, 1200, 80, RED, -5)
img.convert("RGB").save(os.path.join(HERE, "cover_instagram.jpg"), quality=92)
