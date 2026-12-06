"""The street: road, curbs, parkways, sidewalks, lawns and driveways, the neighbours' houses (two-storey,
siding, porch, garage), trees, shrubs, street lamps, a hydrant, your mailbox.

World (metres): lawn level z = 0, the road surface ROAD_Z below it. The street runs along X; your
side is y < 0 (houses face +Y), the far side y > 0 (houses face -Y).
  road |y| < ROAD_Y, parkway (grass) to PARK_Y, sidewalk to WALK_Y, then front lawns.
"""
import math, random
import bpy
from mathutils import Vector

import sets as S
import geo as G
import yard as YD                      # the tomato short's yard: lawn material, broadleaf trees

ROAD_Y, PARK_Y, WALK_Y = 4.0, 5.0, 6.4
ROAD_Z = -0.14
DRIVE = (6.6, 11.4)                    # your driveway's x range (house.py puts the garage behind it)
MAILBOX = Vector((3.6, -4.55, 0.0))
LADY_HOUSE = (0.0, 13.0)               # across the street, opposite yours (front wall y)


def materials(M):
    M["lawn"] = YD.lawn_material()
    M["road"] = S.pbr("Road", "asphalt_02", 4.0, (0.78, 0.78, 0.8))
    M["walk"] = S.pbr("Sidewalk", "concrete_pavement", 2.2, (0.92, 0.9, 0.86))
    M["curb"] = S.pbr("Curb", "rough_concrete", 1.0, (0.85, 0.84, 0.8))
    M["found"] = S.pbr("Foundation", "rough_concrete", 1.2, (0.7, 0.69, 0.66))
    M["roof"] = S.pbr("RoofTiles", "grey_roof_tiles", 2.4, (0.5, 0.49, 0.48))
    M["trim"] = G.paint("Trim", (0.86, 0.86, 0.84), 0.4, 0.15)
    M["glass"] = window_glass()
    M["dark"] = S.flat("Dark", (0.015, 0.015, 0.016), 0.6)
    M["leaf"] = YD.tree_leaf_material()
    M["bark"] = S.pbr("Bark", "rough_concrete", 0.8, (0.32, 0.25, 0.2))
    M["mailbox"] = S.flat("MailboxMetal", (0.06, 0.06, 0.065), 0.35, 0.8)
    M["flag"] = G.paint("MailFlag", (0.6, 0.03, 0.02), 0.4, 0.1)
    M["post"] = S.pbr("Post", "fine_grained_wood", 0.6, (0.8, 0.7, 0.6))
    for k, (tex, col) in {"nb_a": ("exterior_wall_cladding", (0.86, 0.8, 0.64)), "nb_b": ("weathered_plank_siding", (0.66, 0.76, 0.72)),
                          "nb_c": ("exterior_wall_cladding", (0.7, 0.74, 0.82)), "nb_d": ("weathered_plank_siding", (0.9, 0.86, 0.78)),
                          "nb_e": ("exterior_wall_cladding", (0.82, 0.66, 0.58))}.items():
        g = (2.7, 2.7, 2.7) if tex == "exterior_wall_cladding" else (5.2, 6.4, 7.8)   # the textures are dark
        M[k] = S.pbr("Siding_" + k, tex, 2.4, tuple(c * gg for c, gg in zip(col, g)))
    for k, col in {"door_a": (0.08, 0.18, 0.3), "door_b": (0.35, 0.05, 0.04), "door_c": (0.1, 0.2, 0.12),
                   "door_d": (0.12, 0.1, 0.08), "door_e": (0.4, 0.3, 0.06)}.items():
        M[k] = G.paint("Door_" + k, col, 0.35, 0.15)
    return M


