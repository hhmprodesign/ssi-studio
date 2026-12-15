"""AK-203 'Sher' — India's first 100% indigenous AK-203 (IRRPL, Korwa, Amethi). Parvati voice 1.1×. v2 (15 Dec 2026):
PIB facts (handover to Raksha Mantri 12 Dec 2026, 5% → 100% indigenous, 76/76 tests, 15,000 rounds, ~3.5 kg) + PIB photo.
3D = Blender/Cycles product shots (blender_ak203.py, cameras + timing in ak_cams.py), rendered on GitHub, labelled
"3D illustration" (built from simple parts, not a CAD model). Real photos (Wikimedia Commons): AK-203 on display
(F.Alexsandr, CC BY 4.0), AK-47 (Nemo5576, CC BY-SA 4.0). No firing, no people, no logos.
Quiz answer (B) INSAS is never said or shown before the reveal (the video says "purani rifle")."""
from scenes import *          # noqa: F401,F403
import scenes as S
import ak_cams as G

HIGHLIGHT = {"Russia": (120, 170, 255)}
BORDERS = []
ZOOMS = [(76.5, 85.5, 23.0, 31.0), (25.0, 112.0, 4.0, 64.0)]
END_CREDIT = ("PIB · Ministry of Defence · IRRPL · 3D illustration (not a CAD model) · Photos: Wikimedia Commons — F.Alexsandr "
              "(CC BY 4.0), Nemo5576 (CC BY-SA 4.0) · Photo: PIB · Map: Natural Earth (India's official view)")
V3D = "3D illustration · asli rifle jaisa hubahu nahi · source: IRRPL"
LEAD = 0.25
AMETHI = (81.81, 26.16)
MOSCOW = (44.6, 46.8)          # a point inside Russia (Kalmykia) so both ends fit on screen


def P(w, t):
    return {"w": w, "t": t}


INDIA = P(V(81.5, 22.0, 44, 88, 0), V(80.5, 22.5, 31, 88, 0))
UP_V = P(V(81.0, 26.6, 9.0, 88, 0), V(81.2, 26.4, 6.5, 88, 0))
AMETHI_V = P(V(81.8, 26.2, 4.0, 88, 0), V(81.8, 26.2, 3.0, 88, 0))
WORLD_V = P(V(64.0, 37.0, 62, 88, 0), V(62.0, 38.0, 54, 88, 0))
QUIZ = ("Lee-Enfield", "INSAS", "SLR", "Tavor")


# ── helpers ─────────────────────────────────────────────────────────────
def _st(line, t):
    a = S.T(line)
    return None if a is None else t - a + LEAD


def label3d(shot, line, ref, P3, text, col, dy=-50, size=None, until=None, part=None):
    """a pill pinned to a 3D point of the rifle (follows the camera / turntable / exploded part)"""
    def fn(img, t, k, t0):
        r = S.T(ref)
        if r is None:
            return
        kk = ramp(t, r, r + 0.3)
        u = S.T(until) if until is not None else None
        if u is not None:
            kk *= 1 - ramp(t, u - 0.3, u)
        tt = _st(line, t)
        if kk <= 0 or tt is None:
            return
        tt = max(0.0, min(tt, G.SHOTS[shot][0]))
        p3 = P3
        if part:
            q = G.part_t(part, tt); o = G.EXPLODE[part]
            p3 = tuple(P3[i] + o[i] * (1 - q) for i in range(3))
        pr = G.project(shot, tt, p3, W, H)
        if pr and -50 < pr[1] < H + 50:
            x = min(max(pr[0], 200), W - 200)
            pill_xy(img, text, size or (34 if WIDE else 40), col, x, pr[1] + dy, kk)
    return fn


