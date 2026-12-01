"""YouTube A/B thumbnails (1280×720) for Barren Island.
A: real aerial photo (2025, smoke from the cone) · "INDIA KA EKMATRA ZINDA JWALAMUKHI"
B: real photo from the sea on top + the hidden mountain below the waterline · "354 m UPAR · 2,250 m NEECHE"
Run: python make_thumbs.py"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from PIL import Image, ImageDraw, ImageFilter
from thumbkit import *

A = os.path.join(HERE, "..", "assets")


def thumb_a():
    src = Image.open(os.path.join(A, "aerial_2025.jpg")).convert("RGB")      # 1350×2400 portrait
    img = grade(cover(src, (0, 420, 1350, 1179)), 1.25, 1.12).convert("RGBA")
    shade(img, "left", 700, 200)
    d = ImageDraw.Draw(img)
    text(d, (40, 40), "INDIA KA", 76, WHT)
    text(d, (40, 128), "EKMATRA", 104, ORA)
    text(d, (40, 246), "ZINDA", 104, YEL)
    stamp(img, "JWALAMUKHI!", 330, 450, 76, RED, -5)
    pill(img, "SAMUNDAR KE BEECH", 300, 600, 40, CYAN)
    logo(img, 80)
    tag(img, "REAL PHOTO · 2025 · JayantYadav1, CC BY-SA 4.0")
    img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)


def thumb_b():
    src = Image.open(os.path.join(A, "from_sea.jpg")).convert("RGB")         # 1920×880
    strip = grade(src.crop((0, 330, 1920, 700)).resize((900, 173), Image.LANCZOS), 1.3, 1.1)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d0 = ImageDraw.Draw(img)
    sky_top, sky_hor = src.getpixel((960, 40)), src.getpixel((960, 600))
    for y in range(300):                                          # sky continues the photo's own colours
        k = y / 300
        d0.line([(0, y), (W, y)], fill=tuple(int(sky_top[i] * (1 - k) + sky_hor[i] * k) for i in range(3)))
    mask = Image.new("L", strip.size, 255)
    md = ImageDraw.Draw(mask)
    for x in range(60):                                           # soft left/right edges
        md.line([(x, 0), (x, strip.height)], fill=int(255 * x / 60)); md.line([(strip.width - 1 - x, 0), (strip.width - 1 - x, strip.height)], fill=int(255 * x / 60))
    top = Image.new("L", strip.size, 255); td = ImageDraw.Draw(top)
    for y in range(80):
        td.line([(0, y), (strip.width, y)], fill=int(255 * y / 80))
    from PIL import ImageChops
    mask = ImageChops.multiply(mask, top)
    img.paste(strip, (190, 300 - strip.height), mask)
    sea = Image.new("RGB", (W, H - 300))
    dd = ImageDraw.Draw(sea)
    for y in range(H - 300):
        k = y / (H - 300)
        dd.line([(0, y), (W, y)], fill=(int(16 - 12 * k), int(78 - 60 * k), int(128 - 92 * k)))
    img.paste(sea, (0, 300))
    rnd = random.Random(3)
    left_edge = []; right_edge = []
    for i in range(41):
        y = 300 + (H - 300) * i / 40
        k = i / 40
        left_edge.append((215 - 330 * k ** 0.75 + rnd.uniform(-8, 8), y))
        right_edge.append((1065 + 330 * k ** 0.75 + rnd.uniform(-8, 8), y))
    poly = left_edge + right_edge[::-1]
    mtn = Image.new("L", (W, H), 0); ImageDraw.Draw(mtn).polygon(poly, fill=255)
    rock = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    rd = ImageDraw.Draw(rock)
    for y in range(300, H):                                       # rock: lit near the surface, fading with depth
        k = (y - 300) / (H - 300)
        rd.line([(0, y), (W, y)], fill=(int(92 - 62 * k), int(98 - 64 * k), int(104 - 62 * k), 255))
    tex = Image.effect_noise((W, H), 40).convert("L").filter(ImageFilter.GaussianBlur(1.2))
    rock = Image.composite(rock, Image.merge("RGBA", [tex.point(lambda v: v // 3)] * 3 + [Image.new("L", (W, H), 255)]), Image.new("L", (W, H), 215))
    img.paste(rock, (0, 0), mtn)
    edge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(edge).line(left_edge, fill=(150, 220, 240, 200), width=4); ImageDraw.Draw(edge).line(right_edge, fill=(150, 220, 240, 200), width=4)
    img.alpha_composite(edge.filter(ImageFilter.GaussianBlur(1.5)))
    rays = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rr = ImageDraw.Draw(rays)
    for x in range(-200, W + 200, 130):
        rr.polygon([(x, 300), (x + 40, 300), (x + 200, H), (x + 120, H)], fill=(120, 200, 230, 22))
    img.alpha_composite(rays.filter(ImageFilter.GaussianBlur(12)))
    d = ImageDraw.Draw(img)
    d.line([(0, 300), (W, 300)], fill=(210, 240, 250), width=4)
    # rulers (illustrative, not to scale)
    gx = 1195
    d.line([(gx, 205), (gx, 298)], fill=(0, 0, 0), width=16); d.line([(gx, 205), (gx, 298)], fill=YEL, width=10)
    d.line([(gx, 302), (gx, 700)], fill=(0, 0, 0), width=16); d.line([(gx, 302), (gx, 700)], fill=CYAN, width=10)
    for y, c in ((205, YEL), (700, CYAN)):
        d.line([(gx - 26, y), (gx + 26, y)], fill=c, width=10)
    pill(img, "354 m", gx - 110, 250, 40, YEL)
    pill(img, "~2,250 m", gx - 150, 520, 50, CYAN)
    text(d, (40, 28), "SIRF ITNA", 72, WHT)
    text(d, (40, 112), "DIKHTA HAI…", 72, WHT)
    text(d, (40, 360), "ASLI PAHAD", 96, CYAN)
    text(d, (40, 470), "PAANI KE", 96, WHT)
    stamp(img, "NEECHE!", 250, 640, 70, RED, -4)
    logo(img, 80)
    text(d, (640, 286), "REAL PHOTO · Rohitjahnavi, CC BY-SA 3.0", 16, WHT, 3, "md")
    text(d, (W - 24, H - 18), "illustration · not to scale", 20, WHT, 3, "rd")
    img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)


if __name__ == "__main__":
    thumb_a(); thumb_b(); print("ok")
