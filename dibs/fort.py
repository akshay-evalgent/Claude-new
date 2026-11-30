"""Everything in and around the parking spot: the shovelled banks (one of them over the hydrant), the
things you save the spot with, and the fortress (snow-block walls, gate, watchtower, ice, icicles,
flag), plus the hose spray and the ticket.

Spot (city.SPOT): x 0..6.4, y 2.8..5.0, your car parks at CAR_X facing -X (west), so its front bumper
ends beside the hydrant. Wall blocks are Geometry Nodes instances that appear at their own frame, so
the walls and the tower build up block by block, and the Melt modifier after them thaws it all.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import city as C

CAR_X = 3.4
CAR_Y = C.LANE_Y
X0, X1 = -0.75, 6.95           # wall outer faces (ends)
YS, YC = 2.45, 5.85            # street-side face, curb-side outer face
GATE = (0.3, 5.9)              # gate opening between the pillars (x)
TOWER = Vector((7.2, 2.25, 0.0))
BLOCK_H = 0.32
COURSES = 4
ICE = []                       # [(frame, value)] the walls turn from snow to ice


# ============================================================================= materials
def wall_material(name="WallSnow"):
    """Packed snow that glazes to blue-white ice (ICE keys), keeping a frost of snow on top faces."""
    m, nt, b = S._new_mat(name)
    c0, r, n = C.tex_set(nt, "snow_02", 3.5, (1.0, 1.0, 1.0), rough_mul=0.9)
    n.node.inputs["Strength"].default_value = 0.35
    c = S._mix(nt, 0.55, c0, (0.9, 0.92, 0.96))
    ice = C.keyed_value(nt, ICE or [(1, 0.0)])
    sn = C.season(nt)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    frost = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", sep.outputs[2], 0.75), 5.0, True)
    k = S._math(nt, "MULTIPLY", ice, S._math(nt, "SUBTRACT", 1.0, S._math(nt, "MULTIPLY", frost, 0.7)))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    streak = S._noise(nt, tc.outputs["Object"], 2.2, 3.0, 0.55)
    icecol = S._mix(nt, streak, (0.3, 0.55, 0.78), (0.62, 0.8, 0.93))
    col = S._mix(nt, k, c, icecol)
    wet = S._math(nt, "MINIMUM", S._math(nt, "MULTIPLY", sn, 2.5), 1.0)
    nt.links.new(S._mix(nt, wet, col, S._mix(nt, 1.0, col, (0.7, 0.72, 0.74), blend="MULTIPLY")), b.inputs["Base Color"])
    nt.links.new(S._mix(nt, S._math(nt, "MAXIMUM", k, wet), r, 0.04, kind="FLOAT"), b.inputs["Roughness"])
    nt.links.new(n, b.inputs["Normal"])
    nt.links.new(S._math(nt, "MULTIPLY", k, 0.25), b.inputs["Transmission Weight"])
    b.inputs["IOR"].default_value = 1.31
    nt.links.new(S._math(nt, "MULTIPLY", k, 1.0), b.inputs["Coat Weight"])
    b.inputs["Coat Roughness"].default_value = 0.03
    b.inputs["Subsurface Weight"].default_value = 0.12
    b.inputs["Subsurface Radius"].default_value = (0.5, 0.7, 1.0)
    b.inputs["Subsurface Scale"].default_value = 0.06
    return m


def icicle_material():
    m, nt, b = S._new_mat("Icicle")
    b.inputs["Base Color"].default_value = (0.75, 0.88, 0.97, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Transmission Weight"].default_value = 0.9
    b.inputs["IOR"].default_value = 1.31
    return m


def water_material():
    m, nt, b = S._new_mat("Water")
    b.inputs["Base Color"].default_value = (0.8, 0.9, 1.0, 1)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 0.95
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Emission Color"].default_value = (0.75, 0.85, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 0.25
    return m


def label_material(name, text, size=(1024, 512), bg=(236, 228, 210), fg=(170, 20, 18), font="OpenSans-ExtraBold.ttf",
                   lines=None, rough=0.7):
    """A painted board or a printed slip: text drawn with PIL into an image texture."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    fp = os.path.join(os.environ["QS_SCRATCH"], "..", "fonts", font)
    if lines is None:
        lines = [(text, 0.5, 0.62, fg)]
    for txt, yf, hf, col in lines:
        f_ = ImageFont.truetype(fp, int(size[1] * hf))
        l, t, r, bt = d.textbbox((0, 0), txt, font=f_)
        d.text(((size[0] - (r - l)) / 2 - l, size[1] * yf - (bt + t) / 2), txt, font=f_, fill=col)
    path = os.path.join(os.environ["QS_SCRATCH"], "gen", name + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    m, nt, b = S._new_mat(name)
    t = S._tex(nt, path)
    uv = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(uv.outputs["UV"], t.inputs[0])
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m


# ============================================================================= helpers
def quad_uv(name, w, h, mat, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(mat)
    return S.new_obj(name, me, coll)


def key_vis(objs, frames_on):
    """hide_render keys: visible only inside the [a, b] frame ranges in frames_on."""
    edges = sorted({1} | {a for a, b in frames_on} | {b + 1 for a, b in frames_on})
    for o in objs:
        for fr in edges:
            o.hide_render = not any(a <= fr <= b for a, b in frames_on)
            o.keyframe_insert("hide_render", frame=fr)
        for fc in _fcurves(o):
            if fc.data_path == "hide_render":
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"


def _fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and len(act.fcurves):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out += list(bag.fcurves)
    return out


def key_tf(o, keys, interp="BEZIER"):
    """keys: [(frame, loc, rot_euler_deg or None)]"""
    for fr, loc, rot in keys:
        o.location = loc; o.keyframe_insert("location", frame=fr)
        if rot is not None:
            o.rotation_euler = [math.radians(a) for a in rot]; o.keyframe_insert("rotation_euler", frame=fr)
    for fc in _fcurves(o):
        if fc.data_path in ("location", "rotation_euler"):
            for k in fc.keyframe_points:
                k.interpolation = interp


# ============================================================================= banks around the spot
def spot_banks(M, coll, clue_frame):
    """The shovelled snow: a big bank along the curb (over the hydrant, whose cap pokes out until a
    shovelful lands on it at clue_frame) and piles at both ends of the spot."""
    hx = C.HYDRANT.x
    out = {}
    out["curb_a"] = C.bank("SpotBankA", [(X0 - 0.2, 5.45), (hx - 0.32, 5.55)], M, coll, 1.9, 1.35, seed=21)
    out["curb_b"] = C.bank("SpotBankB", [(hx + 0.32, 5.55), (X1 + 0.2, 5.45)], M, coll, 1.9, 1.3, seed=22)
    out["curb_m"] = C.bank("SpotBankM", [(hx - 0.75, 5.58), (hx + 0.75, 5.58)], M, coll, 1.7, 1.12, seed=23)
    out["end_w"] = C.bank("SpotPileW", [(X0 - 0.05, 2.7), (X0 + 0.05, 4.8)], M, coll, 1.3, 0.6, seed=24)
    out["end_e"] = C.bank("SpotPileE", [(X1 - 0.05, 2.7), (X1 + 0.05, 4.8)], M, coll, 1.3, 0.6, seed=25)
    # the shovelful that buries the hydrant cap
    bm = bmesh.new()
    rnd = random.Random(5)
    for i in range(5):
        r = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rnd.uniform(0.16, 0.24))
        off = Vector((rnd.uniform(-0.18, 0.18), rnd.uniform(-0.12, 0.12), rnd.uniform(0.0, 0.08)))
        for v in r["verts"]:
            v.co = v.co * Vector((1.0, 1.0, 0.7)) + off
    me = bpy.data.meshes.new("Clump"); bm.to_mesh(me); bm.free(); me.materials.append(M["snow"])
    for p in me.polygons:
        p.use_smooth = True
    clump = S.new_obj("Clump", me, coll)
    C.lumpy(clump, 0.04, 0.2, 1)
    C.add_melt(clump, -0.3, shrink=0.3, scale=3.0)
    out["clump"] = clump
    return out


def dig_fill(M, coll, a, b):
    """The blizzard's snow in the spot around your car (a soft blanket, rounded at its edges), dug away
    (squashed flat) from frame a to b."""
    from mathutils import noise
    x0, x1, y0, y1 = C.SPOT[0] - 0.1, C.SPOT[1] + 0.1, C.SPOT[2] - 0.35, C.SPOT[3] - 0.02
    nx, ny = 56, 22
    vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            e = min(1.0, (x - x0) / 0.45, (x1 - x) / 0.45, (y - y0) / 0.5, (y1 - y) / 0.15)
            h = 0.36 * math.sin(0.5 * math.pi * max(0.0, e)) * (0.9 + 0.15 * noise.noise(Vector((x * 0.8, y * 0.8, 3.0))))
            vs.append((x, y, max(-0.02, h)))
    for j in range(ny):
        for i in range(nx):
            k = j * (nx + 1) + i
            fs.append((k, k + 1, k + nx + 2, k + nx + 1))
    o = C.mesh_from("DigFill", vs, fs, [M["snow"]], coll=coll, smooth=True)
    C.lumpy(o, 0.04, 0.4, 0)
    C.add_melt(o, -0.02, a, b, shrink=0.0, scale=0.9)
    return o


# ============================================================================= props
def cone(M, coll, name="Cone"):
    """A traffic cone: orange, two reflective white bands, black square base."""
    org = S.flat("ConeOrange", (0.9, 0.18, 0.02), 0.45)
    wht = S.flat("ConeWhite", (0.85, 0.85, 0.85), 0.25, 0.3)
    blk = S.flat("ConeBase", (0.02, 0.02, 0.02), 0.7)
    bm = bmesh.new()
    prof = [(0.0, 0.17), (0.71, 0.03)]
    segs = 24
    rings = []
    zs = [0.04 + 0.67 * i / 12 for i in range(13)]
    for z in zs:
        r = 0.16 - (0.16 - 0.03) * (z - 0.04) / 0.67
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    faces = []
    for i in range(len(rings) - 1):
        zc = (zs[i] + zs[i + 1]) / 2
        mi = 1 if (0.3 < zc < 0.4 or 0.48 < zc < 0.56) else 0
        for k in range(segs):
            f_ = bm.faces.new((rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]))
            f_.material_index = mi
    top = bm.faces.new(rings[-1]); top.material_index = 0
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in (org, wht, blk):
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj(name, me, coll)
    base = S.box(name + "Base", (-0.19, -0.19, 0), (0.19, 0.19, 0.04), blk, coll, bevel=0.01)
    base.parent = o
    return o


