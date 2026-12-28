"""Covers. A and the Reel cover: from an AI-generated scene (assets/people/ai_scene.jpg, nobody real). B: the 3D handcuffs. usage: make_covers.py wide|tall"""
import os, sys
MODE = sys.argv[1]; os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); sys.path[:0] = [os.path.join(EP, "..", ".."), EP]
from thumbkit import *          # noqa
import cv2, numpy as np, mapkit as mk
from PIL import Image, ImageDraw
RED = (255, 48, 40); A = cv2.imread(EP + "/assets/people/ai_scene.jpg")[..., ::-1]


def lift(a, k=1.0):
    """open the shadows a little so it reads on a phone"""
    v = np.arange(256) / 255.0; a = cv2.LUT(a, np.clip((v ** .80) * 262, 0, 255).astype(np.uint8)); b = cv2.GaussianBlur(a, (0, 0), 2); return cv2.addWeighted(a, 1.35, b, -.35, 0)


def warp(w, h, s, dx, dy, border=cv2.BORDER_REPLICATE): return lift(cv2.warpAffine(A, np.float32([[s, 0, dx], [0, s, dy]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=border))


def lock(img, x0, y0, x1, y1, w):
    d = ImageDraw.Draw(img); L = min(x1 - x0, y1 - y0) * .24
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)): d.line(((x, y + sy * L), (x, y), (x + sx * L, y)), fill=RED, width=w, joint="curve")


def tag(img, t, x, y, size):
    d = ImageDraw.Draw(img); f = mk.MONT(size, 900); tw = f.getlength(t); x -= (tw + size * .8) / 2; d.rounded_rectangle((x, y, x + tw + size * .8, y + size * 1.45), int(size * .3), fill=RED); d.text((x + size * .4, y + size * .72), t, font=f, fill=(255, 255, 255), anchor="lm")


save = lambda im, n: im.convert("RGB").save(os.path.join(HERE, n), quality=95)
if MODE == "tall":
    s = 1080 / A.shape[1]; img = Image.fromarray(warp(1080, 1920, s, 0, 0)).convert("RGBA"); lock(img, 305, 490, 715, 960, 18); tag(img, "MATCH?", 250, 985, 50); d = ImageDraw.Draw(img)
    text(d, (735, 262), "India ka pehla", 56, WHT, 11, "ma"); text(d, (735, 328), "AI THANA!", 108, (90, 215, 255), 17, "ma"); text(d, (540, 1478), "CHOR KAUN?", 138, YEL, 22, "ma"); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 110)); save(img, "cover_vertical.jpg")
else:
    W, H = 1280, 720; s = .80; dx, dy = 527, 8; a = warp(W, H, s, dx, dy); m = np.clip((np.arange(W) - dx + 2) / 60, 0, 1)[None, :, None]; L = cv2.GaussianBlur(cv2.resize(A[300:900, 80:700], (W, H)), (0, 0), 60).astype(np.float32) * .75; a = (a * m + L * (1 - m)).astype(np.uint8); img = Image.fromarray(a).convert("RGBA")
    # the officer from the same picture, moved next to the thief so that he is seen in the wide format too
    o = cv2.imread(EP + "/assets/people/ai_officer.png", -1); k = .60; ox, oy = 474 - int(448 * k), 440 - int(893 * k); o = np.dstack([lift(o[..., 2::-1].copy()), o[..., 3]]); o = cv2.warpAffine(o, np.float32([[k, 0, ox], [0, k, oy]]), (W, H), flags=cv2.INTER_AREA); sh = cv2.GaussianBlur(o[..., 3], (0, 0), 16); img.paste(Image.new("RGBA", (W, H), (0, 0, 0, 255)), (0, 0), Image.fromarray(cv2.convertScaleAbs(sh, alpha=.55))); img.alpha_composite(Image.fromarray(o, "RGBA"))
    lock(img, 756, 346, 1016, 662, 14); d = ImageDraw.Draw(img); text(d, (42, 42), "India ka pehla", 50, WHT, 10); text(d, (40, 100), "AI THANA!", 86, (90, 215, 255), 14); text(d, (40, 282), "CHOR", 116, WHT, 17); text(d, (40, 404), "KAUN?", 116, YEL, 18); logo(img); save(img, "thumb_A.jpg")
    # B: the wrong man
    im = Image.open(EP + "/assets/people/cuffs.jpg").resize((1500, 844), Image.LANCZOS); im = grade(im, 1.12, 1.25, 1.18); img = Image.new("RGBA", (W, H)); img.paste(im, (-110, -30)); top = Image.new("L", (1, H), 0); [top.putpixel((0, y), int(max(0, 1 - y / 330) * 200)) for y in range(H)]; img.paste(Image.new("RGBA", (W, H), (3, 6, 18, 255)), (0, 0), top.resize((W, H)))
    d = ImageDraw.Draw(img); text(d, (44, 40), "GALAT", 132, WHT, 18); text(d, (44, 178), "AADMI?!", 132, YEL, 18); x = 1240 - textw("AI THANA!", 96); text(d, (x, 590), "AI THANA!", 96, (90, 215, 255), 15); logo(img); save(img, "thumb_B.jpg")
