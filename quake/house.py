"""A two-storey painted wood house with a gable to the street and a stacked bay window, built in its own frame
and hung from one empty, so it can be lifted onto springs, slide, roll down the hill and crash. Used twice:
your house at the top of the hill, and the neighbours' at the bottom (turned to face back up the hill).

House frame (metres): footprint |x| < W2, |y| < D2, the front (bay, door, stoop) towards -Y; z = 0 is the lot
(the top of the pad the house stands on). The walls stop at FB, the bottom of the steel frame under the floor,
which at rest sits on the foundation's stem walls (built separately, they stay behind). Ground floor at FLH.

Inside, the living room: bay window at the front left with the sofa backed into it, the TV on a stand against
the back wall, a bookshelf on the left wall, the fridge in the back right corner, a plant by the sofa.
"""
import math, os
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import geo as G
from geo import V
import yard as YD

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
W2, D2, T = 3.8, 5.5, 0.2
FB = 0.45                 # bottom of the walls / steel frame
FLH = 0.7                 # ground floor
CEIL = FLH + 2.9          # living-room ceiling
F2 = 3.85                 # upper floor
EAVE = 6.7
PEAK = 9.1
BAY = [V(-3.4, -D2, 0), V(-2.8, -D2 - 0.9, 0), V(-0.8, -D2 - 0.9, 0), V(-0.2, -D2, 0)]
DOOR = (1.45, 2.45)
STOOP = (1.25, 2.65, -D2 - 1.2)          # x0, x1, front edge y of the stoop
ROOM = (-W2 + T, -D2 + T, W2 - T, -0.2)  # living room inside: x0, y0, x1, y1 (back wall's front face)
HALL_DOOR = (1.7, 2.6)
TV_STAND = (-2.6, -0.62, -1.0, ROOM[3])  # x0, y0, x1, y1
TV_W, TV_H = 1.3, 0.75
TV_AT = V(-1.8, -0.36, FLH + 0.5)        # the TV's pivot: front edge of its foot, on the stand
WALL_TV_C = V(-1.8, ROOM[3] - 0.09, FLH + 1.62)   # the bolted TV's screen centre
SHELF_AT = V(-W2 + T + 0.3, -1.75, FLH)   # bookshelf centre on the floor (faces +X)
FRIDGE = (W2 - T - 0.74, -1.15, W2 - T, ROOM[3])    # x0, y0, x1, y1
FRIDGE_H = 1.78
SOFA_AT = V(-1.8, -4.62, FLH)
TABLE_AT = V(-1.8, -3.2, FLH)
PLANT_AT = V(-0.42, -4.72, FLH)
LAMP_AT = V(-1.8, -2.75, CEIL)
SIDE_TABLE_AT = V(-3.12, -4.66, FLH)


# ============================================================================= materials
def materials(siding_tint, door_col):
    M = {}
    M["siding"] = S.pbr("HouseSiding", "exterior_wall_cladding", 2.0, siding_tint)
    M["trim"] = G.paint("HouseTrim", (0.92, 0.91, 0.88), 0.4, 0.1)
    M["roof"] = S.pbr("HouseRoof", "grey_roof_tiles", 2.2, (0.46, 0.44, 0.44))
    M["glass_dark"] = YD.glass_material()
    M["glass"] = clear_glass()
    M["door"] = G.paint("HouseDoor", door_col, 0.32, 0.1)
    M["brass"] = S.flat("Brass", (0.75, 0.55, 0.25), 0.3, 1.0)
    M["plaster"] = S.pbr("Plaster", "painted_plaster_wall", 1.6, (1.0, 0.96, 0.9))
    M["ceiling"] = S.pbr("Ceiling", "painted_plaster_wall", 1.6, (1.08, 1.06, 1.02))
    M["floor"] = S.pbr("WoodFloor", "wood_floor", 1.8, (0.95, 0.85, 0.75))
    M["frame"] = S.pbr("SteelFrame", "metal_plate", 1.2, (0.55, 0.16, 0.1))
    M["deck"] = S.flat("Underside", (0.2, 0.18, 0.16), 0.9)
    M["dark"] = S.flat("HallDark", (0.05, 0.045, 0.04), 0.9)
    M["blind"] = S.flat("Blinds", (0.82, 0.78, 0.7), 0.7)
    M["rug"] = S.pbr("Rug", "poly_wool_herringbone", 0.8, (0.75, 0.62, 0.55))
    M["wood"] = S.pbr("Walnut", "fine_grained_wood", 0.8, (0.55, 0.4, 0.3))
    M["tvblack"] = S.flat("TVBlack", (0.015, 0.015, 0.017), 0.25, coat=0.5)
    M["enamel"] = S.flat("Enamel", (0.86, 0.86, 0.84), 0.25, coat=0.6)
    M["rubber"] = S.flat("Rubber", (0.03, 0.03, 0.03), 0.8)
    M["chrome"] = S.flat("Chrome", (0.8, 0.8, 0.82), 0.12, 1.0)
    M["lampglow"] = G.emit_mat("LampGlow", (1.0, 0.85, 0.65), 6.0)
    M["books"] = [S.flat(f"Book{i}", c, 0.6) for i, c in enumerate(((0.45, 0.1, 0.08), (0.1, 0.2, 0.36), (0.12, 0.3, 0.16),
                                                                     (0.75, 0.62, 0.3), (0.2, 0.18, 0.16), (0.82, 0.8, 0.74)))]
    return M


