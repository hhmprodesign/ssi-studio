"""A/B thumbnails: A = real ₹100 specimen note → real Rani ki Vav photo; B = fan of 6 real notes over Konark."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from thumbkit import *          # noqa
from PIL import Image, ImageDraw, ImageFilter
A = os.path.join(HERE, "..", "assets")


def note(d, w, ang):
    n = Image.open(os.path.join(A, "notes", f"{d}.png")).convert("RGBA")
    n = n.resize((w, int(n.height * w / n.width)), Image.LANCZOS)
    card = Image.new("RGBA", (n.width + 12, n.height + 12), WHT + (255,)); card.alpha_composite(n, (6, 6))
    return card.rotate(ang, expand=True, resample=Image.BICUBIC)


def paste_sh(img, sp, x, y):
    sh = Image.new("RGBA", sp.size, (0, 0, 0, 0)); sh.putalpha(sp.getchannel("A").point(lambda v: int(v * 0.6)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)), (int(x) + 12, int(y) + 16)); img.alpha_composite(sp, (int(x), int(y)))


# A
rv = Image.open(os.path.join(A, "ranikivav.jpg")).convert("RGB")
img = grade(cover(rv), 1.2, 1.1, 0.95).convert("RGBA")
shade(img, "left", 820, 215)
paste_sh(img, note(100, 600, 8), 30, 300)
d = ImageDraw.Draw(img)
text(d, (40, 40), "₹100 ke PEECHE", 92, YEL, 10)
text(d, (40, 150), "kya chhupa hai?", 74, WHT, 9)
arrow(d, (560, 470), (800, 420), YEL)
stamp(img, "UNESCO SITE", 1010, 610, 54, RED, -5)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B
kn = Image.open(os.path.join(A, "konark.jpg")).convert("RGB")
img = grade(cover(kn), 1.15, 1.08, 0.7).convert("RGBA").filter(ImageFilter.GaussianBlur(3))
shade(img, "top", 360, 200)
cx, cy = 640, 470
for i, dd in enumerate([10, 20, 50, 100, 200, 500]):
    ang = (2.5 - i) * 9
    sp = note(dd, 440, ang)
    dx = -math.sin(math.radians(ang)) * 560; dy = (1 - math.cos(math.radians(ang))) * 560
    paste_sh(img, sp, cx + dx - sp.width / 2, cy + dy - sp.height / 2)
d = ImageDraw.Draw(img)
text(d, (600, 34), "6 NOTES = 6 UNESCO SITES!", 66, YEL, 9, "ma")
pill(img, "Kitni pata hain?", 600, 150, 44, WHT)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
print("ok")
