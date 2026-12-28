"""Pictures for the screens and papers of blender_props.py: python props_tex.py OUT_DIR FONT_DIR PHOTO_DIR (all demo designs, no real form or logo)"""
import os, sys, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import cv2, numpy as np
import mapkit as mk
O, F, PH = sys.argv[1:4]; os.makedirs(O, exist_ok=True); fn = lambda n, s: ImageFont.truetype(f"{F}/{n}.ttf", s); M = mk.MONT; random.seed(3)
NAVY, OR, CY = (13, 32, 78), (255, 153, 32), (20, 150, 220)
# kiosk screen
im = Image.new("RGB", (900, 1500), (240, 245, 252)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 900, 250), fill=NAVY); d.text((450, 92), "SETU KIOSK", font=M(92, 900), anchor="mm", fill=(255, 255, 255)); d.text((450, 186), "Shikayat apni bhasha mein", font=M(46, 700), anchor="mm", fill=(150, 215, 255))
L = [("हिन्दी", "devanagari"), ("తెలుగు", "telugu"), ("English", None), ("اردو", "arabic"), ("தமிழ்", "tamil"), ("বাংলা", "bengali"), ("ಕನ್ನಡ", "kannada"), ("ગુજરાતી", "gujarati")]
for i, (t, f) in enumerate(L):
    x, y = 50 + i % 2 * 410, 300 + i // 2 * 195; on = i == 0; d.rounded_rectangle((x, y, x + 390, y + 165), 30, fill=OR if on else (255, 255, 255), outline=(190, 206, 232), width=5); d.text((x + 195, y + 82), t, font=fn(f, 74) if f else M(66, 800), anchor="mm", fill=NAVY)
d.ellipse((345, 1110, 555, 1320), fill=CY); d.rounded_rectangle((417, 1150, 483, 1242), 33, fill=(255, 255, 255)); d.arc((397, 1176, 503, 1270), 0, 180, fill=(255, 255, 255), width=11); d.line((450, 1270, 450, 1292), fill=(255, 255, 255), width=11); d.text((450, 1400), "Bolo ya likho", font=M(60, 850), anchor="mm", fill=NAVY); im.save(O + "/kiosk.png")


# papers
def paper(title, sub, n, col, blank=False, seed=1):
    R = random.Random(seed); im = Image.new("RGB", (1240, 1754), (250, 248, 241)); d = ImageDraw.Draw(im); d.rectangle((60, 60, 1180, 1694), outline=(60, 66, 90), width=4); d.text((620, 165), title, font=M(120 if len(title) < 8 else 96, 900), anchor="mm", fill=col); d.text((620, 268), sub, font=M(40, 700), anchor="mm", fill=(70, 78, 104)); d.line((60, 330, 1180, 330), fill=(60, 66, 90), width=4); y = 390
    for i in range(n):
        d.text((100, y), f"{i + 1}.", font=M(36, 800), fill=(50, 56, 84)); x = 170; w = R.randint(190, 330); d.rounded_rectangle((x, y + 8, x + w, y + 32), 6, fill=(120, 128, 152)); d.line((x + w + 24, y + 42, 1130, y + 42), fill=(170, 176, 194), width=3)
        if not blank:
            xx = x + w + 40
            while xx < 1050: ww = R.randint(50, 150); ww = min(ww, 1110 - xx); d.rounded_rectangle((xx, y + 8, xx + ww, y + 32), 7, fill=(24, 44, 120)); xx += ww + 18
        y += 62
        if i % 3 == 2:
            for k in range(2):
                d.line((170, y + 42, 1130, y + 42), fill=(170, 176, 194), width=3)
                if not blank:
                    xx = 170
                    while xx < (1050 if k == 0 else 760): ww = R.randint(60, 190); ww = min(ww, 1110 - xx); d.rounded_rectangle((xx, y + 8, xx + ww, y + 32), 7, fill=(24, 44, 120)); xx += ww + 18
                y += 62
        y += 6
    return im


for n, a in (("fir", ("FIR", "First Information Report", 11, (170, 24, 30))), ("diary", ("CASE DIARY", "Jaanch ka roz ka record", 11, (13, 32, 78))), ("charge", ("CHARGESHEET", "Court ke liye report", 11, (13, 32, 78)))):
    paper(*a, seed=len(n)).save(f"{O}/{n}.png"); paper(*a, blank=True, seed=len(n)).save(f"{O}/{n}_blank.png")
