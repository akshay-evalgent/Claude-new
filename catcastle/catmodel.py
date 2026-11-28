"""A procedural cat: a body grown from a skeleton (skin modifier + subdivision), a modelled head with
ears, eyes, nose and whiskers, particle fur (grey tabby, lighter belly and muzzle), and a rig.

Cat space: the cat faces +Y, up is +Z, the origin is on the ground under the middle of the body.
The legs are solved by IK onto foot targets that ride the root, so feet can be planted (walk cycle,
sitting); the spine, neck, head and tail are posed directly. Units are metres (an adult cat: body
about 0.46 m, shoulder height about 0.25 m).
"""
import math, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.kdtree import KDTree

import sets as S


# ============================================================================= the skeleton
SPINE = [  # name, head, tail
    ("hips", (0, -0.17, 0.205), (0, -0.05, 0.212)),
    ("spine", (0, -0.05, 0.212), (0, 0.06, 0.216)),
    ("chest", (0, 0.06, 0.216), (0, 0.15, 0.222)),
    ("neck", (0, 0.15, 0.222), (0, 0.205, 0.272)),
    ("head", (0, 0.205, 0.272), (0, 0.27, 0.305)),
]
TAIL_N, TAIL_L = 7, 0.05
FRONT = [("upper", (0.046, 0.135, 0.175), (0.046, 0.14, 0.095)), ("lower", (0.046, 0.14, 0.095), (0.046, 0.145, 0.028)),
         ("paw", (0.046, 0.145, 0.028), (0.046, 0.18, 0.012))]
BACK = [("thigh", (0.05, -0.15, 0.17), (0.05, -0.1, 0.1)), ("shin", (0.05, -0.1, 0.1), (0.05, -0.175, 0.045)),
        ("foot", (0.05, -0.175, 0.045), (0.05, -0.158, 0.014)), ("toe", (0.05, -0.158, 0.014), (0.05, -0.12, 0.01))]

# skin radii along the body graph (x = side-to-side, y = up-down radius)
BODY = [
    ((0, -0.205, 0.207), (0.04, 0.042)), ((0, -0.165, 0.208), (0.068, 0.072)), ((0, -0.1, 0.212), (0.07, 0.075)),
    ((0, -0.02, 0.214), (0.068, 0.074)), ((0, 0.06, 0.216), (0.07, 0.08)), ((0, 0.13, 0.22), (0.062, 0.072)),
    ((0, 0.18, 0.248), (0.043, 0.046)), ((0, 0.21, 0.275), (0.038, 0.04)),
]


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length


def body_mesh(name):
    """Skin-modifier body (spine, legs, tail) evaluated to a plain subdivided mesh."""
    verts, edges, radii = [], [], []

    def add(p, r):
        verts.append(p); radii.append(r); return len(verts) - 1
    spine_ids = [add(p, r) for p, r in BODY]
    for i in range(len(spine_ids) - 1):
        edges.append((spine_ids[i], spine_ids[i + 1]))
    # tail, straight back from the base, tapering
    prev = spine_ids[0]
    for k in range(1, TAIL_N + 1):
        r = 0.026 - 0.012 * k / TAIL_N
        i = add((0, -0.205 - TAIL_L * k, 0.207 + 0.004 * k), (r, r)); edges.append((prev, i)); prev = i
    for sx in (1, -1):
        pts = [((sx * 0.046, 0.13, 0.19), (0.036, 0.04)), ((sx * 0.046, 0.14, 0.095), (0.024, 0.026)),
               ((sx * 0.046, 0.145, 0.03), (0.019, 0.02)), ((sx * 0.046, 0.168, 0.016), (0.021, 0.016))]
        prev = spine_ids[5]
        for p, r in pts:
            i = add(p, r); edges.append((prev, i)); prev = i
        pts = [((sx * 0.05, -0.15, 0.175), (0.046, 0.052)), ((sx * 0.05, -0.1, 0.1), (0.03, 0.033)),
               ((sx * 0.05, -0.175, 0.045), (0.018, 0.02)), ((sx * 0.05, -0.15, 0.015), (0.021, 0.015))]
        prev = spine_ids[1]
        for p, r in pts:
            i = add(p, r); edges.append((prev, i)); prev = i
    me = bpy.data.meshes.new(name + "_skin"); me.from_pydata(verts, edges, [])
    o = S.new_obj(name + "_skin", me)
    sk = o.modifiers.new("skin", "SKIN"); sk.branch_smoothing = 0.6; sk.use_smooth_shade = True
    for i, r in enumerate(radii):
        o.data.skin_vertices[0].data[i].radius = r
    o.data.skin_vertices[0].data[spine_ids[2]].use_root = True
    sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    me2.name = name + "_body"
    bpy.data.objects.remove(o)
    for p in me2.polygons:
        p.use_smooth = True
    return me2