def shovel(coll, name="Shovel"):
    """A snow shovel: wooden shaft, black D-grip, blue plastic blade. Origin at the grip, shaft along -Z."""
    wood = S.flat("ShovelShaft", (0.45, 0.32, 0.18), 0.5)
    blk = S.flat("ShovelGrip", (0.02, 0.02, 0.02), 0.5)
    blue = S.flat("ShovelBlade", (0.03, 0.12, 0.45), 0.4)
    root = bpy.data.objects.new(name, None); S.link(root, coll)
    sh = S.box(name + "Shaft", (-0.016, -0.016, -1.18), (0.016, 0.016, -0.08), wood, coll); sh.parent = root
    g = S.box(name + "Grip", (-0.07, -0.015, -0.1), (0.07, 0.015, 0.03), blk, coll, bevel=0.012); g.parent = root
    bl = S.box(name + "Blade", (-0.26, -0.02, -1.5), (0.26, 0.02, -1.15), blue, coll, bevel=0.01); bl.parent = root
    bl.rotation_euler = (math.radians(18), 0, 0)
    lip = S.box(name + "Lip", (-0.26, -0.12, -1.52), (0.26, 0.0, -1.49), blue, coll); lip.parent = root
    return root


def model_props(coll):
    out = {}
    out["chair"] = C.model("plastic_monobloc_chair_01", coll, (0, 0, -30), 0, 1.0)
    out["table"] = C.model("WoodenTable_01", coll, (0, 0, -30), 0, 0.9)
    out["couch"] = C.model("sofa_03", coll, (0, 0, -30), 0, 0.82)
    h = C.model("fire_hydrant", coll, C.HYDRANT, 0, 1.0)
    for o in h.children_recursive:
        if "aged" in o.name:
            o.hide_render = True; o.hide_viewport = True
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in h.children_recursive if o.type == "MESH" and not o.hide_render for c in o.bound_box]
    ctr = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(2)] + [min(p.z for p in pts)])
    h.location += Vector((C.HYDRANT.x, C.HYDRANT.y, C.HYDRANT.z)) - ctr
    out["hydrant"] = h
    return out


