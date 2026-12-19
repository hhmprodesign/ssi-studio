"""Camera paths, timings and shared geometry for the Magnetic Hill Blender shots (no bpy, so story.py can import it).
3D illustration of a 'gravity hill': the road really runs DOWNHILL along +y (slope exaggerated so it can be seen),
while the land around it rises steeply ahead and the mountains hide the true horizon.

Shots
  mh_hook     drone behind an SUV with its engine off; it rolls away "up" the road between barren Ladakh mountains
  mh_myth     aerial orbit round the hill: a hologram magnet over the slope "pulling" the car; a jet passes high above
  mh_reveal   camera swings to a side view, a level laser line appears: the road drops below it → the car rolls DOWN
  mh_horizon  from driver eye level, crane up and back: mountains on every side hide the real horizon
  mh_lab      lab tabletop model of the road with a ball, ruler and spirit level (2003 Padova / Pavia experiments)
"""
import math

FPS = 30
SHOTS = {                      # seconds, horizontal fov for 16:9 ; 9:16 uses TALL_FOV
    "mh_hook": (9.0, 58.0),
    "mh_myth": (12.0, 52.0),
    "mh_reveal": (8.0, 40.0),
    "mh_horizon": (11.0, 60.0),
    "mh_lab": (11.0, 44.0),
}
TALL_FOV = {"mh_hook": 50.0, "mh_myth": 46.0, "mh_reveal": 36.0, "mh_horizon": 52.0, "mh_lab": 40.0}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}

SLOPE = 0.08          # road gradient (downhill along +y) — exaggerated a lot so it shows in a 3D illustration
RISE = 0.07           # how fast the land beside the road climbs ahead (+y): the illusion's "context slope"
ROAD_W = 7.4


def fov(shot, tall):
    return TALL_FOV[shot] if tall else SHOTS[shot][1]


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(a[i] + (b[i] - a[i]) * q for i in range(len(a)))


