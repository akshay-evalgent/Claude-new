"""The tornado: a twisting condensation funnel (a procedural volume in a cone-shaped hull, hollow in the
core), a brown debris skirt round its foot, the wall cloud it hangs from, and the storm's cloud deck.

The funnel lives in its own object space: origin at its foot, +Z up. Its spin is a keyframed "Spin" value
(radians of rotation at the ground; the twist grows with height), so it can be driven per shot.
"""
import math, random
import bmesh
import bpy
from mathutils import Vector

import sets as S

H = 515.0                         # funnel height to the cloud base (the deck sheet sits just above)
WALL_R, WALL_H = 300.0, 45.0     # the wall cloud round the funnel's top: radius, depth below H


def radius(z, r0=16.0, r_top=150.0, p=1.35):
    """Funnel wall radius at height z: a narrow neck that flares into the wall cloud."""
    k = max(0.0, min(1.0, z / H))
    return r0 + (r_top - r0) * k ** p + 6.0 * k


def _n(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _m(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _vm(nt, op, a, b=None, scale=None):
    n = nt.nodes.new("ShaderNodeVectorMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    if scale is not None:
        n.inputs["Scale"].default_value = scale
    return n.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else n.outputs[0]


def _sep(nt, v):
    s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(v, s.inputs[0])
    return s.outputs


def _comb(nt, x, y, z):
    c = nt.nodes.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((x, y, z)):
        if isinstance(v, (int, float)):
            c.inputs[i].default_value = v
        else:
            nt.links.new(v, c.inputs[i])
    return c.outputs[0]


def _noise(nt, vec, scale, detail, rough, dist=0.0, dims="3D", w=None):
    n = nt.nodes.new("ShaderNodeTexNoise"); n.noise_dimensions = dims
    nt.links.new(vec, n.inputs["Vector"])
    n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough; n.inputs["Distortion"].default_value = dist
    if w is not None:
        if isinstance(w, (int, float)):
            n.inputs["W"].default_value = w
        else:
            nt.links.new(w, n.inputs["W"])
    return n.outputs["Fac"]


def funnel_material(name="Funnel", r0=16.0, r_top=150.0, p=1.35, col=(0.3, 0.31, 0.31), dust=(0.3, 0.24, 0.18)):
    """Density = a hollow cone shell (eroded by twisting noise) + a debris skirt near the ground."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    P = tc.outputs["Object"]
    x, y, z = _sep(nt, P)
    spin = nt.nodes.new("ShaderNodeValue"); spin.name = "Spin"; spin.label = "Spin"; spin.outputs[0].default_value = 0.0
    zn = _m(nt, "DIVIDE", z, H)
    znc = _m(nt, "MAXIMUM", _m(nt, "MINIMUM", zn, 1.0), 0.0)
    # the twist: lower air turns faster (angle falls off with height), plus a skew with height
    ang = _m(nt, "ADD", _m(nt, "MULTIPLY", spin.outputs[0], _m(nt, "SUBTRACT", 1.0, _m(nt, "MULTIPLY", znc, 0.55))),
             _m(nt, "MULTIPLY", z, 0.006))
    rot = nt.nodes.new("ShaderNodeVectorRotate"); rot.rotation_type = "Z_AXIS"
    nt.links.new(P, rot.inputs["Vector"]); nt.links.new(ang, rot.inputs["Angle"])
    Q = rot.outputs[0]
    r = _vm(nt, "LENGTH", _comb(nt, x, y, 0.0))
    # wall radius R(z) = r0 + (r_top - r0) * zn^p + 6 zn
    R = _m(nt, "ADD", _m(nt, "ADD", r0, _m(nt, "MULTIPLY", r_top - r0, _m(nt, "POWER", znc, p))), _m(nt, "MULTIPLY", znc, 6.0))
    q = _m(nt, "DIVIDE", r, R)                      # 1 = on the wall
    # streaky noise in the turning frame: slow round the funnel, quick up it, so the bands run round it
    Qs = _vm(nt, "MULTIPLY", Q, (0.3, 0.3, 1.0))
    big = _noise(nt, _vm(nt, "DIVIDE", Qs, _comb(nt, R, R, R)), 1.6, 6.0, 0.62, 0.3)   # scale-free with R
    fine = _noise(nt, Qs, 0.22, 8.0, 0.6, 0.0)
    nn = _m(nt, "ADD", _m(nt, "MULTIPLY", big, 0.7), _m(nt, "MULTIPLY", fine, 0.3))
    # the shell: dense from 0.62R to the wall, its edge eaten by the noise
    edge = _m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", nn, 0.5), 0.7))
    outer = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", edge, q), 8.0, clamp=True)
    core = nt.nodes.new("ShaderNodeValue"); core.name = "Core"; core.outputs[0].default_value = 1.0   # 1 = filled, 0 = hollow
    inner = _m(nt, "MAXIMUM", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", q, 0.62), 5.0, clamp=True), core.outputs[0])
    shell = _m(nt, "MULTIPLY", outer, inner)
    band = _m(nt, "POWER", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", nn, 0.36), 2.6, clamp=True), 1.6)   # contrasty bands
    dens = _m(nt, "MULTIPLY", shell, _m(nt, "ADD", 0.45, _m(nt, "MULTIPLY", band, 1.3)))
    # the funnel's ragged foot: "Base" is the height it has come down to (0 = touched down)
    base = nt.nodes.new("ShaderNodeValue"); base.name = "Base"; base.outputs[0].default_value = 0.0
    foot = _m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", z, _m(nt, "ADD", base.outputs[0], 1.0)), 0.07),
              _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", nn, 0.5), 1.6))
    foot = _m(nt, "MAXIMUM", _m(nt, "MINIMUM", foot, 1.0), 0.0)
    # higher up the funnel narrows into a thin "rope" when it is still coming down
    dens = _m(nt, "MULTIPLY", dens, foot)
    # the lowered wall cloud it hangs from: a wide lumpy lens up against the cloud deck
    wn = _noise(nt, _vm(nt, "MULTIPLY", Q, (1.0, 1.0, 2.0)), 0.012, 6.0, 0.6, 0.3)
    e = _m(nt, "ADD", _m(nt, "POWER", _m(nt, "DIVIDE", r, WALL_R), 2.0), _m(nt, "POWER", _m(nt, "DIVIDE", _m(nt, "SUBTRACT", z, H), WALL_H), 2.0))
    wall_c = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", _m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", wn, 0.5), 1.6)), e), 3.0, clamp=True)
    dens = _m(nt, "MAXIMUM", dens, _m(nt, "MULTIPLY", wall_c, 0.12))
    # the debris skirt: a squat brown cloud round the foot, ~2.2 R wide, 0..28 m high, eroded
    zs = _m(nt, "DIVIDE", z, 28.0)
    skirt_r = _m(nt, "MULTIPLY", r0 * 1.55, _m(nt, "SUBTRACT", 1.15, _m(nt, "MULTIPLY", zs, 0.7)))
    sn = _noise(nt, _vm(nt, "MULTIPLY", Q, (1.0, 1.0, 0.6)), 0.09, 7.0, 0.65, 0.4)
    sk = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", _m(nt, "ADD", 1.0, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", sn, 0.5), 0.9)),
                                      _m(nt, "DIVIDE", r, skirt_r)), 3.0, clamp=True)
    sk = _m(nt, "MULTIPLY", sk, _m(nt, "SUBTRACT", 1.0, zs, clamp=True))
    sk = _m(nt, "MULTIPLY", sk, _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", sn, 0.35), 2.2, clamp=True))
    skirt = nt.nodes.new("ShaderNodeValue"); skirt.name = "Skirt"; skirt.outputs[0].default_value = 1.0
    sk = _m(nt, "MULTIPLY", sk, _m(nt, "MULTIPLY", skirt.outputs[0], _m(nt, "SUBTRACT", 1.0, _m(nt, "DIVIDE", base.outputs[0], 25.0), clamp=True)))
    dmul = nt.nodes.new("ShaderNodeValue"); dmul.name = "Density"; dmul.outputs[0].default_value = 0.45
    total = _m(nt, "ADD", dens, _m(nt, "MULTIPLY", sk, 0.45))
    nt.links.new(_m(nt, "MULTIPLY", total, dmul.outputs[0]), vol.inputs["Density"])
    # a faint glow of its own, for when you are inside it (the walls get little light there)
    gl = nt.nodes.new("ShaderNodeValue"); gl.name = "Glow"; gl.outputs[0].default_value = 0.0
    nt.links.new(_m(nt, "MULTIPLY", _m(nt, "MINIMUM", total, 1.0), gl.outputs[0]), vol.inputs["Emission Strength"])
    # colour: grey funnel, browner low down where it carries dirt
    mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"
    nt.links.new(_m(nt, "ADD", _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", 1.0, _m(nt, "DIVIDE", z, 60.0), clamp=True), 0.7),
                    _m(nt, "MULTIPLY", sk, 0.4), clamp=True), mixc.inputs["Factor"])
    mixc.inputs["A"].default_value = (*col, 1); mixc.inputs["B"].default_value = (*dust, 1)
    nt.links.new(mixc.outputs["Result"], vol.inputs["Color"])
    nt.links.new(mixc.outputs["Result"], vol.inputs["Emission Color"])
    vol.inputs["Anisotropy"].default_value = 0.25
    return m, {"spin": spin.outputs[0], "density": dmul.outputs[0], "skirt": skirt.outputs[0], "core": core.outputs[0],
               "base": base.outputs[0], "glow": gl.outputs[0]}


def hull(name, coll, mat, r0=16.0, r_top=150.0, p=1.35, n_seg=40, n_rings=28, pad=1.25):
    """A closed cone-ish mesh just outside the funnel wall (and the skirt), so the volume is only marched
    where it can be."""
    bm = bmesh.new()
    rings = []
    zs = [0.0] + [H * (i / (n_rings - 1)) ** 1.6 for i in range(1, n_rings)]
    for zz in zs:
        rr = radius(zz, r0, r_top, p) * pad
        if zz < 32.0:
            rr = max(rr, r0 * 1.55 * 1.2 * (1.0 - zz / 40.0) + 2.0)
        dz = (zz - H) / (WALL_H * 1.45)
        if dz > -1.0:                          # room for the wall cloud (and its noisy underside)
            rr = max(rr, WALL_R * 1.25 * math.sqrt(max(0.0, 1.0 - dz * dz)))
        ring = [bm.verts.new((rr * math.cos(2 * math.pi * k / n_seg), rr * math.sin(2 * math.pi * k / n_seg), zz - 0.5 if zz == 0 else zz))
                for k in range(n_seg)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(n_seg):
            bm.faces.new((a[k], a[(k + 1) % n_seg], b[(k + 1) % n_seg], b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    return S.new_obj(name, me, coll)


def tornado(coll, name="Tornado", **kw):
    """-> (hull object, {"spin", "density", "skirt", "core"} value sockets)"""
    m, ctl = funnel_material(name + "Mat", **{k: v for k, v in kw.items() if k in ("r0", "r_top", "p")})
    o = hull(name, coll, m, **{k: v for k, v in kw.items() if k in ("r0", "r_top", "p")})
    return o, ctl


def cloud_deck(coll, centre, z=525.0, size=12000.0, name="CloudDeck"):
    """The storm's base: a huge downward-facing sheet, dark and lumpy (mammatus-ish), lit faintly by an
    emission so it reads as cloud, not as a black ceiling. Its "Glow" value scales that light."""
    m, nt, b = S._new_mat(name + "Mat")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    P = _vm(nt, "MULTIPLY", tc.outputs["Object"], (1.0, 1.0, 1.0))
    n1 = _noise(nt, P, 0.0016, 7.0, 0.62, 0.4)
    n2 = _noise(nt, P, 0.012, 5.0, 0.55, 0.0)
    nn = _m(nt, "ADD", _m(nt, "MULTIPLY", n1, 0.7), _m(nt, "MULTIPLY", n2, 0.3))
    cc = S._ramp(nt, nn, [(0.3, (0.05, 0.06, 0.065)), (0.52, (0.16, 0.17, 0.18)), (0.72, (0.36, 0.38, 0.39))])
    glow = nt.nodes.new("ShaderNodeValue"); glow.name = "Glow"; glow.outputs[0].default_value = 1.0
    nt.links.new(cc, b.inputs["Base Color"]); nt.links.new(cc, b.inputs["Emission Color"])
    nt.links.new(glow.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 1.0
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    nt.links.new(nn, bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    o = S.grid(name, size, size, 1, 1, m, coll, z=0.0)
    o.rotation_euler = (math.pi, 0, 0)       # face down
    o.location = (centre[0], centre[1], z)
    o.visible_shadow = False
    return o, glow.outputs[0]


# ============================================================================= debris
def debris_protos(M, coll):
    """Small things that fly round in the wind: boards, shingles, leaves, scraps of tin, a few boxes."""
    rnd = random.Random(4)
    out = []
    specs = [("Board", (1.6, 0.14, 0.03), M["wood"]), ("Board2", (1.0, 0.1, 0.025), M["fence"]), ("Shingle", (0.34, 0.25, 0.01), M["roof"]),
             ("Shingle2", (0.3, 0.2, 0.01), M["roof"]), ("Tin", (0.9, 0.6, 0.01), M["tin"]), ("Box", (0.4, 0.3, 0.3), M["truck_white"]),
             ("Leaf", (0.08, 0.05, 0.003), M["leaf"]), ("Leaf2", (0.12, 0.06, 0.003), M["leaf"]), ("Clod", (0.25, 0.2, 0.18), M["clod"]),
             ("Panel", (1.2, 0.8, 0.02), M["nb_siding"])]
    for name, (sx, sy, sz), mat in specs:
        o = S.box("Deb_" + name, (-sx / 2, -sy / 2, -sz / 2), (sx / 2, sy / 2, sz / 2), mat, coll)
        out.append(o)
    return out


def debris(name, coll, proto_coll, n=700, seed=1, r_min=0.75, r_max=1.7, h_max=90.0, speed=1.0, r0=16.0, r_top=150.0, p=1.35):
    """Points round the funnel axis (in the funnel's own space) that orbit with scene time and carry a
    random proto each. Parent it to the tornado. Its "Amount" input (0..1) thins it out."""
    rnd = random.Random(seed)
    pts, attrs = [], {"rad": [], "h": [], "ph": [], "w": [], "idx": [], "sc": [], "sp": []}
    nproto = len(proto_coll.objects)
    for i in range(n):
        h = h_max * rnd.random() ** 2.2
        R = radius(h, r0, r_top, p)
        rr = R * rnd.uniform(r_min, r_max)
        attrs["rad"].append(rr); attrs["h"].append(h); attrs["ph"].append(rnd.uniform(0, 2 * math.pi))
        attrs["w"].append(speed * rnd.uniform(0.6, 1.2) * 9.0 / max(6.0, rr))          # rad/s: faster close in
        attrs["idx"].append(float(rnd.randrange(nproto))); attrs["sc"].append(rnd.uniform(0.6, 1.5))
        attrs["sp"].append(rnd.uniform(2.0, 9.0))
        pts.append((0.0, 0.0, 0.0))
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [])
    for k, vals in attrs.items():
        a = me.attributes.new(k, "FLOAT", "POINT"); a.data.foreach_set("value", vals)
    o = S.new_obj(name, me, coll)
    md = o.modifiers.new("Orbit", "NODES"); md.node_group = _debris_group()
    ids = {it.name: it.identifier for it in md.node_group.interface.items_tree if it.in_out == "INPUT"}
    getattr(md.properties.inputs, ids["Protos"]).value = proto_coll
    return o, md, ids


def _debris_group():
    ng = bpy.data.node_groups.get("DebrisOrbit")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("DebrisOrbit", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    I.new_socket("Protos", in_out="INPUT", socket_type="NodeSocketCollection")
    s_ = I.new_socket("Amount", in_out="INPUT", socket_type="NodeSocketFloat"); s_.default_value = 1.0
    s_ = I.new_socket("Lift", in_out="INPUT", socket_type="NodeSocketFloat"); s_.default_value = 0.0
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
    t = st.outputs["Seconds"]
    ang = m("ADD", attr("ph"), m("MULTIPLY", attr("w"), t))
    rad = attr("rad")
    h = m("ADD", attr("h"), m("ADD", m("MULTIPLY", m("SINE", m("ADD", m("MULTIPLY", t, 1.3), attr("ph"))), 1.5), gi.outputs["Lift"]))
    pos = N.new("ShaderNodeCombineXYZ")
    L.new(m("MULTIPLY", rad, m("COSINE", ang)), pos.inputs[0]); L.new(m("MULTIPLY", rad, m("SINE", ang)), pos.inputs[1]); L.new(h, pos.inputs[2])
    # thin out by Amount (keep points whose random value is below it)
    rv = N.new("FunctionNodeRandomValue"); rv.data_type = "FLOAT"
    dele = N.new("GeometryNodeDeleteGeometry"); dele.domain = "POINT"
    L.new(gi.outputs[0], dele.inputs["Geometry"]); L.new(m("GREATER_THAN", rv.outputs[0], gi.outputs["Amount"]), dele.inputs["Selection"])
    sp = N.new("GeometryNodeSetPosition")
    L.new(dele.outputs[0], sp.inputs["Geometry"]); L.new(pos.outputs[0], sp.inputs["Position"])
    ci = N.new("GeometryNodeCollectionInfo"); ci.transform_space = "ORIGINAL"
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    L.new(gi.outputs["Protos"], ci.inputs["Collection"])
    iop = N.new("GeometryNodeInstanceOnPoints")
    L.new(sp.outputs[0], iop.inputs["Points"]); L.new(ci.outputs[0], iop.inputs["Instance"])
    iop.inputs["Pick Instance"].default_value = True
    L.new(m("ROUND", attr("idx")), iop.inputs["Instance Index"])
    rot = N.new("ShaderNodeCombineXYZ")
    L.new(m("MULTIPLY", t, attr("sp")), rot.inputs[0]); L.new(m("MULTIPLY", t, m("MULTIPLY", attr("sp"), 0.7)), rot.inputs[1]); L.new(ang, rot.inputs[2])
    L.new(rot.outputs[0], iop.inputs["Rotation"])
    L.new(attr("sc"), iop.inputs["Scale"])
    L.new(iop.outputs[0], go.inputs[0])
    return ng


# ============================================================================= rain
def rain_material(name="Rain", strength=0.4):
    """Transparent streaks that fall in the material's own space (for planes hung in front of a camera)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (110.0, 1.4, 1.0)
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(14))
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 0.0
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    mask = _m(nt, "MULTIPLY", _m(nt, "SUBTRACT", n.outputs["Fac"], 0.7), 9.0, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.75, 0.8, 0.82, 1)
    em.inputs["Strength"].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_m(nt, "MULTIPLY", mask, 0.25), mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mp.inputs["Location"].default_value = (0, 0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1, index=1)
    mp.inputs["Location"].default_value = (0, 1.4 * 14.0 * 40.0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1 + 40 * 24, index=1)
    for fc in (m.node_tree.animation_data.action.fcurves if hasattr(m.node_tree.animation_data.action, "fcurves") else []):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    return m


def rain_planes(cam, mat, coll):
    """Two streak planes hung in front of the camera (near and far)."""
    out = []
    for i, (d, sz) in enumerate(((1.2, 1.6), (6.0, 7.0))):
        o = S.grid("Rain%d_%s" % (i, cam.name), sz, sz * 1.8, 1, 1, mat, coll)
        o.parent = cam
        o.location = (0, 0, -d); o.rotation_euler = (0, 0, 0)
        o.visible_shadow = False
        out.append(o)
    return out
