"""The set: the back of a two-storey suburban house in December (its kitchen is real: kitchen.py), the
backyard with a deck, a winter lawn, a board fence strung with holiday lights, an alley behind it, the
neighbours' houses and bare trees.

World (metres): ground z = 0, the house's back wall (outer face) at y = 0 facing +Y, the yard north of it.
  dig spot   HOLE (x0, y0, x1, y1), dug HOLE_D deep in "dig"
  slab       SLAB, poured over the hole in "pour"; the shed stands on it (SHED); its middle (BREAK) is the
             part the jackhammer takes out, over a pit PIT_D deep
  fence      x = +-FX, y = FENCE_Y at the back; the alley beyond, the mixer truck parks there
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import geo as G
from geo import V
import plants as PL
import yard as YD           # (tomato's) glass, leaf material, leaf instancer

A = os.path.join(os.environ["QS_SCRATCH"], "assets")

FL = 0.5                                   # ground-floor level inside the house
HX0, HX1, HY0 = -8.0, 8.0, -9.0            # house footprint (back wall outer face at y = 0)
WT = 0.2                                   # outer wall thickness
EAVE, RIDGE = 6.1, 8.4
KIT = (0.3, -4.8, 5.5, -WT)                # kitchen inside: x0, y0, x1, y1
CEIL = FL + 2.6
KWIN = (2.0, FL + 1.0, 3.4, FL + 2.15)     # the kitchen window (x0, z0, x1, z1) in the back wall
DOOR = (-2.8, FL, -1.9, FL + 2.1)          # the back door onto the deck
DECK = (-5.4, 0.0, 0.2, 2.4, 0.42)         # x0, y0, x1, y1, top
FX, FENCE_Y, FENCE_H = 10.0, 16.0, 1.85
SLAB = (1.8, 11.6, 4.2, 14.0)
SLAB_T = 0.12                              # slab top above the lawn
SLAB_C = V((SLAB[0] + SLAB[2]) / 2, (SLAB[1] + SLAB[3]) / 2, 0.0)
HOLE = (SLAB_C.x - 0.4, SLAB_C.y - 0.4, SLAB_C.x + 0.4, SLAB_C.y + 0.4)
HOLE_D = 0.38
SHED = (2.0, 11.8, 4.0, 13.8)              # footprint on the slab
SHED_H, SHED_RIDGE = 2.05, 2.62
SHED_DOOR = (2.55, 3.45, 1.85)             # x0, x1, height (in the -Y wall)
BREAK = (SLAB_C.x - 0.62, SLAB_C.y - 0.62, SLAB_C.x + 0.62, SLAB_C.y + 0.62)
PIT_D = 1.05
TRUCK_AT = V(SLAB_C.x, FENCE_Y + 3.6, 0.0)
CHAIR = V(0.55, 9.4, 0.0)


# ============================================================================= materials
def lawn_material():
    """December lawn: dormant straw-coloured grass with tired green coming through in patches."""
    m, nt, b = S._new_mat("WinterLawn")
    dw = os.path.join(A, "tex", "withered_grass"); dg = os.path.join(A, "tex", "leafy_grass")
    mp, tc = S._mapping(nt, 1.6)
    w = S._tex(nt, os.path.join(dw, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], w.inputs[0])
    g = S._tex(nt, os.path.join(dg, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], g.inputs[0])
    patch = S._noise(nt, tc.outputs["Object"], 0.28, 4.0, 0.6)
    k = S._math(nt, "ADD", S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", patch, 0.4), 2.2), 0.35, clamp=True)
    col = S._mix(nt, k, S._mix(nt, 1.0, w.outputs["Color"], (0.62, 0.62, 0.4), blend="MULTIPLY"),
                 S._mix(nt, 1.0, g.outputs["Color"], (0.55, 0.62, 0.36), blend="MULTIPLY"))
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    n = S._tex(nt, os.path.join(dw, "nor.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.2
    nt.links.new(n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def clear_glass(name="ClearGlass"):
    """Window glass you can see through: a faint fresnel reflection, light passes."""
    m, nt, b = S._new_mat(name)
    b.inputs["Base Color"].default_value = (0.9, 0.95, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.02
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.12
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(S._math(nt, "ADD", S._math(nt, "MULTIPLY", fr.outputs["Fresnel"], 0.35), 0.015), mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def bulb_material(name, col, strength):
    return G.emit_mat(name, col, strength, tuple(min(1.0, c * 1.2) for c in col))


def materials():
    M = {}
    M["lawn"] = lawn_material()
    M["soil"] = S.pbr("Soil", "brown_mud_dry", 1.2, (0.78, 0.66, 0.55))
    M["pitwall"] = S.pbr("PitWall", "excavated_soil_wall", 1.6, (0.82, 0.7, 0.58))
    M["gravel"] = S.pbr("Gravel", "gravel_road", 3.0, (0.95, 0.95, 0.95))
    M["found"] = S.pbr("Foundation", "rough_concrete", 1.2, (0.72, 0.71, 0.68))
    M["hacked"] = S.pbr("HackedConcrete", "hacked_concrete", 0.9, (0.9, 0.89, 0.86))
    M["siding"] = S.pbr("Siding", "exterior_wall_cladding", 2.4, (1.18, 1.3, 1.42))
    M["roof"] = S.pbr("Roof", "grey_roof_tiles", 2.4, (0.42, 0.4, 0.4))
    M["trim"] = G.paint("Trim", (0.88, 0.88, 0.86), 0.4, 0.12)
    M["door"] = G.paint("BackDoor", (0.08, 0.17, 0.26), 0.35, 0.12)
    M["glass"] = YD.glass_material()
    M["clear"] = clear_glass()
    M["curtain"] = G.paint("Curtain", (0.55, 0.5, 0.42), 0.85, 0.15)
    M["dark"] = S.flat("Dark", (0.015, 0.015, 0.016), 0.6)
    M["deck"] = S.pbr("Deck", "wood_floor_deck", 1.6, (0.85, 0.72, 0.6))
    M["fence"] = S.pbr("Fence", "wood_planks_grey", 1.5, (1.05, 0.95, 0.85))
    M["post"] = S.pbr("Post", "fine_grained_wood", 0.6, (0.75, 0.62, 0.5))
    M["shed"] = S.pbr("ShedPlanks", "weathered_plank_siding", 2.0, (1.0, 0.95, 0.88))
    M["shed_in"] = S.pbr("ShedInside", "white_planks_clean", 1.4, (0.95, 0.9, 0.82))
    M["shed_door"] = G.paint("ShedDoor", (0.13, 0.27, 0.19), 0.45, 0.2)
    M["shingle"] = S.pbr("ShedShingles", "grey_roof_tiles", 1.2, (0.32, 0.3, 0.3))
    M["form"] = S.pbr("FormBoards", "fine_grained_wood", 0.5, (1.5, 1.25, 0.95))
    M["steel"] = S.flat("Steel", (0.55, 0.56, 0.58), 0.35, 1.0)
    M["brass"] = S.flat("Brass", (0.75, 0.55, 0.22), 0.3, 1.0)
    M["wire"] = S.flat("Wire", (0.02, 0.025, 0.02), 0.5)
    M["nb1"] = S.pbr("NbSiding1", "exterior_wall_cladding", 2.4, (1.45, 1.32, 1.05))
    M["nb2"] = S.pbr("NbSiding2", "exterior_wall_cladding", 2.4, (1.1, 1.18, 1.12))
    M["bark"] = S.pbr("Bark", "rough_concrete", 0.8, (0.13, 0.105, 0.09))
    M["bulbs"] = [bulb_material("BulbRed", (1.0, 0.08, 0.05), 9.0), bulb_material("BulbGreen", (0.1, 1.0, 0.2), 7.0),
                  bulb_material("BulbBlue", (0.15, 0.3, 1.0), 9.0), bulb_material("BulbWarm", (1.0, 0.7, 0.35), 8.0),
                  bulb_material("BulbYellow", (1.0, 0.85, 0.1), 7.0)]
    return M


def _root(name, coll, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); S.link(o, coll)
    o.location = loc
    return o


def plane(name, rect, z, mat, coll):
    x0, y0, x1, y1 = rect
    o = G.mesh_from(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], [mat], coll=coll)
    return o


# ============================================================================= ground
def ground(M, coll):
    """The lawn (with the slab's patch and the dig spot as separate pieces), the dug hole, the pit under the
    shed, the alley and the land round about."""
    out = {}
    yard = (-FX, 0.0, FX, FENCE_Y)
    for i, r in enumerate(G.rect_minus(yard, [SLAB])):
        plane("Lawn%d" % i, r, 0.0, M["lawn"], coll)
    # the slab's patch of lawn (gone once the forms are set) and, inside it, the dig spot
    out["slab_lawn"] = [plane("SlabLawn%d" % i, r, 0.0, M["lawn"], coll) for i, r in enumerate(G.rect_minus(SLAB, [HOLE]))]
    out["hole_lid"] = plane("HoleLid", HOLE, 0.0, M["lawn"], coll)
    # the soil under the slab's patch, round the hole (seen while the forms wait for the concrete)
    out["slab_soil"] = [plane("SlabSoil%d" % i, r, -0.02, M["soil"], coll) for i, r in enumerate(G.rect_minus(SLAB, [HOLE]))]
    # the hole: walls, and a floor raised and lowered by the dig
    x0, y0, x1, y1 = HOLE
    d = HOLE_D
    bx = [((x0, y0 - 0.05, -d - 0.05), (x1, y0, -0.012), 0), ((x0, y1, -d - 0.05), (x1, y1 + 0.05, -0.012), 0),
          ((x0 - 0.05, y0, -d - 0.05), (x0, y1, -0.012), 0), ((x1, y0, -d - 0.05), (x1 + 0.05, y1, -0.012), 0)]
    out["hole_walls"] = G.boxes("HoleWalls", bx, [M["pitwall"]], coll)
    out["hole_floor"] = plane("HoleFloor", HOLE, 0.0, M["soil"], coll)
    # the pit under the shed (from the jackhammer on): walls to PIT_D, a floor that sinks over three days
    x0, y0, x1, y1 = BREAK
    d = PIT_D
    bx = [((x0, y0 - 0.06, -d - 0.05), (x1, y0, -0.03), 0), ((x0, y1, -d - 0.05), (x1, y1 + 0.06, -0.03), 0),
          ((x0 - 0.06, y0, -d - 0.05), (x0, y1, -0.03), 0), ((x1, y0, -d - 0.05), (x1 + 0.06, y1, -0.03), 0)]
    out["pit_walls"] = G.boxes("PitWalls", bx, [M["pitwall"]], coll)
    out["pit_floor"] = plane("PitFloor", BREAK, -0.04, M["soil"], coll)
    # the alley behind the fence, and the ground beyond
    plane("Alley", (-60, FENCE_Y + 0.05, 60, FENCE_Y + 7.0), -0.01, M["gravel"], coll)
    for r in G.rect_minus((-90, -60, 90, 90), [(-FX, 0.0, FX, FENCE_Y), (-60, FENCE_Y + 0.05, 60, FENCE_Y + 7.0), (HX0, HY0, HX1, 0.0)]):
        plane("Land", r, -0.005, M["lawn"], coll)
    return out


# ============================================================================= the house
def house(M, coll):
    """Two storeys of siding, a gable roof, the kitchen window and back door in the back wall, the other
    windows backed by curtains, gutters, a deck with steps."""
    out = {}
    y1 = 0.0
    # back wall with its openings (outer face siding, inner face is the kitchen's: kitchen.py covers it)
    holes = [KWIN, DOOR, (-6.4, FL + 0.95, -4.9, FL + 2.2), (-5.9, FL + 3.75, -4.7, FL + 5.0), (-2.6, FL + 3.75, -1.4, FL + 5.0),
             (1.6, FL + 3.75, 2.8, FL + 5.0), (4.8, FL + 3.75, 6.0, FL + 5.0)]
    bx = G.wall("x", y1, WT, HX0, HX1, FL - 0.05, EAVE, holes, 0, 1, 2)
    G.boxes("BackWall", bx, [M["siding"], M["dark"], M["trim"]], coll, face_mat=G.wall_face_mat)
    # the other three walls (solid; the camera never goes round)
    S.box("SideWalls", (HX0, HY0, FL - 0.05), (HX0 + WT, y1 - WT, EAVE), M["siding"], coll)
    S.box("SideWallsE", (HX1 - WT, HY0, FL - 0.05), (HX1, y1 - WT, EAVE), M["siding"], coll)
    S.box("FrontWall", (HX0, HY0, FL - 0.05), (HX1, HY0 + WT, EAVE), M["siding"], coll)
    S.box("Foundation", (HX0 - 0.03, HY0 - 0.03, -0.05), (HX1 + 0.03, y1 + 0.03, FL - 0.05), M["found"], coll)
    S.box("UpperFloor", (HX0, HY0, FL + 2.75), (HX1, y1 - WT, FL + 2.95), M["dark"], coll)
    # roof: ridge along X
    ov = 0.45
    yc = (HY0 + y1) / 2
    zf = EAVE - ov * (RIDGE - EAVE) / ((y1 - HY0) / 2)
    bm = bmesh.new()
    for sg in (1, -1):
        ya = y1 + ov if sg > 0 else HY0 - ov
        q = [(HX0 - ov, ya, zf), (HX1 + ov, ya, zf), (HX1 + ov, yc, RIDGE), (HX0 - ov, yc, RIDGE)]
        vs = [bm.verts.new(p) for p in q]
        bm.faces.new(vs if sg > 0 else vs[::-1])
    r = G.mesh_obj("Roof", bm, [M["roof"]], coll); r.modifiers.new("t", "SOLIDIFY").thickness = 0.14
    for xx in (HX0, HX1):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(p) for p in ((xx, HY0, EAVE), (xx, y1, EAVE), (xx, yc, RIDGE - 0.05))])
        G.mesh_obj("Gable", bm, [M["siding"]], coll)
    bx = [((HX0 - ov, y1 + ov - 0.04, zf - 0.22), (HX1 + ov, y1 + ov + 0.02, zf + 0.02), 0),
          ((HX0 - ov, y1 + ov, zf - 0.2), (HX1 + ov, y1 + ov + 0.12, zf - 0.08), 0),
          ((HX1 - 0.3, y1 + 0.02, 0.1), (HX1 - 0.22, y1 + 0.1, zf - 0.15), 0)]          # downspout
    G.boxes("Gutter", bx, [M["trim"]], coll)
    out["gutter_z"] = zf - 0.12
    out["gutter_y"] = y1 + ov + 0.1
    # window and door trim, glass; curtains behind the windows that are not the kitchen's
    bx = []
    for (a, zb, b, zt) in holes:
        if (a, zb, b, zt) == DOOR:
            continue
        bx += [((a - 0.1, y1, zb - 0.1), (b + 0.1, y1 + 0.06, zb), 0), ((a - 0.1, y1, zt), (b + 0.1, y1 + 0.06, zt + 0.12), 0),
               ((a - 0.1, y1, zb), (a, y1 + 0.06, zt), 0), ((b, y1, zb), (b + 0.1, y1 + 0.06, zt), 0),
               ((a - 0.14, y1, zb - 0.14), (b + 0.14, y1 + 0.12, zb - 0.1), 0),
               ((a, y1 - 0.12, (zb + zt) / 2 - 0.025), (b, y1 - 0.08, (zb + zt) / 2 + 0.025), 0),
               (((a + b) / 2 - 0.02, y1 - 0.12, zb), ((a + b) / 2 + 0.02, y1 - 0.08, zt), 0)]
        if (a, zb, b, zt) != KWIN:
            bx.append(((a, y1 - 0.11, zb), (b, y1 - 0.105, zt), 1))
            bx.append(((a + 0.05, y1 - 0.35, zb), (b - 0.05, y1 - 0.3, zt), 2))
    dx0, dz0, dx1, dz1 = DOOR
    bx += [((dx0 - 0.1, y1, dz0), (dx0, y1 + 0.07, dz1 + 0.1), 0), ((dx1, y1, dz0), (dx1 + 0.1, y1 + 0.07, dz1 + 0.1), 0),
           ((dx0 - 0.1, y1, dz1), (dx1 + 0.1, y1 + 0.07, dz1 + 0.1), 0),
           ((dx0, y1 - 0.1, dz0), (dx1, y1 - 0.05, dz1), 3),
           ((dx0 + 0.15, y1 - 0.052, dz0 + 1.05), (dx1 - 0.15, y1 - 0.045, dz1 - 0.2), 1)]
    G.boxes("HouseTrim", bx, [M["trim"], M["glass"], M["curtain"], M["door"]], coll)
    # the kitchen window's clear glass (in the frame plane, behind the sash bars)
    a, zb, b, zt = KWIN
    out["kwin_glass"] = G.mesh_from("KitchenGlass", [(a, y1 - 0.1, zb), (b, y1 - 0.1, zb), (b, y1 - 0.1, zt), (a, y1 - 0.1, zt)],
                                    [(0, 1, 2, 3)], [M["clear"]], coll=coll)
    # deck and steps
    x0, dy0, x1, dy1, top = DECK
    bx = [((x0, dy0, 0.0), (x1, dy1, top), 0)]
    for k in range(2):
        bx.append(((dx0 - 0.25, dy1 + 0.3 * k, 0.0), (dx1 + 0.25, dy1 + 0.3 * (k + 1), top - 0.14 * (k + 1)), 0))
    G.boxes("Deck", bx, [M["deck"]], coll)
    bx = [((x0, dy1 - 0.02, 0.0), (dx0 - 0.25, dy1 + 0.01, top - 0.02), 0), ((dx1 + 0.25, dy1 - 0.02, 0.0), (x1, dy1 + 0.01, top - 0.02), 0),
          ((x1 - 0.02, dy0, 0.0), (x1 + 0.01, dy1, top - 0.02), 0)]
    for xx in (x0 + 0.05, x1 - 0.1):
        bx.append(((xx, dy1 - 0.1, top), (xx + 0.08, dy1 - 0.02, top + 0.95), 1))
    bx.append(((x0, dy1 - 0.09, top + 0.9), (dx0 - 0.25, dy1 - 0.03, top + 0.95), 1))
    bx.append(((dx1 + 0.25, dy1 - 0.09, top + 0.9), (x1, dy1 - 0.03, top + 0.95), 1))
    G.boxes("DeckRail", bx, [M["trim"], M["post"]], coll)
    return out


# ============================================================================= fence, lights
def fence(M, coll):
    """A board fence round the yard: boards, rails and posts; the back run is the one the truck reaches over."""
    bx = []
    h = FENCE_H
    x = -FX
    while x < FX - 1e-3:
        bx.append(((x, FENCE_Y, 0.0), (min(FX, x + 0.135), FENCE_Y + 0.022, h), 0)); x += 0.14
    for xx, sg in ((-FX, 1), (FX, -1)):
        y = 0.0
        while y < FENCE_Y - 1e-3:
            bx.append(((xx - 0.022 * (sg < 0), y, 0.0), (xx + 0.022 * (sg > 0), min(FENCE_Y, y + 0.135), h), 0)); y += 0.14
    for z in (0.3, 1.5):
        bx.append(((-FX, FENCE_Y - 0.06, z), (FX, FENCE_Y, z + 0.09), 1))
        for xx in (-FX, FX):
            s_ = 1 if xx < 0 else -1
            bx.append(((xx + s_ * 0.022, 0.0, z), (xx + s_ * 0.07, FENCE_Y, z + 0.09), 1))
    n = int(2 * FX / 2.4)
    for k in range(n + 1):
        xx = -FX + 2 * FX * k / n
        bx.append(((xx - 0.045, FENCE_Y - 0.1, 0.0), (xx + 0.045, FENCE_Y - 0.01, h + 0.06), 1))
    for k in range(7):
        yy = FENCE_Y * k / 6
        for xx, s_ in ((-FX, 1), (FX, -1)):
            bx.append(((xx + s_ * 0.022, yy - 0.045, 0.0), (xx + s_ * 0.11, yy + 0.045, h + 0.06), 1))
    G.boxes("Fence", bx, [M["fence"], M["post"]], coll)


def string_lights(name, pts, M, coll, spacing=0.3, sag=0.12, r=0.028, seed=3):
    """Holiday bulbs on a wire through pts (sagging between them), colours in turn."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    k = 0
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b)
        L = (b - a).length
        n = max(1, int(L / spacing))
        for i in range(n):
            u = i / n
            p = a.lerp(b, u) - V(0, 0, sag * 4 * u * (1 - u))
            G.add_sphere(bm, p - V(0, 0, r * 0.9), r, mi=1 + (k % 5), seg=8, rings=5, scale=(1, 1, 1.35))
            k += 1
        wire = [a.lerp(b, i / 8) - V(0, 0, sag * 4 * (i / 8) * (1 - i / 8)) for i in range(9)]
        for p, q in zip(wire, wire[1:]):
            G.add_cyl(bm, p, q, 0.004, seg=4, mi=0, caps=False)
    return G.mesh_obj(name, bm, [M["wire"]] + M["bulbs"], coll)