def _keys(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return _lerp(a, b, _e((t - t0) / (t1 - t0)))
    return keys[-1][1]


# ── the road ────────────────────────────────────────────────────────────
def road_x(y):
    """centre line: a long gentle S-bend"""
    return 10.0 * math.sin(y / 190.0) - 3.0 * math.sin(y / 83.0)


def road_z(y):
    return -SLOPE * y


def road_dir(y):
    dx = (road_x(y + 0.5) - road_x(y - 0.5))
    n = math.hypot(dx, 1.0)
    return dx / n, 1.0 / n


def road_pt(y, off=0.0, up=0.0):
    """point on the road at distance y, off = metres to the right of the centre line"""
    dx, dy = road_dir(y)
    return (road_x(y) + off * dy, y - off * dx, road_z(y) + up)


# ── the car (rolls with gravity: downhill = +y) ─────────────────────────
CAR_LANE = -1.9          # keeps left (India)


def car_y(shot, t):
    if shot == "mh_hook":
        return 14.0 + 0.5 * 0.42 * t * t          # starts still, slowly picks up speed
    if shot == "mh_myth":
        return 30.0 + 0.9 * t
    if shot == "mh_reveal":
        return 26.0 + 0.5 * 0.34 * t * t
    if shot == "mh_horizon":
        return 40.0 + 0.6 * t
    return 0.0


def car_pos(shot, t):
    return road_pt(car_y(shot, t), CAR_LANE, 0.0)


def car_yaw(y):
    dx, dy = road_dir(y)
    return math.atan2(dy, dx) - math.pi / 2      # car's local +y = forward


def car_pitch(y):
    return math.atan(-SLOPE)


# ── cameras ─────────────────────────────────────────────────────────────
def _behind(shot, t, back, height, look_ahead, side=0.0, look_up=0.0):
    y = car_y(shot, t)
    p = road_pt(y - back, CAR_LANE + side, height)
    tg = road_pt(y + look_ahead, CAR_LANE, look_up)
    return p, tg


def hook_cam(t, tall):
    # low drone right behind the car, slowly rising and falling back as the car pulls away "up" the road
    back = _keys([(0.0, (8.5,)), (9.0, (14.0,))], t)[0]
    h = _keys([(0.0, (3.4,)), (9.0, (6.0,))], t)[0]
    side = _keys([(0.0, (-1.2,)), (9.0, (0.6,))], t)[0]
    p, _ = _behind("mh_hook", t, back, h, 0, side)
    y = car_y("mh_hook", t)
    # look ahead along the road and a bit UP into the rising valley: no real horizon in frame
    tg = road_pt(y + 70.0, CAR_LANE, 6.0 - (2.0 if tall else 0.0))
    return p, tg


HILL = (78.0, 150.0)          # (x, y) of the hill beside the road where the "magnet" is said to be


def _sstep(a, b, x):
    import numpy as np
    q = np.clip((x - a) / (b - a), 0.0, 1.0)
    return q * q * (3 - 2 * q)


def _vnoise(x, y, seed):
    """smooth value noise on numpy arrays"""
    import numpy as np
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(i, j):
        v = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return v - np.floor(v)
    a, b = h(xi, yi), h(xi + 1, yi)
    c, d = h(xi, yi + 1), h(xi + 1, yi + 1)
    return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy


def fbm(x, y, oct=6, seed=0, ridged=False):
    import numpy as np
    s, a, n = 0.0, 0.5, 0.0
    for i in range(oct):
        v = _vnoise(x, y, seed + i * 13)
        if ridged:
            v = 1.0 - np.abs(2 * v - 1)
            v = v * v
        s = s + a * v; n += a
        x, y = x * 2.03 + 17.1, y * 2.03 - 9.3
        a *= 0.5
    return s / n


def terrain_h(X, Y):
    """land height (numpy arrays). Road corridor flush with the road; land beside it climbs ahead (+y) at RISE,
    bare hills close by, big ridged mountains further out (also behind) so no real horizon is ever visible."""
    import numpy as np
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    xc = 10.0 * np.sin(Y / 190.0) - 3.0 * np.sin(Y / 83.0)
    d = np.abs(X - xc)
    zr = -SLOPE * Y
    w1 = _sstep(ROAD_W / 2 + 1.6, 70.0, d)
    ctx = np.clip((SLOPE + RISE) * Y, -18.0, 34.0) + 0.04 * np.maximum(0.0, d - 20.0)
    land = ctx * w1 + 1.2 * w1                          # context slope: rises ahead
    hills = (fbm(X / 160.0, Y / 160.0, 5, 3) - 0.35) * 70.0 * _sstep(12.0, 90.0, d)
    rr = np.hypot(X - HILL[0], (Y - HILL[1]) * 0.8)
    bump = 24.0 * np.exp(-(rr / 55.0) ** 2) * _sstep(14.0, 50.0, d)
    dist = np.hypot(d, np.maximum(0.0, Y - 1500.0) * 0.4) + np.maximum(0.0, -Y - 140.0)
    A = 300.0 * _sstep(260.0, 700.0, dist) + 560.0 * _sstep(600.0, 3000.0, dist)
    mtn = fbm(X / 1100.0, Y / 1100.0, 7, 11, ridged=True) * A + 0.35 * A + (fbm(X / 240.0, Y / 240.0, 5, 41, ridged=True) - 0.3) * 0.28 * A
    fine = (fbm(X / 18.0, Y / 18.0, 4, 29) - 0.5) * 1.6 * w1
    return zr + land + hills + bump + mtn + fine


def hill_top():
    import numpy as np
    return (HILL[0], HILL[1], float(terrain_h(np.array([HILL[0]]), np.array([HILL[1]]))[0]))


def myth_cam(t, tall):
    # elevated wide view from across the road: car on the road in front, the "magnet hill" behind it, slow drift
    if tall:
        p = _keys([(0.0, (-40.0, -60.0, 34.0)), (12.0, (-26.0, -40.0, 30.0))], t)
        tg = _keys([(0.0, (40.0, 110.0, 30.0)), (12.0, (44.0, 118.0, 28.0))], t)
    else:
        p = _keys([(0.0, (-110.0, -70.0, 52.0)), (12.0, (-85.0, -95.0, 46.0))], t)
        tg = _keys([(0.0, (30.0, 90.0, 20.0)), (12.0, (34.0, 96.0, 20.0))], t)
    return p, tg


REVEAL_Y = 40.0          # the stretch the side view looks at


def reveal_side(k=1.0):
    """camera spot on the right of the road (+x), a few metres above the ground there"""
    import numpy as np
    x = road_x(REVEAL_Y) + 58.0 * k
    z = float(terrain_h(np.array([x]), np.array([REVEAL_Y]))[0]) + 3.0
    return (x, REVEAL_Y, z)


def reveal_cam(t, tall):
    # from behind the car → swing out to a side view across the road (long lens), car rolling left → right = downhill
    y = car_y("mh_reveal", t)
    q = _e((t - 0.1) / 2.9)
    back = road_pt(y - 10.0, CAR_LANE + 1.5, 3.2)
    side = reveal_side(0.72 if tall else 1.0)
    p = _lerp(back, side, q)
    tg0 = road_pt(y + 30.0, CAR_LANE, 2.0)
    tg1 = road_pt(REVEAL_Y + 4.0, 0.0, 0.5)
    tg = _lerp(tg0, tg1, q)
    return p, tg


def horizon_cam(t, tall):
    y = car_y("mh_horizon", t)
    # driver's eye → crane up and back to see the bowl of mountains around the road
    q = _e((t - 3.6) / 6.0)
    eye = road_pt(y - 15.0, CAR_LANE, 1.45)
    high = road_pt(y - 130.0, CAR_LANE - 25.0, 70.0)
    p = _lerp(eye, high, q)
    tg0 = road_pt(y + 300.0, CAR_LANE, 1.45 + 300.0 * 0.0)      # level gaze (eye height) far ahead
    tg0 = (tg0[0], tg0[1], eye[2])                                 # pitch 0: eye level = screen centre
    tg1 = road_pt(y + 160.0, 0.0, 20.0)
    tg = _lerp(tg0, tg1, q)
    return p, tg


# lab: table top at z=0, model board 1.2 x 0.8 m (units = metres)
def lab_ball(t):
    """ball rolls 'up' the model ramp (the model's real slope is downhill along +x)"""
    s = min(0.95, 0.5 * 0.05 * max(0.0, t - 1.0) ** 2)
    x = -0.5 + s
    return (x, 0.02, 0.09 - 0.03 * (x + 0.6) / 1.2 + 0.0012 + 0.02)


def lab_cam(t, tall):
    a = math.radians(_keys([(0.0, (-128.0,)), (11.0, (-96.0,))], t)[0])
    r = _keys([(0.0, (2.3,)), (11.0, (1.4,))], t)[0] * (1.08 if tall else 1.0)
    z = _keys([(0.0, (1.25,)), (11.0, (0.62,))], t)[0] * (1.05 if tall else 1.0)
    p = (r * math.cos(a), r * math.sin(a), z)
    return p, (0.02, -0.04, 0.06)


CAMS = {"mh_hook": hook_cam, "mh_myth": myth_cam, "mh_reveal": reveal_cam, "mh_horizon": horizon_cam,
        "mh_lab": lab_cam}


def cam_at(shot, t, tall=False):
    return CAMS[shot](t, tall)


def project(shot, t, P, w, h):
    """3D point → screen pixel (matches the Blender camera: horizontal fov, no roll)"""
    tall = h > w
    pos, tgt = cam_at(shot, t, tall)
    f = [tgt[i] - pos[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); f = [c / n for c in f]
    r = [f[1], -f[0], 0.0]; n = math.sqrt(sum(c * c for c in r)) or 1.0; r = [c / n for c in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [P[i] - pos[i] for i in range(3)]
    z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.01:
        return None
    sx = math.tan(math.radians(fov(shot, tall)) / 2); sy = sx * h / w
    px = sum(v[i] * r[i] for i in range(3)) / z / sx; py = sum(v[i] * u[i] for i in range(3)) / z / sy
    return (px + 1) / 2 * w, (1 - py) / 2 * h
