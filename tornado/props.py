"""Props: the giant bolts and their brackets, the chains over the roof (thrown over link by link), the
poured concrete collar round the house, the mixer truck that pours it, and the small things: the phone
with its alert, the lawn chair snacks (popcorn, binoculars), the mattress, the bike helmet, the rubber duck.
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
from geo import V
import plains as PL

A = os.path.join(os.environ["QS_SCRATCH"], "assets")


def materials(M):
    M["bolt"] = S.flat("BoltSteel", (0.42, 0.43, 0.45), 0.32, 1.0)
    M["bracket"] = S.flat("BracketSteel", (0.3, 0.31, 0.33), 0.45, 1.0)
    M["chain"] = S.flat("ChainSteel", (0.55, 0.56, 0.58), 0.28, 1.0)
    M["concrete"] = wet_concrete()
    M["truck_white"] = S.flat("TruckWhite", (0.85, 0.85, 0.83), 0.3, 0.0, 0.5)
    M["truck_dark"] = S.flat("TruckDark", (0.04, 0.04, 0.045), 0.5, 0.3)
    M["tyre"] = S.flat("Tyre", (0.02, 0.02, 0.02), 0.8)
    M["drum"] = drum_material()
    M["phone"] = S.flat("PhoneBody", (0.02, 0.02, 0.025), 0.25, 0.4)
    M["popcorn"] = S.flat("Popcorn", (0.95, 0.88, 0.66), 0.7)
    M["mattress"] = mattress_material()
    M["helmet"] = S.flat("Helmet", (0.75, 0.08, 0.05), 0.25, 0.0, 0.8)
    M["helmet_in"] = S.flat("HelmetFoam", (0.05, 0.05, 0.05), 0.8)
    M["driver"] = G.paint("DriverYellow", (0.95, 0.68, 0.05), 0.4, 0.1)
    return M


def wet_concrete():
    """Concrete whose sheen is keyable ("Wet": 1 = freshly poured, glossy and dark)."""
    d = os.path.join(A, "tex", "rough_concrete")
    m, nt, b = S._new_mat("PouredConcrete")
    mp, _ = S._mapping(nt, 1.4)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    wet = nt.nodes.new("ShaderNodeValue"); wet.name = "Wet"; wet.outputs[0].default_value = 0.0
    col = S._mix(nt, 1.0, diff.outputs["Color"], (0.78, 0.77, 0.74), blend="MULTIPLY")
    col = S._mix(nt, S._math(nt, "MULTIPLY", wet.outputs[0], 0.45), col, (0.2, 0.2, 0.2), blend="MULTIPLY")
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(S._math(nt, "SUBTRACT", 0.85, S._math(nt, "MULTIPLY", wet.outputs[0], 0.7)), b.inputs["Roughness"])
    n = S._tex(nt, os.path.join(d, "nor.jpg"), True, proj="BOX"); nt.links.new(mp.outputs[0], n.inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def drum_material():
    """Mixer drum: white with orange spiral stripes (they read as the drum turning)."""
    m, nt, b = S._new_mat("MixerDrum")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    ang = S._math(nt, "ARCTAN2", sep.outputs[2], sep.outputs[1])
    sp = S._math(nt, "SINE", S._math(nt, "ADD", S._math(nt, "MULTIPLY", sep.outputs[0], 2.2), ang))
    k = S._math(nt, "GREATER_THAN", sp, 0.55)
    nt.links.new(S._mix(nt, k, (0.9, 0.9, 0.88), (0.95, 0.42, 0.06)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    return m


def mattress_material():
    """Ticking stripes on linen, quilted (a bump grid)."""
    d = os.path.join(A, "tex", "rough_linen")
    m, nt, b = S._new_mat("Mattress")
    mp, tc = S._mapping(nt, 0.6)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    st = S._math(nt, "GREATER_THAN", S._math(nt, "SINE", S._math(nt, "MULTIPLY", sep.outputs[0], 42.0)), 0.55)
    base = S._mix(nt, 1.0, diff.outputs["Color"], (1.7, 1.7, 1.65), blend="MULTIPLY")
    nt.links.new(S._mix(nt, S._math(nt, "MULTIPLY", st, 0.8), base, (0.25, 0.38, 0.6)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Sheen Weight"].default_value = 0.3
    q = S._math(nt, "MULTIPLY", S._math(nt, "ABSOLUTE", S._math(nt, "SINE", S._math(nt, "MULTIPLY", sep.outputs[0], 11.0))),
                S._math(nt, "ABSOLUTE", S._math(nt, "SINE", S._math(nt, "MULTIPLY", sep.outputs[1], 11.0))))
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.5; bump.inputs["Distance"].default_value = 0.02
    nt.links.new(q, bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


# ============================================================================= bolts and brackets
BOLT_AT = [  # (x, y, outward direction) round the house, the bracket against the foundation
    (PL.HX0 + 0.6, PL.YF, V(0, -1, 0)), (PL.HX1 - 0.6, PL.YF, V(0, -1, 0)), (-4.2, PL.YF, V(0, -1, 0)), (4.2, PL.YF, V(0, -1, 0)),
    (PL.HX0, 18.6, V(-1, 0, 0)), (PL.HX0, 22.4, V(-1, 0, 0)), (PL.HX1, 18.6, V(1, 0, 0)), (PL.HX1, 22.4, V(1, 0, 0)),
    (PL.HX0 + 0.6, PL.YB, V(0, 1, 0)), (PL.HX1 - 0.6, PL.YB, V(0, 1, 0)), (-2.0, PL.YB, V(0, 1, 0)), (2.0, PL.YB, V(0, 1, 0)),
]
BOLT_L = 1.5            # shank length: the head rests on the flange when it is all the way in
FLANGE = 0.3            # how far the flange reaches out from the wall


def bolt_mesh(name, M, coll):
    """A giant hex bolt, its head's underside at the origin, the shank down -Z with thread rings."""
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0.0), (0, 0, 0.13), 0.15, seg=6, mi=0, smooth=False)
    G.add_cyl(bm, (0, 0, -0.01), (0, 0, 0.0), 0.17, seg=24, mi=0)                    # washer
    G.add_cyl(bm, (0, 0, 0.0), (0, 0, -BOLT_L), 0.055, 0.045, seg=14, mi=0)
    for k in range(int(BOLT_L / 0.06) - 4):
        z = -0.25 - k * 0.06
        G.add_cyl(bm, (0, 0, z), (0, 0, z - 0.025), 0.064, seg=14, mi=0, caps=False)
    G.add_cyl(bm, (0, 0, -BOLT_L), (0, 0, -BOLT_L - 0.12), 0.045, 0.004, seg=14, mi=0)
    return G.mesh_obj(name, bm, [M["bolt"]], coll)


