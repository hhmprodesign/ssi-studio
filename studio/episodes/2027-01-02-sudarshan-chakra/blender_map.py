"""India in 3D from real data: heights (AWS Terrain Tiles), colours (NASA Blue Marble, public domain), India's official border (Natural Earth, India view).
India stands above its neighbours on a gold edge. 1 unit = 1 degree of longitude (Mercator). Heights are raised so that the relief can be seen.
usage: blender_map.py --shot night|odisha --aspect 9:16|16:9 --len N --frames 0,40 | --part k/n | --proj OUT.json"""
import warnings; warnings.filterwarnings("ignore")
import os, sys, math, json, argparse, time
import numpy as np, bpy, cv2
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..")); sys.path.insert(0, HERE)
import blkit as K
ap = argparse.ArgumentParser()
for k, v, t in (("shot", "night", str), ("aspect", "9:16", str), ("frames", "", str), ("part", "", str), ("proj", "", str), ("len", 245, int), ("pct", 60, int), ("samples", 32, int), ("out", "/tmp/sh_map", str)): ap.add_argument("--" + k, default=v, type=t)
A = ap.parse_args(); LEN, TALL, FPS = A.len, A.aspect == "9:16", 30; S = K.start(); D = os.path.join(HERE, "assets", "map")
merc = lambda la: math.degrees(math.log(math.tan(math.pi / 4 + math.radians(la) / 2))); XY = lambda lo, la: (lo - 80, merc(la) - merc(22)); Y22 = merc(22)
SITES = [(74.80, 34.08), (74.98, 33.92), (74.86, 32.73), (75.65, 32.27), (74.87, 31.63), (75.38, 31.38), (75.58, 31.33), (75.72, 31.43), (75.86, 30.90), (74.95, 30.21), (76.78, 30.73), (73.20, 28.07), (72.36, 27.13), (71.48, 25.81), (69.67, 23.25)]
PTS, T_PIN, STEP = (SITES, 3.3, .13) if A.shot == "night" else ([(87.02, 21.44)], 5.0, 0)
G7 = 256 * 128; _z = np.load(D + "/dem.npz"); X0, Y0 = int(_z["x0"]) * 256, int(_z["y0"]) * 256; lon = lambda px: px / G7 * 360 - 180; myd = lambda py: 180 - py / G7 * 360          # z7 pixel → degrees
RISE, EX = .42, .000115
dem = _z["d"].astype(np.float32) * 8; DH, DW = dem.shape                                          # 2 z7 pixels per sample
def hat(x, y):                                                           # height at scene x, y
    x, y = np.asarray(x, float), np.asarray(y, float); c = ((x + 80 + 180) / 360 * G7 - X0) / 2 - .5; r = ((180 - (y + Y22)) / 360 * G7 - Y0) / 2 - .5; return cv2.remap(dem, np.atleast_2d(np.asarray(c, np.float32)), np.atleast_2d(np.asarray(r, np.float32)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).ravel() * EX


def india(): return [np.array(p) for p in json.load(open(D + "/india.json"))]                  # official border, India view


def grid(name, x0, x1, y0, y1, step, lift, m, smooth=0):
    xs = np.arange(x0, x1 + step, step); ys = np.arange(y0, y1 + step, step); gx, gy = np.meshgrid(xs, ys); z = np.concatenate([hat(gx[i], gy[i])[None] for i in range(len(ys))]); z = (cv2.GaussianBlur(z, (0, 0), smooth) if smooth else z) + lift; n, w = gx.shape; idx = np.arange(n * w).reshape(n, w); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new(name); me.vertices.add(n * w); me.vertices.foreach_set("co", np.stack([gx, gy, z], -1).astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4)); me.update(); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); return K.add(name, me, m, None, False)


def mapped(N, L, path, alpha=False, box=None):
    """picture laid over the whole data area by position"""
    im = bpy.data.images.load(path); im.colorspace_settings.name = "Non-Color" if alpha else "sRGB"; t = N.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"; t.interpolation = "Cubic" if not alpha else "Linear"; g = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.vector_type = "POINT"; bx = box or (X0, Y0, X0 + DW * 2, Y0 + DH * 2); xa, xb = lon(bx[0]) - 80, lon(bx[2]) - 80; ya, yb = myd(bx[3]) - Y22, myd(bx[1]) - Y22; mp.inputs["Scale"].default_value = (1 / (xb - xa), 1 / (yb - ya), 1); mp.inputs["Location"].default_value = (-xa / (xb - xa), -ya / (yb - ya), 0); L.new(g.outputs["Position"], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); return t


