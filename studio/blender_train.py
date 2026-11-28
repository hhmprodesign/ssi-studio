"""Realistic 3D train shots for the Saryu-Kamala episode, rendered with Blender (bpy, Cycles).
v2.1 (24 Nov 2026) — Harsh found the hand-drawn polygon train "very bad"; this replaces it with a modelled
LHB-style rake (rounded body, windows, doors, bogies, wheels, gangways, WAP-7-style loco with cab glass,
headlights and pantograph) on a real track (rails, concrete sleepers, ballast, OHE masts + wire) in fields,
lit by a physical golden-hour sky. Livery is illustrative (not the actual rake).

Shared studio tool (moved from the Saryu-Kamala episode): used by build.py / the studio-render workflow.
    pip install bpy   (Python 3.11 venv; bpy 5.x)
    python blender_train.py SHOT [--aspect 9:16|16:9] [--frames A B] [--yaw A B] [--pillar TEXT] [--out DIR]
                                 [--pct 100] [--samples 24]
SHOT = hook | name | dates | border | sprites
Frames → out/b3d/SHOT/0001.png … (30 fps). 'sprites' renders single coaches/loco from the 3D-map camera angle
at 48 headings on a transparent background (with a soft shadow) → out/b3d/sprites/{loco,coach}_YY.png"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


# Shared studio tool (26 Nov 2026): --aspect 9:16|16:9, --out DIR (frames go to DIR/SHOT/NNNN.png, sprites to DIR/sprites),
# --pillar TEXT (word on the border pillar), --frames A B (inclusive), --yaw A B (sprite headings, for parallel jobs).
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
PILLAR = _arg("--pillar", "NEPAL")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
FPS = 30
args = [a for a in sys.argv[1:]]
SHOT = args[0] if args else "name"
PCT = int(args[args.index("--pct") + 1]) if "--pct" in args else 100
EXPOSURE = float(args[args.index("--ev") + 1]) if "--ev" in args else -3.3
SAMPLES = int(args[args.index("--samples") + 1]) if "--samples" in args else 24
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(sys.argv[sys.argv.index("--frames") + 2])) if _fr else (None, None)
_yw = _arg("--yaw")
Y0, Y1 = (int(_yw), int(sys.argv[sys.argv.index("--yaw") + 2])) if _yw else (0, 47)

N_CARS = 12          # loco + 11 coaches visible
COACH_L, LOCO_L, GAP = 23.54, 20.6, 0.9
SPEED = 30.0         # m/s (~108 km/h)


# ── scene / materials ───────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        pass
    for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            sc.view_settings.look = lk; break
        except Exception:
            pass
    sc.view_settings.exposure = EXPOSURE
    return sc


def mat(name, base, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_s=0.0, alpha=1.0, trans=0.0, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k in ("Coat Weight", "Clearcoat"):
        if k in b.inputs:
            b.inputs[k].default_value = coat; break
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = emit_s
    if trans:
        b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = ior
    return m


def noise_mat(name, c1, c2, scale=40.0, rough=0.9, bump=0.3, detail=8.0, voronoi=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord")
    tex = N.new("ShaderNodeTexVoronoi" if voronoi else "ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    if not voronoi:
        tex.inputs["Detail"].default_value = detail
    L.new(tc.outputs["Object"], tex.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c1, 1); ramp.color_ramp.elements[1].color = (*c2, 1)
    L.new(tex.outputs["Distance" if voronoi else "Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    L.new(tex.outputs["Distance" if voronoi else "Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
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


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, segs=3, parent=None):
    """Axis box: x along the track, y across (left -, right +), z up."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, m)
    if bevel:
        md = ob.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = segs; md.limit_method = "ANGLE"
        for p in ob.data.polygons:
            p.use_smooth = True
    if parent:
        ob.parent = parent
    return ob


