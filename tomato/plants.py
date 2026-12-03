"""Tomato plants, built from code: a hairy stem, compound leaves of serrated leaflets, trusses of lobed
tomatoes with star-shaped calyxes, and a wire cage round each plant. Every fruit is its own object (a
linked copy of a few shared meshes) so any one can be swapped for a bitten one: the bite is a boolean
cut with tooth-mark scallops, baked into a plain mesh, its cut faces in wet seedy flesh."""
import math, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Quaternion

import sets as S

_MESH = {}


# ============================================================================= materials
def fruit_material(name, col):
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 60.0, 3.0, 0.5)
    sh = S._noise(nt, tc.outputs["Object"], 9.0, 2.0, 0.5)
    c0 = tuple(min(1.0, c * 1.25) for c in col)
    c1 = tuple(c * 0.75 for c in col)
    base = S._mix(nt, S._math(nt, "MULTIPLY", sh, 0.9), c1, c0)
    base = S._mix(nt, S._math(nt, "MULTIPLY", n, 0.25), base, (col[0] * 0.8, col[1] * 0.8, col[2] * 0.8))
    nt.links.new(base, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["Coat Weight"].default_value = 0.55
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.9, 0.12, 0.06)
    b.inputs["Subsurface Scale"].default_value = 0.008
    return m


