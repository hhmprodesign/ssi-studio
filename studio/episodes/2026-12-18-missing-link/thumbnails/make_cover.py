"""Instagram Reel cover (1080×1920; key text inside the centre 1080×1440 so the 3:4 profile grid crop keeps it).
Real photo of the Tiger Valley bridge (DesiBoy101, CC BY 4.0)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from thumbkit import *          # noqa
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
src = Image.open(os.path.join(HERE, "..", "assets", "tigervalley_real.jpg")).convert("RGB")
bg = src.resize((int(src.width * H / src.height), H), Image.LANCZOS)
x0 = (bg.width - W) // 2 + 120
bg = bg.crop((x0, 0, x0 + W, H)).filter(ImageFilter.GaussianBlur(14))
img = grade(bg, 1.1, 1.0, 0.75).convert("RGBA")
card = src.copy(); card.thumbnail((1000, 1000))
cw, ch = card.size
mask = Image.new("L", card.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, cw, ch), 34, fill=255)
sh = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((40, 52, 40 + cw, 52 + ch), 34, fill=(0, 0, 0, 170))
sh = sh.filter(ImageFilter.GaussianBlur(18)); img.alpha_composite(sh, ((W - cw) // 2 - 40, 760 - 40))
rim = Image.new("RGBA", (cw + 12, ch + 12), (0, 0, 0, 0)); ImageDraw.Draw(rim).rounded_rectangle((0, 0, cw + 11, ch + 11), 38, fill=(255, 255, 255, 255))
img.alpha_composite(rim, ((W - cw) // 2 - 6, 754))
c2 = card.convert("RGBA"); c2.putalpha(mask); img.alpha_composite(c2, ((W - cw) // 2, 760))
d = ImageDraw.Draw(img)
text(d, (540, 300), "DUNIYA KI SABSE", 78, WHT, 10, "ma")
text(d, (540, 400), "CHAUDI SURANG!", 100, YEL, 12, "ma")
pill(img, "LONAVALA LAKE ke NEECHE se!", 540, 600, 50, CYAN)
pill(img, "ASLI PHOTO · Tiger Valley, Mumbai–Pune Missing Link", 540, 760 + ch + 60, 30, WHT)
stamp(img, "GUINNESS RECORD", 790, 1360, 52, RED, -6)

img.convert("RGB").save(os.path.join(HERE, "cover_instagram.jpg"), quality=93)
print("ok", img.size)
