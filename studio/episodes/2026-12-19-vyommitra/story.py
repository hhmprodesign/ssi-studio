"""Vyommitra — ISRO's half-humanoid robot that flies on Gaganyaan G1 (uncrewed) before the astronauts. Rudra voice 1.1×.
3D = Blender/Cycles shots (blender_vyommitra.py, cameras + timing in vy_cams.py), rendered on GitHub, labelled
"3D illustration" (no free photo of Vyommitra exists, so the robot is NOT a likeness). Real photos (Wikimedia Commons):
ISRO crew module used in the Pad Abort Test (Dean Sumith, CC BY-SA 4.0), LVM3 on the pad (Truckjunction, CC BY-SA 4.0).
Earth in the 3D: NASA Blue Marble (public domain). Quiz answer (B) Bay of Bengal is never said before the reveal."""
from scenes import *          # noqa: F401,F403
import scenes as S
import vy_cams as G

HIGHLIGHT = {}
BORDERS = []
END_CREDIT = ("ISRO · 3D illustration (not a likeness of Vyommitra) · Earth: NASA Blue Marble · Photos: Wikimedia "
              "Commons (Dean Sumith, CC BY-SA 4.0; Truckjunction, CC BY-SA 4.0) · Map: India's official boundary")
V3D = "3D illustration · asli Vyommitra jaisa hubahu nahi · source: ISRO"
LEAD = 0.25


def P(w, t):
    return {"w": w, "t": t}


def _st(line, t):
    a = S.T(line)
    return None if a is None else t - a + LEAD


def _pin(shot, line, t, P3, lead=None):
    a = S.T(line)
    tt = None if a is None else t - a + (LEAD if lead is None else lead)
    if tt is None:
        return None
    return G.project(shot, max(0.0, min(tt, G.SHOTS[shot][0])), P3, W, H)


def _clampx(x, m=220):
    return min(max(x, m), W - m)


def label3d(shot, line, ref, P3, text, col, dy=-60, size=None, until=None, lead=None):
    """a pill pinned to a 3D point of the robot (follows the camera)"""
    def fn(img, t, k, t0):
        r = S.T(ref)
        if r is None:
            return
        kk = ramp(t, r, r + 0.35)
        u = S.T(until) if until is not None else None
        if u is not None:
            kk *= 1 - ramp(t, u - 0.3, u)
        pr = _pin(shot, line, t, P3, lead)
        if kk > 0 and pr and -50 < pr[1] < H + 50:
            pill_xy(img, text, size or (38 if WIDE else 44), col, _clampx(pr[0]), pr[1] + dy, kk)
    return fn


def real_card(photo, ref, until, tag, pos_w, pos_t, size_w, size_t, slide=1):
    """small corner REAL PHOTO card (Wikimedia, credited) — slides in and out, never covers the robot"""
    def fn(img, t, k, t0):
        a, b = S.T(ref), S.T(until)
        if a is None:
            return
        b = b if b is not None else a + 99
        kin = ease_out(ramp(t, a, a + 0.4)); kout = 1 - ramp(t, b - 0.3, b)
        kk = kin * kout
        if kk <= 0:
            return
        cw, ch = size_w if WIDE else size_t
        x, y = pos_w if WIDE else pos_t
        z = 1.0 + 0.05 * min(1.0, max(0.0, t - a) / 4.0)
        x += slide * (1 - kin) * (W * 0.6)
        put(img, S.photo_card(photo, cw, ch, z), x, y, kk)
        sp_t = rich_sprite(tag, 26, 800, 4)
        pill_xy(img, tag, 26, YELLOW, x - cw / 2 + min(cw / 2, sp_t.width / 2 + 30), y - ch / 2 + 6, kk)
        cr = S.cred_text(photo)
        if cr:
            sp = rich_sprite(cr, 15, 650, 4)
            put(img, sp, x, y + ch / 2 + 24, 0.9 * kk, min(1, (cw + 20) / sp.width))
    return fn


