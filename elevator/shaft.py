"""The sets for "The Falling Elevator", built with ../quicksand/sets.py helpers and CC0 Poly Haven textures.

The car never moves: it sits at the world origin (car floor at z = 0). Everything else (the shaft walls,
the rails, the floor numbers, the landing doors, the machine at the top, the counterweight path and the
40th-floor lobby with its stairwell) hangs from SHAFT_ROOT, and the root is keyed up and down. A fall
is the shaft rushing upward past the car; the cameras that ride with the car need no tracking, and the
actor inside is posed in plain world coordinates.

Shaft-local z: floor n is at (n - 1) * FLOOR_H. The cutaway removes the -X wall (the cameras look +X).
"""
import math, os
import bmesh
import bpy
from mathutils import Vector

import sets as S

FLOOR_H = 3.5
N_FLOORS = 43
LOBBY_FLOOR = 40
LOBBY_Z = (LOBBY_FLOOR - 1) * FLOOR_H          # 136.5
TOP = N_FLOORS * FLOOR_H + 1.0                  # machine level (shaft-local)
SX, SY = 1.15, 1.25                             # shaft half sizes (inside)
CAR_X, CAR_Y, CAR_H = 0.8, 0.9, 2.42            # car half sizes / interior height
RAIL_X = 1.04
DOOR_W, DOOR_H = 0.9, 2.1
SHEAVE_R = 0.5
SHEAVE = Vector((0.0, 0.5, TOP - 1.0))          # shaft-local: cables drop from its front edge (y = 0) to the car
CABLE_XY = [(-0.09, -0.03), (-0.03, -0.03), (0.03, -0.03), (0.09, -0.03), (-0.06, 0.03), (0.06, 0.03)]
HITCH_Z = CAR_H + 0.42                          # top of the crosshead, where the ropes are fixed
STAIR_X0, STAIR_RUN, STAIR_RISE, STAIR_N = 2.6, 0.28, 0.18, 14
STAIR_Y = (-4.3, -2.7)


# ----------------------------------------------------------------------------- helpers
def boxes(name, specs, mats, coll, parent=None):
    """One mesh from many boxes: specs = [(mn, mx, material_index)]."""
    bm = bmesh.new()
    for mn, mx, mi in specs:
        (x0, y0, z0), (x1, y1, z1) = mn, mx
        v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                       (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for fi in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in fi]).material_index = mi
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    o = S.new_obj(name, me, coll)
    if parent:
        o.parent = parent
    return o


def steel(name, col=(0.75, 0.75, 0.74), rough=0.28, aniso=0.6):
    m = S.flat(name, col, rough, metal=1.0)
    b = m.node_tree.nodes["Principled BSDF"]
    if "Anisotropic" in b.inputs:
        b.inputs["Anisotropic"].default_value = aniso
    return m


def glow(name, col, strength):
    m = S.flat(name, col, 0.4)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = strength
    return m


def text(name, body, size, mat, coll, loc, rot, parent=None, extrude=0.004):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    o = bpy.data.objects.new(name, cu); S.link(o, coll)
    o.data.materials.append(mat)
    o.location = loc; o.rotation_euler = rot
    if parent:
        o.parent = parent
    return o


def cyl(name, r, depth, loc, rot, mat, coll, parent=None, verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    if parent:
        o.parent = parent
    for p in o.data.polygons:
        p.use_smooth = True
    return o


# ----------------------------------------------------------------------------- world
def world(strength=0.25):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(S.A, "hdri", "studio_small_09.hdr"), check_existing=True)
    nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = strength
    return w


