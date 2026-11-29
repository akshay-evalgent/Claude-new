"""The snowy street at night: road, sidewalks, lawns, the two houses and the rest of the block.

World (metres): the street runs along X with its centre line on y = 0 (asphalt y -4..4, curbs, then
sidewalks to |y| = 5.8). Lawns are snow, their top at z = 0.22.
  the neighbour's house   x -16..-4, front y = 12, two storeys with a full-width porch (his string
                          hangs along the porch roof edge)
  your house              x 2..13, a cape with a big roof facing the street, attached garage x 13..19,
                          driveway x 13.6..18.4
  across the street       three houses facing north, front y = -12; more down the block both ways
Everything that lights up has a blackout frame: windows, porch lights and street lamps go dark in a
wave from your house outwards.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import bulbs as B

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
LAWN_Z = 0.22
WALK_Z = 0.12
NB = {"cx": -10.0, "yf": 12.0, "W": 12.0, "D": 9.0}
YOU = {"cx": 7.5, "yf": 12.0, "W": 11.0, "D": 9.0}
DRIVE = (13.6, 18.4)
PROPERTY_X = -1.5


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


def boxes(name, bx, mats, coll, face_mat=None):
    """Many boxes in one mesh: bx = [((x0,y0,z0),(x1,y1,z1), mat_index), ...]."""
    verts, faces, idx = [], [], []
    for b in bx:
        (x0, y0, z0), (x1, y1, z1) = b[0], b[1]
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
    verts = P + Q
    faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return mesh_from(name, verts, faces, mats, [top, bottom, side, side, side, side], coll)


def parent_all(objs, root):
    for o in objs:
        o.parent = root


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


# ============================================================================= materials
def snow_material(name="Snow", size=3.0):
    m = S.pbr(name, "snow_02", size, (0.9, 0.93, 1.0), rough_mul=0.9)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.35
    return m


def siding(name, paint, size=2.4):
    m, nt, b = S._new_mat(name)
    d = os.path.join(A, "tex", "weathered_plank_siding")
    mp, _ = S._mapping(nt, size)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(diff.outputs["Color"], bw.inputs[0])
    shade = S._math(nt, "ADD", S._math(nt, "MULTIPLY", bw.outputs[0], 0.9), 0.62)
    nt.links.new(S._mix(nt, 1.0, paint, S._math(nt, "MINIMUM", shade, 1.15), blend="MULTIPLY"), b.inputs["Base Color"])
    r = S._tex(nt, os.path.join(d, "rough.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], r.inputs[0])
    nt.links.new(S._math(nt, "MULTIPLY", r.outputs["Color"], 0.8), b.inputs["Roughness"])
    n = S._tex(nt, os.path.join(d, "nor.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nm.inputs["Strength"].default_value = 0.6
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def window_material(name, off, col=(1.0, 0.66, 0.36), strength=2.2, dim=1.0):
    """Interior glow behind the glass: a lamp-lit gradient and curtain folds, dark after frame `off`."""
    m, nt, b = S._new_mat(name)
    t = B.clock(nt).outputs[0]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    folds = S._noise(nt, tc.outputs["Object"], 3.0, 2.0, 0.5)
    curtain = S._math(nt, "ADD", 0.55, S._math(nt, "MULTIPLY", S._math(nt, "SINE", S._math(nt, "MULTIPLY", sep.outputs[0], 23.0)), 0.18))
    glow = S._math(nt, "MULTIPLY", curtain, S._math(nt, "ADD", 0.6, folds))
    on = S._math(nt, "LESS_THAN", t, off - 0.5)
    k = S._math(nt, "MULTIPLY", S._math(nt, "MULTIPLY", glow, on), strength * dim)
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1)
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*col, 1)
    nt.links.new(k, b.inputs["Emission Strength"])
    B._linear_clock(m)
    return m


def lamp_material(name, off, col=(1.0, 0.72, 0.4), strength=12.0):
    m, nt, b = S._new_mat(name)
    t = B.clock(nt).outputs[0]
    b.inputs["Base Color"].default_value = (0.8, 0.78, 0.7, 1)
    b.inputs["Emission Color"].default_value = (*col, 1)
    nt.links.new(S._math(nt, "MULTIPLY", S._math(nt, "LESS_THAN", t, off - 0.5), strength), b.inputs["Emission Strength"])
    B._linear_clock(m)
    return m


def materials():
    M = {
        "snow": snow_material(),
        "road": S.pbr("Road", "asphalt_snow", 4.0, (0.75, 0.77, 0.8)),
        "walk": S.pbr("Walk", "concrete_floor_painted", 2.0, (0.55, 0.56, 0.58)),
        "brick": S.pbr("Brick", "painted_brick", 1.2, (0.6, 0.32, 0.25)),
        "wood": S.pbr("Wood", "fine_grained_wood", 1.0, (0.55, 0.42, 0.3)),
        "shingle": S.pbr("Shingle", "grey_roof_01", 1.5, (0.5, 0.5, 0.52)),
        "trim": S.flat("Trim", (0.82, 0.82, 0.78), 0.45),
        "shutter_g": S.flat("ShutterG", (0.05, 0.12, 0.08), 0.5),
        "shutter_b": S.flat("ShutterB", (0.03, 0.04, 0.06), 0.5),
        "door_r": S.flat("DoorRed", (0.35, 0.03, 0.03), 0.35, coat=0.6),
        "door_g": S.flat("DoorGreen", (0.04, 0.16, 0.08), 0.35, coat=0.6),
        "door_b": S.flat("DoorBlue", (0.04, 0.07, 0.16), 0.35, coat=0.6),
        "metal": S.flat("BlackMetal", (0.02, 0.02, 0.02), 0.35, 0.8),
        "brass": S.flat("Brass", (0.8, 0.55, 0.2), 0.25, 1.0),
        "garage": S.flat("GarageDoor", (0.78, 0.78, 0.74), 0.4),
        "deck": S.pbr("Deck", "fine_grained_wood", 1.0, (0.42, 0.4, 0.38)),
        "wreath": S.flat("Wreath", (0.02, 0.09, 0.03), 0.7),
        "bow": S.flat("Bow", (0.5, 0.02, 0.02), 0.4),
    }
    M["siding_nb"] = siding("SidingNB", (0.62, 0.68, 0.62))    # sage green
    M["siding_you"] = siding("SidingYou", (0.78, 0.74, 0.64))  # cream
    M["siding_c1"] = siding("SidingC1", (0.55, 0.6, 0.7))
    M["siding_c2"] = siding("SidingC2", (0.75, 0.7, 0.6))
    M["siding_c3"] = siding("SidingC3", (0.7, 0.55, 0.45))
    return M


# ============================================================================= ground
def ground(M, coll):
    out = []
    S.box("Road", (-90, -4.0, -0.1), (90, 4.0, 0.0), M["road"], coll)
    for sg in (1, -1):
        y0, y1 = sorted((sg * 4.0, sg * 4.3))
        S.box(f"Curb{sg}", (-90, y0, -0.1), (90, y1, WALK_Z), M["walk"], coll)
        y0, y1 = sorted((sg * 4.3, sg * 5.8))
        S.box(f"Sidewalk{sg}", (-90, y0, -0.1), (90, y1, WALK_Z), M["walk"], coll)
    # lawns: snow blocks with the driveways and walks left clear
    holes_n = [(DRIVE[0], 5.8, DRIVE[1], 12.6), (YOU["cx"] - 0.6, 5.8, YOU["cx"] + 0.6, 11.0),
               (NB["cx"] - 0.6, 5.8, NB["cx"] + 0.6, 9.4), (-21.5, 5.8, -17.8, 12.6),
               (-35.0, 5.8, -31.8, 12.6), (24.5, 5.8, 27.8, 12.6)]
    holes_s = [(-9.0, -12.6, -5.7, -5.8), (6.6, -12.6, 9.9, -5.8), (21.0, -12.6, 24.2, -5.8),
               (-14.6, -10.8, -13.4, -5.8), (1.4, -10.8, 2.6, -5.8), (16.4, -10.8, 17.6, -5.8)]
    bx = [((a, b, -0.1), (c, d, LAWN_Z)) for a, b, c, d in rect_minus((-90, 5.8, 90, 70), holes_n)]
    bx += [((a, b, -0.1), (c, d, LAWN_Z)) for a, b, c, d in rect_minus((-90, -70, 90, -5.8), holes_s)]
    out.append(boxes("Lawns", bx, [M["snow"]], coll))
    paved = [((h[0], h[1], -0.1), (h[2], h[3], WALK_Z)) for h in holes_n + holes_s]
    out.append(boxes("Paved", paved, [M["walk"]], coll))
    out.append(snowbanks(M, coll))
    return out


def snowbanks(M, coll, seed=3):
    """Plowed snow piled along both curbs, broken at the driveways."""
    rnd = random.Random(seed)
    gaps_n = [DRIVE, (-21.5, -17.8), (-35.0, -31.8), (24.5, 27.8)]
    gaps_s = [(-9.0, -5.7), (6.6, 9.9), (21.0, 24.2)]
    bm = bmesh.new()
    for sg, gaps in ((1, gaps_n), (-1, gaps_s)):
        x = -88.0
        while x < 88.0:
            if not any(g0 - 0.6 < x < g1 + 0.6 for g0, g1 in gaps):
                L = rnd.uniform(0.7, 1.4)
                r = bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=11, radius=1.0)
                vs = r["verts"]
                sx, sy, sz = L, rnd.uniform(0.28, 0.42), rnd.uniform(0.18, 0.32)
                for v in vs:
                    v.co = Vector((v.co.x * sx + x, v.co.y * sy + sg * 3.85, max(v.co.z, -0.2) * sz + 0.02))
            x += rnd.uniform(0.5, 0.9)
    me = bpy.data.meshes.new("Snowbanks"); bm.to_mesh(me); bm.free()
    me.materials.append(M["snow"])
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj("Snowbanks", me, coll)
    d = o.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new("SnowLumps", "CLOUDS")
    tx.noise_scale = 0.22; tx.noise_depth = 3; d.texture = tx; d.strength = 0.16; d.mid_level = 0.6; d.texture_coords = "GLOBAL"
    return o


# ============================================================================= houses
def house(name, cx, yf, W, D, eave, ridge, M, siding_m, coll, rot=0.0, windows=(), door=(0.0, 1.0, "door_r"),
          porch=None, garage=None, chimney=None, off=1e6, wreath=False, shutters="shutter_g", glow_dim=1.0, seed=0):
    """A gable-roofed house built facing -Y in its own space (front wall at y = 0) and placed with an
    empty at (cx, yf) turned by rot. Returns the root, its parts and the lines lights hang on."""
    root = bpy.data.objects.new(name, None); S.link(root, coll)
    root.location = (cx, yf, 0); root.rotation_euler = (0, 0, rot)
    rnd = random.Random(seed)
    parts = []
    w2 = W / 2
    k = (ridge - eave) / (D / 2)
    ov, ovs, t = 0.45, 0.32, 0.24
    # walls, gables, foundation
    parts.append(S.box(name + "Walls", (-w2, 0, 0.3), (w2, D, eave), siding_m))
    gv = []
    for sx in (-w2, w2):
        gv += [(sx, 0, eave), (sx, D, eave), (sx, D / 2, ridge)]
    parts.append(mesh_from(name + "Gables", gv, [(0, 1, 2), (3, 5, 4)], [siding_m]))
    parts.append(S.box(name + "Found", (-w2 - 0.03, -0.03, -0.05), (w2 + 0.03, D + 0.03, 0.45), M["brick"]))
    # roof: two snowy slabs, fascia and gutter along the eaves
    zf = eave - ov * k
    for sgn in (1, -1):
        ya, yb = (-ov, D / 2) if sgn > 0 else (D + ov, D / 2)
        p = [(-w2 - ovs, ya, zf + t), (w2 + ovs, ya, zf + t), (w2 + ovs, yb, ridge + t), (-w2 - ovs, yb, ridge + t)]
        if sgn < 0:
            p = [p[1], p[0], p[3], p[2]]
        parts.append(slab(name + ("RoofF" if sgn > 0 else "RoofB"), *p, t, [M["snow"], M["shingle"]], None, 0, 1, 1))
    bx = [((-w2 - ovs, -ov - 0.06, zf - 0.2), (w2 + ovs, -ov + 0.02, zf + 0.02), 0),
          ((-w2 - ovs, D + ov - 0.02, zf - 0.2), (w2 + ovs, D + ov + 0.06, zf + 0.02), 0)]
    # windows: glow box, frame, muntins, sill, shutters
    glow = window_material(name + "Glow", off, dim=glow_dim)
    for (x0, x1, z0, z1) in windows:
        bx.append(((x0, -0.07, z0), (x1, -0.02, z1), 2))
        fw = 0.08
        bx += [((x0 - fw, -0.11, z0 - fw), (x1 + fw, -0.06, z0), 0), ((x0 - fw, -0.11, z1), (x1 + fw, -0.06, z1 + fw), 0),
               ((x0 - fw, -0.11, z0), (x0, -0.06, z1), 0), ((x1, -0.11, z0), (x1 + fw, -0.06, z1), 0),
               ((x0 - 0.14, -0.16, z0 - 0.12), (x1 + 0.14, -0.04, z0 - 0.06), 0)]
        xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
        bx += [((xm - 0.02, -0.09, z0), (xm + 0.02, -0.06, z1), 0), ((x0, -0.09, zm - 0.02), (x1, -0.06, zm + 0.02), 0)]
        if shutters:
            sw = min(0.42, (x1 - x0) * 0.45)
            bx += [((x0 - fw - sw - 0.04, -0.09, z0 - 0.02), (x0 - fw - 0.04, -0.03, z1 + 0.02), 3),
                   ((x1 + fw + 0.04, -0.09, z0 - 0.02), (x1 + fw + sw + 0.04, -0.03, z1 + 0.02), 3)]
    # door, frame, stoop or porch
    dx, dw, dmat = door
    z_floor = porch[3] if porch else 0.45
    bx += [((dx - dw / 2, -0.08, z_floor), (dx + dw / 2, -0.02, z_floor + 2.1), 4),
           ((dx - dw / 2 - 0.1, -0.12, z_floor), (dx - dw / 2, -0.06, z_floor + 2.2), 0),
           ((dx + dw / 2, -0.12, z_floor), (dx + dw / 2 + 0.1, -0.06, z_floor + 2.2), 0),
           ((dx - dw / 2 - 0.1, -0.12, z_floor + 2.1), (dx + dw / 2 + 0.1, -0.06, z_floor + 2.3), 0)]
    mats = [M["trim"], M["shingle"], glow, M[shutters] if shutters else M["trim"], M[dmat]]
    parts.append(boxes(name + "Trim", bx, mats, None))
    knob = S.box(name + "Knob", (dx + dw / 2 - 0.12, -0.12, z_floor + 1.0), (dx + dw / 2 - 0.07, -0.08, z_floor + 1.05), M["brass"])
    parts.append(knob)
    anchors = {}
    lamp = lamp_material(name + "Lamp", off)
    if porch:
        px0, px1, pd, pz, ph = porch
        deck = [((px0, -pd, -0.05), (px1, 0, pz), 0)]
        for i in range(3):                                         # steps down to the walk
            deck.append(((dx - 0.75, -pd - 0.3 * (i + 1), -0.05), (dx + 0.75, -pd - 0.3 * i, pz - (pz / 3.2) * (i + 1)), 0))
        posts, rails = [], []
        xs = [px0 + 0.1, dx - 0.95, dx + 0.95, px1 - 0.1]
        for xp in xs:
            posts.append(((xp - 0.09, -pd + 0.06, pz), (xp + 0.09, -pd + 0.24, ph), 1))
        for a, b_ in ((xs[0], xs[1]), (xs[2], xs[3])):
            rails += [((a + 0.09, -pd + 0.12, pz + 0.9), (b_ - 0.09, -pd + 0.18, pz + 0.96), 1),
                      ((a + 0.09, -pd + 0.12, pz + 0.12), (b_ - 0.09, -pd + 0.18, pz + 0.18), 1)]
            n = int((b_ - a) / 0.14)
            for i in range(1, n):
                xb = a + (b_ - a) * i / n
                rails.append(((xb - 0.02, -pd + 0.13, pz + 0.18), (xb + 0.02, -pd + 0.17, pz + 0.9), 1))
        parts.append(boxes(name + "Porch", deck + posts + rails, [M["deck"], M["trim"]], None))
        # shed roof over the porch
        p = [(px0 - 0.25, -pd - 0.3, ph + 0.1), (px1 + 0.25, -pd - 0.3, ph + 0.1), (px1 + 0.25, 0, ph + 0.55), (px0 - 0.25, 0, ph + 0.55)]
        parts.append(slab(name + "PorchRoof", *p, 0.2, [M["snow"], M["shingle"]], None, 0, 1, 1))
        parts.append(S.box(name + "PorchFascia", (px0 - 0.25, -pd - 0.36, ph - 0.12), (px1 + 0.25, -pd - 0.28, ph + 0.1), M["trim"]))
        anchors["porch_eave"] = [(px0 - 0.2, -pd - 0.4, ph - 0.1), (px1 + 0.2, -pd - 0.4, ph - 0.1)]
        anchors["porch_floor"] = pz
    else:
        parts.append(S.box(name + "Stoop", (dx - 0.9, -1.1, -0.05), (dx + 0.9, 0, 0.42), M["walk"]))
        parts.append(S.box(name + "Step", (dx - 0.9, -1.45, -0.05), (dx + 0.9, -1.1, 0.22), M["walk"]))
    # porch light by the door
    lx = dx + dw / 2 + 0.38
    parts.append(S.box(name + "Sconce", (lx - 0.07, -0.16, z_floor + 1.7), (lx + 0.07, -0.02, z_floor + 2.0), M["metal"]))
    parts.append(S.box(name + "SconceGlass", (lx - 0.055, -0.15, z_floor + 1.74), (lx + 0.055, -0.04, z_floor + 1.94), lamp))
    ld = bpy.data.lights.new(name + "PorchLight", "POINT"); ld.energy = 25; ld.color = (1.0, 0.7, 0.42); ld.shadow_soft_size = 0.06
    pl = bpy.data.objects.new(name + "PorchLight", ld); S.link(pl, coll); pl.location = (lx, -0.3, z_floor + 1.85)
    parts.append(pl)
    if wreath:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.27, minor_radius=0.07, location=(dx, -0.14, z_floor + 1.6),
                                         rotation=(math.pi / 2, 0, 0))
        wr = bpy.context.active_object; wr.name = name + "Wreath"; wr.data.materials.append(M["wreath"])
        for c in list(wr.users_collection):
            c.objects.unlink(wr)
        parts.append(wr)
        parts.append(S.box(name + "Bow", (dx - 0.09, -0.2, z_floor + 1.3), (dx + 0.09, -0.14, z_floor + 1.42), M["bow"]))
    if chimney is not None:
        parts.append(S.box(name + "Chimney", (chimney - 0.45, D / 2 + 0.3, eave), (chimney + 0.45, D / 2 + 1.1, ridge + 1.1), M["brick"]))
        parts.append(S.box(name + "ChimneyCap", (chimney - 0.52, D / 2 + 0.23, ridge + 1.1), (chimney + 0.52, D / 2 + 1.17, ridge + 1.22), M["snow"]))
    if garage:
        gx0, gx1, gy, ge, gr, gd = garage
        parts.append(S.box(name + "GarWalls", (gx0, gy, 0.3), (gx1, gy + gd, ge), siding_m))
        gv = [(gx1, gy, ge), (gx1, gy + gd, ge), (gx1, gy + gd / 2, gr)]
        parts.append(mesh_from(name + "GarGable", gv, [(0, 1, 2)], [siding_m]))
        parts.append(S.box(name + "GarFound", (gx0, gy - 0.03, -0.05), (gx1 + 0.03, gy + gd + 0.03, 0.3), M["brick"]))
        gk = (gr - ge) / (gd / 2)
        gz = ge - ov * gk
        p = [(gx0, gy - ov, gz + t), (gx1 + ovs, gy - ov, gz + t), (gx1 + ovs, gy + gd / 2, gr + t), (gx0, gy + gd / 2, gr + t)]
        parts.append(slab(name + "GarRoof", *p, t, [M["snow"], M["shingle"]], None, 0, 1, 1))
        door_bx = [((gx0 + 0.6, gy - 0.06, 0.1), (gx1 - 0.6, gy - 0.01, 2.25), 0)]
        for i in range(1, 4):
            zz = 0.1 + 2.15 * i / 4
            door_bx.append(((gx0 + 0.6, gy - 0.08, zz - 0.02), (gx1 - 0.6, gy - 0.05, zz + 0.02), 0))
        door_bx += [((gx0 + 0.5, gy - 0.1, 0.1), (gx0 + 0.6, gy - 0.02, 2.35), 1), ((gx1 - 0.6, gy - 0.1, 0.1), (gx1 - 0.5, gy - 0.02, 2.35), 1),
                    ((gx0 + 0.5, gy - 0.1, 2.25), (gx1 - 0.5, gy - 0.02, 2.35), 1),
                    ((gx0 - 0.02, gy - ov - 0.06, gz - 0.2), (gx1 + ovs, gy - ov + 0.02, gz + 0.02), 1)]
        parts.append(boxes(name + "GarDoor", door_bx, [M["garage"], M["trim"]], None))
        anchors["garage_eave"] = [(gx0, gy - ov - 0.1, gz - 0.18), (gx1 + ovs, gy - ov - 0.1, gz - 0.18)]
        anchors["garage_roof"] = (gx0, gx1 + ovs, gy - ov, gy + gd / 2, gz + t, gr + t)
    for o in parts:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    parent_all(parts, root)
    anchors["eave"] = [(-w2 - ovs, -ov - 0.1, zf - 0.18), (w2 + ovs, -ov - 0.1, zf - 0.18)]
    anchors["roof"] = (-w2 - ovs, w2 + ovs, -ov, D / 2, zf + t, ridge + t)     # x0, x1, y_eave, y_ridge, z_eave, z_ridge
    mw = Matrix.Translation((cx, yf, 0)) @ Matrix.Rotation(rot, 4, "Z")
    return {"root": root, "parts": parts, "anchors": anchors, "mw": mw, "glow": glow, "lamp": lamp, "porch_light": pl,
            "D": D, "W": W}


def roof_point(h, u, v, lift=0.04, key="roof"):
    """World point on a house's front roof face: u across (0..1), v up the slope (0..1)."""
    x0, x1, ye, yr, ze, zr = h["anchors"][key]
    return h["mw"] @ Vector((x0 + (x1 - x0) * u, ye + (yr - ye) * v, ze + (zr - ze) * v + lift))


