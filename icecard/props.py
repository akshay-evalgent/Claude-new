"""Props: the credit card (and its replacement on a letter), the tub of water it goes into and the block of
ice it comes out as, the phone with its screens, the TV's picture, the mug, the spade, the mixer truck that
pours the slab (and the concrete itself), the jackhammer and the chunks it throws, the rubble heap, and the
work lamp for the nights in the shed."""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
from geo import V
import backyard as BY
import kitchen as KI
import screens as SC

SCRATCH = os.environ["QS_SCRATCH"]
CARD_W, CARD_H, CARD_T = 0.0856, 0.054, 0.0012
TUB = (0.19, 0.14, 0.085)           # the food tub (outside size)
ICE = (0.175, 0.125, 0.07)          # the block it freezes into


# ============================================================================= materials
def ice_material():
    """Clear ice with frost: "Frost" (0..1) clouds the surface white and rough; a faint blue in the body."""
    m, nt, b = S._new_mat("Ice")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    frost = nt.nodes.new("ShaderNodeValue"); frost.name = "Frost"; frost.outputs[0].default_value = 0.5
    n = S._noise(nt, tc.outputs["Object"], 38.0, 6.0, 0.7)
    n2 = S._noise(nt, tc.outputs["Object"], 9.0, 3.0, 0.5)
    k = S._math(nt, "MULTIPLY", S._math(nt, "ADD", S._math(nt, "MULTIPLY", n, 0.7), S._math(nt, "MULTIPLY", n2, 0.5)), frost.outputs[0])
    k = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", k, 0.12), 1.6, clamp=True)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sepn.inputs[0])
    top = S._math(nt, "MULTIPLY", S._math(nt, "MAXIMUM", sepn.outputs[2], 0.0), 0.75)
    k = S._math(nt, "MULTIPLY", k, S._math(nt, "SUBTRACT", 1.0, top))
    b.inputs["Base Color"].default_value = (0.86, 0.94, 1.0, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.31
    nt.links.new(S._math(nt, "SUBTRACT", 1.0, S._math(nt, "MULTIPLY", k, 0.85)), b.inputs["Transmission Weight"])
    nt.links.new(S._math(nt, "ADD", 0.04, S._math(nt, "MULTIPLY", k, 0.55)), b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(S._math(nt, "ADD", n, n2), bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def water_material():
    m, nt, b = S._new_mat("TubWater")
    b.inputs["Base Color"].default_value = (0.9, 0.96, 1.0, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Roughness"].default_value = 0.02
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 14.0, 2.0, 0.5)
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08
    nt.links.new(n, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def plastic_material():
    """Thin clear plastic: mostly see-through, a little milky, with a fresnel sheen."""
    m, nt, b = S._new_mat("TubPlastic")
    b.inputs["Base Color"].default_value = (0.92, 0.95, 0.97, 1)
    b.inputs["Roughness"].default_value = 0.12
    out = nt.nodes["Material Output"]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.94, 0.96, 0.97, 1)
    fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.2
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(S._math(nt, "ADD", S._math(nt, "MULTIPLY", fr.outputs["Fresnel"], 0.5), 0.08), mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def materials(M):
    M["ice"] = ice_material()
    M["water"] = water_material()
    M["tub"] = plastic_material()
    M["tub_lid"] = S.flat("TubLid", (0.15, 0.45, 0.8), 0.4)
    M["card_edge"] = S.flat("CardEdge", (0.08, 0.15, 0.25), 0.4)
    M["phone"] = S.flat("PhoneBody", (0.02, 0.02, 0.025), 0.25, 0.4)
    M["mug"] = S.flat("Mug", (0.62, 0.06, 0.05), 0.15, 0.0, 0.6)
    M["mug_in"] = S.flat("MugInside", (0.92, 0.9, 0.86), 0.15, 0.0, 0.6)
    M["coffee"] = S.flat("Coffee", (0.06, 0.03, 0.015), 0.05, 0.0, 0.8)
    M["truck_white"] = S.flat("TruckWhite", (0.85, 0.85, 0.83), 0.3, 0.0, 0.5)
    M["truck_dark"] = S.flat("TruckDark", (0.04, 0.04, 0.045), 0.5, 0.3)
    M["tyre"] = S.flat("Tyre", (0.02, 0.02, 0.02), 0.8)
    M["drum"] = drum_material()
    M["wet_concrete"] = wet_concrete()
    M["jh_body"] = G.paint("JackhammerRed", (0.72, 0.08, 0.05), 0.35, 0.1)
    M["jh_dark"] = S.flat("JackhammerBlack", (0.03, 0.03, 0.035), 0.45, 0.2)
    M["chisel"] = S.flat("Chisel", (0.4, 0.41, 0.43), 0.3, 1.0)
    M["paper"] = S.flat("Envelope", (0.93, 0.92, 0.88), 0.7)
    M["lamp_y"] = G.paint("WorkLampYellow", (0.95, 0.7, 0.05), 0.4, 0.1)
    M["lamp_glow"] = G.emit_mat("WorkLampGlow", (1.0, 0.95, 0.85), 40.0, (1, 1, 1))
    return M


def wet_concrete():
    """Concrete whose sheen is keyable ("Wet": 1 = freshly poured, glossy and dark)."""
    d = os.path.join(S.A, "tex", "rough_concrete")
    m, nt, b = S._new_mat("PouredConcrete")
    mp, _ = S._mapping(nt, 1.4)
    diff = S._tex(nt, os.path.join(d, "diff.jpg"), proj="BOX"); nt.links.new(mp.outputs[0], diff.inputs[0])
    wet = nt.nodes.new("ShaderNodeValue"); wet.name = "Wet"; wet.outputs[0].default_value = 1.0
    col = S._mix(nt, 1.0, diff.outputs["Color"], (0.78, 0.77, 0.74), blend="MULTIPLY")
    col = S._mix(nt, S._math(nt, "MULTIPLY", wet.outputs[0], 0.7), col, (0.16, 0.16, 0.16), blend="MULTIPLY")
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
    nt.links.new(S._mix(nt, k, (0.86, 0.86, 0.84), (0.95, 0.42, 0.06)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 0.4
    return m


# ============================================================================= helpers
def image_quad(name, path, w, h, coll, emission=0.0, rough=0.4, mat_name=None):
    """A w x h quad facing +Z (local), centred, UV-mapped to the image."""
    m = G.image_mat(mat_name or (name + "Mat"), path, rough, emission=emission)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(); uv = me.uv_layers[0].data
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv[i].uv = c
    me.materials.append(m)
    return S.new_obj(name, me, coll)


def _root(name, coll, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); S.link(o, coll)
    o.location = loc
    return o


# ============================================================================= the card
def card(M, coll, img, name="Card"):
    """A credit card (local: face up +Z, long side along X, centred); front and back images."""
    root = _root(name, coll)
    bm = bmesh.new()
    G.add_box(bm, (-CARD_W / 2, -CARD_H / 2, -CARD_T / 2), (CARD_W / 2, CARD_H / 2, CARD_T / 2), 0, bevel=0.0)
    edge = G.mesh_obj(name + "Edge", bm, [M["card_edge"]], coll); edge.parent = root
    f = image_quad(name + "Front", img["card_front"], CARD_W - 0.0004, CARD_H - 0.0004, coll, rough=0.25, mat_name="CardFront")
    f.parent = root; f.location = (0, 0, CARD_T / 2 + 0.00005)
    bk = image_quad(name + "Back", img["card_back"], CARD_W - 0.0004, CARD_H - 0.0004, coll, rough=0.3, mat_name="CardBack")
    bk.parent = root; bk.location = (0, 0, -CARD_T / 2 - 0.00005); bk.rotation_euler = (0, math.pi, 0)
    return root


def tub(M, coll):
    """The clear food tub (open, local origin at its bottom centre) with the water in it."""
    root = _root("Tub", coll)
    x, y, z = TUB
    t = 0.003
    bx = [((-x / 2, -y / 2, 0.0), (x / 2, y / 2, t), 0),
          ((-x / 2, -y / 2, 0.0), (-x / 2 + t, y / 2, z), 0), ((x / 2 - t, -y / 2, 0.0), (x / 2, y / 2, z), 0),
          ((-x / 2, -y / 2, 0.0), (x / 2, -y / 2 + t, z), 0), ((-x / 2, y / 2 - t, 0.0), (x / 2, y / 2, z), 0),
          ((-x / 2 - 0.004, -y / 2 - 0.004, z - 0.006), (x / 2 + 0.004, y / 2 + 0.004, z), 0)]
    body = G.boxes("TubBody", bx, [M["tub"]], coll); body.parent = root
    bm = bmesh.new()
    G.add_box(bm, (-x / 2 + t, -y / 2 + t, t), (x / 2 - t, y / 2 - t, z * 0.72), 0)
    water = G.mesh_obj("TubWater", bm, [M["water"]], coll); water.parent = root
    return {"root": root, "water": water, "water_top": z * 0.72}


def ice_block(M, coll):
    """The block of ice (origin at its bottom centre); the card hangs inside it, tilted a little."""
    root = _root("IceBlock", coll)
    x, y, z = ICE
    bm = bmesh.new()
    G.add_box(bm, (-x / 2, -y / 2, 0.0), (x / 2, y / 2, z), 0, bevel=0.012)
    for v in bm.verts:          # slightly domed top, as water freezes
        if v.co.z > z * 0.9:
            v.co.z += 0.006 * (1 - (2 * v.co.x / x) ** 2) * (1 - (2 * v.co.y / y) ** 2)
    blk = G.mesh_obj("Ice", bm, [M["ice"]], coll, smooth=True); blk.parent = root
    return {"root": root, "block": blk}


# ============================================================================= phone, TV, mug, letter
def phone(M, coll, img):
    """A phone (screen facing +Z in its own space, top towards +Y) with one screen plane per picture; the
    scene keys which one shows."""
    bm = bmesh.new()
    G.add_box(bm, (-0.037, -0.078, -0.004), (0.037, 0.078, 0.004), 0, bevel=0.006)
    body = G.mesh_obj("Phone", bm, [M["phone"]], coll)
    screens = {}
    for k in ("apr0", "apr1", "sale1", "sale2", "sale3", "loan0", "loan1", "loan2"):
        q = image_quad("PhoneScreen_" + k, img[k], 0.068, 0.148, coll, emission=2.0, rough=0.15, mat_name="Screen_" + k)
        q.parent = body; q.location = (0, 0, 0.0045)
        screens[k] = q
    return {"body": body, "screens": screens}


def tv_screen(M, coll, img, tv):
    q = image_quad("TVScreen", img["tv"], tv["w"], tv["h"], coll, emission=3.2, rough=0.12, mat_name="TVPicture")
    q.parent = tv["root"]
    q.location = tv["screen_c"] + V(0, -0.001, 0)
    q.rotation_euler = (math.pi / 2, 0, 0)               # the quad's +Z turned to the TV's -Y (the room), image upright
    return q


def mug(M, coll):
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, 0.1), 0.042, seg=28, mi=0, caps=True)
    G.add_cyl(bm, (0, 0, 0.006), (0, 0, 0.101), 0.037, seg=28, mi=1, caps=False)
    for k in range(10):
        a0 = -math.pi / 2 + math.pi * k / 9; a1 = -math.pi / 2 + math.pi * (k + 1) / 9
        if k == 9:
            break
        G.add_cyl(bm, (0.042 + 0.028 * math.cos(a0), 0, 0.05 + 0.03 * math.sin(a0)),
                  (0.042 + 0.028 * math.cos(a1), 0, 0.05 + 0.03 * math.sin(a1)), 0.007, seg=8, mi=0)
    G.add_cyl(bm, (0, 0, 0.078), (0, 0, 0.08), 0.0368, seg=28, mi=2)
    return G.mesh_obj("Mug", bm, [M["mug"], M["mug_in"], M["coffee"]], coll, smooth=True)


def letter(M, coll, img):
    """The new card's letter on the island, the card stuck to it, the torn envelope beside it."""
    root = _root("Letter", coll)
    W, H = 0.216, 0.279
    paper = image_quad("LetterPaper", img["letter"], W, H, coll, rough=0.7, mat_name="LetterPaper")
    paper.parent = root
    c = card(M, coll, img, "NewCard")
    c.parent = root
    c.location = (0.0, H / 2 - 0.0904, 0.0012)
    bm = bmesh.new()
    G.add_box(bm, (-0.12, -0.055, 0.0), (0.12, 0.055, 0.002), 0)
    env = G.mesh_obj("Envelope", bm, [M["paper"]], coll); env.parent = root
    env.location = (0.2, -0.06, 0.0); env.rotation_euler = (0, 0, math.radians(-24))
    return root


# ============================================================================= spade, mixer truck, the pour
def spade(coll):
    r = G.model("rusted_spade_01", coll, (0, 0, 0), 0, 1.0)
    return r


def mixer_truck(M, coll, at, yaw, aim, chute_len=5.0):
    """The truck in the alley, its rear (and the chute) towards the yard; the chute aims at `aim`."""
    root = _root("MixerTruck", coll, at)
    root.rotation_euler = (0, 0, yaw)
    bm = bmesh.new()
    G.add_box(bm, (-1.2, -1.15, 0.55), (6.4, 1.15, 1.0), 1)
    G.add_box(bm, (4.4, -1.25, 0.95), (6.6, 1.25, 3.25), 0, bevel=0.06)
    G.add_box(bm, (6.55, -1.15, 0.6), (6.75, 1.15, 1.3), 1)
    G.add_box(bm, (-1.35, -0.6, 1.0), (-0.6, 0.6, 2.9), 1)
    cab = G.mesh_obj("TruckBody", bm, [M["truck_white"], M["truck_dark"]], coll); cab.parent = root
    bm = bmesh.new()
    G.add_box(bm, (6.58, -1.05, 2.05), (6.62, 1.05, 3.05), 0)
    for s_ in (-1, 1):
        G.add_box(bm, (5.2, s_ * 1.26 - 0.01, 2.05), (6.4, s_ * 1.26 + 0.01, 3.0), 0)
    win = G.mesh_obj("TruckGlass", bm, [M["glass"]], coll); win.parent = root
    bm = bmesh.new()
    for x in (0.4, 1.7, 5.6):
        for s_ in (-1, 1):
            G.add_cyl(bm, (x, s_ * 1.0, 0.52), (x, s_ * 1.35, 0.52), 0.52, seg=24, mi=0)
            G.add_cyl(bm, (x, s_ * 1.36, 0.52), (x, s_ * 1.37, 0.52), 0.26, seg=16, mi=1)
    wh = G.mesh_obj("TruckWheels", bm, [M["tyre"], M["steel"]], coll, smooth=True); wh.parent = root
    piv = _root("DrumPivot", coll); piv.parent = root
    piv.location = (1.9, 0, 2.25); piv.rotation_euler = (0, math.radians(-14), 0)
    prof = [(-2.6, 0.3), (-2.2, 0.85), (-1.2, 1.15), (0.4, 1.2), (1.6, 1.05), (2.4, 0.55), (2.6, 0.2)]
    bm = bmesh.new()
    nseg = 28
    rings = [[bm.verts.new((x, r * math.cos(2 * math.pi * k / nseg), r * math.sin(2 * math.pi * k / nseg))) for k in range(nseg)] for x, r in prof]
    for a, b in zip(rings, rings[1:]):
        for k in range(nseg):
            f_ = bm.faces.new((a[k], a[(k + 1) % nseg], b[(k + 1) % nseg], b[k])); f_.smooth = True
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    drum = G.mesh_obj("Drum", bm, [M["drum"]], coll, smooth=True); drum.parent = piv
    bm = bmesh.new()
    G.add_cyl(bm, (-1.0, 0, 3.15), (-1.0, 0, 2.6), 0.55, 0.2, seg=16, caps=False, mi=0)
    hop = G.mesh_obj("Hopper", bm, [M["truck_dark"]], coll, smooth=True); hop.parent = root
    cpiv = _root("ChutePivot", coll); cpiv.parent = root
    cpiv.location = (-1.25, 0.0, 2.55)
    bm = bmesh.new()
    seg = 10
    rows = []
    for i in range(2):
        x = -chute_len * i
        rows.append([bm.verts.new((x, 0.26 * math.cos(math.pi * k / seg), -0.26 * math.sin(math.pi * k / seg))) for k in range(seg + 1)])
    for k in range(seg):
        bm.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
    tr = G.mesh_obj("Chute", bm, [M["truck_dark"]], coll); tr.parent = cpiv
    tr.modifiers.new("thick", "SOLIDIFY").thickness = 0.03
    bpy.context.view_layer.update()
    p = cpiv.matrix_world.translation
    tgt = V(aim) - p
    horiz = math.hypot(tgt.x, tgt.y)
    pitch = math.atan2(-tgt.z, horiz)
    yaw_w = math.atan2(tgt.y, tgt.x)
    # the chute points along local -X: turn it in world terms, then undo the truck's yaw
    cpiv.rotation_euler = (0.0, -pitch, yaw_w - yaw - math.pi)
    bpy.context.view_layer.update()
    end = cpiv.matrix_world @ V(-chute_len, 0, -0.05)
    return {"root": root, "drum_pivot": piv, "chute": cpiv, "chute_end": end, "parts": [cab, win, wh, drum, hop, tr]}


def pour(M, coll, chute_end):
    """The concrete: a falling stream from the chute to the slab, and the poured surface (a lumpy disc
    spreading from where the stream lands, cut to the forms by a boolean; its top rises as it fills)."""
    land = V(BY.SLAB_C.x - 0.2, BY.SLAB_C.y - 0.1, 0.0)
    bm = bmesh.new()
    pts = [chute_end.lerp(V(land.x, land.y, 0.05), k / 10) + V(0.03 * math.sin(k * 1.7), 0.03 * math.cos(k * 2.3), 0) for k in range(11)]
    for k, (a_, b_) in enumerate(zip(pts, pts[1:])):
        G.add_cyl(bm, a_, b_, 0.05 + 0.006 * k, 0.05 + 0.006 * (k + 1), seg=12)
    stream = G.mesh_obj("ConcreteStream", bm, [M["wet_concrete"]], coll, smooth=True)
    d = stream.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new("Lumps", "CLOUDS"); tx.noise_scale = 0.04
    d.texture = tx; d.strength = 0.035
    # the spreading disc
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, -0.2), (0, 0, 0.0), 1.0, seg=48, mi=0)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z) < 1e-4 and abs(e.verts[1].co.z) < 1e-4], cuts=2)
    disc = G.mesh_obj("ConcreteFill", bm, [M["wet_concrete"]], coll, smooth=True)
    disc.location = (land.x, land.y, -0.03)
    x0, y0, x1, y1 = BY.SLAB
    cutter = S.box("SlabCutter", (x0, y0, -0.5), (x1, y1, 0.5), M["wet_concrete"], coll)
    cutter.hide_render = True; cutter.display_type = "WIRE"; cutter.hide_viewport = True
    bo = disc.modifiers.new("form", "BOOLEAN"); bo.operation = "INTERSECT"; bo.object = cutter; bo.solver = "EXACT"
    return {"stream": stream, "fill": disc, "land": land, "cutter": cutter}