# ----------------------------------------------------------------------------- the shaft
def shaft():
    coll = S.collection("Shaft")
    root = bpy.data.objects.new("ShaftRoot", None); S.link(root, coll)
    conc = S.pbr("ShaftConcrete", "brushed_concrete", 2.0, tint=(0.75, 0.74, 0.72))
    door = steel("LandingDoor", (0.55, 0.56, 0.57), 0.35)
    sill = S.flat("Sill", (0.08, 0.08, 0.08), 0.5, metal=0.6)
    paint = S.flat("FloorPaint", (0.92, 0.9, 0.82), 0.6)
    z0, z1 = -2.5, TOP + 2.0
    # back (+X) and side (+Y) walls, pit floor, machine-room slab
    specs = [((SX, -SY - 0.2, z0), (SX + 0.25, SY + 0.2, z1), 0),
             ((-SX, SY, z0), (SX + 0.25, SY + 0.25, z1), 0),
             ((-SX, -SY, z0 - 0.3), (SX, SY, z0), 0),
             ((-SX, -SY, TOP + 1.2), (SX, SY + 0.25, TOP + 1.5), 0)]
    # front (-Y) wall with a landing door opening per floor; floor 40's doors are separate (they open)
    for n in range(1, N_FLOORS + 1):
        zf = (n - 1) * FLOOR_H
        zt = zf + FLOOR_H
        specs += [((-SX, -SY - 0.25, zf), (-DOOR_W / 2 - 0.05, -SY, zt), 0),
                  ((DOOR_W / 2 + 0.05, -SY - 0.25, zf), (SX + 0.25, -SY, zt), 0),
                  ((-DOOR_W / 2 - 0.05, -SY - 0.25, zf + DOOR_H + 0.05), (DOOR_W / 2 + 0.05, -SY, zt), 0)]
        specs += [((-DOOR_W / 2 - 0.05, -SY - 0.02, zf - 0.04), (DOOR_W / 2 + 0.05, -SY + 0.04, zf), 2)]   # sill
        specs += [((-SX, SY - 0.02, zf - 0.03), (SX, SY, zf + 0.03), 2), ((SX - 0.02, -SY, zf - 0.03), (SX, SY, zf + 0.03), 2)]
        if n != LOBBY_FLOOR:
            specs += [((-DOOR_W / 2, -SY - 0.06, zf), (DOOR_W / 2, -SY - 0.03, zf + DOOR_H), 1)]
    walls = boxes("ShaftWalls", specs, [conc, door, sill], coll, root)
    # floor numbers stencilled on the back wall, readable from the cutaway side
    nums = []
    for n in range(1, N_FLOORS + 1):
        nums.append(text(f"FloorNo{n}", str(n), 0.75, paint, coll, (SX - 0.005, 0.45, (n - 1) * FLOOR_H + 1.55),
                         (math.radians(90), 0, math.radians(-90)), root, extrude=0.002))
    # caged work lamps every other floor (emissive only: the car carries the real lights)
    lamp = glow("ShaftLamp", (1.0, 0.85, 0.6), 12.0)
    lamps = [cyl(f"Lamp{n}", 0.04, 0.12, (SX - 0.06, -0.7, (n - 1) * FLOOR_H + 2.9), (0, math.radians(90), 0), lamp, coll, root, 12)
             for n in range(1, N_FLOORS + 1, 2)]
    # guide rails (T-section), both sides
    rail_m = steel("Rail", (0.52, 0.53, 0.55), 0.32, 0.5)
    rails = []
    for sg in (1, -1):
        bx = sorted((sg * (RAIL_X - 0.04), sg * (RAIL_X + 0.03)))        # blade, pointing at the car
        fx = sorted((sg * (RAIL_X + 0.03), sg * (RAIL_X + 0.045)))       # flange on the wall side
        rails.append(boxes("RailFar" if sg > 0 else "RailNear", [((bx[0], -0.009, z0), (bx[1], 0.009, TOP), 0),
                                                                 ((fx[0], -0.07, z0), (fx[1], 0.07, TOP), 0)], [rail_m], coll, root))
    # the machine: traction sheave, motor, bedplate, governor
    iron = S.flat("MachineIron", (0.16, 0.2, 0.18), 0.45, metal=0.7)
    sheave_m = steel("Sheave", (0.45, 0.45, 0.45), 0.35, 0.0)
    machine = [cyl("Sheave", SHEAVE_R, 0.32, SHEAVE, (0, math.radians(90), 0), sheave_m, coll, root, 48),
               cyl("Motor", 0.34, 0.6, SHEAVE + Vector((0.55, 0.0, 0.0)), (0, math.radians(90), 0), iron, coll, root, 32),
               cyl("Governor", 0.18, 0.06, Vector((-0.85, -0.6, TOP - 0.4)), (0, math.radians(90), 0), sheave_m, coll, root, 32)]
    machine.append(boxes("Bedplate", [((-0.6, -0.15, TOP - 0.25), (1.0, 1.15, TOP - 0.05), 0)], [iron], coll, root))
    ml = bpy.data.objects.new("MachineLight", bpy.data.lights.new("MachineLight", "POINT")); S.link(ml, coll)
    ml.data.energy = 120; ml.data.color = (1.0, 0.82, 0.6); ml.location = SHEAVE + Vector((-0.7, -0.8, 0.6)); ml.parent = root
    # pit buffers (springs) and the counterweight on its own rails behind the car
    springs = [spring(f"Buffer{k}", Vector((x, 0.0, z0)), coll, root) for k, x in enumerate((-0.35, 0.35))]
    cw = boxes("Counterweight", [((-0.55, 1.0, 0.0), (0.55, 1.2, 2.2), 0)], [iron], coll)
    return {"coll": coll, "root": root, "walls": walls, "numbers": nums, "lamps": lamps, "rails": rails,
            "machine": machine, "springs": springs, "counterweight": cw, "door_mat": door}


