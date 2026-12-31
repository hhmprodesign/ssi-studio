"""DRDO HEAUV under water in 3D (Blender / Cycles), modelled from the PIB photo of 25 Dec 2026. 1 unit = 1 m, the robot swims towards +x.
usage: blender_sub.py --shot open --aspect 9:16|16:9 --len N --frames 0,40 | --part k/n [--pct 60 --samples 32 --out DIR]"""
import os, sys, math, random, argparse, time
import numpy as np, bpy, bmesh
from mathutils import Vector, noise as mn
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import blkit as K
ap = argparse.ArgumentParser()
for k, v, t in (("shot", "open", str), ("aspect", "9:16", str), ("frames", "", str), ("part", "", str), ("len", 390, int), ("pct", 60, int), ("samples", 32, int), ("out", "/tmp/sub", str)): ap.add_argument("--" + k, default=v, type=t)
A = ap.parse_args(); LEN, TALL = A.len, A.aspect == "9:16"; FPS = 30
S = K.start(); lerp = lambda a, b, q: a + (b - a) * q
BED = -5.2 if A.shot in ('side', 'scan') else -7.5                                                      # sea floor below the robot
SUN = Vector((.32, .22 if A.shot == "open" else -.30, 1)).normalized()


def node(N, t, **kw): n = N.new(t); [setattr(n, k, v) for k, v in kw.items()]; return n


# ── water: one colour for "far away" in every direction, used by the world and by the fog ───────────────
def water_group():
    g = bpy.data.node_groups.new("water", "ShaderNodeTree"); g.interface.new_socket("Dir", in_out="INPUT", socket_type="NodeSocketVector"); g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor"); N, L = g.nodes, g.links; i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    s = N.new("ShaderNodeSeparateXYZ"); L.new(i.outputs[0], s.inputs[0]); m = N.new("ShaderNodeMapRange"); m.inputs["From Min"].default_value = -1; L.new(s.outputs[2], m.inputs[0]); r = N.new("ShaderNodeValToRGB"); E = r.color_ramp.elements; r.color_ramp.interpolation = "B_SPLINE"
    E[0].position, E[0].color = 0, (.0008, .009, .020, 1); E[1].position, E[1].color = 1, (.16, .60, .66, 1)
    for p, c in ((.40, (.0015, .020, .042)), (.52, (.003, .050, .092)), (.68, (.010, .125, .190)), (.84, (.045, .30, .38))): e = E.new(p); e.color = (*c, 1)
    L.new(m.outputs[0], r.inputs[0]); L.new(r.outputs[0], o.inputs[0]); return g


WG = water_group(); FOG = dict(scan=34.0, role=24.0, threat=30.0, mines=20.0, patrol=22.0, side=20.0, cruise=19.0, sonar=19.0).get(A.shot, 15.0)


def fog(m, near=0.0):
    """water between the camera and the surface: colours fade (red first), then only blue is left"""
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; cd = N.new("ShaderNodeCameraData"); a = node(N, "ShaderNodeMath", operation="DIVIDE"); a.inputs[1].default_value = -FOG; L.new(cd.outputs["View Distance"], a.inputs[0])
    e = node(N, "ShaderNodeMath", operation="EXPONENT"); L.new(a.outputs[0], e.inputs[0]); f = node(N, "ShaderNodeMath", operation="SUBTRACT"); f.inputs[0].default_value = 1; L.new(e.outputs[0], f.inputs[1]); g = N.new("ShaderNodeNewGeometry"); v = node(N, "ShaderNodeVectorMath", operation="SCALE"); v.inputs["Scale"].default_value = -1; L.new(g.outputs["Incoming"], v.inputs[0])
    w = N.new("ShaderNodeGroup"); w.node_tree = WG; L.new(v.outputs[0], w.inputs[0]); em = N.new("ShaderNodeEmission"); em.name = "fogem"; L.new(w.outputs[0], em.inputs[0]); lp = N.new("ShaderNodeLightPath"); mu = node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(f.outputs[0], mu.inputs[0]); L.new(lp.outputs["Is Camera Ray"], mu.inputs[1]); x = N.new("ShaderNodeMixShader"); L.new(mu.outputs[0], x.inputs[0]); L.new(s, x.inputs[1]); L.new(em.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); return m


def drive(sock, per_sec, start=0.0):
    sock.default_value = start; sock.keyframe_insert("default_value", frame=0); sock.default_value = start + per_sec * LEN / FPS; sock.keyframe_insert("default_value", frame=LEN)


def world():
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; b = N["Background"]; t = N.new("ShaderNodeTexCoord"); g = N.new("ShaderNodeGroup"); g.node_tree = WG; L.new(t.outputs["Generated"], g.inputs[0])
    # the bright moving surface, seen from below
    s = N.new("ShaderNodeSeparateXYZ"); L.new(t.outputs["Generated"], s.inputs[0]); mx = node(N, "ShaderNodeMath", operation="MAXIMUM"); mx.inputs[1].default_value = .12; L.new(s.outputs[2], mx.inputs[0]); c = N.new("ShaderNodeCombineXYZ")
    for i in (0, 1): d = node(N, "ShaderNodeMath", operation="DIVIDE"); L.new(s.outputs[i], d.inputs[0]); L.new(mx.outputs[0], d.inputs[1]); L.new(d.outputs[0], c.inputs[i])
    n = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); n.inputs["Scale"].default_value = 4.6; n.inputs["Detail"].default_value = 3; n.inputs["Distortion"].default_value = .6; n.noise_type = "RIDGED_MULTIFRACTAL"; n.normalize = True; drive(n.inputs["W"], .22); L.new(c.outputs[0], n.inputs["Vector"]); r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .30; r.inputs["From Max"].default_value = .85; r.interpolation_type = "SMOOTHSTEP"; L.new(n.outputs[0], r.inputs[0])
    h = N.new("ShaderNodeMapRange"); h.inputs["From Min"].default_value = .30; h.inputs["From Max"].default_value = .80; h.interpolation_type = "SMOOTHSTEP"; L.new(s.outputs[2], h.inputs[0]); q = node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(r.outputs[0], q.inputs[0]); L.new(h.outputs[0], q.inputs[1])
    ad = node(N, "ShaderNodeMix", data_type="RGBA", blend_type="ADD", clamp_factor=False); ad.inputs[7].default_value = (.75, 1.0, .95, 1); L.new(q.outputs[0], ad.inputs[0]); L.new(g.outputs[0], ad.inputs[6]); L.new(ad.outputs[2], b.inputs[0]); b.inputs[1].default_value = 1.0


