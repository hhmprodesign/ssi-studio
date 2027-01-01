"""Mission Sudarshan Chakra in 3D (Blender / Cycles): a made-up night city, a golden chakra of light that opens into a shield, a missile stopped high in the sky.
1 unit = 1 m. The dome is only an illustration. usage: blender_shield.py --shot open --aspect 9:16|16:9 --len N --frames 0,40 | --part k/n [--pct 60 --samples 32 --out DIR]"""
import warnings; warnings.filterwarnings("ignore")
import os, sys, math, random, argparse, time
import numpy as np, bpy, bmesh, cv2
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import blkit as K
ap = argparse.ArgumentParser()
for k, v, t in (("shot", "open", str), ("aspect", "9:16", str), ("frames", "", str), ("part", "", str), ("len", 165, int), ("pct", 60, int), ("samples", 32, int), ("out", "/tmp/sh", str)): ap.add_argument("--" + k, default=v, type=t)
A = ap.parse_args(); LEN, TALL = A.len, A.aspect == "9:16"; FPS = 30
S = K.start(); lerp = lambda a, b, q: a + (b - a) * q; sat = lambda x: min(max(x, 0.0), 1.0); sm = lambda x: sat(x) ** 2 * (3 - 2 * sat(x))
DR, DC = 420.0, Vector((0, 0, 10)); TOP = DC.z + DR                      # dome radius and centre
CH = Vector((0, 0, TOP + 62))                                             # the chakra hangs just above the top
T_OPEN, T_FULL, T_HIT = 1.75, 3.0, 3.35                                    # s: light ring leaves the chakra, dome complete, missile stopped
HITDIR = Vector((.40, -.42, .81)).normalized(); HIT = DC + HITDIR * DR