def real_card(photo, ref, until, tag, pos_w, pos_t, size_w, size_t):
    """corner REAL PHOTO card (Wikimedia, credited) — slides in and out"""
    def fn(img, t, k, t0):
        a, b = S.T(ref), S.T(until)
        if a is None:
            return
        b = b if b is not None else a + 99
        kin = ease_out(ramp(t, a, a + 0.4)); kk = kin * (1 - ramp(t, b - 0.3, b))
        if kk <= 0:
            return
        cw, ch = size_w if WIDE else size_t
        x, y = pos_w if WIDE else pos_t
        x += (1 - kin) * W * 0.6
        put(img, S.photo_card(photo, cw, ch, 1.0 + 0.04 * min(1.0, (t - a) / 3)), x, y, kk)
        pill_xy(img, tag, 26, YELLOW, x, y - ch / 2 + 6, kk)
        cr = S.cred_text(photo)
        if cr:
            sp = rich_sprite(cr, 15, 650, 4)
            put(img, sp, x, y + ch / 2 + 22, 0.9 * kk, min(1, (cw + 20) / sp.width))
    return fn


def timer100(img, t, k, t0):
    """line 8: a 100-second ring that fills, and a rifle counter ticking up"""
    a = t0
    cx, cy = (W * 0.5, H * 0.80) if WIDE else (W * 0.5, 1430)
    r = 92 if WIDE else 110
    q = ((t - a) * 0.75) % 1.0                         # one 'cycle' ≈ 1.33 s on screen
    n = 1 + int((t - a) * 0.75)
    s = Image.new("RGBA", (2 * r + 60, 2 * r + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    c = r + 30
    d.ellipse((c - r - 14, c - r - 14, c + r + 14, c + r + 14), fill=(6, 18, 46, 220))
    d.arc((c - r, c - r, c + r, c + r), 0, 360, fill=(255, 255, 255, 60), width=14)
    d.arc((c - r, c - r, c + r, c + r), -90, -90 + 360 * q, fill=YELLOW + (255,), width=14)
    put(img, s, cx, cy, k)
    put(img, rich_sprite("{y}100 s", 46 if WIDE else 54, 900, 6), cx, cy - 10, k)
    put(img, rich_sprite(f"rifle #{n}", 24 if WIDE else 28, 800, 4), cx, cy + 38, k)


def compare(img, t, k, t0):
    """line 11 (long): length bars to scale (without buttstock)"""
    rows = [("Purani rifle (bina butt)", 960, "960 mm", (150, 160, 180), 0.4),
            ("SHER (bina butt)", 705, "705 mm", YELLOW, 0.9)]
    x0 = W * 0.18 if WIDE else 90
    full = (W * 0.62) if WIDE else 760
    y = H * 0.52 if WIDE else 1100
    d = ImageDraw.Draw(img)
    for i, (name, v, txt, col, dt) in enumerate(rows):
        kk = k * ease_out(ramp(t, t0 + dt, t0 + dt + 0.6))
        if kk <= 0:
            continue
        yy = y + i * (130 if WIDE else 150)
        w = full * v / 960 * kk
        sp = rich_sprite(name, 30 if WIDE else 34, 800, 5)
        put(img, sp, x0 + sp.width / 2, yy - 40, kk)
        d.rounded_rectangle((x0, yy, x0 + max(w, 30), yy + 46), 23, fill=col + (255,))
        put(img, rich_sprite(txt, 30 if WIDE else 34, 900, 5), x0 + max(w, 30) + (90 if WIDE else 80), yy + 23, kk)


def indig(img, t, k, t0):
    """line 7: indigenous content bar 5% (2023) → 100% (2026)"""
    q = ease(ramp(t, t0 + 1.7, t0 + 4.4))
    v = 5 + 95 * q
    yr = 2023 + int(round(3 * q))
    x0, x1 = (W * 0.22, W * 0.78) if WIDE else (110, 970)
    y = H * 0.80 if WIDE else 1450
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0 - 8, y - 8, x1 + 8, y + 58), 34, fill=(6, 18, 46, int(215 * k)))
    d.rounded_rectangle((x0, y, x1, y + 50), 25, fill=(255, 255, 255, int(45 * k)))
    xm = x0 + (x1 - x0) * v / 100
    d.rounded_rectangle((x0, y, max(xm, x0 + 50), y + 50), 25, fill=(GREEN if v > 99 else ORANGE) + (int(255 * k),))
    put(img, rich_sprite(f"{v:.0f}% swadeshi", 34 if WIDE else 38, 900, 5), (x0 + x1) / 2, y + 25, k)
    put(img, rich_sprite(f"{yr}", 28 if WIDE else 32, 850, 5), x0 + 40, y - 34, k)


def dust3d(img, t, k, t0):
    S.dust(img, t, 60, 11)
