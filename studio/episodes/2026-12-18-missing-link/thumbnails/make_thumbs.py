"""A/B thumbnails from full-HD stills of the Blender shots: A = cutaway (lake over the tunnel), B = Tiger Valley bridge."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from thumbkit import *          # noqa
from PIL import Image, ImageDraw

img = grade(cover(Image.open(os.path.join(HERE, "bg_lake.png")).convert("RGB")), 1.25, 1.12, 1.05).convert("RGBA")
shade(img, "bottom", 420, 200)
d = ImageDraw.Draw(img)
text(d, (640, 470), "LAKE ke NEECHE", 96, YEL, 11, "ma")
text(d, (640, 590), "duniya ki sabse CHAUDI surang!", 52, WHT, 8, "ma")
pill(img, "LONAVALA LAKE", 900, 150, 40, CYAN)
stamp(img, "22.33 m", 220, 150, 60, RED, -6)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

img = grade(cover(Image.open(os.path.join(HERE, "..", "assets", "tigervalley_real.jpg")).convert("RGB")), 1.25, 1.15, 1.05).convert("RGBA")
shade(img, "top", 330, 210)
d = ImageDraw.Draw(img)
text(d, (40, 30), "DUNIYA KI SABSE", 70, WHT, 9)
text(d, (40, 112), "CHAUDI SURANG!", 104, YEL, 11)
stamp(img, "GUINNESS RECORD", 1000, 610, 48, RED, -5)
pill(img, "ASLI PHOTO · Tiger Valley, Missing Link", 360, 640, 34, WHT)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
print("ok")
