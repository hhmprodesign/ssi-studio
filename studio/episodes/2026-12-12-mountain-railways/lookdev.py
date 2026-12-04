"""Look-development stills for the Mountain Railways remake: real CC0 Poly Haven textures (gravel ballast, oak sleepers,
forest ground), photo-scanned plants (grass, ferns, shrubs, fir trees, mossy rocks), an HDRI sky, a more detailed
toy steam engine with bevelled edges, and camera depth of field.
    python lookdev.py LOOK --aspect 9:16 --pct 50 --samples 64 --ph /path/to/polyhaven
LOOK: close (track-level hero, like the reference) · aerial (the loop from above)"""
import sys, os, math, random
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, "blender_rail.py")).read().replace('if __name__ == "__main__":\n    render()', "")
exec(compile(_src, "blender_rail.py", "exec"))
import bpy, addon_utils
from mathutils import Vector, Matrix

PH = _arg("--ph", os.path.join(HERE, "..", "..", "polyhaven"))
LOOK = SHOT if SHOT in ("close", "aerial") else "close"


def tex_node(N, path, colour=True):
    t = N.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path, check_existing=True)
    if not colour:
        t.image.colorspace_settings.name = "Non-Color"
    return t


def pbr(name, tex, scale=1.0, proj="top", tint=None, bump=1.0):
    """Poly Haven texture set (Diffuse / nor_gl / Rough) mapped by object coordinates (top or box projection)"""
    d = os.path.join(PH, "textures", tex)
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    ts = []
    for f, col in (("Diffuse.jpg", True), ("Rough.jpg", False), ("nor_gl.jpg", False)):
        t = tex_node(N, os.path.join(d, f), col)
        if proj == "box":
            t.projection = "BOX"; t.projection_blend = 0.25
        L.new(mp.outputs["Vector"], t.inputs["Vector"]); ts.append(t)
    col = ts[0].outputs["Color"]
    if tint:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
        L.new(col, mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1); col = mx.outputs["Result"]
    col = haze(N, L, col, HAZE, 120, 1500)
    L.new(col, b.inputs["Base Color"])
    L.new(ts[1].outputs["Color"], b.inputs["Roughness"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = bump
    L.new(ts[2].outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def hdri_world(strength=1.0, rot=0.0):
    w = bpy.data.worlds.new("hdri"); bpy.context.scene.world = w; w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    env = N.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(PH, "hdris", "kloofendal_48d_partly_cloudy_puresky",
                                                  "kloofendal_48d_partly_cloudy_puresky.hdr"))
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = rot
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    L.new(env.outputs["Color"], N["Background"].inputs["Color"]); N["Background"].inputs["Strength"].default_value = strength


def import_set(name, prefix=None):
    """import a Poly Haven glTF into its own hidden collection; returns the mesh objects (LOD0 only)"""
    addon_utils.enable("io_scene_gltf2")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PH, "models", name, name + ".gltf"))
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH" and ("LOD" not in o.name or o.name.endswith("LOD0"))]
    col = bpy.data.collections.new("src_" + name)
    for o in [o for o in bpy.data.objects if o not in before]:
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
        o.location = (0, 0, 0)
        o.hide_render = False
    if prefix:
        new = [o for o in new if prefix in o.name]
    return new


def instancer(srcs, pts, rnd, smin=0.8, smax=1.3, name="inst"):
    """linked duplicates (shared mesh data) at points [(x, y, z)]"""
    col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col)
    for (x, y, z) in pts:
        s = rnd.choice(srcs)
        o = bpy.data.objects.new(s.name + "_i", s.data)
        o.location = (x, y, z); o.rotation_euler = (0, 0, rnd.uniform(0, 6.283))
        k = rnd.uniform(smin, smax); o.scale = (k, k, k)
        col.objects.link(o)


def bevel_all(obs, w=0.025):
    for o in obs:
        md = o.modifiers.new("bev", "BEVEL"); md.width = w; md.segments = 2; md.limit_method = "ANGLE"
        try:
            md.harden_normals = True
        except Exception:
            pass


