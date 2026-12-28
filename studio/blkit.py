"""Small Blender (Cycles) kit for photo-like props: materials, lathe, rounded boxes, tubes, papers, screens, soft lights, camera moves."""
import math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix
sc = col = None


def start():
    global sc, col
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection; return sc


def mat(name, base=(.8, .8, .8), rough=.4, metal=0.0, emit=None, power=0, coat=0.0, trans=0.0, film=0, dirt=0.0, bump=0.0, bscale=160, sheen=0.0, ior=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; I = b.inputs; I["Base Color"].default_value = (*base, 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal; I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .03; I["Transmission Weight"].default_value = trans; I["Sheen Weight"].default_value = sheen
    if ior: I["IOR"].default_value = ior
    if emit: I["Emission Color"].default_value = (*emit, 1); I["Emission Strength"].default_value = power
    if film: I["Thin Film Thickness"].default_value = film; I["Thin Film IOR"].default_value = 1.8
    t = nt.nodes.new("ShaderNodeTexCoord")
    if dirt:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 5; n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .7; nt.links.new(t.outputs["Object"], n.inputs["Vector"]); r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .40; r.color_ramp.elements[1].position = .62; k = 1 - dirt
        r.color_ramp.elements[0].color = (base[0] * k, base[1] * k * .97, base[2] * k * .92, 1); r.color_ramp.elements[1].color = (*base, 1); nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], I["Base Color"]); q = nt.nodes.new("ShaderNodeMapRange"); q.inputs["To Min"].default_value = min(1, rough + .2); q.inputs["To Max"].default_value = max(0, rough - .06); nt.links.new(n.outputs["Fac"], q.inputs["Value"]); nt.links.new(q.outputs["Result"], I["Roughness"])
    if bump:
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = bscale; n2.inputs["Detail"].default_value = 6; nt.links.new(t.outputs["Object"], n2.inputs["Vector"]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .01; nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], I["Normal"])
    return m


def wood(name, a=(.16, .065, .025), b=(.36, .17, .07), scale=1.0, rough=.32, axis=0, coat=.35):
    m = mat(name, a, rough, coat=coat); nt = m.node_tree; P = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); s = [9 * scale] * 3; s[axis] = .7 * scale; mp.inputs["Scale"].default_value = s
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.6; n.inputs["Detail"].default_value = 10; n.inputs["Distortion"].default_value = 1.4; r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .33; r.color_ramp.elements[1].position = .68; r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1)
    for u, v in ((t.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], n.inputs["Vector"]), (n.outputs["Fac"], r.inputs["Fac"]), (r.outputs["Color"], P.inputs["Base Color"])): nt.links.new(u, v)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .12; bp.inputs["Distance"].default_value = .01; nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], P.inputs["Normal"]); return m