def cyl(name, r, depth, loc, rot, m, verts=24, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.use_smooth = True
    if parent:
        ob.parent = parent
    return ob


def profile_body(name, L, m, y_half=1.62, z0=1.12, z_side=3.55, z_top=4.05, parent=None, x_off=0.0):
    """Car body extruded along x from a rounded cross-section (slight tumblehome + curved roof)."""
    prof = []
    n_roof = 12
    prof.append((-y_half + 0.06, z0)); prof.append((-y_half, z0 + 0.25)); prof.append((-y_half, z_side))
    for i in range(1, n_roof):
        a = math.pi * i / n_roof
        prof.append((-y_half * math.cos(a), z_side + (z_top - z_side) * math.sin(a)))
    prof.append((y_half, z_side)); prof.append((y_half, z0 + 0.25)); prof.append((y_half - 0.06, z0))
    n = len(prof); verts = []
    for x in (x_off - L / 2, x_off + L / 2):
        for y, z in prof:
            verts.append((x, y, z))
    faces = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(n - 1, 0, n, 2 * n - 1)]
    faces.append(tuple(range(n - 1, -1, -1))); faces.append(tuple(range(n, 2 * n)))
    ob = mesh_obj(name, verts, faces, m, smooth=True)
    md = ob.modifiers.new("bv", "BEVEL"); md.width = 0.12; md.segments = 3; md.limit_method = "ANGLE"; md.angle_limit = math.radians(50)
    if parent:
        ob.parent = parent
    return ob


MATS = {}


def materials():
    MATS["red"] = mat("lhb_red", (0.42, 0.025, 0.018), 0.28, 0.0, 0.7)
    MATS["grey"] = mat("band_grey", (0.55, 0.55, 0.56), 0.35, 0.0, 0.5)
    MATS["yellow"] = mat("stripe", (0.85, 0.55, 0.05), 0.35, 0.0, 0.4)
    MATS["roof"] = mat("roof", (0.30, 0.31, 0.33), 0.45, 0.6)
    MATS["glass"] = mat("glass", (0.02, 0.025, 0.03), 0.05, 0.0, 1.0)
    MATS["frame"] = mat("win_frame", (0.12, 0.12, 0.13), 0.4, 0.3)
    MATS["under"] = mat("under", (0.035, 0.035, 0.04), 0.6, 0.2)
    MATS["steel"] = mat("steel", (0.55, 0.56, 0.58), 0.25, 1.0)
    MATS["rubber"] = mat("rubber", (0.015, 0.015, 0.015), 0.8)
    MATS["loco_w"] = mat("loco_white", (0.78, 0.78, 0.76), 0.3, 0.0, 0.7)
    MATS["loco_r"] = mat("loco_red", (0.55, 0.04, 0.02), 0.3, 0.0, 0.7)
    MATS["lamp"] = mat("lamp", (1, 1, 1), 0.2, emit=(1.0, 0.93, 0.78), emit_s=60.0)
    MATS["rail"] = mat("rail", (0.45, 0.42, 0.40), 0.3, 1.0)
    MATS["sleeper"] = noise_mat("concrete", (0.40, 0.39, 0.37), (0.58, 0.57, 0.54), 30, 0.85, 0.2)
    MATS["ballast"] = noise_mat("ballast", (0.22, 0.20, 0.19), (0.52, 0.50, 0.47), 160, 0.95, 0.8, voronoi=True)
    MATS["grass"] = noise_mat("fields", (0.09, 0.22, 0.03), (0.30, 0.36, 0.08), 0.35, 0.85, 0.25, 10)
    MATS["mast"] = mat("mast", (0.18, 0.19, 0.20), 0.5, 0.6)
    MATS["tree"] = noise_mat("tree", (0.03, 0.08, 0.02), (0.12, 0.20, 0.05), 3.0, 0.9, 0.5)
    MATS["trunk"] = mat("trunk", (0.12, 0.08, 0.05), 0.9)


