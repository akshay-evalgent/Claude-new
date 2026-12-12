"""The set: flat plains under the storm, a gravel road, and your fenced lot on it: a one-storey house with
a porch and a real bathroom (tub under the window), a lawn with a lawn chair, a rail fence. Next door
the neighbour's place with its red shed and a trampoline; your mailbox at the road; a storm siren on a
pole across the road; power poles; distant farms and tree lines.

Everything on your lot hangs from one empty, "Lot", so the tornado can take the whole yard: lawn, fence,
house, bathroom, you, the chains and the concrete. Under the lawn sits a clod of earth (hidden in the
ground until it lifts), and below it the pit it leaves.

World (metres): road along X at |y| < ROAD_Y; your lot LOT = (x0, y0, x1, y1) north of it (+Y); the house
front wall faces the road at y = YF; ground floor at z = FL.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
from geo import V
import yard as YD

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
ROAD_Y = 3.4
LOT = (-13.0, 6.0, 13.0, 34.0)
HX0, HX1, YF, YB, T = -7.5, 7.5, 16.0, 25.0, 0.2
FL, EAVE, RIDGE, YC = 0.45, 3.15, 5.35, 20.5
DOOR = (-0.5, FL, 0.5, FL + 2.1)
WIN_FRONT = {"living": (-5.7, 1.25, -3.5, 2.55), "bed": (3.3, 1.25, 5.5, 2.55)}
WIN_BACK = {"kitchen": (-4.6, 1.35, -2.6, 2.55)}
WIN_WEST = {"den": (18.3, 1.25, 20.3, 2.55)}
BATH = (3.4, 21.7, HX1 - T, YB - T)                      # bathroom inside: x0, y0, x1, y1
BATH_WIN = (22.55, 1.85, 23.75, 2.6)                     # on the east wall: y0, z0, y1, z1
TUB = (HX1 - T - 0.8, 22.05, HX1 - T, 24.0, FL + 0.56)   # x0, y0, x1, y1, rim z (head end at y1)
MAILBOX = V(5.6, 4.75, 0.0)
SIREN = V(-12.0, -10.0, 0.0)
NB_HOUSE = (31.0, 17.0, 41.0, 25.0)                      # the neighbour's house: x0, y0, x1, y1
SHED = (21.0, 27.0, 24.6, 30.2)
TRAMP = V(19.5, 13.5, 0.0)
CHAIR = V(-2.6, 10.6, 0.0)                               # the lawn chair (faces the road, -Y)
GATE = (-0.9, 0.9)                                       # the gap in the front fence (x)


# ============================================================================= materials
def materials():
    M = {}
    M["lawn"] = YD.lawn_material()
    M["prairie"] = prairie_material()
    M["soil"] = S.pbr("Soil", "farm_soil", 1.4, (0.7, 0.58, 0.48))
    M["clod"] = S.pbr("Clod", "excavated_soil_wall", 2.2, (0.85, 0.72, 0.6))
    M["gravel"] = S.pbr("Gravel", "gravel_road", 3.0, (1.05, 1.3, 1.55))
    M["found"] = S.pbr("Foundation", "rough_concrete", 1.2, (0.72, 0.71, 0.68))
    M["siding"] = S.pbr("YourSiding", "exterior_wall_cladding", 2.4, (1.78, 1.68, 1.25))
    M["roof"] = S.pbr("RoofShingles", "grey_roof_tiles", 2.4, (0.46, 0.44, 0.43))
    M["trim"] = G.paint("Trim", (0.88, 0.88, 0.86), 0.4, 0.12)
    M["door"] = G.paint("FrontDoor", (0.12, 0.22, 0.32), 0.35, 0.12)
    M["glass"] = YD.glass_material()
    M["clear"] = clear_glass()
    M["blind"] = S.flat("Blinds", (0.62, 0.58, 0.5), 0.7)
    M["dark"] = S.flat("Dark", (0.015, 0.015, 0.016), 0.6)
    M["plaster"] = S.pbr("Plaster", "painted_plaster_wall", 1.6, (0.93, 0.92, 0.88))
    M["tiles"] = S.pbr("BathTiles", "long_white_tiles", 1.2, (1.0, 1.0, 1.0))
    M["floortile"] = S.pbr("BathFloor", "floor_tiles_06", 1.0, (0.9, 0.9, 0.92))
    M["enamel"] = S.flat("Enamel", (0.92, 0.92, 0.9), 0.12, 0.0, 0.6)
    M["chrome"] = S.flat("Chrome", (0.9, 0.9, 0.92), 0.08, 1.0)
    M["towel"] = G.paint("Towel", (0.25, 0.45, 0.6), 0.9, 0.2)
    M["wood"] = S.pbr("Wood", "fine_grained_wood", 0.7, (1.4, 1.15, 0.9))
    M["fence"] = S.pbr("FenceWood", "fine_grained_wood", 0.9, (1.6, 1.4, 1.15))
    M["nb_siding"] = S.pbr("NbSiding", "weathered_plank_siding", 2.4, (4.6, 5.2, 5.6))
    M["shed"] = S.pbr("ShedPlanks", "weathered_plank_siding", 2.0, (5.0, 1.5, 1.2))
    M["tin"] = S.pbr("ShedTin", "rusty_corrugated_iron", 1.6, (1.0, 0.95, 0.9))
    M["mailbox"] = S.flat("MailboxMetal", (0.06, 0.06, 0.065), 0.35, 0.8)
    M["flag"] = G.paint("MailFlag", (0.6, 0.03, 0.02), 0.4, 0.1)
    M["post"] = S.pbr("Post", "fine_grained_wood", 0.6, (0.8, 0.7, 0.6))
    M["pole"] = S.pbr("PoleWood", "fine_grained_wood", 0.5, (0.55, 0.45, 0.36))
    M["steel"] = S.flat("Steel", (0.55, 0.56, 0.58), 0.35, 1.0)
    M["siren"] = S.flat("SirenGrey", (0.6, 0.62, 0.6), 0.4, 0.6)
    M["wire"] = S.flat("Wire", (0.02, 0.02, 0.02), 0.5)
    M["tramp_mat"] = S.flat("TrampMat", (0.015, 0.015, 0.02), 0.7)
    M["tramp_pad"] = G.paint("TrampPad", (0.08, 0.28, 0.62), 0.6, 0.15)
    M["leaf"] = YD.tree_leaf_material()
    M["bark"] = S.pbr("Bark", "rough_concrete", 0.8, (0.32, 0.25, 0.2))
    M["light"] = G.emit_mat("CeilingLamp", (1.0, 0.9, 0.75), 6.0, (1, 1, 1))
    return M


def prairie_material():
    """Winter prairie: withered grass broken by patches of bare soil, the tint drifting over distance."""
    m, nt, b = S._new_mat("Prairie")
    dg = os.path.join(A, "tex", "withered_grass"); ds = os.path.join(A, "tex", "farm_soil")
    mp, tc = S._mapping(nt, 3.0)
    g = S._tex(nt, os.path.join(dg, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], g.inputs[0])
    s_ = S._tex(nt, os.path.join(ds, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], s_.inputs[0])
    patch = S._noise(nt, tc.outputs["Object"], 0.02, 4.0, 0.6)
    k = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", patch, 0.56), 6.0, clamp=True)
    col = S._mix(nt, k, g.outputs["Color"], s_.outputs["Color"])
    far = S._noise(nt, tc.outputs["Object"], 0.004, 3.0, 0.5)
    col = S._mix(nt, S._math(nt, "MULTIPLY", far, 0.4), col, (0.75, 0.72, 0.6), blend="MULTIPLY")
    nt.links.new(S._mix(nt, 1.0, col, (0.95, 0.95, 0.85), blend="MULTIPLY"), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    n = S._tex(nt, os.path.join(dg, "nor.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def clear_glass():
    """Window glass you can see out of (the bathroom window): a faint reflection, light passes."""
    m, nt, b = S._new_mat("ClearGlass")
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


def _root(name, coll, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); S.link(o, coll)
    o.location = loc
    return o


def _hang(objs, root):
    """Parent objects to root keeping their world placement."""
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_parent_inverse = root.matrix_world.inverted()
        o.matrix_world = mw


# ============================================================================= ground, road, the pit
def ground(M, coll):
    out = {}
    big = 9000.0
    x0, y0, x1, y1 = LOT
    rects = G.rect_minus((-big, -big, big, big), [(x0, y0, x1, y1)])
    verts, faces = [], []
    for (a0, b0, a1, b1) in rects:
        o = len(verts)
        verts += [(a0, b0, 0), (a1, b0, 0), (a1, b1, 0), (a0, b1, 0)]
        faces.append((o, o + 1, o + 2, o + 3))
    out["ground"] = G.mesh_from("Prairie", verts, faces, [M["prairie"]], coll=coll)
    # the gravel road with soft shoulders
    out["road"] = G.boxes("Road", [((-big, -ROAD_Y, -0.2), (big, ROAD_Y, 0.03), 0)], [M["gravel"]], coll)
    # the pit under the lot: soil walls and floor (only seen once the yard has gone)
    d = 6.5
    bx = [((x0 - 0.3, y0 - 0.3, -d - 0.3), (x1 + 0.3, y1 + 0.3, -d), 0),
          ((x0 - 0.3, y0 - 0.3, -d), (x0, y1 + 0.3, 0.0), 0), ((x1, y0 - 0.3, -d), (x1 + 0.3, y1 + 0.3, 0.0), 0),
          ((x0, y0 - 0.3, -d), (x1, y0, 0.0), 0), ((x0, y1, -d), (x1, y1 + 0.3, 0.0), 0)]
    out["pit"] = G.boxes("Pit", bx, [M["clod"]], coll)
    return out


def clod(M, coll):
    """The clod of earth under the lawn: ragged sides tapering to a lumpy bottom, roots poking out."""
    rnd = random.Random(11)
    x0, y0, x1, y1 = LOT
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    per = []
    n_side = {"x": 26, "y": 28}
    for i in range(n_side["x"]):
        per.append((x0 + (x1 - x0) * i / n_side["x"], y0))
    for i in range(n_side["y"]):
        per.append((x1, y0 + (y1 - y0) * i / n_side["y"]))
    for i in range(n_side["x"]):
        per.append((x1 - (x1 - x0) * i / n_side["x"], y1))
    for i in range(n_side["y"]):
        per.append((x0, y1 - (y1 - y0) * i / n_side["y"]))
    levels = [(0.0, 0.0, 0.0), (-0.9, 0.35, 0.25), (-2.2, 1.8, 0.7), (-3.8, 4.6, 1.0), (-5.4, 8.5, 1.1)]
    bm = bmesh.new()
    rings = []
    for z, inset, jit in levels:
        ring = []
        for (px, py) in per:
            d = Vector((cx - px, cy - py)); dn = d.normalized()
            k = inset + rnd.uniform(-jit, jit)
            ring.append(bm.verts.new((px + dn.x * k, py + dn.y * k, z + (rnd.uniform(-0.35, 0.35) if z < 0 else 0.0))))
        rings.append(ring)
    n = len(per)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    tip = bm.verts.new((cx + rnd.uniform(-1, 1), cy + rnd.uniform(-1, 1), -7.2))
    for k in range(n):
        bm.faces.new((rings[-1][k], tip, rings[-1][(k + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    ring_co = [[v.co.copy() for v in ring] for ring in rings]
    o = G.mesh_obj("Clod", bm, [M["clod"]], coll)
    # roots: thin wiggly cylinders sticking out of the sides
    bm = bmesh.new()
    for i in range(70):
        k = rnd.randrange(n); lv = rnd.choice((1, 2, 3))
        p = ring_co[lv][k].copy()
        d = (p - Vector((cx, cy, p.z))).normalized()
        q = p + d * rnd.uniform(0.3, 1.2) + Vector((0, 0, rnd.uniform(-0.6, 0.1)))
        G.add_cyl(bm, p - d * 0.2, q, rnd.uniform(0.015, 0.04), 0.006, seg=6, mi=0)
    roots = G.mesh_obj("Roots", bm, [M["bark"]], coll)
    return o, roots


# ============================================================================= your house
def house(M, coll):
    parts = []
    hol_f = list(WIN_FRONT.values()) + [DOOR]
    hol_b = list(WIN_BACK.values())
    mats = [M["siding"], M["plaster"], M["trim"]]
    bx = []
    bx += G.wall("x", YF, T, HX0, HX1, FL, EAVE, hol_f, 0, 1, 2, sign=-1)           # front faces the road (-y)
    bx += G.wall("x", YB, T, HX0, HX1, FL, EAVE, hol_b, 0, 1, 2, sign=1)
    bx += G.wall("y", HX0, T, YF + T, YB - T, FL, EAVE, list(WIN_WEST.values()), 0, 1, 2, sign=-1)
    bx += G.wall("y", HX1, T, YF + T, YB - T, FL, EAVE, [BATH_WIN], 0, 1, 2, sign=1)
    # the bathroom's inside walls (plaster both sides), a door gap towards the hall
    bx += [((BATH[0] - 0.1, BATH[1] - 0.1, FL), (BATH[0], BATH[3], EAVE), ("w", "y", BATH[0], -1, 1, 1, 1)),
           ((BATH[0] - 0.1, BATH[1] - 0.1, FL), (4.2, BATH[1], EAVE), ("w", "x", BATH[1], -1, 1, 1, 1)),
           ((5.0, BATH[1] - 0.1, FL), (BATH[2], BATH[1], EAVE), ("w", "x", BATH[1], -1, 1, 1, 1)),
           ((4.2, BATH[1] - 0.1, FL + 2.05), (5.0, BATH[1], EAVE), ("w", "x", BATH[1], -1, 1, 1, 1))]
    walls = G.boxes("HouseWalls", bx, mats, coll, face_mat=G.wall_face_mat)
    parts.append(walls)
    # floor slab on a foundation skirt; the ceiling
    parts.append(G.boxes("HouseFloor", [((HX0, YF, 0.0), (HX1, YB, FL), 0)], [M["floortile"], M["found"]], coll,
                         face_mat=lambda n, b: 0 if n.z > 0.5 else 1))
    parts.append(G.boxes("Ceiling", [((HX0, YF, EAVE), (HX1, YB, EAVE + 0.08), 0)], [M["plaster"]], coll))
    # the roof: two sloped slabs with overhangs, gable ends in siding, fascia
    ov = 0.55
    zl = EAVE - ov * (RIDGE - EAVE) / (YC - YF)
    parts.append(G.slab("RoofFront", (HX0 - ov, YF - ov, zl), (HX1 + ov, YF - ov, zl), (HX1 + ov, YC, RIDGE), (HX0 - ov, YC, RIDGE),
                        0.14, [M["roof"], M["trim"]], coll, top=0, side=1, bottom=1))
    parts.append(G.slab("RoofBack", (HX1 + ov, YB + ov, zl), (HX0 - ov, YB + ov, zl), (HX0 - ov, YC, RIDGE), (HX1 + ov, YC, RIDGE),
                        0.14, [M["roof"], M["trim"]], coll, top=0, side=1, bottom=1))
    gv, gf = [], []
    for x, s_ in ((HX0, 1), (HX1, -1)):
        o = len(gv)
        gv += [(x, YF, EAVE), (x, YB, EAVE), (x, YC, RIDGE - 0.05)]
        gf.append((o, o + 1, o + 2) if s_ < 0 else (o, o + 2, o + 1))
    parts.append(G.mesh_from("Gables", gv, gf, [M["siding"]], coll=coll))
    # trim: corner boards, window and door frames, sills
    tb = []
    for x in (HX0, HX1):
        for y in (YF, YB):
            tb.append(((x - 0.06, y - 0.06, FL), (x + 0.06, y + 0.06, EAVE), 0))
    for (a0, z0, a1, z1) in WIN_FRONT.values():
        tb += [((a0 - 0.09, YF - 0.05, z0 - 0.12), (a1 + 0.09, YF + 0.02, z0)), ((a0 - 0.09, YF - 0.04, z1), (a1 + 0.09, YF + 0.02, z1 + 0.1)),
               ((a0 - 0.09, YF - 0.04, z0), (a0, YF + 0.02, z1)), ((a1, YF - 0.04, z0), (a1 + 0.09, YF + 0.02, z1)),
               (((a0 + a1) / 2 - 0.025, YF - 0.01, z0), ((a0 + a1) / 2 + 0.025, YF + 0.06, z1))]
    for (a0, z0, a1, z1) in WIN_BACK.values():
        tb += [((a0 - 0.09, YB - 0.02, z0 - 0.12), (a1 + 0.09, YB + 0.05, z0)), ((a0 - 0.09, YB - 0.02, z1), (a1 + 0.09, YB + 0.04, z1 + 0.1)),
               ((a0 - 0.09, YB - 0.02, z0), (a0, YB + 0.04, z1)), ((a1, YB - 0.02, z0), (a1 + 0.09, YB + 0.04, z1))]
    for (a0, z0, a1, z1) in WIN_WEST.values():
        tb += [((HX0 - 0.05, a0 - 0.09, z0 - 0.12), (HX0 + 0.02, a1 + 0.09, z0)), ((HX0 - 0.04, a0 - 0.09, z1), (HX0 + 0.02, a1 + 0.09, z1 + 0.1)),
               ((HX0 - 0.04, a0 - 0.09, z0), (HX0 + 0.02, a0, z1)), ((HX0 - 0.04, a1, z0), (HX0 + 0.02, a1 + 0.09, z1))]
    a0, z0, a1, z1 = BATH_WIN
    tb += [((HX1 - 0.02, a0 - 0.08, z0 - 0.1), (HX1 + 0.05, a1 + 0.08, z0)), ((HX1 - 0.02, a0 - 0.08, z1), (HX1 + 0.04, a1 + 0.08, z1 + 0.08)),
           ((HX1 - 0.02, a0 - 0.08, z0), (HX1 + 0.04, a0, z1)), ((HX1 - 0.02, a1, z0), (HX1 + 0.04, a1 + 0.08, z1))]
    # inside sill and frame of the bathroom window
    tb += [((HX1 - T - 0.08, a0 - 0.05, z0 - 0.04), (HX1 - T + 0.02, a1 + 0.05, z0)),
           ((HX1 - T - 0.03, a0 - 0.05, z0), (HX1 - T + 0.02, a0, z1)), ((HX1 - T - 0.03, a1, z0), (HX1 - T + 0.02, a1 + 0.05, z1)),
           ((HX1 - T - 0.03, a0, z1), (HX1 - T + 0.02, a1, z1 + 0.05))]
    d0, dz0, d1, dz1 = DOOR
    tb += [((d0 - 0.1, YF - 0.05, dz0), (d0, YF + 0.02, dz1 + 0.1)), ((d1, YF - 0.05, dz0), (d1 + 0.1, YF + 0.02, dz1 + 0.1)),
           ((d0 - 0.1, YF - 0.05, dz1), (d1 + 0.1, YF + 0.02, dz1 + 0.1))]
    # fascia along the eaves
    tb += [((HX0 - ov, YF - ov - 0.03, zl - 0.2), (HX1 + ov, YF - ov + 0.02, zl + 0.02)),
           ((HX0 - ov, YB + ov - 0.02, zl - 0.2), (HX1 + ov, YB + ov + 0.03, zl + 0.02))]
    parts.append(G.boxes("Trim", [(b[0], b[1], 0) for b in tb], [M["trim"]], coll))
    # glass (dark, reflective) with blinds behind on the rooms we never enter; the bathroom's is clear
    gl, bl = [], []
    for (a0, z0, a1, z1) in WIN_FRONT.values():
        gl.append(((a0, YF + 0.06, z0), (a1, YF + 0.08, z1), 0)); bl.append(((a0, YF + 0.25, z0), (a1, YF + 0.27, z1), 0))
    for (a0, z0, a1, z1) in WIN_BACK.values():
        gl.append(((a0, YB - 0.08, z0), (a1, YB - 0.06, z1), 0)); bl.append(((a0, YB - 0.27, z0), (a1, YB - 0.25, z1), 0))
    for (a0, z0, a1, z1) in WIN_WEST.values():
        gl.append(((HX0 + 0.06, a0, z0), (HX0 + 0.08, a1, z1), 0)); bl.append(((HX0 + 0.25, a0, z0), (HX0 + 0.27, a1, z1), 0))
    parts.append(G.boxes("WindowGlass", gl, [M["glass"]], coll))
    parts.append(G.boxes("Blinds", bl, [M["blind"]], coll))
    a0, z0, a1, z1 = BATH_WIN
    bath_glass = G.boxes("BathGlass", [((HX1 - 0.1, a0, z0), (HX1 - 0.09, a1, z1), 0)], [M["clear"]], coll)
    bath_glass.visible_shadow = False
    parts.append(bath_glass)
    # front door (closed), a knob
    bm = bmesh.new()
    G.add_box(bm, (d0, YF + 0.02, dz0), (d1, YF + 0.07, dz1), 0)
    for i in range(2):
        for j in range(3):
            G.add_box(bm, (d0 + 0.1 + i * 0.42, YF + 0.0, dz0 + 0.15 + j * 0.64), (d0 + 0.48 + i * 0.42, YF + 0.025, dz0 + 0.7 + j * 0.64), 0)
    G.add_sphere(bm, (d1 - 0.1, YF - 0.02, dz0 + 1.0), 0.035, 1)
    parts.append(G.mesh_obj("FrontDoor", bm, [M["door"], M["chrome"]], coll))
    # the porch: a slab, steps, two posts and a little roof
    px0, px1, py0 = -2.6, 2.6, YF - 2.2
    pb = [((px0, py0, 0.0), (px1, YF, FL - 0.02), 0), ((-1.0, py0 - 0.32, 0.0), (1.0, py0, FL * 0.5), 0)]
    parts.append(G.boxes("Porch", pb, [M["found"]], coll))
    pp = [((x - 0.08, py0 + 0.15, FL), (x + 0.08, py0 + 0.31, EAVE - 0.6), 0) for x in (px0 + 0.2, px1 - 0.2)]
    pp += [((px0, py0 + 0.1, EAVE - 0.68), (px1, py0 + 0.36, EAVE - 0.54), 0)]
    parts.append(G.boxes("PorchPosts", pp, [M["trim"]], coll))
    parts.append(G.slab("PorchRoof", (px0 - 0.2, py0 - 0.15, EAVE - 0.52), (px1 + 0.2, py0 - 0.15, EAVE - 0.52),
                        (px1 + 0.2, YF - 0.45, EAVE - 0.3), (px0 - 0.2, YF - 0.45, EAVE - 0.3), 0.1, [M["roof"], M["trim"]], coll, top=0, side=1, bottom=1))
    return parts


def bathroom(M, coll):
    """Tiled to shoulder height, a tub along the outside wall under the window, toilet, vanity, a ceiling
    light that can swing."""
    out = {}
    x0, y0, x1, y1 = BATH
    th = FL + 1.3
    tb = [((x0 + 0.002, y0, FL), (x0 + 0.012, y1, th), 0), ((x1 - 0.012, y0, FL), (x1 - 0.002, y1, th), 0),
          ((x0, y1 - 0.012, FL), (x1, y1 - 0.002, th), 0), ((x0, y0 + 0.002, FL), (4.2, y0 + 0.012, th), 0),
          ((5.0, y0 + 0.002, FL), (x1, y0 + 0.012, th), 0)]
    # the tiles wrap the window reveal: leave the wall at the window open above the tub
    out["tiles"] = G.boxes("BathTiles", tb, [M["tiles"]], coll)
    # the tub: enamel box with a rounded basin cut out (a boolean), chrome tap at the foot end
    tx0, ty0, tx1, ty1, rim = TUB
    tub = S.box("Tub", (tx0, ty0, FL), (tx1, ty1, rim), M["enamel"], coll, bevel=0.03)
    cut = S.box("TubBasin", (tx0 + 0.09, ty0 + 0.09, FL + 0.08), (tx1 - 0.08, ty1 - 0.1, rim + 0.4), M["enamel"], coll, bevel=0.16)
    cut.hide_render = True; cut.hide_viewport = True
    bo = tub.modifiers.new("basin", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    for p in tub.data.polygons:
        p.use_smooth = True
    out["tub"], out["tub_cut"] = tub, cut
    bm = bmesh.new()
    cx = (tx0 + tx1) / 2
    G.add_cyl(bm, (tx1 - 0.02, ty0 + 0.05, rim + 0.16), (tx1 - 0.18, ty0 + 0.05, rim + 0.16), 0.022, seg=12)
    G.add_cyl(bm, (tx1 - 0.18, ty0 + 0.05, rim + 0.16), (tx1 - 0.2, ty0 + 0.05, rim + 0.1), 0.02, seg=12)
    G.add_cyl(bm, (tx1 - 0.02, ty0 + 0.05, rim + 0.3), (tx1 - 0.07, ty0 + 0.05, rim + 0.3), 0.03, seg=12)
    out["tap"] = G.mesh_obj("Tap", bm, [M["chrome"]], coll, smooth=True)
    # toilet (against the inside wall), vanity with a basin, mirror, towel on a rail
    bm = bmesh.new()
    G.add_box(bm, (x0 + 0.1, y1 - 0.9, FL), (x0 + 0.35, y1 - 0.5, FL + 0.8), 0, bevel=0.02)        # cistern
    G.add_sphere(bm, (x0 + 0.62, y1 - 0.7, FL + 0.32), 0.2, 0, 16, 8, (1.35, 1.0, 0.85))           # bowl
    G.add_box(bm, (x0 + 0.33, y1 - 0.9, FL + 0.4), (x0 + 0.92, y1 - 0.5, FL + 0.44), 0, bevel=0.01)  # seat
    out["toilet"] = G.mesh_obj("Toilet", bm, [M["enamel"]], coll, smooth=True)
    bm = bmesh.new()
    G.add_box(bm, (x0 + 0.02, y0 + 0.25, FL), (x0 + 0.58, y0 + 1.15, FL + 0.82), 0)
    G.add_box(bm, (x0 + 0.02, y0 + 0.22, FL + 0.82), (x0 + 0.6, y0 + 1.18, FL + 0.86), 1)
    G.add_box(bm, (x0 + 0.012, y0 + 0.35, FL + 1.1), (x0 + 0.03, y0 + 1.05, FL + 1.85), 2)
    out["vanity"] = G.mesh_obj("Vanity", bm, [M["wood"], M["enamel"], M["chrome"]], coll)
    bm = bmesh.new()
    G.add_cyl(bm, (x1 - 0.06, y0 + 0.4, FL + 1.1), (x1 - 0.06, y0 + 1.1, FL + 1.1), 0.012, seg=8, mi=1)
    G.add_box(bm, (x1 - 0.1, y0 + 0.45, FL + 0.6), (x1 - 0.03, y0 + 1.05, FL + 1.12), 0, bevel=0.02)
    out["towel"] = G.mesh_obj("TowelRail", bm, [M["towel"], M["chrome"]], coll)
    # bath mat, ceiling and its lamp (on a short pendant so it can swing)
    out["mat"] = S.box("BathMat", (tx0 - 0.7, ty0 + 0.4, FL), (tx0 - 0.05, ty1 - 0.4, FL + 0.012), M["towel"], coll)
    lamp_root = _root("LampPivot", coll, ((x0 + x1) / 2, (y0 + y1) / 2, EAVE))
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, -0.35), 0.006, seg=6, mi=1)
    G.add_sphere(bm, (0, 0, -0.42), 0.13, 0, 16, 8, (1, 1, 0.6))
    shade = G.mesh_obj("Lamp", bm, [M["light"], M["chrome"]], coll, smooth=True)
    shade.parent = lamp_root
    pl = bpy.data.objects.new("LampLight", bpy.data.lights.new("LampLight", "POINT")); S.link(pl, coll)
    pl.data.energy = 60.0; pl.data.color = (1.0, 0.86, 0.68); pl.data.shadow_soft_size = 0.15
    pl.parent = lamp_root; pl.location = (0, 0, -0.55)
    out["lamp_root"], out["lamp"], out["lamp_light"] = lamp_root, shade, pl
    return out


# ============================================================================= lot: lawn, fence, walk, chair
def lot(M, coll):
    out = {}
    x0, y0, x1, y1 = LOT
    out["lawn"] = YD.plane("Lawn", x0, y0, x1, y1, 0.0, M["lawn"], coll)
    # the front walk from the gate to the porch
    out["walk"] = G.boxes("FrontWalk", [((GATE[0], y0, -0.02), (GATE[1], YF - 2.5, 0.025), 0)], [M["found"]], coll)
    # rail fence: posts every ~2.4 m, two rails, a gap at the gate
    bx = []
    h = 1.1

    def run(p0, p1):
        L = (p1 - p0).length
        n = max(1, int(round(L / 2.4)))
        for i in range(n + 1):
            p = p0.lerp(p1, i / n)
            bx.append(((p.x - 0.07, p.y - 0.07, 0.0), (p.x + 0.07, p.y + 0.07, h + 0.06), 0))
        for zr in (0.45, 0.92):
            if abs(p1.x - p0.x) > abs(p1.y - p0.y):
                bx.append(((min(p0.x, p1.x), p0.y - 0.03, zr), (max(p0.x, p1.x), p0.y + 0.03, zr + 0.12), 0))
            else:
                bx.append(((p0.x - 0.03, min(p0.y, p1.y), zr), (p0.x + 0.03, max(p0.y, p1.y), zr + 0.12), 0))
    run(V(x0, y0, 0), V(GATE[0], y0, 0)); run(V(GATE[1], y0, 0), V(x1, y0, 0))
    run(V(x1, y0, 0), V(x1, y1, 0)); run(V(x1, y1, 0), V(x0, y1, 0)); run(V(x0, y1, 0), V(x0, y0, 0))
    out["fence"] = G.boxes("Fence", bx, [M["fence"]], coll)
    out["chair"] = G.model("plastic_monobloc_chair_01", coll, CHAIR, rot_z=-90.0)
    # shrubs along the house front
    out["shrubs"] = [G.model("shrub_04", coll, (x, YF - 0.7, 0.0), rot_z=random.Random(int(x * 10)).uniform(0, 360), scale=0.55)
                     for x in (-6.4, -4.2, 4.0, 6.3)]
    return out


# ============================================================================= next door, the road
def neighbour(M, coll):
    out = {}
    x0, y0, x1, y1 = NB_HOUSE
    parts = []
    hol = [(x0 + 1.5, 1.2, x0 + 3.3, 2.4), (x1 - 3.3, 1.2, x1 - 1.5, 2.4), ((x0 + x1) / 2 - 0.5, 0.35, (x0 + x1) / 2 + 0.5, 2.4)]
    bx = []
    bx += G.wall("x", y0, T, x0, x1, 0.35, 2.95, hol, 0, 1, 2, sign=-1)
    bx += G.wall("x", y1, T, x0, x1, 0.35, 2.95, [], 0, 1, 2, sign=1)
    bx += G.wall("y", x0, T, y0 + T, y1 - T, 0.35, 2.95, [(19.5, 1.2, 21.3, 2.4)], 0, 1, 2, sign=-1)
    bx += G.wall("y", x1, T, y0 + T, y1 - T, 0.35, 2.95, [], 0, 1, 2, sign=1)
    parts.append(G.boxes("NbWalls", bx, [M["nb_siding"], M["dark"], M["trim"]], coll, face_mat=G.wall_face_mat))
    parts.append(G.boxes("NbFound", [((x0, y0, 0), (x1, y1, 0.35), 0), ((x0, y0, 2.9), (x1, y1, 2.95), 0)], [M["found"]], coll))
    yc, zr = (y0 + y1) / 2, 4.9
    parts.append(G.slab("NbRoofF", (x0 - 0.5, y0 - 0.5, 2.7), (x1 + 0.5, y0 - 0.5, 2.7), (x1 + 0.5, yc, zr), (x0 - 0.5, yc, zr), 0.12,
                        [M["roof"], M["trim"]], coll))
    parts.append(G.slab("NbRoofB", (x1 + 0.5, y1 + 0.5, 2.7), (x0 - 0.5, y1 + 0.5, 2.7), (x0 - 0.5, yc, zr), (x1 + 0.5, yc, zr), 0.12,
                        [M["roof"], M["trim"]], coll))
    gv = [(x0, y0, 2.95), (x0, y1, 2.95), (x0, yc, zr - 0.05), (x1, y0, 2.95), (x1, y1, 2.95), (x1, yc, zr - 0.05)]
    parts.append(G.mesh_from("NbGables", gv, [(0, 2, 1), (3, 4, 5)], [M["nb_siding"]], coll=coll))
    gl = [((a0, y0 - 0.06, z0), (a1, y0 - 0.04, z1), 0) for (a0, z0, a1, z1) in hol[:2]]
    gl += [((x0 - 0.06, 19.5, 1.2), (x0 - 0.04, 21.3, 2.4), 0)]
    parts.append(G.boxes("NbGlass", gl, [M["glass"]], coll))
    out["house"] = parts
    # the shed: red planks, a tin roof, a door, all on one root so it can go
    sx0, sy0, sx1, sy1 = SHED
    root = _root("Shed", coll, ((sx0 + sx1) / 2, (sy0 + sy1) / 2, 0.0))
    cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    w2, d2 = (sx1 - sx0) / 2, (sy1 - sy0) / 2
    bm = bmesh.new()
    G.add_box(bm, (-w2, -d2, 0.1), (w2, d2, 2.3), 0)
    G.add_box(bm, (-0.55, -d2 - 0.03, 0.12), (0.55, -d2 + 0.01, 1.95), 2)
    G.add_box(bm, (-w2 - 0.05, -d2 - 0.05, 0.0), (w2 + 0.05, d2 + 0.05, 0.12), 3)
    # gable ends
    for s_ in (-1, 1):
        v0 = bm.verts.new((s_ * w2, -d2, 2.3)); v1 = bm.verts.new((s_ * w2, d2, 2.3)); v2 = bm.verts.new((s_ * w2, 0.0, 3.05))
        f = bm.faces.new((v0, v1, v2) if s_ > 0 else (v0, v2, v1)); f.material_index = 0
    shed_body = G.mesh_obj("ShedBody", bm, [M["shed"], M["tin"], M["trim"], M["found"]], coll)
    roofs = [G.slab("ShedRoofF", (-w2 - 0.3, -d2 - 0.35, 2.12), (w2 + 0.3, -d2 - 0.35, 2.12), (w2 + 0.3, 0.0, 3.1), (-w2 - 0.3, 0.0, 3.1),
                    0.04, [M["tin"], M["tin"]], coll),
             G.slab("ShedRoofB", (w2 + 0.3, d2 + 0.35, 2.12), (-w2 - 0.3, d2 + 0.35, 2.12), (-w2 - 0.3, 0.0, 3.1), (w2 + 0.3, 0.0, 3.1),
                    0.04, [M["tin"], M["tin"]], coll)]
    for o in [shed_body] + roofs:
        o.parent = root
    out["shed"], out["shed_parts"] = root, [shed_body] + roofs
    # trampoline: legs, frame, blue pad, black mat, on one root
    root = _root("Trampoline", coll, TRAMP)
    bm = bmesh.new()
    R, hgt = 1.8, 0.85
    n = 32
    for k in range(n):
        a0_, a1_ = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        G.add_cyl(bm, (R * math.cos(a0_), R * math.sin(a0_), hgt), (R * math.cos(a1_), R * math.sin(a1_), hgt), 0.03, seg=8, mi=0)
    for k in range(6):
        a = 2 * math.pi * k / 6
        G.add_cyl(bm, (R * math.cos(a), R * math.sin(a), hgt), (R * 1.04 * math.cos(a), R * 1.04 * math.sin(a), 0.0), 0.03, seg=8, mi=0)
    frame = G.mesh_obj("TrampFrame", bm, [M["steel"]], coll, smooth=True)
    bm = bmesh.new()
    res = bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=R - 0.25)
    for v in res["verts"]:
        v.co.z = hgt - 0.02
    mat_ = G.mesh_obj("TrampMat", bm, [M["tramp_mat"]], coll)
    bm = bmesh.new()
    res = bmesh.ops.create_circle(bm, cap_ends=False, segments=48, radius=R + 0.05)
    outer_ = [v for v in res["verts"]]
    inner_ = [bm.verts.new((v.co.x * (R - 0.27) / (R + 0.05), v.co.y * (R - 0.27) / (R + 0.05), 0.0)) for v in outer_]
    for i in range(48):
        bm.faces.new((inner_[i], outer_[i], outer_[(i + 1) % 48], inner_[(i + 1) % 48]))
    for v in bm.verts:
        v.co.z = hgt + 0.015
    pad = G.mesh_obj("TrampPad", bm, [M["tramp_pad"]], coll)
    for o in (frame, mat_, pad):
        o.parent = root
        o.location = (0, 0, 0)
    out["tramp"], out["tramp_parts"] = root, [frame, mat_, pad]
    # a few things lying about next door (they fly later): bins, a tyre, a barrel
    out["junk"] = [G.model("metal_trash_can", coll, (27.5, 15.0, 0.0), rot_z=20.0),
                   G.model("Barrel_01", coll, (25.8, 26.0, 0.0), rot_z=0.0),
                   G.model("garden_gnome", coll, (16.8, 15.5, 0.0), rot_z=200.0, scale=1.2)]
    return out


def mailbox(M, coll, loc=MAILBOX, name="Mailbox"):
    """A rural mailbox on a post at the road (door towards the road, -Y), flag on its side; on a root at
    the foot of the post so it can be ripped out."""
    root = _root(name, coll, loc)
    bm = bmesh.new()
    G.add_box(bm, (-0.05, -0.05, -0.45), (0.05, 0.05, 1.02), 1)
    G.add_box(bm, (-0.13, -0.3, 0.98), (0.13, 0.26, 1.02), 1)
    r, L = 0.11, 0.52
    prof = [(math.cos(math.pi * k / 12) * r, 1.02 + 0.13 + math.sin(math.pi * k / 12) * r) for k in range(13)]
    prof = [(r, 1.02)] + prof + [(-r, 1.02)]
    vs0 = [bm.verts.new((x, -L / 2 - 0.02, z)) for x, z in prof]
    vs1 = [bm.verts.new((x, L / 2 - 0.02, z)) for x, z in prof]
    bm.faces.new(vs0[::-1]); bm.faces.new(vs1)
    for i in range(len(prof)):
        f = bm.faces.new((vs0[i], vs1[i], vs1[(i + 1) % len(prof)], vs0[(i + 1) % len(prof)]))
        f.smooth = True
    G.add_box(bm, (r, 0.0, 1.18), (r + 0.012, 0.05, 1.32), 2)
    G.add_box(bm, (r, -0.06, 1.27), (r + 0.012, 0.05, 1.33), 2)
    o = G.mesh_obj(name + "Body", bm, [M["mailbox"], M["post"], M["flag"]], coll)
    o.parent = root
    return root, o


def siren(M, coll):
    """An outdoor warning siren on a tall pole: a drum with horn mouths, turning when it sounds."""
    p = SIREN
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, 12.0), 0.16, 0.12, seg=12)
    G.add_box(bm, (-0.3, -0.25, 10.4), (0.3, 0.05, 11.0), 1)       # control box
    pole = G.mesh_obj("SirenPole", bm, [M["pole"], M["siren"]], coll)
    pole.location = p
    head = _root("SirenHead", coll, p + V(0, 0, 12.2))
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, -0.25), (0, 0, 0.25), 0.22, seg=16)
    for k in range(2):
        a = math.pi * k
        d = V(math.cos(a), math.sin(a), 0)
        G.add_cyl(bm, d * 0.2, d * 0.75, 0.12, 0.34, seg=16, caps=False)
    G.add_cyl(bm, (0, 0, 0.25), (0, 0, 0.45), 0.05, seg=8)
    h = G.mesh_obj("SirenHorns", bm, [M["siren"]], coll, smooth=True)
    h.parent = head
    for poly in h.data.polygons:
        poly.use_smooth = True
    return pole, head


def power_poles(M, coll, y=-5.6, spacing=42.0, x0=-420.0, x1=420.0):
    """Wooden poles with a crossarm along the road, three sagging wires."""
    bm = bmesh.new()
    wires = bmesh.new()
    xs = [x0 + spacing * i for i in range(int((x1 - x0) / spacing) + 1)]
    rnd = random.Random(3)
    for x in xs:
        lean = rnd.uniform(-0.15, 0.15)
        G.add_cyl(bm, (x, y, -0.5), (x + lean, y, 9.0), 0.15, 0.11, seg=10, mi=0)
        G.add_box(bm, (x + lean - 0.06, y - 1.1, 8.3), (x + lean + 0.06, y + 1.1, 8.45), 0)
        for dy in (-0.95, 0.0, 0.95):
            G.add_cyl(bm, (x + lean, y + dy, 8.45), (x + lean, y + dy, 8.62), 0.04, seg=6, mi=1)
    for a, b in zip(xs, xs[1:]):
        for dy in (-0.95, 0.0, 0.95):
            pts = []
            for k in range(13):
                t = k / 12
                pts.append(V(a + (b - a) * t, y + dy, 8.6 - 0.9 * 4 * t * (1 - t)))
            for p0, p1 in zip(pts, pts[1:]):
                G.add_cyl(wires, p0, p1, 0.012, seg=4, mi=0, caps=False)
    poles = G.mesh_obj("PowerPoles", bm, [M["pole"], M["siren"]], coll)
    w = G.mesh_obj("Wires", wires, [M["wire"]], coll)
    return poles, w


def distance(M, coll):
    """Far farms and tree lines on the horizon, and a few trees nearer by."""
    rnd = random.Random(5)
    objs = []
    farms = [(-620, -900), (480, -1300), (-1400, 600), (900, 1100), (1800, -400), (-300, 1600)]
    bm = bmesh.new()
    for fx, fy in farms:
        w, d, h = rnd.uniform(10, 16), rnd.uniform(8, 11), rnd.uniform(5, 7)
        G.add_box(bm, (fx - w / 2, fy - d / 2, 0), (fx + w / 2, fy + d / 2, h), 0)
        G.add_box(bm, (fx + w, fy - 6, 0), (fx + w + 14, fy + 6, 9), 1)           # a barn
        G.add_cyl(bm, (fx - w, fy, 0), (fx - w, fy, 16), 3.2, seg=12, mi=2)        # a silo
    objs.append(G.mesh_obj("Farms", bm, [M["nb_siding"], M["shed"], M["steel"]], coll))
    # nearer trees: by the neighbour's house and down the road
    trees = []
    for (x, y, s) in [(44.0, 30.0, 1.6), (-34.0, 40.0, 1.9), (-60.0, -30.0, 1.4), (70.0, -26.0, 1.7), (-26.0, 18.0, 1.3)]:
        trees.append(G.model("tree_small_02", coll, (x, y, 0.0), rot_z=rnd.uniform(0, 360), scale=s))
    return objs, trees


def build_all():
    M = materials()
    coll = S.collection("Set")
    lot_coll = S.collection("Lot")
    out = {"M": M}
    out.update(ground(M, coll))
    root = _root("Lot", lot_coll, ((LOT[0] + LOT[2]) / 2, (LOT[1] + LOT[3]) / 2, 0.0))   # turns about the lot's centre
    out["lot_root"] = root
    cl, roots = clod(M, lot_coll)
    out["clod"], out["roots"] = cl, roots
    out["house"] = house(M, lot_coll)
    out["bath"] = bathroom(M, lot_coll)
    out.update({"lot_" + k: v for k, v in lot(M, lot_coll).items()})
    top = [o for o in lot_coll.objects if o.parent is None and o is not root]
    _hang(top, root)
    out["nb"] = neighbour(M, coll)
    out["mailbox"], out["mailbox_body"] = mailbox(M, coll)
    out["siren_pole"], out["siren_head"] = siren(M, coll)
    out["poles"], out["wires"] = power_poles(M, coll)
    out["far"], out["trees"] = distance(M, coll)
    return out
