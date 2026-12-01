"""Thumbnail B (real photos): Dibrugarh tea garden → Vivekananda Rock Memorial, Kanyakumari, split diagonally,
with the big numbers. Thumbnail A = thumb.py variant_a (India map + route). Run: python make_thumb_b.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from PIL import Image, ImageDraw
from thumbkit import *

A = os.path.join(HERE, "..", "assets")
left = grade(cover(Image.open(os.path.join(A, "dibrugarh_tea_02.jpg")).convert("RGB"), (0, 380, 1920, 1440)), 1.3, 1.1)
right = grade(cover(Image.open(os.path.join(A, "rock_memorial_01.jpg")).convert("RGB"), (60, 267, 1340, 987)), 1.3, 1.12, 1.05)
img = right.convert("RGBA")
mask = Image.new("L", (W, H), 0)
ImageDraw.Draw(mask).polygon([(0, 0), (650, 0), (530, H), (0, H)], fill=255)
img.paste(left, (0, 0), mask)
d = ImageDraw.Draw(img)
d.line([(650, 0), (530, H)], fill=(0, 0, 0), width=22); d.line([(650, 0), (530, H)], fill=YEL, width=12)
shade(img, "left", 640, 200); shade(img, "bottom", 220, 150)
d = ImageDraw.Draw(img)
text(d, (36, 40), "4,155 km", 122, YEL, 12)
text(d, (40, 190), "75 GHANTE!", 82, WHT, 10)
stamp(img, "SABSE LAMBI", 290, 380, 64, RED, -4)
stamp(img, "TRAIN!", 250, 500, 64, RED, -4)
pill(img, "DIBRUGARH", 190, H - 66, 42, ORA)
pill(img, "KANYAKUMARI", W - 230, H - 66, 42, YEL)
arrow(d, (360, H - 66), (W - 430, H - 66), WHT, 12)
logo(img, 80)
text(d, (W - 24, H - 112), "REAL PHOTOS · Wikimedia Commons", 20, WHT, 3, "rd")
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
print("ok")
