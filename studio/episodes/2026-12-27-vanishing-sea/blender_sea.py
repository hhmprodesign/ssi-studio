"""Realistic Cycles shots for the vanishing-sea episode (scanned CC0 Poly Haven assets through realkit).
  vs_hook  — a scanned sea buoy floats; the sea rushes away and leaves it standing on wet sand
  vs_plate — a glass and a plate of water on a table; the same small drop, but only the plate dries from its edge
  vs_vial  — lab vials filled with the crab's pale blue blood
  python blender_sea.py vs_hook --aspect 9:16 --frames 1 150 [--pct 100 --samples 24 --out b3d/9x16]"""
import argparse, math, os, sys
import bpy, bmesh
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
import realkit as RK
ap = argparse.ArgumentParser(); ap.add_argument("shot"); ap.add_argument("--aspect", default="9:16"); ap.add_argument("--frames", nargs="+", type=int, default=[1])
ap.add_argument("--list", action="store_true"); ap.add_argument("--pct", type=int, action="append"); ap.add_argument("--samples", type=int, action="append"); ap.add_argument("--out", default="b3d")
A = ap.parse_args(); PCT, SPP = (A.pct or [100])[0], (A.samples or [24])[0]; TALL = A.aspect == "9:16"
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 8; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = 6
sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if TALL else (1920, 1080); sc.render.resolution_percentage = PCT; sc.render.fps = 30; sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))


def lerpk(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b: return x + (y - x) * ss(a, b, t)
    return keys[-1][1]


class NG:
    """tiny helper: math nodes as function calls"""
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.N, s.L = s.t.nodes, s.t.links
    def n(s, typ, **kw):
        x = s.N.new(typ)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0.0, c=0.0, clamp=False):
        x = s.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.put(x.inputs[i], v)
        return x.outputs[0]
    def rng(s, v, a, b, c=0.0, d=1.0):
        x = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); [s.put(x.inputs[i], q) for i, q in enumerate((v, a, b, c, d))]; return x.outputs[0]
    def noise(s, vec, scale, detail=4, sx=1, sy=1):
        mp = s.n("ShaderNodeMapping"); s.L.new(vec, mp.inputs[0]); mp.inputs["Scale"].default_value = (sx, sy, 1); x = s.n("ShaderNodeTexNoise"); s.L.new(mp.outputs[0], x.inputs["Vector"]); x.inputs["Scale"].default_value = scale; x.inputs["Detail"].default_value = detail; return x.outputs[0]
    def mix(s, f, a, b):
        x = s.n("ShaderNodeMix", data_type="RGBA"); s.put(x.inputs["Factor"], f); s.put(x.inputs["A"], a); s.put(x.inputs["B"], b); return x.outputs["Result"]


def cam_at(pos, tgt, lens, dof=None):
    if not sc.camera:
        c = bpy.data.cameras.new("c"); sc.camera = bpy.data.objects.new("c", c); sc.collection.objects.link(sc.camera); c.clip_end = 5000
    o = sc.camera; o.location = pos; o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); o.data.lens = lens
    o.data.shift_x, o.data.shift_y = [float(v) for v in os.environ.get("VS_SHIFT", "0,0").split(",")]          # stills for thumbnails
    if dof: o.data.dof.use_dof = True; o.data.dof.focus_distance = dof[0]; o.data.dof.aperture_fstop = dof[1]


