"""Realistic kit for Blender/Cycles studio shots (5 Dec 2026): free CC0 Poly Haven assets — HDRI sky, scanned PBR
textures (ground, gravel, wood, brick, bark) and scanned plants/rocks (grass, ferns, fir trees, mossy rocks).

Assets download on first use into studio/.cache/polyhaven (GitHub runners can reach Poly Haven; the chat workspace
can't, so set STUDIO_PH to a local copy there). Everything here is reusable by any episode's blender script:
    import realkit as RK
    RK.hdri_world(); m = RK.pbr("ground", "aerial_grass_rock", 0.12)
    firs = RK.import_set("fir_sapling_medium"); RK.instancer(firs, pts, rnd, 1.4, 2.4, "firs")"""
import os, json, math, urllib.request
import bpy

STUDIO = os.path.dirname(os.path.abspath(__file__))
PH = os.environ.get("STUDIO_PH") or os.path.join(STUDIO, ".cache", "polyhaven")
HDRI = "kloofendal_48d_partly_cloudy_puresky"
TEXTURES = ["bicolour_gravel", "forest_ground_04", "aerial_grass_rock", "rocky_terrain", "castle_brick_01",
            "oak_wood_planks", "bark_willow"]
MODELS = ["fir_sapling_medium", "grass_medium_01", "fern_02", "rock_moss_set_01"]
_UA = {"User-Agent": "SmartStudyIndia-studio/1.0"}


def _get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=_UA), timeout=180) as r:
        return r.read()


def ensure(kind, name):
    """download one Poly Haven asset (1k textures/models, 2k HDRI) if it isn't cached yet; returns its folder"""
    d = os.path.join(PH, kind, name)
    if os.path.isdir(d) and os.listdir(d):
        return d
    os.makedirs(d, exist_ok=True)
    f = json.loads(_get(f"https://api.polyhaven.com/files/{name}"))
    if kind == "hdris":
        open(os.path.join(d, name + ".hdr"), "wb").write(_get(f["hdri"]["2k"]["hdr"]["url"]))
    elif kind == "textures":
        for key in ("Diffuse", "nor_gl", "Rough"):
            e = f[key]["1k"]; e = e.get("jpg") or e.get("png")
            open(os.path.join(d, key + ".jpg"), "wb").write(_get(e["url"]))
    else:
        g = f["gltf"]["1k"]["gltf"]
        open(os.path.join(d, name + ".gltf"), "wb").write(_get(g["url"]))
        for rel, inc in g.get("include", {}).items():
            p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(_get(inc["url"]))
    print("polyhaven:", kind, name, flush=True)
    return d


def _haze(N, L, col, haze_col=(0.42, 0.55, 0.72), d0=120, d1=1500):
    cd = N.new("ShaderNodeCameraData")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = d0; mr.inputs["From Max"].default_value = d1
    L.new(cd.outputs["View Distance"], mr.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(mr.outputs["Result"], mx.inputs["Factor"]); L.new(col, mx.inputs["A"])
    mx.inputs["B"].default_value = (*haze_col, 1)
    return mx.outputs["Result"]


def pbr(name, tex, scale=1.0, proj="top", tint=None, bump=1.0, haze=(120, 1500), vary=0.0):
    """scanned texture set (Diffuse / nor_gl / Rough) mapped by object coords. proj: top (flat ground) or box.
    vary > 0 breaks up tiling with a large-scale noise brightness/hue variation."""
    d = ensure("textures", tex)
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    ts = []
    for f, colour in (("Diffuse.jpg", True), ("Rough.jpg", False), ("nor_gl.jpg", False)):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(d, f), check_existing=True)
        if not colour:
            t.image.colorspace_settings.name = "Non-Color"
        if proj == "box":
            t.projection = "BOX"; t.projection_blend = 0.25
        L.new(mp.outputs["Vector"], t.inputs["Vector"]); ts.append(t)
    col = ts[0].outputs["Color"]
    if tint:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
        L.new(col, mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1); col = mx.outputs["Result"]
    if vary:
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.02; nz.inputs["Detail"].default_value = 3
        L.new(tc.outputs["Object"], nz.inputs["Vector"])
        mv = N.new("ShaderNodeMix"); mv.data_type = "RGBA"; mv.blend_type = "OVERLAY"; mv.inputs["Factor"].default_value = vary
        L.new(col, mv.inputs["A"]); L.new(nz.outputs["Color"], mv.inputs["B"]); col = mv.outputs["Result"]
    if haze:
        col = _haze(N, L, col, d0=haze[0], d1=haze[1])
    L.new(col, b.inputs["Base Color"])
    L.new(ts[1].outputs["Color"], b.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
    L.new(ts[2].outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def hdri_world(strength=1.0, rot=0.0, sun_dir=(0.5, -0.45, 0.5), sun_energy=3.5):
    """real sky (HDRI) + a matching sun lamp for crisp shadows"""
    d = ensure("hdris", HDRI)
    w = bpy.data.worlds.new("hdri"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(d, HDRI + ".hdr"))
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = rot
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    L.new(env.outputs["Color"], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = strength
    from mathutils import Vector
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = sun_energy; sun.angle = math.radians(1.5); sun.color = (1, 0.94, 0.84)
    so = bpy.data.objects.new("sun", sun); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (-Vector(sun_dir).normalized()).to_track_quat("-Z", "Y").to_euler()
    return so


def import_set(name):
    """import a Poly Haven glTF into a hidden source collection; returns its LOD0 mesh objects"""
    import addon_utils
    addon_utils.enable("io_scene_gltf2")
    d = ensure("models", name)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(d, name + ".gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new("src_" + name)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        o.location = (0, 0, 0)
    return [o for o in new if o.type == "MESH" and ("LOD" not in o.name or o.name.endswith("LOD0"))]


def instancer(srcs, pts, rnd, smin=0.8, smax=1.3, name="inst"):
    """linked duplicates (shared mesh data → cheap in Cycles) at points [(x, y, z)]"""
    col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col)
    for (x, y, z) in pts:
        s = rnd.choice(srcs)
        o = bpy.data.objects.new(s.name + "_i", s.data)
        o.location = (x, y, z); o.rotation_euler = (0, 0, rnd.uniform(0, 6.283))
        k = rnd.uniform(smin, smax); o.scale = (k, k, k)
        col.objects.link(o)
    return col


def bevel(obs, w=0.02):
    """soft bevelled edges on hard-surface models (catch the light like real metal)"""
    for o in obs:
        md = o.modifiers.new("bev", "BEVEL"); md.width = w; md.segments = 2; md.limit_method = "ANGLE"
        try:
            md.harden_normals = True
        except Exception:
            pass