def bogie(x, parent, name):
    box(f"{name}_frame", x - 1.4, x + 1.4, -1.05, 1.05, 0.45, 0.85, MATS["under"], 0.05, 2, parent)
    for dx in (-1.28, 1.28):
        for y in (-0.80, 0.80):
            cyl(f"{name}_w", 0.46, 0.14, (x + dx, y, 0.46), (math.pi / 2, 0, 0), MATS["steel"], 28, parent)
        cyl(f"{name}_axle", 0.08, 1.7, (x + dx, 0, 0.46), (math.pi / 2, 0, 0), MATS["under"], 12, parent)
    for y in (-1.07, 1.07):                                                       # springs / side frames
        box(f"{name}_side", x - 1.75, x + 1.75, y - 0.06, y + 0.06, 0.35, 0.75, MATS["under"], 0.03, 2, parent)


def side_details(L, parent, name, n_win, door_x, z_w0=2.30, z_w1=3.05, win_w=1.15):
    for s in (-1, 1):
        y = s * 1.625
        # grey window band + yellow stripe (thin skins just outside the body)
        box(f"{name}_band", -L / 2 + 0.6, L / 2 - 0.6, y - 0.008 if s > 0 else y - 0.018, y + 0.018 if s > 0 else y + 0.008,
            z_w0 - 0.18, z_w1 + 0.16, MATS["grey"], 0, 1, parent)
        box(f"{name}_stripe", -L / 2 + 0.3, L / 2 - 0.3, y - 0.01 if s > 0 else y - 0.022, y + 0.022 if s > 0 else y + 0.01,
            1.72, 1.86, MATS["yellow"], 0, 1, parent)
        usable = [(-L / 2 + 2.4, L / 2 - 2.4)]
        x0, x1 = usable[0]
        step = (x1 - x0) / n_win
        for i in range(n_win):
            cx = x0 + step * (i + 0.5)
            box(f"{name}_wf", cx - win_w / 2 - 0.07, cx + win_w / 2 + 0.07, y - 0.012 if s > 0 else y - 0.03, y + 0.03 if s > 0 else y + 0.012,
                z_w0 - 0.07, z_w1 + 0.07, MATS["frame"], 0.03, 2, parent)
            box(f"{name}_win", cx - win_w / 2, cx + win_w / 2, y - 0.02 if s > 0 else y - 0.04, y + 0.04 if s > 0 else y + 0.02,
                z_w0, z_w1, MATS["glass"], 0.05, 3, parent)
        for dxd in door_x:                                                         # doors: dark outline + small window
            box(f"{name}_door", dxd - 0.48, dxd + 0.48, y - 0.008 if s > 0 else y - 0.02, y + 0.02 if s > 0 else y + 0.008,
                1.2, 3.2, MATS["frame"], 0.02, 1, parent)
            box(f"{name}_doorp", dxd - 0.42, dxd + 0.42, y - 0.006 if s > 0 else y - 0.026, y + 0.026 if s > 0 else y + 0.006,
                1.26, 3.14, MATS["red"], 0.02, 1, parent)
            box(f"{name}_doorw", dxd - 0.22, dxd + 0.22, y - 0.004 if s > 0 else y - 0.034, y + 0.034 if s > 0 else y + 0.004,
                2.45, 3.0, MATS["glass"], 0.04, 2, parent)


def make_coach(name):
    root = bpy.data.objects.new(name, None); link(root)
    L = COACH_L
    profile_body(f"{name}_body", L, MATS["red"], parent=root)
    box(f"{name}_roofskin", -L / 2 + 0.4, L / 2 - 0.4, -1.1, 1.1, 3.98, 4.08, MATS["roof"], 0.08, 3, root)
    for x in (-6.5, 6.5):                                                          # roof AC units
        box(f"{name}_ac", x - 1.6, x + 1.6, -0.9, 0.9, 4.0, 4.32, MATS["roof"], 0.08, 3, root)
    box(f"{name}_under", -L / 2 + 1.0, L / 2 - 1.0, -1.35, 1.35, 0.85, 1.14, MATS["under"], 0.03, 2, root)
    for x in (-3.5, 0.0, 3.5):
        box(f"{name}_eq", x - 1.0, x + 1.0, -1.1, 1.1, 0.62, 0.86, MATS["under"], 0.04, 2, root)
    bogie(-8.0, root, f"{name}_b1"); bogie(8.0, root, f"{name}_b2")
    side_details(L, root, name, 9, (-L / 2 + 1.25, L / 2 - 1.25))
    for x in (-L / 2 - GAP / 2, L / 2 + GAP / 2):                                   # gangway bellows (half each side)
        box(f"{name}_gw", x - GAP / 2, x + GAP / 2, -1.25, 1.25, 1.3, 3.75, MATS["rubber"], 0.05, 2, root)
    return root


