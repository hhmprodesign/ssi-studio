"""A/B thumbnails + Instagram cover.
A = real photo of the road near Magnetic Hill (the 'uphill' look) · B = 3D side view: level line vs the road dropping.
Cover = tall crop of the real Magnetic Hill road photo."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import thumbkit as tk
from thumbkit import *          # noqa
from PIL import Image, ImageDraw

ASSETS = os.path.join(HERE, "..", "assets")

# A — real road photo
img = grade(cover(Image.open(os.path.join(ASSETS, "mh_highway.jpg")), box=None), 1.25, 1.12, 1.02).convert("RGBA")
shade(img, "top", 320, 200)
d = ImageDraw.Draw(img)
text(d, (40, 26), "ENGINE OFF… phir bhi", 80, WHT, 10)
text(d, (40, 118), "GAADI UPAR CHADHI!", 104, YEL, 12)
stamp(img, "CHUMBAK?", 1010, 520, 70, RED, -6)
tag(img, "Real photo · Magnetic Hill, Ladakh", "ld")
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B — the reveal (3D)
img = grade(cover(Image.open(os.path.join(HERE, "bg_reveal.png"))), 1.2, 1.12, 1.04).convert("RGBA")
shade(img, "bottom", 360, 210)
d = ImageDraw.Draw(img)
text(d, (40, 440), "SADAK ASAL MEIN", 78, WHT, 10)
text(d, (40, 530), "NEECHE JAATI HAI!", 104, YEL, 12)
pill(img, "LEVEL", 1000, 262, 36, (120, 230, 255))
stamp(img, "MYTH BUSTED", 700, 120, 60, RED, -5)
tag(img, "3D illustration · slope exaggerated", "rd")
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)

# Instagram cover 1080×1920 — real photo, text in the centre safe area
tk.W, tk.H = 1080, 1920
im = Image.open(os.path.join(ASSETS, "mh_road.jpg")).convert("RGB")
img = grade(cover(im, size=(1080, 1920)), 1.25, 1.12, 1.02).convert("RGBA")
img.alpha_composite(Image.new("RGBA", img.size, (6, 18, 46, 50)))
d = ImageDraw.Draw(img)
for y, s, sz, col in ((560, "Is pahaad par gaadi", 80, WHT), (670, "KHUD UPAR", 150, YEL), (850, "chadhti hai?!", 84, WHT)):
    text(d, (540, y), s, sz, col, 12, "ma")
stamp(img, "MAGNETIC HILL · LADAKH", 540, 1150, 60, RED, -4)
img.convert("RGB").save(os.path.join(HERE, "cover_instagram.jpg"), quality=92)
print("ok")
