"""The defences, in the order you add them: a picket fence with a gate, a scarecrow, a motion light,
oscillating sprinklers, a moat (dug in yard.ground), a cinder-block wall, a bank-vault door in a steel
portal, lasers and the security cameras. Each builder returns its objects; scene.py keys when they show.

Things that pop into place (pickets, wall blocks) are points carrying t (the frame they appear), yaw and
size, instanced by the PopIn Geometry Nodes group: each grows up out of the ground over a few frames."""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import plants as PL
import yard as Y


# ============================================================================= animation helpers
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


def gn_input(md, ident, value):
    try:
        getattr(md.properties.inputs, ident).value = value
    except AttributeError:
        md[ident] = value


def protos():
    c = S.collection("_protos")
    c.hide_render = True
    return c


def mesh_obj(name, bm, mats, coll, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return S.new_obj(name, me, coll)


def add_box(bm, mn, mx, mi=0, bevel=0.0):
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r["verts"]
    for v in vs:
        v.co = Vector(((mn[0] + mx[0]) / 2 + v.co.x * (mx[0] - mn[0]), (mn[1] + mx[1]) / 2 + v.co.y * (mx[1] - mn[1]),
                       (mn[2] + mx[2]) / 2 + v.co.z * (mx[2] - mn[2])))
    fs = list({f for v in vs for f in v.link_faces})
    for f in fs:
        f.material_index = mi
    if bevel:
        es = list({e for f in fs for e in f.edges})
        bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=2, affect="EDGES", profile=0.5)
    return vs


def add_cyl(bm, p0, p1, r0, r1=None, seg=16, mi=0, caps=True):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    res = bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r0, radius2=r1 if r1 is not None else r0, depth=d.length)
    q = d.normalized().to_track_quat("Z", "Y")
    mat = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat, verts=res["verts"])
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mi
        f.smooth = True
    return res["verts"]


