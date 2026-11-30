"""The set for "How A Pile Of Snow Becomes A Shelter", built with ../quicksand/sets.py helpers and CC0
Poly Haven assets (fetch_assets.py).

A snowfield under a storm sky (the snowy_hillside HDRI, whose treeline frames it) with a textured snow
disc under the action that fades into the photograph, a stump and the spade. (Poly Haven's fir and
pine models are 0.5 to 1 GB of geometry each, too heavy here.) The mound is a solid lumpy dome; the cave
is carved by boolean cutters whose sizes are keyed, as the doghouse short digs its shafts: the cavity,
the entrance tunnel and the vent; a fourth cutter removes the near (-X) half for the cutaway shots.
Snowfall is a geometry-nodes point cloud animated by scene time, so every frame renders on its own.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector

import sets as S

A = S.A
M = Vector((0.0, 1.6, 0.0))        # centre of the mound's base
RX, RY, RZ = 1.8, 1.8, 2.0          # outer radii: 2 m high
WALL = 0.3                          # the stick depth = the wall thickness
TUN_W, TUN_H = 0.78, 0.8            # entrance tunnel (on the -Y side, away from the wind)
BENCH_H = 0.45


# ----------------------------------------------------------------------------- materials
def snow_material(name, tex="snow_02", size=1.6, tint=(1.0, 1.0, 1.0), sss=0.0, bump=0.35):
    """Clean, bright packed snow: procedural (the Poly Haven snow scans read grey and dirty here), with a
    fine noise bump and sparkle-free roughness. Subsurface is off by default: at this size it changed
    nothing visible and cost 2.4x the render time in the cave shots."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = S._noise(nt, tc.outputs["Object"], 6.0 / size, 6.0, 0.6)
    n2 = S._noise(nt, tc.outputs["Object"], 40.0 / size, 4.0, 0.5)
    col = S._ramp(nt, n1, [(0.3, (0.82 * tint[0], 0.86 * tint[1], 0.92 * tint[2])), (0.7, (0.95 * tint[0], 0.97 * tint[1], 1.0 * tint[2]))])
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (0.35, 0.55, 0.8)
    b.inputs["Subsurface Scale"].default_value = 0.06
    bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = bump
    mixn = S._math(nt, "ADD", S._math(nt, "MULTIPLY", n1, 0.6), S._math(nt, "MULTIPLY", n2, 0.4))
    nt.links.new(mixn, bm_.inputs["Height"]); nt.links.new(bm_.outputs["Normal"], b.inputs["Normal"])
    return m


def glow(name, col, strength):
    m = S.flat(name, col, 0.5)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = strength
    return m


# ----------------------------------------------------------------------------- world + ground
def world(strength=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(200))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(A, "hdri", "snowy_hillside.hdr"), check_existing=True)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    bg = nt.nodes["Background"]; bg.inputs["Strength"].default_value = strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.energy = 1.2; sun.data.color = (0.85, 0.9, 1.0); sun.data.angle = math.radians(8)   # soft overcast key
    sun.rotation_euler = (Vector((0.5, 0.6, -0.65)) * -1).to_track_quat("-Z", "Y").to_euler()
    return {"world": w, "bg": bg, "sun": sun}


def ground(coll):
    m = snow_material("SnowGround", "snow_02", 2.0)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    dist = S._dist_xy(nt, tc.outputs["Object"])
    fadev = S._math(nt, "SUBTRACT", 1.0, S._math(nt, "DIVIDE", S._math(nt, "SUBTRACT", dist, 16.0), 24.0), clamp=True)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fadev, mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    g = S.grid("SnowGround", 90, 90, 90, 90, m, coll)
    d = g.modifiers.new("drifts", "DISPLACE"); tx = bpy.data.textures.new("Drifts", "CLOUDS"); tx.noise_scale = 3.0
    d.texture = tx; d.strength = 0.12; d.mid_level = 0.5
    return g


