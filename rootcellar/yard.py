"""The set for "How A Hole In Your Yard Becomes A Fridge", built with ../quicksand/sets.py helpers and CC0
Poly Haven assets (fetch_assets.py).

A back lawn in summer (the suburban_garden HDRI) that can turn to winter (snowy_park_01, keyed by
set_season()). Under the action the ground is a solid soil block (12 x 12 x 7 m, top at z = 0) whose
shader paints grass on its top face, soil strata on cut faces and bare earth on the floors, so whatever
the boolean cutters reveal is coloured right. A lawn disc with a square hole surrounds it and fades
into the photograph.

The cellar is carved, as ../snowshelter carves its cave, by boolean cutters whose sizes are keyed: the
pit (2.5 m deep), the stairs down to its door, and a section cutter that removes everything in front of
y = SEC_Y for the cutaway shots. The stone lining rises behind a mask cutter, the roof logs drop in one
by one, the soil cover rises over them, two vent pipes go through it, and shelves of food fill the back.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector

import sets as S
import field as FD                    # ../snowshelter: dome(), cutter(), callout(), snowfall(), glow()

A = S.A
PIT_X, PIT_Y, DEPTH = 1.4, 1.7, 2.5       # the dug hole (outer half sizes) and its depth
WALL = 0.3                                 # stone lining: the room inside is 2.2 x 2.8 m
IN_X, IN_Y = PIT_X - WALL, PIT_Y - WALL
FLOOR = -DEPTH
SEC_Y = -0.3                               # the cutaway plane: everything at y < SEC_Y goes
BLOCK = 7.0                                # soil block half size
LOG_R = 0.12
COVER_TOP = 0.74                           # 0.5 m of soil over the logs
DOOR_Y = 0.45                              # door / stairs half width
STEPS, TREAD = 7, 0.3
INTAKE = Vector((-0.9, 0.05, 0.0))         # cold air in: opens low
EXHAUST = Vector((0.88, 1.15, 0.0))        # warm air out: opens at the ceiling
SHELF_X = (-1.05, 0.62)
SHELF_Y = (1.0, IN_Y)
SHELF_Z = (FLOOR + 0.55, FLOOR + 1.15, FLOOR + 1.75)


def _cut(o):
    """Cutters: wire in the viewport, never rendered."""
    o.display_type = "WIRE"; o.hide_render = True
    return o


def add_bool(target, cut_obj, name, op="DIFFERENCE"):
    m = target.modifiers.new(name, "BOOLEAN")
    m.operation = op; m.solver = "MANIFOLD"; m.object = cut_obj
    try:
        m.material_mode = "INDEX"
    except Exception:
        pass
    return m


def mesh_box(name, mn, mx, coll, mat_index=0, mats=()):
    o = S.box(name, mn, mx, mats[0] if mats else S.flat(name + "_m", (1, 0, 1)), coll)
    for m in mats[1:]:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = mat_index
    return o


# ----------------------------------------------------------------------------- materials
def ground_material(name, fade=None):
    """Grass on top (z ~ 0, facing up), soil strata on cut faces, bare earth on floors and treads.
    A 'Snow' value node (0..1) turns the grass white for winter."""
    m, nt, b = S._new_mat(name)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sepn.inputs[0])
    sepp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sepp.inputs[0])
    up = S._math(nt, "GREATER_THAN", sepn.outputs[2], 0.5)
    z = sepp.outputs[2]
    top = S._math(nt, "MULTIPLY", up, S._math(nt, "GREATER_THAN", z, -0.06))
    floor = S._math(nt, "MULTIPLY", up, S._math(nt, "LESS_THAN", z, -0.06))
    # grass: two noises, warm and cool greens, with a fine blade-scale bump
    n1 = S._noise(nt, tc.outputs["Object"], 0.6, 4.0, 0.6)
    n2 = S._noise(nt, tc.outputs["Object"], 45.0, 2.0, 0.6)
    n3 = S._noise(nt, tc.outputs["Object"], 4.0, 3.0, 0.6)
    gmix = S._math(nt, "ADD", S._math(nt, "MULTIPLY", n1, 0.5), S._math(nt, "ADD", S._math(nt, "MULTIPLY", n3, 0.3), S._math(nt, "MULTIPLY", n2, 0.2)))
    grass = S._ramp(nt, gmix, [(0.36, (0.035, 0.08, 0.015)), (0.5, (0.07, 0.16, 0.025)), (0.62, (0.12, 0.2, 0.04)),
                               (0.72, (0.17, 0.2, 0.07))])
    snow_v = nt.nodes.new("ShaderNodeValue"); snow_v.name = "Snow"; snow_v.outputs[0].default_value = 0.0
    snow_col = S._ramp(nt, n2, [(0.3, (0.8, 0.84, 0.9)), (0.7, (0.93, 0.95, 0.98))])
    grass = S._mix(nt, snow_v.outputs[0], grass, snow_col)
    # soil in section: the excavated-soil scan, box-mapped, tinted darker near the top (topsoil)
    d = os.path.join(A, "tex", "excavated_soil_wall")
    mp, _ = S._mapping(nt, 1.6)
    soil = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], soil.inputs[0])
    strata = S._ramp(nt, S._math(nt, "DIVIDE", S._math(nt, "SUBTRACT", 0.0, z), 3.0),
                     [(0.0, (0.2, 0.14, 0.1)), (0.1, (0.26, 0.18, 0.12)), (0.14, (0.62, 0.48, 0.34)),
                      (0.6, (0.7, 0.5, 0.32)), (0.75, (0.55, 0.45, 0.36)), (1.0, (0.5, 0.42, 0.36))])
    soil_c = S._mix(nt, 1.0, soil.outputs["Color"], strata, blend="MULTIPLY")
    d2 = os.path.join(A, "tex", "brown_mud_dry")
    mp2, _ = S._mapping(nt, 1.2)
    fl = S._tex(nt, os.path.join(d2, "diff.jpg"), proj="BOX"); nt.links.new(mp2.outputs[0], fl.inputs[0])
    fl_c = S._mix(nt, 1.0, fl.outputs["Color"], (0.5, 0.4, 0.32), blend="MULTIPLY")
    col = S._mix(nt, floor, soil_c, fl_c)
    col = S._mix(nt, top, col, grass)
    nt.links.new(col, b.inputs["Base Color"])
    rough = S._math(nt, "ADD", 0.82, S._math(nt, "MULTIPLY", top, -0.12))
    nt.links.new(rough, b.inputs["Roughness"])
    nrm = S._tex(nt, os.path.join(d, "nor.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], nrm.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(n2, bump.inputs["Height"])
    nsel = nt.nodes.new("ShaderNodeMix"); nsel.data_type = "VECTOR"
    nt.links.new(top, nsel.inputs[0]); nt.links.new(nm.outputs["Normal"], nsel.inputs[4]); nt.links.new(bump.outputs["Normal"], nsel.inputs[5])
    nt.links.new(nsel.outputs[1], b.inputs["Normal"])
    if fade:
        dist = S._dist_xy(nt, tc.outputs["Object"])
        r0, r1 = fade
        fv = S._math(nt, "SUBTRACT", 1.0, S._math(nt, "DIVIDE", S._math(nt, "SUBTRACT", dist, r0), r1 - r0), clamp=True)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fv, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def end_grain(name):
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "RINGS"; w.inputs["Scale"].default_value = 18.0
    w.inputs["Distortion"].default_value = 3.0; w.rings_direction = "Y"
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    nt.links.new(S._ramp(nt, w.outputs["Fac"], [(0.2, (0.42, 0.28, 0.15)), (0.9, (0.62, 0.45, 0.27))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def veg(name, c0, c1, scale, rough=0.6, bump=0.4, spots=None):
    """Vegetable skin: a two-tone noise, a bump, optional dark spots (potato eyes)."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], scale, 4.0, 0.6)
    col = S._ramp(nt, n, [(0.35, c0), (0.7, c1)])
    if spots:
        v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = spots
        nt.links.new(tc.outputs["Object"], v.inputs["Vector"])
        sp = S._math(nt, "LESS_THAN", v.outputs["Distance"], 0.08)
        col = S._mix(nt, S._math(nt, "MULTIPLY", sp, 0.6), col, (0.12, 0.07, 0.03))
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = bump
    nt.links.new(n, bm_.inputs["Height"]); nt.links.new(bm_.outputs["Normal"], b.inputs["Normal"])
    return m


