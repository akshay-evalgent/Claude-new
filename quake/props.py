"""The props: everything you bolt down (the cracked TV now on the wall, brackets on the bookshelf, a ratchet strap
round the fridge, the plant in a steel collar with tie-downs, guy wires on the lamp), the drill, a mug, the
base isolation units under the house (coil springs, shock absorbers, steel balls in dishes), a box truck, a
hard hat and the blueprint, the crash's debris and dust.

Things that belong to your house are built in the house frame (house.py) and hang from its root."""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
from geo import V
import house as HS
import hill as HL

# the isolation units (house frame): at the side beams, front / middle / back
UNIT_Y = (-5.0, 0.0, 4.4)
UNIT_XY = [(sx * (HS.W2 - 0.2), y) for y in UNIT_Y for sx in (-1, 1)]
LS = 1.0                         # spring length holding the house up
PLATE = 0.04
BALL_R = 0.26
TOP_Z = HS.FB - 0.05             # under the top plate
BH = 0.05 + 2 * BALL_R               # from the bottom plate's underside down to the bottom of the ball
LIFT_SPRINGS = 0.05 + LS + PLATE     # how far the house rises when it goes onto the springs
LIFT_BALLS = LIFT_SPRINGS + BH       # ...and onto the balls
UNDER = HS.FB - LIFT_BALLS           # house-frame z of the balls' bottoms


def materials():
    M = {}
    M["steel"] = S.flat("BoltSteel", (0.56, 0.57, 0.6), 0.32, 1.0)
    M["galv"] = S.flat("Galvanised", (0.68, 0.69, 0.7), 0.45, 0.85)
    M["strap"] = S.flat("Strap", (0.95, 0.42, 0.04), 0.65)
    M["spring"] = S.flat("SpringPaint", (0.95, 0.72, 0.05), 0.35, 0.2, coat=0.6)
    M["chrome"] = S.flat("BallChrome", (0.9, 0.9, 0.92), 0.04, 1.0)
    M["shock"] = S.flat("ShockBody", (0.08, 0.08, 0.09), 0.4, 0.3)
    M["rod"] = S.flat("ShockRod", (0.85, 0.85, 0.87), 0.08, 1.0)
    M["black"] = S.flat("PropBlack", (0.02, 0.02, 0.022), 0.5)
    M["drill"] = S.flat("DrillBody", (0.92, 0.6, 0.05), 0.4, coat=0.4)
    M["mug"] = S.flat("Mug", (0.16, 0.42, 0.55), 0.3, coat=0.8)
    M["coffee"] = S.flat("Coffee", (0.1, 0.05, 0.02), 0.08)
    M["hat"] = S.flat("HardHat", (0.98, 0.78, 0.04), 0.3, coat=0.7)
    M["truck"] = S.flat("TruckWhite", (0.86, 0.87, 0.86), 0.35, coat=0.5)
    M["cab"] = S.flat("TruckCab", (0.14, 0.26, 0.42), 0.3, coat=0.8)
    M["tyre"] = S.flat("Tyre", (0.025, 0.025, 0.025), 0.85)
    M["rim"] = S.flat("Rim", (0.6, 0.6, 0.62), 0.3, 1.0)
    M["lamp_red"] = G.emit_mat("TailLight", (1.0, 0.1, 0.05), 3.0)
    M["lamp_white"] = G.emit_mat("HeadLight", (1.0, 0.95, 0.85), 2.0)
    M["glass"] = S.flat("TruckGlass", (0.02, 0.03, 0.04), 0.03, 0.5, coat=1.0)
    M["paper"] = G.image_mat("Blueprint", os.path.join(os.environ["QS_SCRATCH"], "screens", "blueprint.png"), 0.6)
    M["dust"] = dust_material()
    return M


