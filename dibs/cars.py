"""Cars for the parking-spot short: yours, the stranger's, and the block's parked cars (linked copies of
a few builds of the shared sedan), each with a blanket of blizzard snow fitted to its shape."""
import math, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import car as CAR
import city as C


def build(name, color):
    c = CAR.build_car(name, color, S.collection("Cars"), rain=False)
    for k in ("head", "tail"):
        c["mats"][k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    for o in list(c["root"].children_recursive):
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)
    c["lamps"] = []
    return c


def snow_cap(c, M, depth=0.18, seed=0, step=None):
    """Blizzard snow on the car (in its root's space): a copy of the body's upward-facing surface,
    lifted by up to `depth` where it faces the sky and thinning to nothing at its edges, so it sits on
    the roof, hood and trunk and fades out down the glass and the sides."""
    from mathutils import noise
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in (c["body"], c["cabin"], c["rear"]):
        tmp = bmesh.new(); tmp.from_object(o, dg); tmp.transform(o.matrix_local)
        me = bpy.data.meshes.new("tmp"); tmp.to_mesh(me); tmp.free()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
    bm.normal_update()
    for f_ in bm.faces:
        if f_.normal.z < 0:
            f_.normal_flip()
    up = [f_ for f_ in bm.faces if f_.normal.z > 0.5 and f_.calc_center_median().z > 0.55]
    keep = set(up)
    bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if f_ not in keep], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.004)
    bm.normal_update()
    # thickness: by how much the surface faces up, and how far from the open edge
    boundary = {v for e in bm.edges if e.is_boundary for v in e.verts}
    dist = {v: (0.0 if v in boundary else 1e9) for v in bm.verts}
    frontier = list(boundary)
    while frontier:
        nxt = []
        for v in frontier:
            for e in v.link_edges:
                o = e.other_vert(v)
                d = dist[v] + e.calc_length()
                if d < dist[o]:
                    dist[o] = d; nxt.append(o)
        frontier = nxt
    rnd = random.Random(seed)
    for v in bm.verts:
        nz = max(0.0, v.normal.z)
        k = max(0.0, min(1.0, (nz - 0.55) / 0.35))
        edge = min(1.0, dist[v] / 0.16)
        edge = edge * edge * (3 - 2 * edge)
        t = depth * k * edge * (0.85 + 0.3 * noise.noise(v.co * 3.0 + Vector((seed, 0, 0))))
        v.co += Vector((0, 0, max(0.0, t) + 0.004))
    me = bpy.data.meshes.new(c["root"].name + "SnowCap"); bm.to_mesh(me); bm.free()
    me.materials.append(M["snow"])
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj(c["root"].name + "SnowCap", me, c["coll"])
    o.parent = c["root"]
    sm = o.modifiers.new("soft", "SUBSURF"); sm.levels = 1; sm.render_levels = 1
    d = o.modifiers.new("lumps", "DISPLACE")
    tx = bpy.data.textures.new(o.name + "Lumps", "CLOUDS"); tx.noise_scale = 0.25; tx.noise_depth = 2
    d.texture = tx; d.strength = 0.02; d.direction = "Z"; d.texture_coords = "LOCAL"
    C.add_melt(o, 0.55, scale=2.5)
    return o


def linked_copy(c, name, loc, rot_z):
    """A copy of a built car (and its snow cap) sharing every mesh."""
    src = c["root"]
    m = {}
    root = bpy.data.objects.new(name, None); S.link(root, c["coll"])
    m[src] = root
    for o in src.children_recursive:
        n = o.copy()
        if o.animation_data:
            n.animation_data_clear()
        S.link(n, c["coll"])
        m[o] = n
    for o, n in m.items():
        if o is src:
            continue
        n.parent = m[o.parent]
        n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    for o, n in m.items():
        if any(md.name == "Melt" for md in getattr(n, "modifiers", [])):
            C.SNOW.append((n, 0.55))
    root.location = loc; root.rotation_euler = (0, 0, rot_z)
    return {"root": root, "objs": list(m.values())}


def build_all(M):
    """Your car, the stranger's car and the parked cars."""
    R = {}
    R["you"] = build("YourCar", (0.42, 0.11, 0.025))
    R["you_cap"] = snow_cap(R["you"], M, 0.22, seed=1)
    R["stranger"] = build("StrangerCar", (0.32, 0.33, 0.35))
    srcs = [build("ParkedA", (0.62, 0.62, 0.6)), build("ParkedB", (0.025, 0.05, 0.13)), build("ParkedC", (0.16, 0.025, 0.03))]
    for i, s_ in enumerate(srcs):
        snow_cap(s_, M, 0.2 + 0.03 * i, seed=10 + i)
        s_["root"].location = (0, 0, -50)
        for o in s_["root"].children_recursive:
            o.hide_render = True
    R["parked"] = []
    rnd = random.Random(4)
    k = 0
    for sg, xs in ((1, C.PARKED_N), (-1, C.PARKED_S)):
        for x in xs:
            src = srcs[k % 3]; k += 1
            cp = linked_copy(src, f"Parked{sg}_{int(x)}", (x + rnd.uniform(-0.3, 0.3), sg * (C.LANE_Y + rnd.uniform(-0.08, 0.05)), 0.0),
                             (math.pi if sg > 0 else 0.0) + math.radians(rnd.uniform(-1.5, 1.5)))
            R["parked"].append(cp)
    R["srcs"] = srcs
    return R