# ----------------------------------------------------------------------------- world: summer and winter
SEASONS = {  # hdri, strength, sun energy, sun colour, sun direction wanted (toward the sun)
    "summer": ("suburban_garden", 1.0, 4.2, (1.0, 0.93, 0.82)),
    "winter": ("snowy_park_01", 0.9, 0.6, (0.85, 0.9, 1.0)),
}
SUN_WANT = Vector((-0.42, -0.72, 0.55)).normalized()    # behind the cutaway camera, so light falls into the section


def world():
    import sets_vo                     # ../votedout: sun_direction()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    total, weights = None, {}
    for name, (hdri, strength, *_r) in SEASONS.items():
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(A, "hdri", hdri + ".hdr"), check_existing=True)
        d0 = sets_vo.sun_direction(env.image, 0.0)
        rot = math.degrees(math.atan2(d0.y, d0.x) - math.atan2(SUN_WANT.y, SUN_WANT.x))
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
        nt.links.new(env.outputs["Color"], mul.inputs[6]); mul.inputs[7].default_value = (0, 0, 0, 1)
        weights[name] = mul.inputs[7]
        if total is None:
            total = mul.outputs[2]
        else:
            add = nt.nodes.new("ShaderNodeMix"); add.data_type = "RGBA"; add.blend_type = "ADD"; add.inputs[0].default_value = 1.0
            nt.links.new(total, add.inputs[6]); nt.links.new(mul.outputs[2], add.inputs[7])
            total = add.outputs[2]
        print("season", name, "sun elevation", round(math.degrees(math.asin(d0.z)), 1), "rotation", round(rot, 1))
        if name == "summer":
            el = max(0.35, d0.z)
    nt.links.new(total, bg.inputs["Color"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.angle = math.radians(1.5)
    h = math.sqrt(max(0.0, 1 - el * el))
    d = Vector((SUN_WANT.x, SUN_WANT.y, 0)).normalized() * h + Vector((0, 0, el))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    return {"world": w, "bg": bg, "weights": weights, "sun": sun}


def set_season(R, fr, season):
    """Key the world, the sun and the snow on the lawn for one season from frame fr."""
    W = R["W"]
    for name, sock in W["weights"].items():
        k = 1.0 if name == season else 0.0
        sock.default_value = (k, k, k, 1); sock.keyframe_insert("default_value", frame=fr)
    _, strength, e, c = SEASONS[season]
    W["bg"].inputs["Strength"].default_value = strength; W["bg"].inputs["Strength"].keyframe_insert("default_value", frame=fr)
    W["sun"].data.energy = e; W["sun"].data.keyframe_insert("energy", frame=fr)
    W["sun"].data.color = c; W["sun"].data.keyframe_insert("color", frame=fr)
    for m in R["ground_mats"]:
        v = m.node_tree.nodes["Snow"].outputs[0]
        v.default_value = 1.0 if season == "winter" else 0.0; v.keyframe_insert("default_value", frame=fr)


# ----------------------------------------------------------------------------- ground + cellar
def lawn_disc(mat, coll, r=45):
    """The lawn around the soil block: 1 m cells out to r, with the block's footprint left open."""
    verts, faces, idx = [], [], {}

    def vi(i, j):
        if (i, j) not in idx:
            idx[(i, j)] = len(verts); verts.append((float(i), float(j), 0.0))
        return idx[(i, j)]
    for i in range(-r, r):
        for j in range(-r, r):
            cx, cy = i + 0.5, j + 0.5
            if abs(cx) < BLOCK and cy < BLOCK:          # the block runs out to y = -30 in front
                continue
            faces.append((vi(i, j), vi(i + 1, j), vi(i + 1, j + 1), vi(i, j + 1)))
    me = bpy.data.meshes.new("Lawn"); me.from_pydata(verts, [], faces); me.materials.append(mat)
    return S.new_obj("Lawn", me, coll)


def stairs_cutter(coll, mat):
    """The stair trench: a stepped profile in x-z (treads 0.3 m, 7 risers) extruded across the door width."""
    r = DEPTH / STEPS
    x0 = PIT_X
    pts = [(x0 - 0.1, FLOOR - 0.001), (x0 + TREAD, FLOOR - 0.001)]
    for k in range(1, STEPS):
        pts.append((x0 + TREAD * k, FLOOR + r * k))
        pts.append((x0 + TREAD * (k + 1), FLOOR + r * k))
    pts += [(x0 + TREAD * STEPS, 1.5), (x0 - 0.1, 1.5)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, -DOOR_Y, z)) for x, z in pts]
    f = bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.y += 2 * DOOR_Y
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("StairsCut"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    return _cut(S.new_obj("StairsCut", me, coll))


def cellar():
    coll = S.collection("Cellar")
    cuts = S.collection("Cutters")
    R = {"coll": coll}
    gmat = ground_material("Ground", fade=(16.0, 40.0))
    lawn_m = ground_material("LawnFar", fade=(16.0, 40.0))
    R["ground_mats"] = [gmat, lawn_m]
    R["lawn"] = lawn_disc(lawn_m, coll)
    block = S.box("SoilBlock", (-BLOCK, -30.0, -7.0), (BLOCK, BLOCK, 0.0), gmat, coll)
    block.data.materials.append(gmat)        # slot 1: what the section cutter reveals
    R["block"] = block
    # cutters (their meshes carry the ground material, so cut faces get it)
    pit = S.box("PitCut", (-PIT_X, -PIT_Y, FLOOR), (PIT_X, PIT_Y, 1.0), gmat, cuts)
    _cut(pit)                             # scale.z keyed: the pit deepens while he digs
    stairs = stairs_cutter(cuts, gmat)
    sec = S.box("SectionCut", (-30, -40, -30), (30, SEC_Y, 30), gmat, cuts); _cut(sec)
    for p in sec.data.polygons:
        p.material_index = 0
    R["pit"], R["stairs"], R["sec"] = pit, stairs, sec
    R["mods"] = {"pit": add_bool(block, pit, "pit"), "stairs": add_bool(block, stairs, "stairs"),
                 "sec": add_bool(block, sec, "section")}
    # the stone lining: four walls behind a mask cutter whose floor rises course by course
    stone = S.pbr("Stone", "stone_wall", 1.1)
    mask = S.box("StoneMask", (-4, -4, 0.0), (4, 4, 10.0), stone, cuts); _cut(mask)
    mask.location.z = FLOOR
    walls = [
        S.box("WallBack", (-PIT_X, IN_Y, FLOOR), (PIT_X, PIT_Y, 0.0), stone, coll),
        S.box("WallFront", (-PIT_X, -PIT_Y, FLOOR), (PIT_X, -IN_Y, 0.0), stone, coll),
        S.box("WallLeft", (-PIT_X, -IN_Y, FLOOR), (-IN_X, IN_Y, 0.0), stone, coll),
        S.box("WallRight", (IN_X, -IN_Y, FLOOR), (PIT_X, IN_Y, 0.0), stone, coll),
    ]
    for w_ in walls:
        w_.data.materials.append(stone)
    door = S.box("DoorCut", (IN_X - 0.2, -DOOR_Y, FLOOR - 0.1), (PIT_X + 0.2, DOOR_Y, FLOOR + 1.85), stone, cuts); _cut(door)
    add_bool(walls[3], door, "door")
    R["wall_mods"] = []
    for w_ in walls:
        R["wall_mods"].append((add_bool(w_, mask, "mask"), add_bool(w_, sec, "section")))
    R["walls"], R["mask"] = walls, mask
    # door frame (timber) in the right wall
    wood = S.pbr("Planks", "brown_planks_07", 1.0, tint=(0.6, 0.45, 0.33))
    frame = []
    for nm, mn, mx in (("PostA", (IN_X - 0.02, -DOOR_Y, FLOOR), (PIT_X + 0.02, -DOOR_Y + 0.1, FLOOR + 1.85)),
                       ("PostB", (IN_X - 0.02, DOOR_Y - 0.1, FLOOR), (PIT_X + 0.02, DOOR_Y, FLOOR + 1.85)),
                       ("Lintel", (IN_X - 0.04, -DOOR_Y - 0.1, FLOOR + 1.85), (PIT_X + 0.04, DOOR_Y + 0.1, FLOOR + 2.0))):
        o = S.box(nm, mn, mx, wood, coll); o.data.materials.append(wood); add_bool(o, sec, "section"); frame.append(o)
    R["frame"] = frame
    # roof: logs along y, resting on the front and back walls
    bark = S.pbr("Bark", "bark_brown_02", 0.6)
    ref = bpy.data.objects.new("WorldRef", None); S.link(ref, coll)
    for nd in bark.node_tree.nodes:                 # world-space mapping: logs are stretched by scale.y
        if nd.type == "TEX_COORD":
            nd.object = ref
    grain = end_grain("EndGrain")
    logs = []
    n = 12
    for i in range(n):
        # a log whose origin is its back end and which runs along -y for scale.y metres: the cutaway
        # shortens it to the section plane (the end grain then shows), instead of a boolean whose
        # cap n-gon rendered with holes
        r = LOG_R * random.Random(i).uniform(0.9, 1.05)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x, -(v.co.z + 0.5), v.co.y))
        me = bpy.data.meshes.new(f"Log{i}"); bm.to_mesh(me); bm.free()
        me.materials.append(bark); me.materials.append(grain)
        for p in me.polygons:
            p.material_index = 1 if abs(p.normal.y) > 0.9 else 0
            p.use_smooth = p.material_index == 0
        lg = S.new_obj(f"Log{i}", me, coll)
        lg.location = (-1.32 + 2.64 * i / (n - 1), PIT_Y + 0.2, LOG_R)
        lg.rotation_euler.z = math.radians(random.Random(i + 9).uniform(-1.5, 1.5))
        lg.scale = (1, 2 * PIT_Y + 0.4, 1)
        logs.append(lg)
    R["logs"] = logs
    R["log_len"] = {"full": 2 * PIT_Y + 0.4, "cut": PIT_Y + 0.2 - SEC_Y + 0.02}
    # the soil cover: a rounded heap over the logs, 0.5 m thick, cut by the stairs and the section
    cov_m = S.pbr("CoverSoil", "brown_mud_dry", 1.2, tint=(0.8, 0.72, 0.62))
    cov = cover_mesh(cov_m, coll)
    add_bool(cov, stairs, "stairs"); add_bool(cov, sec, "section")
    R["cover"] = cov
    R["pipes"] = pipes(coll, sec)
    R["shelves"] = shelves(coll, wood)
    R["fill"] = fill_light(coll)
    return R


