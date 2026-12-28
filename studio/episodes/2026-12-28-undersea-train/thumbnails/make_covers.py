"""Covers: A the flamingo against the train · B the train bursting out under the sea · vertical Reel cover.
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


from hookshot import noise
import drone as DR


CLEAN = dict(con=1.06, sat=1.14, bri=1.10)


def layers(W, H, water, bed, tun, sun, view, ph=0):
    """birds · a real sea · a strip of ground · the full-width tunnel with the train. view = (vx, vy, z, roll) inside the tunnel picture"""
    f = np.zeros((H, W, 3), np.uint8); vx, vy, z, ro = view; f[tun - 30:] = DR.Drone(W, H - tun + 30).world(.35, vx, vy, 60.0, z, ro); a = f.astype(np.float32); Y = np.arange(H)[:, None].astype(np.float32)
    dk = np.clip(1 - np.exp(-(Y - tun) / 60), .25, 1) * (Y > tun) + (Y <= tun); a *= dk[..., None]
    so = cv2.rotate(cv2.imread(A + "/soil.jpg"), cv2.ROTATE_90_CLOCKWISE); so = cv2.resize(so, (W, int(so.shape[0] * W / so.shape[1])), interpolation=cv2.INTER_AREA)[(620 if W > H else 0):][:H].astype(np.float32); so = np.pad(so, ((0, max(0, H - so.shape[0])), (0, 0), (0, 0)), mode="reflect"); so = so / so.mean() * np.array([28, 42, 62.])
    e1 = bed + (noise(W, 4, 6, 12)[2] - .5) * 40; e2 = tun + (noise(W, 4, 5, 31)[2] - .5) * 26; m = np.clip((e2[None] - Y) / 2 + .5, 0, 1)[..., None]; a = a * (1 - m) + so * m
    sea = cv2.imread(A + "/sea.jpg"); c = sea[int(sun[0] * sea.shape[0]):int(sun[1] * sea.shape[0])]; h = bed + 40 - water; s = max(W / c.shape[1], h / c.shape[0]); c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); x = (c.shape[1] - W) // 2; c = c[:h, x:x + W].astype(np.float32); m = np.clip((e1[None] - Y[water:water + h]) / 2 + .5, 0, 1)[..., None]; a[water:water + h] = c * m + a[water:water + h] * (1 - m)
    if water:
        b = cv2.imread(A + "/flamingos.jpg"); k = max(W / b.shape[1], ph / b.shape[0]); b = cv2.resize(b, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); x = (b.shape[1] - W) // 2; a[:water] = b[b.shape[0] - water:, x:x + W]; ln = np.exp(-((Y - water) / 4) ** 2)[..., None] * .8; a = a * (1 - ln) + np.array([248, 240, 222.]) * ln
    return grade(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)[..., ::-1].copy()), con=1.06, sat=1.14, bri=1.08).convert("RGBA")


if MODE == "wide":
    W, H = 1280, 720
    img = layers(W, H, 0, 178, 212, (.12, .46), (330, 92, 1.22, 0)); d = ImageDraw.Draw(img); vign(img, 50)
    text(d, (34, 36), "SAMUNDAR", 84, WHT, 13); text(d, (34 + textw("SAMUNDAR ", 84), 36), "ke NEECHE!", 84, YEL, 13); logo(img); save(img, "thumb_B.jpg")
    c = DR.Drone(1920, 1080).world(.35, 330, 150, 60.0, 1.72, 3)[..., ::-1]; c = cv2.resize(c, (W, H), interpolation=cv2.INTER_AREA); img = Image.new("RGBA", (W, H)); r = grade(Image.fromarray(c), **CLEAN).convert("RGBA"); img.paste(r, (230, 0)); left = cover(A + "/flamingos.jpg", 620, H, 1.50, .40, .73, con=1.03, sat=1.2, bri=.98)
    left = left.transpose(Image.FLIP_LEFT_RIGHT); m = Image.new("L", (620, H), 0); ImageDraw.Draw(m).polygon(((0, 0), (610, 0), (470, H), (0, H)), fill=255); img.paste(left, (0, 0), m); d = ImageDraw.Draw(img); d.line(((612, -10), (468, H + 10)), fill=(255, 255, 255), width=12)
    vign(img, 60); text(d, (34, 580), "BRIDGE", 108, WHT, 16); text(d, (505, 580), "KYUN NAHI?", 108, YEL, 16); logo(img); save(img, "thumb_A.jpg")
else:
    img = layers(1080, 1920, 640, 1040, 1100, (.04, .36), (40, 120, 1.50, 7), 900); vign(img, 50); d = ImageDraw.Draw(img)
    text(d, (540, 700), "BRIDGE", 170, WHT, 20, "ma"); text(d, (540, 872), "KYUN NAHI?", 124, YEL, 18, "ma"); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 110)); save(img, "cover_vertical.jpg")
