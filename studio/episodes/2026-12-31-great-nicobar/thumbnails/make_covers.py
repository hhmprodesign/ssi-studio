"""Covers. tall + B: 3D island / Indira Point lighthouse (Rama Narayanan H), A: distance map. usage: make_covers.py wide|tall"""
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
    img = pic("cover_island", 1080, 1920, .5, .5, 1.12, 1.25, .84, (.40, .22)); d = ImageDraw.Draw(img); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 110)); tag(img, "UPSC NE POOCHA!", 540, 262, 62, True); text(d, (540, 380), "SABSE PAAS", 130, WHT, 20, "ma"); text(d, (540, 530), "KAUN?", 220, YEL, 28, "ma"); text(d, (540, 1500), "GREAT NICOBAR", 92, WHT, 16, "ma"); save(img, "cover_vertical.jpg")
else:
    import build, scenes as S
    sc = build.load(EP + "/script.py", "script"); S.EP_DIR = EP; S.CUT = S.Cut(EP, sc, "long", EP + "/out/long"); st = build.load(EP + "/story.py", "story"); S.STORY = st; S.setup_map(EP + "/out"); S.plan_scenes(st)
    W, H = 1920, 1080; m = Image.new("RGB", (W, H)); v = st.V2(87.6, 9.35, 22, 11.6, 82); scr, cam, lv = st.mapv(m, 40, [(0, v), (90, v)]); a = np.asarray(m).astype(np.float32); a = np.clip((a / 255) ** .72 * 275, 0, 255).astype(np.uint8); m = Image.fromarray(a)
    P = lambda p: st.at(scr, *p); st.stroke(m, [P(st.CHN), P(st.GN)], (255, 255, 255), 30); st.stroke(m, [P(st.CHN), P(st.GN)], RED, 18, 1, False); st.stroke(m, [P(st.GN), P(st.SUM)], (255, 255, 255), 34); st.stroke(m, [P(st.GN), P(st.SUM)], (40, 215, 110), 22, 1, False)
    d = ImageDraw.Draw(m)
    for p, c in ((st.GN, YEL), (st.CHN, (255, 255, 255)), (st.SUM, (40, 215, 110))): x, y = P(p); d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=c, outline=(10, 20, 50), width=7)
    img = m.convert("RGBA").resize((1280, 720), Image.LANCZOS); d = ImageDraw.Draw(img); q = lambda p: tuple(k * 2 / 3 for k in P(p)); print(q(st.CHN), q(st.GN), q(st.SUM)); tag(img, "UPSC NE POOCHA!", 40, 34, 46)
    text(d, (470, 140), "CHENNAI 1,600 KM", 70, WHT, 13); x, y = q(st.GN); text(d, (x - 50, y - 6), "GREAT NICOBAR", 46, YEL, 10, "ra"); text(d, (150, 612), "INDONESIA", 84, WHT, 14); text(d, (690, 594), "200 KM!", 106, (60, 235, 125), 17); logo(img); save(img, "thumb_A.jpg")
    img = pic("light", 1280, 720, .385, .555, 1.75, 1.25, .85, (.3, 0)); d = ImageDraw.Draw(img); tag(img, "INDIRA POINT", 40, 36, 50); text(d, (40, 170), "4 METRE", 138, YEL, 19); text(d, (40, 320), "DHANSA!", 138, WHT, 19)
    ax, ay = 1130, 230
    for g, c in ((12, (255, 255, 255)), (0, RED)): d.polygon([(ax - 26 - g, ay - g), (ax + 26 + g, ay - g), (ax + 26 + g, ay + 190 - g), (ax + 74 + g * 2, ay + 190 - g), (ax, ay + 280 + g * 1.4), (ax - 74 - g * 2, ay + 190 - g), (ax - 26 - g, ay + 190 - g)], fill=c)
    logo(img); save(img, "thumb_B.jpg")
