"""Ground scenes for blender_shield.py (run inside its namespace): launcher, radar, command room, weapons by the sea, target drones, hospital + station. All machines are generic: no logos, no people."""
Rn = random.Random(8); DEG = math.radians


def camo(name, a=(.10, .115, .055), b=(.17, .135, .075), c=(.045, .055, .030), sc=.55):
    m = K.mat(name, a, .58, .15, bump=.02, bscale=30); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; t = N.new("ShaderNodeTexCoord"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = 1.5; L.new(t.outputs["Object"], n.inputs["Vector"]); r_ = N.new("ShaderNodeValToRGB"); E = r_.color_ramp.elements; r_.color_ramp.interpolation = "CONSTANT"; E[0].color = (*c, 1); E[1].position = .56; E[1].color = (*b, 1); e = E.new(.43); e.color = (*a, 1); L.new(n.outputs[0], r_.inputs[0])
    d = N.new("ShaderNodeTexNoise"); d.inputs["Scale"].default_value = 2.2; d.inputs["Detail"].default_value = 9; d.inputs["Roughness"].default_value = .7; L.new(t.outputs["Object"], d.inputs["Vector"]); x = node(N, "ShaderNodeMix", data_type="RGBA"); L.new(rng(N, L, d.outputs[0], .46, .72, 0, .55), x.inputs[0]); L.new(r_.outputs[0], x.inputs[6]); x.inputs[7].default_value = (.20, .165, .11, 1); L.new(x.outputs[2], P.inputs["Base Color"]); return m


PAINT = camo("camo"); DARK = K.mat("dark", (.018, .019, .020), .55, bump=.02, bscale=60); STEEL = K.mat("steel", (.42, .43, .44), .32, 1.0); TYRE = K.mat("tyre", (.016, .016, .017), .85, bump=.25, bscale=26); GLASS = K.mat("gl", (.012, .016, .020), .06, coat=1.0); LAMPW = K.mat("lw", (0, 0, 0), emit=(1, .86, .62), power=18); LAMPR = K.mat("lr", (0, 0, 0), emit=(1, .04, .02), power=8); LAMPG = K.mat("lg", (0, 0, 0), emit=(.05, 1, .25), power=9); PALE = K.mat("pale", (.40, .41, .38), .5)


def wheel(x, y, root, R=.62):
    o = K.lathe([(.0001, -.10), (.20, -.10), (.24, -.16), (.36, -.16), (.38, -.20), (R - .06, -.21), (R, -.15), (R, .15), (R - .06, .21), (.38, .20), (.36, .05), (.0001, .02)], TYRE, 56, root, (x, y, R), (DEG(90 if y > 0 else -90), 0, 0)); K.lathe([(.0001, -.17), (.11, -.17), (.13, -.13), (.33, -.11), (.34, -.19)], PALE, 40, root, (x, y, R), (DEG(90 if y > 0 else -90), 0, 0))
    for i in range(8): a = i * math.pi / 4; K.box((.05, .05, .05), (x + .24 * math.cos(a), y + math.copysign(.155, y), R + .24 * math.sin(a)), STEEL, .012, parent=root)


def truck(loc=(0, 0, 0), rot=0, L_=11.4):
    """heavy 8x8 carrier, front = +x"""
    R = K.empty(); R.location = loc; R.rotation_euler[2] = rot; h = L_ / 2
    for x in (-h + 1.5, -h + 2.95, h - 3.4, h - 1.75):
        for y in (-1.12, 1.12): wheel(x, y, R)
    K.box((L_ - .3, 1.0, .34), (0, 0, 1.02), DARK, .03, parent=R); K.box((L_ - 2.9, 2.62, .16), (-1.25, 0, 1.40), PAINT, .03, parent=R)
    for y in (-1.22, 1.22): K.box((1.9, .36, .62), (.15, y, .92), PAINT, .05, parent=R); K.box((1.1, .34, .50), (-1.6, y, .95), DARK, .05, parent=R)
    cab = []                                                              # cab with a sloping front
    for y in (-1.28, 1.28): cab.append([(h - 2.45, y, .95), (h - .12, y, .95), (h, y, 1.35), (h - .12, y, 1.95), (h - .48, y, 2.92), (h - .75, y, 3.02), (h - 2.45, y, 3.02)])
    V = cab[0] + cab[1]; n = 7; F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; me = bpy.data.meshes.new("cab"); me.from_pydata(V, [], F); K.add("cab", me, PAINT, R, True, .07)
    K.box((.05, 1.06, .74), (h - .285, -.56, 2.43), GLASS, .02, (0, DEG(-20), 0), R); K.box((.05, 1.06, .74), (h - .285, .56, 2.43), GLASS, .02, (0, DEG(-20), 0), R)
    for y in (-1.30, 1.30): K.box((.92, .05, .68), (h - 1.25, y, 2.40), GLASS, .02, parent=R); K.box((1.16, .03, 1.75), (h - 1.25, y * .995, 1.98), PAINT, .02, parent=R); K.box((.16, .05, .05), (h - 1.68, y * 1.01, 1.90), DARK, .01, parent=R); K.box((.10, .26, .44), (h - .42, y * 1.16, 2.45), DARK, .03, parent=R); K.box((.5, .3, .05), (h - 1.4, y * .98, .72), DARK, .01, parent=R)
    K.box((.22, 2.5, .34), (h + .02, 0, .95), DARK, .05, parent=R); K.box((.05, 1.5, .40), (h - .01, 0, 1.55), DARK, .02, parent=R)
    for i in range(5): K.box((.03, 1.44, .025), (h + .025, 0, 1.42 + .065 * i), PALE, .005, parent=R)
    for y in (-1.02, 1.02): K.lathe([(.0001, .03), (.12, .03), (.13, 0), (.13, -.06)], LAMPW, 32, R, (h + .04, y, 1.45), (0, DEG(90), 0)); K.box((.05, .18, .10), (-h + .15, y, 1.22), LAMPR, .02, parent=R)
    for x in (-h + .55, h - 2.75):                                         # support legs
        for y in (-1.5, 1.5): K.lathe([(.07, 0), (.07, 1.2), (.11, 1.2), (.11, 1.5)], STEEL, 24, R, (x, y, 0)); K.lathe([(.0001, .06), (.26, .06), (.30, 0), (.0001, 0)], DARK, 32, R, (x, y, 0)); K.box((.16, .5, .16), (x, y * .88, 1.25), DARK, .02, parent=R)
    return R


def canister(par, x, y, z, w, L_, open_=False):
    K.box((L_, w, w), (x + L_ / 2, y, z), PAINT, .05, parent=par)
    for i in range(7): K.box((.07, w + .05, w + .05), (x + .25 + (L_ - .5) * i / 6, y, z), PAINT, .02, parent=par)
    K.box((.06, w - .12, w - .12), (x + L_ + .01, y, z), DARK if open_ else PALE, .02, parent=par); K.lathe([(w * .36, 0), (w * .36, .05), (w * .30, .05)], DARK, 48, par, (x + L_ + .03, y, z), (0, DEG(90), 0))


def launcher(loc=(0, 0, 0), rot=0, el=62, nx=3, nz=2, w=.72, L_=6.6, lift=None):
    R = truck(loc, rot); pv = K.empty(R); pv.location = (-4.75, 0, 1.85); pv.rotation_euler = (0, DEG(-el), 0)
    K.box((L_ * .86, nx * w + .25, .20), (L_ * .46, 0, -.02), DARK, .03, parent=pv)
    for i in range(nx):
        for j in range(nz): canister(pv, 0, (i - (nx - 1) / 2) * (w + .07), .48 + j * (w + .08), w, L_, i == nx - 1 and j == nz - 1)
    K.box((.5, 2.3, .55), (-4.75, 0, 1.68), DARK, .05, parent=R)
    for y in (-.95, .95): a = Vector((-1.9, y, 1.5)); b = Vector((-4.75 + 2.9 * math.cos(DEG(el)), y, 1.85 + 2.9 * math.sin(DEG(el)))); K.tube([a, a.lerp(b, .5), a.lerp(b, .56)], .11, DARK, R); K.tube([a.lerp(b, .5), b.lerp(a, .2), b], .065, STEEL, R)
    return R, pv


def misl(s=.30):
    return body(s)


def ground(col=((.045, .040, .032), (.085, .072, .052)), night=True, E=700):
    n = 260; x = np.sign(np.linspace(-1, 1, n)) * np.abs(np.linspace(-1, 1, n)) ** 2.6 * E; X, Y = np.meshgrid(x, x); r_ = np.hypot(X, Y); rg = np.random.default_rng(2); Z = np.zeros_like(X)
    for c_, a_ in ((9, 1.2), (21, .5), (60, .16)): g = cv2.resize(rg.random((c_, c_)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC); Z += a_ * cv2.remap(g, ((X / E + 1) * 511).astype(np.float32), ((Y / E + 1) * 511).astype(np.float32), cv2.INTER_LINEAR)
    Z = (Z - 1.0) * np.clip((r_ - 18) / 70, 0, 1) * 4 * (A.shot != "hosp") - .02 * (A.shot == "hosp"); V = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(n * n).reshape(n, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new("gr"); me.from_pydata(V.tolist(), [], F.tolist()); m = K.mat("soil", col[0], .95); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; g = N.new("ShaderNodeNewGeometry"); a = N.new("ShaderNodeTexNoise"); a.inputs["Scale"].default_value = .55; a.inputs["Detail"].default_value = 10; a.inputs["Roughness"].default_value = .72; L.new(g.outputs["Position"], a.inputs["Vector"]); q = N.new("ShaderNodeValToRGB"); q.color_ramp.elements[0].position = .36; q.color_ramp.elements[1].position = .66; q.color_ramp.elements[0].color = (*col[0], 1); q.color_ramp.elements[1].color = (*col[1], 1); L.new(a.outputs[0], q.inputs[0]); L.new(q.outputs[0], P.inputs["Base Color"]); b = N.new("ShaderNodeTexNoise"); b.inputs["Scale"].default_value = 7; b.inputs["Detail"].default_value = 8; b.inputs["Roughness"].default_value = .7; L.new(g.outputs["Position"], b.inputs["Vector"]); bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = .10; bp.inputs["Strength"].default_value = .7; L.new(b.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], P.inputs["Normal"]); K.add("gr", me, fog(m))


def bushes(n, rmin, rmax, size, col, arc=None, seed=1):
    """leafy clumps made of thousands of little leaves"""
    rd = random.Random(seed); rg = np.random.default_rng(seed); m = K.mat("leafy", col, .7); m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0; fog(m); B = []
    for k in range(4):
        c = rg.normal(size=(2600, 3)); c /= np.linalg.norm(c, axis=1)[:, None]; lob = rg.normal(size=(9, 3)) * (.55, .55, .32); c = lob[rg.integers(0, 9, 2600)] + c * rg.uniform(.28, .52, (2600, 1)); c[:, 2] = np.abs(c[:, 2] + .30); u = rg.normal(size=(2600, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(u, rg.normal(size=(2600, 3))); v /= np.linalg.norm(v, axis=1)[:, None]; w = .055; V = np.stack([c - u * w, c + v * w * .5, c + u * w, c - v * w * .5], 1).reshape(-1, 3); F = np.arange(len(V)).reshape(-1, 4); me = bpy.data.meshes.new("bu"); me.from_pydata(V.tolist(), [], F.tolist()); me.materials.append(m); B.append(me)
    for i in range(n):
        a = rd.uniform(*(arc or (0, 2 * math.pi))); r_ = rmin + (rmax - rmin) * rd.random() ** .8; o = bpy.data.objects.new("bu", rd.choice(B)); K.col.objects.link(o); q = size * rd.uniform(.6, 1.5); o.location = (r_ * math.cos(a), r_ * math.sin(a), -.1); o.scale = (q * rd.uniform(.9, 1.5), q * rd.uniform(.9, 1.5), q * rd.uniform(.8, 1.4)); o.rotation_euler[2] = rd.uniform(0, 6.3)


def leafy(P, seed=3):
    """street trees: a trunk with limbs and a crown of some nine thousand leaves"""
    rg = np.random.default_rng(seed); rd = random.Random(seed); m = K.mat("leaves", (.045, .095, .026), .6); N, L = m.node_tree.nodes, m.node_tree.links; oi = N.new("ShaderNodeNewGeometry"); q = N.new("ShaderNodeValToRGB"); E = q.color_ramp.elements; E[0].color = (.022, .052, .014, 1); E[1].color = (.090, .150, .040, 1); L.new(oi.outputs["Random Per Island"], q.inputs[0]); L.new(q.outputs[0], N["Principled BSDF"].inputs["Base Color"]); fog(m); tk = fog(K.mat("trunk", (.085, .06, .04), .9, bump=.3, bscale=6)); M = []
    for k in range(3):
        n = 9000; lob = np.vstack([rg.normal(size=(16, 3)) * (1.05, 1.05, .62)]); c = rg.normal(size=(n, 3)); c /= np.linalg.norm(c, axis=1)[:, None]; c = lob[rg.integers(0, 16, n)] + c * rg.uniform(.45, .80, (n, 1)); u = rg.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(u, rg.normal(size=(n, 3))); v /= np.linalg.norm(v, axis=1)[:, None]; w = .085; V = np.stack([c - u * w, c + v * w * .5, c + u * w, c - v * w * .5], 1).reshape(-1, 3); me = bpy.data.meshes.new("lv"); me.from_pydata(V.tolist(), [], np.arange(4 * n).reshape(-1, 4).tolist()); me.materials.append(m); M.append((me, lob))
    for x, y, h in P:
        me, lob = rd.choice(M); o = bpy.data.objects.new("lv", me); K.col.objects.link(o); o.location = (x, y, h); q = rd.uniform(.95, 1.25); o.scale = (q, q, q); K.tube([(x, y, 0), (x + .05, y, h * .5), (x, y, h - .3)], .13, tk)
        for l in lob[:5]: K.tube([(x, y, h * .62), (x + l[0] * .4 * q, y + l[1] * .4 * q, h - .2), (x + l[0] * .8 * q, y + l[1] * .8 * q, h + l[2] * .8 * q)], .055, tk)


def puffs(src, t0, n=7, R=5.0, spread=(1, .3, 0), lit=14.0, dens=.5, seed=2):
    """launch smoke: soft volumes that roll outward, lit orange by the motor at first"""
    rd = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); me0 = bpy.data.meshes.new("pf"); bm.to_mesh(me0); bm.free()
    for i in range(n):
        m = bpy.data.materials.new("pf"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); ge = N.new("ShaderNodeNewGeometry"); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.5; no.inputs["Detail"].default_value = 6; no.inputs["Roughness"].default_value = .6; of = node(N, "ShaderNodeVectorMath", operation="ADD"); of.inputs[1].default_value = (i * 7, 0, 0); L.new(tc.outputs["Object"], of.inputs[0]); L.new(of.outputs[0], no.inputs[0]); ln = node(N, "ShaderNodeVectorMath", operation="LENGTH"); L.new(tc.outputs["Object"], ln.inputs[0]); de = rng(N, L, mth(N, L, "MULTIPLY_ADD", no.outputs[0], 1.2, mth(N, L, "MULTIPLY", ln.outputs["Value"], -.95)), .0, .35)
        k = N.new("ShaderNodeValue"); d0 = t0 + .05 * i; key(k.outputs[0], [(0, 0), (max(0, d0), 0), (d0 + .15, dens), (d0 + 1.5, dens * .45), (d0 + 6, dens * .10)]); e = N.new("ShaderNodeValue"); key(e.outputs[0], [(0, 0), (max(0, d0), 0), (d0 + .08, lit), (d0 + .45, lit * .25), (d0 + 1.1, 0)]); pv = N.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (.82, .80, .78, 1); pv.inputs["Emission Color"].default_value = (1, .42, .12, 1); L.new(mth(N, L, "MULTIPLY", de, k.outputs[0]), pv.inputs["Density"]); L.new(mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", de, de), mth(N, L, "MULTIPLY", e.outputs[0], .1)), pv.inputs["Emission Strength"]); L.new(pv.outputs[0], out.inputs[1]); me = me0.copy(); me.materials.append(m); o = bpy.data.objects.new("pf", me); K.col.objects.link(o); a = rd.uniform(-1.1, 1.1) + (math.pi if i % 3 == 0 else 0); D = Vector((-abs(math.cos(a)) * (1 if i % 3 else -.5), math.sin(a), 0)); F = rd.uniform(.5, 1.25) * R
        for q in range(0, 26): u = q / 25; t = d0 + 6 * u * u; g = 1 - math.exp(-1.3 * (t - d0)); o.location = Vector(src) + D * F * 1.9 * g + Vector((0, 0, .25 * R * g + .35 * (t - d0))); r_ = R * (.10 + .62 * g + .05 * (t - d0)); o.scale = (r_, r_, r_ * .72); o.keyframe_insert("location", frame=t * FPS); o.keyframe_insert("scale", frame=t * FPS)


def fire_missile(R, pv, y, z, L_, t0, s=.30, acc=75.0, flash=2.4e4):
    """leaves the open canister; returns its path so the camera can follow"""
    bpy.context.view_layer.update(); M = pv.matrix_world; d = (M.to_3x3() @ Vector((1, 0, 0))).normalized(); p0 = M @ Vector((L_ * .93, y, z)); ro = body(s); ro.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); pos = lambda t: p0 + d * (acc * .5 * max(0, t - t0) ** 2 + 9 * max(0, t - t0))
    l = bpy.data.lights.new("mf", "POINT"); l.color = (1, .55, .22); l.shadow_soft_size = .8; lo = bpy.data.objects.new("mf", l); K.col.objects.link(lo)
    for f in range(-1, LEN + 2): t = f / FPS; ro.location = pos(t); ro.keyframe_insert("location", frame=f); lo.location = pos(t) - d * (11 * s) - Vector((0, 0, .2)); lo.keyframe_insert("location", frame=f); l.energy = 0 if t < t0 - .04 else flash * (.85 + .15 * math.sin(f * 2.3)) * (1.8 if t < t0 + .25 else 1); l.keyframe_insert("energy", frame=f)
    for o in [o for o in bpy.data.objects if o.parent == ro]:
        fl = any(m and m.name.startswith("flame") for m in o.data.materials)
        for f, h in ((0, True), (int(t0 * FPS), False)): o.hide_render = h if fl else False; o.keyframe_insert("hide_render", frame=f)
    # smoke column behind it
    B = bpy.data.curves.new("tr", "CURVE"); return pos, d


def column(p0, d, pos, t0, r0=.5, lit=3.0, day=False):
    """trail of the climbing missile"""
    L0 = 420; q = K.lathe([(r0, 0), (r0 * 1.3, 12), (r0 * 2.0, 60), (r0 * 4, L0)], None, 24); q.location = p0; q.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); m = bpy.data.materials.new("col"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], z.inputs[0]); hd = N.new("ShaderNodeValue")
    for f in range(0, LEN + 2): hd.outputs[0].default_value = (pos(f / FPS) - Vector(p0)).dot(d); hd.outputs[0].keyframe_insert("default_value", frame=f)
    ag = mth(N, L, "SUBTRACT", hd.outputs[0], z.outputs[2]); no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .8; no.inputs["Detail"].default_value = 6; L.new(tc.outputs["Object"], no.inputs[0]); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; I = mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY", rng(N, L, ag, 3, 9), mth(N, L, "EXPONENT", mth(N, L, "DIVIDE", ag, -38.0 if not day else -110.0))), mth(N, L, "MULTIPLY", rng(N, L, no.outputs[0], .3, .65, .25, 1.0), mth(N, L, "POWER", mth(N, L, "SUBTRACT", 1.0, lw.outputs["Facing"]), 1.5))); tr = N.new("ShaderNodeBsdfTransparent")
    if day: di = N.new("ShaderNodeEmission"); di.inputs[0].default_value = (.86, .88, .92, 1); x = N.new("ShaderNodeMixShader"); L.new(mth(N, L, "MINIMUM", I, .92), x.inputs[0]); L.new(tr.outputs[0], x.inputs[1]); L.new(di.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    else: em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .52, .24, 1); L.new(mth(N, L, "MULTIPLY", I, lit), em.inputs[1]); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = "NONE"; q.data.materials.append(m); q.visible_shadow = False


# ── day by the sea ────────────────────────────────────────────────────────────────────────────────────
def day(sun=(.50, -.55, .50), e=4.2):
    w = bpy.data.worlds.new("sky"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; t = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(t.outputs["Generated"], s.inputs[0]); r_ = N.new("ShaderNodeValToRGB"); E = r_.color_ramp.elements; r_.color_ramp.interpolation = "B_SPLINE"; E[0].position, E[0].color = 0, (.56, .70, .84, 1); E[1].position, E[1].color = .75, (.012, .050, .17, 1)
    for p, c in ((.10, (.34, .54, .80)), (.32, (.09, .24, .52))): q = E.new(p); q.color = (*c, 1)
    L.new(s.outputs[2], r_.inputs[0]); mx = mth(N, L, "MAXIMUM", s.outputs[2], .06); c = N.new("ShaderNodeCombineXYZ"); L.new(mth(N, L, "DIVIDE", s.outputs[0], mx), c.inputs[0]); L.new(mth(N, L, "DIVIDE", s.outputs[1], mx), c.inputs[1]); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .55; n.inputs["Detail"].default_value = 10; n.inputs["Roughness"].default_value = .58; n.inputs["Distortion"].default_value = .3; L.new(c.outputs[0], n.inputs["Vector"]); cl = mth(N, L, "MULTIPLY", rng(N, L, n.outputs[0], .50, .72), rng(N, L, s.outputs[2], .03, .16)); x = node(N, "ShaderNodeMix", data_type="RGBA"); L.new(mth(N, L, "MULTIPLY", cl, .85), x.inputs[0]); L.new(r_.outputs[0], x.inputs[6]); x.inputs[7].default_value = (.92, .93, .95, 1); L.new(x.outputs[2], N["Background"].inputs[0])
    d = bpy.data.lights.new("sun", "SUN"); d.energy = e; d.angle = .009; d.color = (1, .93, .82); o = bpy.data.objects.new("sun", d); K.col.objects.link(o); o.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler()


def sea(z=-3, y0=60):
    me = bpy.data.meshes.new("sea"); e = 9000; me.from_pydata([(-e, y0, z), (e, y0, z), (e, e, z), (-e, e, z)], [], [(0, 1, 2, 3)]); m = K.mat("seatop", (.006, .050, .085), .09, ior=1.33); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; g = N.new("ShaderNodeNewGeometry"); prev = None
    for sc_, d_, st, sp in ((.05, 4, 2.6, .25), (.30, 6, .6, .5), (1.6, 5, .10, .8)):
        n = node(N, "ShaderNodeTexNoise", noise_dimensions="4D"); n.inputs["Scale"].default_value = sc_; n.inputs["Detail"].default_value = d_; key(n.inputs["W"], [(0, 0), (LEN / FPS, sp * LEN / FPS)]); L.new(g.outputs["Position"], n.inputs["Vector"]); b = N.new("ShaderNodeBump"); b.inputs["Distance"].default_value = st; b.inputs["Strength"].default_value = .8; L.new(n.outputs[0], b.inputs["Height"])
        if prev: L.new(prev.outputs[0], b.inputs["Normal"])
        prev = b
    L.new(prev.outputs[0], P.inputs["Normal"]); K.add("sea", me, fog(m, 3000))


def tarmac():
    m = K.mat("conc", (.34, .33, .31), .9); N, L = m.node_tree.nodes, m.node_tree.links; P = N["Principled BSDF"]; g = N.new("ShaderNodeNewGeometry"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .35; n.inputs["Detail"].default_value = 10; n.inputs["Roughness"].default_value = .75; L.new(g.outputs["Position"], n.inputs["Vector"]); q = N.new("ShaderNodeValToRGB"); E = q.color_ramp.elements; E[0].position, E[0].color = .36, (.20, .19, .175, 1); E[1].position, E[1].color = .64, (.40, .385, .36, 1); L.new(n.outputs[0], q.inputs[0]); L.new(q.outputs[0], P.inputs["Base Color"])
    me = bpy.data.meshes.new("tm"); me.from_pydata([(-75, -32, .03), (75, -32, .03), (75, 50, .03), (-75, 50, .03)], [], [(0, 1, 2, 3)]); K.add("tm", me, m, None, False); jt = K.mat("joint", (.10, .095, .09), .9)
    for x in range(-70, 75, 7): K.box((.06, 82, .01), (x, 9, .032), jt, 0)
    for y in range(-28, 50, 8): K.box((150, .06, .01), (0, y, .032), jt, 0)


# ── machines ─────────────────────────────────────────────────────────────────────────────────────────
def laser(loc, rot=0):
    R = truck(loc, rot); K.box((5.2, 2.5, 1.55), (-2.9, 0, 2.28), PAINT, .06, parent=R)
    for i in range(5): K.box((.5, .03, .9), (-5.0 + i * 1.05, -1.265, 2.3), DARK, .01, parent=R)
    T = K.empty(R); T.location = (-1.6, 0, 3.05); K.lathe([(.95, 0), (.95, .16), (.72, .24), (.70, .5)], PAINT, 64, T)
    for y in (-.62, .62): K.box((.62, .20, 1.25), (0, y, 1.0), PAINT, .07, parent=T)
    H = K.empty(T); H.location = (0, 0, 1.25); H.rotation_euler = (0, DEG(-24), 0); K.lathe([(.0001, -.75), (.40, -.75), (.48, -.6), (.48, .55), (.52, .60), (.52, .78), (.44, .78), (.42, .62)], PAINT, 72, H, rot=(0, DEG(90), 0)); K.lathe([(.0001, .68), (.20, .675), (.42, .64)], K.mat("lens", (.05, .008, .012), .04, coat=1.0, film=420), 64, H, rot=(0, DEG(90), 0)); K.lathe([(.43, .63), (.43, .69), (.40, .69)], STEEL, 64, H, rot=(0, DEG(90), 0)); K.lathe([(.14, .1), (.14, .72), (.0001, .70)], GLASS, 40, H, (0, 0, .62), (0, DEG(90), 0)); K.box((.8, .30, .26), (.15, 0, .60), PAINT, .04, parent=H)
    for f in (0, LEN): T.rotation_euler = (0, 0, lerp(-1.05, .55, f / LEN)); T.keyframe_insert("rotation_euler", frame=f)
    return R


def tripod(loc, rot=0, s=1.45):
    """light two-tube launcher on a tripod"""
    R = K.empty(); R.location = loc; R.rotation_euler[2] = rot; R.scale = (s,) * 3
    for i in range(3): a = DEG(90 + 120 * i); K.tube([(0, 0, .95), (.42 * math.cos(a), .42 * math.sin(a), .45), (.85 * math.cos(a), .85 * math.sin(a), 0)], .035, DARK, R); K.lathe([(.0001, .03), (.09, .03), (.10, 0)], DARK, 24, R, (.85 * math.cos(a), .85 * math.sin(a), 0))
    K.lathe([(.09, 0), (.09, .5), (.13, .52), (.13, .62), (.0001, .62)], STEEL, 40, R, (0, 0, .88)); H = K.empty(R); H.location = (0, 0, 1.62); H.rotation_euler = (0, DEG(-28), 0); K.box((.34, .20, .34), (0, 0, 0), PAINT, .04, parent=H); K.box((.42, .15, .16), (.10, 0, .24), DARK, .03, parent=H); K.lathe([(.055, 0), (.06, .06), (.0001, .05)], GLASS, 32, H, (.32, 0, .24), (0, DEG(90), 0)); K.tube([(-.2, 0, -.15), (-.45, 0, -.25), (-.55, 0, -.28)], .025, DARK, H)
    for y in (-.20, .20): K.lathe([(.0001, -.95), (.085, -.95), (.10, -.90), (.10, -.78), (.075, -.74), (.075, .78), (.10, .82), (.10, .95), (.085, .98), (.0001, .97)], PAINT, 48, H, (0, y, .05), (0, DEG(90), 0)); [K.lathe([(.078, x - .02), (.084, x), (.078, x + .02)], DARK, 40, H, (0, y, .05), (0, DEG(90), 0)) for x in (-.45, 0, .45)]
    return R


def shelter(loc):
    R = K.empty(); R.location = loc; K.box((6, 2.6, 2.6), (0, 0, 1.75), PAINT, .05, parent=R); K.box((6.1, 2.2, .3), (0, 0, .3), DARK, .03, parent=R)
    for i in range(11): K.box((.06, .04, 2.3), (-2.7 + .54 * i, -1.31, 1.75), PAINT, .01, parent=R)
    K.lathe([(.07, 0), (.06, 3.4), (.0001, 3.4)], STEEL, 24, R, (-2.2, 0, 3.0)); K.lathe([(.0001, 0), (.25, .03), (.55, .16), (.72, .32)], PALE, 48, R, (-2.2, -.1, 5.9), (DEG(70), 0, DEG(20))); K.box((1.1, .9, .6), (1.6, 0, 3.3), DARK, .05, parent=R); K.lathe([(.05, 0), (.05, 2.2), (.0001, 2.2)], DARK, 16, R, (2.6, .8, 3.0)); return R


def multicopter(s=1.0):
    R = K.empty(); R.scale = (s,) * 3; K.lathe([(.0001, .16), (.22, .15), (.34, .07), (.36, 0), (.30, -.08), (.0001, -.10)], DARK, 48, R); K.box((.34, .22, .16), (0, 0, -.17), PALE, .04, parent=R); K.lathe([(.0001, .10), (.08, .07), (.10, 0), (.08, -.06), (.0001, -.07)], GLASS, 32, R, (.18, 0, -.27), (0, DEG(100), 0)); bl = bpy.data.materials.new("blur"); bl.use_nodes = True; N, L = bl.node_tree.nodes, bl.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.05, .05, .055, 1); tr = N.new("ShaderNodeBsdfTransparent"); x = N.new("ShaderNodeMixShader"); x.inputs[0].default_value = .26; L.new(tr.outputs[0], x.inputs[1]); L.new(d.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    for i in range(6):
        a = i * math.pi / 3 + .52; e = Vector((.98 * math.cos(a), .98 * math.sin(a), .04)); K.tube([(.25 * math.cos(a), .25 * math.sin(a), .03), e * .6, e], .028, DARK, R); K.lathe([(.0001, .13), (.05, .13), (.062, .10), (.062, -.03), (.0001, -.05)], STEEL, 28, R, e); K.lathe([(.0001, 0), (.42, 0)], bl, 56, R, e + Vector((0, 0, .14))); b = K.box((.84, .045, .010), e + Vector((0, 0, .145)), DARK, .004, parent=R)
        for f in (0, LEN): b.rotation_euler[2] = (1 if i % 2 else -1) * f * 2.7; b.keyframe_insert("rotation_euler", frame=f)
        K.lathe([(.0001, .02), (.02, 0), (.0001, -.02)], LAMPR if i < 3 else LAMPG, 12, R, e + Vector((0, 0, -.05)))
    for y in (-.24, .24): K.tube([(-.3, y, -.42), (0, y, -.42), (.3, y, -.42)], .015, DARK, R); K.tube([(0, y * .6, -.1), (0, y * .9, -.3), (0, y, -.42)], .014, DARK, R)
    return R


def target_plane(s=1.0):
    """small fixed-wing target drone, nose +x"""
    R = K.empty(); R.scale = (s,) * 3; OR = K.mat("or", (.80, .16, .02), .35, coat=.4, dirt=.2); K.lathe([(.0001, -1.7), (.10, -1.68), (.20, -1.2), (.26, -.3), (.26, .7), (.20, 1.25), (.10, 1.6), (.0001, 1.72)], OR, 56, R, rot=(0, DEG(90), 0))
    W_ = [(.55, 0), (.22, 2.2), (-.20, 2.2), (-.38, 0), (-.20, -2.2), (.22, -2.2)]; K.plate([W_], .075, PALE, .035, (0, 0, .06), parent=R)
    for sg in (1, -1): K.plate([[(.0, 0), (-.30, .85), (-.62, .85), (-.58, 0)]], .05, OR, .02, (-1.0, 0, .1), (DEG(48 if sg > 0 else 132), 0, 0), R)
    K.lathe([(.11, -.25), (.14, -.1), (.14, .45), (.0001, .55)], DARK, 40, R, (-1.2, 0, .32), (0, DEG(90), 0)); return R


def paper_img(w, h, fn, path):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (w, h), (2, 7, 14)); fn(ImageDraw.Draw(im), lambda z: ImageFont.truetype("DejaVuSans-Bold.ttf", z) if 0 else ImageFont.load_default(z), im); im.save(path); return path


def command_room():
    """a dark control room, empty chairs, one big air picture; the moving parts are real objects in front of the screen"""
    S.world = bpy.data.worlds.new("w"); S.world.use_nodes = True; S.world.node_tree.nodes["Background"].inputs[0].default_value = (.006, .010, .020, 1); d = "/tmp/_scr"; os.makedirs(d, exist_ok=True)
    def big(D, F, im):
        c = (900, 500)
        for i in range(0, 1800, 60): D.line((i, 0, i, 1000), fill=(4, 20, 32))
        for i in range(0, 1000, 60): D.line((0, i, 1800, i), fill=(4, 20, 32))
        for r_ in (110, 220, 330, 440): D.ellipse((c[0] - r_, c[1] - r_, c[0] + r_, c[1] + r_), outline=(20, 120, 130), width=3)
        for a in range(0, 360, 30): D.line((c[0], c[1], c[0] + 440 * math.cos(DEG(a)), c[1] + 440 * math.sin(DEG(a))), fill=(10, 62, 74), width=2)
        for a in range(0, 360, 5): q = 440 if a % 15 else 430; D.line((c[0] + q * math.cos(DEG(a)), c[1] + q * math.sin(DEG(a)), c[0] + 452 * math.cos(DEG(a)), c[1] + 452 * math.sin(DEG(a))), fill=(30, 150, 160), width=2)
        D.ellipse((892, 492, 908, 508), fill=(120, 255, 200)); D.text((40, 30), "AIR PICTURE", font=F(44), fill=(110, 230, 240)); D.text((40, 84), "3D illustration", font=F(28), fill=(60, 130, 145))
        for j in range(9): D.rectangle((40, 170 + j * 64, 330, 218 + j * 64), outline=(14, 66, 80), width=2); D.rectangle((52, 184 + j * 64, 52 + Rn.randint(60, 250), 204 + j * 64), fill=(16, 90, 104))
        for x in range(300): y = 780 + 50 * math.sin(x * .09) * math.sin(x * .021) + Rn.uniform(-8, 8); D.rectangle((40 + x, y, 42 + x, y + 3), fill=(60, 220, 190))
    def small(seed):
        def f(D, F, im):
            q = random.Random(seed)
            for i in range(0, 640, 40): D.line((i, 0, i, 400), fill=(5, 22, 34))
            if seed % 3 == 0: [D.ellipse((320 - z_, 200 - z_, 320 + z_, 200 + z_), outline=(20, 130, 140), width=2) for z_ in (50, 100, 150)]
            elif seed % 3 == 1:
                for k in range(3): P = [(x, 90 + 110 * k + 26 * math.sin(x * .05 + k) * math.sin(x * .013 + q.random())) for x in range(0, 640, 4)]; D.line(P, fill=((60, 230, 190), (250, 170, 50), (90, 160, 255))[k], width=4)
            else: [D.rectangle((30 + (i % 4) * 150, 40 + (i // 4) * 90, 160 + (i % 4) * 150, 110 + (i // 4) * 90), fill=(8, 48, 62), outline=(24, 120, 140), width=2) for i in range(16)]
        return f
    wall = K.mat("wall", (.030, .034, .042), .6); floor = K.mat("floor", (.018, .020, .025), .16, coat=.5); K.box((26, 24, .2), (0, 2, -.1), floor, 0); K.box((26, .3, 9), (0, 9.3, 4), wall, 0)
    for x in (-10, 10): K.box((.3, 24, 9), (x, 2, 4), wall, 0)
    for i in range(2): K.box((13, .10, .06), (0, 1 + 2.6 * i, 8.0), K.mat("strip", (0, 0, 0), emit=(.25, .55, 1), power=1.6), 0)
    K.box((11.5, .25, 6.5), (0, 8.95, 3.75), DARK, .05); K.sheet(11.1, 6.17, K.picmat("big", paper_img(1800, 1000, big, d + "/b.png"), 2.0), (0, 8.80, 3.75), (DEG(90), 0, 0), n=2)
    for sx in (-1, 1):
        for k in range(3): K.box((3.0, .2, 1.95), (sx * 7.6, 8.5 - .0, 1.75 + 2.05 * k), DARK, .04, (0, 0, -sx * .35)); K.sheet(2.8, 1.75, K.picmat("s", paper_img(640, 400, small(k + (3 if sx > 0 else 0)), d + f"/s{k}{sx}.png"), 1.5), (sx * 7.6 - sx * .04, 8.36, 1.75 + 2.05 * k), (DEG(90), 0, -sx * .35), n=2)
    desk = K.mat("desk", (.045, .048, .055), .35, coat=.2); ch = K.mat("chair", (.02, .022, .026), .7)
    for row, (y, n) in enumerate(((3.6, 4), (-.2, 5))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 2.5; K.box((2.3, .95, .07), (x, y, .76), desk, .02); K.box((2.2, .05, .7), (x, y + .42, .38), desk, .02)
            for m_ in (-.52, .52): a = -m_ * .32; K.box((.98, .05, .60), (x + m_, y + .22, 1.26), DARK, .02, (DEG(-4), 0, a)); K.sheet(.93, .55, K.picmat("m", paper_img(640, 400, small(row * 9 + i * 2 + (m_ > 0)), d + f"/m{row}{i}{m_ > 0}.png"), 1.7), (x + m_ + .028 * math.sin(a), y + .19, 1.26), (DEG(86), 0, a), n=2); K.box((.08, .08, .3), (x + m_, y + .26, .92), DARK, .01)
            K.box((.50, .17, .025), (x, y - .22, .81), DARK, .01); K.box((.52, .52, .10), (x, y - 1.0, .50), ch, .05); K.box((.50, .09, .68), (x, y - 1.26, .93), ch, .05, (DEG(-8), 0, 0)); K.lathe([(.03, .06), (.03, .46)], STEEL, 16, None, (x, y - 1.0, 0)); [K.box((.56, .05, .04), (x, y - 1.0, .07), DARK, .01, (0, 0, j * math.pi / 5 * 2)) for j in range(5)]
    K.area((0, 5, 6.2), (0, 3, 0), 9, 4, 420, (.45, .68, 1)); K.area((0, 8.2, 3.7), (0, 0, .6), 10, 5, 520, (.25, .75, .85)); K.area((-8, -4, 5), (0, 2, .5), 3, 3, 420, (1, .62, .32))
    # sweep + threat + choice
    C = Vector((0, 8.74, 3.75)); R_ = 440 / 1800 * 11.1; m = bpy.data.materials.new("sweep"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); z = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], z.inputs[0]); an = mth(N, L, "DIVIDE", mth(N, L, "WRAP", mth(N, L, "ARCTAN2", z.outputs[1], z.outputs[0]), 2 * math.pi, 0.0), 2 * math.pi); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (.10, 1, .75, 1); L.new(mth(N, L, "MULTIPLY", mth(N, L, "POWER", mth(N, L, "SUBTRACT", 1.0, an), 7.0), 1.6), em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"; h = K.empty(); h.location = C; h.rotation_euler = (DEG(90), 0, 0); sw = K.disc(R_, m, parent=h)
    for f in (0, LEN): sw.rotation_euler[2] = -2.4 * f / FPS + 1.0; sw.keyframe_insert("rotation_euler", frame=f)
    def lit(c, seq): q = K.mat("x", (0, 0, 0), emit=c, power=0); key(q.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], seq); return q
    red = lit((1, .05, .03), [(0, 9), (LEN / FPS, 9)]); T = K.empty(h); K.lathe([(.0001, .01), (.085, .01)], red, 24, T); [K.box((.12, .022, .01), (sx * .20 - sx * .06, sy * .20, .01), red, 0, parent=T) or K.box((.022, .12, .01), (sx * .20, sy * .20 - sy * .06, .01), red, 0, parent=T) for sx in (-1, 1) for sy in (-1, 1)]
    for f in (0, LEN): u = f / LEN; T.location = (lerp(2.15, .85, u), lerp(1.65, .62, u), .02); T.keyframe_insert("location", frame=f)
    bx = 1480 / 1800 * 11.1 - 5.55; tt = LEN / FPS
    for j, t_ in enumerate((.50, .63, .76)): on = j == 2; q = lit((.10, 1, .35) if on else (.12, .55, .75), [(0, 1.2), (t_ * tt - .05, 1.2), (t_ * tt + .05, 7)] + ([(tt, 9)] if on else [(t_ * tt + .35, 1.2), (tt, .8)])); [K.box(z_, l_, q, 0, parent=h) for z_, l_ in (((1.9, .035, .01), (bx + .15, 1.45 - 1.15 * j + .42, .01)), ((1.9, .035, .01), (bx + .15, 1.45 - 1.15 * j - .42, .01)), ((.035, .87, .01), (bx - .80, 1.45 - 1.15 * j, .01)), ((.035, .87, .01), (bx + 1.10, 1.45 - 1.15 * j, .01)))]; icon(h, j, (bx + .15, 1.45 - 1.15 * j, .015), q)
    

def icon(h, j, c, m):
    """three simple weapon signs: missile, twin missile, laser"""
    x, y, z = c
    if j < 2: [K.plate([[(x - .62, y + dy - .06), (x + .36, y + dy - .06), (x + .62, y + dy), (x + .36, y + dy + .06), (x - .62, y + dy + .06), (x - .74, y + dy + .17), (x - .74, y + dy - .17)]], .01, m, .002, (0, 0, z)) and None for dy in ((0,) if j == 0 else (.0,))]
    for o in bpy.data.objects:
        if o.name.startswith("p") and o.parent is None and o.type == "CURVE" and abs(o.location.z - z) < 1e-6 and o.location.x == 0: o.parent = h
    if j == 1: K.box((1.3, .03, .01), (x, y + .26, z), m, 0, parent=h); K.box((1.3, .03, .01), (x, y - .26, z), m, 0, parent=h)
    if j == 2: K.box((1.15, .05, .01), (x + .1, y, z), m, 0, parent=h); K.lathe([(.12, 0), (.17, 0)], m, 32, h, (x - .58, y, z)); K.lathe([(.0001, 0), (.05, 0)], m, 24, h, (x + .68, y, z))


def text(t, size, loc, m, rot=(DEG(90), 0, 0), par=None, ex=.06):
    c = bpy.data.curves.new("t", "FONT"); c.body = t; c.size = size; c.align_x = "CENTER"; c.align_y = "CENTER"; c.extrude = ex; c.offset = size * .012; o = bpy.data.objects.new("t", c); K.col.objects.link(o); o.location = loc; o.rotation_euler = rot; o.parent = par; c.materials.append(m); return o


def hospital_station():
    """left: a hospital; right: a railway station with a train; the shield glows above both"""
    w_ = wall_mat(); M = Mesh(); M.box((-46, 30), 46, 20, 0, 26.5, 0, (.31, 1.0, .9)); M.box((-76, 24), 17, 32, 0, 20.1, 0, (.77, .9, .9)); M.box((-46, 32), 14, 15, 26.5, 31, 0, (.5, .1, .8)); rd = random.Random(3)
    for i in range(230):
        x, y = rd.uniform(-330, 330), rd.uniform(66, 520); h = rd.choice((3, 4, 5, 6, 8, 10, 14, 20)) * 3.2; M.box((x, y), rd.uniform(13, 26), rd.uniform(13, 26), 0, h, 0, (rd.random(), rd.random(), rd.random()))
    M.make(w_); ground(((.030, .030, .032), (.055, .054, .054)), E=900); white = K.mat("wh", (.62, .63, .64), .5); blue = K.mat("blu", (.02, .10, .35), .4)
    K.box((47, .5, 1.1), (-46, 19.8, 26.9), white, .05); K.box((17.5, 7.5, .5), (-46, 16.4, 5.0), white, .08); [K.lathe([(.28, 0), (.28, 4.8)], white, 24, None, (-46 + x, 13.4, 0)) for x in (-8, -2.7, 2.7, 8)]; em = K.mat("sgn", (0, 0, 0), emit=(.18, .62, 1), power=7); text("HOSPITAL", 4.2, (-46, 19.3, 29.9), em); K.box((12, .2, 3.6), (-46, 19.9, 2.0), K.mat("door", (0, 0, 0), emit=(1, .88, .68), power=.9), .02); K.box((4.2, .3, 4.2), (-58.5, 19.8, 12.5), blue, .06); text("H", 3.6, (-58.5, 19.5, 12.5), K.mat("hw", (0, 0, 0), emit=(1, 1, 1), power=5))
    am = K.empty(); am.location = (-56.5, 9.5, 0); K.box((5.2, 2.1, 2.1), (0, 0, 1.45), white, .18, parent=am); K.box((1.3, 2.0, 1.1), (3.0, 0, 1.0), white, .18, parent=am); K.box((.9, 2.13, .7), (2.15, 0, 1.95), GLASS, .05, parent=am); K.box((5.3, 2.14, .28), (0, 0, 1.25), K.mat("rs", (.65, .02, .02), .4), .01, parent=am); [K.lathe([(.0001, -.13), (.36, -.13), (.38, 0), (.36, .13), (.0001, .13)], TYRE, 32, am, (x, y, .38), (DEG(90), 0, 0)) for x in (-1.5, 2.6) for y in (-1, 1)]
    for sx, c in ((-.45, (1, .05, .03)), (.45, (.05, .2, 1))):
        q = K.mat("bea", (0, 0, 0), emit=c, power=0); K.box((.6, .4, .22), (.9, sx, 2.62), q, .05, parent=am)
        for f in range(0, LEN + 4, 4): v = 30 * (.5 + .5 * math.sin(f * .21 + (0 if sx < 0 else math.pi))) ** 3; s_ = q.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; s_.default_value = v; s_.keyframe_insert("default_value", frame=f)
    # station
    K.box((74, 7, 1.0), (40, 24, .5), K.mat("plat", (.28, .27, .26), .8, dirt=.3), .05); K.box((74, .25, .06), (40, 20.6, 1.02), K.mat("yl", (.75, .52, .03), .5), 0); K.box((74, 9.5, .28), (40, 24, 6.6), K.mat("roofs", (.20, .24, .28), .45, .6), .05); [K.box((.30, .30, 5.6), (x, 25.6, 3.8), K.mat("pl", (.35, .37, .40), .4, .5), .03) for x in range(6, 78, 8)]; [K.box((5.2, .22, .10), (x, 23.5, 6.38), K.mat("tub", (0, 0, 0), emit=(1, .95, .84), power=10), .02) for x in range(8, 78, 9)]
    B2 = Mesh(); B2.box((40, 36), 52, 12, 0, 13.3, 0, (.14, .95, .55)); B2.make(w_); K.box((30, .4, 4.2), (40, 29.7, 11.2), K.mat("yb", (.80, .58, .05), .45), .05); text("RAILWAY STATION", 2.55, (40, 29.4, 11.2), K.mat("bk", (.01, .01, .012), .5)); K.area((40, 22, 13), (40, 30, 11), 30, 1, 900, (1, .93, .8)); K.lathe([(1.5, 0), (1.5, .25), (1.35, .25)], STEEL, 56, None, (61.5, 29.8, 9.2), (DEG(90), 0, 0)); K.lathe([(.0001, .1), (1.35, .1)], K.mat("clk", (0, 0, 0), emit=(1, .96, .86), power=2.5), 56, None, (61.5, 29.8, 9.2), (DEG(90), 0, 0)); K.box((.10, .04, .8), (61.5, 29.5, 9.55), DARK, 0); K.box((.7, .04, .10), (61.8, 29.5, 9.2), DARK, 0)
    sl = K.mat("slp", (.10, .09, .085), .9); [K.box((.28, 2.7, .18), (x, yy, .09), sl, .02) for yy in (16.6, 11.2) for x in np.arange(-4, 92, .75)]; [K.box((98, .08, .17), (44, yy + d, .26), STEEL, .01) for yy in (16.6, 11.2) for d in (-.84, .84)]
    tr = K.empty(); cb = K.mat("coach", (.03, .10, .28), .32, coat=.5, dirt=.1); cs = K.mat("stripe", (.72, .70, .64), .35, coat=.3); wn = K.mat("cwin", (0, 0, 0), emit=(1, .78, .45), power=3.2)
    for c in range(4):
        o = K.empty(tr); o.location = (c * 21.6, 16.6, 0); K.box((20.9, 3.0, 2.75), (0, 0, 2.55), cb, .22, parent=o); K.box((20.92, 3.02, .16), (0, 0, 1.75), cs, 0, parent=o); K.box((20.92, 3.02, .10), (0, 0, 3.42), cs, 0, parent=o); K.box((20.5, 2.5, .4), (0, 0, 3.95), K.mat("rf", (.32, .33, .34), .5), .18, parent=o); [K.box((1.15, 3.05, .78), (-8.1 + i * 1.62, 0, 2.62), wn, .06, parent=o) for i in range(11)]; [K.box((.95, 3.04, 2.1), (x, 0, 2.3), K.mat("dr", (.025, .07, .2), .35), .04, parent=o) for x in (-9.6, 9.6)]; K.box((8, 2.2, .6), (0, 0, .85), DARK, .05, parent=o); [K.lathe([(.0001, -.07), (.45, -.07), (.48, 0), (.45, .07)], STEEL, 32, o, (x, y, .6), (DEG(90), 0, 0)) for x in (-8.3, -6.0, 6.0, 8.3) for y in (-.84, .84)]
    for f in range(0, LEN + 2, 3): u = 1 - sat(f / (LEN * .9)); tr.location = (12 + 26 * u * u, 0, 0); tr.keyframe_insert("location", frame=f)
    lp = [(x, 6.5, 8.6) for x in range(-100, 100, 20)]; dots(lp, .26, glow("lp", (1, .62, .28), 30)); [K.lathe([(.11, 0), (.07, 8.5)], DARK, 16, None, (x, 6.5, 0)) for x, _, _ in lp]
    for x in range(-90, 100, 30): l = bpy.data.lights.new("sl", "SPOT"); l.energy = 9500; l.color = (1, .68, .36); l.spot_size = 2.3; l.spot_blend = .8; l.shadow_soft_size = .3; o = bpy.data.objects.new("sl", l); K.col.objects.link(o); o.location = (x, 6.5, 8.4)
    bushes(26, 30, 95, 1.5, (.030, .065, .018), (.10, 3.04), 4)
    # a real street in front: asphalt with lane marks, kerb, trees, parked cars
    K.box((260, 9, .05), (0, 1.5, .03), K.mat("rdh", (.040, .040, .043), .6, dirt=.3, bump=.05, bscale=3), 0); [K.box((3, .14, .01), (x, 1.5, .062), white, 0) for x in range(-120, 121, 7)]; kb = K.mat("kerb", (.33, .32, .30), .85, dirt=.3); [K.box((260, .35, .22), (0, y, .11), kb, .03) for y in (-3.2, 6.2)]; K.box((92, 6.8, .10), (-46, 10.0, .06), K.mat("fore", (.25, .24, .225), .85, dirt=.35, bump=.05, bscale=2), 0)
    TX = (-98, -90, -82, -74, -33, -25, -17, -9, -1, 84, 92); leafy([(x, 7.4, rd.uniform(4.2, 5.2)) for x in TX]); leafy([(x + rd.uniform(-1, 1), 47, rd.uniform(4.5, 6)) for x in range(-20, 110, 9)], 8)
    for x, c in ((-79, (.45, .46, .47)), (-73.5, (.30, .03, .025)), (-68, (.62, .62, .60)), (-38, (.05, .055, .065)), (-32.5, (.58, .58, .56)), (-27, (.08, .16, .30)), (-21.5, (.42, .43, .44))):
        q = K.empty(); q.location = (x, 4.9, .05); pm = K.mat("carp", c, .25, .3, coat=.8); K.box((4.0, 1.68, .62), (0, 0, .62), pm, .20, parent=q); K.box((2.25, 1.48, .56), (-.15, 0, 1.15), GLASS, .22, parent=q); K.box((1.5, 1.34, .06), (-.2, 0, 1.44), pm, .03, parent=q); [K.lathe([(.0001, -.10), (.30, -.10), (.32, 0), (.30, .10), (.0001, .10)], TYRE, 28, q, (a_, b_, .32), (DEG(90), 0, 0)) for a_ in (-1.25, 1.25) for b_ in (-.78, .78)]
    K.area((-46, 8, .6), (-46, 19, 16), 40, 1.5, 2300, (1, .84, .64)); K.area((-60, -40, 30), (-40, 20, 8), 30, 30, 9000, (.50, .64, 1)); K.area((45, -40, 26), (40, 22, 6), 30, 20, 7000, (.55, .66, 1))
    sh_ = shield(190, (1.0, .58, .22, 1), [(0, .35)] + [(3.2 * i / 10, .35 + 1.3 * sm(i / 10)) for i in range(1, 11)], Vector((.2, -.35, .9)), 99, .9, .20)


DCs = DC
if A.shot in ("launch", "radar", "hosp"):
    world()
if A.shot == "launch":
    ground(); bushes(150, 26, 150, 1.5, (.035, .050, .018), None, 3); bushes(70, 90, 260, 4.5, (.022, .034, .014), (.2, 2.9), 5); R, pv = launcher((0, 0, 0), 0, 62); R2, _ = launcher((-7, 19, 0), .10, 62); T0 = .55; y, z_ = (.72 + .07), .48 + .80; pos, d = fire_missile(R, pv, y, z_, 6.6, T0, .28); column(pos(0), d, pos, T0, .20, 1.5); puffs((-5.3, .6, .9), T0 - .05, 9, 6.4, dens=1.5, lit=26)
    K.area((14, -18, 9), (0, 0, 3), 5, 5, 2600, (.50, .68, 1)); K.area((-16, -14, 7), (-3, 0, 3), 4, 4, 1700, (1, .62, .30)); K.area((3, 14, 8), (0, 0, 4), 6, 3, 1500, (.45, .65, 1))
    CAM["launch"] = {True: [(0, 11.5, -17.5, 1.7, -.6, 0, 4.9, 27), (.6, 11.3, -17.3, 1.75, -.5, 0, 5.2, 27), (1.3, 11.3, -17.6, 1.9, 1.0, 0, 9.5, 27), (2.3, 11.5, -18.4, 2.1, 5, 0, 20, 27), (LEN / FPS, 11.8, -19, 2.3, 7, 0, 26, 27)], False: [(0, 12.5, -14.5, 1.6, .2, 0, 3.9, 23), (.6, 12.3, -14.4, 1.65, .2, 0, 4.2, 23), (1.3, 12.3, -14.8, 1.8, 1.4, 0, 7.5, 23), (2.3, 12.6, -15.6, 2.0, 5, 0, 15, 23), (LEN / FPS, 13, -16.4, 2.2, 7, 0, 19, 23)]}
elif A.shot == "kusha":
    day((.55, -.60, .46), 4.0); ground(((.16, .125, .075), (.26, .21, .13))); sea(-1.5, 75); bushes(110, 24, 74, 1.3, (.045, .085, .022), None, 3); K.box((34, 22, .3), (0, 0, -.1), K.mat("pad", (.34, .33, .31), .85, dirt=.35, bump=.1, bscale=3), .02); R, pv = launcher((0, 0, 0), 0, 84, 2, 1, 1.05, 8.6); T0 = 2.8; pos, d = fire_missile(R, pv, .56, .48, 8.6, T0, .44, 52, 9e3); column(pos(0), d, pos, T0, .75, 4.0, True); puffs((-5.0, .5, .9), T0 - .05, 9, 6.0, dens=.8, lit=10)
    CAM["kusha"] = {k: [(0, 17, -25, 2.0, -1.5, 0, 6.0, 24), (2.8, 16.4, -24.2, 2.0, -1.5, 0, 6.6, 24), (3.8, 16.8, -25.0, 2.2, -2, 0, 13, 24), (5.0, 17.5, -26.5, 2.4, -2, 0, 25, 24), (LEN / FPS, 18, -27.5, 2.6, -2, 0, 33, 24)] for k in (True, False)}
elif A.shot == "radar":
    ground(); bushes(150, 24, 150, 1.5, (.035, .050, .018), None, 3); bushes(70, 90, 260, 4.5, (.022, .034, .014), (.2, 2.9), 5); R = truck(); K.box((4.6, 2.5, 1.5), (-.4, 0, 2.25), PAINT, .06, parent=R); K.lathe([(.55, 0), (.55, .5), (.42, .6), (.40, 2.6), (.62, 2.7), (.62, 2.95)], PAINT, 64, R, (-3.9, 0, 1.5)); T = K.empty(R); T.location = (-3.9, 0, 4.45); K.box((.9, 1.3, .5), (0, 0, .15), DARK, .05, parent=T); P_ = K.empty(T); P_.location = (.25, 0, 2.0); P_.rotation_euler = (0, DEG(-14), 0); K.box((.42, 4.6, 3.5), (0, 0, 0), PAINT, .05, parent=P_); K.box((.05, 4.3, 3.2), (.215, 0, 0), DARK, .01, parent=P_); tile = K.mat("tile", (.16, .17, .16), .45)
    for i in range(20):
        for j in range(15): K.box((.03, .17, .17), (.245, -2.02 + i * .213, -1.49 + j * .213), tile, .01, parent=P_)
    [K.box((.35, .10, 3.4), (-.3, y, 0), DARK, .02, parent=P_) for y in (-1.5, 0, 1.5)]; [K.tube([(-.1, y, .2), (.0, y, 1.0), (.1, y, 1.6)], .08, DARK, T) for y in (-.5, .5)]
    for f in (0, LEN): T.rotation_euler = (0, 0, lerp(-2.0, .25, f / LEN)); T.keyframe_insert("rotation_euler", frame=f)
    # the search beam: a faint fan that sweeps the sky with the antenna
    bm = bmesh.new(); n = 24; vs = [[bm.verts.new((r_ * math.cos(DEG(lerp(4, 62, j / n))), r_ * math.sin(DEG(lerp(4, 62, j / n))) * 0, r_ * math.sin(DEG(lerp(4, 62, j / n))))) for j in range(n + 1)] for r_ in np.linspace(1.5, 420, 30)]; [bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])) for i in range(29) for j in range(n)]; me = bpy.data.meshes.new("beam"); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new("beam"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); ln = node(N, "ShaderNodeVectorMath", operation="LENGTH"); L.new(tc.outputs["Object"], ln.inputs[0]); w = N.new("ShaderNodeValue"); key(w.outputs[0], [(0, 0), (LEN / FPS, LEN / FPS * 1.3)]); wv = mth(N, L, "FRACT", mth(N, L, "SUBTRACT", mth(N, L, "MULTIPLY", mth(N, L, "POWER", ln.outputs["Value"], .5), .62), w.outputs[0])); em = N.new("ShaderNodeEmission"); em.inputs[0].default_value = (.08, .75, 1, 1); L.new(mth(N, L, "MULTIPLY", mth(N, L, "MULTIPLY_ADD", mth(N, L, "POWER", wv, 4.0), .060, .006), mth(N, L, "MULTIPLY", rng(N, L, ln.outputs["Value"], 1, 16, 0, 1), rng(N, L, ln.outputs["Value"], 0, 260, 1.0, .3))), em.inputs[1]); tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], ad.inputs[0]); L.new(tr.outputs[0], ad.inputs[1]); L.new(ad.outputs[0], out.inputs[0]); m.cycles.emission_sampling = "NONE"
    for k in range(7): me2 = me.copy(); me2.materials.append(m); o = bpy.data.objects.new("beam", me2); K.col.objects.link(o); o.parent = T; o.location = (.5, 0, 2); o.rotation_euler[2] = (k - 3) * .035; o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    K.area((13, -16, 9), (-2, 0, 3.5), 5, 5, 2600, (.50, .68, 1)); K.area((-17, -12, 7), (-4, 0, 4), 4, 4, 2200, (1, .62, .30)); K.area((-4, 14, 10), (-4, 0, 5), 6, 3, 1800, (.45, .65, 1)); rocket((70, 330, 120), (.72, .55, .40), 95, LEN / FPS + 1.2, 0, 2.0, 700, 5.0)
    CAM["radar"] = {True: [(0, 6.5, -16.5, 1.5, -1.5, 0, 6.3, 24), (LEN / FPS, 8.2, -14.0, 2.1, -1.0, 0, 7.2, 24)], False: [(0, 8.5, -14.5, 1.5, -1.0, 0, 4.9, 23), (LEN / FPS, 10.5, -12.0, 2.2, -.4, 0, 5.8, 23)]}