# ── light, with moving caustics: a patterned sheet above that only shadows can see ─────────────────────────
def lights():
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 9.0; d.angle = .010; d.color = (.80, 1.0, .97); o = bpy.data.objects.new("sun", d); K.col.objects.link(o); o.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
    me = bpy.data.meshes.new("gobo"); e = 130; me.from_pydata([(-e, -e, 9), (e, -e, 9), (e, e, 9), (-e, e, 9)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("gobo", me); K.col.objects.link(g)
    for a in ("camera", "diffuse", "glossy", "transmission", "volume_scatter"): setattr(g, "visible_" + a, False)
    m = bpy.data.materials.new("gobo"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tr = N.new("ShaderNodeBsdfTransparent"); L.new(tr.outputs[0], out.inputs[0]); ge = N.new("ShaderNodeNewGeometry")
    dn = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); dn.inputs["Scale"].default_value = .7; drive(dn.inputs["W"], .35); L.new(ge.outputs["Position"], dn.inputs["Vector"]); sc = node(N, "ShaderNodeVectorMath", operation="SCALE"); sc.inputs["Scale"].default_value = 1.3; L.new(dn.outputs["Color"], sc.inputs[0]); ad = node(N, "ShaderNodeVectorMath", operation="ADD"); L.new(ge.outputs["Position"], ad.inputs[0]); L.new(sc.outputs[0], ad.inputs[1]); P = []
    for sca, sp, st in ((1.15, .55, 0), (1.9, -.42, 7.0)):
        v = node(N, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="SMOOTH_F1"); v.inputs["Scale"].default_value = sca; v.inputs["Smoothness"].default_value = .35; tz = node(N, "ShaderNodeVectorMath", operation="ADD"); z = tz.inputs[1]; z.default_value = (0, 0, st); z.keyframe_insert("default_value", frame=0); z.default_value = (0, 0, st + sp * LEN / FPS); z.keyframe_insert("default_value", frame=LEN); L.new(ad.outputs[0], tz.inputs[0]); L.new(tz.outputs[0], v.inputs["Vector"]); pw = node(N, "ShaderNodeMath", operation="POWER"); pw.inputs[1].default_value = 3.0; L.new(v.outputs["Distance"], pw.inputs[0]); P.append(pw.outputs[0])
    su = node(N, "ShaderNodeMath", operation="ADD"); L.new(P[0], su.inputs[0]); L.new(P[1], su.inputs[1]); r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .22; r.inputs["From Max"].default_value = 1.05; r.inputs["To Min"].default_value = .38; r.inputs["To Max"].default_value = 2.8; r.interpolation_type = "SMOOTHERSTEP"; L.new(su.outputs[0], r.inputs[0]); L.new(r.outputs[0], tr.inputs[0]); me.materials.append(m)


# ── the robot ───────────────────────────────────────────────────────────────────────────────────────────────
def robot():
    root = K.empty(); body = K.empty(root); R = .5; L_ = 9.75; x0 = -L_ / 2; X = (0, math.pi / 2, 0)
    org = K.mat("orange", (.86, .085, .003), .24, coat=.6, dirt=.22, bump=.006, bscale=3); blk = K.mat("panel", (.010, .011, .013), .42, coat=.12, bump=.02, bscale=40); wht = K.mat("frame", (.62, .63, .60), .45); dk = K.mat("dark", (.014, .015, .017), .55); stl = K.mat("steel", (.55, .56, .57), .28, 1.0); gry = K.mat("grey", (.42, .43, .42), .5); red = K.mat("red", (.55, .03, .02), .4); yel = K.mat("yel", (.72, .48, .02), .4); grn = K.mat("green", (.01, .30, .07), .12, emit=(.02, .9, .25), power=1.6, coat=1.0); brz = K.mat("prop", (.035, .036, .040), .32, .3, coat=.3); wd = K.mat("dome", (.80, .80, .78), .35)
    # hull: blunt round nose, long cylinder with thin joint lines, tapered tail
    NS, TL = .62, 1.55; prof = [(.0001, x0)]
    for i in range(0, 21): q = i / 20; prof.append((.13 + (R - .13) * math.sin(q * math.pi / 2) ** .86, x0 + TL * q))
    for jx in (-2.60, -1.0, .55, 2.15, 3.30): prof += [(R, jx - .08), (R, jx - .016), (R, jx - .010), (R - .009, jx - .006), (R - .009, jx + .006), (R, jx + .010), (R, jx + .016), (R, jx + .08)]
    e = x0 + L_ - NS
    for i in range(0, 41): t = i / 40 * math.pi / 2; prof.append((max(R * math.cos(t) ** .72, .0001), e + NS * math.sin(t)))
    K.lathe(prof, org, 160, body, rot=X)
    # nose window (forward-looking sonar): cut from a slightly bigger nose shell, so it follows the curve
    def nose_patch(cells, m, lift, name="np"):
        bm = bmesh.new()
        for (y0, y1, z0, z1) in cells:
            n = 14; G = []
            for i in range(n + 1):
                row = []
                for j in range(n + 1):
                    y, z = lerp(y0, y1, i / n), lerp(z0, z1, j / n); r = math.hypot(y, z); c = (r / R) ** (1 / .72); xx = e + NS * math.sqrt(max(0, 1 - min(1, c) ** 2)); row.append(bm.verts.new((xx + lift, y, z)))
                G.append(row)
            for i in range(n):
                for j in range(n): bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return K.add(name, me, m, body)
    nose_patch([(-.225, .225, -.13, .06), (-.13, .13, .05, .20)], dk, .006); nose_patch([(-.20, .20, -.105, .035)], blk, .012); nose_patch([(-.105, .105, .075, .18)], K.mat("glass", (.03, .035, .04), .10, coat=1.0), .012); nose_patch([(-.01, .01, -.105, .035)], gry, .016); nose_patch([(-.10, .10, -.345, -.305)], dk, .008)
    # flank array: seven black panels in a pale frame, both sides; lower strip = side-scan sonar
    def shell(r, xa, xb, aa, ab, m, n=36): return K.lathe([(r, xa), (r, xb)], m, n, body, rot=X, a0=aa, a1=ab)
    for sd in (1, -1):
        ang = lambda deg: sd * (math.pi / 2 + math.radians(deg))      # degrees above the horizon
        def sh(r, xa, xb, lo, hi, m): a, b = sorted((ang(lo), ang(hi))); return shell(r, xa, xb, a + math.pi / 2 * 0, b, m)
        PA.append((sd, sh)); sh(R + .004, -3.02, 1.10, -31, 37, wht); w = 4.0 / 7
        for i in range(7): sh(R + .010, -2.96 + i * w + .012, -2.96 + (i + 1) * w - .012, -28, 34, blk)
        sh(R + .016, 1.28, 3.55, -52, -38, dk); sh(R + .030, 1.24, 3.60, -37, -34.5, org); sh(R + .030, 1.24, 3.60, -55.5, -53, org)
    # fittings on the back
    def post(x, r, h, m, z=R - .02, y=0): return K.lathe(K.rnd([(.0001, 0), (r, 0), (r, h), (.0001, h)], r * .3), m, 32, body, (x, y, z))
    post(4.02, .045, .11, stl); post(3.62, .020, .22, stl); post(3.62, .034, .07, stl); K.ball(.035, (3.62, 0, .72), stl, body) if hasattr(K, "ball") else None; post(3.40, .022, .08, stl); post(3.02, .105, .10, gry)
    for x in (1.35, -2.55): K.box((.34, .16, .05), (x, 0, R + .01), dk, .015, parent=body); K.tor(.055, .014, (x, 0, R + .085), stl, body) if hasattr(K, "tor") else post(x, .04, .10, stl)
    post(-3.02, .035, .26, yel); post(-3.02, .055, .05, red, R + .22); K.lathe(K.rnd([(.0001, 0), (.052, 0), (.052, .15), (.030, .20), (.0001, .21)], .02), grn, 32, body, (-3.02, 0, R + .26)); post(-3.30, .018, .10, gry); K.lathe([(.0001, 0), (.06, 0), (.066, .04), (.05, .085), (.0001, .10)], wd, 32, body, (-3.30, 0, R + .06))
    # X tail
    for i in range(4):
        a = math.radians(45 + 90 * i); bm = bmesh.new(); pts = [(-3.62, .36), (-4.12, .82), (-4.52, .82), (-4.44, .20)]; V = []
        for s in (-1, 1): V.append([bm.verts.new((x, s * (.030 if k in (1, 2) else .038), r)) for k, (x, r) in enumerate(pts)])
        bm.faces.new(V[0]); bm.faces.new(V[1][::-1]); [bm.faces.new((V[0][k], V[0][(k + 1) % 4], V[1][(k + 1) % 4], V[1][k])) for k in range(4)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("fin"); bm.to_mesh(me); bm.free(); o = K.add("fin", me, org, body, True, .016); o.rotation_euler = (a, 0, 0)
    # propeller
    pr = K.empty(body); pr.location = (x0 - .06, 0, 0); K.lathe(K.rnd([(.0001, -.16), (.05, -.14), (.105, 0), (.12, .10), (.0001, .10)], .02), brz, 48, pr, rot=X)
    for i in range(7):
        bm = bmesh.new(); G = []
        for u in np.linspace(0, 1, 15):
            r = .09 + .34 * u; ch = .13 * math.sin(math.pi * (.16 + .80 * u)) ** .8 + .012; tw = math.radians(lerp(62, 26, u)); sk = .55 * u * u; row = []
            for v in np.linspace(-.5, .5, 9): c = ch * v; an = sk + c * math.cos(tw) / r; row.append(bm.verts.new((c * math.sin(tw) + .02 * (.25 - v * v), r * math.sin(an), r * math.cos(an))))
            G.append(row)
        for a_, b_ in zip(G, G[1:]): [bm.faces.new((a_[k], a_[k + 1], b_[k + 1], b_[k])) for k in range(8)]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("bl"); bm.to_mesh(me); bm.free(); o = K.add("bl", me, brz, pr); so = o.modifiers.new("s", "SOLIDIFY"); so.thickness = .010; o.rotation_euler = (2 * math.pi * i / 7, 0, 0)
    pr.rotation_euler = (0, 0, 0); pr.keyframe_insert("rotation_euler", frame=0); pr.rotation_euler = (2 * math.pi * 1.6 * LEN / FPS, 0, 0); pr.keyframe_insert("rotation_euler", frame=LEN); return root, body


PA = []


# ── sea floor, rocks, floating specks, light shafts ───────────────────────────────────────────────────────────
def bed(cx):
    n, e = 420, 75.0; xs = np.linspace(-e, e, n); bm = bpy.data.meshes.new("bed"); co = []
    for y in xs:
        for x in xs: p = Vector((x * .06, y * .06, 0)); h = 1.5 * mn.fractal(p, 1.0, 2.0, 4) + .22 * mn.fractal(p * 7, 1.0, 2.0, 3) + max(0, abs(y) - 16) * .10; co.append((x + cx, y, BED + h))
    i = np.arange(n * n).reshape(n, n); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); bm.from_pydata(co, [], q.tolist()); m = K.mat("sand", (.40, .35, .26), .95); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; g = N.new("ShaderNodeNewGeometry")
    t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = .55; t.inputs["Detail"].default_value = 10; t.inputs["Roughness"].default_value = .68; L.new(g.outputs["Position"], t.inputs["Vector"]); r = N.new("ShaderNodeValToRGB"); E = r.color_ramp.elements; E[0].position, E[0].color = .36, (.050, .055, .048, 1); E[1].position, E[1].color = .64, (.150, .160, .135, 1); L.new(t.outputs[0], r.inputs[0]); L.new(r.outputs[0], P.inputs["Base Color"])
    w = N.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 1.15; w.inputs["Distortion"].default_value = 5; w.inputs["Detail"].default_value = 3; w.inputs["Detail Scale"].default_value = .8; L.new(g.outputs["Position"], w.inputs["Vector"]); gr = N.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 28; gr.inputs["Detail"].default_value = 6; L.new(g.outputs["Position"], gr.inputs["Vector"]); a = node(N, "ShaderNodeMath", operation="MULTIPLY_ADD"); a.inputs[1].default_value = .35; L.new(gr.outputs[0], a.inputs[0]); L.new(w.outputs[1], a.inputs[2]); b = N.new("ShaderNodeBump"); b.inputs["Strength"].default_value = .7; b.inputs["Distance"].default_value = .06; L.new(a.outputs[0], b.inputs["Height"]); L.new(b.outputs[0], P.inputs["Normal"]); scan_paint(m) if A.shot == "scan" else None; K.add("bed", bm, fog(m))
    rk = K.mat("rock", (.11, .105, .085), .92, dirt=.45, bump=.5, bscale=9); fog(rk); rng = random.Random(4); M = []
    for v in range(7):
        b2 = bmesh.new(); bmesh.ops.create_icosphere(b2, subdivisions=5, radius=1); sd = Vector((v * 9.1, 3.3, 1))
        for q_ in b2.verts: d = q_.co.normalized(); f = 1 + .55 * mn.fractal(d * 1.1 + sd, 1, 2, 5) + .16 * mn.turbulence(d * 3.2 + sd, 4, True); q_.co = d * f; q_.co.z *= .62
        me = bpy.data.meshes.new("rk"); b2.to_mesh(me); b2.free(); me.materials.append(rk); [setattr(p, "use_smooth", True) for p in me.polygons]; M.append(me)
    H = lambda x, y: co[int(np.clip(round((y + e) / (2 * e) * (n - 1)), 0, n - 1)) * n + int(np.clip(round((x - cx + e) / (2 * e) * (n - 1)), 0, n - 1))][2]
    for c in range(26):
        x, y = cx + rng.uniform(-42, 42), rng.choice((-1, 1)) * rng.uniform(4.5, 30)
        for k in range(rng.randint(2, 7)): xx, yy, s = x + rng.gauss(0, 1.6), y + rng.gauss(0, 1.4), rng.uniform(.15, 1.25) ** 1.4; o = bpy.data.objects.new("r", M[rng.randrange(7)]); K.col.objects.link(o); o.location = (xx, yy, H(xx, yy) + .15 * s); o.scale = (s * rng.uniform(.8, 1.4), s, s * rng.uniform(.7, 1.3)); o.rotation_euler = (rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(0, 6.3))


def snow(cx, n=2600):
    m = bpy.data.materials.new("snow"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (.45, .85, .88, 1); e.inputs[1].default_value = .8; L.new(e.outputs[0], out.inputs[0]); fog(m); rng = random.Random(9); bm = bmesh.new()
    for i in range(n):
        p = Vector((cx + rng.uniform(-16, 20), rng.uniform(-9, 9), rng.uniform(-5.5, 5.5)))
        if p.y ** 2 + p.z ** 2 < .75: continue
        r = rng.uniform(.0022, .0075); a = [Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * r for _ in range(4)]; V = [bm.verts.new(p + q) for q in a]; [bm.faces.new((V[i_], V[j], V[k])) for i_, j, k in ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3))]
    me = bpy.data.meshes.new("snow"); bm.to_mesh(me); bm.free(); o = K.add("snow", me, m); o.keyframe_insert("location", frame=0); o.location = (-.25, .15, -.22); o.keyframe_insert("location", frame=LEN); o.visible_shadow = False


def shafts(cam, cx, n=16 if A.shot != 'open' else 26):
    m = bpy.data.materials.new("ray"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = (.35, .92, .92, 1); t = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(e.outputs[0], ad.inputs[0]); L.new(t.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    uv = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["UV"], s.inputs[0]); M = lambda op, a, b=None: (lambda q: ([L.new(z, q.inputs[i]) if hasattr(z, "links") else setattr(q.inputs[i], "default_value", z) for i, z in enumerate((a, b)) if z is not None], q.outputs[0])[1])(node(N, "ShaderNodeMath", operation=op))
    sx = M("SINE", M("MULTIPLY", s.outputs[0], math.pi)); across = M("POWER", sx, 2.2); down = M("POWER", s.outputs[1], 1.5); top = M("SINE", M("MULTIPLY", s.outputs[1], math.pi)); oi = N.new("ShaderNodeObjectInfo"); wv = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); wv.inputs["Scale"].default_value = 2.4; drive(wv.inputs["W"], .30); c = N.new("ShaderNodeCombineXYZ"); L.new(s.outputs[0], c.inputs[0]); L.new(M("MULTIPLY", oi.outputs["Random"], 50.0), c.inputs[1]); L.new(c.outputs[0], wv.inputs["Vector"]); nz = N.new("ShaderNodeMapRange"); nz.inputs["From Min"].default_value = .36; nz.inputs["From Max"].default_value = .68; L.new(wv.outputs[0], nz.inputs[0])
    cd = N.new("ShaderNodeCameraData"); nr = N.new("ShaderNodeMapRange"); nr.inputs["From Min"].default_value = 2.5; nr.inputs["From Max"].default_value = 9; L.new(cd.outputs["View Distance"], nr.inputs[0]); fr = M("EXPONENT", M("DIVIDE", cd.outputs["View Distance"], -26.0)); v = M("MULTIPLY", M("MULTIPLY", across, M("MULTIPLY", down, top)), M("MULTIPLY", nz.outputs[0], M("MULTIPLY", nr.outputs[0], fr))); L.new(M("MULTIPLY", v, .30), e.inputs[1]); rng = random.Random(12)
    for i in range(n):
        w, h = rng.uniform(.7, 3.0), 26; me = bpy.data.meshes.new("ray"); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w * .3, 0, h / 2), (-w * .3, 0, h / 2)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(); [setattr(u.data[k], "uv", c_) for k, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); o = bpy.data.objects.new("ray", me); K.col.objects.link(o); p = K.empty(); p.location = (cx + rng.uniform(-24, 26), rng.uniform(-18, 18), 3); p.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler(); o.parent = p
        k = o.constraints.new("LOCKED_TRACK"); k.target = cam; k.track_axis = "TRACK_NEGATIVE_Y"; k.lock_axis = "LOCK_Z"
        for a in ("diffuse", "glossy", "shadow", "transmission"): setattr(o, "visible_" + a, False)