def local(h, p):
    return h["mw"] @ Vector(p)


# ============================================================================= the block
def wave_off(x, y, base):
    """Blackout frame for something at (x, y): a fast wave out from your house."""
    return base + int(math.hypot(x - YOU["cx"], y - YOU["yf"]) * 0.22)


def houses(M, coll, blackout):
    H = {}
    H["nb"] = house("NBHouse", NB["cx"], NB["yf"], NB["W"], NB["D"], 5.6, 8.4, M, M["siding_nb"], coll,
                    windows=[(-4.6, -3.0, 1.15, 2.55), (2.4, 4.0, 1.15, 2.55), (-5.0, -3.6, 3.55, 4.95),
                             (-0.7, 0.7, 3.55, 4.95), (3.6, 5.0, 3.55, 4.95)],
                    door=(0.0, 1.0, "door_g"), porch=(-5.2, 5.2, 2.4, 0.6, 3.0), chimney=-3.5,
                    off=wave_off(NB["cx"], NB["yf"], blackout), wreath=True, shutters="shutter_b", seed=1)
    H["you"] = house("YouHouse", YOU["cx"], YOU["yf"], YOU["W"], YOU["D"], 3.1, 7.3, M, M["siding_you"], coll,
                     windows=[(-4.4, -2.6, 0.95, 2.35), (2.6, 4.4, 0.95, 2.35)],
                     door=(0.0, 1.0, "door_r"), garage=(5.5, 11.5, 0.5, 2.8, 5.0, 7.0), chimney=3.0,
                     off=wave_off(YOU["cx"], YOU["yf"], blackout), shutters="shutter_g", seed=2)
    others = [("C1", -14.0, 11.0, M["siding_c1"], "door_b", True, 0.9), ("C2", 2.0, 12.0, M["siding_c2"], "door_r", False, 0.75),
              ("C3", 17.0, 10.0, M["siding_c3"], "door_g", True, 1.0), ("C4", -30.0, 11.0, M["siding_c2"], "door_g", False, 0.8),
              ("C5", 32.0, 11.0, M["siding_c1"], "door_r", True, 0.7)]
    for i, (nm, x, wd, sm, dm, wr, dim) in enumerate(others):
        w2 = wd / 2
        H[nm] = house(nm + "House", x, -12.0, wd, 8.5, 5.4, 8.0, M, sm, coll, rot=math.pi,
                      windows=[(-w2 + 0.9, -w2 + 2.3, 1.1, 2.5), (w2 - 2.3, w2 - 0.9, 1.1, 2.5), (-w2 + 0.9, -w2 + 2.3, 3.5, 4.9),
                               (-0.7, 0.7, 3.5, 4.9), (w2 - 2.3, w2 - 0.9, 3.5, 4.9)],
                      door=(0.0, 1.0, dm), chimney=(w2 - 2.0) * (1 if i % 2 else -1), off=wave_off(x, -12.0, blackout),
                      wreath=wr, shutters="shutter_b" if i % 2 else "shutter_g", glow_dim=dim, seed=10 + i)
    for nm, x, wd, sm in (("N2", -30.0, 11.0, M["siding_c3"]), ("N3", 32.0, 11.0, M["siding_c1"])):
        w2 = wd / 2
        H[nm] = house(nm + "House", x, 12.0, wd, 9.0, 5.4, 8.0, M, sm, coll,
                      windows=[(-w2 + 0.9, -w2 + 2.3, 1.1, 2.5), (w2 - 2.3, w2 - 0.9, 1.1, 2.5), (-w2 + 0.9, -w2 + 2.3, 3.5, 4.9),
                               (w2 - 2.3, w2 - 0.9, 3.5, 4.9)],
                      door=(0.0, 1.0, "door_b"), off=wave_off(x, 12.0, blackout), wreath=True, glow_dim=0.8, seed=30)
    return H