elif A.shot == "cmd":
    command_room(); CAM["cmd"] = {True: [(0, 1.5, -7.6, 2.5, .2, 8.8, 3.0, 27), (LEN / FPS, .5, -4.6, 2.35, .7, 8.8, 3.45, 27)], False: [(0, 2.2, -7.4, 2.3, .2, 8.8, 2.9, 24), (LEN / FPS, .6, -3.4, 2.3, .6, 8.8, 3.35, 24)]}
elif A.shot == "weap":
    day(); ground(((.15, .12, .075), (.24, .20, .13))); tarmac(); sea(-2.5, 52); launcher((-13, 4, 0), DEG(-28), 58); tripod((.5, -3.0, 0), DEG(-35)); laser((14.5, 5, 0), DEG(-30)); shelter((1.5, 20, 0)); bushes(80, 46, 90, 1.5, (.045, .085, .022), (3.3, 6.1), 3); te = LEN / FPS
    CAM["weap"] = {True: [(0, -3.5, -15, 1.9, -11.5, 3, 4.3, 34), (2.0, -1.6, -13.2, 1.8, -8.5, 2.5, 3.8, 34), (2.85, 3.4, -8.6, 1.55, .6, -2.9, 2.3, 36), (3.55, 5.4, -8.2, 1.6, 2.8, -1.8, 2.4, 36), (4.45, 13.5, -10, 1.9, 13.6, 4, 3.6, 34), (te, 15, -10.8, 2.0, 13.6, 4, 3.7, 34)],
                   False: [(0, -4.6, -13.5, 1.8, -11.5, 3, 3.6, 24), (1.2, -3.4, -12.4, 1.8, -9.5, 2.6, 3.4, 24), (2.0, 2.0, -8.2, 1.5, .2, -2.9, 1.95, 26), (2.9, 3.8, -7.8, 1.5, 1.2, -2.9, 2.0, 26), (3.9, 12.6, -8.6, 1.8, 13.0, 4, 3.0, 24), (4.7, 13.8, -9.2, 1.9, 12.6, 4, 3.1, 24), (6.2, 2.5, -24, 4.6, 1.2, 4, 2.6, 24), (te, 1.5, -25.5, 5.0, 1.2, 4, 2.6, 24)]}
