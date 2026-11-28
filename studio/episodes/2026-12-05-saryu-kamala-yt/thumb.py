"""YouTube thumbnails (1280×720) for the Saryu-Kamala long video → out/thumb_a.jpg, out/thumb_b.jpg
A: Blender border shot (train passing the NEPAL pillar) · B: 3D map with the route and the train.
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
    f = OUT + "thumb_bg.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "4.6", "-i", os.path.join(STUDIO, "assets", "b3d", "16x9", "border-NEPAL.mp4"),
                    "-frames:v", "1", "-q:v", "2", f], check=True)
    img = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2)).convert("RGBA")
    img.alpha_composite(S.vignette())
    left_shade(img, 0.6, 235)
    left(img, rich_sprite("{o}INDIA{/} → {v}NEPAL", 130, 950, 14), 210)
    left(img, rich_sprite("ab {y}SEEDHI TRAIN!", 140, 950, 14), 380, 1080)
    left(img, pill_sprite("na flight · na bus · na visa", 60, WHITE, NAVY), 545)
    left(img, rich_sprite("SARYU-KAMALA EXPRESS", 70, 950, 10), 700, 1000)
    left(img, pill_sprite("Ayodhya → Janakpur · 604 km", 56, YELLOW, NAVY), 830)
    put(img, S.mk.logo_small(), 90, 80)
    return img


def variant_b():
    S.setup_map(OUT)
    sc = S.scene(8, "map", cam=[(8, S.V(84.1, 26.3, 8.0, 52, -6))], items=[
        S.route(), S.train(8, (8, 0, 0.001), "Ayodhya", "Raxaul", n=3, size=1.1),
        S.dot(8, "AYODHYA", 82.145, 26.775, ORANGE, 0, 40, pin=True),
        S.dot(8, "JANAKPUR", 85.925, 26.73, VIOLET, 0, 40, WHITE, pin=True)])
    S.SCENES[:] = [(sc, -9, 100)]
    t = S.T(8) + 1.0
    img = S.render_bg(sc, t, S.T(8), S.T(8) + 6)
    # text panel on top
    top = Image.new("RGBA", (W, 330), (4, 12, 34, 0)); d = ImageDraw.Draw(top)
    for y in range(330):
        d.line([(0, y), (W, y)], fill=(4, 12, 34, int(235 * min(1, (330 - y) / 140))))
    img.alpha_composite(top)
    sp = rich_sprite("{o}INDIA{/} se {v}NEPAL{/} — ab {y}SEEDHI TRAIN!", 96, 950, 12)
    put(img, sp, W / 2 + 60, 115, 1.0, min(1, 1640 / sp.width))
    put(img, pill_sprite("SARYU-KAMALA EXPRESS · 604 km", 60, YELLOW, NAVY), W / 2, 250)
    put(img, S.stamp_sprite("NO VISA", RED, 460, 150), 1620, 960)
    put(img, S.mk.logo_small(), 90, 80)
    return img


for name, fn in (("a", variant_a), ("b", variant_b)):
    im = fn().convert("RGB").resize((1280, 720), Image.LANCZOS)
    im.save(OUT + f"thumb_{name}.jpg", quality=92)
print("done")