# ── glowing lines (sound, signals, axes): brightness = object colour ─────────────────────────────────────────
def glow():
    m = bpy.data.materials.new("glow"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); t = N.new("ShaderNodeBsdfTransparent"); x = N.new("ShaderNodeAddShader"); o = N.new("ShaderNodeObjectInfo"); L.new(o.outputs["Color"], e.inputs[0]); L.new(o.outputs["Alpha"], e.inputs[1]); L.new(e.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(x.outputs[0], out.inputs[0]); return m


GL = None


def ring(r, w, col, parent=None, axis="x", n=96):
    """a thin glowing circle around `axis`"""
    global GL
    GL = GL or glow(); P = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]; Q = [dict(x=(0, u, v), y=(u, 0, v), z=(u, v, 0))[axis] for u, v in P]; o = K.tube(Q, w, GL, parent, True, 3); o.color = (*col, 0)
    for a in ("diffuse", "glossy", "shadow", "transmission"): setattr(o, "visible_" + a, False)
    return o


def key(o, f, k=None, loc=None, sc=None):
    if k is not None: c = list(o.color); c[3] = k; o.color = c; o.keyframe_insert("color", frame=f)
    if loc is not None: o.location = loc; o.keyframe_insert("location", frame=f)
    if sc is not None: o.scale = (sc,) * 3; o.keyframe_insert("scale", frame=f)