def node(N, t, **kw): n = N.new(t); [setattr(n, k, v) for k, v in kw.items()]; return n
def mth(N, L, op, a, b=None, c=None, clamp=False):
    n = node(N, "ShaderNodeMath", operation=op); n.use_clamp = clamp
    for i, x in enumerate((a, b, c)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: L.new(x, n.inputs[i])
    return n.outputs[0]
def rng(N, L, x, a, b, c=0.0, d=1.0, kind="SMOOTHSTEP"):
    n = node(N, "ShaderNodeMapRange", interpolation_type=kind); L.new(x, n.inputs[0])
    for i, v in enumerate((a, b, c, d), 1): n.inputs[i].default_value = v
    return n.outputs[0]
def key(sock, pts):
    for t, v in pts: sock.default_value = v; sock.keyframe_insert("default_value", frame=t * FPS)


# ── air: night haze that takes the far city away softly ─────────────────────────────────────────────
HAZE = (.046, .036, .050)
def fog(m, D=2600.0):
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; cd = N.new("ShaderNodeCameraData"); f = mth(N, L, "SUBTRACT", 1.0, mth(N, L, "EXPONENT", mth(N, L, "DIVIDE", cd.outputs["View Distance"], -D)))
    lp = N.new("ShaderNodeLightPath"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*HAZE, 1); x = N.new("ShaderNodeMixShader"); L.new(mth(N, L, "MULTIPLY", f, lp.outputs["Is Camera Ray"]), x.inputs[0]); L.new(s, x.inputs[1]); L.new(em.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; return m


def world():
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; b = N["Background"]; t = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(t.outputs["Generated"], s.inputs[0])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "B_SPLINE"; E = r.color_ramp.elements; E[0].position, E[0].color = 0, (*HAZE, 1); E[1].position, E[1].color = 1, (.0016, .0035, .013, 1)
    for p, c in ((.02, HAZE), (.07, (.030, .030, .055)), (.28, (.006, .012, .036)), (.55, (.0026, .006, .021))): e = E.new(p); e.color = (*c, 1)
    L.new(s.outputs[2], r.inputs[0])
    # thin moonlit cloud
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 3.2); L.new(t.outputs["Generated"], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.6; n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .58; n.inputs["Distortion"].default_value = .5; L.new(mp.outputs[0], n.inputs[0]); cl = mth(N, L, "MULTIPLY", rng(N, L, n.outputs[0], .47, .78), rng(N, L, s.outputs[2], .03, .22))
    a = node(N, "ShaderNodeMix", data_type="RGBA", blend_type="ADD", clamp_factor=False); L.new(cl, a.inputs[0]); L.new(r.outputs[0], a.inputs[6]); a.inputs[7].default_value = (.030, .038, .062, 1)
    v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 190; L.new(t.outputs["Generated"], v.inputs["Vector"]); wn = N.new("ShaderNodeSeparateColor"); L.new(v.outputs["Color"], wn.inputs[0]); st = mth(N, L, "MULTIPLY", rng(N, L, v.outputs["Distance"], .075, .02), rng(N, L, wn.outputs[0], .72, 1.0)); st = mth(N, L, "MULTIPLY", st, rng(N, L, s.outputs[2], .08, .4)); st = mth(N, L, "MULTIPLY", st, mth(N, L, "SUBTRACT", 1.0, cl))
    a2 = node(N, "ShaderNodeMix", data_type="RGBA", blend_type="ADD", clamp_factor=False); L.new(st, a2.inputs[0]); L.new(a.outputs[2], a2.inputs[6]); a2.inputs[7].default_value = (.75, .85, 1.1, 1); L.new(a2.outputs[2], b.inputs[0])
    d = bpy.data.lights.new("moon", "SUN"); d.energy = .32; d.angle = .02; d.color = (.55, .70, 1.0); o = bpy.data.objects.new("moon", d); K.col.objects.link(o); o.rotation_euler = Vector((-.55, -.45, .7)).to_track_quat("Z", "Y").to_euler()


# ── city ──────────────────────────────────────────────────────────────────────────────────────────────
def wall_mat():
    """plaster walls with rows of windows; every window has its own state and its own lamp colour"""
    m = bpy.data.materials.new("wall"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; P.inputs["Roughness"].default_value = .8
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "uv"; s = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], s.inputs[0]); at = node(N, "ShaderNodeVertexColor", layer_name="tint"); sp = N.new("ShaderNodeSeparateColor"); L.new(at.outputs["Color"], sp.inputs[0]); u, v = s.outputs[0], s.outputs[1]
    cu, cv = mth(N, L, "DIVIDE", u, 3.3), mth(N, L, "DIVIDE", v, 3.2); fu, fv = mth(N, L, "FRACT", cu), mth(N, L, "FRACT", cv); iu, iv = mth(N, L, "FLOOR", cu), mth(N, L, "FLOOR", cv)
    band = lambda f, a, b: mth(N, L, "MULTIPLY", rng(N, L, f, a - .02, a + .02), rng(N, L, f, b + .02, b - .02)); win = mth(N, L, "MULTIPLY", band(fu, .24, .76), band(fv, .34, .80))
    c = N.new("ShaderNodeCombineXYZ"); L.new(iu, c.inputs[0]); L.new(iv, c.inputs[1]); L.new(mth(N, L, "MULTIPLY", sp.outputs[0], 977.0), c.inputs[2]); wn = node(N, "ShaderNodeTexWhiteNoise", noise_dimensions="3D"); L.new(c.outputs[0], wn.inputs[0]); ws = N.new("ShaderNodeSeparateColor"); L.new(wn.outputs["Color"], ws.inputs[0])
    lit = mth(N, L, "LESS_THAN", ws.outputs[0], mth(N, L, "MULTIPLY_ADD", sp.outputs[1], .42, .10)); r = N.new("ShaderNodeValToRGB"); E = r.color_ramp.elements; E[0].color = (1.0, .50, .17, 1); E[1].position = .95; E[1].color = (.62, .82, 1.0, 1); e = E.new(.55); e.color = (1.0, .74, .42, 1); L.new(ws.outputs[1], r.inputs[0])
    pw = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", win, lit), mth(N, L, "MULTIPLY_ADD", ws.outputs[2], 2.6, .5))
    # street light climbs the lowest floors
    ge = N.new("ShaderNodeNewGeometry"); g = N.new("ShaderNodeSeparateXYZ"); L.new(ge.outputs["Position"], g.inputs[0]); st = mth(N, L, "MULTIPLY", mth(N, L, "EXPONENT", mth(N, L, "DIVIDE", g.outputs[2], -7.5)), .17)
    mx = node(N, "ShaderNodeMix", data_type="RGBA", clamp_factor=False); L.new(mth(N, L, "MINIMUM", pw, 1.0), mx.inputs[0]); mx.inputs[6].default_value = (1.0, .56, .24, 1); L.new(r.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], P.inputs["Emission Color"]); L.new(mth(N, L, "ADD", pw, st), P.inputs["Emission Strength"])
    b = N.new("ShaderNodeValToRGB"); E = b.color_ramp.elements; E[0].color = (.20, .17, .145, 1); E[1].color = (.36, .345, .33, 1); e = E.new(.5); e.color = (.30, .235, .18, 1); L.new(sp.outputs[2], b.inputs[0]); dk = node(N, "ShaderNodeMix", data_type="RGBA"); L.new(win, dk.inputs[0]); L.new(b.outputs[0], dk.inputs[6]); dk.inputs[7].default_value = (.02, .025, .035, 1); L.new(dk.outputs[2], P.inputs["Base Color"]); L.new(rng(N, L, win, 0, 1, .85, .15), P.inputs["Roughness"])
    return fog(m)


class Mesh:
    """collects boxes with metre-true UVs into one mesh (fast)"""
    def __init__(s): s.V, s.F, s.U, s.C, s.n = [], [], [], [], 0
    def box(s, c, sx, sy, z0, z1, a, tint=(0, 0, 0)):
        ca, sa = math.cos(a), math.sin(a); P = [(c[0] + ca * x - sa * y, c[1] + sa * x + ca * y) for x, y in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]; n = s.n
        s.V += [(x, y, z0) for x, y in P] + [(x, y, z1) for x, y in P]; W = (sx, sy, sx, sy); off = 0
        for i in range(4): j = (i + 1) % 4; w = max(1, round(W[i] / 3.3)) * 3.3; s.F.append((n + i, n + j, n + 4 + j, n + 4 + i)); s.U += [(off, 0), (off + w, 0), (off + w, z1 - z0), (off, z1 - z0)]; off += 331 * 3.3; s.C += [tint] * 4
        s.F.append((n + 4, n + 5, n + 6, n + 7)); s.U += [(0, 0)] * 4; s.C += [tint] * 4; s.n += 8
    def make(s, m):
        me = bpy.data.meshes.new("m"); me.from_pydata(s.V, [], s.F); u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.array(s.U, np.float32).ravel()); c = me.color_attributes.new("tint", "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", np.hstack([np.array(s.C, np.float32), np.ones((len(s.C), 1), np.float32)]).ravel()); return K.add("m", me, m, None, False)


