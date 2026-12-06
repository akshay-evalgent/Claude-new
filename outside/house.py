"""Your house: a two-storey house in light blue siding with a front porch, an attached garage, a brick
chimney on the west gable, and a real ground floor inside (living room, front hall with stairs, kitchen).

World (metres): front wall outer face y = YF (facing the street, +Y), back wall y = YB; x HX0..HX1.
Ground floor at z = FL, ceiling CEIL; eaves at EAVE, ridge (along X) at RIDGE above y = YC.
  living room  x HX0..-1.0, y -19..YF      hall  x -0.9..1.8      kitchen  y YB..-19 (full width)
  front door   x -0.5..0.5 (hinged at +x, opens inwards)             porch  x PX0..PX1, y YF..PY
"""
import math, os
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import geo as G
from geo import V

HX0, HX1, YF, YB, T = -6.0, 6.0, -13.0, -23.0, 0.2
FL, CEIL, EAVE, RIDGE, YC = 0.5, 3.2, 6.0, 8.5, -18.0
PX0, PX1, PY, PZ = -1.7, 2.1, -11.2, 0.42
GX0, GX1, GY0, GY1, GZ = 6.0, 12.0, -21.0, -13.6, 3.2
CHIM = (-6.75, -6.0, -20.7, -19.5, 9.6)          # x0, x1, y0, y1, top
WIN_FRONT = {  # name: (x0, z0, x1, z1)
    "living": (-4.7, 1.25, -2.3, 2.65), "study": (2.7, 1.25, 4.5, 2.65),
    "up1": (-4.15, 3.95, -2.85, 5.35), "up2": (-0.65, 3.95, 0.65, 5.35), "up3": (2.95, 3.95, 4.25, 5.35),
}
WIN_BACK = {"kitchen": (-4.2, 1.5, -2.6, 2.6), "upb1": (-4.1, 3.95, -2.9, 5.35), "upb2": (2.9, 3.95, 4.1, 5.35)}
DOOR = (-0.5, FL, 0.5, 2.6)
FRIDGE = (-5.72, -4.87, -19.12, 2.32)            # x0, x1, back (wall) y, height above FL
TV_AT = V(HX0 + T + 0.03, -16.1, FL + 1.12)      # screen centre, facing +X
SOFA_AT = V(-2.45, -16.1, FL)
STAIR = dict(x0=0.78, x1=1.78, y0=-14.65, rise=0.18, run=0.27, n=15)
A = os.path.join(os.environ["QS_SCRATCH"], "assets")


def materials(M):
    M["siding"] = S.pbr("YourSiding", "exterior_wall_cladding", 2.4, (2.3, 2.85, 3.35))
    M["htrim"] = G.paint("YourTrim", (0.9, 0.9, 0.88), 0.4, 0.12)
    M["hroof"] = S.pbr("YourRoof", "grey_roof_tiles", 2.4, (0.42, 0.42, 0.44))
    M["plaster"] = S.pbr("Plaster", "painted_plaster_wall", 2.0, (0.92, 0.89, 0.82))
    M["ceiling"] = S.pbr("Ceiling", "painted_plaster_wall", 2.0, (0.95, 0.94, 0.92))
    M["floor"] = S.pbr("Floor", "laminate_floor_02", 1.6, (0.95, 0.85, 0.75))
    M["brick"] = S.pbr("Brick", "red_brick_03", 1.4, (0.9, 0.85, 0.82))
    M["fdoor"] = G.paint("FrontDoor", (0.36, 0.05, 0.04), 0.35, 0.12)
    M["brass"] = S.flat("Brass", (0.75, 0.55, 0.25), 0.25, 1.0)
    M["steel"] = S.flat("Steel", (0.6, 0.6, 0.62), 0.3, 1.0)
    M["cabinet"] = G.paint("Cabinets", (0.84, 0.86, 0.84), 0.35, 0.1)
    M["counter"] = S.flat("Countertop", (0.08, 0.08, 0.085), 0.25, 0.0, 0.4)
    M["fridge"] = S.flat("FridgeWhite", (0.86, 0.87, 0.88), 0.25, 0.0, 0.3)
    M["fridge_in"] = S.flat("FridgeInside", (0.92, 0.93, 0.95), 0.4)
    M["shelf"] = shelf_glass()
    M["rug"] = S.pbr("Rug", "dirty_carpet", 1.2, (0.7, 0.55, 0.45))
    M["curtain"] = curtain_material()
    M["tvbody"] = S.flat("TVBody", (0.01, 0.01, 0.012), 0.3, 0.2)
    M["hglass"] = house_glass()
    M["stand"] = S.pbr("TVStand", "fine_grained_wood", 0.8, (0.55, 0.42, 0.32))
    return M