CY, OR = (.02, .60, 1.0), (1.0, .26, .005)


def ping(src, sgn, t0, dur, reach, col, power=5.0, parent=None):
    """one sound pulse: three rings on a growing ball, going forward (sgn=1) or coming back (-1); src(t) = start point"""
    for deg in (6, 15, 24):
        a = math.radians(deg); o = ring(math.sin(a), .0030, col, parent); f0, f1 = int(t0 * FPS), int((t0 + dur) * FPS); key(o, f0 - 1, 0, (0, 0, -99), .01)
        for f in range(f0, f1 + 1): q = (f - f0) / max(f1 - f0, 1); r = .25 + reach * q; p = src(f / FPS); key(o, f, power * (1 - q) ** .7 * min(1, q * 8 + .3), (p[0] + sgn * r * math.cos(a), p[1], p[2]), r)
        key(o, f1 + 1, 0, (0, 0, -99), .01)


def mine(loc, r=.62):
    b = K.mat("mine", (.030, .032, .030), .55, .3, dirt=.5, bump=.05, bscale=7); g = K.empty(); g.location = loc; pr = [(max(r * math.sin(a), .0001), -r * math.cos(a)) for a in np.linspace(0, math.pi, 40)]; K.lathe(pr, b, 64, g); K.lathe([(r * 1.004, -.03), (r * 1.03, -.02), (r * 1.03, .02), (r * 1.004, .03)], b, 64, g)
    for el, n, o_ in ((50, 5, 0), (5, 7, .3), (-40, 5, .6)):
        for i in range(n): a = 2 * math.pi * i / n + o_; d = Vector((math.cos(a) * math.cos(math.radians(el)), math.sin(a) * math.cos(math.radians(el)), math.sin(math.radians(el)))); h = K.lathe(K.rnd([(.0001, 0), (.055, 0), (.048, .17), (.0001, .19)], .015), b, 20, g, d * (r - .02)); h.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    for i in range(46): c = K.tube([(.055 * math.cos(a), 0, .085 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], .014, b, g, True, 3); c.location = (0, 0, -r - .08 - .135 * i); c.rotation_euler = (0, 0, math.pi / 2 * (i % 2))
    fog(b); return g


def submarine():
    b = K.mat("sub", (.018, .020, .022), .5, coat=.1, dirt=.3); g = K.empty(); L_ = 46; R_ = 3.0; pr = [(max(R_ * min(1, math.sin(min(q / .16, 1) * math.pi / 2) ** .6) * (1 if q < .66 else math.cos((q - .66) / .34 * math.pi / 2) ** .75), .0001), L_ / 2 - L_ * q) for q in np.linspace(0, 1, 90)]
    K.lathe(pr, b, 96, g, rot=(0, math.pi / 2, 0)); K.box((6.2, 1.3, 3.6), (6, 0, 4.2), b, .6, parent=g); K.box((2.2, 7.5, .22), (6.4, 0, 4.6), b, .1, parent=g); [K.box((2.4, 8.4, .24), (-L_ / 2 + 3.4, 0, 0), b, .1, rot=(a, 0, 0), parent=g) for a in (0, math.pi / 2)]; fog(b); return g


def scan_paint(m):
    """behind the robot the sea floor turns into a depth map: colours by height, contour lines"""
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s0 = out.inputs[0].links[0].from_socket; g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], s.inputs[0]); r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = BED - 1.5; r.inputs["From Max"].default_value = BED + 1.3; L.new(s.outputs[2], r.inputs[0]); c = N.new("ShaderNodeValToRGB"); E = c.color_ramp.elements; E[0].color = (.05, .02, .55, 1); E[1].color = (.95, .07, .02, 1)
    for p, q in ((.28, (.0, .30, .95)), (.46, (.0, .75, .55)), (.62, (.55, .85, .05)), (.80, (1.0, .50, .0))): e = E.new(p); e.color = (*q, 1)
    L.new(r.outputs[0], c.inputs[0]); M = lambda op, a, b=None: (lambda q: ([L.new(z, q.inputs[i]) if hasattr(z, "links") else setattr(q.inputs[i], "default_value", z) for i, z in enumerate((a, b)) if z is not None], q.outputs[0])[1])(node(N, "ShaderNodeMath", operation=op))
    ln = M("GREATER_THAN", M("ABSOLUTE", M("SUBTRACT", M("FRACT", M("MULTIPLY", r.outputs[0], 11.0)), .5)), .44); mx = node(N, "ShaderNodeMix", data_type="RGBA"); L.new(ln, mx.inputs[0]); L.new(c.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (.9, 1, 1, 1); em = N.new("ShaderNodeEmission"); em.inputs[1].default_value = .75; L.new(mx.outputs[2], em.inputs[0])
    v = N.new("ShaderNodeValue"); v.outputs[0].default_value = .4; v.outputs[0].keyframe_insert("default_value", frame=0); v.outputs[0].default_value = .4 + SPEED * LEN / FPS; v.outputs[0].keyframe_insert("default_value", frame=LEN); inx = M("LESS_THAN", s.outputs[0], v.outputs[0]); iny = M("LESS_THAN", M("ABSOLUTE", s.outputs[1]), 6.2); ed = M("LESS_THAN", M("ABSOLUTE", M("SUBTRACT", s.outputs[0], v.outputs[0])), .07); k = M("MULTIPLY", M("MULTIPLY", inx, iny), .78); x = N.new("ShaderNodeMixShader"); L.new(k, x.inputs[0]); L.new(s0, x.inputs[1]); L.new(em.outputs[0], x.inputs[2])
    e2 = N.new("ShaderNodeEmission"); e2.inputs[0].default_value = (.3, 1, 1, 1); e2.inputs[1].default_value = 3; y = N.new("ShaderNodeMixShader"); L.new(M("MULTIPLY", ed, iny), y.inputs[0]); L.new(x.outputs[0], y.inputs[1]); L.new(e2.outputs[0], y.inputs[2]); L.new(y.outputs[0], out.inputs[0])


def satellite(at):
    g = K.empty(); g.location = at; g.rotation_euler = (.12, .10, .5); f = K.mat("foil", (.85, .52, .12), .24, 1.0, bump=.9, bscale=6); w = K.mat("satw", (.75, .76, .78), .4); pn = K.mat("cells", (.010, .022, .085), .16, .2, coat=.9); fr = K.mat("fr", (.6, .61, .63), .3, 1.0)
    K.box((2.0, 1.7, 2.6), (0, 0, 0), f, .06, parent=g); K.box((1.5, 1.72, .5), (0, 0, .9), w, .03, parent=g); K.lathe([(.0001, 0), (.35, -.05), (.75, -.22), (1.05, -.5), (1.02, -.52), (.7, -.27), (.0001, -.06)], w, 64, g, (0, 0, -1.3)); K.tube([(0, 0, -1.3), (0, 0, -2.0)], .04, fr, g); K.lathe(K.rnd([(.0001, 0), (.13, 0), (.09, .2), (.0001, .2)], .02), w, 24, g, (0, 0, -2.1))
    for sd in (1, -1):
        K.tube([(sd * 1.0, 0, 0), (sd * 1.9, 0, 0)], .06, fr, g)
        for i in range(3):
            X = sd * (3.0 + 2.3 * i); K.box((2.2, .05, 2.3), (X, 0, 0), fr, .02, parent=g)
            for a in range(4):
                for b in range(5): K.box((.50, .02, .41), (X - .795 + .53 * a, -.035, -.88 + .44 * b), pn, .004, parent=g)
    return g


def surface(z, dry):
    """the sea from above (dry=True): waves, sun glitter"""
    if not dry: return
    me = bpy.data.meshes.new("top"); e = 900; me.from_pydata([(-e, -e, z), (e, -e, z), (e, e, z), (-e, e, z)], [], [(0, 1, 2, 3)]); m = K.mat("seatop", (.004, .040, .075), .07, ior=1.33); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; g = N.new("ShaderNodeNewGeometry"); prev = None
    for sc_, d_, st, sp in ((.16, 4, 1.4, .25), (.75, 6, .30, .6), (3.2, 5, .07, 1.0)):
        n = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); n.inputs["Scale"].default_value = sc_; n.inputs["Detail"].default_value = d_; drive(n.inputs["W"], sp * .5); L.new(g.outputs["Position"], n.inputs["Vector"]); b = N.new("ShaderNodeBump"); b.inputs["Distance"].default_value = st; b.inputs["Strength"].default_value = .9; L.new(n.outputs[0], b.inputs["Height"])
        if prev: L.new(prev.outputs[0], b.inputs["Normal"])
        prev = b
    L.new(prev.outputs[0], P.inputs["Normal"]); K.add("top", me, m)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s0 = out.inputs[0].links[0].from_socket; cd = N.new("ShaderNodeCameraData"); r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 40; r.inputs["From Max"].default_value = 600; L.new(cd.outputs["View Distance"], r.inputs[0]); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (.42, .62, .80, 1); x = N.new("ShaderNodeMixShader"); L.new(r.outputs[0], x.inputs[0]); L.new(s0, x.inputs[1]); L.new(em.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])


