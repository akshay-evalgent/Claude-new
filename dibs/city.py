"""The city block after a blizzard (and the same block in spring).

World (metres): the street runs along X with its centre line on y = 0. Asphalt |y| < 5 (a parking
lane 2.2 m wide along each curb), curbs to |y| = 5.15 (top z = CURB_Z), parkway strips (snow over
grass, the street trees, the hydrant) to 6.9, sidewalks to 8.4, front yards to 11, then the facades of
brick three-flats (bays, limestone sills, cornices, stoops). Your building is on the north side over
x -1.2..7.6; the parking spot is the north parking lane over SPOT; the fire hydrant stands in the
parkway right beside it, buried in the snowbank all winter.

Everything snowy carries a "Melt" Geometry Nodes modifier that squashes it to its floor, unevenly,
over the spring melt, and every material that changes with the season reads one keyed value.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
CURB_Y, CURB_Z = 5.0, 0.15
PARK_Y = (5.15, 6.9)
WALK_Y = (6.9, 8.4)
YARD_Y = (8.4, 11.0)
FACADE_Y = 11.0
YARD_Z = 0.25
SPOT = (0.0, 6.4, 2.8, 5.0)                 # x0, x1, y0, y1
HYDRANT = Vector((1.1, 5.62, CURB_Z))      # beside the front bumper of a car parked in the spot
RED_CURB = (-3.4, 5.6)                      # painted no-parking curb, 4.5 m either side of the hydrant
SNOW = []                                   # (object, floor z) of everything that melts


# ============================================================================= helpers
def model(name, coll, loc, rot_z=0.0, scale=1.0):
    return S.import_gltf(name, coll, Vector(loc), math.radians(rot_z), scale)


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


def boxes(name, bx, mats, coll=None, matrix=None):
    """Many boxes in one mesh: bx = [((x0,y0,z0),(x1,y1,z1), mat_index), ...], optionally transformed."""
    verts, faces, idx = [], [], []
    for b in bx:
        (x0, y0, z0), (x1, y1, z1) = b[0], b[1]
        mi = b[2] if len(b) > 2 else 0
        o = len(verts)
        vs = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        if matrix is not None:
            vs = [tuple(matrix @ Vector(v)) for v in vs]
        verts += vs
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(o + i for i in q)); idx.append(mi)
    return mesh_from(name, verts, faces, mats, idx, coll)


def rect_minus(rect, holes):
    """Split rect (x0,y0,x1,y1) into rectangles that avoid the holes."""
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


def keyed_value(nt, keys, interp="LINEAR"):
    """A Value node keyed at [(frame, value), ...] (interp CONSTANT for switches)."""
    v = nt.nodes.new("ShaderNodeValue")
    for fr, val in keys:
        v.outputs[0].default_value = val
        v.outputs[0].keyframe_insert("default_value", frame=fr)
    ad = nt.animation_data
    if ad and ad.action:
        import storm
        for fc in storm._fcurves(ad.action):
            if fc.data_path.startswith(f'nodes["{v.name}"]'):
                for k in fc.keyframe_points:
                    k.interpolation = interp
    return v.outputs[0]


SEASON = []    # [(frame, value)] set by the scene before materials are built: 0 = winter, 1 = spring
NIGHT = []     # [(frame, value)] 1 when the street is dark (window and lamp glow)


def season(nt):
    return keyed_value(nt, SEASON or [(1, 0.0)])


def night(nt):
    return keyed_value(nt, NIGHT or [(1, 0.0)], "CONSTANT")


# ============================================================================= materials
def tex_set(nt, tex, size, tint=(1, 1, 1), proj="BOX", rough_mul=1.0, coord="Object"):
    """Colour, roughness and normal outputs of a Poly Haven texture set."""
    d = os.path.join(A, "tex", tex)
    mp, _ = S._mapping(nt, size, coord)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj=proj); nt.links.new(mp.outputs[0], diff.inputs[0])
    col = S._mix(nt, 1.0, diff.outputs["Color"], tint, blend="MULTIPLY")
    r = S._tex(nt, os.path.join(d, "rough.jpg"), True, proj=proj); nt.links.new(mp.outputs[0], r.inputs[0])
    rough = S._math(nt, "MULTIPLY", r.outputs["Color"], rough_mul)
    n = S._tex(nt, os.path.join(d, "nor.jpg"), True, proj=proj); nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    return col, rough, nm.outputs["Normal"]


def pbr(name, tex, size, tint=(1, 1, 1), rough_mul=1.0, proj="BOX", nstr=1.0):
    m, nt, b = S._new_mat(name)
    c, r, n = tex_set(nt, tex, size, tint, proj, rough_mul)
    nt.links.new(c, b.inputs["Base Color"]); nt.links.new(r, b.inputs["Roughness"])
    n.node.inputs["Strength"].default_value = nstr
    nt.links.new(n, b.inputs["Normal"])
    return m


def snow_material(name="Snow", size=2.5):
    """Snow; it turns grey, wet and glossy as the season turns."""
    m, nt, b = S._new_mat(name)
    c, r, n = tex_set(nt, "snow_02", size, (0.93, 0.95, 1.0), rough_mul=0.9)
    sn = season(nt)
    wet = S._math(nt, "MINIMUM", S._math(nt, "MULTIPLY", sn, 2.5), 1.0)
    nt.links.new(S._mix(nt, wet, c, S._mix(nt, 1.0, c, (0.62, 0.64, 0.66), blend="MULTIPLY")), b.inputs["Base Color"])
    nt.links.new(S._mix(nt, wet, r, 0.12, kind="FLOAT"), b.inputs["Roughness"])
    nt.links.new(n, b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.4
    return m


def road_material(name="Road"):
    """Winter: packed grey snow with dark slushy tyre tracks down the driving lanes. Spring: wet asphalt
    with puddles."""
    m, nt, b = S._new_mat(name)
    cs, rs, ns = tex_set(nt, "snow_02", 3.0, (0.74, 0.76, 0.8), rough_mul=0.8)
    c2, r2, n2 = tex_set(nt, "asphalt_02", 3.0, (0.55, 0.55, 0.56))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    wob = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", S._noise(nt, tc.outputs["Object"], 0.15, 2.0, 0.5), 0.5), 0.5)
    y = S._math(nt, "ADD", sep.outputs[1], wob)
    track = None
    for c in (-2.25, -0.75, 0.75, 2.25):
        k = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", 0.33, S._math(nt, "ABSOLUTE", S._math(nt, "SUBTRACT", y, c))), 5.0, True)
        track = k if track is None else S._math(nt, "MAXIMUM", track, k)
    grit = S._noise(nt, tc.outputs["Object"], 3.0, 4.0, 0.6)
    track = S._math(nt, "MULTIPLY", track, S._math(nt, "ADD", 0.55, S._math(nt, "MULTIPLY", grit, 0.6)), True)
    slush = S._mix(nt, 1.0, c2, (0.45, 0.42, 0.4), blend="MULTIPLY")
    winter_c = S._mix(nt, track, cs, slush)
    winter_r = S._mix(nt, track, rs, 0.18, kind="FLOAT")
    sn = season(nt)
    pud = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", S._noise(nt, tc.outputs["Object"], 0.35, 2.0, 0.5), 0.52), 9.0, True)
    wetc = S._mix(nt, S._math(nt, "MULTIPLY", pud, 0.8), c2, S._mix(nt, 1.0, c2, (0.35, 0.36, 0.38), blend="MULTIPLY"))
    nt.links.new(S._mix(nt, sn, winter_c, wetc), b.inputs["Base Color"])
    nt.links.new(S._mix(nt, sn, winter_r, S._mix(nt, pud, S._math(nt, "MULTIPLY", r2, 0.55), 0.03, kind="FLOAT"), kind="FLOAT"), b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeMix"); nm.data_type = "VECTOR"
    nt.links.new(S._math(nt, "MAXIMUM", sn, track), nm.inputs[0]); nt.links.new(ns, nm.inputs[4]); nt.links.new(n2, nm.inputs[5])
    nt.links.new(nm.outputs[1], b.inputs["Normal"])
    return m


def window_material(name):
    """Old double-hung glass: dark and reflective by day; some windows glow warm when the street is dark."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.75
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    sepc = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vor.outputs["Color"], sepc.inputs[0])
    room = sepc.outputs[0]
    b.inputs["Base Color"].default_value = (0.012, 0.013, 0.016, 1)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    lit = S._math(nt, "GREATER_THAN", room, 0.45)
    b.inputs["Emission Color"].default_value = (1.0, 0.66, 0.36, 1)
    nt.links.new(S._math(nt, "MULTIPLY", S._math(nt, "MULTIPLY", lit, night(nt)), S._math(nt, "ADD", 0.6, sepc.outputs[1])),
                 b.inputs["Emission Strength"])
    return m