def street_lamps(M, coll, blackout):
    out = []
    for i, (x, y) in enumerate(((-1.6, 5.1), (21.6, 5.1), (-25.0, 5.1), (-6.0, -5.1), (10.0, -5.1), (-24.0, -5.1), (27.0, -5.1))):
        rot = 0 if y > 0 else 180
        root = model("street_lamp_01", coll, (x, y, WALK_Z), rot, 1.05)
        off = wave_off(x, y, blackout)
        bulb_m = lamp_material(f"StreetLamp{i}Bulb", off, (1.0, 0.68, 0.36), 18.0)
        for o in root.children_recursive:
            if o.type == "MESH":
                for si, m in enumerate(o.data.materials):
                    if m and m.name.startswith("street_lamp_01_bulb"):
                        o.data.materials[si] = bulb_m
        ld = bpy.data.lights.new(f"StreetLamp{i}", "POINT"); ld.energy = 220; ld.color = (1.0, 0.66, 0.36); ld.shadow_soft_size = 0.12
        lo = bpy.data.objects.new(f"StreetLamp{i}", ld); S.link(lo, coll); lo.location = (x, y, WALK_Z + 3.45)
        out.append((root, lo, off))
    return out


# ============================================================================= trees
def snow_dust(mat, amount=0.55):
    """Dust a leaf/bark material with snow on its upward faces."""
    nt = mat.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        return
    link = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
    src = link.from_socket if link else None
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    noise = S._noise(nt, geo.outputs["Position"], 2.5, 3, 0.6)
    fac = S._math(nt, "MULTIPLY", S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", sep.outputs[2], 0.15), 3.0, True),
                  S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", noise, 0.25), 2.2, True))
    fac = S._math(nt, "MULTIPLY", fac, amount)
    base = src if src is not None else b.inputs["Base Color"].default_value[:3]
    nt.links.new(S._mix(nt, fac, base, (0.85, 0.88, 0.95)), b.inputs["Base Color"])


def firs(coll):
    """Yard firs (linked copies of three Poly Haven saplings) and tall firs behind the houses."""
    src = model("fir_sapling_medium", coll, (0, 0, -100), 0, 1.0)
    big = model("fir_tree_01", coll, (0, 0, -100), 0, 1.0)
    bpy.context.view_layer.update()
    meshes = {}
    for root in (src, big):
        for o in root.children_recursive:
            if o.type == "MESH":
                meshes[o.name] = o
                for m in o.data.materials:
                    if m and not m.get("dusted"):
                        snow_dust(m, 0.6 if "twig" in m.name or "branch" in m.name else 0.3); m["dusted"] = 1
    # bring each variant's centre to the origin (the file lays them out side by side)
    centres = {}
    for nm, o in meshes.items():
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        centres[nm] = Vector(((min(c.x for c in cs) + max(c.x for c in cs)) / 2, (min(c.y for c in cs) + max(c.y for c in cs)) / 2, 0))
    trees = {}

    def place(name, variant, loc, scale, rot):
        o = meshes[variant]
        c = centres[variant]
        inst = bpy.data.objects.new(name, o.data); S.link(inst, coll)
        inst.matrix_world = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rot), 4, "Z") @
                             Matrix.Scale(scale, 4) @ Matrix.Translation(-c - Vector((0, 0, -100))) @ o.matrix_world)
        trees[name] = inst
        return inst
    va, vb, vc = "fir_sapling_medium_a_LOD0", "fir_sapling_medium_b_LOD0", "fir_sapling_medium_c_LOD0"
    place("FirYouA", va, (12.9, 10.3, LAWN_Z - 0.05), 0.5, 20)
    place("FirYouB", vb, (3.2, 10.5, LAWN_Z - 0.05), 0.55, 140)
    place("FirNB", va, (-14.2, 8.2, LAWN_Z - 0.05), 0.52, 250)
    place("FirC1", vc, (-20.0, -9.0, LAWN_Z - 0.05), 0.6, 70)
    place("FirC3", vb, (24.0, -8.6, LAWN_Z - 0.05), 0.55, 10)
    rnd = random.Random(7)
    # the tall firs behind the houses: only the lightest variant (the other two are millions of faces each)
    tall = ["fir_tree_01_c_LOD0", vc]
    for i in range(14):
        x = -60 + i * 9.0 + rnd.uniform(-2, 2)
        k = i % 2
        sc_ = rnd.uniform(0.75, 1.1) if k == 0 else rnd.uniform(1.6, 2.1)
        place(f"FirBackN{i}", tall[k], (x, rnd.uniform(26, 36), 0), sc_, rnd.uniform(0, 360))
        k = (i + 1) % 2
        sc_ = rnd.uniform(0.75, 1.1) if k == 0 else rnd.uniform(1.6, 2.1)
        place(f"FirBackS{i}", tall[k], (x + 4, -rnd.uniform(25, 34), 0), sc_, rnd.uniform(0, 360))
    for root in (src, big):
        for o in list(root.children_recursive):
            if o.type == "MESH" and o.name in ("fir_tree_01_a_LOD0", "fir_tree_01_b_LOD0"):
                me = o.data
                bpy.data.objects.remove(o)
                if me.users == 0:
                    bpy.data.meshes.remove(me)
            else:
                o.hide_render = True; o.hide_viewport = True
    return trees


