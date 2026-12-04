"""Mountain Railways of India — realistic Blender/Cycles shots (4 Dec 2026). Label on screen: "3D illustration".

mr_loop     Darjeeling-style hillside with tea bushes + pines, snowy Himalaya behind: a blue toy steam train climbs a
            spiral LOOP and crosses over its own track on a girder bridge (hook + line 4).
mr_zigzag   a Z-reverse: the train runs forward into a dead-end, stops, and backs up the next leg (line 4).
mr_rack     Nilgiri: macro on the pinion gear biting the Abt rack, then pull back to the train on the steep slope.
mr_tunnel   Kalka–Shimla: multi-arch stone gallery bridge in a pine valley, the train runs into a tunnel portal;
            then inside a long straight tunnel with the exit glowing far away (Barog, long cut).

    python blender_rail.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 24]
Frames → DIR/SHOT/NNNN.png (30 fps), same layout as blender_train.py so the studio-render workflow can assemble them."""
import bpy, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import realkit as RK          # real sky, scanned textures and plants (Poly Haven, CC0)
ARGS = [a for a in sys.argv[1:]]
SHOT = ARGS[0] if ARGS and not ARGS[0].startswith("--") else "mr_loop"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "16:9")
WIDE = ASPECT == "16:9"
RES = (1920, 1080) if WIDE else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 24))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
FPS = 30
FRAMES = {"mr_loop": 330, "mr_zigzag": 150, "mr_rack": 330, "mr_tunnel": 420}
ANIM = []


# ── basics ──────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 4; sc.cycles.volume_bounces = 0
    sc.cycles.volume_step_rate = 6.0; sc.cycles.volume_max_steps = 48
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -1.6
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_obj(name, verts, faces, mats=(), mat_idx=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me)
    for m in mats:
        ob.data.materials.append(m)
    if mat_idx is not None:
        for p, mi in zip(me.polygons, mat_idx):
            p.material_index = mi
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return link(ob)


class MB:
    """Mesh builder: boxes / cylinders / gears merged into one mesh with per-face materials."""
    def __init__(self):
        self.V, self.F, self.M = [], [], []

    def add(self, V, F, mi, mat=None):
        b = len(self.V)
        if mat is not None:
            V = [tuple(mat @ Vector(v)) for v in V]
        self.V += [tuple(v) for v in V]
        self.F += [tuple(i + b for i in f) for f in F]
        self.M += [mi] * len(F)

    def box(self, c, s, mi, rot=None):
        cx, cy, cz = c; sx, sy, sz = (x / 2 for x in s)
        V = [(cx + dx * sx, cy + dy * sy, cz + dz * sz) for dz in (-1, 1) for dy in (-1, 1) for dx in (-1, 1)]
        F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        if rot is not None:
            o = Vector(c)
            V = [tuple(o + rot @ (Vector(v) - o)) for v in V]
        self.add(V, F, mi)

    def cyl(self, c, r, length, axis, mi, n=24, r2=None, cap=True):
        """cylinder (or cone if r2) centred at c along axis 'x'|'y'|'z'"""
        r2 = r if r2 is None else r2
        V, F = [], []
        for k in range(n):
            a = 2 * math.pi * k / n
            for rr, h in ((r, -length / 2), (r2, length / 2)):
                u, v = rr * math.cos(a), rr * math.sin(a)
                p = {"x": (h, u, v), "y": (u, h, v), "z": (u, v, h)}[axis]
                V.append((c[0] + p[0], c[1] + p[1], c[2] + p[2]))
        for k in range(n):
            a0, a1 = 2 * k, 2 * ((k + 1) % n)
            F.append((a0, a1, a1 + 1, a0 + 1))
        if cap:
            F.append(tuple(2 * k for k in range(n - 1, -1, -1)))
            F.append(tuple(2 * k + 1 for k in range(n)))
        self.add(V, F, mi)

    def gear(self, c, r, width, teeth, tooth_h, mi, axis="y", phase=0.0):
        """spur gear (flat teeth) centred at c, axis y by default"""
        prof = []
        for k in range(teeth):
            a = 2 * math.pi * k / teeth + phase
            st = 2 * math.pi / teeth
            for f, rr in ((0.0, r - tooth_h * 0.5), (0.18, r + tooth_h * 0.5), (0.5, r + tooth_h * 0.5), (0.68, r - tooth_h * 0.5)):
                prof.append((rr * math.cos(a + st * f), rr * math.sin(a + st * f)))
        n = len(prof)
        V = []
        for h in (-width / 2, width / 2):
            for u, v in prof:
                p = {"x": (h, u, v), "y": (u, h, v), "z": (u, v, h)}[axis]
                V.append((c[0] + p[0], c[1] + p[1], c[2] + p[2]))
        F = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
        F.append(tuple(range(n - 1, -1, -1))); F.append(tuple(range(n, 2 * n)))
        self.add(V, F, mi)

    def obj(self, name, mats, smooth=False):
        return mesh_obj(name, self.V, self.F, mats, self.M, smooth)