def ear_mesh(name, c, sx):
    """A cupped triangular ear: grey outside (index 0), pink inside (index 1)."""
    bm = bmesh.new()
    base_c = c + Vector((sx * 0.038, -0.006, 0.04))
    up = Vector((sx * 0.45, 0.0, 1.0)).normalized()
    fwd = Vector((sx * 0.25, 1.0, 0.0)).normalized()
    side = up.cross(fwd).normalized() * sx
    w, h, t = 0.05, 0.056, 0.012
    n = 8                                             # rows from base to tip
    outer, inner = [], []
    for i in range(n + 1):
        u = i / n
        half = w * 0.5 * (1 - u) ** 0.9
        cup = 0.008 * (1 - u) * math.sin(math.pi * 0.5)
        row_o, row_i = [], []
        for j in range(5):
            v = -1 + 2 * j / 4
            p = base_c + up * (h * u) + side * (half * v)
            bend = cup * (1 - v * v)
            row_o.append(bm.verts.new(p - fwd * (t * 0.5 + bend * 0.2) - base_c))
            row_i.append(bm.verts.new(p + fwd * (t * 0.5 - bend) - base_c))
        outer.append(row_o); inner.append(row_i)
    faces_o, faces_i = [], []
    for i in range(n):
        for j in range(4):
            faces_o.append(bm.faces.new((outer[i][j], outer[i + 1][j], outer[i + 1][j + 1], outer[i][j + 1])))
            f = bm.faces.new((inner[i][j], inner[i][j + 1], inner[i + 1][j + 1], inner[i + 1][j])); f.material_index = 1
            faces_i.append(f)
    for i in range(n):                                # rims
        for j in (0, 4):
            bm.faces.new((outer[i][j], inner[i][j], inner[i + 1][j], outer[i + 1][j]) if j == 0 else
                         (outer[i][j], outer[i + 1][j], inner[i + 1][j], inner[i][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me, base_c


def head_mesh(name):
    """Round head with cheeks, a muzzle and two ears; head space = cat space."""
    c = Vector((0, 0.262, 0.312))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        sx, sy, sz = 0.07, 0.064, 0.058
        if z < 0:                                     # fuller cheeks, flatter jaw
            sx *= 1.0 + 0.12 * (-z)
            sz *= 0.92
        p = Vector((x * sx, y * sy, z * sz))
        # muzzle: push the lower front forward
        f = max(0.0, y) ** 3 * max(0.0, 1.0 - abs(z + 0.25) * 1.6) * max(0.0, 1.0 - abs(x) * 1.6)
        p.y += 0.022 * f
        # brow ridge / flat forehead
        if z > 0.4 and y > 0.2:
            p.y -= 0.006 * (z - 0.4)
        v.co = c + p
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name + "_head"); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me, c


# ============================================================================= materials
def fur_material(name, base=0.42, stripe=0.88, red=0.18):
    """Grey tabby: melanin from mackerel stripes (wave over the rest position, carried by the UVs),
    lighter on the belly, chest and muzzle."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.parametrization = "COLOR"
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "rest"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs["UV"], sep.inputs[0])
    uv2 = nt.nodes.new("ShaderNodeUVMap"); uv2.uv_map = "light"
    sep2 = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv2.outputs["UV"], sep2.inputs[0])
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 3.2; wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0; wave.inputs["Detail Scale"].default_value = 2.0
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs[0], comb.inputs[0]); nt.links.new(sep.outputs[1], comb.inputs[1])
    nt.links.new(comb.outputs[0], wave.inputs["Vector"])
    band = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", S._math(nt, "POWER", wave.outputs["Fac"], 1.6), 0.25), 2.0, clamp=True)
    noise = S._noise(nt, uv.outputs["UV"], 60.0, 2, 0.5)
    grey = S._mix(nt, 1.0, (0.42, 0.41, 0.4), S._mix(nt, noise, (0.75, 0.75, 0.75), (1.25, 1.22, 1.2)), blend="MULTIPLY")
    # UV "light".y switches the stripes off (the front of the face is plain)
    band = S._math(nt, "MULTIPLY", band, S._math(nt, "SUBTRACT", 1.0, sep2.outputs[1], clamp=True))
    col = S._mix(nt, band, grey, (0.05, 0.05, 0.05))
    # lightness (0 dark .. 1 light) baked into UV "light".x
    col = S._mix(nt, S._math(nt, "MULTIPLY", sep2.outputs[0], 1.0, clamp=True), col, (0.86, 0.85, 0.82))
    nt.links.new(col, hb.inputs["Color"])
    hb.inputs["Roughness"].default_value = 0.32
    hb.inputs["Radial Roughness"].default_value = 0.4
    hb.inputs["Coat"].default_value = 0.25
    hi = nt.nodes.new("ShaderNodeHairInfo")
    nt.links.new(hb.outputs[0], out.inputs["Surface"])
    return m


def skin_material(name):
    """Under the fur (and where it is thin): matching grey."""
    return S.flat(name, (0.22, 0.215, 0.21), 0.7)


def eye_material(name, iris=(0.28, 0.6, 0.16)):
    """Green iris with a vertical slit pupil and a glassy cornea, mapped on the eye's local XZ."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    r = S._math(nt, "SQRT", S._math(nt, "ADD", S._math(nt, "MULTIPLY", sep.outputs[0], sep.outputs[0]),
                                      S._math(nt, "MULTIPLY", sep.outputs[2], sep.outputs[2])))
    rn = S._math(nt, "DIVIDE", r, 0.0185)
    px = S._math(nt, "DIVIDE", sep.outputs[0], 0.0052); pz = S._math(nt, "DIVIDE", sep.outputs[2], 0.0135)
    pupil = S._math(nt, "LESS_THAN", S._math(nt, "ADD", S._math(nt, "MULTIPLY", px, px), S._math(nt, "MULTIPLY", pz, pz)), 1.0)
    front = S._math(nt, "GREATER_THAN", sep.outputs[1], 0.0)
    ring = S._math(nt, "GREATER_THAN", rn, 0.92)
    rays = S._noise(nt, tc.outputs["Object"], 900.0, 2, 0.6)
    irisc = S._mix(nt, S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", rays, 0.3), 1.2, clamp=True), (iris[0] * 0.6, iris[1] * 0.6, iris[2] * 0.6), iris)
    irisc = S._mix(nt, S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", rn, 0.25), 1.6, clamp=True), (0.7, 0.62, 0.18), irisc)
    col = S._mix(nt, ring, irisc, (0.05, 0.06, 0.02))
    col = S._mix(nt, pupil, col, (0.005, 0.005, 0.005))
    col = S._mix(nt, front, (0.3, 0.32, 0.2), col)
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Specular IOR Level"].default_value = 0.8
    return m


# ============================================================================= the cat
class Cat:
    def __init__(self, name="Cat", coll=None, fur=True, fur_count=9000, children=40):
        self.name = name
        coll = coll or S.collection(name)
        self.coll = coll
        self.root = bpy.data.objects.new(name, None); S.link(self.root, coll)
        self._armature(coll)
        self._body(coll, fur, fur_count, children)
        self._head(coll, fur, fur_count, children)
        self.parts = [self.body, self.head] + self.extras

    # ---------------------------------------------------------------- rig
    def _armature(self, coll):
        ad = bpy.data.armatures.new(self.name + "_rig")
        arm = bpy.data.objects.new(self.name + "_rig", ad); S.link(arm, coll); arm.parent = self.root
        bpy.context.view_layer.objects.active = arm
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        arm.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = ad.edit_bones
        prev = None
        for n, h, t in SPINE:
            b = eb.new(n); b.head, b.tail = h, t; b.roll = 0
            if prev:
                b.parent = prev; b.use_connect = True
            prev = b
        prev = eb["hips"]
        p = Vector((0, -0.205, 0.207))
        for k in range(TAIL_N):
            b = eb.new(f"tail{k}"); b.head = p; p = p + Vector((0, -TAIL_L, 0.004)); b.tail = p
            b.parent = prev; b.use_connect = k > 0; prev = b
        for sx, side in ((1, "L"), (-1, "R")):
            prev = eb["chest"]
            for n, h, t in FRONT:
                b = eb.new(f"f_{n}.{side}"); b.head = (sx * h[0], h[1], h[2]); b.tail = (sx * t[0], t[1], t[2])
                b.parent = prev; b.use_connect = n != "upper"; prev = b
            prev = eb["hips"]
            for n, h, t in BACK:
                b = eb.new(f"b_{n}.{side}"); b.head = (sx * h[0], h[1], h[2]); b.tail = (sx * t[0], t[1], t[2])
                b.parent = prev; b.use_connect = n != "thigh"; prev = b
        bpy.ops.object.mode_set(mode="OBJECT")
        self.arm = arm
        for pb in arm.pose.bones:
            pb.rotation_mode = "XYZ"
        # IK onto foot targets that ride the root (front: 2-bone chain; back: 3-bone chain)
        self.targets, self.poles = {}, {}
        for sx, side in ((1, "L"), (-1, "R")):
            for leg, bone, chain, foot, pole in (("f", "f_lower", 2, (0.046, 0.15, 0.03), (0.046, 0.0, 0.1)),
                                                 ("b", "b_foot", 3, (0.05, -0.16, 0.045), (0.05, 0.12, 0.12))):
                tg = bpy.data.objects.new(f"{self.name}_{leg}{side}_target", None); S.link(tg, coll)
                tg.parent = self.root; tg.location = (sx * foot[0], foot[1], foot[2])
                pl = bpy.data.objects.new(f"{self.name}_{leg}{side}_pole", None); S.link(pl, coll)
                pl.parent = self.root; pl.location = (sx * pole[0], pole[1], pole[2])
                c = arm.pose.bones[f"{bone}.{side}"].constraints.new("IK")
                c.target = tg; c.chain_count = chain; c.pole_target = pl
                c.pole_angle = math.radians(-90)
                self.targets[leg + side] = tg; self.poles[leg + side] = pl
        self.rest_targets = {k: v.location.copy() for k, v in self.targets.items()}
        self.rest_poles = {k: v.location.copy() for k, v in self.poles.items()}

    # ---------------------------------------------------------------- body and fur
    def _weights(self, obj, bones):
        """Smooth weights from the distance to each bone segment (rest pose)."""
        segs = []
        for b in self.arm.data.bones:
            if b.name in bones:
                segs.append((b.name, b.head_local.copy(), b.tail_local.copy()))
        groups = {n: obj.vertex_groups.new(name=n) for n, _, _ in segs}
        for v in obj.data.vertices:
            p = v.co
            ds = sorted(((_seg_dist(p, a, b_), n) for n, a, b_ in segs))[:3]
            ws = [(1.0 / max(d, 0.004) ** 5, n) for d, n in ds]
            tot = sum(w for w, _ in ws)
            for w, n in ws:
                groups[n].add([v.index], w / tot, "REPLACE")

    def _uv_rest(self, me, light_fn, plain_fn=None, stripe_fn=None):
        """UV 'rest' = (y, z + 0.4 x) of the rest position (drives the stripes); UV 'light'.x = lightness."""
        r = me.uv_layers.new(name="rest"); l = me.uv_layers.new(name="light")
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                r.data[li].uv = (stripe_fn(co) if stripe_fn else
                                 (co.y * 4.0 + 0.3 * math.sin(co.z * 30), co.z * 2.0 + abs(co.x) * 1.5))
                l.data[li].uv = (light_fn(co), plain_fn(co) if plain_fn else 0.0)

    def _fur(self, obj, mat, count, children, length, density_group=None, length_group=None, align=(0, -0.7, -0.2)):
        md = obj.modifiers.new("fur", "PARTICLE_SYSTEM")
        ps = md.particle_system.settings
        ps.name = obj.name + "_fur"
        ps.type = "HAIR"; ps.count = count; ps.hair_length = length
        ps.use_advanced_hair = True              # with this on, the velocities set the strand length
        ps.normal_factor = length
        ps.object_align_factor = tuple(a_ * length for a_ in align)
        ps.child_type = "INTERPOLATED"; ps.child_percent = 3; ps.rendered_child_count = children
        ps.child_radius = 0.006; ps.child_roundness = 0.6
        ps.clump_factor = 0.1; ps.clump_shape = -0.2
        ps.roughness_1 = 0.0015; ps.roughness_1_size = 1.0; ps.roughness_endpoint = 0.001; ps.roughness_end_shape = 1.0
        ps.root_radius = 0.05; ps.tip_radius = 0.0; ps.radius_scale = 0.01; ps.use_close_tip = True
        ps.material_slot = mat.name
        ps.display_step = 3; ps.render_step = 4
        psys = md.particle_system
        if density_group:
            psys.vertex_group_density = density_group
        if length_group:
            psys.vertex_group_length = length_group
        psys.seed = random.randint(0, 9999)
        return psys

    def _body(self, coll, fur, count, children):
        me = body_mesh(self.name)
        self.fur_mat = fur_material(self.name + "_fur")
        me.materials.append(skin_material(self.name + "_skin"))
        me.materials.append(self.fur_mat)

        def light(co):
            on_body = co.z > 0.12
            belly = max(0.0, min(1.0, (0.16 - co.z) / 0.02)) * max(0.0, 1.0 - abs(co.x) / 0.04) * on_body
            chest = max(0.0, min(1.0, (co.y - 0.13) / 0.04)) * max(0.0, min(1.0, (0.225 - co.z) / 0.03)) * on_body
            paws = max(0.0, min(1.0, (0.03 - co.z) / 0.012))
            return min(1.0, belly + chest * 0.9 + paws)
        self._uv_rest(me, light)
        o = S.new_obj(self.name + "_body", me, coll); o.parent = self.root
        bones = [b.name for b in self.arm.data.bones]
        self._weights(o, bones)
        am = o.modifiers.new("rig", "ARMATURE"); am.object = self.arm
        # fur length: long on the tail, short on the paws
        lg = o.vertex_groups.new(name="fur_len")
        for v in me.vertices:
            p = v.co
            L = 0.75
            if p.y < -0.21:
                L = 1.0
            if p.z < 0.06:
                L = 0.45
            lg.add([v.index], L, "REPLACE")
        self.body = o
        if fur:
            self.body_fur = self._fur(o, self.fur_mat, count, children, 0.013, length_group="fur_len")

    def _head(self, coll, fur, count, children):
        me, c = head_mesh(self.name)
        me.materials.append(skin_material(self.name + "_hskin"))
        me.materials.append(self.fur_mat)
        pink = S.flat(self.name + "_pink", (0.75, 0.42, 0.42), 0.5)
        me.materials.append(pink)
        eyes = [c + Vector((sx * 0.03, 0.05, 0.012)) for sx in (1, -1)]
        nose = c + Vector((0, 0.083, -0.012))
        earm = S.flat(self.name + "_earfur", (0.24, 0.235, 0.23), 0.85)
        earm.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.8

        def light(co):
            # a pale chin and mouth only (a wider patch reads as a grin)
            m = (max(0.0, min(1.0, (c.z - 0.018 - co.z) / 0.012)) * max(0.0, min(1.0, (co.y - c.y - 0.05) / 0.015))
                 * max(0.0, min(1.0, (0.034 - abs(co.x)) / 0.014)))
            return min(1.0, m * 1.1)
        def plain(co):
            front = max(0.0, min(1.0, (co.y - c.y - 0.012) / 0.02)) * max(0.0, min(1.0, (c.z + 0.006 - co.z) / 0.012))
            back = 0.9 * max(0.0, min(1.0, (c.y - 0.02 - co.y) / 0.025))       # where the stripes would converge
            return max(front, back)
        def stripes(co):
            # on the head the stripes run front to back over the crown and down the back of the head
            # (meridians around the front-back axis, so no bullseye from the side or behind)
            th = abs(math.atan2(co.x - c.x, co.z - c.z))
            return (th * 0.42 + 0.025 * math.sin(co.y * 40), co.z * 2.0 + co.y * 0.5)
        self._uv_rest(me, light, plain, stripes)
        o = S.new_obj(self.name + "_head", me, coll)
        dg = o.vertex_groups.new(name="fur_dens"); lg = o.vertex_groups.new(name="fur_len")
        for v in me.vertices:
            p = v.co
            d = 1.0
            for e in eyes:
                d = min(d, max(0.0, ((p - e).length - 0.022) / 0.008))
            d = min(d, max(0.0, ((p - nose).length - 0.012) / 0.008))
            for sx in (1, -1):                # thinner where the ears sit
                d = min(d, 0.35 + 0.65 * min(1.0, (p - (c + Vector((sx * 0.038, -0.006, 0.042)))).length / 0.03))
            dg.add([v.index], d, "REPLACE")
            L = 0.72 + 0.25 * max(0.0, min(1.0, (abs(p.x) - 0.05) / 0.02))
            lg.add([v.index], L, "REPLACE")
        self.head = o
        if fur:
            self.head_fur = self._fur(o, self.fur_mat, int(count * 0.6), children, 0.0095, "fur_dens", "fur_len",
                                      align=(0, -0.6, 0.15))
        # ears, eyes, nose, whiskers
        em = eye_material(self.name + "_eye")
        self.extras = []
        self.ears, self.eyes = [], []
        for k, sx in enumerate((1, -1)):
            eme, base = ear_mesh(f"{self.name}_ear{k}", c, sx)
            eme.materials.append(earm); eme.materials.append(pink)
            eo = S.new_obj(f"{self.name}_ear{k}", eme, coll); eo.location = base
            self.extras.append(eo); self.ears.append((eo, sx))
        for k, e in enumerate(eyes):
            eo = P_sphere(f"{self.name}_eye{k}", 0.0188, em, coll, e)
            eo.rotation_euler = (0, 0, math.radians(8 if k == 0 else -8))
            self.extras.append(eo); self.eyes.append(eo)
        no = P_sphere(f"{self.name}_nose", 0.01, S.flat(self.name + "_noseM", (0.62, 0.32, 0.33), 0.35), coll, nose)
        no.scale = (1.1, 0.7, 0.65); self.extras.append(no)
        wm = S.flat(self.name + "_whisker", (0.92, 0.92, 0.9), 0.3)
        cu = bpy.data.curves.new(self.name + "_whiskers", "CURVE"); cu.dimensions = "3D"
        cu.bevel_depth = 0.00035; cu.bevel_resolution = 1
        for sx in (1, -1):
            for k in range(5):
                sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1)
                a = c + Vector((sx * 0.02, 0.078, -0.022 + 0.005 * k))
                b = a + Vector((sx * 0.06, 0.01 - 0.006 * k, 0.01 - 0.007 * k))
                sp.bezier_points[0].co = a; sp.bezier_points[1].co = b
                for bp in sp.bezier_points:
                    bp.handle_left_type = bp.handle_right_type = "AUTO"
        cu.materials.append(wm)
        wo = S.new_obj(self.name + "_whiskers", cu, coll); self.extras.append(wo)
        for ob in [o] + self.extras:
            ob.parent = self.arm; ob.parent_type = "BONE"; ob.parent_bone = "head"
        bpy.context.view_layer.update()
        hb = self.arm.data.bones["head"]
        rest = self.arm.matrix_world @ hb.matrix_local @ Matrix.Translation((0, hb.length, 0))
        for ob in [o] + self.extras:
            ob.matrix_parent_inverse = rest.inverted()

    # ---------------------------------------------------------------- posing
    def reset(self):
        for pb in self.arm.pose.bones:
            pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
        for k, tg in self.targets.items():
            tg.location = self.rest_targets[k]
        for k, pl in self.poles.items():
            pl.location = self.rest_poles[k]

    def key(self, fr):
        self.root.keyframe_insert("location", frame=fr); self.root.keyframe_insert("rotation_euler", frame=fr)
        for pb in self.arm.pose.bones:
            pb.keyframe_insert("rotation_euler", frame=fr); pb.keyframe_insert("location", frame=fr)
        for o in list(self.targets.values()) + list(self.poles.values()):
            o.keyframe_insert("location", frame=fr)

    def place(self, loc, yaw):
        self.root.location = loc; self.root.rotation_euler = (0, 0, math.radians(yaw))

    def bone(self, name, x=0.0, y=0.0, z=0.0):
        self.arm.pose.bones[name].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))

    def lift(self, dz=0.0, dy=0.0):
        """Raise/lower and shift the whole body (hips bone location, in its own frame: y along it)."""
        self.arm.pose.bones["hips"].location = (0, dy, dz)

    def foot(self, key, dx=0.0, dy=0.0, dz=0.0):
        self.targets[key].location = self.rest_targets[key] + Vector((dx, dy, dz))

    def tail(self, curl=0.0, side=0.0, lift=0.0, wave=0.0, phase=0.0):
        for k in range(TAIL_N):
            u = k / (TAIL_N - 1)
            self.bone(f"tail{k}", x=-((lift if k == 0 else 0) + curl * u * 1.4),
                      z=side * (0.6 + u) + wave * math.sin(phase + u * 2.4))

    def mood(self, fr, ears_back=0.0, squint=0.0, wide=0.0):
        """Key the ears (flatten back) and the eyes (squint shut / open wide)."""
        for eo, sx in self.ears:
            eo.rotation_euler = (math.radians(-55 * ears_back), math.radians(sx * 25 * ears_back), 0)
            eo.keyframe_insert("rotation_euler", frame=fr)
        for eo in self.eyes:
            sz = max(0.15, 1.0 - 0.75 * squint) * (1.0 + 0.18 * wide)
            eo.scale = (1.0 + 0.12 * wide, 1.0, sz)
            eo.keyframe_insert("scale", frame=fr)

    def look(self, pitch=0.0, yaw=0.0, tilt=0.0):
        self.bone("neck", x=pitch * 0.4, z=yaw * 0.4)
        self.bone("head", x=pitch * 0.6, y=tilt, z=yaw * 0.6)