def bushes(M, coll):
    """Snow-capped shrubs along the front of your house (they get net lights)."""
    out = []
    for i, (x, y, r) in enumerate(((5.6, 11.25, 0.62), (9.4, 11.25, 0.62), (10.8, 11.3, 0.55), (4.3, 11.35, 0.5))):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, LAWN_Z + r * 0.55))
        o = bpy.context.active_object; o.name = f"Bush{i}"; o.scale = (1.15, 0.9, 0.85)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.data.materials.append(M["bush"])
        d = o.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.get("BushLumps") or bpy.data.textures.new("BushLumps", "CLOUDS")
        tx.noise_scale = 0.25; d.texture = tx; d.strength = 0.12; d.texture_coords = "GLOBAL"
        for p in o.data.polygons:
            p.use_smooth = True
        out.append((o, Vector((x, y, LAWN_Z + r * 0.55)), r))
    return out


def bush_material():
    m, nt, b = S._new_mat("BushSnow")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    n = S._noise(nt, geo.outputs["Position"], 6.0, 4, 0.6)
    fac = S._math(nt, "MULTIPLY", S._math(nt, "ADD", sep.outputs[2], S._math(nt, "MULTIPLY", n, 0.6)), 1.6, True)
    nt.links.new(S._mix(nt, fac, (0.02, 0.06, 0.025), (0.85, 0.88, 0.95)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


# ============================================================================= sky
def night_sky(strength=0.3):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Night"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(A, "hdri", "kloppenheim_02_puresky.hdr"), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(100))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs[0])
    bg = nt.nodes["Background"]; nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    moon = bpy.data.objects.new("Moon", bpy.data.lights.new("Moon", "SUN")); S.link(moon)
    moon.data.energy = 0.32; moon.data.color = (0.58, 0.7, 1.0); moon.data.angle = math.radians(1.0)
    az, el = -115.0, 38.0        # from the south-west, so the house fronts catch it
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    moon.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return moon, bg


NEAR = 1.25


def snowfall(coll, centre=(4.0, 4.0, 0.0), size=(70.0, 46.0, 14.0), n=26000, seed=11):
    """Falling snow: points in a box drifting down at their own speed (Geometry Nodes, keyed by scene
    time, so every frame renders the same whichever process renders it)."""
    rnd = random.Random(seed)
    cx, cy, _ = centre; sx, sy, sz = size
    verts = [(cx + rnd.uniform(-sx / 2, sx / 2), cy + rnd.uniform(-sy / 2, sy / 2), rnd.uniform(0, sz)) for _ in range(n)]
    me = bpy.data.meshes.new("Snowfall"); me.from_pydata(verts, [], [])
    a = me.attributes.new("spd", "FLOAT", "POINT"); a.data.foreach_set("value", [rnd.uniform(0.5, 1.0) for _ in range(n)])
    a = me.attributes.new("ph", "FLOAT", "POINT"); a.data.foreach_set("value", [rnd.uniform(0, 6.283) for _ in range(n)])
    o = S.new_obj("Snowfall", me, coll)
    ng = bpy.data.node_groups.new("SnowFall", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    st = N.new("GeometryNodeInputSceneTime")
    pos = N.new("GeometryNodeInputPosition")
    spd = N.new("GeometryNodeInputNamedAttribute"); spd.data_type = "FLOAT"; spd.inputs["Name"].default_value = "spd"
    ph = N.new("GeometryNodeInputNamedAttribute"); ph.data_type = "FLOAT"; ph.inputs["Name"].default_value = "ph"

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
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(pos.outputs[0], sep.inputs[0])
    fall = m("MULTIPLY", st.outputs["Seconds"], m("MULTIPLY", spd.outputs["Attribute"], 0.9))
    z = m("FLOORED_MODULO", m("SUBTRACT", sep.outputs[2], fall), sz)
    sway = m("MULTIPLY", m("SINE", m("ADD", m("MULTIPLY", st.outputs["Seconds"], 0.8), ph.outputs["Attribute"])), 0.35)
    x = m("ADD", sep.outputs[0], m("ADD", sway, m("MULTIPLY", st.outputs["Seconds"], 0.25)))
    comb = N.new("ShaderNodeCombineXYZ"); L.new(x, comb.inputs[0]); L.new(sep.outputs[1], comb.inputs[1]); L.new(z, comb.inputs[2])
    sp = N.new("GeometryNodeSetPosition"); L.new(gi.outputs[0], sp.inputs["Geometry"]); L.new(comb.outputs[0], sp.inputs["Position"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.007; ico.inputs["Subdivisions"].default_value = 2
    iop = N.new("GeometryNodeInstanceOnPoints"); L.new(sp.outputs[0], iop.inputs["Points"]); L.new(ico.outputs["Mesh"], iop.inputs["Instance"])
    # flakes near the lens shrink with distance, so none looks bigger than one NEAR metres away
    # (a flake passing right in front of the camera would otherwise fill the frame as a faceted ball)
    cam = N.new("GeometryNodeInputActiveCamera")
    ci = N.new("GeometryNodeObjectInfo"); ci.transform_space = "RELATIVE"; L.new(cam.outputs[0], ci.inputs["Object"])
    pos2 = N.new("GeometryNodeInputPosition")
    dist = N.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"
    L.new(pos2.outputs[0], dist.inputs[0]); L.new(ci.outputs["Location"], dist.inputs[1])
    near = m("MINIMUM", m("DIVIDE", dist.outputs["Value"], NEAR), 1.0)
    L.new(m("MULTIPLY", m("MULTIPLY", spd.outputs["Attribute"], 1.5), near), iop.inputs["Scale"])
    sm = N.new("GeometryNodeSetMaterial"); L.new(iop.outputs[0], sm.inputs["Geometry"])
    mat = S.flat("Flake", (0.9, 0.92, 0.95), 0.6)
    fb = mat.node_tree.nodes["Principled BSDF"]
    fb.inputs["Emission Color"].default_value = (0.75, 0.82, 1.0, 1); fb.inputs["Emission Strength"].default_value = 0.35
    fb.inputs["Subsurface Weight"].default_value = 0.0
    sm.inputs["Material"].default_value = mat
    L.new(sm.outputs[0], go.inputs[0])
    md = o.modifiers.new("fall", "NODES"); md.node_group = ng
    return o


# ============================================================================= everything
def build_all(blackout):
    M = materials()
    M["bush"] = bush_material()
    coll = S.collection("Street")
    R = {"M": M}
    R["ground"] = ground(M, coll)
    R["houses"] = houses(M, coll, blackout)
    R["lamps"] = street_lamps(M, coll, blackout)
    R["firs"] = firs(S.collection("Trees"))
    R["bushes"] = bushes(M, coll)
    R["moon"], R["sky"] = night_sky()
    R["snow"] = snowfall(S.collection("Snowfall"))
    hyd = model("fire_hydrant", coll, (19.4, 4.9, WALK_Z), 180, 1.0)
    for o in hyd.children_recursive:
        if "aged" in o.name:
            o.hide_render = True; o.hide_viewport = True
    R["hydrant"] = hyd
    return R
