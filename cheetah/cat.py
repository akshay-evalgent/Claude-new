"""A procedural cheetah for "How A Man Can Train His Body To Run Like A Cheetah" (no CC0 cheetah model
exists, so it is built here from code).

Body: an edge skeleton with per-joint radii turned into a smooth solid by Blender's Skin modifier and a
subdivision surface, then frozen to a plain mesh. Rig: one bone per skeleton edge in a hand-built
armature, with weights from each vertex's distance to the nearest bones. Coat: a shader reading the rest
position (stored as an attribute, so the spots don't swim as the body bends): tawny fur, solid black
spots, a pale belly and throat, black rings on the tail tip, dark tear lines down the face.

Pose: forward kinematics in the cat's own side plane (x forward, z up). pose_cat() takes a dict of
angles (spine flex, each leg's three joints, neck, tail) and keys every bone's matrix directly (each
bone's armature-space pose is computed in Python, so no depsgraph updates are needed). gallop(),
trot(), lie() return those dicts; blend() mixes them.
"""
import math
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S

# ----------------------------------------------------------------------------- skeleton (rest = standing)
# name: (x, z, lateral |y|, radius side, radius vertical, parent)
J = {
    "pelvis": (0.00, 0.70, 0.0, 0.095, 0.115, None),
    "lumbar": (0.30, 0.70, 0.0, 0.072, 0.088, "pelvis"),
    "thorax": (0.60, 0.71, 0.0, 0.095, 0.165, "lumbar"),
    "neck": (0.78, 0.83, 0.0, 0.062, 0.072, "thorax"),
    "head": (0.91, 0.88, 0.0, 0.066, 0.070, "neck"),
    "muzzle": (1.05, 0.84, 0.0, 0.036, 0.036, "head"),
    "tail0": (-0.13, 0.66, 0.0, 0.040, 0.040, "pelvis"),
    "tail1": (-0.38, 0.55, 0.0, 0.034, 0.034, "tail0"),
    "tail2": (-0.62, 0.47, 0.0, 0.030, 0.030, "tail1"),
    "tail3": (-0.82, 0.45, 0.0, 0.027, 0.027, "tail2"),
    "tail4": (-0.95, 0.51, 0.0, 0.022, 0.022, "tail3"),
}
for side, sg in (("L", 1), ("R", -1)):
    J.update({
        f"shoulder{side}": (0.66, 0.58, 0.085, 0.058, 0.07, "thorax"),
        f"elbow{side}": (0.58, 0.40, 0.085, 0.042, 0.042, f"shoulder{side}"),
        f"wrist{side}": (0.64, 0.10, 0.08, 0.026, 0.026, f"elbow{side}"),
        f"fpaw{side}": (0.71, 0.03, 0.08, 0.032, 0.024, f"wrist{side}"),
        f"hip{side}": (0.02, 0.62, 0.085, 0.075, 0.085, "pelvis"),
        f"stifle{side}": (0.16, 0.41, 0.09, 0.055, 0.055, f"hip{side}"),
        f"hock{side}": (-0.04, 0.17, 0.085, 0.03, 0.03, f"stifle{side}"),
        f"hpaw{side}": (0.03, 0.03, 0.085, 0.033, 0.024, f"hock{side}"),
    })


def jpos(name):
    x, z, ly, *_ = J[name]
    return Vector((x, ly if name.endswith("L") else -ly, z))


# bones: (name, head joint, tail joint); a bone's parent is the bone ending at its head joint
BONES = [(c, p, c) for c, (*_, p) in J.items() if p]       # bone named after its tail joint


def _bone_parent(name):
    head = dict((b, h) for b, h, t in BONES)[name]
    for b, h, t in BONES:
        if t == head:
            return b
    return None


