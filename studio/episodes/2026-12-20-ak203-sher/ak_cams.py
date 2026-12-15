"""Camera paths + timings for the AK-203 'Sher' Blender shots (no bpy, so story.py can import it for labels).
3D illustration of the rifle, built from simple parts traced from a real AK-203 side photo (not a CAD model).

Studio set (metres): rifle centred at the origin, muzzle towards +x, top towards +z, left side (the side shown in
photos) facing −y. Dark cyclorama behind (+y) and a glossy floor at z = FLOOR. No firing, no people.

9:16 (v2, 15 Dec 2026): the camera is rolled so the rifle runs DIAGONALLY across the tall frame and sits closer,
so it fills the Short instead of being a thin band (ROLL / NEAR per shot)."""
import math

FPS = 30
FLOOR = -0.32

SHOTS = {                         # seconds, horizontal fov (deg)
    "ak2_hook": (6.8, 36.0),       # darkness → spotlight beam snaps on, rifle swings into the light, camera pushes in
    "ak2_parts": (9.0, 44.0),      # exploded parts snap together one by one under saffron / white / green rim light
    "ak2_test": (7.6, 34.0),       # macro slide along the rifle (shallow focus) → pull back to the hero angle
    "ak2_turn": (11.8, 40.0),      # long only: hero turntable for the order + '100 seconds' lines
    "ak2_trials": (9.0, 38.0),     # long only: low angle push-in, warm/cool rim light ("Army trials")
}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}
ROLL = {"ak2_hook": -24.0, "ak2_parts": -20.0, "ak2_test": -26.0, "ak2_turn": -24.0, "ak2_trials": -22.0}   # 9:16 only
NEAR = {"ak2_hook": 0.88, "ak2_parts": 0.86, "ak2_test": 0.84, "ak2_turn": 0.80, "ak2_trials": 0.82}        # 9:16 only

SWEEP = (1.2, 3.4)               # ak_hook: a thin light strip runs stock → muzzle after the beam
BEAM_ON = 0.35                    # ak_hook: the spotlight snaps on
ASSEMBLE = (0.5, 6.0)             # ak_parts: parts fly in (staggered) inside this window
SNAP_DUR = 0.55                   # each part's flight time (accelerates into place → 'snap')
TURN_DEG = (-30.0, 38.0)          # ak_turn: rifle yaw over the shot

EXPLODE = {
    "stock": (-0.16, 0.0, 0.16),
    "cover": (0.0, 0.0, 0.22),
    "rail": (0.02, 0.0, 0.32),
    "handguard": (0.06, 0.0, 0.19),
    "barrel": (0.14, 0.0, 0.10),
    "frontsight": (0.20, 0.0, 0.20),
    "muzzle": (0.26, 0.0, 0.02),
    "magazine": (0.02, 0.0, -0.22),
    "grip": (-0.08, 0.0, -0.20),
    "receiver": (0.0, 0.0, 0.0),
}
ORDER = ["receiver", "grip", "magazine", "stock", "cover", "handguard", "barrel", "frontsight", "muzzle", "rail"]
STEP = (ASSEMBLE[1] - ASSEMBLE[0] - SNAP_DUR) / (len(ORDER) - 1)

PT = {
    "stock": (-0.36, -0.03, -0.02),
    "receiver": (-0.05, -0.03, 0.0),
    "magazine": (0.03, -0.02, -0.17),
    "grip": (-0.17, -0.02, -0.12),
    "barrel": (0.32, -0.02, 0.02),
    "muzzle": (0.44, -0.02, 0.02),
    "handguard": (0.15, -0.035, 0.02),
}


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(x + (y - x) * q for x, y in zip(a, b))


def snap_time(name):
    return ASSEMBLE[0] + ORDER.index(name) * STEP + SNAP_DUR


def part_t(name, t):
    """0 = exploded, 1 = in place (ak_parts). Ease-in (accelerating) so each part SNAPS into place."""
    a = snap_time(name) - SNAP_DUR
    q = min(1.0, max(0.0, (t - a) / SNAP_DUR))
    return q ** 2.2