def materials():
    M = {
        "snow": snow_material(),
        "road": road_material(),
        "spot": pbr("SpotAsphalt", "asphalt_02", 3.0, (0.5, 0.5, 0.51), 0.8),
        "walk": pbr("Walk", "concrete_pavement", 2.0, (0.72, 0.72, 0.72)),
        "curb": pbr("Curb", "rough_concrete", 1.2, (0.62, 0.62, 0.6)),
        "redcurb": pbr("RedCurb", "rough_concrete", 1.2, (0.55, 0.06, 0.04), 0.7),
        "grass": pbr("Grass", "withered_grass", 2.0, (0.75, 0.72, 0.6)),
        "stone": pbr("Limestone", "rough_concrete", 1.0, (0.78, 0.74, 0.66)),
        "brick_r": pbr("BrickRed", "red_brick_03", 2.2, (0.95, 0.9, 0.88)),
        "brick_b": pbr("BrickBrown", "brown_brick_02", 2.2, (0.9, 0.86, 0.82)),
        "brick_y": pbr("BrickYellow", "yellow_bricks", 2.2, (0.95, 0.92, 0.85)),
        "wood": pbr("Wood", "fine_grained_wood", 1.0, (0.5, 0.36, 0.24)),
        "glass": window_material("WindowGlass"),
        "frame_w": S.flat("FrameWhite", (0.78, 0.78, 0.75), 0.4),
        "frame_k": S.flat("FrameBlack", (0.03, 0.03, 0.03), 0.4),
        "iron": S.flat("Iron", (0.015, 0.015, 0.015), 0.45, 0.6),
        "cornice_g": S.flat("CorniceGreen", (0.05, 0.12, 0.09), 0.45, 0.3),
        "cornice_k": S.flat("CorniceBlack", (0.03, 0.03, 0.035), 0.45, 0.3),
        "cornice_c": S.flat("CorniceCream", (0.62, 0.58, 0.48), 0.5, 0.2),
        "door_r": S.flat("DoorRed", (0.3, 0.03, 0.03), 0.35, coat=0.6),
        "door_g": S.flat("DoorGreen", (0.03, 0.12, 0.07), 0.35, coat=0.6),
        "door_k": S.flat("DoorBlack", (0.02, 0.02, 0.02), 0.35, coat=0.6),
        "roof": S.flat("RoofTar", (0.05, 0.05, 0.05), 0.8),
        "bark": S.flat("Bark", (0.07, 0.06, 0.05), 0.85),
        "bud": S.flat("Bud", (0.25, 0.45, 0.08), 0.6),
    }
    return M


# ============================================================================= melt
_MELT = {}


