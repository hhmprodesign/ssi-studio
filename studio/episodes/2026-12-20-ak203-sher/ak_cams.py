"""Camera paths + timings for the AK-203 'Sher' Blender shots (no bpy, so story.py can import it for labels).
3D illustration of the rifle, built from simple parts traced from a real AK-203 side photo (not a CAD model).

Studio set (metres): rifle centred at the origin, muzzle towards +x, top towards +z, left side (the side shown in
photos) facing −y. Dark cyclorama behind (+y) and a glossy floor at z = FLOOR. No firing, no people."""
import math

FPS = 30
FLOOR = -0.32

SHOTS = {
    "ak_hook": (6.6, 38.0),      # dark → a light strip sweeps along the rifle, camera glides muzzle → 3/4 hero
    "ak_parts": (7.4, 46.0),     # exploded parts fly in and lock together (each part = "Made in India")
    "ak_turn": (11.8, 40.0),     # hero turntable for the order + "every 100 s" lines
    "ak_trials": (8.6, 38.0),    # long only: low angle push-in, warm/cool rim light ("Army trials")
}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}

SWEEP = (0.2, 2.6)               # ak_hook: light strip travels from the stock to the muzzle
ASSEMBLE = (0.5, 4.6)            # ak_parts: parts fly in (staggered) inside this window
TURN_DEG = (-30.0, 38.0)         # ak_turn: rifle yaw over the shot

# exploded offsets for ak_parts (part name → offset in metres)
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

# 3D points for labels (rifle frame, before turntable yaw)
PT = {
    "stock": (-0.36, -0.03, -0.02),
    "receiver": (-0.05, -0.03, 0.0),
    "magazine": (0.03, -0.02, -0.17),
    "barrel": (0.32, -0.02, 0.02),
    "muzzle": (0.44, -0.02, 0.02),
}


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(x + (y - x) * q for x, y in zip(a, b))


def part_t(name, t):
    """0 = exploded, 1 = in place (ak_parts)"""
    i = ORDER.index(name)
    a = ASSEMBLE[0] + i * 0.32
    return _e((t - a) / 0.9)


def yaw(shot, t):
    if shot == "ak_turn":
        return math.radians(TURN_DEG[0] + (TURN_DEG[1] - TURN_DEG[0]) * (t / SHOTS[shot][0]))
    if shot == "ak_parts":
        return math.radians(-12 + 10 * _e(t / SHOTS[shot][0]))
    return 0.0


def cam_at(shot, t):
    T = SHOTS[shot][0]
    if shot == "ak_hook":
        q = _e(t / T)
        return (_lerp((0.95, -0.62, 0.06), (0.28, -1.30, 0.20), q),
                _lerp((0.30, 0.0, 0.00), (0.02, 0.0, -0.03), q))
    if shot == "ak_parts":
        q = _e(t / T)
        return (_lerp((0.12, -1.75, 0.26), (-0.02, -1.50, 0.12), q), (0.04, 0.0, -0.01))
    if shot == "ak_turn":
        q = t / T
        return (_lerp((0.00, -1.55, 0.22), (0.05, -1.42, 0.16), q), (0.03, 0.0, -0.03))
    if shot == "ak_trials":
        q = _e(t / T)
        return (_lerp((-0.70, -1.55, -0.20), (-0.25, -1.05, -0.08), q), _lerp((0.05, 0.0, -0.02), (0.12, 0.0, 0.0), q))
    raise KeyError(shot)


def rot_point(shot, t, P):
    a = yaw(shot, t)
    c, s = math.cos(a), math.sin(a)
    return (P[0] * c - P[1] * s, P[0] * s + P[1] * c, P[2])


def project(shot, t, P, w, h):
    """3D point (rifle frame) → screen. SHOTS fov is the HORIZONTAL fov in both aspects (camera sensor_fit HORIZONTAL)."""
    P = rot_point(shot, t, P)
    pos, tgt = cam_at(shot, t)
    fov = math.radians(SHOTS[shot][1])
    f = [tgt[i] - pos[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); f = [c / n for c in f]
    r = [f[1], -f[0], 0.0]; n = math.sqrt(sum(c * c for c in r)); r = [c / n for c in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [P[i] - pos[i] for i in range(3)]
    z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.01:
        return None
    sx = math.tan(fov / 2); sy = sx * h / w     # fov = horizontal in both aspects (the rifle is long and thin)
    px = sum(v[i] * r[i] for i in range(3)) / z / sx; py = sum(v[i] * u[i] for i in range(3)) / z / sy
    return (px + 1) / 2 * w, (1 - py) / 2 * h
