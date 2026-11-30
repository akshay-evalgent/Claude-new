"""Winter gear for the MakeHuman characters: a knit beanie fitted to the head (and hair) by ray casting,
and a chunky scarf round the neck. Both are rigid and parented to a bone, like the apple short's
glasses."""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

import sets as S


def knit(name, col, rib_axis="Z"):
    """Knitted wool: colour with fine ribs (bump) and a soft sheen."""
    m, nt, b = S._new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Sheen Weight"].default_value = 0.6
    b.inputs["Sheen Tint"].default_value = (*col, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ang = S._math(nt, "ARCTAN2", sep.outputs[0], sep.outputs[1])
    rib = S._math(nt, "SINE", S._math(nt, "MULTIPLY", ang, 60.0))
    stitch = S._noise(nt, tc.outputs["Object"], 220.0, 2.0, 0.6)
    h = S._math(nt, "ADD", S._math(nt, "MULTIPLY", rib, 0.6), S._math(nt, "MULTIPLY", stitch, 0.4))
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(h, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def bake(o):
    """Apply o's modifiers into a plain mesh (rigid gear needs no live modifiers while it rides a bone)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear()
    old = o.data
    o.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def _parent_keep(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def _bvh(objs):
    bm = bmesh.new()
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


def beanie(ch, col, name=None, gap=0.02, cuff=0.045, n_az=48, n_rows=16):
    """A beanie: a shell fitted over the skull and hair from the crown down to a line just above the
    brows (lower at the back), with a folded cuff."""
    name = name or ch["arm"].name + "_beanie"
    bpy.context.view_layer.update()
    eyes = ch["eyes"]
    pts = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
    ec = sum(pts, Vector()) / len(pts)
    front = min(p.y for p in pts)
    centre = Vector((ec.x, ec.y + 0.085, ec.z + 0.03))
    bvh = _bvh([ch["body"]])

    def surf(d):
        hit = bvh.ray_cast(centre + d * 0.3, -d, 0.3)
        if hit[0] is None:
            return centre + d * 0.1
        return hit[0]

    def cut_z(a):
        fy = -math.cos(a)                   # +1 at the front (-Y), -1 at the back
        return ec.z + 0.008 + 0.022 * fy - 0.012 * (1 - abs(fy))

    def dir_(a, e):
        return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))

    rings = []
    for i in range(n_az):
        a = 2 * math.pi * i / n_az
        lo, hi = math.radians(-40), math.radians(70)
        for _ in range(24):
            mid = (lo + hi) / 2
            if surf(dir_(a, mid)).z < cut_z(a):
                lo = mid
            else:
                hi = mid
        e_rim = hi
        col_ = []
        for r in range(n_rows + 1):
            t = r / n_rows
            e = e_rim + (math.radians(89) - e_rim) * (t ** 0.85)
            d = dir_(a, e)
            p = surf(d)
            off = gap + (0.008 if r <= 3 else (0.003 if r == 4 else 0.0)) + 0.012 * max(0.0, (t - 0.6) / 0.4) ** 2
            col_.append(p + d * off)
        rings.append(col_)
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in col_] for col_ in rings]
    top = bm.verts.new(centre + Vector((0, 0, max(p.z for col_ in rings for p in col_) - centre.z + 0.002)))
    for i in range(n_az):
        j = (i + 1) % n_az
        for r in range(n_rows):
            bm.faces.new((vs[i][r], vs[j][r], vs[j][r + 1], vs[i][r + 1]))
        bm.faces.new((vs[i][n_rows], vs[j][n_rows], top))
    crown = top.co.copy()
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=-centre)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    mat = knit(name + "_knit", col)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj(name, me); o.location = centre
    so = o.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.006; so.offset = 1.0
    sm = o.modifiers.new("soft", "SUBSURF"); sm.levels = 1; sm.render_levels = 1
    # the pompom
    pb = bmesh.new()
    bmesh.ops.create_icosphere(pb, subdivisions=3, radius=0.036)
    pme = bpy.data.meshes.new(name + "_pom"); pb.to_mesh(pme); pb.free(); pme.materials.append(mat)
    for p in pme.polygons:
        p.use_smooth = True
    pom = S.new_obj(name + "_pom", pme); pom.parent = o; pom.location = crown - centre + Vector((0, 0.004, 0.022))
    d = pom.modifiers.new("fluff", "DISPLACE")
    tx = bpy.data.textures.new(name + "_fluff", "CLOUDS"); tx.noise_scale = 0.008; tx.noise_depth = 1
    d.texture = tx; d.strength = 0.012
    bake(pom)
    bake(o)
    _parent_keep(o, ch["arm"], "mixamorig:Head")
    ch["parts"] += [o, pom]
    ch["beanie"] = o
    return o


def scarf(ch, col, name=None):
    """A chunky scarf: a fat ring round the base of the neck and one end hanging down the chest."""
    name = name or ch["arm"].name + "_scarf"
    arm = ch["arm"]
    bpy.context.view_layer.update()
    nb = arm.pose.bones["mixamorig:Neck"]
    base = arm.matrix_world @ nb.head
    bm = bmesh.new()

    def tube(path, r, n=10, flat=1.0):
        rings = []
        for i, p in enumerate(path):
            q = path[min(i + 1, len(path) - 1)]; o_ = path[max(i - 1, 0)]
            t = (q - o_).normalized()
            u = t.cross(Vector((0, 0, 1)))
            if u.length < 1e-4:
                u = t.cross(Vector((0, 1, 0)))
            u.normalize(); v = t.cross(u).normalized()
            rings.append([bm.verts.new(p + u * math.cos(2 * math.pi * k / n) * r + v * math.sin(2 * math.pi * k / n) * r * flat)
                          for k in range(n)])
        for a, b in zip(rings, rings[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        for rr in (rings[0], rings[-1]):
            bm.faces.new(rr)
    ring = []
    for i in range(41):
        a = 2 * math.pi * i / 40
        ring.append(base + Vector((0.085 * math.sin(a), -0.012 + 0.078 * -math.cos(a), 0.012 - 0.018 * math.cos(a))))
    tube(ring, 0.032)
    tail = [base + Vector((0.035, -0.085, 0.0)), base + Vector((0.05, -0.115, -0.08)), base + Vector((0.055, -0.125, -0.2)),
            base + Vector((0.052, -0.13, -0.32))]
    tube(tail, 0.05, flat=0.25)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(knit(name + "_knit", col))
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj(name, me)
    _parent_keep(o, arm, "mixamorig:Spine2")
    ch["parts"].append(o)
    ch["scarf"] = o
    return o