def bolts(M, coll):
    """One bracket and one bolt (on its own object, keyed by the shots) per entry in BOLT_AT."""
    out = []
    bm = bmesh.new()
    for i, (x, y, d) in enumerate(BOLT_AT):
        side = V(-d.y, d.x, 0)
        p = V(x, y, 0)
        # upright plate against the foundation, flange on the ground, two gussets
        a = p + d * 0.01; b = p + d * 0.03
        G.add_box(bm, tuple(min(u, v) for u, v in zip(a - side * 0.2, b + side * 0.2 + V(0, 0, 0.42))),
                  tuple(max(u, v) for u, v in zip(a - side * 0.2, b + side * 0.2 + V(0, 0, 0.42))), 0)
        f0 = p + d * 0.01 - side * 0.2; f1 = p + d * FLANGE + side * 0.2 + V(0, 0, 0.03)
        G.add_box(bm, tuple(min(u, v) for u, v in zip(f0, f1)), tuple(max(u, v) for u, v in zip(f0, f1)), 0)
        for s_ in (-1, 1):
            g0 = p + d * 0.03 + side * (s_ * 0.17 - 0.01); g1 = p + d * (FLANGE - 0.03) + side * (s_ * 0.17 + 0.01) + V(0, 0, 0.3)
            G.add_box(bm, tuple(min(u, v) for u, v in zip(g0, g1)), tuple(max(u, v) for u, v in zip(g0, g1)), 0)
        bo = bolt_mesh("Bolt%02d" % i, M, coll)
        home = p + d * (FLANGE * 0.55) + V(0, 0, 0.03)
        bo.location = home
        out.append({"obj": bo, "home": home, "dir": d})
    brackets = G.mesh_obj("Brackets", bm, [M["bracket"]], coll)
    return brackets, out


