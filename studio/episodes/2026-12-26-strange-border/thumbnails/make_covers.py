"""Covers: the nested 3D enclaves (A), map + field (B), vertical Reel cover."""
import os, sys
MODE = sys.argv[1]                                     # wide | tall
os.environ["STUDIO_ASPECT"] = "16:9" if MODE == "wide" else "9:16"
HERE = os.path.dirname(os.path.abspath(__file__)); EP = os.path.abspath(os.path.join(HERE, "..")); ST = os.path.join(EP, "..", "..")
sys.path[:0] = [ST, EP]
from thumbkit import *          # noqa
import scenes as S, mapkit as mk, fields3d as F
import build
S.EP_DIR = EP; S.CUT = S.Cut(EP, build.load(os.path.join(EP, "script.py"), "script"), "long" if MODE == "wide" else "short", "/tmp/cov")
import story as G
S.STORY = G
from PIL import Image, ImageDraw
H3 = (0, 48, 98, 158)


def world(w, h, cam, hh=H3):
    im = G.world("enclave").render(cam, w, h, hh, (G.TB0, G.TI, G.TB, G.RO + (.10,)), (G.RO + (1,), G.RG + (1,), G.RO + (1,)), spp=4)
    return grade(Image.fromarray(im), 1.12, 1.10, 1.04).convert("RGBA")


def tag_(img, cam, c, t, x, y, z, size, dy=62):
    a, b, _ = F.project(cam, x, y, z); s = G.country_pill(c, t, size); d = ImageDraw.Draw(img)
    d.line((a, b, a, b - dy), fill=(255, 255, 255), width=6); img.alpha_composite(s, (int(a - s.width / 2), int(b - dy - s.height / 2)))


def save(img, n):
    img.convert("RGB").save(os.path.join(HERE, n), quality=93)


if MODE == "wide":
    W_, H_ = 1280, 720
    c = F.cam(0, 0, 60, 690, 42, 18, W_, H_, cx=.68, cy=.55); img = world(W_, H_, c); shade(img, "left", 820, 225)
    tag_(img, c, "in", "INDIA", 0, 0, H3[3] + 3, 36); tag_(img, c, "bd", "BANGLADESH", 40, 120, H3[2] + 3, 28, 44); tag_(img, c, "in", "INDIA", 130, 222, H3[1] + 3, 28, 40)
    d = ImageDraw.Draw(img); text(d, (40, 130), "INDIA KE", 100, ORA, 13); text(d, (40, 240), "ANDAR", 100, WHT, 13); text(d, (40, 350), "BANGLADESH", 82, GRN, 13); text(d, (40, 446), "KE ANDAR", 82, WHT, 13); text(d, (40, 542), "INDIA?!", 128, YEL, 15)
    logo(img); save(img, "thumb_A.jpg")
    S.setup_map(os.path.join(EP, "out")); m = Image.new("RGBA", (mk.W, mk.H)); scr = G.mapv(m, 0, [(0, G.V2(88.2, 25.2, 9.5, 6, 78))]); x, y, _ = scr(*G.LOC); k = W_ / mk.W
    img = grade(m.resize((W_, H_), Image.LANCZOS), 1.25, 1.12, 1.1).convert("RGBA"); shade(img, "left", 760, 190); x, y = x * k, y * k
    c = F.cam(0, 0, 34, 300, 46, 14, 520, 460); f = world(520, 460, c, (0, 0, 0, 40)).convert("RGB")
    d = ImageDraw.Draw(img); d.line((x, y, 1000, 420), fill=YEL, width=9); photo_card(img, f, 720, 225, 500, 420, 3); mk.put_pin(img, x, y, 1, RED)
    text(d, (40, 150), "DUNIYA KA", 92, WHT, 13); text(d, (40, 252), "SABSE", 118, YEL, 14); text(d, (40, 378), "AJEEB", 118, YEL, 14); text(d, (40, 504), "BORDER!", 118, RED, 14)
    logo(img); save(img, "thumb_B.jpg")
else:
    c = F.cam(0, 0, 60, 800, 46, 20, 1080, 1920, cy=.60); img = world(1080, 1920, c); shade_ = S.shade_band(True, 1000, 225); img.alpha_composite(shade_)
    tag_(img, c, "in", "INDIA", 0, 0, H3[3] + 3, 50, 90); tag_(img, c, "bd", "BANGLADESH", 40, 120, H3[2] + 3, 42, 60); tag_(img, c, "in", "INDIA", -60, 262, H3[1] + 3, 42, 56); tag_(img, c, "bd", "BANGLADESH", 90, 345, 3, 42, 40)
    d = ImageDraw.Draw(img); lg = mk.logo_small(); img.alpha_composite(lg, (540 - lg.width // 2, 262))
    text(d, (540, 400), "DUNIYA KA", 110, WHT, 15, "ma"); text(d, (540, 522), "SABSE AJEEB", 128, YEL, 16, "ma"); text(d, (540, 660), "BORDER!", 150, ORA, 17, "ma"); save(img, "cover_vertical.jpg")