# ----------------------------------------------------------------------------- the mound and its cutters
def dome(name, rx, ry, rz, center, mat, coll, seg=64, rings=32):
    """A closed half-ellipsoid (flat base on z = 0): a proper solid for the boolean cuts."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in [v for v in bm.verts if v.co.z < -1e-4]:
        bm.verts.remove(v)
    for v in bm.verts:
        if abs(v.co.z) < 1e-4:
            v.co.z = 0.0
    edges = [e for e in bm.edges if e.is_boundary]
    bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    for v in bm.verts:
        v.co = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    if mat:
        me.materials.append(mat)
    o = S.new_obj(name, me, coll)
    o.location = center
    return o


def cutter(name, obj, coll):
    obj.name = name
    obj.display_type = "WIRE"; obj.hide_render = True
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def add_bool(target, cutter_obj, name, material_mode="INDEX"):
    m = target.modifiers.new(name, "BOOLEAN")
    m.operation = "DIFFERENCE"; m.solver = "MANIFOLD"; m.object = cutter_obj   # EXACT collapses the section cut
    try:
        m.material_mode = material_mode
    except Exception:
        pass
    return m


def mound():
    coll = S.collection("Mound")
    cuts = S.collection("Cutters")
    snow = snow_material("SnowMound", "snow_02", 1.2)
    inner = snow_material("SnowInside", "snow_04", 0.7, tint=(0.95, 0.97, 1.0))
    R = {"coll": coll}
    mo = dome("Mound", RX, RY, RZ, M, snow, coll)
    mo.data.materials.append(inner)          # index 1: what the cutters reveal
    d = mo.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new("Lumps", "CLOUDS"); tx.noise_scale = 0.45
    d.texture = tx; d.strength = 0.07; d.texture_coords = "OBJECT"
    # cutters: their meshes carry the "inside" material so cut faces get it
    cav = dome("CavityCut", RX - WALL, RY - WALL, RZ - WALL, M + Vector((0, 0, -0.02)), inner, coll, 48, 24)
    cav.scale = (1, 1, 1)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((v.co.x) * TUN_W, (v.co.y + 0.5) * 1.0, (v.co.z + 0.5) * (TUN_H + 0.3) - 0.3))
    me = bpy.data.meshes.new("TunnelCut"); bm.to_mesh(me); bm.free(); me.materials.append(inner)
    tun = S.new_obj("TunnelCut", me, coll)
    tun.location = M + Vector((0, -RY - 0.4, 0))           # grows along +Y (its scale.y) into the mound
    bev = tun.modifiers.new("round", "BEVEL"); bev.width = 0.12; bev.segments = 4
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=1.2, vertices=16, location=M + Vector((0.1, 0.25, RZ - 0.1)))
    vent = bpy.context.active_object; vent.data.materials.append(inner)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(M.x - 5.55, M.y, 1.0))   # removes x < -0.55
    sec = bpy.context.active_object; sec.scale = (10.0, 12.0, 8.0); sec.data.materials.append(inner)
    for name, o in (("CavityCut", cav), ("TunnelCut", tun), ("VentCut", vent), ("SectionCut", sec)):
        cutter(name, o, cuts)
    R["mound"] = mo
    R["cav"], R["tun"], R["vent"], R["sec"] = cav, tun, vent, sec
    R["mods"] = {"cav": add_bool(mo, cav, "cavity"), "tun": add_bool(mo, tun, "tunnel"),
                 "vent": add_bool(mo, vent, "vent"), "sec": add_bool(mo, sec, "section")}
    # the bench: packed snow across the back of the cave, raised above the cold-air trench
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 2.6, (v.co.y + 0.5) * 1.3, (v.co.z + 0.5) * BENCH_H))
    me = bpy.data.meshes.new("Bench"); bm.to_mesh(me); bm.free(); me.materials.append(inner)
    bench = S.new_obj("Bench", me, coll); bench.location = M + Vector((0, -0.15, 0))
    bv = bench.modifiers.new("round", "BEVEL"); bv.width = 0.1; bv.segments = 4
    add_bool(bench, sec, "section")
    # trim the bench to the cave: keep only what is inside the cavity
    keep = bench.modifiers.new("in_cave", "BOOLEAN"); keep.operation = "INTERSECT"; keep.solver = "MANIFOLD"; keep.object = cav
    R["bench"] = bench
    # cold air pooling in the trench: a faint blue haze at floor level, only in the bench shot
    haze_m = S.flat("ColdAir", (0.55, 0.75, 1.0), 0.5)
    hb = haze_m.node_tree.nodes["Principled BSDF"]
    hb.inputs["Alpha"].default_value = 0.22
    hb.inputs["Emission Color"].default_value = (0.4, 0.6, 1.0, 1); hb.inputs["Emission Strength"].default_value = 0.4
    haze = S.box("ColdAir", (M.x - 1.2, M.y - 1.5, 0.01), (M.x + 1.2, M.y - 0.15, 0.22), haze_m, coll)
    R["haze"] = haze
    # depth-gauge sticks: radial, 30 cm inside the surface, 30 cm sticking out
    wood = S.flat("Stick", (0.3, 0.2, 0.11), 0.7)
    rnd = random.Random(3)
    sticks = []
    pts = []
    for ring, (el, n) in enumerate(((22, 9), (48, 7), (75, 3))):
        for i in range(n):
            az = math.radians(360 * i / n + ring * 20 + rnd.uniform(-8, 8))
            e = math.radians(el + rnd.uniform(-4, 4))
            d = Vector((math.cos(e) * math.cos(az), math.cos(e) * math.sin(az), math.sin(e)))
            if d.y < -0.55 and d.z < 0.55:
                continue                      # leave the entrance side clear
            pts.append(d)
    pts.append(Vector((0, 0, 1)))
    for k, d in enumerate(pts):
        surf = M + Vector((d.x * RX, d.y * RY, d.z * RZ))
        nrm = Vector((d.x / RX, d.y / RY, d.z / RZ)).normalized()
        tip = surf - nrm * WALL
        bpy.ops.mesh.primitive_cylinder_add(radius=0.011, depth=0.62, vertices=8,
                                            location=tip + nrm * 0.26)
        st = bpy.context.active_object; st.name = f"Stick{k}"
        st.rotation_mode = "QUATERNION"; st.rotation_quaternion = nrm.to_track_quat("Z", "Y")
        st.data.materials.append(wood)
        for c in list(st.users_collection):
            c.objects.unlink(st)
        coll.objects.link(st)
        sticks.append((st, surf, nrm))
    R["sticks"] = sticks
    return R


# ----------------------------------------------------------------------------- snowfall
def snowfall(coll, count=5000, speed=1.1, box=(16.0, 18.0, 8.0), center=(0.0, 1.5)):
    """Geometry nodes: random points in a box, falling at `speed` m/s with a drift, wrapped in height."""
    me = bpy.data.meshes.new("SnowEmitter")
    o = S.new_obj("Snowfall", me, coll)
    ng = bpy.data.node_groups.new("Snowfall", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    pts = N.new("GeometryNodePoints"); pts.inputs["Count"].default_value = count
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = "FLOAT_VECTOR"
    rnd.inputs["Min"].default_value = (center[0] - box[0] / 2, center[1] - box[1] / 2, 0.0)
    rnd.inputs["Max"].default_value = (center[0] + box[0] / 2, center[1] + box[1] / 2, box[2])
    ng.links.new(rnd.outputs["Value"], pts.inputs["Position"])
    tm = N.new("GeometryNodeInputSceneTime")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ"); ng.links.new(pos.outputs[0], sep.inputs[0])

    def math(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                ng.links.new(v, n.inputs[i])
        return n.outputs[0]
    t = tm.outputs["Seconds"]
    z = math("FLOORED_MODULO", math("SUBTRACT", sep.outputs[2], math("MULTIPLY", t, speed)), box[2])
    x = math("ADD", math("ADD", sep.outputs[0], math("MULTIPLY", t, 0.9)),
             math("MULTIPLY", math("SINE", math("ADD", math("MULTIPLY", t, 1.7), math("MULTIPLY", sep.outputs[1], 3.0)), 0), 0.25))
    x = math("ADD", math("FLOORED_MODULO", math("SUBTRACT", x, center[0] - box[0] / 2), box[0]), center[0] - box[0] / 2)
    comb = N.new("ShaderNodeCombineXYZ")
    ng.links.new(x, comb.inputs[0]); ng.links.new(sep.outputs[1], comb.inputs[1]); ng.links.new(z, comb.inputs[2])
    setp = N.new("GeometryNodeSetPosition")
    ng.links.new(pts.outputs[0], setp.inputs["Geometry"]); ng.links.new(comb.outputs[0], setp.inputs["Position"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 0.009; ico.inputs["Subdivisions"].default_value = 1
    inst = N.new("GeometryNodeInstanceOnPoints")
    ng.links.new(setp.outputs[0], inst.inputs["Points"]); ng.links.new(ico.outputs["Mesh"], inst.inputs["Instance"])
    mat = N.new("GeometryNodeSetMaterial")
    flake = S.flat("Flake", (0.95, 0.97, 1.0), 0.6)
    mat.inputs["Material"].default_value = flake
    ng.links.new(inst.outputs[0], mat.inputs["Geometry"])
    ng.links.new(mat.outputs[0], go.inputs[0])
    mod = o.modifiers.new("snowfall", "NODES"); mod.node_group = ng
    return o


# ----------------------------------------------------------------------------- props
def props(coll):
    R = {}
    R["spade"] = S.import_gltf("rusted_spade_01", coll, (2.5, -0.5, 0))
    R["stump"] = S.import_gltf("tree_stump_01", coll, (2.4, -0.2, 0), rot_z=0.6)
    R["candle"] = S.import_gltf("wooden_candlestick", coll, M + Vector((0.95, 0.55, BENCH_H)), scale=1.0)
    fire = glow("CandleFlame", (1.0, 0.62, 0.25), 25.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(0, 0, 0))
    fl = bpy.context.active_object; fl.name = "Flame"; fl.scale = (1, 1, 2.2); fl.data.materials.append(fire)
    for c in list(fl.users_collection):
        c.objects.unlink(fl)
    coll.objects.link(fl)
    L = bpy.data.objects.new("CandleLight", bpy.data.lights.new("CandleLight", "POINT")); S.link(L, coll)
    L.data.color = (1.0, 0.6, 0.3); L.data.shadow_soft_size = 0.02; L.data.energy = 0.0
    R["flame"], R["candle_light"] = fl, L
    # backpack: a rounded orange pack with a flap and straps
    nylon = S.flat("PackNylon", (0.85, 0.28, 0.05), 0.55)
    strap = S.flat("PackStrap", (0.06, 0.06, 0.07), 0.6)
    root = bpy.data.objects.new("Backpack", None); S.link(root, coll)
    b = S.box("PackBody", (-0.17, -0.12, 0.0), (0.17, 0.12, 0.55), nylon, coll, bevel=0.06); b.parent = root
    fl2 = S.box("PackFlap", (-0.16, -0.13, 0.42), (0.16, 0.1, 0.6), nylon, coll, bevel=0.04); fl2.parent = root
    for x in (-0.09, 0.09):
        s_ = S.box("PackStrap", (x - 0.025, 0.12, 0.05), (x + 0.025, 0.15, 0.5), strap, coll); s_.parent = root
    root.location = (2.0, -1.0, 0.0)
    R["pack"] = root
    # the drip: a clear water drop
    water = S.flat("Water", (0.9, 0.95, 1.0), 0.02)
    wb = water.node_tree.nodes["Principled BSDF"]
    wb.inputs["Transmission Weight"].default_value = 1.0; wb.inputs["IOR"].default_value = 1.33
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(0, 0, 0))
    dr = bpy.context.active_object; dr.name = "Drip"; dr.scale = (1, 1, 1.35); dr.data.materials.append(water)
    for c in list(dr.users_collection):
        c.objects.unlink(dr)
    coll.objects.link(dr)
    R["drip"] = dr
    return R


def callout(name, body, loc, size, col, coll, face=0.0):
    """Floating number in the channel's style: bold white (or tinted) text with a dark drop shadow."""
    out = []
    for k, (c, off, strength) in enumerate(((col, Vector((0, 0, 0)), 3.0), ((0.0, 0.0, 0.0), Vector((0.02, 0.02, -0.02)), 0.0))):
        cu = bpy.data.curves.new(f"{name}{k}", "FONT"); cu.body = body; cu.size = size; cu.extrude = 0.01
        cu.align_x = "CENTER"; cu.align_y = "CENTER"
        try:
            cu.font = bpy.data.fonts.load(os.path.join(os.environ["QS_SCRATCH"], "..", "fonts", "OpenSans-ExtraBold.ttf"), check_existing=True)
        except Exception:
            pass
        o = bpy.data.objects.new(f"{name}{k}", cu); S.link(o, coll)
        o.data.materials.append(glow(f"{name}_m{k}", c, strength) if strength else S.flat(f"{name}_m{k}", c, 0.8))
        rf = math.radians(face)
        o.location = Vector(loc) + Vector((off.x * math.cos(rf) - off.y * math.sin(rf), off.x * math.sin(rf) + off.y * math.cos(rf), off.z)) * size
        o.rotation_euler = (math.radians(90), 0, math.radians(face))
        out.append(o)
    return out


def build_all():
    W = world()
    coll = S.collection("Field")
    R = {"W": W, "ground": ground(coll)}
    R.update(mound())
    R["snowfall"] = snowfall(coll)
    R["props"] = props(coll)
    cc = S.collection("Callouts")
    R["callouts"] = {
        "2m": callout("Call2m", "2 m", M + Vector((0.2, -0.4, 2.45)), 0.42, (1, 1, 1), cc, face=82.0),
        "2h": callout("Call2h", "2 HRS", M + Vector((-1.2, -3.0, 2.1)), 0.4, (1, 1, 1), cc),
        "30": callout("Call30", "30 cm", M + Vector((1.3, -1.0, 1.75)), 0.2, (1, 1, 1), cc, face=31.0),
        "-20": callout("CallMinus", "-20°C", M + Vector((0.0, -2.6, 2.7)), 0.6, (0.45, 0.75, 1.0), cc),
        "0": callout("CallZero", "0°C", M + Vector((-0.8, 0.1, 1.55)), 0.34, (1.0, 0.62, 0.25), cc, face=-90.0),
    }
    return R