def make_loco(name):
    root = bpy.data.objects.new(name, None); link(root)
    L = LOCO_L
    profile_body(f"{name}_body", L - 2.4, MATS["loco_w"], y_half=1.58, z_side=3.75, z_top=4.15, parent=root, x_off=-1.2)
    # cab: shorter box with sloped windscreen at +x end
    hx = L / 2 - 2.4
    v = [(hx, -1.58, 1.12), (hx, 1.58, 1.12), (L / 2, 1.5, 1.12), (L / 2, -1.5, 1.12),
         (hx, -1.58, 4.1), (hx, 1.58, 4.1), (L / 2 - 0.9, 1.45, 4.1), (L / 2 - 0.9, -1.45, 4.1),
         (L / 2, -1.5, 2.55), (L / 2, 1.5, 2.55)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 9, 6, 5), (3, 0, 4, 7, 8), (2, 3, 8, 9), (8, 7, 6, 9)]
    cab = mesh_obj(f"{name}_cab", v, f, MATS["loco_w"]); cab.parent = root
    md = cab.modifiers.new("bv", "BEVEL"); md.width = 0.12; md.segments = 3
    # windscreen glass on the slope + side cab windows
    g = [(L / 2 + 0.02, -1.25, 2.75), (L / 2 + 0.02, 1.25, 2.75), (L / 2 - 0.80, 1.22, 3.92), (L / 2 - 0.80, -1.22, 3.92)]
    gl = mesh_obj(f"{name}_ws", g, [(0, 1, 2, 3)], MATS["glass"]); gl.parent = root
    for s in (-1, 1):
        box(f"{name}_cabw", hx + 0.3, hx + 1.4, s * 1.59 - 0.03, s * 1.59 + 0.03, 2.6, 3.5, MATS["glass"], 0.04, 2, root)
        box(f"{name}_redband", -L / 2 + 0.4, L / 2 - 0.1, s * 1.585 - 0.02, s * 1.585 + 0.02, 1.4, 2.25, MATS["loco_r"], 0, 1, root)
        for i in range(4):                                                         # louvres
            x = -L / 2 + 3 + i * 3.2
            box(f"{name}_louv", x, x + 2.2, s * 1.585 - 0.025, s * 1.585 + 0.025, 2.7, 3.4, MATS["frame"], 0.02, 1, root)
    box(f"{name}_nose_red", L / 2 - 0.05, L / 2 + 0.04, -1.45, 1.45, 1.4, 2.25, MATS["loco_r"], 0.02, 1, root)
    for y in (-0.95, 0.95):                                                        # headlights
        cyl(f"{name}_hl", 0.17, 0.08, (L / 2 + 0.06, y, 2.05), (0, math.pi / 2, 0), MATS["lamp"], 20, root)
    cyl(f"{name}_hl_top", 0.2, 0.08, (L / 2 - 0.85, 0, 4.0), (0, math.pi / 2 - 0.6, 0), MATS["lamp"], 20, root)
    box(f"{name}_under", -L / 2 + 0.6, L / 2 - 0.4, -1.35, 1.35, 0.85, 1.14, MATS["under"], 0.03, 2, root)
    box(f"{name}_tank", -3.0, 3.0, -1.2, 1.2, 0.55, 0.86, MATS["under"], 0.05, 2, root)
    box(f"{name}_cow", L / 2 - 0.2, L / 2 + 0.25, -1.3, 1.3, 0.25, 0.9, MATS["under"], 0.03, 2, root)
    for x in (-6.0, 6.0):                                                          # 3-axle bogies
        box(f"{name}_bf", x - 2.3, x + 2.3, -1.1, 1.1, 0.45, 0.88, MATS["under"], 0.05, 2, root)
        for dx in (-1.8, 0, 1.8):
            for y in (-0.8, 0.8):
                cyl(f"{name}_w", 0.55, 0.14, (x + dx, y, 0.55), (math.pi / 2, 0, 0), MATS["steel"], 28, root)
    for x in (-4.5, 4.5):                                                          # pantographs
        box(f"{name}_pbase", x - 0.8, x + 0.8, -0.6, 0.6, 4.15, 4.3, MATS["mast"], 0.03, 1, root)
        up = 1.0 if x < 0 else 0.0
        for y in (-0.5, 0.5):
            p0 = Vector((x - 0.6, y, 4.3)); p1 = Vector((x + 0.3, y * 0.6, 4.3 + 0.9 * up + 0.2)); p2 = Vector((x - 0.2, 0, 4.3 + 1.6 * up + 0.25))
            for a, b in ((p0, p1), (p1, p2)):
                d = b - a
                cyl(f"{name}_parm", 0.03, d.length, (a + b) / 2, d.to_track_quat("Z", "Y").to_euler(), MATS["steel"], 8, root)
        box(f"{name}_phead", x - 0.25, x + 0.25, -0.9, 0.9, 4.3 + 1.6 * up + 0.25, 4.3 + 1.6 * up + 0.32, MATS["steel"], 0, 1, root)
    return root


