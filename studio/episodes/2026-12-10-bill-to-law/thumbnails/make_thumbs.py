"""YouTube A/B thumbnails (1280×720) for Bill → Kanoon (132nd Amendment Bill).
A: real PIB Lok Sabha photo + the bill paper with a PAAS stamp · "LOK SABHA MEIN PAAS!" / "PAR KANOON NAHI?" · 363 vs 166
B: the journey track Lok Sabha ✓ → Rajya Sabha → Aadhe Rajya → Rashtrapati → Kanoon · "BILL → KANOON: 5 PADAAV"
Run: python make_thumbs.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
from PIL import Image, ImageDraw, ImageFilter
from thumbkit import *

A = os.path.join(HERE, "..", "assets")


def bill(w=330, rot=-6):
    h = int(w * 1.32)
    s = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 20, fill=(250, 248, 240, 255), outline=(200, 196, 180), width=3)
    d.rounded_rectangle((0, 0, w - 1, int(h * 0.2)), 20, fill=NAVY + (255,))
    d.rectangle((0, int(h * 0.12), w - 1, int(h * 0.2)), fill=NAVY + (255,))
    d.text((w / 2, h * 0.1), "BILL", font=font(int(w * 0.18)), anchor="mm", fill=ORA)
    for i, (t, sz) in enumerate([("Constitution", 0.09), ("(132nd Amendment)", 0.072), ("Bill, 2026", 0.072)]):
        d.text((w / 2, h * (0.29 + i * 0.075)), t, font=font(int(w * sz), 800), anchor="mm", fill=NAVY)
    for i in range(6):
        y = h * (0.56 + i * 0.065)
        d.rounded_rectangle((w * 0.12, y, w * (0.88 if i % 3 else 0.6), y + 8), 4, fill=(190, 190, 200))
    s = s.rotate(rot, expand=True, resample=Image.BICUBIC)
    out = Image.new("RGBA", (s.width + 40, s.height + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); sh.putalpha(s.getchannel("A").point(lambda v: int(v * 0.7)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)), (24, 28)); out.alpha_composite(s, (10, 10))
    return out


def tick(d, cx, cy, r, col=GRN):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col, outline=WHT, width=5)
    d.line([(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.35)], fill=WHT, width=max(6, r // 4), joint="curve")


def thumb_a():
    src = Image.open(os.path.join(A, "pib_ls_132672.jpg")).convert("RGB")
    img = grade(cover(src), 1.2, 1.1, 0.95).convert("RGBA")
    shade(img, "left", 820, 215)
    d = ImageDraw.Draw(img)
    text(d, (44, 40), "LOK SABHA MEIN", 70, WHT)
    text(d, (44, 122), "PAAS!", 150, GRN)
    stamp(img, "PAR KANOON NAHI?", 380, 395, 66, RED, -4)
    pill(img, "363 vs 166 · 132nd Amendment Bill", 380, 545, 36, YEL)
    pill(img, "Bill kanoon kaise banta hai?", 380, 625, 34, WHT)
    b = bill(320, 7)
    img.alpha_composite(b, (900, 150))
    stamp(img, "PAAS", 1060, 520, 72, GRN, -12)
    logo(img, 80)
    tag(img, "Photo: PIB (2023)")
    img.convert("RGB").save(os.path.join(HERE, "thumb_A.jpg"), quality=92)


def thumb_b():
    src = Image.open(os.path.join(A, "pib_ls_132695.jpg")).convert("RGB")
    img = grade(cover(src), 0.9, 1.05, 0.75).convert("RGBA")
    img.alpha_composite(Image.new("RGBA", (W, H), (6, 14, 40, 165)))
    d = ImageDraw.Draw(img)
    w1, w2, gap = textw("BILL", 116), textw("KANOON", 116), 150
    x0 = (W - (w1 + gap + w2)) / 2
    text(d, (x0, 30), "BILL", 116, WHT)
    arrow(d, (x0 + w1 + 18, 92), (x0 + w1 + gap - 14, 92), ORA, 26)
    text(d, (x0 + w1 + gap, 30), "KANOON", 116, YEL)
    pill(img, "5 PADAAV · Abhi kahan hai?", W / 2, 205, 38, WHT)
    st = [("LOK", "SABHA"), ("RAJYA", "SABHA"), ("AADHE", "RAJYA"), ("RASHTRA-", "PATI"), ("KANOON", "")]
    xs = [140 + i * 250 for i in range(5)]; y = 500
    for i in range(4):
        d.line((xs[i], y, xs[i + 1], y), fill=(0, 0, 0), width=26)
        d.line((xs[i], y, xs[i + 1], y), fill=GRN if i == 0 else (130, 145, 185), width=16)
    for i, nm in enumerate(st):
        if i == 0:
            tick(d, xs[i], y, 50)
        else:
            col = YEL if i == 1 else (150, 165, 205)
            d.ellipse((xs[i] - 46, y - 46, xs[i] + 46, y + 46), fill=col, outline=WHT, width=5)
            d.text((xs[i], y), str(i + 1) if i == 1 else "?", font=font(52), anchor="mm", fill=NAVY)
        c = GRN if i == 0 else (YEL if i == 1 else WHT)
        text(d, (xs[i], y + 62), nm[0], 36, c, 6, "ma")
        if nm[1]:
            text(d, (xs[i], y + 104), nm[1], 36, c, 6, "ma")
    pill(img, "AAJ YAHAN", xs[1], y + 178, 30, YEL)
    img.alpha_composite(bill(118, -6), (xs[1] - 74, y - 258))
    logo(img, 76)
    tag(img, "Photo: PIB (2023)")
    img.convert("RGB").save(os.path.join(HERE, "thumb_B.jpg"), quality=92)


if __name__ == "__main__":
    thumb_a(); thumb_b()
