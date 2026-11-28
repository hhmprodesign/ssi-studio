"""YouTube thumbnail (1280×720) for the India's borders full video. Two variants → out/thumb_a.png, out/thumb_b.png"""
import math
from PIL import Image, ImageDraw, ImageFilter
import render as r
import mapkit as mk
from mapkit import W, H, put, rich_sprite, pill_sprite, NAVY, YELLOW, RED, GREEN, WHITE

r.setup()


def map_layer(cam, focus="Bangladesh"):
    img = r.base_map(0, cam)
    for n in r.ORDER:
        if n != focus:
            r.neon(img, cam, n, 0.0, r.COL[n], 1.0, 0.75, 7)
    r.neon(img, cam, focus, 0.4, r.COL[focus], 1.0, 1.0, 13)
    r.neon(img, cam, focus, 0.4, r.COL[focus], 1.0, 1.0, 13)
    x, y = r.border_mid(focus, cam)
    r.radar(img, x, y, 0.55, GREEN, 1.0, 230)
    img.alpha_composite(r.vignette())
    return img, (x, y)


X0 = 70


def left(img, sp, y, maxw=1150, sc=1.0):
    """Left-aligned at X0, shrunk to fit maxw."""
    sc = min(sc, maxw / sp.width)
    put(img, sp, X0 + sp.width * sc / 2 - 14, y, 1.0, sc)


def left_shade(img, wfrac=0.62, a=225):
    sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh)
    x1 = int(W * wfrac)
    for x in range(x1):
        d.line([(x, 0), (x, H)], fill=int(a * min(1, (x1 - x) / (x1 * 0.45))))
    lay = Image.new("RGBA", (W, H), (4, 12, 34, 0)); lay.putalpha(sh)
    img.alpha_composite(lay)


def crosses_pill(img, x, y):
    f = mk.MONT(58, 900)
    words = ["CHINA", "PAKISTAN"]
    ws = [f.getlength(w) for w in words]
    w = int(sum(ws) + 2 * 70 + 60 + 40)
    p = Image.new("RGBA", (w, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rounded_rectangle((0, 0, w - 1, 109), 55, fill=(255, 255, 255, 245))
    cx = 30
    for word, ww in zip(words, ws):
        d.text((cx, 55), word, font=f, anchor="lm", fill=(90, 98, 120))
        d.line([(cx - 6, 58), (cx + ww + 6, 52)], fill=RED, width=9)
        r.cross(d, cx + ww + 38, 55, 20, RED)
        cx += ww + 70 + 40
    put(img, p, x + w / 2 - 14, y)


def variant_a():
    cam = (76.6, 24.2, 52)
    img, (bx, by) = map_layer(cam)
    left_shade(img)
    left(img, rich_sprite("{y}SABSE LAMBA", 150, 950, 14), 250)
    left(img, rich_sprite("BORDER?", 150, 950, 14), 400)
    crosses_pill(img, X0, 550)
    left(img, rich_sprite("{g}BANGLADESH!", 165, 950, 16), 740, 1100)
    left(img, pill_sprite("4,096.7 km", 74, GREEN, NAVY), 910)
    # arrow from the text to the border
    d = ImageDraw.Draw(img)
    x0, y0 = 1170, 760
    d.line([(x0, y0), (bx - 70, by + 40)], fill=WHITE + (255,), width=12)
    a = math.atan2(by + 40 - y0, bx - 70 - x0)
    tip = (bx - 50, by + 30)
    d.polygon([tip, (tip[0] - 50 * math.cos(a - 0.45), tip[1] - 50 * math.sin(a - 0.45)),
               (tip[0] - 50 * math.cos(a + 0.45), tip[1] - 50 * math.sin(a + 0.45))], fill=WHITE)
    put(img, mk.logo_small(), 90, 80)
    return img


def variant_b():
    cam = (76.6, 24.2, 52)
    img, (bx, by) = map_layer(cam)
    left_shade(img, 0.6, 235)
    left(img, rich_sprite("INDIA KE", 110, 950, 12), 240)
    left(img, rich_sprite("{y}7 PADOSI", 170, 950, 16), 390)
    left(img, rich_sprite("Sabse lamba border {r}kiska?", 74, 950, 10), 560)
    left(img, rich_sprite("{g}BANGLADESH!", 150, 950, 16), 740, 1100)
    left(img, pill_sprite("China nahi · Pakistan nahi", 58, WHITE, NAVY), 910)
    put(img, mk.logo_small(), 90, 80)
    return img


for name, fn in (("a", variant_a), ("b", variant_b)):
    im = fn().convert("RGB").resize((1280, 720), Image.LANCZOS)
    im.save(r.OUT + f"thumb_{name}.png")
    im.save(r.OUT + f"thumb_{name}.jpg", quality=92)
print("done")
