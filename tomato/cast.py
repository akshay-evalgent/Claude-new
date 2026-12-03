"""You, built twice from the same body: by day (t-shirt, cargo pants, boots) and by night (striped
pyjamas with a chest pocket, slippers caked in mud). Plus the hand props: a coffee mug, a hammer, a
spade, a step ladder and a laptop."""
import math, os
import bmesh
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

import sets as S
import human
import yard as Y
import defend as DF
import plants as PL

human.EXPRESSIONS.update({
    "sleep": {"eye-left-closure": 1.0, "eye-right-closure": 1.0, "mouth-open": 0.14, "eyebrows-left-inner-up": 0.15,
              "eyebrows-right-inner-up": 0.15},
    "chew": {"mouth-open": 0.32, "mouth-pursing": 0.25, "nose-left-elevation": 0.2, "nose-right-elevation": 0.2},
    "baffled": {"eyebrows-left-up": 0.95, "eyebrows-right-down": 0.55, "eye-right-slit": 0.3, "mouth-depression": 0.35,
                "mouth-compression": 0.4},
    "glare": {"eyebrows-left-down": 1.0, "eyebrows-right-down": 1.0, "eye-left-slit": 0.55, "eye-right-slit": 0.55,
              "mouth-compression": 0.55, "nose-left-elevation": 0.25, "nose-right-elevation": 0.25},
    "drowsy": {"eye-left-slit": 0.6, "eye-right-slit": 0.6, "eyebrows-left-inner-up": 0.3, "eyebrows-right-inner-up": 0.3},
})

SYSC = "makehuman_system_assets/clothes/"
OUT_DAY = [("shoes01/clothes/culturalibre_male_boots", "culturalibre_male_boots", (0.2, 0.13, 0.08), 0.0),
           ("pants01/clothes/cortu_cargo_pants", "cortu_cargo_pants", (0.3, 0.28, 0.2), 0.004),
           ("shirts01/clothes/elvs_crude_t-shirt_male", "elvs_crude_t-shirt_male", (0.62, 0.36, 0.06), 0.008)]
OUT_NIGHT = [("shoes01/clothes/toigo_mj_cloth_shoes", "toigo_mj_cloth_shoes", (0.3, 0.08, 0.07), 0.0),
             (SYSC + "male_casualsuit01", "male_casualsuit01", (1.0, 1.0, 1.0), 0.004)]
BODY = dict(skin="young_asian_male", hair="short04", hair_tint=(0.05, 0.04, 0.035), brows="eyebrow003", eyes="brown",
            macro={"universal-male-young-averagemuscle-averageweight": 0.8, "universal-male-old-averagemuscle-averageweight": 0.2,
                   "asian-male-young": 0.8, "asian-male-old": 0.2})


# ============================================================================= pyjamas
def stripe_pyjamas(ch):
    """Recolour the suit (shirt and trousers) with pale blue pyjama stripes: navy bands and a white
    pinstripe, in rest-pose (Generated) coordinates so they ride the cloth."""
    suit = next(o for o in ch["clothes"] if "casualsuit" in o.name)
    m = suit.data.materials[0]
    nt = m.node_tree
    tint = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeMix" and n.blend_type == "MULTIPLY" and not n.inputs[7].is_linked
                and tuple(n.inputs[7].default_value)[:3] == (1.0, 1.0, 1.0))
    xs = [v.co.x for v in suit.data.vertices]
    width = max(xs) - min(xs)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ph = S._math(nt, "FRACT", S._math(nt, "MULTIPLY", sep.outputs[0], width / 0.03))
    navy = S._math(nt, "LESS_THAN", ph, 0.27)
    pin = S._math(nt, "MULTIPLY", S._math(nt, "GREATER_THAN", ph, 0.58), S._math(nt, "LESS_THAN", ph, 0.63))
    col = S._mix(nt, navy, (0.36, 0.5, 0.78), (0.035, 0.06, 0.2))
    col = S._mix(nt, pin, col, (0.8, 0.84, 0.9))
    nt.links.new(col, tint.inputs[7])
    return suit