def glow(name, c, p): m = K.mat(name, (0, 0, 0), emit=c, power=p); return fog(m, 4200)


def dots(P, r, m, sub=1):
    """thousands of small lamps in one mesh"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); v = np.array([q.co[:] for q in bm.verts]); f = np.array([[q.index for q in t.verts] for t in bm.faces]); bm.free(); P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); V = (v[None] * r[:, None, None] + P[:, None]).reshape(-1, 3); F = (f[None] + (np.arange(len(P)) * len(v))[:, None, None]).reshape(-1, 3); me = bpy.data.meshes.new("d"); me.from_pydata(V.tolist(), [], F.tolist()); return K.add("d", me, m, None, False)


def city(R=2900, seed=4):
    rd = random.Random(seed); B, RF = Mesh(), Mesh(); gx, gy = [], []; x = -R
    while x < R: gx.append((x, rd.choice((9, 9, 9, 22)))); x += rd.uniform(62, 120)
    y = -R
    while y < R: gy.append((y, rd.choice((9, 9, 10, 24)))); y += rd.uniform(70, 150)
    TR = []
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            x0, x1, y0, y1 = gx[i][0] + gx[i][1] / 2 + 3, gx[i + 1][0] - gx[i + 1][1] / 2 - 3, gy[j][0] + gy[j][1] / 2 + 3, gy[j + 1][0] - gy[j + 1][1] / 2 - 3; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d = math.hypot(cx, cy)
            if d > R or (cy < -1450): continue
            if rd.random() < .075:                                       # a park
                for _ in range(46): TR.append((rd.uniform(x0, x1), rd.uniform(y0, y1), rd.uniform(3.2, 6)))
                continue
            cen = math.exp(-((cx - 130) ** 2 + (cy - 420) ** 2) / 420 ** 2) + .8 * math.exp(-((cx + 480) ** 2 + (cy - 900) ** 2) / 380 ** 2); nx = max(1, round((x1 - x0) / rd.uniform(17, 28))); ny = max(1, round((y1 - y0) / rd.uniform(17, 27))); wx, wy = (x1 - x0) / nx, (y1 - y0) / ny
            if cen > .45 and rd.random() < .5: nx, ny = max(1, nx // 2), max(1, ny // 2); wx, wy = (x1 - x0) / nx, (y1 - y0) / ny
            for a in range(nx):
                for b in range(ny):
                    if 0 < a < nx - 1 and 0 < b < ny - 1 and rd.random() < .35: TR.append((x0 + (a + .5) * wx, y0 + (b + .5) * wy, rd.uniform(3, 5))); continue
                    fl = rd.choice((2, 3, 3, 4, 4, 5, 6)) + (rd.random() < .10) * rd.randint(3, 8) + int(rd.random() < cen * .85) * rd.randint(6, 30) * (cen > .25); h = fl * 3.2 + .9; w, e = wx * rd.uniform(.74, .93), wy * rd.uniform(.74, .93); c = (x0 + (a + .5) * wx, y0 + (b + .5) * wy); t = (rd.random(), rd.random() ** 1.5, rd.random())
                    B.box(c, w, e, 0, h, 0, t)
                    if fl > 14: B.box(c, w * .7, e * .7, h, h + rd.randint(2, 4) * 3.2, 0, t); RF.box(c, .5, .5, h, h + rd.uniform(14, 24), 0)
                    if d < 1500:
                        RF.box((c[0], c[1]), w * 1.02, e * 1.02, h, h + .18, 0); q = (c[0] + rd.uniform(-.25, .25) * w, c[1] + rd.uniform(-.25, .25) * e); RF.box(q, 3.4, 4.2, h, h + 2.7, 0); RF.box((q[0] + 3.6, q[1]), 1.7, 1.7, h + .9, h + 2.5, 0)
    B.make(wall_mat()); RF.make(fog(K.mat("roof", (.17, .165, .16), .9)))
    # ground: dark asphalt with warm pools of street light
    g = K.mat("ground", (.030, .029, .030), .8); N, L = g.node_tree.nodes, g.node_tree.links; P = N["Principled BSDF"]; ge = N.new("ShaderNodeNewGeometry"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .035; n.inputs["Detail"].default_value = 2; L.new(ge.outputs["Position"], n.inputs["Vector"]); P.inputs["Emission Color"].default_value = (1.0, .50, .18, 1); L.new(rng(N, L, n.outputs[0], .35, .70, .05, .20), P.inputs["Emission Strength"]); fog(g); me = bpy.data.meshes.new("g"); e = 9000; me.from_pydata([(-e, -e, 0), (e, -e, 0), (e, e, 0), (-e, e, 0)], [], [(0, 1, 2, 3)]); K.add("g", me, g, None, False)
    # street lamps, traffic
    LA, LW = [], []
    for (x, w) in gx:
        for y in np.arange(-1450, R, 34 if w < 15 else 27):
            if math.hypot(x, y) < R: (LW if w > 15 else LA).extend([(x + s * (w / 2 + .5), y, 8.5) for s in ((-1, 1) if w > 15 else (1,))])
    for (y, w) in gy:
        if y < -1450: continue
        for x in np.arange(-R, R, 34 if w < 15 else 27):
            if math.hypot(x, y) < R: (LW if w > 15 else LA).extend([(x, y + s * (w / 2 + .5), 8.5) for s in ((-1, 1) if w > 15 else (1,))])
    dots(LA, .55, glow("lampa", (1.0, .48, .14), 15)); dots(LW, .70, glow("lampw", (1.0, .80, .56), 20)); hw, tl = glow("headl", (1.0, .93, .78), 14), glow("taill", (1.0, .05, .02), 4)
    for ax, G in ((0, gx), (1, gy)):
        for (p, w) in G:
            for sgn in (1, -1):
                lanes = (1.9, 5.2, 8.4) if w > 15 else (2.0,); Q = []
                for la in lanes:
                    z = -R - 300
                    while z < R + 300: z += rd.expovariate(1 / (22 if w > 15 else 48)) + 6; o = p + sgn * la * (1 if ax == 1 else -1); Q += [(o - .7, z, .8), (o + .7, z, .8)] if ax == 0 else [(z, o - .7, .8), (z, o + .7, .8)]
                Q = [q for q in Q if math.hypot(q[0], q[1]) < R and q[1] > -1450]
                if not Q: continue
                v = rd.uniform(9, 15) * sgn; toward = (ax == 0 and sgn < 0) or (ax == 1 and (sgn > 0) == (p % 2 > 1)); ob = dots(Q, .42, hw if toward else tl)
                for f in (0, LEN): ob.location[1 - ax] = v * f / FPS; ob.keyframe_insert("location", frame=f)
    # trees: soft dark crowns
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); [setattr(q, "co", q.co * (1 + .22 * math.sin(9 * q.co.x + 4 * q.co.y) * math.sin(8 * q.co.z + 5 * q.co.y))) for q in bm.verts]; me = bpy.data.meshes.new("t"); bm.to_mesh(me); bm.free(); me.materials.append(fog(K.mat("leaf", (.030, .055, .020), .9, emit=(.35, .30, .08), power=.05)))
    for (x, y, r) in TR:
        if math.hypot(x, y) < 1500: o = bpy.data.objects.new("t", me); K.col.objects.link(o); o.location = (x, y, r * 1.15); o.scale = (r, r, r * rd.uniform(.8, 1.05)); o.rotation_euler[2] = rd.uniform(0, 6)
    # red aviation lamps on the towers
    dots(sorted({(round(p[0]), round(p[1]), round(p[2])) for p in RF.V if p[2] > 104})[::4], .8, glow("avi", (1.0, .04, .02), 10))


# ── the chakra: gold, thin, sharp ─────────────────────────────────────────────────────────────────────
def chakra(R=30.0):
    root = K.empty(); spin = K.empty(root); gold = K.mat("gold", (1.0, .44, .065), .24, 1.0, bump=.05, bscale=1.6, dirt=.35); deep = K.mat("gold2", (.88, .33, .035), .34, 1.0, bump=.06, bscale=2.2, dirt=.45); lit = K.mat("goldlit", (0, 0, 0), emit=(1.0, .40, .05), power=9)
    circ = lambda r, n=180: [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]; pol = lambda r, a: (r * math.cos(a), r * math.sin(a))
    nb = 36; teeth = []                                                   # curved blades
    for i in range(nb):
        a = 2 * math.pi * i / nb; d = 2 * math.pi / nb
        for q in np.linspace(0, 1, 9): teeth.append(pol(R * (.905 + .115 * q ** 1.6), a + d * (.02 + .80 * q)))
        for q in np.linspace(.12, 1, 5): teeth.append(pol(R * (1.02 - .115 * q), a + d * (.82 + .17 * q ** .6)))
    K.plate([teeth, circ(R * .80)], R * .035, gold, R * .006, parent=spin); K.plate([circ(R * .785), circ(R * .735)], R * .06, deep, R * .010, parent=spin)
    for r, w in ((.855, .006), (.76, .005), (.325, .006)): K.lathe([(R * r - R * w, 0), (R * r, R * .034 if r < .8 else R * .020), (R * r + R * w, 0), (R * r, -R * (.034 if r < .8 else .020)), (R * r - R * w, 0)], lit, 180, spin)
    for i in range(16):                                                   # petal spokes
        a = 2 * math.pi * i / 16; P = []
        for q in np.linspace(0, 1, 15): P.append((lerp(.26, .745, q), .008 + .040 * math.sin(math.pi * min(1, q * 1.02)) ** 1.3 * (1.15 - .5 * q)))
        L_ = [(x, y) for x, y in P] + [(x, -y) for x, y in reversed(P)]; K.plate([[(R * (x * math.cos(a) - y * math.sin(a)), R * (x * math.sin(a) + y * math.cos(a))) for x, y in L_]], R * .030, gold, R * .006, parent=spin)
    K.plate([circ(R * .30), circ(R * .15)], R * .07, deep, R * .012, parent=spin)
    for i in range(24): a = 2 * math.pi * i / 24; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=R * .014); me = bpy.data.meshes.new("s"); b.to_mesh(me); b.free(); o = K.add("s", me, gold, spin); o.location = (*pol(R * .76, a + .13), R * .030)
    for i in range(12): a = 2 * math.pi * i / 12; K.plate([[(R * (.222 * math.cos(a) + .050 * math.cos(q) * math.cos(a) - .024 * math.sin(q) * math.sin(a)), R * (.222 * math.sin(a) + .050 * math.cos(q) * math.sin(a) + .024 * math.sin(q) * math.cos(a))) for q in np.linspace(0, 2 * math.pi, 28, endpoint=False)]], R * .022, gold, R * .007, (0, 0, R * .038), parent=spin)
    K.lathe([(.0001, R * .085), (R * .05, R * .080), (R * .10, R * .055), (R * .145, R * .02), (R * .15, -R * .02), (R * .10, -R * .055), (.0001, -R * .085)], gold, 120, spin)
    for n_, (ra, ln_, sp_) in enumerate(((1.10, 2.3, 2.6), (1.16, 1.7, -1.9), (1.055, 1.4, 3.9))):
        ho = K.empty(root); a_ = K.lathe([(R * ra - .22, 0), (R * ra, .22), (R * ra + .22, 0), (R * ra, -.22), (R * ra - .22, 0)], None, 140, ho, a1=ln_); m = bpy.data.materials.new("arc"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], x.inputs[0]); an = mth(N, L, "ARCTAN2", x.outputs[1], x.outputs[0]); an = mth(N, L, "WRAP", an, 2 * math.pi, 0.0); f_ = mth(N, L, "DIVIDE", an, ln_); f_ = f_ if sp_ > 0 else mth(N, L, "SUBTRACT", 1.0, f_); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .42, .06, 1); L.new(mth(N, L, "MULTIPLY", mth(N, L, "POWER", mth(N, L, "MAXIMUM", f_, 0.0), 3.0), 14.0), em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; a_.data.materials.append(m)
        for f in (-1, LEN + 1): ho.rotation_euler = (.05 * (n_ - 1), .04 * n_, n_ * 2.1 + sp_ * f / FPS); ho.keyframe_insert("rotation_euler", frame=f)
    root.location = CH
    for f in range(-1, LEN + 2):
        t = f / FPS; q = sm((t - 1.15) / 1.0); root.rotation_euler = (lerp(math.radians(83), math.radians(44), q), 0, math.radians(lerp(-16, 0, q))); root.keyframe_insert("rotation_euler", frame=f); spin.rotation_euler = (0, 0, 1.15 * t + .9 * max(0, t - 1.1) ** 2 if t < 2.6 else 1.15 * t + .9 * 2.25 + 2.7 * (t - 2.6)); spin.keyframe_insert("rotation_euler", frame=f); k = 1 + .10 * math.exp(-((t - T_OPEN) / .16) ** 2); k *= lerp(1, 2.3, sm((t - 1.1) / 1.7)); root.scale = (k,) * 3; root.keyframe_insert("scale", frame=f)
    key(lit.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], [(0, 5), (1.2, 6), (T_OPEN, 40), (2.4, 16), (LEN / FPS, 12)])
    c = CH
    K.area(c + Vector((-60, -75, 45)), c, 60, 60, 62000, (1, .80, .52)); K.area(c + Vector((75, -50, 20)), c, 25, 70, 60000, (.35, .58, 1)); K.area(c + Vector((10, 50, 70)), c, 80, 30, 90000, (1, .70, .35)); K.area(c + Vector((0, -70, -60)), c, 70, 20, 34000, (1, .55, .22))
    p = bpy.data.lights.new("cl", "POINT"); p.color = (1, .62, .22); p.shadow_soft_size = 24; o = bpy.data.objects.new("cl", p); K.col.objects.link(o); o.location = c - Vector((0, 0, 20))
    for t, e in ((0, 5e5), (1.3, 7e5), (T_OPEN, 9e6), (2.6, 3e6), (LEN / FPS, 2.4e6)): p.energy = e; p.keyframe_insert("energy", frame=t * FPS)


# ── the shield ─────────────────────────────────────────────────────────────────────────────────────────
def hexgrid():
    """geodesic cells (the dual of an icosphere) as one thin wire mesh on the dome"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); bm.faces.ensure_lookup_table(); C = [f.calc_center_median().normalized() for f in bm.faces]; E = [(e.link_faces[0].index, e.link_faces[1].index) for e in bm.edges]; bm.free(); cv = bpy.data.curves.new("hx", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = .55; cv.bevel_resolution = 1
    for a, b in E:
        if C[a].z < .12 or C[b].z < .12: continue
        s = cv.splines.new("POLY"); s.points.add(1); s.points[0].co = (*(C[a] * DR), 1); s.points[1].co = (*(C[b] * DR), 1)
    o = bpy.data.objects.new("hx", cv); K.col.objects.link(o); o.location = DC; return o