def lights(M, coll, house_out):
    out = {}
    z = FENCE_H + 0.02
    out["fence"] = string_lights("FenceLights", [(-FX, FENCE_Y - 0.03, z), (-FX / 2, FENCE_Y - 0.03, z), (0, FENCE_Y - 0.03, z),
                                                 (FX / 2, FENCE_Y - 0.03, z), (FX, FENCE_Y - 0.03, z), (FX - 0.03, FENCE_Y / 2, z),
                                                 (FX - 0.03, 0.4, z)], M, coll)
    gz, gy = house_out["gutter_z"], house_out["gutter_y"]
    out["house"] = string_lights("GutterLights", [(HX0 - 0.3, gy, gz), (-4.0, gy, gz), (0.0, gy, gz), (4.0, gy, gz), (HX1 + 0.3, gy, gz)],
                                 M, coll, spacing=0.34, sag=0.08, seed=5)
    return out


# ============================================================================= neighbours, trees, shrubs
def neighbours(M, coll):
    spots = ((-9.0, FENCE_Y + 15.0, 11, 8, 0, "nb1"), (8.5, FENCE_Y + 16.0, 10, 8, 0, "nb2"),
             (21.0, 4.0, 9, 12, 90, "nb2"), (-21.0, 5.0, 9, 12, -90, "nb1"), (24.0, FENCE_Y + 14.0, 10, 8, 0, "nb1"),
             (-24.0, FENCE_Y + 13.0, 10, 8, 0, "nb2"))
    for i, (cx, cy, w_, d_, rot, mat) in enumerate(spots):
        root = _root("NbHouse%d" % i, coll, (cx, cy, 0)); root.rotation_euler = (0, 0, math.radians(rot))
        h, ridge = 5.6, 8.0
        b = S.box("NbWalls%d" % i, (-w_ / 2, -d_ / 2, 0), (w_ / 2, d_ / 2, h), M[mat], coll); b.parent = root
        bm = bmesh.new(); ov = 0.4
        for sg in (1, -1):
            ya = -d_ / 2 - ov if sg > 0 else d_ / 2 + ov
            q = [(-w_ / 2 - ov, ya, h - 0.3), (w_ / 2 + ov, ya, h - 0.3), (w_ / 2 + ov, 0, ridge), (-w_ / 2 - ov, 0, ridge)]
            bm.faces.new([bm.verts.new(p) for p in q])
        r = G.mesh_obj("NbRoof%d" % i, bm, [M["roof"]], coll); r.parent = root
        r.modifiers.new("t", "SOLIDIFY").thickness = 0.12
        for xx in (-w_ / 2, w_ / 2):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(p) for p in ((xx, -d_ / 2, h), (xx, d_ / 2, h), (xx, 0, ridge))])
            g = G.mesh_obj("NbGable%d" % i, bm, [M[mat]], coll); g.parent = root
        bx = []
        for k in range(4):
            xx = -w_ / 2 + w_ * (k + 0.5) / 4
            for zb in (1.1, 3.6):
                bx.append(((xx - 0.55, -d_ / 2 - 0.05, zb), (xx + 0.55, -d_ / 2 - 0.03, zb + 1.25), 1))
                bx.append(((xx - 0.65, -d_ / 2 - 0.03, zb - 0.1), (xx + 0.65, -d_ / 2 + 0.01, zb + 1.35), 0))
        t = G.boxes("NbWin%d" % i, bx, [M["trim"], M["glass"]], coll); t.parent = root