def clear_glass():
    m, nt, b = S._new_mat("BayGlass")
    b.inputs["Base Color"].default_value = (0.9, 0.95, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.02
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.12
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(S._math(nt, "ADD", S._math(nt, "MULTIPLY", fr.outputs["Fresnel"], 0.4), 0.03), mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


# ============================================================================= helpers
def prism(bm, poly, z0, z1, mi):
    """A vertical prism over a convex plan polygon (counter-clockwise)."""
    lo = [bm.verts.new((p[0], p[1], z0)) for p in poly]
    hi = [bm.verts.new((p[0], p[1], z1)) for p in poly]
    fs = [bm.faces.new(list(reversed(lo))), bm.faces.new(hi)]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in fs:
        f.material_index = mi
    return fs


def panel(bm, p, q, z0, z1, t, mi, out=0.0):
    """A wall panel along the plan segment p->q (outside to the right of p->q), t thick, shifted `out` outwards."""
    p, q = V(p[0], p[1], 0), V(q[0], q[1], 0)
    d = (q - p)
    n = V(d.y, -d.x, 0).normalized()
    a, b = p + n * out, q + n * out
    prism(bm, [(a.x, a.y), (b.x, b.y), ((b - n * t).x, (b - n * t).y), ((a - n * t).x, (a - n * t).y)], z0, z1, mi)


def _root(name, coll):
    o = bpy.data.objects.new(name, None); S.link(o, coll)
    return o


# ============================================================================= the shell
def shell(M, coll, name):
    parts = []
    mats = [M["siding"], M["plaster"], M["trim"]]
    bay_hole = (BAY[0].x, FLH, BAY[3].x, CEIL)
    win_up = [(0.5, F2 + 0.75, 1.5, F2 + 2.4), (2.1, F2 + 0.75, 3.1, F2 + 2.4)]
    side_l = [(-4.6, FLH + 0.9, -3.6, FLH + 2.35)]
    side_r = [(-4.2, FLH + 0.9, -3.2, FLH + 2.35)]
    side_up = [(-3.4, F2 + 0.8, -2.4, F2 + 2.35), (1.2, F2 + 0.8, 2.2, F2 + 2.35)]
    back = [(-2.4, FLH + 0.9, -1.2, FLH + 2.35), (1.0, FLH + 0.9, 2.2, FLH + 2.35), (-2.4, F2 + 0.8, -1.2, F2 + 2.35), (1.0, F2 + 0.8, 2.2, F2 + 2.35)]
    bx = []
    bx += G.wall("x", -D2, T, -W2, W2, FB, EAVE, [bay_hole, (DOOR[0], FLH, DOOR[1], FLH + 2.2)] + win_up, 0, 1, 2, sign=-1)
    bx += G.wall("x", D2, T, -W2, W2, FB, EAVE, back, 0, 1, 2, sign=1)
    bx += G.wall("y", -W2, T, -D2 + T, D2 - T, FB, EAVE, side_l + side_up, 0, 1, 2, sign=-1)
    bx += G.wall("y", W2, T, -D2 + T, D2 - T, FB, EAVE, side_r + side_up, 0, 1, 2, sign=1)
    # the living room's back wall (hall door), the dark hall behind it
    x0, y0, x1, y1 = ROOM
    bx += [((x0, y1, FLH), (HALL_DOOR[0], y1 + 0.14, CEIL), ("w", "x", y1, -1, 1, 1, 1)),
           ((HALL_DOOR[1], y1, FLH), (x1, y1 + 0.14, CEIL), ("w", "x", y1, -1, 1, 1, 1)),
           ((HALL_DOOR[0], y1, FLH + 2.15), (HALL_DOOR[1], y1 + 0.14, CEIL), ("w", "x", y1, -1, 1, 1, 1))]
    walls = G.boxes(name + "Walls", bx, mats, coll, face_mat=G.wall_face_mat)
    parts.append(walls)
    bm = bmesh.new()
    G.add_box(bm, (HALL_DOOR[0] - 0.4, y1 + 1.4, FLH), (HALL_DOOR[1] + 0.4, y1 + 1.5, CEIL), 0)
    G.add_box(bm, (HALL_DOOR[0] - 0.4, y1 + 0.14, FLH), (HALL_DOOR[0] - 0.3, y1 + 1.5, CEIL), 0)
    G.add_box(bm, (HALL_DOOR[1] + 0.3, y1 + 0.14, FLH), (HALL_DOOR[1] + 0.4, y1 + 1.5, CEIL), 0)
    parts.append(G.mesh_obj(name + "Hall", bm, [M["dark"]], coll))
    # floors, ceiling, the steel frame and the deck under it
    bm = bmesh.new()
    G.add_box(bm, (-W2 + T, -D2 + T, FLH - 0.1), (W2 - T, D2 - T, FLH), 0)
    bay_plan = [(BAY[0].x, BAY[0].y + T), (BAY[0].x, BAY[0].y), (BAY[1].x, BAY[1].y), (BAY[2].x, BAY[2].y), (BAY[3].x, BAY[3].y),
                (BAY[3].x, BAY[3].y + T)]
    prism(bm, bay_plan, FLH - 0.1, FLH, 0)
    G.add_box(bm, (-W2 + T, -D2 + T, CEIL), (W2 - T, D2 - T, CEIL + 0.2), 1)
    prism(bm, bay_plan, CEIL, CEIL + 0.2, 1)
    G.add_box(bm, (-W2 + 0.02, -D2 + 0.02, FB + 0.12), (W2 - 0.02, D2 - 0.02, FLH - 0.1), 3)
    for x in (-W2 + 0.08, W2 - 0.3):
        G.add_box(bm, (x, -D2 + 0.08, FB), (x + 0.22, D2 - 0.08, FB + 0.26), 2)
    for k in range(6):
        y = -D2 + 0.2 + k * (2 * D2 - 0.62) / 5
        G.add_box(bm, (-W2 + 0.08, y, FB), (W2 - 0.08, y + 0.22, FB + 0.26), 2)
    parts.append(G.mesh_obj(name + "Floors", bm, [M["floor"], M["ceiling"], M["frame"], M["deck"]], coll))
    # the bay, both storeys
    bm = bmesh.new()
    segs = list(zip(BAY, BAY[1:]))
    for (p, q) in segs:
        panel(bm, p, q, FB, FLH + 0.55, T, 0)                       # base panel
        panel(bm, p, q, CEIL - 0.22, F2 + 0.62, T, 0)                # between the storeys
        panel(bm, p, q, EAVE - 0.6, EAVE - 0.3, T, 0)                # top
        panel(bm, p, q, FLH + 0.5, FLH + 0.58, 0.32, 2, out=0.06)    # sill
        panel(bm, p, q, CEIL - 0.28, CEIL - 0.2, 0.26, 2, out=0.03)  # head
        panel(bm, p, q, F2 + 0.6, F2 + 0.68, 0.3, 2, out=0.06)
        panel(bm, p, q, EAVE - 0.62, EAVE - 0.55, 0.26, 2, out=0.03)
    for p in BAY:                                                   # corner posts
        G.add_box(bm, (p.x - 0.07, p.y - 0.07, FB), (p.x + 0.07, p.y + 0.07, EAVE - 0.3), 2)
    for (p, q) in segs:                                             # one mullion per pane, both storeys
        c = (p + q) / 2
        if (q - p).length > 1.5:
            G.add_box(bm, (c.x - 0.04, c.y - 0.04, FLH + 0.55), (c.x + 0.04, c.y + 0.02, CEIL - 0.22), 2)
            G.add_box(bm, (c.x - 0.04, c.y - 0.04, F2 + 0.62), (c.x + 0.04, c.y + 0.02, EAVE - 0.6), 2)
    # its cap: a little hipped roof and a cornice
    prism(bm, [(BAY[0].x, BAY[0].y + 0.1), (BAY[0].x - 0.1, BAY[0].y - 0.05), (BAY[1].x - 0.1, BAY[1].y - 0.12), (BAY[2].x + 0.1, BAY[2].y - 0.12),
               (BAY[3].x + 0.1, BAY[3].y - 0.05), (BAY[3].x, BAY[3].y + 0.1)], EAVE - 0.3, EAVE - 0.18, 2)
    parts.append(G.mesh_obj(name + "Bay", bm, [M["siding"], M["plaster"], M["trim"]], coll))
    bm = bmesh.new()
    for (p, q) in segs:
        panel(bm, p, q, FLH + 0.55, CEIL - 0.22, 0.012, 0, out=-0.09)
    parts.append(G.mesh_obj(name + "BayGlass", bm, [M["glass"]], coll))
    parts[-1].visible_shadow = False
    bm = bmesh.new()
    for (p, q) in segs:
        panel(bm, p, q, F2 + 0.62, EAVE - 0.6, 0.012, 0, out=-0.09)
        panel(bm, p, q, F2 + 0.7, EAVE - 0.65, 0.01, 1, out=-0.3)
    parts.append(G.mesh_obj(name + "BayGlassUp", bm, [M["glass_dark"], M["blind"]], coll))
    # the roof: ridge along Y, gable to the street, overhangs
    ov, ovg = 0.38, 0.32
    zl = EAVE - ov * (PEAK - EAVE) / W2
    parts.append(G.slab(name + "RoofL", (-W2 - ov, D2 + ovg, zl), (-W2 - ov, -D2 - ovg, zl), (0, -D2 - ovg, PEAK + 0.12), (0, D2 + ovg, PEAK + 0.12),
                        0.14, [M["roof"], M["trim"]], coll, top=0, side=1, bottom=1))
    parts.append(G.slab(name + "RoofR", (W2 + ov, -D2 - ovg, zl), (W2 + ov, D2 + ovg, zl), (0, D2 + ovg, PEAK + 0.12), (0, -D2 - ovg, PEAK + 0.12),
                        0.14, [M["roof"], M["trim"]], coll, top=0, side=1, bottom=1))
    gv = [(-W2, -D2, EAVE), (W2, -D2, EAVE), (0, -D2, PEAK), (-W2, D2, EAVE), (W2, D2, EAVE), (0, D2, PEAK)]
    parts.append(G.mesh_from(name + "Gables", gv, [(0, 1, 2), (3, 5, 4)], [M["siding"]], coll=coll))
    # trim: corner boards, rake boards and a frieze on the gable, window frames, the door's portico
    tb = []
    for x in (-W2, W2):
        for y in (-D2, D2):
            tb.append(((x - 0.07, y - 0.07, FB), (x + 0.07, y + 0.07, EAVE), 0))
    tb.append(((-W2 - 0.04, -D2 - 0.16, EAVE - 0.3), (W2 + 0.04, -D2 + 0.02, EAVE), 0))
    tb.append(((-W2 - 0.04, -D2 - 0.08, FB), (W2 + 0.04, -D2 + 0.02, FB + 0.22), 0))
    for (a0, z0, a1, z1) in win_up:
        tb += _frame_x(a0, a1, z0, z1, -D2, -1)
    for (a0, z0, a1, z1) in back:
        tb += _frame_x(a0, a1, z0, z1, D2, 1)
    for (a0, z0, a1, z1) in side_l + side_up:
        tb += _frame_y(a0, a1, z0, z1, -W2, -1)
    for (a0, z0, a1, z1) in side_r + side_up:
        tb += _frame_y(a0, a1, z0, z1, W2, 1)
    d0, d1 = DOOR
    tb += [((d0 - 0.12, -D2 - 0.06, FLH), (d0, -D2 + 0.02, FLH + 2.32)), ((d1, -D2 - 0.06, FLH), (d1 + 0.12, -D2 + 0.02, FLH + 2.32)),
           ((d0 - 0.12, -D2 - 0.06, FLH + 2.2), (d1 + 0.12, -D2 + 0.02, FLH + 2.34)),
           ((d0 - 0.25, -D2 - 1.1, FLH + 2.55), (d1 + 0.25, -D2 + 0.02, FLH + 2.72))]                # portico roof
    for x in (d0 - 0.18, d1 + 0.08):
        tb.append(((x, -D2 - 1.05, FLH), (x + 0.1, -D2 - 0.95, FLH + 2.55)))
    parts.append(G.boxes(name + "Trim", [(b[0], b[1], 0) for b in tb], [M["trim"]], coll))
    rake = []
    for s_ in (-1, 1):
        a, b = V(s_ * (W2 + ov), -D2 - ovg - 0.02, zl), V(0, -D2 - ovg - 0.02, PEAK + 0.12)
        d = (b - a); n = d.length
        verts = [a + V(0, 0, -0.22), b + V(0, 0, -0.22), b, a, a + V(0, 0.08, -0.22), b + V(0, 0.08, -0.22), b + V(0, 0.08, 0), a + V(0, 0.08, 0)]
        rake.append(G.mesh_from(name + "Rake", verts, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7)], [M["trim"]], coll=coll))
    parts += rake
    # an attic window in the gable
    bm = bmesh.new()
    cz = (EAVE + PEAK) / 2 + 0.1
    vv = [bm.verts.new((0.55 * math.cos(2 * math.pi * k / 16), -D2 - 0.03, cz + 0.55 * math.sin(2 * math.pi * k / 16))) for k in range(16)]
    f = bm.faces.new(vv[::-1]); f.material_index = 0
    for k in range(16):
        a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
        G.add_box(bm, (0.62 * math.cos((a0 + a1) / 2) - 0.07, -D2 - 0.08, cz + 0.62 * math.sin((a0 + a1) / 2) - 0.07),
                  (0.62 * math.cos((a0 + a1) / 2) + 0.07, -D2 + 0.01, cz + 0.62 * math.sin((a0 + a1) / 2) + 0.07), 1)
    parts.append(G.mesh_obj(name + "Attic", bm, [M["glass_dark"], M["trim"]], coll))
    # window glass (dark, blinds behind) except the living room's side windows (clear)
    gl, bl, cl = [], [], []
    for (a0, z0, a1, z1) in win_up:
        gl.append(((a0, -D2 + 0.05, z0), (a1, -D2 + 0.07, z1), 0)); bl.append(((a0, -D2 + 0.24, z0), (a1, -D2 + 0.26, z1), 0))
    for (a0, z0, a1, z1) in back:
        gl.append(((a0, D2 - 0.07, z0), (a1, D2 - 0.05, z1), 0)); bl.append(((a0, D2 - 0.26, z0), (a1, D2 - 0.24, z1), 0))
    for (a0, z0, a1, z1) in side_up:
        gl.append(((-W2 + 0.05, a0, z0), (-W2 + 0.07, a1, z1), 0)); bl.append(((-W2 + 0.24, a0, z0), (-W2 + 0.26, a1, z1), 0))
        gl.append(((W2 - 0.07, a0, z0), (W2 - 0.05, a1, z1), 0)); bl.append(((W2 - 0.26, a0, z0), (W2 - 0.24, a1, z1), 0))
    for (a0, z0, a1, z1) in side_l:
        cl.append(((-W2 + 0.08, a0, z0), (-W2 + 0.09, a1, z1), 0))
    for (a0, z0, a1, z1) in side_r:
        cl.append(((W2 - 0.09, a0, z0), (W2 - 0.08, a1, z1), 0))
    parts.append(G.boxes(name + "Glass", gl, [M["glass_dark"]], coll))
    parts.append(G.boxes(name + "Blinds", bl, [M["blind"]], coll))
    o = G.boxes(name + "SideGlass", cl, [M["glass"]], coll); o.visible_shadow = False
    parts.append(o)
    # the front door, its knob; the stoop
    bm = bmesh.new()
    G.add_box(bm, (d0, -D2 + 0.06, FLH), (d1, -D2 + 0.11, FLH + 2.2), 0)
    for j in range(3):
        G.add_box(bm, (d0 + 0.12, -D2 + 0.04, FLH + 0.2 + j * 0.66), (d1 - 0.12, -D2 + 0.06, FLH + 0.72 + j * 0.66), 0)
    G.add_sphere(bm, (d1 - 0.1, -D2 + 0.02, FLH + 1.0), 0.035, 1)
    parts.append(G.mesh_obj(name + "Door", bm, [M["door"], M["brass"]], coll))
    sx0, sx1, sy = STOOP
    st = []
    n = 4
    for k in range(n):
        z1 = FLH * (k + 1) / n
        st.append(((sx0, sy + k * (-D2 - sy) / n, 0.0), (sx1, -D2, z1), 0))
    parts.append(G.boxes(name + "Stoop", st, [M["trim"]], coll))
    return parts