def build():
    P = india(); tmp = D; C7 = json.load(open(D + "/crop.json"))                                                                           # colours are made by map_textures.py
    # neighbours and sea
    m = K.mat("oth", (1, 1, 1), .75); N, L = m.node_tree.nodes, m.node_tree.links; L.new(mapped(N, L, tmp + "/oth.jpg").outputs[0], N["Principled BSDF"].inputs["Base Color"]); grid("oth", lon(X0) - 79.9, lon(X0 + DW * 2) - 80.1, myd(Y0 + DH * 2) - Y22 + .1, myd(Y0) - Y22 - .1, .07, 0, m); big = K.mat("far", (.0016, .0035, .0105), 1.0); me = bpy.data.meshes.new("far"); me.from_pydata([(-200, -200, -.02), (200, -200, -.02), (200, 200, -.02), (-200, 200, -.02)], [], [(0, 1, 2, 3)]); K.add("far", me, big, None, False)
    # India: its own raised piece of land, cut exactly along the border
    m = K.mat("ind", (1, 1, 1), .8); N, L = m.node_tree.nodes, m.node_tree.links; Pn = N["Principled BSDF"]; L.new(mapped(N, L, tmp + "/ind.jpg", False, C7).outputs[0], Pn.inputs["Base Color"]); mk_ = mapped(N, L, tmp + "/mask.png", True, C7); gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .5; L.new(mk_.outputs[0], gt.inputs[0]); L.new(gt.outputs[0], Pn.inputs["Alpha"]); grid("ind", 67.8 - 80, 97.8 - 80, merc(6.4) - Y22, merc(37.4) - Y22, .024, RISE, m)
    wall = K.mat("wall", (.75, .36, .08), .35, .6, emit=(1, .42, .06), power=.5); edge = K.mat("edge", (0, 0, 0), emit=(1, .40, .035), power=1.9); V, F = [], []; cv = bpy.data.curves.new("edge", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = .022; cv.bevel_resolution = 1
    for p in P:
        q = np.array([XY(*c) for c in p]); ln = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = max(12, int(ln[-1] / .03)); u = np.linspace(0, ln[-1], n); x, y = np.interp(u, ln, q[:, 0]), np.interp(u, ln, q[:, 1]); z = hat(x, y) + RISE; b = len(V); V += list(zip(x, y, z)) + list(zip(x, y, np.zeros(n) - .01)); F += [(b + i, b + i + 1, b + n + i + 1, b + n + i) for i in range(n - 1)]; s = cv.splines.new("POLY"); s.points.add(n - 1); s.points.foreach_set("co", np.stack([x, y, z + .01, np.ones(n)], 1).astype(np.float32).ravel())
    me = bpy.data.meshes.new("wall"); me.from_pydata(V, [], F); K.add("wall", me, wall, None, False); o = bpy.data.objects.new("edge", cv); K.col.objects.link(o); cv.materials.append(edge)
    # the places: a red lamp, a beam of light, rings that spread on the ground
    def beam(col, fall):
        m = bpy.data.materials.new("beam"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], s.inputs[0]); q = N.new("ShaderNodeMapRange"); q.inputs[1].default_value = 0; q.inputs[2].default_value = 1; q.inputs[3].default_value = fall; q.inputs[4].default_value = 0; L.new(s.outputs[2], q.inputs[0]); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); L.new(q.outputs[0], em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; return m
    bm_, lamp, ring = beam((1, .012, .006), 1.5), K.mat("lamp", (0, 0, 0), emit=(1, .004, .003), power=1.5), K.mat("ring", (0, 0, 0), emit=(1, .006, .004), power=1.25); R = 1.0 if A.shot == "night" else .8
    for i, (lo, la) in enumerate(PTS):
        x, y = XY(lo, la); z = float(hat([x], [y])[0]) + RISE; t0 = T_PIN + i * STEP; e = K.empty(); e.location = (x, y, z); K.lathe([(.0001, .22), (.07, .19), (.10, .11), (.07, .03), (.0001, 0)], lamp, 24, e); c = K.lathe([(.055, 0), (.036, 1.5)], bm_, 20, e); c.visible_shadow = False
        for f in range(-1, LEN + 2): q = max(0, min(1, (f / FPS - t0) / .35)); k = (q + .35 * math.sin(q * math.pi)) * R if q > 0 else 0; e.scale = (k, k, k); e.keyframe_insert("scale", frame=f)
        for j in range(2):
            r = K.lathe([(.88, 0), (1.0, .04), (1.12, 0)], ring, 48); r.location = (x, y, z + .04)
            for f in range(-1, LEN + 2): q = f / FPS - t0 - j * .8; w_ = (q % 1.6) / 1.6 if q > 0 else 0; k = (.05 + .32 * w_) * R if q > 0 else 0; r.scale = (k, k, k * (1 - w_)); r.keyframe_insert("scale", frame=f)
    # evening sun low in the west, so that every ridge throws a shadow
    for en, an, c, v in ((4.6, .03, (1, .80, .58), (-.80, .28, .46)), (.55, .6, (.45, .62, 1), (.5, -.5, .8))): l = bpy.data.lights.new("s", "SUN"); l.energy = en; l.angle = an; l.color = c; o = bpy.data.objects.new("s", l); K.col.objects.link(o); o.rotation_euler = Vector(v).to_track_quat("Z", "Y").to_euler()


def cams():
    """(time, aim lon, aim lat, distance, tilt from straight down, lens)"""
    if A.shot == "odisha": return [(0, 82.5, 21.9, 60, 12, 30), (2.5, 82.5, 22.1, 57, 14, 30), (5.0, 85.6, 20.9, 15.5, 38, 30), (LEN / FPS, 85.8, 21.0, 14.2, 39, 30)]
    if TALL: return [(0, 82.2, 24.0, 48, 8, 30), (.9, 82.0, 24.2, 47, 9, 30), (3.1, 74.2, 30.5, 24.5, 27, 30), (LEN / FPS, 74.2, 30.5, 23.2, 29, 30)]
    return [(0, 79.5, 21.9, 60, 12, 30), (.9, 79.3, 22.2, 58, 13, 30), (3.1, 69.6, 28.9, 23, 30, 30), (LEN / FPS, 69.8, 28.9, 21.8, 32, 30)]


def camera():
    C = cams(); T = [c[0] for c in C]; Y = np.array([c[1:] for c in C], float); Y[:, 2] = np.log(Y[:, 2]); h = np.diff(T); Dl = np.diff(Y, axis=0) / h[:, None]; M = np.zeros_like(Y); M[0], M[-1] = Dl[0], Dl[-1]
    for j in range(1, len(T) - 1): ok = Dl[j - 1] * Dl[j] > 0; M[j] = np.where(ok, 2 * Dl[j - 1] * Dl[j] / np.where(ok, Dl[j - 1] + Dl[j], 1), 0)
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); K.col.objects.link(cam); S.camera = cam; cam.rotation_mode = "QUATERNION"; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36 if TALL else 20.25; cd.clip_end = 900
    for f in range(-1, LEN + 2):
        t = min(max(f / FPS, T[0]), T[-1]); i = min(max(int(np.searchsorted(T, t, "right")) - 1, 0), len(T) - 2); q = (t - T[i]) / h[i]; lo, la, d, tilt, ln = (2 * q ** 3 - 3 * q * q + 1) * Y[i] + (q ** 3 - 2 * q * q + q) * h[i] * M[i] + (-2 * q ** 3 + 3 * q * q) * Y[i + 1] + (q ** 3 - q * q) * h[i] * M[i + 1]
        d = math.exp(d); a = math.radians(tilt); x, y = XY(lo, la); p = Vector((x, y - d * math.sin(a), d * math.cos(a))); cam.location = p; cam.rotation_quaternion = (Vector((x, y, 0)) - p).to_track_quat("-Z", "Y"); cd.lens = ln; cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)