# ============================================================================= chains over the roof
CHAIN_X = [-6.0, -3.6, 3.6, 6.0]
LINK = 0.31             # link pitch along the chain (big, so it reads from across the yard)
LINK_LEN, LINK_W, LINK_T = 0.42, 0.2, 0.042


def link_proto(M, coll):
    """One oval chain link lying in its local XZ plane, long axis along X."""
    bm = bmesh.new()
    n, m_ = 24, 8
    a_, b_ = LINK_LEN / 2 - LINK_T, LINK_W / 2 - LINK_T
    rings = []
    for i in range(n):
        t = 2 * math.pi * i / n
        # a stadium path: straight sides, round ends
        c = V(math.cos(t) * a_, 0, math.sin(t) * b_)
        tan = V(-math.sin(t) * a_, 0, math.cos(t) * b_).normalized()
        nrm = V(tan.z, 0, -tan.x)
        ring = []
        for j in range(m_):
            u = 2 * math.pi * j / m_
            off = nrm * math.cos(u) * LINK_T + V(0, 1, 0) * math.sin(u) * LINK_T
            ring.append(bm.verts.new(c + off))
        rings.append(ring)
    for i in range(n):
        for j in range(m_):
            f = bm.faces.new((rings[i][j], rings[(i + 1) % n][j], rings[(i + 1) % n][(j + 1) % m_], rings[i][(j + 1) % m_]))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return G.mesh_obj("ChainLink", bm, [M["chain"]], coll, smooth=True)


def chain_path(x):
    ov = 0.55
    zl = PL.EAVE - ov * (PL.RIDGE - PL.EAVE) / (PL.YC - PL.YF)
    lift = 0.09
    return [V(x, PL.YF - 1.45, 0.12), V(x, PL.YF - ov - 0.06, zl + 0.05), V(x, PL.YC, PL.RIDGE + lift + 0.06),
            V(x, PL.YB + ov + 0.06, zl + 0.05), V(x, PL.YB + 1.45, 0.12)]


def chains(M, coll, proto, t_start, t_step, frames_per_link=0.12):
    """All four chains as pop-in instances: chain c's links appear one after another from the front
    anchor over the ridge to the back, starting at t_start + c * t_step. Returns the object and the
    anchors' mesh."""
    items = []
    for c, x in enumerate(CHAIN_X):
        pts = chain_path(x)
        segs = list(zip(pts, pts[1:]))
        L = sum((b - a).length for a, b in segs)
        n = int(L / LINK)
        for i in range(n):
            s = i * LINK
            for a, b in segs:
                l = (b - a).length
                if s <= l:
                    p = a + (b - a) * (s / l); d = (b - a).normalized()
                    break
                s -= l
            side = V(1, 0, 0)
            up = d.cross(side).normalized()
            # alternate links lie flat and on edge
            ax2 = up if i % 2 == 0 else side
            ax3 = d.cross(ax2).normalized()
            mat = Matrix((d, -ax3, ax2)).transposed() if False else Matrix(((d.x, ax3.x, ax2.x), (d.y, ax3.y, ax2.y), (d.z, ax3.z, ax2.z)))
            rot = mat.to_euler()
            t = t_start + c * t_step + i * frames_per_link
            items.append((p, (1, 1, 1), tuple(rot), t))
    ch = G.popin_object("Chains", items, proto, coll)
    # ground anchors: an eye on a big screw, and a ratchet binder on each front run
    bm = bmesh.new()
    for x in CHAIN_X:
        for y in (PL.YF - 1.45, PL.YB + 1.45):
            G.add_cyl(bm, (x, y, 0.12), (x, y, -0.5), 0.04, seg=10, mi=0)
            G.add_cyl(bm, (x, y, -0.02), (x, y, 0.02), 0.16, seg=16, mi=0)
            eye = bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=0.1, radius2=0.1, depth=0.03)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((x, y, 0.16)) @ Matrix.Rotation(math.pi / 2, 4, "X"), verts=eye["verts"])
        p0, p1 = chain_path(x)[0], chain_path(x)[1]
        q = p0.lerp(p1, 0.25)
        G.add_box(bm, (x - 0.05, q.y - 0.18, q.z - 0.05), (x + 0.05, q.y + 0.18, q.z + 0.05), 0)
        G.add_cyl(bm, (x, q.y, q.z), (x, q.y - 0.12, q.z + 0.4), 0.025, seg=8, mi=0)
    anchors = G.mesh_obj("ChainAnchors", bm, [M["bracket"]], coll)
    return ch, anchors