def _frame_x(a0, a1, z0, z1, y, s):
    o = s * 0.06
    return [((a0 - 0.1, y + min(0, o) - 0.0, z0 - 0.12), (a1 + 0.1, y + max(0, o), z0)), ((a0 - 0.08, y + min(0, o), z1), (a1 + 0.08, y + max(0, o), z1 + 0.14)),
            ((a0 - 0.08, y + min(0, o), z0), (a0, y + max(0, o), z1)), ((a1, y + min(0, o), z0), (a1 + 0.08, y + max(0, o), z1)),
            ((a0, y + min(0, o * 0.7), (z0 + z1) / 2 - 0.025), (a1, y + max(0, o * 0.7), (z0 + z1) / 2 + 0.025))]


def _frame_y(a0, a1, z0, z1, x, s):
    o = s * 0.06
    return [((x + min(0, o), a0 - 0.1, z0 - 0.12), (x + max(0, o), a1 + 0.1, z0)), ((x + min(0, o), a0 - 0.08, z1), (x + max(0, o), a1 + 0.08, z1 + 0.14)),
            ((x + min(0, o), a0 - 0.08, z0), (x + max(0, o), a0, z1)), ((x + min(0, o), a1, z0), (x + max(0, o), a1 + 0.08, z1)),
            ((x + min(0, o * 0.7), a0, (z0 + z1) / 2 - 0.025), (x + max(0, o * 0.7), a1, (z0 + z1) / 2 + 0.025))]