# ============================================================================= jackhammer, chips, rubble, lamp
def jackhammer(M, coll):
    """A demolition hammer, origin at the chisel's tip, standing up +Z: chisel, red motor body, a T handle."""
    root = _root("Jackhammer", coll)
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0.0), (0, 0, 0.26), 0.012, 0.016, seg=12, mi=2)              # chisel
    G.add_cyl(bm, (0, 0, 0.26), (0, 0, 0.34), 0.03, 0.034, seg=16, mi=1)               # collar
    G.add_cyl(bm, (0, 0, 0.34), (0, 0, 0.66), 0.062, 0.06, seg=20, mi=0)               # body
    G.add_box(bm, (-0.07, -0.05, 0.45), (0.07, 0.05, 0.62), 0, bevel=0.015)
    G.add_cyl(bm, (0, 0, 0.66), (0, 0, 0.8), 0.022, seg=12, mi=1)                       # stem
    G.add_cyl(bm, (-0.19, 0, 0.82), (0.19, 0, 0.82), 0.02, seg=12, mi=1)                # T bar
    for s_ in (-1, 1):
        G.add_cyl(bm, (s_ * 0.09, 0, 0.82), (s_ * 0.2, 0, 0.82), 0.025, seg=12, mi=1)   # grips
    G.add_cyl(bm, (0.06, 0.0, 0.52), (0.12, 0.0, 0.3), 0.008, seg=6, mi=1)               # cable stub
    body = G.mesh_obj("JackhammerBody", bm, [M["jh_body"], M["jh_dark"], M["chisel"]], coll, smooth=True)
    body.parent = root
    return {"root": root, "grip_l": V(0.2, 0, 0.82), "grip_r": V(-0.2, 0, 0.82)}