# ----------------------------------------------------------------------------- material
def coat_material():
    m, nt, b = S._new_mat("CheetahCoat")
    attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "rest"
    rest = attr.outputs["Vector"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(rest, sep.inputs[0])
    x, y, z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    # spots: voronoi on a noise-warped rest position
    warp = nt.nodes.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 9.0
    nt.links.new(rest, warp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeVectorMath"); wv.operation = "SCALE"; wv.inputs["Scale"].default_value = 0.025
    nt.links.new(warp.outputs["Color"], wv.inputs[0])
    pv = nt.nodes.new("ShaderNodeVectorMath"); pv.operation = "ADD"
    nt.links.new(rest, pv.inputs[0]); nt.links.new(wv.outputs[0], pv.inputs[1])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 24.0
    vor.inputs["Randomness"].default_value = 0.85
    nt.links.new(pv.outputs[0], vor.inputs["Vector"])
    spot = S._math(nt, "LESS_THAN", vor.outputs["Distance"], 0.3)
    # pale underside and black markings (tail rings, tear lines) are per-vertex attributes from build()
    pale = nt.nodes.new("ShaderNodeAttribute"); pale.attribute_name = "pale"; pale = pale.outputs["Fac"]
    mark = nt.nodes.new("ShaderNodeAttribute"); mark.attribute_name = "mark"; mark = mark.outputs["Fac"]
    ring, tear = mark, mark
    n = S._noise(nt, rest, 30.0, 3.0, 0.6)
    tawny = S._ramp(nt, n, [(0.3, (0.6, 0.3, 0.07)), (0.7, (0.76, 0.45, 0.14))])
    col = S._mix(nt, pale, tawny, (0.85, 0.78, 0.64))
    dark = S._math(nt, "MAXIMUM", S._math(nt, "MULTIPLY", spot, S._math(nt, "SUBTRACT", 1.0, S._math(nt, "MULTIPLY", pale, 0.7))),
                   mark)
    col = S._mix(nt, dark, col, (0.03, 0.025, 0.02))
    nt.links.new(col, b.inputs["Base Color"])
    # muscle glow for the "same fibres" beat: fibre streaks along the body, strength keyed on "Glow"
    ga = nt.nodes.new("ShaderNodeAttribute"); ga.attribute_name = "glow"
    gv = nt.nodes.new("ShaderNodeValue"); gv.name = gv.label = "Glow"; gv.outputs[0].default_value = 0.0
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 18.0; wave.inputs["Distortion"].default_value = 3.0
    nt.links.new(rest, wave.inputs["Vector"])
    fib = S._math(nt, "ADD", 0.35, S._math(nt, "MULTIPLY", wave.outputs["Fac"], 0.9))
    nt.links.new(S._math(nt, "MULTIPLY", S._math(nt, "MULTIPLY", ga.outputs["Fac"], gv.outputs[0]), fib), b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (1.0, 0.32, 0.05, 1)
    b.inputs["Roughness"].default_value = 0.75
    b.inputs["Sheen Weight"].default_value = 0.6; b.inputs["Sheen Roughness"].default_value = 0.4
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(S._noise(nt, rest, 220.0, 2.0, 0.7), bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


# ----------------------------------------------------------------------------- build
def build(name="Cheetah", coll=None):
    coll = coll or S.collection(name)
    names = list(J.keys())
    idx = {n: i for i, n in enumerate(names)}
    me = bpy.data.meshes.new(name + "Skel")
    me.from_pydata([tuple(jpos(n)) for n in names], [(idx[p], idx[c]) for c, (*_, p) in J.items() if p], [])
    sk = S.new_obj(name + "Skel", me, coll)
    mod = sk.modifiers.new("skin", "SKIN"); mod.use_smooth_shade = True; mod.branch_smoothing = 0.6
    sub = sk.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
    for i, n in enumerate(names):
        sv = me.skin_vertices[0].data[i]
        sv.radius = (J[n][3], J[n][4])
        sv.use_root = n == "pelvis"
    dg = bpy.context.evaluated_depsgraph_get()
    body_me = bpy.data.meshes.new_from_object(sk.evaluated_get(dg))
    bpy.data.objects.remove(sk); bpy.data.meshes.remove(me)
    body_me.name = name + "Body"
    for p in body_me.polygons:
        p.use_smooth = True
    body = S.new_obj(name + "Body", body_me, coll)
    att = body_me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    for i, v in enumerate(body_me.vertices):
        att.data[i].vector = v.co
    body_me.materials.append(coat_material())
    # armature
    ad = bpy.data.armatures.new(name + "Rig")
    arm = S.new_obj(name + "Rig", ad, coll)
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.selected_objects:
        o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for b, h, t in BONES:
        e = ad.edit_bones.new(b); e.head = jpos(h); e.tail = jpos(t); eb[b] = e
    for b, h, t in BONES:
        par = _bone_parent(b)
        if par:
            eb[b].parent = eb[par]
            eb[b].use_connect = (h == dict((x, tt) for x, hh, tt in BONES)[par])
    root = ad.edit_bones.new("root"); root.head = (0, 0, 0); root.tail = (0, 0.2, 0)
    for b, h, t in BONES:
        if eb[b].parent is None:
            eb[b].parent = root; eb[b].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    # weights: inverse distance to the nearest bone segments
    segs = [(b, jpos(h), jpos(t)) for b, h, t in BONES]
    groups = {b: body.vertex_groups.new(name=b) for b, *_ in segs}
    nearest = {}
    for v in body_me.vertices:
        ds = []
        for b, a, c in segs:
            ab = c - a
            u = max(0.0, min(1.0, (v.co - a).dot(ab) / ab.length_squared))
            ds.append(((v.co - (a + ab * u)).length, b))
        ds.sort()
        nearest[v.index] = ds[0][1]
        near = ds[:3]
        ws = [1.0 / (d ** 4 + 1e-7) for d, _ in near]
        tot = sum(ws)
        for (d, b), w in zip(near, ws):
            if w / tot > 0.02:
                groups[b].add([v.index], w / tot, "REPLACE")
    pale_a = body_me.attributes.new("pale", "FLOAT", "POINT")
    mark_a = body_me.attributes.new("mark", "FLOAT", "POINT")
    glow_a = body_me.attributes.new("glow", "FLOAT", "POINT")         # the big running muscles
    eye, mouth = Vector((0.99, 0.9)), Vector((1.045, 0.83))
    for v in body_me.vertices:
        co, n = v.co, v.normal
        nb = nearest[v.index]
        if nb in ("lumbar", "thorax", "tail0"):
            pl = (-n.z - 0.25) / 0.45
        elif nb in ("neck", "head", "muzzle"):
            pl = (-n.z - 0.05) / 0.4 + (0.6 if co.x > 1.03 and n.z < 0.3 else 0.0)
        elif nb.startswith(("stifle", "elbow", "hip", "shoulder")):
            pl = 0.7 * (-(n.y if co.y > 0 else -n.y) - 0.3) / 0.5
        elif nb.startswith("tail"):
            pl = (-n.z - 0.3) / 0.5 * 0.6
        else:
            pl = 0.0
        pale_a.data[v.index].value = max(0.0, min(1.0, pl))
        mk = 0.0
        if co.x < -0.7:                                           # tail tip: black rings, black tip
            mk = 1.0 if (math.sin(co.x * 42.0) > 0.25 or co.x < -0.93) else 0.0
        if co.x > 0.95 and abs(co.y) > 0.025:                     # tear lines, eye to mouth corner
            q = Vector((co.x, co.z)); d = mouth - eye
            u = max(0.0, min(1.0, (q - eye).dot(d) / d.length_squared))
            if (q - (eye + d * u)).length < 0.011:
                mk = 1.0
        mark_a.data[v.index].value = mk
        glow_a.data[v.index].value = 1.0 if nb.startswith(("hip", "stifle", "hock", "shoulder", "elbow", "lumbar")) else 0.0
    am = body.modifiers.new("rig", "ARMATURE"); am.object = arm
    body.parent = arm
    # eyes, nose, ears on the head bone
    dark = S.flat("CheetahEye", (0.02, 0.015, 0.01), 0.15, coat=0.6)
    nose = S.flat("CheetahNose", (0.05, 0.035, 0.03), 0.45)
    ear = S.flat("CheetahEar", (0.25, 0.16, 0.07), 0.7)
    parts = []
    hd = jpos("head")
    for nm, loc, r, sc, mat in (("EyeL", (0.995, 0.034, 0.895), 0.012, (1, 1, 0.8), dark), ("EyeR", (0.995, -0.034, 0.895), 0.012, (1, 1, 0.8), dark),
                                ("Nose", (1.087, 0.0, 0.853), 0.016, (0.8, 1.2, 0.7), nose),
                                ("EarL", (0.895, 0.048, 0.94), 0.03, (0.35, 0.75, 0.9), ear), ("EarR", (0.895, -0.048, 0.94), 0.03, (0.35, 0.75, 0.9), ear)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=8, location=loc)
        o = bpy.context.active_object; o.name = name + nm; o.scale = sc; o.data.materials.append(mat)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        for p in o.data.polygons:
            p.use_smooth = True
        mw = o.matrix_world.copy()
        o.parent = arm; o.parent_type = "BONE"; o.parent_bone = "muzzle"
        bpy.context.view_layer.update()
        o.matrix_world = mw
        parts.append(o)
    return {"arm": arm, "body": body, "parts": [body] + parts, "glow": body_me.materials[0].node_tree.nodes["Glow"].outputs[0], "rest": {b: (jpos(h), jpos(t)) for b, h, t in BONES}}


# ----------------------------------------------------------------------------- posing
def _ang(a, b):
    d = b - a
    return math.atan2(d.z, d.x), math.hypot(d.x, d.z)


REST = {}


def _rest_angles():
    if not REST:
        for b, h, t in BONES:
            REST[b] = _ang(jpos(h), jpos(t))
    return REST


def joints(P):
    """Forward kinematics: P = {"root": (x, z), "pitch": deg, bone: delta deg, ...} -> joint positions
    in the cat's space. Each bone's angle in the side plane is its rest angle plus its delta plus the
    accumulated deltas of its parents (legs inherit the trunk's rotation at their root)."""
    R = _rest_angles()
    pos = {"pelvis": Vector((0, 0, J["pelvis"][1])) + Vector((P.get("dx", 0.0), 0, P.get("dz", 0.0)))}
    acc = {"pelvis": math.radians(P.get("pitch", 0.0))}

    def place(b):
        h = dict((x, hh) for x, hh, tt in BONES)[b]
        if h not in pos:
            place(dict((tt, x) for x, hh, tt in BONES)[h])
        par_acc = acc[h]
        a0, L = R[b]
        a = a0 + par_acc + math.radians(P.get(b, 0.0))
        base = pos[h]
        y = jpos(b).y
        p = Vector((base.x + L * math.cos(a), y, base.z + L * math.sin(a)))
        pos[b] = p; acc[b] = par_acc + math.radians(P.get(b, 0.0))
    # leg roots hang off the trunk rigidly: rotate their rest offset by the trunk's accumulated angle
    for b, h, t in BONES:
        place(b)
    return pos


def pose_cat(cat, fr, loc, yaw, P, scale=1.0):
    """Key the rig at frame fr: world position of the point under the pelvis, heading yaw (deg, 0 = +X)."""
    arm = cat["arm"]
    pos = joints(P)
    arm.location = loc; arm.rotation_euler = (0, 0, math.radians(yaw)); arm.scale = (scale,) * 3
    arm.keyframe_insert("location", frame=fr); arm.keyframe_insert("rotation_euler", frame=fr)
    arm.keyframe_insert("scale", frame=fr)
    bones = arm.pose.bones
    rest = {b.name: b.bone.matrix_local.copy() for b in bones}
    posed = {"root": rest["root"]}
    for b, h, t in BONES:
        rl = rest[b]
        head = pos[h] if h in pos else pos["pelvis"]
        if h == "pelvis":
            head = pos["pelvis"]
        tail = pos[t]
        d0 = rl.col[1].xyz.normalized(); d1 = (tail - head).normalized()
        q = d0.rotation_difference(d1)
        M = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ rl.to_3x3().to_4x4()
        par = _bone_parent(b) or "root"
        Mp, Rp = posed[par], rest[par]
        basis = (Mp @ Rp.inverted() @ rl).inverted() @ M
        pb = bones[b]
        pb.rotation_mode = "QUATERNION"
        loc_, rot_, sc_ = basis.decompose()
        pb.location = loc_; pb.rotation_quaternion = rot_; pb.scale = (1, 1, 1)
        posed[b] = M
        pb.keyframe_insert("location", frame=fr); pb.keyframe_insert("rotation_quaternion", frame=fr)


def gallop(phase, amp=1.0):
    """Rotary gallop: the spine flexes and extends once per stride, hind legs reach forward while the
    back arches (gathered flight), fore legs reach while it stretches (extended flight)."""
    w = 2 * math.pi * phase
    flex = math.sin(w)
    P = {"pitch": 4 * math.sin(w + 0.6) * amp, "dz": 0.05 * amp * math.sin(2 * w + 0.5) - 0.03 * amp}
    P["lumbar"] = 20 * flex * amp
    P["thorax"] = -13 * flex * amp
    P["neck"] = -P["lumbar"] - P["thorax"] - P["pitch"] + 6 * math.sin(w) * amp     # head held level
    P["head"] = -6 * math.sin(w) * amp
    for side, off in (("L", 0.0), ("R", 0.09)):
        hw = w + 2 * math.pi * off
        sw = math.sin(hw); fold = max(0.0, math.cos(hw))
        P[f"stifle{side}"] = (62 * sw - 8) * amp          # thigh swings forward (+) / back
        P[f"hock{side}"] = (-55 * fold + 10 * sw) * amp    # tucks during the forward swing
        P[f"hpaw{side}"] = (50 * fold) * amp
        fw = w + math.pi + 2 * math.pi * (0.06 + off)
        sw = math.sin(fw); fold = max(0.0, math.cos(fw))
        P[f"elbow{side}"] = (58 * sw) * amp
        P[f"wrist{side}"] = (60 * fold - 10 * sw) * amp
        P[f"fpaw{side}"] = (-60 * fold) * amp
    for i in range(5):
        P[f"tail{i}"] = (10 * math.sin(w - 0.8 - 0.5 * i) + (8 if i == 0 else 0)) * amp
    return P


def trot(phase, amp=0.5):
    """A slow, loping walk: diagonal pairs, small swings, no spine flex."""
    w = 2 * math.pi * phase
    P = {"dz": -0.02 * amp}
    for side, off in (("L", 0.0), ("R", 0.5)):
        sw = math.sin(w + 2 * math.pi * off); fold = max(0.0, math.cos(w + 2 * math.pi * off))
        P[f"stifle{side}"] = 30 * sw * amp
        P[f"hock{side}"] = -40 * fold * amp
        P[f"hpaw{side}"] = 35 * fold * amp
        sw2 = math.sin(w + 2 * math.pi * (off + 0.5)); fold2 = max(0.0, math.cos(w + 2 * math.pi * (off + 0.5)))
        P[f"elbow{side}"] = 30 * sw2 * amp
        P[f"wrist{side}"] = 45 * fold2 * amp
        P[f"fpaw{side}"] = -45 * fold2 * amp
    P["neck"] = -8; P["head"] = -4
    for i in range(5):
        P[f"tail{i}"] = 5 * math.sin(w - 0.5 * i)
    return P


def lie(t=0.0, pant=1.0):
    """Lying like a sphinx: hind legs folded flat beside the body, forearms flat out in front, head up,
    chest heaving (deltas solved from the rest angles so the folded limbs lie along the ground)."""
    P = {"dz": -0.5, "pitch": 8.0}
    for side in ("L", "R"):
        P[f"stifle{side}"] = 48.0
        P[f"hock{side}"] = -106.0
        P[f"hpaw{side}"] = 113.0
        P[f"elbow{side}"] = -44.0
        P[f"wrist{side}"] = 115.0
        P[f"fpaw{side}"] = -34.0
    br = math.sin(t * 2 * math.pi * 2.6) * pant          # panting: the chest and head bob
    P["neck"] = 10; P["head"] = -14 + 3 * br
    P["thorax"] = 2.0 * br; P["lumbar"] = -1.0 * br
    for i, a in enumerate((-5, -2, -19, 12, 16)):
        P[f"tail{i}"] = a
    return P


def blend(A, B, u):
    keys = set(A) | set(B)
    return {k: A.get(k, 0.0) * (1 - u) + B.get(k, 0.0) * u for k in keys}
