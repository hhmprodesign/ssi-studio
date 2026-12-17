"""Camera paths, timings and shared geometry for the Geminids Blender shots (no bpy, so story.py can import it).
3D illustration (sizes / distances not to scale except where a label says so).

Shots
  gm_sky    night sky over Indian hills: Milky Way, meteors radiating from Gemini; camera tilts up from the treeline
  gm_orbit  inner solar system: Sun, Mercury/Venus/Earth/Mars orbits, Phaethon's long ellipse; it dives inside
            Mercury's orbit (perihelion 0.14 AU vs Mercury 0.39 AU — to scale), then swings back out past Mars
  gm_rock   close-up of the Phaethon rock beside the blazing Sun, chips + dust breaking off into a trail
  gm_earth  Earth (NASA Blue Marble) ploughing through the dust stream; push in to the limb, meteors burn up
"""
import math

FPS = 30
SHOTS = {                     # seconds, horizontal fov (deg) for 16:9 ; 9:16 uses TALL_FOV
    "gm_sky": (14.0, 62.0),
    "gm_orbit": (21.0, 50.0),
    "gm_rock": (6.4, 40.0),
    "gm_earth": (7.4, 44.0),
}
TALL_FOV = {"gm_sky": 50.0, "gm_orbit": 44.0, "gm_rock": 38.0, "gm_earth": 40.0}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}


def fov(shot, tall):
    return TALL_FOV[shot] if tall else SHOTS[shot][1]


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(a[i] + (b[i] - a[i]) * q for i in range(len(a)))


