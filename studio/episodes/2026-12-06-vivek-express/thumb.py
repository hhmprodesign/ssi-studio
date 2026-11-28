"""YouTube thumbnails (1280×720) for the Vivek Express long video → out/thumb_a.jpg, out/thumb_b.jpg
A: India map with the whole route, Dibrugarh → Kanyakumari · B: Blender train shot with the big numbers.
Run from this folder: python thumb.py"""
import os, sys, subprocess
os.environ["STUDIO_ASPECT"] = "16:9"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.join(HERE, "..", "..")
sys.path.insert(0, STUDIO); sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFilter
import build
import scenes as S
from scenes import put, rich_sprite, pill_sprite, NAVY, ORANGE, YELLOW, VIOLET, RED, GREEN, WHITE, W, H

OUT = os.path.join(HERE, "out") + "/"
S.EP_DIR = HERE
S.CUT = S.Cut(HERE, build.load(os.path.join(HERE, "script.py"), "script"), "long", OUT + "long")
story = build.load(os.path.join(HERE, "story.py"), "story")
S.STORY = story
X0 = 70


def left(img, sp, y, maxw=1150, sc=1.0):
    sc = min(sc, maxw / sp.width)
    put(img, sp, X0 + sp.width * sc / 2 - 14, y, 1.0, sc)


def left_shade(img, wfrac=0.62, a=225):
    sh = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sh)
    x1 = int(W * wfrac)
    for x in range(x1):
        d.line([(x, 0), (x, H)], fill=int(a * min(1, (x1 - x) / (x1 * 0.45))))
    lay = Image.new("RGBA", (W, H), (4, 12, 34, 0)); lay.putalpha(sh)
    img.alpha_composite(lay)


def badge(img, txt, col, x, y, rot=-8, size=64):
    s = S.stamp_sprite(txt, col, 520, 150)
    put(img, s, x, y)


def variant_a():
    S.setup_map(OUT)
    sc = S.scene(3, "map", cam=[(3, S.V(76.0, 17.0, 44.0, 74, 0))], items=[
        S.route(width=8), S.train(3, (3, 0, 0.001), "Dibrugarh", "Vijayawada", n=3, size=1.0),
        S.dot(3, "DIBRUGARH", 94.91, 27.48, ORANGE, 0, 44, pin=True),
        S.dot(3, "KANYAKUMARI", 77.54, 8.08, YELLOW, 0, 44, pin=True)])
    S.SCENES[:] = [(sc, -9, 100)]
    t = S.T(3) + 1.0
    img = S.render_bg(sc, t, S.T(3), S.T(3) + 6)
    left_shade(img, 0.5, 215)
    left(img, rich_sprite("India ki", 90, 950, 12), 170, 700)
    left(img, rich_sprite("{y}SABSE LAMBI", 130, 950, 14), 300, 720)
    left(img, rich_sprite("TRAIN!", 130, 950, 14), 440, 720)
    left(img, pill_sprite("4,155 km · 75 ghante", 64, YELLOW, NAVY), 600, 700)
    left(img, pill_sprite("VIVEK EXPRESS", 60, ORANGE, NAVY), 720, 700)
    put(img, S.mk.logo_small(), 90, 80)
    return img


def variant_b():
    f = OUT + "thumb_bg.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", os.path.join(STUDIO, "assets", "b3d", "16x9", "hook.mp4"),
                    "-frames:v", "1", "-q:v", "2", f], check=True)
    img = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2)).convert("RGBA")
    img.alpha_composite(S.vignette())
    left_shade(img, 0.62, 235)
    left(img, rich_sprite("{y}4,155 km", 170, 950, 16), 220, 1000)
    left(img, rich_sprite("75 GHANTE!", 120, 950, 14), 400, 1000)
    left(img, rich_sprite("{o}Dibrugarh{/} → {y}Kanyakumari", 70, 950, 10), 560, 1050)
    left(img, pill_sprite("India ki SABSE LAMBI train", 58, WHITE, NAVY), 690, 1050)
    put(img, S.stamp_sprite("VIVEK EXPRESS", YELLOW, 760, 170), 1450, 930)
    put(img, S.mk.logo_small(), 90, 80)
    return img


for name, fn in (("a", variant_a), ("b", variant_b)):
    im = fn().convert("RGB").resize((1280, 720), Image.LANCZOS)
    im.save(OUT + f"thumb_{name}.jpg", quality=92)
print("done")
