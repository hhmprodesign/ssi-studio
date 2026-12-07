"""YouTube A/B thumbnails (1280×720) for the Cheetah episode.
    A: real running-cheetah photo (Malene Thyssen, CC BY-SA 3.0) + "70 SAAL GAAYAB…" — "PROJECT CHEETAH" + "66"
    B: real mother-with-cubs photo (Charles J. Sharp, CC BY-SA 4.0) + "66 CHEETAH" — "47 INDIA MEIN PAIDA"
Usage (from studio/): python episodes/2026-12-14-cheetah/thumbnails/make_thumbs.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
sys.path.insert(0, os.path.abspath(os.path.join(EP, "..", "..")))
from PIL import Image, ImageDraw
import thumbkit as K

W, H = K.W, K.H


def thumb_a():
    # cheetah runs left → right in the photo; keep it on the right, text on the left
    im = K.grade(K.cover(Image.open(os.path.join(EP, "assets", "running.jpg")).convert("RGB")), 1.2, 1.12, 1.03).convert("RGBA")
    K.shade(im, "left", 760, 215)
    d = ImageDraw.Draw(im)
    K.text(d, (40, 56), "70 SAAL GAAYAB…", 66, K.WHT, 10, "la")
    K.text(d, (40, 138), "PROJECT", 96, K.YEL, 12, "la")
    K.text(d, (40, 238), "CHEETAH", 112, K.YEL, 12, "la")
    K.stamp(im, "Aaj 66!", 250, 450, 90, K.ORA, -6)
    K.pill(im, "Kuno · Gandhi Sagar · MP", 300, 590, 32, K.WHT)
    K.logo(im)
    K.tag(im, "Photo: Malene Thyssen · Wikimedia Commons · CC BY-SA 3.0")
    return im.convert("RGB")


def thumb_b():
    im = K.grade(K.cover(Image.open(os.path.join(EP, "assets", "cubs.jpg")).convert("RGB")), 1.2, 1.12, 1.03).convert("RGBA")
    K.shade(im, "left", 760, 215)
    d = ImageDraw.Draw(im)
    K.text(d, (40, 60), "INDIA KE CHEETAH", 62, K.WHT, 10, "la")
    K.stamp(im, "66", 190, 250, 150, K.ORA, -6)
    K.text(d, (40, 380), "47 INDIA MEIN", 76, K.YEL, 12, "la")
    K.text(d, (40, 465), "HI PAIDA!", 76, K.YEL, 12, "la")
    K.pill(im, "2032 ka target… 2026 mein POORA", 330, 610, 32, K.WHT)
    K.logo(im)
    K.tag(im, "Photo: Charles J. Sharp · Wikimedia Commons · CC BY-SA 4.0")
    return im.convert("RGB")


if __name__ == "__main__":
    thumb_a().save(os.path.join(HERE, "thumb_A.jpg"), quality=92)
    thumb_b().save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
    print("thumbs done")
