"""YouTube A/B thumbnails for the Tropic of Cancer episode (NASA Blue Marble globe, public domain).
A: whole lit globe with the glowing line + "8 STATES, 1 LINE!"   B: India close-up, line across it + "KAUNSE 8 STATES?" """
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
os.environ.setdefault("STUDIO_ASPECT", "16:9")
from PIL import ImageDraw
import thumbkit as tk
import globe as G

T = 23.436
YEL = tk.YEL

# A — globe on the right, text left
v = dict(cx=900, cy=380, R=330, lon0=72, lat0=16, sun=(40, 18), india=1.0,
         lines=[dict(lat=T, col=YEL, width=8)])
a = G.render(tk.W, tk.H, v).convert("RGB")
a = tk.grade(a, 1.15, 1.08).convert("RGBA")
tk.shade(a, "left", 700, 150)
d = ImageDraw.Draw(a)
tk.text(d, (60, 150), "8 STATES", 118, YEL, 12)
tk.text(d, (60, 285), "1 LINE!", 118, tk.WHT, 12)
tk.pill(a, "TROPIC OF CANCER", 330, 470, 44, YEL)
tk.pill(a, "Exam favourite", 260, 560, 38, tk.WHT)
tk.logo(a)
a.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B — India close-up (satellite), line across, question
v = dict(cx=640, cy=470, R=1350, lon0=81, lat0=21, sun=(60, 35), india=1.0,
         lines=[dict(lat=T, col=YEL, width=10)])
b = G.render(tk.W, tk.H, v).convert("RGB")
b = tk.grade(b, 1.2, 1.1).convert("RGBA")
tk.shade(b, "top", 330, 170)
d = ImageDraw.Draw(b)
tk.text(d, (640, 40), "KAUNSE 8 STATES?", 96, YEL, 12, "ma")
tk.stamp(b, "KARKA REKHA", 1060, 600, 46, tk.ORA)
tk.logo(b)
b.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)
print("ok")
