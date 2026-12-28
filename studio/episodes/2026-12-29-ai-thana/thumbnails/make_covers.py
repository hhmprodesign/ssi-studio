"""Covers: a real police officer from behind (photo: Nandan23, CC BY-SA 3.0), a CCTV camera (3D) and a figure without a face (nobody real).
A who is the thief? · B handcuffs: the wrong man? · vertical Reel cover. usage: make_covers.py wide|tall"""
import os, sys
MODE = sys.argv[1]; os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); sys.path[:0] = [os.path.join(EP, "..", ".."), EP]
from thumbkit import *          # noqa
import cv2, numpy as np
import mapkit as mk
from PIL import Image, ImageDraw, ImageFilter
PP = os.path.join(EP, "assets", "people"); RED = (255, 48, 40)


def cut(name, s, con=1.15, bri=1.25, sat=1.15, crop=None):
    """a 3D cut-out at height s (the whole square picture), a bit brighter so it reads on a phone"""
    a = Image.open(f"{PP}/{name}.png").convert("RGBA"); al = a.getchannel("A"); im = grade(a.convert("RGB"), con, sat, bri).convert("RGBA"); im.putalpha(al); im = im.resize((s, s), Image.LANCZOS); return im


def glow(img, im, x, y, col, r=16, k=.9):
    m = Image.new("L", img.size, 0); m.paste(im.getchannel("A"), (x, y)); m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * k)); img.paste(Image.new("RGBA", img.size, col + (255,)), (0, 0), m); img.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def night(w, h, k=.62):
    a = cv2.imread(EP + "/assets/night.jpg")[..., ::-1]; s = max(w / a.shape[1], h / a.shape[0]); a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA); y, x = (a.shape[0] - h) // 2, (a.shape[1] - w) // 2; a = cv2.GaussianBlur(a[y:y + h, x:x + w], (0, 0), 7).astype(np.float32); return Image.fromarray(np.clip(a * k * np.array([.72, .92, 1.35]) + np.array([4, 10, 30]), 0, 255).astype(np.uint8)).convert("RGBA")


def lock(img, x0, y0, x1, y1, w=14, col=RED):
    d = ImageDraw.Draw(img); L = min(x1 - x0, y1 - y0) * .26
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)): d.line(((x, y + sy * L), (x, y), (x + sx * L, y)), fill=col, width=w, joint="curve")


def beam(img, x, y, pts, col=RED, k=130):
    """light cone from the lens to the target"""
    w, h = img.size; m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.array([(x, y)] + pts, np.int32)], 255, cv2.LINE_AA); yy, xx = np.mgrid[0:h, 0:w]; far = max(np.hypot(px - x, py - y) for px, py in pts); f = np.clip(1.15 - np.hypot(xx - x, yy - y) / far * .75, .2, 1); m = cv2.GaussianBlur(m, (0, 0), 7) * f * k / 255; img.paste(Image.new("RGBA", img.size, col + (255,)), (0, 0), Image.fromarray(m.astype(np.uint8)))


def tag(img, t, x, y, size, col=RED):
    d = ImageDraw.Draw(img); f = mk.MONT(size, 900); tw = f.getlength(t); d.rounded_rectangle((x, y, x + tw + size * .8, y + size * 1.45), int(size * .3), fill=col); d.text((x + size * .4, y + size * .72), t, font=f, fill=(255, 255, 255), anchor="lm")


def shade(img, y0, y1, k=235):
    w, h = img.size; m = Image.new("L", (1, h), 0); [m.putpixel((0, y), int(min(1, max(0, (y - y0) / (y1 - y0))) ** .85 * k)) for y in range(h)]; img.paste(Image.new("RGBA", (w, h), (3, 6, 18, 255)), (0, 0), m.resize((w, h)))


def scene(w, h, X, Y, R):
    """a foggy night street with light behind the figure at (X, Y)"""
    img = night(w, h, .55); yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot((xx - X) / R, (yy - Y) / R)
    for c, q, k in (((70, 130, 215), 1.0, 200), ((200, 225, 255), .55, 150)): img.paste(Image.new("RGBA", (w, h), c + (255,)), (0, 0), Image.fromarray((np.clip(1 - r / q, 0, 1) ** 1.3 * k).astype(np.uint8)))
    return img


