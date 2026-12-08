"""Wildlife overpasses (Delhi–Mumbai Expressway, Ranthambore stretch) — realistic Blender/Cycles shots (29 Nov 2026).
Replaces the numpy ray-marched v1 (Harsh: "not realistic", trees spilling onto the road).

Scene: rolling dry-deciduous forest (instanced trees with trunks + leaf clumps, dry grass/soil ground), the 8-lane
expressway in a 9 m concrete-walled cut (asphalt, lane markings, median barrier, 2 m sound barriers on the rims),
five 500 m land bridges covered with soil + trees, traffic (cars, Indian-style trucks) driving through, and a long
viaduct over forest for the 1.2 km wildlife underpass. Physical daylight sky + sun. 3D illustration, not to scale.

    python blender_overpass.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 24]
SHOT = ovp_hook | ovp_portal | ovp_fly | ovp_decktop | ovp_via | ovp_sound  (see ovp_cams.SHOTS)
Frames → DIR/SHOT/NNNN.png (30 fps), same layout as blender_train.py so the studio-render workflow can assemble them."""
import bpy, math, os, sys, random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import ovp_cams as G


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = [a for a in sys.argv[1:]]
SHOT = ARGS[0] if ARGS else "ovp_hook"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 24))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
VIADUCT = SHOT in ("ovp_via", "ovp2_via")
REAL = SHOT.startswith("ovp2_")      # remake: real sky, scanned ground + trees (Poly Haven CC0), few vehicles
TREE_CANDIDATES = ["island_tree_01", "island_tree_02", "island_tree_03", "tree_small_02", "shrub_04", "shrub_03"]
SEED = 7


# ── basics ──────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.render.use_persistent_data = True                                   # BVH built once per chunk, not per frame
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2; sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = G.FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -1.6
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_obj(name, verts, faces, m=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me)
    if m:
        ob.data.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return link(ob)


def box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.0, segs=2):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, m)
    if bevel:
        md = ob.modifiers.new("bv", "BEVEL"); md.width = bevel; md.segments = segs; md.limit_method = "ANGLE"
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, base, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    return m


