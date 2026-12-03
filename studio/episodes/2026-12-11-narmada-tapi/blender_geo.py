"""Narmada–Tapi — realistic Blender/Cycles geology shots (3 Dec 2026). Label on screen: "3D illustration".

nt_rift      a plateau block (layered rock on the cut faces, scrub/forest on top) cracks along two faults; the middle
             strip sinks — a rift valley — and a river fills the trough and runs WEST (away from the camera).
nt_himalaya  the Himalaya rises in the north; the plateau's northern part breaks into troughs that sink (Narmada,
             Tapi) and water runs west along them.
Geometry, timing and cameras are in geo_cams.py (shared with story.py for labels).

    python blender_geo.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 24]
Frames → DIR/SHOT/NNNN.png (30 fps), same layout as blender_train.py so the studio-render workflow can assemble them."""
import bpy, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import geo_cams as G


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = sys.argv[1:]
SHOT = ARGS[0] if ARGS else "nt_rift"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "16:9")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 24))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)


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
    sc.cycles.transmission_bounces = 3; sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = G.FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -2.0
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_obj(name, verts, faces, mats=(), mat_idx=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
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


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def ramp_node(N, stops, constant=False):
    r = N.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position = stops[0][0]; el[0].color = (*stops[0][1], 1)
    el[1].position = stops[-1][0]; el[1].color = (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    if constant:
        r.color_ramp.interpolation = "CONSTANT"
    return r


def terrain_mat(name, stops, scale=0.35, bump=0.35, snow_z=None):
    """Top surface: noise colour ramp (forest / scrub / soil) + bump; optional snow above a local height."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = 0.92
    tc = N.new("ShaderNodeTexCoord")
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = scale; n1.inputs["Detail"].default_value = 12
    n1.inputs["Roughness"].default_value = 0.62
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = scale * 9; n2.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], n1.inputs["Vector"]); L.new(tc.outputs["Object"], n2.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs["Factor"].default_value = 0.3
    L.new(n1.outputs["Fac"], mx.inputs["A"]); L.new(n2.outputs["Fac"], mx.inputs["B"])
    r = ramp_node(N, stops)
    L.new(mx.outputs["Result"], r.inputs["Fac"])
    col = r.outputs["Color"]
    if snow_z is not None:
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
        ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 2.2
        L.new(n2.outputs["Fac"], ad.inputs[0]); L.new(sep.outputs["Z"], ad.inputs[2])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = snow_z; mr.inputs["From Max"].default_value = snow_z + 0.9
        L.new(ad.outputs[0], mr.inputs["Value"])
        lo = N.new("ShaderNodeMapRange"); lo.inputs["From Min"].default_value = 0.4; lo.inputs["From Max"].default_value = snow_z * 0.55
        L.new(ad.outputs[0], lo.inputs["Value"])
        mg = N.new("ShaderNodeMix"); mg.data_type = "RGBA"
        L.new(lo.outputs["Result"], mg.inputs["Factor"]); mg.inputs["A"].default_value = (0.06, 0.10, 0.035, 1)
        L.new(col, mg.inputs["B"]); col = mg.outputs["Result"]
        mc = N.new("ShaderNodeMix"); mc.data_type = "RGBA"
        L.new(mr.outputs["Result"], mc.inputs["Factor"]); L.new(col, mc.inputs["A"])
        mc.inputs["B"].default_value = (0.92, 0.94, 0.98, 1)
        col = mc.outputs["Result"]
    L.new(col, b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.08
    L.new(n2.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def strata_mat(name, ztop, zbot):
    """Cut faces: horizontal rock layers (wavy boundaries) by local height, with grainy rock texture."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = 0.88
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.22; nz.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.9
    L.new(nz.outputs["Fac"], ad.inputs[0]); L.new(sep.outputs["Z"], ad.inputs[2])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = zbot + 0.45; mr.inputs["From Max"].default_value = ztop + 0.45
    L.new(ad.outputs[0], mr.inputs["Value"])
    layers = [(0.0, (0.035, 0.035, 0.04)), (0.16, (0.09, 0.07, 0.06)), (0.30, (0.26, 0.10, 0.05)), (0.42, (0.40, 0.25, 0.11)),
              (0.55, (0.16, 0.14, 0.13)), (0.66, (0.46, 0.32, 0.15)), (0.78, (0.30, 0.12, 0.06)), (0.88, (0.42, 0.30, 0.15)),
              (0.95, (0.10, 0.06, 0.03))]
    layers = [(p, tuple(c * 0.55 for c in col)) for p, col in layers]
    r = ramp_node(N, layers, constant=True)
    L.new(mr.outputs["Result"], r.inputs["Fac"])
    g = N.new("ShaderNodeTexNoise"); g.inputs["Scale"].default_value = 6.0; g.inputs["Detail"].default_value = 10
    L.new(tc.outputs["Object"], g.inputs["Vector"])
    mc = N.new("ShaderNodeMix"); mc.data_type = "RGBA"; mc.blend_type = "MULTIPLY"; mc.inputs["Factor"].default_value = 0.35
    L.new(r.outputs["Color"], mc.inputs["A"]); L.new(g.outputs["Color"], mc.inputs["B"])
    L.new(mc.outputs["Result"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55; bp.inputs["Distance"].default_value = 0.06
    L.new(g.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def water_mat():
    m = bpy.data.materials.new("water"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m)
    b.inputs["Base Color"].default_value = (0.01, 0.12, 0.22, 1); b.inputs["Roughness"].default_value = 0.04
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.8
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    fc = nz.inputs["W"]; fc.default_value = 0.0
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    em = b.inputs.get("Emission Color")
    if em is not None:
        em.default_value = (0.02, 0.30, 0.62, 1); b.inputs["Emission Strength"].default_value = 1.4
    return m, nz


# ── heightfield blocks ─────────────────────────────────────────────────
def block(name, x0, x1, y0, y1, zbot, hfn, step, top_m, side_m, smooth=True):
    """Solid block: heightfield top (material 0) + vertical sides and bottom (material 1)."""
    nx = max(2, int(round((x1 - x0) / step)) + 1); ny = max(2, int(round((y1 - y0) / step)) + 1)
    xs = [x0 + (x1 - x0) * i / (nx - 1) for i in range(nx)]; ys = [y0 + (y1 - y0) * j / (ny - 1) for j in range(ny)]
    V, F, MI = [], [], []
    for j in range(ny):
        for i in range(nx):
            V.append((xs[i], ys[j], hfn(xs[i], ys[j])))
    top = lambda i, j: j * nx + i
    for j in range(ny - 1):
        for i in range(nx - 1):
            F.append((top(i, j), top(i + 1, j), top(i + 1, j + 1), top(i, j + 1))); MI.append(0)
    ring = [top(i, 0) for i in range(nx)] + [top(nx - 1, j) for j in range(1, ny)] + \
           [top(i, ny - 1) for i in range(nx - 2, -1, -1)] + [top(0, j) for j in range(ny - 2, 0, -1)]
    base = len(V)
    for k in ring:
        x, y, _ = V[k]; V.append((x, y, zbot))
    n = len(ring)
    for a in range(n):
        b_ = (a + 1) % n
        F.append((ring[a], base + a, base + b_, ring[b_])); MI.append(1)
    F.append(tuple(base + a for a in range(n - 1, -1, -1))); MI.append(1)
    ob = mesh_obj(name, V, F, (top_m, side_m), MI)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = p.material_index == 0
    return ob


def strip_plane(name, x0, x1, y0, y1, z, m, nx=60):
    V, F = [], []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        V += [(x, y0, z), (x, y1, z)]
    for i in range(nx):
        F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    return mesh_obj(name, V, F, (m,))


def hills(x, y, a=1.0):
    return a * (0.55 * math.sin(x * 0.31 + 0.7) * math.cos(y * 0.42 + 0.2) + 0.30 * math.sin(x * 0.83 + y * 0.61)
                + 0.16 * math.sin(x * 1.9 - y * 1.7) + 0.08 * math.sin(x * 3.7 + y * 2.9))


def ridged(x, y):
    s, amp, f = 0.0, 1.0, 0.23
    for k in range(5):
        v = 1.0 - abs(math.sin(x * f + 1.7 * k) * math.cos(y * f * 1.3 + 0.9 * k) + 0.35 * math.sin((x + y) * f * 0.7 + k))
        s += amp * v * v; amp *= 0.5; f *= 2.05
    return s / 1.9


# ── sky / light / camera ───────────────────────────────────────────────
def sky_and_sun(sun_dir=(0.55, -0.62, 0.56), strength=0.38):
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
    for attr, val in (("sun_elevation", math.asin(d.z)), ("sun_rotation", math.atan2(d.x, d.y)), ("altitude", 800.0),
                      ("air_density", 1.0), ("dust_density", 1.6), ("aerosol_density", 1.6), ("sun_intensity", 0.5)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    Lk.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = strength
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(1.5); sun.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("sun", sun); link(so)
    so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def camera():
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "VERTICAL"; c.sensor_height = 24.0
    c.lens = 12.0 / math.tan(math.radians(G.SHOTS[SHOT][1][ASPECT]) / 2)
    c.clip_start = 0.1; c.clip_end = 2000
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def look(cam, pos, tgt):
    cam.location = Vector(pos)
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def trees(name, area, count, keep, hfn, seed, m, size=0.22):
    """Low-poly tree crowns (squashed octahedra on short trunks) merged into one mesh."""
    import random
    rnd = random.Random(seed); V, F = [], []
    x0, x1, y0, y1 = area
    n = 0
    while n < count:
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        if not keep(x, y):
            continue
        n += 1
        z = hfn(x, y); r = size * rnd.uniform(0.6, 1.3); hh = r * rnd.uniform(1.2, 1.8)
        b = len(V)
        V += [(x, y, z + hh * 1.9), (x + r, y, z + hh), (x, y + r, z + hh), (x - r, y, z + hh), (x, y - r, z + hh), (x, y, z + hh * 0.35)]
        F += [(b, b + 1, b + 2), (b, b + 2, b + 3), (b, b + 3, b + 4), (b, b + 4, b + 1),
              (b + 5, b + 2, b + 1), (b + 5, b + 3, b + 2), (b + 5, b + 4, b + 3), (b + 5, b + 1, b + 4)]
    ob = mesh_obj(name, V, F, (m,), smooth=True)
    return ob


def leaf_mat():
    return terrain_mat("leaf", [(0.3, (0.025, 0.06, 0.018)), (0.55, (0.06, 0.11, 0.03)), (0.75, (0.12, 0.14, 0.04))], scale=2.5, bump=0.5)


# ── scenes ─────────────────────────────────────────────────────────────
FOREST = [(0.25, (0.07, 0.11, 0.035)), (0.45, (0.12, 0.16, 0.05)), (0.58, (0.22, 0.21, 0.09)), (0.70, (0.30, 0.24, 0.13)),
          (0.82, (0.14, 0.17, 0.06))]
VALLEY = [(0.25, (0.10, 0.15, 0.045)), (0.50, (0.17, 0.22, 0.07)), (0.70, (0.28, 0.25, 0.12))]
ANIM = []          # callables f(t) that move things


def build_rift():
    top = terrain_mat("top", FOREST); vtop = terrain_mat("vtop", VALLEY)
    rock = strata_mat("rock", 1.2, G.R_BOT)
    wm, wn = water_mat()
    hN = lambda x, y: 0.35 + hills(x, y, 0.75) + 0.5 * min(1, (y - G.R_G) / 6)       # Vindhya side, rises north
    hS = lambda x, y: 0.45 + hills(x + 7, y, 0.9) + 0.6 * min(1, (-y - G.R_G) / 6)    # Satpura side
    def hG(x, y):                                                                   # the strip that will sink
        bank = -0.55 * max(0.0, 1 - (y / 1.7) ** 2)
        return 0.30 + hills(x + 3, y, 0.35) * (0.4 + 0.6 * min(1, abs(y) / 1.7)) + bank
    block("vindhya", G.R_X0, G.R_X1, G.R_G, G.R_Y, G.R_BOT, hN, 0.35, top, rock)
    block("satpura", G.R_X0, G.R_X1, -G.R_Y, -G.R_G, G.R_BOT, hS, 0.35, top, rock)
    lf = leaf_mat()
    trees("treesN", (G.R_X0 + 0.4, G.R_X1 - 0.4, G.R_G + 0.4, G.R_Y - 0.4), 5200, lambda x, y: hills(x * 2.1, y * 1.7, 1) > -0.1, hN, 3, lf)
    trees("treesS", (G.R_X0 + 0.4, G.R_X1 - 0.4, -G.R_Y + 0.4, -G.R_G - 0.4), 5200, lambda x, y: hills(x * 1.9, y * 2.3, 1) > -0.1, hS, 4, lf)
    gr = block("graben", G.R_X0, G.R_X1, -G.R_G + 0.02, G.R_G - 0.02, G.R_BOT, hG, 0.3, vtop, rock)
    tg = trees("treesG", (G.R_X0 + 0.4, G.R_X1 - 0.4, -G.R_G + 0.4, G.R_G - 0.4), 1500, lambda x, y: abs(y) > 1.9, hG, 5, lf, 0.18)
    tg.parent = gr
    wz = 0.0
    wa = strip_plane("water", 0.0, -(G.R_X1 - G.R_X0) + 0.1, -1.05, 1.05, wz, wm, 120)
    wa.location = (G.R_X1 - 0.05, 0, 0)
    def anim(t):
        gr.location.z = G.rift_sink(t)
        k = G.rift_water(t)
        wa.scale.x = max(k, 1e-4); wa.hide_render = k <= 0.001
        wa.location.z = G.rift_sink(t) + 0.02
        wn.inputs["W"].default_value = t * 0.6
    ANIM.append(anim)


def build_himalaya():
    top = terrain_mat("top", FOREST); vtop = terrain_mat("vtop", VALLEY)
    mtn = terrain_mat("mtn", [(0.3, (0.10, 0.08, 0.05)), (0.55, (0.19, 0.14, 0.08)), (0.75, (0.12, 0.10, 0.06))],
                      scale=0.5, bump=0.8, snow_z=G.H_MTN_PEAK * 0.62)
    rock = strata_mat("rock", 1.0, G.H_BOT)
    wm, wn = water_mat()
    lf = leaf_mat()
    objs = []
    for st in G.H_STRIPS:
        name, y0, y1, d = st[0], st[1], st[2], st[3]
        if d:
            def h(x, y, y0=y0, y1=y1):
                c = (y0 + y1) / 2; hw = (y1 - y0) / 2
                return 0.25 + hills(x, y, 0.2) - 0.6 * max(0.0, 1 - ((y - c) / (hw * 0.55)) ** 2)
            ob = block(name, G.H_X0, G.H_X1, y0 + 0.02, y1 - 0.02, G.H_BOT, h, 0.3, vtop, rock)
            c = (y0 + y1) / 2; hw = (y1 - y0) / 2
            wa = strip_plane("water_" + name, 0.0, -(G.H_X1 - G.H_X0) + 0.1, c - hw * 0.62, c + hw * 0.62, 0.0, wm, 120)
            tr = trees("trees_" + name, (G.H_X0 + 0.4, G.H_X1 - 0.4, y0 + 0.3, y1 - 0.3), 700, lambda x, y, c=c, hw=hw: abs(y - c) > hw * 0.7, h, 11 + len(objs), lf, 0.2)
            tr.parent = ob
            wa.location = (G.H_X1 - 0.05, 0, 0)
            objs.append((st, ob, wa))
        else:
            h = (lambda x, y: 0.55 + hills(x, y, 0.8)) if name != "south" else (lambda x, y: 0.5 + hills(x - 5, y, 0.7))
            block(name, G.H_X0, G.H_X1, y0, y1, G.H_BOT, h, 0.4, top, rock)
            trees("trees_" + name, (G.H_X0 + 0.4, G.H_X1 - 0.4, y0 + 0.3, y1 - 0.3), 5500 if name == "south" else 2400,
                  lambda x, y: hills(x * 2.1, y * 1.7, 1) > -0.15, h, 20 + len(name), lf, 0.24)
    # plate under the Himalaya + the range itself (rises from almost flat)
    block("hbase", G.H_X0, G.H_X1, G.H_STRIPS[-1][2], G.H_MTN[1], G.H_BOT, lambda x, y: 0.3 + hills(x, y, 0.3), 0.5, top, rock)
    y0, y1 = G.H_MTN

    def hm(x, y):
        q = min(1.0, max(0.0, (y - y0) / 8.0))
        env = (q * q * (3 - 2 * q)) * (1.0 - 0.3 * max(0.0, (y - (y0 + 11)) / 7.0))
        edge = min(1.0, (x - G.H_X0) / 3.0, (G.H_X1 - x) / 3.0)
        return max(0.0, G.H_MTN_PEAK * env * max(edge, 0) * (0.35 + 0.65 * ridged(x, y)))
    m = block("himalaya", G.H_X0 + 0.02, G.H_X1 - 0.02, y0 + 0.05, y1, 0.25, hm, 0.22, mtn, rock)

    def anim(t):
        m.scale.z = G.him_rise(t)
        k = G.him_water(t)
        for st, ob, wa in objs:
            s = G.him_sink(st, t)
            ob.location.z = s; wa.location.z = s + 0.02
            wa.scale.x = max(k, 1e-4); wa.hide_render = k <= 0.001
        wn.inputs["W"].default_value = t * 0.6
    ANIM.append(anim)


# ── build + render ──────────────────────────────────────────────────────
def render():
    import time
    sc = reset(); sky_and_sun()
    (build_rift if SHOT == "nt_rift" else build_himalaya)()
    cam = camera()
    n = G.FRAMES[SHOT]
    sc.frame_start, sc.frame_end = 1, n
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    a, b = (F0 or 1), (F1 or n)
    for f in range(a, b + 1):
        t = (f - 1) / G.FPS
        pos, tgt = G.cam_at(SHOT, t, ASPECT)
        look(cam, pos, tgt)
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