S.render.resolution_x, S.render.resolution_y = (1080, 1920) if TALL else (1920, 1080); camera()
if A.proj:                                                               # where each place is in every picture, for the name labels
    from bpy_extras.object_utils import world_to_camera_view as w2c
    O = []
    for f in range(LEN): S.frame_set(f); O.append([[round(c.x * S.render.resolution_x, 1), round((1 - c.y) * S.render.resolution_y, 1)] for c in [w2c(S, S.camera, Vector((*XY(*p), float(hat([XY(*p)[0]], [XY(*p)[1]])[0]) + RISE))) for p in PTS]])
    json.dump(O, open(A.proj, "w")); sys.exit()
t0 = time.time(); build()
for ac in bpy.data.actions:
    for c in [c for l in ac.layers for st in l.strips for b in st.channelbags for c in b.fcurves]:
        for k in c.keyframe_points: k.interpolation = "LINEAR"
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.20, .30, .52, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
print("built", round(time.time() - t0), "s", flush=True); S.render.engine = "CYCLES"; cy = S.cycles; cy.device = "CPU"; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.max_bounces = 3; cy.transparent_max_bounces = 12; r = S.render; r.resolution_percentage = A.pct; r.use_motion_blur = True; r.motion_blur_shutter = .35; r.use_persistent_data = True; r.fps = FPS; r.image_settings.file_format = "PNG"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Punchy"; S.view_settings.exposure = .6; S.frame_start, S.frame_end = 0, LEN - 1
def bloom(p):
    i = cv2.imread(p).astype(np.float32) / 255; h = i.shape[0]; b = np.clip(i.max(2, keepdims=True) - .74, 0, 1) / .26 * i * np.clip((i.max(2, keepdims=True) - i.min(2, keepdims=True)) * 2.2, 0, 1); o = i.copy()
    for s, k in ((h * .003, .35), (h * .010, .30)): o = 1 - (1 - np.clip(o, 0, 1)) * (1 - np.clip(cv2.GaussianBlur(b, (0, 0), s) * k, 0, 1))
    cv2.imwrite(p[:-4] + ".jpg", (np.clip(o, 0, 1) * 255 + np.random.default_rng(0).uniform(0, 1, o.shape)).astype(np.uint8), [1, 95]); os.remove(p)
F = [int(x) for x in A.frames.split(",")] if A.frames else [f for f in range(LEN) if f % int(A.part.split("/")[1]) == int(A.part.split("/")[0])]; os.makedirs(A.out, exist_ok=True)
for f in F: t0 = time.time(); S.frame_set(f); r.filepath = f"{A.out}/f{f:04d}.png"; bpy.ops.render.render(write_still=True); bloom(r.filepath); print("frame", f, round(time.time() - t0), "s", flush=True)