def chips(M, coll, n=26, seed=5):
    """Concrete chips that the jackhammer throws (the scene keys their flights)."""
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        bm = bmesh.new()
        s = rnd.uniform(0.012, 0.035)
        G.add_box(bm, (-s, -s * 0.8, -s * 0.6), (s, s * 0.8, s * 0.6), 0)
        for v in bm.verts:
            v.co *= rnd.uniform(0.7, 1.25)
        o = G.mesh_obj("Chip%02d" % i, bm, [M["hacked"]], coll)
        o.location = (0, 0, -30)
        out.append(o)
    return out


def rubble(M, coll, at, seed=11):
    """A heap of broken slab and soil (origin at its base): scaled up as the pit gets deeper."""
    rnd = random.Random(seed)
    root = _root("Rubble", coll, at)
    bm = bmesh.new()
    G.add_sphere(bm, (0, 0, 0), 0.5, mi=0, seg=20, rings=10, scale=(1.0, 0.8, 0.55))
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z = 0
        v.co *= 1 + rnd.uniform(-0.12, 0.12)
    soil = G.mesh_obj("RubbleSoil", bm, [M["soil"]], coll, smooth=True); soil.parent = root
    bm = bmesh.new()
    for i in range(22):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0.0, 0.42)
        c = V(math.cos(a) * r, math.sin(a) * r * 0.8, 0.24 * (1 - r / 0.5) + 0.03)
        s = rnd.uniform(0.04, 0.1)
        vs = G.add_box(bm, c - V(s, s * 0.8, s * 0.35), c + V(s, s * 0.8, s * 0.35), 1)
        R = Euler((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6.28))).to_matrix()
        for v in vs:
            v.co = c + R @ (v.co - c)
    lumps = G.mesh_obj("RubbleChunks", bm, [M["soil"], M["hacked"]], coll); lumps.parent = root
    root.scale = (0.001, 0.001, 0.001)
    return root


