"""Covers v2 (real photos + Cycles stills): A the stranded buoy with a red arrow · B one beach, three secrets · vertical Reel cover.
usage: make_covers.py wide|tall BUOY_STILL.png [BUOY_AFLOAT.png]"""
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


if MODE == "wide":
    W, H = 1280, 720; img = cover(sys.argv[2], W, H, 1.0, con=1.12, sat=1.35, bri=1.22); vign(img, 110); d = ImageDraw.Draw(img)
    text(d, (36, 60), "SAMUNDAR", 122, WHT, 18); text(d, (36, 200), "KAHAN", 150, YEL, 19); text(d, (36, 362), "GAYA?", 170, RED, 21); arrow(img, ((560, 640), (690, 610), (735, 470)), 36); badge(img, "5 KM DOOR!", 290, 640, 66, (215, 20, 20), rot=2); logo(img); save(img, "thumb_A.jpg")
    img = Image.new("RGBA", (W, H)); h = 545
    for p, x, w, kw in ((sys.argv[2], 0, 470, dict(z=1.0, fx=.775, fy=.5, bri=1.22)), ("crab", 385, 520, dict(z=1.0, fx=.5, fy=.42, con=1.15, sat=1.35, bri=1.15)), (A + "/agni.jpg", 815, 465, dict(z=1.12, fx=.485, fy=.47, bri=1.1))):
        if p == "crab":
            p = "/tmp/crab_rot.png"; Image.open(A + "/crab_under.jpg").rotate(90, expand=True).save(p)
        im = cover(p, w, h, **kw); m = Image.new("L", (w, h)); k = 80 * h / 720; ImageDraw.Draw(m).polygon(((0 if x == 0 else k, 0), (w, 0), (w - (0 if x > 800 else k), h), (0, h)), fill=255); img.paste(im, (x, 0), m)
    d = ImageDraw.Draw(img); [d.line(((a, -5), (a - 62, h + 5)), fill=(255, 255, 255), width=14) for a in (452, 883)]; d.rectangle((0, h, W, H), fill=(10, 12, 36, 255)); d.rectangle((0, h, W, h + 9), fill=YEL)
    text(d, (640, 566), "1 BEACH, 3 RAAZ!", 124, YEL, 14, "ma"); badge(img, "PAANI GAAYAB", 205, 492, 40, (0, 110, 200)); badge(img, "NEELA KHOON", 640, 492, 44, (30, 40, 200)); badge(img, "MISSILES", 1060, 492, 44, (215, 20, 20)); logo(img); save(img, "thumb_B.jpg")
else:
    img = cover(sys.argv[2], 1080, 1920, 1.0, con=1.12, sat=1.35, bri=1.2); vign(img, 90); d = ImageDraw.Draw(img)
    text(d, (540, 300), "SAMUNDAR", 156, WHT, 20, "ma"); text(d, (540, 478), "KAHAN GAYA?", 124, YEL, 18, "ma"); badge(img, "UPSC 2017 KA SAWAAL", 540, 1560, 64, (215, 20, 20), rot=-3); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 190)); save(img, "cover_vertical.jpg")