def melt_group():
    """Geometry Nodes: squash the geometry down to `Floor` (object space) between frames Start and End,
    unevenly (a noise decides which parts go first); with `Shrink`, also pull it in towards its centre."""
    if "g" in _MELT:
        return _MELT["g"]
    ng = bpy.data.node_groups.new("Melt", "GeometryNodeTree")
    I = ng.interface
    I.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for nm, dv in (("Floor", 0.0), ("Start", 1e5), ("End", 1e5 + 1), ("Shrink", 0.0), ("Scale", 1.3), ("Zw", 1.0), ("Round", 1.0)):
        s = I.new_socket(nm, in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = dv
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
    st = N.new("GeometryNodeInputSceneTime")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sep.inputs[0])
    # Zw 0 samples the noise in plan only: every column then sinks as one, so stacked blocks never hang in the air
    zw = N.new("ShaderNodeCombineXYZ"); zw.inputs[0].default_value = 1.0; zw.inputs[1].default_value = 1.0
    L.new(gi.outputs["Zw"], zw.inputs[2])
    npos = N.new("ShaderNodeVectorMath"); npos.operation = "MULTIPLY"
    L.new(pos.outputs[0], npos.inputs[0]); L.new(zw.outputs[0], npos.inputs[1])
    nz = N.new("ShaderNodeTexNoise"); L.new(npos.outputs[0], nz.inputs["Vector"])
    L.new(gi.outputs["Scale"], nz.inputs["Scale"]); nz.inputs["Detail"].default_value = 3.0
    prog = m("DIVIDE", m("SUBTRACT", st.outputs["Frame"], gi.outputs["Start"]), m("SUBTRACT", gi.outputs["End"], gi.outputs["Start"]))
    nf = nz.outputs["Fac"]
    p = m("MINIMUM", m("MAXIMUM", m("SUBTRACT", m("MULTIPLY", prog, 1.9), m("MULTIPLY", nf, 0.9)), 0.0), 1.0)
    keep = m("SUBTRACT", 1.0, p)
    z = m("ADD", gi.outputs["Floor"], m("MULTIPLY", m("SUBTRACT", sep.outputs[2], gi.outputs["Floor"]), keep))
    shrink = m("SUBTRACT", 1.0, m("MULTIPLY", p, gi.outputs["Shrink"]))
    bb = N.new("GeometryNodeBoundBox"); L.new(gi.outputs[0], bb.inputs[0])
    ctr = N.new("ShaderNodeVectorMath"); ctr.operation = "ADD"
    L.new(bb.outputs["Min"], ctr.inputs[0]); L.new(bb.outputs["Max"], ctr.inputs[1])
    half = N.new("ShaderNodeVectorMath"); half.operation = "SCALE"; L.new(ctr.outputs[0], half.inputs[0])
    half.inputs["Scale"].default_value = 0.5
    cxy = N.new("ShaderNodeSeparateXYZ"); L.new(half.outputs[0], cxy.inputs[0])
    x = m("ADD", cxy.outputs[0], m("MULTIPLY", m("SUBTRACT", sep.outputs[0], cxy.outputs[0]), shrink))
    y = m("ADD", cxy.outputs[1], m("MULTIPLY", m("SUBTRACT", sep.outputs[1], cxy.outputs[1]), shrink))
    comb = N.new("ShaderNodeCombineXYZ"); L.new(x, comb.inputs[0]); L.new(y, comb.inputs[1]); L.new(z, comb.inputs[2])
    store = N.new("GeometryNodeStoreNamedAttribute"); store.data_type = "FLOAT"; store.domain = "POINT"
    store.inputs["Name"].default_value = "meltp"
    L.new(gi.outputs[0], store.inputs["Geometry"]); L.new(p, store.inputs["Value"])
    sp = N.new("GeometryNodeSetPosition"); L.new(store.outputs[0], sp.inputs["Geometry"]); L.new(comb.outputs[0], sp.inputs["Position"])
    # melting rounds things off: blend each point towards its neighbours' average as it goes
    pos2 = N.new("GeometryNodeInputPosition")
    blur = N.new("GeometryNodeBlurAttribute"); blur.data_type = "FLOAT_VECTOR"
    L.new(pos2.outputs[0], blur.inputs["Value"]); blur.inputs["Iterations"].default_value = 6
    mp_ = N.new("GeometryNodeInputNamedAttribute"); mp_.data_type = "FLOAT"; mp_.inputs["Name"].default_value = "meltp"
    mix = N.new("ShaderNodeMix"); mix.data_type = "VECTOR"
    # (Round scales it down for stacked blocks: blurring pulls each block in towards its own centre)
    L.new(m("MULTIPLY", m("MINIMUM", m("MULTIPLY", mp_.outputs["Attribute"], 1.6), 0.9), gi.outputs["Round"]), mix.inputs[0])
    L.new(pos2.outputs[0], mix.inputs[4]); L.new(blur.outputs[0], mix.inputs[5])
    sp2 = N.new("GeometryNodeSetPosition"); L.new(sp.outputs[0], sp2.inputs["Geometry"]); L.new(mix.outputs[1], sp2.inputs["Position"])
    L.new(sp2.outputs[0], go.inputs[0])
    _MELT["g"] = ng
    return ng


def gn_input(md, ident, value):
    """Set a Geometry Nodes modifier input (Blender 5 keeps them under md.properties.inputs)."""
    try:
        getattr(md.properties.inputs, ident).value = value
    except AttributeError:
        md[ident] = value


