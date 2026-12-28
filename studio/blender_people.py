"""Thumbnail characters on a transparent background (Cycles; head: Blender Human Base Meshes, CC0; clothes modelled here). Nobody in particular.
python blender_people.py thief|police HEAD.blend OUT.png [--yaw 20] [--pct 60] [--spp 64] [--look -.3]"""
import argparse, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, noise
import blkit as K
from blkit import *
ap = argparse.ArgumentParser(); ap.add_argument("who"); ap.add_argument("blend"); ap.add_argument("out"); ap.add_argument("--yaw", type=float, default=0); ap.add_argument("--pct", type=int, default=100); ap.add_argument("--spp", type=int, default=96); ap.add_argument("--look", type=float, default=0); a = ap.parse_args()
start(); sc = K.sc; D = math.radians; P = "GEO-head_animation_realistic"; names = [P] + [P + s for s in (".sclera.R", ".sclera.L", ".iris.R", ".iris.L")]
with bpy.data.libraries.load(a.blend) as (src, dst): dst.objects = names
head = dst.objects[0]
for o in dst.objects: sc.collection.objects.link(o)
bpy.context.view_layer.update(); root = empty(); co = [head.matrix_world @ Vector(c) for c in head.bound_box]; lo = Vector(map(min, zip(*co))); hi = Vector(map(max, zip(*co))); mid = (lo + hi) / 2; S = 1 / (hi.z - lo.z)
from mathutils import Matrix
N = Matrix.Scale(S, 4) @ Matrix.Translation(-Vector((mid.x, mid.y, lo.z)))
for o in dst.objects:
    me = o.data.copy(); me.transform(N @ o.matrix_world); o.data = me; o.parent = root; o.matrix_parent_inverse.identity(); o.matrix_basis = Matrix.Identity(4); o.modifiers.clear() if o is not head else None
    for p in me.polygons: p.use_smooth = True; p.material_index = 0
    me.materials.clear()
bb = lambda o: [sum((v.co[i] for v in o.data.vertices)) / len(o.data.vertices) for i in range(3)]; eyes = {o.name: Vector(bb(o)) for o in dst.objects[1:]}; ez = eyes[P + ".sclera.R"].z; ex = abs(eyes[P + ".sclera.R"].x); ey = eyes[P + ".sclera.R"].y; xs = [v.co for v in head.data.vertices]; print("eye", ex, ey, ez, "head x", max(v.x for v in xs), "y", min(v.y for v in xs), max(v.y for v in xs))
skin = mat("skin", (.36, .17, .095), .48, bump=.05, bscale=260); b = skin.node_tree.nodes["Principled BSDF"].inputs; b["Subsurface Weight"].default_value = .25; b["Subsurface Radius"].default_value = (.05, .018, .009); b["Subsurface Scale"].default_value = 1; head.data.materials.append(skin)


def eyemat(c):
    m = mat("eye", (.8, .77, .74), .12, coat=1); nt = m.node_tree; g = nt.nodes.new("ShaderNodeNewGeometry"); t = nt.nodes.new("ShaderNodeTexCoord"); L = nt.nodes.new
    s_ = L("ShaderNodeVectorMath"); s_.operation = "SUBTRACT"; s_.inputs[1].default_value = c; nm = L("ShaderNodeVectorMath"); nm.operation = "NORMALIZE"; dt = L("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; dt.inputs[1].default_value = Vector((math.sin(a.look), -math.cos(a.look), 0)); rp = L("ShaderNodeValToRGB"); e = rp.color_ramp.elements
    for x, col_ in ((.0, (.78, .74, .71)), (.862, (.74, .68, .65)), (.880, (.010, .005, .003)), (.905, (.085, .034, .012)), (.965, (.050, .019, .007)), (.978, (.001, .001, .001)), (1, (.001, .001, .001))): q = e[0] if x == 0 else e[-1] if x == 1 else e.new(x); q.position = x; q.color = (*col_, 1)
    for u, v in ((t.outputs["Object"], s_.inputs[0]), (s_.outputs[0], nm.inputs[0]), (nm.outputs[0], dt.inputs[0]), (dt.outputs["Value"], rp.inputs[0]), (rp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])): nt.links.new(u, v)
    return m


for o in dst.objects[1:]:
    if "iris" in o.name: o.hide_render = True
    else: o.data.materials.append(eyemat(eyes[o.name]))