SL = .020
if A.shot == "vs_hook":
    RK.hdri_world(strength=.95, rot=math.radians(150), sun_dir=(-.55, .35, .42), sun_energy=3.2)
    # ── sand: scanned beach sand, ripples, wet sheen and puddles where the sea has been ──
    bpy.ops.mesh.primitive_plane_add(size=2); sand = bpy.context.object
    me = bpy.data.meshes.new("sand"); v = [(-1500, -60, 60 * SL), (1500, -60, 60 * SL), (1500, 2500, -2500 * SL), (-1500, 2500, -2500 * SL)]; me.from_pydata(v, [], [(0, 1, 2, 3)]); sand.data = me
    m = RK.pbr("sand", "damp_beach_sand", .32, tint=(1.0, .90, .76), bump=.8, haze=(150, 1600), vary=.25); me.materials.append(m)
    g = NG(m); b = g.N["Principled BSDF"]; tc = g.n("ShaderNodeTexCoord").outputs["Object"]
    big = g.noise(tc, .20, 5, 1, .55); pud = g.rng(big, .50, .56)                                       # puddles
    wv = g.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y"); mp = g.n("ShaderNodeMapping"); g.L.new(tc, mp.inputs[0]); mp.inputs["Scale"].default_value = (.12, 1, 1); g.L.new(mp.outputs[0], wv.inputs["Vector"])
    wv.inputs["Scale"].default_value = 1.35; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 2; wv.inputs["Detail Scale"].default_value = .8
    cd = g.n("ShaderNodeCameraData").outputs["View Distance"]; near = g.rng(cd, 14, 70, 1, 0)
    bp = g.n("ShaderNodeBump"); g.L.new(wv.outputs[1], bp.inputs["Height"]); g.put(bp.inputs["Strength"], g.m("MULTIPLY", near, g.m("SUBTRACT", .75, g.m("MULTIPLY", pud, .75)))); bp.inputs["Distance"].default_value = .05
    old = b.inputs["Normal"].links[0].from_socket; g.L.new(old, bp.inputs["Normal"]); g.L.new(bp.outputs[0], b.inputs["Normal"])
    rough = g.m("ADD", g.m("MULTIPLY", g.m("SUBTRACT", 1, pud), .36), .035); g.L.new(rough, b.inputs["Roughness"])
    col = b.inputs["Base Color"].links[0].from_socket; g.L.new(g.mix(g.m("MULTIPLY", pud, .55), col, (.13, .10, .07, 1)), b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = .7
    # ── sea: ocean modifier; colour, foam and opacity from the water depth over the sand ──
    bpy.ops.mesh.primitive_plane_add(size=1); sea = bpy.context.object; oc = sea.modifiers.new("o", "OCEAN"); oc.geometry_mode = "GENERATE"; oc.repeat_x = oc.repeat_y = 9; oc.spatial_size = 34
    oc.resolution = oc.viewport_resolution = 13; oc.wave_scale = 1.0; oc.choppiness = 1.25; oc.wind_velocity = 8.5; oc.wave_scale_min = .02; oc.random_seed = 3; oc.wave_alignment = .35; oc.wave_direction = math.radians(80)
    far = bpy.data.meshes.new("far"); far.from_pydata([(-3000, 290, 0), (3000, 290, 0), (3000, 4500, 0), (-3000, 4500, 0)], [], [(0, 1, 2, 3)]); faro = bpy.data.objects.new("far", far); sc.collection.objects.link(faro)
    w = bpy.data.materials.new("sea"); g = NG(w); b = g.N["Principled BSDF"]; geo = g.n("ShaderNodeNewGeometry"); xyz = g.n("ShaderNodeSeparateXYZ"); g.L.new(geo.outputs["Position"], xyz.inputs[0])
    dep = g.m("ADD", xyz.outputs[2], g.m("MULTIPLY", xyz.outputs[1], SL)); P = geo.outputs["Position"]
    LV = g.n("ShaderNodeValue"); LV.name = "lace"
    k1 = g.m("SUBTRACT", 1, g.m("EXPONENT", g.m("MULTIPLY", dep, -1.9)))
    c = g.mix(g.rng(dep, .1, 2.6), (.26, .23, .15, 1), (.022, .135, .135, 1)); c = RK._haze(g.N, g.L, c, d0=200, d1=2500)
    n1 = g.noise(P, 1.1, 8, 1, .7); n2 = g.noise(P, 5.0, 6); lace = g.m("ADD", g.m("MULTIPLY", n1, .65), g.m("MULTIPLY", n2, .35))
    edge = g.rng(dep, .02, .55, 1, 0); foam = g.rng(lace, g.m("SUBTRACT", .60, g.m("MULTIPLY", edge, .20)), g.m("SUBTRACT", .68, g.m("MULTIPLY", edge, .18)))
    crest = g.rng(g.m("SUBTRACT", xyz.outputs[2], LV.outputs[0]), .22, .60); foam = g.m("MAXIMUM", g.m("MULTIPLY", foam, g.m("ADD", .12, edge)), g.m("MULTIPLY", crest, g.rng(lace, .46, .60)), clamp=True)
    g.L.new(g.mix(foam, c, (.86, .89, .90, 1)), b.inputs["Base Color"]); g.L.new(g.m("ADD", .045, g.m("MULTIPLY", foam, .5)), b.inputs["Roughness"]); b.inputs["IOR"].default_value = 1.33
    bn = g.n("ShaderNodeBump"); g.L.new(n2, bn.inputs["Height"]); bn.inputs["Strength"].default_value = .10; bn.inputs["Distance"].default_value = .05; g.L.new(bn.outputs[0], b.inputs["Normal"])
    al = g.m("MAXIMUM", g.m("MULTIPLY", g.m("ADD", .25, g.m("MULTIPLY", k1, .75)), g.rng(dep, .0, .05)), g.m("MULTIPLY", foam, g.rng(dep, -.01, .03)), clamp=True); g.L.new(al, b.inputs["Alpha"])
    for o in (sea, faro): o.data.materials.append(w)
    # ── scanned buoy ──
    import addon_utils; addon_utils.enable("io_scene_gltf2"); d = RK.ensure("models", "ocean_buoy"); bpy.ops.import_scene.gltf(filepath=os.path.join(d, "ocean_buoy.gltf")); buoy = [o for o in bpy.data.objects if o.name.startswith("ocean_buoy")][0]; buoy.rotation_mode = "XYZ"
    BY, S = 9.0, 1.35; buoy.scale = (S,) * 3; zmin = min(v[2] for v in buoy.bound_box) * S; hh = buoy.dimensions[2]

    def pose(f):
        t = (f - 1) / 30; L = lerpk([(0, 1.65), (.45, 1.6), (1.35, .1), (2.6, -3.2), (4.9, -7.0)], t); oc.time = 2 + t * 1.5 + 1.1 * ss(.4, 1.6, t); LV.outputs[0].default_value = L
        sea.location = (-153, max(-20, -L / SL * .0) - 20, L); faro.location.z = L - .02
        ground = -SL * BY - .10 - zmin; bob = .14 * math.sin(t * 3.1 + .6); fl = L - zmin - .45 * hh + bob; z = max(fl, ground); q = ss(-.12, .30, ground - fl)
        buoy.location = (0, BY, z); buoy.rotation_euler = (math.radians(7 * math.sin(t * 2.6) * (1 - q) + 5 * q), math.radians((8 * math.sin(t * 2.1 + 1)) * (1 - q) - 11 * q), math.radians(25))
        k = ss(0, 4.9, t)
        if TALL: u = ss(.3, 2.4, t); cam_at((1.9 - 1.0 * k, -.3 + 2.4 * k, 3.05 - 1.3 * u - .45 * k), (.0 - .1 * k, BY, 2.15 - .95 * u + .15 * k), 30)
        else: u = ss(.3, 2.4, t); cam_at((2.4 - 1.6 * k, -.6 + 2.6 * k, 3.05 - 1.3 * u - .45 * k), (.0, BY, 2.35 - .75 * u + .1 * k), 27)
else:
    RK.HDRI = "photo_studio_loft_hall"; RK.hdri_world(strength=1.7, rot=math.radians(60), sun_dir=(-.6, -.35, .75), sun_energy=2.6)
    bpy.ops.mesh.primitive_plane_add(size=60); tb = bpy.context.object; tb.data.materials.append(RK.pbr("table", "oak_wood_planks", .42, haze=None))

    def lathe(name, prof, seg=96):
        if len(prof) < 30:                                            # support loops: crisp corners with smooth shading
            q = [prof[0]]
            for (r0, z0), (r1, z1) in zip(prof, prof[1:]): d = math.hypot(r1 - r0, z1 - z0); e = min(.25, .006 / max(d, 1e-6)); q += [(r0 + (r1 - r0) * e, z0 + (z1 - z0) * e), (r1 + (r0 - r1) * e, z1 + (z0 - z1) * e), (r1, z1)]
            prof = q
        vs, fs = [], []; n = len(prof)
        for i in range(seg):
            a = 2 * math.pi * i / seg; vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
        for i in range(seg):
            for j in range(n - 1): fs.append((i * n + j, ((i + 1) % seg) * n + j, ((i + 1) % seg) * n + j + 1, i * n + j + 1))
        me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); [setattr(p, "use_smooth", True) for p in me.polygons]; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
    def mat(name, **kw):
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        for k, v in kw.items(): b.inputs[k.replace("_", " ")].default_value = v
        return m
    GL = mat("glass", Base_Color=(1, 1, 1, 1), Roughness=0, IOR=1.45); GL.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1; sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12
    CE = mat("ceramic", Base_Color=(.86, .85, .82, 1), Roughness=.12); WA = mat("water", Base_Color=(.10, .50, .86, 1), Roughness=.02, IOR=1.33); WA.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = .55
    def thin(q_, tint, body, body_k, edge):
        """clear thin glass / water: see-through with a tint, reflections that grow at the rim"""
        g = NG(q_); g.N.clear(); o_ = g.n("ShaderNodeOutputMaterial"); lw = g.n("ShaderNodeLayerWeight"); lw.inputs[0].default_value = edge; tr = g.n("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = tint
        gl = g.n("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = .01; df = g.n("ShaderNodeBsdfDiffuse"); df.inputs[0].default_value = body; lp = g.n("ShaderNodeLightPath")
        m1 = g.n("ShaderNodeMixShader"); m1.inputs[0].default_value = body_k; g.L.new(tr.outputs[0], m1.inputs[1]); g.L.new(df.outputs[0], m1.inputs[2]); m2 = g.n("ShaderNodeMixShader"); g.L.new(g.m("MULTIPLY", lw.outputs["Fresnel"], .75), m2.inputs[0]); g.L.new(m1.outputs[0], m2.inputs[1]); g.L.new(gl.outputs[0], m2.inputs[2])
        m3 = g.n("ShaderNodeMixShader"); g.L.new(lp.outputs["Is Shadow Ray"], m3.inputs[0]); g.L.new(m2.outputs[0], m3.inputs[1]); g.L.new(tr.outputs[0], m3.inputs[2]); g.L.new(m3.outputs[0], o_.inputs[0])
    thin(GL, (.90, .94, .95, 1), (.8, .9, 1, 1), .03, .35); thin(WA, (.42, .74, .93, 1), (.03, .33, .80, 1), .42, .25); sc.cycles.transparent_max_bounces = 16
    if A.shot == "vs_vial":
        tb.data.materials.clear(); tb.data.materials.append(mat("bench", Base_Color=(.62, .68, .74, 1), Roughness=.16)); BL = mat("blood"); thin(BL, (.10, .42, .95, 1), (.01, .13, .75, 1), .80, .06); bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 9, 0), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(mat('wall', Base_Color=(.05, .12, .20, 1), Roughness=.6)); AL = mat("alu", Base_Color=(.75, .77, .80, 1), Roughness=.25, Metallic=1.0); RB = mat("rubber", Base_Color=(.03, .09, .28, 1), Roughness=.45)
        for i, (x, y) in enumerate([(-1.75, .7), (-.85, .15), (.05, -.35), (.95, .15), (1.85, .7), (-.4, 1.5), (.55, 1.6), (-1.5, 2.2), (1.6, 2.3)]):
            gl = lathe("v", [(0, .02), (.33, .02), (.37, .06), (.37, .92), (.33, 1.02), (.20, 1.09), (.20, 1.22), (.17, 1.22), (.17, 1.08), (.30, 1.0), (.34, .92), (.34, .08), (0, .07)]); gl.data.materials.append(GL); fl = .80
            q = lathe("b", [(0, .075), (.335, .085), (.335, fl), (.32, fl - .004), (0, fl - .004)]); q.data.materials.append(BL); cp = lathe("c", [(0, 1.42), (.225, 1.42), (.24, 1.40), (.24, 1.18), (.215, 1.17), (0, 1.17)]); cp.data.materials.append(AL); rb = lathe("r", [(0, 1.432), (.11, 1.432), (.115, 1.421), (0, 1.421)]); rb.data.materials.append(RB)
            for o in (gl, q, cp, rb): o.location = (x, y, 0)
    GX, PX, H = -.95, .85, 1.55; glass = lathe("glass", [(0, .0), (.47, .0), (.50, .03), (.60, H), (.575, H + .012), (.55, H), (.455, .13), (0, .12)]); glass.location = (GX, 0, 0); glass.data.materials.append(GL)
    pf = lambda r: .055 + (.0 if r < .32 else .205 * ((r - .32) / .83) ** 1.25)                          # inner face of the plate
    rs = [i / 40 * 1.15 for i in range(41)]; plate = lathe("plate", [(r, pf(r)) for r in rs] + [(1.165, .262), (1.16, .24), (.55, .045), (.5, .0), (0, .0)]); plate.location = (PX, .1, 0); plate.data.materials.append(CE)
    obs = []

    def water(lv_g, lv_p):
        for o in obs: bpy.data.objects.remove(o)
        obs.clear(); rr = .455 + (.55 - .455) * (lv_g - .13) / (H - .13) - .004
        a = lathe("wg", [(0, .125), (.45, .135), (rr, lv_g), (rr - .02, lv_g - .008), (0, lv_g - .008)]); a.location = glass.location; Rp = .32 + .83 * (max(0, lv_p - .055) / .205) ** .8
        b = lathe("wp", [(r / 1.15 * Rp, pf(r / 1.15 * Rp) + .002) for r in rs] + [(Rp - .015, lv_p + .003), (0, lv_p + .003)]); b.location = plate.location
        for o in (a, b): o.data.materials.append(WA); obs.append(o)

    def pose(f):
        if A.shot == "vs_vial":
            for o in (glass, plate): o.hide_render = True
            k = (f - 1) / 119; cam_at((-1.5 + 1.9 * k, -4.7 + .5 * k, 1.35 - .15 * k), (0, 0, .86), 48, (4.5 - .3 * k, 1.6)); return
        t = (f - 1) / 129; q = ss(.10, .95, t); water(1.33 - .16 * q, .240 - .16 * q); k = ss(0, 1, t); cam_at((.35 + .25 * k, -5.9 + .6 * k, 2.75 - .1 * k), (.05, .02, .78), 42, (6.4 - .6 * k, 5.6))

fr = A.frames if A.list or len(A.frames) == 1 else range(A.frames[0], A.frames[1] + 1); os.makedirs(os.path.join(A.out, A.shot), exist_ok=True)
for f in fr:
    p = os.path.abspath(os.path.join(A.out, A.shot, f"{f:04d}.png"))
    if os.path.exists(p): continue
    sc.frame_set(f); pose(f); bpy.context.view_layer.update(); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print("frame", f, flush=True)
