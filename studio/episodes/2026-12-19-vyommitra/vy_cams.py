"""Camera paths + timings for the Vyommitra Blender shots (no bpy, so story.py can import it for labels).
3D illustration — the robot is NOT a likeness of the real Vyommitra (no free photo of her exists); proportions follow
ISRO's description: head, torso, two arms, no legs, mounted on a stand; can bend forward and sideways.

Cabin set (metres): robot on a stand at the origin facing −y, waist pivot at z = WAIST; switch panel to her right
(+x, −y), angled towards her; a window behind her (+y) looking at Earth. Space set: orbital module at the origin
(crew module cone towards +x), Earth below. Sea set: ocean at z = 0, capsule under three main parachutes."""
import math

FPS = 30
WAIST = 0.80                 # stand top
HEAD_Z = WAIST + 0.80        # head centre
PANEL_C = (0.62, -0.42, WAIST + 0.40)

SHOTS = {
    "vy_hook": (3.4, 40.0),      # close on the robot: eyes power on, head lifts to camera; Earth in the window behind
    "vy_robot": (10.6, 38.0),    # name → pull back: head, torso, arms, NO legs; bends forward then sideways
    "vy_panel": (9.7, 42.0),     # looks at camera (speaks) → turns, presses a switch; life-support screens light up
    "vy_orbit": (7.6, 34.0),     # orbital module over India, sun glint, Earth's limb
    "vy_splash": (7.3, 46.0),    # long only: capsule under 3 parachutes → splashdown in the sea
}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}
SET = {"vy_hook": "cabin", "vy_robot": "cabin", "vy_panel": "cabin", "vy_orbit": "space", "vy_splash": "sea"}

# robot motion keys (seconds into the shot)
BEND_FWD = (7.0, 8.1)        # vy_robot: forward bend in/out window
BEND_SIDE = (8.5, 9.8)       # vy_robot: side bend
TURN_PANEL = (5.2, 6.2)      # vy_panel: torso turns to the panel
PRESS = (6.6, 7.3)           # vy_panel: finger reaches the switch
SWITCH_ON = 7.1              # vy_panel: switch + screens light up
EYES_ON = (0.35, 0.8)        # vy_hook: eyes power on


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(x + (y - x) * q for x, y in zip(a, b))


def _keys(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    i = max(j for j in range(len(keys)) if keys[j][0] <= t)
    t0, t1 = keys[i][0], keys[i + 1][0]
    u = (t - t0) / (t1 - t0)

    def cr(k):
        p0 = keys[max(i - 1, 0)][1][k]; p1 = keys[i][1][k]; p2 = keys[i + 1][1][k]; p3 = keys[min(i + 2, len(keys) - 1)][1][k]
        return tuple(0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)
                     for a, b, c, d in zip(p0, p1, p2, p3))
    return cr(0), cr(1)


def cam_at(shot, t):
    if shot == "vy_hook":
        q = _e(t / 3.4)
        return _lerp((0.55, -1.55, HEAD_Z + 0.05), (0.30, -0.95, HEAD_Z - 0.02), q), _lerp((0.0, 0.0, HEAD_Z + 0.02), (0.0, 0.0, HEAD_Z - 0.02), q)
    if shot == "vy_robot":
        k = [(0.0, ((-0.75, -1.05, HEAD_Z + 0.05), (0.0, 0.0, HEAD_Z - 0.1))),
             (3.8, ((-0.35, -1.25, HEAD_Z - 0.05), (0.0, 0.0, HEAD_Z - 0.25))),
             (6.0, ((0.9, -2.6, WAIST + 0.55), (0.0, 0.0, WAIST + 0.25))),
             (10.6, ((1.25, -2.45, WAIST + 0.75), (0.0, 0.0, WAIST + 0.3)))]
        return _keys(k, t)
    if shot == "vy_panel":
        k = [(0.0, ((-0.25, -1.35, HEAD_Z - 0.05), (0.0, 0.0, HEAD_Z - 0.12))),
             (4.6, ((-0.05, -1.15, HEAD_Z - 0.08), (0.0, 0.0, HEAD_Z - 0.15))),
             (6.4, ((-0.55, -0.55, HEAD_Z + 0.15), (0.45, -0.35, WAIST + 0.45))),
             (9.7, ((-0.45, -0.75, HEAD_Z + 0.05), (0.55, -0.40, WAIST + 0.42)))]
        return _keys(k, t)
    if shot == "vy_orbit":
        a = math.radians(-70 + 45 * _e(t / 7.6))
        r = 27.0 - 6.0 * _e(t / 7.6)
        return (r * math.cos(a) - 1.0, r * math.sin(a), 5.0 + 1.0 * math.sin(t * 0.3)), (0.4, 0.0, -2.6)
    if shot == "vy_splash":
        k = [(0.0, ((-40, -48, 66), (0, 0, 76))),
             (3.5, ((-36, -44, 34), (0, 0, 40))),
             (5.6, ((-30, -38, 9), (0, 0, 8))),
             (7.3, ((-28, -34, 5), (0, 0, 1)))]
        return _keys(k, t)
    raise KeyError(shot)


def capsule_z(t):
    """sea shot: crew module height above the water (splashdown at ~5.7 s), then bobbing"""
    if t < 5.7:
        return 66.0 - 66.0 * (t / 5.7) ** 1.05
    return 0.35 * math.sin((t - 5.7) * 3.0) * math.exp(-(t - 5.7) * 0.8)


def project(shot, t, P, w, h):
    pos, tgt = cam_at(shot, t)
    fov = SHOTS[shot][1]
    f = [tgt[i] - pos[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); f = [c / n for c in f]
    r = [f[1], -f[0], 0.0]; n = math.sqrt(sum(c * c for c in r)); r = [c / n for c in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [P[i] - pos[i] for i in range(3)]
    z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.01:
        return None
    sy = math.tan(math.radians(fov) / 2); sx = sy * w / h
    px = sum(v[i] * r[i] for i in range(3)) / z / sx; py = sum(v[i] * u[i] for i in range(3)) / z / sy
    return (px + 1) / 2 * w, (1 - py) / 2 * h
