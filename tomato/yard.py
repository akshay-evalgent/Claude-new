"""The backyard: the back of your house with its deck and patio, a lawn, board fences, the neighbours'
houses and trees, and the vegetable garden in the middle (two raised beds of caged tomato plants).

World (metres): ground z = 0; the house's back wall at y = HOUSE_Y faces +Y (the yard).
  garden   picket fence x -FX..FX, y FY0..FY1; beds at x = +-BED_X; gate on the house side at x = 0
  wall     the cinder-block ring just outside the fence (WX, WY0, WY1 its centre line), vault door at x = 0
  moat     a ring trench outside the wall: inner MI, outer MO (half widths / y ranges), water at WATER_Z
The moat's trench is always there under removable strips of lawn ("lids") that the dig takes away.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import plants as PL

A = os.path.join(os.environ["QS_SCRATCH"], "assets")

HOUSE_Y = -9.0
FX, FY0, FY1 = 2.4, -1.2, 3.2            # picket fence
BED_X, BED_Y0, BED_Y1, BED_W, BED_H = 1.05, -0.6, 2.6, 1.2, 0.3
SOIL_Z = BED_H - 0.03
PLANT_Y = (-0.2, 0.6, 1.4, 2.2)
WX, WY0, WY1, WT = 2.85, -1.65, 3.65, 0.2  # wall centre line and thickness
COURSE, COURSES = 0.2, 11
MI = (3.25, -2.05, 4.05)                  # moat inner edge: half width x, y0, y1
MO = (4.15, -2.95, 4.95)                  # moat outer edge
MOAT_D, WATER_Z = 0.6, -0.17
GATE_W = 0.9


# ============================================================================= helpers
def model(name, coll, loc, rot_z=0.0, scale=1.0):
    return S.import_gltf(name, coll, Vector(loc), math.radians(rot_z), scale)


def meshes(root):
    return [o for o in [root] + list(root.children_recursive) if o.type == "MESH"]


def boxes(name, bx, mats, coll, parent=None):
    """bx: [((x0,y0,z0), (x1,y1,z1), mat_index)] -> one mesh."""
    bm = bmesh.new()
    for mn, mx, mi in bx:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector(((mn[0] + mx[0]) / 2 + v.co.x * (mx[0] - mn[0]), (mn[1] + mx[1]) / 2 + v.co.y * (mx[1] - mn[1]),
                           (mn[2] + mx[2]) / 2 + v.co.z * (mx[2] - mn[2])))
        for f in {f for v in r["verts"] for f in v.link_faces}:
            f.material_index = mi
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = S.new_obj(name, me, coll)
    if parent:
        o.parent = parent
    return o


def emit_mat(name, col, strength):
    m, nt, b = S._new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def plane(name, x0, y0, x1, y1, z, mat, coll, nx=1, ny=1):
    o = S.grid(name, x1 - x0, y1 - y0, nx, ny, mat, coll, z)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, 0)
    return o


# ============================================================================= materials
def lawn_material():
    m, nt, b = S._new_mat("Lawn")
    d = os.path.join(A, "tex", "leafy_grass")
    mp, tc = S._mapping(nt, 1.8)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Hue"].default_value = 0.555; hs.inputs["Saturation"].default_value = 1.35; hs.inputs["Value"].default_value = 0.72
    nt.links.new(diff.outputs["Color"], hs.inputs["Color"])
    # mowing stripes and patchiness
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    stripe = S._math(nt, "GREATER_THAN", S._math(nt, "SINE", S._math(nt, "MULTIPLY", sep.outputs[0], 2.6)), 0.0)
    patch = S._noise(nt, tc.outputs["Object"], 0.35, 3.0, 0.6)
    col = S._mix(nt, S._math(nt, "ADD", S._math(nt, "MULTIPLY", stripe, 0.12), S._math(nt, "MULTIPLY", patch, 0.25)),
                 hs.outputs["Color"], (0.6, 0.65, 0.35), blend="MULTIPLY")
    col = S._mix(nt, 0.35, hs.outputs["Color"], col)
    nt.links.new(S._mix(nt, 1.0, col, (0.62, 0.9, 0.45), blend="MULTIPLY"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    n = S._tex(nt, os.path.join(d, "nor.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2
    nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def soil_material(name="Soil", tex="farm_soil", size=1.2, tint=(0.75, 0.62, 0.52), wet=0.0):
    m = S.pbr(name, tex, size, tint, 1.0 - 0.5 * wet)
    return m


def siding_material():
    return S.pbr("Siding", "exterior_wall_cladding", 2.4, (1.0, 0.96, 0.86))


def paint(name, col, rough=0.45):
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 8.0, 4.0, 0.6)
    nt.links.new(S._mix(nt, S._math(nt, "MULTIPLY", n, 0.3), col, tuple(c * 0.72 for c in col)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    return m


def glass_material():
    m, nt, b = S._new_mat("WindowGlass")
    b.inputs["Base Color"].default_value = (0.02, 0.025, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Metallic"].default_value = 0.6
    b.inputs["Coat Weight"].default_value = 1.0
    return m


def water_material():
    m, nt, b = S._new_mat("MoatWater")
    b.inputs["Base Color"].default_value = (0.04, 0.05, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["Transmission Weight"].default_value = 0.0
    b.inputs["Coat Weight"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 6.0, 2.0, 0.5)
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12
    nt.links.new(n, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def materials():
    M = {}
    M["lawn"] = lawn_material()
    M["soil"] = soil_material()
    M["mud"] = soil_material("Mud", "brown_mud_02", 1.4, (0.7, 0.6, 0.5), wet=0.4)
    M["planks"] = S.pbr("Planks", "weathered_brown_planks", 1.6, (0.85, 0.75, 0.62))
    M["fence"] = S.pbr("FenceBoards", "fine_grained_wood", 0.7, (2.1, 1.75, 1.45))
    M["siding"] = siding_material()
    M["trim"] = paint("Trim", (0.82, 0.82, 0.8), 0.4)
    M["pavers"] = S.pbr("Pavers", "concrete_pavers", 2.0, (0.85, 0.82, 0.78))
    M["roof"] = S.pbr("Roof", "grey_roof_tiles", 2.4, (0.55, 0.53, 0.52))
    M["concrete"] = S.pbr("Concrete", "rough_concrete", 1.2, (0.78, 0.77, 0.75))
    M["block"] = S.pbr("CinderBlock", "rough_concrete", 0.9, (0.64, 0.66, 0.74))
    M["glass"] = glass_material()
    M["door"] = paint("BackDoor", (0.08, 0.2, 0.16), 0.35)
    M["deck"] = S.pbr("Deck", "weathered_brown_planks", 1.2, (0.9, 0.72, 0.55))
    M["picket"] = paint("PicketWhite", (0.86, 0.86, 0.83), 0.4)
    M["water"] = water_material()
    M["dark"] = S.flat("Dark", (0.02, 0.02, 0.02), 0.6)
    M["nb1"] = S.pbr("NbSiding1", "exterior_wall_cladding", 2.4, (0.9, 0.82, 0.66))
    M["nb2"] = S.pbr("NbSiding2", "exterior_wall_cladding", 2.4, (0.6, 0.7, 0.66))
    M["leaf"] = tree_leaf_material()
    M["bark"] = S.pbr("Bark", "rough_concrete", 0.8, (0.32, 0.25, 0.2))
    return M


def tree_leaf_material():
    m, nt, b = S._new_mat("TreeLeaf")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    col = S._ramp(nt, oi.outputs["Random"], [(0.0, (0.03, 0.08, 0.02)), (0.5, (0.06, 0.14, 0.03)), (1.0, (0.12, 0.2, 0.04))])
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(S._mix(nt, 1.0, col, (0.8, 1.0, 0.4), blend="MULTIPLY"), tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.25
    nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


# ============================================================================= ground
def ground(M, coll):
    """Lawn everywhere but the moat's ring (and the patio), the trench under it, its water, and the lids."""
    big = 60.0
    ix, iy0, iy1 = MI
    ox, oy0, oy1 = MO
    out = {}
    pieces = [(-big, -big, -ox, big), (ox, -big, big, big), (-ox, -big, ox, oy0), (-ox, oy1, ox, big), (-ix, iy0, ix, iy1)]
    for i, (x0, y0, x1, y1) in enumerate(pieces):
        plane("Lawn%d" % i, x0, y0, x1, y1, 0.0, M["lawn"], coll)
    # the trench: walls and floor in mud
    bx = []
    d = -MOAT_D
    bx += [((-ox, oy0, d - 0.05), (ox, iy0, d), 0), ((-ox, iy1, d - 0.05), (ox, oy1, d), 0),
           ((-ox, iy0, d - 0.05), (-ix, iy1, d), 0), ((ix, iy0, d - 0.05), (ox, iy1, d), 0)]
    t, z0 = 0.05, -0.004                 # wall tops just under the lawn, so the lids cover them cleanly
    bx += [((-ix, iy0 - t, d), (ix, iy0, z0), 0), ((-ix, iy1, d), (ix, iy1 + t, z0), 0),
           ((-ix - t, iy0 - t, d), (-ix, iy1 + t, z0), 0), ((ix, iy0 - t, d), (ix + t, iy1 + t, z0), 0),
           ((-ox, oy0, d), (ox, oy0 + t, z0), 0), ((-ox, oy1 - t, d), (ox, oy1, z0), 0),
           ((-ox, oy0, d), (-ox + t, oy1, z0), 0), ((ox - t, oy0, d), (ox, oy1, z0), 0)]
    out["trench"] = boxes("Trench", bx, [M["mud"]], coll)
    # water: one ring of quads, raised during the fill
    me = bpy.data.meshes.new("MoatWater")
    v = [(-ox, oy0, 0), (ox, oy0, 0), (ox, oy1, 0), (-ox, oy1, 0), (-ix, iy0, 0), (ix, iy0, 0), (ix, iy1, 0), (-ix, iy1, 0)]
    me.from_pydata(v, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    me.materials.append(M["water"])
    w = S.new_obj("MoatWater", me, coll); w.location.z = d + 0.02
    out["water"] = w
    # lids: the lawn over the ring before it is dug, in short segments round the ring (dug in order)
    lids = []
    segs = []
    n_side = 8
    # the ring as a path: front (y oy0..iy0) left->right, right side, back right->left, left side
    for k in range(n_side):                                   # front edge
        x0 = -ox + 2 * ox * k / n_side; x1 = -ox + 2 * ox * (k + 1) / n_side
        segs.append((x0, oy0, x1, iy0))
    for k in range(n_side):                                   # right side
        y0 = iy0 + (iy1 - iy0) * k / n_side; y1 = iy0 + (iy1 - iy0) * (k + 1) / n_side
        segs.append((ix, y0, ox, y1))
    for k in range(n_side):                                   # back edge
        x1 = ox - 2 * ox * k / n_side; x0 = ox - 2 * ox * (k + 1) / n_side
        segs.append((x0, iy1, x1, oy1))
    for k in range(n_side):                                   # left side
        y1 = iy1 - (iy1 - iy0) * k / n_side; y0 = iy1 - (iy1 - iy0) * (k + 1) / n_side
        segs.append((-ox, y0, -ix, y1))
    for i, (x0, y0, x1, y1) in enumerate(segs):
        lids.append(plane("Lid%02d" % i, x0, y0, x1, y1, 0.0, M["lawn"], coll))
    out["lids"] = lids
    out["lid_segs"] = segs
    return out


def patio(M, coll):
    plane("Patio", -5.8, HOUSE_Y + 1.6, 1.2, HOUSE_Y + 4.0, 0.02, M["pavers"], coll)
    S.box("PatioEdge", (-5.85, HOUSE_Y + 3.95, -0.02), (1.25, HOUSE_Y + 4.05, 0.035), M["concrete"], coll)


# ============================================================================= house
def house(M, coll):
    """The back of your house: two storeys of siding, windows, a back door onto a deck with steps."""
    x0, x1, y0, h = -7.5, 7.5, HOUSE_Y - 9.0, 6.0
    y1 = HOUSE_Y
    S.box("HouseWalls", (x0, y0, 0.45), (x1, y1, h), M["siding"], coll)
    S.box("HouseFound", (x0 - 0.03, y0, -0.05), (x1 + 0.03, y1 + 0.03, 0.45), M["concrete"], coll)
    # roof (ridge along x)
    eave, ridge, ov = h, h + 2.6, 0.45
    zf = eave - ov * (ridge - eave) / ((y1 - y0) / 2)
    bm = bmesh.new()
    yc = (y0 + y1) / 2
    for sg in (1, -1):
        ya = y1 + ov if sg > 0 else y0 - ov
        q = [(x0 - ov, ya, zf), (x1 + ov, ya, zf), (x1 + ov, yc, ridge), (x0 - ov, yc, ridge)]
        vs = [bm.verts.new(p) for p in q]
        bm.faces.new(vs if sg > 0 else vs[::-1])
    me = bpy.data.meshes.new("Roof"); bm.to_mesh(me); bm.free(); me.materials.append(M["roof"])
    r = S.new_obj("Roof", me, coll); r.modifiers.new("t", "SOLIDIFY").thickness = 0.14
    for xx in (x0, x1):
        bm = bmesh.new()
        tri = [bm.verts.new(p) for p in ((xx, y0, eave), (xx, y1, eave), (xx, yc, ridge - 0.05))]
        bm.faces.new(tri)
        me = bpy.data.meshes.new("Gable"); bm.to_mesh(me); bm.free(); me.materials.append(M["siding"])
        S.new_obj("Gable", me, coll)
    S.box("Fascia", (x0 - ov, y1 + ov - 0.04, zf - 0.22), (x1 + ov, y1 + ov + 0.02, zf + 0.02), M["trim"], coll)
    S.box("Gutter", (x0 - ov, y1 + ov, zf - 0.2), (x1 + ov, y1 + ov + 0.12, zf - 0.08), M["trim"], coll)
    # windows: (x centre, width, z bottom, height)
    wins = [(2.6, 1.3, 1.2, 1.35), (4.9, 1.3, 1.2, 1.35), (-5.2, 1.1, 3.6, 1.3), (-2.0, 1.1, 3.6, 1.3),
            (1.6, 1.1, 3.6, 1.3), (4.9, 1.1, 3.6, 1.3)]
    bx = []
    for cx, w_, zb, hh in wins:
        a_, b_ = cx - w_ / 2, cx + w_ / 2
        bx += [((a_ - 0.1, y1, zb - 0.1), (b_ + 0.1, y1 + 0.06, zb), 0), ((a_ - 0.1, y1, zb + hh), (b_ + 0.1, y1 + 0.06, zb + hh + 0.12), 0),
               ((a_ - 0.1, y1, zb), (a_, y1 + 0.06, zb + hh), 0), ((b_, y1, zb), (b_ + 0.1, y1 + 0.06, zb + hh), 0),
               ((a_ - 0.14, y1, zb - 0.14), (b_ + 0.14, y1 + 0.12, zb - 0.1), 0),           # sill
               ((a_, y1 + 0.005, zb + hh / 2 - 0.03), (b_, y1 + 0.04, zb + hh / 2 + 0.03), 0),   # meeting rail
               ((cx - 0.02, y1 + 0.005, zb), (cx + 0.02, y1 + 0.04, zb + hh), 0),
               ((a_, y1 - 0.02, zb), (b_, y1 + 0.005, zb + hh), 1)]
    # back door with a glass panel
    dx0, dx1, dz0, dz1 = -2.95, -2.0, 0.5, 2.6
    bx += [((dx0 - 0.1, y1, dz0), (dx0, y1 + 0.07, dz1 + 0.1), 0), ((dx1, y1, dz0), (dx1 + 0.1, y1 + 0.07, dz1 + 0.1), 0),
           ((dx0 - 0.1, y1, dz1), (dx1 + 0.1, y1 + 0.07, dz1 + 0.1), 0),
           ((dx0, y1 - 0.02, dz0), (dx1, y1 + 0.03, dz1), 2),
           ((dx0 + 0.15, y1 + 0.03, 1.55), (dx1 - 0.15, y1 + 0.035, 2.4), 1)]
    boxes("HouseTrim", bx, [M["trim"], M["glass"], M["door"]], coll)
    # deck and steps
    dk0, dk1, dyz = -5.0, 0.6, HOUSE_Y + 1.6
    boxes("Deck", [((dk0, y1, 0.0), (dk1, dyz, 0.48), 0)] +
          [((-3.1 + 0.0, dyz + 0.0, 0.0), (-1.85, dyz + 0.32 * (3 - k), 0.16 * (k + 0) + 0.0), 0) for k in range(0)] +
          [((-3.2, dyz + 0.3 * k, 0.0), (-1.75, dyz + 0.3 * (k + 1), 0.48 - 0.16 * (k + 1)), 0) for k in range(2)],
          [M["deck"]], coll)
    boxes("DeckSkirt", [((dk0, dyz - 0.02, 0.0), (-3.2, dyz + 0.01, 0.46), 0), ((-1.75, dyz - 0.02, 0.0), (dk1, dyz + 0.01, 0.46), 0)],
          [M["trim"]], coll)
    return {"door": (-2.47, y1, dz0)}


# ============================================================================= neighbours, fences, trees
def neighbours(M, coll):
    for i, (cx, cy, w_, d_, rot, mat) in enumerate(((-9.0, 19.0, 11, 8, 0, "nb1"), (8.5, 20.0, 10, 8, 0, "nb2"),
                                                     (19.0, -3.0, 9, 12, 90, "nb1"), (-19.0, 2.0, 9, 12, -90, "nb2"))):
        root = bpy.data.objects.new("NbHouse%d" % i, None); S.link(root, coll)
        root.location = (cx, cy, 0); root.rotation_euler = (0, 0, math.radians(rot))
        h, ridge = 5.6, 8.0
        b = S.box("NbWalls%d" % i, (-w_ / 2, -d_ / 2, 0), (w_ / 2, d_ / 2, h), M[mat], coll); b.parent = root
        bm = bmesh.new(); ov = 0.4
        for sg in (1, -1):
            ya = -d_ / 2 - ov if sg > 0 else d_ / 2 + ov
            q = [(-w_ / 2 - ov, ya, h - 0.3), (w_ / 2 + ov, ya, h - 0.3), (w_ / 2 + ov, 0, ridge), (-w_ / 2 - ov, 0, ridge)]
            vs = [bm.verts.new(p) for p in q]
            bm.faces.new(vs)
        me = bpy.data.meshes.new("NbRoof"); bm.to_mesh(me); bm.free(); me.materials.append(M["roof"])
        r = S.new_obj("NbRoof%d" % i, me, coll); r.parent = root; r.modifiers.new("t", "SOLIDIFY").thickness = 0.12
        for xx in (-w_ / 2, w_ / 2):
            bm = bmesh.new()
            tri = [bm.verts.new(p) for p in ((xx, -d_ / 2, h), (xx, d_ / 2, h), (xx, 0, ridge))]
            bm.faces.new(tri)
            me = bpy.data.meshes.new("NbGable"); bm.to_mesh(me); bm.free(); me.materials.append(M[mat])
            g = S.new_obj("NbGable%d" % i, me, coll); g.parent = root
        bx = []
        for k in range(4):
            xx = -w_ / 2 + w_ * (k + 0.5) / 4
            for zb in (1.1, 3.6):
                bx.append(((xx - 0.55, -d_ / 2 - 0.05, zb), (xx + 0.55, -d_ / 2 - 0.03, zb + 1.25), 1))
                bx.append(((xx - 0.65, -d_ / 2 - 0.03, zb - 0.1), (xx + 0.65, -d_ / 2 + 0.01, zb + 1.35), 0))
        t = boxes("NbWin%d" % i, bx, [M["trim"], M["glass"]], coll); t.parent = root


def privacy_fence(M, coll, x0=-9.5, x1=9.5, y0=HOUSE_Y, y1=10.0, h=1.85):
    bx = []
    x = x0
    while x < x1:
        bx.append(((x, y1, 0.0), (x + 0.135, y1 + 0.025, h), 0)); x += 0.14
    for xx, sg in ((x0, 1), (x1, -1)):
        y = y0
        while y < y1:
            bx.append(((xx - 0.025 * (sg < 0), y, 0.0), (xx + 0.025 * (sg > 0), y + 0.135, h), 0)); y += 0.14
    for z in (0.3, 1.5):
        bx.append(((x0, y1 + 0.025, z), (x1, y1 + 0.07, z + 0.09), 0))
    for xx in (x0, x1):
        for z in (0.3, 1.5):
            bx.append(((xx - 0.07 if xx > 0 else xx + 0.025, y0, z), (xx - 0.025 if xx > 0 else xx + 0.07, y1, z + 0.09), 0))
    boxes("PrivacyFence", bx, [M["fence"]], coll)


def leaf_mesh():
    if "LeafCard" in bpy.data.meshes:
        return bpy.data.meshes["LeafCard"]
    bm = bmesh.new()
    pts = [(0, 0), (0.025, 0.03), (0.03, 0.07), (0.015, 0.1), (0, 0.11), (-0.015, 0.1), (-0.03, 0.07), (-0.025, 0.03)]
    vs = [bm.verts.new((x, y, 0.006 * math.sin(y * 25))) for x, y in pts]
    bm.faces.new(vs)
    me = bpy.data.meshes.new("LeafCard"); bm.to_mesh(me); bm.free()
    return me


def leaf_instancer(name, pts, rots, scales, mat, coll):
    """Leaf cards instanced on a point cloud (rotation, scale per point)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in pts], [], [])
    a = me.attributes.new("rot", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", [c for r in rots for c in r])
    a = me.attributes.new("scl", "FLOAT", "POINT"); a.data.foreach_set("value", scales)
    o = S.new_obj(name, me, coll)
    ng = bpy.data.node_groups.get("LeafScatter")
    if ng is None:
        ng = bpy.data.node_groups.new("LeafScatter", "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, L = ng.nodes, ng.links
        gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
        oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = None
        leaf = bpy.data.objects.get("LeafCardObj") or S.new_obj("LeafCardObj", leaf_mesh(), S.collection("_protos"))
        leaf.data.materials.clear(); leaf.data.materials.append(mat)
        oi.inputs["Object"].default_value = leaf
        iop = N.new("GeometryNodeInstanceOnPoints")
        L.new(gi.outputs[0], iop.inputs["Points"]); L.new(oi.outputs["Geometry"], iop.inputs["Instance"])
        ra = N.new("GeometryNodeInputNamedAttribute"); ra.data_type = "FLOAT_VECTOR"; ra.inputs["Name"].default_value = "rot"
        sa = N.new("GeometryNodeInputNamedAttribute"); sa.data_type = "FLOAT"; sa.inputs["Name"].default_value = "scl"
        L.new(ra.outputs["Attribute"], iop.inputs["Rotation"]); L.new(sa.outputs["Attribute"], iop.inputs["Scale"])
        L.new(iop.outputs[0], go.inputs[0])
        S.collection("_protos").hide_render = True
    md = o.modifiers.new("Leaves", "NODES"); md.node_group = ng
    return o


def leafy_tree(name, coll, loc, h, seed, M, spread=1.0):
    """A broadleaf tree: a trunk with a few limbs and a crown of a few thousand leaf cards."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    loc = Vector(loc)
    trunk_top = Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), h * 0.45))
    PL._tube(bm, [Vector((0, 0, -0.2)), trunk_top * 0.5, trunk_top], [0.22 * h / 8, 0.17 * h / 8, 0.13 * h / 8], 10, 0)
    blobs = []
    for k in range(6):
        a = 2 * math.pi * k / 6 + rnd.uniform(-0.4, 0.4)
        d = Vector((math.cos(a), math.sin(a), 0))
        end = trunk_top + d * rnd.uniform(1.0, 1.9) * spread * h / 8 + Vector((0, 0, rnd.uniform(1.2, 2.6) * h / 8))
        mid = (trunk_top + end) / 2 + Vector((0, 0, 0.3))
        PL._tube(bm, [trunk_top, mid, end], [0.1 * h / 8, 0.07 * h / 8, 0.035 * h / 8], 7, 0)
        blobs.append((end + Vector((0, 0, 0.4 * h / 8)), rnd.uniform(1.1, 1.6) * h / 8 * spread))
    blobs.append((trunk_top + Vector((0, 0, 2.6 * h / 8)), 1.7 * h / 8 * spread))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M["bark"])
    for p in me.polygons:
        p.use_smooth = True
    t = S.new_obj(name, me, coll); t.location = loc
    pts, rots, scl = [], [], []
    n = int(5200 * (h / 8) ** 2 * spread)
    for i in range(n):
        c, r = blobs[i % len(blobs)]
        while True:
            v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            if v.length <= 1:
                break
        v = v * (v.length ** -0.35 if v.length > 0 else 1)        # denser near the surface
        p = c + Vector((v.x * r, v.y * r, v.z * r * 0.75))
        pts.append(loc + p)
        rots.append((rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2), rnd.uniform(0, 6.28)))
        scl.append(rnd.uniform(0.9, 1.5) * h / 8 * 1.4)
    leaf_instancer(name + "Leaves", pts, rots, scl, M["leaf"], coll)
    return t