def work_lamp(M, coll, at, aim):
    """A tripod LED work light (on only at night in the time-lapse)."""
    root = _root("WorkLamp", coll, at)
    bm = bmesh.new()
    for k in range(3):
        a = 2 * math.pi * k / 3
        G.add_cyl(bm, (0, 0, 1.3), (0.35 * math.cos(a), 0.35 * math.sin(a), 0.0), 0.012, seg=6, mi=0)
    G.add_cyl(bm, (0, 0, 1.3), (0, 0, 1.45), 0.015, seg=8, mi=0)
    G.add_box(bm, (-0.16, -0.05, 1.45), (0.16, 0.04, 1.68), 0, bevel=0.01)
    G.add_box(bm, (-0.14, -0.055, 1.47), (0.14, -0.05, 1.66), 1)
    o = G.mesh_obj("WorkLampBody", bm, [M["lamp_y"], M["lamp_glow"]], coll); o.parent = root
    d = V(aim) - V(at)
    root.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
    ld = bpy.data.lights.new("WorkLampLight", "SPOT"); ld.energy = 0.0; ld.spot_size = math.radians(110); ld.spot_blend = 0.6
    ld.shadow_soft_size = 0.1; ld.color = (1.0, 0.95, 0.88)
    lo = bpy.data.objects.new("WorkLampLight", ld); S.link(lo, coll)
    lo.location = V(at) + V(0, 0, 1.56)
    q = (V(aim) - lo.location).to_track_quat("-Z", "Y")
    lo.rotation_mode = "QUATERNION"; lo.rotation_quaternion = q
    return {"root": root, "light": lo}


