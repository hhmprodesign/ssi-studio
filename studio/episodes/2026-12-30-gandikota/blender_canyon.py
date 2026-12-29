"""A river canyon in real 3D (Blender / Cycles): layered, jointed quartzite walls, talus, river, scrub, sunset sky.
A 3D view "like Gandikota", not a survey of it. Scanned textures, plants and skies: Poly Haven (CC0), through studio/realkit.py (GitHub runners only).
usage: blender_canyon.py --shot open|river|carve|high --aspect 9:16|16:9 --frames 0,40,80 | --part k/n  [--len frames] [--step 1] [--pct 60] [--samples 48] [--det 1.0] [--out DIR] [--plain]"""
import os, sys, math, argparse, random, time
import numpy as np, cv2, bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import realkit as RK
ap = argparse.ArgumentParser(); [ap.add_argument("--" + k, default=v, type=t) for k, v, t in (("shot", "open", str), ("aspect", "9:16", str), ("frames", "", str), ("part", "", str), ("step", 1, int), ("len", 0, int), ("pct", 60, int), ("samples", 48, int), ("det", 1.0, float), ("out", "/tmp/canyon", str))]; ap.add_argument("--plain", action="store_true"); A = ap.parse_args()
LEN = A.len or {"open": 200, "river": 240, "carve": 210, "high": 240}[A.shot]; TALL = A.aspect == "9:16"; R = np.random.RandomState(11); rnd = random.Random(5)
H = 92.0; WATER = -H + 3; WR = 34.0
lerp = lambda a, b, q: a + (b - a) * q
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
ez = lambda q: .55 * q + .45 * q * q * (3 - 2 * q)          # almost even, only soft at the ends


def noise1(x, lam, seed):
    r = np.random.RandomState(seed).rand(4096) * 2 - 1; u = x / lam + 2000; i = np.floor(u).astype(int); f = u - i; f = f * f * (3 - 2 * f); return r[i % 4096] * (1 - f) + r[(i + 1) % 4096] * f