def window_glass():
    m, nt, b = S._new_mat("WindowGlass")
    b.inputs["Base Color"].default_value = (0.02, 0.025, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Metallic"].default_value = 0.55
    b.inputs["Coat Weight"].default_value = 1.0
    return m


# ============================================================================= ground
def ground(M, coll):
    big = 70.0
    out = {}
    # road and curbs
    S.box("Road", (-big, -ROAD_Y, ROAD_Z - 0.2), (big, ROAD_Y, ROAD_Z), M["road"], coll)
    G.boxes("Curbs", [((-big, -ROAD_Y - 0.15, ROAD_Z - 0.2), (big, -ROAD_Y, 0.0), 0),
                      ((-big, ROAD_Y, ROAD_Z - 0.2), (big, ROAD_Y + 0.15, 0.0), 0)], [M["curb"]], coll)
    # sidewalks (both sides)
    G.boxes("Sidewalks", [((-big, -WALK_Y, -0.1), (big, -PARK_Y, 0.02), 0), ((-big, PARK_Y, -0.1), (big, WALK_Y, 0.02), 0)],
            [M["walk"]], coll)
    # driveways: yours, and the far side's (at the neighbours' garages)
    drives = [(DRIVE[0], -14.0, DRIVE[1], -ROAD_Y - 0.15)]
    for nb in NEIGHBOURS:
        gx0, gx1 = nb["garage_x"]
        if nb["side"] > 0:
            drives.append((nb["cx"] + gx0 + 0.2, ROAD_Y + 0.15, nb["cx"] + gx1 - 0.2, nb["y"] + 0.45))
        else:
            drives.append((nb["cx"] - gx1 + 0.2, nb["y"] - 0.45, nb["cx"] - gx0 - 0.2, -ROAD_Y - 0.15))
    G.boxes("Driveways", [((x0, y0, -0.1), (x1, y1, 0.025), 0) for x0, y0, x1, y1 in drives], [M["walk"]], coll)
    # front walks to the porches
    walks = [(-0.6, -11.0, 0.8, -WALK_Y)]
    for nb in NEIGHBOURS:
        if nb["side"] > 0:
            walks.append((nb["cx"] - 0.7, WALK_Y, nb["cx"] + 0.7, nb["y"] - 1.9))
        else:
            walks.append((nb["cx"] - 0.7, nb["y"] + 1.9, nb["cx"] + 0.7, -WALK_Y))
    G.boxes("Walks", [((x0, y0, -0.1), (x1, y1, 0.022), 0) for x0, y0, x1, y1 in walks], [M["walk"]], coll)
    # lawns: one big sheet each side, parkways between curb and sidewalk
    G.mesh_from("LawnNear", [(-big, -big, 0), (big, -big, 0), (big, -WALK_Y, 0), (-big, -WALK_Y, 0)], [(0, 1, 2, 3)], [M["lawn"]], coll=coll)
    G.mesh_from("LawnFar", [(-big, WALK_Y, 0), (big, WALK_Y, 0), (big, big, 0), (-big, big, 0)], [(0, 1, 2, 3)], [M["lawn"]], coll=coll)
    G.mesh_from("ParkNear", [(-big, -PARK_Y, 0), (big, -PARK_Y, 0), (big, -ROAD_Y - 0.15, 0), (-big, -ROAD_Y - 0.15, 0)], [(0, 1, 2, 3)], [M["lawn"]], coll=coll)
    G.mesh_from("ParkFar", [(-big, ROAD_Y + 0.15, 0), (big, ROAD_Y + 0.15, 0), (big, PARK_Y, 0), (-big, PARK_Y, 0)], [(0, 1, 2, 3)], [M["lawn"]], coll=coll)
    return out


# ============================================================================= neighbours' houses
# side: +1 = across the street (front faces -Y), -1 = your side (front faces +Y). y = front wall line.
NEIGHBOURS = [
    dict(name="NbLady", cx=0.0, y=13.0, side=1, W=11.0, D=9.0, siding="nb_a", door="door_a", garage_x=(-11.2, -6.4), porch=True, storeys=2),
    dict(name="NbWest", cx=-17.0, y=14.0, side=1, W=10.0, D=9.0, siding="nb_b", door="door_b", garage_x=(5.4, 9.8), porch=False, storeys=1),
    dict(name="NbEast", cx=17.0, y=12.5, side=1, W=11.0, D=9.5, siding="nb_c", door="door_c", garage_x=(-10.6, -6.2), porch=True, storeys=2),
    dict(name="NbNextW", cx=-21.0, y=-13.5, side=-1, W=11.0, D=9.0, siding="nb_d", door="door_d", garage_x=(5.6, 10.0), porch=True, storeys=2),
    dict(name="NbNextE", cx=25.5, y=-14.0, side=-1, W=10.0, D=9.0, siding="nb_e", door="door_e", garage_x=(-9.8, -5.6), porch=False, storeys=1),
    dict(name="NbFarW", cx=-35.0, y=13.5, side=1, W=11.0, D=9.0, siding="nb_c", door="door_d", garage_x=(5.6, 10.0), porch=True, storeys=2),
    dict(name="NbFarE", cx=35.0, y=13.0, side=1, W=10.0, D=9.0, siding="nb_d", door="door_a", garage_x=(-9.8, -5.4), porch=False, storeys=2),
]


def neighbour_house(nb, M, coll):
    """Built in local space (front wall outer face at y = 0, the house towards +y, the front facing -y),
    then rotated so it faces the street."""
    W, D = nb["W"], nb["D"]
    root = bpy.data.objects.new(nb["name"], None); S.link(root, coll)
    if nb["side"] > 0:
        root.location = (nb["cx"], nb["y"], 0); root.rotation_euler = (0, 0, 0)
    else:
        root.location = (nb["cx"], nb["y"], 0); root.rotation_euler = (0, 0, math.pi)
    sid = M[nb["siding"]]
    fl = 0.45
    eave = fl + (5.6 if nb["storeys"] == 2 else 2.8)
    ridge = eave + 2.4
    x0, x1 = -W / 2, W / 2
    parts = []
    # windows and door on the front
    if nb["storeys"] == 2:
        wins = [(-W * 0.32, 1.1, 1.2, 1.35), (W * 0.3, 1.1, 1.2, 1.35), (-W * 0.32, 0.95, 3.9, 1.25),
                (0.0, 0.95, 3.9, 1.25), (W * 0.3, 0.95, 3.9, 1.25)]
    else:
        wins = [(-W * 0.3, 1.3, 1.15, 1.3), (W * 0.28, 1.1, 1.15, 1.3)]
    holes = [(cx - w / 2, zb, cx + w / 2, zb + h) for cx, w, zb, h in wins] + [(-0.5, fl, 0.5, fl + 2.1)]
    bx = G.wall("x", 0.0, 0.2, x0, x1, fl, eave, holes, 0, 0, 0, sign=-1)
    bx += [((x0, 0.0, fl), (x0 + 0.2, D, eave), 0), ((x1 - 0.2, 0.0, fl), (x1, D, eave), 0), ((x0, D - 0.2, fl), (x1, D, eave), 0)]
    bx = [(b[0], b[1], 0) for b in bx]
    parts.append(G.boxes(nb["name"] + "Walls", bx, [sid], coll))
    parts.append(S.box(nb["name"] + "Found", (x0 - 0.03, -0.03, -0.1), (x1 + 0.03, D + 0.03, fl), M["found"], coll))
    parts.append(S.box(nb["name"] + "Inside", (x0 + 0.2, 0.2, fl), (x1 - 0.2, D - 0.2, eave), M["dark"], coll))
    # gable roof, ridge along x
    ov = 0.45
    yc = D / 2
    for sgn in (-1, 1):
        ya = -ov if sgn < 0 else D + ov
        zf = eave - ov * (ridge - eave) / (D / 2)
        p = [(x0 - ov, ya, zf), (x1 + ov, ya, zf), (x1 + ov, yc, ridge), (x0 - ov, yc, ridge)]
        if sgn > 0:
            p = [p[1], p[0], p[3], p[2]]
        parts.append(G.slab(nb["name"] + "Roof", *p, 0.15, [M["roof"], M["trim"]], coll, 0, 1, 1))
    for xx in (x0, x1):
        parts.append(G.mesh_from(nb["name"] + "Gable", [(xx, 0, eave), (xx, D, eave), (xx, yc, ridge - 0.05)], [(0, 1, 2) if xx > 0 else (0, 2, 1)], [sid], coll=coll))
    # trim, glass, door
    bx = []
    for cx, w, zb, h in wins:
        a, b = cx - w / 2, cx + w / 2
        bx += [((a - 0.09, -0.06, zb - 0.1), (b + 0.09, 0.0, zb), 0), ((a - 0.09, -0.06, zb + h), (b + 0.09, 0.0, zb + h + 0.11), 0),
               ((a - 0.09, -0.06, zb), (a, 0.0, zb + h), 0), ((b, -0.06, zb), (b + 0.09, 0.0, zb + h), 0),
               ((a - 0.13, -0.11, zb - 0.13), (b + 0.13, 0.0, zb - 0.09), 0),
               ((a, -0.04, zb + h / 2 - 0.025), (b, 0.0, zb + h / 2 + 0.025), 0),
               ((a, 0.0, zb), (b, 0.04, zb + h), 1)]
        # shutters
        bx += [((a - 0.5, -0.05, zb), (a - 0.12, -0.02, zb + h), 3), ((b + 0.12, -0.05, zb), (b + 0.5, -0.02, zb + h), 3)]
    bx += [((-0.6, -0.07, fl), (-0.5, 0.0, fl + 2.2), 0), ((0.5, -0.07, fl), (0.6, 0.0, fl + 2.2), 0),
           ((-0.6, -0.07, fl + 2.1), (0.6, 0.0, fl + 2.22), 0), ((-0.5, -0.0, fl), (0.5, 0.05, fl + 2.1), 2)]
    bx += [((x0 - ov, -ov - 0.02, eave - ov * 0.9 - 0.18), (x1 + ov, -ov + 0.02, eave - ov * 0.9 + 0.02), 0)]   # fascia
    parts.append(G.boxes(nb["name"] + "Trim", bx, [M["trim"], M["glass"], M[nb["door"]], M[nb["door"]]], coll))
    # porch with a shed roof and two posts
    if nb["porch"]:
        px0, px1, pd = -1.9, 1.9, 1.8
        pb = [((px0, -pd, 0.0), (px1, 0.0, fl - 0.03), 0), ((-0.7, -pd - 0.32, 0.0), (0.7, -pd, (fl - 0.03) / 2), 0)]
        parts.append(G.boxes(nb["name"] + "Porch", pb, [M["walk"]], coll))
        for xx in (px0 + 0.12, px1 - 0.12):
            parts.append(S.box(nb["name"] + "PorchPost", (xx - 0.08, -pd + 0.04, fl - 0.03), (xx + 0.08, -pd + 0.2, 3.0), M["trim"], coll))
        parts.append(G.slab(nb["name"] + "PorchRoof", (px0 - 0.15, -pd - 0.25, 3.05), (px1 + 0.15, -pd - 0.25, 3.05),
                            (px1 + 0.15, 0.0, 3.4), (px0 - 0.15, 0.0, 3.4), 0.14, [M["roof"], M["trim"]], coll, 0, 1, 1))
    # garage (one storey, front gable)
    gx0, gx1 = nb["garage_x"]
    gd = 7.0
    gz = 2.9
    gw = gx1 - gx0
    gb = [((gx0, 0.4, 0.0), (gx0 + 0.2, 0.4 + gd, gz), 0), ((gx1 - 0.2, 0.4, 0.0), (gx1, 0.4 + gd, gz), 0),
          ((gx0, 0.4 + gd - 0.2, 0.0), (gx1, 0.4 + gd, gz), 0),
          ((gx0, 0.4, 2.3), (gx1, 0.6, gz), 0), ((gx0, 0.4, 0.0), (gx0 + 0.3, 0.6, 2.3), 0), ((gx1 - 0.3, 0.4, 0.0), (gx1, 0.6, 2.3), 0)]
    parts.append(G.boxes(nb["name"] + "Garage", gb, [sid], coll))
    parts.append(G.boxes(nb["name"] + "GarageDoor", [((gx0 + 0.3, 0.48, 0.0), (gx1 - 0.3, 0.52, 2.3), 0)]
                         + [((gx0 + 0.3, 0.46, 0.08 + k * 0.55), (gx1 - 0.3, 0.48, 0.1 + k * 0.55), 0) for k in range(4)], [M["trim"]], coll))
    gr = gz + gw * 0.28
    gm = (gx0 + gx1) / 2
    for sgn in (-1, 1):
        xa = gx0 - 0.3 if sgn < 0 else gx1 + 0.3
        p = [(xa, 0.1, gz - 0.08), (gm, 0.1, gr), (gm, 0.4 + gd + 0.3, gr), (xa, 0.4 + gd + 0.3, gz - 0.08)]
        if sgn > 0:
            p = [p[0], p[3], p[2], p[1]]
        parts.append(G.slab(nb["name"] + "GarRoof", *p, 0.14, [M["roof"], M["trim"]], coll, 0, 1, 1))
    parts.append(G.mesh_from(nb["name"] + "GarGable", [(gx0, 0.4, gz), (gx1, 0.4, gz), (gm, 0.4, gr - 0.05)], [(0, 1, 2)], [sid], coll=coll))
    for o in parts:
        o.parent = root
    return root


# ============================================================================= trees, shrubs, lamps, props
def greenery(M, coll):
    trees = [(-9.0, -9.0, 8.5, 1.1), (14.5, -9.5, 7.5, 1.0), (-8.0, 9.0, 9.0, 1.15), (8.5, 8.8, 8.0, 1.0),
             (-26.0, 9.5, 9.5, 1.2), (26.0, 8.8, 9.0, 1.1), (-28.5, -9.5, 8.0, 1.0), (31.0, -10.0, 8.5, 1.1),
             (3.0, 24.0, 10.0, 1.2), (-12.0, -30.0, 10.0, 1.2), (10.0, -31.0, 9.5, 1.1), (-40.0, -10.0, 9.0, 1.1),
             (42.0, 9.0, 9.0, 1.1)]
    for i, (x, y, h, sp) in enumerate(trees):
        YD.leafy_tree("Tree%d" % i, coll, (x, y, 0), h, 51 + i, M, sp)
    shrubs = [(-5.0, -12.25), (-2.9, -12.3),                                          # yours, under the living-room window
              (-3.5, 12.2), (3.5, 12.2), (-19.0, 13.2), (-14.5, 13.2), (14.0, 11.8), (20.5, 11.8),
              (-23.5, -12.8), (-18.0, -12.7), (23.0, -13.2), (28.0, -13.2)]
    for i, (x, y) in enumerate(shrubs):
        part = "shrub_02_" + "abcd"[i % 4]
        G.model_parts("shrub_02", [part], coll, G.V(x, y, 0.0), i * 47, 0.55 + 0.1 * ((i * 7) % 3))


def street_lamps(coll):
    out = []
    for i, (x, y, rot) in enumerate(((-12.0, -4.6, 90), (14.0, 4.6, -90), (-32.0, 4.6, -90), (36.0, -4.6, 90))):
        out.append(G.model("street_lamp_01", coll, (x, y, 0.0), rot, 1.0))
    return out


def mailbox(M, coll, loc=MAILBOX, name="Mailbox"):
    """A curbside mailbox on a post (door towards the street, +Y), flag on its side."""
    import bmesh
    bm = bmesh.new()
    G.add_box(bm, (-0.045, -0.045, 0.0), (0.045, 0.045, 1.02), 1)
    G.add_box(bm, (-0.12, -0.3, 0.98), (0.12, 0.26, 1.02), 1)
    # the box: a half-cylinder on a rectangle, length along y
    r, L = 0.105, 0.5
    prof = [(math.cos(math.pi * k / 12) * r, 1.02 + 0.13 + math.sin(math.pi * k / 12) * r) for k in range(13)]
    prof = [(r, 1.02)] + prof + [(-r, 1.02)]
    vs0 = [bm.verts.new((x, -L / 2 - 0.02, z)) for x, z in prof]
    vs1 = [bm.verts.new((x, L / 2 - 0.02, z)) for x, z in prof]
    bm.faces.new(vs0); bm.faces.new(vs1[::-1])
    for i in range(len(prof)):
        f = bm.faces.new((vs0[i], vs0[(i + 1) % len(prof)], vs1[(i + 1) % len(prof)], vs1[i]))
        f.smooth = True
    G.add_box(bm, (r, -0.05, 1.18), (r + 0.012, 0.0, 1.32), 2)           # flag arm
    G.add_box(bm, (r, -0.05, 1.27), (r + 0.012, 0.06, 1.33), 2)
    o = G.mesh_obj(name, bm, [M["mailbox"], M["post"], M["flag"]], coll)
    o.location = loc
    return o


def build_all(M):
    coll = S.collection("Street")
    materials(M)
    ground(M, coll)
    houses = [neighbour_house(nb, M, coll) for nb in NEIGHBOURS]
    greenery(M, coll)
    lamps = street_lamps(coll)
    G.model("fire_hydrant", coll, (-6.5, 4.6, 0.0), 30, 1.0)
    for i, (x, y) in enumerate(((-4.8, 5.6 + 0.3), (12.0, -5.7))):
        G.model("metal_trash_can", coll, (x, y if y > 0 else y, 0.02), i * 70, 1.0)
    mb = mailbox(M, coll)
    return {"houses": houses, "lamps": lamps, "mailbox": mb}