def add_melt(o, floor, start=None, end=None, shrink=0.0, scale=1.3, zw=1.0, round_=1.0):
    """Give o the melt modifier (start/end default to the scene's spring melt, set in MELT_FRAMES; for
    stacked blocks zw 0, so each column sinks as one, and little rounding, so they stay touching)."""
    md = o.modifiers.new("Melt", "NODES"); md.node_group = melt_group()
    ids = {it.name: it.identifier for it in md.node_group.interface.items_tree if it.in_out == "INPUT"}
    a, b = MELT_FRAMES if start is None else (start, end)
    for k, v in (("Floor", floor), ("Start", a), ("End", b), ("Shrink", shrink), ("Scale", scale), ("Zw", zw), ("Round", round_)):
        gn_input(md, ids[k], float(v))
    SNOW.append((o, floor))
    return md


MELT_FRAMES = (1e5, 1e5 + 1)


def lumpy(o, strength=0.12, scale=0.35, subdiv=2, seed=0):
    """Soften a blocky snow mesh: subdivide and push it about with a clouds texture."""
    if subdiv:
        sm = o.modifiers.new("soft", "SUBSURF"); sm.levels = subdiv; sm.render_levels = subdiv
    d = o.modifiers.new("lumps", "DISPLACE")
    tx = bpy.data.textures.new(o.name + "Lumps", "CLOUDS"); tx.noise_scale = scale; tx.noise_depth = 2
    d.texture = tx; d.strength = strength; d.mid_level = 0.5; d.texture_coords = "GLOBAL"
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ============================================================================= ground
def ground(M, coll):
    out = {}
    S.box("Road", (-80, -CURB_Y, -0.1), (80, CURB_Y, 0.0), M["road"], coll)
    spot = S.box("SpotClear", (SPOT[0] - 0.1, SPOT[2] - 0.05, -0.05), (SPOT[1] + 0.1, SPOT[3], 0.003), M["spot"], coll)
    out["spot"] = spot
    for sg in (1, -1):
        y0, y1 = sorted((sg * CURB_Y, sg * PARK_Y[0]))
        if sg > 0:
            for a, b, mk in ((-80, RED_CURB[0], "curb"), (RED_CURB[0], RED_CURB[1], "redcurb"), (RED_CURB[1], 80, "curb")):
                S.box(f"Curb{sg}_{a}", (a, y0, -0.1), (b, y1, CURB_Z), M[mk], coll)
        else:
            S.box(f"Curb{sg}", (-80, y0, -0.1), (80, y1, CURB_Z), M["curb"], coll)
        y0, y1 = sorted((sg * PARK_Y[0], sg * PARK_Y[1]))
        S.box(f"Parkway{sg}", (-80, y0, -0.1), (80, y1, CURB_Z - 0.01), M["grass"], coll)
        y0, y1 = sorted((sg * WALK_Y[0], sg * WALK_Y[1]))
        S.box(f"Sidewalk{sg}", (-80, y0, -0.1), (80, y1, CURB_Z + 0.02), M["walk"], coll)
        y0, y1 = sorted((sg * YARD_Y[0], sg * (FACADE_Y + 0.4)))
        S.box(f"Yards{sg}", (-80, y0, -0.1), (80, y1, YARD_Z - 0.02), M["grass"], coll)
    return out


def snow_cover(M, coll, holes_n=(), holes_s=(), seed=5):
    """The blizzard's snow on parkways, yards and the edges of the shovelled sidewalks."""
    rnd = random.Random(seed)
    objs = []
    for sg, holes in ((1, holes_n), (-1, holes_s)):
        bx = []
        y0, y1 = sorted((sg * PARK_Y[0], sg * PARK_Y[1]))
        for a, b_, c, d in rect_minus((-80, y0, 80, y1), [h for h in holes if h[1] < y1 and h[3] > y0]):
            bx.append(((a, b_, CURB_Z - 0.05), (c, d, CURB_Z + 0.3)))
        y0, y1 = sorted((sg * WALK_Y[0], sg * WALK_Y[1]))
        inner = (y0 + 0.28, y1 - 0.28) if sg > 0 else (y0 + 0.28, y1 - 0.28)
        bx.append(((-80, y0, CURB_Z), (80, inner[0], CURB_Z + 0.16)))
        bx.append(((-80, inner[1], CURB_Z), (80, y1, CURB_Z + 0.16)))
        y0, y1 = sorted((sg * YARD_Y[0], sg * FACADE_Y))
        for a, b_, c, d in rect_minus((-80, y0, 80, y1), [h for h in holes if h[1] < y1 and h[3] > y0]):
            bx.append(((a, b_, YARD_Z - 0.05), (c, d, YARD_Z + 0.34)))
        o = boxes(f"SnowCover{sg}", bx, [M["snow"]], coll)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.6], cuts=1, use_grid_fill=True)
        bm.to_mesh(o.data); bm.free()
        lumpy(o, 0.1, 0.5, 2)
        add_melt(o, CURB_Z - 0.06 if sg else 0, shrink=0.0, scale=0.6)
        objs.append(o)
    return objs