SCENES = [
    # 1 — hook: darkness → spotlight beam snaps on, the rifle swings in; AK-47 photo card; MADE IN INDIA → SHER
    scene(1, ("blender", "ak2_hook", 1, LEAD), items=[
        custom(0.0, dust3d),
        big(1, "AK-47 ki {y}FAMILY{/} ka|naya model…", "top", 80 if WIDE else 84),
        custom((1, 0, 0.2), real_card("ak47_real.jpg", (1, 0, 0.2), (1, 2), "ASLI PHOTO · AK-47",
                                       (1560, 330), (540, 640), (520, 210), (600, 240))),
        stamp((1, 2), "MADE IN INDIA", ORANGE, P((960, 900), (540, 1450)), 720, 150, until=(1, 4)),
        stamp((1, 4), "'SHER'", YELLOW, P((960, 900), (540, 1450)), 560, 180),
    ], src=V3D),
    # 2 — the real AK-203 (photo card)
    scene(2, ("photo", "ak203_real.jpg"), items=[
        big(2, "AK-203 {y}'SHER'", "top", 92),
        photo_item(2, "ak203_real.jpg", "center", size=P((1300, 600), (1000, 462)), label="ASLI PHOTO · AK-203"),
        pill((2, 1), "Kalashnikov family ka SABSE NAYA model", "bottom", 44, CYAN),
    ], src="Photo: AK-203 on display (Wikimedia Commons)"),
    # 3 (long) — the AK family
    scene(3, ("color",), items=[
        big(3, "AK = {y}Avtomat Kalashnikova", "top", 70),
        photo_item(3, "ak47_real.jpg", P((560, 560), (540, 900)), size=P((760, 300), (820, 330)), label="AK-47 (1947)"),
        panel((3, 2), "AK FAMILY", [((3, 2), "AK-47", ORANGE), ((3, 2, 1.0), "AK-74", CYAN), ((3, 3), "AK-12", CYAN),
                                    ((3, 4), "AK-200 series: AK-203", YELLOW)], P((1420, 560), (540, 1400)), 520),
    ], src="Kalashnikov family · AK = Avtomat Kalashnikova"),
    # 4 — map: India → Uttar Pradesh → Korwa, Amethi
    scene(4, "map", cam=[(4, INDIA), ((4, 0, 0.5), UP_V), (("end", 4), UP_V)], items=[
        fill((4, 0, 0.3), "Uttar Pradesh", ORANGE, "UTTAR PRADESH"),
        dot((4, 0, 1.6), "KORWA · AMETHI", *AMETHI, YELLOW, 70, 34, pin=True, ring=True),
        big(4, "Kahan banti hai?", "top", 76),
        pill((4, 1), "Korwa factory · Amethi (UP)", "bottom", 46, YELLOW),
    ], src="Map: Natural Earth (India's official view) · IRRPL"),
    # 5 (long) — map: Russia ↔ India joint venture
    scene(5, "map", cam=[(5, AMETHI_V), ((5, 0, 0.5), WORLD_V), (("end", 5), WORLD_V)], items=[
        dot((5, 0, 0.4), "AMETHI", *AMETHI, YELLOW, 56, 30, ring=True),
        dot((5, 0, 0.7), "RUSSIA", *MOSCOW, CYAN, -56, 30),
        line((5, 0, 0.9), [MOSCOW, (58.0, 40.0), (72.0, 32.0), AMETHI], CYAN, 7, 1.4, dash=16),
        big(5, "{y}IRRPL{/} (2019)", "top", 92),
        pill((5, 0, 2.0), "India + Russia JOINT VENTURE", "bottom", 46, CYAN),
    ], src="PIB: IRRPL set up in 2019 under an India–Russia Inter-Governmental Agreement"),
    # 6 — PIB: handover on 12 Dec 2026
    scene(6, ("photo", "pib_handover.jpg"), items=[
        big(6, "{y}12 DEC 2026", "top", 92),
        photo_item(6, "pib_handover.jpg", "center", size=P((1240, 640), (1000, 516)), label="Raksha Mantri ko saunpi gayi"),
        stamp((6, 1), "PEHLI 100% SWADESHI SHER", GREEN, "bottom", 860, 140),
    ], src="Photo + facts: PIB (Ministry of Defence), Amethi, 12 Dec 2026"),
    # 7 — exploded view: parts snap in under tricolour light; indigenous bar 5% → 100%; ~100 MSMEs
    scene(7, ("blender", "ak2_parts", 7, LEAD), items=[
        custom(0.0, dust3d),
        big(7, "3 saal mein: {y}5% → 100%", "top", 76),
        custom(7, indig),
        custom((7, 0, 0.9), label3d("ak2_parts", 7, (7, 0, 0.9), G.PT["magazine"], "INDIAN", GREEN, 0, part="magazine",
                                    until=(7, 2))),
        custom((7, 0, 1.8), label3d("ak2_parts", 7, (7, 0, 1.8), G.PT["stock"], "INDIAN", GREEN, -60, part="stock",
                                    until=(7, 2))),
        custom((7, 0, 2.8), label3d("ak2_parts", 7, (7, 0, 2.8), G.PT["barrel"], "INDIAN", GREEN, -60, part="barrel",
                                    until=(7, 2))),
        pill((7, 2), "~100 Indian MSMEs ne parts banaye", "top2", 44, WHITE),
    ], src="PIB: indigenous content ~5% → 100% in 3 years · " + V3D),
    # 8 — macro slide along the rifle → hero: 76/76 tests + 15,000 rounds
    scene(8, ("blender", "ak2_test", 8, LEAD), items=[
        custom(0.0, dust3d),
        big(8, "{g}76/76{/} TESTS PASS", "top", 84),
        stamp((8, 0, 1.6), "PASS", GREEN, "top2", 340, 130, until=(8, 1)),
        count((8, 1), 15000, "{:,.0f} rounds", "bottom", 76, YELLOW),
        pill((8, 1, 0.9), "life-cycle testing", "bottom2", 40, WHITE),
    ], src="PIB: 76 prescribed technical tests · 15,000-round life-cycle testing · " + V3D),
    # 9–10 (long) — hero turntable: the order, then 'every 100 seconds'
    scene(9, ("blender", "ak2_turn", 9, LEAD), items=[
        custom(0.0, dust3d),
        big(9, "{y}6 LAKH+{/} rifles ka order", "top", 72, until=10),
        count((9, 1), 5200, "~₹{:,.0f} crore", "top2", 70, YELLOW, until=10),
        big(10, "Har {y}100 SECOND{/} mein 1 rifle*", "top", 66),
        pill((10, 0, 0.6), "*company ke mutabik · target", "top2", 34, WHITE),
        custom((10, 0, 0.3), timer100),
    ], src="MoD contract Dec 2021 (6,01,427 rifles) · " + V3D),
    # 11 (long) — lighter + smaller
    scene(11, ("color",), items=[
        big(11, "Wazan sirf {y}~3.5 kg", "top", 84),
        custom((11, 0, 0.2), compare),
        pill(("end", 11), "Lengths bina buttstock ke", "bottom", 32, WHITE),
    ], src="PIB (weight) · IRRPL (lengths)"),
    # 12 (long) — range
    scene(12, ("photo", "ak203_real.jpg"), items=[
        photo_item(12, "ak203_real.jpg", "center", size=P((1200, 554), (1000, 462))),
        big(12, "Effective range {y}~800 m", "top", 80),
    ], src="IRRPL"),
    # 13 (long) — Army trials next, then large-scale production
    scene(13, ("blender", "ak2_trials", 13, LEAD), items=[
        custom(0.0, dust3d),
        big(13, "Ab {y}ARMY TRIALS", "top", 84),
        stamp((13, 3), "PHIR BADA PRODUCTION", ORANGE, "bottom", 760, 150),
    ], src="PIB · " + V3D),
    # 14/15 — exam question (answer only in the long video)
    scene(14 if WIDE else 15, "map", cam=[(0.0, INDIA), (1.0, INDIA)], items=[
        quiz(14, "AK-203 'Sher' Indian Army mein", "kis rifle ki jagah legi?", QUIZ, 1, reveal=17, answer_text="B) INSAS"),
        quiz(15, "AK-203 'Sher' Indian Army mein", "kis rifle ki jagah legi?", QUIZ, 1),
    ], src="Source: Ministry of Defence · Indian Army"),
]
