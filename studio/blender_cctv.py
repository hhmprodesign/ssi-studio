"""Realistic CCTV camera at night that swings round to look at the viewer; the shot ends inside its lens. Cycles, all modelled here.
python blender_cctv.py OUT_DIR --aspect 9x16|16x9 [--k 0/10] [--pct 100] [--spp 96] [--frames 0,10]   (41 frames, 30 fps) → f0000.jpg + lens.json (screen circle of the lens)"""
import argparse, json, math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--aspect", default="9x16"); ap.add_argument("--k", default="0/1"); ap.add_argument("--pct", type=int, default=100); ap.add_argument("--spp", type=int, default=96); ap.add_argument("--frames"); ap.add_argument("--still", help="yaw,pitch: only the camera, turned that way, on a transparent background → OUT/still.png"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); NF = 41; TALL = a.aspect == "9x16"
random.seed(4); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection


# ── materials ──
def mat(name, base=(.8, .8, .8), rough=.4, metal=0.0, emit=None, power=0, coat=0.0, trans=0.0, film=0, dirt=0.0, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; I = b.inputs; I["Base Color"].default_value = (*base, 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal; I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .03; I["Transmission Weight"].default_value = trans
    if emit: I["Emission Color"].default_value = (*emit, 1); I["Emission Strength"].default_value = power
    if film: I["Thin Film Thickness"].default_value = film; I["Thin Film IOR"].default_value = 1.8
    if dirt or bump:
        t = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 5; n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .7; nt.links.new(t.outputs["Object"], n.inputs["Vector"])
        if dirt:
            r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .40; r.color_ramp.elements[1].position = .62; k = 1 - dirt; r.color_ramp.elements[0].color = (base[0] * k, base[1] * k * .97, base[2] * k * .92, 1); r.color_ramp.elements[1].color = (*base, 1); nt.links.new(n.outputs["Fac"], r.inputs["Fac"]); nt.links.new(r.outputs["Color"], I["Base Color"])
            q = nt.nodes.new("ShaderNodeMapRange"); q.inputs["To Min"].default_value = rough + .22; q.inputs["To Max"].default_value = rough - .06; nt.links.new(n.outputs["Fac"], q.inputs["Value"]); nt.links.new(q.outputs["Result"], I["Roughness"])
        if bump:
            n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 160; nt.links.new(t.outputs["Object"], n2.inputs["Vector"]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .002; nt.links.new(n2.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], I["Normal"])
    return m


WHITE = mat("paint", (.72, .74, .76), .30, dirt=.30, bump=.12, coat=.25); BLACK = mat("black", (.012, .012, .014), .32, coat=.3); RUB = mat("rubber", (.02, .02, .022), .6, bump=.2); STEEL = mat("steel", (.55, .56, .58), .28, 1.0, dirt=.35); GREY = mat("grey", (.10, .11, .12), .42, dirt=.3, bump=.15)
RING = mat("ring", (.03, .03, .034), .22, .9); GLASS = mat("coat", (.004, .003, .010), .015, 0, coat=1.0, film=430); GLASS2 = mat("coat2", (.008, .002, .016), .02, 0, coat=1.0, film=290); LEDM = mat("ir", (.25, .02, .02), .15, emit=(1, .035, .02), power=3.2); LEDB = mat("irbase", (.06, .06, .07), .2, .8); TALLY = mat("tally", emit=(1, .02, .01), power=60); DROP = mat("drop", (1, 1, 1), .02, trans=1.0)

rig = bpy.data.objects.new("rig", None); col.objects.link(rig)


def obj(name, me, m, parent=rig, smooth=True, bevel=0.0):
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent; me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    if bevel: b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 4; b.limit_method = "ANGLE"; b.angle_limit = math.radians(35); o.modifiers.new("w", "WEIGHTED_NORMAL")
    return o


def lathe(name, prof, m, n=128, parent=rig, loc=(0, 0, 0), a0=0, a1=2 * math.pi, axis="y"):
    """profile [(radius, y)] turned round the y axis"""
    bm = bmesh.new(); full = abs(a1 - a0 - 2 * math.pi) < 1e-6; N = n if full else n + 1; R = [[bm.verts.new((r * math.sin(a0 + (a1 - a0) * i / n), y, r * math.cos(a0 + (a1 - a0) * i / n))) for r, y in prof] for i in range(N)]
    for i in range(n):
        A, B = R[i], R[(i + 1) % N]
        for j in range(len(prof) - 1): bm.faces.new((A[j], A[j + 1], B[j + 1], B[j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = obj(name, me, m, parent); o.location = loc; return o


def rnd(prof, r=.012, k=4):
    """round every corner of a profile"""
    P = [Vector(p) for p in prof]; o = [tuple(P[0])]
    for a_, b_, c_ in zip(P, P[1:], P[2:]):
        u, v = (a_ - b_), (c_ - b_); d = min(r, u.length * .45, v.length * .45); p, q = b_ + u.normalized() * d, b_ + v.normalized() * d
        for i in range(k + 1): t = i / k; o.append(tuple(p * (1 - t) ** 2 + b_ * 2 * t * (1 - t) + q * t * t))
    return o + [tuple(P[-1])]


# ── the camera (looks along −y) ──
lathe("body", rnd([(.0, .56), (.17, .56), (.215, .50), (.23, .46), (.23, .20), (.222, .195), (.222, .175), (.23, .17), (.23, -.44), (.222, -.445), (.222, -.46), (.236, -.465), (.236, -.55), (.205, -.55), (.205, -.50)], .010), WHITE)
lathe("face", rnd([(.206, -.50), (.200, -.518), (.112, -.518), (.112, -.500), (.0, -.500)], .006), BLACK)
lathe("barrel", rnd([(.108, -.50), (.108, -.548), (.096, -.552), (.092, -.535), (.088, -.535), (.084, -.520), (.080, -.520), (.075, -.500), (.070, -.500), (.064, -.470), (.058, -.470), (.050, -.43), (.0, -.43)], .003), RING)
for rr, y, bulge, m in ((.090, -.533, .016, GLASS), (.058, -.468, .012, GLASS2)):
    lathe("glass", [(rr * math.sin(i / 16 * math.pi / 2), y - bulge * math.cos(i / 16 * math.pi / 2)) for i in range(17)], m)
for i in range(18):                                               # infra-red LEDs round the lens
    t = 2 * math.pi * i / 18; p = (.157 * math.sin(t), -.519, .157 * math.cos(t)); lathe("ledb", rnd([(.0185, 0), (.0185, -.006), (.014, -.006), (.012, 0)], .001), LEDB, 28, loc=p); lathe("led", [(.0118 * math.sin(j / 8 * math.pi / 2), -.004 * math.cos(j / 8 * math.pi / 2) - .001) for j in range(9)], LEDM, 24, loc=p)
lathe("tally", [(.0075 * math.sin(j / 6 * math.pi / 2), -.004 * math.cos(j / 6 * math.pi / 2)) for j in range(7)], TALLY, 20, loc=(.0, -.552, -.2205))
hood = lathe("hood", [(.268, .40), (.268, -.72)], WHITE, 96, a0=math.radians(-112), a1=math.radians(112)); s = hood.modifiers.new("s", "SOLIDIFY"); s.thickness = .012; b = hood.modifiers.new("b", "BEVEL"); b.width = .005; b.segments = 3
for y in (.30, -.30):
    for t in (-70, 70): x = math.radians(t); o = lathe("screw", rnd([(.0, -.012), (.016, -.012), (.019, -.004), (.019, 0)], .002), STEEL, 24, loc=(.272 * math.sin(x), y, .272 * math.cos(x))); o.rotation_euler = (math.radians(90) , 0, 0); o.rotation_euler = Vector((0, -1, 0)).rotation_difference(Vector((math.sin(x), 0, math.cos(x)))).to_euler()
# bracket + pole (do not turn)
fix = bpy.data.objects.new("fix", None); col.objects.link(fix)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.085, location=(0, .12, -.31)); j = bpy.context.object; j.data.materials.append(GREY); [setattr(p, "use_smooth", True) for p in j.data.polygons]
lathe("neck", rnd([(.0, 0), (.055, 0), (.055, -.10), (.07, -.10), (.07, -.13), (.0, -.13)], .006), GREY, 48, loc=(0, .12, -.20)).rotation_euler = (math.radians(-90), 0, 0)


def tube(name, pts, r, m):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 10; s = c.splines.new("NURBS"); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4; s.resolution_u = 24
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new(name, c); col.objects.link(o); c.materials.append(m); return o


tube("arm", [(0, .12, -.32), (0, .16, -.52), (.10, .35, -.70), (.38, .72, -.72), (.72, 1.0, -.72)], .05, GREY); tube("cable", [(0, .56, 0), (.02, .80, -.02), (.12, .95, -.35), (.22, .80, -.72), (.48, .98, -.92), (.70, 1.05, -.70)], .018, RUB); tube("cable2", [(.03, .55, .03), (.10, .86, .05), (.22, 1.0, -.30), (.30, .82, -.70), (.55, 1.0, -.96), (.72, 1.05, -.74)], .012, RUB)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.15, depth=9, location=(.86, 1.12, 0)); pole = bpy.context.object; pole.data.materials.append(STEEL); [setattr(p, "use_smooth", True) for p in pole.data.polygons]
for z in (-.62, -.84): bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.166, depth=.055, location=(.86, 1.12, z)); o = bpy.context.object; o.data.materials.append(GREY); [setattr(p, "use_smooth", True) for p in o.data.polygons]; b = o.modifiers.new("b", "BEVEL"); b.width = .008; b.segments = 3
# rain drops on the hood
base = bpy.data.meshes.new("dr"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); bm.to_mesh(base); bm.free(); base.materials.append(DROP); [setattr(p, "use_smooth", True) for p in base.polygons]
for i in range(0):          # no drops: they looked like dirt
    t = math.radians(random.uniform(-108, 108)); y = random.uniform(-.71, .38); r = .0035 + .0085 * random.random() ** 3; n = Vector((math.sin(t), 0, math.cos(t))); o = bpy.data.objects.new("d", base); col.objects.link(o); o.parent = rig; o.location = n * .2745 + Vector((0, y, 0)); o.rotation_euler = n.to_track_quat("Z", "Y").to_euler(); o.scale = (r, r * random.uniform(1, 1.5), r * .55)

# ── night city, far out of focus ──
W_ = bpy.data.worlds.new("w"); sc.world = W_; W_.use_nodes = True; W_.node_tree.nodes["Background"].inputs[0].default_value = (.010, .020, .050, 1); W_.node_tree.nodes["Background"].inputs[1].default_value = 1
cols = [((1, .52, .16), 5), ((1, .70, .35), 4), ((.25, .60, 1), 5), ((1, .10, .06), 5), ((.20, 1, .70), 2), ((1, .9, .8), 3)]; ems = [mat("e%d" % i, (0, 0, 0), emit=c, power=26) for i, (c, _) in enumerate(cols)]; sph = []
for m in ems: me = base.copy(); me.materials.clear(); me.materials.append(m); sph.append(me)
for i in range(230):
    y = random.uniform(7, 20); o = bpy.data.objects.new("bk", random.choices(sph, [w for _, w in cols])[0]); col.objects.link(o); o.location = (random.uniform(-.62, .62) * y, y, random.uniform(-.75, .12) * y * (.9 if TALL else .55)); s = random.uniform(.018, .055) * (y / 12); o.scale = (s, s, s)
win = bpy.data.materials.new("win"); win.use_nodes = True; nt = win.node_tree; P = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 3.2; br.inputs["Mortar Size"].default_value = .035; br.inputs["Color1"].default_value = (1, .62, .26, 1); br.inputs["Color2"].default_value = (.01, .012, .02, 1); br.inputs["Mortar"].default_value = (0, 0, 0, 1); br.inputs["Bias"].default_value = .55; br.offset = 0; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (math.radians(90), 0, 0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], P.inputs["Emission Color"]); P.inputs["Emission Strength"].default_value = 1.5; P.inputs["Base Color"].default_value = (.012, .016, .03, 1)
for i in range(16): w, h = random.uniform(1.4, 3.2), random.uniform(3, 11); bpy.ops.mesh.primitive_cube_add(size=1, location=(-15 + i * 2 + random.uniform(-.6, .6), random.uniform(15, 24), -8 + h / 2)); o = bpy.context.object; o.scale = (w, 1.5, h); o.data.materials.append(win)


def area(loc, tgt, sx, sy, power, c):
    l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = sx, sy, power, c; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); col.objects.link(o); return o