def bank(name, pts, M, coll, width=0.9, height=0.7, seed=0, floor=0.0):
    """A plowed snowbank along a polyline of (x, y) points: a heightfield ridge, rounded across, its
    crest wandering in height, tapering at both ends."""
    rnd = random.Random(seed)
    ox, oy = rnd.uniform(0, 100), rnd.uniform(0, 100)
    from mathutils import noise
    P = [Vector((p[0], p[1], 0)) for p in pts]
    total = sum((b_ - a_).length for a_, b_ in zip(P, P[1:]))
    nu = max(4, int(total / 0.22)); nv = 12
    verts, faces = [], []
    seg_len = [(b_ - a_).length for a_, b_ in zip(P, P[1:])]
    for i in range(nu + 1):
        s_ = total * i / nu
        k, acc = 0, 0.0
        while k < len(seg_len) - 1 and acc + seg_len[k] < s_:
            acc += seg_len[k]; k += 1
        d = (P[k + 1] - P[k]).normalized()
        c = P[k] + d * (s_ - acc)
        side = Vector((-d.y, d.x, 0))
        end = min(1.0, s_ / 0.7, (total - s_) / 0.7)
        taper = math.sin(0.5 * math.pi * max(0.0, end)) ** 0.7
        hw = width / 2 * (0.75 + 0.25 * taper) * (0.9 + 0.2 * noise.noise(Vector((s_ * 0.6 + ox, oy, 0))))
        crest = height * taper * (0.8 + 0.35 * noise.noise(Vector((s_ * 0.45 + ox, oy + 5, 0))))
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            prof = max(0.0, math.cos(0.5 * math.pi * v)) ** 1.2
            z = floor + crest * prof + 0.03 * noise.noise(Vector((s_ * 3 + ox, v * 2, 0)))
            verts.append(c + side * (v * hw * (1.0 + 0.15 * (1 - prof))) + Vector((0, 0, max(floor - 0.03, z))))
    for i in range(nu):
        for j in range(nv):
            a_ = i * (nv + 1) + j
            faces.append((a_, a_ + 1, a_ + nv + 2, a_ + nv + 1))
    o = mesh_from(name, verts, faces, [M["snow"]], coll=coll, smooth=True)
    lumpy(o, 0.05, 0.35, 1)
    add_melt(o, floor - 0.02, shrink=0.15)
    return o


# ============================================================================= buildings
def _window(bx, u0, u1, v0, v1, depth=0.2, sill=True, lintel=True, bars=True, frame=1, glass=2, stone=3, snow=None):
    """Window into a facade (face plane y=0, wall into +y): frame, sash bars, glass, limestone sill and
    lintel; snow on the sill (into `snow`)."""
    t = 0.06
    gy = depth
    bx.append(((u0, gy - 0.02, v0), (u1, gy + 0.02, v1), glass))
    for a, b, c, d in ((u0, u0 + t, v0, v1), (u1 - t, u1, v0, v1), (u0, u1, v0, v0 + t), (u0, u1, v1 - t, v1)):
        bx.append(((a, gy - 0.06, c), (b, gy, d), frame))
    if bars:
        vm = (v0 + v1) / 2
        bx.append(((u0, gy - 0.08, vm - 0.035), (u1, gy - 0.01, vm + 0.035), frame))
    if sill:
        bx.append(((u0 - 0.1, -0.09, v0 - 0.12), (u1 + 0.1, depth, v0), stone))
        if snow is not None:
            snow.append(((u0 - 0.08, -0.085, v0), (u1 + 0.08, 0.02, v0 + 0.06)))
    if lintel:
        bx.append(((u0 - 0.08, -0.03, v1), (u1 + 0.08, 0.04, v1 + 0.24), stone))