def picmat(name, path, emit=0.0, rough=.75, coat=0.0, blank=None, keys=None):
    """picture on a surface; emit>0 = a lit screen; blank + keys = the picture gets written on from top to bottom"""
    m = mat(name, (0, 0, 0) if emit else (1, 1, 1), rough, coat=coat); nt = m.node_tree; P = nt.nodes["Principled BSDF"]; i = nt.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.abspath(path)); i.interpolation = "Cubic"; out = i.outputs["Color"]
    if blank:
        uv = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"], sp.inputs["Vector"]); g = nt.nodes.new("ShaderNodeMapRange"); g.clamp = True; nt.links.new(sp.outputs["Y"], g.inputs["Value"]); i2 = nt.nodes.new("ShaderNodeTexImage"); i2.image = bpy.data.images.load(os.path.abspath(blank)); mx = nt.nodes.new("ShaderNodeMixRGB"); nt.links.new(g.outputs["Result"], mx.inputs["Fac"]); nt.links.new(i2.outputs["Color"], mx.inputs["Color1"]); nt.links.new(out, mx.inputs["Color2"]); out = mx.outputs["Color"]
        ln = nt.nodes.new("ShaderNodeMath"); ln.operation = "SUBTRACT"; nt.links.new(sp.outputs["Y"], ln.inputs[0]); ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; nt.links.new(ln.outputs[0], ab.inputs[0]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0; mr.inputs["From Max"].default_value = .012; mr.inputs["To Min"].default_value = 5; mr.inputs["To Max"].default_value = 0; nt.links.new(ab.outputs[0], mr.inputs["Value"]); P.inputs["Emission Color"].default_value = (.1, .7, 1, 1); nt.links.new(mr.outputs["Result"], P.inputs["Emission Strength"])
        for f, v in keys:
            for s, x in ((g.inputs["From Min"], v - .004), (g.inputs["From Max"], v + .004), (ln.inputs[1], v)): s.default_value = x; s.keyframe_insert("default_value", frame=f)
    if emit: nt.links.new(out, P.inputs["Emission Color"]); P.inputs["Emission Strength"].default_value = emit
    else: nt.links.new(out, P.inputs["Base Color"])
    return m


def add(name, me, m, parent=None, smooth=True, bevel=0.0, seg=4):
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent
    if m: me.materials.append(m)
    if hasattr(me, "polygons"):
        for p in me.polygons: p.use_smooth = smooth
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = seg; b.limit_method = "ANGLE"; b.angle_limit = math.radians(35); o.modifiers.new("w", "WEIGHTED_NORMAL")
    return o


def empty(parent=None): o = bpy.data.objects.new("e", None); col.objects.link(o); o.parent = parent; return o


def lathe(prof, m, n=96, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), a0=0, a1=2 * math.pi):
    """profile [(radius, z)] turned round the z axis"""
    bm = bmesh.new(); full = abs(a1 - a0 - 2 * math.pi) < 1e-6; N = n if full else n + 1; R = [[bm.verts.new((r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n), z)) for r, z in prof] for i in range(N)]
    for i in range(n):
        A, B = R[i], R[(i + 1) % N]
        for j in range(len(prof) - 1): bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("l"); bm.to_mesh(me); bm.free(); o = add("l", me, m, parent); o.location = loc; o.rotation_euler = rot; return o


def rnd(prof, r=.012, k=4):
    P = [Vector(p) for p in prof]; o = [tuple(P[0])]
    for a_, b_, c_ in zip(P, P[1:], P[2:]):
        u, v = (a_ - b_), (c_ - b_); d = min(r, u.length * .45, v.length * .45); p, q = b_ + u.normalized() * d, b_ + v.normalized() * d
        for i in range(k + 1): t = i / k; o.append(tuple(p * (1 - t) ** 2 + b_ * 2 * t * (1 - t) + q * t * t))
    return o + [tuple(P[-1])]


def box(size, loc, m, r=.01, rot=(0, 0, 0), parent=None, seg=4):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, "co", Vector([a * b for a, b in zip(v.co, size)])) for v in bm.verts]; me = bpy.data.meshes.new("b"); bm.to_mesh(me); bm.free(); o = add("b", me, m, parent, r > 0, min(r, min(size) * .49), seg); o.location = loc; o.rotation_euler = rot; return o


def slab(w, h, d, rc, loc, m, r=.01, rot=(0, 0, 0), parent=None):
    """rounded-corner slab (phone, screen housing), front = +z"""
    P = []
    for cx, cy, s in ((w / 2 - rc, h / 2 - rc, 0), (-w / 2 + rc, h / 2 - rc, 1), (-w / 2 + rc, -h / 2 + rc, 2), (w / 2 - rc, -h / 2 + rc, 3)):
        for i in range(9): a = (s + i / 8) * math.pi / 2; P.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
    return plate([P], d, m, r, loc, rot, parent)


