"""AK-203 'Sher' — realistic Blender/Cycles product shots, 14 Dec 2026. 3D illustration (not a CAD model): the rifle is
built from side profiles traced from a real AK-203 photo (Wikimedia, F.Alexsandr, CC BY 4.0), extruded and bevelled,
with polymer / blued-steel materials in a dark studio (cyclorama + glossy floor + key / rim / sweep lights).
No firing, no people, no markings.

    python blender_ak203.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 20]"""
import bpy, bmesh, math, os, sys, time
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ak_cams as G


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = sys.argv[1:]
SHOT = ARGS[0] if ARGS and not ARGS[0].startswith("-") else "ak2_hook"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 20))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
TALL = ASPECT == "9:16"
BEAM = None

S = 0.000534                     # metres per pixel of the traced photo (rifle ≈ 1,760 px ≈ 0.94 m)
PARTS = {}                       # name → root empty (for the exploded view)
RIFLE = None                     # root empty (turntable yaw)
SWEEP = None


def P(px, py):
    return ((px - 970) * S, (430 - py) * S)


# ── scene basics ────────────────────────────────────────────────────────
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
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = G.FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.05; link(e)
    e.parent = parent; e.location = loc
    return e


def bevel(ob, w=0.0012, seg=3, angle=40):
    b = ob.modifiers.new("bev", "BEVEL"); b.width = w; b.segments = seg
    b.limit_method = "ANGLE"; b.angle_limit = math.radians(angle)
    try:
        b.harden_normals = True
    except Exception:
        pass
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def prism(name, pts, thick, mat, parent, y0=0.0, bw=0.0012):
    """extrude a side profile (photo pixels) along y, centred at y0"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0 - thick / 2, z)) for x, z in (P(*p) for p in pts)]
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [g for g in r["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, thick, 0), verts=nv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob); ob.parent = parent
    ob.data.materials.append(mat)
    return bevel(ob, bw)


def box(name, x0, z0, x1, z1, thick, mat, parent, y0=0.0, bw=0.0008):
    return prism(name, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], thick, mat, parent, y0, bw)


def tube(name, px0, px1, py, r_px, mat, parent, y0=0.0, verts=40, r2_px=None):
    (x0, z), (x1, _) = P(px0, py), P(px1, py)
    L = x1 - x0
    if r2_px is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r_px * S, depth=L,
                                            location=((x0 + x1) / 2, y0, z), rotation=(0, math.pi / 2, 0))
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r_px * S, radius2=r2_px * S, depth=L,
                                        location=((x0 + x1) / 2, y0, z), rotation=(0, math.pi / 2, 0))
    ob = bpy.context.active_object; ob.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    ob.parent = parent
    ob.data.materials.append(mat)
    b = ob.modifiers.new("bev", "BEVEL"); b.width = 0.0008; b.segments = 2
    b.limit_method = "ANGLE"; b.angle_limit = math.radians(50)
    for p in ob.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return ob


def rivet(name, px, py, side, mat, parent, r=0.0028):
    x, z = P(px, py)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r, location=(x, side, z))
    ob = bpy.context.active_object; ob.name = name; ob.scale = (1, 0.35, 1)
    bpy.ops.object.transform_apply(scale=True)
    ob.parent = parent; ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


# ── materials ───────────────────────────────────────────────────────────
def mat_principled(name, col, metal, rough, noise=0.0, bump=0.0, coat=0.0, scale=900.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    for k in ("Coat Weight", "Clearcoat"):
        if k in b.inputs:
            b.inputs[k].default_value = coat
            break
    if noise or bump:
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 8.0
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        if noise:
            mr = N.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = rough - noise; mr.inputs["To Max"].default_value = rough + noise
            L.new(nz.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs["Result"], b.inputs["Roughness"])
        if bump:
            bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.0004
            L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs["Emission"], N["Material Output"].inputs["Surface"])
    return m


# ── the rifle ───────────────────────────────────────────────────────────
def rifle():
    global RIFLE
    poly = mat_principled("polymer", (0.012, 0.012, 0.014), 0.0, 0.46, noise=0.08, bump=0.25, scale=1400)
    poly2 = mat_principled("polymer_dark", (0.010, 0.010, 0.012), 0.0, 0.62, noise=0.05, bump=0.2, scale=1400)
    steel = mat_principled("blued_steel", (0.035, 0.036, 0.04), 0.92, 0.30, noise=0.07, bump=0.05, coat=0.15, scale=600)
    bright = mat_principled("bright_steel", (0.30, 0.30, 0.31), 1.0, 0.24, noise=0.05)
    hole = mat_principled("hole", (0.002, 0.002, 0.002), 0.0, 0.9)
    RIFLE = empty("rifle")
    for n in G.EXPLODE:
        PARTS[n] = empty("part_" + n, RIFLE)
    R = PARTS

    # receiver (stamped steel) + dust cover + rear sight block + selector lever + rivets
    prism("receiver", [(548, 470), (550, 410), (600, 388), (992, 380), (1004, 394), (1006, 486), (700, 492), (622, 492)],
          0.044, steel, R["receiver"])
    prism("rear_sight", [(990, 380), (996, 352), (1036, 346), (1044, 364), (1044, 382)], 0.026, steel, R["receiver"])
    prism("selector", [(640, 404), (650, 396), (865, 438), (868, 450), (858, 452)], 0.004, steel, R["receiver"], y0=-0.0245, bw=0.0006)
    for i, (x, y) in enumerate([(620, 440), (740, 452), (772, 452), (900, 470), (952, 470), (960, 405), (705, 420)]):
        rivet(f"rivet{i}", x, y, -0.0222, bright if i % 3 == 0 else steel, R["receiver"])
    prism("trigger_guard", [(706, 490), (800, 490), (806, 498), (806, 528), (790, 534), (706, 534), (706, 524), (788, 524),
                            (794, 518), (794, 498), (706, 498)], 0.010, steel, R["receiver"], bw=0.0006)
    prism("trigger", [(742, 492), (752, 492), (760, 512), (752, 524), (744, 510)], 0.006, steel, R["receiver"], bw=0.0005)
    prism("cover", [(598, 388), (612, 370), (990, 362), (996, 380)], 0.048, steel, R["cover"], bw=0.002)
    # picatinny rail on the cover: base + teeth
    box("rail_base", 590, 366, 1085, 352, 0.022, steel, R["rail"])
    for k in range(26):
        x = 598 + k * 18.8
        box(f"rail_t{k}", x, 352, x + 10, 344, 0.022, steel, R["rail"], bw=0.0005)

    # handguard (polymer) with vents + gas tube
    prism("handguard", [(1004, 360), (1300, 356), (1306, 372), (1306, 470), (1292, 488), (1014, 490), (1006, 476)],
          0.060, poly, R["handguard"], bw=0.006)
    for k in range(5):
        x = 1030 + k * 52
        prism(f"vent{k}", [(x, 412), (x + 34, 412), (x + 34, 438), (x, 438)], 0.006, hole, R["handguard"], y0=-0.0292, bw=0.0016)
    for k in range(4):
        x = 1040 + k * 62
        box(f"hg_rail{k}", x, 360, x + 40, 350, 0.020, poly2, R["handguard"], bw=0.0005)

    # barrel, gas tube, front sight block, muzzle brake
    tube("barrel", 1300, 1712, 410, 10.5, steel, R["barrel"])
    tube("gas_tube", 1300, 1520, 378, 13.0, steel, R["barrel"])
    tube("gas_block", 1505, 1540, 392, 22.0, steel, R["barrel"])
    prism("front_sight", [(1606, 440), (1612, 396), (1642, 334), (1660, 312), (1690, 312), (1692, 334), (1676, 346),
                          (1672, 398), (1702, 404), (1702, 440)], 0.024, steel, R["frontsight"])
    tube("muzzle", 1700, 1852, 410, 18.0, steel, R["muzzle"])
    for k in range(3):
        x = 1745 + k * 30
        prism(f"mz_slot{k}", [(x, 398), (x + 18, 398), (x + 18, 422), (x, 422)], 0.004, hole, R["muzzle"], y0=-0.0176, bw=0.0006)
    tube("muzzle_tip", 1846, 1860, 410, 16.0, bright, R["muzzle"])

    # magazine (polymer, curved) + ribs
    def qb(a, b, c, n=10):
        return [((1 - u) ** 2 * a[0] + 2 * (1 - u) * u * b[0] + u * u * c[0],
                 (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * b[1] + u * u * c[1]) for u in [i / n for i in range(n + 1)]]
    front = qb((926, 488), (975, 590), (1088, 724))
    back = qb((1040, 754), (930, 640), (812, 488))
    prism("magazine", front + [(1084, 740)] + back, 0.032, poly, R["magazine"], bw=0.0025)
    for k in range(4):
        t = 0.25 + k * 0.17
        a = (812 + (1040 - 812) * t + 30, 488 + (754 - 488) * t)
        b = (a[0] + 44, a[1] - 26)
        prism(f"mag_rib{k}", [(a[0], a[1]), (b[0], b[1]), (b[0] + 4, b[1] + 6), (a[0] + 4, a[1] + 6)], 0.0016, poly2,
              R["magazine"], y0=-0.0163, bw=0.0004)

    # pistol grip
    prism("grip", [(626, 492), (708, 492), (694, 556), (672, 652), (604, 666), (582, 642), (612, 560)], 0.032, poly,
          R["grip"], bw=0.003)
    for k in range(5):
        y = 545 + k * 22
        prism(f"grip_tex{k}", [(615 - k * 4, y), (685 - k * 4, y), (683 - k * 4, y + 8), (613 - k * 4, y + 8)], 0.0016, poly2,
              R["grip"], y0=-0.0163, bw=0.0004)

    # skeleton stock: top bar, butt plate, lower bar, diagonal brace, cheek riser
    prism("stock_top", [(208, 442), (550, 430), (550, 472), (300, 478), (212, 474)], 0.034, poly, R["stock"], bw=0.0025)
    prism("stock_butt", [(92, 456), (206, 440), (216, 472), (190, 640), (156, 674), (100, 674), (84, 604)], 0.040, poly,
          R["stock"], bw=0.003)
    prism("stock_pad", [(84, 470), (96, 456), (100, 674), (86, 668)], 0.042, poly2, R["stock"], bw=0.002)
    prism("stock_low", [(190, 600), (340, 520), (352, 540), (202, 624)], 0.026, poly, R["stock"], bw=0.002)
    tube("stock_tube", 300, 552, 498, 14.0, steel, R["stock"])
    prism("stock_hinge", [(536, 420), (560, 420), (560, 500), (536, 500)], 0.040, steel, R["stock"])
    return RIFLE


# ── studio ──────────────────────────────────────────────────────────────
def studio():
    global SWEEP
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.004, 0.006, 0.012, 1); bg.inputs["Strength"].default_value = 1.0
    # cyclorama: floor + curved back wall in one mesh
    bm = bmesh.new()
    prof = [(-3.5, G.FLOOR)] + [(0.9 + 0.6 * math.sin(a), G.FLOOR + 0.6 - 0.6 * math.cos(a))
                                for a in [i * (math.pi / 2) / 10 for i in range(11)]] + [(1.5, 3.0)]
    rows = []
    for x in (-4.0, 4.0):
        rows.append([bm.verts.new((x, y, z)) for y, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    me = bpy.data.meshes.new("cyc"); bm.to_mesh(me); bm.free()
    cyc = bpy.data.objects.new("cyc", me); link(cyc)
    for p in me.polygons:
        p.use_smooth = True
    floor = mat_principled("floor", (0.006, 0.007, 0.010), 0.0, 0.45, noise=0.08, scale=40)
    cyc.data.materials.append(floor)

    def area(name, loc, rot, size, size_y, energy, col):
        l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size = size; l.size_y = size_y
        l.energy = energy; l.color = col
        ob = bpy.data.objects.new(name, l); link(ob); ob.location = loc; ob.rotation_euler = rot
        return ob

    def aim(ob, target=(0, 0, 0)):
        ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()

    k = area("key", (-0.6, -1.4, 1.3), (0, 0, 0), 1.2, 0.8, 45, (1.0, 0.97, 0.93)); aim(k)
    f = area("fill", (1.4, -1.2, 0.3), (0, 0, 0), 1.0, 1.0, 7, (0.75, 0.85, 1.0)); aim(f)
    r1 = area("rim_warm", (-1.1, 0.8, 0.30), (0, 0, 0), 0.25, 1.6, 70, (1.0, 0.55, 0.18)); aim(r1, (0, 0, 0.12))
    r2 = area("rim_cool", (1.2, 0.8, 0.30), (0, 0, 0), 0.25, 1.6, 60, (0.35, 0.6, 1.0)); aim(r2, (0, 0, 0.12))
    top = area("top", (0.1, -0.1, 1.2), (0, 0, 0), 1.2, 0.2, 9, (1, 1, 1)); aim(top)
    # back-wall glow behind the rifle (soft brand-navy gradient)
    glow = area("wall_glow", (0.0, 0.2, -0.25), (0, 0, 0), 2.6, 0.4, 14, (0.25, 0.42, 1.0)); aim(glow, (0.0, 1.4, 0.5))
    if SHOT == "ak2_parts":                                   # tricolour rims: saffron / white / green
        r1.data.color = (1.0, 0.42, 0.06); r1.data.energy = 85
        r2.data.color = (0.10, 0.80, 0.28); r2.data.energy = 80
        top.data.energy = 18
    if SHOT == "ak2_test":
        k.data.energy = 55; top.data.energy = 14
    if SHOT == "ak2_hook":
        beam()
        # a thin strip light that travels along the rifle (the reveal)
        SWEEP = area("sweep", (-0.6, -0.35, 0.28), (0, 0, 0), 0.04, 0.9, 0, (1, 1, 1))
        aim(SWEEP, (-0.6, 0, 0))
        SWEEP["k"] = k; SWEEP["energies"] = [k.data.energy, f.data.energy, r1.data.energy, r2.data.energy, top.data.energy]
    if SHOT == "ak2_trials":
        r1.data.energy = 120; r2.data.energy = 90; k.data.energy = 30
    return dict(key=k, fill=f, rim_warm=r1, rim_cool=r2, top=top)


def beam():
    """hook: a hard spotlight from above + a soft visible light cone (fake volumetric beam)"""
    global BEAM
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = 0; l.spot_size = math.radians(26); l.spot_blend = 0.35
    l.shadow_soft_size = 0.05; l.color = (1.0, 0.93, 0.82)
    sp = bpy.data.objects.new("spot", l); link(sp); sp.location = (0.02, -0.12, 1.75)
    sp.rotation_euler = (Vector((0.02, 0, -0.05)) - sp.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.42, radius2=0.012, depth=2.05, location=(0.02, -0.06, 0.70))
    cone = bpy.context.active_object; cone.name = "beam"
    for p in cone.data.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new("beam"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    tr = N.new("ShaderNodeBsdfTransparent"); em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.92, 0.78, 1)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], inv.inputs[1])
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L.new(inv.outputs[0], mul.inputs[0]); L.new(sep.outputs["Z"], mul.inputs[1])
    amt = N.new("ShaderNodeMath"); amt.operation = "MULTIPLY"; amt.inputs[1].default_value = 0.0; L.new(mul.outputs[0], amt.inputs[0])
    mx = N.new("ShaderNodeMixShader")
    L.new(amt.outputs[0], mx.inputs["Fac"]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    cone.data.materials.append(m)
    try:
        cone.visible_shadow = False; cone.visible_diffuse = False; cone.visible_glossy = False
    except Exception:
        pass
    BEAM = (sp, amt, em)


def camera():
    c = bpy.data.cameras.new("cam"); c.lens_unit = "FOV"; c.sensor_fit = "HORIZONTAL"
    c.angle = math.radians(G.SHOTS[SHOT][1]); c.clip_start = 0.01; c.clip_end = 50
    c.dof.use_dof = True; c.dof.aperture_fstop = 4.0
    if TALL:
        c.angle = math.radians(G.SHOTS[SHOT][1])
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


LIGHTS = None


def pose(t):
    RIFLE.rotation_euler = (0, 0, G.yaw(SHOT, t))
    if SHOT == "ak2_parts":
        for n, e in PARTS.items():
            q = G.part_t(n, t)
            o = G.EXPLODE[n]
            e.location = tuple(c * (1 - q) for c in o)
            e.rotation_euler = (0, math.radians(18) * (1 - q) * (1 if o[2] >= 0 else -1), 0)
    if SHOT == "ak2_hook":
        # lights come up as the strip passes; strip travels stock → muzzle
        a, b = G.SWEEP
        q = min(1.0, max(0.0, (t - a) / (b - a)))
        x = -0.75 + 1.65 * q
        SWEEP.location = (x, -0.32, 0.26)
        SWEEP.rotation_euler = (Vector((x, 0, 0)) - SWEEP.location).to_track_quat("-Z", "Y").to_euler()
        SWEEP.data.energy = 40 * math.sin(math.pi * q) if 0 < q < 1 else 0
        up = G._e((t - 1.4) / 2.2)
        e = LIGHTS
        e["key"].data.energy = 40 * up; e["fill"].data.energy = 6 * up; e["top"].data.energy = 0
        e["rim_warm"].data.energy = 4 + 60 * G._e((t - 0.5) / 1.0); e["rim_cool"].data.energy = 3 + 50 * G._e((t - 0.8) / 1.0)
        sp, amt, em = BEAM
        on = 0.0 if t < G.BEAM_ON else (0.35 if t < G.BEAM_ON + 0.07 else (0.0 if t < G.BEAM_ON + 0.12 else 1.0))
        sp.data.energy = 70 * on
        amt.inputs[1].default_value = 0.045 * on
        em.inputs["Strength"].default_value = 1.6


def render():
    global LIGHTS
    sc = reset()
    T = time.time()
    rifle(); LIGHTS = studio()
    print("built", round(time.time() - T, 1), flush=True)
    cam = camera()
    n = G.FRAMES[SHOT]
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    a, b = (F0 or 1), (F1 or n)
    for f in range(a, b + 1):
        t = (f - 1) / G.FPS
        pos, tgt = G.cam_at(SHOT, t, TALL)
        q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), G.roll(SHOT, t, TALL))
        cam.location = Vector(pos); cam.rotation_euler = q.to_euler()
        cam.data.dof.focus_distance = max(0.2, (Vector(tgt) - Vector(pos)).length)
        cam.data.dof.aperture_fstop = 1.8 if G.macro(SHOT, t) else 4.0
        pose(t)
        sc.frame_set(f)
        sc.render.filepath = os.path.join(od, f"{f:04d}.png")
        if os.path.exists(sc.render.filepath):
            continue
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("frame", f, round(time.time() - t1, 1), flush=True)


if __name__ == "__main__":
    render()
