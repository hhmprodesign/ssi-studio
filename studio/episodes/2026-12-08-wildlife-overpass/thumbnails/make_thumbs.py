"""YouTube A/B thumbnails (1280×720) for the wildlife-overpass episode.
Backgrounds: full-HD Blender stills (blender_overpass.py … --pct 100 --samples 20) + the real tiger photo.
    python make_thumbs.py HOOK_STILL.png PORTAL_STILL.png"""
import os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, STUDIO)
import mapkit as mk

FONT = os.path.join(STUDIO, ".cache", "fonts", "Montserrat.ttf")
W, H = 1280, 720
YEL, ORA, RED, GRN, WHT, NAVY = (255, 208, 46), (255, 132, 30), (230, 40, 40), (70, 220, 110), (255, 255, 255), (10, 22, 52)


def font(sz, wt=900):
    f = ImageFont.truetype(FONT, sz)
    try:
        f.set_variation_by_axes([wt])
    except Exception:
        pass
    return f


def grade(im, sat=1.25, con=1.12, bri=1.02):
    im = ImageEnhance.Color(im).enhance(sat); im = ImageEnhance.Contrast(im).enhance(con)
    return ImageEnhance.Brightness(im).enhance(bri)


def cover(im, box):
    """Crop box (x0,y0,x1,y1 in source px) → W×H."""
    return im.crop(box).resize((W, H), Image.LANCZOS)


def text(d, xy, s, sz, fill, stroke=10, anchor="la"):
    d.text(xy, s, font=font(sz), fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor=anchor)


def stamp(img, s, cx, cy, sz, col, ang=-6):
    f = font(sz)
    tw = int(f.getlength(s)) + 70; th = sz + 50
    lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((4, 4, tw - 4, th - 4), radius=18, fill=col + (255,), outline=WHT, width=8)
    d.text((tw / 2, th / 2), s, font=f, fill=WHT, anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    lay = lay.rotate(ang, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(lay.getchannel("A").point(lambda v: v // 2))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (int(cx - lay.width / 2) + 8, int(cy - lay.height / 2) + 10))
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def shade_left(img, w=760, a=170):
    g = Image.new("L", (W, 1), 0)
    for x in range(W):
        g.putpixel((x, 0), int(a * max(0, 1 - x / w) ** 1.3))
    img.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), 0)] * 3 + [g.resize((W, H))]))


def arrow(d, p0, p1, col, w=16):
    import math
    d.line((p0, p1), fill=(0, 0, 0), width=w + 10); d.line((p0, p1), fill=col, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); L = 46
    pts = [p1, (p1[0] - L * math.cos(ang - 0.5), p1[1] - L * math.sin(ang - 0.5)),
           (p1[0] - L * math.cos(ang + 0.5), p1[1] - L * math.sin(ang + 0.5))]
    d.polygon(pts, fill=col, outline=(0, 0, 0))


def pill(img, s, cx, cy, sz, col):
    f = font(sz, 800)
    tw = int(f.getlength(s)) + 44; th = sz + 26
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2), radius=th / 2, fill=col, outline=(0, 0, 0), width=4)
    d.text((cx, cy), s, font=f, fill=NAVY, anchor="mm")


def logo(img):
    lg = mk.logo_small().convert("RGBA")
    s = 92 / lg.height
    lg = lg.resize((int(lg.width * s), 92), Image.LANCZOS)
    img.alpha_composite(lg, (W - lg.width - 26, 22))


def thumb_a(hook_png, out):
    """3D hero: the forest land bridge swallowing the expressway."""
    src = Image.open(hook_png).convert("RGB")                     # 1920×1080
    bg = grade(cover(src, (380, 300, 1500, 930)), 1.35, 1.15).convert("RGBA")
    shade_left(bg, 820, 190)
    d = ImageDraw.Draw(bg)
    text(d, (44, 46), "YE BRIDGE", 96, WHT)
    text(d, (44, 150), "INSAANO", 118, YEL)
    text(d, (44, 276), "KE LIYE", 96, WHT)
    stamp(bg, "NAHI!", 250, 470, 120, RED)
    pill(bg, "JAANWARON KE LIYE", 985, 175, 40, GRN)
    arrow(d, (930, 205), (770, 226), GRN, 14)
    text(d, (W - 30, H - 30), "3D illustration", 26, WHT, 4, "rd")
    logo(bg)
    bg.convert("RGB").save(out, quality=92)


def thumb_b(portal_png, tiger_jpg, out):
    """Road level at the portal + the real tiger: UPAR JUNGLE / NEECHE EXPRESSWAY."""
    src = Image.open(portal_png).convert("RGB")
    bg = grade(cover(src, (300, 170, 1620, 912)), 1.3, 1.12).convert("RGBA")
    d = ImageDraw.Draw(bg)
    gap = 26
    x = 40 + font(92).getlength("UPAR") + gap
    text(d, (40, 34), "UPAR", 92, WHT); text(d, (x, 34), "JUNGLE", 92, GRN)
    x = 40 + font(86).getlength("NEECHE") + gap
    text(d, (40, H - 140), "NEECHE", 86, WHT); text(d, (x, H - 140), "8-LANE", 86, YEL)
    arrow(d, (330, 150), (420, 262), GRN, 14)
    # real tiger photo card (portrait crop of the face) on the right, labelled as a real photo
    tg = Image.open(tiger_jpg).convert("RGB")
    tw, th = tg.size
    face = tg.crop((int(tw * 0.18), int(th * 0.10), int(tw * 0.92), int(th * 0.58)))
    cw, ch = 430, 330
    face = grade(face.resize((cw, ch), Image.LANCZOS), 1.2, 1.08)
    card = Image.new("RGBA", (cw + 16, ch + 16), WHT + (255,)); card.paste(face, (8, 8))
    card = card.rotate(4, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0)); sh.putalpha(card.getchannel("A").point(lambda v: v // 2))
    x, y = W - card.width - 30, 128
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (x + 10, y + 12)); bg.alpha_composite(card, (x, y))
    text(d, (x + card.width / 2, y + card.height + 8), "REAL PHOTO · Ranthambore", 24, WHT, 4, "ma")
    logo(bg)
    text(d, (W - 30, H - 30), "3D illustration", 26, WHT, 4, "rd")
    bg.convert("RGB").save(out, quality=92)


if __name__ == "__main__":
    hook, portal = sys.argv[1], sys.argv[2]
    thumb_a(hook, os.path.join(HERE, "thumb_A.jpg"))
    thumb_b(portal, os.path.join(HERE, "..", "assets", "tiger.jpg"), os.path.join(HERE, "thumb_B.jpg"))
    print("ok")
