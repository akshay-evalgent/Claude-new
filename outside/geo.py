"""Small geometry helpers shared by the set modules: many boxes in one mesh, sloped slabs, walls with
openings, materials with a foil wipe, and a pop-in instancer whose instances carry a full rotation."""
import math, os
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S

A = os.path.join(os.environ["QS_SCRATCH"], "assets")


def V(*a):
    return Vector(a if len(a) == 3 else a[0])


def model(name, coll, loc, rot_z=0.0, scale=1.0):
    return S.import_gltf(name, coll, Vector(loc), math.radians(rot_z), scale)


def meshes(root):
    return [o for o in [root] + list(root.children_recursive) if o.type == "MESH"]


def mesh_from(name, verts, faces, mats, mat_idx=None, coll=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats:
        me.materials.append(m)
    if mat_idx:
        me.polygons.foreach_set("material_index", mat_idx)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return S.new_obj(name, me, coll)


def boxes(name, bx, mats, coll, face_mat=None):
    """Many boxes in one mesh: bx = [((x0,y0,z0),(x1,y1,z1), mat_index), ...]; face_mat(normal, box)
    can pick a material per face instead."""
    verts, faces, idx = [], [], []
    for b in bx:
        (x0, y0, z0), (x1, y1, z1) = b[0], b[1]
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        mi = b[2] if len(b) > 2 else 0
        o = len(verts)
        verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for q, n in (((0, 3, 2, 1), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1)), ((0, 1, 5, 4), (0, -1, 0)),
                     ((1, 2, 6, 5), (1, 0, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((3, 0, 4, 7), (-1, 0, 0))):
            faces.append(tuple(o + i for i in q))
            idx.append(face_mat(Vector(n), b) if face_mat else mi)
    return mesh_from(name, verts, faces, mats, idx, coll)


def slab(name, p0, p1, p2, p3, t, mats, coll, top=0, side=1, bottom=1):
    """A sloped slab: top quad p0..p3 (counter-clockwise seen from above), thickness t straight down."""
    P = [Vector(p) for p in (p0, p1, p2, p3)]
    Q = [p - Vector((0, 0, t)) for p in P]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return mesh_from(name, P + Q, faces, mats, [top, bottom, side, side, side, side], coll)


def rect_minus(rect, holes):
    """Split rect (a0,b0,a1,b1) into rectangles that avoid the holes (same 2D frame)."""
    x0, y0, x1, y1 = rect
    xs = sorted({x0, x1} | {h[0] for h in holes if x0 < h[0] < x1} | {h[2] for h in holes if x0 < h[2] < x1})
    out = []
    for a, b in zip(xs, xs[1:]):
        cut = sorted((max(h[1], y0), min(h[3], y1)) for h in holes if h[0] < b and h[2] > a and h[1] < y1 and h[3] > y0)
        y = y0
        for c0, c1 in cut:
            if c0 > y:
                out.append((a, y, b, c0))
            y = max(y, c1)
        if y < y1:
            out.append((a, y, b, y1))
    return out


def wall(axis, at, t, a0, a1, z0, z1, holes, mi_out, mi_in, mi_edge, sign=1):
    """Boxes for a wall: axis "x" = a wall along X at y = at (outer face) whose thickness t goes towards
    -sign*Y; axis "y" = along Y at x = at. holes: [(a0, z0, a1, z1)]. Returns (boxes, face_mat fn)."""
    bx = []
    for (p0, q0, p1, q1) in rect_minus((a0, z0, a1, z1), holes):
        if axis == "x":
            bx.append(((p0, at, q0), (p1, at - sign * t, q1), ("w", axis, at, sign, mi_out, mi_in, mi_edge)))
        else:
            bx.append(((at, p0, q0), (at - sign * t, p1, q1), ("w", axis, at, sign, mi_out, mi_in, mi_edge)))
    return bx


def wall_face_mat(n, b):
    tag = b[2]
    if not isinstance(tag, tuple):
        return tag
    _, axis, at, sign, mo, mi_, me = tag
    k = 1 if axis == "x" else 0
    comp = n[k]
    if abs(comp) > 0.5:
        return mo if comp * sign > 0 else mi_
    return me


# ============================================================================= materials
def paint(name, col, rough=0.45, var=0.3):
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 8.0, 4.0, 0.6)
    nt.links.new(S._mix(nt, S._math(nt, "MULTIPLY", n, var), col, tuple(c * 0.75 for c in col)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m


def emit_mat(name, col, strength, base=None):
    m, nt, b = S._new_mat(name)
    b.inputs["Base Color"].default_value = (*(base or col), 1)
    b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def image_mat(name, path, rough=0.6, emission=0.0, alpha=False):
    m, nt, b = S._new_mat(name)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path, check_existing=True)
    tx.extension = "CLIP"
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    if emission:
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emission
    if alpha:
        nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = rough
    return m


def foil_wipe(m, wipe_socket_holder, inside=None):
    """Mix crinkled aluminium foil into material m below a keyed height: wipe_socket_holder is a dict
    that collects the Value node (keyed later) so one clock drives every foil-wrapped material."""
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    # every material has its own Value node; the scene keys them all together
    v = nt.nodes.new("ShaderNodeValue"); v.name = "FoilZ"; v.outputs[0].default_value = -10.0
    wipe_socket_holder.setdefault("nodes", []).append(v)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    # world z: object coordinates are world for un-transformed meshes; use Position via geometry instead
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    edge_noise = S._noise(nt, geo.outputs["Position"], 3.0, 2.0, 0.5)
    zz = S._math(nt, "ADD", sep.outputs[2], S._math(nt, "MULTIPLY", edge_noise, 0.35))
    fac = S._math(nt, "LESS_THAN", zz, v.outputs[0])
    if inside is not None:                       # (x0, x1, y0, y1, z0, z1): leave the inside of the house alone
        x0, x1, y0, y1, z0, z1 = inside
        ins = None
        for ax, lo, hi in ((sep.outputs[0], x0, x1), (sep.outputs[1], y0, y1), (sep.outputs[2], z0, z1)):
            t = S._math(nt, "MULTIPLY", S._math(nt, "GREATER_THAN", ax, lo), S._math(nt, "LESS_THAN", ax, hi))
            ins = t if ins is None else S._math(nt, "MULTIPLY", ins, t)
        fac = S._math(nt, "MULTIPLY", fac, S._math(nt, "SUBTRACT", 1.0, ins))
    foil = nt.nodes.new("ShaderNodeBsdfPrincipled")
    foil.inputs["Base Color"].default_value = (0.86, 0.87, 0.88, 1)
    foil.inputs["Metallic"].default_value = 1.0
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 9.0
    nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])
    vor2 = nt.nodes.new("ShaderNodeTexVoronoi"); vor2.inputs["Scale"].default_value = 26.0
    nt.links.new(geo.outputs["Position"], vor2.inputs["Vector"])
    h = S._math(nt, "ADD", vor.outputs["Distance"], S._math(nt, "MULTIPLY", vor2.outputs["Distance"], 0.5))
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 0.02
    nt.links.new(h, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], foil.inputs["Normal"])
    rough = S._math(nt, "ADD", 0.12, S._math(nt, "MULTIPLY", vor2.outputs["Distance"], 0.25))
    nt.links.new(rough, foil.inputs["Roughness"])
    # seams: faint darker bands where the rolls overlap (every 0.45 m up)
    seam = S._math(nt, "LESS_THAN", S._math(nt, "FRACT", S._math(nt, "MULTIPLY", sep.outputs[2], 1 / 0.45)), 0.04)
    nt.links.new(S._mix(nt, seam, (0.86, 0.87, 0.88), (0.6, 0.61, 0.62)), foil.inputs["Base Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mix.inputs[0])
    src = out.inputs["Surface"].links[0].from_socket
    nt.links.new(src, mix.inputs[1]); nt.links.new(foil.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return v


# ============================================================================= pop-in instancing (full rotation)
def protos():
    c = S.collection("_protos")
    c.hide_render = True
    return c


def popin_group():
    """Points carry t (frame), rot (euler), size (vector); each instance of the Proto object appears at
    frame t, growing over 4 frames (x/y from 0.6, z eased from 0 with a small overshoot)."""
    ng = bpy.data.node_groups.get("PopRot")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("PopRot", "GeometryNodeTree")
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
    L.new(attr("rot", "FLOAT_VECTOR"), iop.inputs["Rotation"])
    L.new(iop.outputs[0], go.inputs[0])
    return ng


def popin_object(name, items, proto, coll):
    """items: [(point, size (sx,sy,sz), rot euler (rx,ry,rz), t)] -> one object instancing proto."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(b[0]) for b in items], [], [])
    a = me.attributes.new("t", "FLOAT", "POINT"); a.data.foreach_set("value", [float(b[3]) for b in items])
    a = me.attributes.new("rot", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for b in items for c in b[2]])
    a = me.attributes.new("size", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for b in items for c in b[1]])
    o = S.new_obj(name, me, coll)
    md = o.modifiers.new("PopIn", "NODES"); md.node_group = popin_group()
    ids = {it.name: it.identifier for it in md.node_group.interface.items_tree if it.in_out == "INPUT"}
    try:
        md[ids["Proto"]] = proto
    except Exception:
        getattr(md.properties.inputs, ids["Proto"]).value = proto
    return o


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


def add_cyl(bm, p0, p1, r0, r1=None, seg=16, mi=0, caps=True, smooth=True):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    res = bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r0, radius2=r1 if r1 is not None else r0, depth=d.length)
    q = d.normalized().to_track_quat("Z", "Y")
    mat = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat, verts=res["verts"])
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mi
        f.smooth = smooth
    return res["verts"]


def add_sphere(bm, c, r, mi=0, seg=16, rings=8, scale=(1, 1, 1)):
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    for v in res["verts"]:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) + Vector(c)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mi
        f.smooth = True
    return res["verts"]


# ============================================================================= animation helpers
def fcurves(o):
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


def constant(idb, prefix=None):
    for fc in fcurves(idb):
        if prefix is None or fc.data_path.startswith(prefix):
            for k in fc.keyframe_points:
                k.interpolation = "CONSTANT"


def key_vis(objs, frames_on):
    """hide_render keys: visible only inside the [a, b] frame ranges in frames_on."""
    edges = sorted({1} | {a for a, b in frames_on} | {b + 1 for a, b in frames_on})
    for o in objs:
        for fr in edges:
            o.hide_render = not any(a <= fr <= b for a, b in frames_on)
            o.keyframe_insert("hide_render", frame=fr)
        constant(o, "hide_render")


def model_parts(name, keep, coll, loc, rot_z=0.0, scale=1.0, base="min"):
    """Import a model, keep only the mesh objects whose names start with one of `keep`, and hang them
    from a new root so their combined footprint's centre (and lowest point, if base == "min") sits at
    the root's origin. Returns the root."""
    r = S.import_gltf(name, coll, Vector((0, 0, 0)))
    bpy.context.view_layer.update()
    kept = []
    for o in list(r.children_recursive):
        if o.type == "MESH" and not any(o.name.startswith(k) for k in keep):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in r.children_recursive:
        if o.type == "MESH":
            kept.append(o)
    pts = [o.matrix_world @ Vector(c) for o in kept for c in o.bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    cz = min(p.z for p in pts) if base == "min" else 0.0
    root = bpy.data.objects.new(name + "_part", None); S.link(root, coll)
    for o in kept:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = Matrix.Translation((-cx, -cy, -cz)) @ mw
    bpy.data.objects.remove(r, do_unlink=True)
    root.location = loc; root.rotation_euler = (0, 0, math.radians(rot_z)); root.scale = (scale,) * 3
    return root
