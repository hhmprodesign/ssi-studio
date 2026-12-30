"""Great Nicobar in real 3D (Blender / Cycles): Copernicus heights, Sentinel-2 colours, open sea, clouds. 1 unit = 100 m, x east, y north, heights x EXAG.
Island data: assets/isl (island.py prep, contains modified Copernicus data). Sky: Poly Haven (CC0) through studio/realkit.py (GitHub runners only).
usage: blender_island.py --shot open|south --aspect 9:16|16:9 --len N --frames 0,40 | --part k/n [--pct 60 --samples 32 --out DIR --plain --det 2]"""
import os, sys, math, json, argparse, time
import numpy as np, cv2, bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import realkit as RK
ap = argparse.ArgumentParser(); [ap.add_argument("--" + k, default=v, type=t) for k, v, t in (("shot", "open", str), ("aspect", "9:16", str), ("frames", "", str), ("part", "", str), ("len", 420, int), ("pct", 60, int), ("samples", 32, int), ("det", 2, int), ("out", "/tmp/island", str))]; ap.add_argument("--plain", action="store_true"); ap.add_argument("--noclouds", action="store_true"); A = ap.parse_args()
LEN, TALL = A.len, A.aspect == "9:16"; D = os.path.join(HERE, "assets", "isl"); M = json.load(open(D + "/meta.json")); EXAG = 2.3
lerp = lambda a, b, q: a + (b - a) * q
ez = lambda q: q * q * (3 - 2 * q)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
W, H, R = M["W"], M["H"], M["res"] / 100.0                    # grid size, metres → units
SX, SY = W * R, H * R                                           # picture size in units, centre = origin
XY = lambda px, py: ((px / W - .5) * SX, (.5 - py / H) * SY)


def link(N, t, **kw): n = N.new(t); [setattr(n, k, v) for k, v in kw.items()]; return n


