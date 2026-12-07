"""Shared geometry + camera paths for the wildlife-overpass Blender shots (no bpy here, so story.py can import it
to place labels exactly where blender_overpass.py puts things).

World (metres): x ALONG the expressway (towards Mumbai), y across it, z up, natural ground at 0.
The expressway runs in a cut 9 m deep; five 500 m land bridges (overpasses) cover it, 200 m apart."""
import math

ROAD_Z = -9.0          # road surface in the cut
CUT = 25.0             # half width of the cut (concrete walls at |y| = CUT)
DECK_BOT = -2.4        # underside of a land bridge (6.6 m clearance)
DECK_HALF = 40.0       # half width of a land bridge (across the road)
DECKS = [(-250.0 + i * 700.0, 250.0 + i * 700.0) for i in range(5)]
LANES = [-14.0, -10.5, -7.0, -3.5, 3.5, 7.0, 10.5, 14.0]      # y of lane centres (+y lanes drive towards +x)
VIA_Z = 10.0           # viaduct road level (the 1.2 km underpass shot)
FPS = 30

# shot name → (seconds, vertical field of view in degrees)
SHOTS = {
    "ovp_hook": (3.4, 52.0),
    "ovp_portal": (6.8, 50.0),
    "ovp_fly": (4.6, 50.0),
    "ovp_decktop": (5.8, 50.0),
    "ovp_via": (6.8, 50.0),
    "ovp_sound": (7.4, 50.0),
    # remake (7 Dec 2026): realistic kit (real sky, scanned ground + trees), only a few vehicles
    "ovp2_hook": (3.6, 50.0),
    "ovp2_portal": (6.4, 50.0),
    "ovp2_fly": (8.6, 50.0),
    "ovp2_via": (6.3, 50.0),
    "ovp2_deck": (4.9, 50.0),
}
FRAMES = {k: int(round(v[0] * FPS)) for k, v in SHOTS.items()}


def _e(q):
    q = min(1.0, max(0.0, q))
    return q * q * (3 - 2 * q)


def _lerp(a, b, q):
    return tuple(x + (y - x) * q for x, y in zip(a, b))


def cam_at(shot, t):
    """→ (position, target) at t seconds into the shot."""
    dur = SHOTS[shot][0]
    q = _e(t / dur)
    if shot == "ovp2_hook":         # FPV drone racing low along the expressway straight at the land bridge, rising over it
        e = q * q * (3 - 2 * q) * 0.35 + q * 0.65                            # fast all through, a touch of ease
        return _lerp((-820, 14, 16), (-395, 3, 30), e), _lerp((-250, 0, 4), (-150, 0, 6), e)
    if shot == "ovp2_portal":       # low over the lanes towards the portal, tilting up to the forest on top
        e = 1 - (1 - q) ** 1.6
        return _lerp((-460, 6.0, -5.0), (-318, 3.0, -4.2), e), _lerp((-250, 0.0, -4.0), (-250, 0.0, 6.0), e)
    if shot == "ovp2_fly":          # high drone straight along the road: all five bridges between 33% and 86% of the frame height (below the title)
        return _lerp((-1450, -260, 1520), (-1150, 120, 1300), q), _lerp((1400, 0, -10), (1450, 0, -10), q)
    if shot == "ovp2_via":
        return cam_at("ovp_via", t * SHOTS["ovp_via"][0] / dur)
    if shot == "ovp2_deck":
        return cam_at("ovp_decktop", t * SHOTS["ovp_decktop"][0] / dur)
    if shot == "ovp_hook":          # high over the forest, descending towards the first land bridge
        return _lerp((-560, -95, 165), (-470, -70, 62), q), _lerp((-300, 0, -6), (-260, 4, -5), q)
    if shot == "ovp_portal":        # on the road, traffic disappears under the forest
        return _lerp((-372, 9.0, -4.6), (-330, 8.0, -5.2), q), _lerp((-250, 1.0, -2.0), (-250, 1.0, -3.0), q)
    if shot == "ovp_fly":           # high drone view along the expressway: all five land bridges in frame, slow push
        return _lerp((-820, -330, 400), (-700, -280, 340), q), _lerp((1150, 40, -20), (1250, 30, -20), q)
    if shot == "ovp_decktop":       # low over the forest on top of a land bridge
        return _lerp((-140, -42, 26), (-80, -34, 20), q), _lerp((-20, 0, 3), (40, 0, 3), q)
    if shot == "ovp_via":           # the long viaduct: road above, forest continues below
        return _lerp((-80, -165, 32), (40, -140, 24), q), _lerp((260, 0, 6), (360, 0, 6), q)
    if shot == "ovp_sound":         # beside the wall, looking up at the sound barrier
        return _lerp((-430, -6, -5.4), (-390, -6, -5.4), q), _lerp((-300, 22, 1.0), (-270, 22, 1.0), q)
    raise KeyError(shot)


def project(shot, t, P, w, h):
    """3D point → screen (x, y) for a w×h frame, matching the Blender camera (vertical fit). None if behind."""
    pos, tgt = cam_at(shot, t)
    fov = SHOTS[shot][1]
    f = [tgt[i] - pos[i] for i in range(3)]; n = math.sqrt(sum(c * c for c in f)); f = [c / n for c in f]
    r = [f[1] * 1.0 - 0.0, -(f[0] * 1.0 - 0.0), 0.0]                     # f × z
    r = [f[1], -f[0], 0.0]; n = math.sqrt(sum(c * c for c in r)); r = [c / n for c in r]
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    v = [P[i] - pos[i] for i in range(3)]
    z = sum(v[i] * f[i] for i in range(3))
    if z <= 0.1:
        return None
    sy = math.tan(math.radians(fov) / 2); sx = sy * w / h
    px = sum(v[i] * r[i] for i in range(3)) / z / sx; py = sum(v[i] * u[i] for i in range(3)) / z / sy
    return (px + 1) / 2 * w, (1 - py) / 2 * h


def roll_at(shot, t):
    """camera bank in radians (FPV feel) — only the remake's hook and portal"""
    import math
    if shot == "ovp2_hook":
        return math.radians(4.0 * math.sin(t * 1.7) - 2.0)
    if shot == "ovp2_portal":
        return math.radians(2.5 * math.sin(t * 1.1 + 0.6))
    return 0.0