# ============================================================================= materials
def materials(M):
    M["post"] = S.pbr("Post", "fine_grained_wood", 0.6, (1.3, 1.1, 0.9))
    m, nt, b = S._new_mat("Steel")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (60.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n = S._noise(nt, mp.outputs[0], 1.0, 6.0, 0.6)
    nt.links.new(S._mix(nt, n, (0.5, 0.51, 0.53), (0.66, 0.67, 0.69)), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0
    nt.links.new(S._math(nt, "ADD", 0.2, S._math(nt, "MULTIPLY", n, 0.18)), b.inputs["Roughness"])
    M["steel"] = m
    M["chrome"] = S.flat("Chrome", (0.8, 0.8, 0.82), 0.12, 1.0)
    M["darksteel"] = S.flat("DarkSteel", (0.12, 0.12, 0.13), 0.35, 1.0)
    M["black"] = S.flat("BlackPlastic", (0.015, 0.015, 0.016), 0.4)
    M["hessian"] = S.pbr("Hessian", "hessian_230", 0.35, (1.0, 0.95, 0.85))
    M["shirt"] = shirt_material()
    M["straw"] = straw_material()
    M["denim"] = S.pbr("Denim", "hessian_230", 0.25, (0.25, 0.35, 0.6))
    M["paint_black"] = S.flat("StitchBlack", (0.01, 0.01, 0.01), 0.7)
    M["rope"] = S.flat("Rope", (0.22, 0.15, 0.07), 0.85)
    M["laser"] = Y.emit_mat("Laser", (1.0, 0.02, 0.01), 60.0)
    m, nt, b = S._new_mat("LaserHalo")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.05, 0.02, 1); em.inputs["Strength"].default_value = 2.5
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.4
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(S._math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"]), mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    M["laser_halo"] = m
    M["led_red"] = Y.emit_mat("LedRed", (1.0, 0.03, 0.02), 40.0)
    M["led_green"] = Y.emit_mat("LedGreen", (0.1, 1.0, 0.25), 6.0)
    M["keypad"] = S.flat("KeypadKeys", (0.55, 0.56, 0.58), 0.3, 1.0)
    M["lens_on"] = Y.emit_mat("FloodLens", (1.0, 0.92, 0.78), 0.0)
    M["droplet"] = droplet_material()
    M["mortar"] = S.pbr("Mortar", "rough_concrete", 0.5, (0.52, 0.52, 0.5))
    M["yellow"] = S.flat("WarnYellow", (0.75, 0.52, 0.02), 0.4)
    return M


def shirt_material():
    m, nt, b = S._new_mat("ScarecrowShirt")
    d = os.path.join(Y.A, "tex", "gingham_check")
    mp, _ = S._mapping(nt, 0.22)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Hue"].default_value = 0.11; hs.inputs["Saturation"].default_value = 2.8; hs.inputs["Value"].default_value = 0.9
    nt.links.new(diff.outputs["Color"], hs.inputs["Color"])
    nt.links.new(hs.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Sheen Weight"].default_value = 0.4
    return m


def straw_material():
    m, nt, b = S._new_mat("Straw")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (40.0, 40.0, 3.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n = S._noise(nt, mp.outputs[0], 1.0, 3.0, 0.6)
    col = S._ramp(nt, n, [(0.3, (0.38, 0.26, 0.08)), (0.55, (0.62, 0.46, 0.16)), (0.8, (0.78, 0.62, 0.28))])
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    return m


def droplet_material():
    m, nt, b = S._new_mat("Droplet")
    b.inputs["Base Color"].default_value = (0.85, 0.93, 1.0, 1)
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 0.92
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Emission Color"].default_value = (0.75, 0.85, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 0.12
    return m


# ============================================================================= pop-in instancing
def popin_group():
    """Points (t, yaw, size) instance the object given as the modifier's Proto input; each grows up out
    of the ground over 4 frames from frame t (scale z eases 0 -> 1, x/y from 0.6)."""
    ng = bpy.data.node_groups.get("PopIn")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("PopIn", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Proto", in_out="INPUT", socket_type="NodeSocketObject")
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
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
    grow = m("MINIMUM", m("MAXIMUM", m("DIVIDE", m("SUBTRACT", st.outputs["Frame"], attr("t")), 4.0), 0.0), 1.0)
    keep = m("GREATER_THAN", grow, 0.001)
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    L.new(gi.outputs[0], dele.inputs["Geometry"]); L.new(m("SUBTRACT", 1.0, keep), dele.inputs["Selection"])
    oi = N.new("GeometryNodeObjectInfo"); oi.transform_space = "ORIGINAL"
    L.new(gi.outputs["Proto"], oi.inputs["Object"])
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(dele.outputs[0], iop.inputs["Points"]); L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
    ease = m("ADD", grow, m("MULTIPLY", m("SINE", m("MULTIPLY", grow, math.pi)), 0.3))
    ease = m("MINIMUM", ease, 1.08)
    sxy = m("ADD", 0.6, m("MULTIPLY", grow, 0.4))
    sv = N.new("ShaderNodeCombineXYZ")
    L.new(sxy, sv.inputs[0]); L.new(sxy, sv.inputs[1]); L.new(ease, sv.inputs[2])
    mul = N.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"
    L.new(attr("size", "FLOAT_VECTOR"), mul.inputs[0]); L.new(sv.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], iop.inputs["Scale"])
    rot = N.new("ShaderNodeCombineXYZ"); L.new(attr("yaw"), rot.inputs[2])
    L.new(rot.outputs[0], iop.inputs["Rotation"])
    L.new(iop.outputs[0], go.inputs[0])
    return ng


def popin_object(name, items, proto, coll):
    """items: [(base point, size (sx,sy,sz), yaw, t)] -> one object instancing proto on them."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(b[0]) for b in items], [], [])
    a = me.attributes.new("t", "FLOAT", "POINT"); a.data.foreach_set("value", [float(b[3]) for b in items])
    a = me.attributes.new("yaw", "FLOAT", "POINT"); a.data.foreach_set("value", [float(b[2]) for b in items])
    a = me.attributes.new("size", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for b in items for c in b[1]])
    o = S.new_obj(name, me, coll)
    md = o.modifiers.new("PopIn", "NODES"); md.node_group = popin_group()
    ids = {it.name: it.identifier for it in md.node_group.interface.items_tree if it.in_out == "INPUT"}
    gn_input(md, ids["Proto"], proto)
    return o


# ============================================================================= picket fence + gate
PICKET_H, PICKET_W, PICKET_T, PICKET_GAP = 0.95, 0.075, 0.02, 0.135


def picket_proto(M):
    bm = bmesh.new()
    w, t, h = PICKET_W, PICKET_T, PICKET_H
    tip = 0.06
    prof = [(-w / 2, 0), (w / 2, 0), (w / 2, h - tip), (0, h), (-w / 2, h - tip)]
    front = [bm.verts.new((x, -t / 2, z)) for x, z in prof]
    back = [bm.verts.new((x, t / 2, z)) for x, z in prof]
    bm.faces.new(front[::-1]); bm.faces.new(back)
    n = len(prof)
    for i in range(n):
        bm.faces.new((front[i], front[(i + 1) % n], back[(i + 1) % n], back[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=1, affect="EDGES")
    return mesh_obj("PicketProto", bm, [M["picket"]], protos())


def unit_box_proto(name, mat, bevel=0.0):
    """A 1 x 1 x 1 box standing on its base centre (for rails, posts, blocks scaled by `size`)."""
    bm = bmesh.new()
    add_box(bm, (-0.5, -0.5, 0.0), (0.5, 0.5, 1.0), bevel=bevel)
    return mesh_obj(name, bm, [mat], protos())


def fence_runs():
    """The fence's straight runs (start, end), clockwise from the gate's right post, gate gap left out."""
    fx, y0, y1, g = Y.FX, Y.FY0, Y.FY1, Y.GATE_W / 2 + 0.1
    return [((g, y0), (fx, y0)), ((fx, y0), (fx, y1)), ((fx, y1), (-fx, y1)), ((-fx, y1), (-fx, y0)), ((-fx, y0), (-g, y0))]


def picket_fence(M, coll, t0, t1):
    """Pickets, rails and posts popping up round the garden from t0 to t1 (a wave starting both sides
    of the gate and meeting at the back)."""
    rp = picket_proto(M)
    bp = unit_box_proto("FenceBoxProto", M["picket"], 0.004)
    runs = fence_runs()
    total = sum((Vector(b) - Vector(a)).length for a, b in runs)
    pickets, boxes_ = [], []
    acc = 0.0
    for a, b in runs:
        a, b = Vector(a), Vector(b)
        L = (b - a).length
        d = (b - a).normalized()
        yaw = math.atan2(d.y, d.x)
        nrm = Vector((-d.y, d.x))
        inward = nrm if nrm.dot(Vector((0.0, (Y.FY0 + Y.FY1) / 2)) - (a + b) / 2) > 0 else -nrm
        n = max(1, int(L / PICKET_GAP))

        def tt(s_):
            u = (acc + s_) / total
            u = min(u, 1 - u) * 2               # both ways from the gate, meeting at the back
            return t0 + (t1 - t0) * u
        for k in range(n):
            s_ = (k + 0.5) * L / n
            p = a + d * s_
            pickets.append(((p.x, p.y, 0.0), (1, 1, 1 + random.Random(k).uniform(-0.01, 0.01)), yaw, tt(s_)))
        # rails behind the pickets (garden side), posts every ~1.5 m
        for z in (0.22, 0.7):
            c = a + d * (L / 2) + inward * 0.035
            boxes_.append(((c.x, c.y, z), (L, 0.04, 0.07), yaw, tt(L / 2) + 1))
        npst = max(1, int(round(L / 1.5)))
        for k in range(npst + 1):
            p = a + d * (L * k / npst) + inward * 0.08
            boxes_.append(((p.x, p.y, 0.0), (0.085, 0.085, 1.02), yaw, tt(L * k / npst) - 1))
        acc += L
    o1 = popin_object("Pickets", pickets, rp, coll)
    o2 = popin_object("FenceRails", boxes_, bp, coll)
    return [o1, o2]


def gate(M, coll):
    """The garden gate: a leaf of pickets on two rails with a brace, hinged on the left gate post
    (rotate the returned hinge about Z to open it, positive = swings into the garden)."""
    g = Y.GATE_W / 2
    hinge = bpy.data.objects.new("GateHinge", None); S.link(hinge, coll)
    hinge.location = (-g + 0.02, Y.FY0, 0.0)
    bm = bmesh.new()
    w = 2 * g - 0.05
    n = 6
    for k in range(n):
        x = 0.03 + (k + 0.5) * (w - 0.04) / n
        tip = 0.06
        prof = [(x - PICKET_W / 2, 0.06), (x + PICKET_W / 2, 0.06), (x + PICKET_W / 2, PICKET_H - tip), (x, PICKET_H), (x - PICKET_W / 2, PICKET_H - tip)]
        fr = [bm.verts.new((px, -PICKET_T / 2, z)) for px, z in prof]
        bk = [bm.verts.new((px, PICKET_T / 2, z)) for px, z in prof]
        bm.faces.new(fr[::-1]); bm.faces.new(bk)
        for i in range(5):
            bm.faces.new((fr[i], fr[(i + 1) % 5], bk[(i + 1) % 5], bk[i]))
    for z in (0.22, 0.7):
        add_box(bm, (0.0, PICKET_T / 2, z), (w, PICKET_T / 2 + 0.035, z + 0.07))
    # diagonal brace
    a, b = Vector((0.04, PICKET_T / 2 + 0.018, 0.27)), Vector((w - 0.04, PICKET_T / 2 + 0.018, 0.72))
    add_cyl(bm, a, b, 0.022, seg=4)
    leaf = mesh_obj("GateLeaf", bm, [M["picket"]], coll)
    leaf.parent = hinge
    latch = Y.model("gate_latch_01", coll, (w - 0.02, -0.02, 0.62), 0, 1.0)
    latch.parent = hinge
    for x in (-g - 0.045, g + 0.045):
        S.box("GatePost", (x - 0.045, Y.FY0 - 0.045, 0.0), (x + 0.045, Y.FY0 + 0.045, 1.08), M["picket"], coll, bevel=0.005)
    return hinge, [leaf] + Y.meshes(latch)


# ============================================================================= scarecrow
def _strands(bm, base, d, n, length, spread, rnd, mi):
    """A tuft of straw: thin quad strips fanning out from base along d."""
    d = Vector(d).normalized()
    sd = d.orthogonal().normalized(); up = d.cross(sd)
    for _ in range(n):
        a = rnd.uniform(0, 6.28); r = rnd.uniform(0, spread)
        dd = (d + (sd * math.cos(a) + up * math.sin(a)) * r + Vector((0, 0, -0.35 * rnd.random()))).normalized()
        ln = length * rnd.uniform(0.6, 1.2)
        p0 = Vector(base) + (sd * math.cos(a) + up * math.sin(a)) * rnd.uniform(0, 0.03)
        p1 = p0 + dd * ln
        side = dd.cross(Vector((0, 0, 1)))
        if side.length < 1e-3:
            side = Vector((1, 0, 0))
        side = side.normalized() * 0.004
        vs = [bm.verts.new(p0 - side), bm.verts.new(p0 + side), bm.verts.new(p1 + side * 0.3), bm.verts.new(p1 - side * 0.3)]
        f = bm.faces.new(vs); f.material_index = mi


def scarecrow(M, coll, loc=(0.0, 1.0, 0.0), yaw=0.0):
    """A scarecrow on a post: sack head with a stitched face, straw hat, gingham shirt stuffed with straw
    spilling from the cuffs, collar and hem, patched trousers hanging from the hips. Faces -Y.
    Origin on the ground under the post; returns the root."""
    rnd = random.Random(5)
    root = bpy.data.objects.new("Scarecrow", None); S.link(root, coll)
    bm = bmesh.new()
    # 0 wood, 1 shirt, 2 straw, 3 hessian, 4 black, 5 rope, 6 trousers
    add_box(bm, (-0.03, -0.03, -0.35), (0.03, 0.03, 1.72), 0, 0.006)
    add_box(bm, (-0.66, -0.025, 1.4), (0.66, 0.025, 1.45), 0, 0.006)
    # shirt body: a lumpy tube from the hem to the shoulders, and sleeves over the crossbar
    for z0, z1, r0, r1 in ((0.82, 1.38, 0.19, 0.17),):
        n_r, n_a = 8, 20
        rows = []
        for i in range(n_r + 1):
            t = i / n_r
            z = z0 + (z1 - z0) * t
            r = r0 + (r1 - r0) * t
            row = []
            for j in range(n_a):
                a = 2 * math.pi * j / n_a
                k = 1 + 0.08 * math.sin(3 * a + 4 * t) + 0.05 * rnd.uniform(-1, 1)
                row.append(bm.verts.new((math.cos(a) * r * k * 1.15, math.sin(a) * r * k * 0.8, z)))
            rows.append(row)
        for i in range(n_r):
            for j in range(n_a):
                f = bm.faces.new((rows[i][j], rows[i][(j + 1) % n_a], rows[i + 1][(j + 1) % n_a], rows[i + 1][j]))
                f.material_index = 1; f.smooth = True
        top = bm.verts.new((0, 0, z1 + 0.06))
        for j in range(n_a):
            f = bm.faces.new((rows[-1][j], rows[-1][(j + 1) % n_a], top)); f.material_index = 1; f.smooth = True
    for sg in (1, -1):
        pts = [Vector((sg * x, 0, 1.425 - 0.015 * math.sin(x * 9))) for x in (0.12, 0.3, 0.45, 0.6)]
        for p, q, r_ in zip(pts, pts[1:], (0.085, 0.075, 0.07)):
            add_cyl(bm, p, q, r_, r_ * 0.95, 14, 1, caps=False)
        _strands(bm, pts[-1], (sg, 0, -0.2), 26, 0.13, 0.5, rnd, 2)
    _strands(bm, (0, 0, 0.84), (0, 0, -1), 50, 0.14, 0.9, rnd, 2)
    _strands(bm, (0, -0.02, 1.47), (0, -0.3, 1), 18, 0.07, 0.8, rnd, 2)
    # trousers: two legs hanging limp from the hem
    for sg in (1, -1):
        add_cyl(bm, (sg * 0.09, 0.0, 0.88), (sg * 0.11, 0.02, 0.42), 0.085, 0.07, 14, 6)
        _strands(bm, (sg * 0.11, 0.02, 0.43), (0, 0, -1), 20, 0.1, 0.7, rnd, 2)
    # head: a stuffed sack, tied at the neck
    hc = Vector((0, 0, 1.665))
    r = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.15)
    for v in r["verts"]:
        x, y, z = v.co
        v.co = hc + Vector((x * 1.0, y * 0.9, z * 1.08 + (0.02 if z < -0.1 else 0))) + Vector((0, 0, 0.012 * math.sin(x * 40)))
    for f in {f for v in r["verts"] for f in v.link_faces}:
        f.material_index = 3; f.smooth = True
    add_cyl(bm, (0, 0, 1.53), (0, 0, 1.555), 0.058, 0.058, 16, 5)
    _strands(bm, (0, 0, 1.53), (0, -1, -0.5), 10, 0.05, 1.0, rnd, 2)
    # stitched face on the front (-Y): X eyes and a crooked grin
    fz = lambda x, z: hc + Vector((x, -math.sqrt(max(0.0, 0.15 ** 2 - x * x - (z / 1.08) ** 2)) * 0.9 - 0.004, z))
    for ex in (-0.055, 0.055):
        for s_ in (1, -1):
            a = fz(ex - 0.022, 0.03 + 0.022 * s_); b = fz(ex + 0.022, 0.03 - 0.022 * s_)
            add_cyl(bm, a, b, 0.0045, seg=5, mi=4)
    pts = [fz(x, -0.045 + 0.25 * x * x + 0.006 * math.sin(x * 60)) for x in [-0.07 + 0.14 * i / 8 for i in range(9)]]
    for p, q in zip(pts, pts[1:]):
        add_cyl(bm, p, q, 0.004, seg=5, mi=4)
    for p in pts[1:-1:2]:
        add_cyl(bm, p + Vector((0, 0, -0.014)), p + Vector((0, 0, 0.014)), 0.0028, seg=4, mi=4)
    # straw hat
    hat = hc + Vector((0, 0.01, 0.1))
    add_cyl(bm, hat, hat + Vector((0, 0, 0.018)), 0.27, 0.26, 28, 2)
    add_cyl(bm, hat, hat + Vector((0, 0, 0.13)), 0.135, 0.12, 22, 2)
    add_cyl(bm, hat + Vector((0, 0, 0.018)), hat + Vector((0, 0, 0.045)), 0.137, 0.136, 22, 5, caps=False)
    sc = mesh_obj("ScarecrowBody", bm, [M["post"], M["shirt"], M["straw"], M["hessian"], M["paint_black"], M["rope"], M["denim"]], coll)
    sc.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(yaw))
    return root


# ============================================================================= motion light
def motion_light(M, coll, at=(Y.FX + 0.1, Y.FY0 - 0.1, 0.0), aim=(-0.4, 1.0, 0.2)):
    """A floodlight on a tall post at the garden's front-right corner, aimed into the garden.
    Returns (root, spot light, lens material)."""
    at = Vector(at)
    root = bpy.data.objects.new("MotionLight", None); S.link(root, coll); root.location = at
    post = S.box("LightPost", (-0.05, -0.05, 0.0), (0.05, 0.05, 2.55), M["post"], coll, bevel=0.006); post.parent = root
    d = Vector(aim).normalized()
    yaw = math.atan2(d.x, -d.y)            # model hangs out along -Y; turn its -Y onto the aim
    lamp = Y.model("security_light", coll, (0, 0, 2.45), 0.0, 1.6)
    lamp.parent = root
    lamp.rotation_euler = (math.radians(-28), 0, yaw)
    # the lens glows when on
    lens_m = M["lens_on"]
    for o in Y.meshes(lamp):
        for i, m in enumerate(o.data.materials):
            if m and ("glass" in m.name.lower() or "bulb" in m.name.lower()):
                o.data.materials[i] = lens_m
    bpy.context.view_layer.update()
    lens_w = lamp.matrix_world @ Vector((0, -0.22, -0.3))
    sp = bpy.data.objects.new("FloodSpot", bpy.data.lights.new("FloodSpot", "SPOT")); S.link(sp, coll)
    sp.data.spot_size = math.radians(95); sp.data.spot_blend = 0.35
    sp.data.color = (1.0, 0.93, 0.8); sp.data.shadow_soft_size = 0.08
    sp.location = lens_w
    tgt = Vector((0.0, 1.0, 0.3))
    sp.rotation_euler = (tgt - lens_w).to_track_quat("-Z", "Y").to_euler()
    sp.data.energy = 0.0
    return root, sp, lens_m


# ============================================================================= sprinklers
def spray_group():
    """An oscillating sprinkler's fan: each point is a droplet with u0 (age phase), k (position along the
    bar, -1..1) and jitter jx/jy (shown or hidden with hide_render). The fan sweeps side to side (in the object's X-Z plane) and each drop
    flies a ballistic arc from the moment it left the bar. Droplets below the ground are dropped."""
    ng = bpy.data.node_groups.get("SprinklerFan")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("SprinklerFan", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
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

    def attr(name):
        a = N.new("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT"; a.inputs["Name"].default_value = name
        return a.outputs["Attribute"]
    st = N.new("GeometryNodeInputSceneTime")
    T = 1.15                                     # seconds of flight shown
    tau = m("MULTIPLY", m("FRACT", m("ADD", attr("u0"), m("DIVIDE", st.outputs["Seconds"], T))), T)   # age
    te = m("SUBTRACT", st.outputs["Seconds"], tau)                                            # when it left
    th = m("MULTIPLY", m("SINE", m("MULTIPLY", te, 2.6)), math.radians(52))                   # sweep angle then
    k = attr("k")
    v = m("ADD", 4.1, m("MULTIPLY", attr("jy"), 0.18))
    fan = m("MULTIPLY", k, 0.42)                 # the bar's holes fan out along its length
    vx = m("MULTIPLY", v, m("SINE", th))
    vz = m("MULTIPLY", v, m("COSINE", th))
    vy = m("MULTIPLY", v, fan)
    x = m("ADD", m("MULTIPLY", vx, tau), m("MULTIPLY", attr("jx"), m("MULTIPLY", tau, 0.05)))
    y = m("ADD", m("MULTIPLY", k, 0.13), m("MULTIPLY", vy, tau))
    z = m("SUBTRACT", m("MULTIPLY", vz, tau), m("MULTIPLY", m("MULTIPLY", tau, tau), 4.905))
    comb = N.new("ShaderNodeCombineXYZ"); L.new(x, comb.inputs[0]); L.new(y, comb.inputs[1]); L.new(z, comb.inputs[2])
    sp = N.new("GeometryNodeSetPosition"); L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(comb.outputs[0], sp.inputs["Position"])
    gone = m("LESS_THAN", z, -0.25)
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    L.new(sp.outputs[0], dele.inputs["Geometry"]); L.new(gone, dele.inputs["Selection"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.0022; ico.inputs["Subdivisions"].default_value = 1
    iop = N.new("GeometryNodeInstanceOnPoints"); L.new(dele.outputs[0], iop.inputs["Points"]); L.new(ico.outputs["Mesh"], iop.inputs["Instance"])
    # each drop is drawn as a short streak along its velocity (a 1/50 s shutter's worth of travel)
    vel = N.new("ShaderNodeCombineXYZ"); L.new(vx, vel.inputs[0]); L.new(vy, vel.inputs[1])
    L.new(m("SUBTRACT", vz, m("MULTIPLY", tau, 9.81)), vel.inputs[2])
    al = N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"
    L.new(vel.outputs[0], al.inputs["Vector"])
    L.new(al.outputs[0], iop.inputs["Rotation"])
    sc = N.new("ShaderNodeCombineXYZ")
    L.new(m("ADD", 0.7, m("MULTIPLY", tau, 0.4)), sc.inputs[0]); L.new(m("ADD", 0.7, m("MULTIPLY", tau, 0.4)), sc.inputs[1])
    L.new(m("ADD", 11.0, m("MULTIPLY", tau, 3.0)), sc.inputs[2])
    L.new(sc.outputs[0], iop.inputs["Scale"])
    L.new(iop.outputs[0], go.inputs[0])
    return ng


def sprinkler(M, coll, at, yaw, seed, n=6000):
    """garden_sprinkler_01 with its bar across the object's local Y, and the fan of water over it."""
    root = bpy.data.objects.new("Sprinkler%d" % seed, None); S.link(root, coll)
    root.location = at; root.rotation_euler = (0, 0, math.radians(yaw))
    mdl = Y.model("garden_sprinkler_01", coll, (0, 0, 0), 90.0, 1.0)
    mdl.parent = root
    rnd = random.Random(seed)
    me = bpy.data.meshes.new("Spray%d" % seed)
    me.from_pydata([(0, 0, 0)] * n, [], [])
    for nm, fn in (("u0", lambda: rnd.random()), ("k", lambda: rnd.uniform(-1, 1)), ("jx", lambda: rnd.gauss(0, 1)),
                   ("jy", lambda: rnd.gauss(0, 1))):
        a = me.attributes.new(nm, "FLOAT", "POINT"); a.data.foreach_set("value", [fn() for _ in range(n)])
    me.materials.append(M["droplet"])
    sp = S.new_obj("Spray%d" % seed, me, coll)
    sp.parent = root; sp.location = (0, 0, 0.2)
    md = sp.modifiers.new("Fan", "NODES"); md.node_group = spray_group()
    sm = sp.modifiers.new("Mat", "NODES"); sm.node_group = _set_mat(M["droplet"])
    return root, sp, md


def _set_mat(mat):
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


# ============================================================================= cinder-block wall + vault portal
BLOCK_L = 0.4
PORTAL_HW, PORTAL_H, PORTAL_D = 1.3, 2.7, 0.5
DOOR_R, DOOR_Z, DOOR_T = 0.9, 1.15, 0.3


def wall_runs():
    """(start, end) of each run along the wall's centre line; the front run is split by the portal."""
    wx, y0, y1 = Y.WX, Y.WY0, Y.WY1
    h = Y.WT / 2
    return [((PORTAL_HW, y0), (wx + h, y0)), ((wx, y0 + h), (wx, y1 - h)), ((wx + h, y1), (-wx - h, y1)),
            ((-wx, y1 - h), (-wx, y0 + h)), ((-wx - h, y0), (-PORTAL_HW, y0))]


def wall_blocks(t0, t1, seed=4):
    """Stretcher-bond courses of 40 x 20 x 20 cm blocks; t rises course by course from t0 to t1."""
    rnd = random.Random(seed)
    items = []
    for c in range(Y.COURSES):
        for ri, (a, b) in enumerate(wall_runs()):
            a, b = Vector(a), Vector(b)
            L = (b - a).length
            d = (b - a).normalized()
            yaw = math.atan2(d.y, d.x)
            off = BLOCK_L / 2 * ((c + ri) % 2)
            xs = sorted({0.0, L} | {off + BLOCK_L * k for k in range(0, int(L / BLOCK_L) + 2) if 0 < off + BLOCK_L * k < L})
            for k, (u0, u1) in enumerate(zip(xs, xs[1:])):
                if u1 - u0 < 0.05:
                    continue
                p = a + d * ((u0 + u1) / 2)
                frac = (c + ((u0 + u1) / 2) / max(L, 1e-3) * 0.6) / Y.COURSES
                t = t0 + (t1 - t0) * frac + rnd.uniform(-0.6, 0.6)
                items.append(((p.x, p.y, c * Y.COURSE), (u1 - u0 - 0.01, Y.WT * rnd.uniform(0.97, 1.0), Y.COURSE - 0.01), yaw, t))
    return items


def cinder_wall(M, coll, t0, t1):
    bp = unit_box_proto("BlockProto", M["block"], 0.008)
    walls = popin_object("CinderWall", wall_blocks(t0, t1), bp, coll)
    # mortar core behind the joints, rising with the courses
    bm = bmesh.new()
    for a, b in wall_runs():
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized(); n = Vector((-d.y, d.x))
        L = (b - a).length
        c0, c1 = a - d * 0.0, b
        pts = [c0 + n * (Y.WT / 2 - 0.02), c1 + n * (Y.WT / 2 - 0.02), c1 - n * (Y.WT / 2 - 0.02), c0 - n * (Y.WT / 2 - 0.02)]
        lo = [bm.verts.new((p.x, p.y, 0.0)) for p in pts]
        hi = [bm.verts.new((p.x, p.y, Y.COURSES * Y.COURSE - 0.02)) for p in pts]
        bm.faces.new(lo[::-1]); bm.faces.new(hi)
        for i in range(4):
            bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    core = mesh_obj("WallCore", bm, [M["mortar"]], coll)
    core.scale = (1, 1, 0.001); core.keyframe_insert("scale", frame=int(t0))
    core.scale = (1, 1, 1.0); core.keyframe_insert("scale", frame=int(t1) + 4)
    for fc in _fcurves(core):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    # a cap course of half-height solid blocks on top
    return walls, core


def portal(M, coll):
    """The steel frame the vault door sits in: a block 2.6 m wide with a round hole, a collar ring,
    rivets, hazard stripes at the base and a keypad on the left. Returns (portal obj, keypad screen obj)."""
    y0 = Y.WY0
    bm = bmesh.new()
    add_box(bm, (-PORTAL_HW, y0 - PORTAL_D / 2, 0.0), (PORTAL_HW, y0 + PORTAL_D / 2, PORTAL_H), 0, 0.02)
    frame = mesh_obj("PortalBlock", bm, [M["steel"]], S.collection("_cutters"))
    bm = bmesh.new()
    add_cyl(bm, (0, y0 - 1.0, DOOR_Z), (0, y0 + 1.0, DOOR_Z), DOOR_R + 0.02, seg=64)
    hole = mesh_obj("PortalHole", bm, [M["steel"]], S.collection("_cutters"))
    md = frame.modifiers.new("hole", "BOOLEAN"); md.operation = "DIFFERENCE"; md.solver = "EXACT"; md.object = hole
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(frame.evaluated_get(dg), depsgraph=dg)
    me.name = "Portal"
    bpy.data.objects.remove(frame); bpy.data.objects.remove(hole)
    o = S.new_obj("Portal", me, coll)
    for p in o.data.polygons:
        p.use_smooth = False
    bm = bmesh.new()
    # collar rings front and back, rivets round them
    for yy, sg in ((y0 - PORTAL_D / 2, -1), (y0 + PORTAL_D / 2, 1)):
        n = 64
        ring = []
        for rr, dy in ((DOOR_R + 0.02, 0.0), (DOOR_R + 0.02, 0.05 * sg), (DOOR_R + 0.16, 0.05 * sg), (DOOR_R + 0.18, 0.0)):
            ring.append([bm.verts.new((rr * math.cos(2 * math.pi * i / n), yy + dy, DOOR_Z + rr * math.sin(2 * math.pi * i / n))) for i in range(n)])
        for a_, b_ in zip(ring, ring[1:]):
            for i in range(n):
                f = bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
                f.material_index = 1; f.smooth = True
        for i in range(16):
            a = 2 * math.pi * (i + 0.5) / 16
            p = Vector(((DOOR_R + 0.1) * math.cos(a), yy + 0.05 * sg, DOOR_Z + (DOOR_R + 0.1) * math.sin(a)))
            add_cyl(bm, p, p + Vector((0, 0.018 * sg, 0)), 0.018, 0.012, 10, 1)
    # hazard stripes at the base (front)
    for i in range(14):
        x = -PORTAL_HW + 0.05 + i * 0.18
        a = Vector((x, y0 - PORTAL_D / 2 - 0.004, 0.02))
        vs = [bm.verts.new(a), bm.verts.new(a + Vector((0.09, 0, 0))), bm.verts.new(a + Vector((0.19, 0, 0.12))), bm.verts.new(a + Vector((0.1, 0, 0.12)))]
        f = bm.faces.new(vs[::-1]); f.material_index = 2
    # keypad box on the wall's face left of the portal
    kx, kz = -1.62, 1.3
    ky = y0 - Y.WT / 2
    add_box(bm, (kx - 0.09, ky - 0.035, kz - 0.14), (kx + 0.09, ky, kz + 0.14), 3, 0.006)
    for r_ in range(4):
        for c_ in range(3):
            cx = kx - 0.05 + c_ * 0.05; cz = kz - 0.1 + r_ * 0.042
            add_box(bm, (cx - 0.018, ky - 0.045, cz - 0.014), (cx + 0.018, ky - 0.035, cz + 0.014), 4, 0.003)
    trim = mesh_obj("PortalTrim", bm, [M["steel"], M["darksteel"], M["yellow"], M["black"], M["keypad"]], coll)
    bm = bmesh.new()
    add_box(bm, (kx - 0.065, ky - 0.04, kz + 0.07), (kx + 0.065, ky - 0.034, kz + 0.115))
    scr = mesh_obj("KeypadScreen", bm, [M["led_green"]], coll)
    return o, [trim, scr]


def vault_door(M, coll):
    """The round door (radius DOOR_R, DOOR_T thick) with stepped faces, locking bolts round its edge, a
    hub and a three-spoke wheel, hung on a hinge arm on the right (+X). Rotate the hinge about Z:
    0 = shut, +100 deg = open (swung out towards -Y). Returns (hinge, door obj, wheel obj)."""
    y0 = Y.WY0
    yf = y0 - PORTAL_D / 2 + 0.06          # door's front face sits a little inside the portal
    hx = DOOR_R + 0.22
    hinge = bpy.data.objects.new("VaultHinge", None); S.link(hinge, coll)
    hinge.location = (hx, yf - 0.12, DOOR_Z)
    bm = bmesh.new()
    # 0 steel, 1 darksteel, 2 chrome
    c = Vector((0, yf + DOOR_T / 2, 0))
    add_cyl(bm, c - Vector((0, DOOR_T / 2, 0)), c + Vector((0, DOOR_T / 2, 0)), DOOR_R - 0.01, seg=64, mi=0)
    add_cyl(bm, c - Vector((0, DOOR_T / 2 + 0.05, 0)), c - Vector((0, DOOR_T / 2 - 0.01, 0)), DOOR_R * 0.84, DOOR_R * 0.8, 64, 0)
    add_cyl(bm, c - Vector((0, DOOR_T / 2 + 0.09, 0)), c - Vector((0, DOOR_T / 2 + 0.04, 0)), DOOR_R * 0.56, DOOR_R * 0.53, 48, 1)
    # locking bolts on the edge
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        dd = Vector((math.cos(a), 0, math.sin(a)))
        for yy in (c.y - DOOR_T * 0.22, c.y + DOOR_T * 0.22):
            p = Vector((0, yy, 0)) + dd * (DOOR_R - 0.04)
            add_cyl(bm, p, p + dd * 0.12, 0.032, seg=14, mi=2)
    # bolt heads round the front face
    for i in range(24):
        a = 2 * math.pi * i / 24
        p = Vector((math.cos(a) * DOOR_R * 0.9, c.y - DOOR_T / 2 - 0.005, math.sin(a) * DOOR_R * 0.9))
        add_cyl(bm, p, p - Vector((0, 0.02, 0)), 0.02, 0.014, 10, 2)
    # hinge arm out to the right and its barrel
    add_box(bm, (DOOR_R * 0.75, c.y - DOOR_T / 2 - 0.08, -0.12), (hx + 0.06, c.y - DOOR_T / 2 + 0.06, 0.12), 1, 0.01)
    add_cyl(bm, (hx, yf - 0.12, -0.42), (hx, yf - 0.12, 0.42), 0.085, seg=24, mi=0)
    for zz in (-0.42, 0.42):
        add_cyl(bm, (hx, yf - 0.12, zz - 0.03), (hx, yf - 0.12, zz + 0.03), 0.1, seg=24, mi=2)
    door = mesh_obj("VaultDoor", bm, [M["steel"], M["darksteel"], M["chrome"]], coll)
    door.parent = hinge
    door.location = (-hx, -(yf - 0.12), 0.0)
    # the wheel: hub + three spokes with knobs + rim
    bm = bmesh.new()
    yw = -0.12
    add_cyl(bm, (0, 0.0, 0), (0, yw, 0), 0.07, seg=24, mi=0)
    add_cyl(bm, (0, yw, 0), (0, yw - 0.04, 0), 0.1, 0.08, 24, 0)
    for i in range(3):
        a = 2 * math.pi * i / 3 + math.pi / 2
        dd = Vector((math.cos(a), 0, math.sin(a)))
        add_cyl(bm, Vector((0, yw - 0.02, 0)) + dd * 0.06, Vector((0, yw - 0.02, 0)) + dd * 0.5, 0.022, seg=12, mi=0)
        add_cyl(bm, Vector((0, yw - 0.02, 0)) + dd * 0.5, Vector((0, yw - 0.02, 0)) + dd * 0.6, 0.034, 0.03, 14, 0)
    r = 0.36
    n = 48
    pts = [Vector((r * math.cos(2 * math.pi * i / n), yw - 0.02, r * math.sin(2 * math.pi * i / n))) for i in range(n + 1)]
    PL._tube(bm, pts, [0.02] * (n + 1), 10, 0)
    wheel = mesh_obj("VaultWheel", bm, [M["chrome"]], coll, smooth=True)
    wheel.parent = door
    wheel.location = (0, c.y - DOOR_T / 2 - 0.09, 0)
    wheel.rotation_mode = "XYZ"
    return hinge, door, wheel


def plank_bridge(M, coll):
    """Three planks across the moat in front of the portal."""
    bx = []
    for i, x in enumerate((-0.32, -0.1, 0.12)):
        bx.append(((x, Y.MO[1] - 0.25, 0.0), (x + 0.21, Y.WY0 - PORTAL_D / 2 - 0.01, 0.045), 0))
    bx.append(((-0.34, Y.MO[1] - 0.15, 0.045), (0.35, Y.MO[1] - 0.08, 0.07), 0))
    bx.append(((-0.34, Y.MI[1] + 0.02, 0.045), (0.35, Y.MI[1] + 0.09, 0.07), 0))
    return Y.boxes("PlankBridge", bx, [M["planks"]], coll)


# ============================================================================= lasers
LASERS = [((-2.75, -0.95, 0.5), (2.75, -0.35, 0.95)), ((-2.75, -0.3, 1.35), (2.75, -1.0, 0.7)),
          ((-2.75, 0.7, 1.85), (2.75, 1.9, 1.6)), ((-2.75, 2.9, 1.95), (2.75, 0.4, 2.05)),
          ((-1.6, -1.55, 1.72), (1.2, 3.55, 1.95)), ((1.8, -1.55, 0.45), (-0.6, 3.55, 1.05)),
          ((-2.75, 1.5, 0.62), (2.75, 2.3, 0.42)), ((0.35, -1.4, 2.08), (-2.0, 3.55, 1.4)),
          ((2.75, 3.2, 1.2), (-2.75, -0.6, 1.95))]


def lasers(M, coll):
    """Red beams criss-crossing the garden between little emitter boxes on the walls.
    Returns [(beam objects, emitter objects)] in the order they switch on."""
    out = []
    for i, (a, b) in enumerate(LASERS):
        a, b = Vector(a), Vector(b)
        bm = bmesh.new(); add_cyl(bm, a, b, 0.0035, seg=6, mi=0)
        beam = mesh_obj("Laser%d" % i, bm, [M["laser"]], coll)
        bm = bmesh.new(); add_cyl(bm, a, b, 0.022, seg=10, mi=0)
        halo = mesh_obj("LaserHalo%d" % i, bm, [M["laser_halo"]], coll)
        for o in (beam, halo):
            o.visible_shadow = False
            o.visible_diffuse = False
        bm = bmesh.new()
        ems = []
        for p, q in ((a, b), (b, a)):
            d = (q - p).normalized()
            c = p - d * 0.03
            add_box(bm, c - Vector((0.035, 0.035, 0.035)), c + Vector((0.035, 0.035, 0.035)), 0, 0.006)
            add_cyl(bm, c + d * 0.03, c + d * 0.04, 0.012, seg=10, mi=1)
        em = mesh_obj("LaserEmit%d" % i, bm, [M["black"], M["led_red"]], coll)
        out.append(([beam, halo], [em]))
    return out


# ============================================================================= security cameras
def security_cam(M, coll, at, look, name):
    """security_camera_01 on a small wall bracket at `at`, pointing at `look` (model looks along -Y,
    its mount at +Y). Returns (root, pivot (aim this), led object)."""
    at, look = Vector(at), Vector(look)
    root = bpy.data.objects.new(name, None); S.link(root, coll); root.location = at
    piv = bpy.data.objects.new(name + "Pivot", None); S.link(piv, coll); piv.parent = root
    d = (look - at).normalized()
    piv.rotation_mode = "QUATERNION"
    piv.rotation_quaternion = (-d).to_track_quat("Y", "Z")
    mdl = Y.model("security_camera_01", coll, (0, -0.3, -0.12), 0.0, 1.0)
    mdl.parent = piv
    bm = bmesh.new()
    add_cyl(bm, (0, -0.1, 0.055), (0, -0.1, 0.075), 0.007, seg=10, mi=0)
    led = mesh_obj(name + "Led", bm, [M["led_red"]], coll)
    led.parent = mdl
    led.location = (0.0, -0.08, 0.2)
    return root, piv, led


CAM1_AT, CAM1_LOOK = Vector((Y.FX + 0.04, Y.FY0 - 0.04, 2.62)), Vector((-0.45, -0.55, 0.45))


def build_all(M, F):
    """Everything; F(shot, u) gives frames. Returns a dict of handles for staging and performance."""
    materials(M)
    coll = S.collection("Defences")
    D = {}
    D["fence"] = picket_fence(M, coll, F("fence", 0.06), F("fence", 0.62))
    D["gate"], D["gate_parts"] = gate(M, coll)
    D["scarecrow"] = scarecrow(M, coll, (0.0, 1.05, 0.0), 0.0)
    D["light"], D["flood"], D["lens"] = motion_light(M, coll)
    D["sprinklers"] = [sprinkler(M, coll, Vector((0.0, 0.15, 0.0)), 0.0, 1), sprinkler(M, coll, Vector((0.0, 2.3, 0.0)), 0.0, 2)]
    D["wall"], D["core"] = cinder_wall(M, coll, F("wall", 0.02), F("wall", 0.86))
    D["portal"], D["portal_parts"] = portal(M, coll)
    D["vault"], D["door"], D["wheel"] = vault_door(M, coll)
    D["bridge"] = plank_bridge(M, coll)
    D["lasers"] = lasers(M, coll)
    D["cam1"] = security_cam(M, coll, CAM1_AT, CAM1_LOOK, "SecCam1")
    D["cam2"] = security_cam(M, coll, (-Y.WX + 0.05, -0.35, 2.36), (-0.4, -0.2, 1.35), "SecCam2")
    return D
