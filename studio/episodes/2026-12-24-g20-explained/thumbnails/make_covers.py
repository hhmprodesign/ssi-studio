"""Covers for the explained rework — match the new hook: G20 logo on the Miami table, leaders, all 21 member flags.
Photos: PIB, unedited apart from crop / colour. Faces stay clear of text and flags."""
import os, sys
os.environ.setdefault("STUDIO_ASPECT", "16:9")
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.join(HERE, "..")
sys.path[:0] = [os.path.join(EP, "..", ".."), EP]
from thumbkit import *          # noqa
import mapkit as mk
import scenes as S
S.EP_DIR = EP
import story as G
from PIL import Image, ImageDraw, ImageFilter
A = os.path.join(EP, "assets")
ORDER = ["us", "gb", "fr", "de", "it", "ca", "jp", "eu", "br", "cn", "in", "ru", "au", "african_union", "sa", "kr", "tr", "mx", "id", "ar", "za"]
NAVY_ = (8, 20, 56)


def flags(img, rows, cx, y0, w, gx, gy):
    i = 0
    for r, n in enumerate(rows):
        for j in range(n):
            f = G.flag_tile(ORDER[i], w); i += 1
            img.alpha_composite(f, (int(cx + (j - (n - 1) / 2) * gx - f.width / 2), int(y0 + r * gy - f.height / 2)))
    assert i == 21


def logo_card(w, ang=-4):
    """the real G20 screen on the summit table"""
    c = Image.open(os.path.join(A, "pib_table.jpg")).convert("RGB").crop((896, 422, 1202, 588))
    h = int(w * c.height / c.width); c = grade(c.resize((w, h), Image.LANCZOS), 1.15, 1.1, 1.05).filter(ImageFilter.UnsharpMask(3, 90, 2))
    s = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); ImageDraw.Draw(s).rectangle((36, 46, 48 + w, 56 + h), fill=(0, 0, 0, 200))
    s = s.filter(ImageFilter.GaussianBlur(12)); ImageDraw.Draw(s).rectangle((32, 32, 47 + w, 47 + h), fill=(255, 255, 255)); s.paste(c, (40, 40))
    return s.rotate(ang, expand=True, resample=Image.BICUBIC)


def fade(img, y0, y1):
    """photo → navy, fully navy below y1"""
    m = Image.new("L", (1, img.height)); m.putdata([int(255 * min(1, max(0, (y - y0) / (y1 - y0)))) for y in range(img.height)])
    img.paste(Image.new("RGBA", img.size, NAVY_ + (255,)), (0, 0), m.resize(img.size))


def save(img, n):
    img.convert("RGB").save(os.path.join(HERE, n), quality=93)


# Instagram Reel / YouTube Short, 1080×1920 (everything important inside the 3:4 grid crop, y 240–1680)
img = Image.new("RGBA", (1080, 1920), NAVY_ + (255,))
img.paste(grade(cover(Image.open(os.path.join(A, "pib_pm.jpg")), box=(0, 25, 1680, 1705), size=(1080, 1080)), 1.12, 1.06, 1.02), (0, 60))
top = img.crop((0, 60, 1080, 180)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(10)).crop((0, 60, 1080, 120)); img.paste(top, (0, 0))
lg = mk.logo_small(); img.alpha_composite(lg, (56, 270))
fade(img, 760, 1050); d = ImageDraw.Draw(img)
lc = logo_card(400); img.alpha_composite(lc, (10, 740))
text(d, (540, 1020), "G20 KYA HAI?", 122, YEL, 15, "ma"); text(d, (540, 1158), "KYUN BANA?", 122, WHT, 15, "ma")
flags(img, [7, 7, 7], 540, 1385, 128, 146, 114)
save(img, "cover_vertical.jpg")

# YouTube A — leaders + flags
img = grade(cover(Image.open(os.path.join(A, "pib_leaders.jpg")), box=(0, 60, 2200, 1297)), 1.15, 1.08, 1.02).convert("RGBA")
fade(img, 300, 500); d = ImageDraw.Draw(img)
text(d, (640, 372), "G20 KYA HAI? KYUN BANA?", 78, YEL, 13, "ma")
flags(img, [11, 10], 640, 563, 98, 114, 90)
save(img, "youtube_v2_A.jpg")

# YouTube B — logo + all flags
img = cover(Image.open(os.path.join(A, "pib_table.jpg"))).filter(ImageFilter.GaussianBlur(14)).convert("RGBA")
img.alpha_composite(Image.new("RGBA", img.size, NAVY_ + (170,))); d = ImageDraw.Draw(img)
lc = logo_card(400, 0); img.alpha_composite(lc, (0, -8))
text(d, (862, 22), "20 NAHI…", 100, WHT, 12, "ma"); text(d, (862, 134), "21 MEMBERS!", 104, YEL, 13, "ma")
flags(img, [7, 7, 7], 640, 362, 160, 180, 138)
save(img, "youtube_v2_B.jpg")