def spring(name, base, coll, parent):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.022; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    turns, h, r, n = 7, 1.0, 0.16, 7 * 24
    sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * turns * i / (n - 1)
        sp.points[i].co = (base.x + r * math.cos(a), base.y + r * math.sin(a), base.z + h * i / (n - 1), 1)
    o = bpy.data.objects.new(name, cu); S.link(o, coll); o.parent = parent
    o.data.materials.append(S.flat(name + "_m", (0.75, 0.55, 0.08), 0.4, metal=0.5))
    return o


# ----------------------------------------------------------------------------- the car (at the origin)
def car():
    coll = S.collection("Car")
    R = {}
    wall = steel("CarSteel", (0.78, 0.77, 0.74), 0.22, 0.7)
    shell = S.flat("CarShell", (0.22, 0.24, 0.26), 0.5, metal=0.6)
    floor = S.pbr("CarFloor", "marble_tiles", 0.6, tint=(0.35, 0.33, 0.32))
    t = 0.04
    X, Y, H = CAR_X, CAR_Y, CAR_H
    # walls that stay in every view: back (+Y), right (+X), front (-Y) around the door, floor, ceiling
    specs = [((-X, Y - t, 0), (X, Y, H), 0), ((X - t, -Y, 0), (X, Y, H), 0),
             ((-X, -Y, 0), (-DOOR_W / 2, -Y + t, H), 0), ((DOOR_W / 2, -Y, 0), (X, -Y + t, H), 0),
             ((-DOOR_W / 2, -Y, DOOR_H), (DOOR_W / 2, -Y + t, H), 0),
             ((-X - 0.03, -Y - 0.03, -0.14), (X + 0.03, Y + 0.03, -0.01), 1),
             ((-X - 0.03, -Y - 0.03, H), (X + 0.03, Y + 0.03, H + 0.06), 1)]
    R["shell"] = boxes("CarShell", specs, [wall, shell], coll)
    R["floor"] = boxes("CarFloorTop", [((-X + t, -Y + t, -0.01), (X - t, Y - t, 0.0), 0)], [floor], coll)
    # the near (-X) wall: only in interior views (the cutaway removes it)
    R["near_wall"] = boxes("CarNearWall", [((-X, -Y, 0), (-X + t, Y, H), 0)], [wall], coll)
    # outside skin of the far walls (painted), so the cutaway reads as a real car
    R["skin"] = boxes("CarSkin", [((-X - 0.02, Y, -0.14), (X + 0.02, Y + 0.02, H + 0.06), 0), ((X, -Y - 0.02, -0.14), (X + 0.02, Y + 0.02, H + 0.06), 0)],
                      [shell], coll)
    # ceiling light panel (keyed for the flicker) and an area light under it
    R["panel_mat"] = glow("CarPanel", (1.0, 0.96, 0.9), 6.0)
    R["panel"] = boxes("CarPanel", [((-X + 0.15, -Y + 0.2, H - 0.012), (X - 0.15, Y - 0.2, H - 0.002), 0)], [R["panel_mat"]], coll)
    L = bpy.data.objects.new("CarLight", bpy.data.lights.new("CarLight", "AREA")); S.link(L, coll)
    L.data.shape = "RECTANGLE"; L.data.size = 1.1; L.data.size_y = 1.3; L.data.energy = 120; L.data.color = (1.0, 0.95, 0.88)
    L.location = (0, 0, H - 0.02); R["light"] = L
    # handrails, button panel, floor indicator
    rail = steel("Handrail", (0.85, 0.85, 0.83), 0.15, 0.0)
    R["handrails"] = [cyl("HandrailBack", 0.018, 2 * X - 0.2, (0, Y - 0.07, 0.95), (0, math.radians(90), 0), rail, coll),
                      cyl("HandrailSide", 0.018, 2 * Y - 0.4, (X - 0.07, 0.1, 0.95), (math.radians(90), 0, 0), rail, coll)]
    plate = steel("ButtonPlate", (0.6, 0.6, 0.6), 0.3, 0.0)
    R["buttons_plate"] = boxes("ButtonPlate", [((X - t - 0.012, -Y + 0.12, 0.85), (X - t, -Y + 0.3, 1.45), 0)], [plate], coll)
    lit = glow("ButtonLit", (1.0, 0.55, 0.15), 8.0)
    dark = S.flat("ButtonDark", (0.1, 0.1, 0.1), 0.3, metal=0.5)
    R["buttons"] = []
    for k in range(10):
        row, colm = k // 2, k % 2
        b = cyl(f"Button{k}", 0.014, 0.008, (X - t - 0.016, -Y + 0.17 + colm * 0.08, 1.37 - row * 0.1),
                (0, math.radians(90), 0), lit if k == 1 else dark, coll, None, 16)
        R["buttons"].append(b)
    R["indicator"] = text("Indicator", "40", 0.09, glow("IndicatorRed", (1.0, 0.1, 0.05), 10.0), coll,
                          (0, -Y + t + 0.002, 2.25), (math.radians(90), 0, 0))
    # car doors (two panels, keyed open/closed)
    door = steel("CarDoor", (0.7, 0.7, 0.68), 0.25, 0.6)
    R["car_doors"] = [boxes(f"CarDoor{s}", [((-DOOR_W / 4, -Y - 0.035, 0.0), (DOOR_W / 4, -Y - 0.01, DOOR_H), 0)], [door], coll) for s in (0, 1)]
    # frame: crosshead, stiles, safety gear by each rail, guide shoes
    iron = S.flat("CarFrame", (0.12, 0.14, 0.16), 0.5, metal=0.7)
    fspecs = [((-0.98, -0.07, H + 0.3), (0.98, 0.07, HITCH_Z), 0)]
    for sg in (1, -1):
        fspecs += [((min(sg * 0.86, sg * 0.98), -0.07, -0.25), (max(sg * 0.86, sg * 0.98), 0.07, HITCH_Z), 0)]
    R["frame"] = boxes("CarFrame", fspecs, [iron], coll)
    R["hitch"] = boxes("Hitch", [((-0.14, -0.06, HITCH_Z), (0.14, 0.06, HITCH_Z + 0.08), 0)], [iron], coll)
    # safety gear: a block on each stile with two wedge jaws either side of the rail blade (keyed y)
    jaw_m = S.flat("Jaw", (0.85, 0.6, 0.2), 0.3, metal=1.0)          # brass-coloured wedges, so they read
    gear_m = S.flat("Gear", (0.75, 0.08, 0.06), 0.45, metal=0.3)
    R["gear"] = []
    for sg in (1, -1):
        x0 = sg * (RAIL_X - 0.06)
        g = boxes(f"Gear{sg}", [((min(x0, sg * 0.98) - 0.0, -0.11, -0.3), (max(x0, sg * 0.98), 0.11, -0.05), 0)], [gear_m], coll)
        jaws = []
        for side in (1, -1):
            j = boxes(f"Jaw{sg}_{side}", [((sg * RAIL_X - 0.05, -0.02, -0.28), (sg * RAIL_X + 0.03, 0.02, -0.08), 0)], [jaw_m], coll)
            j.location = (0, side * 0.04, 0)
            jaws.append((j, side))
        R["gear"].append({"block": g, "jaws": jaws, "x": sg * RAIL_X})
    # lights riding the car: a work lamp on the roof, a soft fill on the cutaway side, a glow under the car
    top = bpy.data.objects.new("RoofLamp", bpy.data.lights.new("RoofLamp", "POINT")); S.link(top, coll)
    top.data.energy = 150; top.data.color = (1.0, 0.8, 0.55); top.location = (0.4, 0.3, H + 0.6); R["roof_lamp"] = top
    fill = bpy.data.objects.new("CutFill", bpy.data.lights.new("CutFill", "AREA")); S.link(fill, coll)
    fill.data.size = 4.0; fill.data.energy = 600; fill.data.color = (0.85, 0.9, 1.0)
    fill.location = (-4.0, -1.0, 1.6); fill.rotation_euler = (Vector((0, 0, 1.2)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    R["fill"] = fill
    # ropes: unit-length cylinders standing on the hitch, scaled in z to reach the sheave
    rope_m = steel("Rope", (0.42, 0.42, 0.42), 0.45, 0.3)
    R["ropes"] = []
    for k, (x, y) in enumerate(CABLE_XY):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0085, depth=1.0, vertices=10, location=(0, 0, 0.5))
        o = bpy.context.active_object; o.name = f"Rope{k}"
        o.data.transform(bpy.context.active_object.matrix_basis); o.matrix_basis.identity()
        o.data.materials.append(rope_m)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.location = (x, y, HITCH_Z + 0.08)
        R["ropes"].append(o)
    R["coll"] = coll
    return R


# ----------------------------------------------------------------------------- lobby + stairwell (floor 40)
def lobby(root):
    coll = S.collection("Lobby")
    z = LOBBY_Z
    tz = S.pbr("Terrazzo", "terrazzo_tiles", 1.2)
    block = S.pbr("Block", "concrete_block_wall", 1.6, tint=(0.86, 0.85, 0.82))
    conc = S.pbr("StairConcrete", "concrete", 1.0, tint=(0.75, 0.74, 0.72))
    ceil = S.flat("Ceiling", (0.85, 0.85, 0.83), 0.8)
    frame = steel("DoorFrame", (0.7, 0.7, 0.7), 0.3, 0.3)
    specs = [((-4.0, -7.0, z - 0.2), (STAIR_X0, -SY - 0.25, z), 0),            # lobby floor up to the stair head
             ((STAIR_X0, -7.0, z - 0.2), (9.0, STAIR_Y[0], z), 0),             # floor beside the stair
             ((STAIR_X0, STAIR_Y[1], z - 0.2), (9.0, -SY - 0.25, z), 0),
             ((-4.0, -7.2, z), (9.0, -7.0, z + 3.2), 1),                       # far wall
             ((-4.2, -7.2, z - 3.0), (-4.0, -SY, z + 3.2), 1),                 # left wall
             ((-4.0, -7.2, z + 3.2), (9.0, -SY, z + 3.35), 2)]                 # ceiling
    # the stairs down along +X, and a landing at the bottom
    for k in range(STAIR_N):
        x0 = STAIR_X0 + k * STAIR_RUN
        specs.append(((x0, STAIR_Y[0], z - (k + 1) * STAIR_RISE - 0.15), (x0 + STAIR_RUN, STAIR_Y[1], z - (k + 1) * STAIR_RISE), 3))
    xl = STAIR_X0 + STAIR_N * STAIR_RUN
    specs.append(((xl, STAIR_Y[0] - 0.6, z - STAIR_N * STAIR_RISE - 0.2), (xl + 2.5, STAIR_Y[1] + 0.3, z - STAIR_N * STAIR_RISE), 0))
    specs.append(((xl + 2.5, -7.2, z - 3.2), (xl + 2.7, -SY, z + 3.2), 1))  # wall past the landing
    specs.append(((STAIR_X0, STAIR_Y[0] - 0.2, z - 3.2), (xl + 2.5, STAIR_Y[0], z - 0.2), 1))   # wall below the floor edge
    room = boxes("LobbyRoom", specs, [tz, block, ceil, conc], coll, root)
    # door surround on the shaft wall, the call buttons, and the two landing door panels (keyed)
    door_m = steel("LobbyDoor", (0.62, 0.63, 0.63), 0.3, 0.6)
    surround = boxes("DoorSurround", [((-DOOR_W / 2 - 0.12, -SY - 0.3, z), (-DOOR_W / 2 - 0.02, -SY - 0.25, z + DOOR_H + 0.1), 0),
                                      ((DOOR_W / 2 + 0.02, -SY - 0.3, z), (DOOR_W / 2 + 0.12, -SY - 0.25, z + DOOR_H + 0.1), 0),
                                      ((-DOOR_W / 2 - 0.12, -SY - 0.3, z + DOOR_H), (DOOR_W / 2 + 0.12, -SY - 0.25, z + DOOR_H + 0.12), 0),
                                      ((0.8, -SY - 0.29, z + 1.0), (0.92, -SY - 0.25, z + 1.3), 0)], [frame], coll, root)
    landing = [boxes(f"LandingDoor{s}", [((-DOOR_W / 4, -SY - 0.07, z), (DOOR_W / 4, -SY - 0.035, z + DOOR_H), 0)], [door_m], coll, root) for s in (0, 1)]
    # handrail along the stair, on the open side
    rail = steel("StairRail", (0.4, 0.42, 0.44), 0.35, 0.0)
    length = math.hypot(STAIR_N * STAIR_RUN, STAIR_N * STAIR_RISE)
    ang = math.atan2(STAIR_N * STAIR_RISE, STAIR_N * STAIR_RUN)
    mid = Vector((STAIR_X0 + STAIR_N * STAIR_RUN / 2, STAIR_Y[1] - 0.05, z - STAIR_N * STAIR_RISE / 2 + 0.9))
    rails = [cyl("StairRail", 0.022, length, mid, (0, math.radians(90) + ang, 0), rail, coll, root, 16)]
    for k in range(0, STAIR_N + 1, 3):
        px = STAIR_X0 + k * STAIR_RUN
        pz = z - k * STAIR_RISE
        rails.append(cyl(f"Baluster{k}", 0.015, 0.9, (px + 0.05, STAIR_Y[1] - 0.05, pz + 0.45), (0, 0, 0), rail, coll, root, 12))
    # a green stairs sign, ceiling lights
    sign = boxes("StairsSign", [((STAIR_X0 - 0.4, -7.0 + 0.001, z + 2.35), (STAIR_X0 + 0.4, -6.98, z + 2.65), 0)],
                 [glow("SignGreen", (0.05, 0.8, 0.25), 4.0)], coll, root)
    text("StairsText", "STAIRS", 0.16, S.flat("SignText", (1, 1, 1), 0.5), coll, (STAIR_X0, -6.975, z + 2.5),
         (math.radians(90), 0, 0), root, extrude=0.002)
    lights = []
    for k, (x, y) in enumerate(((-1.5, -3.8), (2.0, -3.8), (5.5, -3.8), (5.5, -3.6))):
        zz = z + 3.18 if k < 3 else z + 0.6
        L = bpy.data.objects.new(f"LobbyLight{k}", bpy.data.lights.new(f"LobbyLight{k}", "AREA")); S.link(L, coll)
        L.data.size = 1.2; L.data.energy = 260 if k < 3 else 140; L.data.color = (1.0, 0.97, 0.92)
        L.location = (x, y, zz); L.rotation_euler = (0, 0, 0) if k < 3 else (0, math.radians(180), 0)
        if k == 3:
            L.location = (STAIR_X0 + STAIR_N * STAIR_RUN + 1.0, -3.5, z - STAIR_N * STAIR_RISE + 2.8)
        L.parent = root
        lights.append(L)
    return {"coll": coll, "landing_doors": landing, "lights": lights, "room": room}


def build_all():
    world()
    sh = shaft()
    cr = car()
    lb = lobby(sh["root"])
    return {"shaft": sh, "car": cr, "lobby": lb}