def flesh_material():
    """Inside a tomato: red walls near the skin, orange gel pockets with pale seeds, a paler core."""
    if "TomatoFlesh" in bpy.data.materials:
        return bpy.data.materials["TomatoFlesh"]
    m, nt, b = S._new_mat("TomatoFlesh")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vl = nt.nodes.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vl.inputs[0])
    rr = S._math(nt, "DIVIDE", vl.outputs["Value"], 0.038)          # ~0 at the centre, ~1 at the skin
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ang = S._math(nt, "ARCTAN2", sep.outputs[1], sep.outputs[0])
    septa = S._math(nt, "GREATER_THAN", S._math(nt, "ABSOLUTE", S._math(nt, "SINE", S._math(nt, "MULTIPLY", ang, 2.0))), 0.25)
    locule = S._math(nt, "MULTIPLY", septa, S._math(nt, "MULTIPLY", S._math(nt, "GREATER_THAN", rr, 0.28),
                                                     S._math(nt, "LESS_THAN", rr, 0.72)))
    wob = S._noise(nt, tc.outputs["Object"], 70.0, 2.0, 0.5)
    locule = S._math(nt, "MULTIPLY", locule, S._math(nt, "GREATER_THAN", wob, 0.35))
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 300.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    seeds = S._math(nt, "MULTIPLY", S._math(nt, "LESS_THAN", vor.outputs["Distance"], 0.2), locule)
    col = S._mix(nt, S._math(nt, "LESS_THAN", rr, 0.28), (0.5, 0.035, 0.012), (0.66, 0.2, 0.08))
    col = S._mix(nt, locule, col, (0.62, 0.24, 0.025))
    col = S._mix(nt, seeds, col, (0.85, 0.7, 0.3))
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.1
    b.inputs["Coat Weight"].default_value = 0.7
    b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.2, 0.08)
    b.inputs["Subsurface Scale"].default_value = 0.006
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.0015
    nt.links.new(S._math(nt, "ADD", S._math(nt, "MULTIPLY", locule, -0.5), S._math(nt, "ADD", wob, seeds)), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def leaf_material():
    if "TomatoLeaf" in bpy.data.materials:
        return bpy.data.materials["TomatoLeaf"]
    m, nt, b = S._new_mat("TomatoLeaf")
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs[0], sep.inputs[0])
    # u: across the leaflet (0 at the midrib), v: along it
    au = S._math(nt, "ABSOLUTE", sep.outputs[0])
    mid = S._math(nt, "LESS_THAN", au, 0.035)
    side = S._math(nt, "SINE", S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", sep.outputs[1], S._math(nt, "MULTIPLY", au, 0.9)), 38.0))
    side = S._math(nt, "GREATER_THAN", side, 0.93)
    vein = S._math(nt, "MAXIMUM", mid, S._math(nt, "MULTIPLY", side, 0.6))
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 12.0, 3.0, 0.6)
    base = S._mix(nt, n, (0.025, 0.09, 0.016), (0.06, 0.17, 0.03))
    base = S._mix(nt, S._math(nt, "MULTIPLY", vein, 0.45), base, (0.2, 0.34, 0.1))
    nt.links.new(base, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Sheen Weight"].default_value = 0.25
    b.inputs["Sheen Tint"].default_value = (0.7, 0.85, 0.6, 1)
    b.inputs["Transmission Weight"].default_value = 0.0
    # thin leaves glow when backlit
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(S._mix(nt, 1.0, base, (0.6, 1.0, 0.35), blend="MULTIPLY"), tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.22
    out = nt.nodes["Material Output"]
    nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.0015
    nt.links.new(S._math(nt, "SUBTRACT", 1.0, vein), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def stem_material():
    if "TomatoStem" in bpy.data.materials:
        return bpy.data.materials["TomatoStem"]
    m, nt, b = S._new_mat("TomatoStem")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 40.0, 2.0, 0.5)
    nt.links.new(S._mix(nt, n, (0.12, 0.24, 0.06), (0.2, 0.33, 0.1)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    b.inputs["Sheen Weight"].default_value = 0.8          # the fine hairs
    b.inputs["Sheen Roughness"].default_value = 0.35
    b.inputs["Sheen Tint"].default_value = (0.85, 0.95, 0.8, 1)
    return m


def galv_material():
    if "Galvanized" in bpy.data.materials:
        return bpy.data.materials["Galvanized"]
    m, nt, b = S._new_mat("Galvanized")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 30.0, 3.0, 0.6)
    nt.links.new(S._mix(nt, n, (0.55, 0.56, 0.57), (0.72, 0.73, 0.74)), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0
    nt.links.new(S._math(nt, "ADD", 0.3, S._math(nt, "MULTIPLY", n, 0.25)), b.inputs["Roughness"])
    return m


# ============================================================================= fruit meshes
def _fruit_bm(r, seed=0):
    """A lobed, slightly flattened tomato (radius r) with a dimple at the stem end and its calyx."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
    ph = rnd.uniform(0, 6.28)
    for v in bm.verts:
        x, y, z = v.co
        th = math.atan2(y, x)
        sh = max(0.0, z) ** 0.7
        k = 1 + 0.05 * math.cos(5 * th + ph) * (0.35 + 0.65 * sh) + 0.02 * math.cos(3 * th + 2 * ph)
        x, y = x * k, y * k
        z = z * 0.8
        if z > 0.6:                                # the stem dimple
            z -= 0.22 * ((z - 0.6) / 0.2) ** 1.5
        v.co = Vector((x, y, z)) * r
    for f in bm.faces:
        f.smooth = True
        f.material_index = 0
    top = Vector((0, 0, r * 0.62))
    # calyx: five pointed, curling sepals and a short pedicel
    for i in range(5):
        a = 2 * math.pi * i / 5 + ph
        d = Vector((math.cos(a), math.sin(a), 0))
        side = Vector((-d.y, d.x, 0))
        pts = []
        for j in range(6):
            t = j / 5
            p = top + d * (r * 0.95 * t) + Vector((0, 0, r * (0.06 - 0.5 * t * t)))
            p += d * (r * 0.12 * math.sin(t * 3.0))
            wdt = r * 0.11 * (1 - t) ** 0.9 + 0.0004
            pts.append((p - side * wdt, p + side * wdt))
        vs = [(bm.verts.new(a_), bm.verts.new(b_)) for a_, b_ in pts]
        for (a0, b0), (a1, b1) in zip(vs, vs[1:]):
            f = bm.faces.new((a0, b0, b1, a1)); f.material_index = 1; f.smooth = True
    ped = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r * 0.07, radius2=r * 0.055, depth=r * 0.32)
    for v in ped["verts"]:
        v.co += top + Vector((0, 0, r * 0.16))
    for f in bm.faces:
        if not f.material_index and all(v in ped["verts"] for v in f.verts):
            f.material_index = 1
    return bm


def fruit_mesh(key, r, col, seed=0):
    if key in _MESH:
        return _MESH[key]
    bm = _fruit_bm(r, seed)
    me = bpy.data.meshes.new("Fruit_" + key); bm.to_mesh(me); bm.free()
    me.materials.append(fruit_material("Skin_" + key, col)); me.materials.append(stem_material())
    _MESH[key] = me
    return me


def bitten_mesh(key, r, col, seed=0, depth=0.75, side=(1, 0, 0.15)):
    """The same tomato with a bite out of one side (scalloped by tooth marks)."""
    bkey = key + "_bitten%d" % seed
    if bkey in _MESH:
        return _MESH[bkey]
    coll = S.collection("_cutters")
    src = S.new_obj("BiteSrc", fruit_mesh(key, r, col).copy(), coll)
    cut = bpy.data.collections.new("Bite_" + bkey); coll.children.link(cut)
    d = Vector(side).normalized()
    up = Vector((0, 0, 1)); sd = up.cross(d).normalized(); up = d.cross(sd)
    rnd = random.Random(seed)
    D, R = r * (1.55 - depth), r * 0.64        # the bite's hollow: a sphere sunk into the side
    c = d * D
    fl = flesh_material()

    def sphere(name, loc, rad):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(fl)
        o = bpy.data.objects.new(name, me); cut.objects.link(o); o.location = loc
        return o
    sphere("BiteCore", c, R)
    # tooth marks: scallops round the rim where the hollow meets the skin
    x0 = (D * D + r * r - R * R) / (2 * D)
    rho = math.sqrt(max(1e-8, r * r - x0 * x0))
    n = 15
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-0.15, 0.15)) / n
        p = d * (x0 + r * 0.02) + (sd * math.cos(a) + up * math.sin(a)) * rho * 1.02
        sphere("Tooth", p, r * rnd.uniform(0.13, 0.17))
    md = src.modifiers.new("bite", "BOOLEAN"); md.operation = "DIFFERENCE"; md.solver = "EXACT"
    md.operand_type = "COLLECTION"; md.collection = cut
    try:
        md.material_mode = "TRANSFER"
    except (AttributeError, TypeError):
        pass
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(src.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.name = "Fruit_" + bkey
    if fl.name not in me.materials:
        me.materials.append(fl)
    for o in list(cut.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(cut)
    bpy.data.objects.remove(src)
    _MESH[bkey] = me
    return me


STEMS = {}          # plant name -> main stem points (world), for hanging extra trusses


RIPE = {"red": (0.32, 0.006, 0.002), "red2": (0.28, 0.01, 0.002), "orange": (0.6, 0.12, 0.01),
        "turning": (0.42, 0.3, 0.04), "green": (0.16, 0.32, 0.05)}


# ============================================================================= plant meshes
def _tube(bm, pts, radii, n=7, mat=0):
    rings = []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)]; o_ = pts[max(i - 1, 0)]
        t = (q - o_).normalized()
        u = t.cross(Vector((0.31, 0.47, 0.83))).normalized(); v = t.cross(u)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * radii[i])
                      for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            f = bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])); f.smooth = True; f.material_index = mat


def _leaflet(bm, uv, base, d, side, length, width, droop, cup, rnd, mat=1):
    """One serrated leaflet from base along direction d (side: the leaflet's width direction)."""
    up = d.cross(side).normalized()
    ns = 9
    mids, lefts, rights = [], [], []
    teeth = rnd.randint(5, 7)
    for j in range(ns + 1):
        t = j / ns
        hw = width * 0.5 * math.sin(math.pi * min(1.0, t ** 0.75)) ** 0.9
        hw *= 1 + 0.16 * (1 - abs(((t * teeth) % 1.0) * 2 - 1)) * (0.3 < t < 0.95)
        dz = -droop * t * t * length
        p = base + d * (length * t) + up * dz
        mids.append(p)
        lefts.append(p + side * hw - up * cup * hw * hw / max(1e-4, width))
        rights.append(p - side * hw - up * cup * hw * hw / max(1e-4, width))
    vm = [bm.verts.new(p) for p in mids]
    vl = [bm.verts.new(p) for p in lefts]
    vr = [bm.verts.new(p) for p in rights]
    uvs = []
    for j in range(ns):
        for (a0, a1, b1, b0), us in (((vm[j], vl[j], vl[j + 1], vm[j + 1]), (0, 0.5, 0.5, 0)),
                                     ((vr[j], vm[j], vm[j + 1], vr[j + 1]), (-0.5, 0, 0, -0.5))):
            try:
                f = bm.faces.new((a0, a1, b1, b0))
            except ValueError:
                continue
            f.smooth = True; f.material_index = mat
            vv = (j / ns, j / ns, (j + 1) / ns, (j + 1) / ns)
            for loop, uu, vvv in zip(f.loops, us, vv):
                loop[uv].uv = (uu, vvv)


def _leaf(bm, uv, at, azim, rise, size, rnd):
    """A compound tomato leaf: an arching rachis with pairs of leaflets (small ones between) and a
    terminal one."""
    d0 = Vector((math.cos(azim), math.sin(azim), 0))
    pts, n = [], 8
    for i in range(n + 1):
        t = i / n
        p = at + d0 * (size * t) + Vector((0, 0, size * (math.sin(math.radians(rise)) * t - 0.5 * t * t)))
        pts.append(p)
    _tube(bm, pts, [0.004 * (1 - 0.6 * i / n) + 0.001 for i in range(n + 1)], 5, 0)
    side0 = Vector((-d0.y, d0.x, 0))
    for k, t in enumerate((0.22, 0.42, 0.62, 0.8)):
        i = int(round(t * n)); p = pts[i]
        dirn = (pts[min(i + 1, n)] - pts[i]).normalized()
        for sg in (1, -1):
            dd = (dirn * 0.5 + side0 * sg * 0.85 + Vector((0, 0, rnd.uniform(-0.25, 0.1)))).normalized()
            sd = dd.cross(Vector((0, 0, 1))).normalized() * sg
            ln = size * rnd.uniform(0.34, 0.42) * (0.75 + 0.25 * k)
            _leaflet(bm, uv, p, dd, sd if sg > 0 else -sd, ln, ln * 0.6, rnd.uniform(0.3, 0.6), 0.3, rnd)
            if k < 3:                                   # the little leaflets between the pairs
                q = pts[i + 1] if i + 1 <= n else p
                ls = ln * 0.4
                _leaflet(bm, uv, q, (dirn * 0.3 + side0 * sg + Vector((0, 0, -0.2))).normalized(),
                         sd if sg > 0 else -sd, ls, ls * 0.6, 0.3, 0.2, rnd)
    dt = (pts[-1] - pts[-2]).normalized()
    _leaflet(bm, uv, pts[-1], dt, side0, size * 0.42, size * 0.26, 0.5, 0.3, rnd)


def plant(name, coll, base, seed, height=1.25, n_trusses=3, ripeness=("red", "red2", "orange", "turning", "green")):
    """A staked bush tomato plant rooted at base (on the soil). Returns (plant object, [fruit dicts])."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    # main stem
    pts, nn = [], 18
    lean = Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0))
    for i in range(nn + 1):
        t = i / nn
        pts.append(Vector((0, 0, height * t)) + lean * t + Vector((math.sin(i * 1.7 + seed) * 0.012, math.cos(i * 1.3 + seed) * 0.012, 0)))
    _tube(bm, pts, [0.012 * (1 - 0.55 * i / nn) + 0.003 for i in range(nn + 1)], 8, 0)
    # two side branches
    branches = []
    az_b = rnd.uniform(0, 6.28)
    for k, i0 in enumerate((3, 5, 8, 11)):
        az_b += math.radians(100 + rnd.uniform(-20, 20))
        d = Vector((math.cos(az_b), math.sin(az_b), 0))
        ln = (0.55 - 0.08 * k) * height / 1.25
        bp = [pts[i0] + d * (0.2 * j / 4) + Vector((0, 0, ln * j / 4)) for j in range(5)]
        _tube(bm, bp, [0.008 - 0.001 * j for j in range(5)], 6, 0)
        branches.append(bp)
    # leaves along the stem and the branches
    az = rnd.uniform(0, 6.28)
    for i in range(2, nn + 1):
        az += math.radians(137.5)
        sz = 0.42 * (1.0 - 0.4 * (i / nn) ** 2) * rnd.uniform(0.85, 1.1)
        _leaf(bm, uv, pts[i], az, rnd.uniform(25, 45), sz, rnd)
    for bp in branches:
        for j in (1, 2, 3, 4):
            az += math.radians(137.5)
            _leaf(bm, uv, bp[j], az, rnd.uniform(20, 40), 0.34 * rnd.uniform(0.85, 1.1), rnd)
    # trusses
    fruits = []
    nodes = [6, 9, 12][:n_trusses]
    for ti, i in enumerate(nodes):
        azt = rnd.uniform(0, 6.28)
        d = Vector((math.cos(azt), math.sin(azt), 0))
        a = pts[i]
        pp = [a, a + d * 0.06 + Vector((0, 0, 0.02)), a + d * 0.11 + Vector((0, 0, -0.01)), a + d * 0.14 + Vector((0, 0, -0.06))]
        _tube(bm, pp, [0.004, 0.0035, 0.003, 0.0028], 5, 0)
        end = pp[-1]
        n_f = rnd.randint(4, 5)
        for j in range(n_f):
            ang = azt + (j - (n_f - 1) / 2) * 1.1
            dd = Vector((math.cos(ang), math.sin(ang), 0))
            r = rnd.uniform(0.034, 0.042) * (1.0 if ti == 0 else 0.92)
            hang = end + dd * (0.03 + 0.01 * j) + Vector((0, 0, -0.035 - 0.02 * (j % 2)))
            _tube(bm, [end, end + dd * 0.015 + Vector((0, 0, -0.008)), hang + Vector((0, 0, r * 0.75))], [0.0022, 0.002, 0.0018], 4, 0)
            ripe = ripeness[min(len(ripeness) - 1, ti * 2 + (j % 2) * (1 if ti else 0))]
            fruits.append({"loc": base + hang, "r": r, "ripe": ripe, "truss": ti, "seed": seed * 10 + len(fruits),
                           "yaw": rnd.uniform(0, 6.28), "plant": name})
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(stem_material()); me.materials.append(leaf_material())
    o = S.new_obj(name, me, coll); o.location = base
    STEMS[name] = [base + p for p in pts]
    return o, fruits


def cage(name, coll, base, rings=((0.0, 0.13), (0.38, 0.19), (0.76, 0.25), (1.08, 0.29)), legs=4):
    bm = bmesh.new()
    for z, r in rings:
        t = bmesh.ops.create_circle(bm, cap_ends=False, segments=28, radius=r)
        pts = [v.co.copy() + Vector((0, 0, z)) for v in t["verts"]]
        for v in t["verts"]:
            bm.verts.remove(v)
        _tube(bm, pts + [pts[0]], [0.0035] * (len(pts) + 1), 5, 0)
    z0, r0 = rings[0]; z1, r1 = rings[-1]
    for k in range(legs):
        a = 2 * math.pi * (k + 0.5) / legs
        d = Vector((math.cos(a), math.sin(a), 0))
        _tube(bm, [d * r0 * 0.9 + Vector((0, 0, -0.25)), d * r1 + Vector((0, 0, z1))], [0.004, 0.004], 5, 0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(galv_material())
    o = S.new_obj(name, me, coll); o.location = base + Vector((0, 0, 0.05))
    return o


def fruit_object(fd, coll, name, bitten=False, bite_seed=0):
    col = RIPE[fd["ripe"]]
    key = "%s_%d" % (fd["ripe"], int(fd["r"] * 1000))
    me = bitten_mesh(key, fd["r"], col, bite_seed) if bitten else fruit_mesh(key, fd["r"], col, fd["seed"] % 7)
    o = S.new_obj(name, me, coll)
    o.location = fd["loc"]; o.rotation_euler = (0, 0, fd["yaw"])
    return o


def clear_view(o, segs, radius=0.08, spheres=()):
    """Pluck the leaflets of plant object o that come within `radius` of any sight line (world (a, b)
    segments) or inside any (centre, radius) sphere, so a camera can see through the bush."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    inv = o.matrix_world.inverted()
    segl = [(inv @ Vector(a), inv @ Vector(b)) for a, b in segs]
    sph = [(inv @ Vector(c), r) for c, r in spheres]

    def near(p):
        for a, b in segl:
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared)))
            if (a + ab * t - p).length < radius:
                return True
        return any((p - c).length < r for c, r in sph)
    bm.faces.ensure_lookup_table()
    seen, kill = set(), []
    for f in bm.faces:
        if f.index in seen or f.material_index != 1:
            continue
        isl, stack = [], [f]
        seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index == 1:
                        seen.add(h.index); stack.append(h)
        if any(near(g.calc_center_median()) for g in isl):
            kill += isl
    bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
    bm.to_mesh(o.data); bm.free()
    return len(kill)
