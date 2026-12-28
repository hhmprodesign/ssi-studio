"""Covers: A the head marked CHOR · B a wall of cameras staring at you · vertical Reel cover (head inside the CCTV lens). usage: make_covers.py wide|tall   (needs HEAD_DIR)"""
import os, sys
MODE = sys.argv[1]; os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); ST = os.path.join(EP, "..", ".."); sys.path[:0] = [ST, EP]
from thumbkit import *          # noqa
import cv2, numpy as np
import build, scenes as S, mapkit as mk
sc = build.load(EP + "/script.py", "script"); S.EP_DIR = EP; S.CUT = S.Cut(EP, sc, "long" if MODE == "wide" else "short", EP + "/out/" + ("long" if MODE == "wide" else "short")); st = build.load(EP + "/story.py", "story")
RED = (255, 58, 48); save = lambda im, n: im.convert("RGB").save(os.path.join(HERE, n), quality=93); up = lambda a, k=1.12, b=4: cv2.convertScaleAbs(a, alpha=k, beta=b)
if MODE == "wide":
    W, H = 1280, 720; X, Y, s = 1385, 600, 1.08; a = cv2.convertScaleAbs(st._studio(), alpha=1.5, beta=6); xx = np.linspace(0, 1, 1920)[None, :, None]; gl = np.array([255, 30, 24.]) * np.clip(1 - abs(xx - .45) * 2.2, 0, 1) * .55 + np.array([24, 70, 255.]) * np.clip(xx * 1.9 - .95, 0, 1) * .8; a = cv2.add(a, np.broadcast_to(gl, a.shape).astype(np.uint8)); a = st.put_head(a, -8, X, Y, s, key=.75, rim=1.2, red=1.5, blue=1.6)
    im = Image.fromarray(a).convert("RGBA"); st.box(im, X - 325, Y - 450, X + 325, Y + 380, RED, 1, 20); im = im.resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im); text(d, (44, 150), "AI ne kaha:", 84, WHT, 13); text(d, (42, 256), "CHOR?!", 148, YEL, 18); d.rounded_rectangle((48, 490, 48 + 520, 582), 20, fill=RED); text(d, (72, 500), "MATCH: 98%", 66, WHT, 0); logo(im); save(im, "thumb_A.jpg")
    d_, n = st.NF["cams_wide"]; a = up(st.vframe("cams_wide", (n - 1) / 30), 1.18, 6); im = Image.fromarray(a).convert("RGBA").resize((W, H), Image.LANCZOS); im.alpha_composite(S.shade_band(False, 700, 235).resize((W, 420))  , (0, 300)); d = ImageDraw.Draw(im); text(d, (W / 2, 520), "AI THANA!", 160, YEL, 20, "ma"); logo(im); save(im, "thumb_B.jpg")
else:
    n = 33; lx, ly, lr = st.LENS[n]; v = st.vframe("cctv_tall", n / 30); bg = cv2.convertScaleAbs(st._studio(), alpha=1.7, beta=10); bg = st.put_head(bg, -6, lx, ly + 70, 1.62 * lr / 1000, key=1.1, rim=1.4, wire=.35, wcol=RED); m = np.zeros(v.shape[:2], np.uint8); cv2.circle(m, (int(lx), int(ly)), int(lr * .96), 255, -1, cv2.LINE_AA); m = cv2.merge([cv2.GaussianBlur(m, (0, 0), 9)] * 3); a = cv2.add(cv2.multiply(v, 255 - m, scale=1 / 255), cv2.multiply(bg, m, scale=1 / 255)); a = cv2.add(a, cv2.convertScaleAbs(cv2.multiply(v, m, scale=1 / 255), alpha=.5)); im = Image.fromarray(up(a, 1.08, 2)).convert("RGBA")
    im.alpha_composite(S.shade_band(True, 640, 190)); d = ImageDraw.Draw(im); text(d, (540, 330), "AI ne kaha:", 96, WHT, 14, "ma"); text(d, (540, 440), "CHOR?!", 220, YEL, 24, "ma"); lg = mk.logo_small(); im.alpha_composite(lg, (540 - lg.width // 2, 110)); save(im, "cover_vertical.jpg")