def noise2(x, y, lam, seed, oct=4, ry=1.0):
    """fractal value noise, −1…1"""
    r = np.random.RandomState(seed).rand(512, 512).astype(np.float32) * 2 - 1; o = 0; a = 1; t = 0
    for k in range(oct):
        u, v = x / lam * 2 ** k + 700 + 37 * k, y / (lam * ry) * 2 ** k + 700 + 11 * k; i, j = np.floor(u).astype(int), np.floor(v).astype(int); f, g = u - i, v - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); q = lambda a, b: r[a % 512, b % 512]
        o = o + a * ((q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g); t += a; a *= .5
    return o / t


xc = lambda y: 95 * np.sin((y - 40) / 175.0) + 26 * np.sin(y / 71.0 + 1)      # the river's line
# ── one wall: rows = plateau → rim → layered cliff → talus → river bed; columns = along the river ──────────
Y0, Y1 = -190.0, 1250.0
_y = [Y0]
while _y[-1] < Y1: _y.append(_y[-1] + (.30 + .0016 * max(0, _y[-1] - 40)) / A.det)
Yc = np.array(_y)
th = []; z = 0
while z < 60: th.append(R.choice([1.1, 1.6, 2.4, 3.4, 5.2], p=[.2, .25, .25, .2, .1])); z += th[-1]
TOP = np.concatenate([[0], np.cumsum(th)]); CL = TOP[-1]                 # cliff height; below it: talus
_z = [];
for k in range(len(th)): n = max(3, int(th[k] / .32 * A.det)); _z += [(-(TOP[k] + th[k] * (i + .02) / n), k) for i in range(n)] + [(-(TOP[k + 1] - .015), k)]
Zc = np.array([a for a, _ in _z]); K = np.array([b for _, b in _z]); nt = int(110 * A.det); Zt = -np.linspace(CL, H + 1.5, nt)
Dp = np.concatenate([[.15, .5], np.cumsum(np.linspace(.4, 9, int(110 * A.det)) / A.det)]); Dp = np.concatenate([Dp, Dp[-1] + np.cumsum(np.geomspace(12, 900, 26))])[::-1]    # plateau: distance behind the rim


def wall(side):
    s = 100 * (side + 2); Y = Yc[None]; b = 20 * noise1(Yc, 150, s + 1) + 15 * noise1(Yc, 47, s + 2) + 11 * np.abs(noise1(Yc, 21, s + 3)) + 4 * noise1(Yc, 9, s + 4); b = b[None]
    rec = np.linspace(0, 1, len(th)); prof = 92 - 26 * rec - 5 * np.floor(rec * 3.99)                 # stepped back towards the top
    D = np.zeros((len(Zc), len(Yc)), np.float32); col = np.zeros_like(D)
    for k in range(len(th)):
        rr = np.random.RandomState(s + 10 + k); e = [Y0]
        while e[-1] < Y1 + 9: e.append(e[-1] + rr.gamma(3.0, .55 + th[k] * .32) + .7)
        e = np.array(e); c = np.searchsorted(e, Yc) - 1; off = rr.rand(len(e)) ** 1.6 * (1.0 + th[k] * .62); off[rr.rand(len(e)) < .07] += 2.6; near = np.minimum(np.abs(Yc - e[np.clip(c, 0, len(e) - 1)]), np.abs(e[np.clip(c + 1, 0, len(e) - 1)] - Yc)); jo = 1.1 * np.exp(-(near / .28) ** 2)
        r = K == k; f = (-Zc[r] - TOP[k]) / th[k]; ed = .35 * (np.exp(-f / .07) + np.exp(-(1 - f) / .05) * 1.6)       # worn edges, undercut bedding planes
        D[r] = prof[k] + off[c][None] + jo[None] + ed[:, None] + 2.4 * noise1(Yc, 11, s + 60 + k)[None] * .5; col[r] = rr.uniform(-1, 1) * .6 + (rr.rand(len(e)) * 2 - 1)[c][None] * .4
    D += b * (1.0 - .25 * (-Zc / CL))[:, None]; YY, ZZ = np.meshgrid(Yc, Zc); D += .55 * noise2(YY, ZZ, 5, s + 5, 5, .5)
    foot = D[-1][None]; q = ((-Zt - CL) / (H + 1.5 - CL))[:, None]; YT, ZT = np.meshgrid(Yc, Zt); fan = 9 * noise1(Yc, 40, s + 7)[None]; tal = foot + 1 + (WR + 5 * noise1(Yc, 60, s + 8)[None] - foot - 1) * q ** .92 + fan * np.sin(q * 3.1) * .8 + (2.6 * noise2(YT, ZT * 2, 9, s + 9, 6) + 1.1 * noise2(YT, ZT * 3, 2.4, s + 19, 4)) * sm(q * 6)
    Zb = np.broadcast_to(Zt[:, None], tal.shape) + 1.5 * noise2(YT, ZT * 3, 6, s + 12, 5) * sm(q * 5); rim = D[0][None]; YP, DP = np.meshgrid(Yc, Dp)
    zp = 2.2 * noise2(YP, DP, 60, s + 14, 6) * sm(DP / 25) + .5 * noise2(YP, DP, 6, s + 15, 4) * sm(DP / 3) + np.minimum(DP, 500) * .012 + 34 * np.clip(noise2(YP, DP, 900, s + 16, 4), 0, 1) * sm((DP - 700) / 1800) - .12 * np.exp(-DP)
    X = np.concatenate([rim + DP, D, tal]); Z = np.concatenate([zp, np.broadcast_to(Zc[:, None], D.shape), Zb]).astype(np.float32); kind = np.concatenate([np.zeros(len(Dp)), np.ones(len(Zc)), np.full(nt, 2)])
    lay = np.concatenate([np.zeros_like(zp), col, .3 * noise2(YT, ZT, 12, s + 20, 4)]); return X.astype(np.float32), Z, kind, lay.astype(np.float32)


def eroded(X, Z, p):
    """the same wall when the river has cut only a share p of the depth"""
    if p >= .999: return X, Z
    h = p * H; dz = np.maximum(-Z, 0); s = sm((h - dz) / (.34 * H)) ** .8; s = s + (1 - s) * p ** 4; x = WR * .62 + (X - WR * .62) * s; i = len(Dp); x[:i] = x[i][None] + (X[:i] - X[i][None]); return x, np.where(dz > h + 1, -h - 1, Z)


W2 = {}
def make(side):
    X, Z, kind, lay = wall(side); n, m = X.shape; W2[side] = (X, Z); me = bpy.data.meshes.new("wall%d" % side); co = place(side, X, Z); i = np.arange(n * m).reshape(n, m); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    if side > 0: f = f[:, ::-1]
    me.vertices.add(n * m); me.vertices.foreach_set("co", co); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True)
    YY, ZZ = np.meshgrid(Yc, np.zeros(n)); k = kind[:, None]; big = noise2(YY, Z, 30, 900 + side, 4, .6); streak = np.clip(noise2(YY, Z, 3.2, 910 + side, 4, 9) * 1.6 - .1, 0, 1) * (k == 1)
    a = np.zeros((n, m, 4), np.float32); a[..., 0] = np.clip(.5 + .42 * lay + .28 * big, 0, 1); a[..., 1] = streak; a[..., 2] = np.where(k == 0, 1.0, np.where(k == 1, .30, .66)) + np.where(k == 0, .0, .45) * noise2(YY, X + Z, 14, 920 + side, 5); a[..., 3] = 1
    at = me.attributes.new("info", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.clip(a, 0, 1).ravel()); o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); me.polygons.foreach_set("use_smooth", np.zeros(len(f), bool)); return o