def bare_tree(name, coll, loc, h, seed, M):
    """A leafless winter tree: a trunk forking three times into thin twigs."""
    rnd = random.Random(seed)
    bm = bmesh.new()

    def branch(p, d, L, r, depth):
        end = p + d * L
        mid = (p + end) / 2 + V(rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), rnd.uniform(0, 0.1)) * L
        PL._tube(bm, [p, mid, end], [r, r * 0.8, r * 0.6], 7 if depth < 2 else 5, 0)
        if depth >= 4:
            return
        n = 3 if depth < 2 else 2
        for k in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            side = V(math.cos(a), math.sin(a), 0)
            nd = (d * rnd.uniform(0.6, 1.0) + side * rnd.uniform(0.45, 0.9) + V(0, 0, 0.25)).normalized()
            branch(end, nd, L * rnd.uniform(0.58, 0.75), r * 0.58, depth + 1)
    branch(V(0, 0, -0.2), V(0, 0, 1), h * 0.36, 0.028 * h, 0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M["bark"])
    for p in me.polygons:
        p.use_smooth = True
    t = S.new_obj(name, me, coll); t.location = loc
    t.rotation_euler = (0, 0, rnd.uniform(0, 6.28))
    return t


def greenery(M, coll):
    for i, (x, y, h) in enumerate(((-7.6, 12.6, 8.5), (12.5, 9.0, 9.5), (-13.0, 21.0, 10.0), (15.0, 24.0, 9.0),
                                   (-3.5, 24.5, 9.5), (6.5, 27.0, 8.0), (8.6, 14.4, 7.0), (-12.5, 9.5, 9.0), (13.5, 18.5, 8.5))):
        bare_tree("BareTree%d" % i, coll, (x, y, 0), h, 71 + i, M)
    for i, x in enumerate((-8.6, -6.4, 6.6, 8.8)):
        G.model(("shrub_02", "shrub_04")[i % 2], coll, (x, FENCE_Y - 0.7, 0), i * 53, 0.95)
    for i, y in enumerate((3.5, 6.8, 10.2)):
        G.model(("shrub_04", "shrub_02")[i % 2], coll, (-FX + 0.7, y, 0), i * 41, 0.9)
    G.model("planter_box_01", coll, (-4.6, 0.55, DECK[4]), 0, 1.0)
    G.model("metal_trash_can", coll, (6.6, 0.7, 0.0), 40, 1.0)
    G.model("watering_can_metal_01", coll, (-6.0, 2.9, 0.0), 120, 1.0)