def plate(loops, d, m, r=.01, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """flat shape (first loop = outline, others = holes) with thickness d and rounded edges"""
    c = bpy.data.curves.new("p", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = max(d / 2 - r, 1e-4); c.bevel_depth = r; c.bevel_resolution = 3; c.offset = -r
    for L in loops:
        s = c.splines.new("POLY"); s.points.add(len(L) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, L): p.co = (q[0], q[1], 0, 1)
    o = bpy.data.objects.new("p", c); col.objects.link(o); o.parent = parent; c.materials.append(m); o.location = loc; o.rotation_euler = rot; return o


def sheet(w, h, m, loc=(0, 0, 0), rot=(0, 0, 0), bend=0.0, parent=None, n=24, seed=0):
    """picture plane (UV 0–1) facing +z, gently curled like paper"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv"); V = [[bm.verts.new(((i / n - .5) * w, (j / n - .5) * h, bend * ((abs(i / n - .5) * 2) ** 3 * (.6 + .4 * math.sin(seed + j)) * 0 + (i / n) ** 3 * (j / n) ** 2 + .35 * (1 - i / n) ** 4 * (1 - j / n) ** 3))) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            f = bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / n, b / n)
    me = bpy.data.meshes.new("s"); bm.to_mesh(me); bm.free(); o = add("s", me, m, parent); o.location = loc; o.rotation_euler = rot; return o


def disc(r, m, loc=(0, 0, 0), parent=None, n=96):
    """round picture, UV 0–1"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv"); f = bm.faces.new([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0)) for i in range(n)])
    for l in f.loops: l[uv].uv = (.5 + .5 * l.vert.co.x / r, .5 + .5 * l.vert.co.y / r)
    me = bpy.data.meshes.new("d"); bm.to_mesh(me); bm.free(); o = add("d", me, m, parent, False); o.location = loc; return o


def tube(pts, r, m, parent=None, cyclic=False, res=10):
    c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True; s = c.splines.new("NURBS"); s.points.add(len(pts) - 1); s.use_endpoint_u = not cyclic; s.use_cyclic_u = cyclic; s.order_u = 4; s.resolution_u = 16
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new("t", c); col.objects.link(o); o.parent = parent; c.materials.append(m); return o


def area(loc, tgt, sx, sy, power, c=(1, 1, 1)):
    l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = sx, sy, power, c; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); col.objects.link(o); return o


def world(c, k=1.0):
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*c, 1); w.node_tree.nodes["Background"].inputs[1].default_value = k


def bokeh(n, box_, size, cols, power=20, seed=1):
    """far, out-of-focus lights"""
    R = random.Random(seed); base = bpy.data.meshes.new("bk"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); bm.to_mesh(base); bm.free(); M = []
    for c in cols: me = base.copy(); me.materials.append(mat("bk", (0, 0, 0), emit=c, power=power)); M.append(me)
    for i in range(n): o = bpy.data.objects.new("bk", R.choice(M)); col.objects.link(o); o.location = [R.uniform(a, b) for a, b in box_]; s = size * R.uniform(.5, 1.4); o.scale = (s, s, s)


sm = lambda x: min(max(x, 0), 1) ** 2 * (3 - 2 * min(max(x, 0), 1))


def camera(keys, nf, fstop, tall, sensor=36, focus=None, ez=sm):
    """keys: [(0–1, position, aim, lens)]"""
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("c")); col.objects.link(cam); sc.camera = cam; C = cam.data; C.sensor_fit = "VERTICAL" if tall else "HORIZONTAL"; C.sensor_height = C.sensor_width = sensor; C.dof.use_dof = fstop < 50; C.dof.aperture_fstop = fstop; C.clip_start = .01
    for f in range(-1, nf + 1):
        t = f / (nf - 1); i = max([j for j, k in enumerate(keys) if t >= k[0]] or [0]); i = min(i, len(keys) - 2); (ta, pa, aa, la), (tb, pb, ab, lb) = keys[i], keys[i + 1]; q = min(max((t - ta) / (tb - ta), 0), 1); q = ez(q); p, a = Vector(pa).lerp(Vector(pb), q), Vector(aa).lerp(Vector(ab), q)
        cam.location = p; cam.rotation_euler = (a - p).to_track_quat("-Z", "Y").to_euler(); C.lens = la + (lb - la) * q; C.dof.focus_distance = ((Vector(focus) if focus else a) - p).length
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); C.keyframe_insert("lens", frame=f); C.dof.keyframe_insert("focus_distance", frame=f)
    return cam


def setup(tall, pct, spp, exposure=0.0, look="AgX - Medium High Contrast", blur=0.0):
    sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .025; cy.use_denoising = True; cy.max_bounces = 7; cy.transmission_bounces = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
    if blur: sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = blur
    sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if tall else (1920, 1080); sc.render.resolution_percentage = pct; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = look; sc.view_settings.exposure = exposure; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 95; sc.render.use_persistent_data = True