def sky():
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; t = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(t.outputs["Generated"], s.inputs[0]); r = N.new("ShaderNodeValToRGB"); E = r.color_ramp.elements; r.color_ramp.interpolation = "B_SPLINE"; E[0].position, E[0].color = 0, (.55, .74, .88, 1); E[1].position, E[1].color = .75, (.006, .030, .110, 1)
    for p, c in ((.10, (.30, .54, .80)), (.32, (.07, .22, .50))): e = E.new(p); e.color = (*c, 1)
    L.new(s.outputs[2], r.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.0; n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .62; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 4.5); L.new(t.outputs["Generated"], mp.inputs[0]); L.new(mp.outputs[0], n.inputs["Vector"]); c = N.new("ShaderNodeMapRange"); c.inputs["From Min"].default_value = .52; c.inputs["From Max"].default_value = .78; L.new(n.outputs[0], c.inputs[0]); h = N.new("ShaderNodeMapRange"); h.inputs["From Min"].default_value = .55; h.inputs["From Max"].default_value = .08; L.new(s.outputs[2], h.inputs[0]); q = node(N, "ShaderNodeMath", operation="MULTIPLY"); L.new(c.outputs[0], q.inputs[0]); L.new(h.outputs[0], q.inputs[1]); x = node(N, "ShaderNodeMix", data_type="RGBA"); L.new(q.outputs[0], x.inputs[0]); L.new(r.outputs[0], x.inputs[6]); x.inputs[7].default_value = (.95, .97, 1, 1); L.new(x.outputs[2], N["Background"].inputs[0])