# ============================================================================= little things for the dig, the pour, the shed
def drops(M, coll, n=10):
    out = []
    for i in range(n):
        bm = bmesh.new()
        G.add_sphere(bm, (0, 0, 0), 0.0045, mi=0, seg=8, rings=5, scale=(1, 1, 1.4))
        o = G.mesh_obj("Drop%02d" % i, bm, [M["water"]], coll, smooth=True)
        o.location = (0, 0, -60)
        out.append(o)
    return out


def heap(M, coll, seed=3):
    """The spoil heap beside the hole (origin at its base)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    G.add_sphere(bm, (0, 0, 0), 0.45, mi=0, seg=18, rings=9, scale=(1.0, 0.75, 0.42))
    for v in bm.verts:
        if v.co.z < 0:
            v.co.z = 0
        v.co.x *= 1 + rnd.uniform(-0.1, 0.1); v.co.y *= 1 + rnd.uniform(-0.1, 0.1); v.co.z *= 1 + rnd.uniform(-0.15, 0.15)
    return G.mesh_obj("SpoilHeap", bm, [M["soil"]], coll, smooth=True)


def clod(M, coll):
    bm = bmesh.new()
    G.add_sphere(bm, (0, 0, 0), 0.09, mi=0, seg=12, rings=6, scale=(1.3, 1.0, 0.6))
    o = G.mesh_obj("Clod", bm, [M["soil"]], coll, smooth=True)
    d = o.modifiers.new("lumps", "DISPLACE"); tx = bpy.data.textures.new("ClodLumps", "CLOUDS"); tx.noise_scale = 0.05
    d.texture = tx; d.strength = 0.03
    return o


def plan_paper(M, coll, img):
    q = image_quad("ThePlan", img["plan"], 0.216, 0.28, coll, rough=0.7, mat_name="ThePlan")
    q.location = (0, 0, -60)
    return q


def wealth_sign(M, coll, img):
    """The WEALTH board on the shed's front gable (origin at its own centre, for the build pop)."""
    x0, y0, x1, y1 = BY.SHED
    q = image_quad("WealthSign", img["sign"], 0.9, 0.225, coll, rough=0.6, mat_name="WealthSign")
    q.rotation_euler = (math.pi / 2, 0, 0)
    q.location = ((x0 + x1) / 2, y0 - 0.055, BY.SLAB_T + BY.SHED_H + 0.2)
    return q