# ============================================================================= concrete
COLLAR_W, COLLAR_H = 1.05, 0.95


def collar(M, coll):
    """A band of concrete poured round the house, the origin at the ground so scaling Z pours it."""
    w = COLLAR_W
    x0, x1, y0, y1 = PL.HX0, PL.HX1, PL.YF, PL.YB
    rnd = random.Random(2)
    bm = bmesh.new()
    # an outline round the house, out by w, its top a little uneven
    outer = [Vector((x0 - w, y0 - w)), Vector((x1 + w, y0 - w)), Vector((x1 + w, y1 + w)), Vector((x0 - w, y1 + w))]
    inner = [Vector((x0, y0)), Vector((x1, y0)), Vector((x1, y1)), Vector((x0, y1))]
    n = 18

    def ring(poly, z_fn):
        vs = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            for k in range(n):
                p = a.lerp(b, k / n)
                vs.append(bm.verts.new((p.x, p.y, z_fn())))
        return vs
    ob = ring(outer, lambda: 0.0)
    ot = ring(outer, lambda: COLLAR_H - 0.06 + rnd.uniform(-0.03, 0.03))
    it = ring(inner, lambda: COLLAR_H + rnd.uniform(-0.02, 0.02))
    ib = ring(inner, lambda: 0.0)
    N = len(ob)
    for A_, B_ in ((ob, ot), (ot, it), (it, ib)):
        for k in range(N):
            bm.faces.new((A_[k], A_[(k + 1) % N], B_[(k + 1) % N], B_[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = G.mesh_obj("ConcreteCollar", bm, [M["concrete"]], coll)
    sub = o.modifiers.new("smooth", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return o


# ============================================================================= the mixer truck
TRUCK_AT = V(8.4, 10.6, 0.0)          # rear axle area; the truck points +X (cab east), chute out the back (-X)


def mixer_truck(M, coll):
    root = bpy.data.objects.new("MixerTruck", None); S.link(root, coll)
    root.location = TRUCK_AT
    bm = bmesh.new()
    G.add_box(bm, (-1.2, -1.15, 0.55), (6.4, 1.15, 1.0), 1)                    # chassis
    G.add_box(bm, (4.4, -1.25, 0.95), (6.6, 1.25, 3.25), 0, bevel=0.06)         # cab
    G.add_box(bm, (6.55, -1.15, 0.6), (6.75, 1.15, 1.3), 1)                     # bumper/grille
    G.add_box(bm, (-1.35, -0.6, 1.0), (-0.6, 0.6, 2.9), 1)                      # rear frame (the hopper stand)
    cab = G.mesh_obj("TruckBody", bm, [M["truck_white"], M["truck_dark"]], coll)
    cab.parent = root
    # windows
    bm = bmesh.new()
    G.add_box(bm, (6.58, -1.05, 2.05), (6.62, 1.05, 3.05), 0)
    for s_ in (-1, 1):
        G.add_box(bm, (5.2, s_ * 1.26 - 0.01, 2.05), (6.4, s_ * 1.26 + 0.01, 3.0), 0)
    win = G.mesh_obj("TruckGlass", bm, [M["glass"]], coll); win.parent = root
    # wheels
    bm = bmesh.new()
    for x in (0.4, 1.7, 5.6):
        for s_ in (-1, 1):
            G.add_cyl(bm, (x, s_ * 1.0, 0.52), (x, s_ * 1.35, 0.52), 0.52, seg=24, mi=0)
            G.add_cyl(bm, (x, s_ * 1.36, 0.52), (x, s_ * 1.37, 0.52), 0.26, seg=16, mi=1)
    wh = G.mesh_obj("TruckWheels", bm, [M["tyre"], M["steel"]], coll, smooth=True); wh.parent = root
    # the drum: a lathe, tilted up towards the cab, on its own pivot so it can turn
    piv = bpy.data.objects.new("DrumPivot", None); S.link(piv, coll); piv.parent = root
    piv.location = (1.9, 0, 2.25); piv.rotation_euler = (0, math.radians(-14), 0)
    prof = [(-2.6, 0.3), (-2.2, 0.85), (-1.2, 1.15), (0.4, 1.2), (1.6, 1.05), (2.4, 0.55), (2.6, 0.2)]
    bm = bmesh.new()
    nseg = 28
    rings = []
    for x, r in prof:
        rings.append([bm.verts.new((x, r * math.cos(2 * math.pi * k / nseg), r * math.sin(2 * math.pi * k / nseg))) for k in range(nseg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(nseg):
            f = bm.faces.new((a[k], a[(k + 1) % nseg], b[(k + 1) % nseg], b[k])); f.smooth = True
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    drum = G.mesh_obj("Drum", bm, [M["drum"]], coll, smooth=True); drum.parent = piv
    # hopper and chute (a trough from the back of the drum, swung towards the house)
    bm = bmesh.new()
    G.add_cyl(bm, (-1.0, 0, 3.15), (-1.0, 0, 2.6), 0.55, 0.2, seg=16, caps=False, mi=0)
    chute = G.mesh_obj("Hopper", bm, [M["truck_dark"]], coll, smooth=True); chute.parent = root
    cpiv = bpy.data.objects.new("ChutePivot", None); S.link(cpiv, coll); cpiv.parent = root
    cpiv.location = (-1.25, 0.0, 2.45)
    bm = bmesh.new()
    seg = 10
    Lc = 3.6
    rows = []
    for i in range(2):
        x = -Lc * i
        rows.append([bm.verts.new((x, 0.26 * math.cos(math.pi * k / seg), -0.26 * math.sin(math.pi * k / seg))) for k in range(seg + 1)])
    for k in range(seg):
        bm.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
    tr = G.mesh_obj("Chute", bm, [M["truck_dark"]], coll); tr.parent = cpiv
    sol = tr.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.03
    # aim the chute at the collar's front-right stretch, sloping down
    tgt = V(4.6, PL.YF - 0.55, 1.0) - (TRUCK_AT + V(-1.25, 0, 2.45))
    yaw = math.atan2(tgt.y, tgt.x) - math.pi
    cpiv.rotation_euler = (0.0, math.radians(-16), yaw)
    # the stream of concrete off the end of the chute (keyed visible while pouring)
    bpy.context.view_layer.update()
    end = cpiv.matrix_world @ V(-Lc, 0, -0.05)
    bm = bmesh.new()
    G.add_cyl(bm, end, V(end.x - 0.25, end.y + 0.15, 0.25), 0.13, 0.22, seg=12)
    stream = G.mesh_obj("ConcreteStream", bm, [M["concrete"]], coll, smooth=True)
    disp = stream.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new("Lumps", "CLOUDS"); tx.noise_scale = 0.12
    disp.texture = tx; disp.strength = 0.05
    return {"root": root, "drum_pivot": piv, "chute": cpiv, "stream": stream, "parts": [cab, win, wh, drum, chute, tr]}


# ============================================================================= small props
def alert_image(path, W=540, H=1170):
    """The phone's lock screen with an emergency alert banner (generic, no brand)."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (W, H), (14, 18, 30))
    d = ImageDraw.Draw(im)
    for y in range(H):   # a dusky wallpaper gradient
        c = int(30 + 40 * y / H)
        d.line((0, y, W, y), fill=(c // 2, c // 2 + 6, c + 18))
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    d.text((W // 2, 150), "5:47", font=ImageFont.truetype(reg, 120), fill=(235, 238, 245), anchor="mm")
    d.text((W // 2, 240), "Friday, December 12", font=ImageFont.truetype(reg, 30), fill=(210, 215, 225), anchor="mm")
    x0, y0, x1, y1 = 26, 330, W - 26, 700
    d.rounded_rectangle((x0, y0, x1, y1), 34, fill=(238, 238, 240))
    d.rounded_rectangle((x0, y0, x1, y0 + 92), 34, fill=(196, 28, 22))
    d.rectangle((x0, y0 + 50, x1, y0 + 92), fill=(196, 28, 22))
    d.text((x0 + 30, y0 + 46), "⚠  EMERGENCY ALERT", font=ImageFont.truetype(bold, 30), fill=(255, 255, 255), anchor="lm")
    d.text((x0 + 28, y0 + 150), "TORNADO WATCH", font=ImageFont.truetype(bold, 43), fill=(20, 20, 24), anchor="lm")
    body = ["in effect for your area", "until 9:00 PM. Be ready", "to take shelter."]
    for i, line in enumerate(body):
        d.text((x0 + 30, y0 + 225 + i * 44), line, font=ImageFont.truetype(reg, 32), fill=(40, 40, 46), anchor="lm")
    d.text((W // 2, H - 90), "—", font=ImageFont.truetype(bold, 60), fill=(220, 220, 230), anchor="mm")
    im.save(path)
    return path


def phone(M, coll):
    """A phone (screen facing +Z in its own space, top towards +Y)."""
    bm = bmesh.new()
    G.add_box(bm, (-0.037, -0.078, -0.004), (0.037, 0.078, 0.004), 0, bevel=0.006)
    body = G.mesh_obj("Phone", bm, [M["phone"]], coll)
    path = alert_image(os.path.join(os.environ["QS_SCRATCH"], "alert.png"))
    scr_m = G.image_mat("PhoneScreen", path, 0.15, emission=2.2)
    me = bpy.data.meshes.new("PhoneScreen")
    me.from_pydata([(-0.034, -0.074, 0.0045), (0.034, -0.074, 0.0045), (0.034, 0.074, 0.0045), (-0.034, 0.074, 0.0045)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(); uv = me.uv_layers[0].data
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv[i].uv = c
    me.materials.append(scr_m)
    scr = S.new_obj("PhoneScreen", me, coll); scr.parent = body
    return body


def popcorn_bowl(M, coll):
    """The wooden bowl heaped with popcorn (lumpy little puffs); its origin at the bowl's base."""
    root = G.model("wooden_bowl_01", coll, (0, 0, 0), scale=1.25)
    rnd = random.Random(8)
    bm = bmesh.new()
    for i in range(120):
        r = 0.17 * math.sqrt(rnd.random())
        a = rnd.uniform(0, 2 * math.pi)
        z = 0.07 + 0.06 * (1 - (r / 0.17) ** 2) + rnd.uniform(0, 0.03)
        G.add_sphere(bm, (r * math.cos(a), r * math.sin(a), z), rnd.uniform(0.012, 0.018), 0, 6, 4,
                     (rnd.uniform(0.8, 1.3), rnd.uniform(0.8, 1.3), rnd.uniform(0.7, 1.0)))
    pc = G.mesh_obj("Popcorn", bm, [M["popcorn"]], coll, smooth=True)
    disp = pc.modifiers.new("puff", "DISPLACE"); tx = bpy.data.textures.new("Puff", "CLOUDS"); tx.noise_scale = 0.01
    disp.texture = tx; disp.strength = 0.006
    pc.parent = root
    return root


def mattress(M, coll):
    """A single mattress, its origin at the centre of its underside, long along Y."""
    o = S.box("MattressBox", (-0.45, -0.97, 0.0), (0.45, 0.97, 0.2), M["mattress"], coll, bevel=0.05)
    sub = o.modifiers.new("soft", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return o


def helmet(M, coll):
    """A bike helmet shell (origin at the head's centre, front towards -Y)."""
    bm = bmesh.new()
    G.add_sphere(bm, (0, 0, 0), 0.125, 0, 24, 12, (0.95, 1.18, 1.0))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.005], context="VERTS")
    h = G.mesh_obj("Helmet", bm, [M["helmet"]], coll, smooth=True)
    sol = h.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.02; sol.offset = 1.0; sol.material_offset = 0
    # vents: dark slots along the top
    bm = bmesh.new()
    for i in range(3):
        x = -0.045 + i * 0.045
        G.add_box(bm, (x - 0.008, -0.09, 0.118), (x + 0.008, 0.08, 0.14), 0)
    v = G.mesh_obj("HelmetVents", bm, [M["helmet_in"]], coll); v.parent = h
    # strap under the chin
    bm = bmesh.new()
    for s_ in (-1, 1):
        G.add_cyl(bm, (s_ * 0.105, 0.0, 0.0), (s_ * 0.05, -0.04, -0.15), 0.006, seg=6, mi=0)
    st = G.mesh_obj("HelmetStrap", bm, [M["helmet_in"]], coll); st.parent = h
    return h


def build_all(M, coll, lot_coll):
    materials(M)
    out = {}
    out["brackets"], out["bolts"] = bolts(M, lot_coll)
    out["link_proto"] = link_proto(M, G.protos())
    out["collar"] = collar(M, lot_coll)
    out["truck"] = mixer_truck(M, coll)
    out["phone"] = phone(M, lot_coll)
    out["popcorn"] = popcorn_bowl(M, lot_coll)
    out["binoculars"] = G.model("binoculars", lot_coll, (0, 0, 0))
    out["mattress"] = mattress(M, lot_coll)
    out["helmet"] = helmet(M, lot_coll)
    out["duck"] = G.model("rubber_duck_toy", lot_coll, (0, 0, 0), scale=0.45)
    out["driver"], out["driver_grips"] = impact_driver(M, lot_coll)
    return out


def impact_driver(M, coll):
    """A giant cordless impact driver on a long extension: origin at the socket's mouth (on the bolt head),
    the tool standing up +Z; grip points: "handle" (pistol grip) and "top" (the hand on the head)."""
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0.0), (0, 0, 0.12), 0.085, seg=6, mi=1, smooth=False)          # socket over the hex head
    G.add_cyl(bm, (0, 0, 0.12), (0, 0, 0.62), 0.025, seg=10, mi=1)                       # extension bar
    G.add_cyl(bm, (0, 0, 0.62), (0, 0, 0.72), 0.04, seg=12, mi=1)                        # chuck
    G.add_box(bm, (-0.075, -0.09, 0.72), (0.075, 0.09, 1.02), 0, bevel=0.03)             # motor body
    G.add_box(bm, (-0.05, 0.09, 0.8), (0.05, 0.36, 0.92), 0, bevel=0.02)                 # pistol grip, sideways
    G.add_box(bm, (-0.08, 0.34, 0.74), (0.08, 0.48, 0.98), 2, bevel=0.02)                # battery
    o = G.mesh_obj("ImpactDriver", bm, [M["driver"], M["steel"], M["truck_dark"]], coll)
    return o, {"handle": V(0.0, 0.24, 0.86), "top": V(0.0, -0.02, 1.04)}
