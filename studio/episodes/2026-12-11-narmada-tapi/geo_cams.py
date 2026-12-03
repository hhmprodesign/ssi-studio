"""Shared geometry + timing + cameras for the Narmada–Tapi Blender shots (no bpy here, so story.py can import it
to place labels exactly where blender_geo.py puts things).

World units ≈ km (3D illustration, not to scale): x = EAST, y = NORTH, z = up. West is -x.
  nt_rift      — a plateau block cracks along two faults; the middle strip sinks (rift valley / graben) and a river
                 fills the trough and runs WEST. Horsts: Vindhya (north), Satpura (south).
  nt_himalaya  — the Himalaya rises in the north; the plateau's northern part breaks and sinks in two troughs
                 (Narmada, Tapi) and water runs west along them."""
import math

FPS = 30

# shot → (seconds, vertical fov per aspect)
SHOTS = {
    "nt_rift": (10.5, {"16:9": 40.0, "9:16": 58.0}),
    "nt_himalaya": (6.8, {"16:9": 42.0, "9:16": 60.0}),
}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}

# ── nt_rift geometry ───────────────────────────────────────────────────
R_X0, R_X1 = -34.0, 12.0          # block runs west (-x) → east face at x = R_X1 (towards the camera)
R_Y = 15.0                        # half width (north-south)
R_G = 3.6                         # graben half width
R_BOT = -10.0
R_SINK = 3.2
R_T_CRACK = (0.55, 1.0)           # faults appear
R_T_SINK = (0.9, 2.9)             # middle strip sinks
R_T_WATER = (2.7, 4.9)            # river runs from the east end to the west


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def ramp(t, a, b):
    return _e((t - a) / max(b - a, 1e-6))


def rift_sink(t):
    return -R_SINK * ramp(t, *R_T_SINK)


def rift_water(t):
    return ramp(t, *R_T_WATER)


# ── nt_himalaya geometry ───────────────────────────────────────────────
H_X0, H_X1 = -30.0, 26.0
H_BOT = -7.0
H_STRIPS = [  # (name, y0, y1, sink depth, sink start, sink end) — south → north
    ("south", -22.0, -7.6, 0.0, 0, 0),
    ("tapi", -7.6, -4.6, 1.9, 2.6, 3.9),
    ("satpura", -4.6, -0.2, 0.0, 0, 0),
    ("narmada", -0.2, 3.8, 2.7, 2.2, 3.6),
    ("vindhya", 3.8, 8.0, 0.0, 0, 0),
]
H_MTN = (8.0, 26.0)               # Himalaya block (y range)
H_MTN_PEAK = 9.5
H_T_RISE = (0.15, 2.3)
H_T_WATER = (3.6, 5.6)


def him_rise(t):
    return 0.06 + 0.94 * ramp(t, *H_T_RISE)


def him_sink(strip, t):
    _, _, _, d, a, b = strip
    return -d * ramp(t, a, b) if d else 0.0


def him_water(t):
    return ramp(t, *H_T_WATER)


# ── cameras ────────────────────────────────────────────────────────────
def _lerp(a, b, q):
    return tuple(x + (y - x) * q for x, y in zip(a, b))


def _shake(t, a, b, amp):
    k = math.sin(math.pi * min(1, max(0, (t - a) / (b - a)))) if a <= t <= b else 0.0
    return (amp * k * math.sin(t * 61.0), amp * k * math.sin(t * 47.0 + 1.3), amp * k * 0.6 * math.sin(t * 53.0 + 2.1))


def cam_at(shot, t, aspect="16:9"):
    """→ (position, target) at t seconds into the shot."""
    dur = SHOTS[shot][0]
    q = _e(t / dur)
    tall = aspect == "9:16"
    if shot == "nt_rift":
        if tall:
            p0, p1 = (50.0, -17.0, 31.0), (46.0, -23.0, 28.0)
            g0, g1 = (-6.0, 0.0, -1.0), (-7.0, 0.0, -1.5)
        else:
            p0, p1 = (33.0, -11.0, 12.5), (30.0, -16.0, 11.5)
            g0, g1 = (-6.0, 0.0, -3.4), (-7.0, 0.0, -3.6)
        pos, tgt = _lerp(p0, p1, q), _lerp(g0, g1, q)
        s = _shake(t, *R_T_SINK, 0.18)
        return tuple(a + b for a, b in zip(pos, s)), tgt
    if shot == "nt_himalaya":
        if tall:
            p0, p1 = (10.0, -50.0, 52.0), (6.0, -46.0, 48.0)
            g0, g1 = (-1.0, 4.0, -1.0), (-3.0, 4.0, -1.0)
        else:
            p0, p1 = (12.0, -33.0, 31.0), (8.0, -30.0, 28.0)
            g0, g1 = (-1.0, 4.5, -1.5), (-3.0, 4.5, -1.5)
        pos, tgt = _lerp(p0, p1, q), _lerp(g0, g1, q)
        s = _shake(t, 2.2, 3.9, 0.22)
        return tuple(a + b for a, b in zip(pos, s)), tgt
    raise KeyError(shot)


def project(shot, t, P, w, h):
    """3D point → screen (x, y) for a w×h frame, matching the Blender camera (vertical fit). None if behind."""
    aspect = "16:9" if w > h else "9:16"
    pos, tgt = cam_at(shot, t, aspect)
    fov = SHOTS[shot][1][aspect]
    f = [tgt[i] - pos[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); f = [c / n for c in f]
    r = [f[1], -f[0], 0.0]; n = math.sqrt(sum(c * c for c in r)); r = [c / n for c in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [P[i] - pos[i] for i in range(3)]
    z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.1:
        return None
    sy = math.tan(math.radians(fov) / 2); sx = sy * w / h
    px = sum(v[i] * r[i] for i in range(3)) / z / sx; py = sum(v[i] * u[i] for i in range(3)) / z / sy
    return (px + 1) / 2 * w, (1 - py) / 2 * h
