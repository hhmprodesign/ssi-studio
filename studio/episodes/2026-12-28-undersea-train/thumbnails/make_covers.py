"""Covers: A flamingos above, bullet train below · B the giant cutter with two workers · vertical Reel cover.
usage: make_covers.py wide|tall"""
import os, sys
MODE = sys.argv[1]; os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); ST = os.path.join(EP, "..", ".."); sys.path[:0] = [ST, EP]
from thumbkit import *          # noqa
import mapkit as mk, numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFilter
A = os.path.join(EP, "assets")


def cover(path, w, h, z=1.0, fx=.5, fy=.5, rot=0, con=1.2, sat=1.3, bri=1.05):
    a = np.array(Image.open(path).convert("RGB")); ah, aw = a.shape[:2]; s = max(w / aw, h / ah) * z; M = cv2.getRotationMatrix2D((fx * aw, fy * ah), rot, s); M[0, 2] += w / 2 - fx * aw; M[1, 2] += h / 2 - fy * ah
    im = Image.fromarray(cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_AREA if s < .7 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)); im = im.filter(ImageFilter.UnsharpMask(3, 70, 2)); return grade(im, con, sat, bri).convert("RGBA")


def vign(img, k=170):
    w, h = img.size; y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)); img.alpha_composite(Image.fromarray(np.dstack([np.zeros((h, w, 3)), np.clip((r - .75) / .7, 0, 1) * k]).astype(np.uint8), "RGBA"))


def arrow(img, pts, w, col=(255, 30, 30)):
    """fat curved arrow with a white rim"""
    t = np.linspace(0, 1, 60)[:, None]; p0, p1, p2 = map(np.array, pts); c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * p2; d = c[-1] - c[-6]; an = math.atan2(d[1], d[0]); lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    lay = np.zeros((img.size[1], img.size[0], 4), np.uint8); L = w * 1.7; tip = c[-1] + np.array([math.cos(an), math.sin(an)]) * L * .9; head = np.array([tip] + [c[-1] + np.array([math.cos(an + s), math.sin(an + s)]) * L for s in (2.0, -2.0)]); P = lambda q: (np.array(q) * 16).round().astype(np.int32).reshape(-1, 1, 2)
    for grow, cc in ((18, (255, 255, 255, 255)), (0, col + (255,))):
        cv2.polylines(lay, [P(c)], False, cc, w + grow, cv2.LINE_AA, 4); cv2.fillPoly(lay, [P(head)], cc, cv2.LINE_AA, 4); grow and cv2.polylines(lay, [P(head)], True, cc, grow, cv2.LINE_AA, 4)
    lay = Image.fromarray(lay, "RGBA")
    sh = lay.getchannel("A").filter(ImageFilter.GaussianBlur(9)); img.paste(Image.new("RGBA", img.size, (0, 0, 0, 255)), (4, 8), sh.point(lambda v: int(v * .6))); img.alpha_composite(lay)


def badge(img, txt, x, y, size, bg, fg=(255, 255, 255), rot=0):
    f = mk.MONT(size, 900); w = f.getlength(txt) + size * .9; h = size * 1.45; s = Image.new("RGBA", (int(w) + 40, int(h) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(s); d.rounded_rectangle((20, 20, 20 + w, 20 + h), 16, fill=bg, outline=(255, 255, 255), width=6); d.text((20 + w / 2, 20 + h / 2), txt, font=f, anchor="mm", fill=fg); s = s.rotate(rot, Image.BICUBIC, expand=True); img.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))


def save(img, n): img.convert("RGB").save(os.path.join(HERE, n), quality=93)


from hookshot import Hook


def scene(W, H, water, bed, M, R, ph, z, pcx=.5):
    a = Hook(W, H, water, bed, M, R, ph, pcx).frame(z, .4)[..., ::-1].copy(); return grade(Image.fromarray(a), 1.12, 1.32, 1.22).convert("RGBA")


if MODE == "wide":
    W, H = 1280, 720; img = scene(W, H, 330, 378, (905, 662), 262, 960, 1.22); top = cover(A + "/flock.jpg", W, 330, 1.22, .47, .565, con=1.15, sat=1.7, bri=1.12); m = Image.new("L", (W, 330), 255); ImageDraw.Draw(m).rectangle((0, 326, W, 330), fill=0); img.paste(top, (0, 0), m); vign(img, 70); d = ImageDraw.Draw(img)
    text(d, (30, 396), "BULLET TRAIN", 74, WHT, 13); text(d, (30, 480), "SAMUNDAR", 96, YEL, 15); text(d, (30, 584), "ke NEECHE?!", 92, RED, 16); logo(img); save(img, "thumb_A.jpg")
    img = cover(A + "/matilda.jpg", W, H, 1.3, .2, .8, con=1.0, sat=1.0, bri=.5).filter(ImageFilter.GaussianBlur(26)); ph = cover(A + "/matilda.jpg", 1229, 921, 1.0, con=1.12, sat=1.25, bri=1.1); m = np.clip(np.arange(1229) / 230., 0, 1)[None].repeat(921, 0); img.paste(ph, (290, -52), Image.fromarray((m * 255).astype(np.uint8))); vign(img, 90); d = ImageDraw.Draw(img)
    text(d, (28, 60), "3,200", 186, YEL, 21); text(d, (28, 252), "TON!", 186, WHT, 21); badge(img, "SAMUNDAR ke NEECHE", 318, 520, 46, (0, 100, 200), rot=2); badge(img, "BULLET TRAIN TUNNEL", 318, 622, 44, (215, 20, 20), rot=2); arrow(img, ((1190, 480), (1200, 600), (1085, 640)), 24); logo(img); save(img, "thumb_B.jpg")
else:
    img = scene(1080, 1920, 910, 1000, (500, 1435), 400, 910, 1.24); vign(img, 80); d = ImageDraw.Draw(img)
    text(d, (540, 262), "BULLET TRAIN", 112, WHT, 16, "ma"); text(d, (540, 386), "SAMUNDAR ke NEECHE?!", 70, YEL, 13, "ma"); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 160)); save(img, "cover_vertical.jpg")
