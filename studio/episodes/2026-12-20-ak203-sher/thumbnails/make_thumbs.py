"""A/B thumbnails + Instagram cover. A = 3D hero render (illustration), B = REAL AK-203 photo + real AK-47 card.
Cover (1080×1920) uses the real AK-203 photo (Harsh prefers real photos over 3D for covers)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import thumbkit as tk
from thumbkit import *          # noqa
from PIL import Image, ImageDraw, ImageFilter

A = os.path.join(HERE, "..", "assets")

# A — 3D hero render
img = grade(cover(Image.open(os.path.join(HERE, "bg_turn.png")).convert("RGB")), 1.25, 1.15, 1.0).convert("RGBA")
shade(img, "top", 300, 215)
d = ImageDraw.Draw(img)
text(d, (40, 26), "AK-47 ki FAMILY", 92, WHT, 11)
text(d, (40, 128), "ab MADE IN INDIA", 96, YEL, 12)
stamp(img, "'SHER'", 1040, 600, 92, RED, -6)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)

# B — real AK-203 photo + real AK-47 card
img = grade(cover(Image.open(os.path.join(A, "ak203_real.jpg")).convert("RGB")), 1.15, 1.1, 1.0).convert("RGBA")
shade(img, "top", 300, 225)
d = ImageDraw.Draw(img)
text(d, (40, 26), "AK-203 'SHER'", 104, YEL, 12)
text(d, (40, 140), "har PART Indian!", 84, WHT, 10)
photo_card(img, Image.open(os.path.join(A, "ak47_real.jpg")).convert("RGB"), 1060, 300, 400, 155, 4, "ASLI AK-47")
stamp(img, "100% SWADESHI", 330, 620, 54, GRN if "GRN" in dir(tk) else RED, -5)
logo(img)
img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)

# Instagram cover 1080×1920 — PIB handover photo (12 Dec 2026) as the main card, text in the centre safe area
tk.W, tk.H = 1080, 1920
pib = Image.open(os.path.join(A, "pib_handover.jpg")).convert("RGB")
img = grade(cover(pib, size=(1080, 1920)), 0.6, 1.0, 1.0).filter(ImageFilter.GaussianBlur(18)).convert("RGBA")
img.alpha_composite(Image.new("RGBA", img.size, (6, 18, 46, 165)))
cw = 1000
card = pib.resize((cw, int(pib.height * cw / pib.width)), Image.LANCZOS).convert("RGBA")
fr = Image.new("RGBA", (cw + 16, card.height + 16), (255, 255, 255, 255))
fr.alpha_composite(card, (8, 8))
cy = 880
img.alpha_composite(fr, (540 - fr.width // 2, cy))
d = ImageDraw.Draw(img)
text(d, (540, 340), "AK-47 ki FAMILY…", 74, WHT, 10, "ma")
text(d, (540, 440), "ab 100% INDIA mein!", 80, YEL, 12, "ma")
stamp(img, "'SHER'", 540, 740, 96, RED, -4)
d = ImageDraw.Draw(img)
yb = cy + fr.height + 26
text(d, (540, yb), "Raksha Mantri ko saunpi gayi · 12 Dec 2026", 40, WHT, 6, "ma")
text(d, (540, yb + 62), "Photo: PIB", 24, WHT, 3, "ma")
logo(img)
img.convert("RGB").save(os.path.join(HERE, "cover_instagram.jpg"), quality=92)
print("ok")
