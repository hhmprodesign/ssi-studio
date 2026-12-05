"""Instagram Reel cover, map version (1080×1920): India map with the three Mountain Railways sites, as in the video.
cover_map_bg.jpg = a vertical frame of story scene 2 rendered with build.py (title/pill removed, labels below dots)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
from PIL import Image, ImageDraw
import thumbkit as K

W, H = 1080, 1920
im = Image.open(os.path.join(HERE, "cover_map_bg.jpg")).convert("RGBA")
sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d0 = ImageDraw.Draw(sh)
for y in range(1540, H):
    d0.line([(0, y), (W, y)], fill=(6, 14, 40, int(230 * min(1, (y - 1540) / 120))))
im.alpha_composite(sh)
d = ImageDraw.Draw(im)
K.text(d, (W / 2, 268), "PAHAD PAR TRAIN", 90, K.WHT, 12, "ma")
K.text(d, (W / 2, 372), "KAISE CHADHTI HAI?", 82, K.YEL, 12, "ma")
K.stamp(im, "3 UNESCO TRAINS", W // 2, 1585, 70, K.ORA, -4)
K.text(d, (W / 2, 1665), "3 ALAG JUGAAD!", 78, K.WHT, 12, "ma")
im.convert("RGB").save(os.path.join(HERE, "insta_cover_map.jpg"), quality=93)
print("map cover done")