def shield():
    ZT = math.radians(82)
    def mk(kind):
        m = bpy.data.materials.new("sh" + kind); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); nv = node(N, "ShaderNodeVectorMath", operation="NORMALIZE"); L.new(tc.outputs["Object"], nv.inputs[0]); s = N.new("ShaderNodeSeparateXYZ"); L.new(nv.outputs[0], s.inputs[0]); th = mth(N, L, "ARCCOSINE", s.outputs[2])
        fr = N.new("ShaderNodeValue"); key(fr.outputs[0], [(0, -.5), (T_OPEN, -.12)] + [(T_OPEN + (T_FULL - T_OPEN) * i / 12, -.12 + (ZT + .22) * sm(i / 12)) for i in range(1, 13)]); d = mth(N, L, "SUBTRACT", fr.outputs[0], th); on = rng(N, L, d, 0, .05); front = mth(N, L, "MULTIPLY", mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", mth(N, L, "ABSOLUTE", d), -26.0)), 1.0)
        # ripples from the place of the hit
        dp = node(N, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(nv.outputs[0], dp.inputs[0]); dp.inputs[1].default_value = HITDIR; ha = mth(N, L, "ARCCOSINE", mth(N, L, "MINIMUM", dp.outputs["Value"], .99999)); rp = None
        for dly, am in ((0, 1.0), (.20, .7), (.42, .45)):
            rv = N.new("ShaderNodeValue"); key(rv.outputs[0], [(0, -1), (T_HIT + dly - .03, -1), (T_HIT + dly, 0), (T_HIT + dly + 2.2, 1.55)]); w = mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", mth(N, L, "POWER", mth(N, L, "MULTIPLY", mth(N, L, "SUBTRACT", ha, rv.outputs[0]), 24.0), 2.0), -1.0)); w = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", w, am), rng(N, L, rv.outputs[0], 0, 1.25, 1.0, 0.0)); rp = w if rp is None else mth(N, L, "ADD", rp, w)
        near = N.new("ShaderNodeValue"); key(near.outputs[0], [(0, 0), (T_HIT - .03, 0), (T_HIT + .04, 1.0), (T_HIT + .9, .25), (LEN / FPS + .2, .12)]); spot = mth(N, L, "MULTIPLY", mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", ha, -7.0)), near.outputs[0]); base = rng(N, L, th, .55, 1.45, 1.0, .35)
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; edge = mth(N, L, "POWER", lw.outputs["Facing"], 3.2); lit = mth(N, L, "MULTIPLY", on, base)
        if kind == "film": I = mth(N, L, "ADD", mth(N, L, "MULTIPLY", lit, mth(N, L, "MULTIPLY_ADD", edge, .30, .004)), mth(N, L, "ADD", mth(N, L, "MULTIPLY", front, 1.3), mth(N, L, "ADD", mth(N, L, "MULTIPLY", rp, .55), mth(N, L, "MULTIPLY", spot, 1.1))))
        else: I = mth(N, L, "ADD", mth(N, L, "MULTIPLY", lit, mth(N, L, "MULTIPLY_ADD", edge, .9, .20)), mth(N, L, "ADD", mth(N, L, "MULTIPLY", front, 5.0), mth(N, L, "ADD", mth(N, L, "MULTIPLY", rp, 3.0), mth(N, L, "MULTIPLY", spot, 5.0))))
        I = mth(N, L, "MULTIPLY", I, rng(N, L, mth(N, L, "ADD", fr.outputs[0], 0), -.13, -.05)); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, .40, .055, 1); L.new(I, em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; return m
    o = K.lathe([(max(DR * math.sin(ZT * i / 90), .0001), DR * math.cos(ZT * i / 90)) for i in range(91)], mk("film"), 200); o.location = DC; h = hexgrid(); h.data.materials.append(mk("wire"))
    for q in (o, h):
        for a in ("diffuse", "glossy", "shadow", "transmission"): setattr(q, "visible_" + a, False)


# ── the missile: stopped on the shield, high above the city ───────────────────────────────────────────
def missile():
    dr = Vector((.42, .05, .90)).normalized(); SP = 430.0; root = K.empty(); X = (0, math.pi / 2, 0); skin = K.mat("msk", (.34, .35, .36), .35, .6); fire = K.mat("mfire", (0, 0, 0), emit=(1, .42, .10), power=60); core = K.mat("mcore", (0, 0, 0), emit=(1, .80, .48), power=160); s = 2.4
    K.lathe([(.0001, 0), (.25 * s, -1.1 * s), (.42 * s, -2.4 * s), (.45 * s, -3.4 * s), (.45 * s, -9.0 * s), (.36 * s, -9.3 * s), (.0001, -9.3 * s)], skin, 48, root)
    for i in range(4): K.box((1.9 * s, .06 * s, 1.4 * s), (.9 * s * math.cos(i * math.pi / 2), .9 * s * math.sin(i * math.pi / 2), -8.3 * s), skin, .02, (0, 0, i * math.pi / 2), root)
    K.lathe([(.30 * s, -9.3 * s), (.55 * s, -11 * s), (.34 * s, -14 * s), (.0001, -19 * s)], core, 32, root); K.lathe([(.42 * s, -9.4 * s), (1.0 * s, -12 * s), (.7 * s, -17 * s), (.0001, -27 * s)], fire, 32, root); root.rotation_euler = (-dr).to_track_quat("Z", "Y").to_euler()
    gone = T_HIT
    for f in range(-1, LEN + 2): t = f / FPS; root.location = HIT + dr * SP * max(0, gone - t); root.keyframe_insert("location", frame=f)
    for o in [o for o in bpy.data.objects if o.parent == root]:
        for f, h in ((0, True), (int(1.2 * FPS), False), (int(math.ceil(gone * FPS)), True)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
    # glowing trail along its path: bright behind the missile, fading with age, gone soon after the hit
    L0 = 900; q = K.lathe([(1.2, 0), (2.6, 80), (4.6, 400), (7.5, L0)], None, 24); q.location = HIT; q.rotation_euler = dr.to_track_quat("Z", "Y").to_euler(); m = bpy.data.materials.new("trail"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], z.inputs[0]); hd = N.new("ShaderNodeValue"); key(hd.outputs[0], [(0, SP * gone), (gone, 0), (gone + 2, -SP * 1.1)]); ag = mth(N, L, "SUBTRACT", z.outputs[2], hd.outputs[0]); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .06; no.inputs["Detail"].default_value = 5; L.new(tc.outputs["Object"], no.inputs[0]); I = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", rng(N, L, ag, 20, 34), mth(N, L, "EXPONENT", mth(N, L, "DIVIDE", ag, -170.0))), rng(N, L, no.outputs[0], .3, .7, .35, 1.0)); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; I = mth(N, L, "MULTIPLY", I, mth(N, L, "POWER", mth(N, L, "SUBTRACT", 1.0, lw.outputs["Facing"]), 2.0)); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .55, .26, 1); L.new(mth(N, L, "MULTIPLY", I, 5.0), em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; q.data.materials.append(m)
    # the burst: a short flash, sparks that slide off the dome, a little glowing smoke
    fl = bpy.data.lights.new("fl", "POINT"); fl.color = (1, .78, .50); fl.shadow_soft_size = 12; o = bpy.data.objects.new("fl", fl); K.col.objects.link(o); o.location = HIT + HITDIR * 14
    for t, e in ((0, 0), (gone - .04, 0), (gone + .03, 1.3e7), (gone + .25, 4e6), (gone + .8, 3e5), (gone + 1.4, 0)): fl.energy = e; fl.keyframe_insert("energy", frame=t * FPS)
    rd = np.random.default_rng(3); n = 760; up = np.array(HITDIR); dv = rd.normal(size=(n, 3)); dv -= (dv @ up)[:, None] * up * np.where(dv @ up < 0, 1.6, .3)[:, None]; dv /= np.linalg.norm(dv, axis=1)[:, None]; sp = rd.gamma(2.2, 42, n); life = rd.uniform(.45, 1.25, n); mt = K.mat("spark", (0, 0, 0), emit=(1, .50, .15), power=26); mt.cycles.emission_sampling = "NONE"
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); me = bpy.data.meshes.new("sp"); bm.to_mesh(me); bm.free(); me.materials.append(mt)
    for i in range(n):
        o = bpy.data.objects.new("sp", me); K.col.objects.link(o); pos = lambda a: Vector(HIT) + Vector((up * 3 + dv[i] * sp[i] * (1 - math.exp(-2.1 * a)) / 2.1 * 1.0).tolist()) + Vector((0, 0, -16 * a * a)); f0 = int(gone * FPS)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=f0)
        for f in range(f0 + 1, min(LEN + 2, f0 + int(life[i] * FPS) + 2)):
            a = (f / FPS - gone); p, v = pos(a), pos(a + .02) - pos(a); k = max(0, 1 - a / life[i]) ** .7; o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = v.to_track_quat("Z", "Y"); o.scale = (.34 * k, .34 * k, (.5 + v.length / .02 * .040) * k); [o.keyframe_insert(c, frame=f) for c in ("location", "rotation_quaternion", "scale")]
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); me = bpy.data.meshes.new("fb"); bm.to_mesh(me); bm.free(); m = bpy.data.materials.new("fb"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.7; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = .62; L.new(tc.outputs["Object"], no.inputs[0]); ln = node(N, "ShaderNodeVectorMath", operation="LENGTH"); L.new(tc.outputs["Object"], ln.inputs[0]); den = mth(N, L, "MULTIPLY", rng(N, L, mth(N, L, "MULTIPLY_ADD", no.outputs[0], 1.15, mth(N, L, "MULTIPLY", ln.outputs["Value"], -.85)), .02, .42), 1.0); dk = N.new("ShaderNodeValue"); key(dk.outputs[0], [(0, 0), (gone - .03, 0), (gone + .03, .22), (gone + .5, .05), (gone + 1.3, .012), (gone + 2.2, 0)]); ek = N.new("ShaderNodeValue"); key(ek.outputs[0], [(0, 0), (gone - .03, 0), (gone + .03, 9), (gone + .22, 1.5), (gone + .7, .03), (gone + 1.1, 0)]); pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (.5, .45, .42, 1); pv.inputs["Emission Color"].default_value = (1, .48, .14, 1); L.new(mth(N, L, "MULTIPLY", den, dk.outputs[0]), pv.inputs["Density"]); L.new(mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", den, den), ek.outputs[0]), pv.inputs["Emission Strength"]); L.new(pv.outputs[0], out.inputs[1]); o = K.add("fb", me, m); o.location = HIT + HITDIR * 10
    for t, r in ((0, .01), (gone - .03, .01), (gone + .03, 14), (gone + .2, 30), (gone + .6, 42), (gone + 2.2, 58)): o.scale = (r,) * 3; o.keyframe_insert("scale", frame=t * FPS)


def spline(K_, t):
    """monotone cubic through the camera keys"""
    T = [k[0] for k in K_]; Y = np.array([k[1:] for k in K_], float); t = min(max(t, T[0]), T[-1]); i = min(max(np.searchsorted(T, t, "right") - 1, 0), len(T) - 2); h = np.diff(T); D = np.diff(Y, axis=0) / h[:, None]; M = np.zeros_like(Y); M[0], M[-1] = D[0] * .6, D[-1] * .6
    for j in range(1, len(T) - 1): s = D[j - 1] * D[j] > 0; M[j] = np.where(s, 2 * D[j - 1] * D[j] / np.where(s, D[j - 1] + D[j], 1), 0)
    q = (t - T[i]) / h[i]; return (2 * q ** 3 - 3 * q * q + 1) * Y[i] + (q ** 3 - 2 * q * q + q) * h[i] * M[i] + (-2 * q ** 3 + 3 * q * q) * Y[i + 1] + (q ** 3 - q * q) * h[i] * M[i + 1]


z = CH.z
CAM = {"open": {True: [(0, -20, -108, z - 16, 0, 0, z - 4, 30), (.95, -12, -136, z - 19, 0, 0, z - 5, 30), (2.75, 20, -1010, 250, 0, 0, 268, 28), (LEN / FPS, 44, -1110, 236, 0, 0, 268, 28)],
                False: [(0, -20, -100, z - 12, 0, 0, z - 2, 30), (.95, -10, -122, z - 16, 0, 0, z - 3, 30), (2.75, 30, -900, 240, 0, 0, 268, 28), (LEN / FPS, 70, -1000, 226, 0, 0, 262, 28)]}}


def build():
    world(); city(); chakra(); shield(); missile(); cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); K.col.objects.link(cam); S.camera = cam; cam.rotation_mode = "QUATERNION"; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36 if TALL else 20.25; cd.clip_start = 1; cd.clip_end = 12000
    for f in range(-1, LEN + 2): v = spline(CAM[A.shot][TALL], f / FPS); p, l = Vector(v[:3]), Vector(v[3:6]); cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat("-Z", "Y"); cd.lens = v[6]; [cam.keyframe_insert(c, frame=f) for c in ("location", "rotation_quaternion")]; cd.keyframe_insert("lens", frame=f)


def linear():
    for a in bpy.data.actions:
        for c in [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]:
            for k in c.keyframe_points: k.interpolation = "CONSTANT" if c.data_path == "hide_render" else "LINEAR"


def bloom(p):
    """light spills softly around lamps, gold and the flash, as in a real night photo"""
    i = cv2.imread(p).astype(np.float32) / 255; h = i.shape[0]; b = np.clip(i.max(2, keepdims=True) - .62, 0, 1) / .38 * i; o = i.copy()
    for s, k in ((h * .004, .30), (h * .014, .26), (h * .045, .22)): o = 1 - (1 - np.clip(o, 0, 1)) * (1 - np.clip(cv2.GaussianBlur(b, (0, 0), s) * k, 0, 1))
    cv2.imwrite(p[:-4] + ".jpg", (np.clip(o, 0, 1) * 255 + np.random.default_rng(0).uniform(0, 1, o.shape)).astype(np.uint8), [1, 95]); os.remove(p)


t0 = time.time(); build(); linear(); print("built", round(time.time() - t0), "s", flush=True); S.render.engine = "CYCLES"; cy = S.cycles; cy.device = "CPU"; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.max_bounces = 3; cy.transparent_max_bounces = 40; cy.sample_clamp_indirect = 3; cy.sample_clamp_direct = 30; cy.caustics_reflective = cy.caustics_refractive = False; cy.volume_max_steps = 128; r = S.render
r.resolution_x, r.resolution_y = (1080, 1920) if TALL else (1920, 1080); r.resolution_percentage = A.pct; r.use_motion_blur = True; r.motion_blur_shutter = .45; r.use_persistent_data = True; r.fps = FPS; r.image_settings.file_format = "PNG"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Punchy"; S.view_settings.exposure = .85; S.frame_start, S.frame_end = 0, LEN - 1
F = [int(x) for x in A.frames.split(",")] if A.frames else [f for f in range(LEN) if f % int(A.part.split("/")[1]) == int(A.part.split("/")[0])]; os.makedirs(A.out, exist_ok=True)
for f in F: t0 = time.time(); S.frame_set(f); r.filepath = f"{A.out}/f{f:04d}.png"; bpy.ops.render.render(write_still=True); bloom(r.filepath); print("frame", f, round(time.time() - t0), "s", flush=True)