elif A.shot == "hit":
    day((.45, -.62, .55)); sea(-60, -2000); TB = 4.35 if not TALL else 1.45; rd = random.Random(1); O = []
    for (x, y, z0, k, ph) in (((-17, 6, 7, "p", 0), (19, 22, 12, "p", 1.4), (3, -4, -2.5, "m", 2.3)) if not TALL else ((-8.5, 6, 11, "p", 0), (11, 16, 16.5, "p", 1.4), (1.5, -4, 1.0, "m", 2.3))):
        o = target_plane(2.6) if k == "p" else multicopter(3.4); O.append(o); v = Vector((.5, -2.6, 0)) if k == "p" else Vector((.4, -1.2, .1))
        for f in range(-1, LEN + 2): t = f / FPS; o.location = Vector((x, y, z0)) + v * (t - TB) + Vector((0, 0, .35 * math.sin(1.7 * t + ph))); o.rotation_euler = (.10 * math.sin(1.3 * t + ph), .05 * math.sin(1.9 * t + ph) + (.0 if k == "p" else .12), DEG(-62 if k == "p" else -70) + .05 * math.sin(t)); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
        for q in [q for q in bpy.data.objects if q.parent == o]:
            for f, h in ((0, False), (int(round(TB * FPS)) + 1, True)): q.hide_render = h; q.keyframe_insert("hide_render", frame=f)
        burst(Vector((x, y, z0)) + Vector((0, 0, .35 * math.sin(1.7 * TB + ph))), (0, -.2, 1), TB, 520, .22, True, .0015, .42)
    CAM["hit"] = {True: [(0, 1.5, -46, 2, 1.5, 6, 5, 25), (LEN / FPS, 1.0, -41, 3, 1.5, 6, 5, 25)], False: [(0, 2.5, -34, 2, .5, 6, 4.6, 25), (TB, 1.0, -29.5, 3, .5, 6, 4.6, 25), (LEN / FPS, .9, -31, 3, .5, 6, 4.6, 25)]}