def cover_mesh(mat, coll, hx=PIT_X + 0.7, hy=PIT_Y + 0.7, n=48):
    """The soil heaped over the roof: a solid with a flat base and a rounded, lumpy top that is
    COVER_TOP high in the middle and still 0.25 m over the ends of the logs."""
    rnd = random.Random(11)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]

    def h(x, y):
        u = 1 - (abs(x) / hx) ** 4 - (abs(y) / hy) ** 4
        if u <= 0:
            return 0.0
        lump = 0.03 * math.sin(3.1 * x + ph[0]) * math.sin(2.7 * y + ph[1]) + 0.02 * math.sin(7 * x + 5 * y + ph[2])
        return max(0.0, COVER_TOP * math.sqrt(u) + lump * min(1.0, u * 4))
    bm = bmesh.new()
    T, B = {}, {}
    for i in range(n + 1):
        for j in range(n + 1):
            x = -hx + 2 * hx * i / n; y = -hy + 2 * hy * j / n
            T[i, j] = bm.verts.new((x, y, h(x, y)))
            B[i, j] = bm.verts.new((x, y, -0.03))
    for i in range(n):
        for j in range(n):
            bm.faces.new((T[i, j], T[i + 1, j], T[i + 1, j + 1], T[i, j + 1]))
            bm.faces.new((B[i, j], B[i, j + 1], B[i + 1, j + 1], B[i + 1, j]))
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
    for k in range(len(ring)):
        a_, b_ = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new((B[a_], B[b_], T[b_], T[a_]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("Cover"); bm.to_mesh(me); bm.free()
    me.materials.append(mat); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return S.new_obj("Cover", me, coll)


def pipes(coll, sec):
    """Two vent pipes through the roof: the intake reaches down to 30 cm above the floor, the exhaust
    starts at the ceiling and stands taller outside, each with a rain cap."""
    m = S.flat("PipeMetal", (0.55, 0.56, 0.58), 0.35, metal=0.8)
    out = {}
    for name, p, z0, z1 in (("intake", INTAKE, FLOOR + 0.3, COVER_TOP + 0.45), ("exhaust", EXHAUST, -0.02, COVER_TOP + 1.0)):
        root = bpy.data.objects.new(f"Pipe_{name}", None); S.link(root, coll)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=z1 - z0, vertices=24, location=(0, 0, (z0 + z1) / 2))
        t = bpy.context.active_object; t.name = f"PipeTube_{name}"
        bpy.ops.mesh.primitive_cone_add(radius1=0.11, radius2=0.02, depth=0.09, vertices=24, location=(0, 0, z1 + 0.1))
        cap = bpy.context.active_object; cap.name = f"PipeCap_{name}"
        for o in (t, cap):
            o.data.materials.append(m)
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o); o.parent = root
            for poly in o.data.polygons:
                poly.use_smooth = abs(poly.normal.z) < 0.9
        sm = t.modifiers.new("hollow", "SOLIDIFY"); sm.thickness = 0.006
        root.location = (p.x, p.y, 0)
        out[name] = {"root": root, "parts": [t, cap], "z0": z0, "z1": z1}
    return out


