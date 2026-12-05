"""Instagram Reel cover (1080×1920; key text inside the middle 1080×1440 so the 3:4 grid crop keeps it).
Background: real photo of DHR B-class 788 (Syed Sajidul Islam, Wikimedia Commons, CC BY-SA 4.0), portrait crop."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from PIL import Image, ImageDraw
import thumbkit as K
import mapkit as mk

W, H = 1080, 1920
src = Image.open(os.path.join(HERE, "..", "assets", "dhr_steam.jpg")).convert("RGB")
from PIL import ImageFilter
bg = src.crop((560, 0, 560 + 720, 1280)).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
im = K.grade(bg, 1.1, 1.0, 0.8).convert("RGBA")
cw = 1000; ch = int(cw * src.height / src.width)
card = K.grade(src.resize((cw, ch), Image.LANCZOS), 1.15, 1.08, 1.03).convert("RGBA")
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((40 + 10, 690 + 16, 40 + cw + 10, 690 + ch + 16), 28, fill=(0, 0, 0, 150))
im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
mask = Image.new("L", (cw, ch), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw, ch), 28, fill=255)
rim = Image.new("RGBA", (cw + 12, ch + 12), (0, 0, 0, 0)); ImageDraw.Draw(rim).rounded_rectangle((0, 0, cw + 11, ch + 11), 32, fill=(255, 255, 255, 255))
im.alpha_composite(rim, (34, 684)); card.putalpha(mask); im.alpha_composite(card, (40, 690))
top = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d0 = ImageDraw.Draw(top)
for y in range(0, 760):
    d0.line([(0, y), (W, y)], fill=(8, 16, 40, int(200 * (1 - y / 760) ** 1.4)))
for y in range(1260, H):
    d0.line([(0, y), (W, y)], fill=(8, 16, 40, int(210 * ((y - 1260) / (H - 1260)) ** 1.3)))
im.alpha_composite(top)
lg = mk.logo_small().convert("RGBA"); s = 110 / lg.height
lg = lg.resize((int(lg.width * s), 110), Image.LANCZOS); im.alpha_composite(lg, ((W - lg.width) // 2, 255))
d = ImageDraw.Draw(im)
K.text(d, (W / 2, 410), "PAHAD PAR TRAIN", 92, K.WHT, 12, "ma")
K.text(d, (W / 2, 520), "KAISE CHADHTI HAI?", 84, K.YEL, 12, "ma")
K.stamp(im, "3 UNESCO TRAINS", W // 2, 1440, 78, K.ORA, -4)
K.text(d, (W / 2, 1540), "3 ALAG JUGAAD!", 88, K.WHT, 12, "ma")
K.text(d, (W / 2, 1665), "Darjeeling · Nilgiri · Kalka–Shimla", 40, K.WHT, 7, "ma")
K.text(d, (W / 2, 1860), "REAL PHOTO · Syed Sajidul Islam, Wikimedia Commons, CC BY-SA 4.0", 24, K.WHT, 4, "ma")
im.convert("RGB").save(os.path.join(HERE, "insta_cover.jpg"), quality=93)
print("cover done")