def walkup(name, cx, side, W, M, coll, brick="brick_r", cornice="cornice_g", floors=3, bay=True, door_left=True,
           door="door_g", frames="frame_w", seed=0, D=14.0):
    """A brick walk-up: raised first floor over a garden level, optional angled bay, limestone trim,
    sheet-metal cornice, stoop with iron rails, all built facing -Y and turned to face the street."""
    rnd = random.Random(seed)
    root = bpy.data.objects.new(name, None); S.link(root, coll)
    root.location = (cx, side * FACADE_Y, YARD_Z - 0.02)
    root.rotation_euler = (0, 0, 0 if side > 0 else math.pi)
    w2 = W / 2
    FH = 3.05
    base = 1.25                         # first floor level above the yard
    top = base + floors * FH + 0.3
    mats = [M[brick], M[frames], M["glass"], M["stone"], M[cornice], M[door], M["iron"], M["roof"]]
    B, F_, G, ST, CO, DO, IR, RF = range(8)
    bx, snow = [], []
    # body behind the facade
    bx.append(((-w2, 0.32, 0), (w2, D, top), B))
    bx.append(((-w2 + 0.1, 0.4, top - 0.05), (w2 - 0.1, D - 0.1, top + 0.02), RF))
    # facade layout
    bay_w = 2.1 if bay else 0.0
    pr = 0.85
    bay_c = (w2 - 2.25) if door_left else (-w2 + 2.25)
    door_u = (-w2 + 1.15) if door_left else (w2 - 1.15)
    flat_cols = []
    lo, hi = -w2 + 0.6, w2 - 0.6
    if bay:
        if door_left:
            flat_cols = [door_u, (door_u + (bay_c - bay_w / 2 - 0.9)) / 2 + 0.55]
        else:
            flat_cols = [door_u, (door_u + (bay_c + bay_w / 2 + 0.9)) / 2 - 0.55]
    else:
        flat_cols = [lo + 0.7, 0.0, hi - 0.7]
    holes = []
    ww = 0.95
    for fl in range(floors):
        v0 = base + fl * FH + 0.75; v1 = v0 + 1.75
        for u in flat_cols:
            if fl == 0 and abs(u - door_u) < 0.01:
                continue
            holes.append((u - ww / 2, v0, u + ww / 2, v1))
    # garden-level windows
    for u in flat_cols:
        if abs(u - door_u) > 0.01:
            holes.append((u - 0.45, 0.25, u + 0.45, 0.95))
    # door + transom
    holes.append((door_u - 0.55, base, door_u + 0.55, base + 2.75))
    if bay:
        holes.append((bay_c - bay_w / 2 - pr, 0.0, bay_c + bay_w / 2 + pr, base + floors * FH + 0.1))
    for a, b, c, d in rect_minus((-w2, 0, w2, top), holes):
        bx.append(((a, 0, b), (c, 0.32, d), B))
    for (u0, v0, u1, v1) in holes:
        if u1 - u0 < 1.3 and v1 - v0 < 2.0:
            _window(bx, u0, u1, v0, v1, 0.2, sill=True, lintel=v0 > 0.5, bars=v1 - v0 > 1.0, snow=snow)
    # door: recessed panel, transom, limestone surround
    bx.append(((door_u - 0.55, 0.28, base), (door_u + 0.55, 0.32, base + 2.15), DO))
    bx.append(((door_u - 0.55, 0.2, base + 2.15), (door_u + 0.55, 0.26, base + 2.2), F_))
    bx.append(((door_u - 0.5, 0.26, base + 2.2), (door_u + 0.5, 0.3, base + 2.7), G))
    bx.append(((door_u - 0.72, -0.06, base), (door_u - 0.55, 0.32, base + 2.95), ST))
    bx.append(((door_u + 0.55, -0.06, base), (door_u + 0.72, 0.32, base + 2.95), ST))
    bx.append(((door_u - 0.8, -0.1, base + 2.75), (door_u + 0.8, 0.32, base + 3.0), ST))
    # limestone bands: water table and the sill course of the first floor
    bx.append(((-w2 - 0.02, -0.05, base - 0.15), (w2 + 0.02, 0.32, base), ST))
    if bay:
        # angled bay: front face + two 45-degree faces, each with windows per floor
        fw = bay_w
        p_l = Vector((bay_c - fw / 2 - pr, 0, 0)); p_fl = Vector((bay_c - fw / 2, -pr, 0))
        p_fr = Vector((bay_c + fw / 2, -pr, 0)); p_r = Vector((bay_c + fw / 2 + pr, 0, 0))
        for (pa, pb) in ((p_l, p_fl), (p_fl, p_fr), (p_fr, p_r)):
            L = (pb - pa).length
            d = (pb - pa) / L
            nrm = Vector((d.y, -d.x, 0))     # outward (towards -y)
            mtx = Matrix(((d.x, -nrm.x, 0, pa.x), (d.y, -nrm.y, 0, pa.y), (0, 0, 1, 0), (0, 0, 0, 1)))
            fb = []
            wh = []
            wwb = min(0.95, L - 0.4)
            for fl in range(floors):
                v0 = base + fl * FH + 0.75; v1 = v0 + 1.75
                wh.append((L / 2 - wwb / 2, v0, L / 2 + wwb / 2, v1))
            wh.append((L / 2 - 0.35, 0.25, L / 2 + 0.35, 0.95))
            hb = base + floors * FH + 0.1
            for a, b, c, d_ in rect_minus((0, 0, L, hb), wh):
                fb.append(((a, 0, b), (c, 0.3, d_), B))
            for (u0, v0, u1, v1) in wh:
                _window(fb, u0, u1, v0, v1, 0.18, sill=True, lintel=v0 > 0.5, bars=v1 - v0 > 1.0, snow=None)
            fb.append(((-0.02, -0.05, base - 0.15), (L + 0.02, 0.3, base), ST))
            # the bay's own cornice band
            fb.append(((-0.05, -0.22, hb), (L + 0.05, 0.3, hb + 0.35), CO))
            o = boxes(name + "BayFace", fb, mats, coll, matrix=mtx); o.parent = root
            sn = boxes(name + "BaySillSnow", [((u0 - 0.06, -0.085, v0), (u1 + 0.06, 0.02, v0 + 0.06)) for (u0, v0, u1, v1) in wh[:-1]],
                       [M["snow"]], coll, matrix=mtx)
            sn.parent = root; add_melt(sn, 0.0, scale=2.0)
        # bay roof (snow on it)
        hb = base + floors * FH + 0.45
        rb = boxes(name + "BayTop", [((bay_c - fw / 2 - pr, -pr - 0.2, hb - 0.1), (bay_c + fw / 2 + pr, 0.3, hb), CO)], mats, coll)
        rb.parent = root
        bs = boxes(name + "BaySnow", [((bay_c - fw / 2 - 0.3, -pr - 0.1, hb), (bay_c + fw / 2 + 0.3, 0.25, hb + 0.14))], [M["snow"]], coll)
        bs.parent = root; lumpy(bs, 0.03, 0.4, 1); add_melt(bs, hb, scale=2.0)
    # cornice: frieze, brackets, crown; snow on the parapet
    cz = top - 0.75
    bx.append(((-w2 - 0.05, -0.12, cz), (w2 + 0.05, 0.32, cz + 0.45), CO))
    bx.append(((-w2 - 0.2, -0.55, cz + 0.45), (w2 + 0.2, 0.32, cz + 0.62), CO))
    bx.append(((-w2 - 0.25, -0.6, cz + 0.62), (w2 + 0.25, 0.32, cz + 0.75), CO))
    nb = int(W / 0.9)
    for i in range(nb + 1):
        u = -w2 + 0.1 + (W - 0.2) * i / nb
        bx.append(((u - 0.07, -0.5, cz + 0.12), (u + 0.07, -0.12, cz + 0.45), CO))
    snow.append(((-w2 - 0.22, -0.58, cz + 0.75), (w2 + 0.22, 0.2, cz + 0.88)))
    roof_snow = [((-w2 + 0.1, 0.35, top + 0.02), (w2 - 0.1, D - 0.1, top + 0.3))]
    # stoop: limestone steps from the front walk up to the door, cheek walls, iron rails
    sw = 1.5
    nst = 6
    rise = base / nst
    run = 0.3
    for i in range(nst):
        y_front = -(nst - i) * run
        bx.append(((door_u - sw / 2, y_front, 0), (door_u + sw / 2, 0.0, (i + 1) * rise), ST))
        snow.append(((door_u - sw / 2, y_front, (i + 1) * rise), (door_u - sw / 2 + 0.32, y_front + run, (i + 1) * rise + 0.08)))
        snow.append(((door_u + sw / 2 - 0.32, y_front, (i + 1) * rise), (door_u + sw / 2, y_front + run, (i + 1) * rise + 0.08)))
    bx.append(((door_u - sw / 2 - 0.25, -nst * run, 0), (door_u - sw / 2, 0.0, 0.5), ST))
    bx.append(((door_u + sw / 2, -nst * run, 0), (door_u + sw / 2 + 0.25, 0.0, 0.5), ST))
    for sx in (-1, 1):
        ux = door_u + sx * (sw / 2 + 0.05)
        for i in range(nst + 1):
            y = -nst * run + i * run
            z = i * rise
            bx.append(((ux - 0.015, y - 0.015, z), (ux + 0.015, y + 0.015, z + 0.95), IR))
        # rail: a sloped bar made of short segments
        for i in range(nst):
            y = -nst * run + i * run
            bx.append(((ux - 0.025, y, i * rise + 0.92), (ux + 0.025, y + run, (i + 1) * rise + 0.97), IR))
    o = boxes(name + "Body", bx, mats, coll); o.parent = root
    sn = boxes(name + "Snow", snow, [M["snow"]], coll); sn.parent = root
    add_melt(sn, 0.0, scale=2.0)
    rs = boxes(name + "RoofSnow", roof_snow, [M["snow"]], coll); rs.parent = root
    lumpy(rs, 0.05, 1.0, 1); add_melt(rs, top + 0.02, scale=1.0)
    # front walk from the sidewalk to the stoop and the yard fence (in world, before the turn)
    return {"root": root, "door_u": door_u, "W": W, "top": top, "stoop": (door_u, -nst * run), "base": base}