def hero_loco(paint):
    """the saddle-tank engine from blender_rail + extra detail (handrails, sand dome, pipes, smokebox door, lamp)"""
    loco = steam_loco("loco", paint)
    mb = MB(); z0 = 0.29
    for sy in (-1, 1):
        mb.cyl((0.55, sy * 0.80, z0 + 1.75), 0.022, 2.1, "x", 0, 8)          # handrails along the tank
        mb.cyl((-0.85, sy * 0.80, z0 + 1.45), 0.02, 0.9, "z", 0, 8)
        mb.cyl((1.25, sy * 0.62, z0 + 0.95), 0.05, 1.6, "x", 1, 10)          # steam pipes
        mb.box((-1.55, sy * 0.8, z0 + 0.95), (0.6, 0.12, 0.25), 2)          # cab steps
    mb.cyl((0.0, 0, z0 + 1.98), 0.16, 0.25, "z", 1, 16)                       # sand dome
    mb.cyl((0.0, 0, z0 + 2.12), 0.12, 0.06, "z", 1, 16)
    mb.cyl((2.10, 0, z0 + 1.35), 0.42, 0.06, "x", 0, 32)                      # smokebox door ring
    mb.cyl((2.14, 0, z0 + 1.35), 0.06, 0.08, "x", 1, 12)
    mb.cyl((1.75, 0, z0 + 2.62), 0.26, 0.06, "z", 1, 16)                      # chimney cap rim
    mb.cyl((-0.3, 0, z0 + 2.05), 0.05, 0.35, "z", 1, 8)                       # whistle
    blk = mat("det_blk", (0.02, 0.02, 0.022), 0.4, 0.8)
    brass = mat("det_brass", (0.85, 0.6, 0.25), 0.22, 1.0)
    red = mat("det_red", (0.55, 0.04, 0.02), 0.35, coat=0.4)
    det = mb.obj("loco_det", (blk, brass, red))
    det.parent = loco
    return loco, det