# ============================================================================= the slab, its forms, the shed
def forms(M, coll):
    """The form boards round the slab (set before the pour)."""
    x0, y0, x1, y1 = SLAB
    t, h = 0.04, SLAB_T + 0.04
    bx = [((x0 - t, y0 - t, -0.04), (x1 + t, y0, h - 0.04), 0), ((x0 - t, y1, -0.04), (x1 + t, y1 + t, h - 0.04), 0),
          ((x0 - t, y0, -0.04), (x0, y1, h - 0.04), 0), ((x1, y0, -0.04), (x1 + t, y1, h - 0.04), 0)]
    for (px, py) in ((x0 - 0.15, y0 - 0.15), (x1 + 0.15, y0 - 0.15), (x0 - 0.15, y1 + 0.15), (x1 + 0.15, y1 + 0.15),
                     ((x0 + x1) / 2, y0 - 0.15), ((x0 + x1) / 2, y1 + 0.15)):
        bx.append(((px - 0.025, py - 0.025, -0.1), (px + 0.025, py + 0.025, h + 0.04), 0))
    return G.boxes("Forms", bx, [M["form"]], coll)


def slab(M, coll):
    """The finished slab, in two parts: the rim (stays) and the middle that the jackhammer takes out, as
    three rings of rough chunks (centre first). Hidden until the pour sets."""
    out = {}
    x0, y0, x1, y1 = SLAB
    rim = [((a, b, -0.03), (c, d, SLAB_T), 0) for (a, b, c, d) in G.rect_minus(SLAB, [BREAK])]
    out["rim"] = G.boxes("SlabRim", rim, [M["found"]], coll)
    cx, cy = SLAB_C.x, SLAB_C.y
    rings = []
    rnd = random.Random(9)
    for k, (ri, ro) in enumerate(((0.0, 0.22), (0.22, 0.44), (0.44, 0.62))):
        bm = bmesh.new()
        n = 6
        for i in range(n):
            for j in range(n):
                a = -ro + 2 * ro * i / n; b = -ro + 2 * ro * j / n
                c, d = a + 2 * ro / n, b + 2 * ro / n
                mx, my = (a + c) / 2, (b + d) / 2
                if max(abs(mx), abs(my)) < ri:
                    continue
                jit = 0.0
                G.add_box(bm, (cx + a + jit, cy + b + jit, -0.03), (cx + c - jit, cy + d - jit, SLAB_T + rnd.uniform(-0.004, 0.0)), 0)
        rings.append(G.mesh_obj("SlabChunks%d" % k, bm, [M["found"]], coll))
    out["rings"] = rings
    return out