def place(side, X, Z): co = np.empty(X.shape + (3,), np.float32); co[..., 0] = xc(Yc)[None] + side * X; co[..., 1] = Yc[None]; co[..., 2] = Z; return co.ravel()


def link(N, L, t, **kw): n = N.new(t); [setattr(n, k, v) for k, v in kw.items()]; return n


HAZE = (.66, .70, .76)
def rock_mat():
    m = bpy.data.materials.new("rock"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = N["Principled BSDF"]; B.inputs["Roughness"].default_value = .88; B.inputs["Specular IOR Level"].default_value = .25
    at = link(N, L, "ShaderNodeAttribute", attribute_name="info"); sp = N.new("ShaderNodeSeparateColor"); L.new(at.outputs["Color"], sp.inputs[0]); tc = N.new("ShaderNodeTexCoord")
    rp = N.new("ShaderNodeValToRGB"); E = rp.color_ramp.elements; E[0].position = 0; E[0].color = (.135, .058, .034, 1); E[1].position = 1; E[1].color = (.50, .345, .215, 1)
    for p, c in ((.3, (.255, .118, .062)), (.55, (.375, .195, .105)), (.78, (.44, .265, .155))): e = E.new(p); e.color = (*c, 1)
    L.new(sp.outputs[0], rp.inputs[0]); col = rp.outputs[0]

    def mix(a, b, f, mode="MIX"):
        x = link(N, L, "ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_result=False); s = lambda k, v: L.new(v, x.inputs[k]) if hasattr(v, "links") else setattr(x.inputs[k], "default_value", v if k == 0 else (*v, 1)); s(0, f); s(6, a); s(7, b); return x.outputs[2]

    def tex(name, scale, files=("Diffuse", "nor_gl"), box=True):
        d = RK.ensure("textures", name); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3; L.new(tc.outputs["Object"], mp.inputs["Vector"]); o = []
        for f in files:
            t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(d, f + ".jpg"), check_existing=True); t.projection = "BOX"; t.projection_blend = .3; L.new(mp.outputs[0], t.inputs[0]); o.append(t.outputs[0])
            if f != "Diffuse": t.image.colorspace_settings.name = "Non-Color"
        return o
    def gray(c, mean):                                         # detail only, around 1
        b = N.new("ShaderNodeRGBToBW"); L.new(c, b.inputs[0]); x = link(N, L, "ShaderNodeMath", operation="DIVIDE"); L.new(b.outputs[0], x.inputs[0]); x.inputs[1].default_value = mean; g = N.new("ShaderNodeCombineColor"); [L.new(x.outputs[0], g.inputs[i]) for i in range(3)]; return g.outputs[0]
    def mean(name): a = cv2.imread(os.path.join(RK.ensure("textures", name), "Diffuse.jpg"), 0) / 255.0; return float((a ** 2.2).mean())
    nrm = None
    if not A.plain:
        r1, r2 = tex(ROCK, .16), tex(ROCK, .037, ("Diffuse",)); col = mix(col, gray(r1[0], mean(ROCK)), .85, "MULTIPLY"); col = mix(col, gray(r2[0], mean(ROCK)), .45, "MULTIPLY"); nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.1; L.new(r1[1], nm.inputs["Color"]); nrm = nm.outputs[0]
    col = mix(col, (.045, .030, .026), sp.outputs[1], "MIX")
    # flat places: dry soil and grass
    g = N.new("ShaderNodeNewGeometry"); sz = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["True Normal"], sz.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .55; mr.inputs["From Max"].default_value = .86; L.new(sz.outputs[2], mr.inputs[0]); mu = link(N, L, "ShaderNodeMath", operation="MULTIPLY"); L.new(mr.outputs[0], mu.inputs[0]); L.new(sp.outputs[2], mu.inputs[1]); mm = N.new("ShaderNodeMapRange"); mm.inputs["From Min"].default_value = .30; mm.inputs["From Max"].default_value = .62; L.new(mu.outputs[0], mm.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = .11; nz.inputs["Detail"].default_value = 9; L.new(tc.outputs["Object"], nz.inputs["Vector"]); gr = N.new("ShaderNodeValToRGB"); q = gr.color_ramp.elements; q[0].position = .36; q[0].color = (.036, .050, .015, 1); q[1].position = .70; q[1].color = (.190, .105, .052, 1); L.new(nz.outputs[0], gr.inputs[0]); gc = gr.outputs[0]
    if not A.plain: t = tex(SOIL, .045, ("Diffuse",)); gc = mix(gc, gray(t[0], mean(SOIL)), .55, "MULTIPLY")
    col = mix(col, gc, mm.outputs[0]); L.new(col, B.inputs["Base Color"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.3; n2.inputs["Detail"].default_value = 10; n2.inputs["Roughness"].default_value = .68; L.new(tc.outputs["Object"], n2.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .35; L.new(n2.outputs[0], bp.inputs["Height"])
    if nrm: L.new(nrm, bp.inputs["Normal"])
    L.new(bp.outputs[0], B.inputs["Normal"]); haze(m); return m


def haze(m, d0=200, d1=3200, top=.55):
    """air: far things fade into the light of the sky"""
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; cd = N.new("ShaderNodeCameraData"); mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHERSTEP" if False else "LINEAR"; mr.inputs["From Min"].default_value = d0; mr.inputs["From Max"].default_value = d1; mr.inputs["To Max"].default_value = 1; L.new(cd.outputs["View Distance"], mr.inputs[0]); pw = link(N, L, "ShaderNodeMath", operation="POWER"); L.new(mr.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = .75; mu = link(N, L, "ShaderNodeMath", operation="MULTIPLY"); L.new(pw.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = top; lp = N.new("ShaderNodeLightPath"); m2 = link(N, L, "ShaderNodeMath", operation="MULTIPLY"); L.new(mu.outputs[0], m2.inputs[0]); L.new(lp.outputs["Is Camera Ray"], m2.inputs[1]); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*HAZE, 1); em.inputs[1].default_value = .5; mx = N.new("ShaderNodeMixShader"); L.new(m2.outputs[0], mx.inputs[0]); L.new(s, mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])


def LINEAR(idb):
    """every key of this block: straight, even motion"""
    act = idb.animation_data.action; curves = getattr(act, "fcurves", None)
    if curves is None: curves = [c for l in act.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
    for c in curves:
        for k in c.keyframe_points: k.interpolation = "LINEAR"


def water():
    me = bpy.data.meshes.new("water"); me.from_pydata([(-2500, -900, 0), (2500, -900, 0), (2500, 3500, 0), (-2500, 3500, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("water", me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("water"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = N["Principled BSDF"]; B.inputs["Base Color"].default_value = (.030, .040, .018, 1); B.inputs["Roughness"].default_value = .06; B.inputs["IOR"].default_value = 1.33
    tc = N.new("ShaderNodeTexCoord"); h = []
    for sc, st, sp in ((.9, 1.0, 1.1), (.22, 1.0, .5), (.03, .6, .1)):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, .55, 1); L.new(tc.outputs["Object"], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = "4D"; n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = 4; L.new(mp.outputs[0], n.inputs["Vector"]); w = n.inputs["W"]; w.default_value = 0; w.keyframe_insert("default_value", frame=0); w.default_value = sp * LEN / 30; w.keyframe_insert("default_value", frame=LEN); LINEAR(m.node_tree); h.append((n, st))
    ad = link(N, L, "ShaderNodeMath", operation="ADD"); L.new(h[0][0].outputs[0], ad.inputs[0]); L.new(h[1][0].outputs[0], ad.inputs[1]); bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .16; bp.inputs["Distance"].default_value = .5; L.new(ad.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], B.inputs["Normal"])
    me.materials.append(m); haze(m); return o


def far_land():
    n = 90; x = np.linspace(-9000, 9000, n); y = Y1 - 25 + np.concatenate([[0], np.geomspace(20, 9000, n - 1)]); X, Y = np.meshgrid(x, y); Z = -4 + 10 * sm((Y - Y1 + 25) / 160) + 60 * np.clip(noise2(X, Y, 1500, 5, 5), 0, 1) * sm((Y - Y1 - 200) / 2500); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new("far"); me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], f.tolist()); at = me.attributes.new("info", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.tile(np.float32([.5, 0, 1, 1]), n * n)); me.materials.append(M); o = bpy.data.objects.new("far", me); S.collection.objects.link(o)


ROCK, SOIL = os.environ.get("CN_ROCK", "rock_face"), "aerial_grass_rock"; SKY = os.environ.get("CN_SKY", "kloofendal_48d_partly_cloudy_puresky"); ROT = float(os.environ.get("CN_ROT", "0"))
SUN = Vector(eval(os.environ.get("CN_SUN", "(-.62, .60, .36)" if A.shot == "open" else "(-.70, .25, .42)")))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; t0 = time.time(); OB = {s: make(s) for s in (-1, 1)}; M = rock_mat(); [o.data.materials.append(M) for o in OB.values()]; WA = water(); far_land(); print("terrain", sum(len(o.data.vertices) for o in OB.values()), round(time.time() - t0), "s", flush=True)
if A.plain:
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .62, .55, 1); sl = bpy.data.lights.new("s", "SUN"); sl.energy = 4; sl.angle = .02; sl.color = (1, .78, .55); so = bpy.data.objects.new("s", sl); S.collection.objects.link(so); so.rotation_euler = (-SUN).to_track_quat("-Z", "Y").to_euler()
else:
    RK.HDRI = SKY; so = RK.hdri_world(1.0, ROT, tuple(SUN), 5.0); so.data.color = (1, .80, .60)


def pose(f):
    q = f / (LEN - 1); river = lambda y, d=0: Vector((float(xc(np.array(y))) + d, y, 0))
    if A.shot == "open":                                       # up over the edge, then out above the river
        e = q ** 1.0; y = lerp(-22, 108, e); a = river(y, lerp(-70, -22, ez(q))); a.z = lerp(11, 36, ez(q)); b = river(y + 190, lerp(18, 4, q)); b.z = lerp(-30, -52, q); return a, b
    if A.shot == "river":                                      # low through the gorge
        y = lerp(60, 330, q); a = river(y, 6 * math.sin(q * 3)); a.z = WATER + lerp(9, 24, ez(q)); b = river(y + 120, 0); b.z = WATER + lerp(26, 30, q); return a, b
    if A.shot == "high":                                       # back and up: the whole bend
        e = q; y = lerp(250, 95, e); a = river(y, lerp(4, -30, e)); a.z = lerp(4, 82, e); b = river(y + lerp(150, 230, e), 0); b.z = lerp(-34, -40, e); return a, b
    a = Vector((lerp(-60, 60, ez(q)), lerp(-175, -150, q), lerp(105, 96, q))); b = river(150); b.z = lerp(-8, -42, ez(q)); return a, b


N_SCRUB, DARK = 40000, .16


IP = int(np.argmax(Dp < 520))


def scatter():
    """scrub on the plateau, the ledges and the slopes; fallen blocks on the slopes"""
    P = []; Q = []
    for s in (-1, 1):
        X, Z = W2[s]; n, m = X.shape; np_ = len(Dp); nc = len(Zc); base = xc(Yc)
        for _ in range(N_SCRUB):
            r = rnd.random()
            if r < .66: i = rnd.randrange(IP, np_ - 3)
            elif r < .69: i = np_ + nc - 1
            else: i = np_ + nc + rnd.randrange(2, nt - 12)
            j = int(m * rnd.random() ** 1.1)
            if j >= m: continue
            if abs(noise1(np.array([Yc[j] + 3 * i]), 37, 77 + s)[0]) < .09: continue
            (P if rnd.random() < (.985 if r < .66 else .84) else Q).append((float(base[j] + s * X[i, j]), float(Yc[j]), float(Z[i, j]) - .15))
    return P, Q


if not A.plain:
    P, Q = scatter(); src = []; rk = []
    if A.shot == "carve":
        P = []; Q = []; X0 = {s: W2[s][0][len(Dp)] for s in W2}
        for _ in range(40000):
            s = rnd.choice((-1, 1)); y = Y0 + (Y1 - Y0) * rnd.random() ** 1.3; d = WR * .62 + 420 * rnd.random() ** 1.25; j = int(np.searchsorted(Yc, y))
            if j >= len(Yc) or abs(noise1(np.array([y + 3 * d]), 37, 77 + s)[0]) < .09: continue
            P.append((float(xc(np.array(y))) + s * d, y, -.1, s, d, float(X0[s][j])))
    for n in ("searsia_burchellii", "searsia_lucida", "shrub_02", "shrub_03"):
        try: src += RK.import_set(n)
        except Exception as e: print("no", n, e, flush=True)
    for n in ("namaqualand_boulder_02", "namaqualand_boulder_03", "namaqualand_boulder_05", "boulder_01"):
        try: rk += RK.import_set(n)
        except Exception as e: print("no", n, e, flush=True)
    def norm(L, size):
        for o in L: k = size / max(o.dimensions); o.data.transform(__import__("mathutils").Matrix.Scale(k, 4)); o.data.update()
    def lum(o):                                                # a plant whose leaf picture is nearly black is left out
        v = []
        for sl in o.material_slots:
            for n in sl.material.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and n.image.colorspace_settings.name == "sRGB": a = np.array(n.image.pixels[:]).reshape(-1, 4)[::97]; a = a[a[:, 3] > .5]; v.append(float(a[:, :3].max(1).mean()) if len(a) else 0)
        return max(v) if v else 0
    for o in src: print(o.name, round(lum(o), 3), [round(x, 1) for x in o.dimensions], flush=True)
    src = [o for o in src if lum(o) > DARK]; norm(src, 2.6); norm(rk, 2.2); print("plants", len(src), "rocks", len(rk), len(P), len(Q), flush=True)
    if A.shot != "carve": path = [pose(f)[0] for f in range(0, LEN, 6)]; P = [p for p in P if min((Vector(p) - c).length for c in path) > 17]
    CS = list(RK.instancer(src, [p[:3] for p in P], rnd, .5, 1.9, "scrub").objects); CP = np.array([p[3:] for p in P]) if A.shot == "carve" else None
    if rk: RK.instancer(rk, Q, rnd, .4, 1.9, "blocks")
    for m in {s.material for o in src + rk for s in o.material_slots if s.material}: haze(m)
# ── camera ────────────────────────────────────────────────────────────────
cam = bpy.data.cameras.new("c"); C = bpy.data.objects.new("c", cam); S.collection.objects.link(C); S.camera = C; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 24; cam.lens = (24 if TALL else 24); cam.clip_end = 6000


def cut(f):
    if A.shot != "carve": return
    q = f / (LEN - 1); p = lerp(.05, 1, ez(min(1, max(0, (q - .06) / .80)))); 
    for s, o in OB.items(): X, Z = W2[s]; x, zz = eroded(X, Z, p); o.data.vertices.foreach_set("co", place(s, x, zz)); o.data.update()
    if A.plain: WA.location.z = -p * H + 2; return
    s = float(sm(p * H / (.34 * H))) ** .8; s = s + (1 - s) * p ** 4; rim = WR * .62 + (CP[:, 2] - WR * .62) * s
    if "CS" in globals() and len(CS): [setattr(o, "hide_render", bool(d < e + 1.5)) for o, d, e in zip(CS, CP[:, 1], rim)]
    WA.location.z = -p * H + lerp(1.2, 3, p)


S.render.engine = "CYCLES"; Y = S.cycles; Y.samples = A.samples; Y.use_denoising = True; Y.max_bounces = 4; Y.transparent_max_bounces = 12; Y.use_adaptive_sampling = True; Y.adaptive_threshold = .04; S.render.use_persistent_data = A.shot != "carve"
S.render.resolution_x, S.render.resolution_y = (1080, 1920) if TALL else (1920, 1080); S.render.resolution_percentage = A.pct; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = float(os.environ.get("CN_EXP", "0.2")); S.render.image_settings.file_format = "JPEG"; S.render.image_settings.quality = 96; WA.location.z = WATER
if A.frames: F = [int(x) for x in A.frames.split(",")]
else: k, n = map(int, A.part.split("/")); F = list(range(0, LEN, A.step))[k::n]
os.makedirs(A.out, exist_ok=True); C.rotation_mode = "QUATERNION"; pq = None
for f in range(-1, LEN + 1):
    a, b = pose(f); q = (b - a).to_track_quat("-Z", "Y")
    if pq: q.make_compatible(pq)
    pq = q; C.location = a; C.rotation_quaternion = q; C.keyframe_insert("location", frame=f); C.keyframe_insert("rotation_quaternion", frame=f)
LINEAR(C); S.render.use_motion_blur = True; S.render.motion_blur_shutter = .4
for f in F:
    t0 = time.time(); S.frame_set(f); cut(f); S.render.filepath = os.path.join(A.out, "f%04d.jpg" % f); bpy.ops.render.render(write_still=True); print("frame", f, round(time.time() - t0), "s", flush=True)