def LINEAR(idb):
    act = idb.animation_data.action; curves = getattr(act, "fcurves", None)
    if curves is None: curves = [c for l in act.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
    for c in curves:
        for k in c.keyframe_points: k.interpolation = "LINEAR"


HAZE = (.54, .70, .87)
def haze(m, d0=250, d1=3200, top=.75, pw=.9):
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; cd = N.new("ShaderNodeCameraData"); mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = d0; mr.inputs["From Max"].default_value = d1; L.new(cd.outputs["View Distance"], mr.inputs[0]); p = link(N, "ShaderNodeMath", operation="POWER"); L.new(mr.outputs[0], p.inputs[0]); p.inputs[1].default_value = pw; a = link(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(p.outputs[0], a.inputs[0]); a.inputs[1].default_value = top; lp = N.new("ShaderNodeLightPath"); b = link(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(a.outputs[0], b.inputs[0]); L.new(lp.outputs["Is Camera Ray"], b.inputs[1]); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (*HAZE, 1); e.inputs[1].default_value = .85; x = N.new("ShaderNodeMixShader"); L.new(b.outputs[0], x.inputs[0]); L.new(s, x.inputs[1]); L.new(e.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])


def img(N, name, color=True, ext="EXTEND"):
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(D + "/" + name, check_existing=True); t.extension = ext; t.interpolation = "Cubic"
    if not color: t.image.colorspace_settings.name = "Non-Color"
    return t


def uvnode(N, L):
    """picture coordinates from the world position"""
    g = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / SX, 1 / SY, 1); mp.inputs["Location"].default_value = (.5, .5, 0); L.new(g.outputs["Position"], mp.inputs[0]); return g, mp.outputs[0]


def land():
    k = A.det; h = cv2.imread(D + "/dem16.png", -1).astype(np.float32) / 50; mk = cv2.imread(D + "/land.png", 0).astype(np.float32) / 255; h = cv2.GaussianBlur(h, (0, 0), .8) + np.random.RandomState(2).rand(*h.shape).astype(np.float32) * 0
    can = cv2.GaussianBlur(np.random.RandomState(1).rand(*h.shape).astype(np.float32), (0, 0), 1.1); can = (can - can.mean()) / can.std(); h = h + 2.2 * can                     # tree tops
    h = np.where(mk > .5, np.maximum(h, 1.0), -14.0); h = h[::k, ::k]; m2 = cv2.dilate((mk > .5).astype(np.uint8), np.ones((2 * k + 3,) * 2, np.uint8))[::k, ::k] > 0; n, w = h.shape; yy, xx = np.mgrid[0:n, 0:w]; X, Y = XY(xx * k + .5, yy * k + .5); Z = h * EXAG / 100
    f = m2[:-1, :-1] | m2[1:, 1:] | m2[1:, :-1] | m2[:-1, 1:]; i = np.arange(n * w).reshape(n, w); q = np.stack([i[1:, :-1][f], i[1:, 1:][f], i[:-1, 1:][f], i[:-1, :-1][f]], -1); used = np.unique(q); mp = np.zeros(n * w, np.int64); mp[used] = np.arange(len(used)); q = mp[q]; co = np.stack([X, Y, Z], -1).reshape(-1, 3)[used].astype(np.float32)
    me = bpy.data.meshes.new("land"); me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel()); me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32)); me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool)); o = bpy.data.objects.new("land", me); S.collection.objects.link(o); print("land", len(co), flush=True)
    m = bpy.data.materials.new("land"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = N["Principled BSDF"]; B.inputs["Roughness"].default_value = .9; B.inputs["Specular IOR Level"].default_value = .15; g, uv = uvnode(N, L); t = img(N, "col.jpg"); L.new(uv, t.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 5.0; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = .7; L.new(g.outputs["Position"], nz.inputs["Vector"]); r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7; r.inputs["To Min"].default_value = .62; r.inputs["To Max"].default_value = 1.35; L.new(nz.outputs[0], r.inputs[0]); mu = link(N, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); mu.inputs[0].default_value = 1; L.new(t.outputs[0], mu.inputs[6]); cb = N.new("ShaderNodeCombineColor"); [L.new(r.outputs[0], cb.inputs[j]) for j in range(3)]; L.new(cb.outputs[0], mu.inputs[7]); L.new(mu.outputs[2], B.inputs["Base Color"])
    v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 7.0; L.new(g.outputs["Position"], v.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.invert = True; bp.inputs["Strength"].default_value = .8; bp.inputs["Distance"].default_value = .10; L.new(v.outputs["Distance"], bp.inputs["Height"]); L.new(bp.outputs[0], B.inputs["Normal"]); me.materials.append(m); haze(m); return o


def sea():
    me = bpy.data.meshes.new("sea"); e = 9000; me.from_pydata([(-e, -e, 0), (e, -e, 0), (e, e, 0), (-e, e, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("sea", me); S.collection.objects.link(o); m = bpy.data.materials.new("sea"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = N["Principled BSDF"]; B.inputs["IOR"].default_value = 1.33; g, uv = uvnode(N, L)
    c, a = img(N, "sea.jpg"), img(N, "shore.png", False, "CLIP"); L.new(uv, c.inputs[0]); L.new(uv, a.inputs[0])
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = .006; big.inputs["Detail"].default_value = 5; L.new(g.outputs["Position"], big.inputs["Vector"]); rp = N.new("ShaderNodeValToRGB"); E = rp.color_ramp.elements; E[0].position = .35; E[0].color = (.0035, .021, .060, 1); E[1].position = .68; E[1].color = (.006, .040, .092, 1); L.new(big.outputs[0], rp.inputs[0])
    x = link(N, "ShaderNodeMix", data_type="RGBA"); L.new(a.outputs[0], x.inputs[0]); L.new(rp.outputs[0], x.inputs[6]); L.new(c.outputs[0], x.inputs[7]); L.new(x.outputs[2], B.inputs["Base Color"]); ro = N.new("ShaderNodeMapRange"); ro.inputs["To Min"].default_value = .20; ro.inputs["To Max"].default_value = .45; L.new(a.outputs[0], ro.inputs[0]); L.new(ro.outputs[0], B.inputs["Roughness"])
    h = None                                                    # swell + chop, moving
    for sc, st, sp, sq in ((.16, 1.0, .35, .35), (.75, .55, .9, .45), (3.2, .28, 1.8, .6)):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, sq, 1); mp.inputs["Rotation"].default_value = (0, 0, .6 + sc * .05); L.new(g.outputs["Position"], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = 4; L.new(mp.outputs[0], n.inputs["Vector"]); w = n.inputs["W"]; w.default_value = 0; w.keyframe_insert("default_value", frame=0); w.default_value = sp * LEN / 30 * .35; w.keyframe_insert("default_value", frame=LEN)
        u = link(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(n.outputs[0], u.inputs[0]); u.inputs[1].default_value = st
        if h: ad = link(N, "ShaderNodeMath", operation="ADD"); L.new(h, ad.inputs[0]); L.new(u.outputs[0], ad.inputs[1]); h = ad.outputs[0]
        else: h = u.outputs[0]
    LINEAR(m.node_tree); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .30; bp.inputs["Distance"].default_value = .22; L.new(h, bp.inputs["Height"]); L.new(bp.outputs[0], B.inputs["Normal"]); me.materials.append(m); haze(m, 300, 6000, .92, .7)


def clouds(z0=13.0, z1=24.0, cover=.60):
    """trade-wind cumulus: one flat volume box; density from noise, flat bottoms, puffy tops"""
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (2400, 2400, z1 - z0); o.location = (0, 300, (z0 + z1) / 2); m = bpy.data.materials.new("cloud"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.remove(N["Principled BSDF"]); out = N["Material Output"]; g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], sp.inputs[0])
    def no(scale, det, rough, off, zs=1.0):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = off; mp.inputs["Scale"].default_value = (1, 1, zs); L.new(g.outputs["Position"], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rough; L.new(mp.outputs[0], n.inputs["Vector"]); return n.outputs[0]
    def ma(op, a, b, c=False):
        x = link(N, "ShaderNodeMath", operation=op, use_clamp=c)
        for i, v in enumerate((a, b)): L.new(v, x.inputs[i]) if hasattr(v, "links") else setattr(x.inputs[i], "default_value", v)
        return x.outputs[0]
    f = ma("ADD", ma("MULTIPLY", no(.012, 2, .5, (31, 7, 0), .2), .45), ma("MULTIPLY", no(.055, 7, .62, (3, 11, 5), 1.0), .55)); t = ma("DIVIDE", ma("SUBTRACT", sp.outputs[2], z0), z1 - z0); f = ma("SUBTRACT", f, ma("MULTIPLY", t, .16)); d = ma("MULTIPLY", ma("SUBTRACT", f, cover - .08), 9.0, True); d = ma("MULTIPLY", d, ma("MULTIPLY", t, 9.0, True))
    uv = N.new("ShaderNodeMapping"); uv.inputs["Scale"].default_value = (1 / SX, 1 / SY, 0); uv.inputs["Location"].default_value = (.5, .5, 0); L.new(g.outputs["Position"], uv.inputs[0]); near = img(N, "near.png", False, "CLIP"); L.new(uv.outputs[0], near.inputs[0]); d = ma("MULTIPLY", d, ma("SUBTRACT", 1.0, ma("MULTIPLY", near.outputs[0], ma("SUBTRACT", 1.0, ma("MULTIPLY", ma("SUBTRACT", f, cover + .015), 14.0, True)))))
    em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (.92, .96, 1, 1); L.new(ma("MULTIPLY", d, .035), em.inputs[1]); ads = N.new("ShaderNodeAddShader")
    v = N.new("ShaderNodeVolumeScatter"); v.inputs["Color"].default_value = (.98, .985, 1, 1); v.inputs["Anisotropy"].default_value = .35; L.new(ma("MULTIPLY", d, .55), v.inputs["Density"]); L.new(v.outputs[0], ads.inputs[0]); L.new(em.outputs[0], ads.inputs[1]); L.new(ads.outputs[0], out.inputs["Volume"]); o.data.materials.append(m); S.cycles.volume_step_rate = float(os.environ.get("IS_STEP", "1")); S.cycles.volume_max_steps = int(os.environ.get("IS_MAX", "160")); m.cycles.volume_step_rate = float(os.environ.get("IS_STEP", "1")) if hasattr(m, "cycles") and hasattr(m.cycles, "volume_step_rate") else 1


SUN = Vector((-.55, -.30, .62)); land(); sea()
if not A.noclouds: clouds(cover=float(os.environ.get("IS_COVER", ".60")))
if A.plain:
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.45, .65, .95, 1); sl = bpy.data.lights.new("s", "SUN"); sl.energy = 4; sl.angle = .01; so = bpy.data.objects.new("s", sl); S.collection.objects.link(so); so.rotation_euler = (-SUN).to_track_quat("-Z", "Y").to_euler()
else: RK.HDRI = os.environ.get("IS_SKY", "kloofendal_48d_partly_cloudy_puresky"); so = RK.hdri_world(.9, math.radians(float(os.environ.get("IS_ROT", "0"))), tuple(SUN), 5.4); so.data.color = (1, .94, .84)
wt = S.world.node_tree; WN, WL = wt.nodes, wt.links; wo = next(n for n in WN if n.type == "OUTPUT_WORLD"); old = wo.inputs[0].links[0].from_socket; tc = WN.new("ShaderNodeTexCoord"); sx = WN.new("ShaderNodeSeparateXYZ"); WL.new(tc.outputs["Generated"], sx.inputs[0]); cr = WN.new("ShaderNodeValToRGB"); E = cr.color_ramp.elements; E[0].position = 0; E[0].color = (.56, .71, .87, 1); E[1].position = .35; E[1].color = (.07, .22, .56, 1); WL.new(sx.outputs[2], cr.inputs[0]); bg = WN.new("ShaderNodeBackground"); bg.inputs[1].default_value = .9; WL.new(cr.outputs[0], bg.inputs[0]); lp = WN.new("ShaderNodeLightPath"); mx = WN.new("ShaderNodeMixShader"); WL.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); WL.new(old, mx.inputs[1]); WL.new(bg.outputs[0], mx.inputs[2]); WL.new(mx.outputs[0], wo.inputs[0])
cam = bpy.data.cameras.new("c"); C = bpy.data.objects.new("c", cam); S.collection.objects.link(C); S.camera = C; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24; cam.lens = 26 if TALL else 25; cam.clip_start = .5; cam.clip_end = 12000
TIP = Vector((*XY(*M["tip"]), 0)); MID = Vector((*XY(*M["mid"]), 0))


def pose(f):
    q = f / max(LEN - 1, 1)
    if A.shot == "open":                                        # fast and low over the cloud tops, then up: the whole island; slow drift round it
        k = min(1, max(0, f) / 88.0); k = 1 - (1 - k) ** 2.2; q = f / 420.0; an = math.radians(-101 + 26 * q); D1, Z1 = (560, 300) if TALL else (455, 290); d = lerp(D1 + 480, D1, k) - (95 if TALL else 30) * q; z = lerp(40, Z1, k ** 1.25) - 60 * q; t = MID + Vector((0, lerp(60, -22 if TALL else -34, k), lerp(20, 0, k))); return t + Vector((math.cos(an) * d, math.sin(an) * d, z)), t
    an = math.radians(lerp(-150, -95, q)); d = lerp(120, 62, ez(q)); return TIP + Vector((math.cos(an) * d, math.sin(an) * d, lerp(46, 24, q))), TIP + Vector((4, lerp(26, 12, q), 0))


S.render.engine = "CYCLES"; Y = S.cycles; Y.samples = A.samples; Y.use_denoising = True; Y.max_bounces = 6; Y.volume_bounces = 5; Y.use_adaptive_sampling = True; Y.adaptive_threshold = .04; S.render.use_persistent_data = True
S.render.resolution_x, S.render.resolution_y = (1080, 1920) if TALL else (1920, 1080); S.render.resolution_percentage = A.pct; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = float(os.environ.get("IS_EXP", "0.3")); S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 96
F = [int(x) for x in A.frames.split(",")] if A.frames else list(range(LEN))[int(A.part.split("/")[0])::int(A.part.split("/")[1])]
os.makedirs(A.out, exist_ok=True); C.rotation_mode = "QUATERNION"; pq = None
for f in range(-1, LEN + 1):
    a, b = pose(f); q = (b - a).to_track_quat("-Z", "Y")
    if pq: q.make_compatible(pq)
    pq = q; C.location = a; C.rotation_quaternion = q; C.keyframe_insert("location", frame=f); C.keyframe_insert("rotation_quaternion", frame=f)
LINEAR(C); S.render.use_motion_blur = True; S.render.motion_blur_shutter = .4
for f in F: t0 = time.time(); S.frame_set(f); S.render.filepath = os.path.join(A.out, "f%04d.jpg" % f); bpy.ops.render.render(write_still=True); print("frame", f, round(time.time() - t0), "s", flush=True)
