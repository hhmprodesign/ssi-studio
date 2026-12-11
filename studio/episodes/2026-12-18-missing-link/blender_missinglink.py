"""Mumbai–Pune Expressway "Missing Link" — realistic Blender/Cycles shots (11 Dec 2026). 3D illustration.

Scene: Sahyadri plateau with Lonavala Lake on top and the 22.33 m-wide tunnel bore beneath it (cutaway shots cut the
ground open along the tunnel axis), the portal, the approach and the 650 m cable-stayed bridge over Tiger Valley
(two 182 m pylons, 240 stay cables), a few cars. Real sky + scanned textures/trees (Poly Haven, CC0) via realkit when
reachable (GitHub); procedural fallbacks otherwise (chat preview).

    python blender_missinglink.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 16]
SHOT = ml_hook | ml_inside | ml_lake | ml_bridge | ml_cables (see ml_cams.SHOTS). Frames → DIR/SHOT/NNNN.png."""
import bpy, math, os, sys, random, time
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import ml_cams as G


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = sys.argv[1:]
SHOT = ARGS[0] if ARGS and not ARGS[0].startswith("-") else "ml_hook"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 16))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
CUT = SHOT in G.CUTAWAY
INSIDE = SHOT == "ml_inside"
SEED = 11
MATS = {}
VEH = []
RK = None


# ── basics ──────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = G.FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.6
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_obj(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me)
    if m:
        ob.data.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return link(ob)


def box(name, x0, x1, y0, y1, z0, z1, m):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_obj(name, v, f, m)


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, base, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    return m


def emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def noise_mat(name, cols, scale=0.05, rough=0.9, bump=0.25, detail=10.0, strata=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    fac = nz.outputs["Fac"]
    if strata:                                       # horizontal rock layers (basalt flows of the Deccan traps)
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
        wv.inputs["Scale"].default_value = strata; wv.inputs["Distortion"].default_value = 1.5
        wv.inputs["Detail"].default_value = 4
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs["Factor"].default_value = 0.22
        L.new(fac, mx.inputs[2]); L.new(wv.outputs["Fac"], mx.inputs[3]); fac = mx.outputs[0]
    ramp = N.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position = cols[0][0]; el[0].color = (*cols[0][1], 1)
    el[1].position = cols[-1][0]; el[1].color = (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    L.new(fac, ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def _real(key, tex, scale, proj, tint, haze=(600, 9000), bump=1.0, vary=0.3):
    if RK is None:
        return
    try:
        MATS[key] = RK.pbr(key + "_real", tex, scale, proj, tint, bump, haze, vary=vary)
        print("real", key, "ok", flush=True)
    except Exception as e:
        print("real", key, "failed:", e, flush=True)


def materials():
    MATS["ground"] = noise_mat("ground", [(0.3, (0.10, 0.12, 0.05)), (0.5, (0.16, 0.17, 0.07)), (0.7, (0.22, 0.19, 0.10))],
                               scale=0.02, bump=0.4)
    MATS["rock"] = noise_mat("rock", [(0.25, (0.16, 0.10, 0.06)), (0.42, (0.30, 0.19, 0.11)), (0.55, (0.20, 0.14, 0.10)),
                                      (0.7, (0.36, 0.25, 0.15)), (0.85, (0.24, 0.18, 0.13))], scale=0.05, bump=0.4, detail=8.0, strata=0.035)
    MATS["soil"] = noise_mat("soil", [(0.3, (0.30, 0.17, 0.09)), (0.7, (0.42, 0.25, 0.13))], scale=0.08, bump=0.3)
    MATS["asphalt"] = noise_mat("asphalt", [(0.3, (0.045, 0.045, 0.05)), (0.6, (0.075, 0.075, 0.08))], scale=1.8, rough=0.7, bump=0.05)
    MATS["concrete"] = noise_mat("concrete", [(0.3, (0.52, 0.50, 0.46)), (0.7, (0.64, 0.62, 0.58))], scale=0.6, rough=0.85, bump=0.12)
    MATS["lining"] = noise_mat("lining", [(0.3, (0.46, 0.45, 0.43)), (0.7, (0.58, 0.57, 0.54))], scale=0.35, rough=0.8, bump=0.2)
    MATS["panel"] = mat("panel", (0.80, 0.80, 0.78), 0.35)
    MATS["paint"] = mat("paint", (0.70, 0.70, 0.66), 0.6)
    MATS["yellow"] = mat("yellow", (0.80, 0.58, 0.08), 0.6)
    MATS["steel"] = mat("steel", (0.62, 0.64, 0.66), 0.3, 0.9)
    MATS["cable"] = mat("cable", (0.85, 0.86, 0.88), 0.25, 0.6)
    MATS["barrier"] = mat("barrier", (0.58, 0.60, 0.62), 0.4, 0.6)
    MATS["glass"] = mat("glass", (0.02, 0.025, 0.03), 0.05, 0.0, 1.0)
    MATS["tyre"] = mat("tyre", (0.02, 0.02, 0.02), 0.8)
    MATS["led"] = emit("led", (1.0, 0.96, 0.88), 28.0)
    MATS["head"] = emit("head", (1.0, 0.95, 0.85), 40.0)
    MATS["tail"] = emit("tail", (1.0, 0.05, 0.02), 25.0)
    MATS["sign"] = emit("sign", (0.1, 0.9, 0.3), 6.0)
    for i, c in enumerate([(0.80, 0.80, 0.81), (0.03, 0.03, 0.035), (0.50, 0.04, 0.03), (0.92, 0.92, 0.92),
                           (0.08, 0.16, 0.38), (0.36, 0.37, 0.39)]):
        MATS[f"car{i}"] = mat(f"car{i}", c, 0.25, 0.4, 0.8)
    # water: glossy, deep green-blue, tiny ripples
    w = bpy.data.materials.new("water"); w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    b = principled(w); b.inputs["Base Color"].default_value = (0.02, 0.07, 0.07, 1); b.inputs["Roughness"].default_value = 0.04
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.6
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4; nz.inputs["Detail"].default_value = 6
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    MATS["water"] = w
    # water seen in section: deep teal glass block look
    ws = bpy.data.materials.new("water_sec"); ws.use_nodes = True
    N, L = ws.node_tree.nodes, ws.node_tree.links
    b = principled(ws)
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = G.LAKE_Z - 18; mr.inputs["From Max"].default_value = G.LAKE_Z
    L.new(sep.outputs["Z"], mr.inputs["Value"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.0, 0.05, 0.07, 1)
    rp.color_ramp.elements[1].color = (0.05, 0.32, 0.36, 1)
    L.new(mr.outputs["Result"], rp.inputs["Fac"])
    L.new(rp.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.08
    if "Emission Color" in b.inputs:
        L.new(rp.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.6
    MATS["water_sec"] = ws
    # real scanned sets (GitHub)
    _real("asphalt", "asphalt_04", 0.22, "top", (0.30, 0.30, 0.31))
    _real("concrete", "concrete_wall_008", 0.25, "box", (0.95, 0.92, 0.86))
    _real("lining", "concrete_wall_008", 0.18, "box", (0.80, 0.80, 0.78))
    _real("ground", "aerial_grass_rock", 0.035, "top", (0.62, 0.70, 0.48), haze=(1500, 20000), vary=0.45)


# ── terrain ─────────────────────────────────────────────────────────────
def make_terrain(x0, x1, y0, y1, step, name="terrain", m=None):
    nx = int((x1 - x0) / step) + 1; ny = int((y1 - y0) / step) + 1
    verts = []
    for j in range(ny):
        y = y0 + j * step
        for i in range(nx):
            x = x0 + i * step
            verts.append((x, y, G.terrain(x, y)))
    def hole(i, j):                    # no ground across the portal opening (the headwall + a fill box cover the edges)
        xc, yc = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step
        return name == "terrain" and not CUT and G.PORTAL_X - 22 < xc < G.PORTAL_X + 7 and abs(yc) < 11.5
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(ny - 1) for i in range(nx - 1) if not hole(i, j)]
    return mesh_obj(name, verts, faces, m or MATS["ground"], smooth=True)


def section_face():
    """the cut at y = 0 (cutaway shots): rock below the surface, the tunnel cavity open, the lake as a teal block"""
    xs = [-1500 + i * 2.0 for i in range(int((200 + 1500) / 2.0) + 1)]
    bot = -320.0
    rv, rf, wv, wf = [], [], [], []
    for a, b in zip(xs, xs[1:]):
        ha, hb = G.terrain(a, 0.0), G.terrain(b, 0.0)
        inside = G.TUN_X0 <= a and b <= G.TUN_X1
        spans = [(bot, -0.6), (G.TUN_CROWN + 0.6, None)] if inside else [(bot, None)]
        for z0, z1 in spans:
            za1 = ha if z1 is None else z1; zb1 = hb if z1 is None else z1
            if za1 <= z0 + 0.01 and zb1 <= z0 + 0.01:
                continue
            k = len(rv); rv += [(a, 0, z0), (b, 0, z0), (b, 0, zb1), (a, 0, za1)]; rf.append((k, k + 1, k + 2, k + 3))
        if G.in_lake(a, 0) or G.in_lake(b, 0):
            if ha < G.LAKE_Z - 0.2 or hb < G.LAKE_Z - 0.2:
                k = len(wv); wv += [(a, 0, min(ha, G.LAKE_Z)), (b, 0, min(hb, G.LAKE_Z)), (b, 0, G.LAKE_Z), (a, 0, G.LAKE_Z)]
                wf.append((k, k + 1, k + 2, k + 3))
    mesh_obj("section", rv, rf, MATS["rock"])
    if wv:
        mesh_obj("water_section", wv, wf, MATS["water_sec"])
    # thin dark soil band along the cut top edge (reads as topsoil)
    sv, sf = [], []
    for a, b in zip(xs, xs[1:]):
        ha, hb = G.terrain(a, 0.0), G.terrain(b, 0.0)
        if G.in_lake(a, 0) and ha < G.LAKE_Z:
            continue
        k = len(sv); sv += [(a, 0.02, ha - 3.0), (b, 0.02, hb - 3.0), (b, 0.02, hb), (a, 0.02, ha)]; sf.append((k, k + 1, k + 2, k + 3))
    mesh_obj("topsoil", sv, sf, MATS["soil"])


def lake():
    cx, cy = G.LAKE_C; rx, ry = G.LAKE_R
    n = 96; vs = [(cx, cy, G.LAKE_Z)]
    for i in range(n):
        a = 2 * math.pi * i / n
        vs.append((cx + rx * 1.12 * math.cos(a), cy + ry * 1.12 * math.sin(a), G.LAKE_Z))
    if CUT:
        vs = [(x, min(y, 0.0), z) for x, y, z in vs]
    fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    mesh_obj("lake", vs, fs, MATS["water"])


# ── tunnel ──────────────────────────────────────────────────────────────
def profile(n=28):
    """horseshoe: vertical walls to the springing line, semicircle above (y, z) from left foot to right foot"""
    p = [(-G.TUN_HALF, 0.0)]
    for i in range(n + 1):
        a = math.pi - math.pi * i / n
        p.append((G.TUN_HALF * math.cos(a), G.TUN_SPRING + G.TUN_HALF * math.sin(a)))
    p.append((G.TUN_HALF, 0.0))
    if CUT:
        p = [q for q in p if q[0] <= 0.0001]
    return p


def tunnel():
    x0, x1 = G.TUN_X0, G.TUN_X1
    pr = profile(); seg = 24.0
    xs = [x0 + i * seg for i in range(int((x1 - x0) / seg))] + [x1]
    vs, fs = [], []
    for x in xs:
        vs += [(x, y, z) for y, z in pr]
    m = len(pr)
    for i in range(len(xs) - 1):
        for j in range(m - 1):
            a = i * m + j
            fs.append((a, a + m, a + m + 1, a + 1))
    ob = mesh_obj("lining", vs, fs, MATS["lining"], smooth=True)
    # white wall panels on the lower walls (as in real road tunnels)
    for side in ((-1,) if CUT else (-1, 1)):
        y = side * (G.TUN_HALF - 0.05)
        box(f"panels{side}", x0, x1, y - 0.04, y + 0.04, 0.6, 3.4, MATS["panel"])
    yr = (-G.TUN_HALF, 0.0) if CUT else (-G.TUN_HALF, G.TUN_HALF)
    box("road_t", x0, x1, yr[0], yr[1], -0.6, 0.0, MATS["asphalt"])
    box("kerb_l", x0, x1, -G.TUN_HALF, -G.TUN_HALF + 1.0, 0.0, 0.35, MATS["concrete"])
    if not CUT:
        box("kerb_r", x0, x1, G.TUN_HALF - 1.0, G.TUN_HALF, 0.0, 0.35, MATS["concrete"])
    # 4 lanes + 1 emergency lane: lanes from y = −9.5 → +4.5 (3.5 m), emergency lane +4.5 → +9.5
    lane_lines(x0, x1, [(-9.5, False), (-6.0, True), (-2.5, True), (1.0, True), (4.5, False)] if not CUT
               else [(-9.5, False), (-6.0, True), (-2.5, True)])
    if not CUT:
        lane_lines(x0, x1, [(9.5, False)], MATS["yellow"])
    # LED light strips near the crown, 6 m on / 2 m off (array), two rows
    for yl in ((-3.2,) if CUT else (-3.2, 3.2)):
        zc = G.TUN_SPRING + math.sqrt(max(G.TUN_HALF ** 2 - yl * yl, 0)) - 0.25
        b_ = box(f"led{yl}", x0, x0 + 6.0, yl - 0.25, yl + 0.25, zc - 0.12, zc, MATS["led"])
        ar = b_.modifiers.new("arr", "ARRAY"); ar.count = int((x1 - x0) / 8.0); ar.use_relative_offset = False
        ar.use_constant_offset = True; ar.constant_offset_displace = (8.0, 0, 0)
    # jet fans every 150 m (dark cylinders near the crown)
    for x in range(int(x0) + 100, int(x1) - 50, 150):
        for yf in ((-6.0,) if CUT else (-6.0, 6.0)):
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.75, depth=4.5, location=(x, yf, G.TUN_CROWN - 2.6),
                                                rotation=(0, math.pi / 2, 0))
            o = bpy.context.active_object; o.data.materials.append(MATS["steel"])
    # green emergency exit signs every 250 m
    for x in range(int(x0) + 125, int(x1), 250):
        box(f"exit{x}", x, x + 1.6, -G.TUN_HALF + 0.1, -G.TUN_HALF + 0.2, 2.6, 3.2, MATS["sign"])


def lane_lines(x0, x1, ys, m=None):
    for y, dash in ys:
        if dash:
            b_ = box(f"ln{y}", x0, x0 + 4.5, y - 0.08, y + 0.08, 0.0, 0.02, m or MATS["paint"])
            ar = b_.modifiers.new("arr", "ARRAY"); ar.count = int((x1 - x0) / 12.0); ar.use_relative_offset = False
            ar.use_constant_offset = True; ar.constant_offset_displace = (12.0, 0, 0)
        else:
            box(f"ln{y}", x0, x1, y - 0.1, y + 0.1, 0.0, 0.02, m or MATS["paint"])


def portal():
    """concrete headwall with the arch opening at x = PORTAL_X (boolean cut), cornice and angled wing walls"""
    if CUT:
        return
    x0 = G.PORTAL_X
    pr = [q for q in profile(40)]
    xf = x0 + 1.8
    vs, fs = [], []
    for (ya, za), (yb, zb) in zip(pr, pr[1:]):          # strips from the arch edge up to the top of the wall
        if za < G.TUN_SPRING - 0.01 and zb < G.TUN_SPRING - 0.01:
            continue
        k = len(vs); vs += [(xf, ya, za), (xf, yb, zb), (xf, yb, 19.0), (xf, ya, 19.0)]; fs.append((k, k + 1, k + 2, k + 3))
    for s_ in (-1, 1):                                    # pillars either side of the opening
        k = len(vs); y0, y1 = sorted((s_ * G.TUN_HALF, s_ * 21.0))
        vs += [(xf, y0, -0.6), (xf, y1, -0.6), (xf, y1, 19.0), (xf, y0, 19.0)]; fs.append((k, k + 1, k + 2, k + 3))
    hw = mesh_obj("headwall", vs, fs, MATS["concrete"])
    sol = hw.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 1.8
    box("portal_fill", x0 - 24, x0, -14.0, 14.0, G.TUN_CROWN + 0.4, 21.0, MATS["ground"])
    box("cornice", x0 - 0.4, x0 + 2.6, -22.0, 22.0, 19.0, 20.4, MATS["concrete"])
    box("arch_band", x0 + 1.8, x0 + 2.1, -12.4, 12.4, G.TUN_CROWN + 0.2, G.TUN_CROWN + 1.6, MATS["panel"])
    for s_ in (-1, 1):                               # wing walls splaying out from the headwall
        y0 = s_ * 21.0
        vs = [(x0, y0, -0.6), (x0 + 26, y0 + s_ * 14, -0.6), (x0 + 26, y0 + s_ * 14, 3.0), (x0, y0, 19.0),
              (x0 + 1.2, y0, -0.6), (x0 + 27, y0 + s_ * 14, -0.6), (x0 + 27, y0 + s_ * 14, 3.0), (x0 + 1.2, y0, 19.0)]
        fs = [(0, 1, 2, 3), (4, 7, 6, 5), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
        mesh_obj(f"wing{s_}", vs, fs, MATS["concrete"])


# ── approach + bridge ───────────────────────────────────────────────────
def approach():
    box("road_a", G.PORTAL_X, 0.0, -G.TUN_HALF, G.TUN_HALF, -0.6, 0.0, MATS["asphalt"])
    box("road_e", G.BR_X1, 1400, -G.DECK_HALF, G.DECK_HALF, -0.6, 0.0, MATS["asphalt"])
    lane_lines(G.PORTAL_X, 0.0, [(-9.5, False), (-6.0, True), (-2.5, True), (1.0, True), (4.5, False), (9.5, False)])
    lane_lines(G.BR_X1, 1400, [(-20, False), (-16.5, True), (-13, True), (-9.5, True), (-2, False),
                               (2, False), (9.5, True), (13, True), (16.5, True), (20, False)])


def bridge():
    x0, x1 = G.BR_X0, G.BR_X1
    box("deck", x0, x1, -G.DECK_HALF, G.DECK_HALF, -3.2, -0.6, MATS["concrete"])
    box("deck_road", x0, x1, -G.DECK_HALF + 1.0, G.DECK_HALF - 1.0, -0.6, 0.0, MATS["asphalt"])
    for y in (-G.DECK_HALF, G.DECK_HALF - 0.6):
        box(f"para{y}", x0, x1, y, y + 0.6, 0.0, 1.1, MATS["concrete"])
    box("median", x0, x1, -0.4, 0.4, 0.0, 0.9, MATS["concrete"])
    lane_lines(x0, x1, [(-20, False), (-16.5, True), (-13, True), (-9.5, True), (-2, False),
                        (2, False), (9.5, True), (13, True), (16.5, True), (20, False)])
    # pylons: two tapered legs (H frame) per pylon, a cross beam under the deck and one near the top
    for px in G.PYL_X:
        for s in (-1, 1):
            leg_y = s * G.PYL_Y
            vs, fs = [], []
            for k, (z, hw) in enumerate(((G.PYL_BASE, 4.2), (-3.2, 3.0), (G.PYL_TOP, 2.2))):
                vs += [(px - hw, leg_y - hw * 0.7, z), (px + hw, leg_y - hw * 0.7, z), (px + hw, leg_y + hw * 0.7, z), (px - hw, leg_y + hw * 0.7, z)]
            for k in range(2):
                a = k * 4
                fs += [(a, a + 1, a + 5, a + 4), (a + 1, a + 2, a + 6, a + 5), (a + 2, a + 3, a + 7, a + 6), (a + 3, a, a + 4, a + 7)]
            fs.append((8, 9, 10, 11))
            ob = mesh_obj(f"leg{px}{s}", vs, fs, MATS["concrete"])
            bv = ob.modifiers.new("bev", "BEVEL"); bv.width = 0.35; bv.segments = 2
        box(f"xb{px}", px - 2.8, px + 2.8, -G.PYL_Y, G.PYL_Y, -7.5, -3.2, MATS["concrete"])
        box(f"xt{px}", px - 2.0, px + 2.0, -G.PYL_Y, G.PYL_Y, G.PYL_TOP - 16, G.PYL_TOP - 12, MATS["concrete"])
        box(f"ft{px}", px - 12, px + 12, -G.PYL_Y - 12, G.PYL_Y + 12, G.PYL_BASE - 4, G.PYL_BASE + 2, MATS["concrete"])
    cables()


def cables():
    """30 cables per side per plane: anchored along the pylon top, fanning to the deck edges (240 in all)"""
    n = 0
    for px in G.PYL_X:
        for s in (-1, 1):                              # plane (left / right of the deck)
            ya = s * (G.PYL_Y - 0.2); yd = s * (G.DECK_HALF - 1.2)
            for side in (-1, 1):                       # towards each end of the span
                for i in range(G.CABLE_N):
                    xd = px + side * (14 + i * G.CABLE_DX)
                    za = G.PYL_TOP - 18 - i * 0.9
                    p0 = Vector((px + side * 0.8, ya, za)); p1 = Vector((xd, yd, 0.3))
                    d = p1 - p0
                    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.13, depth=d.length, location=(p0 + p1) / 2)
                    o = bpy.context.active_object
                    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
                    o.data.materials.append(MATS["cable"]); n += 1
    print("cables", n, flush=True)


# ── vegetation ──────────────────────────────────────────────────────────
def tree_variants(n=6):
    coll = bpy.data.collections.new("trees"); bpy.context.scene.collection.children.link(coll)
    leaf = noise_mat("leaf", [(0.35, (0.04, 0.10, 0.03)), (0.6, (0.08, 0.16, 0.04)), (0.8, (0.14, 0.20, 0.06))], scale=2.0, bump=0.6)
    bark = mat("bark", (0.15, 0.11, 0.08), 0.9)
    rnd = random.Random(SEED)
    for k in range(n):
        h = rnd.uniform(5, 9)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.22, depth=h, location=(0, 0, h / 2))
        tr = bpy.context.active_object; tr.data.materials.append(bark)
        parts = [tr]
        for c in range(rnd.randint(3, 5)):
            r = rnd.uniform(1.6, 2.8)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(rnd.uniform(-1.5, 1.5), rnd.uniform(-1.5, 1.5), h + rnd.uniform(-0.8, 1.0)))
            cl = bpy.context.active_object; cl.scale = (1, 1, 0.7); cl.data.materials.append(leaf)
            for p in cl.data.polygons:
                p.use_smooth = True
            parts.append(cl)
        bpy.ops.object.select_all(action="DESELECT")
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        t = bpy.context.active_object; t.name = f"tree{k}"
        bpy.context.scene.collection.objects.unlink(t); coll.objects.link(t)
    return coll


def real_trees():
    if RK is None:
        return None
    from mathutils import Matrix
    coll = bpy.data.collections.new("trees_real"); bpy.context.scene.collection.children.link(coll)
    rnd = random.Random(SEED); k = 0
    for name in ["island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02"]:
        try:
            srcs = RK.import_set(name)
        except Exception as e:
            print("tree skip", name, e, flush=True); continue
        for s_ in srcs[:2]:
            me = s_.data.copy(); zs = [v.co.z for v in me.vertices]; h = (max(zs) - min(zs)) if zs else 1.0
            for target in ((7.0, 10.0), (10.0, 14.0)):
                m2 = me.copy(); m2.transform(Matrix.Translation((0, 0, -min(zs))))
                m2.transform(Matrix.Scale(rnd.uniform(*target) / max(h, 0.1), 4))
                coll.objects.link(bpy.data.objects.new(f"rt{k}", m2)); k += 1
        if k >= 8:
            break
    if not k:
        bpy.data.collections.remove(coll); return None
    print("real trees", k, flush=True)
    return coll


def scatter(coll, area, count, keep, seed, name):
    rnd = random.Random(seed); nvar = len(coll.objects)
    x0, x1, y0, y1 = area
    pts, var, rot, scl = [], [], [], []
    tries = 0
    while len(pts) < count and tries < count * 5:
        tries += 1
        x = rnd.uniform(x0, x1); y = rnd.uniform(y0, y1)
        dens = 0.55 + 0.45 * math.sin(x * 0.013 + 1.7 * math.sin(y * 0.011)) * math.cos(y * 0.017 - 0.5)
        if rnd.random() > dens or not keep(x, y):
            continue
        pts.append((x, y, G.terrain(x, y) - 0.3)); var.append(rnd.randrange(nvar)); rot.append(rnd.uniform(0, 6.283))
        s_ = rnd.uniform(0.7, 1.4); scl.append((s_, s_, s_ * rnd.uniform(0.85, 1.15)))
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], []); me.update()
    for an, typ, vals in (("var", "INT", var), ("rz", "FLOAT", rot)):
        at = me.attributes.new(an, typ, "POINT"); at.data.foreach_set("value", vals)
    at = me.attributes.new("scl", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", [c for v in scl for c in v])
    ob = link(bpy.data.objects.new(name, me))
    md = ob.modifiers.new("gn", "NODES"); ng = bpy.data.node_groups.new(name + "_gn", "GeometryNodeTree"); md.node_group = ng
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints")
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    av = N.new("GeometryNodeInputNamedAttribute"); av.data_type = "INT"; av.inputs["Name"].default_value = "var"
    ar = N.new("GeometryNodeInputNamedAttribute"); ar.data_type = "FLOAT"; ar.inputs["Name"].default_value = "rz"
    asc = N.new("GeometryNodeInputNamedAttribute"); asc.data_type = "FLOAT_VECTOR"; asc.inputs["Name"].default_value = "scl"
    cmb = N.new("ShaderNodeCombineXYZ")
    L.new(gi.outputs[0], m2p.inputs["Mesh"]); L.new(m2p.outputs["Points"], iop.inputs["Points"])
    L.new(ci.outputs[0], iop.inputs["Instance"]); L.new(av.outputs["Attribute"], iop.inputs["Instance Index"])
    L.new(ar.outputs["Attribute"], cmb.inputs["Z"]); L.new(cmb.outputs[0], iop.inputs["Rotation"])
    L.new(asc.outputs["Attribute"], iop.inputs["Scale"]); L.new(iop.outputs["Instances"], go.inputs[0])
    return len(pts)


def vegetation():
    trees = real_trees() or tree_variants()

    def keep(x, y):
        if G.in_lake(x, y) or abs(y) < 32 and -140 < x < 1400:
            return False
        if CUT and y > -6:
            return False
        if -10 < x < 680 and abs(y) < 40:        # under the bridge stays open so the deck reads
            return False
        return True
    y1 = 0 if CUT else 1400
    n = scatter(trees, (-1500, 1600, -1400, y1), 26000 if CUT else 60000, keep, 3, "forest")
    trees.hide_render = True
    print("trees", n, flush=True)


# ── cars ────────────────────────────────────────────────────────────────
def make_car(name, body, truck=False):
    L_, W_, H_ = (11.0, 2.5, 3.6) if truck else (4.5, 1.85, 1.45)
    parts = []
    if truck:
        parts.append(box(name + "cab", L_ / 2 - 2.4, L_ / 2, -W_ / 2, W_ / 2, 0.45, 3.0, MATS["car4"]))
        parts.append(box(name + "ws", L_ / 2 - 0.02, L_ / 2 + 0.01, -W_ / 2 + 0.15, W_ / 2 - 0.15, 1.8, 2.8, MATS["glass"]))
        parts.append(box(name + "b", -L_ / 2, L_ / 2 - 2.6, -W_ / 2, W_ / 2, 0.55, H_, body))
    else:
        parts.append(box(name + "b", -L_ / 2, L_ / 2, -W_ / 2, W_ / 2, 0.32, 0.95, body))
        parts.append(box(name + "c", -L_ * 0.28, L_ * 0.18, -W_ / 2 + 0.1, W_ / 2 - 0.1, 0.95, H_, body))
        for sy in (-1, 1):
            y = sy * (W_ / 2 - 0.09)
            parts.append(box(name + f"g{sy}", -L_ * 0.26, L_ * 0.16, y - 0.015, y + 0.015, 1.0, H_ - 0.06, MATS["glass"]))
        parts.append(box(name + "wf", L_ * 0.18 - 0.02, L_ * 0.18 + 0.01, -W_ / 2 + 0.16, W_ / 2 - 0.16, 1.0, H_ - 0.06, MATS["glass"]))
    for sx in ((-1, 1) if not truck else (-1, -0.55, 1)):
        for sy in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.34 if not truck else 0.5, depth=0.26,
                                                location=(sx * L_ * 0.33, sy * (W_ / 2 - 0.08), 0.34 if not truck else 0.5),
                                                rotation=(math.pi / 2, 0, 0))
            w = bpy.context.active_object; w.data.materials.append(MATS["tyre"]); parts.append(w)
    for sy in (-0.62, 0.62):
        parts.append(box(name + f"h{sy}", L_ / 2 - 0.04, L_ / 2 + 0.02, sy * W_ / 2 - 0.18, sy * W_ / 2 + 0.18, 0.62, 0.8, MATS["head"]))
        parts.append(box(name + f"t{sy}", -L_ / 2 - 0.02, -L_ / 2 + 0.04, sy * W_ / 2 - 0.2, sy * W_ / 2 + 0.2, 0.72, 0.9, MATS["tail"]))
    for p_ in parts:
        if p_.type == "MESH" and len(p_.data.vertices) == 8:
            bv = p_.modifiers.new("bev", "BEVEL"); bv.width = 0.08; bv.segments = 3
    bpy.ops.object.select_all(action="DESELECT")
    for p_ in parts:
        p_.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    return bpy.context.active_object