def P_sphere(name, r, mat, coll, loc):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o = S.new_obj(name, me, coll); o.location = loc
    return o


# ============================================================================= pose library
def stand(cat, look=(0, 0), tail_up=1.0):
    cat.reset()
    cat.tail(curl=-18 * tail_up, lift=55 * tail_up, side=0)
    cat.look(*look)


def walk(cat, phase, stride=0.09, look=(0, 0)):
    """Walk-cycle frame (phase in cycles). Feet move relative to the root; call place() with the root
    advancing stride * 2 per cycle so planted feet stay put in the world."""
    cat.reset()
    offs = {"fL": 0.0, "bR": 0.08, "fR": 0.5, "bL": 0.58}
    for k, o in offs.items():
        ph = (phase + o) % 1.0
        if ph < 0.6:                   # stance: slides back
            u = ph / 0.6
            dy, dz = stride * (1 - 2 * u), 0.0
        else:                          # swing: forward and up
            u = (ph - 0.6) / 0.4
            dy, dz = stride * (-1 + 2 * u), 0.03 * math.sin(math.pi * u)
        cat.foot(k, dy=dy, dz=dz)
    bob = 0.006 * math.sin(phase * 4 * math.pi)
    cat.lift(dz=bob)
    cat.bone("spine", z=3 * math.sin(phase * 2 * math.pi)); cat.bone("chest", z=-3 * math.sin(phase * 2 * math.pi))
    cat.tail(curl=-16, lift=55, wave=8, phase=phase * 2 * math.pi)
    cat.look(*look)


