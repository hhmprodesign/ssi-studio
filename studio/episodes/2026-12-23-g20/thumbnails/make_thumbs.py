"""A/B thumbnails + Instagram cover. A = 3D globe with the members standing out · B = PIB photo of the Miami table.
Run after a local build (uses the globe cache in out/cache)."""
import os, sys
os.environ.setdefault("STUDIO_ASPECT", "16:9")
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.join(HERE, "..")
sys.path[:0] = [os.path.join(EP, "..", ".."), EP]
import thumbkit as tk
from thumbkit import *          # noqa
import cv2, numpy as np
import scenes as S
S.EP_DIR = EP
import story as G


def globe(w, h, v):
    o = G.globe().render(v, G.members(1, 1, h=.055), w, h, ss=3)
    bg = cv2.resize(G.space(), (w, h)) if w > h else cv2.resize(G.space()[:, :608], (w, h))
    ia = 255 - o[..., 3]
    return Image.fromarray(cv2.add(cv2.multiply(bg, cv2.merge([ia] * 3), scale=1 / 255), o[..., :3])).convert("RGBA")


# A — globe
img = globe(1280, 720, dict(lon=66, lat=18, dist=2.35, tilt=0, c=0, cx=.72, cy=.53, f=1.25))
shade(img, "left", 640, 170); d = ImageDraw.Draw(img)
text(d, (44, 70), "NAAM", 84, WHT, 10); text(d, (40, 150), "G20", 200, YEL, 16)
text(d, (44, 400), "MEMBERS", 84, WHT, 10); text(d, (40, 480), "21?!", 190, ORA, 16)
logo(img); img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B — real photo (faces stay clear: text only over the table / nameplates)
img = grade(cover(Image.open(os.path.join(EP, "assets", "pib_leaders.jpg")), box=(0, 0, 2200, 1237)), 1.15, 1.08, 1.0).convert("RGBA")
shade(img, "bottom", 420, 250); d = ImageDraw.Draw(img)
text(d, (40, 415), "G20 = 20 DESH?", 100, WHT, 12); text(d, (40, 545), "GALAT!", 140, YEL, 14)
stamp(img, "21 MEMBERS", 960, 602, 62, RED, -4)
tag(img, "Photo: PIB · Miami, Dec 2026", "rd")
import mapkit as mk
lg = mk.logo_small(); img.alpha_composite(lg, (24, 20))
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)

# Instagram cover
img = globe(1080, 1920, dict(lon=66, lat=16, dist=2.6, tilt=0, c=0, cx=.5, cy=.56, f=1.25)); d = ImageDraw.Draw(img)
text(d, (540, 380), "NAAM: G20", 128, YEL, 14, "ma"); text(d, (540, 1420), "MEMBERS: 21?!", 112, ORA, 14, "ma")
img.convert("RGB").save(os.path.join(HERE, "cover_instagram.jpg"), quality=92)