def shed(M, coll):
    """A 2 x 2 m board shed on the slab, built as parts that drop in one after another ("shed" shot):
    each part's origin is at its own base so it can pop up in scale. Door (on a hinge) in the -Y wall,
    a hasp and a padlock, a window in the east wall, a bare bulb inside."""
    x0, y0, x1, y1 = SHED
    z0 = SLAB_T
    h = SHED_H
    t = 0.05
    parts = {}

    def part(name, bx, mats, base):
        o = G.boxes(name, [((a[0] - base.x, a[1] - base.y, a[2] - base.z), (b[0] - base.x, b[1] - base.y, b[2] - base.z), m_)
                           for a, b, m_ in bx], mats, coll, face_mat=None)
        o.location = base
        parts[name] = o
        return o

    # walls: outer boards (shed), inner face boards (shed_in), corner posts
    dx0, dx1, dh = SHED_DOOR
    wx0, wz0, wx1, wz1 = 12.35, z0 + 0.95, 13.25, z0 + 1.6      # east-wall window (y range, z range)
    bxs = {
        "ShedBack": [((x0, y1 - t, z0), (x1, y1, z0 + h), 0)],
        "ShedWest": [((x0, y0 + t, z0), (x0 + t, y1 - t, z0 + h), 0)],
        "ShedEast": [((x1 - t, y0 + t, z0), (x1, wx0, z0 + h), 0), ((x1 - t, wx1, z0), (x1, y1 - t, z0 + h), 0),
                     ((x1 - t, wx0, z0), (x1, wx1, wz0), 0), ((x1 - t, wx0, wz1), (x1, wx1, z0 + h), 0)],
        "ShedFront": [((x0, y0, z0), (dx0, y0 + t, z0 + h), 0), ((dx1, y0, z0), (x1, y0 + t, z0 + h), 0),
                      ((dx0, y0, z0 + dh), (dx1, y0 + t, z0 + h), 0)],
    }
    bases = {"ShedBack": V((x0 + x1) / 2, y1, z0), "ShedWest": V(x0, (y0 + y1) / 2, z0), "ShedEast": V(x1, (y0 + y1) / 2, z0),
             "ShedFront": V((x0 + x1) / 2, y0, z0)}
    for name, bx in bxs.items():
        # two thin layers per board run: weathered boards outside (0), clean planks inside (1)
        lay = []
        for a, b, _ in bx:
            a, b = V(a), V(b)
            if name in ("ShedBack", "ShedFront"):
                ym = (a.y + b.y) / 2
                out_lo = name == "ShedFront"                 # the outer face is the low-y side for the front
                lay.append(((a.x, a.y if out_lo else ym, a.z), (b.x, ym if out_lo else b.y, b.z), 0))
                lay.append(((a.x, ym if out_lo else a.y, a.z), (b.x, b.y if out_lo else ym, b.z), 1))
            else:
                xm = (a.x + b.x) / 2
                out_lo = name == "ShedWest"
                lay.append(((a.x if out_lo else xm, a.y, a.z), (xm if out_lo else b.x, b.y, b.z), 0))
                lay.append(((xm if out_lo else a.x, a.y, a.z), (b.x if out_lo else xm, b.y, b.z), 1))
        # corner trim on the outside
        if name == "ShedFront":
            lay += [((x0 - 0.02, y0 - 0.02, z0), (x0 + 0.08, y0 + 0.01, z0 + h), 2), ((x1 - 0.08, y0 - 0.02, z0), (x1 + 0.02, y0 + 0.01, z0 + h), 2),
                    ((dx0 - 0.07, y0 - 0.025, z0), (dx0, y0 + 0.005, z0 + dh + 0.07), 2), ((dx1, y0 - 0.025, z0), (dx1 + 0.07, y0 + 0.005, z0 + dh + 0.07), 2),
                    ((dx0 - 0.07, y0 - 0.025, z0 + dh), (dx1 + 0.07, y0 + 0.005, z0 + dh + 0.07), 2)]
        if name == "ShedBack":
            lay += [((x0 - 0.02, y1 - 0.01, z0), (x0 + 0.08, y1 + 0.02, z0 + h), 2), ((x1 - 0.08, y1 - 0.01, z0), (x1 + 0.02, y1 + 0.02, z0 + h), 2)]
        if name == "ShedEast":
            lay += [((x1 - 0.005, wx0 - 0.06, wz0 - 0.06), (x1 + 0.03, wx1 + 0.06, wz0), 2), ((x1 - 0.005, wx0 - 0.06, wz1), (x1 + 0.03, wx1 + 0.06, wz1 + 0.06), 2),
                    ((x1 - 0.005, wx0 - 0.06, wz0), (x1 + 0.03, wx0, wz1), 2), ((x1 - 0.005, wx1, wz0), (x1 + 0.03, wx1 + 0.06, wz1), 2),
                    ((x1 - 0.03, wx0, wz0), (x1 - 0.025, wx1, wz1), 3)]
        part(name, lay, [M["shed"], M["shed_in"], M["trim"], M["clear"]], bases[name])
    # gables and roof (ridge along Y so the door is under an eave-less gable end facing the yard)
    yc_ = (y0 + y1) / 2
    xc = (x0 + x1) / 2
    for name, yy, sgn in (("ShedGableF", y0, 1), ("ShedGableB", y1, -1)):
        bm = bmesh.new()
        base = V(xc, yy, z0 + h)
        vs = [bm.verts.new(V(p) - base) for p in ((x0, yy, z0 + h), (x1, yy, z0 + h), (xc, yy, z0 + SHED_RIDGE))]
        f_ = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f_])
        for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]:
            v.co.y += sgn * t
        o = G.mesh_obj(name, bm, [M["shed"]], coll); o.location = base
        parts[name] = o
    ov = 0.18
    for name, sg in (("ShedRoofW", -1), ("ShedRoofE", 1)):
        bm = bmesh.new()
        base = V(xc, yc_, z0 + SHED_RIDGE)
        xe = xc + sg * ((x1 - x0) / 2 + ov)
        ze = z0 + h - ov * (SHED_RIDGE - h) / ((x1 - x0) / 2)
        q = [(xc, y0 - ov, z0 + SHED_RIDGE), (xe, y0 - ov, ze), (xe, y1 + ov, ze), (xc, y1 + ov, z0 + SHED_RIDGE)]
        vs = [bm.verts.new(V(p) - base) for p in q]
        bm.faces.new(vs if sg > 0 else vs[::-1])
        o = G.mesh_obj(name, bm, [M["shingle"]], coll); o.location = base
        o.modifiers.new("t", "SOLIDIFY").thickness = 0.06
        parts[name] = o
    # the door on a hinge at its west edge; hasp, padlock
    hinge = _root("ShedDoorHinge", coll, (dx0, y0 - 0.005, z0))
    bx = [((0.0, -0.035, 0.0), (dx1 - dx0, 0.0, dh - 0.01), 0)]
    for zz in (0.25, dh / 2, dh - 0.3):
        bx.append(((0.02, -0.045, zz), (dx1 - dx0 - 0.02, -0.035, zz + 0.1), 0))
    bx.append(((0.04, -0.045, 0.3), (dx1 - dx0 - 0.04, -0.04, dh - 0.3), 0))
    door = G.boxes("ShedDoor", bx, [M["shed_door"]], coll); door.parent = hinge
    bm = bmesh.new()
    G.add_box(bm, (dx1 - dx0 - 0.13, -0.05, 1.02), (dx1 - dx0 + 0.09, -0.042, 1.08), 0)      # hasp across the gap
    G.add_cyl(bm, (dx1 - dx0 + 0.02, -0.075, 1.05), (dx1 - dx0 + 0.02, -0.05, 1.05), 0.02, seg=10, mi=0)
    hasp = G.mesh_obj("Hasp", bm, [M["steel"]], coll); hasp.parent = hinge
    lock_root = _root("Padlock", coll, V(dx1 + 0.02, y0 - 0.075, z0 + 1.0))
    bm = bmesh.new()
    G.add_box(bm, (-0.03, -0.012, -0.065), (0.03, 0.012, -0.005), 1, bevel=0.006)
    for k in range(9):
        a0 = math.pi * k / 8; a1 = math.pi * (k + 1) / 8
        G.add_cyl(bm, (0.02 * math.cos(a0), 0, 0.02 * math.sin(a0)), (0.02 * math.cos(a1), 0, 0.02 * math.sin(a1)), 0.004, seg=6, mi=0)
    lock = G.mesh_obj("PadlockBody", bm, [M["steel"], M["brass"]], coll); lock.parent = lock_root
    parts["ShedDoorHinge"] = hinge
    # a bare bulb inside
    bulb_m = G.emit_mat("ShedBulb", (1.0, 0.78, 0.45), 30.0)
    bm = bmesh.new()
    G.add_cyl(bm, (xc, yc_ - 0.2, z0 + h + 0.25), (xc, yc_ - 0.2, z0 + h - 0.25), 0.004, seg=6, mi=0)
    G.add_sphere(bm, (xc, yc_ - 0.2, z0 + h - 0.29), 0.035, mi=1, seg=12, rings=6)
    bulb = G.mesh_obj("ShedBulb", bm, [M["wire"], bulb_m], coll)
    ld = bpy.data.lights.new("ShedBulbLight", "POINT"); ld.energy = 60.0; ld.shadow_soft_size = 0.03; ld.color = (1.0, 0.78, 0.5)
    lo = bpy.data.objects.new("ShedBulbLight", ld); S.link(lo, coll); lo.location = (xc, yc_ - 0.2, z0 + h - 0.36)
    return {"parts": parts, "door_hinge": hinge, "padlock": lock_root, "bulb": bulb, "bulb_light": lo, "bulb_mat": bulb_m,
            "window": (wx0, wz0, wx1, wz1)}