# ── camera moves: keys relative to the robot (second, camera xyz, look-at xyz, lens) ───────────────────────────
GPS = [(0.0, (1.5, -17, 29.0), (3, 8, 34.5), 26), (1.3, (1.5, -16.5, 25.5), (3, 6, 29.5), 26), (2.4, (2.0, -14, 15.5), (3, 2, 12.0), 25), (3.2, (3.6, -10.5, 8.6), (3, 0, 5.6), 24), (4.1, (6.0, -7.2, 4.4), (2.8, 0, 1.0), 24), (5.3, (7.7, -5.2, 1.9), (2.5, 0, .1), 24), (7.0, (8.3, -4.5, 1.2), (2.3, 0, 0), 24)]
SHOTS = {
    "open": {True: [(0.0, (7.0, -.45, -.50), (4.4, 0, .06), 24), (1.6, (7.9, -1.6, -.30), (3.9, -.1, 0), 24), (3.6, (8.3, -3.2, .7), (2.8, 0, -.1), 24), (6.2, (8.2, -4.0, 1.3), (2.3, 0, -.1), 24), (8.4, (4.5, -3.1, .8), (.9, 0, 0), 23), (10.6, (-1.0, -2.6, .6), (-3.4, 0, .1), 23), (13.2, (-7.7, -1.9, .9), (-3.5, 0, .1), 24)],
             False: [(0.0, (6.8, -.75, -.38), (4.3, .35, .05), 24), (1.6, (7.2, -1.8, -.2), (3.8, .2, 0), 24), (3.6, (6.6, -3.2, .5), (2.5, 0, 0), 24), (6.2, (4.6, -4.9, 1.1), (1.4, 0, -.05), 24), (8.4, (1.0, -4.6, .9), (.2, 0, 0), 24), (10.6, (-3.2, -3.5, .7), (-2.6, 0, .1), 24), (13.2, (-7.7, -2.4, .9), (-3.0, 0, .1), 24)]},
    "gpsa": {True: GPS, False: GPS}, "gpsb": {True: GPS, False: GPS},
    "side": {True: [(0, (-8.2, -3.3, 2.1), (-2.3, 0, 0), 24), (2.2, (-8.0, -4.2, 1.5), (-2.2, 0, 0), 24), (5, (-7.2, -5.2, .8), (-2.0, 0, 0), 24)],
             False: [(0, (-7.6, -3.8, 1.9), (-1.2, 0, 0), 24), (2.4, (-6.6, -5.2, 1.4), (-.8, 0, 0), 24), (4.6, (-4.6, -7.2, .3), (-.2, 0, -.6), 24), (7.0, (-2.2, -9.8, -.2), (.2, 0, -1.0), 24), (10.0, (.8, -10.2, -.4), (.5, 0, -1.1), 24), (14, (3.6, -9.8, -.2), (.8, 0, -1.1), 24)]},
    "sonar": {True: [(0, (-1.6, -2.9, 1.9), (8.2, .5, -.6), 24), (3, (-.6, -3.3, 1.7), (8.4, .5, -.4), 24), (6, (.6, -3.5, 1.5), (8.6, .5, -.3), 24)],
              False: [(0, (-1.4, -4.4, 1.9), (8.0, .4, -.5), 24), (5.5, (1.2, -5.4, 1.6), (8.0, .4, -.3), 24), (12, (4.2, -6.4, 1.2), (8.4, .2, -.2), 24)]},
    "dive": {True: [(0, (8.4, -4.2, 2.6), (2.1, 0, -.1), 24), (2.8, (8.6, -4.1, .4), (2.2, 0, -.2), 24), (6, (8.4, -4.0, -2.2), (2.0, 0, -.3), 24)],
             False: [(0, (6.4, -5.2, 2.4), (.9, 0, -.1), 24), (2.8, (6.6, -5.4, .3), (1.0, 0, -.2), 24), (6.2, (5.8, -5.8, -2.4), (.7, 0, -.2), 24)]},
    "scan": {False: [(0, (3.6, -5.6, 6.2), (-.6, .4, -2.6), 23), (3, (.6, -6.4, 6.8), (-1.6, .3, -2.8), 23), (6.5, (-2.8, -6.6, 7.2), (-2.4, .2, -2.9), 23)]},
    "threat": {True: [(0, (31, -13, -4.2), (15, 0, 2.2), 24), (3, (27, -14, -3.6), (10, 0, 2.0), 24), (7, (21, -15.5, -2.6), (4, 0, 1.8), 24)],
               False: [(0, (33, -12, -3.6), (14, 0, 2.0), 24), (3, (28, -14, -3.0), (8, 0, 1.8), 24), (7, (20, -16.5, -2.0), (1, 0, 1.6), 24)]},
    "patrol": {False: [(0, (-10.2, -3.4, 2.9), (2.0, 0, -.7), 24), (2.6, (-10.0, -1.6, 2.6), (2.2, 0, -.6), 24), (6, (-9.6, .9, 2.3), (2.4, 0, -.5), 24)]},
    "mines": {True: [(0, (-1.2, -3.4, -3.2), (4.2, 1.2, .3), 24), (3, (-.3, -3.6, -3.0), (4.4, 1.3, .9), 24), (7, (1.0, -3.8, -2.7), (4.8, 1.4, 1.5), 24)],
              False: [(0, (-1.6, -4.4, -2.2), (4.6, 1.2, .6), 24), (3, (-.6, -4.7, -2.0), (4.8, 1.3, .9), 24), (7, (.8, -5.0, -1.8), (5.2, 1.4, 1.2), 24)]},
    "cruise": {False: [(0, (0, 0, 0), (0, 0, 0), 24), (8, (0, 0, 0), (0, 0, 0), 24)]},
    "role": {False: [(0, (-7.4, -4.4, 1.8), (6.5, 2.6, .3), 24), (3.2, (-6.2, -4.9, 1.6), (7.0, 2.8, .5), 24), (7, (-4.6, -5.3, 1.3), (7.6, 3.0, .8), 24)]},
}
SPEED = dict(gpsa=.35, gpsb=.35, side=1.3, sonar=.4, dive=1.6, scan=1.7, cruise=1.56, role=.9, threat=0, mines=0).get(A.shot, 1.3); AB = A.shot == "gpsa"