def yard_fences(M, coll, gaps_n, gaps_s):
    """Low iron fences along the inside of the sidewalks, with gaps for the walks."""
    bx = []
    for sg, gaps in ((1, gaps_n), (-1, gaps_s)):
        y = sg * (WALK_Y[1] + 0.06)
        segs = rect_minus((-80, -1, 80, 1), [(g0, -2, g1, 2) for g0, g1 in gaps])
        for a, _, b, _ in segs:
            bx.append(((a, y - 0.02, YARD_Z + 0.75), (b, y + 0.02, YARD_Z + 0.8)))
            bx.append(((a, y - 0.015, YARD_Z + 0.12), (b, y + 0.015, YARD_Z + 0.15)))
            n = int((b - a) / 0.14)
            for i in range(n + 1):
                x = a + (b - a) * i / max(1, n)
                bx.append(((x - 0.01, y - 0.01, YARD_Z - 0.05), (x + 0.01, y + 0.01, YARD_Z + 0.86)))
    return boxes("YardFences", bx, [M["iron"]], coll)


def walks(M, coll, xs_n, xs_s):
    """Front walks from the sidewalk to each stoop (kept shovelled)."""
    bx = []
    for sg, xs in ((1, xs_n), (-1, xs_s)):
        for x, stoop_y in xs:
            y0, y1 = sorted((sg * WALK_Y[1], sg * stoop_y))
            bx.append(((x - 0.6, y0, -0.1), (x + 0.6, y1, YARD_Z + 0.02)))
    return boxes("FrontWalks", bx, [M["walk"]], coll)


# ============================================================================= trees
def street_tree(name, base, M, coll, seed=0, h=7.5):
    """A bare street tree (tapered branch cylinders) with buds that leaf out in spring."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    tips = []

    def branch(p, d, L, r, depth):
        q = p + d * L
        n = 6 if r > 0.05 else 4
        ax = d.normalized()
        side = ax.orthogonal().normalized(); up = ax.cross(side)
        ring0, ring1 = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            off = side * math.cos(a) + up * math.sin(a)
            ring0.append(bm.verts.new(p + off * r)); ring1.append(bm.verts.new(q + off * r * 0.68))
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        if depth == 0 or r < 0.012:
            tips.append(q)
            return
        k = 2 if depth < 4 else rnd.choice((2, 3))
        for _ in range(k):
            nd = (d + Vector((rnd.uniform(-0.75, 0.75), rnd.uniform(-0.75, 0.75), rnd.uniform(0.15, 0.7)))).normalized()
            branch(q, nd, L * rnd.uniform(0.62, 0.8), r * 0.62, depth - 1)
    trunk = h * 0.33
    branch(Vector(base), Vector((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), 1.0)).normalized(), trunk, 0.13, 5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(M["bark"])
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj(name, me, coll)
    return o, tips


def trees(M, coll, xs_n, xs_s, buds_on=None):
    out, tips = [], []
    for sg, xs in ((1, xs_n), (-1, xs_s)):
        for i, x in enumerate(xs):
            o, t = street_tree(f"Tree{sg}_{i}", (x, sg * 6.05, CURB_Z), M, coll, seed=i * 7 + (sg > 0), h=random.Random(i).uniform(6.5, 8.5))
            out.append(o); tips += t
    # buds: one small mesh of leaf clusters on the twig tips, grown in spring by scale keys
    bm = bmesh.new()
    rnd = random.Random(11)
    for p in tips:
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rnd.uniform(0.1, 0.2))
        for v in r["verts"]:
            v.co = v.co * Vector((1.0, 1.0, 0.7)) + p
    me = bpy.data.meshes.new("Buds"); bm.to_mesh(me); bm.free(); me.materials.append(M["bud"])
    buds = S.new_obj("Buds", me, coll)
    return out, buds


# ============================================================================= sky and light
def world(views):
    """One world for every look: an environment texture per view, mixed by keyed factors.
    views: {view: (hdri, strength, rotation_deg)}; returns {view: socket to key 0/1}."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    out = nt.nodes["World Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    prev = None
    facs = {}
    for k, (hdri, strength, rot) in views.items():
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(A, "hdri", hdri + ".hdr"), check_existing=True)
        nt.links.new(mp.outputs[0], env.inputs["Vector"])
        bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        if prev is None:
            prev = bg.outputs[0]
            facs[k] = None
            continue
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(prev, mix.inputs[1]); nt.links.new(bg.outputs[0], mix.inputs[2])
        prev = mix.outputs[0]
        facs[k] = mix.inputs[0]
    nt.links.remove(nt.nodes["Background"].outputs[0].links[0]) if nt.nodes["Background"].outputs[0].links else None
    nt.links.new(prev, out.inputs["Surface"])
    return w, facs