def big_card(photo, ref, tag):
    """line 8, wide cut: the LVM3 photo as a large centred card over a dark background (portrait photo)"""
    def fn(img, t, k, t0):
        a = S.T(ref)
        if a is None:
            return
        kk = ease_out(ramp(t, a, a + 0.4))
        z = 1.0 + 0.06 * min(1.0, max(0.0, t - a) / 3.0)
        cw, ch = (520, 780) if WIDE else (720, 1080)
        put(img, S.photo_card(photo, cw, ch, z), W * 0.5, H * 0.56, kk)
        pill_xy(img, tag, 26, YELLOW, W * 0.5, H * 0.56 - ch / 2 + 6, kk)
        cr = S.cred_text(photo)
        if cr:
            put(img, rich_sprite(cr, 15, 650, 4), W * 0.5, H * 0.56 + ch / 2 + 22, 0.9 * kk)
    return fn


W0, HZ = G.WAIST, G.HEAD_Z
INDIA = P(V(82.0, 17.0, 30, 68, 0), V(82.0, 17.0, 24, 68, 0))
QUIZ = ("Arabian Sea", "Bay of Bengal", "Pacific Ocean", "Chilika Lake")

SCENES = [
    # 1 — hook: dark cabin, the robot's eyes power on, the head lifts; Earth through the window
    scene(1, ("blender", "vy_hook", 1, LEAD), items=[
        *([big(1, "Insaan se {y}PEHLE…", "top", 80),
           pill((1, 1), "ek ROBOT jaayega SPACE mein!", "top2", 52, CYAN)] if WIDE else
          [big(1, "Insaan se {y}PEHLE…", P((0, 0), (540, 360)), 92),
           pill((1, 1), "ek ROBOT jaayega SPACE mein!", P((0, 0), (540, 500)), 54, CYAN)]),
    ], src=V3D),
    # 2–3 — the robot: name, half-humanoid, no legs, bends forward + sideways
    scene(2, ("blender", "vy_robot", 2, LEAD), items=[
        big(2, "{y}VYOMMITRA", "top", 96),
        pill((2, 1), "VYOM = space  ·  MITRA = dost", "top2", 46, CYAN, until=(3, 0)),
        stamp((3, 0), "HALF-HUMANOID", YELLOW, "top2", 640, 140, until=(3, 2)),
        custom((3, 1), label3d("vy_robot", 2, (3, 1), (0.0, 0.0, HZ + 0.22), "SIR", WHITE, -20, until=(3, 2, 2.2))),
        custom((3, 1, 0.5), label3d("vy_robot", 2, (3, 1, 0.5), (0.0, -0.14, W0 + 0.38), "DHAD", WHITE, 0, until=(3, 2, 2.2))),
        custom((3, 1, 1.0), label3d("vy_robot", 2, (3, 1, 1.0), (-0.27, -0.05, W0 - 0.05), "HAATH", WHITE, 0, until=(3, 2, 2.2))),
        custom((3, 2), label3d("vy_robot", 2, (3, 2), (0.0, 0.0, 0.4), "PAIR NAHI", RED, 0, until=(3, 2, 2.2))),
        pill((3, 2, 1.4), "Aage + SIDE mein jhuk sakti hai", "top2", 44, YELLOW),
    ], src=V3D),
    # 4–5 — talks, recognises people, answers; turns, presses a switch, life-support screens light up
    scene(4, ("blender", "vy_panel", 4, LEAD), items=[
        big(4, "Hindi + English {y}BOLTI{/} hai", "top", 72),
        pill((4, 1), "Insaano ko PEHCHAANTI hai", "top2", 44, CYAN, until=(5, 0)),
        pill((4, 1, 1.6), "Sawaalon ke JAWAB deti hai", "bottom", 44, YELLOW, until=(5, 0)),
        big(5, "{y}SWITCH PANEL{/} chalaati hai", "top", 70),
        pill((5, 1), "LIFE SUPPORT par nazar · O2 · CO2 · Temp", "bottom", 40, GREEN),
    ], src=V3D),
    # 6 — Gaganyaan orbital module over India + the REAL crew module (corner card)
    scene(6, ("blender", "vy_orbit", 6, LEAD), items=[
        big(6, "GAGANYAAN {y}G1", "top", 92),
        pill((6, 0, 1.4), "Pehli BINA-CREW udaan", "top2", 48, CYAN),
        custom((6, 0, 1.0), real_card("crew_module_real.jpg", (6, 0, 1.0), (6, 1, 1.6), "ASLI PHOTO · ISRO crew module",
                                       (1600, 720), (540, 1060), (400, 462), (470, 543))),
        pill((6, 1), "Astronauts se PEHLE sab TEST!" if WIDE else "JAWAB: astronauts se PEHLE sab TEST!", "bottom", 44, YELLOW),
    ], src="3D illustration · Earth: NASA Blue Marble · photo: test crew module (Pad Abort Test)"),
    # 7 (long) — launch → parachutes → splashdown (sea not named) + REAL LVM3 photo
    scene(7, ("blender", "vy_splash", 7, LEAD), items=[
        big(7, "HLVM3 · {y}SRIHARIKOTA", "top", 76),
        custom((7, 0, 0.2), real_card("lvm3_real.jpg", (7, 0, 0.2), (7, 1, 0.4), "ASLI PHOTO · LVM3 rocket",
                                       (1620, 600), (300, 1250), (300, 450), (300, 450))),
        pill((7, 1), "3 PARACHUTE → samundar mein SPLASHDOWN", "top2", 40, CYAN),
        pill((7, 1, 2.2), "NAVY nikaalegi", "bottom", 48, YELLOW),
    ], src="3D illustration · ISRO G1 mission profile"),
    # 8 — launch date not fixed: the real LVM3 photo
    scene(8, ("color",), items=[
        custom(8, big_card("lvm3_real.jpg", 8, "ASLI PHOTO · LVM3 · Sriharikota")),
        big(8, "Launch {y}JALD…", "top", 88),
        stamp((8, 1), "DATE: ABHI TAY NAHI", RED, P((960, 960), (540, 1560)), 720, 150),
    ], src="ISRO: G1 ki launch date abhi tay nahi (Dec 2026)"),
    # 9–12 — exam question (answer only in the long video)
    scene(9 if WIDE else 10, "map", cam=[(0.0, INDIA), (1.0, INDIA)], items=[
        quiz(9, "Gaganyaan G1 crew module", "kahan splashdown karega?", QUIZ, 1,
             reveal=12, answer_text="B) Bay of Bengal"),
        quiz(10, "Gaganyaan G1 crew module", "kahan splashdown karega?", QUIZ, 1),
    ], src="Source: ISRO"),
    # ── Short v2 (13 Dec): open on the legless robot bending (most surprising beat), then the open question ──
    # 15 — hook: vy_robot from 6.4 s (forward bend 7.0–8.1, side bend 8.5–9.8)
    scene(15, ("blender", "vy_robot", 15, 6.0), items=[
        big(15, "ISRO pehle ek", P((0, 0), (540, 300)), 80),
        big(15, "{y}ROBOT{/} bhej raha hai…", P((0, 0), (540, 410)), 96),
        stamp((15, 0, 0.5), "PAIR HI NAHI!", RED, P((0, 0), (540, 1380)), 720, 190),
    ], src=V3D),
    # 16 — the name + the open loop (answered on line 6): the robot powers on
    scene(16, ("blender", "vy_hook", 16, 0.1), items=[
        big(16, "{y}VYOMMITRA", P((0, 0), (540, 330)), 100),
        big((16, 1), "Par insaan se PEHLE", P((0, 0), (540, 1380)), 78),
        big((16, 1), "{y}ROBOT KYUN?", P((0, 0), (540, 1490)), 120, pulse=True),
    ], src=V3D),
]
