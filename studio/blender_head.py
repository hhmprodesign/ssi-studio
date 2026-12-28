"""Realistic 3D head for "face scan" shots (Blender Human Base Meshes, CC0), as a turntable with separate light groups.
python blender_head.py HEAD.blend OUT_DIR --k 0/20 [--pct 100] [--spp 48] [--only 0,45]
Frames: a000…a354 every 3° (0 = facing the camera), then f-200…f+200 in 0.5° steps (tenths of a degree). One EXR → four 8-bit PNGs: key, rim, red, blue + wire (RGBA)."""
import argparse, math, os, sys
import bpy
import numpy as np
from mathutils import Vector
ap = argparse.ArgumentParser(); ap.add_argument("blend"); ap.add_argument("out"); ap.add_argument("--k", default="0/1"); ap.add_argument("--pct", type=int, default=100); ap.add_argument("--spp", type=int, default=48); ap.add_argument("--only"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
ANG = [("a%03d" % d, float(d)) for d in range(0, 360, 3)] + [("f%+04d" % d, d / 10) for d in range(-200, 201, 5)]
if a.only: ANG = [(n, d) for n, d in ANG if n in a.only.split(",")]
i, n = map(int, a.k.split("/")); ANG = ANG[i::n]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
P = "GEO-head_animation_realistic"; names = [P] + [P + s for s in (".sclera.R", ".sclera.L", ".iris.R", ".iris.L")]
with bpy.data.libraries.load(a.blend) as (src, dst): dst.objects = names
head, *eyes = dst.objects
for o in dst.objects:
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
bpy.context.view_layer.update(); root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
co = [head.matrix_world @ Vector(c) for c in head.bound_box]; lo = Vector(map(min, zip(*co))); hi = Vector(map(max, zip(*co))); size = hi.z - lo.z; mid = (lo + hi) / 2; print("size", size, lo, hi)
for o in dst.objects:
    if o.parent is None or o.parent not in list(dst.objects):
        m = o.matrix_world.copy(); o.parent = root; o.matrix_parent_inverse.identity(); m.translation -= Vector((mid.x, mid.y, lo.z)); o.matrix_basis = m
S = 1.0 / size; root.scale = (S,) * 3                              # the bust is 1 unit high


def mat(name, col, rough, sss=0, emit=None, bump=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    if emit: b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit; b.inputs["Specular IOR Level"].default_value = 0; return m
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.020, .010, .006); b.inputs["Subsurface Scale"].default_value = 1
    if bump:
        t = nt.nodes.new("ShaderNodeTexCoord"); z = nt.nodes.new("ShaderNodeTexVoronoi"); z.inputs["Scale"].default_value = 900 * S; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .0015; nt.links.new(t.outputs["Object"], z.inputs["Vector"]); nt.links.new(z.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def setm(o, m):
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0; p.use_smooth = True


for o in dst.objects:
    for md in list(o.modifiers): o.modifiers.remove(md)
wire = head.copy(); wire.data = head.data.copy(); sc.collection.objects.link(wire)
setm(head, mat("skin", (.30, .35, .42), .40, .12, bump=.03)); sd = head.modifiers.new("s", "SUBSURF"); sd.levels = sd.render_levels = 2
for o in eyes: setm(o, mat("e" + o.name, (.62, .60, .57) if "sclera" in o.name else (.035, .022, .015), .08)); e = o.modifiers.new("s", "SUBSURF"); e.levels = e.render_levels = 1
setm(wire, mat("wire", (.10, .75, 1.0), 1, emit=1.0)); e = wire.modifiers.new("s", "SUBSURF"); e.levels = e.render_levels = 0; dsp = wire.modifiers.new("d", "DISPLACE"); dsp.strength = .004 / S; dsp.mid_level = 0; w = wire.modifiers.new("w", "WIREFRAME"); w.thickness = .0016 / S; w.use_even_offset = False
wire.visible_shadow = False; wire.visible_diffuse = False; wire.visible_glossy = False
vl = sc.view_layers[0]
for g in ("key", "rim", "red", "blue", "wire"): vl.lightgroups.add(name=g)
wire.lightgroup = "wire"


def area(name, loc, tgt, size_, power, col, grp, sy=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = power; l.color = col; l.size = size_; l.shape = "RECTANGLE" if sy else "SQUARE"
    if sy: l.size_y = sy
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); o.lightgroup = grp; return o


c = (0, 0, .62)
area("key", (-.9, -1.7, 1.9), c, .9, 26, (.80, .92, 1), "key"); area("fill", (1.4, -1.6, .5), c, 1.6, 5, (.7, .85, 1), "key")
area("rimL", (-1.3, 1.1, 1.1), c, .35, 30, (.55, .85, 1), "rim", 1.6); area("rimR", (1.3, 1.1, 1.1), c, .35, 30, (.55, .85, 1), "rim", 1.6)
area("red", (-1.7, -.5, .8), c, .7, 42, (1, .03, .02), "red", 1.2); area("blue", (1.7, -.5, .8), c, .7, 60, (.02, .10, 1), "blue", 1.2)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); cam.data.lens = 85; cam.location = (0, -3.6, .70); cam.rotation_euler = (Vector((0, 0, .56)) - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.camera = cam
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = a.spp; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = False; cy.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1080, 1350; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 31; sc.render.resolution_percentage = a.pct; sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"; f = sc.render.image_settings
try: f.media_type = "MULTI_LAYER_IMAGE"
except Exception: pass
f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"
if __name__ == "__main__":
    import cv2, OpenEXR
    for name, d in ANG:
        if os.path.exists(f"{a.out}/{name}_wire.png"): continue
        root.rotation_euler = (0, 0, math.radians(d))
        # wire: its own quick render, hidden behind the solid head
        for o in [head, *eyes]: o.is_holdout = True
        wire.hide_render = False; cy.samples = 12; sc.render.filepath = f"{a.out}/{name}.exr"; bpy.ops.render.render(write_still=True)
        with OpenEXR.File(f"{a.out}/{name}.exr", separate_channels=True) as e: wr = next(v.pixels for q in e.parts for k, v in q.channels.items() if ((q.name() or "") + k).endswith("Combined_wire.G")).astype(np.float32)
        for o in [head, *eyes]: o.is_holdout = False
        wire.hide_render = True; cy.samples = a.spp; p = f"{a.out}/{name}.exr"; sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        with OpenEXR.File(p, separate_channels=True) as e:
            ch = {(q.name() or '') + '.' + k: v.pixels for q in e.parts for k, v in q.channels.items()}
        os.remove(p); a.only and print(sorted(ch)); al = next(v for k, v in ch.items() if k.endswith("Combined.A"))
        for g in ("key", "rim", "red", "blue"):
            rgb = np.stack([next(v for k, v in ch.items() if k.endswith(f"Combined_{g}.{x}")) for x in "BGR"], 2).astype(np.float32)
            rgb = cv2.bilateralFilter(rgb, 5, .06, 2); o = (np.clip(rgb, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)
            cv2.imwrite(f"{a.out}/{name}_{g}.png", o)
        cv2.imwrite(f"{a.out}/{name}_wire.png", (np.dstack([np.clip(wr, 0, 1), np.clip(al, 0, 1), al * 0]) * 255).astype(np.uint8))          # B = wire, G = alpha
        print(name, flush=True)