def muddy(ch, level=0.075):
    """Cake the slippers in mud up to `level` (the clothes' wetness band, made browner)."""
    for o in ch["clothes"]:
        if "shoes" in o.name:
            nt = o.data.materials[0].node_tree
            nt.nodes["WetLevel"].outputs[0].default_value = level
            for n in nt.nodes:
                if n.bl_idname == "ShaderNodeMix" and n.data_type == "RGBA":
                    if n.blend_type == "MULTIPLY" and tuple(n.inputs[7].default_value)[:3] == (0.36, 0.31, 0.26):
                        n.inputs[7].default_value = (0.2, 0.13, 0.07, 1)
                    elif n.blend_type == "MIX" and tuple(n.inputs[7].default_value)[:3] == (0.42, 0.34, 0.24):
                        n.inputs[7].default_value = (0.09, 0.06, 0.035, 1)


def _parent_keep(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def pocket(ch, suit, w=0.12, h=0.135):
    """A patch pocket on the left chest of the pyjama top, found by ray casting the rest-pose shirt.
    Returns (pocket object, the pocket's mouth centre (world, rest pose), outward normal)."""
    bpy.context.view_layer.update()
    me = suit.data
    bvh = BVHTree.FromPolygons([suit.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
    neck = ch["arm"].matrix_world @ ch["arm"].data.bones["mixamorig:Neck"].head_local
    cx, cz = 0.095, neck.z - 0.2
    pts = []
    nrm = Vector((0, -1, 0))
    for (u, v) in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5), (0, 0)):
        o_ = Vector((cx + u * w, -1.0, cz + v * h))
        loc, n_, _, _ = bvh.ray_cast(o_, Vector((0, 1, 0)), 3.0)
        pts.append(loc)
        if (u, v) == (0, 0):
            nrm = n_ if n_.y < 0 else -n_
    off = nrm * 0.004
    bm = bmesh.new()
    q = [bm.verts.new(p + off) for p in pts[:4]]
    qb = [bm.verts.new(p + off * 0.2) for p in pts[:4]]
    bm.faces.new(q)
    for i in (3, 0, 1):                     # sides and bottom closed; the top (q[2], q[3]) left open
        bm.faces.new((qb[i], qb[(i + 1) % 4], q[(i + 1) % 4], q[i]))
    me2 = bpy.data.meshes.new("Pocket"); bm.to_mesh(me2); bm.free()
    me2.materials.append(suit.data.materials[0])
    po = S.new_obj(ch["arm"].name.replace("_rig", "") + "_pocket", me2)
    for p in po.data.polygons:
        p.use_smooth = True
    _parent_keep(po, ch["arm"], "mixamorig:Spine2")
    mouth = (pts[2] + pts[3]) / 2 + off
    ch["parts"].append(po)
    return po, mouth, nrm


# ============================================================================= characters
def build():
    day = human.build_human(exact_hide=True, name="YouDay", outfit=OUT_DAY, **BODY)
    night = human.build_human(exact_hide=True, name="YouNight", outfit=OUT_NIGHT, **BODY)
    suit = stripe_pyjamas(night)
    muddy(night)
    po, mouth, nrm = pocket(night, suit)
    night["pocket"], night["pocket_mouth"], night["pocket_n"] = po, mouth, nrm
    coll = S.collection("Cast")
    for ch in (day, night):
        for o in ch["parts"] + [ch["arm"]]:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    return day, night


# ============================================================================= props
def ceramic(name, col):
    m, nt, b = S._new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["Coat Weight"].default_value = 0.6
    return m


def mug(coll, name="Mug", col=(0.6, 0.08, 0.05)):
    """A coffee mug: origin at the handle grip, the cup towards +X; coffee inside."""
    bm = bmesh.new()
    r, h, t = 0.042, 0.095, 0.005
    prof = [(0.0, 0.0), (r - 0.006, 0.0), (r, 0.006), (r, h), (r - t, h), (r - t, t + 0.004), (0.0, t + 0.004)]
    n = 28
    rings = [[bm.verts.new((x * math.cos(2 * math.pi * k / n), x * math.sin(2 * math.pi * k / n), z)) for k in range(n)] for x, z in prof]
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(n):
            f = bm.faces.new((a_[k], a_[(k + 1) % n], b_[(k + 1) % n], b_[k])); f.smooth = True
    # handle: a tube loop on -X
    pts = [Vector((-r - 0.032 * math.sin(math.pi * u), 0, 0.022 + 0.055 * u)) for u in [i / 10 for i in range(11)]]
    pts = [Vector((-r + 0.004, 0, 0.02))] + pts + [Vector((-r + 0.004, 0, 0.08))]
    PL._tube(bm, pts, [0.008] * len(pts), 10, 0)
    cup = DF.mesh_obj(name, bm, [ceramic(name + "Glaze", col)], coll)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=r - t)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h - 0.018))
    cof = DF.mesh_obj(name + "Coffee", bm, [S.flat("Coffee", (0.03, 0.012, 0.005), 0.05, coat=1.0)], coll)
    cof.parent = cup
    root = bpy.data.objects.new(name + "Grip", None); S.link(root, coll)
    cup.parent = root; cup.location = (r + 0.03, 0, -0.05)
    return root, [cup, cof]