area((-1.9, -2.2, 1.9), (0, 0, 0), 1.1, 1.1, 60, (.62, .80, 1)); area((2.4, .6, 1.5), (0, 0, 0), .5, 1.6, 120, (1, .52, .20)); area((-2.0, 1.4, .5), (0, 0, 0), .3, 2.0, 90, (.25, .55, 1)); area((0, -3.4, -1.7), (0, 0, 0), 2.4, .5, 10, (.4, .6, 1)); area((1.3, -2.8, 1.2), (0, -.5, 0), .16, 1.3, 14, (1, 1, 1))

# ── movement ──
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("c")); col.objects.link(cam); sc.camera = cam; C = cam.data; C.lens = 58 if TALL else 50; C.sensor_fit = "VERTICAL" if TALL else "HORIZONTAL"; C.sensor_height = C.sensor_width = 36; C.dof.use_dof = True; C.dof.aperture_fstop = .55; C.clip_start = .01
sm = lambda x: min(max(x, 0), 1) ** 2 * (3 - 2 * min(max(x, 0), 1))
for f in range(-1, NF + 1):
    t = f / 30; q = sm((t - .10) / .52); over = math.sin(min(max((t - .62) / .30, 0), 1) * math.pi) * -2.2; rig.rotation_euler = (math.radians(-13 * (1 - q)), 0, math.radians(-50 * (1 - q) + over)); rig.keyframe_insert("rotation_euler", frame=f)
    d = 3.05 * math.exp(-1.72 * sm((t - .42) / .95) - .10 * t); u = sm(t / 1.15); start = Vector((-.05, 0, -.42)) if TALL else Vector((-.42, 0, -.30)); lens = Vector((0, -.55, 0)); aim = lens.lerp(Vector((-.10, 0, .02)), 1 - u) if TALL else lens.lerp(Vector((-.10, 0, -.08)), 1 - u); p = aim + Vector((start.x * (1 - u), -d, start.z * (1 - u))); cam.location = p; cam.rotation_euler = (aim - p).to_track_quat("-Z", "Y").to_euler(); C.dof.focus_distance = (Vector((0, -.45, 0)) - p).length
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); C.dof.keyframe_insert("focus_distance", frame=f)
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = a.spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.max_bounces = 7; cy.transmission_bounces = 5; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .45; sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if TALL else (1920, 1080); sc.render.resolution_percentage = a.pct; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .35; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 95
if a.still:
    y_, p_ = map(float, a.still.split(","))
    for o in list(bpy.data.objects):
        if o.name.startswith(("bk", "Cube")): o.hide_render = True
    for o in (rig, cam, C): o.animation_data_clear()
    pole.hide_render = True; [setattr(o, "hide_render", True) for o in bpy.data.objects if o.name.startswith("Cylinder")]
    rig.rotation_euler = (math.radians(p_), 0, math.radians(y_)); cam.location = (0, -5.2, -.9); cam.rotation_euler = (Vector((.12, 0, -.12)) - cam.location).to_track_quat("-Z", "Y").to_euler(); C.lens = 62; C.dof.use_dof = False; C.sensor_fit = "HORIZONTAL"; sc.render.use_motion_blur = False; sc.render.resolution_x = sc.render.resolution_y = 1400; sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = os.path.abspath(a.out + "/still.png"); bpy.ops.render.render(write_still=True); sys_exit = os._exit(0)
J = []
for f in range(NF):
    sc.frame_set(f); bpy.context.view_layer.update(); w = rig.matrix_world; c = world_to_camera_view(sc, cam, w @ Vector((0, -.54, 0))); e = world_to_camera_view(sc, cam, w @ Vector((0, -.54, .092))); X, Y = sc.render.resolution_x, sc.render.resolution_y; J.append([c.x * X, (1 - c.y) * Y, math.hypot((e.x - c.x) * X, (e.y - c.y) * Y)])
json.dump(J, open(f"{a.out}/lens.json", "w")); i, n = map(int, a.k.split("/")); F = [int(x) for x in a.frames.split(",")] if a.frames else range(NF)[i::n]
for f in F:
    sc.frame_set(f); sc.render.filepath = f"{a.out}/f{f:04d}.jpg"; bpy.ops.render.render(write_still=True); print("frame", f, [round(v) for v in J[f]], flush=True)
