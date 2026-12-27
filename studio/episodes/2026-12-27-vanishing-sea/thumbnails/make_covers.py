"""Covers: stranded boat (A), sea vs sand split (B), vertical Reel cover (never shows the answer)."""
import os, sys
MODE = sys.argv[1]                                     # wide | tall
os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); ST = os.path.join(EP, "..", "..")
sys.path[:0] = [ST, EP]
from thumbkit import *          # noqa
import scenes as S, mapkit as mk, sea3d as D
import build
S.EP_DIR = EP; S.CUT = S.Cut(EP, build.load(os.path.join(EP, "script.py"), "script"), "long" if MODE == "wide" else "short", "/tmp/cov")
import story as G
S.STORY = G
import numpy as np
from PIL import Image, ImageDraw


def shot(w, h, pos, tgt, fov, cx, cy, L, objs, **kw):
    a = G.sea().beach(D.look(pos, tgt, w, h, fov, cx, cy, 0), w, h, level=L, slope=G.SL, t=2.6, wet=kw.pop("wet", 1.6), objs=objs, spp=3, **kw); return grade(Image.fromarray(a), 1.12, 1.18, 1.04).convert("RGBA")


def save(img, n):
    img.convert("RGB").save(os.path.join(HERE, n), quality=93)


if MODE == "wide":
    W_, H_ = 1280, 720
    img = shot(W_, H_, (4.6, 3.2, 2.5), (0, 15, .9), 54, .80, .60, -7, [G.boat_at(3, -7)]); shade(img, "left", 760, 215); d = ImageDraw.Draw(img)
    text(d, (40, 150), "SAMUNDAR", 104, YEL, 14); text(d, (40, 272), "ROZ", 104, WHT, 14); text(d, (40, 394), "GAAYAB?!", 116, RED, 16); logo(img); save(img, "thumb_A.jpg")
    a, b = [shot(W_, H_, (5, 2.0, 3.0), (0, 15.5, 1.2), 50, .5, .60, L, [G.boat_at(.9, L)]) for L in (1.5, -7)]
    m = Image.new("L", (W_, H_), 0); ImageDraw.Draw(m).polygon(((0, 0), (690, 0), (590, H_), (0, H_)), fill=255); img = b.copy(); img.paste(a, (0, 0), m); shade(img, "top", 260, 170) if "top" in shade.__code__.co_consts else None
    d = ImageDraw.Draw(img); d.line((690, -5, 590, H_ + 5), fill=(255, 255, 255), width=14)
    text(d, (330, 130), "6 AM", 120, WHT, 15, "ma"); text(d, (960, 130), "12 PM", 120, YEL, 15, "ma"); text(d, (640, 565), "SAME BEACH!", 118, WHT, 16, "ma"); logo(img); save(img, "thumb_B.jpg")
else:
    img = shot(1080, 1920, (5, 2.6, 2.9), (0, 15.5, 1.2), 56, .5, .60, -7, [G.boat_at(3, -7)]); img.alpha_composite(S.shade_band(True, 1000, 200)); d = ImageDraw.Draw(img); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 262))
    text(d, (540, 400), "SAMUNDAR", 140, YEL, 16, "ma"); text(d, (540, 556), "ROZ GAAYAB?!", 118, WHT, 16, "ma"); text(d, (540, 1420), "YE JAGAH KAUNSI HAI?", 70, YEL, 12, "ma"); save(img, "cover_vertical.jpg")