def shelves(coll, wood):
    """Plank shelves along the back wall."""
    parts = []
    for k, z in enumerate(SHELF_Z):
        parts.append(S.box(f"Shelf{k}", (SHELF_X[0], SHELF_Y[0], z - 0.035), (SHELF_X[1], SHELF_Y[1] - 0.01, z), wood, coll))
    for x in (SHELF_X[0] + 0.03, (SHELF_X[0] + SHELF_X[1]) / 2, SHELF_X[1] - 0.03):
        for y in (SHELF_Y[0] + 0.03, SHELF_Y[1] - 0.04):
            parts.append(S.box("Upright", (x - 0.025, y - 0.025, FLOOR), (x + 0.025, y + 0.025, SHELF_Z[-1] + 0.02), wood, coll))
    return parts


def fill_light(coll):
    """The cutaway's fill: a big soft area light behind the camera, through the open section."""
    L = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA")); S.link(L, coll)
    L.data.shape = "RECTANGLE"; L.data.size = 4.0; L.data.size_y = 3.0
    L.data.color = (1.0, 0.95, 0.88); L.data.energy = 0.0
    L.location = (-0.8, -4.5, -1.0)
    L.rotation_euler = (Vector((0.2, 1.4, 0.0)) - L.location).to_track_quat("-Z", "Y").to_euler()
    return L


