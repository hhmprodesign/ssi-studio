"""Covers from the 3D shots. tall + B: shield stops the missile, A: the chakra. usage: make_covers.py wide|tall"""
import os, sys
MODE = sys.argv[1]; os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); sys.path[:0] = [os.path.join(EP, "..", ".."), EP]
from thumbkit import *          # noqa
import cv2, numpy as np, mapkit as mk
from PIL import Image, ImageDraw
RED = (235, 40, 34)


def pic(name, w, h, fx, fy, z=1.0, sat=1.2, lift=.82, dark=(0, 0)):
    """photo cropped to w x h around (fx, fy), shadows opened, colour up, soft dark band at the top / bottom"""
    a = cv2.imread(f"{EP}/assets/{name}.jpg"); H, W = a.shape[:2]; s = max(w / W, h / H) * z; a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); H, W = a.shape[:2]
    x, y = int(np.clip(fx * W - w / 2, 0, W - w)), int(np.clip(fy * H - h / 2, 0, H - h)); a = a[y:y + h, x:x + w]; v = np.arange(256) / 255; a = cv2.LUT(a, np.clip(v ** lift * 260, 0, 255).astype(np.uint8)); hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255); a = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    a = cv2.addWeighted(a, 1.3, cv2.GaussianBlur(a, (0, 0), 2), -.3, 0).astype(np.float32); yy = np.linspace(0, 1, h)[:, None, None]; a *= 1 - .62 * np.clip(1 - yy / max(dark[0], 1e-6), 0, 1) if dark[0] else 1; a *= 1 - .7 * np.clip(1 - (1 - yy) / max(dark[1], 1e-6), 0, 1) if dark[1] else 1; return Image.fromarray(a.astype(np.uint8)).convert("RGBA")


def tag(img, t, x, y, size, mid=False):
    d = ImageDraw.Draw(img); f = mk.MONT(size, 900); w = f.getlength(t) + size * .8; x = x - w / 2 if mid else x; d.rounded_rectangle((x, y, x + w, y + size * 1.45), int(size * .3), fill=RED); d.text((x + size * .4, y + size * .72), t, font=f, fill=(255, 255, 255), anchor="lm")


save = lambda im, n: im.convert("RGB").save(os.path.join(HERE, n), quality=94)
if MODE == "tall":
    img = pic("cover_t", 1080, 1920, .5, .5, 1.0, 1.35, .78, (.30, .20)); d = ImageDraw.Draw(img); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 110)); text(d, (540, 235), "INDIA KA", 130, WHT, 22, "ma"); text(d, (540, 385), "MISSILE KAVACH", 102, YEL, 20, "ma"); text(d, (540, 1330), "SUDARSHAN", 136, WHT, 24, "ma"); text(d, (540, 1490), "CHAKRA", 160, YEL, 26, "ma"); save(img, "cover_vertical.jpg")
else:
    img = pic("cover_c", 1280, 720, .5, .5, 1.0, 1.4, .80, (0, 0)); d = ImageDraw.Draw(img); text(d, (40, 150), "YE CHAKRA", 104, WHT, 18); text(d, (40, 280), "MISSILE", 138, YEL, 22); text(d, (40, 440), "ROKEGA?", 124, WHT, 20); logo(img); save(img, "thumb_A.jpg")
    img = pic("cover_w", 1280, 720, .5, .5, 1.0, 1.4, .78, (.0, .35)); d = ImageDraw.Draw(img); text(d, (640, 500), "INDIA KA MISSILE KAVACH", 84, YEL, 18, "ma"); tag(img, "MISSION SUDARSHAN CHAKRA", 640, 612, 46, True); logo(img); save(img, "thumb_B.jpg")
