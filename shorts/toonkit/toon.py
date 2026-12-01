# Toon character kit for Blender (Timeless Momentz-like look): egg head with a drawn 2D face,
# clothed body, noodle arms/legs on hooks, mitten hands, shoes and hats.
# Every character is driven by a few objects you keyframe:
#   ch.root (whole character), ch.body (lean/squash), ch.head (tilt), ch.hand[L/R], ch.foot[L/R]
# and the face via set_face(ch, frame, expr, closed, mouth).
import bpy, math, os, sys, json, subprocess
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
EXPR = ["neutral", "happy", "smug", "worried", "shocked", "angry", "sad", "sleepy"]
NROWS, NCOLS = len(EXPR) * 2, 3

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.6, metal=0.0, spec=0.3, emit=None, emit_str=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1) if len(color) == 3 else color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = emit_str
    return m

def srgb(*c):  # 0-255 sRGB -> linear
    f = lambda v: (v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return tuple(f(v) for v in c)

def fabric_mat(name, base, stripe=None, plaid=False, scale=18.0):
    """Cloth: base colour, optional plaid (two-direction stripes) and fine weave bump."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85; b.inputs["Specular IOR Level"].default_value = 0.15
    b.inputs["Sheen Weight"].default_value = 0.4
    tc = N.new("ShaderNodeTexCoord")
    if plaid and stripe:
        sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
        def wave(axis):
            w = N.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = scale
            w.bands_direction = axis; w.wave_profile = "SAW"; L.new(tc.outputs["Object"], w.inputs[0])
            r = N.new("ShaderNodeMath"); r.operation = "GREATER_THAN"; r.inputs[1].default_value = 0.72
            L.new(w.outputs["Fac"], r.inputs[0]); return r
        a, c = wave("X"), wave("Z")
        mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; L.new(a.outputs[0], mx.inputs[0]); L.new(c.outputs[0], mx.inputs[1])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*base, 1); mix.inputs["B"].default_value = (*stripe, 1)
        L.new(mx.outputs[0], mix.inputs["Factor"]); L.new(mix.outputs["Result"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*base, 1)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 400; L.new(tc.outputs["Object"], nz.inputs[0])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08
    L.new(nz.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

def face_mat(name, skin, atlas_path, face_w=0.62, face_h=0.62, z0=0.0):
    """Skin + face atlas planar-projected from the front (-Y) of the head.
    The 'Mapping' node location (x=col, y=row) picks the atlas cell; keyframe it with CONSTANT interpolation."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.55; b.inputs["Specular IOR Level"].default_value = 0.25
    b.inputs["Subsurface Weight"].default_value = 0.08; b.inputs["Subsurface Radius"].default_value = (0.3, 0.12, 0.08)
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    # u = x/face_w + .5 ; v = (z - z0)/face_h + .5
    def lin(inp, scale, off):
        a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = scale; a.inputs[2].default_value = off
        L.new(inp, a.inputs[0]); return a.outputs[0]
    u = lin(sep.outputs["X"], 1 / face_w, 0.5); v = lin(sep.outputs["Z"], 1 / face_h, 0.5 - z0 / face_h)
    # mask: inside [0,1]^2 and on the front (y<0)
    def between(x):
        g = N.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = 0.0; L.new(x, g.inputs[0])
        l = N.new("ShaderNodeMath"); l.operation = "LESS_THAN"; l.inputs[1].default_value = 1.0; L.new(x, l.inputs[0])
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L.new(g.outputs[0], mm.inputs[0]); L.new(l.outputs[0], mm.inputs[1]); return mm.outputs[0]
    front = N.new("ShaderNodeMath"); front.operation = "LESS_THAN"; front.inputs[1].default_value = 0.0; L.new(sep.outputs["Y"], front.inputs[0])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(between(u), m1.inputs[0]); L.new(between(v), m1.inputs[1])
    mask = N.new("ShaderNodeMath"); mask.operation = "MULTIPLY"; L.new(m1.outputs[0], mask.inputs[0]); L.new(front.outputs[0], mask.inputs[1])
    # atlas uv = ((u + col)/NCOLS, (v + (NROWS-1-row))/NROWS) ; the cell offset comes from a Mapping node we keyframe
    cmb = N.new("ShaderNodeCombineXYZ"); L.new(u, cmb.inputs[0]); L.new(v, cmb.inputs[1])
    mp = N.new("ShaderNodeMapping"); mp.name = "FACE"; mp.vector_type = "POINT"
    L.new(cmb.outputs[0], mp.inputs["Vector"])
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = (1 / NCOLS, 1 / NROWS, 1)
    L.new(mp.outputs[0], sc.inputs[0])
    img = N.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(atlas_path); img.extension = "CLIP"; img.interpolation = "Cubic"
    L.new(sc.outputs[0], img.inputs[0])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; L.new(img.outputs["Alpha"], a.inputs[0]); L.new(mask.outputs[0], a.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["A"].default_value = (*skin, 1)
    L.new(a.outputs[0], mix.inputs["Factor"]); L.new(img.outputs["Color"], mix.inputs["B"]); L.new(mix.outputs["Result"], b.inputs["Base Color"])
    # ink lines are a bit glossier/darker: lower subsurface where the face is drawn
    return m

# ---------------------------------------------------------------- geometry helpers
def link(ob, coll=None):
    (coll or bpy.context.collection).objects.link(ob); return ob

def add(fn, name, mat_=None, parent=None, smooth=True, **kw):
    fn(**kw); ob = bpy.context.object; ob.name = name
    if mat_: ob.data.materials.append(mat_)
    if smooth and ob.type == "MESH": bpy.ops.object.shade_smooth()
    if parent: ob.parent = parent
    return ob

def empty(name, loc=(0, 0, 0), parent=None, size=0.05):
    e = bpy.data.objects.new(name, None); e.empty_display_size = size; e.location = loc
    link(e); e.parent = parent; return e

def subsurf(ob, lv=2):
    md = ob.modifiers.new("ss", "SUBSURF"); md.levels = lv; md.render_levels = lv; return ob

def bevel(ob, w=0.02, seg=3):
    md = ob.modifiers.new("bv", "BEVEL"); md.width = w; md.segments = seg; md.limit_method = "ANGLE"; return ob

def noodle(name, p0, p1, p2, radius, mat_, hooks):
    """3-point NURBS curve tube hooked to three empties (start, middle, end)."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = 4; cu.use_fill_caps = True; cu.resolution_u = 12
    sp = cu.splines.new("NURBS"); sp.points.add(2); sp.order_u = 3; sp.use_endpoint_u = True
    for i, p in enumerate((p0, p1, p2)): sp.points[i].co = (*p, 1)
    ob = bpy.data.objects.new(name, cu); link(ob); ob.data.materials.append(mat_)
    for i, h in enumerate(hooks):
        md = ob.modifiers.new(f"hook{i}", "HOOK"); md.object = h
        md.vertex_indices_set([i]); md.center = h.matrix_world.translation
        md.matrix_inverse = h.matrix_world.inverted()
    return ob

# ---------------------------------------------------------------- character
class Char: pass

def make_character(name, spec, atlas_dir):
    """spec keys: skin, face{mustache,brow,blush}, shirt, pants, shoes, plaid, coat, hat, tie, height, girth, glasses"""
    bpy.context.view_layer.update()
    ch = Char(); ch.name = name; ch.spec = spec
    ch.coll = bpy.data.collections.new(f"CH_{name}"); bpy.context.scene.collection.children.link(ch.coll)
    prev = bpy.context.view_layer.active_layer_collection
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[ch.coll.name]
    H = spec.get("height", 1.0); G = spec.get("girth", 1.0)
    skin = srgb(*spec.get("skin", (246, 236, 226)))
    # face atlas
    atlas = os.path.join(atlas_dir, f"face_{name}.png")
    face_tr = dict(spec.get("face", {})); face_tr["skin"] = spec.get("skin", (246, 236, 226))
    subprocess.run(["python3", os.path.join(HERE, "faces.py"), atlas, json.dumps(face_tr)], check=True)
    ch.root = empty(f"{name}_root", size=0.3)
    # body pivot at the hips, so leaning/squash happen from the hips
    hip_z = 0.62 * H
    ch.body = empty(f"{name}_body", (0, 0, hip_z), ch.root)
    shirt = fabric_mat(f"{name}_shirt", srgb(*spec["shirt"]), srgb(*spec["plaid"]) if spec.get("plaid") else None, plaid=bool(spec.get("plaid")), scale=6.0)
    pants = fabric_mat(f"{name}_pants", srgb(*spec.get("pants", (40, 45, 70))))
    # torso: rounded tapered cylinder (sack shape)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.2 * G, depth=0.56 * H, location=(0, 0, hip_z + 0.22 * H))
    t = bpy.context.object; t.name = f"{name}_torso"; t.data.materials.append(shirt)
    for v in t.data.vertices:
        if v.co.z > 0: v.co.x *= 0.82; v.co.y *= 0.82
    bevel(t, 0.06, 4); subsurf(t, 2); bpy.ops.object.shade_smooth()
    t.parent = ch.body; t.matrix_parent_inverse = ch.body.matrix_world.inverted()
    # pants band at the bottom of the torso
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.205 * G, depth=0.14 * H, location=(0, 0, hip_z - 0.0))
    pb = bpy.context.object; pb.name = f"{name}_pantsband"; pb.data.materials.append(pants); bevel(pb, 0.04, 3); subsurf(pb, 1); bpy.ops.object.shade_smooth()
    pb.parent = ch.body; pb.matrix_parent_inverse = ch.body.matrix_world.inverted()
    # coat (open jacket): a slightly bigger shell, front cut away by a boolean wedge
    if spec.get("coat"):
        coat = fabric_mat(f"{name}_coat", srgb(*spec["coat"]))
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.215 * G, depth=0.5 * H, location=(0, 0, hip_z + 0.2 * H))
        c = bpy.context.object; c.name = f"{name}_coat"; c.data.materials.append(coat)
        for v in c.data.vertices:
            if v.co.z > 0: v.co.x *= 0.84; v.co.y *= 0.84
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.25 * G, hip_z + 0.22 * H))
        cut = bpy.context.object; cut.scale = (0.11 * G, 0.15, 0.6 * H); cut.rotation_euler = (0, 0, 0)
        md = c.modifiers.new("cut", "BOOLEAN"); md.object = cut; md.solver = "EXACT"
        bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier="cut"); bpy.data.objects.remove(cut)
        sol = c.modifiers.new("th", "SOLIDIFY"); sol.thickness = 0.015
        bevel(c, 0.01, 2); bpy.ops.object.shade_smooth()
        c.parent = ch.body; c.matrix_parent_inverse = ch.body.matrix_world.inverted()
    # collar
    bpy.ops.mesh.primitive_torus_add(major_radius=0.13 * G, minor_radius=0.03, location=(0, 0, hip_z + 0.5 * H))
    col = bpy.context.object; col.name = f"{name}_collar"; col.data.materials.append(mat(f"{name}_collarm", srgb(*spec.get("collar", (240, 240, 235))), 0.7))
    bpy.ops.object.shade_smooth(); col.parent = ch.body; col.matrix_parent_inverse = ch.body.matrix_world.inverted()
    # buttons
    for i in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=(0, -0.205 * G + 0.012 * i, hip_z + 0.12 * H + 0.12 * H * i))
        bt = bpy.context.object; bt.scale.y = 0.5; bt.data.materials.append(mat("button", srgb(40, 30, 25), 0.3)); bpy.ops.object.shade_smooth()
        bt.parent = ch.body; bt.matrix_parent_inverse = ch.body.matrix_world.inverted()
    if spec.get("tie"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.2 * G, hip_z + 0.36 * H))
        tie = bpy.context.object; tie.scale = (0.05, 0.02, 0.22 * H); tie.data.materials.append(mat(f"{name}_tie", srgb(*spec["tie"]), 0.4))
        for v in tie.data.vertices:
            if v.co.z < 0: v.co.x *= 1.6
        bevel(tie, 0.01, 2); tie.parent = ch.body; tie.matrix_parent_inverse = ch.body.matrix_world.inverted()
    # head: egg
    ch.head = empty(f"{name}_head", (0, 0, hip_z + 0.55 * H), ch.body)
    ch.head.matrix_parent_inverse = ch.body.matrix_world.inverted()
    bpy.context.view_layer.update()
    hr = 0.27 * spec.get("headsize", 1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=hr, location=(0, 0, 0))
    hd = bpy.context.object; hd.name = f"{name}_headmesh"; hd.scale = (1.0, 0.92, 1.18)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # egg: slightly wider at the bottom
    for v in hd.data.vertices:
        f = 1.0 + 0.06 * (-v.co.z / (hr * 1.18))
        v.co.x *= f; v.co.y *= f
    hd.data.materials.append(face_mat(f"{name}_face", skin, atlas, face_w=hr * 2.8, face_h=hr * 2.8, z0=-hr * 0.2))
    bpy.ops.object.shade_smooth(); hd.parent = ch.head; hd.location = (0, 0, hr * 1.05)
    ch.headmesh = hd; ch.facemap = hd.data.materials[0].node_tree.nodes["FACE"]
    # ears
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(s * hr * 0.98, 0.0, hr * 1.0))
        e = bpy.context.object; e.scale = (0.5, 0.8, 1.0); e.data.materials.append(mat(f"{name}_skin", skin, 0.6)); bpy.ops.object.shade_smooth(); e.parent = ch.head
    # hats
    hat = spec.get("hat")
    top = hr * 1.05 + hr * 1.18 * 0.82
    if hat:
        kind, colr = hat[0], srgb(*hat[1]); hm = fabric_mat(f"{name}_hatm", colr)
        if kind == "beanie":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=hr * 1.04, location=(0, 0, hr * 1.78))
            b = bpy.context.object; b.scale = (1, 0.95, 0.85); b.data.materials.append(hm)
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
            for v in b.data.vertices: v.select = v.co.z < -0.05
            bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="VERT"); bpy.ops.object.mode_set(mode="OBJECT")
            b.modifiers.new("th", "SOLIDIFY").thickness = 0.03; bpy.ops.object.shade_smooth(); b.parent = ch.head
            bpy.ops.mesh.primitive_torus_add(major_radius=hr * 0.93, minor_radius=0.045, location=(0, 0, hr * 1.78))
            r = bpy.context.object; r.scale = (1, 0.93, 1); r.data.materials.append(hm); bpy.ops.object.shade_smooth(); r.parent = ch.head
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0, 0, hr * 2.68))
            p = bpy.context.object; p.data.materials.append(hm); bpy.ops.object.shade_smooth(); p.parent = ch.head
        elif kind in ("captain", "cap"):
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=hr * 1.02, depth=hr * 0.55, location=(0, 0, hr * 2.07))
            c = bpy.context.object; c.data.materials.append(hm); bevel(c, 0.03, 3); bpy.ops.object.shade_smooth(); c.parent = ch.head
            if kind == "captain":
                bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=hr * 1.12, depth=0.06, location=(0, 0, hr * 2.37))
                t2 = bpy.context.object; t2.data.materials.append(mat("whitecap", srgb(245, 245, 240), 0.5)); bevel(t2, 0.02, 2); bpy.ops.object.shade_smooth(); t2.parent = ch.head
                bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=hr * 1.03, depth=0.07, location=(0, 0, hr * 1.87))
                band = bpy.context.object; band.data.materials.append(mat("goldband", srgb(220, 170, 50), 0.3, 0.8)); band.parent = ch.head
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=hr * 0.75, depth=0.025, location=(0, -hr * 0.75, hr * 1.84))
            v = bpy.context.object; v.scale = (1, 0.6, 1); v.rotation_euler = (math.radians(-12), 0, 0)
            v.data.materials.append(mat("visor", srgb(25, 25, 30), 0.3)); bevel(v, 0.01, 2); v.parent = ch.head
    if spec.get("glasses"):
        gm = mat("glassframe", srgb(20, 20, 20), 0.3)
        for s in (-1, 1):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.009, location=(s * 0.1, -hr * 0.9, hr * 1.15), rotation=(math.radians(90), 0, 0))
            g = bpy.context.object; g.data.materials.append(gm); g.parent = ch.head
    # arms: shoulder empty (child of body), elbow empty (child of root), hand empty (child of root)
    arm_m = fabric_mat(f"{name}_sleeve", srgb(*(spec.get("coat") or spec["shirt"])))
    leg_m = mat(f"{name}_leg", srgb(*spec.get("legs", (30, 30, 35))), 0.6)
    ch.hand, ch.foot, ch.elbow, ch.knee = {}, {}, {}, {}
    sh_z = hip_z + 0.42 * H
    for s, side in ((-1, "R"), (1, "L")):
        sh = empty(f"{name}_sh{side}", (s * 0.19 * G, 0, sh_z), ch.body); sh.matrix_parent_inverse = ch.body.matrix_world.inverted()
        hd_ = empty(f"{name}_hand{side}", (s * 0.3 * G, -0.02, hip_z + 0.05), ch.root, 0.08)
        el = empty(f"{name}_elbow{side}", (s * 0.3 * G, 0.02, hip_z + 0.25 * H), ch.root)
        bpy.context.view_layer.update()
        noodle(f"{name}_arm{side}", sh.matrix_world.translation, el.matrix_world.translation, hd_.matrix_world.translation, 0.028, arm_m, (sh, el, hd_))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0))
        mit = bpy.context.object; mit.name = f"{name}_mitt{side}"; mit.scale = (0.9, 0.75, 1.05); mit.data.materials.append(mat(f"{name}_skin", skin, 0.6))
        bpy.ops.object.shade_smooth(); mit.parent = hd_
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(-s * 0.045, -0.02, 0.02))
        th = bpy.context.object; th.data.materials.append(mat(f"{name}_skin", skin, 0.6)); bpy.ops.object.shade_smooth(); th.parent = hd_
        ch.hand[side], ch.elbow[side] = hd_, el
        # legs
        hp = empty(f"{name}_hip{side}", (s * 0.08, 0, hip_z - 0.04), ch.body); hp.matrix_parent_inverse = ch.body.matrix_world.inverted()
        ft = empty(f"{name}_foot{side}", (s * 0.1, 0, 0.0), ch.root, 0.08)
        kn = empty(f"{name}_knee{side}", (s * 0.09, -0.02, hip_z * 0.5), ch.root)
        bpy.context.view_layer.update()
        noodle(f"{name}_leg{side}", hp.matrix_world.translation, kn.matrix_world.translation, ft.matrix_world.translation + Vector((0, 0, 0.05)), 0.022, leg_m, (hp, kn, ft))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0, -0.04, 0.045))
        shoe = bpy.context.object; shoe.name = f"{name}_shoe{side}"; shoe.scale = (0.7, 1.35, 0.55)
        shoe.data.materials.append(mat(f"{name}_shoem", srgb(*spec.get("shoes", (235, 235, 230))), 0.5)); bpy.ops.object.shade_smooth(); shoe.parent = ft
        ch.foot[side], ch.knee[side] = ft, kn
    ch.hip_z, ch.sh_z, ch.H, ch.G = hip_z, sh_z, H, G
    bpy.context.view_layer.active_layer_collection = prev
    return ch

# ---------------------------------------------------------------- animation helpers
def _const(ob, path=None):
    ad = ob.animation_data if path is None else None
    return ad

def key(ob, attr, frame, value=None, interp=None):
    if value is not None: setattr(ob, attr, value)
    ob.keyframe_insert(attr, frame=frame)
    if interp:
        fc = ob.animation_data.action.fcurves
        for f in fc:
            if f.data_path == attr:
                for kp in f.keyframe_points:
                    if kp.co.x == frame: kp.interpolation = interp

def set_face(ch, frame, expr="neutral", closed=False, mouth=0):
    row = EXPR.index(expr) * 2 + (1 if closed else 0)
    mp = ch.facemap
    mp.inputs["Location"].default_value = (mouth, NROWS - 1 - row, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=frame)
    nt = ch.headmesh.data.materials[0].node_tree
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

def place(ob, frame, loc=None, rot=None, interp="BEZIER"):
    if loc is not None: ob.location = loc; ob.keyframe_insert("location", frame=frame)
    if rot is not None: ob.rotation_euler = rot; ob.keyframe_insert("rotation_euler", frame=frame)
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - frame) < 0.01: kp.interpolation = interp

def rest_pose(ch, frame, interp="BEZIER"):
    """Arms down, feet under hips (all in root space)."""
    G, H, hz = ch.G, ch.H, ch.hip_z
    for s, side in ((-1, "R"), (1, "L")):
        place(ch.hand[side], frame, (s * 0.3 * G, -0.02, hz + 0.02), interp=interp)
        place(ch.elbow[side], frame, (s * 0.29 * G, 0.03, hz + 0.24 * H), interp=interp)
        place(ch.foot[side], frame, (s * 0.1, 0, 0), interp=interp)
        place(ch.knee[side], frame, (s * 0.1, -0.03, hz * 0.5), interp=interp)
    place(ch.body, frame, (0, 0, hz), (0, 0, 0), interp=interp)
    place(ch.head, frame, None, (0, 0, 0), interp=interp)

def arm(ch, side, frame, hand, elbow=None, interp="BEZIER"):
    """hand/elbow in root space. If elbow is None it is placed between shoulder and hand, bent outward."""
    s = -1 if side == "R" else 1
    place(ch.hand[side], frame, hand, interp=interp)
    if elbow is None:
        sh = Vector((s * 0.19 * ch.G, 0, ch.sh_z)); h = Vector(hand)
        mid = (sh + h) / 2; elbow = (mid.x + s * 0.08, mid.y + 0.03, mid.z - 0.04)
    place(ch.elbow[side], frame, elbow, interp=interp)

def lipsync(ch, frames_open, expr_at, blink_every=70, seed=0):
    """frames_open: dict frame->mouth(0/1/2) for this character; expr_at(frame)->expr. Adds blinks."""
    import random
    rnd = random.Random(seed)
    nxt_blink = rnd.randint(30, blink_every)
    last = None
    for f in sorted(frames_open):
        closed = False
        if f >= nxt_blink:
            closed = True
            if f >= nxt_blink + 3: nxt_blink = f + rnd.randint(int(blink_every * 0.6), int(blink_every * 1.4))
        st = (expr_at(f), closed, frames_open[f])
        if st != last: set_face(ch, f, *st); last = st


# ---------------------------------------------------------------- per-frame posing (no keyframes; call every frame)
def _set(ob, loc=None, rot=None):
    if loc is not None: ob.location = loc
    if rot is not None: ob.rotation_euler = rot

def face(ch, expr="neutral", closed=False, mouth=0):
    row = EXPR.index(expr) * 2 + (1 if closed else 0)
    ch.facemap.inputs["Location"].default_value = (mouth, NROWS - 1 - row, 0)

def blink_at(t, seed=0.0):
    """True for ~0.1 s every ~3 s (deterministic)."""
    period = 2.7 + (seed * 7.3) % 1.4
    return ((t + seed * 1.37) % period) < 0.1

POSES = {}
def pose(ch, name="idle", t=0.0, amt=1.0, talk=False, walk=0.0, speed=1.0):
    """Sets limbs/body/head for frame time t. walk: 0 = standing, >0 = walk cycle (cycles per second)."""
    G, H, hz, shz = ch.G, ch.H, ch.hip_z, ch.sh_z
    sw = math.sin(t * 1.7 + hash(ch.name) % 7) * 0.01
    # body + head
    bob = 0.0; lean = 0.0
    if walk:
        ph = t * walk * 2 * math.pi
        bob = abs(math.sin(ph)) * 0.04; lean = 0.06
    _set(ch.body, (0, 0, hz + bob + sw * 0.5), (lean, math.sin(t * 1.3) * 0.015, 0))
    nod = (math.sin(t * 9.0) * 0.05 + math.sin(t * 5.3) * 0.03) if talk else 0.0
    _set(ch.head, None, (nod, 0, math.sin(t * 0.9 + 1) * 0.06))
    # legs
    for s, side in ((-1, "R"), (1, "L")):
        if walk:
            ph = t * walk * 2 * math.pi + (0 if side == "L" else math.pi)
            fy = -math.sin(ph) * 0.2; fz = max(0.0, math.cos(ph)) * 0.09
            _set(ch.foot[side], (s * 0.1, fy, fz)); _set(ch.knee[side], (s * 0.1, fy * 0.5 - 0.06, hz * 0.5 + fz * 0.5))
        else:
            _set(ch.foot[side], (s * 0.1, 0, 0)); _set(ch.knee[side], (s * 0.1, -0.03, hz * 0.5))
    # arms
    def A(side, hand, elbow=None):
        s = -1 if side == "R" else 1
        if elbow is None:
            sh = Vector((s * 0.19 * G, 0, shz)); h = Vector(hand); mid = (sh + h) / 2
            elbow = (mid.x + s * 0.09, mid.y + 0.04, mid.z - 0.05)
        _set(ch.hand[side], hand); _set(ch.elbow[side], elbow)
    rest = {"R": (-0.3 * G, -0.02, hz + 0.02 + sw), "L": (0.3 * G, -0.02, hz + 0.02 - sw)}
    if walk:
        ph = t * walk * 2 * math.pi
        rest = {"R": (-0.3 * G, math.sin(ph) * 0.15, hz + 0.05), "L": (0.3 * G, -math.sin(ph) * 0.15, hz + 0.05)}
    f = POSES.get(name)
    if f: f(ch, t, A, rest)
    else:
        A("R", rest["R"]); A("L", rest["L"])

def _p(name):
    def deco(fn): POSES[name] = fn; return fn
    return deco

@_p("hips")
def _(ch, t, A, rest):
    G, hz = ch.G, ch.hip_z
    A("R", (-0.2 * G, -0.04, hz + 0.08), (-0.4 * G, 0.04, hz + 0.3)); A("L", (0.2 * G, -0.04, hz + 0.08), (0.4 * G, 0.04, hz + 0.3))
@_p("thumbs")
def _(ch, t, A, rest):
    A("R", rest["R"]); A("L", (0.25, -0.35, ch.sh_z + 0.05 + math.sin(t * 6) * 0.02))
@_p("shrug")
def _(ch, t, A, rest):
    up = 0.05 * math.sin(t * 5)
    A("R", (-0.48, -0.12, ch.sh_z + 0.05 + up), (-0.36, 0.0, ch.sh_z - 0.18)); A("L", (0.48, -0.12, ch.sh_z + 0.05 + up), (0.36, 0.0, ch.sh_z - 0.18))
@_p("point")
def _(ch, t, A, rest):
    A("L", rest["L"]); A("R", (-0.15, -0.6, ch.sh_z + 0.12), (-0.22, -0.3, ch.sh_z - 0.02))
@_p("wave")
def _(ch, t, A, rest):
    A("R", rest["R"]); A("L", (0.38 + math.sin(t * 12) * 0.1, -0.08, ch.sh_z + 0.48), (0.42, 0.0, ch.sh_z + 0.05))
@_p("wave2")
def _(ch, t, A, rest):
    for side, s in (("R", -1), ("L", 1)):
        A(side, (s * (0.38 + math.sin(t * 12 + s) * 0.1), -0.08, ch.sh_z + 0.48), (s * 0.42, 0.0, ch.sh_z + 0.05))
@_p("give")
def _(ch, t, A, rest):
    A("L", rest["L"]); A("R", (-0.1, -0.5, ch.sh_z - 0.12), (-0.28, -0.2, ch.sh_z - 0.2))
@_p("pull")
def _(ch, t, A, rest):
    y = -0.45 + math.sin(t * 14) * 0.1
    A("R", (-0.08, y, ch.sh_z - 0.1)); A("L", (0.08, y, ch.sh_z - 0.1))
@_p("paint")
def _(ch, t, A, rest):
    A("L", rest["L"]); A("R", (-0.15 + math.sin(t * 3) * 0.1, -0.5, ch.sh_z + math.sin(t * 9) * 0.18), (-0.3, -0.2, ch.sh_z - 0.12))
@_p("cheer")
def _(ch, t, A, rest):
    for side, s in (("R", -1), ("L", 1)):
        A(side, (s * 0.35, -0.05, ch.sh_z + 0.6 + math.sin(t * 10) * 0.04), (s * 0.4, 0.0, ch.sh_z + 0.15))
@_p("facepalm")
def _(ch, t, A, rest):
    A("L", rest["L"]); A("R", (-0.02, -0.33, ch.sh_z + 0.42), (-0.32, -0.15, ch.sh_z - 0.05))
@_p("cross")
def _(ch, t, A, rest):
    A("R", (0.12, -0.25, ch.sh_z - 0.15), (-0.3, -0.1, ch.sh_z - 0.2)); A("L", (-0.12, -0.27, ch.sh_z - 0.12), (0.3, -0.1, ch.sh_z - 0.2))
@_p("hold")
def _(ch, t, A, rest):
    A("R", (-0.12, -0.42, ch.sh_z - 0.15)); A("L", (0.12, -0.42, ch.sh_z - 0.15))
@_p("telescope")
def _(ch, t, A, rest):
    A("R", (-0.06, -0.35, ch.sh_z + 0.42), (-0.3, -0.2, ch.sh_z)); A("L", (0.06, -0.5, ch.sh_z + 0.42), (0.3, -0.25, ch.sh_z))