def spline(keys, t):
    """smooth curve through the keys (Catmull-Rom with real times)"""
    T = [k[0] for k in keys]; P = [np.array([*k[1], *k[2], k[3]], float) for k in keys]; i = max(0, min(len(T) - 2, next((j for j in range(len(T) - 1) if t <= T[j + 1]), len(T) - 2))); d = T[i + 1] - T[i]; u = min(max((t - T[i]) / d, 0), 1)
    m = lambda j: (P[min(j + 1, len(P) - 1)] - P[max(j - 1, 0)]) / (T[min(j + 1, len(T) - 1)] - T[max(j - 1, 0)]); a, b = m(i) * d, m(i + 1) * d; return (2 * u ** 3 - 3 * u ** 2 + 1) * P[i] + (u ** 3 - 2 * u ** 2 + u) * a + (-2 * u ** 3 + 3 * u ** 2) * P[i + 1] + (u ** 3 - u ** 2) * b


def pose(t):
    """robot: where it is, and how it leans (roll, pitch, yaw)"""
    p = [SPEED * t, .05 * math.sin(t * .8), .05 * math.sin(t * 1.1 + 1)]; r = [.020 * math.sin(t * .9), .012 * math.sin(t * .7 + 2), .015 * math.sin(t * .55)]
    if A.shot == "side": k = min(1, t / .8) * (1 - .8 * min(1, max(0, t - 7.5) / 1.5)); r = [.24 * k * math.sin(t * 1.5), .10 * k * math.sin(t * 1.15 + .4), .12 * k * math.sin(t * .95 + 1.2)]
    if A.shot == "dive": q = min(1, t / 2.0); q = q * q * (3 - 2 * q); r[1] += .36 * q; p[2] -= .62 * max(0, t - .7) if t > .7 else 0
    if A.shot.startswith("gps"): p[0] -= 2.2
    return p, r