# phone
im = Image.new("RGB", (900, 1950), (246, 249, 254)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 900, 330), fill=NAVY); d.text((60, 62), "9:41", font=M(38, 800), anchor="lm", fill=(255, 255, 255)); d.text((450, 205), "Online FIR", font=M(92, 900), anchor="mm", fill=(255, 255, 255))
for i, (t, ok) in enumerate((("Shikayat bheji", 1), ("Police ko mili", 1), ("Aapka SIGN baaki", 0))):
    y = 400 + i * 230; d.rounded_rectangle((50, y, 850, y + 195), 40, fill=(255, 255, 255) if ok else (255, 240, 214), outline=(200, 214, 238) if ok else OR, width=6); c = (28, 170, 90) if ok else OR; d.ellipse((90, y + 50, 185, y + 145), fill=c)
    if ok: d.line(((114, y + 98), (132, y + 118), (164, y + 76)), fill=(255, 255, 255), width=13, joint="curve")
    else: d.text((137, y + 97), "!", font=M(70, 900), anchor="mm", fill=(255, 255, 255))
    d.text((225, y + 97), t, font=M(58, 850), anchor="lm", fill=NAVY)
d.rounded_rectangle((50, 1120, 850, 1560), 40, fill=(255, 255, 255), outline=(200, 214, 238), width=6); d.text((90, 1175), "Yahan sign karo", font=M(42, 700), anchor="lm", fill=(100, 114, 150)); d.line((110, 1480, 790, 1480), fill=(150, 164, 196), width=5); d.text((120, 1430), "x", font=M(60, 700), anchor="lm", fill=(150, 164, 196)); d.rounded_rectangle((50, 1640, 850, 1810), 85, fill=OR); d.text((450, 1725), "SIGN KARO", font=M(72, 900), anchor="mm", fill=NAVY); im.save(O + "/phone.png")
# book cover (white = gold)
im = Image.new("L", (1050, 1500), 0); d = ImageDraw.Draw(im); d.rounded_rectangle((70, 70, 980, 1430), 20, outline=255, width=9); d.rounded_rectangle((95, 95, 955, 1405), 14, outline=255, width=3)
for y, t, f in ((520, "भारत का", fn("devanagari", 150)), (710, "संविधान", fn("devanagari", 178)), (960, "CONSTITUTION", M(88, 800)), (1070, "OF INDIA", M(88, 800))): d.text((525, y), t, font=f, anchor="mm", fill=255)
d.line((300, 845, 750, 845), fill=255, width=5); im.save(O + "/book.png")
# watch dial
for n, bg, fg in (("dial0", (14, 22, 44), (235, 238, 245)), ("dial1", (238, 234, 222), (40, 36, 34)), ("dial2", (12, 46, 38), (238, 226, 190))):
    im = Image.new("RGB", (1000, 1000), bg); d = ImageDraw.Draw(im)
    for i in range(60):
        a = np.radians(i * 6); big = i % 5 == 0; r0, r1 = (.36 if big else .445), .465; d.line([(500 + 1000 * r * np.sin(a), 500 - 1000 * r * np.cos(a)) for r in (r0, r1)], fill=fg, width=22 if big else 5)
    d.ellipse((400, 610, 600, 810), outline=fg, width=4); [d.line([(500 + r * np.sin(np.radians(i * 30)), 710 - r * np.cos(np.radians(i * 30))) for r in (84, 97)], fill=fg, width=4) for i in range(12)]; im.save(f"{O}/{n}.png")
# CCTV feeds from real street photos: small, soft, no readable faces
P = "crowd/crowd_07 panj/panj_19 panj/panj_21 panj/panj_22 panj/panj_23 bheed/bheed_12 panj/panj_36 crowd/crowd_07 panj/panj_23 bheed/bheed_12 panj/panj_21 panj/panj_19 panj/panj_22 panj/panj_21 panj/panj_36 bheed/bheed_12 panj/panj_23 panj/panj_21".split()
for i, p in enumerate(P):
    a = cv2.imread(f"{PH}/{p}.jpg"); h, w = a.shape[:2]; z = random.uniform(.34, .7); cw = int(w * z); ch = int(cw * 9 / 16); ch = min(ch, h); cw = ch * 16 // 9; x = random.randint(0, w - cw); y = random.randint(int((h - ch) * .45), h - ch); a = cv2.resize(a[y:y + ch, x:x + cw], (640, 360), interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(a, (0, 0), 1.7); g = cv2.cvtColor(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); a = cv2.addWeighted(a, .45, g, .55, 0); a = np.clip(a * np.array([1.08, 1.0, .88]), 0, 255).astype(np.uint8)
    im = Image.fromarray(a[..., ::-1]); d = ImageDraw.Draw(im); d.text((16, 12), f"CAM {i + 1:02d}", font=M(28, 800), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0)); im.save(f"{O}/feed{i:02d}.png")