def noise_mat(name, cols, scale=0.05, rough=0.9, bump=0.25, detail=10.0, coord="Object", second=None):
    """Colour ramp over a noise (and optionally a second, larger noise mixed in) — for ground, rock, asphalt, leaves."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = principled(m); b.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord")
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = 0.6
    L.new(tc.outputs[coord], nz.inputs["Vector"])
    fac = nz.outputs["Fac"]
    if second:
        nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = second; nz2.inputs["Detail"].default_value = 4
        L.new(tc.outputs[coord], nz2.inputs["Vector"])
        mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.5
        L.new(nz2.outputs["Fac"], mx.inputs[0]); L.new(nz.outputs["Fac"], mx.inputs[2])
        fac = mx.outputs[0]
    ramp = N.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position = cols[0][0]; el[0].color = (*cols[0][1], 1)
    el[1].position = cols[-1][0]; el[1].color = (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        e = el.new(p); e.color = (*c, 1)
    L.new(fac, ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


MATS = {}


def add_haze(m, dist=5200.0, col=(0.74, 0.78, 0.84)):
    """Mix the surface towards a haze colour by camera distance (cheap aerial perspective, no volumes)."""
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = N["Material Output"]; b = principled(m)
    cam = N.new("ShaderNodeCameraData")
    mth = N.new("ShaderNodeMath"); mth.operation = "DIVIDE"; mth.inputs[1].default_value = dist
    L.new(cam.outputs["View Distance"], mth.inputs[0])
    ex = N.new("ShaderNodeMath"); ex.operation = "MULTIPLY"; ex.inputs[1].default_value = -1.0
    L.new(mth.outputs[0], ex.inputs[0])
    e2 = N.new("ShaderNodeMath"); e2.operation = "EXPONENT"; L.new(ex.outputs[0], e2.inputs[0])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(e2.outputs[0], inv.inputs[1])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1); em.inputs["Strength"].default_value = 1.0
    mix = N.new("ShaderNodeMixShader")
    L.new(inv.outputs[0], mix.inputs[0]); L.new(b.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])


def materials():
    MATS["ground"] = noise_mat("ground", [(0.30, (0.17, 0.13, 0.075)), (0.48, (0.24, 0.19, 0.11)), (0.60, (0.15, 0.16, 0.07)),
                                          (0.72, (0.27, 0.22, 0.13))], scale=0.08, bump=0.35, second=0.006)
    MATS["leaf"] = noise_mat("leaf", [(0.35, (0.05, 0.09, 0.025)), (0.55, (0.10, 0.15, 0.04)), (0.70, (0.17, 0.20, 0.06))],
                             scale=2.2, rough=0.75, bump=0.6)
    MATS["leaf_dry"] = noise_mat("leaf_dry", [(0.35, (0.13, 0.13, 0.045)), (0.6, (0.22, 0.19, 0.07)), (0.75, (0.30, 0.23, 0.09))],
                                 scale=2.2, rough=0.8, bump=0.6)
    for k in ("leaf", "leaf_dry"):
        b = principled(MATS[k])
        if "Subsurface Weight" in b.inputs:
            b.inputs["Subsurface Weight"].default_value = 0.05
    MATS["bark"] = noise_mat("bark", [(0.3, (0.13, 0.10, 0.08)), (0.7, (0.25, 0.21, 0.17))], scale=6, bump=0.5)
    MATS["asphalt"] = noise_mat("asphalt", [(0.3, (0.055, 0.055, 0.06)), (0.6, (0.085, 0.085, 0.09)), (0.8, (0.07, 0.07, 0.075))],
                                scale=1.8, rough=0.72, bump=0.08, second=0.02)
    MATS["concrete"] = noise_mat("concrete", [(0.3, (0.48, 0.46, 0.42)), (0.7, (0.60, 0.58, 0.54))], scale=0.9, rough=0.85, bump=0.12)
    MATS["concrete_dark"] = noise_mat("concrete_dark", [(0.3, (0.30, 0.29, 0.27)), (0.7, (0.40, 0.39, 0.36))], scale=0.9, bump=0.1)
    MATS["paint"] = mat("paint", (0.85, 0.85, 0.82), 0.5)
    MATS["yellow"] = mat("yellow", (0.85, 0.65, 0.1), 0.5)
    MATS["barrier"] = mat("barrier", (0.55, 0.60, 0.62), 0.45, 0.6)
    MATS["glass"] = mat("glass", (0.02, 0.025, 0.03), 0.05, 0.0, 1.0)
    MATS["tyre"] = mat("tyre", (0.02, 0.02, 0.02), 0.8)
    MATS["chrome"] = mat("chrome", (0.8, 0.8, 0.8), 0.15, 1.0)
    MATS["tarp"] = noise_mat("tarp", [(0.3, (0.55, 0.20, 0.04)), (0.7, (0.70, 0.30, 0.06))], scale=0.8, bump=0.3)
    MATS["tarp2"] = noise_mat("tarp2", [(0.3, (0.08, 0.25, 0.12)), (0.7, (0.12, 0.33, 0.16))], scale=0.8, bump=0.3)
    MATS["tarp3"] = noise_mat("tarp3", [(0.3, (0.65, 0.48, 0.06)), (0.7, (0.78, 0.58, 0.10))], scale=0.8, bump=0.3)
    for i, c in enumerate([(0.75, 0.75, 0.76), (0.03, 0.03, 0.035), (0.45, 0.03, 0.03), (0.92, 0.92, 0.92),
                           (0.08, 0.15, 0.35), (0.35, 0.36, 0.38), (0.55, 0.52, 0.45)]):
        MATS[f"car{i}"] = mat(f"car{i}", c, 0.28, 0.4, 0.8)
    MATS["cab"] = mat("cab", (0.80, 0.78, 0.70), 0.35, 0.1, 0.4)
    MATS["cab2"] = mat("cab2", (0.15, 0.30, 0.65), 0.35, 0.1, 0.4)
    for k in ("ground", "leaf", "leaf_dry", "bark", "asphalt", "concrete", "concrete_dark"):
        add_haze(MATS[k])
    if REAL:
        try:
            import realkit as RK
            MATS["ground"] = real_ground(RK)
            print("real ground ok", flush=True)
        except Exception as e:
            print("real ground failed, procedural kept:", e, flush=True)
        for key, tex, sc_, proj, tint, haze in (
                ("asphalt", "asphalt_04", 0.22, "top", (0.30, 0.30, 0.31), (600, 9000)),
                ("concrete", "concrete_wall_008", 0.30, "box", (0.92, 0.88, 0.80), (600, 9000)),
                ("concrete_dark", "concrete_wall_008", 0.30, "box", (0.58, 0.56, 0.52), (600, 9000))):
            try:
                MATS[key] = RK.pbr(key + "_real", tex, sc_, proj, tint, 1.0, haze, vary=0.35)
                print("real", key, "ok", flush=True)
            except Exception as e:
                print("real", key, "failed:", e, flush=True)
        MATS["paint"] = mat("paint", (0.62, 0.62, 0.58), 0.7)             # worn road paint, not toy-white


# ── terrain ─────────────────────────────────────────────────────────────
def real_ground(RK):
    """two scanned dry-ground sets (Poly Haven, CC0) blended by a big noise mask, with olive patches of dry grass
    under the canopy and slow brightness changes, so the land never shows a repeating tile from the air"""
    m = bpy.data.materials.new("ground_real"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
    tc = N.new("ShaderNodeTexCoord")
    outs = []
    for tex, size, rot in (("aerial_ground_rock", 20.0, 0.0), ("dirt_aerial_03", 25.0, 0.9)):
        d = RK.ensure("textures", tex)
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1)
        mp.inputs["Rotation"].default_value[2] = rot
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(d, "Diffuse.jpg"), check_existing=True)
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        tn = N.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(os.path.join(d, "nor_gl.jpg"), check_existing=True)
        tn.image.colorspace_settings.name = "Non-Color"; L.new(mp.outputs["Vector"], tn.inputs["Vector"])
        outs.append((t, tn))
    def noise(scale, detail, lo, hi):
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = lo; mr.inputs["From Max"].default_value = hi
        L.new(nz.outputs["Fac"], mr.inputs["Value"]); return mr.outputs["Result"]
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(noise(0.0035, 6, 0.42, 0.62), mx.inputs["Factor"])
    L.new(outs[0][0].outputs["Color"], mx.inputs["A"]); L.new(outs[1][0].outputs["Color"], mx.inputs["B"])
    col = mx.outputs["Result"]
    tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 1
    L.new(col, tint.inputs["A"]); tint.inputs["B"].default_value = (0.78, 0.66, 0.48, 1); col = tint.outputs["Result"]
    veg = N.new("ShaderNodeMix"); veg.data_type = "RGBA"; veg.blend_type = "MULTIPLY"      # olive dry-grass patches
    L.new(noise(0.012, 5, 0.45, 0.75), veg.inputs["Factor"])
    L.new(col, veg.inputs["A"]); veg.inputs["B"].default_value = (0.62, 0.66, 0.40, 1); col = veg.outputs["Result"]
    br = N.new("ShaderNodeMix"); br.data_type = "RGBA"; br.blend_type = "OVERLAY"
    br.inputs["Factor"].default_value = 0.3
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0012; nz.inputs["Detail"].default_value = 3
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    L.new(col, br.inputs["A"]); L.new(nz.outputs["Color"], br.inputs["B"]); col = br.outputs["Result"]
    col = RK._haze(N, L, col, haze_col=(0.50, 0.50, 0.48), d0=2500, d1=30000)
    L.new(col, b.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8
    L.new(outs[0][1].outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def _dust_leaves(objs):
    """scanned trees are lush green; Ranthambore in winter is olive and dusty"""
    done = set()
    for ob in objs:
        for slot in ob.material_slots:
            m = slot.material
            if not m or m.name in done or not m.use_nodes:
                continue
            done.add(m.name)
            N, L = m.node_tree.nodes, m.node_tree.links
            b = next((n for n in N if n.type == "BSDF_PRINCIPLED"), None)
            if not b or not b.inputs["Base Color"].links:
                continue
            src = b.inputs["Base Color"].links[0].from_socket
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
            mx.inputs["B"].default_value = (0.95, 0.90, 0.62, 1)
            L.new(src, mx.inputs["A"]); L.new(mx.outputs["Result"], b.inputs["Base Color"])


def _hills(x, y):
    return (6.0 * math.sin(x * 0.0045 + 1.3) * math.cos(y * 0.006 + 0.4) + 2.5 * math.sin(x * 0.013 + y * 0.009)
            + 1.2 * math.sin(x * 0.031 - y * 0.027))


def terrain_height(x, y):
    """Natural ground. Flat within 45 m of the road so the cut rim is clean; hills rise beyond."""
    ay = abs(y)
    if VIADUCT:
        return -7.0 * math.exp(-(y / 140.0) ** 2) + 0.7 * _hills(x, y)
    k = min(1.0, max(0.0, (ay - 45.0) / 120.0))
    k = k * k * (3 - 2 * k)
    return _hills(x, y) * k + 14.0 * min(1.0, max(0.0, (ay - 450) / 600))


def outer_ground():
    """20 km ring of coarse ground (with a hole where the detailed terrain is) out to the horizon."""
    R = 20000.0; st = 250.0
    n = int(2 * R / st) + 1
    verts = [(-R + i * st, -R + j * st, -1.5 + 6 * math.sin(i * 0.4) * math.cos(j * 0.3)) for j in range(n) for i in range(n)]
    faces = []
    for j in range(n - 1):
        for i in range(n - 1):
            cx = -R + (i + 0.5) * st; cy = -R + (j + 0.5) * st
            if -1000 < cx < 3300 and -800 < cy < 800:
                continue
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    mesh_obj("outer", verts, faces, MATS["ground"], smooth=True)


def make_terrain(x0, x1, y0, y1, step):
    """Grid mesh; for the cut world, faces inside |y| < CUT are skipped (the cut is built separately)."""
    nx = int((x1 - x0) / step) + 1; ny = int((y1 - y0) / step) + 1
    ys = [y0 + j * step for j in range(ny)]
    if not VIADUCT:                                       # make sure the rim lies exactly on |y| = CUT
        ys = sorted(set([round(v, 3) for v in ys] + [-G.CUT, G.CUT]))
        ny = len(ys)
    verts = [(x0 + i * step, y, terrain_height(x0 + i * step, y)) for y in ys for i in range(nx)]
    faces = []
    for j in range(ny - 1):
        ym = (ys[j] + ys[j + 1]) / 2
        if not VIADUCT and abs(ym) < G.CUT:
            continue
        for i in range(nx - 1):
            a = j * nx + i
            faces.append((a, a + 1, a + nx + 1, a + nx))
    ob = mesh_obj("terrain", verts, faces, MATS["ground"], smooth=True)
    return ob


def tree_variants(n=7):
    """Dry-deciduous (dhok-like) trees: a crooked trunk + 4–7 lumpy leaf clumps. Kept in a hidden collection."""
    coll = bpy.data.collections.new("trees")
    bpy.context.scene.collection.children.link(coll)
    rnd = random.Random(SEED)
    for k in range(n):
        parts = []
        h = rnd.uniform(3.5, 6.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.18, depth=h, location=(0, 0, h / 2))
        tr = bpy.context.active_object; tr.data.materials.append(MATS["bark"])
        tr.rotation_euler = (rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), 0)
        parts.append(tr)
        for c in range(rnd.randint(4, 7)):
            r = rnd.uniform(1.1, 2.2)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r,
                                                  location=(rnd.uniform(-1.6, 1.6), rnd.uniform(-1.6, 1.6), h + rnd.uniform(-0.6, 1.2)))
            cl = bpy.context.active_object
            cl.scale = (1.0, 1.0, rnd.uniform(0.55, 0.8))
            tex = bpy.data.textures.new(f"t{k}{c}", "CLOUDS"); tex.noise_scale = rnd.uniform(0.5, 0.8)
            d = cl.modifiers.new("d", "DISPLACE"); d.texture = tex; d.strength = r * 0.55; d.texture_coords = "LOCAL"
            cl.data.materials.append(MATS["leaf_dry" if (k % 3 == 2) else "leaf"])
            for p in cl.data.polygons:
                p.use_smooth = True
            parts.append(cl)
        for p in parts:                                   # join into one mesh per variant
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        for p in parts:
            for md in p.modifiers:
                bpy.context.view_layer.objects.active = p
                bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.ops.object.select_all(action="DESELECT")
        for p in parts:
            p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        t = bpy.context.active_object; t.name = f"tree{k}"
        bpy.context.scene.collection.objects.unlink(t); coll.objects.link(t)
    coll.hide_render = False
    return coll


def real_trees():
    """Scanned tree models (Poly Haven, CC0) in a collection for scatter_trees. Each variant is a copy of the LOD0
    mesh scaled to a dry-deciduous height (5–9 m). Names that fail to download are skipped; None → procedural."""
    try:
        import realkit as RK
    except Exception as e:
        print("realkit import failed:", e, flush=True); return None
    from mathutils import Matrix
    coll = bpy.data.collections.new("trees_real"); bpy.context.scene.collection.children.link(coll)
    rnd = random.Random(SEED); k = 0
    for name in TREE_CANDIDATES:
        try:
            srcs = RK.import_set(name)
        except Exception as e:
            print("tree skip", name, e, flush=True); continue
        for s_ in srcs[:2]:
            me = s_.data.copy()
            zs = [v.co.z for v in me.vertices]
            h = (max(zs) - min(zs)) if zs else 1.0
            for target in ((5.5, 7.0), (7.0, 9.0)):
                m2 = me.copy()
                m2.transform(Matrix.Translation((0, 0, -min(zs))))
                m2.transform(Matrix.Scale(rnd.uniform(*target) / max(h, 0.1), 4))
                ob = bpy.data.objects.new(f"rt{k}", m2); coll.objects.link(ob); k += 1
        print("tree ok", name, flush=True)
        if k >= 8:
            break
    if not k:
        bpy.data.collections.remove(coll); return None
    _dust_leaves(coll.objects)
    return coll


def real_shrubs():
    """dry scrub bushes (Poly Haven searsia_lucida, a karoo bush, CC0), 1.2–2.6 m, for the understorey"""
    try:
        import realkit as RK
        from mathutils import Matrix
        srcs = RK.import_set("searsia_lucida")
    except Exception as e:
        print("shrub skip:", e, flush=True); return None
    coll = bpy.data.collections.new("shrubs_real"); bpy.context.scene.collection.children.link(coll)
    rnd = random.Random(SEED + 9)
    for j, s_ in enumerate(srcs[:1]):                                    # one copy: per-instance scale varies it
        me = s_.data.copy(); zs = [v.co.z for v in me.vertices]; h = max(zs) - min(zs)
        me.transform(Matrix.Translation((0, 0, -min(zs)))); me.transform(Matrix.Scale(1.9 / max(h, 0.1), 4))
        coll.objects.link(bpy.data.objects.new(f"sh{j}", me))
    _dust_leaves(coll.objects)
    print("shrubs ok", flush=True)
    return coll


_PH = [(random.Random(7 + i).uniform(0, 6.3), random.Random(70 + i).uniform(0, 6.3), random.Random(700 + i).uniform(0.6, 1.4))
       for i in range(5)]


def _clump(x, y):
    """fractal-ish density: thick clumps, open dry glades and thin stretches, like the real scrub forest"""
    v = 0.0; a = 1.0; f = 0.006
    for p, q, r in _PH:
        v += a * math.sin(x * f * r + p + 1.3 * math.sin(y * f * 0.7 + q)) * math.cos(y * f / r + q)
        a *= 0.55; f *= 2.1
    return max(0.04, min(1.0, 0.5 + 0.75 * v))


def scatter_trees(coll, area, count, keep, z_of, seed, name="forest"):
    """Tree positions → one point mesh instanced with Geometry Nodes (fast for thousands of trees)."""
    rnd = random.Random(seed)
    nvar = len(coll.objects)
    x0, x1, y0, y1 = area
    pts = []; var = []; rot = []; scl = []
    tries = 0
    while len(pts) < count and tries < count * 6:
        tries += 1
        x = rnd.uniform(x0, x1); y = rnd.uniform(y0, y1)
        if REAL:
            dens = _clump(x, y)
        else:
            dens = 0.55 + 0.45 * math.sin(x * 0.021 + 1.7 * math.sin(y * 0.017)) * math.cos(y * 0.019 - 0.5)
        if rnd.random() > dens or not keep(x, y):
            continue
        pts.append((x, y, z_of(x, y) - 0.2)); var.append(rnd.randrange(nvar))
        rot.append(rnd.uniform(0, 6.283)); s_ = rnd.uniform(0.6, 1.45) if REAL else rnd.uniform(0.75, 1.35)
        scl.append((s_, s_, s_ * rnd.uniform(0.85, 1.15)))
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], []); me.update()
    for an, typ, vals in (("var", "INT", var), ("rz", "FLOAT", rot)):
        at = me.attributes.new(an, typ, "POINT"); at.data.foreach_set("value", vals)
    at = me.attributes.new("scl", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", [c for v in scl for c in v])
    ob = link(bpy.data.objects.new(name, me))
    md = ob.modifiers.new("gn", "NODES")
    ng = bpy.data.node_groups.new(name + "_gn", "GeometryNodeTree")
    md.node_group = ng
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    m2p = N.new("GeometryNodeMeshToPoints")
    ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints"); iop.inputs["Pick Instance"].default_value = True
    av = N.new("GeometryNodeInputNamedAttribute"); av.data_type = "INT"; av.inputs["Name"].default_value = "var"
    ar = N.new("GeometryNodeInputNamedAttribute"); ar.data_type = "FLOAT"; ar.inputs["Name"].default_value = "rz"
    asc = N.new("GeometryNodeInputNamedAttribute"); asc.data_type = "FLOAT_VECTOR"; asc.inputs["Name"].default_value = "scl"
    cmb = N.new("ShaderNodeCombineXYZ")
    L.new(gi.outputs[0], m2p.inputs["Mesh"]); L.new(m2p.outputs["Points"], iop.inputs["Points"])
    L.new(ci.outputs[0], iop.inputs["Instance"])
    L.new(av.outputs["Attribute"], iop.inputs["Instance Index"])
    L.new(ar.outputs["Attribute"], cmb.inputs["Z"]); L.new(cmb.outputs[0], iop.inputs["Rotation"])
    L.new(asc.outputs["Attribute"], iop.inputs["Scale"])
    L.new(iop.outputs["Instances"], go.inputs[0])
    return len(pts)


# ── expressway in the cut + land bridges ────────────────────────────────
def lane_markings(x0, x1, z, dash=True):
    """Dashed lane lines + continuous edge lines, as thin boxes (array modifier for the dashes)."""
    for s in (-1, 1):
        for y in (5.25, 8.75, 12.25):
            if dash:
                b = box("dash", x0, x0 + 4.5, s * y - 0.08, s * y + 0.08, z + 0.005, z + 0.02, MATS["paint"])
                a = b.modifiers.new("a", "ARRAY"); a.count = int((x1 - x0) / 12); a.use_relative_offset = False
                a.use_constant_offset = True; a.constant_offset_displace = (12, 0, 0)
        for y in (1.6, 16.2):
            box("edge", x0, x1, s * y - 0.1, s * y + 0.1, z + 0.005, z + 0.02, MATS["paint"])


def cut_road(x0, x1):
    z = G.ROAD_Z
    box("road", x0, x1, -G.CUT, G.CUT, z - 0.5, z, MATS["asphalt"])
    lane_markings(x0, x1, z)
    box("median", x0, x1, -0.35, 0.35, z, z + 0.9, MATS["concrete"], 0.08)
    for s in (-1, 1):                                       # concrete cut walls, crash barriers, sound barriers on the rim
        box("wall", x0, x1, s * G.CUT - (0.6 if s > 0 else 0), s * G.CUT + (0 if s > 0 else 0.6), z - 0.5, 0.15,
            MATS["concrete"])
        yb = s * (G.CUT - 1.0)
        box("crash", x0, x1, yb - 0.08, yb + 0.08, z + 0.45, z + 0.8, MATS["barrier"], 0.02)
        box("rim", x0, x1, s * G.CUT - (1.2 if s > 0 else -0.6), s * G.CUT + (-0.6 if s > 0 else 1.2), 0.0, 0.3, MATS["concrete"])
    # sound barriers between the land bridges (panels with posts)
    segs = [(x0, G.DECKS[0][0])] + [(G.DECKS[i][1], G.DECKS[i + 1][0]) for i in range(len(G.DECKS) - 1)] + [(G.DECKS[-1][1], x1)]
    for a, b in segs:
        for s in (-1, 1):
            yy = s * (G.CUT + 0.3)
            box("sb", a, b, yy - 0.12, yy + 0.12, 0.3, 2.4, MATS["concrete_dark"])
            post = box("post", a, a + 0.3, yy - 0.2, yy + 0.2, 0.3, 2.6, MATS["barrier"])
            ar = post.modifiers.new("a", "ARRAY"); ar.count = max(1, int((b - a) / 4)); ar.use_relative_offset = False
            ar.use_constant_offset = True; ar.constant_offset_displace = (4, 0, 0)


def land_bridges():
    """Each land bridge: a deck spanning the cut (portal faces in concrete), soil on top, trees planted on it."""
    for i, (a, b) in enumerate(G.DECKS):
        box(f"deck{i}", a, b, -G.DECK_HALF, G.DECK_HALF, G.DECK_BOT, -0.6, MATS["concrete"])
        # portal headwalls (a little taller than the deck, like the real ones)
        for x in (a, b):
            box(f"head{i}", x - 0.8, x + 0.8, -G.CUT - 1, G.CUT + 1, G.DECK_BOT - 0.3, 0.9, MATS["concrete"], 0.05)
        # soil mound on top, blending into the natural ground on both sides
        nx, ny = 60, 24
        verts = []; faces = []
        for j in range(ny + 1):
            y = -G.DECK_HALF - 6 + (2 * G.DECK_HALF + 12) * j / ny
            for k in range(nx + 1):
                x = a + 1 + (b - a - 2) * k / nx
                hump = 0.9 * math.sin(math.pi * k / nx) ** 0.3 * max(0.0, 1 - (abs(y) / (G.DECK_HALF + 6)) ** 4)
                verts.append((x, y, -0.6 + hump + 0.25 * math.sin(x * 0.11) * math.sin(y * 0.23)))
        for j in range(ny):
            for k in range(nx):
                p = j * (nx + 1) + k
                faces.append((p, p + 1, p + nx + 2, p + nx + 1))
        mesh_obj(f"soil{i}", verts, faces, MATS["ground"], smooth=True)


def deck_top_z(x, y):
    return 0.3


# ── vehicles ────────────────────────────────────────────────────────────
VEH = []          # (object, lane y, direction, speed, start x)


def make_car(name, m):
    root = bpy.data.objects.new(name, None); link(root)
    parts = [box(name + "b", -2.25, 2.25, -0.9, 0.9, 0.32, 1.0, m, 0.22, 3),
             box(name + "c", -1.15, 1.05, -0.78, 0.78, 0.95, 1.45, MATS["glass"], 0.18, 3),
             box(name + "r", -1.10, 1.00, -0.70, 0.70, 1.42, 1.50, m, 0.06, 2)]
    for xw in (-1.45, 1.45):
        for yw in (-0.82, 0.82):
            bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.33, depth=0.24, location=(xw, yw, 0.33),
                                                rotation=(math.pi / 2, 0, 0))
            w = bpy.context.active_object; w.data.materials.append(MATS["tyre"]); parts.append(w)
    for p in parts:
        p.parent = root
    return root


def make_truck(name, tarp, cab):
    root = bpy.data.objects.new(name, None); link(root)
    parts = [box(name + "k", 2.6, 5.0, -1.25, 1.25, 0.6, 3.0, cab, 0.15, 3),
             box(name + "w", 4.9, 5.02, -1.05, 1.05, 1.9, 2.7, MATS["glass"]),
             box(name + "s", -5.0, 2.5, -1.25, 1.25, 0.9, 1.5, MATS["concrete_dark"], 0.03),
             box(name + "t", -5.0, 2.5, -1.28, 1.28, 1.5, 3.8, tarp, 0.25, 3)]
    for xw in (-3.8, -2.4, 3.9):
        for yw in (-1.1, 1.1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.5, depth=0.32, location=(xw, yw, 0.5),
                                                rotation=(math.pi / 2, 0, 0))
            w = bpy.context.active_object; w.data.materials.append(MATS["tyre"]); parts.append(w)
    for p in parts:
        p.parent = root
    return root


def traffic(z_road, x_span=(-900, 3300), n=150):
    rnd = random.Random(12)
    for i in range(n):
        ly = G.LANES[i % 8]
        dirn = 1 if ly > 0 else -1
        truck = rnd.random() < (0.5 if abs(ly) > 9 else 0.15)
        if truck:
            ob = make_truck(f"tk{i}", MATS[rnd.choice(["tarp", "tarp2", "tarp3"])], MATS[rnd.choice(["cab", "cab2"])])
            v = rnd.uniform(16, 21)
        else:
            ob = make_car(f"car{i}", MATS[f"car{i % 7}"])
            v = rnd.uniform(24, 32)
        ob.rotation_euler = (0, 0, 0 if dirn > 0 else math.pi)
        VEH.append((ob, ly, dirn, v, rnd.uniform(*x_span), z_road, x_span))


def place_traffic(t):
    for ob, ly, dirn, v, x0, z, (a, b) in VEH:
        L = b - a
        x = a + ((x0 - a + dirn * v * t) % L)
        ob.location = (x, ly, z)


# ── viaduct world (1.2 km wildlife underpass) ───────────────────────────
def viaduct():
    z = G.VIA_Z
    x0, x1 = -900, 2200
    box("via_deck", x0, x1, -21, 21, z - 2.4, z, MATS["concrete"])
    box("via_road", x0, x1, -20.5, 20.5, z - 0.05, z + 0.02, MATS["asphalt"])
    lane_markings(x0, x1, z + 0.02)
    box("via_median", x0, x1, -0.35, 0.35, z, z + 0.9, MATS["concrete"], 0.08)
    for s in (-1, 1):
        box("via_parapet", x0, x1, s * 21 - 0.3, s * 21 + 0.3, z, z + 1.1, MATS["concrete"], 0.05)
        box("via_sb", x0, x1, s * 21.2 - 0.1, s * 21.2 + 0.1, z + 1.1, z + 3.0, MATS["concrete_dark"])
    p = box("pier", x0 + 10, x0 + 12.4, -13.2, -10.8, -25, z - 2.4, MATS["concrete"], 0.1)
    p2 = box("pier2", x0 + 10, x0 + 12.4, 10.8, 13.2, -25, z - 2.4, MATS["concrete"], 0.1)
    for ob in (p, p2):
        a = ob.modifiers.new("a", "ARRAY"); a.count = int((x1 - x0) / 35); a.use_relative_offset = False
        a.use_constant_offset = True; a.constant_offset_displace = (35, 0, 0)


# ── sky / camera ────────────────────────────────────────────────────────
def sky_and_sun(elev=38.0, azim=135.0):
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; Lk = nt.links
    bg = N["Background"]
    sky = N.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = t; break
        except Exception:
            continue
    for attr, val in (("sun_elevation", math.radians(elev)), ("sun_rotation", math.radians(azim)), ("altitude", 300.0),
                      ("air_density", 1.2), ("dust_density", 2.2), ("aerosol_density", 2.2), ("sun_intensity", 0.6)):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except Exception:
                pass
    Lk.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.35
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.0; sun.angle = math.radians(1.0); sun.color = (1.0, 0.93, 0.82)
    so = bpy.data.objects.new("sun", sun); link(so)
    so.rotation_euler = Euler((math.radians(90 - elev), 0, math.radians(azim + 90)), "XYZ")


def camera():
    c = bpy.data.cameras.new("cam")
    c.sensor_fit = "VERTICAL"; c.sensor_height = 24.0
    c.lens = 12.0 / math.tan(math.radians(G.SHOTS[SHOT][1]) / 2)
    c.clip_start = 0.3; c.clip_end = 9000
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def look(cam, pos, tgt):
    cam.location = Vector(pos)
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


# ── build + render ──────────────────────────────────────────────────────
def build():
    sc = reset(); materials()
    if REAL:
        try:
            import realkit as RK
            RK.hdri_world(1.0, 0.6, (0.55, -0.5, 0.62), 3.6)
            sc.view_settings.exposure = -0.6           # same as the approved Mountain Railways real shots
        except Exception as e:
            print("hdri failed:", e, flush=True); sky_and_sun()
    else:
        sky_and_sun()
    import time
    T = time.time()
    trees = (real_trees() if REAL else None) or tree_variants()
    print("variants", round(time.time() - T, 1), flush=True)
    if VIADUCT:
        make_terrain(-900, 1600, -900, 900, 12.0)
        viaduct()
        n = scatter_trees(trees, (-600, 1300, -600, 600), 16000 if REAL else 30000, lambda x, y: True, terrain_height, 5)
        traffic(G.VIA_Z + 0.02, (-300, 700) if REAL else (-900, 2200), 5 if REAL else 120)
    else:
        x0, x1 = -1100, 3400
        make_terrain(x0, x1, -900, 900, 10.0)
        outer_ground()
        cut_road(x0, x1)
        land_bridges()
        keep = lambda x, y: abs(y) > G.CUT + 4.0                         # never on the road or the cut rim
        k = 0.45 if REAL else 1.0                                        # dry deciduous: open canopy, ground shows
        n = scatter_trees(trees, (-900, 3200, -420, 420), int(42000 * k), keep, terrain_height, 3)
        n += scatter_trees(trees, (-1100, 3400, -900, 900), int(22000 * (0.9 if REAL else 1.0)), lambda x, y: abs(y) > 420,
                           terrain_height, 4, "far")
        for i, (a, b) in enumerate(G.DECKS):                            # trees planted on top of each land bridge
            n += scatter_trees(trees, (a + 6, b - 6, -G.DECK_HALF + 3, G.DECK_HALF - 3), 900,
                               lambda x, y: True, lambda x, y: 0.0, 100 + i, f"deckforest{i}")
        if REAL:
            shrubs = real_shrubs()
            if shrubs:                                                   # understorey: what makes it read as real scrub
                n += scatter_trees(shrubs, (-900, 3200, -420, 420), 26000, keep, terrain_height, 21, "shrubs")
                for i, (a, b) in enumerate(G.DECKS):
                    n += scatter_trees(shrubs, (a + 4, b - 4, -G.DECK_HALF + 2, G.DECK_HALF - 2), 700,
                                       lambda x, y: True, lambda x, y: 0.0, 120 + i, f"deckshrub{i}")
                shrubs.hide_render = True
            # long views see past x = 3400 / |y| = 900: the forest goes on to the haze
            n += scatter_trees(trees, (3300, 9000, -1800, 1800), 55000, lambda x, y: True, lambda x, y: -1.5, 6, "farther")
            n += scatter_trees(trees, (-1100, 3300, 900, 1800), 12000, lambda x, y: True, lambda x, y: -1.5, 7, "sideL")
            n += scatter_trees(trees, (-1100, 3300, -1800, -900), 12000, lambda x, y: True, lambda x, y: -1.5, 8, "sideR")
        if REAL:                                                         # only two vehicles, well ahead of the camera
            span = {"ovp2_hook": (-150, 250), "ovp2_portal": (-150, 250)}.get(SHOT, (-700, 400))
            traffic(G.ROAD_Z, span, 2)                                   # far ahead, inside/beyond the bridge
        else:
            traffic(G.ROAD_Z)
    trees.hide_render = True                                             # only the scattered copies render
    print("trees", n, round(time.time() - T, 1), flush=True)
    return sc


def render():
    import time
    T0 = time.time()
    sc = build()
    print("built", round(time.time() - T0, 1), flush=True)
    cam = camera()
    sc.render.use_motion_blur = SHOT != "ovp_fly"; sc.render.motion_blur_shutter = 0.35
    n = G.FRAMES[SHOT]
    sc.frame_start, sc.frame_end = 1, n
    for f in range(1, n + 1):                                            # keyframes so motion blur works
        t = (f - 1) / G.FPS
        pos, tgt = G.cam_at(SHOT, t)
        look(cam, pos, tgt)
        roll = getattr(G, "roll_at", lambda *_: 0.0)(SHOT, t)            # drone banking (radians), about the view axis
        if roll:
            from mathutils import Quaternion
            q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y") @ Quaternion((0, 0, 1), roll)
            cam.rotation_euler = q.to_euler()
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        place_traffic(t)
        for ob, *_ in VEH:
            ob.keyframe_insert("location", frame=f)
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    a, b = (F0 or 1), (F1 or n)
    for f in range(a, b + 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(od, f"{f:04d}.png")
        if os.path.exists(sc.render.filepath):
            continue
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("frame", f, round(time.time() - t1, 1), flush=True)


if __name__ == "__main__":
    render()