def laptop(coll, screen_img=None, open_deg=108):
    """A thin aluminium laptop, hinge along X at the origin's back edge, base towards -Y.
    The screen shows screen_img (if given). Returns (root, parts)."""
    W, D, T = 0.31, 0.215, 0.012
    alu = S.flat("Aluminium", (0.42, 0.43, 0.45), 0.32, 1.0)
    keys = S.flat("Keys", (0.02, 0.02, 0.022), 0.5)
    root = bpy.data.objects.new("Laptop", None); S.link(root, coll)
    bm = bmesh.new()
    DF.add_box(bm, (-W / 2, -D, 0), (W / 2, 0, T), 0, 0.003)
    DF.add_box(bm, (-W / 2 + 0.02, -D + 0.085, T - 0.0005), (W / 2 - 0.02, -0.02, T + 0.0008), 1)
    DF.add_box(bm, (-0.05, -D + 0.012, T - 0.0005), (0.05, -D + 0.075, T + 0.0006), 0)
    base = DF.mesh_obj("LaptopBase", bm, [alu, keys], coll); base.parent = root
    lid = bpy.data.objects.new("LaptopLid", None); S.link(lid, coll); lid.parent = root
    lid.location = (0, 0, T)
    lid.rotation_euler = (math.radians(90 - open_deg), 0, 0)
    bm = bmesh.new()
    DF.add_box(bm, (-W / 2, -0.006, 0), (W / 2, 0.0, D - 0.005), 0, 0.003)
    lm = DF.mesh_obj("LaptopLidShell", bm, [alu], coll); lm.parent = lid
    # screen
    sm, nt, b = S._new_mat("LaptopScreen")
    b.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1)
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Coat Weight"].default_value = 1.0
    if screen_img and os.path.exists(screen_img):
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(screen_img, check_existing=True)
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    else:
        b.inputs["Emission Color"].default_value = (0.2, 0.25, 0.22, 1)
    b.inputs["Emission Strength"].default_value = 1.6
    me = bpy.data.meshes.new("LaptopDisplay")
    sw, sh = W - 0.03, (W - 0.03) * 9 / 16
    z0 = 0.012
    me.from_pydata([(-sw / 2, -0.0065, z0), (sw / 2, -0.0065, z0), (sw / 2, -0.0065, z0 + sh), (-sw / 2, -0.0065, z0 + sh)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.materials.append(sm)
    disp = S.new_obj("LaptopDisplay", me, coll); disp.parent = lid
    return root, [base, lm, disp]


TOOL_GRIP = {"rusted_spade_01": ((math.pi, 0, 0), (0, 0, 0.53)),       # handle at the grip, blade along +Z
             "cross_pein_hammer": ((0, 0, 0), (0, 0, 0.09))}            # head along +Z


def tool(name, coll):
    """A model hung from an empty at its grip: returns (grip empty, meshes); the business end is
    along the grip's +Z."""
    r = Y.model(name, coll, (0, 0, 0), 0.0, 1.0)
    g = bpy.data.objects.new(name + "Grip", None); S.link(g, coll)
    r.parent = g
    rot, loc = TOOL_GRIP.get(name, ((0, 0, 0), (0, 0, 0)))
    r.rotation_euler = rot; r.location = loc
    return g, Y.meshes(r)


def half_eaten(fd, coll, name):
    """The tomato from your pocket: bitten twice (both sides)."""
    col = PL.RIPE[fd["ripe"]]
    key = "%s_%d" % (fd["ripe"], int(fd["r"] * 1000))
    me1 = PL.bitten_mesh(key, fd["r"], col, 7, depth=0.95, side=(1, 0, 0.1))
    o = S.new_obj(name, me1, coll)
    return o