# ----------------------------------------------------------------------------- food
def _veg_obj(name, me, coll, loc, rot=(0, 0, 0), scale=1.0):
    o = bpy.data.objects.new(name, me); S.link(o, coll)
    o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return o


def _lumpy(name, r, sq, mat, seed, amp=0.12, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1.0)
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]
    for v in bm.verts:
        c = v.co
        k = 1 + amp * (math.sin(3 * c.x + ph[0]) * math.sin(2 * c.y + ph[1]) + 0.5 * math.sin(4 * c.z + ph[2]))
        v.co = Vector((c.x * r * sq[0] * k, c.y * r * sq[1] * k, c.z * r * sq[2] * k))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return me


def crate(name, loc, coll, w=0.58, d=0.27, h=0.23, slat=0.06):
    """A plain slatted vegetable crate: three slats a side with gaps, a solid floor, corner posts."""
    wood = bpy.data.materials["Planks"]
    root = bpy.data.objects.new(name, None); S.link(root, coll)
    parts = [S.box(name + "Floor", (-w / 2, -d / 2, 0.0), (w / 2, d / 2, 0.015), wood, coll)]
    for k in range(3):
        z0 = 0.02 + k * (h - 0.02) / 3; z1 = z0 + slat
        parts += [S.box(name + "S", (-w / 2, -d / 2, z0), (w / 2, -d / 2 + 0.012, z1), wood, coll),
                  S.box(name + "S", (-w / 2, d / 2 - 0.012, z0), (w / 2, d / 2, z1), wood, coll),
                  S.box(name + "S", (-w / 2, -d / 2, z0), (-w / 2 + 0.012, d / 2, z1), wood, coll),
                  S.box(name + "S", (w / 2 - 0.012, -d / 2, z0), (w / 2, d / 2, z1), wood, coll)]
    for x in (-w / 2 + 0.012, w / 2 - 0.035):
        for y in (-d / 2 + 0.012, d / 2 - 0.035):
            parts.append(S.box(name + "Post", (x, y, 0.0), (x + 0.023, y + 0.023, h), wood, coll))
    for o in parts:
        o.parent = root
    root.location = loc
    return root