# ============================================================================= all
def build_all(M, K):
    coll = S.collection("Props")
    materials(M)
    img = SC.all_images(os.path.join(SCRATCH, "screens"))
    P = {"img": img}
    P["card"] = card(M, coll, img)
    P["tub"] = tub(M, coll)
    P["ice"] = ice_block(M, coll)
    P["phone"] = phone(M, coll, img)
    P["tv_screen"] = tv_screen(M, coll, img, K["tv"])
    P["mug"] = mug(M, coll)
    P["letter"] = letter(M, coll, img)
    P["spade"] = spade(coll)
    aim = V(BY.SLAB_C.x - 0.2, BY.SLAB_C.y - 0.1, 0.55)
    P["truck"] = mixer_truck(M, coll, BY.TRUCK_AT, math.radians(90), aim)
    P["pour"] = pour(M, coll, P["truck"]["chute_end"])
    P["jackhammer"] = jackhammer(M, coll)
    P["chips"] = chips(M, coll)
    P["rubble"] = rubble(M, coll, V(BY.SHED[0] + 0.42, BY.SHED[3] - 0.45, BY.SLAB_T))
    P["card_in_ice"] = card(M, coll, img, "IceCard")
    P["drops"] = drops(M, coll)
    P["heap"] = heap(M, coll)
    P["clod"] = clod(M, coll)
    P["plan"] = plan_paper(M, coll, img)
    P["sign"] = wealth_sign(M, coll, img)
    P["M"] = M
    P["lamp"] = work_lamp(M, coll, V(BY.SHED[2] - 0.35, BY.SHED[1] + 0.35, BY.SLAB_T), V(BY.SLAB_C.x, BY.SLAB_C.y, -0.5))
    return P