# ============================================================================= inside
def tv(M, coll, name, picture):
    """A flat TV on a foot. Its origin is the front edge of the foot (it tips over forwards about it)."""
    root = _root(name, coll)
    bm = bmesh.new()
    G.add_box(bm, (-0.22, 0.0, 0.0), (0.22, 0.24, 0.014), 0, bevel=0.004)          # foot
    G.add_box(bm, (-0.035, 0.12, 0.0), (0.035, 0.16, 0.12), 0)                      # neck
    zc = 0.12 + TV_H / 2 + 0.01
    G.add_box(bm, (-TV_W / 2 - 0.012, 0.1, zc - TV_H / 2 - 0.012), (TV_W / 2 + 0.012, 0.15, zc + TV_H / 2 + 0.012), 0, bevel=0.004)
    body = G.mesh_obj(name + "Body", bm, [M["tvblack"]], coll); body.parent = root
    scr = screen_quad(name + "Screen", TV_W, TV_H, V(0, 0.098, zc), picture, coll)
    scr.parent = root
    return {"root": root, "screen": scr, "screen_c": V(0, 0.098, zc)}


def screen_quad(name, w, h, c, picture, coll, emission=1.4):
    m = G.image_mat(name + "Img", picture, 0.15, emission=emission)
    verts = [(c.x - w / 2, c.y, c.z - h / 2), (c.x + w / 2, c.y, c.z - h / 2), (c.x + w / 2, c.y, c.z + h / 2), (c.x - w / 2, c.y, c.z + h / 2)]
    o = G.mesh_from(name, verts, [(0, 1, 2, 3)], [m], coll=coll)
    uv = o.data.uv_layers.new()
    for li, l in enumerate(o.data.loops):
        uv.data[li].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][l.vertex_index]
    return o


