"""The kitchen, behind the back wall's kitchen window: wood floor, plaster walls, sage cabinets with a
marble top and a steel sink under the window, a fridge, an island with two stools, a TV on the counter
(the news), and the chest freezer against the east wall with a lid on a hinge.

Kitchen space: x KIT[0]..KIT[2], y KIT[1]..KIT[3] (the back wall's inner face), floor FL.
"""
import math, os
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import geo as G
from geo import V
import backyard as BY

FL, CEIL = BY.FL, BY.CEIL
KX0, KY0, KX1, KY1 = BY.KIT
CT = FL + 0.92                       # counter top
BASE_D = 0.62                        # base cabinet depth (from the back wall)
SINK = (2.32, 3.08)                  # sink x range (under the window)
FRIDGE = (4.8, -1.78, KX1, -0.86)    # x0, y0, x1, y1
FRIDGE_H = 1.86
FREEZER = (4.76, -3.98, KX1 - 0.03, -2.72)    # chest freezer footprint
FREEZER_H = 0.86
ISLAND = (1.7, -3.05, 3.9, -2.15)
ISLAND_OV = 0.3                      # the top overhangs on the -Y side, for the stools
STOOLS = (V(2.25, -3.62, FL), V(3.35, -3.62, FL))
TV_AT = V(0.98, -0.46, CT)           # the TV's stand on the counter (back-left corner)
TV_W, TV_H = 0.86, 0.5


def materials(M):
    M["kfloor"] = S.pbr("KitchenFloor", "wood_floor", 1.6, (0.95, 0.85, 0.75))
    M["kwall"] = S.pbr("KitchenWall", "painted_plaster_wall", 1.6, (0.98, 0.95, 0.88))
    M["ktile"] = S.pbr("Backsplash", "square_tiled_wall", 0.7, (1.05, 1.05, 1.02))
    M["marble"] = S.pbr("Marble", "marble_01", 1.2, (1.0, 1.0, 1.0), 0.6)
    M["cab"] = G.paint("Cabinets", (0.33, 0.43, 0.37), 0.45, 0.08)
    M["cab_in"] = S.flat("CabinetGap", (0.05, 0.06, 0.055), 0.6)
    M["handle"] = S.flat("Handles", (0.7, 0.7, 0.72), 0.25, 1.0)
    M["sink"] = S.flat("SinkSteel", (0.62, 0.63, 0.64), 0.22, 1.0)
    M["enamel"] = S.flat("ApplianceWhite", (0.86, 0.87, 0.88), 0.22, 0.0, 0.5)
    M["liner"] = S.flat("FreezerLiner", (0.9, 0.92, 0.95), 0.35)
    M["rubber"] = S.flat("Gasket", (0.12, 0.12, 0.13), 0.7)
    M["tvblack"] = S.flat("TVBlack", (0.015, 0.015, 0.018), 0.3, 0.2)
    M["lamp"] = G.emit_mat("PendantGlow", (1.0, 0.82, 0.6), 18.0, (1, 1, 1))
    M["shade"] = S.flat("PendantShade", (0.04, 0.045, 0.05), 0.35, 0.6)
    M["ceil_glow"] = G.emit_mat("CeilingGlow", (1.0, 0.9, 0.78), 8.0, (1, 1, 1))
    return M