def ship():
    """a merchant ship's hull seen from below"""
    b = K.mat("hull", (.085, .016, .012), .6, dirt=.35, bump=.05, bscale=3); g = K.empty(); bm = bmesh.new(); G = []
    for u in np.linspace(0, 1, 60):
        w = 4.6 * min(1, (max(u, 0) / .10) ** .6, ((1 - u) / .22) ** .7 if u > .78 else 1); G.append([bm.verts.new((-26 + 52 * u, w * math.copysign(abs(math.sin(a)) ** .55, math.sin(a)), -3.0 * abs(math.cos(a)) ** .55 * (1 if 0 < u < 1 else .3) + 1.2)) for a in np.linspace(-math.pi / 2, math.pi / 2, 25)])
    for p, q in zip(G, G[1:]): [bm.faces.new((p[k], p[k + 1], q[k + 1], q[k])) for k in range(24)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new("ship"); bm.to_mesh(me); bm.free(); K.add("ship", me, b, g); fog(b); return g


def extras(root, body):
    s = A.shot; d = LEN / FPS
    if s == "threat": g = submarine(); key(g, 0, None, (-3, 0, 2.0)); key(g, LEN, None, (-3 + 1.5 * d, 0, 1.9))
    if s == "mines":
        [mine(Vector(m)) for m in ((3.4, .4, -.6), (7.2, 3.6, .5), (9.5, -1.6, -.2), (13.5, 2.0, .7))]; g = ship(); g.rotation_euler = (0, 0, .35); key(g, 0, None, (24, 9, 6.6)); key(g, LEN, None, (24 - 1.7 * d, 9 - .6 * d, 6.6))
    if s == "side":
        for ax, r, c, t0 in (("x", 1.45, (1.0, .10, .05), .15), ("y", 1.70, (.15, 1.0, .25), .55), ("z", 1.95, (.15, .55, 1.0), .95)):
            o = ring(r, .016, c, root, ax, 120); key(o, int(t0 * FPS) - 1, 0); key(o, int((t0 + .5) * FPS), 1.5); key(o, int(8.2 * FPS), 1.5); key(o, int(8.8 * FPS), 0)
        if not TALL:                                            # sound beams to the sea floor (speed over ground)
            for i in range(4):
                a = math.pi / 4 + i * math.pi / 2; h = BED + .5 + .1; dr = Vector((math.cos(a) * .52, math.sin(a) * .52, -1)); L_ = 4.3
                ln = K.tube([Vector((1.6, 0, -.48)), Vector((1.6, 0, -.48)) + dr * 4.75], .010, GL, body); ln.color = (*CY, 0); [setattr(ln, "visible_" + a_, False) for a_ in ("diffuse", "glossy", "shadow", "transmission")]; key(ln, int(8.5 * FPS), 0); key(ln, int(8.9 * FPS), .8)
                for n in range(int((d - 8.7) / .42)):
                    t0 = 8.7 + n * .42; o = ring(1, .030, CY, body, "z", 40); o.rotation_euler = dr.to_track_quat("-Z", "Y").to_euler(); f0 = int(t0 * FPS); key(o, f0 - 1, 0, (0, 0, -.5), .01)
                    for q in np.linspace(0, 1, 13): key(o, f0 + int(round(q * 26)), 4.0 * (1 - .5 * q) * min(1, q * 9 + .2), Vector((1.6, 0, -.48)) + dr * L_ * q, .05 + .42 * q)
                    key(o, f0 + 28, 0)
    if s in ("sonar", "role"):
        M = [Vector((14.6, .6, -.3))] if s == "sonar" else [Vector((12.0, -2.4, -1.3)), Vector((15.0, 3.8, .3)), Vector((19.0, -.8, -.5))]; [mine(m) for m in M]; nose = lambda t: Vector((SPEED * t + 4.95, 0, 0)); T0, per = .35, 1.5; ec = 1.3 if TALL else 5.6; n = 0
        while s == "sonar" and T0 + n * per < d - .2:
            t0 = T0 + n * per; R1 = 14.0 - nose(t0)[0]; ping(nose, 1, t0, 1.05, R1, CY, 2.3); n += 1
            if t0 + .95 > ec: ping(lambda t: M[0] - Vector((.6, 0, 0)), -1, t0 + .95, 1.05, R1 - .6, OR, 2.4)
        if s == "role":
            [ping(nose, 1, .3 + 1.6 * i, 1.2, 10.5, CY, 2.0) for i in range(int(d / 1.6))]; g = submarine(); g.rotation_euler = (0, 0, math.pi * .97); key(g, 0, None, (30, 17, 5.2)); key(g, LEN, None, (30 - 2.2 * d, 17.6, 5.2))
    if s.startswith("gps"):
        top, sea = 32.0, 8.0; sx = 3.0
        if AB: satellite((sx, 6, 35)); 
        for n in range(int(d / .34)):
            t0 = n * .34 - 1.2; o = ring(1, .010, (1.0, .50, .01), None, "z", 90); f0 = int(round(t0 * FPS)); key(o, f0 - 1, 0, (sx, 6, top), .01)
            for q in np.linspace(0, 1, 13):                    # down from the satellite, wider and wider; dies within 1.6 m of water
                key(o, f0 + int(round(q * 39)), (1.7 if AB else 1.5) * min(1, q * 6), (sx, 6 - 5 * q, lerp(top, sea, q)), .35 + 1.9 * q)
            key(o, f0 + 43, .9, (sx, .9, sea - .9), 2.4); key(o, f0 + 48, 0, (sx, .8, sea - 1.6), 2.5)


def build():
    keys = SHOTS[A.shot][TALL]; cx = SPEED * LEN / FPS / 2
    if AB:
        sky(); d = bpy.data.lights.new("sun", "SUN"); d.energy = 4.5; d.angle = .009; d.color = (1, .95, .86); o = bpy.data.objects.new("sun", d); K.col.objects.link(o); o.rotation_euler = Vector((.45, -.55, .62)).to_track_quat("Z", "Y").to_euler(); surface(8.0, True); root = body = None
    else:
        world(); lights(); root, body = (None, None) if A.shot in ("threat", "mines") else robot(); [fog(m) for m in list(bpy.data.materials) if m.name in ("orange", "panel", "frame", "dark", "steel", "grey", "red", "yel", "green", "prop", "dome", "glass")]; snow(cx)
        if A.shot != "dive": bed(cx)
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); K.col.objects.link(cam); S.camera = cam; cam.rotation_mode = "QUATERNION"; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36 if TALL else 20.25; cd.clip_end = 2500; cd.dof.use_dof = not A.shot.startswith("gps"); cd.dof.aperture_fstop = 5.6; last = None
    if not AB: shafts(cam, cx)
    extras(root, body)
    if A.shot == "dive":                                        # it gets darker with depth
        b = S.world.node_tree.nodes["Background"].inputs[1]; l = bpy.data.lights["sun"]
        for t, k in ((0, 1.0), (1.2, .92), (LEN / FPS, .30)): b.default_value = k; b.keyframe_insert("default_value", frame=int(t * FPS)); l.energy = 9.0 * k + .8; l.keyframe_insert("energy", frame=int(t * FPS)); [(setattr(m.node_tree.nodes["fogem"].inputs[1], "default_value", k), m.node_tree.nodes["fogem"].inputs[1].keyframe_insert("default_value", frame=int(t * FPS))) for m in bpy.data.materials if m.node_tree and "fogem" in m.node_tree.nodes]
    for f in range(-1, LEN + 2):
        t = f / FPS; v = spline(keys, max(t, 0)); P, R_ = pose(t); o = Vector((SPEED * t, 0, P[2] if A.shot == "dive" else 0))
        if root: root.location = P; root.keyframe_insert("location", frame=f); body.rotation_euler = R_; body.keyframe_insert("rotation_euler", frame=f)
        if A.shot.startswith("gps"): o = Vector((0, 0, 0))
        p, l = Vector(v[:3]) + o, Vector(v[3:6]) + o
        if A.shot == "cruise": p = Vector((cx + 2.5 + .25 * t, -8.6 + .12 * t, BED + 4.2)); l = Vector((SPEED * t * .85 + cx * .15, 0, .1))
        cam.location = p; q = (l - p).to_track_quat("-Z", "Y")
        if last and last.dot(q) < 0: q.negate()
        last = q; cam.rotation_quaternion = q; cd.lens = v[6]; cd.dof.focus_distance = (l - p).length; [cam.keyframe_insert(c, frame=f) for c in ("location", "rotation_quaternion")]; cd.keyframe_insert("lens", frame=f); cd.dof.keyframe_insert("focus_distance", frame=f)


def linear():
    for a in bpy.data.actions:
        for c in [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]:
            for k in c.keyframe_points: k.interpolation = "LINEAR"


build(); linear(); S.render.engine = "CYCLES"; cy = S.cycles; cy.device = "CPU"; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.max_bounces = 4; cy.transparent_max_bounces = 40; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False; r = S.render
r.resolution_x, r.resolution_y = (1080, 1920) if TALL else (1920, 1080); r.resolution_percentage = A.pct; r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.fps = FPS; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 95; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Punchy"; S.view_settings.exposure = .35 if A.shot in ("threat", "mines") else .85; S.frame_start, S.frame_end = 0, LEN - 1
F = [int(x) for x in A.frames.split(",")] if A.frames else [f for f in range(LEN) if f % int(A.part.split("/")[1]) == int(A.part.split("/")[0])]; os.makedirs(A.out, exist_ok=True)
for f in F: t0 = time.time(); S.frame_set(f); r.filepath = f"{A.out}/f{f:04d}.jpg"; bpy.ops.render.render(write_still=True); print("frame", f, round(time.time() - t0), "s", flush=True)