def interior(M, coll, name, pictures):
    """The living room's furniture. Returns the things that move or get bolted down."""
    out = {}
    x0, y0, x1, y1 = ROOM
    items = []
    # baseboards and crown moulding
    bb = []
    for (a, b) in (((x0, y0, FLH), (x1, y0 + 0.02, FLH + 0.14)), ((x0, y1 - 0.02, FLH), (x1, y1, FLH + 0.14)),
                   ((x0, y0, FLH), (x0 + 0.02, y1, FLH + 0.14)), ((x1 - 0.02, y0, FLH), (x1, y1, FLH + 0.14)),
                   ((x0, y0, CEIL - 0.1), (x1, y0 + 0.06, CEIL)), ((x0, y1 - 0.06, CEIL - 0.1), (x1, y1, CEIL)),
                   ((x0, y0, CEIL - 0.1), (x0 + 0.06, y1, CEIL)), ((x1 - 0.06, y0, CEIL - 0.1), (x1, y1, CEIL))):
        bb.append((a, b, 0))
    items.append(G.boxes(name + "Moulding", bb, [M["trim"]], coll))
    # rug, TV stand, TV
    items.append(G.boxes(name + "Rug", [((-3.05, -4.5, FLH), (-0.55, -1.45, FLH + 0.012), 0)], [M["rug"]], coll))
    sx0, sy0, sx1, sy1 = TV_STAND
    bm = bmesh.new()
    G.add_box(bm, (sx0, sy0, FLH + 0.06), (sx1, sy1 - 0.01, FLH + 0.5), 0, bevel=0.006)
    for x in (sx0 + 0.06, sx1 - 0.1):
        G.add_box(bm, (x, sy0 + 0.05, FLH), (x + 0.04, sy0 + 0.09, FLH + 0.06), 1)
        G.add_box(bm, (x, sy1 - 0.09, FLH), (x + 0.04, sy1 - 0.05, FLH + 0.06), 1)
    G.add_box(bm, ((sx0 + sx1) / 2 - 0.004, sy0 - 0.003, FLH + 0.1), ((sx0 + sx1) / 2 + 0.004, sy0, FLH + 0.46), 1)
    items.append(G.mesh_obj(name + "TVStand", bm, [M["wood"], M["tvblack"]], coll))
    t = tv(M, coll, name + "TV", pictures["tv"])
    t["root"].location = TV_AT
    out["tv"] = t
    # picture frames either side, a clock
    out["frames"] = []
    for i, (mdl, x, z) in enumerate((("hanging_picture_frame_01", -3.05, FLH + 1.75), ("hanging_picture_frame_02", -0.55, FLH + 1.8))):
        f = G.model(mdl, coll, V(x, y1 - 0.002, z), 0.0)
        out["frames"].append(f)
    out["clock"] = G.model("wall_clock", coll, V(x0 + 0.002, -3.4, FLH + 2.05), 90.0)
    # the bookshelf against the left wall, filled with books
    shelf = G.model("wooden_bookshelf_worn", coll, SHELF_AT, -90.0)
    out["shelf"] = shelf
    import random
    r = random.Random(sum(map(ord, name)))
    bks = [[] for _ in M["books"]]
    for zs in (0.12, 0.55, 0.98, 1.41):
        y = SHELF_AT.y - 0.62
        while y < SHELF_AT.y + 0.6:
            w = r.uniform(0.03, 0.06); h = r.uniform(0.22, 0.32); dpt = r.uniform(0.18, 0.24)
            if r.random() < 0.12:
                y += 0.1
                continue
            bks[r.randrange(len(bks))].append(((SHELF_AT.x - 0.24, y, FLH + zs), (SHELF_AT.x - 0.24 + dpt, y + w, FLH + zs + h), 0))
            y += w + 0.004
    for i, b in enumerate(bks):
        if b:
            o = G.boxes(name + f"Books{i}", b, [M["books"][i]], coll)
            o.parent = shelf
            o.matrix_parent_inverse = shelf.matrix_basis.inverted()
    # the fridge in the back right corner
    fx0, fy0, fx1, fy1 = FRIDGE
    bm = bmesh.new()
    G.add_box(bm, (fx0, fy0, FLH), (fx1, fy1, FLH + FRIDGE_H), 0, bevel=0.02)
    G.add_box(bm, (fx0 - 0.008, fy0 + 0.01, FLH + 1.2), (fx0, fy1 - 0.01, FLH + 1.21), 1)
    for z0, z1 in ((FLH + 0.55, FLH + 1.1), (FLH + 1.3, FLH + 1.75)):
        G.add_box(bm, (fx0 - 0.06, fy0 + 0.08, z0), (fx0 - 0.035, fy0 + 0.1, z1), 2)
        G.add_box(bm, (fx0 - 0.04, fy0 + 0.08, z0), (fx0, fy0 + 0.1, z0 + 0.025), 2)
        G.add_box(bm, (fx0 - 0.04, fy0 + 0.08, z1 - 0.025), (fx0, fy0 + 0.1, z1), 2)
    out["fridge"] = G.mesh_obj(name + "Fridge", bm, [M["enamel"], M["rubber"], M["chrome"]], coll)
    items.append(out["fridge"])
    # sofa backed into the bay, coffee table, the plant, side table with a photo, an armchair
    out["sofa"] = G.model("sofa_02", coll, SOFA_AT, 180.0)
    G.model("modern_coffee_table_01", coll, TABLE_AT, 90.0)
    out["plant"] = G.model("potted_plant_02", coll, PLANT_AT, 30.0)
    G.model("side_table_01", coll, SIDE_TABLE_AT, 0.0)
    G.model("standing_picture_frame_01", coll, SIDE_TABLE_AT + V(0.05, 0.02, 0.55), -70.0)
    G.model("modern_arm_chair_01", coll, V(1.25, -2.75, FLH), 125.0)
    # the ceiling lamp; a warm room light
    pivot = _root(name + "LampPivot", coll); pivot.location = LAMP_AT
    out["lamp"] = G.model("modern_ceiling_lamp_01", coll, V(0, 0, -1.17), 0.0)
    out["lamp"].parent = pivot
    out["lamp_pivot"] = pivot
    ld = bpy.data.lights.new(name + "RoomLight", "AREA"); ld.energy = 120.0; ld.size = 3.0; ld.color = (1.0, 0.88, 0.74)
    lo = bpy.data.objects.new(name + "RoomLight", ld); S.link(lo, coll); lo.location = (-0.6, -2.6, CEIL - 0.05)
    out["light"] = lo
    pl = bpy.data.lights.new(name + "LampLight", "POINT"); pl.energy = 25.0; pl.shadow_soft_size = 0.1; pl.color = (1.0, 0.82, 0.6)
    po = bpy.data.objects.new(name + "LampLight", pl); S.link(po, coll); po.parent = pivot; po.location = V(0, 0, -0.95)
    out["lamp_light"] = po
    out["items"] = items
    return out


