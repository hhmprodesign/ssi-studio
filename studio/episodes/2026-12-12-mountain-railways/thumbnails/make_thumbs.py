"""YouTube A/B thumbnails (1280×720) for the Mountain Railways episode.
    A: full-res Blender still (blender_rail.py mr_loop, frame 80, --pct 67 --samples 20 → hero_3d.png): the toy train
       runs under its own loop — "3 UNESCO TRAINS" / "PAHAD PAR KAISE?"
    B: real photo of the Kalka–Shimla multi-arch bridge + small DHR steam / Nilgiri rack cards — "3 JUGAAD"
Usage (from studio/): python episodes/2026-12-12-mountain-railways/thumbnails/make_thumbs.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
sys.path.insert(0, os.path.abspath(os.path.join(EP, "..", "..")))
from PIL import Image, ImageDraw
import thumbkit as K

W, H = K.W, K.H


def thumb_a():
    im = K.grade(K.cover(Image.open(os.path.join(HERE, "hero_3d.png")).convert("RGB")), 1.25, 1.12, 1.05).convert("RGBA")
    K.shade(im, "top", 300, 190)
    d = ImageDraw.Draw(im)
    K.text(d, (W / 2, 24), "PAHAD PAR TRAIN", 76, K.WHT, 10, "ma")
    K.text(d, (W / 2, 112), "KAISE CHADHTI HAI?", 70, K.YEL, 10, "ma")
    K.stamp(im, "3 UNESCO TRAINS", 380, 600, 64, K.ORA, -5)
    K.logo(im)
    K.tag(im, "3D illustration")
    return im.convert("RGB")


def thumb_b():
    im = K.grade(K.cover(Image.open(os.path.join(EP, "assets", "ksr_bridge.jpg")).convert("RGB")), 1.2, 1.15, 1.0).convert("RGBA")
    K.shade(im, "left", 700, 200)
    d = ImageDraw.Draw(im)
    K.text(d, (40, 70), "3 TOY TRAINS", 70, K.WHT, 10, "la")
    K.text(d, (40, 160), "3 JUGAAD!", 96, K.YEL, 12, "la")
    K.pill(im, "LOOP · RACK · 100+ TUNNEL", 330, 330, 36, K.WHT)
    K.stamp(im, "UNESCO", 250, 470, 84, K.RED, -6)
    K.photo_card(im, Image.open(os.path.join(EP, "assets", "dhr_steam.jpg")).convert("RGB"), 880, 300, 340, 225, 4, "DARJEELING")
    K.logo(im)
    K.tag(im, "Photos: Wikimedia Commons (CC BY-SA 4.0)")
    return im.convert("RGB")


if __name__ == "__main__":
    thumb_a().save(os.path.join(HERE, "thumb_A.jpg"), quality=92)
    thumb_b().save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
    print("thumbs done")