# ============================================================================= the fortress
def block_group():
    """Geometry Nodes: points (with attributes t = frame the block appears, size, yaw) -> snow blocks
    that pop in over 3 frames, softened and lumpy."""
    ng = bpy.data.node_groups.get("SnowBlocks")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("SnowBlocks", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def m(op, a, b=None):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n_.inputs[i].default_value = v
            else:
                L.new(v, n_.inputs[i])
        return n_.outputs[0]

    def attr(name, kind="FLOAT"):
        a = N.new("GeometryNodeInputNamedAttribute"); a.data_type = kind; a.inputs["Name"].default_value = name
        return a.outputs["Attribute"]
    st = N.new("GeometryNodeInputSceneTime")
    grow = m("MINIMUM", m("MAXIMUM", m("DIVIDE", m("SUBTRACT", st.outputs["Frame"], attr("t")), 3.0), 0.0), 1.0)
    keep = m("GREATER_THAN", grow, 0.001)
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    L.new(gi.outputs[0], dele.inputs["Geometry"]); L.new(m("SUBTRACT", 1.0, keep), dele.inputs["Selection"])
    cube = N.new("GeometryNodeMeshCube")
    cube.inputs["Size"].default_value = (1.0, 1.0, 1.0)
    for k in ("Vertices X", "Vertices Y", "Vertices Z"):
        cube.inputs[k].default_value = 3
    tr = N.new("GeometryNodeTransform"); L.new(cube.outputs["Mesh"], tr.inputs["Geometry"])
    tr.inputs["Translation"].default_value = (0, 0, 0.5)
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(dele.outputs[0], iop.inputs["Points"]); L.new(tr.outputs[0], iop.inputs["Instance"])
    size = attr("size", "FLOAT_VECTOR")
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
    L.new(size, sc.inputs[0]); L.new(m("ADD", 0.25, m("MULTIPLY", grow, 0.75)), sc.inputs["Scale"])
    L.new(sc.outputs[0], iop.inputs["Scale"])
    rot = N.new("ShaderNodeCombineXYZ"); L.new(attr("yaw"), rot.inputs[2])
    L.new(rot.outputs[0], iop.inputs["Rotation"])
    real = N.new("GeometryNodeRealizeInstances"); L.new(iop.outputs[0], real.inputs[0])
    pos = N.new("GeometryNodeInputPosition"); nrm = N.new("GeometryNodeInputNormal")
    nz = N.new("ShaderNodeTexNoise"); L.new(pos.outputs[0], nz.inputs["Vector"]); nz.inputs["Scale"].default_value = 6.0
    off = N.new("ShaderNodeVectorMath"); off.operation = "SCALE"
    L.new(nrm.outputs[0], off.inputs[0]); L.new(m("MULTIPLY", m("SUBTRACT", nz.outputs["Fac"], 0.5), 0.03), off.inputs["Scale"])
    sp = N.new("GeometryNodeSetPosition"); L.new(real.outputs[0], sp.inputs["Geometry"]); L.new(off.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs[0], go.inputs[0])
    return ng


def block_object(name, blocks, mat, coll):
    """blocks: [(centre_bottom (x,y,z), size (sx,sy,sz), yaw, t)] -> one object built by SnowBlocks."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(b[0]) for b in blocks], [], [])
    a = me.attributes.new("t", "FLOAT", "POINT"); a.data.foreach_set("value", [float(b[3]) for b in blocks])
    a = me.attributes.new("yaw", "FLOAT", "POINT"); a.data.foreach_set("value", [float(b[2]) for b in blocks])
    a = me.attributes.new("size", "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", [c for b in blocks for c in b[1]])
    me.materials.append(mat)
    o = S.new_obj(name, me, coll)
    md = o.modifiers.new("Blocks", "NODES"); md.node_group = block_group()
    sm = o.modifiers.new("SetMat", "NODES")
    sm.node_group = _set_mat_group(mat)
    return o


def _set_mat_group(mat):
    ng = bpy.data.node_groups.get("SetMat_" + mat.name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new("SetMat_" + mat.name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    s_ = ng.nodes.new("GeometryNodeSetMaterial"); s_.inputs["Material"].default_value = mat
    ng.links.new(gi.outputs[0], s_.inputs["Geometry"]); ng.links.new(s_.outputs[0], go.inputs[0])
    return ng


def wall_blocks(t0, t1, seed=0):
    """Block layout of the walls (curb side two blocks thick over the bank, ends, gate pillars),
    coursed with staggered joints, merlons on top; t runs course by course from t0 to t1."""
    rnd = random.Random(seed)
    runs = []   # (start (x,y), end (x,y), thickness)
    th = 0.45
    runs.append(((X0, YC - th / 2), (X1 - 0.05, YC - th / 2), th))
    runs.append(((X0, YC - th * 1.5), (X1 - 0.05, YC - th * 1.5), th))
    runs.append(((X0 + th / 2, YS + 0.05), (X0 + th / 2, YC - th * 2), th))
    runs.append(((X1 - th / 2, YS + 0.05), (X1 - th / 2, YC - th * 2), th))
    runs.append(((X0 + th, YS + th / 2), (GATE[0], YS + th / 2), th))
    runs.append(((GATE[1], YS + th / 2), (X1 - th, YS + th / 2), th))
    blocks = []
    n_c = COURSES + 1
    for c in range(n_c):
        for ri, (a, b, th_) in enumerate(runs):
            a, b = Vector(a), Vector(b)
            L = (b - a).length
            d = (b - a).normalized()
            yaw = math.atan2(d.y, d.x)
            bl = 0.62
            off = (bl / 2) * (c % 2)
            xs = [0.0] + [off + bl * k for k in range(1, int(L / bl) + 2) if off + bl * k < L] + [L]
            xs = sorted(set(round(x, 4) for x in xs))
            for k, (u0, u1) in enumerate(zip(xs, xs[1:])):
                if u1 - u0 < 0.12:
                    continue
                if c == n_c - 1 and k % 2 == 1:
                    continue          # crenellations: every other block on the top course
                cu = (u0 + u1) / 2
                p = a + d * cu
                z = (c * BLOCK_H) + (0.0 if ri > 1 else 0.0)
                frac = (c + cu / max(L, 1e-3)) / n_c
                t = t0 + (t1 - t0) * frac + rnd.uniform(-1.5, 1.5)
                j = rnd.uniform(-1, 1)
                blocks.append(((p.x + rnd.uniform(-0.015, 0.015), p.y + rnd.uniform(-0.02, 0.02), (z + 0.08 if ri < 2 else z) + rnd.uniform(-0.01, 0.01)),
                               ((u1 - u0) * rnd.uniform(0.94, 0.99), th_ * rnd.uniform(0.92, 0.98), BLOCK_H * rnd.uniform(0.92, 1.0)),
                               yaw + math.radians(2.5 * j), t))
    return blocks


def tower_blocks(t0, t1, rings=11, r=0.85, seed=1):
    rnd = random.Random(seed)
    blocks = []
    n = 9
    for k in range(rings + 1):
        for i in range(n):
            if k == rings and i % 2:
                continue
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / n
            p = TOWER + Vector((r * math.cos(a), r * math.sin(a), k * BLOCK_H))
            t = t0 + (t1 - t0) * (k + i / n) / (rings + 1) + rnd.uniform(-0.5, 0.5)
            blocks.append(((p.x, p.y, p.z + rnd.uniform(-0.01, 0.01)), (0.42 * rnd.uniform(0.93, 1.0), 2 * math.pi * r / n * rnd.uniform(0.97, 1.03),
                                                                         BLOCK_H * rnd.uniform(0.92, 1.0)), a + math.radians(rnd.uniform(-3, 3)), t))
    return blocks


def tower_core(M, coll, mat):
    """The tower's inside (so it reads solid from above) with a snow floor at the top."""
    bm = bmesh.new()
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=0.7, radius2=0.7, depth=11 * BLOCK_H)
    bmesh.ops.translate(bm, verts=r["verts"], vec=Vector((TOWER.x, TOWER.y, 11 * BLOCK_H / 2)))
    me = bpy.data.meshes.new("TowerCore"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = S.new_obj("TowerCore", me, coll)
    return o


def gate(M, coll):
    """Two plank leaves hinged on the pillars, cross-braced, with the painted DIBS board."""
    wood = C.pbr("GateWood", "fine_grained_wood", 0.8, (1.25, 1.05, 0.8))
    sign = label_material("DibsSign", "DIBS", (1024, 384), bg=(232, 226, 208), fg=(185, 24, 20))
    leaves = []
    W = (GATE[1] - GATE[0]) / 2
    for side in (0, 1):
        hinge = bpy.data.objects.new(f"GateHinge{side}", None); S.link(hinge, coll)
        hx = GATE[0] if side == 0 else GATE[1]
        hinge.location = (hx, YS + 0.12, 0.05)
        sg = 1 if side == 0 else -1
        bx = []
        n = 9
        for i in range(n):
            u0 = W * i / n + 0.01; u1 = W * (i + 1) / n - 0.01
            if sg < 0:
                u0, u1 = -u1, -u0
            bx.append(((u0, -0.03, 0.05), (u1, 0.03, 1.25 + 0.04 * math.sin(i * 1.7)), 0))
        for z in (0.3, 1.0):
            bx.append(((min(0, sg * W), -0.07, z), (max(0, sg * W), -0.03, z + 0.12), 0))
        lv = C.boxes(f"GateLeaf{side}", bx, [wood], coll)
        lv.parent = hinge
        leaves.append(hinge)
    board = quad_uv("DibsBoard", 1.5, 0.56, sign, coll)
    board.parent = leaves[0]
    board.location = (W - 0.85, -0.085, 0.72)
    back = S.box("DibsBoardBack", (-0.77, 0.006, -0.3), (0.77, 0.03, 0.3), wood, coll); back.parent = board
    return leaves, board


def flag(coll, top):
    """An orange pennant on a pole on the tower; it waves (Geometry Nodes, scene time)."""
    pole_m = S.flat("FlagPole", (0.5, 0.5, 0.5), 0.3, 1.0)
    cloth = S.flat("FlagCloth", (0.95, 0.32, 0.03), 0.6)
    cloth.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.4
    pole = S.box("FlagPole", (-0.02, -0.02, 0), (0.02, 0.02, 1.6), pole_m, coll)
    pole.location = top
    nx, ny = 16, 6
    vs = [(0.9 * i / nx, 0, 0.55 * (j / ny - 0.5) * (1 - 0.85 * i / nx)) for j in range(ny + 1) for i in range(nx + 1)]
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new("Flag"); me.from_pydata(vs, [], fs); me.materials.append(cloth)
    for p in me.polygons:
        p.use_smooth = True
    fl = S.new_obj("Flag", me, coll); fl.parent = pole; fl.location = (0.02, 0, 1.3)
    ng = bpy.data.node_groups.new("Wave", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    st = N.new("GeometryNodeInputSceneTime"); pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sep.inputs[0])

    def mm(op, a, b):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n_.inputs[i].default_value = v
            else:
                L.new(v, n_.inputs[i])
        return n_.outputs[0]
    ph = mm("SUBTRACT", mm("MULTIPLY", sep.outputs[0], 7.0), mm("MULTIPLY", st.outputs["Seconds"], 9.0))
    yoff = mm("MULTIPLY", mm("SINE", ph, 0), mm("MULTIPLY", sep.outputs[0], 0.16))
    comb = N.new("ShaderNodeCombineXYZ"); L.new(yoff, comb.inputs[1])
    sp = N.new("GeometryNodeSetPosition"); L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(comb.outputs[0], sp.inputs["Offset"])
    L.new(sp.outputs[0], go.inputs[0])
    md = fl.modifiers.new("Wave", "NODES"); md.node_group = ng
    return pole, fl


def icicles(coll, mat, seed=3):
    """Icicles hanging from the outer top edges of the walls (street side and ends) and the tower."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    top = COURSES * BLOCK_H + 0.08
    edges = [((X0 + 0.45, YS - 0.02), (GATE[0] - 0.05, YS - 0.02)), ((GATE[1] + 0.05, YS - 0.02), (X1 - 0.45, YS - 0.02)),
             ((X0 - 0.02, YS + 0.1), (X0 - 0.02, YC - 0.1)), ((X1 + 0.02, YS + 0.1), (X1 + 0.02, YC - 0.1))]
    for a, b in edges:
        a, b = Vector((*a, 0)), Vector((*b, 0))
        n = int((b - a).length / 0.09)
        for i in range(n):
            if rnd.random() < 0.3:
                continue
            p = a.lerp(b, (i + rnd.random() * 0.6) / n)
            L = rnd.uniform(0.06, 0.32) * (1.0 if rnd.random() < 0.8 else 1.6)
            r = rnd.uniform(0.012, 0.03)
            c = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0, radius2=r, depth=L)
            z = top - 0.02 - L / 2 + rnd.uniform(-0.04, 0.02)
            bmesh.ops.translate(bm, verts=c["verts"], vec=Vector((p.x, p.y, z)))
    for k in range(40):
        a = 2 * math.pi * k / 40 + rnd.uniform(0, 0.1)
        rr = 0.85 + 0.23
        L = rnd.uniform(0.08, 0.4); r = rnd.uniform(0.012, 0.03)
        c = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0, radius2=r, depth=L)
        bmesh.ops.translate(bm, verts=c["verts"], vec=Vector((TOWER.x + rr * math.cos(a), TOWER.y + rr * math.sin(a), 11 * BLOCK_H - L / 2)))
    me = bpy.data.meshes.new("Icicles"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    return S.new_obj("Icicles", me, coll)


def spray(coll, nozzle, target, mat, f0, f1, n=900, seed=2):
    """The hose spray: droplets streaming along a falling arc from `nozzle` (an object) to `target`
    and splashing there, keyed by scene time (Geometry Nodes)."""
    rnd = random.Random(seed)
    me = bpy.data.meshes.new("Spray")
    me.from_pydata([(0, 0, 0)] * n, [], [])
    a = me.attributes.new("u0", "FLOAT", "POINT"); a.data.foreach_set("value", [rnd.random() for _ in range(n)])
    a = me.attributes.new("jx", "FLOAT", "POINT"); a.data.foreach_set("value", [rnd.gauss(0, 1) for _ in range(n)])
    a = me.attributes.new("jy", "FLOAT", "POINT"); a.data.foreach_set("value", [rnd.gauss(0, 1) for _ in range(n)])
    me.materials.append(mat)
    o = S.new_obj("Spray", me, coll)
    ng = bpy.data.node_groups.new("Spray", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Nozzle", in_out="INPUT", socket_type="NodeSocketObject")
    I.new_socket("Target", in_out="INPUT", socket_type="NodeSocketObject")
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def mm(op, a, b=None):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n_.inputs[i].default_value = v
            else:
                L.new(v, n_.inputs[i])
        return n_.outputs[0]

    def attr(name):
        a_ = N.new("GeometryNodeInputNamedAttribute"); a_.data_type = "FLOAT"; a_.inputs["Name"].default_value = name
        return a_.outputs["Attribute"]
    st = N.new("GeometryNodeInputSceneTime")
    oa = N.new("GeometryNodeObjectInfo"); oa.transform_space = "RELATIVE"; L.new(gi.outputs["Nozzle"], oa.inputs["Object"])
    ob = N.new("GeometryNodeObjectInfo"); ob.transform_space = "RELATIVE"; L.new(gi.outputs["Target"], ob.inputs["Object"])
    u = mm("FRACT", mm("ADD", attr("u0"), mm("MULTIPLY", st.outputs["Seconds"], 1.6)))
    pa = N.new("ShaderNodeSeparateXYZ"); L.new(oa.outputs["Location"], pa.inputs[0])
    pb = N.new("ShaderNodeSeparateXYZ"); L.new(ob.outputs["Location"], pb.inputs[0])
    spread = mm("MULTIPLY", u, 0.12)
    x = mm("ADD", mm("ADD", pa.outputs[0], mm("MULTIPLY", mm("SUBTRACT", pb.outputs[0], pa.outputs[0]), u)), mm("MULTIPLY", attr("jx"), spread))
    y = mm("ADD", mm("ADD", pa.outputs[1], mm("MULTIPLY", mm("SUBTRACT", pb.outputs[1], pa.outputs[1]), u)), mm("MULTIPLY", attr("jy"), spread))
    arc = mm("MULTIPLY", mm("MULTIPLY", u, mm("SUBTRACT", 1.0, u)), 2.2)
    z = mm("ADD", mm("ADD", pa.outputs[2], mm("MULTIPLY", mm("SUBTRACT", pb.outputs[2], pa.outputs[2]), u)), arc)
    comb = N.new("ShaderNodeCombineXYZ"); L.new(x, comb.inputs[0]); L.new(y, comb.inputs[1]); L.new(z, comb.inputs[2])
    sp = N.new("GeometryNodeSetPosition"); L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(comb.outputs[0], sp.inputs["Position"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.011; ico.inputs["Subdivisions"].default_value = 1
    iop = N.new("GeometryNodeInstanceOnPoints"); L.new(sp.outputs[0], iop.inputs["Points"]); L.new(ico.outputs["Mesh"], iop.inputs["Instance"])
    L.new(mm("ADD", 0.6, mm("MULTIPLY", u, 1.2)), iop.inputs["Scale"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    L.new(iop.outputs[0], sm.inputs["Geometry"]); L.new(sm.outputs[0], go.inputs[0])
    md = o.modifiers.new("Spray", "NODES"); md.node_group = ng
    ids = {it.name: it.identifier for it in ng.interface.items_tree if it.in_out == "INPUT"}
    C.gn_input(md, ids["Nozzle"], nozzle); C.gn_input(md, ids["Target"], target)
    key_vis([o], [(f0, f1)])
    return o


def ticket_material():
    return label_material("Ticket", "", (600, 1000), bg=(246, 244, 236), fg=(20, 20, 20), lines=[
        ("CITY OF", 0.07, 0.035, (60, 60, 60)), ("PARKING VIOLATION", 0.14, 0.055, (20, 20, 20)),
        ("FIRE HYDRANT", 0.42, 0.085, (190, 20, 18)), ("WITHIN 15 FT", 0.52, 0.05, (20, 20, 20)),
        ("FINE  $150", 0.72, 0.075, (20, 20, 20)), ("- - - - - - - - - - -", 0.85, 0.04, (120, 120, 120))], rough=0.8)


def ticket(coll):
    t = quad_uv("Ticket", 0.14, 0.235, ticket_material(), coll)
    return t


def load(M, coll):
    """A shovelful of snow (sits on the blade)."""
    bm = bmesh.new()
    rnd = random.Random(8)
    for i in range(4):
        r = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rnd.uniform(0.09, 0.13))
        off = Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.04, 0.04), rnd.uniform(-0.05, 0.05)))
        for v in r["verts"]:
            v.co = v.co * Vector((1.0, 0.55, 1.0)) + off
    me = bpy.data.meshes.new("Load"); bm.to_mesh(me); bm.free(); me.materials.append(M["snow"])
    for p in me.polygons:
        p.use_smooth = True
    return S.new_obj("Load", me, coll)


def nozzle(coll):
    """A brass hose nozzle; origin at the tip, pointing along local +Z."""
    brass = S.flat("NozzleBrass", (0.75, 0.5, 0.18), 0.25, 1.0)
    rub = S.flat("NozzleGrip", (0.03, 0.03, 0.03), 0.6)
    root = bpy.data.objects.new("Nozzle", None); S.link(root, coll)
    bm = bmesh.new()
    r = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.022, radius2=0.012, depth=0.12)
    bmesh.ops.translate(bm, verts=r["verts"], vec=Vector((0, 0, -0.06)))
    me = bpy.data.meshes.new("NozzleBody"); bm.to_mesh(me); bm.free(); me.materials.append(brass)
    b = S.new_obj("NozzleBody", me, coll); b.parent = root
    g = S.box("NozzleGripBody", (-0.024, -0.024, -0.24), (0.024, 0.024, -0.12), rub, coll, bevel=0.01); g.parent = root
    return root


def hose(coll, noz, path):
    """A garden hose from the nozzle along `path` (world points), its first point hooked to the nozzle."""
    cu = bpy.data.curves.new("Hose", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.013; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(path) - 1)
    for bp, p in zip(sp.bezier_points, path):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new("Hose", cu); S.link(o, coll)
    cu.materials.append(S.flat("HoseGreen", (0.05, 0.25, 0.06), 0.4))
    hk = o.modifiers.new("Hook", "HOOK"); hk.object = noz
    hk.vertex_indices_set([0, 1, 2])
    bpy.context.view_layer.update()
    hk.matrix_inverse = noz.matrix_world.inverted()
    return o
