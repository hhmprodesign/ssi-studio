"""Covers: police, CCTV and the hunt for a masked thief (3D people: blender_people.py, camera: blender_cctv.py --still).
A police officer watches a CCTV screen · B the CCTV beam catches the thief · vertical Reel cover. usage: make_covers.py wide|tall"""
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


save = lambda im, n: im.convert("RGB").save(os.path.join(HERE, n), quality=94)
if MODE == "wide":
    W, H = 1280, 720
    # A: police watching the CCTV screen
    img = Image.new("RGBA", (W, H), (6, 10, 22, 255)); sx, sy, sw, sh = 452, -30, 860, 590; scr = night(sw, sh, .95); th = cut("thief", 900, 1.12, 1.5); glow(scr, th, -60, -6, (90, 170, 255), 20, .55); a = np.array(scr.convert("RGB")).astype(np.float32); a[::4] *= .86; a = a * np.array([.92, 1.0, 1.10]) + 6; scr = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA"); lock(scr, 222, 116, 572, 468, 15); tag(scr, "CCTV", 26, 52, 40)
    halo = Image.new("L", (W, H), 0); ImageDraw.Draw(halo).rectangle((sx - 20, sy - 20, sx + sw + 20, sy + sh + 20), fill=255); img.paste(Image.new("RGBA", (W, H), (40, 110, 220, 255)), (0, 0), halo.filter(ImageFilter.GaussianBlur(60)).point(lambda v: int(v * .75))); d = ImageDraw.Draw(img); d.rounded_rectangle((sx - 16, sy - 16, sx + sw + 16, sy + sh + 16), 18, fill=(10, 12, 18)); img.paste(scr, (sx, sy)); d.rounded_rectangle((sx - 16, sy - 16, sx + sw + 16, sy + sh + 16), 18, outline=(70, 84, 110), width=5)
    po = cut("police", 960, 1.1, 1.35); glow(img, po, -205, -110, (90, 180, 255), 12, .8)
    sh_ = Image.new("L", (1, H), 0); [sh_.putpixel((0, y), int(max(0, (y - 500) / 220) ** .8 * 215)) for y in range(H)]; img.paste(Image.new("RGBA", (W, H), (3, 6, 18, 255)), (0, 0), sh_.resize((W, H))); d = ImageDraw.Draw(img); x = 1246 - textw("CHOR KAUN?", 128); text(d, (x, 556), "CHOR ", 128, WHT, 17); text(d, (x + textw("CHOR ", 128), 556), "KAUN?", 128, YEL, 17); cam = cut("cctv", 520, 1.1, 1.3).crop((60, 150, 420, 400)); logo(img); save(img, "thumb_A.jpg")
    # B: the camera catches the thief
    img = night(W, H, .75); yy, xx = np.mgrid[0:H, 0:W]; gl = np.clip(1 - np.hypot((xx - 920) / 520, (yy - 330) / 420), 0, 1) * 120; img.paste(Image.new("RGBA", (W, H), (190, 20, 24, 255)), (0, 0), Image.fromarray(gl.astype(np.uint8))); cm = cut("cctv", 1330, 1.12, 1.25); ox, oy = -330, -440; lx, ly = ox + int(.665 * 1330) , oy + int(.505 * 1330)
    beam(img, lx, ly, [(745, 60), (1130, 60), (1130, 560), (745, 560)], k=170); th = cut("thief", 1010, 1.12, 1.55); glow(img, th, 402, -98, (255, 70, 60), 16, .75); lock(img, 728, 30, 1120, 430, 17); glow(img, cm, ox, oy, (120, 190, 255), 12, .5)
    sh_ = Image.new("L", (1, H), 0); [sh_.putpixel((0, y), int(max(0, (y - 470) / 250) ** .8 * 205)) for y in range(H)]; img.paste(Image.new("RGBA", (W, H), (3, 6, 18, 255)), (0, 0), sh_.resize((W, H))); d = ImageDraw.Draw(img); text(d, (40, 530), "AI THANA!", 138, YEL, 18); logo(img); save(img, "thumb_B.jpg")
else:
    W, H = 1080, 1920; img = night(W, H, .7); yy, xx = np.mgrid[0:H, 0:W]; gl = np.clip(1 - np.hypot((xx - 600) / 620, (yy - 960) / 640), 0, 1) * 130; img.paste(Image.new("RGBA", (W, H), (190, 20, 24, 255)), (0, 0), Image.fromarray(gl.astype(np.uint8))); s = 1080; ox, oy = -300, -80; lx, ly = ox + int(.665 * s), oy + int(.505 * s)
    beam(img, lx, ly, [(420, 1230), (420, 620), (1060, 560), (1060, 1230)], k=170); th = cut("thief", 1450, 1.12, 1.5); glow(img, th, 0, 400, (255, 70, 60), 20, .75); lock(img, 455, 590, 1025, 1160, 20); glow(img, cut("cctv", s, 1.12, 1.25), ox, oy, (120, 190, 255), 12, .5); glow(img, cut("police", 1180, 1.1, 1.35), -330, 800, (90, 180, 255), 14, .8)
    sh_ = Image.new("L", (1, H), 0); [sh_.putpixel((0, y), int(min(1, max(0, (y - 1400) / 400)) * 255)) for y in range(H)]; img.paste(Image.new("RGBA", (W, H), (3, 6, 18, 255)), (0, 0), sh_.resize((W, H))); d = ImageDraw.Draw(img); text(d, (540, 1470), "CHOR KAUN?", 142, YEL, 20, "ma"); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 110)); save(img, "cover_vertical.jpg")