def traffic():
    rnd = random.Random(SEED + 5)
    plan = {   # (x at t=0, lane y, speed m/s, truck)
        "ml_hook": [(-110, -7.75, -1, False), (40, -4.25, -22, False), (160, -11.25, -20, True), (260, 14.75, 21, False),
                    (90, 11.25, 19, False), (-30, -0.75, -23, False)],
        "ml_lake": [(-860, -7.75, 23, False), (-780, -4.25, 20, True), (-700, -0.75, 26, False), (-560, -7.75, 22, False)],
        "ml_inside": [(-1105, -0.75, 20.5, False), (-1050, -7.75, 19, True), (-985, -4.25, 21.5, False), (-920, 2.75, 21, False),
                      (-870, -0.75, 21, False)],
        "ml_bridge": [(-150, -4.25, 21, False), (-80, -7.75, 20, True), (60, -14.75, 22, False), (180, -11.25, 19, True),
                      (300, 11.25, -21, False), (420, 14.75, -20, False), (520, 7.75 + 3.5, -22, True)],
        "ml_cables": [(100, -14.75, 22, False), (260, -11.25, 19, True), (300, 11.25, -21, False), (430, 14.75, -20, False)],
    }[SHOT]
    for i, (x, y, v, tr) in enumerate(plan):
        ob = make_car(f"veh{i}", MATS[f"car{rnd.randrange(6)}"] if not tr else MATS["car3"], tr)
        if v < 0:
            ob.rotation_euler = (0, 0, math.pi)
        VEH.append((ob, x, y, v))


