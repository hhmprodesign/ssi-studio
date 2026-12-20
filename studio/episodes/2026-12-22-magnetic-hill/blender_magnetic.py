"""Magnetic Hill, Ladakh — Blender/Cycles shots, 20 Dec 2026. 3D illustration (slope exaggerated so it shows).
Cameras / timing / terrain height in mh_cams.py. Physical (Nishita) sky at Leh's altitude, scanned CC0 Poly Haven
textures (realkit), procedural SUV / jet / lab model. No people, no logos, no number plates.

    python blender_magnetic.py SHOT [--aspect 9:16|16:9] [--frames A B] [--out DIR] [--pct 100] [--samples 20]
    (--still T renders one frame at time T seconds → OUT/SHOT/still.png, for checking)"""
import bpy, math, os, sys, time, random
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))      # studio/ → realkit
import mh_cams as G
try:
    import realkit as RK
except Exception:                                               # pragma: no cover
    RK = None


def _arg(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default


ARGS = sys.argv[1:]
SHOT = ARGS[0] if ARGS and not ARGS[0].startswith("-") else "mh_hook"
OUT = _arg("--out", os.path.join(HERE, "out", "b3d"))
ASPECT = _arg("--aspect", "9:16")
RES = (1920, 1080) if ASPECT == "16:9" else (1080, 1920)
PCT = int(_arg("--pct", 100))
SAMPLES = int(_arg("--samples", 20))
_fr = _arg("--frames")
F0, F1 = (int(_fr), int(ARGS[ARGS.index("--frames") + 2])) if _fr else (None, None)
STILL = _arg("--still")
TALL = ASPECT == "9:16"
ANIM = []
M = {}


# ── basics ──────────────────────────────────────────────────────────────
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = PCT
    sc.render.fps = G.FPS
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.exposure = -0.35
    try:
        sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    return sc


def link(ob, col=None):
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def mesh_ob(name, verts, faces, m=None, uvs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    if uvs is not None:
        ul = me.uv_layers.new(name="UVMap")
        lu = np.empty(len(me.loops) * 2)
        vi = np.empty(len(me.loops), dtype=np.int64); me.loops.foreach_get("vertex_index", vi)
        lu[0::2] = uvs[vi, 0]; lu[1::2] = uvs[vi, 1]
        ul.data.foreach_set("uv", lu)
    me.update()
    if smooth:
        me.shade_smooth() if hasattr(me, "shade_smooth") else [setattr(p, "use_smooth", True) for p in me.polygons]
    ob = bpy.data.objects.new(name, me)
    if m:
        ob.data.materials.append(m)
    return link(ob)


def grid_faces(nx, ny):
    i = np.arange(nx - 1)[None, :] + np.arange(ny - 1)[:, None] * nx
    i = i.ravel()
    return np.stack([i, i + 1, i + 1 + nx, i + nx], axis=1)


def principled(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, base, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        for k in ("Coat Weight", "Clearcoat"):
            if k in b.inputs:
                b.inputs[k].default_value = coat
                break
    return m


def emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    L.new(e.outputs["Emission"], N["Material Output"].inputs["Surface"])
    return m


def glass(name, tint=(0.05, 0.07, 0.08), rough=0.04):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*tint, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.0
    for k in ("Specular IOR Level", "Specular"):
        if k in b.inputs:
            b.inputs[k].default_value = 0.9
            break
    return m


def holo(name, col, strength=3.0, alpha=0.45):
    """see-through glowing 'hologram' look (the myth)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N["Principled BSDF"])
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    mr = N.new("ShaderNodeMath"); mr.operation = "MULTIPLY_ADD"
    mr.inputs[1].default_value = 1.0 - alpha; mr.inputs[2].default_value = alpha
    L.new(lw.outputs["Facing"], mr.inputs[0]); L.new(mr.outputs[0], mx.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mx.inputs[1]); L.new(e.outputs["Emission"], mx.inputs[2])
    L.new(mx.outputs["Shader"], N["Material Output"].inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    M[name + "_e"] = e
    return m


def have_ph(kind, name):
    if RK is None:
        return False
    d = os.path.join(RK.PH, kind, name)
    if os.path.isdir(d) and os.listdir(d):
        return True
    if os.environ.get("STUDIO_OFFLINE"):
        return False
    try:
        RK.ensure(kind, name); return True
    except Exception as e:
        print("polyhaven unavailable:", name, e, flush=True); return False


def tex_set(N, L, vec, name):
    """Diffuse / Rough / Normal image nodes for a Poly Haven texture, mapped by vec (box projection on object coords)"""
    d = os.path.join(RK.PH, "textures", name)
    out = []
    for f, colour in (("Diffuse.jpg", True), ("Rough.jpg", False), ("nor_gl.jpg", False)):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(d, f), check_existing=True)
        if not colour:
            t.image.colorspace_settings.name = "Non-Color"
        t.projection = "BOX"; t.projection_blend = 0.3
        L.new(vec, t.inputs["Vector"]); out.append(t)
    return out


def mixc(N, L, a, b, fac, blend="MIX"):
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = blend
    for inp, v in ((mx.inputs["Factor"], fac), (mx.inputs["A"], a), (mx.inputs["B"], b)):
        if isinstance(v, (int, float)):
            inp.default_value = v
        elif isinstance(v, tuple):
            inp.default_value = (*v, 1) if len(v) == 3 else v
        else:
            L.new(v, inp)
    return mx.outputs["Result"]


def mixf(N, L, a, b, fac):
    mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"
    for inp, v in ((mx.inputs["Factor"], fac), (mx.inputs[2], a), (mx.inputs[3], b)):
        if isinstance(v, (int, float)):
            inp.default_value = v
        else:
            L.new(v, inp)
    return mx.outputs[0]


def maprange(N, L, v, a, b, c=0.0, d=1.0):
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = a; mr.inputs["From Max"].default_value = b
    mr.inputs["To Min"].default_value = c; mr.inputs["To Max"].default_value = d
    L.new(v, mr.inputs["Value"])
    return mr.outputs["Result"]


def haze(N, L, col, d0, d1, hc=(0.55, 0.68, 0.86), amt=0.55):
    cd = N.new("ShaderNodeCameraData")
    f = maprange(N, L, cd.outputs["View Distance"], d0, d1, 0.0, amt)
    return mixc(N, L, col, hc, f)


# ── sky (physical, high altitude = deep Ladakh blue) ────────────────────
SUN_DIR = Vector((0.78, -0.18, 0.52)).normalized()      # from the ground towards the sun (side light from the right)


def sky_world(strength=1.0):
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    sk = N.new("ShaderNodeTexSky")
    ok = False
    for typ in ("NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING"):
        try:
            sk.sky_type = typ; ok = True; break
        except Exception:
            continue
    el = math.asin(SUN_DIR.z); rot = math.atan2(SUN_DIR.x, SUN_DIR.y)
    for k, v in (("sun_elevation", el), ("sun_rotation", rot), ("altitude", 3500.0), ("air_density", 0.75),
                 ("dust_density", 0.25), ("ozone_density", 1.2), ("sun_disc", True), ("sun_size", math.radians(0.6)),
                 ("sun_intensity", 0.35)):
        try:
            setattr(sk, k, v)
        except Exception:
            pass
    L.new(sk.outputs["Color"], N["Background"].inputs["Color"])
    N["Background"].inputs["Strength"].default_value = strength * (0.28 if ok else 1.0)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.6; sun.angle = math.radians(0.7); sun.color = (1.0, 0.96, 0.9)
    so = bpy.data.objects.new("sun", sun); link(so)
    so.rotation_euler = (-SUN_DIR).to_track_quat("-Z", "Y").to_euler()
    return so


# ── terrain ─────────────────────────────────────────────────────────────
def warp(u, lo, hi, fine):
    """u ∈ [-1, 1] → coordinate with dense spacing near 0 and coarse at the ends"""
    s = np.where(u < 0, -lo, hi)
    return fine * u + (s - fine * np.sign(u)) * np.abs(u) ** 5


def terrain_mat():
    m = bpy.data.materials.new("terrain"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m)
    tc = N.new("ShaderNodeTexCoord")
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs["Vector"])
    nsep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], nsep.inputs["Vector"])
    steep = maprange(N, L, nsep.outputs["Z"], 0.93, 0.72)                     # 0 flat → 1 steep
    # big colour patches (Ladakh: khaki scree, rust-brown rock ribs, grey-violet shale)
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.0035; big.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], big.inputs["Vector"])
    patch = mixc(N, L, (0.40, 0.31, 0.23), (0.30, 0.28, 0.29), maprange(N, L, big.outputs["Fac"], 0.35, 0.68))
    patch = mixc(N, L, patch, (0.46, 0.28, 0.18), maprange(N, L, big.outputs["Color"], 0.55, 0.75))
    if have_ph("textures", "rocky_terrain_02") and have_ph("textures", "aerial_rocks_02"):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.11, 0.11, 0.11)
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (0.045, 0.045, 0.045)
        L.new(tc.outputs["Object"], mp2.inputs["Vector"])
        rock = tex_set(N, L, mp.outputs["Vector"], "rocky_terrain_02")
        scree = tex_set(N, L, mp2.outputs["Vector"], "aerial_rocks_02")
        dcol = mixc(N, L, scree[0].outputs["Color"], rock[0].outputs["Color"], steep)
        dcol = mixc(N, L, dcol, patch, 0.55, "MULTIPLY")
        dcol = mixc(N, L, dcol, (0.88, 0.70, 0.50), 0.85, "MULTIPLY")
        # far-field streaks / strata so big faces never look flat
        st = N.new("ShaderNodeTexWave"); st.wave_type = "BANDS"; st.bands_direction = "Z"
        st.inputs["Scale"].default_value = 0.004; st.inputs["Distortion"].default_value = 9.0
        st.inputs["Detail"].default_value = 6; st.inputs["Detail Scale"].default_value = 1.5
        L.new(tc.outputs["Object"], st.inputs["Vector"])
        dcol = mixc(N, L, dcol, maprange(N, L, st.outputs["Fac"], 0.2, 0.9, 0.78, 1.08), 1.0, "MULTIPLY")
        gs = N.new("ShaderNodeMapping"); gs.inputs["Scale"].default_value = (0.012, 0.012, 0.0025)
        L.new(tc.outputs["Object"], gs.inputs["Vector"])
        gsn = N.new("ShaderNodeTexNoise"); gsn.inputs["Scale"].default_value = 1.0; gsn.inputs["Detail"].default_value = 8
        L.new(gs.outputs["Vector"], gsn.inputs["Vector"])
        dcol = mixc(N, L, dcol, maprange(N, L, gsn.outputs["Fac"], 0.3, 0.7, 0.7, 1.1), 1.0, "MULTIPLY")
        bright = N.new("ShaderNodeBrightContrast"); bright.inputs["Bright"].default_value = 0.12
        bright.inputs["Contrast"].default_value = 0.05
        L.new(dcol, bright.inputs["Color"]); dcol = bright.outputs["Color"]
        rough = mixf(N, L, scree[1].outputs["Color"], rock[1].outputs["Color"], steep)
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.4
        nmix = mixc(N, L, scree[2].outputs["Color"], rock[2].outputs["Color"], steep)
        L.new(nmix, nm.inputs["Color"])
        # erosion gullies: stretched ridged noise running down the slopes, seen from far away
        gmap = N.new("ShaderNodeMapping"); gmap.inputs["Scale"].default_value = (0.03, 0.03, 0.006)
        L.new(tc.outputs["Object"], gmap.inputs["Vector"])
        gv = N.new("ShaderNodeTexNoise"); gv.inputs["Scale"].default_value = 1.0; gv.inputs["Detail"].default_value = 6
        L.new(gmap.outputs["Vector"], gv.inputs["Vector"])
        gn = N.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 0.02; gn.inputs["Detail"].default_value = 12
        gn.inputs["Roughness"].default_value = 0.62
        L.new(tc.outputs["Object"], gn.inputs["Vector"])
        hsum = N.new("ShaderNodeMath"); hsum.operation = "MULTIPLY_ADD"; hsum.inputs[1].default_value = 0.6
        L.new(gv.outputs["Fac"], hsum.inputs[0]); L.new(gn.outputs["Fac"], hsum.inputs[2])
        bm = N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.9; bm.inputs["Distance"].default_value = 6.0
        L.new(hsum.outputs[0], bm.inputs["Height"]); L.new(nm.outputs["Normal"], bm.inputs["Normal"])
        L.new(bm.outputs["Normal"], b.inputs["Normal"])
        L.new(rough, b.inputs["Roughness"])
    else:
        dcol = patch
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 12
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        dcol = mixc(N, L, dcol, nz.outputs["Color"], 0.25, "OVERLAY")
        bm = N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.6
        L.new(nz.outputs["Fac"], bm.inputs["Height"]); L.new(bm.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.95
    # snow on the high peaks (thin on steep faces)
    sn = N.new("ShaderNodeTexNoise"); sn.inputs["Scale"].default_value = 0.012; sn.inputs["Detail"].default_value = 8
    L.new(tc.outputs["Object"], sn.inputs["Vector"])
    hz = N.new("ShaderNodeMath"); hz.operation = "ADD"
    L.new(sep.outputs["Z"], hz.inputs[0])
    nzm = N.new("ShaderNodeMath"); nzm.operation = "MULTIPLY"; nzm.inputs[1].default_value = 220.0
    L.new(sn.outputs["Fac"], nzm.inputs[0]); L.new(nzm.outputs[0], hz.inputs[1])
    snow = maprange(N, L, hz.outputs[0], 560.0, 640.0)
    flat = maprange(N, L, nsep.outputs["Z"], 0.6, 0.85)
    sm = N.new("ShaderNodeMath"); sm.operation = "MULTIPLY"
    L.new(snow, sm.inputs[0]); L.new(flat, sm.inputs[1])
    dcol = mixc(N, L, dcol, (0.92, 0.94, 0.98), sm.outputs[0])
    dcol = haze(N, L, dcol, 400.0, 9000.0)
    L.new(dcol, b.inputs["Base Color"])
    return m


def build_terrain():
    nu, nv = (420, 520) if SHOT != "mh_myth" else (460, 460)
    u = np.linspace(-1, 1, nu); v = np.linspace(-1, 1, nv)
    xs = warp(u, 6500.0, 6500.0, 170.0)
    ys = 140.0 + warp(v, 4200.0, 7200.0, 300.0)
    X, Y = np.meshgrid(xs, ys)
    Z = G.terrain_h(X, Y)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
    mesh_ob("terrain", verts, grid_faces(nu, nv), terrain_mat())


def asphalt_mat():
    m = bpy.data.materials.new("road"); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = principled(m)
    uv = N.new("ShaderNodeUVMap"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(uv.outputs["UV"], sep.inputs["Vector"])
    tc = N.new("ShaderNodeTexCoord")
    if have_ph("textures", "aerial_asphalt_01"):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.22, 0.22, 0.22)
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        t = tex_set(N, L, mp.outputs["Vector"], "aerial_asphalt_01")
        base = mixc(N, L, t[0].outputs["Color"], (0.34, 0.34, 0.36), 0.7, "MULTIPLY")
        L.new(t[1].outputs["Color"], b.inputs["Roughness"])
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8
        L.new(t[2].outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    else:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 10
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        base = mixc(N, L, (0.075, 0.075, 0.08), (0.15, 0.15, 0.15), nz.outputs["Fac"])
        b.inputs["Roughness"].default_value = 0.8
    # paint: white edge lines + broken white centre line (u across 0..1, v along in metres)
    edge = N.new("ShaderNodeMath"); edge.operation = "PINGPONG"; edge.inputs[1].default_value = 0.5
    L.new(sep.outputs["X"], edge.inputs[0])                         # 0 at edges, 0.5 at centre
    e_line = maprange(N, L, edge.outputs[0], 0.035, 0.03)           # 1 near the edges
    e_in = maprange(N, L, edge.outputs[0], 0.012, 0.017)            # not right at the rim
    el = N.new("ShaderNodeMath"); el.operation = "MULTIPLY"; L.new(e_line, el.inputs[0]); L.new(e_in, el.inputs[1])
    c_line = maprange(N, L, edge.outputs[0], 0.488, 0.494)
    dash = N.new("ShaderNodeMath"); dash.operation = "PINGPONG"; dash.inputs[1].default_value = 4.0
    L.new(sep.outputs["Y"], dash.inputs[0])
    dsh = maprange(N, L, dash.outputs[0], 2.6, 2.5)
    cl = N.new("ShaderNodeMath"); cl.operation = "MULTIPLY"; L.new(c_line, cl.inputs[0]); L.new(dsh, cl.inputs[1])
    paint = N.new("ShaderNodeMath"); paint.operation = "MAXIMUM"
    L.new(el.outputs[0], paint.inputs[0]); L.new(cl.outputs[0], paint.inputs[1])
    wear = N.new("ShaderNodeTexNoise"); wear.inputs["Scale"].default_value = 1.4
    L.new(tc.outputs["Object"], wear.inputs["Vector"])
    pw = N.new("ShaderNodeMath"); pw.operation = "MULTIPLY"
    L.new(paint.outputs[0], pw.inputs[0]); L.new(maprange(N, L, wear.outputs["Fac"], 0.25, 0.5, 0.55, 1.0), pw.inputs[1])
    col = mixc(N, L, base, (0.82, 0.82, 0.8), pw.outputs[0])
    col = haze(N, L, col, 400.0, 9000.0)
    L.new(col, b.inputs["Base Color"])
    return m


def build_road():
    ys = np.arange(-220.0, 1400.0, 1.0)
    n = len(ys)
    offs = np.array([-G.ROAD_W / 2, 0.0, G.ROAD_W / 2])
    sh_offs = np.array([-G.ROAD_W / 2 - 1.5, -G.ROAD_W / 2, G.ROAD_W / 2, G.ROAD_W / 2 + 1.5])
    V, UV = [], []
    for y in ys:
        for o in offs:
            p = G.road_pt(y, o, 0.03)
            V.append(p); UV.append(((o / G.ROAD_W) + 0.5, y))
    V = np.array(V); UV = np.array(UV)
    F = grid_faces(3, n)
    mesh_ob("road", V, F, asphalt_mat(), uvs=UV)
    # gravel shoulders
    gm = mat("shoulder", (0.36, 0.31, 0.26), 0.95)
    if have_ph("textures", "gravel_floor_02"):
        gm = bpy.data.materials.new("shoulder_pbr"); gm.use_nodes = True
        N, L = gm.node_tree.nodes, gm.node_tree.links
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.5,) * 3
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        t = tex_set(N, L, mp.outputs["Vector"], "gravel_floor_02")
        L.new(mixc(N, L, t[0].outputs["Color"], (0.95, 0.8, 0.66), 0.6, "MULTIPLY"), principled(gm).inputs["Base Color"])
        L.new(t[1].outputs["Color"], principled(gm).inputs["Roughness"])
    for side in (0, 1):
        a, b = (sh_offs[0], sh_offs[1]) if side == 0 else (sh_offs[2], sh_offs[3])
        V = []
        for y in ys:
            V.append(G.road_pt(y, a, -0.05)); V.append(G.road_pt(y, b, 0.02))
        mesh_ob(f"shoulder{side}", np.array(V), grid_faces(2, n), gm)
    # BRO-style yellow / black kerb stones every 4 m on both sides
    yel = mat("kerb_y", (0.95, 0.72, 0.05), 0.6); blk = mat("kerb_b", (0.03, 0.03, 0.03), 0.6)
    meshes = []
    for m_ in (yel, blk):
        bpy.ops.mesh.primitive_cube_add(size=1.0); o = bpy.context.active_object
        o.scale = (0.28, 0.55, 0.32); bpy.ops.object.transform_apply(scale=True)
        bv = o.modifiers.new("b", "BEVEL"); bv.width = 0.04; bv.segments = 2
        o.data.materials.append(m_); o.hide_render = True; o.hide_viewport = True
        meshes.append(o)
    i = 0
    for y in np.arange(-150.0, 900.0, 4.0):
        for s in (-1, 1):
            p = G.road_pt(y, s * (G.ROAD_W / 2 + 0.9), 0.14)
            src = meshes[i % 2]
            ob = bpy.data.objects.new("kerb", src.data); ob.location = p
            ob.rotation_euler = (G.car_pitch(y), 0, G.car_yaw(y))
            for md in src.modifiers:
                pass
            link(ob)
        i += 1


# ── SUV (procedural, white, no badges / plates) ─────────────────────────
def _box(name, size, loc, m, bev=0.06, seg=3, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc); o = bpy.context.active_object
    o.name = name; o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bev:
        b = o.modifiers.new("bev", "BEVEL"); b.width = bev; b.segments = seg
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def _frustum(name, bot, top, z0, z1, m, parent, bev=0.05):
    """box with different bottom/top rectangles: bot/top = (xmin, xmax, ymin, ymax)"""
    v = []
    for (x0, x1, y0, y1), z in ((bot, z0), (top, z1)):
        v += [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new(name, me); link(o); o.parent = parent
    if bev:
        b = o.modifiers.new("bev", "BEVEL"); b.width = bev; b.segments = 3
    o.data.materials.append(m)
    return o


def build_car():
    """white SUV (Ladakh taxi style): bevelled body, glass house, roof rails, tailgate spare wheel, vertical tail lamps"""
    root = bpy.data.objects.new("car", None); link(root)
    paint = mat("paint", (0.86, 0.87, 0.88), 0.25, 0.0, coat=1.0)
    trim = mat("trim", (0.025, 0.025, 0.028), 0.55)
    grey = mat("grey", (0.12, 0.12, 0.13), 0.5)
    chrome = mat("chrome", (0.8, 0.8, 0.82), 0.15, 1.0)
    gl = glass("glass")
    rub = mat("tyre", (0.018, 0.018, 0.02), 0.85)
    alloy = mat("alloy", (0.62, 0.64, 0.67), 0.28, 1.0)
    head = emit("head", (1.0, 0.97, 0.9), 5.0)
    tail = mat("tail", (0.55, 0.02, 0.02), 0.15); tail_g = emit("tail_glow", (1.0, 0.08, 0.03), 2.5)
    L_, W_ = 4.55, 1.86
    # lower body in two stacked bevelled blocks (slight shoulder line)
    _box("body", (W_, L_, 0.62), (0, 0, 0.74), paint, bev=0.14, seg=5, parent=root)
    _box("shoulder", (W_ - 0.06, L_ - 0.1, 0.16), (0, -0.02, 1.08), paint, bev=0.07, seg=4, parent=root)
    _box("hood", (W_ - 0.2, 1.0, 0.1), (0, 1.55, 1.12), paint, bev=0.05, seg=3, parent=root)
    _box("sill", (W_ + 0.04, L_ - 1.9, 0.14), (0, 0.05, 0.44), grey, bev=0.05, parent=root)
    _box("bump_f", (W_ + 0.02, 0.28, 0.3), (0, L_ / 2 - 0.02, 0.5), grey, bev=0.1, seg=3, parent=root)
    _box("bump_r", (W_ + 0.02, 0.26, 0.28), (0, -L_ / 2 + 0.04, 0.5), grey, bev=0.1, seg=3, parent=root)
    _box("skid", (1.0, 0.06, 0.1), (0, -L_ / 2 - 0.08, 0.42), chrome, bev=0.02, parent=root)
    _box("grille", (1.0, 0.05, 0.26), (0, L_ / 2 + 0.005, 0.86), trim, bev=0.02, parent=root)
    _box("rear_panel", (0.9, 0.03, 0.2), (0, -L_ / 2 - 0.005, 0.86), trim, bev=0.01, parent=root)
    # glass house: windscreen raked, rear glass upright
    _frustum("glasshouse", (-0.88, 0.88, -2.05, 1.0), (-0.79, 0.79, -1.98, 0.05), 1.15, 1.70, gl, root, bev=0.08)
    _frustum("roof", (-0.8, 0.8, -2.0, 0.08), (-0.77, 0.77, -1.96, 0.02), 1.69, 1.76, paint, root, bev=0.05)
    for x in (-1, 1):
        _box("pillarB", (0.05, 0.11, 0.52), (x * 0.86, -0.55, 1.42), trim, bev=0.01, parent=root)
        _box("pillarD", (0.06, 0.2, 0.54), (x * 0.84, -1.93, 1.42), paint, bev=0.03, parent=root)
        _box("rail", (0.05, 2.1, 0.05), (x * 0.66, -0.95, 1.82), chrome, bev=0.012, parent=root)
        for yy in (0.0, -1.9):
            _box("railfoot", (0.06, 0.08, 0.08), (x * 0.66, yy, 1.78), trim, bev=0.01, parent=root)
        _box("headlamp", (0.4, 0.06, 0.13), (x * 0.66, L_ / 2 - 0.005, 1.0), head, bev=0.025, parent=root)
        _box("tailv", (0.1, 0.06, 0.42), (x * 0.86, -L_ / 2 + 0.005, 1.08), tail, bev=0.02, parent=root)
        _box("tailv_g", (0.06, 0.02, 0.3), (x * 0.86, -L_ / 2 - 0.025, 1.08), tail_g, bev=0.0, parent=root)
        _box("mirror", (0.2, 0.1, 0.13), (x * 1.04, 0.85, 1.22), paint, bev=0.03, parent=root)
        _box("beltline", (0.012, L_ - 0.9, 0.03), (x * (W_ / 2 + 0.003), -0.05, 1.0), chrome, bev=0.0, parent=root)
        _box("handle1", (0.02, 0.16, 0.035), (x * (W_ / 2 + 0.01), 0.25, 1.02), chrome, bev=0.005, parent=root)
        _box("handle2", (0.02, 0.16, 0.035), (x * (W_ / 2 + 0.01), -0.85, 1.02), chrome, bev=0.005, parent=root)
    # spare wheel with a dark cover on the tailgate
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.36, depth=0.22, rotation=(math.pi / 2, 0, 0),
                                        location=(0, -L_ / 2 - 0.12, 0.95))
    sw = bpy.context.active_object; sw.data.materials.append(grey); sw.parent = root
    bv = sw.modifiers.new("b", "BEVEL"); bv.width = 0.07; bv.segments = 4
    for p in sw.data.polygons:
        p.use_smooth = True
    # wheel arches + wheels (tyre with sidewall bevel, 6-spoke alloy look)
    wheels = []
    for y in (1.42, -1.38):
        for x in (-1, 1):
            _box("arch", (0.07, 1.0, 0.5), (x * 0.95, y, 0.6), grey, bev=0.18, seg=4, parent=root)
            wr = bpy.data.objects.new("wheel", None); link(wr); wr.parent = root; wr.location = (x * 0.86, y, 0.37)
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.37, depth=0.27, rotation=(0, math.pi / 2, 0))
            t = bpy.context.active_object; t.data.materials.append(rub); t.parent = wr; t.location = (0, 0, 0)
            bv = t.modifiers.new("b", "BEVEL"); bv.width = 0.07; bv.segments = 4
            bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.23, depth=0.28, rotation=(0, math.pi / 2, 0))
            r = bpy.context.active_object; r.data.materials.append(alloy); r.parent = wr; r.location = (0, 0, 0)
            bv = r.modifiers.new("b", "BEVEL"); bv.width = 0.03; bv.segments = 2
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.08, depth=0.29, rotation=(0, math.pi / 2, 0))
            hcap = bpy.context.active_object; hcap.data.materials.append(chrome); hcap.parent = wr
            for p in t.data.polygons:
                p.use_smooth = True
            wheels.append(wr)
    M["car"] = root; M["wheels"] = wheels
    return root


def pose_car(shot, t):
    y = G.car_y(shot, t)
    p = G.car_pos(shot, t)
    root = M["car"]
    root.location = Vector(p) + Vector((0, 0, 0.02))
    root.rotation_mode = "XYZ"
    root.rotation_euler = (G.car_pitch(y), 0.0, G.car_yaw(y))
    spin = -(y - G.car_y(shot, 0.0)) / 0.37
    for w in M["wheels"]:
        w.rotation_euler = (spin, 0, 0)


# ── myth props ──────────────────────────────────────────────────────────
def build_magnet():
    red = holo("magnet_red", (1.0, 0.12, 0.08), 4.0, 0.55)
    tip = holo("magnet_tip", (0.85, 0.92, 1.0), 4.0, 0.55)
    root = bpy.data.objects.new("magnet", None); link(root)
    bpy.ops.mesh.primitive_torus_add(major_radius=9.0, minor_radius=3.0, major_segments=64, minor_segments=24)
    tor = bpy.context.active_object
    import bmesh
    bm = bmesh.new(); bm.from_mesh(tor.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.01], context="VERTS")
    bm.to_mesh(tor.data); bm.free()
    tor.data.materials.append(red); tor.parent = root
    for x in (-9.0, 9.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=3.0, depth=9.0, location=(x, -4.5, 0), rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object; c.data.materials.append(red); c.parent = root
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=3.02, depth=4.0, location=(x, -11.0, 0), rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object; c.data.materials.append(tip); c.parent = root
    hx, hy, hz = G.hill_top()
    root.location = (hx - 6, hy, hz + 22)
    # legs point down-left towards the road / car
    root.rotation_euler = (math.radians(90), math.radians(-22), math.radians(-25))
    M["magnet"] = root
    # glow light so the hologram tints the hill
    pl = bpy.data.lights.new("mglow", "POINT"); pl.energy = 0; pl.color = (1, 0.2, 0.1); pl.shadow_soft_size = 6
    po = bpy.data.objects.new("mglow", pl); link(po); po.location = (hx - 6, hy, hz + 12)

    def anim(t):
        k = min(1.0, max(0.0, (t - 0.6) / 1.2))
        pulse = 0.75 + 0.25 * math.sin(t * 5.0)
        for nm in ("magnet_red_e", "magnet_tip_e"):
            M[nm].inputs["Strength"].default_value = 4.0 * k * pulse
        root.scale = ((0.2 + 0.8 * k) * 1.3,) * 3
        root.hide_render = k <= 0.0
        pl.energy = 1.2e5 * k * pulse
        root.location = (hx - 6, hy, hz + 22 + 1.2 * math.sin(t * 1.3))
    ANIM.append(anim)


def build_jet():
    grey = mat("jet", (0.78, 0.8, 0.83), 0.35, 0.3)
    root = bpy.data.objects.new("jet", None); link(root)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.9, depth=36.0, rotation=(math.pi / 2, 0, 0))
    f = bpy.context.active_object; f.data.materials.append(grey); f.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.9, location=(0, 18, 0)); n = bpy.context.active_object
    n.scale = (1, 2.2, 1); n.data.materials.append(grey); n.parent = root
    _box("wing", (34.0, 5.0, 0.5), (0, 1.0, -0.6), grey, bev=0.2, parent=root)
    _box("tailw", (12.0, 3.0, 0.3), (0, -16.0, 0.6), grey, bev=0.1, parent=root)
    _box("fin", (0.4, 4.0, 6.0), (0, -16.0, 3.5), grey, bev=0.1, parent=root)
    trail = emit("contrail", (1.0, 1.0, 1.0), 1.6)
    for x in (-7.0, 7.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.8, depth=1.0, rotation=(math.pi / 2, 0, 0))
        c = bpy.context.active_object; c.data.materials.append(trail); c.parent = root; c.location = (x, -20.0, -0.6)
        M.setdefault("trails", []).append(c)
    root.hide_render = True
    M["jet"] = root

    def anim(t):
        k = (t - 5.4) / 6.4
        root.hide_render = not (0.0 <= k <= 1.0)
        hx, hy, hz = G.hill_top()
        a = math.radians(30.0)
        p0 = Vector((hx - 1400 * math.cos(a), hy - 1400 * math.sin(a), hz + 620))
        p1 = Vector((hx + 1400 * math.cos(a), hy + 1400 * math.sin(a), hz + 690))
        root.location = p0.lerp(p1, max(0.0, min(1.0, k)))
        root.rotation_euler = (0, 0, a - math.pi / 2)
        root.scale = (1.0,) * 3
        ln = 60.0 + 800.0 * max(0.0, min(1.0, k))
        for c in M["trails"]:
            c.scale = (1.0, 1.0, ln)
            c.location = (c.location.x, -20.0 - ln / 2, -0.6)
    ANIM.append(anim)


# ── reveal props: a level laser line at the car's height ────────────────
def build_laser():
    yc = G.REVEAL_Y
    z = G.road_z(G.car_y("mh_reveal", 0.0)) + 1.0          # level with the car where it starts
    ys = np.arange(yc - 90.0, yc + 90.0, 2.0)
    pts = [(G.road_x(y), y, z) for y in ys]
    cu = bpy.data.curves.new("laser", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.06
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new("laser", cu); link(o)
    m = emit("laser_m", (0.2, 1.0, 0.95), 0.0); o.data.materials.append(m)
    M["laser_e"] = m.node_tree.nodes["Emission"]

    def anim(t):
        k = min(1.0, max(0.0, (t - 2.5) / 0.8))
        M["laser_e"].inputs["Strength"].default_value = 22.0 * k
        o.hide_render = k <= 0
        cu.bevel_factor_end = k
    ANIM.append(anim)


# ── lab: tabletop gravity-hill model ────────────────────────────────────
def build_lab():
    w = bpy.data.worlds.new("lab"); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.035, 0.045, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    # backdrop (seamless sweep)
    floor = mat("floor", (0.16, 0.17, 0.2), 0.7)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.76)); bpy.context.active_object.data.materials.append(floor)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 6, 4), rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(floor)
    # table
    if have_ph("textures", "oak_wood_planks") or have_ph("textures", "wood_table_001"):
        nm = "oak_wood_planks" if os.path.isdir(os.path.join(RK.PH, "textures", "oak_wood_planks")) else "wood_table_001"
        wood = bpy.data.materials.new("wood"); wood.use_nodes = True
        N, L = wood.node_tree.nodes, wood.node_tree.links
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.6,) * 3
        L.new(tc.outputs["Object"], mp.inputs["Vector"]); t = tex_set(N, L, mp.outputs["Vector"], nm)
        L.new(t[0].outputs["Color"], principled(wood).inputs["Base Color"])
        L.new(t[1].outputs["Color"], principled(wood).inputs["Roughness"])
    else:
        wood = mat("wood", (0.42, 0.26, 0.14), 0.45)
    _box("table", (2.4, 1.5, 0.06), (0, 0, -0.03), wood, bev=0.01)
    for x in (-1.1, 1.1):
        for y in (-0.65, 0.65):
            _box("leg", (0.06, 0.06, 0.7), (x, y, -0.41), mat("legm", (0.1, 0.1, 0.1), 0.4, 0.8), bev=0.005)
    # model board (a diorama): bare hills rising towards +x, the 'road' strip actually dropping towards +x
    if have_ph("textures", "aerial_rocks_02"):
        foam = bpy.data.materials.new("foam"); foam.use_nodes = True
        N, L = foam.node_tree.nodes, foam.node_tree.links
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.2,) * 3
        L.new(tc.outputs["Object"], mp.inputs["Vector"]); t = tex_set(N, L, mp.outputs["Vector"], "aerial_rocks_02")
        sat = N.new("ShaderNodeHueSaturation"); sat.inputs["Saturation"].default_value = 0.35
        L.new(t[0].outputs["Color"], sat.inputs["Color"])
        L.new(mixc(N, L, sat.outputs["Color"], (1.0, 0.8, 0.58), 0.9, "MULTIPLY"), principled(foam).inputs["Base Color"])
        principled(foam).inputs["Roughness"].default_value = 0.9
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.6
        L.new(t[2].outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], principled(foam).inputs["Normal"])
    else:
        foam = mat("foam", (0.62, 0.5, 0.38), 0.9)
    nx, ny = 160, 110
    xs = np.linspace(-0.6, 0.6, nx); ys = np.linspace(-0.4, 0.4, ny)
    X, Y = np.meshgrid(xs, ys)
    d = np.abs(Y - 0.02)
    road = 0.09 - 0.03 * (X + 0.6) / 1.2
    rnd = np.random.default_rng(3)
    bumps = 0.018 * np.sin(X * 11 + 1.0) * np.cos(Y * 9) + 0.012 * np.sin(X * 23) * np.sin(Y * 19 + 2)
    land = road + np.clip((d - 0.05) / 0.12, 0, 1) * (0.11 * (X + 0.6) / 1.2 + 0.02 + np.abs(bumps)) \
        + np.clip((d - 0.2) / 0.2, 0, 1) * 0.05
    Z = np.where(d < 0.05, road, land)
    V = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    mesh_ob("model", V, grid_faces(nx, ny), foam)
    # skirt: closes the model down to the board so it reads as a solid block
    ring = [(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(ny)] + [(i, ny - 1) for i in range(nx - 1, -1, -1)] + \
           [(0, j) for j in range(ny - 1, -1, -1)]
    sv, sf = [], []
    for k, (i, j) in enumerate(ring):
        sv += [(X[j, i], Y[j, i], Z[j, i]), (X[j, i], Y[j, i], 0.06)]
    for k in range(len(ring) - 1):
        sf.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    mesh_ob("skirt", np.array(sv), np.array(sf), mat("cut", (0.55, 0.47, 0.38), 0.9), smooth=False)
    _box("board", (1.26, 0.86, 0.06), (0, 0, 0.03), mat("ply", (0.18, 0.18, 0.2), 0.5), bev=0.004)
    # road strip (dark, with a white centre line)
    rv = []
    for x in np.linspace(-0.6, 0.6, 80):
        z = 0.09 - 0.03 * (x + 0.6) / 1.2 + 0.0012
        rv += [(x, -0.025, z), (x, 0.065, z)]
    rf = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(79)]
    mesh_ob("model_road", np.array(rv), np.array(rf), mat("mroad", (0.06, 0.06, 0.065), 0.6))
    # ball
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02, segments=32, ring_count=16)
    ball = bpy.context.active_object; ball.data.materials.append(mat("ball", (0.9, 0.12, 0.08), 0.25, coat=1.0))
    for p in ball.data.polygons:
        p.use_smooth = True
    M["ball"] = ball
    # spirit level (yellow bar with a vial) + steel ruler beside the model
    _box("level", (0.5, 0.05, 0.05), (0.1, -0.52, 0.025), mat("lvl", (0.95, 0.7, 0.05), 0.4), bev=0.006)
    _box("vial", (0.08, 0.052, 0.02), (0.1, -0.52, 0.051), glass("vialg", (0.5, 0.9, 0.3), 0.05), bev=0.008)
    _box("ruler", (0.9, 0.04, 0.003), (-0.05, 0.52, 0.0015), mat("ruler", (0.75, 0.76, 0.78), 0.25, 1.0), bev=0.0)
    # lights: soft key + rim
    for loc, en, sz in (((-1.6, -1.8, 2.2), 420.0, 2.0), ((1.8, 1.5, 1.6), 160.0, 1.5), ((0.0, 2.5, 2.5), 120.0, 3.0)):
        a = bpy.data.lights.new("area", "AREA"); a.energy = en; a.size = sz
        ao = bpy.data.objects.new("area", a); link(ao); ao.location = loc
        ao.rotation_euler = (Vector((0, 0, 0.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def anim(t):
        p = G.lab_ball(t)
        ball.location = p
        ball.rotation_euler = (0, (p[0] + 0.5) / 0.02, 0)
    ANIM.append(anim)


# ── shots ───────────────────────────────────────────────────────────────
def build_valley():
    sky_world()
    build_terrain()
    build_road()
    build_car()


def build_hook():
    build_valley()
    ANIM.append(lambda t: pose_car("mh_hook", t))


def build_myth():
    build_valley(); build_magnet()          # the jet is drawn as a 2D overlay (story.py) so it is always in frame
    ANIM.append(lambda t: pose_car("mh_myth", t))


def build_reveal():
    build_valley(); build_laser()
    ANIM.append(lambda t: pose_car("mh_reveal", t))


def build_horizon():
    build_valley()
    ANIM.append(lambda t: pose_car("mh_horizon", t))


BUILD = {"mh_hook": build_hook, "mh_myth": build_myth, "mh_reveal": build_reveal, "mh_horizon": build_horizon,
         "mh_lab": build_lab}


def camera(clip_end=30000.0):
    c = bpy.data.cameras.new("cam"); c.lens_unit = "FOV"; c.sensor_fit = "HORIZONTAL"
    c.angle = math.radians(G.fov(SHOT, TALL)); c.clip_start = 0.01 if SHOT == "mh_lab" else 0.1; c.clip_end = clip_end
    ob = bpy.data.objects.new("cam", c); link(ob); bpy.context.scene.camera = ob
    return ob


def set_cam(cam, t):
    pos, tgt = G.cam_at(SHOT, t, TALL)
    cam.location = Vector(pos)
    f = Vector(tgt) - Vector(pos)
    cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = f.to_track_quat("-Z", "Y")


def render():
    sc = reset()
    T = time.time()
    BUILD[SHOT]()
    print("built", round(time.time() - T, 1), flush=True)
    cam = camera()
    n = G.FRAMES[SHOT]
    od = os.path.join(OUT, SHOT); os.makedirs(od, exist_ok=True)
    if STILL is not None:
        frames = [("still", float(STILL))]
    else:
        a, b = (F0 or 1), (F1 or n)
        frames = [(f"{f:04d}", (f - 1) / G.FPS) for f in range(a, b + 1)]
    for name, t in frames:
        set_cam(cam, t)
        for fn in ANIM:
            fn(t)
        sc.render.filepath = os.path.join(od, f"{name}.png")
        if name != "still" and os.path.exists(sc.render.filepath):
            continue
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("frame", name, round(time.time() - t1, 1), flush=True)


if __name__ == "__main__":
    render()
