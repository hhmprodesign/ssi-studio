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
YC = -1900 if A.shot == 'layers' else -1450; DAY = A.shot in ('weap', 'hit', 'drone', 'kusha'); GEAR = A.shot in ('launch', 'radar', 'cmd', 'weap', 'hit', 'drone', 'kusha', 'hosp')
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
HAZE = (.50, .66, .82) if DAY else (.012, .020, .040) if A.shot in ("none",) else (.105, .088, .112); FOGK = .55 if A.shot in ("launch", "radar", "hosp") else 1.0
def warmfog(N, L, em):
    """the haze takes the colour of the sky behind it, so the horizon has no hard line"""
    if DAY: return
    gi = N.new("ShaderNodeNewGeometry"); dq = node(N, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(gi.outputs["Incoming"], dq.inputs[0]); dq.inputs[1].default_value = -GLOWDIR; hz = node(N, "ShaderNodeMix", data_type="RGBA"); cw = N.new("ShaderNodeCameraData"); L.new(mth(N, L, "MULTIPLY", rng(N, L, dq.outputs["Value"], .05, 1.0), rng(N, L, cw.outputs["View Distance"], 900, 5200)), hz.inputs[0]); hz.inputs[6].default_value = (*HAZE, 1); hz.inputs[7].default_value = (*WARM0, 1); L.new(hz.outputs[2], em.inputs[0])
GLOWDIR = Vector((-.62, .78, .0)).normalized(); WARM0 = (.225, .112, .084)        # where the sun went down, and the colour of the horizon there
def fog(m, D=2600.0 if DAY else 3000.0):
    D *= FOGK
    N, L = m.node_tree.nodes, m.node_tree.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); s = out.inputs[0].links[0].from_socket; cd = N.new("ShaderNodeCameraData"); f = mth(N, L, "SUBTRACT", 1.0, mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", mth(N, L, "POWER", mth(N, L, "DIVIDE", cd.outputs["View Distance"], D), 1.0 if DAY else 1.55), -1.0)))
    lp = N.new("ShaderNodeLightPath"); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (*HAZE, 1); warmfog(N, L, em); x = N.new("ShaderNodeMixShader"); L.new(mth(N, L, "MULTIPLY", f, lp.outputs["Is Camera Ray"]), x.inputs[0]); L.new(s, x.inputs[1]); L.new(em.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; return m


def world():
    """a quarter of an hour after sunset: deep blue above, the last warm band on the horizon, thin lit cloud, first stars"""
    w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; b = N["Background"]; t = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(t.outputs["Generated"], s.inputs[0]); z_ = s.outputs[2]
    def ramp_(P):
        r = N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "B_SPLINE"; E = r.color_ramp.elements; E[0].position, E[0].color = P[0][0], (*P[0][1], 1); E[1].position, E[1].color = P[-1][0], (*P[-1][1], 1)
        for p, c in P[1:-1]: e = E.new(p); e.color = (*c, 1)
        L.new(z_, r.inputs[0]); return r.outputs[0]
    cool = ramp_([(0, HAZE), (.03, (.100, .092, .125)), (.12, (.060, .078, .140)), (.32, (.026, .046, .110)), (.65, (.012, .026, .074)), (1, (.008, .018, .056))]); warm = ramp_([(0, WARM0), (.03, WARM0), (.09, (.170, .100, .098)), (.19, (.064, .066, .122)), (.5, (.018, .034, .088)), (1, (.008, .018, .056))])
    dp = node(N, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(t.outputs["Generated"], dp.inputs[0]); dp.inputs[1].default_value = GLOWDIR; g = rng(N, L, dp.outputs["Value"], .05, 1.0); mx = node(N, "ShaderNodeMix", data_type="RGBA", clamp_factor=False); L.new(g, mx.inputs[0]); L.new(cool, mx.inputs[6]); L.new(warm, mx.inputs[7])
    # cloud: two sizes of noise stretched along the horizon, its underside still catching the glow
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 4.6); L.new(t.outputs["Generated"], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.3; n.inputs["Detail"].default_value = 12; n.inputs["Roughness"].default_value = .60; n.inputs["Distortion"].default_value = .35; L.new(mp.outputs[0], n.inputs[0]); cl = mth(N, L, "MULTIPLY", rng(N, L, n.outputs[0], .46, .76), rng(N, L, z_, .03, .16)); cl = mth(N, L, "MULTIPLY", cl, rng(N, L, z_, .85, .30))
    cc = node(N, "ShaderNodeMix", data_type="RGBA", clamp_factor=False); L.new(mth(N, L, "MULTIPLY", g, rng(N, L, z_, .45, .05)), cc.inputs[0]); cc.inputs[6].default_value = (.060, .072, .118, 1); cc.inputs[7].default_value = (.34, .15, .115, 1); a = node(N, "ShaderNodeMix", data_type="RGBA", clamp_factor=False); L.new(mth(N, L, "MULTIPLY", cl, .72), a.inputs[0]); L.new(mx.outputs[2], a.inputs[6]); L.new(cc.outputs[2], a.inputs[7])
    v = N.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 170; L.new(t.outputs["Generated"], v.inputs["Vector"]); wn = N.new("ShaderNodeSeparateColor"); L.new(v.outputs["Color"], wn.inputs[0]); st = mth(N, L, "MULTIPLY", rng(N, L, v.outputs["Distance"], .060, .018), rng(N, L, wn.outputs[0], .86, 1.0)); st = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", st, rng(N, L, z_, .22, .6)), mth(N, L, "SUBTRACT", 1.0, cl)); lp = N.new("ShaderNodeLightPath"); st = mth(N, L, "MULTIPLY", st, lp.outputs["Is Camera Ray"])
    a2 = node(N, "ShaderNodeMix", data_type="RGBA", blend_type="ADD", clamp_factor=False); L.new(st, a2.inputs[0]); L.new(a.outputs[2], a2.inputs[6]); a2.inputs[7].default_value = (.55, .62, .80, 1); L.new(a2.outputs[2], b.inputs[0])
    for nm, e, an, c, d_ in (("moon", .62, .03, (.56, .70, 1.0), (.42, -.62, .66)), ("dusk", .55, .35, (1.0, .50, .26), (GLOWDIR.x, GLOWDIR.y, .16))): d = bpy.data.lights.new(nm, "SUN"); d.energy = e; d.angle = an; d.color = c; d.specular_factor = .0 if nm == "dusk" else .5; o = bpy.data.objects.new(nm, d); K.col.objects.link(o); o.rotation_euler = Vector(d_).to_track_quat("Z", "Y").to_euler()


# ── city ──────────────────────────────────────────────────────────────────────────────────────────────
PAL = ((.50, .44, .34), (.56, .53, .47), (.44, .27, .18), (.52, .40, .24), (.40, .41, .41), (.58, .55, .50), (.36, .42, .44), (.50, .34, .26), (.60, .58, .55))
def wall_mat(glass=False):
    """facades: plaster with floor slabs, balconies and windows, or a curtain wall of glass. Only some rooms are lit, each in its own colour"""
    m = bpy.data.materials.new("wall"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "uv"; s = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs[0], s.inputs[0]); at = node(N, "ShaderNodeVertexColor", layer_name="tint"); sp = N.new("ShaderNodeSeparateColor"); L.new(at.outputs["Color"], sp.inputs[0]); u, v = s.outputs[0], s.outputs[1]
    cu, cv = mth(N, L, "DIVIDE", u, 3.3), mth(N, L, "DIVIDE", v, 3.2); fu, fv = mth(N, L, "FRACT", cu), mth(N, L, "FRACT", cv); iu, iv = mth(N, L, "FLOOR", cu), mth(N, L, "FLOOR", cv); seed = mth(N, L, "MULTIPLY", sp.outputs[0], 977.0)
    band = lambda f, a, b, e=.02: mth(N, L, "MULTIPLY", rng(N, L, f, a - e, a + e), rng(N, L, f, b + e, b - e)); mul = lambda a, b: mth(N, L, "MULTIPLY", a, b); inv = lambda a: mth(N, L, "SUBTRACT", 1.0, a)
    def white(x, y): c = N.new("ShaderNodeCombineXYZ"); L.new(x, c.inputs[0]); (L.new(y, c.inputs[1]) if y is not None else None); L.new(seed, c.inputs[2]); q = node(N, "ShaderNodeTexWhiteNoise", noise_dimensions="3D"); L.new(c.outputs[0], q.inputs[0]); o = N.new("ShaderNodeSeparateColor"); L.new(q.outputs["Color"], o.inputs[0]); return o
    ws, wc = white(iu, iv), white(iu, None); up = N.new("ShaderNodeNewGeometry"); nz = N.new("ShaderNodeSeparateXYZ"); L.new(up.outputs["Normal"], nz.inputs[0]); side = mth(N, L, "LESS_THAN", nz.outputs[2], .5)
    def mixc(f, a, b):
        x = node(N, "ShaderNodeMix", data_type="RGBA", clamp_factor=True); L.new(f, x.inputs[0]); [(L.new(q, x.inputs[i]) if hasattr(q, "node") else setattr(x.inputs[i], "default_value", (*q, 1))) for i, q in ((6, a), (7, b))]; return x.outputs[2]
    r = N.new("ShaderNodeValToRGB"); E = r.color_ramp.elements; E[0].color = (1.0, .55, .22, 1); E[1].position = .95; E[1].color = (.70, .86, 1.0, 1); e = E.new(.55); e.color = (1.0, .76, .46, 1); L.new(ws.outputs[1], r.inputs[0])
    if glass:
        win = mul(mul(band(fu, .05, .95, .012), band(fv, .05, .80, .012)), side); lit = mth(N, L, "LESS_THAN", ws.outputs[0], mth(N, L, "MULTIPLY_ADD", sp.outputs[1], .20, .05)); tone = node(N, "ShaderNodeValToRGB"); E = tone.color_ramp.elements; E[0].color = (.020, .040, .060, 1); E[1].color = (.045, .070, .085, 1); L.new(sp.outputs[2], tone.inputs[0]); L.new(mixc(win, (.20, .21, .22), tone.outputs[0]), P.inputs["Base Color"]); L.new(rng(N, L, win, 0, 1, .45, .06), P.inputs["Roughness"]); P.inputs["IOR"].default_value = 1.9; pw = mul(mul(win, lit), mth(N, L, "MULTIPLY_ADD", ws.outputs[2], .75, .18)); wm = win
    else:
        bal = mul(mth(N, L, "GREATER_THAN", wc.outputs[0], .62), side); w1 = mul(band(fu, .26, .74), band(fv, .32, .80)); w2 = mul(band(fu, .08, .92), band(fv, .40, .90)); win = mul(mth(N, L, "ADD", mul(w1, inv(bal)), mul(w2, bal)), side); lit = mth(N, L, "LESS_THAN", ws.outputs[0], mth(N, L, "MULTIPLY_ADD", sp.outputs[1], .30, .09))
        b = N.new("ShaderNodeValToRGB"); b.color_ramp.interpolation = "CONSTANT"; E = b.color_ramp.elements; E[0].color = (*PAL[0], 1); E[1].position = 1 / len(PAL); E[1].color = (*PAL[1], 1)
        for i, c in enumerate(PAL[2:], 2): e = E.new(i / len(PAL)); e.color = (*c, 1)
        L.new(sp.outputs[2], b.inputs[0]); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.35, .06, 1); L.new(uv.outputs[0], mp.inputs[0]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 6; n.inputs["Roughness"].default_value = .7; L.new(mp.outputs[0], n.inputs[0]); stain = rng(N, L, n.outputs[0], .30, .70, .58, 1.06); slab = mul(band(fv, -.1, .09, .01), side); rail = mul(mul(bal, band(fu, .04, .96)), band(fv, .09, .38, .01)); shade = mth(N, L, "ADD", mul(stain, mth(N, L, "MULTIPLY_ADD", slab, .16, 1.0)), mul(rail, -.22)); vm = node(N, "ShaderNodeVectorMath", operation="SCALE"); L.new(b.outputs[0], vm.inputs[0]); L.new(shade, vm.inputs["Scale"]); L.new(mixc(win, vm.outputs[0], (.020, .027, .038)), P.inputs["Base Color"]); L.new(rng(N, L, win, 0, 1, .88, .10), P.inputs["Roughness"]); pw = mul(mul(win, lit), mth(N, L, "MULTIPLY_ADD", ws.outputs[2], 1.25, .25)); wm = mth(N, L, "MAXIMUM", win, mul(rail, .3))
        bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .25; bp.inputs["Strength"].default_value = .6; L.new(inv(wm), bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"])
    # lamps in the street warm only the lowest floors
    g = N.new("ShaderNodeSeparateXYZ"); L.new(up.outputs["Position"], g.inputs[0]); st = mul(mth(N, L, "EXPONENT", mth(N, L, "DIVIDE", g.outputs[2], -6.0)), .050); L.new(mixc(mth(N, L, "GREATER_THAN", pw, .01), (1.0, .56, .24), r.outputs[0]), P.inputs["Emission Color"]); L.new(mth(N, L, "ADD", pw, st), P.inputs["Emission Strength"]); return fog(m)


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


def grove(TR, rd, lift=1.15):
    # trees: three shapes of leafy crown
    TM = []; lf = K.mat("leaf", (.050, .085, .030), .9); N, L = lf.node_tree.nodes, lf.node_tree.links; P = N["Principled BSDF"]; oi = N.new("ShaderNodeObjectInfo"); tc = N.new("ShaderNodeTexCoord"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 5; n.inputs["Detail"].default_value = 6; L.new(tc.outputs["Object"], n.inputs["Vector"]); q = N.new("ShaderNodeValToRGB"); E = q.color_ramp.elements; E[0].position, E[0].color = .36, (.012, .024, .008, 1); E[1].position, E[1].color = .66, (.085, .135, .045, 1); L.new(mth(N, L, "MULTIPLY_ADD", oi.outputs["Random"], .14, mth(N, L, "SUBTRACT", n.outputs[0], .07)), q.inputs[0]); L.new(q.outputs[0], P.inputs["Base Color"]); fog(lf); nr = np.random.default_rng(5)
    for k in range(3):
        V, F, n0 = [], [], 0; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); bv = np.array([q.co[:] for q in bm.verts]); bf = np.array([[q.index for q in t.verts] for t in bm.faces]); bm.free()
        for _ in range(9): c = nr.normal(size=3) * (.42, .42, .26); rr = nr.uniform(.38, .62); d_ = 1 + .16 * np.sin(bv @ nr.normal(size=(3, 5)) * 5).sum(1, keepdims=True) * .5; V.append(bv * d_ * rr + c); F.append(bf + n0); n0 += len(bv)
        me = bpy.data.meshes.new("t%d" % k); me.from_pydata(np.vstack(V).tolist(), [], np.vstack(F).tolist()); me.materials.append(lf); TM.append(me)
    for (x, y, r_) in TR:
        o = bpy.data.objects.new("t", rd.choice(TM)); K.col.objects.link(o); o.location = (x, y, r_ * lift); o.scale = (r_, r_, r_ * rd.uniform(.85, 1.2)); o.rotation_euler[2] = rd.uniform(0, 6)


RIVER = lambda x: -285 + 62 * math.sin(x / 340 + .6) + 24 * math.sin(x / 151)      # the river's centre line
RW = 58
def wet(x, y, m=0): return abs(y - RIVER(x)) < RW + m
def city(R=3000, seed=4):
    rd = random.Random(seed); B, GL, RF, PV = Mesh(), Mesh(), Mesh(), Mesh(); gx, gy = [], []; x = -R
    while x < R: gx.append((x, rd.choice((10, 10, 10, 24)))); x += rd.uniform(88, 150)
    y = -R
    while y < R: gy.append((y, rd.choice((10, 10, 11, 26)))); y += rd.uniform(90, 165)
    TR = []; lot = lambda c, w, e: any(wet(c[0] + a * w / 2, c[1] + b * e / 2, 13) for a in (-1, 0, 1) for b in (-1, 0, 1))
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            x0, x1, y0, y1 = gx[i][0] + gx[i][1] / 2 + 5, gx[i + 1][0] - gx[i + 1][1] / 2 - 5, gy[j][0] + gy[j][1] / 2 + 5, gy[j + 1][0] - gy[j + 1][1] / 2 - 5; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d = math.hypot(cx, cy)
            if d > R or cy < YC: continue
            if d < 1700:                                                 # street trees round every block
                for q in np.arange(x0, x1, 11): TR += [(q + rd.uniform(-2, 2), yy, rd.uniform(2.4, 4.2)) for yy in (y0 - 1.5, y1 + 1.5) if rd.random() < .62]
                for q in np.arange(y0, y1, 11): TR += [(xx, q + rd.uniform(-2, 2), rd.uniform(2.4, 4.2)) for xx in (x0 - 1.5, x1 + 1.5) if rd.random() < .62]
            if rd.random() < .085:                                       # a park
                for _ in range(120): TR.append((rd.uniform(x0, x1), rd.uniform(y0, y1), rd.uniform(3.4, 7)))
                continue
            cen = math.exp(-((cx - 150) ** 2 + (cy - 330) ** 2) / 430 ** 2) + .85 * math.exp(-((cx + 560) ** 2 + (cy - 760) ** 2) / 380 ** 2) + .7 * math.exp(-((cx - 900) ** 2 + (cy - 900) ** 2) / 420 ** 2); big = rd.random() < .22 + cen * .6; n0 = rd.uniform(38, 56) if big else rd.uniform(23, 34); nx, ny = max(1, round((x1 - x0) / n0)), max(1, round((y1 - y0) / n0)); wx, wy = (x1 - x0) / nx, (y1 - y0) / ny; est = rd.randint(9, 16); hue = rd.random(); society = big and rd.random() < .5       # a housing society: equal towers
            for a in range(nx):
                for b in range(ny):
                    c = (x0 + (a + .5) * wx, y0 + (b + .5) * wy)
                    if 0 < a < nx - 1 and 0 < b < ny - 1 and rd.random() < .4: TR += [(c[0] + rd.uniform(-9, 9), c[1] + rd.uniform(-9, 9), rd.uniform(3, 5.5)) for _ in range(5)]; continue
                    fl = est if society else (rd.randint(7, 13) if big else rd.choice((3, 4, 4, 5, 5, 6, 7, 8))) + int(big and rd.random() < cen) * rd.randint(6, 26); h = fl * 3.2 + .9; w, e = wx * rd.uniform(.58, .76) if big else wx * rd.uniform(.78, .92), wy * rd.uniform(.58, .76) if big else wy * rd.uniform(.78, .92)
                    if lot(c, w, e): continue
                    t = (rd.random(), rd.random() ** 1.7, hue if society else rd.random()); gl = fl > 17 and rd.random() < .55; M = GL if gl else B; top = h
                    if gl: M.box(c, w, e, 0, h, 0, t); q = rd.uniform(.55, .8); M.box((c[0], c[1]), w * q, e * q, h, h + 3 * 3.2, 0, t); top = h + 9.6; RF.box(c, .6, .6, top, top + rd.uniform(12, 26), 0)
                    elif big:                                            # slab with wings, and a lift tower
                        M.box(c, w * .62, e, 0, h, 0, t); M.box(c, w, e * .46, 0, h - 3.2 * rd.randint(0, 2), 0, t); M.box((c[0] + w * .12, c[1]), 6, 8, h, h + 5.5, 0, t)
                    else:
                        M.box(c, w, e, 0, h, 0, t)
                        if rd.random() < .4: M.box((c[0] - w * .2, c[1] + e * .1), w * .55, e * .7, h, h + 3.2, 0, t)
                    for cc, ww, ee, hh in (((c, w * .62, e, h), (c, w, e * .46, 0)) if big and not gl else ((c, w, e, h),)):       # parapet and roof slab
                        if d > 2000 or not hh: continue
                        RF.box(cc, ww - .7, ee - .7, hh, hh + .06, 0)
                        for px, py, sx, sy in ((0, -ee / 2 + .15, ww, .3), (0, ee / 2 - .15, ww, .3), (-ww / 2 + .15, 0, .3, ee), (ww / 2 - .15, 0, .3, ee)): RF.box((cc[0] + px, cc[1] + py), sx, sy, hh, hh + 1.0, 0)
                        for _ in range(rd.randint(2, 4)): q = (cc[0] + rd.uniform(-.36, .36) * ww, cc[1] + rd.uniform(-.36, .36) * ee); RF.box(q, 1.9, 1.9, hh + .8, hh + 2.5, rd.uniform(0, 1))
                        if rd.random() < .33: [PV.box((cc[0] - ww * .2 + k * 2.6, cc[1] - ee * .22), 2.1, 5.2, hh + .7, hh + .85, 0) for k in range(4)]
    B.make(wall_mat()); GL.make(wall_mat(True)); rf = K.mat("roof", (.27, .255, .235), .9); RF.make(fog(rf)); PV.make(fog(K.mat("pv", (.010, .016, .040), .12)))
    # ground: lawns and dust between the houses, asphalt on the roads
    g = K.mat("ground", (.075, .070, .060), .9); N, L = g.node_tree.nodes, g.node_tree.links; P = N["Principled BSDF"]; ge = N.new("ShaderNodeNewGeometry"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .012; n.inputs["Detail"].default_value = 3; L.new(ge.outputs["Position"], n.inputs["Vector"]); q = N.new("ShaderNodeValToRGB"); E = q.color_ramp.elements; E[0].position, E[0].color = .40, (.030, .045, .020, 1); E[1].position, E[1].color = .58, (.125, .110, .090, 1); L.new(n.outputs[0], q.inputs[0]); L.new(q.outputs[0], P.inputs["Base Color"]); fog(g); e = 9000; quad = lambda nm, x0, x1, y0, y1, z, m: K.add(nm, (lambda me: (me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]), me)[1])(bpy.data.meshes.new(nm)), m, None, False); quad("g", -e, e, -e, e, 0, g)
    rm = K.mat("road", (.050, .050, .053), .55); N, L = rm.node_tree.nodes, rm.node_tree.links; P = N["Principled BSDF"]; ge = N.new("ShaderNodeNewGeometry"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .05; L.new(ge.outputs["Position"], n.inputs["Vector"]); P.inputs["Emission Color"].default_value = (1.0, .58, .28, 1); L.new(rng(N, L, n.outputs[0], .30, .70, .018, .055), P.inputs["Emission Strength"]); fog(rm); pave = fog(K.mat("pave", (.20, .19, .175), .9)); lane = fog(K.mat("lane", (.42, .41, .38), .8)); RD, PA, LN, BR = Mesh(), Mesh(), Mesh(), Mesh()
    for (x, w) in gx:
        PA.box((x, (YC + R) / 2), w + 8, R - YC, 0, .10, 0); RD.box((x, (YC + R) / 2), w, R - YC, .0, .16, 0)
        if w > 15: LN.box((x, (YC + R) / 2), 1.2, R - YC, .1, .30, 0)
        yb = RIVER(x); BR.box((x, yb), w + 5, 2 * RW + 26, 4.6, 6.0, 0); RD.box((x, yb), w, 2 * RW + 26, 5.9, 6.04, 0); [BR.box((x + k * (w / 2 + 2.3), yb), .4, 2 * RW + 26, 6, 7.1, 0) for k in (-1, 1)]; [BR.box((x, yb + k), w + 1, 2.4, -2, 4.7, 0) for k in (-36, -12, 12, 36)]
    for (y, w) in gy:
        if y < YC: continue
        xs = np.arange(-R, R, 24)
        for xx in xs:
            if not wet(xx, y, 14) and not wet(xx + 12, y, 14) and not wet(xx - 12, y, 14): PA.box((xx, y), 24.1, w + 8, 0, .12, 0); RD.box((xx, y), 24.1, w, 0, .18, 0)
    PA.make(pave); RD.make(rm); LN.make(lane); BR.make(fog(K.mat("bridge", (.36, .34, .31), .8)))
    # the river: dark moving water that mirrors the sky and the lamps, stone banks
    wm = K.mat("water", (.010, .020, .026), .05); N, L = wm.node_tree.nodes, wm.node_tree.links; P = N["Principled BSDF"]; P.inputs["IOR"].default_value = 1.33; ge = N.new("ShaderNodeNewGeometry"); wv = None
    for sc, am in ((.055, 1.0), (.21, .45)): n = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = 3; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (.45, 1.5, 1); L.new(ge.outputs["Position"], mp.inputs[0]); L.new(mp.outputs[0], n.inputs["Vector"]); key(n.inputs["W"], [(0, 0), (LEN / FPS, LEN / FPS * .5)]); q = mth(N, L, "MULTIPLY", n.outputs[0], am); wv = q if wv is None else mth(N, L, "ADD", wv, q)
    bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .9; bp.inputs["Strength"].default_value = .22; L.new(wv, bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"]); fog(wm); xs = np.arange(-R - 600, R + 601, 12); V, F = [], []
    for k, x in enumerate(xs): V += [(x, RIVER(x) - RW, .34), (x, RIVER(x) + RW, .34)]; F += [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1)] if k < len(xs) - 1 else []
    me = bpy.data.meshes.new("wa"); me.from_pydata(V, [], F); K.add("wa", me, wm, None, False); bk = Mesh()
    for x in xs[:-1]:
        for sg in (-1, 1): a0, a1 = RIVER(x) + sg * (RW + 2), RIVER(x + 12) + sg * (RW + 2); bk.box((x + 6, (a0 + a1) / 2), 12.6, 5, 0, 2.3, math.atan2(a1 - a0, 12)); TR += [(x + rd.uniform(0, 12), a0 + sg * rd.uniform(6, 11), rd.uniform(3, 5.6))] if abs(x) < 1500 and rd.random() < .7 else []
    bk.make(fog(K.mat("bank", (.27, .25, .22), .9)))
    # street lamps and traffic: small, as they really are from the air
    LA, LW = [], []
    for (x, w) in gx:
        for y in np.arange(YC, R, 38): o_ = 6 if wet(x, y, 12) else 0; (LW if w > 15 else LA).extend([(x + s * (w / 2 + .8), y, 8.5 + o_) for s in ((-1, 1) if w > 15 else (1,))] if math.hypot(x, y) < R else [])
    for (y, w) in gy:
        if y < YC: continue
        for x in np.arange(-R, R, 38): (LW if w > 15 else LA).extend([(x, y + s * (w / 2 + .8), 8.5) for s in ((-1, 1) if w > 15 else (1,))] if math.hypot(x, y) < R and not wet(x, y, 14) else [])
    dots(LA, .30, glow("lampa", (1.0, .56, .22), 7)); dots(LW, .36, glow("lampw", (1.0, .80, .56), 9)); hw, tl = glow("headl", (1.0, .93, .80), 6), glow("taill", (1.0, .06, .03), 2.2); CARS = [Mesh() for _ in range(4)]; cm = [fog(K.mat("car%d" % i, c, .25)) for i, c in enumerate(((.55, .55, .55), (.06, .065, .07), (.34, .04, .03), (.30, .31, .33)))]
    for (p, w) in gx:                                                    # traffic runs along the avenues toward and away from us
        for sgn in (1, -1):
            lanes = (2.4, 5.6, 8.8) if w > 15 else (2.4,); Q, CB = [], [Mesh() for _ in range(4)]
            for la in lanes:
                z = -R
                while z < R:
                    z += rd.expovariate(1 / (26 if w > 15 else 60)) + 8; o = p - sgn * la
                    if math.hypot(o, z) > R or z < YC or wet(p, z, 95): continue
                    Q += [(o - .65, z + sgn * 2.1, .75), (o + .65, z + sgn * 2.1, .75)] if sgn < 0 else [(o - .65, z - 2.1, .85), (o + .65, z - 2.1, .85)]
                    if math.hypot(o, z) < 1500: k = rd.randrange(4); CB[k].box((o, z), 1.75, 4.1, .35, 1.05, 0); CB[k].box((o, z - .2 * sgn), 1.55, 2.2, 1.0, 1.55, 0)
            obs = ([dots(Q, .20, hw if sgn < 0 else tl)] if Q else []) + [c.make(m) for c, m in zip(CB, cm) if c.n]; v = rd.uniform(8, 13) * sgn
            for ob in obs:
                for f in (0, LEN): ob.location[1] = v * f / FPS; ob.keyframe_insert("location", frame=f)
    grove([q for q in TR if math.hypot(q[0], q[1]) < 1700 and q[1] > YC and not wet(q[0], q[1], 3)], rd)
    dots(sorted({(round(p[0]), round(p[1]), round(p[2])) for p in RF.V if p[2] > 104})[::4], .45, glow("avi", (1.0, .04, .02), 5))


def flight(t):
    """out to the far target and back again in one smooth loop"""
    u = sat((t - 2.0) / 3.6); w = .5 - .5 * math.cos(2 * math.pi * u); return CH + Vector((260 * math.sin(2 * math.pi * u), 1500 * w, 70 * w))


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
        t = f / FPS; q = sm((t - 1.15) / 1.0)
        if A.shot in ("chakra", "return"):
            u = f / LEN; root.rotation_euler = (math.radians(lerp(74, 86, sm(u))), 0, math.radians(lerp(-38, 24, sm(u)))) if A.shot == "chakra" else (math.radians(70), math.radians(14 * math.sin(t * 1.3)), 0); root.keyframe_insert("rotation_euler", frame=f); spin.rotation_euler = (0, 0, (1.3 if A.shot == "chakra" else 3.2) * t); spin.keyframe_insert("rotation_euler", frame=f)
            if A.shot == "return": root.location = flight(t); root.keyframe_insert("location", frame=f)
            continue
        root.rotation_euler = (lerp(math.radians(83), math.radians(44), q), 0, math.radians(lerp(-16, 0, q))); root.keyframe_insert("rotation_euler", frame=f); spin.rotation_euler = (0, 0, 1.15 * t + .9 * max(0, t - 1.1) ** 2 if t < 2.6 else 1.15 * t + .9 * 2.25 + 2.7 * (t - 2.6)); spin.keyframe_insert("rotation_euler", frame=f); k = 1 + .10 * math.exp(-((t - T_OPEN) / .16) ** 2); k *= lerp(1, 2.3, sm((t - 1.1) / 1.7)); root.scale = (k,) * 3; root.keyframe_insert("scale", frame=f)
    key(lit.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], [(0, 5), (1.2, 6), (T_OPEN, 18), (2.4, 5), (LEN / FPS, 3.5)] if A.shot not in ('chakra', 'return') else [(0, 9), (LEN / FPS, 9)])
    c = CH
    K.area(c + Vector((-60, -75, 45)), c, 60, 60, 62000, (1, .80, .52)); K.area(c + Vector((75, -50, 20)), c, 25, 70, 60000, (.35, .58, 1)); K.area(c + Vector((10, 50, 70)), c, 80, 30, 90000, (1, .70, .35)); K.area(c + Vector((0, -70, -60)), c, 70, 20, 34000, (1, .55, .22))
    p = bpy.data.lights.new("cl", "POINT"); p.color = (1, .62, .22); p.shadow_soft_size = 24; o = bpy.data.objects.new("cl", p); K.col.objects.link(o); o.location = c - Vector((0, 0, 20))
    for t, e in ((0, 5e5), (1.3, 7e5), (T_OPEN, 9e6), (2.6, 3e6), (LEN / FPS, 2.4e6)) if A.shot not in ('chakra', 'return') else ((0, 7e5), (LEN / FPS, 7e5)): p.energy = e; p.keyframe_insert("energy", frame=t * FPS)


# ── the shield ─────────────────────────────────────────────────────────────────────────────────────────
def hexgrid(DR=DR, th=.34):
    """geodesic cells (the dual of an icosphere) as one thin wire mesh on the dome"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); bm.faces.ensure_lookup_table(); C = [f.calc_center_median().normalized() for f in bm.faces]; E = [(e.link_faces[0].index, e.link_faces[1].index) for e in bm.edges]; bm.free(); cv = bpy.data.curves.new("hx", "CURVE"); cv.dimensions = "3D"; cv.bevel_depth = th; cv.bevel_resolution = 1
    for a, b in E:
        if C[a].z < .12 or C[b].z < .12: continue
        s = cv.splines.new("POLY"); s.points.add(1); s.points[0].co = (*(C[a] * DR), 1); s.points[1].co = (*(C[b] * DR), 1)
    o = bpy.data.objects.new("hx", cv); K.col.objects.link(o); o.location = DC; return o


def shield(DR=DR, COL=(1.0, .58, .22, 1), FR=None, HD=None, TH=None, gain=1.0, th=.34):
    ZT = math.radians(82); HD = HD or HITDIR; TH = T_HIT if TH is None else TH; FR = FR or [(0, -.5), (T_OPEN, -.12)] + [(T_OPEN + (T_FULL - T_OPEN) * i / 12, -.12 + (ZT + .22) * sm(i / 12)) for i in range(1, 13)]
    def mk(kind):
        m = bpy.data.materials.new("sh" + kind); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); nv = node(N, "ShaderNodeVectorMath", operation="NORMALIZE"); L.new(tc.outputs["Object"], nv.inputs[0]); s = N.new("ShaderNodeSeparateXYZ"); L.new(nv.outputs[0], s.inputs[0]); th = mth(N, L, "ARCCOSINE", s.outputs[2])
        fr = N.new("ShaderNodeValue"); key(fr.outputs[0], FR); d = mth(N, L, "SUBTRACT", fr.outputs[0], th); on = rng(N, L, d, 0, .05); front = mth(N, L, "MULTIPLY", mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", mth(N, L, "ABSOLUTE", d), -26.0)), 1.0)
        # ripples from the place of the hit
        dp = node(N, "ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(nv.outputs[0], dp.inputs[0]); dp.inputs[1].default_value = HD; ha = mth(N, L, "ARCCOSINE", mth(N, L, "MINIMUM", dp.outputs["Value"], .99999)); rp = None
        for dly, am in ((0, 1.0), (.20, .7), (.42, .45)):
            rv = N.new("ShaderNodeValue"); key(rv.outputs[0], [(0, -1), (TH + dly - .03, -1), (TH + dly, 0), (TH + dly + 2.2, 1.55)]); w = mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", mth(N, L, "POWER", mth(N, L, "MULTIPLY", mth(N, L, "SUBTRACT", ha, rv.outputs[0]), 24.0), 2.0), -1.0)); w = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", w, am), rng(N, L, rv.outputs[0], 0, 1.25, 1.0, 0.0)); rp = w if rp is None else mth(N, L, "ADD", rp, w)
        near = N.new("ShaderNodeValue"); key(near.outputs[0], [(0, 0), (TH - .03, 0), (TH + .04, 1.0), (TH + .9, .25), (LEN / FPS + .2, .12)]); spot = mth(N, L, "MULTIPLY", mth(N, L, "EXPONENT", mth(N, L, "MULTIPLY", ha, -7.0)), near.outputs[0]); base = rng(N, L, th, .55, 1.45, 1.0, .35)
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; edge = mth(N, L, "POWER", lw.outputs["Facing"], 3.2); lit = mth(N, L, "MULTIPLY", on, base)
        if kind == "film": I = mth(N, L, "ADD", mth(N, L, "MULTIPLY", lit, mth(N, L, "MULTIPLY_ADD", edge, .16, .0015)), mth(N, L, "ADD", mth(N, L, "MULTIPLY", front, .42), mth(N, L, "ADD", mth(N, L, "MULTIPLY", rp, .13), mth(N, L, "MULTIPLY", spot, .45))))
        else: I = mth(N, L, "ADD", mth(N, L, "MULTIPLY", lit, mth(N, L, "MULTIPLY_ADD", edge, .30, .060)), mth(N, L, "ADD", mth(N, L, "MULTIPLY", front, 2.0), mth(N, L, "ADD", mth(N, L, "MULTIPLY", rp, 1.0), mth(N, L, "MULTIPLY", spot, 1.5))))
        I = mth(N, L, "MULTIPLY", I, gain); I = mth(N, L, "MULTIPLY", I, rng(N, L, mth(N, L, "ADD", fr.outputs[0], 0), -.13, -.05)); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = COL; L.new(I, em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; return m
    o = K.lathe([(max(DR * math.sin(ZT * i / 90), .0001), DR * math.cos(ZT * i / 90)) for i in range(91)], mk("film"), 200); o.location = DC; h = hexgrid(DR, th); h.data.materials.append(mk("wire"))
    for q in (o, h):
        for a in ("diffuse", "shadow", "transmission"): setattr(q, "visible_" + a, False)


# ── the missile: stopped on the shield, high above the city ───────────────────────────────────────────
def body(s=2.4, flame=True):
    """nose at the origin, pointing to +z"""
    root = K.empty(); skin = K.mat("msk", (.34, .35, .36), .35, .6); fire = K.mat("mfire", (0, 0, 0), emit=(1, .42, .10), power=60); core = K.mat("mcore", (0, 0, 0), emit=(1, .80, .48), power=160)
    K.lathe([(.0001, 0), (.25 * s, -1.1 * s), (.42 * s, -2.4 * s), (.45 * s, -3.4 * s), (.45 * s, -9.0 * s), (.36 * s, -9.3 * s), (.0001, -9.3 * s)], skin, 48, root)
    for i in range(4):
        for L_ in ([(.42, -9.1), (1.45, -9.3), (1.45, -8.5), (.42, -7.2)], [(.42, -3.9), (.95, -4.1), (.95, -3.8), (.42, -3.0)]):
            o = K.plate([[(x * s, y * s) for x, y in L_]], .07 * s, skin, .02 * s, parent=root); o.rotation_euler = (math.pi / 2, 0, i * math.pi / 2 + .785)
    for z_ in (-3.5, -6.2, -8.9): K.lathe([(.455 * s, (z_ - .05) * s), (.468 * s, z_ * s), (.455 * s, (z_ + .05) * s)], skin, 48, root)
    if not flame: return root
    for rad, ln_, col_, k_ in ((.95, 17, (1, .30, .05, 1), 7.0), (.60, 11, (1, .52, .16, 1), 22.0), (.34, 6.5, (1, .80, .52, 1), 70.0)):
        pf = [(s * rad * (.44 + .56 * math.sin(min(1, q * 3.2) * math.pi / 2)) * (1 - q) ** .62 + .0001, -(9.25 + ln_ * q) * s) for q in np.linspace(0, 1, 26)]; m = bpy.data.materials.new("flame"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], z.inputs[0]); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; nz = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); nz.inputs["Scale"].default_value = 1.1 / s; nz.inputs["Detail"].default_value = 3; L.new(tc.outputs["Object"], nz.inputs["Vector"]); key(nz.inputs["W"], [(0, 0), (LEN / FPS, 9 * LEN / FPS)])
        I = mth(N, L, "MULTIPLY", mth(N, L, "POWER", mth(N, L, "SUBTRACT", 1.0, lw.outputs["Facing"]), 1.7), mth(N, L, "MULTIPLY", rng(N, L, z.outputs[2], -(9.25 + ln_) * s, -(9.25 + ln_ * .15) * s), rng(N, L, nz.outputs[0], .25, .7, .55, 1.0))); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = col_; L.new(mth(N, L, "MULTIPLY", I, k_), em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; K.lathe(pf, m, 40, root)
    return root


def rocket(HIT, dr, SP, gone, show=1.2, s=2.4, L0=900, glow_=5.0, end=None):
    """flies along -dr and reaches HIT at second `gone`, with a glowing trail"""
    HIT = Vector(HIT); dr = Vector(dr).normalized(); root = body(s); root.rotation_euler = (-dr).to_track_quat("Z", "Y").to_euler()
    for f in range(-1, LEN + 2): t = f / FPS; root.location = HIT + dr * SP * max(0, gone - t); root.keyframe_insert("location", frame=f)
    for o in [o for o in bpy.data.objects if o.parent == root]:
        for f, h in ((0, True), (int(show * FPS), False), (int(math.ceil(gone * FPS)), True)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
    # glowing trail along its path: bright behind the missile, fading with age, gone soon after the hit
    q = K.lathe([(1.2, 0), (2.6, 80), (4.6, 400), (7.5, L0)], None, 24); q.location = HIT; q.rotation_euler = dr.to_track_quat("Z", "Y").to_euler(); m = bpy.data.materials.new("trail"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], z.inputs[0]); hd = N.new("ShaderNodeValue"); key(hd.outputs[0], [(0, SP * gone), (gone, 0), (gone + 2, -SP * 1.1)]); ag = mth(N, L, "SUBTRACT", z.outputs[2], hd.outputs[0]); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .06; no.inputs["Detail"].default_value = 5; L.new(tc.outputs["Object"], no.inputs[0]); I = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", rng(N, L, ag, 20, 34), mth(N, L, "EXPONENT", mth(N, L, "DIVIDE", ag, -170.0))), rng(N, L, no.outputs[0], .3, .7, .35, 1.0)); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; I = mth(N, L, "MULTIPLY", I, mth(N, L, "POWER", mth(N, L, "SUBTRACT", 1.0, lw.outputs["Facing"]), 2.0)); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .55, .26, 1); L.new(mth(N, L, "MULTIPLY", I, glow_), em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; q.data.materials.append(m)


def burst(HIT, HITDIR, gone, n=760, R=1.0, smoke=True, light=1.0, thin=1.0):
    HIT, HITDIR = Vector(HIT), Vector(HITDIR).normalized()
    # the burst: a short flash, sparks that slide off the dome, a little glowing smoke
    fl = bpy.data.lights.new("fl", "POINT"); fl.color = (1, .78, .50); fl.shadow_soft_size = 12; o = bpy.data.objects.new("fl", fl); K.col.objects.link(o); o.location = HIT + HITDIR * 14
    for t, e in ((0, 0), (gone - .04, 0), (gone + .03, 1.3e7), (gone + .25, 4e6), (gone + .8, 3e5), (gone + 1.4, 0)): fl.energy = e * light; fl.keyframe_insert("energy", frame=t * FPS)
    rd = np.random.default_rng(3); up = np.array(HITDIR); dv = rd.normal(size=(n, 3)); dv -= (dv @ up)[:, None] * up * np.where(dv @ up < 0, 1.6, .3)[:, None]; dv /= np.linalg.norm(dv, axis=1)[:, None]; sp = rd.gamma(2.2, 42, n) * R; life = rd.uniform(.45, 1.25, n); mt = K.mat("spark", (0, 0, 0), emit=(1, .50, .15), power=26); mt.cycles.emission_sampling = "NONE"
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); me = bpy.data.meshes.new("sp"); bm.to_mesh(me); bm.free(); me.materials.append(mt)
    for i in range(n):
        o = bpy.data.objects.new("sp", me); K.col.objects.link(o); pos = lambda a: Vector(HIT) + Vector((up * 3 + dv[i] * sp[i] * (1 - math.exp(-2.1 * a)) / 2.1 * 1.0).tolist()) + Vector((0, 0, -16 * a * a * R)); f0 = int(gone * FPS)
        o.scale = (0, 0, 0); o.keyframe_insert("scale", frame=0); o.keyframe_insert("scale", frame=f0)
        for f in range(f0 + 1, min(LEN + 2, f0 + int(life[i] * FPS) + 2)):
            a = (f / FPS - gone); p, v = pos(a), pos(a + .02) - pos(a); k = max(0, 1 - a / life[i]) ** .7; o.location = p; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = v.to_track_quat("Z", "Y"); o.scale = (.26 * k * R ** .5 * thin, .26 * k * R ** .5 * thin, (.4 * R ** .5 * thin + v.length / .02 * .040 * min(1, thin * 1.5)) * k); [o.keyframe_insert(c, frame=f) for c in ("location", "rotation_quaternion", "scale")]
    if not smoke: return
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1); me = bpy.data.meshes.new("fb"); bm.to_mesh(me); bm.free(); m = bpy.data.materials.new("fb"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.7; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = .62; L.new(tc.outputs["Object"], no.inputs[0]); ln = node(N, "ShaderNodeVectorMath", operation="LENGTH"); L.new(tc.outputs["Object"], ln.inputs[0]); den = mth(N, L, "MULTIPLY", rng(N, L, mth(N, L, "MULTIPLY_ADD", no.outputs[0], 1.15, mth(N, L, "MULTIPLY", ln.outputs["Value"], -.85)), .02, .42), 1.0); dk = N.new("ShaderNodeValue"); key(dk.outputs[0], [(0, 0), (gone - .03, 0), (gone + .03, .22), (gone + .5, .05), (gone + 1.3, .012), (gone + 2.2, 0)]); ek = N.new("ShaderNodeValue"); key(ek.outputs[0], [(0, 0), (gone - .03, 0), (gone + .03, 9), (gone + .22, 1.5), (gone + .7, .03), (gone + 1.1, 0)]); pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (.5, .45, .42, 1); pv.inputs["Emission Color"].default_value = (1, .48, .14, 1); L.new(mth(N, L, "MULTIPLY", den, dk.outputs[0]), pv.inputs["Density"]); L.new(mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", den, den), ek.outputs[0]), pv.inputs["Emission Strength"]); L.new(pv.outputs[0], out.inputs[1]); o = K.add("fb", me, m); o.location = HIT + HITDIR * 10 * R
    for t, r in ((0, .01), (gone - .03, .01), (gone + .03, 14), (gone + .2, 30), (gone + .6, 42), (gone + 2.2, 58)): o.scale = (r * R,) * 3; o.keyframe_insert("scale", frame=t * FPS)


def missile(): rocket(HIT, (.42, .05, .90), 430.0, T_HIT); burst(HIT, HITDIR, T_HIT)


def clouds(z=-420):
    """a sea of cloud under the moon"""
    n = 420; E = 5200; rg = np.random.default_rng(5); h = np.zeros((n, n), np.float32)
    for c_, a_ in ((7, 1.0), (15, .62), (31, .42), (62, .24), (120, .12)): g = rg.random((c_, c_)).astype(np.float32); g = cv2.resize(cv2.GaussianBlur(g, (0, 0), .8), (n, n), interpolation=cv2.INTER_CUBIC); g = (g - g.min()) / (g.max() - g.min()); h += a_ * (1 - np.abs(2 * g - 1)) ** (1.0 if c_ < 20 else .75)
    h = (h - h.min()) / (h.max() - h.min()); h = cv2.GaussianBlur(np.clip((h - .25) / .75, 0, 1), (0, 0), 1.6) ** 1.1 * 420; x = np.linspace(-E, E, n); V = np.stack([np.repeat(x[None], n, 0), np.repeat(x[:, None], n, 1) + 2400, h + z], -1).reshape(-1, 3); i = np.arange(n * n).reshape(n, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new("cl"); me.from_pydata(V.tolist(), [], F.tolist()); m = K.mat("cloud", (.72, .78, .90), 1.0); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"], sp.inputs[0]); cm = node(N, "ShaderNodeMix", data_type="RGBA"); L.new(rng(N, L, sp.outputs[2], z + 190, z, 0, 1), cm.inputs[0]); cm.inputs[6].default_value = (.075, .105, .19, 1); cm.inputs[7].default_value = (.20, .11, .075, 1); L.new(cm.outputs[2], P.inputs["Emission Color"]); P.inputs["Emission Strength"].default_value = .62; P.inputs["Subsurface Weight"].default_value = 0; no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .02; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .66; L.new(g.outputs["Position"], no.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 60; bp.inputs["Strength"].default_value = .10; L.new(no.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"]); K.add("cl", me, fog(m, 3600)); bpy.data.lights["moon"].energy = .85


def near(shot):
    """what fills the sky shots"""
    if shot == "chakra": city(); chakra()
    elif shot == "return": city(); chakra(); burst(CH + Vector((0, 1540, 70)), (0, -1, .2), 3.82, 500, 2.2, False, 1.0)
    elif shot == "layers":
        city(); H1, H2 = Vector((.50, -.45, .74)).normalized(), Vector((.28, -.42, .86)).normalized(); on = lambda a: [(0, -.5), (a, -.12)] + [(a + 1.0 * i / 8, -.12 + 1.65 * sm(i / 8)) for i in range(1, 9)]; p2 = DC + H2 * 480; d = Vector((.38, -.06, .92)).normalized(); sp = 250.0; b = (p2 - DC).dot(d); tt = -b + math.sqrt(b * b - (480 ** 2 - 680 ** 2)); H1 = ((p2 + d * tt) - DC).normalized()
        shield(300, (1.0, .40, .055, 1), on(2.9), H2, 99, .9, .5); shield(480, (.55, .85, 1.0, 1), on(2.4), H2, 5.9, .42, .6); shield(680, (.10, .45, 1.0, 1), on(1.9), H1, 5.9 - tt / sp, .55, .7); rocket(p2, d, sp, 5.9, 2.9, 2.6, 700); burst(p2, H2, 5.9)
    elif shot == "build": city(); chakra_off = shield(FR=[(0, .18), (LEN / FPS, .95)], TH=99)
    elif shot == "kill": city(); P = Vector((30, 0, 660)); d = Vector((.80, .25, .52)).normalized(); rocket(P + d * 12, d, 520, 1.55, 0, 2.4, 1000); u = Vector((-.42, -.30, -.85)).normalized(); rocket(P + u * 6, u, 430, 1.55, 0, 1.7, 900, 6.5); burst(P, (-.2, -.3, .9), 1.55, 900, 1.5, True, .6)
    elif shot == "inc": city(); d = Vector((-.93, .18, .32)).normalized(); rocket(Vector((0, 0, 820)) - d * 900, d, 300, (LEN / FPS) * .5 + 3.0, 0, 2.6, 2600, 2.2); o = K.area((-20, -40, 30), (0, 0, 0), 30, 30, 30000, (.6, .75, 1))


def spline(K_, t):
    """monotone cubic through the camera keys"""
    T = [k[0] for k in K_]; Y = np.array([k[1:] for k in K_], float); t = min(max(t, T[0]), T[-1]); i = min(max(np.searchsorted(T, t, "right") - 1, 0), len(T) - 2); h = np.diff(T); D = np.diff(Y, axis=0) / h[:, None]; M = np.zeros_like(Y); M[0], M[-1] = D[0] * .6, D[-1] * .6
    for j in range(1, len(T) - 1): s = D[j - 1] * D[j] > 0; M[j] = np.where(s, 2 * D[j - 1] * D[j] / np.where(s, D[j - 1] + D[j], 1), 0)
    q = (t - T[i]) / h[i]; return (2 * q ** 3 - 3 * q * q + 1) * Y[i] + (q ** 3 - 2 * q * q + q) * h[i] * M[i] + (-2 * q ** 3 + 3 * q * q) * Y[i + 1] + (q ** 3 - q * q) * h[i] * M[i + 1]


z = CH.z
CAM = {"open": {True: [(0, -20, -108, z - 16, 0, 0, z - 4, 30), (.95, -12, -136, z - 19, 0, 0, z - 5, 30), (2.75, 20, -1020, 330, 0, 0, 262, 28), (LEN / FPS, 44, -1120, 316, 0, 0, 262, 28)],
                False: [(0, -20, -100, z - 12, 0, 0, z - 2, 30), (.95, -10, -122, z - 16, 0, 0, z - 3, 30), (2.75, 30, -930, 330, 0, 0, 232, 27), (LEN / FPS, 70, -1030, 318, 0, 0, 228, 27)]}}


CAM["chakra"] = {True: [(0, -26, -104, z - 26, 0, 0, z + 2, 30), (LEN / FPS, 22, -92, z - 8, 0, 0, z + 2, 30)], False: [(0, -46, -96, z - 22, 2, 0, z + 1, 30), (LEN / FPS, 34, -88, z - 6, 2, 0, z + 1, 30)]}
CAM["return"] = {k: [(0, 0, -124, z + 2, 0, 200, z + 12, 30), (LEN / FPS, 6, -134, z + 10, 0, 200, z + 20, 30)] for k in (True, False)}
CAM["layers"] = {k: [(0, -40, -1330, 300, 0, 0, 300, 27), (LEN / FPS, 90, -1520, 330, 0, 0, 330, 27)] for k in (True, False)}
CAM["build"] = {k: [(0, -140, -960, 215, 0, 0, 262, 28), (LEN / FPS, 60, -1060, 250, 0, 0, 262, 28)] for k in (True, False)}
CAM["kill"] = {True: [(0, -40, -560, 560, 20, 0, 640, 28), (LEN / FPS, 10, -470, 570, 26, 0, 636, 28)], False: [(0, -40, -430, 560, 10, 0, 630, 26), (LEN / FPS, 20, -360, 575, 20, 0, 640, 26)]}


def build():
    if GEAR: exec(compile(open(os.path.join(HERE, "blender_gear.py")).read(), "blender_gear.py", "exec"), globals())
    else: world()
    if A.shot == "open": city(); chakra(); shield(); missile()
    elif not GEAR: near(A.shot)
    cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); K.col.objects.link(cam); S.camera = cam; cam.rotation_mode = "QUATERNION"; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36 if TALL else 20.25; cd.clip_start = .1 if GEAR else 1; cd.clip_end = 14000
    for f in range(-1, LEN + 2):
        t = f / FPS
        if A.shot == "inc": d = Vector((-.93, .18, .32)).normalized(); tc = t - ((LEN / FPS) * .5 + 3.0); c = Vector((0, 0, 820)) - d * 900 + d * 300 * -tc - Vector((12, 0, 4)); u = f / LEN; p = c + Vector((lerp(34, 10, u), lerp(-40, -48, u), lerp(6, 16, u))); l, le = c + Vector((lerp(-6, -12, u), 0, lerp(-1, 1, u))), 26
        else: v = spline(CAM[A.shot][TALL], t); p, l, le = Vector(v[:3]), Vector(v[3:6]), v[6]
        cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat("-Z", "Y"); cd.lens = le; [cam.keyframe_insert(c, frame=f) for c in ("location", "rotation_quaternion")]; cd.keyframe_insert("lens", frame=f)


def linear():
    for a in bpy.data.actions:
        for c in [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]:
            for k in c.keyframe_points: k.interpolation = "CONSTANT" if c.data_path == "hide_render" else "LINEAR"


def bloom(p):
    """light spills softly around lamps, gold and the flash, as in a real night photo"""
    i = cv2.imread(p).astype(np.float32) / 255; h = i.shape[0]; b = np.clip(i.max(2, keepdims=True) - .62, 0, 1) / .38 * i; o = i.copy()
    for s, k in ((h * .004, .30), (h * .014, .26), (h * .045, .22)): o = 1 - (1 - np.clip(o, 0, 1)) * (1 - np.clip(cv2.GaussianBlur(b, (0, 0), s) * k, 0, 1))
    if A.shot not in ("weap", "hit", "drone", "kusha", "cmd"):            # grade: deeper shadows, a little more colour
        g = np.clip(o, 0, 1); g = g + .55 * (g * g * (3 - 2 * g) - g); y = g.mean(2, keepdims=True); o = y + (g - y) * 1.14
    cv2.imwrite(p[:-4] + ".jpg", (np.clip(o, 0, 1) * 255 + np.random.default_rng(0).uniform(0, 1, o.shape)).astype(np.uint8), [1, 95]); os.remove(p)


t0 = time.time(); build(); linear(); print("built", round(time.time() - t0), "s", flush=True); S.render.engine = "CYCLES"; cy = S.cycles; cy.device = "CPU"; cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.max_bounces = 3; cy.transparent_max_bounces = 40; cy.sample_clamp_indirect = 3; cy.sample_clamp_direct = 30; cy.caustics_reflective = cy.caustics_refractive = False; cy.volume_max_steps = 128; r = S.render
r.resolution_x, r.resolution_y = (1080, 1920) if TALL else (1920, 1080); r.resolution_percentage = A.pct; r.use_motion_blur = True; r.motion_blur_shutter = .45; r.use_persistent_data = True; r.fps = FPS; r.image_settings.file_format = "PNG"; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Punchy"; S.view_settings.exposure = dict(weap=.25, hit=.2, drone=.2, kusha=.25, cmd=.6, kill=.9, inc=1.0, hosp=1.1).get(A.shot, .85); S.frame_start, S.frame_end = 0, LEN - 1
F = [int(x) for x in A.frames.split(",")] if A.frames else [f for f in range(LEN) if f % int(A.part.split("/")[1]) == int(A.part.split("/")[0])]; os.makedirs(A.out, exist_ok=True)
for f in F: t0 = time.time(); S.frame_set(f); r.filepath = f"{A.out}/f{f:04d}.png"; bpy.ops.render.render(write_still=True); bloom(r.filepath); print("frame", f, round(time.time() - t0), "s", flush=True)