# ── materials ───────────────────────────────────────────────────────────
def mat(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = estr
    return m


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def ramp_node(N, stops):
    r = N.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position = stops[0][0]; el[0].color = (*stops[0][1], 1)
    el[1].position = stops[-1][0]; el[1].color = (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    return r


def haze(N, L, col_out, haze_col, d0, d1):
    """mix a colour toward the sky haze by camera distance (cheap aerial perspective)"""
    cd = N.new("ShaderNodeCameraData")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = d0; mr.inputs["From Max"].default_value = d1
    L.new(cd.outputs["View Distance"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(mr.outputs["Result"], mx.inputs["Factor"]); L.new(col_out, mx.inputs["A"])
    mx.inputs["B"].default_value = (*haze_col, 1)
    return mx.outputs["Result"]


HAZE = (0.42, 0.55, 0.72)


def noise_mat(name, stops, scale=0.35, bump=0.35, rough=0.9, hz=(60, 900), snow=None, rock_slope=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 10
    n1.inputs["Roughness"].default_value = 0.6
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = scale * 12; n2.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], n1.inputs["Vector"]); L.new(tc.outputs["Object"], n2.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs["Factor"].default_value = 0.3
    L.new(n1.outputs["Fac"], mx.inputs["A"]); L.new(n2.outputs["Fac"], mx.inputs["B"])
    r = ramp_node(N, stops); L.new(mx.outputs["Result"], r.inputs["Fac"])
    col = r.outputs["Color"]
    if rock_slope is not None:      # steep faces → grey rock
        geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Normal"], sep.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = rock_slope + 0.08
        mr.inputs["From Max"].default_value = rock_slope - 0.08
        L.new(sep.outputs["Z"], mr.inputs["Value"])
        mg = N.new("ShaderNodeMix"); mg.data_type = "RGBA"
        L.new(mr.outputs["Result"], mg.inputs["Factor"]); L.new(col, mg.inputs["A"])
        mg.inputs["B"].default_value = (0.20, 0.19, 0.17, 1); col = mg.outputs["Result"]
    if snow is not None:
        sep2 = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep2.inputs["Vector"])
        ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = snow[1]
        L.new(n2.outputs["Fac"], ad.inputs[0]); L.new(sep2.outputs["Z"], ad.inputs[2])
        mr2 = N.new("ShaderNodeMapRange"); mr2.inputs["From Min"].default_value = snow[0]
        mr2.inputs["From Max"].default_value = snow[0] + snow[1] * 0.4
        L.new(ad.outputs[0], mr2.inputs["Value"])
        mc = N.new("ShaderNodeMix"); mc.data_type = "RGBA"
        L.new(mr2.outputs["Result"], mc.inputs["Factor"]); L.new(col, mc.inputs["A"])
        mc.inputs["B"].default_value = (0.9, 0.93, 0.98, 1); col = mc.outputs["Result"]
    if hz:
        col = haze(N, L, col, HAZE, *hz)
    L.new(col, b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.1
    L.new(n2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def stone_mat(name, base=(0.36, 0.33, 0.29), scale=1.2):
    """masonry: brick-ish pattern from a brick texture + noise"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = 0.85
    tc = N.new("ShaderNodeTexCoord")
    br = N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = scale
    br.inputs["Color1"].default_value = (*base, 1)
    br.inputs["Color2"].default_value = (base[0] * 0.75, base[1] * 0.72, base[2] * 0.7, 1)
    br.inputs["Mortar"].default_value = (0.55, 0.53, 0.5, 1); br.inputs["Mortar Size"].default_value = 0.015
    br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.3
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(sp.outputs["X"], ad.inputs[0]); L.new(sp.outputs["Y"], ad.inputs[1])
    cb = N.new("ShaderNodeCombineXYZ"); L.new(ad.outputs[0], cb.inputs["X"]); L.new(sp.outputs["Z"], cb.inputs["Y"])
    L.new(cb.outputs["Vector"], br.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    mm = N.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs["Factor"].default_value = 0.5
    L.new(br.outputs["Color"], mm.inputs["A"]); L.new(nz.outputs["Color"], mm.inputs["B"])
    col = haze(N, L, mm.outputs["Result"], HAZE, 80, 900)
    L.new(col, b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
    L.new(br.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def smoke_mat():
    m = bpy.data.materials.new("steam"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    v = N.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (0.92, 0.92, 0.94, 1)
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    # density fades toward the edge of the unit sphere + noise
    vl = N.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"; L.new(tc.outputs["Object"], vl.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 1.0; mr.inputs["From Max"].default_value = 0.2
    L.new(vl.outputs["Value"], mr.inputs["Value"])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    L.new(mr.outputs["Result"], mu.inputs[0]); L.new(nz.outputs["Fac"], mu.inputs[1])
    att = N.new("ShaderNodeAttribute"); att.attribute_type = "OBJECT"; att.attribute_name = "dens"
    mu2 = N.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"
    L.new(mu.outputs[0], mu2.inputs[0]); L.new(att.outputs["Fac"], mu2.inputs[1])
    L.new(mu2.outputs[0], v.inputs["Density"])
    L.new(v.outputs["Volume"], N["Material Output"].inputs["Volume"])
    return m


# ── sky / light / camera ───────────────────────────────────────────────
def sky_and_sun(sun_dir=(0.5, -0.55, 0.62), strength=0.42, sun_e=3.4):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N, Lk = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    sky = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t; break
        except Exception:
            pass
    d = Vector(sun_dir).normalized()
    for attr, val in (("sun_elevation", math.asin(d.z)), ("sun_rotation", math.atan2(d.x, d.y)), ("altitude", 1500.0),
                      ("air_density", 1.0), ("dust_density", 2.0), ("aerosol_density", 2.0), ("sun_intensity", 0.4)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    Lk.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = strength
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = sun_e; sun.angle = math.radians(2.0); sun.color = (1.0, 0.93, 0.82)
    so = bpy.data.objects.new("sun", sun); link(so)
    so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return so


def camera(lens):
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "HORIZONTAL" if WIDE else "VERTICAL"
    c.sensor_width = c.sensor_height = 36.0
    c.lens = lens
    c.clip_start = 0.05; c.clip_end = 5000
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def look(cam, pos, tgt, roll=0.0):
    cam.location = Vector(pos)
    q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
    cam.rotation_euler = (q @ Matrix.Rotation(roll, 4, "Z").to_quaternion()).to_euler() if roll else q.to_euler()


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def keys(t, ks):
    """ks: [(time, value tuple)] → eased piecewise interpolation"""
    if t <= ks[0][0]:
        return ks[0][1]
    for (ta, a), (tb, b) in zip(ks, ks[1:]):
        if t <= tb:
            q = ease((t - ta) / max(tb - ta, 1e-6))
            return tuple(x + (y - x) * q for x, y in zip(a, b))
    return ks[-1][1]


# ── track geometry ─────────────────────────────────────────────────────
class Path:
    def __init__(self, pts, step=0.25):
        P = np.array(pts, float)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        n = max(2, int(cum[-1] / step))
        s = np.linspace(0, cum[-1], n)
        self.P = np.stack([np.interp(s, cum, P[:, k]) for k in range(3)], 1)
        self.s = s; self.L = cum[-1]
        T = np.gradient(self.P, axis=0); self.T = T / np.linalg.norm(T, axis=1)[:, None]

    def at(self, s):
        s = min(max(s, 0.0), self.L)
        p = np.array([np.interp(s, self.s, self.P[:, k]) for k in range(3)])
        t = np.array([np.interp(s, self.s, self.T[:, k]) for k in range(3)])
        return Vector(p), Vector(t).normalized()


def frame_of(t):
    """right-handed frame from tangent t: x forward, y left, z up"""
    up = Vector((0, 0, 1))
    left = up.cross(t).normalized()
    up2 = t.cross(left).normalized()
    return Matrix((t, left, up2)).transposed()


def track(path, gauge, mats, name="track", sleeper_gap=0.55, bed=True, rack=None):
    """rails (+ sleepers + gravel bed) swept along path. mats: (rail, sleeper, gravel[, rack])"""
    mb = MB()
    rw, rh = 0.07, 0.11
    prof = lambda off: [(off - rw / 2, 0.0), (off + rw / 2, 0.0), (off + rw / 2, rh), (off - rw / 2, rh)]
    pts = path.P[::2]; tans = path.T[::2]
    n = len(pts)
    for off in (-gauge / 2, gauge / 2):
        V, F = [], []
        for i in range(n):
            fr = frame_of(Vector(tans[i]))
            for (u, h) in prof(off):
                V.append(tuple(Vector(pts[i]) + fr @ Vector((0, u, h + 0.18))))
        for i in range(n - 1):
            for k in range(4):
                a, b = i * 4 + k, i * 4 + (k + 1) % 4
                F.append((a, b, b + 4, a + 4))
        mb.add(V, F, 0)
    s = 0.0
    while s < path.L:
        p, t = path.at(s)
        fr = frame_of(t)
        V = [tuple(p + fr @ Vector((dx * 0.12, dy * (gauge / 2 + 0.28), 0.115 + dz * 0.065)))
             for dz in (-1, 1) for dy in (-1, 1) for dx in (-1, 1)]
        F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        mb.add(V, F, 1)
        s += sleeper_gap
    if bed:
        V, F = [], []
        bw = gauge / 2 + 0.75
        for i in range(n):
            fr = frame_of(Vector(tans[i]))
            for (u, h) in ((-bw - 0.5, -0.35), (-bw, 0.02), (bw, 0.02), (bw + 0.5, -0.35)):
                V.append(tuple(Vector(pts[i]) + fr @ Vector((0, u, h))))
        for i in range(n - 1):
            for k in range(3):
                a = i * 4 + k
                F.append((a, a + 1, a + 5, a + 4))
        mb.add(V, F, 2)
    if rack is not None:            # Abt rack: two toothed bars, teeth staggered half a pitch
        pitch, toff = rack
        for j, yo in enumerate((-0.035, 0.035)):
            s = pitch * 0.5 * j
            while s < path.L:
                p, t = path.at(s)
                fr = frame_of(t)
                for (cx, cz, sx, sz) in ((0, 0.20, pitch, 0.06), (0, 0.255, pitch * 0.42, 0.05)):
                    V = [tuple(p + fr @ Vector((cx + dx * sx / 2, yo + dy * 0.012, toff + cz + dz * sz / 2)))
                         for dz in (-1, 1) for dy in (-1, 1) for dx in (-1, 1)]
                    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
                    mb.add(V, F, 3)
                s += pitch
    return mb.obj(name, mats)


# ── terrain ────────────────────────────────────────────────────────────
def fbm(x, y, oct=5, f=0.02, seed=0):
    s, a = 0.0, 1.0
    for k in range(oct):
        s += a * np.sin(x * f * (1.7 ** k) + 1.3 * k + seed) * np.cos(y * f * (1.9 ** k) * 1.1 + 0.7 * k + seed * 0.5)
        a *= 0.5
    return s


def heightfield(name, x0, x1, y0, y1, step, hfn, m):
    nx = int((x1 - x0) / step) + 1; ny = int((y1 - y0) / step) + 1
    xs = np.linspace(x0, x1, nx); ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys)
    Z = hfn(X, Y)
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    idx = np.arange(nx * ny).reshape(ny, nx)
    F = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(m)
    return link(ob)


def carve(hfn, paths, inner=2.6, outer=10.0, depth=0.35):
    """terrain follows the track: near the line the ground = nearest track height - depth (an embankment / cutting).
    Where a LOWER line passes close by (a crossing), that lower line wins inside its own corridor."""
    pts = np.concatenate([p.P[::3] for p in paths])

    def h(X, Y):
        Z = hfn(X, Y)
        fx, fy = X.ravel(), Y.ravel()
        out = Z.ravel().copy()
        best_d = np.full(fx.shape, 1e9); near_z = np.zeros(fx.shape); low_z = np.full(fx.shape, 1e9)
        for k in range(0, len(pts), 200):
            P = pts[k:k + 200]
            d = np.sqrt((fx[:, None] - P[None, :, 0]) ** 2 + (fy[:, None] - P[None, :, 1]) ** 2)
            low_z = np.minimum(low_z, np.where(d < inner + 0.6, P[None, :, 2], 1e9).min(1))
            j = d.argmin(1); dm = d[np.arange(len(fx)), j]
            better = dm < best_d
            near_z = np.where(better, P[j, 2], near_z); best_d = np.where(better, dm, best_d)
        tz = np.where(low_z < near_z - 1.5, low_z, near_z) - depth
        w = np.clip((best_d - inner) / (outer - inner), 0, 1); w = w * w * (3 - 2 * w)
        out = tz * (1 - w) + out * w
        return out.reshape(Z.shape)
    return h


def track_field(paths, extra, sigma=22.0):
    """natural ground that follows the line's height: Gaussian-weighted average of track heights + extra(X, Y)"""
    pts = np.concatenate([p.P[::6] for p in paths])

    def h(X, Y):
        fx, fy = X.ravel(), Y.ravel()
        num = np.zeros(fx.shape); den = np.full(fx.shape, 1e-6)
        for k in range(0, len(pts), 200):
            P = pts[k:k + 200]
            d2 = (fx[:, None] - P[None, :, 0]) ** 2 + (fy[:, None] - P[None, :, 1]) ** 2
            w = np.exp(-d2 / (2 * sigma * sigma)) + 1e-9
            num += (w * P[None, :, 2]).sum(1); den += w.sum(1)
        return (num / den).reshape(X.shape) + extra(X, Y)
    return h


def scatter(name, n, area, hfn, keep, make, m, seed=1):
    """merge n copies of make(rnd, x, y, z) → (V, F) into one mesh"""
    rnd = random.Random(seed); mb = MB(); k = 0; tries = 0
    x0, x1, y0, y1 = area
    while k < n and tries < n * 30:
        tries += 1
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if not keep(x, y):
            continue
        z = float(hfn(np.array([[x]]), np.array([[y]]))[0, 0])
        V, F, mi = make(rnd, x, y, z)
        mb.add(V, F, 0) if mi is None else [mb.add(v, f, i) for v, f, i in zip(V, F, mi)]
        k += 1
    return mb.obj(name, m if isinstance(m, (list, tuple)) else (m,), smooth=True)


def pine(rnd, x, y, z, s=1.0):
    """layered conifer: 4 cones + trunk"""
    h = rnd.uniform(9, 16) * s; r = h * rnd.uniform(0.2, 0.26)
    V, F, MI = [], [], []
    # trunk
    tv, tf = [], []
    n = 6
    for k in range(n):
        a = 2 * math.pi * k / n
        for hh in (0, h * 0.3):
            tv.append((x + 0.25 * s * math.cos(a), y + 0.25 * s * math.sin(a), z - 0.5 + hh))
    tf = [(2 * k, 2 * ((k + 1) % n), 2 * ((k + 1) % n) + 1, 2 * k + 1) for k in range(n)]
    V.append(tv); F.append(tf); MI.append(1)
    for L in range(4):
        z0 = z + h * (0.2 + 0.2 * L); rr = r * (1 - 0.22 * L); hh = h * 0.38
        cv = [(x, y, z0 + hh)]; n = 9
        for k in range(n):
            a = 2 * math.pi * k / n + rnd.uniform(0, 0.5)
            q = rr * rnd.uniform(0.8, 1.1)
            cv.append((x + q * math.cos(a), y + q * math.sin(a), z0 - rnd.uniform(0, 0.4)))
        cf = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [tuple(1 + k for k in range(n - 1, -1, -1))]
        V.append(cv); F.append(cf); MI.append(0)
    return V, F, MI


def bush(rnd, x, y, z, r=0.75):
    """rounded tea bush (squashed icosphere-ish)"""
    rr = r * rnd.uniform(0.8, 1.2); n, m_ = 8, 4
    V = [(x, y, z + rr * 0.85)]
    for j in range(1, m_):
        ph = math.pi / 2 * j / m_
        for k in range(n):
            a = 2 * math.pi * k / n
            q = rr * math.sin(ph) * rnd.uniform(0.9, 1.1)
            V.append((x + q * math.cos(a), y + q * math.sin(a), z + rr * 0.85 * math.cos(ph)))
    F = []
    for k in range(n):
        F.append((0, 1 + k, 1 + (k + 1) % n))
    for j in range(m_ - 2):
        for k in range(n):
            a = 1 + j * n + k; b = 1 + j * n + (k + 1) % n
            F.append((a, a + n, b + n, b))
    return [V], [F], [0]


# ── rolling stock ──────────────────────────────────────────────────────
def steam_loco(name, paint, scale=1.0, rack=False):
    """small saddle-tank steam engine, facing +X, rail top at z=0.29 (track adds 0.18 + rail 0.11)"""
    M = [paint, mat(name + "_blk", (0.02, 0.02, 0.022), 0.45, 0.6), mat(name + "_red", (0.5, 0.03, 0.02), 0.4, coat=0.4),
         mat(name + "_brass", (0.8, 0.55, 0.2), 0.25, 1.0), mat(name + "_glass", (0.05, 0.06, 0.07), 0.05),
         mat(name + "_lamp", (1, 0.9, 0.7), 0.3, emit=(1, 0.85, 0.55), estr=6)]
    mb = MB(); z0 = 0.29
    L = 4.6 * scale
    mb.box((0, 0, z0 + 0.55), (L, 1.25, 0.25), 1)                         # frame
    mb.box((L / 2 - 0.05, 0, z0 + 0.62), (0.15, 1.55, 0.4), 2)              # front buffer beam
    mb.box((-L / 2 + 0.05, 0, z0 + 0.62), (0.15, 1.55, 0.4), 2)
    mb.cyl((0.35, 0, z0 + 1.35), 0.55, 2.9, "x", 0)                         # boiler
    mb.cyl((1.85, 0, z0 + 1.35), 0.58, 0.35, "x", 1)                        # smokebox
    mb.cyl((2.05, 0, z0 + 1.35), 0.5, 0.06, "x", 1)
    mb.cyl((1.75, 0, z0 + 2.12), 0.16, 0.9, "z", 1, 16, 0.2)                # chimney
    mb.cyl((1.75, 0, z0 + 2.6), 0.24, 0.1, "z", 1, 16)
    mb.cyl((0.6, 0, z0 + 1.95), 0.2, 0.35, "z", 3, 16)                      # brass dome
    mb.box((0.55, 0, z0 + 1.45), (2.3, 1.45, 0.95), 0)                      # saddle tank
    mb.box((-1.55, 0, z0 + 1.55), (1.35, 1.5, 1.6), 0)                      # cab
    mb.box((-1.55, 0, z0 + 2.42), (1.6, 1.7, 0.1), 1)                       # roof
    for sy in (-1, 1):
        mb.box((-1.55, sy * 0.76, z0 + 1.85), (0.75, 0.02, 0.55), 4)        # cab windows
        mb.box((0.55, sy * 0.73, z0 + 1.45), (2.0, 0.02, 0.06), 3)          # brass line
    mb.box((-0.87, 0, z0 + 1.85), (0.02, 1.0, 0.45), 4)
    mb.cyl((2.13, 0, z0 + 1.95), 0.14, 0.12, "x", 5, 16)                    # headlamp
    for sy in (-1, 1):                                                      # buffers
        mb.cyl((L / 2 + 0.12, sy * 0.5, z0 + 0.62), 0.09, 0.25, "x", 1, 12)
        mb.cyl((-L / 2 - 0.12, sy * 0.5, z0 + 0.62), 0.09, 0.25, "x", 1, 12)
    wheels = []
    for wx in (-0.75, 0.35, 1.45):
        for sy in (-1, 1):
            mb.cyl((wx, sy * 0.42, z0 + 0.38), 0.4, 0.1, "y", 2, 24)
            mb.cyl((wx, sy * 0.48, z0 + 0.38), 0.12, 0.06, "y", 1, 12)
    for sy in (-1, 1):
        mb.box((0.35, sy * 0.53, z0 + 0.25), (2.4, 0.04, 0.08), 3)          # coupling rods
        mb.box((1.0, sy * 0.45, z0 + 0.62), (0.9, 0.3, 0.32), 1)            # cylinders
    ob = mb.obj(name, M)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def diesel_loco(name, paint, band):
    M = [paint, mat(name + "_blk", (0.02, 0.02, 0.022), 0.45, 0.6), band, mat(name + "_glass", (0.04, 0.05, 0.06), 0.05),
         mat(name + "_lamp", (1, 0.9, 0.7), 0.3, emit=(1, 0.85, 0.55), estr=30)]
    mb = MB(); z0 = 0.29
    mb.box((0, 0, z0 + 0.5), (7.0, 1.6, 0.3), 1)
    mb.box((0.6, 0, z0 + 1.35), (5.0, 1.35, 1.4), 0)        # long hood
    mb.box((-2.4, 0, z0 + 1.55), (1.6, 1.8, 1.9), 0)        # cab
    mb.box((-2.4, 0, z0 + 2.52), (1.8, 1.9, 0.08), 1)
    mb.box((0.6, 0, z0 + 1.0), (5.02, 1.37, 0.18), 2)       # cream band
    mb.box((-2.4, 0, z0 + 1.0), (1.62, 1.82, 0.18), 2)
    for sy in (-1, 1):
        mb.box((-2.4, sy * 0.91, z0 + 1.9), (1.0, 0.02, 0.6), 3)
    mb.box((-1.59, 0, z0 + 1.9), (0.02, 1.3, 0.6), 3)
    mb.cyl((3.12, 0, z0 + 1.85), 0.13, 0.1, "x", 4, 16)
    for bx in (-2.3, 2.3):
        mb.box((bx, 0, z0 + 0.25), (2.2, 1.0, 0.35), 1)
        for wx in (-0.6, 0.6):
            for sy in (-1, 1):
                mb.cyl((bx + wx, sy * 0.42, z0 + 0.1), 0.33, 0.1, "y", 1, 20)
    ob = mb.obj(name, M)
    return ob


def coach(name, paint, band, roofc=(0.45, 0.45, 0.46), L=6.2, W=1.85, H=1.95):
    M = [paint, mat(name + "_blk", (0.02, 0.02, 0.022), 0.5, 0.5), band, mat(name + "_glass", (0.03, 0.04, 0.05), 0.04),
         mat(name + "_roof", roofc, 0.6)]
    mb = MB(); z0 = 0.29
    mb.box((0, 0, z0 + 0.55), (L, W - 0.3, 0.2), 1)
    mb.box((0, 0, z0 + 0.65 + H / 2), (L, W, H), 0)
    mb.box((0, 0, z0 + 0.95), (L + 0.01, W + 0.01, 0.2), 2)
    mb.box((0, 0, z0 + 2.05), (L + 0.01, W + 0.01, 0.12), 2)
    nw = int(L / 0.9)
    for k in range(nw):
        x = -L / 2 + 0.55 + k * (L - 1.1) / (nw - 1)
        for sy in (-1, 1):
            mb.box((x, sy * (W / 2 + 0.005), z0 + 1.65), (0.55, 0.02, 0.6), 3)
    V, F = [], []
    n = 10
    for k in range(n + 1):                                   # curved roof
        a = math.pi * k / n
        for x in (-L / 2 - 0.05, L / 2 + 0.05):
            V.append((x, (W / 2 + 0.06) * math.cos(a), z0 + 0.65 + H + 0.22 * math.sin(a)))
    for k in range(n):
        a = 2 * k
        F.append((a, a + 2, a + 3, a + 1))
    mb.add(V, F, 4)
    for bx in (-L / 2 + 1.0, L / 2 - 1.0):
        mb.box((bx, 0, z0 + 0.3), (1.5, 1.0, 0.25), 1)
        for wx in (-0.45, 0.45):
            for sy in (-1, 1):
                mb.cyl((bx + wx, sy * 0.4, z0 + 0.06), 0.28, 0.08, "y", 1, 16)
    ob = mb.obj(name, M)
    return ob


class Train:
    """cars on a path; car i's centre sits `offs[i]` behind the head."""
    def __init__(self, cars, lengths, gap=0.5):
        self.cars = cars
        self.offs = []
        o = 0.0
        for L in lengths:
            self.offs.append(o + L / 2); o += L + gap
        self.length = o

    def place(self, path, s_head, flip=False):
        for ob, o in zip(self.cars, self.offs):
            s = s_head - o if not flip else s_head + o
            pa, _ = path.at(s - 1.6); pb, _ = path.at(s + 1.6)
            p = (pa + pb) / 2
            t = (pb - pa).normalized()
            if flip:
                t = -t
            ob.matrix_world = Matrix.Translation(p) @ frame_of(t).to_4x4()

    def head(self, path, s_head):
        return path.at(s_head)


class Steam:
    """puffs of volumetric steam from a chimney; positions recorded so they stay in the world as the train moves"""
    def __init__(self, n=18, life=2.2, rate=0.18, size=0.7, grow=3.5, rise=2.2, dens=2.5):
        self.m = smoke_mat(); self.n = n; self.life = life; self.rate = rate
        self.size, self.grow, self.rise, self.dens = size, grow, rise, dens
        self.obs = []
        for k in range(n):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
            ob = bpy.context.active_object; ob.name = f"puff{k}"
            ob.data.materials.append(self.m); ob["dens"] = 0.0
            self.obs.append(ob)
        self.hist = []

    def update(self, t, src_fn, wind=Vector((0.0, 0.0, 0.0))):
        """src_fn(time) → chimney world position at that time"""
        for k, ob in enumerate(self.obs):
            # puff k was born at the latest birth time ≡ k (mod n)
            j = math.floor((t / self.rate - k) / self.n)
            tb = (j * self.n + k) * self.rate
            age = t - tb
            if tb < -0.01 or age < 0 or age > self.life:
                ob.hide_render = True; continue
            ob.hide_render = False
            p0 = src_fn(tb)
            q = age / self.life
            r = self.size * (1 + self.grow * q ** 0.7)
            ob.location = p0 + Vector((0, 0, self.rise * age ** 0.8)) + wind * age
            ob.scale = (r, r * 0.95, r * 0.85)
            ob.rotation_euler = (k * 1.3, k * 0.7, age * 0.5)
            ob["dens"] = self.dens * (1 - q) ** 1.6
            ob.update_tag()



# ── realistic environment (Poly Haven CC0: HDRI sky, scanned textures, grass / ferns / firs / mossy rocks) ──
REAL = {"mr_loop", "mr_zigzag"}


def real_track_mats():
    rail = mat("rail", (0.42, 0.40, 0.38), 0.28, 1.0)
    sleeper = RK.pbr("sleeper", "oak_wood_planks", 1.6, "box", (0.32, 0.26, 0.2))
    gravel = RK.pbr("ballast", "bicolour_gravel", 0.7, "top", (1.3, 1.25, 1.15), 2.5)
    return rail, sleeper, gravel


def real_env(paths, hfn, area, fir_keep, n_firs, grass_zone, n_grass, seed=3, tea=None):
    """scanned ground texture, fir trees, grass + ferns beside the line, a few mossy rocks"""
    rnd = random.Random(seed)
    pp = np.concatenate([p.P[::3] for p in paths])

    def dtrack(x, y):
        return math.sqrt(np.min((pp[:, 0] - x) ** 2 + (pp[:, 1] - y) ** 2))

    def pts_for(n, box, ok, tries=40):
        out, k = [], 0
        x0, x1, y0, y1 = box
        while len(out) < n and k < n * tries:
            k += 1
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if ok(x, y):
                out.append((x, y, float(hfn(np.array([[x]]), np.array([[y]]))[0, 0]) - 0.04))
        return out
    firs = RK.import_set("fir_sapling_medium")
    RK.instancer(firs, pts_for(n_firs, area, lambda x, y: fir_keep(x, y) and dtrack(x, y) > 7), rnd, 1.3, 2.4, "firs")
    grass = RK.import_set("grass_medium_01")
    RK.instancer(grass, pts_for(n_grass, grass_zone, lambda x, y: 1.7 < dtrack(x, y) < 9), rnd, 1.6, 3.2, "grass")
    if tea:                  # tea-garden rows: big leafy clumps of the scanned grass set
        n, box, keep = tea
        big = [o for o in grass if "large" in o.name] or grass
        RK.instancer(big, pts_for(n, box, keep), rnd, 3.8, 5.5, "tea")
    ferns = RK.import_set("fern_02")
    RK.instancer(ferns, pts_for(n_grass // 25, grass_zone, lambda x, y: 2.2 < dtrack(x, y) < 10), rnd, 1.0, 1.8, "ferns")
    rocks = RK.import_set("rock_moss_set_01")
    RK.instancer(rocks, pts_for(22, area, lambda x, y: 4 < dtrack(x, y) < 30), rnd, 0.3, 0.8, "rocks")


def dhr_train(n_coaches):
    """DHR B-class-style blue saddle-tank engine with extra detail + bevelled edges, and blue/cream coaches"""
    paint = mat("dhr_blue", DHR_BLUE, 0.26, coat=0.8)
    loco = steam_loco("loco", paint)
    mb = MB(); z0 = 0.29
    for sy in (-1, 1):
        mb.cyl((0.55, sy * 0.80, z0 + 1.75), 0.022, 2.1, "x", 0, 8)          # handrails
        mb.cyl((-0.85, sy * 0.80, z0 + 1.45), 0.02, 0.9, "z", 0, 8)
        mb.cyl((1.25, sy * 0.62, z0 + 0.95), 0.05, 1.6, "x", 1, 10)          # steam pipes
        mb.box((-1.55, sy * 0.8, z0 + 0.95), (0.6, 0.12, 0.25), 2)          # cab steps
    mb.cyl((0.0, 0, z0 + 1.98), 0.16, 0.25, "z", 1, 16)                       # sand dome
    mb.cyl((2.10, 0, z0 + 1.35), 0.42, 0.06, "x", 0, 32)                      # smokebox door ring
    mb.cyl((2.14, 0, z0 + 1.35), 0.06, 0.08, "x", 1, 12)
    mb.cyl((1.75, 0, z0 + 2.62), 0.26, 0.06, "z", 1, 16)                      # chimney rim
    mb.cyl((-0.3, 0, z0 + 2.05), 0.05, 0.35, "z", 1, 8)                       # whistle
    det = mb.obj("loco_det", (mat("det_blk", (0.02, 0.02, 0.022), 0.4, 0.8), mat("det_brass", (0.85, 0.6, 0.25), 0.22, 1.0),
                              mat("det_red", (0.55, 0.04, 0.02), 0.35, coat=0.4)))
    det.parent = loco
    cream = mat("cream", (0.75, 0.66, 0.48), 0.4)
    cs = [coach(f"c{k}", mat(f"cb{k}", DHR_BLUE, 0.3, coat=0.6), cream, L=5.6, W=1.7, H=1.85) for k in range(n_coaches)]
    RK.bevel([loco] + cs, 0.02)
    return loco, cs

# ══════════════════════════════════════════════════════════════════════
#  mr_loop — the spiral loop on a Darjeeling hillside
# ══════════════════════════════════════════════════════════════════════
LOOP_R = 17.0
GRASS = [(0.2, (0.035, 0.07, 0.02)), (0.42, (0.07, 0.12, 0.035)), (0.6, (0.12, 0.15, 0.05)), (0.74, (0.16, 0.15, 0.07)),
         (0.88, (0.19, 0.15, 0.10))]
LOOP_G = 0.052
DHR_BLUE = (0.035, 0.12, 0.42)


def loop_path():
    """approach (heading +y along x = R) → 300° CCW loop → straight exit crossing OVER the approach"""
    R = LOOP_R
    pts = []
    for y in np.linspace(-70, 0, 60):
        pts.append((R, y))
    for a in np.linspace(0, math.radians(300), 160)[1:]:
        pts.append((R * math.cos(a), R * math.sin(a)))
    a = math.radians(300); tx, ty = -math.sin(a), math.cos(a)
    px, py = R * math.cos(a), R * math.sin(a)
    for d in np.linspace(0, 80, 60)[1:]:
        pts.append((px + tx * d, py + ty * d))
    P = np.array(pts)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    z = s * LOOP_G
    return Path(np.column_stack([P, z])), s


def loop_ground(X, Y):
    return 0.06 * (Y + 20) + 0.03 * X + 2.2 * fbm(X, Y, 4, 0.03, 1.0) - 4


def build_loop():
    path, _ = loop_path()
    # crossing point: the exit passes over the approach at x = R
    RK.hdri_world(1.0, 1.2, (0.55, -0.35, 0.38), 3.6)
    track(path, 0.61, real_track_mats())
    # find where the exit passes over the approach
    sx = None
    for i in range(len(path.P)):
        x, y, z = path.P[i]
        if path.s[i] > 100 and abs(x - LOOP_R) < 0.3:
            sx = i; break
    cz = path.P[sx, 2]; cy = path.P[sx, 1]
    hfn = carve(track_field([path], lambda X, Y: 1.6 * fbm(X, Y, 4, 0.035, 1.0) + 0.0004 * ((X - 0) ** 2 + (Y + 0) ** 2) * 0
                            + 0.05 * np.clip(np.hypot(X, Y) - 40, 0, None) * (Y > -40)), [path], 2.4, 12, 0.4)
    # cut a gap under the bridge: ground there follows the LOWER line (carve already takes the lowest)
    grass = RK.pbr("ground", "aerial_grass_rock", 0.09, "top", (0.62, 0.9, 0.5), 1.0, (80, 900), vary=0.35)
    heightfield("ground", -140, 140, -150, 170, 1.0, hfn, grass)
    # girder bridge carrying the exit line over the approach (deck + lattice sides + stone abutments)
    steel = mat("steel", (0.12, 0.13, 0.14), 0.5, 0.7)
    stone = stone_mat("stone")
    mb = MB()
    _, t = path.at(path.s[sx]); fr = frame_of(t)
    p = Vector(path.P[sx])
    span = 9.0
    for sy in (-1, 1):
        for k in range(12):
            u = -span / 2 + span * k / 11
            mb.box(tuple(p + fr @ Vector((u, sy * 1.15, 0.6))), (0.08, 0.08, 1.2), 0, fr)
        mb.box(tuple(p + fr @ Vector((0, sy * 1.15, 1.2))), (span, 0.12, 0.12), 0, fr)
        mb.box(tuple(p + fr @ Vector((0, sy * 1.15, -0.05))), (span, 0.14, 0.3), 0, fr)
        for k in range(11):
            u0 = -span / 2 + span * k / 11; u1 = u0 + span / 11
            a = p + fr @ Vector((u0, sy * 1.15, 0.0)); b = p + fr @ Vector((u1, sy * 1.15, 1.2))
            c = (a + b) / 2; d = (b - a)
            rot = frame_of(d.normalized()) if k % 2 == 0 else frame_of(d.normalized())
            mb.box(tuple(c), (d.length, 0.05, 0.05), 0, frame_of(d.normalized()))
    mb.box(tuple(p + fr @ Vector((0, 0, -0.12))), (span, 2.5, 0.2), 0, fr)
    mb.obj("bridge", (steel,))
    # retaining walls of the cutting the lower line runs through, under the bridge
    ab = MB()
    zl = float(np.interp(cy, path.P[:60, 1], path.P[:60, 2]))
    for sx_ in (-1, 1):
        for k in range(14):
            yy = cy - 8.5 + k * 17 / 13
            hgt = (cz - 0.3) - (zl - 0.6) - 3.6 * (abs(yy - cy) / 8.5) ** 2
            if hgt > 0.3:
                ab.box((LOOP_R + sx_ * 2.25, yy, zl - 0.6 + hgt / 2), (0.9, 17 / 13 + 0.02, hgt), 0)
    ab.obj("walls", (stone,))
    # tea bushes (rows on the slope inside/around the loop) + pines further out
    leaf = noise_mat("tea", [(0.3, (0.03, 0.10, 0.02)), (0.6, (0.07, 0.17, 0.035)), (0.8, (0.12, 0.22, 0.05))], 3, 0.6,
                     hz=(80, 700))
    pts2 = path.P[::4]

    def far_from_track(x, y, d=4.0):
        return np.min((pts2[:, 0] - x) ** 2 + (pts2[:, 1] - y) ** 2) > d * d

    def tea_keep(x, y):
        return (math.sin(y * 2.4 + 0.25 * x) > 0.35) and far_from_track(x, y, 3.4) and fbm(x, y, 2, 0.05, 3) > -0.5
    real_env([path], hfn, (-140, 140, -150, 170),
             lambda x, y: (abs(x) > 50 or abs(y) > 55 or fbm(x, y, 2, 0.04, 7) > 0.55) and not (12 < x < 62 and -25 < y < 62),
             520, (0, 45, -75, 10), 7000, tea=(9000, (-80, 80, -80, 85), tea_keep))
    # distant snowy ranges (Kangchenjunga-like) far behind (+y)
    def mtn(X, Y):
        q = np.clip((Y - 600) / 300, 0, 1)
        ridge = np.abs(np.sin(X * 0.004 + 1) * np.cos(X * 0.0023)) + 0.4 * np.abs(np.sin(X * 0.011 + 2))
        return q * (260 + 520 * ridge * (0.6 + 0.4 * fbm(X, Y, 5, 0.006, 2))) - 60
    snow = noise_mat("mtn", [(0.3, (0.09, 0.08, 0.08)), (0.7, (0.16, 0.15, 0.15))], 0.01, 0.8, hz=(500, 4500), snow=(330, 120),
                     rock_slope=0.5)
    heightfield("range", -2600, 2600, 450, 1500, 18, mtn, snow)
    def mid(X, Y):
        return 40 + 90 * (0.5 + 0.5 * fbm(X, Y, 4, 0.008, 5)) * np.clip((Y - 200) / 150, 0, 1) - 30
    hill2 = noise_mat("hill2", [(0.3, (0.04, 0.09, 0.03)), (0.7, (0.08, 0.14, 0.05))], 0.02, 0.4, hz=(120, 1300))
    heightfield("midhills", -1200, 1200, 170, 520, 10, mid, hill2)
    # train: blue toy steam engine + 3 coaches
    loco, cs = dhr_train(3)
    tr = Train([loco] + cs, [4.6, 5.6, 5.6, 5.6], 0.45)
    steam = Steam(20, 2.6, 0.13, 0.35, 3.8, 2.2, 3.4)
    def head_s(t):          # 5 m/s through the hook (passes under the bridge ~2.6 s), then 3.4 m/s round the loop
        return 32.0 + (5.0 * t if t < 5.5 else 27.5 + 3.4 * (t - 5.5))

    def chimney(t):
        p, tg = path.at(head_s(t) - 2.3 + 1.75)
        return p + Vector((0, 0, 0.29 + 2.6 + 0.2))
    def anim(t):
        tr.place(path, head_s(t))
        steam.update(t, chimney, Vector((0.25, 0.15, 0)))
    ANIM.append(anim)
    G = {"path": path, "head": head_s, "cross": (p, fr)}
    return G


def cams_loop(G, t):
    """hook: low beside the line as the train comes at us and runs under the bridge → rise over the whole loop"""
    if WIDE:
        ks = [(0.0, (20.3, -21.0, 3.9, 17.0, -40.0, 3.4)),
              (2.8, (21.6, -19.0, 6.4, 16.5, -26.0, 4.2)),
              (5.6, (52.0, 38.0, 44.0, 3.0, -4.0, 0.0)),
              (11.0, (40.0, 58.0, 56.0, 0.0, -2.0, 0.0))]
    else:
        ks = [(0.0, (20.3, -21.0, 3.95, 17.0, -40.0, 3.6)),
              (2.8, (21.6, -19.0, 6.6, 16.5, -26.0, 4.4)),
              (5.6, (54.0, 44.0, 56.0, 3.0, -5.0, 0.0)),
              (11.0, (42.0, 64.0, 70.0, 0.0, -3.0, 0.0))]
    v = keys(t, ks)
    return (v[0], v[1], v[2]), (v[3], v[4], v[5])


# ══════════════════════════════════════════════════════════════════════
#  mr_zigzag — Z-reverse
# ══════════════════════════════════════════════════════════════════════
def zig_paths():
    g = 0.045
    # leg A: from (−45, −10) up-right to the switch S=(10, 6) and on into the dead end E=(24, 10)
    A = [(-48, -14), (-20, -6), (0, 2), (10, 6), (24, 10)]
    # leg B: from S back up-left to (−40, 30)
    B = [(10, 6), (-5, 14), (-25, 24), (-48, 34)]

    def with_z(pts, z0):
        P = np.array(pts, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        return np.column_stack([P, z0 + s * g]), s
    PA, sA = with_z(A, 0.0)
    zS = float(np.interp(np.linalg.norm(np.array(A[3]) - np.array(A[0])) * 0 + sA[3], sA, PA[:, 2]))
    PB, sB = with_z(B, zS)
    # dead end climbs a touch less (flat headshunt)
    PA[4, 2] = PA[3, 2] + 0.3
    pathA = Path(PA)
    # Q: from the dead end back to S, then up leg B
    Q = np.vstack([PA[[4, 3]], PB[1:]])
    pathQ = Path(Q)
    return pathA, pathQ, PB


def zig_ground(X, Y):
    return 0.045 * (np.hypot(X + 10, Y - 8) * 0.2) + 0.06 * Y + 1.5 * fbm(X, Y, 4, 0.035, 4) - 2.5


def build_zigzag():
    pathA, pathQ, PB = zig_paths()
    RK.hdri_world(1.0, 0.6, (0.6, -0.4, 0.55), 3.6)
    tm = real_track_mats()
    track(pathA, 0.61, tm, "trackA")
    track(Path(PB), 0.61, tm, "trackB")
    # buffer stop at the dead end
    red = mat("bufred", (0.55, 0.05, 0.03), 0.4)
    e, te = pathA.at(pathA.L)
    mb = MB(); fr = frame_of(te)
    mb.box(tuple(e + fr @ Vector((0.4, 0, 0.75))), (0.3, 1.6, 0.6), 0, fr)
    for sy in (-1, 1):
        mb.box(tuple(e + fr @ Vector((0.4, sy * 0.6, 0.4))), (0.3, 0.2, 0.8), 0, fr)
    mb.obj("bufferstop", (red,))
    hfn = carve(zig_ground, [pathA, Path(PB)], 2.4, 9, 0.4)
    grass = RK.pbr("ground", "aerial_grass_rock", 0.09, "top", (0.62, 0.9, 0.5), 1.0, (80, 900), vary=0.35)
    heightfield("ground", -110, 110, -90, 140, 1.0, hfn, grass)
    leaf = noise_mat("tea", [(0.3, (0.03, 0.10, 0.02)), (0.6, (0.07, 0.17, 0.035)), (0.8, (0.12, 0.22, 0.05))], 3, 0.6,
                     hz=(80, 700))
    pts = np.vstack([pathA.P[::4], Path(PB).P[::4]])

    def far(x, y, d):
        return np.min((pts[:, 0] - x) ** 2 + (pts[:, 1] - y) ** 2) > d * d
    real_env([pathA, Path(PB)], hfn, (-110, 110, -90, 140), lambda x, y: abs(x) > 50 or y > 55 or y < -40,
             300, (-50, 40, -25, 40), 6000, 11,
             tea=(5000, (-90, 90, -70, 110), lambda x, y: math.sin(y * 2.4 + 0.3 * x) > 0.35 and far(x, y, 3.4)))
    def mtn(X, Y):
        q = np.clip((Y - 500) / 300, 0, 1)
        ridge = np.abs(np.sin(X * 0.004 + 1) * np.cos(X * 0.0023)) + 0.4 * np.abs(np.sin(X * 0.011 + 2))
        return q * (240 + 480 * ridge * (0.6 + 0.4 * fbm(X, Y, 5, 0.006, 2))) - 60
    snow = noise_mat("mtn", [(0.3, (0.09, 0.08, 0.08)), (0.7, (0.16, 0.15, 0.15))], 0.01, 0.8, hz=(500, 4500),
                     snow=(320, 120), rock_slope=0.5)
    heightfield("range", -2600, 2600, 380, 1400, 18, mtn, snow)
    loco, cs = dhr_train(2)
    tr = Train([loco] + cs, [4.6, 5.6, 5.6], 0.45)
    steam = Steam(18, 2.4, 0.13, 0.35, 3.6, 2.2, 3.4)
    sA_stop = pathA.L - 1.2          # loco nose stops just before the buffer stop
    T1, T2 = 2.3, 2.75               # forward until T1, pause, reverse from T2

    def state(t):
        if t < T1:
            q = t / T1
            s = sA_stop - 22 * (1 - q) ** 1.4 if q < 1 else sA_stop
            return "A", min(s, sA_stop)
        if t < T2:
            return "A", sA_stop
        u = (t - T2)
        return "Q", 1.2 + 3.6 * u + 0.6 * u * u

    def chimney(t):
        ph, s = state(t)
        if ph == "A":
            p, _ = pathA.at(s - 0.55)
        else:
            p, _ = pathQ.at(s + 0.55)
        return p + Vector((0, 0, 3.1))
    def anim(t):
        ph, s = state(t)
        if ph == "A":
            tr.place(pathA, s)
        else:
            tr.place(pathQ, s, flip=True)
        steam.update(t, chimney, Vector((0.2, 0.2, 0)))
    ANIM.append(anim)
    return {"A": pathA}


def cams_zig(G, t):
    if WIDE:
        ks = [(0.0, (-8.0, -30.0, 19.0, 6.0, 8.0, 1.0)), (5.0, (-5.0, -26.0, 17.0, 4.0, 10.0, 1.0))]
    else:
        ks = [(0.0, (-6.0, -34.0, 26.0, 5.0, 10.0, 1.0)), (5.0, (-4.0, -30.0, 24.0, 3.0, 12.0, 1.0))]
    v = keys(t, ks)
    return v[:3], v[3:]


# ══════════════════════════════════════════════════════════════════════
#  mr_rack — Nilgiri rack and pinion
# ══════════════════════════════════════════════════════════════════════
RACK_G = 0.08          # 1 in 12.5
PINION_R, PINION_N = 0.30, 20
PITCH = 2 * math.pi * PINION_R / PINION_N
GEAR_Z = 0.28 + PINION_R - 0.02          # rack tooth tips at ~0.28 above the path; gear teeth reach down into them


def rack_path():
    pts = []
    for x in np.linspace(-90, 90, 200):
        y = 6 * math.sin(x * 0.012)
        pts.append((x, y, (x + 90) * RACK_G))
    return Path(pts)


def rack_ground(X, Y):
    base = (X + 90) * RACK_G
    side = 0.18 * Y + 0.004 * Y * Y
    return base + side + 1.6 * fbm(X, Y, 4, 0.04, 6) - 1.5


def build_rack():
    path = rack_path()
    sky_and_sun((0.35, -0.7, 0.5), 0.5, 3.4)
    rail = mat("rail", (0.32, 0.30, 0.28), 0.32, 0.9)
    sleeper = mat("sleeper", (0.20, 0.13, 0.08), 0.8)
    gravel = noise_mat("gravel", [(0.3, (0.16, 0.14, 0.12)), (0.7, (0.28, 0.26, 0.23))], 6, 0.8, hz=(60, 600))
    rackm = mat("rack", (0.24, 0.23, 0.22), 0.3, 1.0)
    track(path, 1.0, (rail, sleeper, gravel, rackm), "track", 0.6, rack=(PITCH, 0.0))
    hfn = carve(rack_ground, [path], 2.8, 10, 0.4)
    grass = noise_mat("grass", [(0.25, (0.04, 0.11, 0.03)), (0.5, (0.08, 0.18, 0.05)), (0.7, (0.15, 0.21, 0.07)),
                                (0.85, (0.22, 0.17, 0.10))], 0.09, 0.5, hz=(70, 800), rock_slope=0.75)
    heightfield("ground", -120, 120, -90, 110, 1.0, hfn, grass)
    pts = path.P[::4]

    def far(x, y, d):
        return np.min((pts[:, 0] - x) ** 2 + (pts[:, 1] - y) ** 2) > d * d
    leaf = noise_mat("leaf", [(0.3, (0.02, 0.07, 0.02)), (0.6, (0.05, 0.13, 0.03)), (0.8, (0.10, 0.18, 0.04))], 2.5, 0.6,
                     hz=(70, 800))
    bark = mat("bark", (0.09, 0.06, 0.04), 0.9)
    scatter("trees", 520, (-120, 120, -90, 110), hfn, lambda x, y: far(x, y, 6) and not (-48 < y < 0 and -45 < x < 40),
            lambda r, x, y, z: pine(r, x, y, z, 0.8), (leaf, bark), 21)
    scatter("shrub", 1400, (-120, 120, -90, 110), hfn, lambda x, y: far(x, y, 3.2),
            lambda r, x, y, z: bush(r, x, y, z, 0.9), leaf, 22)
    # blue Nilgiri hills far away
    def blue(X, Y):
        return 30 + 260 * (0.5 + 0.5 * fbm(X, Y, 5, 0.004, 8)) * np.clip((-Y - 300) / 300, 0, 1)
    bl = noise_mat("blue", [(0.3, (0.05, 0.08, 0.06)), (0.7, (0.09, 0.12, 0.08))], 0.01, 0.4, hz=(250, 2600))
    heightfield("bluehills", -2500, 2500, -1800, -250, 16, blue, bl)
    # NMR: dark blue loco with red buffer beam; pushes cream/blue coaches uphill from the downhill end
    paint = mat("nmr_paint", (0.02, 0.05, 0.16), 0.35, coat=0.5)
    loco = steam_loco("loco", paint)
    # pinion under the loco: two staggered gears + the axle
    gm = mat("gear", (0.16, 0.15, 0.14), 0.32, 1.0)
    gb = MB()
    gb.gear((0, -0.035, 0), PINION_R, 0.05, PINION_N, 0.09, 0)
    gb.gear((0, 0.035, 0), PINION_R, 0.05, PINION_N, 0.09, 0, phase=math.pi / PINION_N)
    gb.cyl((0, 0, 0), 0.08, 0.22, "y", 0, 16)
    gear = gb.obj("pinion", (gm,))
    cream = mat("cream", (0.80, 0.70, 0.52), 0.4)
    fl = bpy.data.lights.new("fill", "POINT"); fl.energy = 40; fl.shadow_soft_size = 0.4; fl.color = (1, 0.92, 0.8)
    flo = bpy.data.objects.new("fill", fl); link(flo)
    cs = [coach(f"c{k}", mat(f"cb{k}", (0.05, 0.12, 0.38), 0.35, coat=0.5), cream, L=6.0, W=2.0, H=2.0) for k in range(2)]
    # train order uphill (+x): coach, coach, loco (loco pushes from the back)
    tr = Train(cs + [loco], [6.0, 6.0, 4.6], 0.45)
    steam = Steam(16, 2.6, 0.22, 0.55, 3.4, 2.2, 2.4)
    v = 0.9

    def head_s(t):
        return 101.0 + v * t

    def loco_s(t):
        return head_s(t) - tr.offs[2]

    def chimney(t):
        p, _ = path.at(loco_s(t) + 1.75)
        return p + Vector((0, 0, 3.1))
    def anim(t):
        tr.place(path, head_s(t))
        s = loco_s(t) - 0.2
        p, tg = path.at(s)
        fr = frame_of(tg)
        ang = (s / PINION_R)
        gear.matrix_world = Matrix.Translation(p + fr @ Vector((0, 0, GEAR_Z))) @ fr.to_4x4() @ \
            Matrix.Rotation(ang, 4, "Y")
        flo.location = p + fr @ Vector((0.4, -0.35, 0.2))
        fl.energy = 60 if t < RACK_CUT else 0
        for ob in [loco] + cs:
            ob.hide_render = t < RACK_CUT
        flo.location = p + fr @ Vector((0.3, -0.9, 0.9))
        steam.update(t, chimney, Vector((-0.3, 0.2, 0)))
    ANIM.append(anim)
    return {"path": path, "loco_s": loco_s}


RACK_CUT = 2.4          # macro (loco hidden: cutaway of the gear on the rack) → hard cut to the train on the slope


def cams_rack(G, t):
    path = G["path"]; s = G["loco_s"](t) - 0.2
    p, tg = path.at(s); fr = frame_of(tg)

    def rel(v):
        return tuple(p + fr @ Vector(v))
    if t < RACK_CUT:
        q = t / RACK_CUT
        return rel((0.3 - 0.5 * q, -1.9 if WIDE else -2.3, 0.5)), rel((0.0, 0.0, GEAR_Z - 0.1))
    if WIDE:
        a = [(RACK_CUT, rel((-4.0, -7.0, 1.4)) + rel((1.0, 0, 1.0))), (6.5, rel((-9.0, -16.0, 3.4)) + rel((4.0, 0, 2.2))),
             (11.0, rel((-12.0, -24.0, 5.5)) + rel((6.0, 0, 2.6)))]
    else:
        a = [(RACK_CUT, rel((-4.5, -8.0, 1.6)) + rel((1.0, 0, 1.2))), (6.5, rel((-11.0, -20.0, 4.0)) + rel((4.0, 0, 2.6))),
             (11.0, rel((-14.0, -30.0, 6.5)) + rel((6.0, 0, 3.0)))]
    v = keys(t, a)
    return v[:3], v[3:]


# ══════════════════════════════════════════════════════════════════════
#  mr_tunnel — Kalka–Shimla gallery bridge + tunnel
# ══════════════════════════════════════════════════════════════════════
TUN_X = 50.0          # tunnel portal at x = TUN_X


def tun_path():
    pts = []
    for x in np.linspace(-140, TUN_X + 420, 400):
        y = 0.0 if x > -10 else 0.0035 * (x + 10) ** 2 * 0.25
        pts.append((x, y, 20 + (x + 140) * 0.02))
    return Path(pts)


def deck_z(x):
    return 20 + (x + 140) * 0.02


def tun_base(X, Y):
    valley = deck_z(X) - 22 * np.exp(-(X / 30.0) ** 2)
    mtn = np.clip((X - (TUN_X - 8)) * 1.6, 0, 75) * np.exp(-(Y / 140.0) ** 2)
    return valley + 0.12 * np.abs(Y) + mtn + 2.2 * fbm(X, Y, 4, 0.03, 12) - 0.5


def build_tunnel():
    path = tun_path()
    sky_and_sun((0.3, -0.75, 0.48), 0.5, 3.6)
    rail = mat("rail", (0.32, 0.30, 0.28), 0.35, 0.9)
    sleeper = mat("sleeper", (0.17, 0.11, 0.07), 0.8)
    gravel = noise_mat("gravel", [(0.3, (0.16, 0.14, 0.12)), (0.7, (0.28, 0.26, 0.23))], 6, 0.8, hz=(60, 600))
    track(path, 0.762, (rail, sleeper, gravel))
    stone = stone_mat("stone", (0.40, 0.36, 0.30), 0.9)
    # multi-arch gallery bridge over the gorge: tiers of arches (like the Kanoh bridge)
    mb = MB()
    tiers = [(-34, 34, 6.0, 5.2), (-26, 26, 6.0, 5.2), (-18, 18, 6.0, 5.2)]   # (x0, x1, bay, tier height)
    def ground_at(x):
        return float(tun_base(np.array([[x]]), np.array([[0.0]]))[0, 0])
    bw = 3.4
    for x in np.arange(-36, 36.1, 6.0):
        # pier from ground to deck
        zg = ground_at(x) - 2; zt = deck_z(x) - 0.4
        if zt - zg > 0.5:
            mb.box((x, 0, (zg + zt) / 2), (1.3, bw, zt - zg), 0)
    # arches: for each tier level, a horizontal band with semicircular openings → build as wall segments between piers
    for lvl in range(4):
        zt = deck_z(0) - 0.4 - lvl * 6.0
        for x0 in np.arange(-36, 30.1, 6.0):
            x1 = x0 + 6.0; cx = (x0 + x1) / 2
            if ground_at(cx) > zt - 2.5:
                continue
            n = 10
            for k in range(n):
                a0 = math.pi * k / n; a1 = math.pi * (k + 1) / n
                r = 2.35
                for (aa, bb) in ((a0, a1),):
                    xa, xb = cx + r * math.cos(aa), cx + r * math.cos(bb)
                    za, zb = zt - 2.6 + r * math.sin(aa), zt - 2.6 + r * math.sin(bb)
                    # spandrel column above the arch segment
                    xm = (xa + xb) / 2; zm = (za + zb) / 2
                    mb.box((xm, 0, (zm + zt) / 2 + 0.1), (abs(xb - xa) + 0.02, bw, zt - zm + 0.2), 0)
            mb.box((cx, 0, zt + 0.15), (6.0, bw + 0.3, 0.3), 0)            # cornice / band
    # parapet + deck
    for x in np.arange(-36, 36, 1.0):
        mb.box((x + 0.5, 0, deck_z(x + 0.5) - 0.2), (1.02, bw, 0.4), 0)
        for sy in (-1, 1):
            mb.box((x + 0.5, sy * (bw / 2 - 0.1), deck_z(x + 0.5) + 0.35), (1.02, 0.25, 0.7), 0)
    mb.obj("gallery", (stone,))
    # tunnel: portal face + tube interior; mountain ground with the hole
    west = Path(path.P[path.P[:, 0] < -37]); east = Path(path.P[(path.P[:, 0] > 37) & (path.P[:, 0] < TUN_X + 1)])
    hfn0 = carve(tun_base, [west, east], 2.6, 10, 0.4)
    grass = noise_mat("grass", [(0.2, (0.035, 0.07, 0.02)), (0.42, (0.07, 0.12, 0.035)), (0.6, (0.12, 0.15, 0.05)),
                                (0.74, (0.16, 0.15, 0.07)), (0.88, (0.21, 0.17, 0.11))], 0.12, 0.8, hz=(80, 1000), rock_slope=0.4)

    def hfn(X, Y):           # a slot where the tunnel runs (the cover strip below closes it from outside)
        Z = hfn0(X, Y)
        return np.where((X > TUN_X - 0.3) & (np.abs(Y) < 3.0), deck_z(X) - 0.4, Z)
    heightfield("ground", -220, 260, -160, 160, 1.2, hfn, grass)
    heightfield("cover", TUN_X + 0.7, TUN_X + 405, -3.4, 3.4, 0.6, tun_base, grass)
    # portal
    pz = deck_z(TUN_X); pm = MB()
    r = 2.3
    face = []
    n = 16
    for k in range(n + 1):
        a = math.pi * k / n
        face.append((TUN_X, r * math.cos(a), pz + 2.6 + r * math.sin(a) * 0.9))
    # stone face: a thick wall with an arched hole → build as ring of quads between arch and outer rectangle
    outer = []
    for k in range(n + 1):
        a = math.pi * k / n
        outer.append((TUN_X, 5.5 * math.cos(a) if abs(math.cos(a)) > 1e-3 else 0.0, pz + 2.6 + 6.0 * math.sin(a)))
    for k in range(n):
        for dx in (0.0,):
            a, b, c, d = face[k], face[k + 1], outer[k + 1], outer[k]
            V = [a, b, c, d, (a[0] - 1.2, a[1], a[2]), (b[0] - 1.2, b[1], b[2]), (c[0] - 1.2, c[1], c[2]), (d[0] - 1.2, d[1], d[2])]
            F = [(4, 5, 6, 7), (0, 1, 5, 4)]
            pm.add(V, F, 0)
    # side walls of the portal down to rail level
    for sy in (-1, 1):
        pm.box((TUN_X - 0.6, sy * (r + 1.6), pz + 1.3), (1.2, 3.2, 2.6), 0)
    pm.box((TUN_X - 0.6, 0, pz + 2.6 + 6.3), (1.4, 12.5, 0.6), 0)
    # tube
    dark = mat("tube", (0.12, 0.11, 0.10), 0.95)
    for k in range(n):
        a0 = math.pi * k / n; a1 = math.pi * (k + 1) / n
        V = []
        for x in (TUN_X, TUN_X + 400):
            for a in (a0, a1):
                V.append((x, r * math.cos(a), deck_z(x) + 2.6 + r * math.sin(a) * 0.9))
        pm.add(V, [(0, 1, 3, 2)], 1)
    for sy in (-1, 1):
        V = [(TUN_X, sy * r, deck_z(TUN_X) - 0.2), (TUN_X + 400, sy * r, deck_z(TUN_X + 400) - 0.2),
             (TUN_X + 400, sy * r, deck_z(TUN_X + 400) + 2.6), (TUN_X, sy * r, deck_z(TUN_X) + 2.6)]
        pm.add(V, [(0, 1, 2, 3)], 1)
    pm.obj("portal", (stone, dark))
    # lamps inside the tunnel every 25 m + the exit glow
    lampm = mat("tlamp", (1, 0.8, 0.5), 0.4, emit=(1, 0.75, 0.4), estr=80)
    lm = MB()
    for x in np.arange(TUN_X + 15, TUN_X + 395, 25):
        lm.box((x, r - 0.2, deck_z(x) + 3.3), (0.7, 0.12, 0.2), 0)
    lm.obj("tlamps", (lampm,))
    exitm = mat("exit", (1, 1, 1), 0.5, emit=(1.0, 0.97, 0.9), estr=40)
    ex = MB(); ex.box((TUN_X + 399, 0, deck_z(TUN_X + 399) + 2.4), (0.2, 2 * r, 4.4), 0)
    ex.obj("exitglow", (exitm,))
    # pines on the slopes
    needle = noise_mat("needle", [(0.3, (0.012, 0.04, 0.02)), (0.7, (0.03, 0.08, 0.03))], 2, 0.5, hz=(70, 1000))
    bark = mat("bark", (0.09, 0.06, 0.04), 0.9)
    pts = path.P[::4]

    def keep(x, y):
        d2 = np.min((pts[:, 0] - x) ** 2 + (pts[:, 1] - y) ** 2)
        return d2 > 36 and not (abs(x) < 40 and abs(y) < 8) and not (-75 < y < -4 and -40 < x < 45)
    scatter("pines", 1500, (-220, 260, -160, 160), hfn, keep, lambda rr, x, y, z: pine(rr, x, y, z, 1.0), (needle, bark), 31)
    def mtn(X, Y):
        q = np.clip((-Y - 350) / 250, 0, 1) + np.clip((Y - 350) / 250, 0, 1)
        return q * (120 + 260 * (0.5 + 0.5 * fbm(X, Y, 5, 0.005, 3))) - 20
    far = noise_mat("far", [(0.3, (0.04, 0.08, 0.03)), (0.7, (0.08, 0.12, 0.05))], 0.01, 0.4, hz=(250, 2600))
    heightfield("far", -2500, 2500, -1600, 1600, 20, mtn, far)
    # KSR train: red-and-cream diesel + coaches
    red = mat("ksr_red", (0.40, 0.04, 0.03), 0.35, coat=0.6)
    cream = mat("cream", (0.80, 0.70, 0.52), 0.4)
    loco = diesel_loco("loco", red, cream)
    cs = [coach(f"c{k}", mat(f"cr{k}", (0.40, 0.04, 0.03), 0.35, coat=0.5), cream, L=6.5, W=1.9, H=2.0) for k in range(3)]
    tr = Train([loco] + cs, [7.0, 6.5, 6.5, 6.5], 0.45)
    headl = bpy.data.lights.new("hl", "SPOT"); headl.energy = 2500; headl.spot_size = math.radians(55); headl.color = (1, 0.88, 0.7)
    hl = bpy.data.objects.new("hl", headl); link(hl)

    def head_s(t):
        return 135.0 + (6.8 * t if t < 8.0 else 54.4 + 9.0 * (t - 8.0))

    def anim(t):
        s = head_s(t)
        tr.place(path, s)
        p, tg = path.at(s + 0.2)
        hl.matrix_world = Matrix.Translation(p + Vector((0, 0, 2.1))) @ (frame_of(tg) @ Matrix.Rotation(-math.pi / 2, 3, "Y")).to_4x4()
    ANIM.append(anim)
    return {"path": path, "head": head_s}


def cams_tunnel(G, t):
    path = G["path"]
    if t < 11.5:
        if WIDE:
            ks = [(0.0, (-6.0, -60.0, 11.0, 0.0, 0.0, 15.0)),
                  (4.5, (12.0, -50.0, 17.0, 22.0, 0.0, 20.0)),
                  (7.2, (30.0, -22.0, 27.0, TUN_X, 0.0, 24.0)),
                  (8.6, (38.0, -7.0, 25.5, TUN_X + 4, 0.0, 24.6))]
        else:
            ks = [(0.0, (-6.0, -70.0, 12.0, 0.0, 0.0, 15.0)),
                  (4.5, (12.0, -58.0, 18.0, 22.0, 0.0, 19.0)),
                  (7.2, (30.0, -25.0, 27.5, TUN_X, 0.0, 24.0)),
                  (8.6, (38.0, -8.0, 26.0, TUN_X + 4, 0.0, 24.6))]
        v = keys(t, ks)
        return v[:3], v[3:]
    # inside the tunnel: ahead of the loco, backing away, looking at the headlight
    h = G["head"](t)
    a, _ = path.at(h + 14.0)
    b, _ = path.at(h)
    return tuple(a + Vector((0, -0.6, 2.3))), tuple(b + Vector((0, 0, 1.6)))


# ── build + render ──────────────────────────────────────────────────────
BUILD = {"mr_loop": (build_loop, cams_loop, 26), "mr_zigzag": (build_zigzag, cams_zig, 30),
         "mr_rack": (build_rack, cams_rack, 28), "mr_tunnel": (build_tunnel, cams_tunnel, 26)}


def render():
    import time
    sc = reset()
    b, cf, lens = BUILD[SHOT]
    G = b()
    cam = camera(lens)
    if SHOT in REAL:
        sc.view_settings.exposure = -0.6
    if SHOT == "mr_rack":
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
    n = FRAMES[SHOT]
    sc.frame_start, sc.frame_end = 1, n
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    a, bb = (F0 or 1), (F1 or n)
    for f in range(a, bb + 1):
        t = (f - 1) / FPS
        pos, tgt = cf(G, t)
        look(cam, pos, tgt)
        if SHOT == "mr_rack":
            cam.data.dof.focus_distance = (Vector(pos) - Vector(tgt)).length
            cam.data.lens = 30 if t >= RACK_CUT else (50 if WIDE else 40)
        for fn in ANIM:
            fn(t)
        sc.render.filepath = os.path.join(od, f"{f:04d}.png")
        if os.path.exists(sc.render.filepath):
            continue
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("frame", f, round(time.time() - t1, 1), flush=True)


if __name__ == "__main__":
    render()