# ============================================================================= foundation (stays on the lot)
def foundation(M, coll, name, c, yaw):
    """Stem walls under the walls, on the lot; built in world space at the house's spot."""
    bx = []
    t = 0.24
    for (a, b) in (((-W2, -D2, -0.4), (W2, -D2 + t, FB)), ((-W2, D2 - t, -0.4), (W2, D2, FB)),
                   ((-W2, -D2 + t, -0.4), (-W2 + t, D2 - t, FB)), ((W2 - t, -D2 + t, -0.4), (W2, D2 - t, FB))):
        bx.append((a, b, 0))
    o = G.boxes(name + "Stem", bx, [M["concrete"]], coll)
    o.location = c; o.rotation_euler = (0, 0, math.radians(yaw))
    return [o]                  # (the bay cantilevers out over the front yard)


def no_normal_map(m, name):
    """A copy of a material without its normal map (on UV-less boxes the tangent space can shade black)."""
    m = m.copy(); m.name = name
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == "NORMAL_MAP":
            nt.nodes.remove(n)
    return m


def build(name, M_hill, c, yaw, siding_tint, door_col, pictures, coll=None):
    """Build a house at world position c (lot height) turned by yaw. Returns its parts and its root."""
    coll = coll or S.collection(name)
    M = materials(siding_tint, door_col)
    M["concrete"] = no_normal_map(M_hill["concrete"], name + "StemConcrete")
    root = _root(name, coll)
    parts = shell(M, coll, name)
    inside = interior(M, coll, name, pictures)
    for o in list(coll.objects):
        if o is not root and o.parent is None:
            o.parent = root
    root.location = c
    root.rotation_euler = (0, 0, math.radians(yaw))
    found = foundation(M, S.collection("Hill"), name, c, yaw)
    return {"root": root, "parts": parts, "inside": inside, "M": M, "found": found, "coll": coll, "rest": c.copy(), "yaw": yaw}
