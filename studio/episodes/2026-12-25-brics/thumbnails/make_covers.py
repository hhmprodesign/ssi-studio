"""Covers for BRICS explained — the dollar question + the real New Delhi summit.  python make_covers.py  (runs both aspects)
Photos: PIB, unedited apart from crop / colour. Faces stay clear of text, note pieces and flags."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.join(HERE, "..")
if len(sys.argv) < 2:
    for a in ("9:16", "16:9"):
        subprocess.run([sys.executable, __file__, a], check=True, env=dict(os.environ, STUDIO_ASPECT=a))
    sys.exit()
sys.path[:0] = [os.path.join(EP, "..", ".."), EP]
from thumbkit import *          # noqa
import mapkit as mk
import scenes as S
S.EP_DIR = EP
import story as G
from PIL import Image, ImageDraw
A = os.path.join(EP, "assets"); NAVY_ = (8, 20, 56)
FL = [d[3] for d in G.M11.values()]


def ph(name, box, size):
    return grade(Image.open(os.path.join(A, name)).convert("RGB").crop(box).resize(size, Image.LANCZOS), 1.12, 1.08, 1.03)


def fade(img, y0, y1):
    m = Image.new("L", (1, img.height)); m.putdata([int(255 * min(1, max(0, (y - y0) / (y1 - y0)))) for y in range(img.height)])
    img.paste(Image.new("RGBA", img.size, NAVY_ + (255,)), (0, 0), m.resize(img.size))


def row(img, fs, cx, y, w, gx):
    for j, c in enumerate(fs):
        f = G.flag_tile(c, w); img.alpha_composite(f, (int(cx + (j - (len(fs) - 1) / 2) * gx - f.width / 2), int(y - f.height / 2)))


if sys.argv[1] == "9:16":                                   # Reel / Short cover; 3:4 grid crop = y 240–1680
    img = Image.new("RGBA", (1080, 1920), NAVY_ + (255,)); img.paste(ph("pib_leaders.jpg", (560, 0, 1651, 1151), (1080, 1139)), (0, 0))
    fade(img, 900, 1090); G.note(img, 540, 1165, .30, .80, -.22, .12, (255, 70, 50))
    img.alpha_composite(mk.logo_small(), (56, 270)); d = ImageDraw.Draw(img)
    text(d, (540, 1335), "BRICS vs DOLLAR", 108, YEL, 15, "ma"); text(d, (540, 1462), "SACH KYA HAI?", 116, WHT, 15, "ma"); row(img, FL[:6], 540, 1660, 118, 150); row(img, FL[6:], 540, 1760, 118, 150)
    img.convert("RGB").save(os.path.join(HERE, "cover_vertical.jpg"), quality=93)
else:
    img = ph("pib_leaders.jpg", (570, 352, 1990, 1151), (1920, 1080)).convert("RGBA"); fade(img, 690, 830); d = ImageDraw.Draw(img)
    text(d, (960, 770), "DOLLAR KHATAM HOGA?", 134, YEL, 20, "ma"); row(img, FL, 960, 1000, 128, 166)
    img.resize((1280, 720), Image.LANCZOS).convert("RGB").save(os.path.join(HERE, "youtube_A.jpg"), quality=93)
    img = ph("pib_pm_logo.jpg", (0, 0, 2200, 1237), (1920, 1080)).convert("RGBA"); G.note(img, 1290, 560, 0, .92, -.25, .1, (60, 230, 130)); d = ImageDraw.Draw(img)
    text(d, (1250, 790), "BRICS vs DOLLAR", 118, YEL, 18, "ma"); text(d, (1250, 930), "SACH KYA HAI?", 96, WHT, 16, "ma")
    img.resize((1280, 720), Image.LANCZOS).convert("RGB").save(os.path.join(HERE, "youtube_B.jpg"), quality=93)
