"""Geminids + 3200 Phaethon — Blender/Cycles shots, 17 Dec 2026. 3D illustration (sizes not to scale; orbits to scale).
Cameras / timing / geometry in gem_cams.py. Earth = NASA Blue Marble NG (public domain, assets/earth_bmng.jpg).
No people, no logos.

    python blender_geminids.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 20]"""
import bpy, math, os, sys, time, random
from mathutils import Vector, Quaternion, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gem_cams as G


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = sys.argv[1:]
SHOT = ARGS[0] if ARGS and not ARGS[0].startswith("-") else "gm_sky"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 20))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
TALL = ASPECT == "9:16"
ANIM = []          # f(t) callables run before each frame
M = {}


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
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 16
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


def active():
    return bpy.context.active_object


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, base, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    M[name] = m
    return m


def emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(principled(m))
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    M[name] = m
    return m, e


def streak_mat(name, col, glow=False):
    """emission along the object's local Z: transparent at the tail (Z=0) → bright head (Z=1)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(principled(m))
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.5 if glow else 3.0
    L.new(sp.outputs["Z"], pw.inputs[0])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = 0.0
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(pw.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m, e


def glow_mat(name, col, strength, power=2.5):
    """soft halo sphere: bright facing the camera, fading to the rim (fake bloom)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(principled(m))
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    iv = N.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], iv.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = power
    L.new(iv.outputs[0], pw.inputs[0])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(pw.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m, e


def sphere(loc, r, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = active(); smooth(o)
    if m is not None:
        o.data.materials.append(m)
    return o


def cyl(r, m, verts=8):
    """unit-length cylinder along +Z from z=0 to z=1 (scale z = length)"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=1.0, location=(0, 0, 0.5))
    o = active()
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    o.data.materials.append(m)
    return o


def place_segment(o, a, b):
    """put a unit +Z cylinder from point a to point b"""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = max(d.length, 1e-4)
    o.location = a
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    o.scale = (1, 1, L)


def curve_from(points, name, bevel, m, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = bevel; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*q, 1)
    sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu); link(o)
    cu.materials.append(m)
    return o


def ring(radius, bevel, m, name, n=360):
    pts = [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0.0) for i in range(n)]
    return curve_from(pts, name, bevel, m, cyclic=True)


def sun_lamp(direction, energy, col=(1.0, 0.95, 0.88), angle=0.6):
    s = bpy.data.lights.new("sun", "SUN"); s.energy = energy; s.color = col; s.angle = math.radians(angle)
    o = bpy.data.objects.new("sun", s); link(o)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(-Vector(direction).normalized())
    return o


def point_lamp(loc, energy, col=(1.0, 0.92, 0.8), r=0.5):
    p = bpy.data.lights.new("pt", "POINT"); p.energy = energy; p.color = col; p.shadow_soft_size = r
    o = bpy.data.objects.new("pt", p); link(o); o.location = loc
    return o


def star_world(strength=1.0, milky=0.0, horizon=0.0, base=(0.0, 0.0, 0.0)):
    """procedural sky: two star layers (random brightness), optional Milky Way band and horizon glow"""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    tc = N.new("ShaderNodeTexCoord")
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; L.new(tc.outputs["Generated"], nrm.inputs[0])

    def stars(scale, sharp, power, gain):
        v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = scale
        L.new(nrm.outputs[0], v.inputs["Vector"])
        dot = N.new("ShaderNodeMapRange"); dot.inputs["From Min"].default_value = 0.0; dot.inputs["From Max"].default_value = sharp
        dot.inputs["To Min"].default_value = 1.0; dot.inputs["To Max"].default_value = 0.0
        L.new(v.outputs["Distance"], dot.inputs["Value"])
        sc = N.new("ShaderNodeSeparateColor"); L.new(v.outputs["Color"], sc.inputs[0])
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = power
        L.new(sc.outputs[0], pw.inputs[0])
        m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(dot.outputs[0], m1.inputs[0]); L.new(pw.outputs[0], m1.inputs[1])
        m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = gain; L.new(m1.outputs[0], m2.inputs[0])
        return m2

    tot = N.new("ShaderNodeValue"); tot.outputs[0].default_value = 0.0
    last = tot
    if milky > 0:
        # band around a tilted great circle; clumpy noise + dark lanes
        dp = N.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"; dp.inputs[1].default_value = (0.55, -0.35, 0.76)
        L.new(nrm.outputs[0], dp.inputs[0])
        sq = N.new("ShaderNodeMath"); sq.operation = "MULTIPLY"; L.new(dp.outputs["Value"], sq.inputs[0]); L.new(dp.outputs["Value"], sq.inputs[1])
        ex = N.new("ShaderNodeMath"); ex.operation = "MULTIPLY"; ex.inputs[1].default_value = -70.0; L.new(sq.outputs[0], ex.inputs[0])
        ee = N.new("ShaderNodeMath"); ee.operation = "EXPONENT"; L.new(ex.outputs[0], ee.inputs[0])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 7.0; nz.inputs["Detail"].default_value = 5.0
        nz.inputs["Roughness"].default_value = 0.55; L.new(nrm.outputs[0], nz.inputs["Vector"])
        cl = N.new("ShaderNodeMapRange"); cl.inputs["From Min"].default_value = 0.3; cl.inputs["From Max"].default_value = 0.95
        L.new(nz.outputs["Fac"], cl.inputs["Value"])
        mb = N.new("ShaderNodeMath"); mb.operation = "MULTIPLY"; L.new(ee.outputs[0], mb.inputs[0]); L.new(cl.outputs["Result"], mb.inputs[1])
        mg = N.new("ShaderNodeMath"); mg.operation = "MULTIPLY"; mg.inputs[1].default_value = milky; L.new(mb.outputs[0], mg.inputs[0])
        a1 = N.new("ShaderNodeMath"); a1.operation = "ADD"; L.new(last.outputs[0], a1.inputs[0]); L.new(mg.outputs[0], a1.inputs[1])
        last = a1
    col = N.new("ShaderNodeMix"); col.data_type = "RGBA"; col.blend_type = "MIX"
    col.inputs[6].default_value = (*base, 1); col.inputs[7].default_value = (0.92, 0.94, 1.0, 1)
    cl2 = N.new("ShaderNodeClamp"); L.new(last.outputs[0], cl2.inputs["Value"])
    L.new(cl2.outputs[0], col.inputs["Factor"])
    # strength = stars/milky intensity (can exceed 1) + base
    st = N.new("ShaderNodeMath"); st.operation = "ADD"; st.inputs[1].default_value = 1.0; L.new(last.outputs[0], st.inputs[0])
    if horizon > 0:
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(nrm.outputs[0], sep.inputs[0])
        hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = 0.28; hz.inputs["From Max"].default_value = -0.02
        L.new(sep.outputs["Z"], hz.inputs["Value"])
        hp = N.new("ShaderNodeMath"); hp.operation = "POWER"; hp.inputs[1].default_value = 2.2; L.new(hz.outputs["Result"], hp.inputs[0])
        hc = N.new("ShaderNodeMix"); hc.data_type = "RGBA"; hc.blend_type = "ADD"
        L.new(hp.outputs[0], hc.inputs["Factor"])
        L.new(col.outputs[2], hc.inputs[6]); hc.inputs[7].default_value = (0.32 * horizon, 0.17 * horizon, 0.10 * horizon, 1)
        L.new(hc.outputs[2], bg.inputs["Color"])
    else:
        L.new(col.outputs[2], bg.inputs["Color"])
    L.new(st.outputs[0], bg.inputs["Strength"])
    bg.inputs["Strength"].default_value = 1.0
    return w


def star_dome(center=(0, 0, 0), radius=3000.0, n=5000, upper=False, px=0.00055, band=None):
    """real stars: tiny emissive spheres on a big dome (crisp, no denoise smear). 3 brightness classes; extra stars
    near the Milky Way band. px = angular radius of a faint star (rad)."""
    rnd = random.Random(42)
    center = Vector(center)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0); tpl = active()
    TV = [v.co.copy() for v in tpl.data.vertices]; TF = [tuple(p.vertices) for p in tpl.data.polygons]
    bpy.data.objects.remove(tpl)
    classes = [(0.80, 1.0, 6.0), (0.17, 1.5, 18.0), (0.03, 2.3, 45.0)]   # share, size mult, strength
    for ci, (share, sz, st) in enumerate(classes):
        verts, faces = [], []
        k = int(n * share)
        for i in range(k):
            while True:
                d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
                if upper and d.z < -0.05:
                    continue
                if band is not None and rnd.random() < 0.45 and abs(d.dot(Vector(band).normalized())) > 0.18:
                    continue
                break
            r = radius * px * sz * rnd.uniform(0.8, 1.25)
            c = center + d * radius
            b0 = len(verts)
            verts += [c + v * r for v in TV]
            faces += [tuple(b0 + j for j in f) for f in TF]
        me = bpy.data.meshes.new("stars%d" % ci); me.from_pydata(verts, [], faces); me.update()
        tint = [(0.85, 0.9, 1.0), (1.0, 0.95, 0.85), (0.9, 0.94, 1.0)][ci]
        m_, _ = emit("star%d" % ci, tint, st)
        me.materials.append(m_)
        o = bpy.data.objects.new("stars%d" % ci, me); link(o); o.visible_shadow = False
        o.visible_diffuse = False; o.visible_glossy = False


def camera(clip_end=8000.0):
    c = bpy.data.cameras.new("cam"); c.lens_unit = "FOV"; c.sensor_fit = "HORIZONTAL"
    c.angle = math.radians(G.fov(SHOT, TALL)); c.clip_start = 0.05; c.clip_end = clip_end
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def set_cam(cam, t):
    pos, tgt = G.cam_at(SHOT, t, TALL)
    cam.location = Vector(pos)
    f = Vector(tgt) - Vector(pos)
    cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = f.to_track_quat("-Z", "Y")


# ── gm_sky: night sky over the hills, meteors from Gemini ───────────────
def build_sky():
    star_world(1.0, milky=0.13, horizon=1.6, base=(0.004, 0.006, 0.014))
    star_dome((0, 0, 0), 1500.0, 9000, upper=True, px=0.0005, band=(0.55, -0.35, 0.76))
    # ground: low near the camera, hills rising with distance
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=2400, location=(0, 300, 0))
    g = active()
    for v in g.data.vertices:
        x, y = v.co.x, v.co.y + 300
        r = math.hypot(x, y)
        far = min(1.0, max(0.0, (r - 70) / 650))
        h = noise.fractal(Vector((x / 380, y / 380, 0.3)), 0.6, 2.1, 5) * 0.5 + 0.5
        ridge = 1 - abs(noise.noise(Vector((x / 260, y / 260, 1.7))))
        v.co.z = (h * 60 + ridge * 38) * far ** 1.3 - 2.0 + 0.6 * noise.noise(Vector((x / 9, y / 9, 0)))
    smooth(g)
    gm = mat("ground", (0.010, 0.011, 0.014), 0.95); g.data.materials.append(gm)
    # tree silhouettes on the near rise (neem/peepal-like round canopies + a couple of palms)
    rnd = random.Random(7)
    tm = mat("tree", (0.006, 0.007, 0.008), 0.9)
    for i in range(16):
        az = math.radians(rnd.uniform(30, 115)); d = rnd.uniform(22, 48)
        x, y = d * math.cos(az), -2 + d * math.sin(az)
        hgt = rnd.uniform(9, 16)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.22 * hgt / 12, depth=hgt * 0.6, location=(x, y, hgt * 0.3 - 1.5))
        active().data.materials.append(tm)
        for k in range(16):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rnd.uniform(0.9, 1.9) * hgt / 12,
                                                  location=(x + rnd.uniform(-3.0, 3.0) * hgt / 12, y + rnd.uniform(-3.0, 3.0) * hgt / 12,
                                                            hgt * 0.62 + rnd.uniform(-1.6, 2.0) * hgt / 12 - 1.5))
            o = active(); o.data.materials.append(tm)
            d_ = o.modifiers.new("d", "DISPLACE"); tx = bpy.data.textures.new("t%d%d" % (i, k), "CLOUDS"); tx.noise_scale = 0.32
            d_.texture = tx; d_.strength = 0.8
        for k in range(3):                          # a few branches
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.12, depth=hgt * 0.35,
                                                location=(x, y, hgt * 0.45 - 1.5), rotation=(rnd.uniform(-0.7, 0.7), rnd.uniform(-0.7, 0.7), 0))
            active().data.materials.append(tm)
    # meteors
    for i, m in enumerate(G.meteors()):
        mm, em = streak_mat("met%d" % i, m["col"])
        gl, eg = streak_mat("metg%d" % i, m["col"], glow=True)
        core = cyl(0.45, mm); halo = cyl(1.8, gl, 6)
        core.visible_shadow = False; halo.visible_shadow = False
        rad = Vector(G.sky_dir(G.RAD_AZ, G.RAD_ALT))
        # perpendicular axis for this meteor's great circle (position angle pa around the radiant)
        ref = Vector((0, 0, 1)).cross(rad).normalized()
        ax = Quaternion(rad, math.radians(m["pa"])) @ ref
        def at(deg, ax=ax):
            return (Quaternion(ax, math.radians(deg)) @ rad) * (G.SKY_R * 0.97)

        def anim(t, m=m, core=core, halo=halo, em=em, eg=eg, at=at):
            q = (t - m["t"]) / m["life"]
            if q < 0 or q > 1.25:
                core.hide_render = halo.hide_render = True
                return
            core.hide_render = halo.hide_render = False
            head = m["a0"] + m["length"] * min(q, 1.0) ** 0.8
            tail = m["a0"] + m["length"] * max(0.0, min(q, 1.0) - 0.55) ** 0.8
            env = math.sin(math.pi * min(q, 1.0)) ** 0.7 if q <= 1 else max(0.0, 1 - (q - 1) * 4) * 0.2
            for o in (core, halo):
                place_segment(o, at(tail), at(max(head, tail + 0.05)))
            em.inputs["Strength"].default_value = 30.0 * m["b"] * env
            eg.inputs["Strength"].default_value = 2.2 * m["b"] * env
        ANIM.append(anim)


# ── gm_orbit: inner solar system and Phaethon's long ellipse ────────────
def build_orbit():
    star_world(0.6)
    star_dome((0, 0, 0), 3000.0, 6000, px=0.0006)
    sun_m, _ = emit("sunsurf", (1.0, 0.66, 0.22), 45.0)
    sphere((0, 0, 0), 0.55, sun_m, 64)
    for r, s, p in ((1.0, 4.0, 3.0), (2.2, 0.9, 5.0)):
        gm_, _ = glow_mat("sunglow%.1f" % r, (1.0, 0.62, 0.22), s, p)
        o = sphere((0, 0, 0), r, gm_, 48); o.visible_shadow = False
    point_lamp((0, 0, 0), 9000.0, r=0.8)
    planets = []
    for i, (name, a, col) in enumerate(G.PLANETS):
        rm, _ = emit("ring_" + name, tuple(0.35 + 0.4 * c for c in col), 1.6)
        ring(a * G.AU, 0.022, rm, "ring_" + name)
        pm = mat("pl_" + name, col, 0.6)
        planets.append(sphere(G.planet_pos(i, 0), [0.16, 0.26, 0.28, 0.2][i], pm, 32))
    # Phaethon: faint full orbit + bright growing trail
    pts = [G.ph_pos_au(E=-math.pi + 2 * math.pi * k / 720) for k in range(721)]
    pts = [(p[0] * G.AU, p[1] * G.AU, 0.0) for p in pts]
    fm, _ = emit("ph_orbit", (1.0, 0.55, 0.2), 0.7)
    curve_from(pts, "ph_orbit", 0.018, fm)
    tm, _ = emit("ph_trail", (1.0, 0.62, 0.22), 7.0)
    trail = curve_from(pts, "ph_trail", 0.05, tm)
    trail.data.bevel_factor_mapping_start = "RESOLUTION"; trail.data.bevel_factor_mapping_end = "RESOLUTION"
    rock_m = mat("ph_rock", (0.22, 0.22, 0.24), 0.9)
    ph = sphere((0, 0, 0), 0.14, rock_m, 24)
    tail_m, tail_e = streak_mat("ph_tail", (1.0, 0.78, 0.35))
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.24, radius2=0.035, depth=1.0, location=(0, 0, 0.5))
    tail = active(); bpy.ops.object.origin_set(type="ORIGIN_CURSOR"); tail.data.materials.append(tail_m)
    tail.visible_shadow = False
    hm, he = glow_mat("ph_halo", (1.0, 0.8, 0.45), 2.0, 3.0)
    halo = sphere((0, 0, 0), 0.38, hm, 24); halo.visible_shadow = False

    def E_of(t):
        return G.ph_E(t)

    def anim(t):
        for i, p in enumerate(planets):
            p.location = G.planet_pos(i, t)
        P = Vector(G.ph_pos(t)); ph.location = P; halo.location = P
        E = E_of(t)
        fe = (E + math.pi) / (2 * math.pi)
        trail.data.bevel_factor_end = max(0.001, fe)
        trail.data.bevel_factor_start = max(0.0, fe - 0.30)
        r = P.length / G.AU
        k = max(0.0, min(1.0, (0.55 - r) / 0.4))          # tail + glow only near the Sun
        away = P.normalized()
        place_segment(tail, P + away * 3.2 * k + away * 0.01, P)   # head (bright) at the rock
        tail.scale = (0.4 + 0.6 * k, 0.4 + 0.6 * k, tail.scale[2])
        tail_e.inputs["Strength"].default_value = 3.5 * k
        tail.hide_render = k <= 0.01
        he.inputs["Strength"].default_value = 0.3 + 2.0 * k
    ANIM.append(anim)


# ── gm_rock: Phaethon close-up near the Sun, chips breaking off ─────────
def rock_mesh(name, r, sub, seed, rough=0.35):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=(0, 0, 0))
    o = active(); o.name = name
    off = Vector((seed * 3.1, seed * 1.7, seed * 2.3))
    for v in o.data.vertices:
        n = v.co.normalized()
        d = noise.fractal(n * 1.1 + off, 0.5, 2.0, 5) * rough * 0.55 + noise.noise(n * 3 + off) * rough * 0.15
        v.co = n * r * (1 + d) * Vector((1.0, 0.86, 0.78))
    smooth(o)
    return o


def rock_mat():
    m = bpy.data.materials.new("rock"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m); b.inputs["Roughness"].default_value = 0.92
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 14.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.035, 0.034, 0.036, 1)
    cr.color_ramp.elements[1].color = (0.30, 0.31, 0.34, 1)
    L.new(nz.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], b.inputs["Base Color"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9.0; L.new(tc.outputs["Object"], vo.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
    mx = N.new("ShaderNodeMath"); mx.operation = "ADD"; L.new(vo.outputs["Distance"], mx.inputs[0]); L.new(nz.outputs["Fac"], mx.inputs[1])
    L.new(mx.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    # hot glow on the sun-facing side
    gm = N.new("ShaderNodeNewGeometry")
    dp = N.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"; dp.inputs[1].default_value = Vector(G.SUN_DIR).normalized()
    L.new(gm.outputs["Normal"], dp.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.8; mr.inputs["From Max"].default_value = 1.0
    L.new(dp.outputs["Value"], mr.inputs["Value"])
    nm = N.new("ShaderNodeMath"); nm.operation = "MULTIPLY"; L.new(mr.outputs["Result"], nm.inputs[0]); L.new(nz.outputs["Fac"], nm.inputs[1])
    b.inputs["Emission Color"].default_value = (1.0, 0.32, 0.06, 1)
    sm = N.new("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = 0.6; L.new(nm.outputs[0], sm.inputs[0])
    L.new(sm.outputs[0], b.inputs["Emission Strength"])
    M["rock"] = m
    return m


def build_rock():
    star_world(0.5)
    star_dome((0, 0, 0), 3000.0, 6000, px=0.0006)
    sd = Vector(G.SUN_DIR).normalized()
    sm, _ = emit("sun_far", (1.0, 0.78, 0.4), 22.0)
    sphere(sd * 70, 10.0, sm, 64)
    gm_, _ = glow_mat("sun_far_glow", (1.0, 0.6, 0.2), 4.0, 2.0)
    o = sphere(sd * 70, 26.0, gm_, 48); o.visible_shadow = False
    sun_lamp(sd, 9.0, (1.0, 0.9, 0.75), 2.5)
    rm = rock_mat()
    rock = rock_mesh("phaethon", G.ROCK_R, 6, 1.0)
    rock.data.materials.append(rm)
    # chips: share a few meshes
    rnd = random.Random(31)
    meshes = []
    for k in range(4):
        o = rock_mesh("chipsrc%d" % k, 1.0, 1, 10 + k, 0.5); o.data.materials.append(rm)
        meshes.append(o.data); bpy.data.objects.remove(o)
    td = Vector(G.TRAIL_DIR).normalized()
    chips = []
    for i in range(240):
        ob = bpy.data.objects.new("chip%d" % i, meshes[i % 4]); link(ob)
        n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        if n.dot(sd) < -0.2:
            n = (n + sd).normalized()
        chips.append(dict(o=ob, n=n, birth=rnd.uniform(-5.0, 6.0), sp=rnd.uniform(0.35, 1.0), s=rnd.uniform(0.012, 0.055),
                          drift=Vector((rnd.gauss(0, 0.18), rnd.gauss(0, 0.18), rnd.gauss(0, 0.12))), spin=rnd.uniform(-3, 3)))
    dm, _ = emit("dust", (1.0, 0.7, 0.4), 6.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0); dsrc = active(); dsrc.data.materials.append(dm)
    dmesh = dsrc.data; bpy.data.objects.remove(dsrc)
    dust = []
    for i in range(1400):
        ob = bpy.data.objects.new("dust%d" % i, dmesh); link(ob); ob.visible_shadow = False
        n = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        dust.append(dict(o=ob, n=n, birth=rnd.uniform(-7.0, 6.4), sp=rnd.uniform(0.5, 1.4), s=rnd.uniform(0.004, 0.011),
                         drift=Vector((rnd.gauss(0, 0.3), rnd.gauss(0, 0.3), rnd.gauss(0, 0.2)))))

    def anim(t):
        rock.rotation_euler = (0.15 * t, 0.05 * t, 0.32 * t)
        for c in chips:
            a = t - c["birth"]
            if a < 0:
                c["o"].hide_render = True; continue
            c["o"].hide_render = False
            p = c["n"] * G.ROCK_R * 0.95 + (td * c["sp"] + c["drift"]) * a * 1.25
            c["o"].location = p; c["o"].scale = (c["s"],) * 3
            c["o"].rotation_euler = (c["spin"] * a, c["spin"] * a * 0.6, 0)
        for d in dust:
            a = t - d["birth"]
            if a < 0:
                d["o"].hide_render = True; continue
            d["o"].hide_render = False
            d["o"].location = d["n"] * G.ROCK_R * 1.02 + (td * d["sp"] + d["drift"]) * a * 1.6
            d["o"].scale = (d["s"],) * 3
    ANIM.append(anim)


# ── gm_earth: Earth through the dust stream, meteors at the limb ────────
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
    sp = N.new("ShaderNodeSeparateColor"); L.new(im.outputs["Color"], sp.inputs[0])
    dfm = N.new("ShaderNodeMath"); dfm.operation = "SUBTRACT"; L.new(sp.outputs[2], dfm.inputs[0]); L.new(sp.outputs[0], dfm.inputs[1])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = 0.0; rr.inputs["From Max"].default_value = 0.12
    rr.inputs["To Min"].default_value = 0.7; rr.inputs["To Max"].default_value = 0.25
    L.new(dfm.outputs[0], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m


def clouds_mat():
    m = bpy.data.materials.new("clouds"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N["Material Output"]; N.remove(principled(m))
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.33; nz.inputs["Detail"].default_value = 12
    nz.inputs["Roughness"].default_value = 0.62
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    rp = N.new("ShaderNodeMapRange"); rp.inputs["From Min"].default_value = 0.52; rp.inputs["From Max"].default_value = 0.72
    L.new(nz.outputs["Fac"], rp.inputs["Value"])
    d = N.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (0.95, 0.95, 0.97, 1)
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
    L.new(rp.outputs["Result"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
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
    return m


def build_earth():
    star_world(0.6)
    star_dome((0, 0, 0), 3000.0, 6000, px=0.0006)
    R = G.E_R
    em, cm, am = earth_mat(), clouds_mat(), atmo_mat()
    objs = []
    for r, m, seg in ((R, em, 256), (R * 1.006, cm, 192), (R * 1.035, am, 128)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r)
        o = active(); smooth(o); o.data.materials.append(m); objs.append(o)
        if m is am:
            o.visible_shadow = False
    lat, lon = math.radians(G.E_LAT), math.radians(G.E_LON)
    p = Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))
    face = Vector((-0.25, -0.92, 0.32)).normalized()
    # rotation that sends India (p) to `face` AND keeps geographic north pointing up on screen
    from mathutils import Matrix
    north = Vector((0, 0, 1))
    s_up = (north - p * north.dot(p)).normalized(); s_rt = s_up.cross(p)
    t_up = (north - face * north.dot(face)).normalized(); t_rt = t_up.cross(face)
    Ms = Matrix((p, s_rt, s_up)).transposed(); Mt = Matrix((face, t_rt, t_up)).transposed()
    q = (Mt @ Ms.transposed()).to_quaternion()
    for o in objs:
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q
    sun_lamp((0.8, -0.45, 0.4), 4.5)
    # dust stream: a wide tube of particles flowing past Earth
    rnd = random.Random(5)
    dm, _ = emit("stream", (1.0, 0.72, 0.42), 4.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0); src = active(); src.data.materials.append(dm)
    mesh = src.data; bpy.data.objects.remove(src)
    ax = Vector(G.STREAM_AXIS).normalized()
    u = ax.cross(Vector((0, 0, 1))).normalized(); w = ax.cross(u)
    parts = []
    for i in range(7000):
        ob = bpy.data.objects.new("st%d" % i, mesh); link(ob); ob.visible_shadow = False
        ob.rotation_mode = "QUATERNION"; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(G.STREAM_AXIS))
        rr = 26 * math.sqrt(rnd.random()); th = rnd.uniform(0, 2 * math.pi)
        parts.append(dict(o=ob, off=u * rr * math.cos(th) + w * rr * math.sin(th) * 0.55, s0=rnd.uniform(-140, 60),
                          v=rnd.uniform(14, 22), sz=rnd.uniform(0.008, 0.02)))
    # meteors burning in the atmosphere on the camera side (second half)
    mets = []
    for i in range(34):
        mm, ee = streak_mat("em%d" % i, rnd.choice([(1.0, 0.9, 0.55), (0.85, 1.0, 0.7), (1.0, 0.8, 0.45)]))
        o = cyl(0.055, mm, 6); o.visible_shadow = False
        # entry point on the visible hemisphere around the camera-facing limb region
        d = Vector((rnd.uniform(-0.55, 0.55), rnd.uniform(-0.28, 0.05), 1.0)).normalized()   # along the top limb
        tan = (ax - d * ax.dot(d)).normalized()
        mets.append(dict(o=o, e=ee, d=d, tan=tan, t=rnd.uniform(3.0, 7.0), life=rnd.uniform(0.35, 0.7)))

    def anim(t):
        for pz in parts:
            s = pz["s0"] + pz["v"] * t
            P = ax * s + pz["off"]
            inside = P.length < R * 1.04
            pz["o"].hide_render = inside
            pz["o"].location = P; pz["o"].scale = (pz["sz"], pz["sz"], pz["sz"] * 14)
        for m in mets:
            qq = (t - m["t"]) / m["life"]
            if qq < 0 or qq > 1:
                m["o"].hide_render = True; continue
            m["o"].hide_render = False
            head = m["d"] * R * (1.032 - 0.02 * qq) + m["tan"] * (0.9 * qq)
            tail = head - m["tan"] * 1.4 * min(1.0, qq * 2.5) + m["d"] * 0.3
            place_segment(m["o"], tail, head)
            m["e"].inputs["Strength"].default_value = 70.0 * math.sin(math.pi * qq)
    ANIM.append(anim)


BUILD = {"gm_sky": build_sky, "gm_orbit": build_orbit, "gm_rock": build_rock, "gm_earth": build_earth}


def render():
    sc = reset()
    T = time.time()
    BUILD[SHOT]()
    print("built", round(time.time() - T, 1), flush=True)
    cam = camera()
    n = G.FRAMES[SHOT]
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    a, b = (F0 or 1), (F1 or n)
    for f in range(a, b + 1):
        t = (f - 1) / G.FPS
        set_cam(cam, t)
        for fn in ANIM:
            fn(t)
        sc.frame_set(f)
        sc.render.filepath = os.path.join(od, f"{f:04d}.png")
        if os.path.exists(sc.render.filepath):
            continue
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("frame", f, round(time.time() - t1, 1), flush=True)


if __name__ == "__main__":
    render()
