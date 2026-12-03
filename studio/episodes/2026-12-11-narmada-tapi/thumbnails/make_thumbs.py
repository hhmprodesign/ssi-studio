"""YouTube A/B thumbnails (1280×720) for the Narmada–Tapi episode — rendered natively from the real terrain
(NOAA ETOPO1 + NASA Blue Marble, terrain3d.py) at 1280×720, no upscaling.
    A: 3D look down the Narmada valley to the Arabian Sea — "ULTI DISHA!"
    B: India map — four rivers run east (cyan), Narmada + Tapi run west (orange) — "SAB POORAB… YE PASCHIM?"
Usage (from studio/): python episodes/2026-12-11-narmada-tapi/thumbnails/make_thumbs.py"""
import os, sys, math
os.environ["STUDIO_ASPECT"] = "16:9"
HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
STUDIO = os.path.abspath(os.path.join(EP, "..", ".."))
sys.path.insert(0, STUDIO); sys.path.insert(0, EP)
from PIL import Image, ImageDraw, ImageFilter
import thumbkit as K
import scenes as S
S.EP_DIR = EP
import story as ST
import terrain3d as T3

W, H = K.W, K.H
ST.t3_size(W, H)
w3 = ST.world()


def proj_plane(cam, ll):
    x, y, ok = cam.project_many([p[0] for p in ll], [p[1] for p in ll])
    return [(a / 1.5, b / 1.5) for a, b, o in zip(x, y, ok) if o]


def river_lines(img, cam, keys, width=7):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in keys:
        pts = proj_plane(cam, ST.COURSE[k])
        col = ST.RCOL[k]
        d.line(pts, fill=(10, 22, 52, 230), width=width * 2 + 4, joint="curve")
        d.line(pts, fill=col + (255,), width=width, joint="curve")
    glow = lay.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(glow); img.alpha_composite(lay)


def thumb_a():
    cam = ST.look(78.9, 22.55, 262.0, 520, 22)
    pr = {k: (1.0 if k in ("narmada", "tapi") else 0.0) for k in ST.COURSE}
    im = Image.fromarray(T3.render(w3, cam, 0.0, pr)).convert("RGB")
    im = K.grade(im, 1.3, 1.12, 1.02).convert("RGBA")
    K.shade(im, "top", 330, 200)
    d = ImageDraw.Draw(im)
    K.text(d, (W / 2, 26), "NARMADA + TAPI", 72, K.ORA, 10, "ma")
    K.stamp(im, "ULTI DISHA!", W / 2, 205, 92, K.RED, -4)
    K.arrow(d, (W / 2 + 330, 360), (W / 2 + 80, 360), K.YEL, 22)
    K.pill(im, "← PASCHIM", W / 2 + 210, 430, 40, K.YEL)
    K.pill(im, "KYUN?", 170, 640, 54, K.WHT)
    K.logo(im)
    K.tag(im, "3D terrain · NOAA / NASA")
    return im.convert("RGB")


def thumb_b():
    cam = T3.PCam(83.6, 17.6, 0.0, 2500, 90)
    im = Image.fromarray(T3.render_plane(w3, cam)).convert("RGB")
    im = K.grade(im, 1.25, 1.1, 1.0).convert("RGBA")
    river_lines(im, cam, list(ST.EAST) + list(ST.WEST), 7)
    d = ImageDraw.Draw(im)
    K.shade(im, "right", 560, 190)
    X = W - 30
    K.text(d, (X, 128), "SAB NADIYAN", 64, K.WHT, 10, "ra")
    K.text(d, (X, 205), "POORAB →", 84, K.CYAN, 10, "ra")
    K.text(d, (X, 360), "YE DO", 64, K.WHT, 10, "ra")
    K.text(d, (X, 437), "← PASCHIM?", 84, K.ORA, 10, "ra")
    nm = proj_plane(cam, [(78.4, 23.0)])[0]; tp = proj_plane(cam, [(76.0, 21.0)])[0]
    K.pill(im, "NARMADA", nm[0], nm[1] - 34, 28, K.ORA)
    K.pill(im, "TAPI", tp[0], tp[1] + 36, 28, K.YEL)
    K.logo(im)
    K.tag(im, "Map: NASA Blue Marble · Natural Earth")
    return im.convert("RGB")


if __name__ == "__main__":
    thumb_a().save(os.path.join(HERE, "thumb_A.jpg"), quality=92)
    thumb_b().save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
    print("thumbs done")