def make_train():
    train = bpy.data.objects.new("train", None); link(train)
    x = 0.0
    loco = make_loco("loco"); loco.parent = train; loco.location.x = x - LOCO_L / 2
    x -= LOCO_L + GAP
    base = make_coach("coach_src")
    objs = [o for o in bpy.data.objects if o.parent == base or o == base]
    for i in range(N_CARS - 1):
        if i == 0:
            root = base
        else:
            root = bpy.data.objects.new(f"coach{i}", None); link(root)
            for o in [c for c in bpy.data.objects if c.parent == base]:
                c = o.copy(); link(c); c.parent = root
        root.parent = train; root.location.x = x - COACH_L / 2
        x -= COACH_L + GAP
    return train


def make_track(x0=-900, x1=900, sleepers=True):
    L = x1 - x0; xm = (x0 + x1) / 2
    # ballast trapezoid
    v = [(x0, -2.6, 0), (x1, -2.6, 0), (x1, 2.6, 0), (x0, 2.6, 0), (x0, -1.7, 0.32), (x1, -1.7, 0.32), (x1, 1.7, 0.32), (x0, 1.7, 0.32)]
    f = [(0, 1, 5, 4), (4, 5, 6, 7), (6, 2, 3, 7), (1, 2, 6, 5), (0, 4, 7, 3)]
    mesh_obj("ballast", v, f, MATS["ballast"])
    for y in (-0.8, 0.8):
        box("rail", x0, x1, y - 0.035, y + 0.035, 0.47, 0.62, MATS["rail"], 0.01, 1)
    if sleepers:
        sl = box("sleeper", -0.13, 0.13, -1.38, 1.38, 0.3, 0.47, MATS["sleeper"], 0.02, 1)
        sl.location.x = x0
        arr = sl.modifiers.new("arr", "ARRAY"); arr.count = int(L / 0.6); arr.relative_offset_displace = (0, 0, 0)
        arr.use_relative_offset = False; arr.use_constant_offset = True; arr.constant_offset_displace = (0.6, 0, 0)
    # ground
    g = 3000
    mesh_obj("ground", [(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [(0, 1, 2, 3)], MATS["grass"])
    # OHE masts (left side) + contact wire
    m = box("mast", -0.15, 0.15, -3.55, -3.25, 0, 8.6, MATS["mast"], 0.02, 1)
    arm = box("arm", -0.06, 0.06, -3.4, 0.2, 7.5, 7.62, MATS["mast"], 0.01, 1)
    for ob in (m, arm):
        ob.location.x = x0
        a = ob.modifiers.new("arr", "ARRAY"); a.count = int(L / 55); a.use_relative_offset = False
        a.use_constant_offset = True; a.constant_offset_displace = (55, 0, 0)
    cyl("wire", 0.012, L, (xm, 0, 6.6), (0, math.pi / 2, 0), MATS["steel"], 6)
    cyl("wire2", 0.01, L, (xm, 0, 7.4), (0, math.pi / 2, 0), MATS["steel"], 6)


def make_trees(seed=4, n=420):
    import random
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    crown = bpy.context.active_object; crown.data.materials.append(MATS["tree"])
    for p in crown.data.polygons:
        p.use_smooth = True
    crown.location = (0, 0, -500)
    for i in range(n):
        side = rnd.choice((-1, 1))
        y = side * rnd.uniform(35, 420); x = rnd.uniform(-900, 900)
        s = rnd.uniform(3, 7)
        c = crown.copy(); link(c); c.location = (x, y, s * 1.4 + 1.5); c.scale = (s, s, s * 0.8)
        cyl("trunk", 0.35 * s / 4, 3.0, (x, y, 1.5), (0, 0, 0), MATS["trunk"], 6)


def sky_and_sun(elev=7.0, azim=200.0, strength=0.6):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; Lk = nt.links
    bg = N["Background"]
    sky = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t; break
        except Exception:
            continue
    for attr, val in (("sun_elevation", math.radians(elev)), ("sun_rotation", math.radians(azim)), ("altitude", 100.0),
                      ("air_density", 1.4), ("dust_density", 3.0), ("aerosol_density", 3.0)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    Lk.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = strength
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(1.2); sun.color = (1.0, 0.78, 0.55)
    so = bpy.data.objects.new("sun", sun); link(so)
    # sun direction matching the sky
    so.rotation_euler = Euler((math.radians(90 - elev), 0, math.radians(azim + 90)), "XYZ")


def camera(name="cam", lens=32):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_fit = "VERTICAL"; c.sensor_height = 24 * 1920 / 1080 / 1.6
    c.clip_end = 6000
    ob = bpy.data.objects.new(name, c); link(ob); bpy.context.scene.camera = ob
    return ob


def look(cam, pos, tgt):
    cam.location = Vector(pos)
    d = Vector(tgt) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ── shots (t in seconds from the shot start) ────────────────────────────
def shot_hook(t):          # 1.75 s: low on the right, the train comes at us and sweeps past
    head = -62 + 50 * t
    return head, (16.0, -5.4, 1.6), (-40.0, 0.6, 2.7)


def shot_name(t):          # 5.8 s: tracking alongside, slowly overtaking from coach 3 to the loco nose
    head = SPEED * t
    k = min(1.0, t / 5.8); e = k * k * (3 - 2 * k)
    cx = head - 70 + 58 * e
    return head, (cx, -15.5, 3.4 + 1.2 * (1 - e)), (cx + 14, 0, 2.3)


def shot_dates(t):         # 5.9 s: high drone shot following the rake
    head = SPEED * t
    cx = head - 60
    return head, (cx - 30, -38, 28), (cx + 25, 0, 0)


def shot_border(t):        # 5.8 s: low camera on the Nepal side beside a border pillar; the train comes from India
    head = -95 + 42 * (t - BORDER_OFF)
    return head, (9.5, -7.6, 1.3), (-30.0, 3.4, 2.6)


def border_pillar():
    """Generic white boundary pillar with the country name on the face we see (illustrative)."""
    white = mat("pillar", (0.82, 0.82, 0.80), 0.6)
    black = mat("ink", (0.02, 0.02, 0.02), 0.5)
    box("pillar_base", 1.4, 2.6, -4.9, -3.7, 0.0, 0.35, white, 0.04, 2)
    box("pillar", 1.6, 2.4, -4.7, -3.9, 0.35, 2.3, white, 0.03, 2)
    box("pillar_cap", 1.5, 2.5, -4.8, -3.8, 2.3, 2.5, white, 0.05, 2)
    bpy.ops.object.text_add(location=(2.41, -4.3, 1.75), rotation=(math.pi / 2, 0, math.pi / 2))
    tx = bpy.context.active_object; tx.data.body = PILLAR; tx.data.size = 0.21; tx.data.extrude = 0.01
    tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.materials.append(black)
    bpy.ops.object.text_add(location=(2.41, -4.3, 1.25), rotation=(math.pi / 2, 0, math.pi / 2))
    t2 = bpy.context.active_object; t2.data.body = "1950"; t2.data.size = 0.0001
    t2.hide_render = True


BORDER_OFF = 28 / 30      # first 3.3 s were rendered before the shot was lengthened (frames shifted by +28)
SHOTS = {"border": (shot_border, 5.8, 28), "hook": (shot_hook, 1.75, 30), "name": (shot_name, 5.9, 32), "dates": (shot_dates, 6.0, 30)}


def render_shot(name):
    fn, dur, lens = SHOTS[name]
    sc = reset(); materials(); make_track(); make_trees(); sky_and_sun()
    if name == "border":
        border_pillar()
    train = make_train()
    cam = camera(lens=lens)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.3
    sc.render.film_transparent = False
    n = int(round(dur * FPS))
    sc.frame_start, sc.frame_end = 1, n
    for f in range(1, n + 1):                                  # keyframe train + camera so motion blur works
        t = (f - 1) / FPS
        head, cp, ct = fn(t)
        train.location = (head, 0, 0); train.keyframe_insert("location", frame=f)
        look(cam, cp, ct); cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
    od = os.path.join(OUT, name); os.makedirs(od, exist_ok=True)
    a, b = (F0 or 1), (F1 or n)
    step = int(args[args.index("--step") + 1]) if "--step" in args else 1
    for f in range(a, b + 1, step):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(od, f"{f:04d}.png")
        if os.path.exists(sc.render.filepath):
            continue
        bpy.ops.render.render(write_still=True)
        print(name, f, "/", n, flush=True)


def render_sprites(pitch_deg=27.0, n_yaw=48):
    """Loco and one coach on a shadow-catcher ground, transparent background, seen from the 3D-map camera pitch."""
    sc = reset(); materials(); sky_and_sun(elev=35, azim=150, strength=1.0)
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.resolution_percentage = 100
    g = mesh_obj("catcher", [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], MATS["grass"])
    g.is_shadow_catcher = True
    loco = make_loco("loco"); coach = make_coach("coach")
    cam = camera(lens=50); cam.data.type = "ORTHO"; cam.data.ortho_scale = 30
    od = os.path.join(OUT, "sprites"); os.makedirs(od, exist_ok=True)
    for kind, ob, other in (("loco", loco, coach), ("coach", coach, loco)):
        other.location = (0, 0, -1000)
        ob.location = (0, 0, 0)
        for i in range(Y0, Y1 + 1):
            yaw = 2 * math.pi * i / n_yaw
            ob.rotation_euler = (0, 0, yaw)
            d = 200
            pos = (0, -d * math.cos(math.radians(pitch_deg)), d * math.sin(math.radians(pitch_deg)) + 2)
            look(cam, pos, (0, 0, 2))
            sc.render.filepath = os.path.join(od, f"{kind}_{i:02d}.png")
            if not os.path.exists(sc.render.filepath):
                bpy.ops.render.render(write_still=True)
            print(kind, i, flush=True)


if __name__ == "__main__":
    if SHOT == "sprites":
        render_sprites()
    else:
        render_shot(SHOT)