def _keys(keys, t):
    """keys: [(t, value tuple)], smooth-stepped between keys"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return _lerp(a, b, _e((t - t0) / (t1 - t0)))
    return keys[-1][1]


# ── gm_sky ─────────────────────────────────────────────────────────────
# ground plane z=0, camera ~1.6 m up; sky dome radius 900 m. Radiant (Gemini) high in the east (+y), az 75°, alt 52°.
SKY_R = 900.0
RAD_AZ, RAD_ALT = 75.0, 52.0


def sky_dir(az, alt):
    a, b = math.radians(az), math.radians(alt)
    return (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))


RADIANT = tuple(c * SKY_R for c in sky_dir(RAD_AZ, RAD_ALT))


def sky_cam(t, tall):
    # start low on the treeline, tilt up towards the radiant while drifting forward
    alt = _keys([(0.0, (12.0,)), (5.5, (34.0,)), (14.0, (50.0,))], t)[0] + (4.0 if tall else 0.0)
    az = _keys([(0.0, (62.0,)), (14.0, (78.0,))], t)[0]
    pos = (0.0 + 0.10 * t, -2.0 + 0.25 * t, 1.6)
    d = sky_dir(az, alt)
    return pos, tuple(pos[i] + d[i] * 50 for i in range(3))


# meteors: (start time, life, azimuth-offset along a great circle from the radiant, start angle from radiant, length deg,
# brightness, colour) — deterministic so the overlay and Blender agree
def meteors():
    import random
    r = random.Random(1213)
    out = []
    t = 0.15
    while t < SHOTS["gm_sky"][0] - 0.4:
        out.append(dict(t=t, life=r.uniform(0.45, 0.95), pa=r.uniform(0, 360), a0=r.uniform(6, 38),
                        length=r.uniform(9, 24), b=r.choice([1.0, 1.3, 1.6, 2.6]),
                        col=r.choice([(1.0, 0.92, 0.55), (1.0, 0.95, 0.75), (0.80, 1.0, 0.75), (1.0, 0.85, 0.5)])))
        t += r.uniform(0.10, 0.26) if t < 4.6 else r.uniform(0.22, 0.5)
    return out


# ── gm_orbit ───────────────────────────────────────────────────────────
AU = 10.0                      # Blender units per AU (to scale for orbits)
PLANETS = [("Mercury", 0.387, (0.75, 0.75, 0.78)), ("Venus", 0.723, (0.95, 0.85, 0.6)),
           ("Earth", 1.0, (0.35, 0.6, 1.0)), ("Mars", 1.524, (1.0, 0.45, 0.25))]
PH_Q, PH_E = 0.140, 0.890      # perihelion (AU), eccentricity → a = 1.27 AU, aphelion 2.40 AU
PH_A = PH_Q / (1 - PH_E)
PH_PERI_ANG = math.radians(200.0)   # direction of perihelion in the drawing (screen-friendly, not the real ω)
PERI_T = 8.2                   # seconds into gm_orbit when Phaethon passes perihelion


def ph_E(t):
    """eccentric anomaly along the shot: glides in from far out, lingers around the Sun (so the eye can follow the close
    pass — real Kepler speed would flash past in a frame), then sweeps back out past Mars"""
    T = SHOTS["gm_orbit"][0]
    if t <= PERI_T:
        q = t / PERI_T
        return -2.35 * (1 - q) ** 1.6
    q = (t - PERI_T) / (T - PERI_T)
    return 2.95 * q ** 1.35


def ph_pos_au(t=None, E=None):
    if E is None:
        E = ph_E(t)
    x = PH_A * (math.cos(E) - PH_E); y = PH_A * math.sqrt(1 - PH_E ** 2) * math.sin(E)
    c, s = math.cos(PH_PERI_ANG), math.sin(PH_PERI_ANG)
    return (x * c - y * s, x * s + y * c, 0.0)


def ph_pos(t):
    p = ph_pos_au(t)
    return (p[0] * AU, p[1] * AU, 0.0)


def planet_pos(i, t):
    name, a, _ = PLANETS[i]
    ang = [3.6, 2.2, 1.05, 0.25][i] + t * 0.22 / a ** 1.5
    return (a * AU * math.cos(ang), a * AU * math.sin(ang), 0.0)


def orbit_cam(t, tall):
    k = 1.12 if tall else 1.0
    keys = [(0.0, (8.0, -34.0, 30.0, 0.0, 2.0, 0.0)),        # wide establishing, tilted
            (5.2, (2.0, -20.0, 16.0, -1.0, 0.0, 0.0)),       # move in towards the Sun
            (9.6, (-1.0, -11.0, 7.5, -1.0, -0.4, 0.0)),       # close: Phaethon inside Mercury's orbit
            (12.5, (0.0, -24.0, 22.0, -1.0, 1.0, 0.0)),      # pull back
            (21.0, (6.0, -40.0, 36.0, 2.0, 3.0, 0.0))]       # wide: out past Mars
    v = _keys(keys, t)
    pos = (v[0] * k, v[1] * k, v[2] * k)
    return pos, (v[3], v[4], v[5])


# ── gm_rock ────────────────────────────────────────────────────────────
ROCK_R = 1.0
SUN_DIR = (-0.72, -0.55, 0.32)          # direction from the rock towards the Sun
TRAIL_DIR = (0.86, -0.42, -0.12)       # chips drift away, roughly anti-sunward (lagging behind the orbit)


def rock_cam(t, tall):
    keys = [(0.0, (-2.4, -8.0, 1.5)), (6.4, (-0.2, -6.4, 0.9))]
    p = _keys(keys, t)
    tgt = _keys([(0.0, (0.6, 0.0, 0.0)), (6.4, (1.4, -0.3, 0.0))], t)
    if tall:
        tgt = (tgt[0] - 1.2, tgt[1], tgt[2])
    return p, tgt


# ── gm_earth ───────────────────────────────────────────────────────────
E_R = 10.0
E_LAT, E_LON = 22.0, 80.0             # India faces the camera side
STREAM_AXIS = (1.0, 0.35, -0.15)       # the dust stream's direction of motion relative to Earth


def earth_cam(t, tall):
    keys = [(0.0, (-8.0, -62.0, 14.0)), (2.8, (-4.0, -44.0, 9.0)), (7.4, (-3.5, -16.5, 7.8))]
    p = _keys(keys, t)
    tgt = _keys([(0.0, (0.0, 0.0, 0.0)), (2.8, (0.0, 0.0, 1.5)), (7.4, (-0.5, -2.0, 7.6))], t)
    if tall:
        p = tuple(c * 1.15 for c in p)
    return p, tgt


CAMS = {"gm_sky": sky_cam, "gm_orbit": orbit_cam, "gm_rock": rock_cam, "gm_earth": earth_cam}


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