def sit(cat, look=(0, 0)):
    """Upright sit: haunches on the ground, straight front legs under the shoulders, back feet tucked
    beside the hips, tail wrapped round the side."""
    cat.reset()
    cat.lift(dz=-0.1, dy=-0.01)
    cat.bone("hips", x=18); cat.bone("spine", x=6); cat.bone("chest", x=2)
    cat.foot("bL", dy=0.11, dz=-0.03, dx=0.014); cat.foot("bR", dy=0.11, dz=-0.03, dx=-0.014)
    cat.foot("fL", dy=-0.018); cat.foot("fR", dy=-0.018)
    cat.tail(curl=-4, side=60, lift=-42)
    cat.look(-18 + look[0], look[1])


def loaf(cat, look=(0, 0)):
    """Loaf: body down on the ground, paws tucked under, tail round the side."""
    cat.reset()
    cat.lift(dz=-0.12)
    for k in ("fL", "fR"):
        cat.foot(k, dy=-0.035, dz=0.02)
    for k in ("bL", "bR"):
        cat.foot(k, dy=0.06, dz=0.02)
    cat.tail(curl=0, side=60, lift=-20)
    cat.look(10 + look[0], look[1])


def crouch(cat, look=(0, 0)):
    cat.reset()
    cat.lift(dz=-0.07)
    cat.bone("hips", x=-6); cat.bone("chest", x=4)
    for k in ("fL", "fR"):
        cat.foot(k, dy=0.02)
    for k in ("bL", "bR"):
        cat.foot(k, dy=0.04)
    cat.tail(curl=-4, lift=-5, side=10)
    cat.look(18 + look[0], look[1])


def leap(cat, look=(0, 0)):
    """Mid-air stretch: front paws reaching forward, back legs trailing."""
    cat.reset()
    cat.lift(dz=0.0)
    cat.bone("hips", x=-12); cat.bone("chest", x=10)
    for k in ("fL", "fR"):
        cat.foot(k, dy=0.12, dz=0.09)
    for k in ("bL", "bR"):
        cat.foot(k, dy=-0.12, dz=0.03)
    cat.tail(curl=10, lift=-8)
    cat.look(-10 + look[0], look[1])
