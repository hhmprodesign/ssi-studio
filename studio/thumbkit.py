"""Shared helpers for YouTube A/B thumbnails (1280×720): bold stroked text, stamps, pills, arrows, photo cards,
the TSSI logo, cropping + colour grading. Every studio episode / compilation gets thumbnails/thumb_A.jpg + thumb_B.jpg
(see README → YouTube A/B testing). Backgrounds: full-HD stills (not frames from the 50 % shot clips) or real photos."""
import math, os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

STUDIO = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, STUDIO)
FONT = os.path.join(STUDIO, ".cache", "fonts", "Montserrat.ttf")
W, H = 1280, 720
YEL, ORA, RED, GRN, WHT, NAVY, CYAN = (255, 208, 46), (255, 132, 30), (230, 40, 40), (70, 220, 110), (255, 255, 255), (10, 22, 52), (60, 210, 255)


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


def cover(im, box=None, size=(W, H)):
    """Crop (box in source px, or a centred crop of the right aspect) → size."""
    if box is None:
        tw, th = size; s = max(tw / im.width, th / im.height)
        cw, ch = tw / s, th / s
        box = ((im.width - cw) / 2, (im.height - ch) / 2, (im.width + cw) / 2, (im.height + ch) / 2)
    return im.crop(tuple(int(v) for v in box)).resize(size, Image.LANCZOS)


def text(d, xy, s, sz, fill, stroke=10, anchor="la"):
    d.text(xy, s, font=font(sz), fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor=anchor)


def textw(s, sz):
    return font(sz).getlength(s)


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


def pill(img, s, cx, cy, sz, col, fg=NAVY):
    f = font(sz, 800)
    tw = int(f.getlength(s)) + 44; th = sz + 26
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2), radius=th / 2, fill=col, outline=(0, 0, 0), width=4)
    d.text((cx, cy), s, font=f, fill=fg, anchor="mm")


def arrow(d, p0, p1, col, w=16):
    d.line((p0, p1), fill=(0, 0, 0), width=w + 10); d.line((p0, p1), fill=col, width=w)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]); L = 46
    pts = [p1, (p1[0] - L * math.cos(ang - 0.5), p1[1] - L * math.sin(ang - 0.5)),
           (p1[0] - L * math.cos(ang + 0.5), p1[1] - L * math.sin(ang + 0.5))]
    d.polygon(pts, fill=col, outline=(0, 0, 0))


def shade(img, side="left", reach=760, a=180):
    """Dark gradient from one edge so text stays readable."""
    g = Image.new("L", (W, H), 0); d = ImageDraw.Draw(g)
    for i in range(reach):
        v = int(a * (1 - i / reach) ** 1.3)
        if side == "left":
            d.line([(i, 0), (i, H)], fill=v)
        elif side == "right":
            d.line([(W - 1 - i, 0), (W - 1 - i, H)], fill=v)
        elif side == "top":
            d.line([(0, i), (W, i)], fill=v)
        else:
            d.line([(0, H - 1 - i), (W, H - 1 - i)], fill=v)
    lay = Image.new("RGBA", (W, H), (4, 10, 26, 0)); lay.putalpha(g)
    img.alpha_composite(lay)


def photo_card(img, photo, x, y, cw, ch, rot=4, label=None, box=None):
    pic = grade(cover(photo, box, (cw, ch)), 1.15, 1.06)
    card = Image.new("RGBA", (cw + 16, ch + 16), WHT + (255,)); card.paste(pic, (8, 8))
    card = card.rotate(rot, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0)); sh.putalpha(card.getchannel("A").point(lambda v: v // 2))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)), (x + 10, y + 12)); img.alpha_composite(card, (x, y))
    if label:
        text(ImageDraw.Draw(img), (x + card.width / 2, y + card.height + 8), label, 24, WHT, 4, "ma")


def logo(img, h=92):
    import mapkit as mk
    lg = mk.logo_small().convert("RGBA")
    s = h / lg.height
    lg = lg.resize((int(lg.width * s), h), Image.LANCZOS)
    img.alpha_composite(lg, (W - lg.width - 26, 22))


def tag(img, s, corner="rd"):
    d = ImageDraw.Draw(img)
    if corner == "rd":
        text(d, (W - 30, H - 30), s, 26, WHT, 4, "rd")
    else:
        text(d, (30, H - 30), s, 26, WHT, 4, "ld")
