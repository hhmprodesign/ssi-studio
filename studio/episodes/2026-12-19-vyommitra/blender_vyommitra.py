"""Vyommitra (ISRO half-humanoid) — realistic Blender/Cycles shots, 12 Dec 2026. 3D illustration, not a likeness.

Sets: CABIN (robot on a stand inside the crew module, switch panel, Earth through the window), SPACE (Gaganyaan
orbital module over India), SEA (crew module under 3 parachutes → splashdown). Earth = NASA Blue Marble NG
(public domain, assets/earth_bmng.jpg). Poly Haven HDRI/textures via realkit when reachable.

    python blender_vyommitra.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 20]"""
import bpy, math, os, sys, random, time
from mathutils import Vector, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import vy_cams as G


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = sys.argv[1:]
SHOT = ARGS[0] if ARGS and not ARGS[0].startswith("-") else "vy_hook"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 20))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
SETNAME = G.SET[SHOT]
EARTH_R = 6.371e6
M = {}
RIG = {}
ANIM = []          # callables f(t) run per frame before keyframing
KEYED = []         # (object or datablock, data_path) to keyframe each frame
RK = None


# ── basics ──────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 4; sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = G.FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def active():
    return bpy.context.active_object


def smooth(ob, sub=0, bevel=None):
    for p in ob.data.polygons:
        p.use_smooth = True
    if bevel:
        b = ob.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
    if sub:
        s = ob.modifiers.new("sub", "SUBSURF"); s.levels = sub; s.render_levels = sub
    return ob


def put(ob, m, parent=None):
    if m is not None:
        ob.data.materials.append(m)
    if parent is not None:
        bpy.context.view_layer.update()
        mw = ob.matrix_world.copy()
        ob.parent = parent
        ob.matrix_world = mw
    return ob


def empty(name, loc, parent=None):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.05; link(e); e.location = loc
    if parent is not None:
        bpy.context.view_layer.update()
        mw = e.matrix_world.copy(); e.parent = parent; e.matrix_world = mw
    return e