def place_traffic(t):
    for ob, x, y, v in VEH:
        ob.location = (x + v * t, y, 0.0)


# ── sky ─────────────────────────────────────────────────────────────────
def sky_and_sun(elev=32.0, azim=200.0):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N, Lk = w.node_tree.nodes, w.node_tree.links
    sky = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t; break
        except Exception:
            continue
    for attr, val in (("sun_elevation", math.radians(elev)), ("sun_rotation", math.radians(azim)), ("altitude", 600.0),
                      ("air_density", 1.0), ("dust_density", 1.6), ("sun_intensity", 0.5)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    Lk.new(sky.outputs["Color"], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = 0.35
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(1.0); sun.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("sun", sun); link(so)
    so.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim + 90))


def camera():
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "VERTICAL"; c.sensor_height = 24.0
    c.lens = 12.0 / math.tan(math.radians(G.SHOTS[SHOT][1]) / 2)
    c.clip_start = 0.3; c.clip_end = 12000
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def build():
    global RK
    sc = reset()
    try:
        import realkit as _rk
        _rk.ensure("hdris", _rk.HDRI)
        RK = _rk
    except Exception as e:
        print("realkit unavailable, procedural:", e, flush=True)
    materials()
    if RK:
        try:
            RK.hdri_world(1.0, 2.2, (-0.5, -0.55, 0.62), 3.6)
        except Exception as e:
            print("hdri failed:", e, flush=True); sky_and_sun()
    else:
        sky_and_sun()
    if CUT:                                       # soft key light from the camera side so the cut face reads
        kl = bpy.data.lights.new("key", "SUN"); kl.energy = 2.2; kl.angle = math.radians(8); kl.color = (1.0, 0.93, 0.82)
        ko = bpy.data.objects.new("key", kl); link(ko); ko.rotation_euler = (math.radians(-58), 0, math.radians(-12))
    T = time.time()
    if CUT:
        make_terrain(-1500, 1600, -1400, 0, 8.0)
        section_face()
    elif INSIDE:
        make_terrain(-1500, 200, -400, 400, 16.0)
    else:
        make_terrain(-1500, 1600, -1400, 1400, 8.0)
        make_terrain(-6000, 6000, -6000, 6000, 120.0, "far")            # distant ridges to the horizon
        bpy.data.objects["far"].location.z = -6.0
    lake(); tunnel(); portal(); approach()
    if not INSIDE:
        bridge()
        vegetation()
    if INSIDE:
        sc.view_settings.exposure = 0.4
    traffic()
    print("built", round(time.time() - T, 1), flush=True)
    return sc


def render():
    sc = build()
    cam = camera()
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.12
    n = G.FRAMES[SHOT]
    sc.frame_start, sc.frame_end = 1, n
    for f in range(1, n + 1):
        t = (f - 1) / G.FPS
        pos, tgt = G.cam_at(SHOT, t)
        q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
        r = G.roll_at(SHOT, t)
        if r:
            q = q @ Quaternion((0, 0, 1), r)
        cam.location = Vector(pos); cam.rotation_euler = q.to_euler()
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        place_traffic(t)
        for ob, *_ in VEH:
            ob.keyframe_insert("location", frame=f)
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    a, b = (F0 or 1), (F1 or n)
    for f in range(a, b + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(od, f"{f:04d}.png")
        if os.path.exists(sc.render.filepath):
            continue
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("frame", f, round(time.time() - t1, 1), flush=True)


if __name__ == "__main__":
    render()