elif A.shot == "drone":
    day((.45, -.62, .55)); sea(-60, -2000); o = multicopter(2.2)
    for f in range(-1, LEN + 2): t = f / FPS; o.location = (0, 0, .18 * math.sin(1.6 * t)); o.rotation_euler = (.05 * math.sin(1.9 * t), .07 + .04 * math.sin(1.3 * t), -.95 + .10 * t); o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    CAM["drone"] = {k: [(0, 1.2, -9.6, -.6, .2, 0, .1, 26), (LEN / FPS, -1.0, -8.2, .8, 0, 0, .1, 26)] for k in (True, False)}
elif A.shot == "hosp":
    DC = Vector((0, 60, -40)); te = LEN / FPS; hospital_station()
    CAM["hosp"] = {True: [(0, -46, -42, 6.5, -47, 24, 21, 26), (te * .34, -43, -42, 7, -44, 24, 21, 26), (te * .66, 34, -36, 5.5, 37, 24, 15, 26), (te, 41, -40, 7, 41, 24, 18, 26)], False: [(0, -52, -30, 5.0, -47, 24, 14.5, 23), (te * .34, -47, -30, 5.5, -43, 24, 14.5, 23), (te * .66, 28, -23, 4.5, 36, 24, 8.5, 23), (te, 36, -27, 6, 41, 24, 11, 23)]}