def greenery(M, coll):
    for i, (x, y, h, sp) in enumerate(((-7.2, 7.5, 8.5, 1.1), (7.0, 8.2, 7.5, 1.0), (-13.0, 14.0, 10.0, 1.2),
                                       (14.5, 13.0, 9.0, 1.1), (12.0, -6.0, 8.0, 1.0), (-12.5, -8.0, 9.0, 1.0),
                                       (2.0, 15.5, 9.5, 1.2))):
        leafy_tree("Tree%d" % i, coll, (x, y, 0), h, 31 + i, M, sp)
    for i, x in enumerate((-8.2, -5.5, -2.5, 3.0, 5.8, 8.2)):
        model(("shrub_01", "shrub_02", "shrub_04")[i % 3], coll, (x, 9.3, 0), i * 53, 1.0)
    for i, y in enumerate((-5.0, -1.0, 3.0, 6.5)):
        model(("shrub_02", "shrub_04")[i % 2], coll, (-8.8, y, 0), i * 41, 0.9)
        model(("shrub_04", "shrub_02")[i % 2], coll, (8.8, y, 0), i * 67, 0.9)
    model("potted_plant_02", coll, (0.8, HOUSE_Y + 2.0, 0.02), 30, 1.1)
    model("potted_plant_02", coll, (-5.4, HOUSE_Y + 2.2, 0.02), 0, 1.0)
    model("garden_hose_wall_mounted_01", coll, (3.6, HOUSE_Y + 0.02, 0.0), 0, 1.0)
    model("garden_gnome", coll, (1.15, -3.7, 0.0), 160, 0.85)
    model("watering_can_metal_01", coll, (-2.0, 3.6, 0.0), 120, 1.0)