# ============================================================================= the block
PARKED_N = [-23.4, -16.6, -9.9, 10.7, 17.3, 24.0]      # parked car centres, north lane (the spot is x 0..6.4)
PARKED_S = [-19.2, -12.6, -6.0, 0.6, 7.2, 13.8, 20.4]
LANE_Y = 3.9
TREES_N = [-20.0, -13.2, -5.3, 12.9, 20.6]
TREES_S = [-16.0, -9.2, -2.4, 4.4, 11.2, 18.0]
LAMPS = [(8.9, 1), (-13.0, -1), (-24.0, 1), (24.5, -1)]
YOU_CX, YOU_W = 3.4, 8.6


def _row(anchor_cx, anchor_w, x_lo, x_hi, seed):
    rnd = random.Random(seed)
    out = [(anchor_cx, anchor_w)]
    x = anchor_cx + anchor_w / 2
    while x < x_hi:
        w = rnd.uniform(7.6, 9.2); x += 1.0
        out.append((x + w / 2, w)); x += w
    x = anchor_cx - anchor_w / 2
    while x > x_lo:
        w = rnd.uniform(7.6, 9.2); x -= 1.0
        out.append((x - w / 2, w)); x -= w
    return sorted(out)


def build_block(M):
    coll = S.collection("Block")
    R = {"M": M}
    R["ground"] = ground(M, coll)
    bricks = ["brick_r", "brick_b", "brick_y"]
    cornices = ["cornice_g", "cornice_k", "cornice_c"]
    doors = ["door_g", "door_r", "door_k"]
    R["buildings"] = []
    walks_n, walks_s, gaps_n, gaps_s = [], [], [], []
    for side, anchor, seed in ((1, (YOU_CX, YOU_W), 3), (-1, (1.5, 8.4), 8)):
        rnd = random.Random(seed + 40)
        for i, (cx, w) in enumerate(_row(anchor[0], anchor[1], -48, 52, seed)):
            you = side > 0 and abs(cx - YOU_CX) < 0.01
            b = walkup(("You" if you else f"Bldg{side}_{i}"), cx, side, w, M, coll,
                       brick="brick_r" if you else rnd.choice(bricks),
                       cornice="cornice_g" if you else rnd.choice(cornices),
                       floors=3 if you else rnd.choice((2, 3, 3)), bay=True if you else rnd.random() < 0.75,
                       door_left=True if you else rnd.random() < 0.5, door="door_r" if you else rnd.choice(doors),
                       frames="frame_w" if you or rnd.random() < 0.6 else "frame_k", seed=i * 13 + seed)
            b["cx"] = cx; b["side"] = side
            R["buildings"].append(b)
            if you:
                R["you_bldg"] = b
            wx = cx + side * b["door_u"]
            stoop_y = FACADE_Y + b["stoop"][1]
            (walks_n if side > 0 else walks_s).append((wx, stoop_y))
            (gaps_n if side > 0 else gaps_s).append((wx - 0.62, wx + 0.62))
    R["walks"] = walks(M, coll, walks_n, walks_s)
    R["fences"] = yard_fences(M, coll, gaps_n, gaps_s)
    holes_n = [(g0, YARD_Y[0] - 0.1, g1, FACADE_Y + 0.1) for g0, g1 in gaps_n]
    holes_s = [(g0, -FACADE_Y - 0.1, g1, -YARD_Y[0] + 0.1) for g0, g1 in gaps_s]
    # the parkway is cut through where people cross to the cars (and where the walks meet the street)
    holes_n += [(x - 0.5, PARK_Y[0] - 0.1, x + 0.5, PARK_Y[1] + 0.1) for x, _ in walks_n]
    holes_s += [(x - 0.5, -PARK_Y[1] - 0.1, x + 0.5, -PARK_Y[0] + 0.1) for x, _ in walks_s]
    R["cover"] = snow_cover(M, coll, holes_n, holes_s)
    R["trees"], R["buds"] = trees(M, coll, TREES_N, TREES_S)
    # plowed banks along both curbs (behind the parked cars), piles in the gaps between them
    bk = S.collection("Banks")
    R["banks"] = []
    for sg, parked in ((1, PARKED_N), (-1, PARKED_S)):
        segs = [(-70.0, SPOT[0] - 0.9), (SPOT[1] + 0.9, 70.0)] if sg > 0 else [(-70.0, 70.0)]
        for a, b in segs:
            R["banks"].append(bank(f"CurbBank{sg}_{int(a)}", [(a, sg * 5.0), (b, sg * 5.0)], M, bk, 1.3, 0.62, seed=int(a) + sg * 3,
                                   floor=0.0))
        xs = sorted(parked + ([(SPOT[0] + SPOT[1]) / 2] if sg > 0 else []))
        for x0, x1 in zip(xs, xs[1:]):
            gx = (x0 + x1) / 2
            if sg > 0 and SPOT[0] - 3.0 < gx < SPOT[1] + 3.0:
                continue
            R["banks"].append(bank(f"GapPile{sg}_{int(gx)}", [(gx - 0.7, sg * 4.6), (gx + 0.7, sg * 4.0)], M, bk, 1.5, 0.45,
                                   seed=int(gx * 3) + 7, floor=0.0))
    return R