def house_glass():
    """Window glass that light (and shadows) pass through: mostly clear, a dark reflective sheen on top."""
    m, nt, b = S._new_mat("HouseGlass")
    b.inputs["Base Color"].default_value = (0.02, 0.025, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Metallic"].default_value = 0.6
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    lp = nt.nodes.new("ShaderNodeLightPath")
    fac = S._math(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], 0.72)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mix.inputs[0]); nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def shelf_glass():
    m, nt, b = S._new_mat("ShelfGlass")
    b.inputs["Base Color"].default_value = (0.9, 0.95, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = 1.0
    return m


def curtain_material():
    """Heavy curtains that glow when light hits them from behind (so a shadow outside reads on them)."""
    m, nt, b = S._new_mat("Curtain")
    d = os.path.join(A, "tex", "velour_velvet")
    mp, _ = S._mapping(nt, 0.6)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(diff.outputs["Color"], bw.inputs[0])   # the velvet is red: keep its pile, lose the hue
    col = S._mix(nt, 1.0, S._math(nt, "MULTIPLY", bw.outputs[0], 2.2), (0.78, 0.66, 0.5), blend="MULTIPLY")
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Sheen Weight"].default_value = 0.4
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(S._mix(nt, 1.0, col, (1.0, 0.85, 0.6), blend="MULTIPLY"), tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.45
    nt.links.new(b.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


# ============================================================================= shell
def shell(M, coll):
    out = {}
    hol_f = list(WIN_FRONT.values()) + [DOOR]
    hol_b = list(WIN_BACK.values())
    mats = [M["siding"], M["plaster"], M["htrim"]]
    bx = []
    # front and back walls (ground floor + upper floor in one), side walls
    bx += G.wall("x", YF, T, HX0, HX1, FL, EAVE, hol_f, 0, 1, 2, sign=1)
    bx += G.wall("x", YB, T, HX0, HX1, FL, EAVE, hol_b, 0, 1, 2, sign=-1)
    bx += G.wall("y", HX0, T, YB + T, YF - T, FL, EAVE, [], 0, 1, 2, sign=-1)
    bx += G.wall("y", HX1, T, YB + T, YF - T, FL, EAVE, [], 0, 1, 2, sign=1)
    out["walls"] = G.boxes("HouseWalls", bx, mats, coll, face_mat=G.wall_face_mat)
    # the foundation and the floor
    out["floor"] = G.boxes("HouseFloor", [((HX0, YB, -0.15), (HX1, YF, FL), 0)], [M["floor"], M["found"]], coll,
                           face_mat=lambda n, b: 0 if n.z > 0.5 else 1)
    # interior walls (plaster both sides)
    iw = []
    for (p0, q0, p1, q1) in G.rect_minus((-19.0, FL, YF - T, CEIL), [(-18.4, FL, -16.6, 2.6)]):
        iw.append(((-1.0, p0, q0), (-0.88, p1, q1), 0))
    for (p0, q0, p1, q1) in G.rect_minus((HX0 + T, FL, HX1 - T, CEIL), [(-0.7, FL, 0.5, 2.6), (-4.6, FL, -2.6, 2.6)]):
        iw.append(((p0, -19.12, q0), (p1, -19.0, q1), 0))
    iw.append(((1.8, -19.0, FL), (1.92, YF - T, CEIL), 0))
    out["inner"] = G.boxes("InnerWalls", iw, [M["plaster"]], coll)
    out["ceiling"] = S.box("Ceiling", (HX0 + T, YB + T, CEIL), (HX1 - T, YF - T, CEIL + 0.25), M["ceiling"], coll)
    out["upstairs"] = S.box("Upstairs", (HX0 + T, YB + T, CEIL + 0.25), (HX1 - T, YF - T, EAVE), M["dark"], coll)
    # roof, ridge along X, side gables
    ov = 0.45
    zf = EAVE - ov * (RIDGE - EAVE) / ((YF - YB) / 2)
    p_front = [(HX0 - ov, YF + ov, zf), (HX1 + ov, YF + ov, zf), (HX1 + ov, YC, RIDGE), (HX0 - ov, YC, RIDGE)]
    p_front = [p_front[1], p_front[0], p_front[3], p_front[2]]
    p_back = [(HX0 - ov, YB - ov, zf), (HX1 + ov, YB - ov, zf), (HX1 + ov, YC, RIDGE), (HX0 - ov, YC, RIDGE)]
    out["roof_f"] = G.slab("RoofFront", *p_front, 0.16, [M["hroof"], M["htrim"]], coll, 0, 1, 1)
    out["roof_b"] = G.slab("RoofBack", *p_back, 0.16, [M["hroof"], M["htrim"]], coll, 0, 1, 1)
    gab = []
    for xx, sg in ((HX0, -1), (HX1, 1)):
        gab.append(G.mesh_from("Gable", [(xx, YB, EAVE), (xx, YF, EAVE), (xx, YC, RIDGE - 0.05)],
                               [(0, 1, 2) if sg > 0 else (0, 2, 1)], [M["siding"]], coll=coll))
    out["gables"] = gab
    # fascia and gutters on the front and back eaves
    fb = [((HX0 - ov, YF + ov - 0.03, zf - 0.22), (HX1 + ov, YF + ov + 0.02, zf + 0.02), 0),
          ((HX0 - ov, YF + ov + 0.02, zf - 0.2), (HX1 + ov, YF + ov + 0.14, zf - 0.08), 0),
          ((HX0 - ov, YB - ov - 0.02, zf - 0.22), (HX1 + ov, YB - ov + 0.03, zf + 0.02), 0)]
    for xx in (HX0 + 0.12, HX1 - 0.12):                         # corner boards
        fb.append(((xx - 0.12, YF - 0.0, FL - 0.05), (xx + 0.12, YF + 0.04, EAVE), 0))
    fb.append(((HX0 - 0.03, YF - 10.0, FL - 0.05), (HX0 + 0.0, YF - 9.85, EAVE), 0))
    out["fascia"] = G.boxes("Fascia", fb, [M["htrim"]], coll)
    out["eave_z"] = zf
    out["gutter_y"] = YF + ov + 0.08
    # chimney on the west gable
    x0, x1, y0, y1, top = CHIM
    out["chimney"] = G.boxes("Chimney", [((x0, y0, 0.0), (x1, y1, top - 0.25), 0), ((x0 - 0.06, y0 - 0.06, top - 0.25), (x1 + 0.06, y1 + 0.06, top), 0)],
                             [M["brick"]], coll)
    # the chimney's flue: a dark hole in the cap
    out["flue"] = S.box("Flue", ((x0 + x1) / 2 - 0.2, (y0 + y1) / 2 - 0.25, top - 0.4), ((x0 + x1) / 2 + 0.2, (y0 + y1) / 2 + 0.25, top + 0.005), M["dark"], coll)
    out["flue_top"] = V((x0 + x1) / 2, (y0 + y1) / 2, top)
    return out


def windows(M, coll):
    """Frames, sills, muntins and glass for every window; the front door's frame."""
    bx = []
    for walls, yy, sg in ((WIN_FRONT, YF, 1), (WIN_BACK, YB, -1)):
        for name, (a, zb, b, zt) in walls.items():
            o = sg * 0.06
            bx += [((a - 0.1, yy, zb - 0.1), (b + 0.1, yy + o, zb), 0), ((a - 0.1, yy, zt), (b + 0.1, yy + o, zt + 0.12), 0),
                   ((a - 0.1, yy, zb), (a, yy + o, zt), 0), ((b, yy, zb), (b + 0.1, yy + o, zt), 0),
                   ((a - 0.14, yy, zb - 0.14), (b + 0.14, yy + sg * 0.12, zb - 0.1), 0),
                   ((a, yy - sg * 0.1, zb + (zt - zb) / 2 - 0.025), (b, yy - sg * 0.06, zb + (zt - zb) / 2 + 0.025), 0),
                   ((a, yy - sg * 0.11, zb), (b, yy - sg * 0.09, zt), 1)]
            n_m = 3 if (b - a) > 2 else 1
            for k in range(1, n_m + 1):
                xm = a + (b - a) * k / (n_m + 1)
                bx.append(((xm - 0.02, yy - sg * 0.1, zb), (xm + 0.02, yy - sg * 0.06, zt), 0))
            if zb < 3.0:                                           # inside sill
                bx.append(((a - 0.08, yy - sg * (T + 0.1), zb - 0.05), (b + 0.08, yy - sg * T, zb), 0))
    a, zb, b, zt = DOOR
    bx += [((a - 0.12, YF, FL), (a, YF + 0.07, zt + 0.12), 0), ((b, YF, FL), (b + 0.12, YF + 0.07, zt + 0.12), 0),
           ((a - 0.12, YF, zt), (b + 0.12, YF + 0.07, zt + 0.12), 0),
           ((a - 0.1, YF - T - 0.02, FL), (a, YF - T, zt + 0.1), 0), ((b, YF - T - 0.02, FL), (b + 0.1, YF - T, zt + 0.1), 0),
           ((a - 0.1, YF - T - 0.02, zt), (b + 0.1, YF - T, zt + 0.1), 0)]
    return G.boxes("Windows", bx, [M["htrim"], M["hglass"]], coll)


def front_door(M, coll):
    """The front door on a hinge at its +x edge (rotate the hinge about Z, positive = opens inwards)."""
    a, zb, b, zt = DOOR
    hinge = bpy.data.objects.new("DoorHinge", None); S.link(hinge, coll)
    hinge.location = (b - 0.01, YF - 0.1, FL)
    bm = bmesh.new()
    w, h, t = b - a - 0.02, zt - zb - 0.012, 0.05
    G.add_box(bm, (-w, -t / 2, 0.008), (0.0, t / 2, h), 0)
    for (u0, v0, u1, v1) in ((0.12, 0.12, 0.45, 0.95), (0.55, 0.12, 0.88, 0.95), (0.12, 1.1, 0.45, 1.95), (0.55, 1.1, 0.88, 1.95)):
        G.add_box(bm, (-w + u0 * w, t / 2, v0), (-w + u1 * w, t / 2 + 0.012, v1), 0)
        G.add_box(bm, (-w + u0 * w, -t / 2 - 0.012, v0), (-w + u1 * w, -t / 2, v1), 0)
    G.add_sphere(bm, (-w + 0.08, t / 2 + 0.05, 1.0), 0.03, 1)
    G.add_cyl(bm, (-w + 0.08, t / 2, 1.0), (-w + 0.08, t / 2 + 0.05, 1.0), 0.008, mi=1)
    G.add_sphere(bm, (-w + 0.08, -t / 2 - 0.05, 1.0), 0.03, 1)
    G.add_cyl(bm, (-w + 0.08, -t / 2, 1.0), (-w + 0.08, -t / 2 - 0.05, 1.0), 0.008, mi=1)
    # three deadbolts and a chain on the inside
    for z in (1.2, 1.45, 1.7):
        G.add_box(bm, (-w + 0.04, -t / 2 - 0.035, z - 0.04), (-w + 0.13, -t / 2, z + 0.04), 1)
        G.add_cyl(bm, (-w + 0.085, -t / 2 - 0.035, z), (-w + 0.085, -t / 2 - 0.06, z), 0.02, mi=1)
    d = G.mesh_obj("FrontDoor", bm, [M["fdoor"], M["brass"]], coll)
    d.parent = hinge
    return hinge, d


def porch(M, coll):
    out = {}
    pb = [((PX0, YF, 0.0), (PX1, PY, PZ), 0)]
    for k in range(3):                                                         # steps down to the walk
        pb.append(((-0.6, PY + 0.3 * k, 0.0), (0.8, PY + 0.3 * (k + 1), PZ - 0.14 * (k + 1)), 0))
    out["deck"] = G.boxes("PorchDeck", pb, [M["walk"]], coll)
    cols = []
    for xx in (PX0 + 0.15, PX1 - 0.15):
        cols.append(G.boxes("PorchCol", [((xx - 0.1, PY + 0.05, PZ), (xx + 0.1, PY + 0.25, PZ + 0.08), 0),
                                         ((xx - 0.08, PY + 0.07, PZ), (xx + 0.08, PY + 0.23, 3.0), 0),
                                         ((xx - 0.1, PY + 0.05, 2.92), (xx + 0.1, PY + 0.25, 3.0), 0)], [M["htrim"]], coll))
    out["cols"] = cols
    out["col_pts"] = [V(PX0 + 0.15, PY + 0.15, 0.0), V(PX1 - 0.15, PY + 0.15, 0.0)]
    out["roof"] = G.slab("PorchRoof", (PX0 - 0.2, YF, 3.45), (PX1 + 0.2, YF, 3.45), (PX1 + 0.2, PY - 0.25, 3.05),
                         (PX0 - 0.2, PY - 0.25, 3.05), 0.16, [M["hroof"], M["htrim"]], coll, 0, 1, 1)
    out["beam"] = S.box("PorchBeam", (PX0 - 0.1, PY + 0.03, 2.9), (PX1 + 0.1, PY + 0.27, 3.06), M["htrim"], coll)
    out["edge"] = (V(PX0 - 0.2, PY - 0.25, 3.05), V(PX1 + 0.2, PY - 0.25, 3.05))
    return out


def garage(M, coll):
    out = {}
    gb = [((GX0, GY0, 0.0), (GX0 + 0.2, GY1, GZ), 0), ((GX1 - 0.2, GY0, 0.0), (GX1, GY1, GZ), 0),
          ((GX0, GY0, 0.0), (GX1, GY0 + 0.2, GZ), 0),
          ((GX0, GY1 - 0.2, 2.3), (GX1, GY1, GZ), 0), ((GX0, GY1 - 0.2, 0.0), (GX0 + 0.55, GY1, 2.3), 0),
          ((GX1 - 0.55, GY1 - 0.2, 0.0), (GX1, GY1, 2.3), 0)]
    out["walls"] = G.boxes("GarageWalls", gb, [M["siding"]], coll)
    S.box("GarageInside", (GX0 + 0.2, GY0 + 0.2, 0.0), (GX1 - 0.2, GY1 - 0.2, GZ), M["dark"], coll)
    dr = [((GX0 + 0.55, GY1 - 0.12, 0.0), (GX1 - 0.55, GY1 - 0.08, 2.3), 0)]
    dr += [((GX0 + 0.55, GY1 - 0.08, 0.1 + k * 0.56), (GX1 - 0.55, GY1 - 0.06, 0.13 + k * 0.56), 0) for k in range(4)]
    dr += [((GX0 + 0.48, GY1 - 0.2, 2.3), (GX1 - 0.48, GY1 + 0.03, 2.42), 0), ((GX0 + 0.48, GY1 - 0.2, 0.0), (GX0 + 0.58, GY1 + 0.03, 2.42), 0),
           ((GX1 - 0.58, GY1 - 0.2, 0.0), (GX1 - 0.48, GY1 + 0.03, 2.42), 0)]
    out["door"] = G.boxes("GarageDoor", dr, [M["htrim"]], coll)
    gm, gr = (GX0 + GX1) / 2, GZ + 1.6
    roofs = []
    for sgn in (-1, 1):
        xa = GX0 - 0.35 if sgn < 0 else GX1 + 0.35
        if sgn < 0:
            p = [(xa, GY0 - 0.35, GZ - 0.09), (gm, GY0 - 0.35, gr), (gm, GY1 + 0.35, gr), (xa, GY1 + 0.35, GZ - 0.09)]
        else:
            p = [(gm, GY0 - 0.35, gr), (xa, GY0 - 0.35, GZ - 0.09), (xa, GY1 + 0.35, GZ - 0.09), (gm, GY1 + 0.35, gr)]
        roofs.append(G.slab("GarageRoof", *p, 0.16, [M["hroof"], M["htrim"]], coll, 0, 1, 1))
    out["roofs"] = roofs
    out["gable"] = G.mesh_from("GarageGable", [(GX0, GY1, GZ), (GX1, GY1, GZ), (gm, GY1, gr - 0.05)], [(0, 1, 2)], [M["siding"]], coll=coll)
    out["ridge"] = (V(gm, GY0 - 0.35, gr), V(gm, GY1 + 0.35, gr))
    return out


# ============================================================================= inside
def tv_image(path):
    """The late-night movie on the TV: a title card (an original one, made here)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), (6, 8, 12))
    d = ImageDraw.Draw(im)
    # a dark window frame with a pale glow behind it, and a silhouette in it
    d.rectangle((470, 120, 810, 520), fill=(30, 40, 52))
    d.rectangle((486, 136, 794, 504), fill=(110, 128, 140))
    d.ellipse((600, 230, 680, 310), fill=(10, 12, 14))
    d.polygon([(560, 504), (585, 330), (640, 300), (695, 330), (720, 504)], fill=(10, 12, 14))
    d.rectangle((632, 136, 648, 504), fill=(30, 40, 52)); d.rectangle((486, 312, 794, 328), fill=(30, 40, 52))
    im = im.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 92)
    d.text((W // 2, 610), "DON'T LOOK", font=f, fill=(200, 24, 18), anchor="mm")
    im.save(path)
    return path


def living_room(M, coll):
    out = {}
    # rug, TV stand, TV
    out["rug"] = S.box("Rug", (-5.2, -17.4, FL), (-1.6, -14.8, FL + 0.012), M["rug"], coll)
    sx = HX0 + T
    out["stand"] = G.boxes("TVStand", [((sx, -17.0, FL), (sx + 0.45, -15.2, FL + 0.52), 0)], [M["stand"]], coll)
    bm = bmesh.new()
    w, h = 1.24, 0.72
    c = TV_AT
    G.add_box(bm, (c.x - 0.02, c.y - w / 2 - 0.015, c.z - h / 2 - 0.015), (c.x + 0.035, c.y + w / 2 + 0.015, c.z + h / 2 + 0.015), 0)
    G.add_box(bm, (c.x - 0.02, c.y - 0.15, FL + 0.52), (c.x + 0.2, c.y + 0.15, FL + 0.535), 0)
    G.add_box(bm, (c.x - 0.0, c.y - 0.03, FL + 0.53), (c.x + 0.03, c.y + 0.03, c.z - h / 2), 0)
    out["tv"] = G.mesh_obj("TV", bm, [M["tvbody"]], coll)
    img = tv_image(os.path.join(os.environ["QS_SCRATCH"], "tv_movie.png"))
    sm = G.image_mat("TVScreen", img, 0.15, emission=1.0)
    out["tv_screen_mat"] = sm
    me = bpy.data.meshes.new("TVScreen")
    x = c.x + 0.036
    me.from_pydata([(x, c.y - w / 2, c.z - h / 2), (x, c.y + w / 2, c.z - h / 2), (x, c.y + w / 2, c.z + h / 2), (x, c.y - w / 2, c.z + h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = co
    me.materials.append(sm)
    out["tv_screen"] = S.new_obj("TVScreen", me, coll)
    # sofa, coffee table, pillows, a plant
    out["sofa"] = G.model("sofa_02", coll, SOFA_AT, -90.0, 1.0)      # facing the TV (-X)
    out["table"] = G.model("CoffeeTable_01", coll, (-3.85, -16.1, FL), 90.0, 1.0)
    out["plant"] = G.model("potted_plant_02", coll, (-5.4, -14.0, FL), 20.0, 1.2)
    out["side"] = G.model("side_table_01", coll, (-2.2, -14.35, FL), 0.0, 1.0)
    # curtains on a rod across the living-room window (two panels that slide)
    a, zb, b, zt = WIN_FRONT["living"]
    yy = YF - T - 0.12
    rod = G.boxes("CurtainRod", [((a - 0.3, yy - 0.015, zt + 0.2), (b + 0.3, yy + 0.015, zt + 0.23), 0)], [M["steel"]], coll)
    panels = []
    for k, (p0, p1) in enumerate(((a - 0.28, (a + b) / 2), ((a + b) / 2, b + 0.28))):
        pn = curtain_panel("Curtain%d" % k, p1 - p0, zt + 0.2 - (FL + 0.05), M["curtain"], coll)
        pn.location = (p0 if k == 0 else p1, yy, FL + 0.05)
        if k == 1:
            pn.scale.x = -1
        panels.append(pn)
    out["curtains"] = panels
    out["rod"] = rod
    return out


def curtain_panel(name, width, height, mat, coll, folds=9):
    """A pleated curtain panel: x 0..width (from its outer edge), z 0..height, pleats in y."""
    nx, nz = folds * 8, 6
    verts, faces = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u = i / nx
            verts.append((u * width, 0.045 * math.sin(u * folds * 2 * math.pi), height * j / nz))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    o = G.mesh_from(name, verts, faces, [mat], coll=coll, smooth=True)
    o.modifiers.new("t", "SOLIDIFY").thickness = 0.006
    return o


def kitchen(M, coll):
    out = {}
    yb = YB + T
    kb = []
    # base cabinets along the back wall, a counter top, a sink under the window
    kb.append(((HX0 + T, yb, FL), (-0.8, yb + 0.6, FL + 0.86), 0))
    kb.append(((HX0 + T, yb, FL + 0.86), (-0.8, yb + 0.64, FL + 0.9), 1))
    for k in range(9):
        x0 = HX0 + T + 0.03 + k * 0.555
        kb.append(((x0, yb + 0.6, FL + 0.12), (x0 + 0.52, yb + 0.62, FL + 0.82), 0))
    # upper cabinets either side of the window
    for (x0, x1) in ((HX0 + T, -4.4), (-2.4, -0.8)):
        kb.append(((x0, yb, FL + 1.45), (x1, yb + 0.35, FL + 2.3), 0))
    out["cabinets"] = G.boxes("Kitchen", kb, [M["cabinet"], M["counter"]], coll)
    out["sink"] = S.box("Sink", (-3.8, yb + 0.12, FL + 0.82), (-3.0, yb + 0.5, FL + 0.905), M["steel"], coll)
    out["faucet"] = G.boxes("Faucet", [((-3.44, yb + 0.05, FL + 0.9), (-3.36, yb + 0.1, FL + 1.18), 0),
                                       ((-3.44, yb + 0.05, FL + 1.12), (-3.36, yb + 0.3, FL + 1.18), 0)], [M["steel"]], coll)
    out["fridge"] = fridge(M, coll)
    return out


def fridge(M, coll):
    """A fridge against the kitchen's north wall, facing -Y; its door (hinged at -x) swings open to
    -angle. Inside: white walls, glass shelves, a light, and nothing but a jar of pickles."""
    x0, x1, yw, H = FRIDGE
    D = 0.72
    y0 = yw - D                                    # front face
    t = 0.04
    bm = bmesh.new()
    G.add_box(bm, (x0, yw - t, FL), (x1, yw, FL + H), 0)           # back
    G.add_box(bm, (x0, y0, FL), (x0 + t, yw, FL + H), 0)           # sides
    G.add_box(bm, (x1 - t, y0, FL), (x1, yw, FL + H), 0)
    G.add_box(bm, (x0, y0, FL), (x1, yw, FL + 0.1), 0)              # bottom
    G.add_box(bm, (x0, y0, FL + H - t), (x1, yw, FL + H), 0)        # top
    G.add_box(bm, (x0 + t, yw - t - 0.005, FL + 0.1), (x1 - t, yw - t, FL + H - t), 1)    # inner liner (white)
    body = G.mesh_obj("Fridge", bm, [M["fridge"], M["fridge_in"]], coll)
    bm = bmesh.new()
    for z in (0.55, 1.0, 1.42):
        G.add_box(bm, (x0 + t, y0 + 0.06, FL + z), (x1 - t, yw - t, FL + z + 0.008), 0)
    G.add_box(bm, (x0 + t, y0 + 0.06, FL + 1.78), (x1 - t, yw - t, FL + 1.8), 1)          # the freezer floor
    shelves = G.mesh_obj("FridgeShelves", bm, [M["shelf"], M["fridge_in"]], coll)
    # the light: a glowing strip under the top, and a lamp
    lamp_m = G.emit_mat("FridgeLamp", (1.0, 0.97, 0.9), 6.0)
    strip = S.box("FridgeLampStrip", (x0 + 0.25, yw - 0.25, FL + 1.7), (x1 - 0.25, yw - 0.12, FL + 1.72), lamp_m, coll)
    ld = bpy.data.lights.new("FridgeLight", "POINT"); ld.energy = 0.0; ld.shadow_soft_size = 0.1; ld.color = (1.0, 0.96, 0.88)
    lo = bpy.data.objects.new("FridgeLight", ld); S.link(lo, coll); lo.location = ((x0 + x1) / 2, yw - 0.3, FL + 1.62)
    # the door: hinge at x0, door slab in front
    hinge = bpy.data.objects.new("FridgeHinge", None); S.link(hinge, coll)
    hinge.location = (x0, y0, FL)
    bm = bmesh.new()
    w = x1 - x0
    G.add_box(bm, (0.0, -0.06, 0.02), (w, 0.0, H - 0.01), 0, 0.01)
    G.add_box(bm, (0.04, 0.0, 0.1), (w - 0.04, 0.02, H - 0.08), 1)              # inner door panel
    for z in (0.35, 0.8, 1.2):                                                  # door bins
        G.add_box(bm, (0.08, 0.02, z), (w - 0.08, 0.12, z + 0.1), 1)
    G.add_box(bm, (w - 0.07, -0.11, 0.9), (w - 0.04, -0.06, 1.5), 2)            # handle
    door = G.mesh_obj("FridgeDoor", bm, [M["fridge"], M["fridge_in"], M["steel"]], coll)
    door.parent = hinge
    return {"body": body, "shelves": shelves, "strip": strip, "lamp": lo, "lamp_mat": lamp_m, "hinge": hinge, "door": door,
            "front_y": y0, "inside": V((x0 + x1) / 2, yw - 0.1, FL + 1.15)}


def stairs(M, coll):
    s = STAIR
    bx = []
    for k in range(s["n"]):
        yk = s["y0"] - k * s["run"]
        bx.append(((s["x0"], yk - s["run"], FL), (s["x1"], yk, FL + s["rise"] * (k + 1)), 0))
        bx.append(((s["x0"], yk - 0.02, FL + s["rise"] * (k + 1)), (s["x1"], yk + 0.02, FL + s["rise"] * (k + 1) + 0.025), 1))
    st = G.boxes("Stairs", bx, [M["cabinet"], M["stand"]], coll)
    # banister on the open side
    bm = bmesh.new()
    n = s["n"]
    for k in range(0, n, 1):
        yk = s["y0"] - k * s["run"] - s["run"] / 2
        z = FL + s["rise"] * (k + 1)
        G.add_box(bm, (s["x0"] + 0.02, yk - 0.015, z), (s["x0"] + 0.05, yk + 0.015, z + 0.85), 0)
    p0 = V(s["x0"] + 0.035, s["y0"] + 0.05, FL + 0.95 + 0.18)
    p1 = V(s["x0"] + 0.035, s["y0"] - n * s["run"], FL + s["rise"] * n + 0.95)
    G.add_cyl(bm, p0, p1, 0.03, mi=1, seg=10)
    G.add_box(bm, (s["x0"] - 0.0, s["y0"] - 0.08, FL), (s["x0"] + 0.1, s["y0"] + 0.02, FL + 1.15), 1)    # newel post
    ban = G.mesh_obj("Banister", bm, [M["htrim"], M["stand"]], coll)
    return {"stairs": st, "banister": ban}


def build_all(M):
    materials(M)
    coll = S.collection("House")
    H = shell(M, coll)
    H["windows"] = windows(M, coll)
    H["door_hinge"], H["door"] = front_door(M, coll)
    H["porch"] = porch(M, coll)
    H["garage"] = garage(M, coll)
    icoll = S.collection("Inside")
    H["living"] = living_room(M, icoll)
    H["kitchen"] = kitchen(M, icoll)
    H["stairs"] = stairs(M, icoll)
    return H