def dust_material():
    m, nt, b = S._new_mat("Dust")
    b.inputs["Base Color"].default_value = (0.62, 0.56, 0.48, 1)
    b.inputs["Roughness"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 2.6, 6.0, 0.62)
    n = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", n, 0.38), 2.6, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    core = S._math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"])          # 1 where the sphere faces us, 0 at its rim
    fade = nt.nodes.new("ShaderNodeValue"); fade.name = "Fade"; fade.outputs[0].default_value = 1.0
    a = S._math(nt, "MULTIPLY", S._math(nt, "MULTIPLY", S._math(nt, "POWER", core, 2.0), n), S._math(nt, "MULTIPLY", fade.outputs[0], 0.9), clamp=True)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    df = nt.nodes.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.62, 0.56, 0.48, 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(df.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def _hang(o, root):
    o.parent = root
    o.matrix_parent_inverse = Matrix.Identity(4)
    return o


def _bolt(bm, c, n, mi, r=0.012):
    """A hex-ish bolt head at c on a surface facing n."""
    G.add_cyl(bm, c, c + V(n) * 0.012, r, None, 6, mi)


# ============================================================================= bolted down
def bolted(M, PM, H, coll):
    """The bolted-down versions, in the house frame, hanging from the house root."""
    out = {}
    root = H["root"]
    x0, y0, x1, y1 = HS.ROOM
    # ---- the cracked TV, now on the wall over the stand, four angle brackets and a strap
    c = HS.WALL_TV_C
    bm = bmesh.new()
    G.add_box(bm, (c.x - HS.TV_W / 2 - 0.012, c.y + 0.0, c.z - HS.TV_H / 2 - 0.012), (c.x + HS.TV_W / 2 + 0.012, y1, c.z + HS.TV_H / 2 + 0.012), 0, bevel=0.004)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = c.x + sx * (HS.TV_W / 2 - 0.02), c.z + sz * (HS.TV_H / 2 - 0.02)
            G.add_box(bm, (cx - 0.07, c.y - 0.02, cz - 0.07), (cx + 0.07, c.y - 0.008, cz + 0.07), 1)
            G.add_box(bm, (cx + (0.07 if sx > 0 else -0.09), c.y - 0.02, cz - 0.07), (cx + (0.09 if sx > 0 else -0.07), y1 - 0.001, cz + 0.07), 1)
            for dz in (-0.04, 0.04):
                _bolt(bm, V(cx, c.y - 0.02, cz + dz), (0, -1, 0), 1)
    G.add_box(bm, (c.x - HS.TV_W / 2 - 0.1, c.y - 0.03, c.z + HS.TV_H / 2 - 0.03), (c.x + HS.TV_W / 2 + 0.1, c.y - 0.012, c.z + HS.TV_H / 2 + 0.03), 2)
    G.add_box(bm, (c.x - 0.08, c.y - 0.06, c.z + HS.TV_H / 2 - 0.04), (c.x + 0.08, c.y - 0.03, c.z + HS.TV_H / 2 + 0.04), 1)
    wall_tv = _hang(G.mesh_obj("WallTV", bm, [H["M"]["tvblack"], M["steel"], M["strap"]], coll), root)
    scr = _hang(HS.screen_quad("WallTVScreen", HS.TV_W, HS.TV_H, V(c.x, c.y - 0.002, c.z), PM["tv_crack"], coll), root)
    out["wall_tv"] = [wall_tv, scr]
    # ---- the bookshelf: L-brackets at the top into the wall, two straps across the shelves
    sh = HS.SHELF_AT
    bm = bmesh.new()
    for dy in (-0.55, 0.55):
        G.add_box(bm, (x0, sh.y + dy - 0.05, sh.z + 2.06), (sh.x + 0.2, sh.y + dy + 0.05, sh.z + 2.07), 0)
        G.add_box(bm, (x0, sh.y + dy - 0.05, sh.z + 1.9), (x0 + 0.01, sh.y + dy + 0.05, sh.z + 2.07), 0)
        _bolt(bm, V(sh.x + 0.12, sh.y + dy, sh.z + 2.07), (0, 0, 1), 0)
        _bolt(bm, V(x0 + 0.01, sh.y + dy, sh.z + 1.96), (1, 0, 0), 0)
    for z in (0.42, 1.28):
        G.add_box(bm, (sh.x + 0.29, sh.y - 0.66, sh.z + z), (sh.x + 0.3, sh.y + 0.66, sh.z + z + 0.04), 1)
    out["shelf_bolts"] = _hang(G.mesh_obj("ShelfBrackets", bm, [M["galv"], M["strap"]], coll), root)
    # ---- the fridge: a ratchet strap round it, anchored to both walls
    fx0, fy0, fx1, fy1 = HS.FRIDGE
    bm = bmesh.new()
    for z in (HS.FLH + 1.0, HS.FLH + 1.55):
        G.add_box(bm, (fx0 - 0.012, fy0 - 0.012, z), (fx1 + 0.001, fy0, z + 0.05), 0)
        G.add_box(bm, (fx0 - 0.012, fy0 - 0.012, z), (fx0, fy1, z + 0.05), 0)
        G.add_box(bm, (fx0 - 0.05, (fy0 + fy1) / 2 - 0.06, z - 0.02), (fx0 - 0.012, (fy0 + fy1) / 2 + 0.06, z + 0.07), 1)
        G.add_box(bm, (fx1 - 0.06, fy0 - 0.03, z - 0.03), (fx1, fy0 - 0.012, z + 0.08), 1)
        _bolt(bm, V(fx1 - 0.03, fy0 - 0.03, z + 0.025), (0, -1, 0), 1)
    out["fridge_strap"] = _hang(G.mesh_obj("FridgeStrap", bm, [M["strap"], M["steel"]], coll), root)
    # ---- the plant: a steel collar round the pot, three tie-downs to floor bolts
    p = HS.PLANT_AT
    bm = bmesh.new()
    G.add_cyl(bm, p + V(0, 0, 0.22), p + V(0, 0, 0.28), 0.215, None, 24, 0, caps=False)
    for k in range(3):
        a = math.radians(30 + 120 * k)
        top = p + V(math.cos(a) * 0.21, math.sin(a) * 0.21, 0.25)
        bot = p + V(math.cos(a) * 0.48, math.sin(a) * 0.48, 0.006)
        G.add_cyl(bm, top, bot, 0.012, None, 6, 1)
        G.add_cyl(bm, bot, bot + V(0, 0, 0.025), 0.03, None, 6, 0)
    out["plant_ties"] = _hang(G.mesh_obj("PlantTies", bm, [M["steel"], M["strap"]], coll), root)
    # ---- the picture frames, the lamp: little brackets, guy wires
    bm = bmesh.new()
    for (x, z, w, h) in ((-3.05, HS.FLH + 1.75, 0.6, 0.84), (-0.55, HS.FLH + 1.77, 0.76, 0.5)):
        for sx in (-1, 1):
            for sz in (-1, 1):
                G.add_box(bm, (x + sx * w / 2 - 0.03, y1 - 0.04, z + sz * h / 2 - 0.03), (x + sx * w / 2 + 0.03, y1 - 0.001, z + sz * h / 2 + 0.03), 0)
    L = HS.LAMP_AT
    for k in range(3):
        a = math.radians(90 + 120 * k)
        G.add_cyl(bm, L - V(0, 0, 0.75), V(L.x + math.cos(a) * 1.4, L.y + math.sin(a) * 1.4, HS.CEIL - 0.002), 0.004, None, 4, 0)
    out["small_bolts"] = _hang(G.mesh_obj("SmallBrackets", bm, [M["steel"]], coll), root)
    return out


# ============================================================================= the base isolation units
def helix(name, r, wire, turns, length, coll, mat):
    """A coil spring hanging down from its origin (z = 0) to z = -length."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = wire; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    n = int(turns * 28)
    sp.points.add(n)
    for i in range(n + 1):
        u = i / n
        a = 2 * math.pi * turns * u
        z = -length * u
        # flattened ends
        sp.points[i].co = (r * math.cos(a), r * math.sin(a), z, 1)
    o = bpy.data.objects.new(name, cu); S.link(o, coll); cu.materials.append(mat)
    return o


def units(M, H, coll):
    """Six units: top plate under the frame; a spring down to a bottom plate; a shock beside it; under the bottom
    plate a dish and a steel ball. Parts keyed separately (springs stretch, balls roll)."""
    root = H["root"]
    out = {"springs": [], "bottoms": [], "shock_bodies": [], "shock_rods": [], "balls": [], "dishes": [], "tops": []}
    for i, (x, y) in enumerate(UNIT_XY):
        bm = bmesh.new()
        G.add_box(bm, (x - 0.3, y - 0.3, TOP_Z), (x + 0.3, y + 0.75, HS.FB), 0)
        for dx in (-0.22, 0.22):
            for dy in (-0.22, 0.22, 0.6):
                _bolt(bm, V(x + dx, y + dy, TOP_Z), (0, 0, -1), 0, 0.018)
        out["tops"].append(_hang(G.mesh_obj(f"UnitTop{i}", bm, [M["steel"]], coll), root))
        sp = helix(f"Spring{i}", 0.22, 0.042, 6.5, LS, coll, M["spring"])
        _hang(sp, root); sp.location = (x, y, TOP_Z)
        out["springs"].append(sp)
        # the bottom plate (origin at its top face, which sits at the spring's lower end)
        bm = bmesh.new()
        G.add_box(bm, (-0.3, -0.3, -PLATE), (0.3, 0.75, 0.0), 0)
        bo = _hang(G.mesh_obj(f"UnitBottom{i}", bm, [M["steel"]], coll), root)
        bo.location = (x, y, TOP_Z - LS)
        out["bottoms"].append(bo)
        # shock: body hangs from the top plate, rod rises from the bottom plate
        bm = bmesh.new()
        G.add_cyl(bm, (0, 0, 0), (0, 0, -0.5), 0.075, None, 16, 0)
        G.add_cyl(bm, (0, 0, -0.02), (0, 0, -0.1), 0.085, None, 16, 0)
        sb = _hang(G.mesh_obj(f"ShockBody{i}", bm, [M["shock"]], coll), root); sb.location = (x, y + 0.5, TOP_Z)
        bm = bmesh.new()
        G.add_cyl(bm, (0, 0, 0), (0, 0, 0.95), 0.03, None, 12, 0)
        G.add_cyl(bm, (0, 0, 0), (0, 0, 0.06), 0.07, None, 12, 1)
        sr = _hang(G.mesh_obj(f"ShockRod{i}", bm, [M["rod"], M["shock"]], coll), root); sr.location = (x, y + 0.5, TOP_Z - LS)
        out["shock_bodies"].append(sb); out["shock_rods"].append(sr)
        # the dish and the ball under the bottom plate
        bm = bmesh.new()
        G.add_cyl(bm, (0, 0, -PLATE), (0, 0, -PLATE - 0.05), 0.33, None, 24, 0)
        G.add_cyl(bm, (0, 0, -PLATE - 0.05), (0, 0, -PLATE - 0.16), 0.33, 0.27, 24, 0, caps=False)
        dish = _hang(G.mesh_obj(f"Dish{i}", bm, [M["steel"]], coll), root)
        dish.location = (x, y, TOP_Z - LS)
        out["dishes"].append(dish)
        bm = bmesh.new()
        G.add_sphere(bm, (0, 0, 0), BALL_R, 0, 32, 16)
        ball = _hang(G.mesh_obj(f"Ball{i}", bm, [M["chrome"]], coll), root)
        ball.location = (x, y, TOP_Z - LS - PLATE - 0.05 - BALL_R)
        out["balls"].append(ball)
    return out


# ============================================================================= hand props
def drill(M, coll):
    """A cordless drill; origin in the grip, the bit along local +Y, the grip down local -Z."""
    bm = bmesh.new()
    G.add_cyl(bm, (0, -0.1, 0.12), (0, 0.1, 0.12), 0.042, None, 16, 0)            # motor body
    G.add_cyl(bm, (0, 0.1, 0.12), (0, 0.16, 0.12), 0.03, 0.022, 16, 1)            # chuck
    G.add_cyl(bm, (0, 0.16, 0.12), (0, 0.27, 0.12), 0.004, None, 6, 2)             # bit
    G.add_box(bm, (-0.022, -0.06, -0.05), (0.022, 0.0, 0.1), 0)                    # grip
    G.add_box(bm, (-0.04, -0.09, -0.12), (0.04, 0.03, -0.05), 1)                   # battery
    G.add_box(bm, (-0.006, 0.0, 0.04), (0.006, 0.02, 0.07), 1)                      # trigger
    o = G.mesh_obj("Drill", bm, [M["drill"], M["black"], M["steel"]], coll)
    return o


def mug(M, coll):
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, 0.1), 0.042, None, 20, 0, caps=False)
    G.add_cyl(bm, (0, 0, 0), (0, 0, 0.006), 0.042, None, 20, 0)
    G.add_cyl(bm, (0, 0, 0.078), (0, 0, 0.08), 0.039, None, 20, 1)
    for k in range(7):
        a0, a1 = -math.pi / 2 + math.pi * k / 7, -math.pi / 2 + math.pi * (k + 1) / 7
        p0 = V(0.042 + 0.028 * math.cos(a0), 0, 0.05 + 0.028 * math.sin(a0))
        p1 = V(0.042 + 0.028 * math.cos(a1), 0, 0.05 + 0.028 * math.sin(a1))
        G.add_cyl(bm, p0, p1, 0.007, None, 6, 0)
    o = G.mesh_obj("Mug", bm, [M["mug"], M["coffee"]], coll)
    o.modifiers.new("t", "SOLIDIFY").thickness = 0.004
    return o


def hard_hat(M, coll):
    bm = bmesh.new()
    res = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=0.118)
    for v in list(res["verts"]):
        if v.co.z < -0.005:
            v.co.z = -0.005
        v.co.y *= 1.12
    for f in bm.faces:
        f.material_index = 0; f.smooth = True
    G.add_cyl(bm, (0, 0.02, -0.012), (0, 0.02, 0.0), 0.15, None, 28, 0)
    G.add_box(bm, (-0.012, -0.12, 0.0), (0.012, 0.12, 0.125), 0)
    o = G.mesh_obj("HardHat", bm, [M["hat"]], coll)
    o.scale = (1.0, 1.08, 1.0)
    return o


def blueprint_sheet(M, coll):
    """The blueprint held up in both hands (0.7 x 0.5 m), picture facing local -Y; origin at its centre."""
    w, h = 0.7, 0.5
    verts = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    o = G.mesh_from("BlueprintSheet", verts, [(0, 1, 2, 3)], [M["paper"]], coll=coll)
    uv = o.data.uv_layers.new()
    for li, l in enumerate(o.data.loops):
        uv.data[li].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][l.vertex_index]
    o.modifiers.new("t", "SOLIDIFY").thickness = 0.001
    return o


def wrench(M, coll):
    bm = bmesh.new()
    G.add_box(bm, (-0.025, -0.012, -0.25), (0.025, 0.012, 0.12), 0)
    G.add_box(bm, (-0.06, -0.014, 0.12), (0.06, 0.014, 0.2), 0)
    G.add_box(bm, (-0.06, -0.014, 0.2), (-0.02, 0.014, 0.27), 0)
    G.add_box(bm, (0.02, -0.014, 0.2), (0.06, 0.014, 0.25), 0)
    return G.mesh_obj("Wrench", bm, [M["steel"]], coll)


# ============================================================================= the truck
def truck(M, coll):
    """A plain box truck; local +X is forward, origin on the ground under the middle. Wheels are separate."""
    root = bpy.data.objects.new("Truck", None); S.link(root, coll)
    bm = bmesh.new()
    L0, L1 = -3.6, 3.4                        # rear, front
    G.add_box(bm, (L0, -1.2, 0.95), (1.4, 1.2, 3.55), 0, bevel=0.03)              # the box
    G.add_box(bm, (1.55, -1.15, 0.75), (L1, 1.15, 2.2), 1, bevel=0.06)            # cab lower
    G.add_box(bm, (1.55, -1.1, 2.2), (2.75, 1.1, 2.95), 1, bevel=0.06)            # cab top
    G.add_box(bm, (L0, -1.1, 0.55), (L1 - 0.2, 1.1, 0.95), 2)                     # chassis
    G.add_box(bm, (L1 - 0.05, -1.2, 0.5), (L1 + 0.12, 1.2, 0.8), 2)               # bumper
    G.add_box(bm, (L0 - 0.1, -1.2, 0.55), (L0 + 0.05, 1.2, 0.75), 2)
    G.add_box(bm, (2.75, -1.02, 2.25), (3.15, 1.02, 2.88), 3)                     # windscreen (sloped look)
    G.add_box(bm, (1.8, -1.16, 2.25), (2.6, -1.14, 2.85), 3); G.add_box(bm, (1.8, 1.14, 2.25), (2.6, 1.16, 2.85), 3)
    G.add_box(bm, (L1 + 0.0, -1.05, 1.4), (L1 + 0.04, -0.75, 1.6), 4); G.add_box(bm, (L1 + 0.0, 0.75, 1.4), (L1 + 0.04, 1.05, 1.6), 4)
    G.add_box(bm, (L0 - 0.04, -1.1, 0.8), (L0, -0.9, 1.1), 5); G.add_box(bm, (L0 - 0.04, 0.9, 0.8), (L0, 1.1, 1.1), 5)
    G.add_box(bm, (L0 - 0.02, -1.12, 0.95), (L0, 1.12, 3.5), 2)                    # roll-up door frame
    for k in range(9):
        G.add_box(bm, (L0 - 0.03, -1.05, 1.05 + k * 0.27), (L0 - 0.01, 1.05, 1.07 + k * 0.27), 2)
    body = G.mesh_obj("TruckBody", bm, [M["truck"], M["cab"], M["black"], M["glass"], M["lamp_white"], M["lamp_red"]], coll)
    body.parent = root
    wheels = []
    for i, x in enumerate((2.3, -1.6, -2.6)):
        for sy in (-1, 1):
            bm = bmesh.new()
            G.add_cyl(bm, (0, -0.16, 0), (0, 0.16, 0), 0.5, None, 24, 0)
            G.add_cyl(bm, (0, sy * 0.165, 0), (0, sy * 0.17, 0), 0.3, None, 16, 1)
            for k in range(5):
                a = 2 * math.pi * k / 5
                G.add_box(bm, (math.cos(a) * 0.18 - 0.03, sy * 0.17 - 0.005, math.sin(a) * 0.18 - 0.03),
                          (math.cos(a) * 0.18 + 0.03, sy * 0.175, math.sin(a) * 0.18 + 0.03), 0)
            w = G.mesh_obj(f"TruckWheel{i}{sy}", bm, [M["tyre"], M["rim"]], coll)
            w.parent = root; w.location = (x, sy * 1.0, 0.5)
            wheels.append(w)
    return {"root": root, "wheels": wheels}


# ============================================================================= the crash
def debris(M, Hn, coll, n=46, seed=3):
    """Pieces of the neighbours' front: siding boards, trim, plaster chunks, glass; and dust puffs."""
    r = random.Random(seed)
    mats = [Hn["M"]["siding"], Hn["M"]["trim"], Hn["M"]["plaster"], Hn["M"]["glass_dark"]]
    pieces = []
    for i in range(n):
        kind = r.choice((0, 0, 0, 1, 1, 2, 3))
        if kind == 0:
            sz = (r.uniform(0.6, 1.6), r.uniform(0.02, 0.04), r.uniform(0.12, 0.2))
        elif kind == 1:
            sz = (r.uniform(0.3, 1.1), r.uniform(0.04, 0.08), r.uniform(0.05, 0.12))
        elif kind == 2:
            sz = (r.uniform(0.12, 0.35), r.uniform(0.08, 0.2), r.uniform(0.1, 0.3))
        else:
            sz = (r.uniform(0.15, 0.4), 0.01, r.uniform(0.15, 0.4))
        bm = bmesh.new()
        G.add_box(bm, (-sz[0] / 2, -sz[1] / 2, -sz[2] / 2), (sz[0] / 2, sz[1] / 2, sz[2] / 2), 0)
        o = G.mesh_obj(f"Debris{i}", bm, [mats[kind]], coll)
        o.location = (0, 0, -60)
        pieces.append(o)
    puffs = []
    for i in range(18):
        bm = bmesh.new()
        G.add_sphere(bm, (0, 0, 0), 1.0, 0, 20, 10, (1.0, 1.0, 0.8))
        o = G.mesh_obj(f"Dust{i}", bm, [M["dust"]], coll)
        o.location = (0, 0, -60); o.visible_shadow = False
        puffs.append(o)
    return {"pieces": pieces, "puffs": puffs}


def build_all(H, Hn, PM):
    coll = S.collection("Props")
    M = materials()
    P = {"M": M}
    P["bolted"] = bolted(M, PM, H, coll)
    P["units"] = units(M, H, coll)
    P["drill"] = drill(M, coll)
    P["mug"] = mug(M, coll)
    P["hat"] = hard_hat(M, coll)
    P["sheet"] = blueprint_sheet(M, coll)
    P["wrench"] = wrench(M, coll)
    P["truck"] = truck(M, coll)
    P["crash"] = debris(M, Hn, coll)
    return P