# ============================================================================= the garden
def beds(M, coll):
    """Two raised beds of boards with corner posts, filled with soil."""
    out = []
    for i, cx in enumerate((-BED_X, BED_X)):
        x0, x1 = cx - BED_W / 2, cx + BED_W / 2
        y0, y1 = BED_Y0, BED_Y1
        t = 0.045
        bx = [((x0, y0, 0), (x1, y0 + t, BED_H), 0), ((x0, y1 - t, 0), (x1, y1, BED_H), 0),
              ((x0, y0, 0), (x0 + t, y1, BED_H), 0), ((x1 - t, y0, 0), (x1, y1, BED_H), 0)]
        for px in (x0, x1 - 0.07):
            for py in (y0, y1 - 0.07):
                bx.append(((px, py, 0), (px + 0.07, py + 0.07, BED_H + 0.03), 0))
        boxes("Bed%d" % i, bx, [M["planks"]], coll)
        s_ = plane("BedSoil%d" % i, x0 + t, y0 + t, x1 - t, y1 - t, SOIL_Z, M["soil"], coll, 12, 24)
        dm = s_.modifiers.new("clods", "DISPLACE")
        tx = bpy.data.textures.new("Clods%d" % i, "CLOUDS"); tx.noise_scale = 0.08; tx.noise_depth = 2
        dm.texture = tx; dm.strength = 0.025; dm.texture_coords = "GLOBAL"
        sub = s_.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
        s_.modifiers.move(1, 0)
        out.append(s_)
    return out