def put(img, im, x, y): img.alpha_composite(im, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def figure(s, wide=1.14):
    im = Image.open(PP + "/shadow.png").convert("RGBA"); return im.resize((int(s * wide), s), Image.LANCZOS)


def cop(s):
    """the real officer (photo: Nandan23), graded for night, thin cool rim on his right side"""
    im = Image.open(PP + "/police.png").convert("RGBA"); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS); a = np.array(im).astype(np.float32); al = a[..., 3]; xx = np.linspace(0, 1, im.width)[None, :, None]
    c = a[..., :3] * np.array([.92, .98, 1.0]) * (.66 + .36 * xx); in_ = cv2.GaussianBlur(al, (0, 0), 9 * s / .6); rim = np.clip((al / 255) * (1 - in_ / 255) * 1.7 - .22, 0, 1)[..., None]; c = c * (1 - rim * .4) + np.array([110, 175, 255]) * rim * .8; return Image.fromarray(np.dstack([np.clip(c, 0, 255), al]).astype(np.uint8), "RGBA")


def film(img, k=7):
    a = np.array(img.convert("RGB")).astype(np.float32); a += np.random.default_rng(1).normal(0, k, a.shape[:2])[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


save = lambda im, n: im.convert("RGB").save(os.path.join(HERE, n), quality=94)
if MODE == "wide":
    W, H = 1280, 720
    # A: police (real photo) · the CCTV finds a figure without a face
    img = scene(W, H, 945, 300, 520); beam(img, 760, 150, [(815, 120), (1105, 120), (1105, 470), (815, 470)], k=90); put(img, figure(850), 460, -40); img = film(img, 6); put(img, cut("cctv", 640, 1.12, 1.2), 322, -205); put(img, cop(.80), -130, 0); lock(img, 818, 62, 1096, 420, 16); tag(img, "MATCH?", 845, 436, 42)
    shade(img, 470, 700); d = ImageDraw.Draw(img); x = 1246 - textw("CHOR KAUN?", 136); text(d, (x, 550), "CHOR ", 136, WHT, 18); text(d, (x + textw("CHOR ", 136), 550), "KAUN?", 136, YEL, 18); logo(img); save(img, "thumb_A.jpg")
    # B: the wrong man
    im = Image.open(PP + "/cuffs.jpg"); im = im.resize((1500, 844), Image.LANCZOS); im = grade(im, 1.12, 1.25, 1.18); img = Image.new("RGBA", (W, H)); img.paste(im, (-110, -30)); top = Image.new("L", (1, H), 0); [top.putpixel((0, y), int(max(0, 1 - y / 330) * 200)) for y in range(H)]; img.paste(Image.new("RGBA", (W, H), (3, 6, 18, 255)), (0, 0), top.resize((W, H)))
    d = ImageDraw.Draw(img); text(d, (44, 40), "GALAT", 132, WHT, 18); text(d, (44 + textw("GALAT ", 132), 40), "AADMI?!", 132, YEL, 18) if textw("GALAT AADMI?!", 132) < 1090 else text(d, (44, 178), "AADMI?!", 132, YEL, 18); logo(img); save(img, "thumb_B.jpg")
else:
    W, H = 1080, 1920; img = scene(W, H, 700, 640, 800); beam(img, 400, 480, [(500, 440), (900, 400), (900, 930), (500, 930)], k=95); put(img, figure(1400), -100, 220); img = film(img, 6); put(img, cut("cctv", 1000, 1.12, 1.2), -270, -100); lock(img, 480, 400, 920, 950, 20); tag(img, "MATCH?", 566, 972, 56)
    shade(img, 960, 1600, 254); put(img, cop(.95), -40, 1205); shade(img, 1640, 1920, 240); d = ImageDraw.Draw(img); text(d, (540, 1120), "CHOR KAUN?", 138, YEL, 20, "ma"); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 110)); save(img, "cover_vertical.jpg")