def food(coll):
    R = {}
    potato_m = veg("Potato", (0.42, 0.3, 0.17), (0.58, 0.44, 0.27), 22.0, 0.75, 0.25, spots=30.0)
    carrot_m = veg("Carrot", (0.85, 0.3, 0.04), (0.95, 0.42, 0.08), 30.0, 0.5, 0.3)
    top_m = veg("CarrotTop", (0.1, 0.3, 0.05), (0.2, 0.45, 0.08), 20.0, 0.6, 0.2)
    cab_m = veg("Cabbage", (0.32, 0.55, 0.2), (0.6, 0.78, 0.4), 7.0, 0.45, 0.8)
    sprout_m = veg("Sprout", (0.55, 0.35, 0.6), (0.85, 0.72, 0.85), 40.0, 0.5, 0.2)
    pot_meshes = [_lumpy(f"PotatoMesh{i}", 0.042, (1.25, 0.95, 0.8), potato_m, i) for i in range(5)]
    # crates of potatoes on the floor under the bottom shelf
    crates, potatoes, sprouts = [], [], []
    for k, x in enumerate((-0.72, -0.12)):
        cr = crate(f"Crate{k}", (x, 1.18, FLOOR), coll)
        crates.append(cr)
        rnd = random.Random(40 + k)
        for i in range(48):
            px = x + rnd.uniform(-0.25, 0.25); py = 1.18 + rnd.uniform(-0.1, 0.1)
            dome_ = 0.05 * (1 - ((px - x) / 0.28) ** 2) * (1 - ((py - 1.18) / 0.13) ** 2)
            pz = FLOOR + 0.17 + rnd.uniform(-0.03, 0.02) + dome_ + (0.03 if i > 30 else 0)
            p = _veg_obj("Potato", pot_meshes[i % 5], coll, (px, py, pz), (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)))
            potatoes.append((p, k))
            if k == 1 and i > 22:            # the crate next to the apples sprouts
                for j in range(2):
                    bpy.ops.mesh.primitive_cone_add(radius1=0.008, radius2=0.004, depth=0.05, vertices=8)
                    s = bpy.context.active_object; s.name = "Sprout"; s.data.materials.append(sprout_m)
                    for c in list(s.users_collection):
                        c.objects.unlink(s)
                    coll.objects.link(s)
                    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.6, 1.4))).normalized()
                    s.location = Vector((px, py, pz)) + d * 0.03
                    s.rotation_mode = "QUATERNION"; s.rotation_quaternion = d.to_track_quat("Z", "Y")
                    s["dir"] = d
                    sprouts.append(s)
    R["crates"], R["potatoes"], R["sprouts"] = crates, potatoes, sprouts
    # carrots in two baskets on the bottom shelf
    bpy.ops.mesh.primitive_cone_add(radius1=0.02, radius2=0.004, depth=0.17, vertices=12)
    cm = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object); cm.materials.append(carrot_m)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.06, vertices=8)
    tm = bpy.context.active_object.data; bpy.data.objects.remove(bpy.context.active_object); tm.materials.append(top_m)
    baskets, carrots = [], []
    for k, x in enumerate((-0.78, -0.3)):
        b = S.import_gltf("wicker_basket_01", coll, (x, 1.2, SHELF_Z[0]), rot_z=0.05 * k)
        baskets.append(b)
        rnd = random.Random(70 + k)
        for i in range(16):
            px = x + rnd.uniform(-0.12, 0.12); py = 1.2 + rnd.uniform(-0.08, 0.08); pz = SHELF_Z[0] + 0.06 + 0.012 * (i // 6)
            a = rnd.uniform(-0.5, 0.5)
            root = bpy.data.objects.new("CarrotRoot", None); S.link(root, coll)
            root.location = (px, py, pz); root.rotation_euler = (math.radians(90) + rnd.uniform(-0.2, 0.2), 0, math.radians(90) + a)
            c = _veg_obj("Carrot", cm, coll, (0, 0, 0)); c.parent = root
            t = _veg_obj("CarrotTop", tm, coll, (0, 0, 0.11)); t.parent = root
            carrots.append(root)
    R["baskets"], R["carrots"] = baskets, carrots
    # cabbages on the middle shelf
    cab_meshes = [_lumpy(f"CabbageMesh{i}", 0.085, (1.0, 1.0, 0.9), cab_m, 100 + i, amp=0.08, seg=24) for i in range(3)]
    cabs = []
    for i, x in enumerate((-0.92, -0.72, -0.52, -0.3, -0.1, 0.12, 0.34, 0.52)):
        cabs.append(_veg_obj("Cabbage", cab_meshes[i % 3], coll, (x, 1.2 + 0.03 * (i % 2), SHELF_Z[1] + 0.075), (0, 0, i)))
    R["cabbages"] = cabs
    # jars on the top shelf
    glass = S.flat("JarGlass", (0.95, 0.97, 0.95), 0.05)
    gb = glass.node_tree.nodes["Principled BSDF"]; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["IOR"].default_value = 1.45
    lid = S.flat("JarLid", (0.72, 0.6, 0.2), 0.35, metal=0.9)
    jars = []
    fills = [(0.35, 0.45, 0.1), (0.6, 0.05, 0.05), (0.9, 0.5, 0.1), (0.35, 0.45, 0.1), (0.5, 0.1, 0.25), (0.9, 0.5, 0.1), (0.6, 0.05, 0.05)]
    for i, x in enumerate((-0.95, -0.82, -0.62, -0.49, -0.3, -0.17, 0.02)):
        fm = S.flat(f"JarFill{i}", fills[i], 0.4)
        for nm, r, h, z, mt in (("Jar", 0.045, 0.14, 0.07, glass), ("JarFill", 0.04, 0.115, 0.06, fm), ("JarLid", 0.046, 0.02, 0.15, lid)):
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=24, location=(x, 1.2, SHELF_Z[2] + z))
            o = bpy.context.active_object; o.name = nm; o.data.materials.append(mt)
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o); jars.append(o)
            for p in o.data.polygons:
                p.use_smooth = abs(p.normal.z) < 0.9
    R["jars"] = jars
    # the apple basket (moved next to the potatoes in the last beat)
    ab = S.import_gltf("wicker_basket_01", coll, (0.62, 0.3, FLOOR), rot_z=0.3)
    apples = []
    rnd = random.Random(5)
    for i in range(9):
        a = S.import_gltf("food_apple_01", coll, (0, 0, 0), rot_z=rnd.uniform(0, 6.28), scale=0.85)
        a.parent = ab
        a.location = (rnd.uniform(-0.11, 0.11), rnd.uniform(-0.07, 0.07), 0.03 + 0.04 * (i // 5))
        apples.append(a)
    R["apple_basket"], R["apples"] = ab, apples
    # lantern on the top shelf, with its light
    R["lantern"] = S.import_gltf("Lantern_01", coll, (0.4, 1.2, SHELF_Z[2]), rot_z=0.4, scale=0.9)
    L = bpy.data.objects.new("LanternLight", bpy.data.lights.new("LanternLight", "POINT")); S.link(L, coll)
    L.data.color = (1.0, 0.62, 0.3); L.data.shadow_soft_size = 0.04; L.data.energy = 0.0
    L.location = (0.4, 1.2, SHELF_Z[2] + 0.13)
    R["lantern_light"] = L
    return R


# ----------------------------------------------------------------------------- props, air, callouts
def props(coll):
    R = {}
    R["spade"] = S.import_gltf("rusted_spade_01", coll, (-2.4, -1.0, 0))
    stone = bpy.data.materials["Stone"]
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.26, v.co.y * 0.16, v.co.z * 0.13))
    me = bpy.data.meshes.new("HeldStone"); bm.to_mesh(me); bm.free(); me.materials.append(stone)
    st = S.new_obj("HeldStone", me, coll)
    bv = st.modifiers.new("bevel", "BEVEL"); bv.width = 0.03; bv.segments = 2
    R["stone"] = st
    # floor damp: a faint cool haze at floor level
    haze_m = S.flat("Damp", (0.75, 0.85, 0.95), 0.5)
    hb = haze_m.node_tree.nodes["Principled BSDF"]
    hb.inputs["Alpha"].default_value = 0.16
    hb.inputs["Emission Color"].default_value = (0.6, 0.75, 0.9, 1); hb.inputs["Emission Strength"].default_value = 0.25
    R["damp"] = S.box("DampAir", (-IN_X + 0.02, SEC_Y + 0.01, FLOOR + 0.01), (IN_X - 0.02, IN_Y - 0.02, FLOOR + 0.28), haze_m, coll)
    # measuring bar for the depth
    white = FD.glow("BarWhite", (1, 1, 1), 2.5)
    bar = bpy.data.objects.new("DepthBar", None); S.link(bar, coll)
    for nm, mn, mx in (("BarLine", (-0.012, -0.01, -1.0), (0.012, 0.01, 0.0)), ("BarTickTop", (-0.08, -0.01, -0.012), (0.08, 0.01, 0.012)),
                       ("BarTickBot", (-0.08, -0.01, -1.0), (0.08, 0.01, -0.976))):
        o = S.box(nm, mn, mx, white, coll); o.parent = bar
    R["bar"] = bar
    return R