def garden_plants(coll):
    """Caged tomato plants in both beds. Returns the plants, cages and per-plant fruit lists."""
    plants, cages, fruits = [], [], []
    for bi, cx in enumerate((-BED_X, BED_X)):
        for k, y in enumerate(PLANT_Y):
            base = Vector((cx + (0.04 if k % 2 else -0.04), y, SOIL_Z))
            seed = 7 + bi * 10 + k
            o, fr = PL.plant("Tomato%d%d" % (bi, k), coll, base, seed, height=1.2 + 0.12 * ((k + bi) % 3))
            for fd in fr:
                fd["loc"] = fd["loc"] if isinstance(fd["loc"], Vector) else Vector(fd["loc"])
            plants.append(o); cages.append(PL.cage("Cage%d%d" % (bi, k), coll, base)); fruits.append(fr)
    return plants, cages, fruits


def build_all():
    M = materials()
    coll = S.collection("Yard")
    G = ground(M, coll)
    patio(M, coll)
    H = house(M, coll)
    neighbours(M, coll)
    privacy_fence(M, coll)
    greenery(M, coll)
    gcoll = S.collection("Garden")
    B = beds(M, gcoll)
    plants, cages, fruits = garden_plants(gcoll)
    return {"M": M, "ground": G, "house": H, "beds": B, "plants": plants, "cages": cages, "fruits": fruits}
