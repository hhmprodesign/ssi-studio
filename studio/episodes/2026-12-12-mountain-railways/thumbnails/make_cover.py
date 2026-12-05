"""Instagram Reel cover (1080×1920; key text inside the middle 1080×1440 so the 3:4 grid crop keeps it).
Background: full-res Blender still (blender_rail.py mr_loop, 9:16, frame 80, --pct 100 --samples 32 → cover_3d.png)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from PIL import Image, ImageDraw
import thumbkit as K
import mapkit as mk

W, H = 1080, 1920
im = K.grade(Image.open(os.path.join(HERE, "cover_3d.png")).convert("RGB").resize((W, H)), 1.2, 1.1, 1.03).convert("RGBA")
top = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d0 = ImageDraw.Draw(top)
for y in range(0, 760):
    d0.line([(0, y), (W, y)], fill=(8, 16, 40, int(200 * (1 - y / 760) ** 1.4)))
for y in range(1260, H):
    d0.line([(0, y), (W, y)], fill=(8, 16, 40, int(210 * ((y - 1260) / (H - 1260)) ** 1.3)))
im.alpha_composite(top)
lg = mk.logo_small().convert("RGBA"); s = 110 / lg.height
lg = lg.resize((int(lg.width * s), 110), Image.LANCZOS); im.alpha_composite(lg, ((W - lg.width) // 2, 255))
d = ImageDraw.Draw(im)
K.text(d, (W / 2, 400), "PAHAD PAR TRAIN", 92, K.WHT, 12, "ma")
K.text(d, (W / 2, 510), "KAISE CHADHTI HAI?", 84, K.YEL, 12, "ma")
K.stamp(im, "3 UNESCO TRAINS", W // 2, 1340, 78, K.ORA, -4)
K.text(d, (W / 2, 1450), "3 ALAG JUGAAD!", 88, K.WHT, 12, "ma")
K.text(d, (W / 2, 1585), "Darjeeling · Nilgiri · Kalka–Shimla", 40, K.WHT, 7, "ma")
im.convert("RGB").save(os.path.join(HERE, "insta_cover.jpg"), quality=93)
print("cover done")
