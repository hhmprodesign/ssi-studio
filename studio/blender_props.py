"""3D scenes for the AI police station episode (Cycles, everything modelled here).
python blender_props.py SCENE OUT_DIR TEX_DIR --aspect 9x16|16x9 [--k 0/10] [--pct 100] [--spp 64] [--frames 0,10]
SCENE: kiosk papers wall cams watch cuffs gavel phone book. Frames are key pictures (few per second); studio/slowmo.py makes them 30 fps."""
import argparse, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import blkit as K
from blkit import *
ap = argparse.ArgumentParser(); ap.add_argument("scene"); ap.add_argument("out"); ap.add_argument("tex"); ap.add_argument("--aspect", default="16x9"); ap.add_argument("--k", default="0/1"); ap.add_argument("--pct", type=int, default=100); ap.add_argument("--spp", type=int, default=64); ap.add_argument("--frames"); a = ap.parse_args()
T = lambda n: os.path.join(a.tex, n + ".png"); TALL = a.aspect == "9x16"; NF = {"kiosk": 45, "papers": 45, "wall": 40, "cams": 66, "watch": 36, "cuffs": 40, "gavel": 40, "phone": 45, "book": 50}[a.scene]; R = random.Random(5); D = math.radians
start(); sc = K.sc; exp = 0.0; blur = 0.0; WARM = (1, .74, .48); COOL = (.62, .80, 1)