def room(M, coll):
    """Floor, ceiling, the three inner walls (doorway to the hall in the south one) and the back wall's
    inner lining round the window."""
    bx = [((KX0, KY0, FL - 0.1), (KX1, KY1, FL), 0),                        # floor
          ((KX0, KY0, CEIL), (KX1, KY1, CEIL + 0.15), 1)]                    # ceiling
    bx += [((KX0 - 0.12, KY0 - 0.12, FL), (KX0, KY1, CEIL), 1), ((KX1, KY0 - 0.12, FL), (KX1 + 0.12, KY1, CEIL), 1)]
    for (a, z0, b, z1) in G.rect_minus((KX0, FL, KX1, CEIL), [(0.75, FL, 1.7, FL + 2.1)]):
        bx.append(((a, KY0 - 0.12, z0), (b, KY0, z1), 1))
    wx0, wz0, wx1, wz1 = BY.KWIN
    for (a, z0, b, z1) in G.rect_minus((KX0, FL, KX1, CEIL), [(wx0, wz0, wx1, wz1)]):
        bx.append(((a, KY1 - 0.005, z0), (b, KY1, z1), 1))
    # baseboards
    bx += [((KX0, KY0, FL), (KX0 + 0.015, KY1, FL + 0.1), 2), ((KX1 - 0.015, KY0, FL), (KX1, KY1, FL + 0.1), 2),
           ((KX0, KY0, FL), (0.75, KY0 + 0.015, FL + 0.1), 2), ((1.7, KY0, FL), (KX1, KY0 + 0.015, FL + 0.1), 2)]
    # the window's inner sill and reveal trim
    bx += [((wx0 - 0.06, KY1 - 0.06, wz0 - 0.03), (wx1 + 0.06, KY1 + 0.2, wz0), 2),
           ((wx0 - 0.07, KY1 - 0.02, wz0), (wx0, KY1, wz1 + 0.07), 2), ((wx1, KY1 - 0.02, wz0), (wx1 + 0.07, KY1, wz1 + 0.07), 2),
           ((wx0 - 0.07, KY1 - 0.02, wz1), (wx1 + 0.07, KY1, wz1 + 0.07), 2)]
    G.boxes("KitchenRoom", bx, [M["kfloor"], M["kwall"], M["trim"]], coll)
    # the hall beyond the doorway: dim
    S.box("Hall", (0.4, KY0 - 2.5, FL - 0.1), (2.2, KY0 - 0.12, FL), M["kfloor"], coll)
    S.box("HallWall", (0.4, KY0 - 2.6, FL), (2.2, KY0 - 2.5, CEIL), M["kwall"], coll)


def cabinets(M, coll):
    out = {}
    y_in = KY1 - BASE_D
    # base run along the back wall (a kick space at the bottom, doors with gaps)
    bx = [((KX0, y_in + 0.06, FL), (KX1 - 0.0, KY1, FL + 0.1), 1),
          ((KX0, y_in, FL + 0.1), (KX1, KY1, CT - 0.04), 0)]
    n_doors = 8
    for k in range(n_doors):
        a = KX0 + (KX1 - KX0) * k / n_doors + 0.004; b = KX0 + (KX1 - KX0) * (k + 1) / n_doors - 0.004
        bx.append(((a, y_in - 0.02, FL + 0.12), (b, y_in, CT - 0.2), 0))                 # door
        bx.append(((a, y_in - 0.02, CT - 0.18), (b, y_in, CT - 0.06), 0))                # drawer front
        hx = (a + b) / 2
        bx.append(((hx - 0.08, y_in - 0.045, CT - 0.13), (hx + 0.08, y_in - 0.025, CT - 0.11), 2))
        bx.append(((b - 0.06 if k % 2 == 0 else a + 0.045, y_in - 0.045, CT - 0.45), (b - 0.045 if k % 2 == 0 else a + 0.06, y_in - 0.025, CT - 0.3), 2))
    # counter top round the sink
    sx0, sx1 = SINK
    for (a, b_, c, d) in G.rect_minus((KX0, y_in - 0.03, KX1, KY1), [(sx0, y_in + 0.08, sx1, KY1 - 0.1)]):
        bx.append(((a, b_, CT - 0.04), (c, d, CT), 3))
    # the sink basin (steel walls and bottom)
    sb = CT - 0.22
    bx += [((sx0, y_in + 0.08, sb), (sx1, KY1 - 0.1, sb + 0.01), 4),
           ((sx0, y_in + 0.08, sb), (sx0 + 0.01, KY1 - 0.1, CT), 4), ((sx1 - 0.01, y_in + 0.08, sb), (sx1, KY1 - 0.1, CT), 4),
           ((sx0, y_in + 0.08, sb), (sx1, y_in + 0.09, CT), 4), ((sx0, KY1 - 0.11, sb), (sx1, KY1 - 0.1, CT), 4)]
    # backsplash
    wx0, wz0, wx1, wz1 = BY.KWIN
    for (a, z0, b, z1) in G.rect_minus((KX0, CT, KX1, FL + 1.45), [(wx0 - 0.07, wz0 - 0.03, wx1 + 0.07, FL + 1.45)]):
        bx.append(((a, KY1 - 0.012, z0), (b, KY1, z1), 5))
    # upper cabinets either side of the window
    for (a, b) in ((KX0, 1.85), (3.55, 4.75)):
        bx.append(((a, KY1 - 0.36, FL + 1.48), (b, KY1, FL + 2.3), 0))
        m = (a + b) / 2
        for (p, q) in ((a + 0.004, m - 0.004), (m + 0.004, b - 0.004)):
            bx.append(((p, KY1 - 0.375, FL + 1.5), (q, KY1 - 0.36, FL + 2.28), 0))
        bx.append(((m - 0.05, KY1 - 0.395, FL + 1.55), (m - 0.035, KY1 - 0.375, FL + 1.72), 2))
        bx.append(((m + 0.035, KY1 - 0.395, FL + 1.55), (m + 0.05, KY1 - 0.375, FL + 1.72), 2))
    out["base"] = G.boxes("Cabinets", bx, [M["cab"], M["cab_in"], M["handle"], M["marble"], M["sink"], M["ktile"]], coll)
    # the faucet: a gooseneck
    bm = bmesh.new()
    fx, fy = (sx0 + sx1) / 2, KY1 - 0.06
    G.add_cyl(bm, (fx, fy, CT), (fx, fy, CT + 0.3), 0.016, seg=12)
    pts = [V(fx, fy - 0.11 + 0.11 * math.cos(math.pi * k / 8), CT + 0.3 + 0.1 * math.sin(math.pi * k / 8)) for k in range(9)]
    for p, q in zip(pts, pts[1:]):
        G.add_cyl(bm, p, q, 0.014, seg=10)
    G.add_cyl(bm, pts[-1], pts[-1] + V(0, 0, -0.06), 0.014, seg=10)
    G.add_cyl(bm, (fx + 0.07, fy, CT), (fx + 0.07, fy, CT + 0.07), 0.01, seg=8)
    G.mesh_obj("Faucet", bm, [M["handle"]], coll, smooth=True)
    out["faucet_tip"] = pts[-1] + V(0, 0, -0.06)
    # the island (overhang on the -Y side)
    x0, y0, x1, y1 = ISLAND
    bx = [((x0 + 0.05, y0 + 0.05, FL), (x1 - 0.05, y1 - 0.05, FL + 0.1), 1), ((x0, y0, FL + 0.1), (x1, y1, CT - 0.04), 0),
          ((x0 - 0.03, y0 - ISLAND_OV, CT - 0.04), (x1 + 0.03, y1 + 0.03, CT), 3)]
    for k in range(4):
        a = x0 + (x1 - x0) * k / 4 + 0.004; b = x0 + (x1 - x0) * (k + 1) / 4 - 0.004
        bx.append(((a, y1, FL + 0.12), (b, y1 + 0.02, CT - 0.06), 0))
        bx.append((((a + b) / 2 - 0.08, y1 + 0.025, CT - 0.13), ((a + b) / 2 + 0.08, y1 + 0.045, CT - 0.11), 2))
    G.boxes("Island", bx, [M["cab"], M["cab_in"], M["handle"], M["marble"]], coll)
    for i, p in enumerate(STOOLS):
        G.model("bar_chair_round_01", coll, p, 0, 1.0)
    return out