def air(coll, n=20):
    """Glowing air motes: blue for the cold air coming in, orange for the warm air going out."""
    blue = FD.glow("AirCold", (0.1, 0.45, 1.0), 1.6)
    warm = FD.glow("AirWarm", (1.0, 0.3, 0.05), 1.6)
    eth = FD.glow("Ethylene", (0.45, 0.9, 0.15), 0.8)
    R = {"cold": [], "warm": [], "eth": []}
    for key, m, cnt, r in (("cold", blue, n, 0.045), ("warm", warm, n, 0.045), ("eth", eth, 16, 0.009)):
        for i in range(cnt):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=12, ring_count=6)
            o = bpy.context.active_object; o.name = f"Air_{key}{i}"; o.data.materials.append(m)
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
            R[key].append(o)
    return R


def build_all():
    W = world()
    R = {"W": W}
    R.update(cellar())
    coll = R["coll"]
    R["food"] = food(coll)
    R["props"] = props(coll)
    R["air"] = air(coll)
    R["snowfall"] = FD.snowfall(coll, count=4000, speed=0.9, box=(14.0, 16.0, 7.0), center=(0.0, 1.0))
    cc = S.collection("Callouts")
    R["callouts"] = {
        "2.5": FD.callout("Call25", "2.5 m", (-1.05, SEC_Y - 0.05, 0.5), 0.42, (1, 1, 1), cc),
        "10": FD.callout("Call10", "10°C", (-0.55, SEC_Y + 0.6, FLOOR + 1.15), 0.5, (0.45, 0.75, 1.0), cc),
        "30": FD.callout("Call30", "30°C", (0.0, 1.5, 1.6), 0.62, (1.0, 0.55, 0.2), cc),
        "-10": FD.callout("CallM10", "-10°C", (0.0, 1.5, 1.6), 0.62, (0.75, 0.88, 1.0), cc),
        "0.5": FD.callout("Call05", "0.5 m", (-1.45, SEC_Y - 0.05, 1.25), 0.3, (1, 1, 1), cc),
        "35": FD.callout("Call35", "35°C", (-0.6, -1.0, 2.6), 0.55, (1.0, 0.5, 0.15), cc),
        "10b": FD.callout("Call10b", "10°C", (-0.35, SEC_Y + 0.5, FLOOR + 2.05), 0.42, (0.45, 0.75, 1.0), cc),
        "months": FD.callout("CallMonths", "6 MONTHS", (-0.22, SEC_Y + 0.6, SHELF_Z[1] + 0.33), 0.2, (1, 1, 1), cc),
        "eth": FD.callout("CallEth", "ETHYLENE", (0.22, 0.75, FLOOR + 0.62), 0.12, (0.6, 1.0, 0.35), cc),
    }
    return R