def yaw(shot, t):
    T = SHOTS[shot][0]
    if shot == "ak2_turn":
        return math.radians(TURN_DEG[0] + (TURN_DEG[1] - TURN_DEG[0]) * (t / T))
    if shot == "ak2_parts":
        return math.radians(-14 + 12 * _e(t / T))
    if shot == "ak2_hook":
        return math.radians(-62 + 50 * _e((t - 0.2) / 3.4))
    if shot == "ak2_test":
        return math.radians(-6 - 10 * _e((t - 4.6) / 2.6))
    return 0.0


def _cam(shot, t):
    T = SHOTS[shot][0]
    if shot == "ak2_hook":
        q = _e(t / T)
        return _lerp((0.10, -1.95, 0.42), (0.02, -1.38, 0.16), q), _lerp((0.10, 0.0, 0.0), (0.02, 0.0, -0.03), q)
    if shot == "ak2_parts":
        q = _e(t / T)
        return _lerp((0.12, -1.75, 0.26), (-0.02, -1.50, 0.12), q), (0.04, 0.0, -0.01)
    if shot == "ak2_test":
        if t < 4.6:                                     # macro slide: stock → receiver → handguard → muzzle
            q = _e(t / 4.6)
            x = -0.30 + 0.60 * q
            return (x - 0.05, -0.36, 0.07), (x + 0.10, 0.0, 0.0)
        q = _e((t - 4.6) / 2.6)
        return _lerp((0.25, -0.36, 0.07), (0.06, -1.40, 0.18), q), _lerp((0.40, 0.0, 0.0), (0.03, 0.0, -0.02), q)
    if shot == "ak2_turn":
        q = t / T
        return _lerp((0.00, -1.55, 0.22), (0.05, -1.42, 0.16), q), (0.03, 0.0, -0.03)
    if shot == "ak2_trials":
        q = _e(t / T)
        return _lerp((-0.70, -1.55, -0.20), (-0.25, -1.05, -0.08), q), _lerp((0.05, 0.0, -0.02), (0.12, 0.0, 0.0), q)
    raise KeyError(shot)


def macro(shot, t):
    return shot == "ak2_test" and t < 4.6


def cam_at(shot, t, tall=False):
    pos, tgt = _cam(shot, t)
    if tall and not macro(shot, t):
        k = NEAR[shot]
        if shot == "ak2_test":                           # blend NEAR in during the pull-back (no jump)
            k = 1 + (k - 1) * _e((t - 4.6) / 2.6)
        pos = tuple(tgt[i] + (pos[i] - tgt[i]) * k for i in range(3))
    return pos, tgt


def roll(shot, t, tall=False):
    if not tall:
        return 0.0
    r = ROLL[shot]
    if shot == "ak2_test":                               # macro part stays level; roll in during the pull-back
        r *= _e((t - 4.6) / 2.2)
    return math.radians(r)


def rot_point(shot, t, P):
    a = yaw(shot, t)
    c, s = math.cos(a), math.sin(a)
    return (P[0] * c - P[1] * s, P[0] * s + P[1] * c, P[2])


def project(shot, t, P, w, h):
    """3D point (rifle frame) → screen. SHOTS fov is the HORIZONTAL fov in both aspects (camera sensor_fit HORIZONTAL);
    in 9:16 the camera is closer (NEAR) and rolled (ROLL)."""
    tall = h > w
    P = rot_point(shot, t, P)
    pos, tgt = cam_at(shot, t, tall)
    fov = math.radians(SHOTS[shot][1])
    f = [tgt[i] - pos[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); f = [c / n for c in f]
    r = [f[1], -f[0], 0.0]; n = math.sqrt(sum(c * c for c in r)); r = [c / n for c in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [P[i] - pos[i] for i in range(3)]
    z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.01:
        return None
    X = sum(v[i] * r[i] for i in range(3)) / z
    Y = sum(v[i] * u[i] for i in range(3)) / z
    a = -roll(shot, t, tall)
    X, Y = X * math.cos(a) - Y * math.sin(a), X * math.sin(a) + Y * math.cos(a)
    sx = math.tan(fov / 2); sy = sx * h / w
    return (X / sx + 1) / 2 * w, (1 - Y / sy) / 2 * h