def fridge(M, coll):
    x0, y0, x1, y1 = FRIDGE
    bm = bmesh.new()
    G.add_box(bm, (x0, y0, FL), (x1, y1, FL + FRIDGE_H), 0, bevel=0.02)
    G.add_box(bm, (x0 - 0.008, y0 + 0.01, FL + 1.2), (x0, y1 - 0.01, FL + 1.21), 1)     # the door split
    for z0, z1 in ((FL + 0.55, FL + 1.1), (FL + 1.3, FL + 1.75)):
        G.add_box(bm, (x0 - 0.06, y1 - 0.1, z0), (x0 - 0.035, y1 - 0.08, z1), 2)
        G.add_box(bm, (x0 - 0.04, y1 - 0.1, z0), (x0, y1 - 0.08, z0 + 0.025), 2)
        G.add_box(bm, (x0 - 0.04, y1 - 0.1, z1 - 0.025), (x0, y1 - 0.08, z1), 2)
    G.mesh_obj("Fridge", bm, [M["enamel"], M["rubber"], M["handle"]], coll)


def chest_freezer(M, coll):
    """The chest freezer: an insulated white tub (liner inside, frosty), a lid on a hinge at the wall side
    (opens up towards the wall), a lamp in the lid's underside, a few boxes of frozen food."""
    x0, y0, x1, y1 = FREEZER
    H = FREEZER_H
    w = 0.07                                     # wall thickness
    bx = [((x0, y0, FL + 0.03), (x1, y1, FL + 0.1), 0),                  # bottom
          ((x0, y0, FL + 0.03), (x0 + w, y1, FL + H), 0), ((x1 - w, y0, FL + 0.03), (x1, y1, FL + H), 0),
          ((x0, y0, FL + 0.03), (x1, y0 + w, FL + H), 0), ((x0, y1 - w, FL + 0.03), (x1, y1, FL + H), 0),
          # liner faces
          ((x0 + w, y0 + w, FL + 0.1), (x1 - w, y1 - w, FL + 0.16), 1),
          ((x0 + w, y0 + w, FL + 0.16), (x0 + w + 0.005, y1 - w, FL + H - 0.01), 1),
          ((x1 - w - 0.005, y0 + w, FL + 0.16), (x1 - w, y1 - w, FL + H - 0.01), 1),
          ((x0 + w, y0 + w, FL + 0.16), (x1 - w, y0 + w + 0.005, FL + H - 0.01), 1),
          ((x0 + w, y1 - w - 0.005, FL + 0.16), (x1 - w, y1 - w, FL + H - 0.01), 1),
          # feet, the control knob, a grille at the bottom of the front
          ((x0 + 0.04, y0 + 0.04, FL), (x0 + 0.1, y0 + 0.1, FL + 0.03), 2), ((x1 - 0.1, y0 + 0.04, FL), (x1 - 0.04, y0 + 0.1, FL + 0.03), 2),
          ((x0 + 0.04, y1 - 0.1, FL), (x0 + 0.1, y1 - 0.04, FL + 0.03), 2), ((x1 - 0.1, y1 - 0.1, FL), (x1 - 0.04, y1 - 0.04, FL + 0.03), 2),
          ((x0 - 0.01, y0 + 0.2, FL + 0.08), (x0, y0 + 0.5, FL + 0.18), 2)]
    body = G.boxes("FreezerBody", bx, [M["enamel"], M["liner"], M["rubber"]], coll)
    # the lid: hinge along the top of the wall-side (x1) edge; lid in hinge space extends to -X
    hinge = bpy.data.objects.new("FreezerHinge", None); S.link(hinge, coll)
    hinge.location = (x1, (y0 + y1) / 2, FL + H)
    L, Wd = x1 - x0, y1 - y0
    bm = bmesh.new()
    G.add_box(bm, (-L - 0.01, -Wd / 2 - 0.01, 0.0), (0.0, Wd / 2 + 0.01, 0.075), 0, bevel=0.012)
    G.add_box(bm, (-L + w, -Wd / 2 + w, -0.012), (-w, Wd / 2 - w, 0.0), 1)               # the liner panel
    G.add_box(bm, (-L + 0.01, -Wd / 2 + 0.02, -0.02), (-L + w - 0.01, Wd / 2 - 0.02, 0.0), 2)   # gasket
    G.add_box(bm, (-L - 0.04, -0.12, 0.01), (-L - 0.01, 0.12, 0.05), 2)                  # handle recess
    lid = G.mesh_obj("FreezerLid", bm, [M["enamel"], M["liner"], M["rubber"]], coll)
    lid.parent = hinge
    lamp_m = G.emit_mat("FreezerLamp", (0.85, 0.93, 1.0), 6.0)
    lamp = S.box("FreezerLampLens", (-0.3, -0.08, -0.018), (-0.18, 0.08, -0.012), lamp_m, coll); lamp.parent = hinge
    ld = bpy.data.lights.new("FreezerLight", "POINT"); ld.energy = 0.0; ld.shadow_soft_size = 0.05; ld.color = (0.82, 0.92, 1.0)
    lo = bpy.data.objects.new("FreezerLight", ld); S.link(lo, coll); lo.parent = hinge; lo.location = (-0.24, 0.0, -0.06)
    # frozen food along the back (wall side) and one end
    food = [((x1 - 0.32, y0 + 0.12, FL + 0.16), (x1 - 0.1, y0 + 0.4, FL + 0.32), (0.75, 0.15, 0.1)),
            ((x1 - 0.32, y0 + 0.44, FL + 0.16), (x1 - 0.1, y0 + 0.66, FL + 0.27), (0.15, 0.45, 0.2)),
            ((x1 - 0.3, y0 + 0.13, FL + 0.32), (x1 - 0.12, y0 + 0.36, FL + 0.4), (0.95, 0.85, 0.3)),
            ((x0 + 0.1, y1 - 0.34, FL + 0.16), (x0 + 0.34, y1 - 0.1, FL + 0.36), (0.2, 0.3, 0.65))]
    bm = bmesh.new()
    mats = []
    for i, (a, b, col) in enumerate(food):
        G.add_box(bm, a, b, i, bevel=0.008)
        mats.append(G.paint("FrozenFood%d" % i, col, 0.5, 0.25))
    G.mesh_obj("FrozenFood", bm, mats, coll)
    inside = V((x0 + x1) / 2 - 0.05, (y0 + y1) / 2, FL + 0.16)
    return {"body": body, "hinge": hinge, "lid": lid, "light": lo, "lamp_mat": lamp_m, "inside": inside}


