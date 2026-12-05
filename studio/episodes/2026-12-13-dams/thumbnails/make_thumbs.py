"""YouTube A/B thumbnails (1280×720) for the Dams episode.
    A: real Tehri aerial photo (Dr Vikramjit Kakati, CC BY-SA 4.0) + "260.5 m" — "SABSE OONCHA DAM"
    B: real Hirakud flood-gates photo (Bndas, CC BY-SA 4.0) + "25.8 km" — "SABSE LAMBA DAM"
Usage (from studio/): python episodes/2026-12-13-dams/thumbnails/make_thumbs.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
sys.path.insert(0, os.path.abspath(os.path.join(EP, "..", "..")))
from PIL import Image, ImageDraw
import thumbkit as K

W, H = K.W, K.H


def thumb_a():
    im = K.grade(K.cover(Image.open(os.path.join(EP, "assets", "tehri_aerial.jpg")).convert("RGB")), 1.2, 1.12, 1.04).convert("RGBA")
    K.shade(im, "left", 720, 210)
    d = ImageDraw.Draw(im)
    K.text(d, (40, 60), "INDIA KA SABSE", 64, K.WHT, 10, "la")
    K.text(d, (40, 140), "OONCHA DAM", 104, K.YEL, 12, "la")
    K.stamp(im, "260.5 m", 250, 360, 92, K.ORA, -6)
    K.pill(im, "Statue of Unity se bhi OONCHA!", 330, 520, 34, K.WHT)
    K.logo(im)
    K.tag(im, "Photo: Dr Vikramjit Kakati · Wikimedia Commons · CC BY-SA 4.0")
    return im.convert("RGB")


def thumb_b():
    im = K.grade(K.cover(Image.open(os.path.join(EP, "assets", "hirakud_gates.jpg")).convert("RGB")), 1.2, 1.15, 1.04).convert("RGBA")
    K.shade(im, "left", 720, 215)
    d = ImageDraw.Draw(im)
    K.text(d, (40, 60), "INDIA KA SABSE", 64, K.WHT, 10, "la")
    K.text(d, (40, 140), "LAMBA DAM", 110, K.YEL, 12, "la")
    K.stamp(im, "25.8 km", 250, 365, 92, K.ORA, -6)
    K.pill(im, "HIRAKUD · Mahanadi · Odisha", 330, 520, 34, K.WHT)
    K.logo(im)
    K.tag(im, "Photo: Bndas · Wikimedia Commons · CC BY-SA 4.0")
    return im.convert("RGB")


if __name__ == "__main__":
    thumb_a().save(os.path.join(HERE, "thumb_A.jpg"), quality=92)
    thumb_b().save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
    print("thumbs done")