def shed_inside(M, coll):
    """What the shed holds: a shelf with bags and a can, a rake, a box (seen in the jackhammer shots)."""
    x0, y0, x1, y1 = SHED
    z0 = SLAB_T
    bx = [((x0 + 0.06, y1 - 0.42, z0 + 1.2), (x0 + 1.1, y1 - 0.06, z0 + 1.23), 0),
          ((x0 + 0.06, y1 - 0.42, z0 + 0.6), (x0 + 1.1, y1 - 0.06, z0 + 0.63), 0)]
    for xx in (x0 + 0.07, x0 + 1.06):
        bx.append(((xx, y1 - 0.42, z0), (xx + 0.04, y1 - 0.38, z0 + 1.25), 0))
    shelf = G.boxes("ShedShelf", bx, [M["form"]], coll)
    items = [shelf, G.model("compost_bags", coll, (x0 + 0.55, y1 - 0.3, z0 + 0.0), 180, 0.75),
             G.model("watering_can_metal_01", coll, (x0 + 0.3, y1 - 0.24, z0 + 1.23), 200, 0.9),
             G.model("cardboard_box_01", coll, (x0 + 0.8, y1 - 0.25, z0 + 0.63), 175, 0.8),
             G.model("wicker_basket_01", coll, (x1 - 0.35, y1 - 0.3, z0), 12, 0.9)]
    return items


# ============================================================================= all of it
def build_all():
    S.collection("Set")
    coll = S.collection("Set")
    M = materials()
    out = {"M": M}
    out["ground"] = ground(M, coll)
    out["house"] = house(M, coll)
    fence(M, coll)
    out["lights"] = lights(M, coll, out["house"])
    neighbours(M, coll)
    greenery(M, coll)
    out["forms"] = forms(M, coll)
    out["slab"] = slab(M, coll)
    out["shed"] = shed(M, coll)
    out["shed_items"] = shed_inside(M, coll)
    return out