def cube(loc, size, m, parent=None, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = active(); o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
    return put(o, m, parent)


def cyl(loc, r, depth, m, parent=None, rot=(0, 0, 0), verts=48, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = active()
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return put(o, m, parent)


def sphere(loc, r, m, parent=None, scale=(1, 1, 1), seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = active(); o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    smooth(o)
    return put(o, m, parent)


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, base, rough=0.5, metal=0.0, coat=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = es
    M[name] = m
    return m


def emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    M[name] = m
    return m


def emit_strength(m):
    for n in m.node_tree.nodes:
        if n.type == "EMISSION":
            return n.inputs["Strength"]
    return principled(m).inputs["Emission Strength"]


def tiles_mat(name, base, dark, scale=(6, 10), rough=0.55, metal=0.35):
    """thermal tiles / panels: brick texture gives the grid, noise varies each tile"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale[0], scale[0], scale[1])
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick"); br.inputs["Mortar Size"].default_value = 0.012; br.inputs["Scale"].default_value = 1.0
    br.inputs["Color1"].default_value = (*base, 1); br.inputs["Color2"].default_value = tuple(c * 0.82 for c in base) + (1,)
    br.inputs["Mortar"].default_value = (*dark, 1); br.offset = 0.0
    L.new(mp.outputs[0], br.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40.0
    L.new(mp.outputs[0], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.25
    L.new(br.outputs["Color"], mx.inputs[6]); L.new(nz.outputs["Color"], mx.inputs[7])
    L.new(mx.outputs[2], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35
    L.new(br.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    M[name] = m
    return m


def foil_mat(name, col):
    """crinkled multi-layer insulation foil"""
    m = mat(name, col, 0.22, 1.0)
    N, L = m.node_tree.nodes, m.node_tree.links
    vz = N.new("ShaderNodeTexVoronoi"); vz.inputs["Scale"].default_value = 9.0
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5
    L.new(vz.outputs["Distance"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], principled(m).inputs["Normal"])
    return m


def screen_mat(name, col, kind):
    """emissive screen with a drawn readout (bars / wave / grid) — procedural"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N["Material Output"]
    tc = N.new("ShaderNodeTexCoord")
    if kind == "wave":
        tx = N.new("ShaderNodeTexWave"); tx.inputs["Scale"].default_value = 3.0; tx.inputs["Distortion"].default_value = 2.0
    elif kind == "bars":
        tx = N.new("ShaderNodeTexBrick"); tx.inputs["Scale"].default_value = 6.0
    else:
        tx = N.new("ShaderNodeTexChecker"); tx.inputs["Scale"].default_value = 12.0
    L.new(tc.outputs["UV"], tx.inputs["Vector"])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.0, 0.02, 0.03, 1); rp.color_ramp.elements[1].color = (*col, 1)
    rp.color_ramp.elements[0].position = 0.55
    L.new(tx.outputs["Fac"], rp.inputs["Fac"])
    e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 3.0
    L.new(rp.outputs["Color"], e.inputs["Color"]); L.new(e.outputs[0], out.inputs["Surface"])
    M[name] = m
    return m


# ── Earth ───────────────────────────────────────────────────────────────
def earth_mat():
    m = bpy.data.materials.new("earth"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = 0.65
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    at = N.new("ShaderNodeMath"); at.operation = "ARCTAN2"; L.new(sep.outputs["Y"], at.inputs[0]); L.new(sep.outputs["X"], at.inputs[1])
    u = N.new("ShaderNodeMath"); u.operation = "MULTIPLY_ADD"; u.inputs[1].default_value = 1 / (2 * math.pi); u.inputs[2].default_value = 0.5
    L.new(at.outputs[0], u.inputs[0])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tc.outputs["Object"], ln.inputs[0])
    dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; L.new(sep.outputs["Z"], dv.inputs[0]); L.new(ln.outputs["Value"], dv.inputs[1])
    asn = N.new("ShaderNodeMath"); asn.operation = "ARCSINE"; L.new(dv.outputs[0], asn.inputs[0])
    v = N.new("ShaderNodeMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = 1 / math.pi; v.inputs[2].default_value = 0.5
    L.new(asn.outputs[0], v.inputs[0])
    cmb = N.new("ShaderNodeCombineXYZ"); L.new(u.outputs[0], cmb.inputs["X"]); L.new(v.outputs[0], cmb.inputs["Y"])
    im = N.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(HERE, "assets", "earth_bmng.jpg"))
    im.interpolation = "Cubic"; im.extension = "EXTEND"
    L.new(cmb.outputs[0], im.inputs["Vector"])
    L.new(im.outputs["Color"], b.inputs["Base Color"])
    # oceans glossier than land (blue channel dominance)
    sp = N.new("ShaderNodeSeparateColor"); L.new(im.outputs["Color"], sp.inputs[0])
    dfm = N.new("ShaderNodeMath"); dfm.operation = "SUBTRACT"; L.new(sp.outputs[2], dfm.inputs[0]); L.new(sp.outputs[0], dfm.inputs[1])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 0.0; rr.inputs["From Max"].default_value = 0.12
    rr.inputs["To Min"].default_value = 0.7; rr.inputs["To Max"].default_value = 0.25
    L.new(dfm.outputs[0], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    M["earth"] = m
    return m


def clouds_mat():
    m = bpy.data.materials.new("clouds"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N["Material Output"]; N.remove(principled(m))
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.6e-6, 1.6e-6, 1.6e-6)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 12
    nz.inputs["Roughness"].default_value = 0.62
    L.new(mp.outputs[0], nz.inputs["Vector"])
    rp = N.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.52; rp.inputs["From Max"].default_value = 0.72
    L.new(nz.outputs["Fac"], rp.inputs["Value"])
    d = N.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (0.95, 0.95, 0.97, 1)
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L.new(rp.outputs["Result"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    M["clouds"] = m
    return m


def atmo_mat():
    m = bpy.data.materials.new("atmo"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N["Material Output"]; N.remove(principled(m))
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 3.0
    L.new(lw.outputs["Facing"], pw.inputs[0])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (0.25, 0.55, 1.0, 1); e.inputs["Strength"].default_value = 2.5
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(pw.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    M["atmo"] = m
    return m


def earth(center, face_dir, lat=18.0, lon=80.0):
    """Earth sphere at `center` (world), rotated so (lat, lon) faces world direction `face_dir`"""
    earth_mat(); clouds_mat(); atmo_mat()
    objs = []
    for r, mname, seg in ((EARTH_R, "earth", 256), (EARTH_R + 9e3, "clouds", 192), (EARTH_R + 9e4, "atmo", 128)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=center)
        o = active(); smooth(o); o.data.materials.append(M[mname]); objs.append(o)
    p = Vector((math.cos(math.radians(lat)) * math.cos(math.radians(lon)), math.cos(math.radians(lat)) * math.sin(math.radians(lon)),
                math.sin(math.radians(lat))))
    q = p.rotation_difference(Vector(face_dir).normalized())
    for o in objs:
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
    objs[1].rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(7))
    return objs


def stars_world(strength=1.0):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new("ShaderNodeTexCoord"); vz = N.new("ShaderNodeTexVoronoi"); vz.inputs["Scale"].default_value = 900.0
    L.new(tc.outputs["Generated"], vz.inputs["Vector"])
    rp = N.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.0; rp.inputs["From Max"].default_value = 0.03
    rp.inputs["To Min"].default_value = 1.0; rp.inputs["To Max"].default_value = 0.0
    L.new(vz.outputs["Distance"], rp.inputs["Value"])
    L.new(rp.outputs["Result"], N["Background"].inputs["Strength"])
    N["Background"].inputs["Color"].default_value = (0.8, 0.85, 1.0, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = strength


def sun(rot, energy, angle=0.5, col=(1.0, 0.97, 0.92)):
    s = bpy.data.lights.new("sun", "SUN"); s.energy = energy; s.angle = math.radians(angle); s.color = col
    o = bpy.data.objects.new("sun", s); link(o); o.rotation_euler = rot
    return o


def area(loc, rot, size, energy, col=(1, 1, 1)):
    a = bpy.data.lights.new("area", "AREA"); a.energy = energy; a.size = size; a.color = col
    o = bpy.data.objects.new("area", a); link(o); o.location = loc; o.rotation_euler = rot
    return o


# ── robot ───────────────────────────────────────────────────────────────
def robot():
    white = mat("shell", (0.80, 0.81, 0.82), 0.28, 0.0, 0.6)
    grey = mat("joint", (0.10, 0.11, 0.12), 0.35, 0.6)
    silver = mat("silver", (0.7, 0.72, 0.75), 0.25, 1.0)
    visor = mat("visor", (0.005, 0.007, 0.01), 0.04, 0.0, 1.0)
    eyes = emit("eyes", (0.25, 0.85, 1.0), 0.0)
    leds = emit("leds", (0.2, 1.0, 0.55), 0.0)
    speak = emit("speak", (0.3, 0.8, 1.0), 0.0)
    sf = mat("saffron", (0.95, 0.45, 0.10), 0.4); wh = mat("flagw", (0.95, 0.95, 0.95), 0.4); gr = mat("green", (0.05, 0.45, 0.15), 0.4)
    W0 = G.WAIST
    # stand (no legs): pedestal + column + seat collar
    cyl((0, 0, 0.03), 0.34, 0.06, grey)
    cyl((0, 0, W0 / 2), 0.07, W0 - 0.06, silver, verts=32)
    cyl((0, 0, W0 - 0.03), 0.16, 0.07, grey)
    waist = empty("waist", (0, 0, W0)); RIG["waist"] = waist
    # pelvis + torso (shaped, smooth)
    pel = cube((0, 0, W0 + 0.07), (0.30, 0.20, 0.14), white, waist, 0.04)
    tor = cube((0, 0, W0 + 0.34), (0.42, 0.25, 0.44), white, waist, 0.0)
    b_ = tor.modifiers.new("bev", "BEVEL"); b_.width = 0.08; b_.segments = 6; smooth(tor)
    cube((0, 0, W0 + 0.53), (0.52, 0.22, 0.08), white, waist, 0.035)                 # shoulder yoke
    chest = cube((0, -0.125, W0 + 0.40), (0.26, 0.02, 0.16), grey, waist, 0.008)
    for i, x in enumerate((-0.07, 0.0, 0.07)):
        sphere((x, -0.137, W0 + 0.44), 0.012, leds, waist, seg=16)
    cube((0, -0.137, W0 + 0.36), (0.16, 0.012, 0.02), speak, waist, 0.004)
    for k, (m_, z) in enumerate(((sf, 0.032), (wh, 0.0), (gr, -0.032))):        # small tricolour patch
        cube((-0.13, -0.127, W0 + 0.26 + z), (0.06, 0.006, 0.03), m_, waist, 0.002)
    cyl((0, 0, W0 + 0.62), 0.05, 0.12, grey, waist, verts=24)                     # neck
    # head
    neck = empty("neck", (0, 0, W0 + 0.60), waist); RIG["neck"] = neck
    hd = sphere((0, 0, G.HEAD_Z), 0.13, white, neck, scale=(0.95, 1.0, 1.15))
    fc = sphere((0, -0.055, G.HEAD_Z - 0.005), 0.11, visor, neck, scale=(0.85, 0.75, 0.95))
    for x in (-0.042, 0.042):
        sphere((x, -0.135, G.HEAD_Z + 0.018), 0.014, eyes, neck, scale=(1.4, 0.5, 0.8), seg=24)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.095, minor_radius=0.008, location=(0, -0.1, G.HEAD_Z - 0.005),
                                     rotation=(math.pi / 2, 0, 0))
    put(active(), silver, neck)                                                   # visor rim
    cube((0, -0.06, G.HEAD_Z + 0.135), (0.07, 0.03, 0.012), speak, neck, 0.004)      # forehead light
    bpy.ops.object.text_add(location=(0.03, -0.1395, W0 + 0.235), rotation=(math.pi / 2, 0, 0))
    tx = active(); tx.data.body = "VYOMMITRA"; tx.data.size = 0.03; tx.data.align_x = "CENTER"; tx.data.extrude = 0.001
    put(tx, mat("navy", (0.03, 0.06, 0.18), 0.4), waist)
    for x in (-0.128, 0.128):                                                     # ear pods
        cyl((x, 0, G.HEAD_Z), 0.04, 0.03, grey, neck, rot=(0, math.pi / 2, 0), verts=32)
    # arms: shoulder → upper arm → elbow → forearm → hand
    for side in (-1, 1):
        sh = empty(f"sh{side}", (side * 0.25, 0, W0 + 0.50), waist); RIG[f"sh{side}"] = sh
        sphere((side * 0.25, 0, W0 + 0.50), 0.065, grey, sh)
        up = cyl((side * 0.25, 0, W0 + 0.36), 0.048, 0.22, white, sh, verts=32); smooth(up, bevel=0.01)
        el = empty(f"el{side}", (side * 0.25, 0, W0 + 0.24), sh); RIG[f"el{side}"] = el
        sphere((side * 0.25, 0, W0 + 0.24), 0.045, grey, el)
        fa = cyl((side * 0.25, 0, W0 + 0.12), 0.042, 0.2, white, el, verts=32, r2=0.036)
        wr = empty(f"wr{side}", (side * 0.25, 0, W0 + 0.01), el); RIG[f"wr{side}"] = wr
        cube((side * 0.25, 0, W0 - 0.03), (0.035, 0.07, 0.08), white, wr, 0.015)
        for j in range(4):                                                        # fingers
            cyl((side * 0.25, -0.025 + j * 0.017, W0 - 0.095), 0.008, 0.06, white, wr, verts=12)
        cyl((side * 0.25 - side * 0.0, -0.045, W0 - 0.05), 0.009, 0.05, white, wr, rot=(0.6, 0, 0), verts=12)
        RIG[f"tip{side}"] = empty(f"tip{side}", (side * 0.25, -0.0, W0 - 0.125), wr)
    RIG["eyes"] = eyes; RIG["leds"] = leds; RIG["speak"] = speak


def pose(t):
    """robot pose for the current shot at time t (radians on empties)"""
    w, n = RIG["waist"], RIG["neck"]
    sl, sr, el_, er = RIG["sh-1"], RIG["sh1"], RIG["el-1"], RIG["el1"]
    breathe = 0.01 * math.sin(t * 1.7)
    # rest: arms slightly forward, forearms forward (hands in front)
    rest = lambda s, e: (s.rotation_euler.__setitem__(0, -0.2), e.rotation_euler.__setitem__(0, -1.0))
    rest(sl, el_); rest(sr, er)
    sl.rotation_euler[1] = 0.12; sr.rotation_euler[1] = -0.12
    w.rotation_euler = (breathe, 0, 0); n.rotation_euler = (0, 0, 0)
    eyes = emit_strength(RIG["eyes"]); leds = emit_strength(RIG["leds"]); spk = emit_strength(RIG["speak"])
    eyes.default_value = 7.0; leds.default_value = 6.0 * (0.7 + 0.3 * math.sin(t * 5)); spk.default_value = 0.6
    if SHOT == "vy_hook":
        a, b = G.EYES_ON
        on = min(1.0, max(0.0, (t - a) / (b - a)))
        flick = 1.0 if on >= 1 else (on * (0.5 + 0.5 * math.sin(t * 90)))
        eyes.default_value = 7.0 * flick; leds.default_value *= on
        lift = G._e((t - 0.6) / 0.9)
        n.rotation_euler = (lerp(0.32, -0.05, lift), 0, lerp(-0.35, 0.18, lift))
        w.rotation_euler[0] = lerp(0.12, 0.0, lift) + breathe
    elif SHOT == "vy_robot":
        f = G._e((t - G.BEND_FWD[0]) / 0.5) * (1 - G._e((t - G.BEND_FWD[1] + 0.4) / 0.4))
        s_ = G._e((t - G.BEND_SIDE[0]) / 0.5) * (1 - G._e((t - G.BEND_SIDE[1] + 0.4) / 0.4))
        w.rotation_euler = (0.42 * f + breathe, -0.30 * s_, 0.0)
        n.rotation_euler = (-0.15 * f, 0.1 * s_, 0.15 * math.sin(t * 0.6) * (1 - f))
        if t < 4.0:
            n.rotation_euler[2] = 0.25 * math.sin(t * 0.8)
    elif SHOT == "vy_panel":
        spk.default_value = 8.0 * (0.5 + 0.5 * abs(math.sin(t * 11) * math.sin(t * 3.3))) if t < 4.8 else 0.6
        n.rotation_euler = (0.0, 0.0, 0.08 * math.sin(t * 2.0))
        tw = G._e((t - G.TURN_PANEL[0]) / (G.TURN_PANEL[1] - G.TURN_PANEL[0]))
        w.rotation_euler = (0.14 * tw + breathe, 0.0, -0.55 * tw)
        n.rotation_euler = (0.25 * tw, 0.0, -0.3 * tw + 0.08 * math.sin(t * 2.0) * (1 - tw))
        pr = G._e((t - G.PRESS[0]) / (G.PRESS[1] - G.PRESS[0])) * (1 - G._e((t - 8.4) / 0.6))
        reach = G._e((t - 5.5) / 1.1) * (1 - G._e((t - 8.6) / 0.8))
        if reach > 0.001:
            bpy.context.view_layer.update()
            to = RIG["target_obj"]; lamp = to.matrix_world @ (sum((v.co for v in to.data.vertices), Vector()) / len(to.data.vertices))
            nrm = Vector((0, -1, 0)); nrm.rotate(RIG["panel_rot"])
            want = lamp + nrm * (0.012 + 0.10 * (1 - pr))
            rest_tip = RIG["tip1"].matrix_world.translation.copy()
            solve_arm(rest_tip.lerp(want, reach))
        on = 1.0 if t >= G.SWITCH_ON else 0.0
        for m_ in RIG.get("panel_lights", []):
            emit_strength(m_).default_value = 9.0 * on
        for m_ in RIG.get("screens", []):
            emit_strength(m_).default_value = 0.4 + 3.2 * on
    for ob in (w, n, sl, sr, el_, er):
        ob.keyframe_insert("rotation_euler", frame=bpy.context.scene.frame_current)
    for inp in (eyes, leds, spk):
        inp.keyframe_insert("default_value", frame=bpy.context.scene.frame_current)
    for m_ in RIG.get("panel_lights", []) + RIG.get("screens", []):
        emit_strength(m_).keyframe_insert("default_value", frame=bpy.context.scene.frame_current)


_SOL = [None]


def solve_arm(target):
    """coordinate-descent IK for the +x arm: shoulder (x, y) + elbow x so the fingertip reaches `target`"""
    sr, er, tip = RIG["sh1"], RIG["el1"], RIG["tip1"]
    x = list(_SOL[0] or (sr.rotation_euler[0], sr.rotation_euler[1], er.rotation_euler[0]))
    def err(v):
        sr.rotation_euler = (v[0], v[1], 0.0); er.rotation_euler = (min(max(v[2], -2.3), 0.0), 0.0, 0.0)
        bpy.context.view_layer.update()
        return (tip.matrix_world.translation - target).length
    best = err(x); step = 0.2
    while step > 0.002:
        moved = False
        for i in range(3):
            for d in (step, -step):
                y = list(x); y[i] += d
                e = err(y)
                if e < best:
                    best, x, moved = e, y, True
        if not moved:
            step *= 0.5
    err(x); _SOL[0] = x


def lerp(a, b, q):
    return a + (b - a) * q


# ── cabin ───────────────────────────────────────────────────────────────
def cabin():
    wall = tiles_mat("wall", (0.30, 0.31, 0.33), (0.08, 0.08, 0.09), (5, 5), 0.6, 0.2)
    dark = mat("dark", (0.04, 0.045, 0.05), 0.5, 0.3)
    frame = mat("frame", (0.55, 0.57, 0.6), 0.3, 1.0)
    glass = bpy.data.materials.new("winglass"); glass.use_nodes = True
    b = principled(glass); b.inputs["Base Color"].default_value = (0.9, 0.95, 1, 1); b.inputs["Roughness"].default_value = 0.0
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.05
    # back wall with a window (four boxes around the opening), side walls, floor, ceiling
    y = 1.3; z0, z1 = G.HEAD_Z - 0.35, G.HEAD_Z + 0.32; x0, x1 = -0.55, 0.55
    cube((0, y, (0 + z0) / 2), (3.2, 0.08, z0), wall, None, 0.0)
    cube((0, y, (z1 + 2.6) / 2), (3.2, 0.08, 2.6 - z1), wall, None, 0.0)
    cube(((-1.6 + x0) / 2, y, (z0 + z1) / 2), (x0 + 1.6, 0.08, z1 - z0), wall, None, 0.0)
    cube(((x1 + 1.6) / 2, y, (z0 + z1) / 2), (1.6 - x1, 0.08, z1 - z0), wall, None, 0.0)
    for (a, b_, c, d) in ((x0 - 0.04, x0, z0, z1), (x1, x1 + 0.04, z0, z1)):
        cube(((a + b_) / 2, y - 0.04, (c + d) / 2), (0.05, 0.14, d - c + 0.08), frame, None, 0.01)
    for zz in (z0, z1):
        cube((0, y - 0.04, zz), (x1 - x0 + 0.1, 0.14, 0.05), frame, None, 0.01)
    cube((0, y + 0.02, (z0 + z1) / 2), (x1 - x0, 0.01, z1 - z0), glass, None, 0.0)
    for s in (-1, 1):
        cube((s * 1.6, -0.2, 1.3), (0.08, 3.2, 2.6), wall, None, 0.0, rot=(0, 0, s * 0.35))
    cube((0, -0.2, -0.02), (3.4, 3.4, 0.04), dark, None, 0.0)
    cube((0, -0.2, 2.6), (3.4, 3.4, 0.04), wall, None, 0.0)
    # cable trays + handrails for detail
    for zz in (0.5, 2.2):
        cyl((0, 1.2, zz), 0.015, 3.0, frame, rot=(0, math.pi / 2, 0), verts=16)
    # switch panel to the robot's right, angled towards her
    pm = mat("panel", (0.12, 0.13, 0.14), 0.4, 0.4)
    px, py, pz = G.PANEL_C
    pnl = cube((px, py, pz), (0.42, 0.04, 0.30), pm, None, 0.01, rot=(math.radians(-30), 0, math.radians(-55)))
    RIG["panel_lights"] = []; RIG["screens"] = []
    rot = Euler((math.radians(-30), 0, math.radians(-55)))
    def onpanel(lx, lz, size, m_, out=0.03):
        v = Vector((lx, -out, lz)); v.rotate(rot)
        return cube((px + v.x, py + v.y, pz + v.z), size, m_, None, 0.003, rot=rot)
    for i in range(3):
        sm = screen_mat(f"scr{i}", ((0.2, 1.0, 0.5), (0.3, 0.8, 1.0), (1.0, 0.75, 0.2))[i], ("wave", "bars", "grid")[i])
        emit_strength(sm).default_value = 0.4; RIG["screens"].append(sm)
        onpanel(-0.13 + i * 0.13, 0.07, (0.11, 0.01, 0.08), sm)
    for r in range(2):
        for c in range(6):
            sw = mat(f"sw{r}{c}", (0.75, 0.76, 0.78), 0.3, 0.8)
            onpanel(-0.17 + c * 0.068, -0.05 - r * 0.07, (0.03, 0.03, 0.03), sw, 0.035)
            lm = emit(f"lamp{r}{c}", (0.2, 1.0, 0.4) if (r + c) % 3 else (1.0, 0.6, 0.1), 1.5)
            onpanel(-0.17 + c * 0.068, -0.02 - r * 0.07, (0.012, 0.01, 0.012), lm, 0.035)
    target = emit("target_lamp", (0.2, 1.0, 0.35), 0.0); RIG["panel_lights"].append(target)
    RIG["target_obj"] = onpanel(0.17, -0.05, (0.04, 0.02, 0.04), target, 0.04)
    RIG["panel_rot"] = rot
    # lighting: soft key, rim from the window side, warm fill, practicals
    area((-1.0, -1.4, 2.0), (math.radians(55), 0, math.radians(-35)), 1.2, 140, (1.0, 0.96, 0.9))
    area((1.2, 0.9, 2.1), (math.radians(-50), 0, math.radians(130)), 0.8, 90, (0.7, 0.85, 1.0))
    area((0.0, -0.4, 2.5), (0, 0, 0), 1.5, 40, (1.0, 0.92, 0.85))
    # Earth through the window: centre placed so the limb sits mid-window; India faces the cabin
    d = 7.38e6; dep = math.radians(62.0)
    c = Vector((0.0, d * math.cos(dep), -d * math.sin(dep)))
    eo = earth(c, -c, lat=20.0, lon=78.0)
    col = bpy.data.collections.new("earthcol")
    for o in eo:
        col.objects.link(o)
    sn = sun((math.radians(35), 0, math.radians(-40)), 5.0)
    try:
        sn.light_linking.receiver_collection = col
        sn.light_linking.blocker_collection = col
    except Exception as e:
        print("no light linking", e)
    stars_world(0.6)


# ── space: orbital module over India ─────────────────────────────────────
def orbital_module():
    cm = tiles_mat("cm_tiles", (0.36, 0.22, 0.14), (0.08, 0.05, 0.03), (7, 7), 0.55, 0.45)
    sm = foil_mat("sm_foil", (0.85, 0.66, 0.28))
    rad = mat("radiator", (0.88, 0.88, 0.86), 0.35, 0.0)
    cell = tiles_mat("cells", (0.03, 0.06, 0.18), (0.6, 0.6, 0.62), (14, 14), 0.15, 0.6)
    frm = mat("frame2", (0.6, 0.62, 0.65), 0.3, 1.0)
    noz = mat("nozzle", (0.18, 0.18, 0.19), 0.35, 1.0)
    cyl((1.75, 0, 0), 1.95, 2.6, cm, rot=(0, math.pi / 2, 0), r2=0.95, verts=96)          # crew module (cone → +x)
    cyl((3.1, 0, 0), 0.6, 0.18, noz, rot=(0, math.pi / 2, 0), verts=48)                  # docking / apex
    cyl((-1.0, 0, 0), 1.95, 2.9, sm, rot=(0, math.pi / 2, 0), verts=96)                  # service module
    for a in range(4):
        ang = a * math.pi / 2 + math.pi / 4
        cube((-1.0, 1.96 * math.cos(ang), 1.96 * math.sin(ang)), (2.2, 0.02, 0.7), rad, None, 0.005,
             rot=(ang - math.pi / 2, 0, 0))
    cyl((-2.65, 0, 0), 0.5, 0.5, noz, rot=(0, math.pi / 2, 0), r2=0.25, verts=48)
    for s in (-1, 1):                                                                    # solar wings
        cyl((-1.0, s * 2.3, 0), 0.05, 0.8, frm, rot=(math.pi / 2, 0, 0), verts=12)
        for k in range(3):
            cube((-1.0, s * (3.0 + k * 1.75), 0), (1.4, 1.65, 0.04), cell, None, 0.004)


def space():
    orbital_module()
    c = Vector((0, 0, -(EARTH_R + 4.0e5)))
    earth(c, Vector((0, 0, 1)), lat=16.0, lon=80.0)
    sun((math.radians(58), math.radians(8), math.radians(-25)), 6.5)
    stars_world(0.5)


# ── sea: parachutes + splashdown ────────────────────────────────────────
def sea():
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    o = active(); oc = o.modifiers.new("ocean", "OCEAN")
    oc.geometry_mode = "GENERATE"; oc.resolution = 14 if PCT >= 75 else 8; oc.spatial_size = 200; oc.repeat_x = oc.repeat_y = 8
    oc.wave_scale = 0.9; oc.choppiness = 1.1; oc.wind_velocity = 9.0; oc.random_seed = 3
    o.location = (-800, -800, 0)
    w = bpy.data.materials.new("sea"); w.use_nodes = True
    b = principled(w); b.inputs["Base Color"].default_value = (0.005, 0.03, 0.05, 1); b.inputs["Roughness"].default_value = 0.16
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.35
    b.inputs["Transmission Weight"].default_value = 0.0
    o.data.materials.append(w); RIG["ocean"] = oc
    for p in o.data.polygons:
        p.use_smooth = True
    cm = tiles_mat("cm_tiles", (0.26, 0.13, 0.06), (0.05, 0.03, 0.02), (7, 7), 0.5, 0.5)
    cap = empty("capsule", (0, 0, 60)); RIG["capsule"] = cap
    cyl((0, 0, 60 + 1.3), 1.95, 2.6, cm, cap, r2=0.95, verts=96)
    cyl((0, 0, 60 + 0.02), 1.97, 0.12, mat("shield", (0.05, 0.04, 0.035), 0.8), cap, verts=96)
    canopy = bpy.data.materials.new("canopy"); canopy.use_nodes = True
    N, L = canopy.node_tree.nodes, canopy.node_tree.links
    b = principled(canopy); b.inputs["Roughness"].default_value = 0.7
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    at = N.new("ShaderNodeMath"); at.operation = "ARCTAN2"; L.new(sep.outputs["Y"], at.inputs[0]); L.new(sep.outputs["X"], at.inputs[1])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 12 / math.pi
    L.new(at.outputs[0], mu.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "PINGPONG"; fr.inputs[1].default_value = 1.0; L.new(mu.outputs[0], fr.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; L.new(fr.outputs[0], gt.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.95, 0.35, 0.05, 1)
    mx.inputs[7].default_value = (0.95, 0.95, 0.93, 1)
    L.new(gt.outputs[0], mx.inputs["Factor"]); L.new(mx.outputs[2], b.inputs["Base Color"])
    if "Subsurface Weight" in b.inputs:
        b.inputs["Subsurface Weight"].default_value = 0.2
    line = mat("line", (0.9, 0.9, 0.88), 0.6)
    RIG["chutes"] = []
    for k in range(3):
        a = k * 2 * math.pi / 3
        cx, cy = 9.0 * math.cos(a), 9.0 * math.sin(a)
        ch = empty(f"chute{k}", (cx, cy, 60 + 26), cap)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=8.5, location=(cx, cy, 60 + 26))
        dome = active(); dome.scale = (1, 1, 0.55)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
        for v in dome.data.vertices:
            v.select = v.co.z < -0.5
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="VERT"); bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.transform_apply(scale=True)
        smooth(dome); sol = dome.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.05
        put(dome, canopy, ch)
        for j in range(8):                                                             # risers
            aa = j * 2 * math.pi / 8
            p0 = Vector((0, 0, 60 + 2.7)); p1 = Vector((cx + 8.4 * math.cos(aa), cy + 8.4 * math.sin(aa), 60 + 26))
            d = p1 - p0
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.03, depth=d.length, location=(p0 + p1) / 2)
            o = active(); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); put(o, line, cap)
            RIG.setdefault("risers", []).append(o)
        RIG["chutes"].append(ch)
    # splash: white foam ring + spray sheet, scaled in after contact
    foam = mat("foam", (0.9, 0.93, 0.95), 0.9)
    bpy.ops.mesh.primitive_torus_add(major_radius=2.4, minor_radius=0.45, location=(0, 0, 0.0))
    ring = active(); put(ring, foam); RIG["foam"] = ring; ring.scale = (0.01, 0.01, 0.01)
    spray = mat("spray", (0.95, 0.97, 1.0), 0.25)
    rnd = random.Random(5); RIG["drops"] = []
    for i in range(140):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(1.8, 2.8)
        sphere((0, 0, -5), rnd.uniform(0.06, 0.22), spray, seg=10)
        d = active(); d.hide_render = True
        RIG["drops"].append((d, a, r, rnd.uniform(3.0, 9.0), rnd.uniform(2.0, 7.0)))
    sky_world()
    sun((math.radians(55), 0, math.radians(120)), 3.5)


def sky_world():
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    sk = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
        try:
            sk.sky_type = t; break
        except Exception:
            continue
    for a, v in (("sun_elevation", math.radians(35)), ("sun_rotation", math.radians(210)), ("altitude", 50.0)):
        if hasattr(sk, a):
            try:
                setattr(sk, a, v)
            except Exception:
                pass
    L.new(sk.outputs["Color"], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = 0.28


def sea_anim(t):
    f = bpy.context.scene.frame_current
    z = G.capsule_z(t)
    cap = RIG["capsule"]; cap.location = (0, 0, z)
    cap.rotation_euler = (0.06 * math.sin(t * 1.3), 0.05 * math.sin(t * 1.7 + 1), 0)
    cap.keyframe_insert("location", frame=f); cap.keyframe_insert("rotation_euler", frame=f)
    for k, ch in enumerate(RIG["chutes"]):
        if "home" not in ch:
            ch["home"] = tuple(ch.location)
        hx, hy, hz = ch["home"]
        coll = G._e((t - 5.75) / 1.4)
        ch.location = (hx * (1 + 1.2 * coll), hy * (1 + 1.2 * coll), hz - (hz - 60 - 0.3) * coll)
        ch.scale = (1 + 0.04 * math.sin(t * 2.2 + k), 1 + 0.04 * math.sin(t * 2.2 + k), max(0.06, 1 - 0.94 * coll))
        ch.keyframe_insert("scale", frame=f); ch.keyframe_insert("location", frame=f)
    for r_ in RIG["risers"]:
        r_.hide_render = t > 5.75; r_.keyframe_insert("hide_render", frame=f)
    s = 0.6 + G._e((t - 5.7) / 0.9) * 1.4
    fo = RIG["foam"]; fo.scale = (s, s, 0.5); fo.hide_render = t < 5.7
    fo.keyframe_insert("scale", frame=f); fo.keyframe_insert("hide_render", frame=f)
    ts = t - 5.7
    for d, a, r, vz, vr in RIG["drops"]:
        z = vz * ts - 4.9 * ts * ts
        d.hide_render = ts < 0 or z < 0
        rr = r + vr * max(ts, 0)
        d.location = (rr * math.cos(a), rr * math.sin(a), max(z, -1))
        d.keyframe_insert("location", frame=f); d.keyframe_insert("hide_render", frame=f)
    RIG["ocean"].time = t * 1.0; RIG["ocean"].keyframe_insert("time", frame=f)


def camera():
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "VERTICAL"; c.sensor_height = 24.0
    c.lens = 12.0 / math.tan(math.radians(G.SHOTS[SHOT][1]) / 2)
    c.clip_start = 0.02 if SETNAME == "cabin" else 0.3
    c.clip_end = 3.0e7
    if SETNAME == "cabin":
        c.dof.use_dof = True; c.dof.aperture_fstop = 2.2
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def build():
    global RK
    sc = reset()
    try:
        import realkit as _rk
        RK = _rk
    except Exception as e:
        print("realkit unavailable:", e, flush=True)
    T = time.time()
    if SETNAME == "cabin":
        robot(); cabin()
    elif SETNAME == "space":
        space(); sc.view_settings.exposure = -0.3
    else:
        sea()
    print("built", round(time.time() - T, 1), flush=True)
    return sc


def render():
    sc = build()
    cam = camera()
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.15
    n = G.FRAMES[SHOT]
    sc.frame_start, sc.frame_end = 1, n
    for f in range(1, n + 1):
        sc.frame_set(f)
        t = (f - 1) / G.FPS
        pos, tgt = G.cam_at(SHOT, t)
        cam.location = Vector(pos); cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        if SETNAME == "cabin":
            cam.data.dof.focus_distance = max(0.2, (Vector(tgt) - Vector(pos)).length)
            cam.data.keyframe_insert("dof.focus_distance", frame=f)
            pose(t)
        elif SETNAME == "sea":
            sea_anim(t)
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