bm = bmesh.new(); bm.from_mesh(head.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .245 and not (abs(v.co.x) < .2 and v.co.z > .17)], context="VERTS"); bm.to_mesh(head.data); bm.free()      # the bust's shoulders are hidden by the clothes


def cloth(name, col_, rough=.85, weave=420, wr=.5):
    m = mat(name, col_, rough, sheen=.35); nt = m.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = weave / 6; w.bands_direction = "DIAGONAL"; n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.6; n.inputs["Detail"].default_value = 3; n.inputs["Distortion"].default_value = .5; b1 = nt.nodes.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = wr; b1.inputs["Distance"].default_value = .05; b2 = nt.nodes.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .18; b2.inputs["Distance"].default_value = .004
    for u, v in ((tc.outputs["Object"], w.inputs["Vector"]), (tc.outputs["Object"], n.inputs["Vector"]), (n.outputs["Fac"], b1.inputs["Height"]), (w.outputs["Fac"], b2.inputs["Height"]), (b1.outputs["Normal"], b2.inputs["Normal"]), (b2.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])): nt.links.new(u, v)
    return m


def loft(rings, m, n=72, cap=False, thick=0.0, wrinkle=0.0, power=2.0):
    """rings: [(centre, rx, ry, tilt function z(x, y))]"""
    bm = bmesh.new(); V = []
    for c, rx, ry, f in rings:
        r = []
        for i in range(n):
            t = 2 * math.pi * i / n; cs, sn = math.cos(t), math.sin(t); k = (abs(cs) ** power + abs(sn) ** power) ** (-1 / power); x, y = rx * cs * k, ry * sn * k; v = Vector((c[0] + x, c[1] + y, c[2] + (f(x, y) if f else 0)))
            if wrinkle: v += Vector((cs, sn, 0)) * wrinkle * noise.noise(Vector((v.x * 3, v.y * 3, v.z * 7)))
            r.append(bm.verts.new(v))
        V.append(r)
    for A, B in zip(V, V[1:]): [bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])) for i in range(n)]
    if cap: bm.faces.new(V[-1]); bm.faces.new(V[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("loft"); bm.to_mesh(me); bm.free(); o = add("loft", me, m, root); s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
    if thick: t = o.modifiers.new("t", "SOLIDIFY"); t.thickness = thick; t.offset = 1
    return o


def body(m, k=.90):
    """torso + arms melted into one piece"""
    sl = lambda q: (lambda x, y: -q * abs(x) ** 1.5); O = [loft([((0, .05, -1.75), .62, .36, None), ((0, .05, -1.1), .64, .38, None), ((0, .05, -.5), .68, .38, None), ((0, .06, -.2), .68, .35, None), ((0, .07, -.03), .62, .30, sl(.20)), ((0, .08, .08), .46, .25, sl(.25)), ((0, .08, .16), .32, .22, sl(.2)), ((0, .07, .22), .25, .21, None)], m, 96, cap=True, power=2.3)]
    for s in (-1, 1): O.append(loft([((s * .50, .08, .015), .02, .02, None), ((s * .53, .08, .005), .13, .15, lambda x, y: -.05), ((s * .62, .08, -.06), .19, .21, None), ((s * .70, .08, -.22), .20, .23, None), ((s * .76, .08, -.6), .175, .21, None), ((s * .82, .05, -1.1), .16, .19, None), ((s * .84, .0, -1.75), .15, .17, None)], m, 48, cap=True))
    bpy.ops.object.select_all(action="DESELECT")
    for o in O: o.select_set(True); bpy.context.view_layer.objects.active = o
    for o in O: bpy.context.view_layer.objects.active = o; [bpy.ops.object.modifier_apply(modifier=x.name) for x in list(o.modifiers)]
    bpy.context.view_layer.objects.active = O[0]; bpy.ops.object.join(); o = O[0]; o.name = "bodymesh"; q = o.modifiers.new("r", "REMESH"); q.mode = "VOXEL"; q.voxel_size = .022; q.use_smooth_shade = True; q = o.modifiers.new("s", "SMOOTH"); q.iterations = 16; q.factor = .6; q.use_y = q.use_x = q.use_z = True
    tx = bpy.data.textures.new("fold", "CLOUDS"); tx.noise_scale = .34; tx.noise_depth = 1; q = o.modifiers.new("d", "DISPLACE"); q.texture = tx; q.strength = .075; q.mid_level = .5; o.scale = (k, 1, 1); return o


if a.who == "thief":
    blk = cloth("mask", (.012, .012, .014), .92, 700, .15); hood = cloth("hood", (.020, .021, .026), .9, 500, .55); q = head.modifiers.new("ss", "SUBSURF"); q.levels = q.render_levels = 2; me = bpy.data.meshes.new_from_object(head.evaluated_get(bpy.context.evaluated_depsgraph_get())); bm = bmesh.new(); bm.from_mesh(me)
    out = [f for f in bm.faces if (lambda c: c.y < -.05 and abs(c.x) < .225 and ((c.x / .225) ** 4 + ((c.z - ez - .006) / .058) ** 4) < 1)(f.calc_center_median())]; bmesh.ops.delete(bm, geom=out, context="FACES"); bm.to_mesh(me); bm.free(); me.materials.clear(); k = add("mask", me, blk, root)
    w = k.modifiers.new("sm", "SMOOTH"); w.iterations = 12; w.factor = .6; q = k.modifiers.new("t", "SOLIDIFY"); q.thickness = .026; q.offset = 1; body(hood)
    bm = bmesh.new(); n, r = 96, 60; G = [[None] * (n + 1) for _ in range(r + 1)]
    for i in range(r + 1):
        th = math.pi * i / r * .83
        for j in range(n + 1): ph = 2 * math.pi * j / n; v = Vector((.365 * math.sin(th) * math.cos(ph), .43 * math.sin(th) * math.sin(ph) + .06, .60 + .475 * math.cos(th))); v += (v - Vector((0, .06, .6))).normalized() * .035 * noise.noise(v * 3.2); v.y += .10 * max(0, v.z - .85) ; G[i][j] = v
    vs = [[bm.verts.new(v) for v in row[:-1]] for row in G]
    for i in range(r):
        for j in range(n):
            c = (G[i][j] + G[i + 1][j + 1]) / 2
            if c.y < 0 and (c.x / .262) ** 2 + ((c.z - .56) / .40) ** 2 < 1: continue
            bm.faces.new((vs[i][j], vs[i][(j + 1) % n], vs[i + 1][(j + 1) % n], vs[i + 1][j]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m_ = bpy.data.meshes.new("hood"); bm.to_mesh(m_); bm.free(); h = add("hood", m_, hood, root); s = h.modifiers.new("sm", "SMOOTH"); s.iterations = 14; s.factor = .7; t = h.modifiers.new("t", "SOLIDIFY"); t.thickness = .035; t.offset = 1; u = h.modifiers.new("s", "SUBSURF"); u.levels = u.render_levels = 1
    loft([((0, .05, .06), .40, .30, None), ((0, .04, .14), .37, .31, None), ((0, .04, .22), .32, .31, None), ((0, .05, .28), .28, .28, None)], hood, 72, thick=.03, wrinkle=.03)
    area((-1.6, -2.4, 1.6), (0, 0, .5), .8, .8, 60, (.75, .86, 1)); area((2.0, .9, 1.3), (0, 0, .4), .3, 1.8, 130, (1, .04, .03)); area((-2.0, 1.0, 1.2), (0, 0, .4), .3, 1.8, 110, (.05, .20, 1)); area((0, -2.6, .7), (0, 0, ez), 1.2, .16, 16, (1, .95, .9))
else:
    kh = cloth("khaki", (.42, .285, .135), .8, 460, .45); band = mat("bd", (.012, .018, .06), .6, sheen=.4); blk = mat("vis", (.006, .006, .008), .10, coat=1); gold = mat("go", (.92, .62, .24), .24, 1.0); hair = mat("hair", (.010, .008, .007), .55, bump=.8, bscale=220); red = mat("red", (.40, .01, .012), .6)
    body(kh); loft([((0, .06, .14), .27, .25, None), ((0, .05, .24), .235, .23, lambda x, y: .05 * y), ((0, .045, .315), .222, .222, lambda x, y: .10 * y), ((0, .045, .322), .232, .232, lambda x, y: .10 * y), ((0, .05, .25), .262, .262, lambda x, y: .06 * y), ((0, .055, .165), .30, .29, lambda x, y: .02 * y)], kh, 96, thick=.012)
    me = head.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (lambda c: not (c.z > .52 + .20 * max(0, -c.y / .2) and c.y > -.12 and not (abs(c.x) > .215 and c.z < .74 and c.y < .12)))(f.calc_center_median())], context="FACES"); bm.to_mesh(me); bm.free(); me.materials.clear(); h = add("hair", me, hair, root); q = h.modifiers.new("t", "SOLIDIFY"); q.thickness = .014; q.offset = 1
    til = lambda x, y: -.16 * y; z0 = .815; c = lambda z, y=.03: (0, y, z)
    loft([(c(z0), .262, .325, til), (c(z0 + .085), .268, .332, til)], band, 96, thick=.012); loft([(c(z0 + .012), .277, .341, til), (c(z0 + .022), .277, .341, til)], red, 96, thick=.004)
    loft([(c(z0 + .08), .268, .332, til), (c(z0 + .115, .02), .305, .365, til), (c(z0 + .150, .01), .345, .405, til), (c(z0 + .168, .01), .350, .412, til), (c(z0 + .182, .01), .335, .395, til), (c(z0 + .205, .01), .24, .29, til), (c(z0 + .222, .01), .02, .02, til)], kh, 96, cap=True, wrinkle=.006); tube([(.352 * math.cos(t), .01 + .414 * math.sin(t), z0 + .167 - .16 * (.414 * math.sin(t))) for t in [2 * math.pi * i / 48 for i in range(48)]], .008, kh, root, True)
    for s in (-1, 1):
        box((.34, .15, .022), (s * .45, .08, .062), kh, .010, (0, D(s * 20), 0), root); [lathe([(.0, .012), (.02, .008), (.034, 0)], gold, 5, root, (s * (.37 + .085 * i), .08, .108 - .031 * i), (0, D(s * 20), 0)) for i in range(3)]; box((.03, .15, .026), (s * .57, .08, .020), red, .006, (0, D(s * 20), 0), root)
    f = bpy.data.curves.new("t", "FONT"); f.body = "POLICE"; f.align_x = "CENTER"; f.align_y = "CENTER"; f.size = .25; f.extrude = .0; f.resolution_u = 6; import glob; f.font = bpy.data.fonts.load(os.environ["PFONT"]); o = bpy.data.objects.new("t", f); K.col.objects.link(o); o.location = (0, 1.2, -.22); o.rotation_euler = (D(90), 0, D(180)); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target="MESH"); o = bpy.context.object; r_ = o.modifiers.new("r", "REMESH") if 0 else None
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.subdivide(number_cuts=4); bpy.ops.object.mode_set(mode="OBJECT"); o.data.materials.clear(); o.data.materials.append(mat("wt", (.86, .86, .84), .55)); w = o.modifiers.new("w", "SHRINKWRAP"); w.target = [x for x in root.children if x.name.startswith("bodymesh")][0]; w.wrap_method = "PROJECT"; w.use_project_z = True; w.use_negative_direction = True; w.use_positive_direction = True; w.offset = .006; o.parent = root; o.matrix_parent_inverse.identity()
    area((-1.4, 2.6, 2.6), (0, 0, .3), 1.0, 1.0, 95, (1, .93, .85)); area((2.3, -1.0, 1.4), (0, 0, .4), .4, 2.0, 170, (.10, .50, 1)); area((-2.2, -.9, 1.3), (0, 0, .4), .3, 2.0, 120, (1, .06, .04)); area((0, -2.6, .9), (0, 0, .4), 2, 1, 40, (.35, .65, 1))
root.rotation_euler = (0, 0, D(a.yaw)); world((.10, .14, .24), .25)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("c")); K.col.objects.link(cam); sc.camera = cam; C = cam.data; C.lens = 85; tg = Vector((0, 0, .28 if a.who == "thief" else .18)); p = Vector((0, -5.6 if a.who == "thief" else 6.6, .55)); cam.location = p; cam.rotation_euler = (tg - p).to_track_quat("-Z", "Y").to_euler()
if a.who == "police":                                         # seen from behind: camera on the +y side
    pass
setup(False, a.pct, a.spp, .25); sc.render.resolution_x = sc.render.resolution_y = 1600; sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = os.path.abspath(a.out); bpy.ops.render.render(write_still=True)