def tv(M, coll):
    """A flat TV on a foot on the counter, turned towards the island."""
    root = bpy.data.objects.new("TV", None); S.link(root, coll)
    root.location = TV_AT
    look = V(2.8, -3.4, 0) - V(TV_AT.x, TV_AT.y, 0)
    root.rotation_euler = (0, 0, math.atan2(-look.x, look.y) + math.pi)     # screen (+local -Y) towards the island
    bm = bmesh.new()
    G.add_box(bm, (-0.14, -0.08, 0.0), (0.14, 0.06, 0.012), 0, bevel=0.004)
    G.add_box(bm, (-0.025, 0.0, 0.0), (0.025, 0.03, 0.1), 0)
    zc = 0.1 + TV_H / 2 + 0.02
    G.add_box(bm, (-TV_W / 2 - 0.012, -0.012, zc - TV_H / 2 - 0.012), (TV_W / 2 + 0.012, 0.025, zc + TV_H / 2 + 0.012), 0, bevel=0.004)
    body = G.mesh_obj("TVBody", bm, [M["tvblack"]], coll); body.parent = root
    return {"root": root, "screen_c": V(0, -0.0125, zc), "w": TV_W, "h": TV_H}


def lighting(M, coll):
    out = {}
    lights = []
    for i, x in enumerate((2.3, 3.3)):
        bm = bmesh.new()
        z = CEIL - 0.72
        y = (ISLAND[1] + ISLAND[3]) / 2
        G.add_cyl(bm, (x, y, CEIL), (x, y, z + 0.18), 0.004, seg=6, mi=0)
        G.add_cyl(bm, (x, y, z + 0.18), (x, y, z), 0.05, 0.16, seg=24, mi=0, caps=False)
        G.add_sphere(bm, (x, y, z + 0.04), 0.045, mi=1, seg=12, rings=6)
        o = G.mesh_obj("Pendant%d" % i, bm, [M["shade"], M["lamp"]], coll)
        o.modifiers.new("t", "SOLIDIFY").thickness = 0.004
        ld = bpy.data.lights.new("PendantLight%d" % i, "POINT"); ld.energy = 45.0; ld.shadow_soft_size = 0.06; ld.color = (1.0, 0.82, 0.6)
        lo = bpy.data.objects.new("PendantLight%d" % i, ld); S.link(lo, coll); lo.location = (x, y, z - 0.02)
        lights.append(lo)
    # a soft area light in the ceiling for fill
    ld = bpy.data.lights.new("KitchenFill", "AREA"); ld.energy = 90.0; ld.size = 2.4; ld.color = (1.0, 0.9, 0.8)
    lo = bpy.data.objects.new("KitchenFill", ld); S.link(lo, coll); lo.location = (2.9, -2.4, CEIL - 0.05)
    lights.append(lo)
    for (x, y) in ((1.2, -1.2), (4.3, -1.2), (1.2, -3.9), (4.3, -3.9)):
        S.box("CanLight", (x - 0.07, y - 0.07, CEIL - 0.004), (x + 0.07, y + 0.07, CEIL), M["ceil_glow"], coll)
    out["lights"] = lights
    return out


def dressing(M, coll):
    G.model("vintage_electric_kettle", coll, (4.1, KY1 - 0.32, CT), 200, 1.0)
    G.model("wooden_cutting_board", coll, (3.65, KY1 - 0.18, CT), 10, 1.0)
    G.model("potted_plant_01", coll, (BY.KWIN[0] + 0.25, KY1 + 0.08, BY.KWIN[1]), 0, 0.55)


def build_all(M):
    coll = S.collection("Kitchen")
    materials(M)
    out = {}
    room(M, coll)
    out["cab"] = cabinets(M, coll)
    fridge(M, coll)
    out["freezer"] = chest_freezer(M, coll)
    out["tv"] = tv(M, coll)
    out["light"] = lighting(M, coll)
    dressing(M, coll)
    return out
