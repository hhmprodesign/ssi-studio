"""Shared geometry + camera paths for the Missing Link Blender shots (no bpy here, so story.py can import it to put
labels exactly where blender_missinglink.py puts things). 3D illustration, not to scale in every detail.

World (metres): x ALONG the road (Mumbai side −x → Pune side +x), y across it, z up, road level z = 0.
  · tunnel bore along x from TUN_X0 to TUN_X1 (portal), centred on y = 0: 22.33 m wide (Guinness), crown ~12.7 m
  · Lonavala Lake on the plateau above the tunnel (ellipse around LAKE_C), water at LAKE_Z
  · Tiger Valley: cable-stayed bridge from x = 0 to 650 (650 m), deck top at z = 0, valley floor ~ −125
  · two pylons at PYL_X, 182 m tall from the valley floor, 4 × 30 stay cables each = 240 cables"""
import math

FPS = 30
TUN_W = 22.33                  # inner width
TUN_HALF = TUN_W / 2
TUN_SPRING = 1.5               # arch springs at this height, semicircle above
TUN_CROWN = TUN_SPRING + TUN_HALF
TUN_X0, TUN_X1 = -1500.0, -121.0
PORTAL_X = TUN_X1
LAKE_C, LAKE_R, LAKE_Z = (-690.0, 0.0), (270.0, 190.0), 68.0
BR_X0, BR_X1 = 0.0, 650.0
DECK_HALF = 22.0
PYL_X = (160.0, 490.0)
PYL_Y = 25.0
PYL_BASE, PYL_TOP = -125.0, 57.0          # 182 m
CABLE_N = 30                              # per side of a pylon per plane → 30 × 2 sides × 2 planes × 2 pylons = 240
CABLE_DX = 5.3

# shot name → (seconds, vertical field of view in degrees)
SHOTS = {
    "ml_hook": (4.2, 46.0),        # golden-hour drone from Tiger Valley: lake on the plateau + portal below → push in
    "ml_inside": (10.0, 64.0),     # inside the bore: drive along, 22.33 m width
    "ml_lake": (5.8, 46.0),        # cutaway wide: lake above, tunnel below (slow track)
    "ml_bridge": (8.0, 56.0),      # out of the portal → over the approach → rise beside the bridge, pylons + cables
    "ml_cables": (6.0, 50.0),      # long only: around a pylon top, the cable fans
}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}
CUTAWAY = {"ml_lake"}


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(x + (y - x) * q for x, y in zip(a, b))


def _keys(keys, t):
    """keys: [(time, (pos, tgt))] — smooth (Catmull-Rom on positions) between keys"""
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
    """→ (position, target) at t seconds into the shot."""
    dur = SHOTS[shot][0]
    q = _e(t / dur)
    if shot == "ml_hook":
        k = [(0.0, ((175, -45, 150), (-520, 0, 52))),
             (1.6, ((110, -32, 108), (-420, 0, 40))),
             (3.0, ((40, -16, 52), (-200, 0, 16))),
             (4.2, ((-28, -6, 18), (-150, 0, 8)))]
        return _keys(k, t)
    if shot == "ml_inside":                                                      # ~80 km/h, slightly left of centre
        x = -1150 + 22.0 * t
        return (x, -2.5, 4.4 + 0.15 * math.sin(t * 0.9)), (x + 60, 0.8, 5.6)
    if shot == "ml_lake":
        return _lerp((-985, 112, 46), (-860, 106, 50), q), _lerp((-720, 0, 33), (-620, 0, 35), q)
    if shot == "ml_bridge":
        k = [(0.0, ((-260, 0.0, 5.0), (-100, 0.0, 6.0))),
             (1.7, ((-110, 0.0, 6.5), (60, 0.0, 6.0))),
             (3.6, ((25, -40, 22), (230, 0, 18))),
             (6.0, ((70, -190, 40), (325, 0, 4))),
             (8.0, ((95, -270, 52), (330, 0, -2)))]
        return _keys(k, t)
    if shot == "ml_cables":
        a0, a1 = math.radians(-60), math.radians(15)
        a = a0 + (a1 - a0) * q
        r = 150.0
        px = PYL_X[0] + r * math.sin(a); py = -r * math.cos(a)
        return (px, py, 70 + 18 * q), (PYL_X[0], 0.0, 30 + 6 * q)
    raise KeyError(shot)


def roll_at(shot, t):
    if shot == "ml_bridge":
        return math.radians(3.0 * math.sin(t * 1.3) * (1 - _e(t / 8.0)))
    if shot == "ml_hook":
        return math.radians(4.0 * math.sin(t * 0.9) * (1 - _e(t / 4.2)))
    return 0.0


def project(shot, t, P, w, h):
    """3D point → screen (x, y) for a w×h frame, matching the Blender camera (vertical fit). None if behind."""
    pos, tgt = cam_at(shot, t)
    fov = SHOTS[shot][1]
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


# ── terrain (shared with blender script so labels can sit on it) ────────
def _sm(a, b, x):
    q = min(1.0, max(0.0, (x - a) / (b - a)))
    return q * q * (3 - 2 * q)


def terrain(x, y):
    """Sahyadri plateau west (tunnel under it, lake on top), Tiger Valley gorge under the bridge, hills east."""
    n = (6.0 * math.sin(x * 0.011 + 1.3 * math.sin(y * 0.007)) * math.cos(y * 0.013)
         + 3.0 * math.sin(x * 0.031 + y * 0.023) + 1.5 * math.sin(x * 0.07 - y * 0.05))
    far = 140.0 * _sm(700, 1600, abs(y)) * (0.6 + 0.4 * math.sin(x * 0.002 + 1.0))       # ridges on both sides
    west = 22.0 + 58.0 * _sm(-125, -380, x)                                                # plateau rises from the portal
    gorge_c = 325.0 + 40.0 * math.sin(y / 170.0)
    gorge = -128.0 * math.exp(-((x - gorge_c) / 230.0) ** 4)
    east = 8.0 + 30.0 * _sm(760, 1300, x)
    if x < -125:
        z = west + n
    elif x < 0:
        z = lerp_(22.0 + n, 0.0 + n * 0.3, _sm(-125, 0, x))
    elif x < 700:
        z = gorge + n * 0.8 + 4.0
    else:
        z = east + n
    lx, ly = (x - LAKE_C[0]) / LAKE_R[0], (y - LAKE_C[1]) / LAKE_R[1]
    rr = lx * lx + ly * ly
    if rr < 1.6:                                                                           # lake basin
        bed = LAKE_Z - 15.0 * max(0.0, 1 - rr) - 1.0
        z = min(z, lerp_(bed, z, _sm(0.85, 1.6, rr)))
    # road corridor: cut down to road level on the approaches (portal → bridge, east of the bridge)
    corr = 1 - _sm(26, 60, abs(y))
    if -122 < x < 4 or x > 646:
        z = lerp_(z, -0.4, corr)
    return z + far


def lerp_(a, b, q):
    return a + (b - a) * q


def in_lake(x, y):
    lx, ly = (x - LAKE_C[0]) / LAKE_R[0], (y - LAKE_C[1]) / LAKE_R[1]
    return lx * lx + ly * ly < 1.0