def build_close():
    """track-level hero: the engine comes round a curve towards the camera on real gravel + oak sleepers"""
    hdri_world(0.9, 1.2)
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 4.0; sun.angle = math.radians(1.2); sun.color = (1, 0.93, 0.82)
    so = bpy.data.objects.new("sun", sun); link(so); so.rotation_euler = Vector((-0.5, 0.45, -0.5)).to_track_quat("-Z", "Y").to_euler()
    pts = []
    for a in np.linspace(math.radians(-70), math.radians(40), 120):
        R = 34.0
        pts.append((R * math.sin(a), R - R * math.cos(a), 0.035 * R * a))
    path = Path(pts)
    s_head = path.L * 0.52
    hp, ht = path.at(s_head); fr = frame_of(ht)
    cam_pos = hp + fr @ Vector((4.6, 2.2, 0.55))
    cam_tgt = hp + fr @ Vector((-1.5, 0.0, 1.5))
    rail = mat("rail", (0.42, 0.40, 0.38), 0.28, 1.0)
    sleeper = pbr("sleeper", "oak_wood_planks", 1.6, "box", (0.32, 0.26, 0.2))
    ballast = pbr("ballast", "bicolour_gravel", 0.7, "top", (1.35, 1.3, 1.2), 2.5)
    track(path, 0.61, (rail, sleeper, ballast), "track", 0.5)
    hfn = carve(lambda X, Y: 0.035 * 34 * np.arctan2(X, 34 - Y + 1e-6) + 0.8 * fbm(X, Y, 4, 0.06, 2) + 0.012 * (Y - 10) ** 2 * 0.2,
                [path], 1.6, 7, 0.32)
    ground = pbr("ground", "aerial_grass_rock", 0.25, "top", (0.85, 1.0, 0.8))
    heightfield("ground", -60, 60, -40, 90, 0.5, hfn, ground)
    rnd = random.Random(4)
    pp = path.P[::3]

    def near(x, y, d):
        return np.min((pp[:, 0] - x) ** 2 + (pp[:, 1] - y) ** 2) < d * d or (x - cam_pos.x) ** 2 + (y - cam_pos.y) ** 2 < 16

    def pts_for(n, area, ok):
        out = []
        x0, x1, y0, y1 = area
        while len(out) < n:
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            if ok(x, y):
                out.append((x, y, float(hfn(np.array([[x]]), np.array([[y]]))[0, 0]) - 0.03))
        return out
    grass = import_set("grass_medium_01")
    ferns = import_set("fern_02")
    shrubs = import_set("shrub_01")
    firs = import_set("fir_sapling_medium")
    rocks = import_set("rock_moss_set_01")
    instancer(grass, pts_for(16000, (-25, 25, -15, 35), lambda x, y: not near(x, y, 1.6)), rnd, 1.6, 3.2, "grass")
    instancer(ferns, pts_for(500, (-30, 30, -15, 45), lambda x, y: not near(x, y, 2.2)), rnd, 1.0, 1.8, "ferns")
    instancer(shrubs, pts_for(90, (-40, 40, -10, 60), lambda x, y: not near(x, y, 3.5)), rnd, 0.8, 1.5, "shrubs")
    instancer(rocks, pts_for(14, (-30, 30, -5, 40), lambda x, y: not near(x, y, 3.0)), rnd, 0.35, 0.7, "rocks")
    instancer(firs, pts_for(260, (-70, 70, 5, 90), lambda x, y: not near(x, y, 6)), rnd, 1.6, 2.8, "firs")
    # distant Himalaya (procedural, hazy)
    def mtn(X, Y):
        q = np.clip((Y - 400) / 300, 0, 1)
        ridge = np.abs(np.sin(X * 0.004 + 1) * np.cos(X * 0.0023)) + 0.4 * np.abs(np.sin(X * 0.011 + 2))
        return q * (300 + 600 * ridge * (0.6 + 0.4 * fbm(X, Y, 5, 0.006, 2))) - 60
    snow = noise_mat("mtn", [(0.3, (0.09, 0.08, 0.08)), (0.7, (0.16, 0.15, 0.15))], 0.01, 0.8, hz=(300, 3500),
                     snow=(380, 120), rock_slope=0.5)
    heightfield("range", -3000, 3000, 350, 1800, 20, mtn, snow)
    paint = mat("dhr_blue", DHR_BLUE, 0.28, coat=0.8)
    loco, det = hero_loco(paint)
    cream = mat("cream", (0.75, 0.66, 0.48), 0.4)
    cs = [coach(f"c{k}", mat(f"cb{k}", DHR_BLUE, 0.3, coat=0.6), cream, L=5.6, W=1.7, H=1.85) for k in range(2)]
    bevel_all([loco] + cs, 0.02)
    tr = Train([loco] + cs, [4.6, 5.6, 5.6], 0.45)
    tr.place(path, s_head)
    steam = Steam(18, 2.6, 0.15, 0.35, 3.6, 2.2, 3.5)
    def chim(t):
        p, _ = path.at(s_head - 3.0 * (1.0 - t) - 2.3 + 1.75)
        return p + Vector((0, 0, 3.15))
    steam.update(1.0, lambda tb: chim(tb), Vector((0.3, -0.4, 0.0)))
    return cam_pos, cam_tgt


def render_look():
    sc = reset()
    sc.cycles.samples = SAMPLES
    pos, tgt = build_close()
    cam = camera(26 if WIDE else 22)
    look(cam, pos, tgt)
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
    cam.data.dof.focus_distance = (Vector(pos) - Vector(tgt)).length
    sc.view_settings.exposure = -0.6
    os.makedirs(OUT, exist_ok=True)
    sc.render.filepath = os.path.join(OUT, f"look_{LOOK}_{ASPECT.replace(':', 'x')}.png")
    bpy.ops.render.render(write_still=True)
    print("saved", sc.render.filepath)


render_look()
