"""A/B thumbnails + Instagram cover from full-HD stills of the Blender shots (3D illustration, not a likeness).
A = robot beside the window with Earth, B = hook close-up + REAL ISRO crew-module photo card. Cover = 1080×1920."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import thumbkit as tk
from thumbkit import *          # noqa
from PIL import Image, ImageDraw

# A — robot + Earth window
img = grade(cover(Image.open(os.path.join(HERE, "bg_robot.png")).convert("RGB")), 1.2, 1.12, 1.0).convert("RGBA")
shade(img, "left", 760, 215)
d = ImageDraw.Draw(img)
text(d, (40, 150), "INSAAN se", 84, WHT, 10)
text(d, (40, 245), "PEHLE…", 120, YEL, 12)
text(d, (40, 385), "ROBOT jaayega", 74, WHT, 9)
text(d, (40, 465), "SPACE mein!", 74, CYAN, 9)
stamp(img, "GAGANYAAN G1", 300, 640, 50, RED, -5)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B — close-up of the robot's face + real crew module
img = grade(cover(Image.open(os.path.join(HERE, "bg_hook.png")).convert("RGB")), 1.2, 1.12, 1.0).convert("RGBA")
shade(img, "top", 300, 215)
d = ImageDraw.Draw(img)
text(d, (40, 26), "ISRO ki ROBOT", 92, WHT, 11)
text(d, (40, 128), "VYOMMITRA", 112, YEL, 12)
photo_card(img, Image.open(os.path.join(HERE, "..", "assets", "crew_module_real.jpg")).convert("RGB"), 930, 255, 270, 312, 5,
           "ASLI crew module")
stamp(img, "PAIR NAHI!", 230, 620, 56, RED, -6)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)

# Instagram cover 1080×1920 (keep text in the centre 1080×1350 safe area)
tk.W, tk.H = 1080, 1920
img = grade(cover(Image.open(os.path.join(HERE, "bg_cover.png")).convert("RGB"), size=(1080, 1920)), 1.2, 1.12, 1.0).convert("RGBA")
shade(img, "top", 900, 225)
d = ImageDraw.Draw(img)
text(d, (540, 330), "INSAAN se PEHLE…", 86, WHT, 10, "ma")
text(d, (540, 440), "ROBOT", 170, YEL, 14, "ma")
text(d, (540, 630), "jaayega SPACE mein!", 70, CYAN, 9, "ma")
stamp(img, "VYOMMITRA · GAGANYAAN G1", 540, 1560, 50, RED, -4)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "cover_instagram.jpg"), quality=92)
print("ok")