def kiosk():
    global exp
    white = mat("w", (.80, .82, .85), .28, coat=.4); navy = mat("n", (.015, .045, .15), .3, coat=.5); steel = mat("s", (.62, .63, .65), .25, 1.0); blk = mat("k", (.008, .008, .01), .08, coat=1); wallm = mat("wa", (.105, .135, .20), .7, bump=.05, bscale=60); led = mat("led", (0, 0, 0), emit=(.10, .62, 1), power=9); lamp = mat("lamp", (0, 0, 0), emit=(1, .80, .56), power=7); slat = wood("sl", (.20, .09, .04), (.40, .21, .10), 1.0, .4, 2)
    fl = mat("fl", (.50, .51, .53), .12, coat=.3); nt = fl.node_tree; b = nt.nodes.new("ShaderNodeTexBrick"); b.offset = 0; b.inputs["Scale"].default_value = 1; b.inputs["Brick Width"].default_value = .8; b.inputs["Row Height"].default_value = .8; b.inputs["Mortar Size"].default_value = .004; b.inputs["Color1"].default_value = (.10, .11, .13, 1); b.inputs["Color2"].default_value = (.13, .14, .16, 1); b.inputs["Mortar"].default_value = (.02, .02, .025, 1); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], b.inputs["Vector"]); nt.links.new(b.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    box((14, 14, .1), (0, 0, -.05), fl, 0); box((14, .1, 3.4), (0, 3.6, 1.7), wallm, 0); box((14, .03, .5), (0, 3.53, .25), navy, 0); box((.1, 14, 3.4), (-3.8, 0, 1.7), wallm, 0); box((14, 14, .1), (0, 0, 3.4), wallm, 0)
    for i in range(26): box((.05, .05, 2.5), (1.0 + i * .105, 3.50, 1.75), slat, .006)
    for y in (-1.2, .8, 2.8):
        for x in (-2, .6, 3.2): box((1.6, .12, .02), (x, y, 3.33), lamp, 0)
    box((2.9, .75, 1.02), (2.35, 2.2, .51), white, .02); box((3.0, .85, .05), (2.35, 2.2, 1.05), mat("st", (.03, .035, .045), .12, coat=.6), .012); box((2.7, .02, .05), (2.35, 1.815, .16), led, 0); box((.55, .03, .34), (2.1, 2.3, 1.36), blk, .01, (0, 0, .2)); box((.05, .05, .2), (2.1, 2.33, 1.13), steel, .005); box((.36, .26, .05), (2.9, 2.1, 1.10), mat("fo", (.62, .42, .20), .7), .004)
    for i in range(4):                                         # waiting chairs
        x = -3.0 + i * .58; box((.50, .46, .035), (x, 2.75, .45), navy, .016, (D(4), 0, 0)); box((.50, .035, .46), (x, 3.0, .74), navy, .016, (D(-10), 0, 0))
    box((2.4, .05, .05), (-2.1, 2.8, .40), steel, .01); [box((.05, .5, .40), (x, 2.8, .2), steel, .01) for x in (-3.0, -1.2)]
    # the kiosk
    box((.62, .52, .035), (0, .06, .018), steel, .012); box((.46, .15, 1.08), (0, .10, .56), white, .04); box((.30, .012, .70), (0, .022, .60), navy, .005); h = empty(); h.location = (0, .03, 1.36); h.rotation_euler = (D(78), 0, 0)
    slab(.70, 1.12, .075, .05, (0, 0, 0), white, .014, parent=h); slab(.655, 1.075, .012, .034, (0, 0, .036), blk, .003, parent=h); sheet(.60, 1.0, picmat("scr", T("kiosk"), emit=1.25, rough=.35, coat=0), (0, 0, .0435), parent=h, n=2)
    for x in (-.358, .358): box((.008, .96, .05), (x, 0, 0), led, .003, parent=h)
    box((.36, .16, .03), (0, -.03, .84), blk, .012, (D(-8), 0, 0)); sheet(.10, .16, mat("pp", (.92, .92, .90), .7), (0, -.125, .85), (D(38), 0, 0), .02); lathe([(.0, .012), (.014, .012), (.016, 0)], mat("cam", (.01, .01, .02), .05, coat=1), 24, h, (0, .515, .042))
    area((-1.8, -2.4, 3.0), (0, 0, 1.2), 1.4, 1.4, 34, (1, .90, .80)); area((2.0, -.6, 2.6), (0, 0, 1.2), .5, 1.5, 55, COOL); area((-1.4, 1.4, 2.4), (0, .2, 1.3), .4, 1.4, 45, WARM); area((2.6, 2.9, 3.2), (2.6, 3.5, 1), 3, .2, 60, WARM); world((.3, .42, .62), .16); exp = .1
    if TALL: camera([(0, (1.25, -2.9, 1.25), (.05, 0, 1.12), 40), (.60, (.45, -2.35, 1.48), (0, 0, 1.36), 40), (1, (.20, -2.05, 1.50), (0, 0, 1.40), 40)], NF, 1.6, 1)
    else: camera([(0, (2.3, -3.0, 1.35), (.35, .2, 1.05), 30), (.62, (.85, -2.15, 1.53), (.16, 0, 1.31), 34), (1, (.42, -1.95, 1.55), (.10, 0, 1.34), 34)], NF, 1.6, 0)


def papers():
    global exp
    desk = wood("d", (.085, .032, .014), (.24, .10, .040), 1.0, .26, 0, .6); box((6, 4, .1), (0, .4, -.05), desk, 0); khaki = mat("kh", (.50, .36, .17), .75, bump=.25, bscale=40); red = mat("rd", (.45, .02, .02), .6)
    def doc(n, loc, rz, keys, seed): sheet(1.05, 1.485, picmat(n, T(n), rough=.8, blank=T(n + "_blank"), keys=keys), loc, (0, 0, D(rz)), .10, seed=seed)
    if TALL: P = ((.06, -.10, .030), -3, (-.42, .82, .018), 9, (.50, 1.02, .008), -10)
    else: P = ((-.98, .06, .02), 5, (.12, .16, .030), -2, (1.22, .10, .02), -8)
    f = lambda a_, b_: [(int(NF * a_), .80), (int(NF * b_), .10)]
    doc("fir", P[0], P[1], f(.05, .62), 1); doc("diary", P[2], P[3], f(.2, .8) if not TALL else f(.0, .5), 2); doc("charge", P[4], P[5], f(.4, .98) if not TALL else f(.1, .7), 3)
    for i in range(5): box((1.25, 1.65, .035), (-1.75 + R.uniform(-.03, .03) if not TALL else -1.5, 1.5, .02 + i * .038), khaki, .006, (0, 0, D(14 + R.uniform(-3, 3)))); box((1.15, 1.55, .012), (-1.75 if not TALL else -1.5, 1.5, .042 + i * .038), mat("pg", (.85, .83, .78), .8), .001, (0, 0, D(14)))
    tube([(-2.4, 1.4, .215), (-1.7, 1.56, .222), (-1.0, 1.72, .215)], .012, red)
    pen = empty(); pen.location = (.72, -.62, .045) if not TALL else (.44, -.78, .06); pen.rotation_euler = (0, D(90), D(24)); gold = mat("go", (.85, .58, .22), .2, 1.0); body = mat("pb", (.01, .012, .03), .12, coat=1)
    lathe(rnd([(.0, -.34), (.028, -.34), (.040, -.28), (.042, .10), (.036, .30), (.012, .38), (.0, .40)], .01), body, 48, pen); lathe(rnd([(.0425, .08), (.046, .08), (.046, .11), (.0425, .11)], .002), gold, 48, pen); lathe([(.013, .37), (.006, .42), (.0, .43)], gold, 24, pen); box((.012, .02, .26), (.050, 0, -.20), gold, .004, parent=pen)
    lathe(rnd([(.0, 0), (.26, 0), (.28, .03), (.26, .05), (.03, .08), (.025, .9), (.0, .9)], .01), gold, 64, None, (1.9, 1.9, 0)) if not TALL else None
    world((.12, .18, .30), .35); area((-1.6, 1.9, 2.1), (0, 0, 0), .5, .5, 95, WARM); area((2.4, -.6, 2.2), (0, 0, 0), 1.0, 1.0, 34, COOL); area((0, 3.2, 1.0), (0, .5, 0), 2.4, .5, 40, (1, .8, .58)); bokeh(40, ((-5, 5), (6, 9), (-.6, 2.4)), .10, [(1, .6, .25), (.3, .6, 1)], 14); box((14, .1, 8), (0, 10, 0), mat("bg", (.02, .03, .06), .9), 0); exp = .15
    if TALL: camera([(0, (.30, -1.75, 1.75), (.03, .16, 0), 40), (1, (-.18, -1.45, 1.95), (.0, .22, 0), 40)], NF, 2.2, 1)
    else: camera([(0, (-1.25, -1.75, 1.15), (-.55, .10, 0), 40), (1, (.85, -1.70, 1.35), (.42, .10, 0), 38)], NF, 1.8, 0)


def wall():
    global exp
    dark = mat("d", (.012, .014, .02), .4, bump=.05); bez = mat("bz", (.006, .006, .008), .25, coat=.6); fl = mat("f", (.02, .024, .034), .10, coat=.6); box((16, 12, .1), (0, 0, -.05), fl, 0); box((16, .1, 6), (0, 4.6, 3), dark, 0); Rr = 6.2; idx = 0; hot = (1, 1)
    for r in range(3):
        for c in range(6):
            t = D((c - 2.5) * 12.2); x, y, z = Rr * math.sin(t), 4.2 - (Rr - Rr * math.cos(t)) * 1.0, 1.05 + r * .80; g = empty(); g.location = (x, y, z); g.rotation_euler = (D(90), 0, -t); slab(1.29, .755, .05, .015, (0, 0, 0), bez, .006, parent=g); sheet(1.25, .703, picmat("f%d" % idx, T("feed%02d" % idx), emit=1.15, rough=.12, coat=.4), (0, 0, .027), parent=g, n=2); idx += 1
            if (c, r) == (2, 1):
                m = mat("hot", (0, 0, 0), emit=(.10, .75, 1), power=0); s = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
                for f, v in ((0, 0), (int(NF * .45), 0), (int(NF * .60), 14)): s.default_value = v; s.keyframe_insert("default_value", frame=f)
                [box(q, p, m, .003, parent=g) for q, p in (((1.31, .02, .03), (0, .37, .03)), ((1.31, .02, .03), (0, -.37, .03)), ((.02, .76, .03), (.645, 0, .03)), ((.02, .76, .03), (-.645, 0, .03)))]
    for x in (-1.9, 0, 1.9):                                   # operator desks, seen from behind
        box((1.6, .7, .05), (x, .9, .74), mat("dk", (.03, .035, .045), .3, coat=.3), .01); box((1.5, .04, .7), (x, 1.2, .37), dark, .01)
        for k in (-.36, .36): box((.64, .03, .38), (x + k, 1.02, 1.02), bez, .01, (D(-4), 0, D(-k * 30))); box((.05, .05, .14), (x + k, 1.02, .80), bez, .005); sheet(.60, .34, picmat("sc", T("feed%02d" % R.randrange(18)), emit=.8), (x + k, 1.003, 1.02), (D(86), 0, D(-k * 30)), n=2)
        ch = mat("ch", (.012, .013, .018), .55, sheen=.3); box((.50, .10, .62), (x + .1, -.10, .98), ch, .05, (D(-8), 0, D(6))); box((.50, .48, .09), (x + .1, .15, .52), ch, .04); lathe([(.03, .1), (.03, .5)], bez, 24, None, (x + .1, .15, 0)); [box((.30, .05, .04), (x + .1 + .15 * math.cos(D(72 * i)), .15 + .15 * math.sin(D(72 * i)), .09), bez, .01, (0, 0, D(72 * i))) for i in range(5)]
    world((.02, .05, .12), .5); area((0, -3, 3.8), (0, 1, .6), 5, 1, 60, (.30, .55, 1)); area((-5, 1, 3), (0, 1, 1), .5, 3, 90, (.15, .5, 1)); area((5, 0, 3), (0, 1, 1), .5, 3, 24, (1, .55, .28)); exp = .35
    camera([(0, (1.3, -2.9, 1.55), (.5, 4, 1.60), 26), (1, (-.45, -1.0, 1.75), (-.62, 4, 1.82), 28)], NF, 2.8, 0)


def cams():
    global exp, blur
    conc = mat("co", (.13, .145, .17), .75, dirt=.45, bump=.35, bscale=14); W_ = mat("p", (.70, .72, .75), .3, dirt=.2, coat=.25); B = mat("b", (.01, .01, .012), .3, coat=.4); G = mat("g", (.10, .11, .12), .42); GL = mat("gl", (.004, .003, .012), .015, coat=1, film=430); LED = mat("ir", (.25, .02, .02), .15, emit=(1, .035, .02), power=5); RG = mat("rg", (.03, .03, .034), .22, .9); box((14, .2, 9), (0, .92, 0), conc, 0)
    me = {}
    def part_(key, fn_, rig):
        if key in me: o = bpy.data.objects.new(key, me[key]); K.col.objects.link(o); o.parent = rig; return o
        o = fn_(); o.parent = rig; me[key] = o.data; return o
    q = lambda p: [(r, -y) for r, y in p]; blur = .45
    for j in range(3):
        for i in range(5):
            x, z = (i - 2) * 1.18 + (j % 2) * .22, (j - 1) * .98; rig = empty(); rig.location = (x, 0, z); up = empty(rig); up.rotation_euler = (D(90), 0, 0)
            part_("body", lambda: lathe(q(rnd([(.0, .56), (.17, .56), (.23, .46), (.23, -.44), (.236, -.465), (.236, -.55), (.205, -.55), (.205, -.50)], .01)), W_, 64), up); part_("face", lambda: lathe(q(rnd([(.206, -.50), (.200, -.518), (.112, -.518), (.112, -.500), (.0, -.5)], .006)), B, 64), up); part_("bar", lambda: lathe(q(rnd([(.108, -.50), (.108, -.548), (.096, -.552), (.088, -.53), (.0, -.52)], .003)), RG, 64), up); part_("gl", lambda: lathe([(.088 * math.sin(k / 12 * math.pi / 2), .533 + .016 * math.cos(k / 12 * math.pi / 2)) for k in range(13)], GL, 48), up)
            for n in range(12): t = 2 * math.pi * n / 12; o = part_("led", lambda: lathe([(.014 * math.sin(k / 6 * math.pi / 2), .005 * math.cos(k / 6 * math.pi / 2)) for k in range(7)], LED, 16), up); o.location = (.157 * math.sin(t), .157 * math.cos(t), .519)
            h = part_("hood", lambda: lathe([(.268, .40 * -1), (.268, .70)], W_, 48, a0=D(90 - 112), a1=D(90 + 112)), up)
            if not h.modifiers: s = h.modifiers.new("s", "SOLIDIFY"); s.thickness = .012
            tube([(x, .1, z - .26), (x, .3, z - .42), (x, .82, z - .42)], .045, G)
            d0 = .15 + .75 * R.random(); a0 = R.choice((-1, 1)) * R.uniform(35, 75); e0 = R.uniform(4, 22); tx = math.degrees(math.atan2(x, 6.2)); tz = math.degrees(math.atan2(z, 6.2))
            for f in range(-1, NF + 1): s = sm((f / 30 - d0) / .55); rig.rotation_euler = (D(e0 * (1 - s) + tz * s) * 1, 0, D(a0 * (1 - s) - tx * s)); rig.keyframe_insert("rotation_euler", frame=f)
    world((.02, .05, .13), .6); area((-4, -4, 4), (0, 0, 0), 1.6, 1.6, 420, COOL); area((5, -2.4, 1.0), (0, 0, 0), .6, 3, 300, (1, .5, .2)); area((0, -5, -3), (0, 0, 0), 4, .6, 40, (.3, .5, 1)); exp = .2
    camera([(0, (.9, -6.4, .35), (.2, 0, 0), 40), (1, (0, -5.2, 0), (0, 0, 0), 40)], NF, 1.4, 0)


def watch():
    global exp
    vel = mat("v", (.022, .028, .060), .85, sheen=.9, bump=.1, bscale=300); steel = mat("s", (.72, .72, .73), .14, 1.0); gold = mat("g", (.92, .63, .30), .14, 1.0); glass = mat("gl", (1, 1, 1), 0, trans=1, ior=1.45); blk = mat("b", (.01, .01, .012), .2); cush = mat("cu", (.62, .58, .52), .8, sheen=.6, bump=.15, bscale=200)
    box((16, 5, .2), (0, 1, -.1), vel, 0); box((16, .8, .9), (0, 2.1, .35), vel, .05)
    def one(x, y, z, k, st, metal, filled=True):
        g = empty(); g.location = (x, y, z); g.rotation_euler = (D(52), 0, D(R.uniform(-8, 8))); base = lathe(rnd([(.0, -.62), (.50, -.62), (.56, -.55), (.56, .55), (.50, .62), (.0, .62)], .05), cush, 64, g, (0, 0, -.55), (0, D(90), 0)); base.scale = (1, .92, 1)
        if not filled: return
        le = mat("st%d" % k, st, .5, bump=.3, bscale=70); P = []
        for i in range(41): t = D(-155 + 310 * i / 40); P.append((t, .60))
        for s in (-1, 1):                                       # strap round the cushion
            pts = [Vector((0, s * .60 * math.sin(D(u)), -.55 + .64 * math.cos(D(u)))) for u in range(26, 176, 6)]; bm = K.bmesh.new(); V = []
            for n, p in enumerate(pts): w = .27 - .06 * n / len(pts); t = (pts[min(n + 1, len(pts) - 1)] - pts[max(n - 1, 0)]).normalized(); nn = Vector((0, -t.z, t.y)) * (.022 * s); V.append([bm.verts.new((sx * w, p.y + q * nn.y, p.z + q * nn.z)) for sx, q in ((-1, -1), (-1, 1), (-.8, 1.7), (.8, 1.7), (1, 1), (1, -1))])
            for u, v in zip(V, V[1:]): [bm.faces.new((u[i], u[(i + 1) % 6], v[(i + 1) % 6], v[i])) for i in range(6)]
            K.bmesh.ops.recalc_face_normals(bm, faces=bm.faces); m_ = bpy.data.meshes.new("st"); bm.to_mesh(m_); bm.free(); add("st", m_, le, g)
        lathe(rnd([(.0, -.02), (.40, -.02), (.455, .03), (.46, .12), (.43, .165), (.40, .185), (.375, .165), (.365, .12)], .012), metal, 128, g); disc(.372, picmat("d%d" % k, T("dial%d" % (k % 3)), rough=.35, coat=.2), (0, 0, .122), g); gl = lathe([(.375, .165), (.30, .184), (.15, .193), (.0, .195)], glass, 96, g); gl.visible_shadow = False; gl.visible_diffuse = False; lathe(rnd([(.0, 0), (.055, 0), (.055, .08), (.0, .08)], .012), metal, 32, g, (.455, 0, .07), (0, D(90), 0))
        for ang, L, w in ((-52, .20, .030), (52, .29, .022)): box((w, L, .008), (math.sin(D(ang)) * L * .42, math.cos(D(ang)) * L * .42, .134), metal if k % 3 != 1 else blk, .003, (0, 0, D(-ang)), g)
        for sx in (-.2, .2):
            for sy in (-1, 1): box((.07, .20, .10), (sx, sy * .46, .05), metal, .02, (D(-sy * 28), 0, 0), g)
        for i in range(12): t = D(i * 30); box((.016, .05, .012), (.42 * math.sin(t), .42 * math.cos(t), .178), metal, .004, (D(0), 0, -t), g) if k % 3 == 2 else None
    S = [((.09, .04, .02), steel), ((.012, .012, .014), gold), ((.03, .045, .10), steel), ((.10, .05, .025), gold)]
    for i in range(7): one(-3.9 + i * 1.5, .35, .62, i, *S[i % 4], filled=i < 4)
    for i in range(8): one(-5.0 + i * 1.5, 2.0, 1.42, i + 1, *S[(i + 1) % 4], filled=i < 4)
    world((.03, .04, .08), .5); [area((x, -.6, 3.4), (x + .2, .6, .3), .35, .35, 75, (1, .86, .68)) for x in (-3.2, -.4, 2.4, 5)]; area((-2, -3, 1.8), (0, .4, .4), 2.4, .6, 26, COOL); bokeh(70, ((-9, 9), (7, 12), (0, 5)), .11, [(1, .62, .28), (1, .85, .6), (.35, .6, 1)], 12, 4); exp = .15
    camera([(0, (-2.2, -2.9, 1.75), (-1.75, .35, .52), 42), (1, (2.0, -2.9, 1.75), (1.95, .35, .52), 42)], NF, .9, 0)


def cuffs():
    global exp
    st = mat("s", (.60, .61, .63), .20, 1.0, dirt=.25); dk = mat("dk", (.02, .02, .025), .5, .8); fl = mat("f", (.022, .024, .030), .22, bump=.35, bscale=9, coat=.6); box((20, 20, .2), (0, 0, -.1), fl, 0)
    arc = lambda r, a0, a1, n=40: [(r * math.cos(D(a0 + (a1 - a0) * i / n)), r * math.sin(D(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    def cuff(loc, rz, mir):
        g = empty(); g.location = loc; g.rotation_euler = (0, 0, D(rz)); g.scale = (1, mir, 1)
        for z in (.055, .165): plate([arc(1.12, 150, 362) + [(1.30, -.12), (1.42, -.42), (1.18, -.66), (.92, -.62)][:0] + arc(.90, 362, 150)], .045, st, .012, (0, 0, z), parent=g)
        body = arc(1.36, 268, 338, 20) + arc(.89, 338, 268, 20)
        for z in (.045, .175): plate([body], .055, st, .014, (0, 0, z), parent=g)
        plate([arc(1.30, 270, 336, 20) + arc(.93, 336, 270, 20)], .09, dk, .004, (0, 0, .11), parent=g); T_ = []                          # swing arm with teeth
        for i in range(27): a0 = -20 + i * 1.9; T_ += [(1.115 * math.cos(D(a0)), 1.115 * math.sin(D(a0))), (1.065 * math.cos(D(a0 + 1.6)), 1.065 * math.sin(D(a0 + 1.6)))]
        plate([T_ + arc(1.10, 32, 168, 40) + arc(.95, 168, -20, 60)], .066, st, .008, (0, 0, .11), parent=g)
        for t, r in ((160, 1.03), (276, 1.12), (330, 1.12), (300, 1.27)): lathe(rnd([(.0, .035), (.05, .035), (.062, .015), (.062, 0)], .01), st, 32, g, (r * math.cos(D(t)), r * math.sin(D(t)), .20))
        lathe([(.0, .003), (.035, .003), (.035, 0)], mat("hole", (0, 0, 0), .9), 24, g, (1.10 * math.cos(D(304)), 1.10 * math.sin(D(304)), .203)); box((.03, .08, .004), (1.10 * math.cos(D(304)), 1.10 * math.sin(D(304)) - .05, .204), mat("hole2", (0, 0, 0), .9), 0, parent=g)
        p = g.matrix_world; return Vector((loc[0] + 1.42 * math.cos(D(rz + 303 * mir)), loc[1] + 1.42 * math.sin(D(rz + 303 * mir)), .11))
    p0 = cuff((-1.45, .15, .01), 28, 1); p1 = cuff((1.40, -.05, .01), 148, -1); mid = [p0.lerp(p1, i / 6) for i in range(7)]; di = (p1 - p0).normalized(); an = math.atan2(di.y, di.x); L = (p1 - p0).length
    n = max(3, round(L / .24))
    for i in range(n):
        c = p0.lerp(p1, (i + .5) / n) + Vector((0, -.06 * math.sin(math.pi * (i + .5) / n), 0)); f = i % 2; pts = []
        for u in range(16): t = u / 16 * 2 * math.pi; x, y = .155 * math.cos(t), .085 * math.sin(t); pts.append(c + di * x + (Vector((0, 0, 1)) if f else Vector((-di.y, di.x, 0))) * y)
        tube(pts, .030, st, cyclic=True)
    world((.012, .02, .05), .5); r = area((-4.2, 1.6, 2.6), (0, 0, 0), 1.0, 1.6, 0, (1, .03, .02)); b = area((4.2, 1.8, 2.6), (0, 0, 0), 1.0, 1.6, 0, (.03, .12, 1)); area((0, -4, 4.2), (0, 0, 0), 2.6, .7, 70, (.85, .92, 1)); area((0, 5, 2.2), (0, 0, 0), 5, .3, 90, (.8, .9, 1))
    for f in range(0, NF + 1): u = .5 + .5 * math.sin(f / NF * 2 * math.pi * 2.0); [(setattr(l.data, "energy", 90 + 520 * v), l.data.keyframe_insert("energy", frame=f)) for l, v in ((r, u), (b, 1 - u))]
    bokeh(50, ((-9, 9), (9, 14), (.2, 5)), .13, [(1, .06, .04), (.05, .2, 1), (1, .7, .4)], 10, 3); exp = .25
    camera([(0, (-1.4, -4.6, 2.2), (-.25, .1, .1), 40), (1, (.8, -3.7, 2.7), (.05, .05, .1), 40)], NF, 1.6, 0)


def gavel():
    global exp
    w = wood("w", (.10, .028, .012), (.30, .105, .040), 1.3, .16, 2, .9); desk = wood("d", (.05, .02, .010), (.15, .062, .028), .7, .25, 0, .6); gold = mat("g", (.92, .62, .26), .16, 1.0); box((14, 9, .2), (0, 1.5, -.1), desk, 0)
    lathe(rnd([(.0, 0), (.95, 0), (1.0, .04), (1.0, .10), (.90, .16), (.90, .20), (.80, .26), (.0, .26)], .03), w, 128, None, (-.2, 0, 0)); g = empty(); g.location = (-.2, 0, .26 + .46); g.rotation_euler = (D(0), D(-6), D(-28))
    lathe(rnd([(.0, -.80), (.40, -.80), (.46, -.75), (.46, -.62), (.40, -.57), (.37, -.50), (.42, -.40), (.445, -.2), (.445, .2), (.42, .40), (.37, .50), (.40, .57), (.46, .62), (.46, .75), (.40, .80), (.0, .80)], .025), w, 128, g, (0, 0, 0), (D(90), 0, 0)); lathe(rnd([(.448, -.10), (.462, -.09), (.462, .09), (.448, .10)], .008), gold, 128, g, (0, 0, 0), (D(90), 0, 0))
    lathe(rnd([(.0, .40), (.085, .40), (.075, .7), (.095, 1.2), (.115, 1.9), (.10, 2.4), (.13, 2.55), (.13, 2.68), (.07, 2.80), (.0, 2.82)], .03), w, 64, g, (0, 0, 0), (0, D(90), 0))
    pg = mat("pg", (.80, .75, .64), .85); lea = [mat("l%d" % i, c, .42, bump=.4, bscale=90, coat=.2) for i, c in enumerate(((.20, .02, .018), (.02, .045, .12), (.03, .09, .05)))]; z = 0
    for i in range(3): h = .30; bx = empty(); bx.location = (-3.2, 2.6, z + h / 2); bx.rotation_euler = (0, 0, D((8, -5, 12)[i])); box((2.3, 1.6, h - .08), (.03, 0, 0), pg, .004, parent=bx); [box((2.4, 1.7, .035), (0, 0, s * (h / 2 - .02)), lea[i], .012, parent=bx) for s in (-1, 1)]; box((2.4, .05, h), (0, -.83, 0), lea[i], .02, parent=bx); [box((.035, .056, h * 1.01), (x, -.832, 0), gold, .006, parent=bx) for x in (-.8, -.7, .7, .8)]; z += h
    world((.05, .06, .10), .4); area((-3.4, -1.6, 4), (0, 0, .4), 1.1, 1.1, 260, WARM); area((3.6, 1.8, 2.4), (0, 0, .4), .4, 2.4, 170, COOL); area((0, -4.5, 1.4), (0, 0, .4), 3, .5, 30, (1, .9, .8)); bokeh(60, ((-9, 9), (8, 13), (.2, 5)), .13, [(1, .58, .22), (1, .8, .5), (.4, .6, 1)], 9, 6); exp = .15
    camera([(0, (2.6, -4.6, 2.1), (.35, .1, .55), 38), (1, (-.2, -4.4, 1.7), (.45, .1, .60), 42)], NF, 1.2, 0)


def phone():
    global exp
    desk = wood("d", (.085, .032, .014), (.24, .10, .040), .8, .26, 0, .6); box((14, 10, .2), (0, 1, -.1), desk, 0); fr = mat("fr", (.10, .11, .13), .22, 1.0); blk = mat("bk", (.003, .003, .004), .04, coat=1); g = empty(); g.location = (0, 0, .075); g.rotation_euler = (0, 0, D(-7 if TALL else 14))
    slab(1.06, 2.16, .10, .15, (0, 0, 0), fr, .03, parent=g); slab(1.03, 2.13, .02, .138, (0, 0, .046), blk, .006, parent=g); sheet(.955, 2.02, picmat("ph", T("phone"), emit=1.25, rough=.05, coat=.8), (0, 0, .0575), parent=g, n=2); lathe([(.0, .0012), (.026, .0012), (.026, 0)], mat("cm", (.004, .004, .012), .05, coat=1), 32, g, (0, .955, .058)); [box((.02, h, .035), (.535, y, 0), fr, .008, parent=g) for y, h in ((.35, .28), (.75, .18))]
    kh = mat("kh", (.50, .36, .17), .75, bump=.25, bscale=40); f = empty(); f.location = (1.75, .75, 0) if not TALL else (.95, 1.75, 0); f.rotation_euler = (0, 0, D(-12)); box((1.9, 2.5, .06), (0, 0, .04), kh, .01, parent=f); s = sheet(1.5, 2.1, picmat("fi", T("fir"), rough=.8), (-.05, -.12, .075), (0, 0, D(5)), .12, f)
    pen = empty(); pen.location = (-.98, -.15, .075) if not TALL else (-.78, .75, .075); pen.rotation_euler = (D(90), 0, D(-12)); gold = mat("go", (.85, .58, .22), .2, 1.0); body = mat("pb", (.01, .012, .03), .12, coat=1); lathe(rnd([(.0, -.62), (.055, -.62), (.070, -.52), (.072, .18), (.062, .54), (.022, .68), (.0, .71)], .015), body, 48, pen); lathe(rnd([(.073, .14), (.078, .14), (.078, .20), (.073, .20)], .003), gold, 48, pen); lathe([(.023, .66), (.010, .75), (.0, .77)], gold, 24, pen)
    world((.08, .12, .22), .4); area((-2.6, 2.4, 3.0), (0, 0, 0), .8, .8, 150, WARM); area((3.2, -1.4, 2.8), (0, 0, 0), 1, 1, 60, COOL); area((0, 4.5, 1.4), (0, 0, 0), 4, .5, 70, (1, .8, .55)); bokeh(50, ((-7, 7), (8, 12), (-.6, 3.4)), .12, [(1, .6, .25), (.3, .6, 1), (1, .85, .6)], 12, 2); box((24, .1, 10), (0, 13, 0), mat("bg", (.02, .03, .06), .9), 0); exp = .1
    if TALL: camera([(0, (.75, -2.9, 2.9), (0, .12, 0), 42), (.45, (.05, -2.75, 3.1), (0, -.30, 0), 42), (1, (-.25, -2.55, 3.25), (0, -.38, 0), 42)], NF, 2.0, 1)
    else: camera([(0, (-1.5, -2.9, 1.9), (.35, .08, 0), 38), (1, (.1, -2.5, 2.5), (.40, .05, 0), 38)], NF, 1.6, 0)


def book():
    global exp
    desk = wood("d", (.06, .024, .011), (.18, .075, .032), .7, .24, 0, .7); box((16, 10, .2), (0, 1.5, -.1), desk, 0); lea = mat("le", (.075, .010, .012), .40, bump=.45, bscale=55, coat=.25); gold = mat("g", (.92, .62, .24), .22, 1.0); pg = mat("pg", (.80, .72, .55), .7); g = empty(); g.location = (0, 0, .30); g.rotation_euler = (0, 0, D(16))
    nt = pg.node_tree; tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 16; wv.inputs["Distortion"].default_value = 1.2; mx = nt.nodes.new("ShaderNodeMixRGB"); mx.inputs[1].default_value = (.62, .50, .32, 1); mx.inputs[2].default_value = (.88, .80, .62, 1); nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], mx.inputs[0]); nt.links.new(mx.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    box((2.02, 2.92, .46), (.03, 0, 0), pg, .01, parent=g); [box((2.16, 3.08, .06), (0, 0, z), lea, .022, parent=g) for z in (-.26, .26)]; box((.14, 3.08, .56), (-1.06, 0, 0), lea, .06, parent=g); [box((.17, .06, .575), (-1.065, y, 0), gold, .02, parent=g) for y in (-1.1, -.95, .95, 1.1)]
    m = mat("co", (.075, .010, .012), .4, bump=.45, bscale=55, coat=.25); nt = m.node_tree; P = nt.nodes["Principled BSDF"]; im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.abspath(T("book"))); mix = nt.nodes.new("ShaderNodeMixRGB"); mix.inputs[1].default_value = (.075, .010, .012, 1); mix.inputs[2].default_value = (.95, .64, .24, 1)
    for u, v in ((im.outputs["Color"], mix.inputs[0]), (mix.outputs[0], P.inputs["Base Color"]), (im.outputs["Color"], P.inputs["Metallic"])): nt.links.new(u, v)
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = .4; rr.inputs["To Max"].default_value = .24; nt.links.new(im.outputs["Color"], rr.inputs["Value"]); nt.links.new(rr.outputs["Result"], P.inputs["Roughness"]); sheet(2.05, 2.93, m, (.03, 0, .2925), parent=g, n=2)
    tube([(.55, -1.45, .02), (.56, -1.62, .0), (.60, -1.85, -.22), (.68, -2.2, -.285), (.62, -2.5, -.285)], .03, mat("rb", (.75, .10, .02), .5, sheen=.4), g)
    world((.05, .05, .08), .4); k = area((-3.4, 2.6, 3.4), (0, 0, .4), 1, 1, 330, WARM); area((3.6, -1.6, 3.0), (0, 0, .4), 1, 1, 90, COOL); area((0, 5, 1.8), (0, 0, .4), 5, .5, 150, (1, .78, .5)); bokeh(60, ((-9, 9), (9, 14), (.0, 5)), .14, [(1, .58, .22), (1, .8, .5)], 9, 8); exp = .15
    camera([(0, (-2.6, -4.6, 2.6), (.95, .1, .2), 36), (1, (-1.0, -4.3, 3.2), (1.0, .1, .2), 36)], NF, 1.6, 0)


globals()[a.scene](); os.makedirs(a.out, exist_ok=True); setup(TALL, a.pct, a.spp, exp, blur=blur)
i, n = map(int, a.k.split("/")); F = [int(x) for x in a.frames.split(",")] if a.frames else range(NF)[i::n]
for f in F: sc.frame_set(f); sc.render.filepath = f"{os.path.abspath(a.out)}/f{f:04d}.jpg"; bpy.ops.render.render(write_still=True); print("frame", f, flush=True)
